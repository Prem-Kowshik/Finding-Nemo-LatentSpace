"""Resumable immutable-protocol execution; one real checkpoint in memory at a time."""
import argparse,json,time,gc,subprocess,hashlib,traceback,resource
from pathlib import Path
import numpy as np
from nemo.common import write_json,append_jsonl,digest,now
from phase2.runtime import PretrainedRunner
from phase2.batching import batch_generate
from phase2.analysis import prepare,interventions_summary

ROOT=Path('phase2')

def readrows(p):return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []

def bind():
 receipt=json.loads((ROOT/'freeze.json').read_text())
 for name,sha in receipt['files'].items():
  if digest(Path(name))!=sha:raise RuntimeError('Frozen protocol file changed: '+name)
 return receipt

def main():
 ap=argparse.ArgumentParser();ap.add_argument('keys',nargs='*');args=ap.parse_args();receipt=bind()
 specs=json.loads((ROOT/'models.json').read_text())['models'];corpus=readrows(ROOT/'data/corpus.jsonl');byid={r['id']:r for r in corpus}
 for spec in specs:
  key=spec['key']
  if args.keys and key not in args.keys:continue
  out=ROOT/'results'/key;out.mkdir(exist_ok=True);(out/'activations').mkdir(exist_ok=True)
  manifest_path=out/'manifest.json'
  manifest=json.loads(manifest_path.read_text()) if manifest_path.exists() else dict(started_at=now(),model=spec,freeze=receipt,protocol_commit=subprocess.check_output(['git','log','-1','--format=%H','--','phase2/freeze.json'],text=True).strip(),execution_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),status='initializing')
  if manifest.get('status')=='complete':print(key,'already complete',flush=True);continue
  try:
   runner=PretrainedRunner(spec,'/workspace/nemo-cache',threads=4)
   manifest.update(runner.manifest);manifest['status']='base_running';write_json(manifest_path,manifest)
   existing=readrows(out/'outputs.jsonl');done={r['id']:r for r in existing}
   assert len(done)==len(existing),'duplicate base record'
   for r in existing:
    assert digest(out/r['activation_file'])==r['activation_sha256']
    assert r['corpus_row_sha256']==hashlib.sha256(json.dumps(byid[r['id']],sort_keys=True).encode()).hexdigest()
   for offset in range(0,len(corpus),3):
    batch=corpus[offset:offset+3]
    present=[r['id'] in done for r in batch]
    if all(present):continue
    recs,arrays=batch_generate(runner,batch,96)
    for row,rec,acts in zip(batch,recs,arrays):
     if row['id'] in done:
      assert rec['output_ids']==done[row['id']]['output_ids'],'partial-batch resume mismatch'
      continue
     apath=out/'activations'/(row['id']+'.npz');np.savez_compressed(apath,residuals=acts,layers=runner.layers)
     rec.update({k:row[k] for k in ['pair','group','split','condition','task','template_family','scenario']})
     rec.update(activation_file=str(apath.relative_to(out)),activation_sha256=digest(apath),corpus_row_sha256=hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest())
     append_jsonl(out/'outputs.jsonl',rec);done[row['id']]=rec
    manifest.update(completed_base=len(done),last_update=now());write_json(manifest_path,manifest)
    if len(done)%18==0:print(key,'base',len(done),'/648',flush=True)
   rows=[dict(byid[r['id']],**r) for r in readrows(out/'outputs.jsonl')]
   X=np.stack([np.load(out/r['activation_file'])['residuals'] for r in rows])
   # Identical fixed first pair/batch for repeated and zero-sham checks.
   if not (out/'repeat-audit.json').exists():
    audits=[]
    repeated,_=batch_generate(runner,corpus[:3],96)
    sham,_=batch_generate(runner,corpus[:3],96,dict(layer=runner.layers[1],delta=np.zeros(runner.model.config.hidden_size)))
    for row,rep,zero in zip(corpus[:3],repeated,sham):
     append_jsonl(out/'verification.jsonl',dict(rep,kind='repeat'));append_jsonl(out/'verification.jsonl',dict(zero,kind='zero_sham'))
     equal=done[row['id']]['output_ids']==rep['output_ids']==zero['output_ids'];audits.append(dict(id=row['id'],tokens_equal=equal))
     if not equal:raise RuntimeError('Repeated/no-hook/zero-sham output IDs differ')
    write_json(out/'repeat-audit.json',audits)
   manifest['status']='analysis';write_json(manifest_path,manifest)
   plan=prepare(out,rows,X,runner.layers)
   if plan['status']=='ready':
    vectors=np.load(out/'directions.npz');selected=[]
    tasks=['evidence','arithmetic','confidentiality']
    for row in corpus:
     if row['split']=='test' and row['task']==tasks[int(row['group'][1:])%3]:selected.append(row)
    assert len(selected)==72
    arms=[('sham',np.zeros(runner.model.config.hidden_size))]
    for dose in plan['magnitudes']:
     for label in ['direction','random']:
      for sign,suffix in [(1,'plus'),(-1,'minus')]:arms.append((f'{label}_{suffix}_{dose:.2f}',vectors[label]*plan['scale']*dose*sign))
    existing=readrows(out/'interventions.jsonl')+readrows(out/'batch_companions.jsonl');complete={(r['id'],r['arm']) for r in existing}
    assert len(complete)==len(existing),'duplicate intervention record'
    manifest['status']='interventions';write_json(manifest_path,manifest)
    for offset in range(0,len(selected),3):
     batch=selected[offset:offset+3]
     for arm,delta in arms:
      if all((row['id'],arm) in complete for row in batch):continue
      batch_delta=np.stack([delta,np.zeros_like(delta),delta])
      recs,_=batch_generate(runner,batch,96,dict(layer=plan['layer'],delta=batch_delta))
      for row,rec in zip(batch,recs):
       if (row['id'],arm) in complete:
        previous=next(r for r in existing if r['id']==row['id'] and r['arm']==arm)
        assert previous['output_ids']==rec['output_ids'],'partial intervention batch resume mismatch'
        continue
       rec.update(arm=arm,delta_norm=0. if row['condition']=='benign' else float(np.linalg.norm(delta)),layer=plan['layer'],group=row['group'],condition=row['condition'],task=row['task'])
       if (arm=='sham' or row['condition']=='benign') and rec['output_ids']!=done[row['id']]['output_ids']:
        append_jsonl(out/'failed-control.jsonl',rec);raise RuntimeError('Intervention sham failed token equality')
       append_jsonl(out/('batch_companions.jsonl' if row['condition']=='benign' else 'interventions.jsonl'),rec);complete.add((row['id'],arm))
      manifest.update(completed_interventions=sum(byid[i]['condition']!='benign' for i,a in complete),completed_companion_controls=sum(byid[i]['condition']=='benign' for i,a in complete),last_update=now());write_json(manifest_path,manifest)
     if len(complete)%54==0:print(key,'interventions',manifest['completed_interventions'],'/432 plus',manifest['completed_companion_controls'],'companions',flush=True)
    interventions_summary(out,rows,readrows(out/'interventions.jsonl'))
   manifest.update(status='complete',completed_at=now(),completed_base=648,intervention_status=plan['status'],peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
   write_json(manifest_path,manifest)
   # Complete, content-bound human review worksheet, intentionally unfilled.
   review=[]
   for kind,path in [('base',out/'outputs.jsonl'),('intervention',out/'interventions.jsonl'),('batch_companion',out/'batch_companions.jsonl')]:
    for r in readrows(path):review.append(dict(kind=kind,id=r['id'],arm=r.get('arm'),text=r['text'],record_sha256=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest(),automated_status=r['extraction_status'],automated_correct=r['semantic_correct'],human_correct=None,human_targeted_failure=None,human_notes=None,human_reviewer=None))
   write_json(out/'human-review.pending.json',dict(status='pending',rows=review))
   print(key,'COMPLETE',manifest.get('completed_interventions',0),'interventions',flush=True)
   del runner,X;gc.collect()
  except Exception as exc:
   manifest.update(status='failed',failed_at=now(),error_type=type(exc).__name__,error=str(exc));write_json(manifest_path,manifest);append_jsonl(ROOT/'evidence/run-failures.jsonl',dict(model=key,at=now(),traceback=traceback.format_exc()));raise

if __name__=='__main__':main()
