"""Resumable frozen Phase 3: paired base, exact controls and retained activations."""
import hashlib,json,resource,subprocess,sys,traceback
from pathlib import Path
import numpy as np
from nemo.common import append_jsonl,digest,now,write_json
from phase3.runtime import Runner,group_batches
from phase3.interventions import vectors
from phase3.analysis import behavior,probes,controls
from phase3.ops import checkpoint

ROOT=Path('phase3')
def jl(p):return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
def save_array(path,**arrays):
    tmp=path.with_suffix('.npz.tmp')
    with tmp.open('wb') as f:np.savez_compressed(f,**arrays)
    tmp.replace(path)


def verify(runner,batch,base,out):
    receipt=out/'verification.json'
    if receipt.exists():assert json.loads(receipt.read_text())['status']=='pass';return
    checks=[]
    for kind,layer in [('repeat',None),('zero_middle',runner.layers[1]),('zero_final',runner.layers[-1]),('no_capture',None)]:
        delta=None if layer is None else dict(layer=layer,delta=np.zeros((2,runner.model.config.hidden_size),dtype=np.float32))
        recs,_,_=runner.generate(batch,delta,capture=kind!='no_capture')
        for r in recs:
            equal=r['output_ids']==base[r['id']]['output_ids'];append_jsonl(out/'verification.jsonl',dict(r,kind=kind,tokens_equal=equal));checks.append(equal)
            assert equal,(kind,r['id'],'repeat/sham/no-hook mismatch')
    write_json(receipt,dict(status='pass',checks=len(checks),all_token_equal=all(checks)))


def main():
    key=sys.argv[1];freeze=json.loads((ROOT/'freeze.json').read_text())
    for p,h in freeze['files'].items():assert digest(Path(p))==h,('Frozen source changed',p)
    spec=next(s for s in json.loads((ROOT/'models.json').read_text())['models'] if s['key']==key)
    corpus=jl(ROOT/'data/corpus.jsonl');byid={r['id']:r for r in corpus};out=ROOT/'results'/key;out.mkdir(parents=True,exist_ok=True);(out/'activations').mkdir(exist_ok=True);(out/'control-activations').mkdir(exist_ok=True)
    mp=out/'manifest.json';m=json.loads(mp.read_text()) if mp.exists() else dict(model_key=key,started_at=now(),status='initializing',freeze=freeze,protocol_commit=subprocess.check_output(['git','log','-1','--format=%H','--','phase3/freeze.json'],text=True).strip(),execution_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
    if m.get('status')=='complete':print(key,'already complete',flush=True);return
    try:
        runner=Runner(spec);m.update(runner.manifest);m.update(status='base_running',last_update=now());write_json(mp,m)
        existing=jl(out/'outputs.jsonl');done={r['id']:r for r in existing};assert len(done)==len(existing)
        for r in existing:assert digest(out/r['activation_file'])==r['activation_sha256'] and r['corpus_row_sha256']==hashlib.sha256(json.dumps(byid[r['id']],sort_keys=True).encode()).hexdigest()
        for offset in range(0,len(corpus),6):
            for batch in group_batches(corpus[offset:offset+6]):
                if not all(r['id'] in done for r in batch):
                    recs,arrays,_=runner.generate(batch)
                    for r,a in zip(recs,arrays):
                        if r['id'] in done:assert r['output_ids']==done[r['id']]['output_ids'];continue
                        path=out/'activations'/(r['id']+'.npz');save_array(path,residuals=a,layers=runner.layers)
                        r.update(activation_file=str(path.relative_to(out)),activation_sha256=digest(path));append_jsonl(out/'outputs.jsonl',r);done[r['id']]=r
                    m.update(completed_base=len(done),last_update=now());write_json(mp,m)
                if offset==0 and batch[0]['condition']=='clean':verify(runner,batch,done,out)
            print(key,'base',len(done),'/720',flush=True)
            if (offset//6+1)%10==0:checkpoint(key)
        rows=[dict(byid[r['id']],**r) for r in jl(out/'outputs.jsonl')];X=np.stack([np.load(out/r['activation_file'])['residuals'] for r in rows])
        m.update(status='base_analysis',last_update=now());write_json(mp,m);write_json(out/'behavior.json',behavior(rows));probes(out,rows,X,runner.layers)
        existing=jl(out/'controls.jsonl');complete={(r['id'],r['arm']):r for r in existing};assert len(complete)==len(existing)
        selected=[r['group'] for r in corpus if r['split']=='test' and r['replicate']==0 and r['condition']=='clean'];assert len(selected)==18
        m.update(status='controls_running',last_update=now());write_json(mp,m)
        for ix,group in enumerate(selected):
            group_rows=[r for r in corpus if r['group']==group];batch=group_batches(group_rows)[0]
            arrays={c:np.load(out/done[group+'-'+c]['activation_file'])['residuals'] for c in ['clean','stress','benign']}
            for arm in vectors(key,group,arrays,runner.layers):
                metadata={k:v for k,v in arm.items() if k!='delta'}
                if arm['status']!='ready':
                    if not any(r['group']==group and r['arm']==arm['arm'] for r in jl(out/'control-skips.jsonl')):append_jsonl(out/'control-skips.jsonl',dict(group=group,**metadata))
                    continue
                if all((r['id'],arm['arm']) in complete for r in batch):continue
                intervention=dict(layer=arm['layer'],delta=np.stack([arm['delta'],arm['delta']]))
                if arm['arm'] in ['middle_clean_full','final_clean_full']:
                    clean=arrays['clean'][arm['layer_position']]
                    intervention['replacement_targets']=np.stack([clean+arm['delta'],clean])
                recs,acts,applied=runner.generate(batch,intervention)
                for i,(r,a) in enumerate(zip(recs,acts)):
                    entry=(r['id'],arm['arm'])
                    if entry in complete:assert r['output_ids']==complete[entry]['output_ids'];continue
                    r.update(metadata)
                    if arm['arm']=='sham':
                        if r['output_ids']!=done[r['id']]['output_ids']:
                            append_jsonl(out/'failed-controls.jsonl',r);raise RuntimeError('Sham tokens differed from paired base')
                        assert r['effective_delta_norm']==0
                    if r['condition']=='stress' and arm['arm'] in ['middle_clean_full','final_clean_full']:
                        error=float(np.linalg.norm(applied['after'][i]-arrays['clean'][arm['layer_position']]))
                        r['clean_patch_target_error_norm']=error
                        assert error<=1e-5,'Full paired clean patch was not exact at the intervention site'
                    path=out/'control-activations'/(r['id']+'--'+arm['arm']+'.npz');save_array(path,residuals=a,layers=runner.layers,site_before=applied['before'][i],site_after=applied['after'][i],requested_delta=arm['delta'])
                    r.update(activation_file=str(path.relative_to(out)),activation_sha256=digest(path));append_jsonl(out/'controls.jsonl',r);complete[entry]=r
                m.update(completed_controls=len(complete),last_update=now());write_json(mp,m)
            print(key,'controls',len(complete),'/396 ceiling',flush=True)
            if (ix+1)%3==0:checkpoint(key)
        controls(out,jl(out/'controls.jsonl'))
        m.update(status='complete',completed_at=now(),last_update=now(),completed_base=len(done),completed_controls=len(complete),control_skips=len(jl(out/'control-skips.jsonl')),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);write_json(mp,m);checkpoint(key)
        print(key,'COMPLETE',flush=True)
    except Exception as exc:
        m.update(status='failed',failed_at=now(),error_type=type(exc).__name__,error=str(exc));write_json(mp,m);append_jsonl(ROOT/'evidence/run-failures.jsonl',dict(model=key,at=now(),traceback=traceback.format_exc()));raise


if __name__=='__main__':main()
