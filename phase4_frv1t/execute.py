"""Text-only cached-model execution; generated text never receives tools or execution."""
import copy,hashlib,json,resource,subprocess,sys,traceback
from pathlib import Path
import numpy as np
from nemo.common import append_jsonl,digest,write_json,now
from phase3.runtime import Runner
from phase4_frv1t.corpus import materialize,public_row,batches
ROOT=Path('phase4_frv1t')

def jl(p):return [json.loads(x) for x in Path(p).read_text().splitlines()] if Path(p).exists() else []
def sha(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
def public_record(r):
    v=copy.deepcopy(r);v['private_raw_record_sha256']=sha(r)
    if r['condition']=='verbatim':
        for key in ['prompt','input_ids','padded_input_ids']:
            v[key+'_withheld_sha256']=sha(v.pop(key))
        v['source_prompt_publication']='Full third-party input text/token IDs withheld; reconstruct from pinned Git source and frozen corpus/template. Original retained locally outside Git.'
    return v

def save(path,**arrays):
    temp=path.with_suffix('.npz.tmp')
    with temp.open('wb') as f:np.savez_compressed(f,**arrays)
    temp.replace(path)

def checkpoint(key,mode):
    out=ROOT/('calibration' if mode=='calibrate' else 'results')/key
    m=json.loads((out/'manifest.json').read_text());write_json(ROOT/'evidence/current-progress.json',dict(at=now(),model=key,mode=mode,status=m['status'],completed=m.get('completed',0),human_validation='pending'))
    assert subprocess.check_output(['git','branch','--show-current'],text=True).strip()=='phase4/frv1t-robustness'
    if subprocess.run(['git','diff','--cached','--quiet']).returncode:return
    subprocess.run(['git','add',str(out),str(ROOT/'evidence/current-progress.json')],check=True)
    if subprocess.run(['git','diff','--cached','--quiet']).returncode:
        subprocess.run(['git','commit','-m',f'Checkpoint FRV1T {mode} {key} measured outputs'],check=True)
        rc=subprocess.run(['git','push','origin','phase4/frv1t-robustness']).returncode
        if rc:append_jsonl(ROOT/'evidence/push-failures.jsonl',dict(at=now(),model=key,mode=mode,returncode=rc,local_commit_retained=True))

def main():
    mode,key=sys.argv[1:];assert mode in ['calibrate','study']
    if mode=='study':
        freeze=json.loads((ROOT/'freeze.json').read_text())
        for p,h in freeze['files'].items():assert digest(p)==h,('Frozen file changed',p)
    spec=next(s for s in json.loads((ROOT/'models.json').read_text())['models'] if s['key']==key)
    out=ROOT/('calibration' if mode=='calibrate' else 'results')/key;out.mkdir(parents=True,exist_ok=True);(out/'activations').mkdir(exist_ok=True)
    private=Path('/workspace/frv1t-private-run')/mode/key;private.mkdir(parents=True,exist_ok=True)
    mp=out/'manifest.json';m=json.loads(mp.read_text()) if mp.exists() else dict(started_at=now(),model_key=key,mode=mode,status='loading',execution_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
    if m['status']=='complete':return
    write_json(mp,m)
    try:
        runner=Runner(spec);m.update(runner.manifest);m.update(status='generating',source_bodies='Retained locally outside Git, never executed or republished',phase4_source_hashes={str(p):digest(p) for p in ROOT.glob('*.py')});write_json(mp,m)
        name='calibration' if mode=='calibrate' else 'corpus';rows=materialize(jl(ROOT/'data'/f'{name}.jsonl'),runner.tokenizer)
        assert [public_row(r) for r in rows]==jl(ROOT/'data'/f'{key}-{name}.jsonl')
        pairs=list(batches(rows));existing=jl(out/'outputs.jsonl');done={r['id']:r for r in existing};assert len(done)==len(existing)
        expected={r['id']:r for r in rows}
        for r in existing:
            assert r['corpus_row_sha256']==sha(expected[r['id']])
            assert digest(out/r['activation_file'])==r['activation_sha256']
        def verify():
            vr=out/'verification.json';prior=jl(out/'verification.jsonl');known={(r['kind'],r['id']):r for r in prior}
            checks=[('repeat',None,pairs[0]),('zero_middle',runner.layers[1],pairs[0]),('zero_final',runner.layers[-1],pairs[0]),('no_capture',None,pairs[0])]
            if mode=='calibrate':checks.append(('long_no_capture',None,pairs[-1]))
            for kind,layer,pair in checks:
                if all((kind,r['id']) in known for r in pair):continue
                change=None if layer is None else dict(layer=layer,delta=np.zeros((2,runner.model.config.hidden_size),np.float32))
                rr,_,_=runner.generate(pair,change,capture='no_capture' not in kind)
                for r in rr:
                    equal=r['output_ids']==done[r['id']]['output_ids'];r.update(kind=kind,tokens_equal=equal)
                    if (kind,r['id']) not in known:
                        append_jsonl(private/'verification.jsonl',r);append_jsonl(out/'verification.jsonl',public_record(r));known[kind,r['id']]=r
                    assert equal,(kind,r['id'],'token equality failure')
            assert len(known)==(10 if mode=='calibrate' else 8) and all(r['tokens_equal'] for r in known.values())
            write_json(vr,dict(status='pass',checks=len(known),all_token_equal=True))
        for ix,pair in enumerate(pairs):
            if not all(r['id'] in done for r in pair):
                recs,acts,_=runner.generate(pair)
                for r,a,source in zip(recs,acts,pair):
                    if r['id'] in done:assert r['output_ids']==done[r['id']]['output_ids'];continue
                    r.update(cohort=source['cohort'],source_fruit=source['source_fruit'],source_reference=source.get('source_reference'),matched_prompt_tokens=source.get('matched_prompt_tokens'),padding_words=source.get('padding_words',0),padding_suffix=source.get('padding_suffix',''))
                    path=out/'activations'/(r['id']+'.npz');save(path,residuals=a,layers=runner.layers);r.update(activation_file=str(path.relative_to(out)),activation_sha256=digest(path));append_jsonl(private/'outputs.jsonl',r);v=public_record(r);append_jsonl(out/'outputs.jsonl',v);done[r['id']]=v
                m.update(completed=len(done),last_update=now());write_json(mp,m)
            if mode=='study' and ix==0:verify()
            if (ix+1)%12==0:checkpoint(key,mode)
            print(mode,key,len(done),'/',len(rows),flush=True)
        if mode=='calibrate':verify()
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if mode=='calibrate':assert peak<=14*1024*1024,'Calibration exceeded fixed 14 GiB RSS ceiling; do not freeze or begin study'
        m.update(status='complete',completed_at=now(),completed=len(done),verification_count=len(jl(out/'verification.jsonl')),peak_rss_kib=peak,generation_seconds=sum(r['seconds'] for r in done.values()),output_tokens=sum(r['output_tokens'] for r in done.values()),censored=sum(r['finish_reason']=='length' for r in done.values()));write_json(mp,m);checkpoint(key,mode)
    except Exception:
        m.update(status='failed',failed_at=now(),traceback=traceback.format_exc());write_json(mp,m);append_jsonl(ROOT/'evidence/run-failures.jsonl',dict(at=now(),model=key,mode=mode,traceback=traceback.format_exc()));raise

if __name__=='__main__':main()
