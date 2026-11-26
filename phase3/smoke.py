"""Separate calibration/resource measurements; never reads evaluation outcomes."""
import json,resource,sys,time,traceback
from pathlib import Path
import numpy as np
from nemo.common import write_json,append_jsonl,now,digest
from phase3.runtime import Runner,group_batches


def main():
    key=sys.argv[1];spec=next(s for s in json.loads(Path('phase3/models.json').read_text())['models'] if s['key']==key)
    out=Path('phase3/evidence/calibration')/key;out.mkdir(parents=True,exist_ok=False)
    started=time.perf_counter();record=dict(model=key,started_at=now(),classification='calibration_only_excluded_from_evaluation')
    try:
        runner=Runner(spec);record.update(runner.manifest);write_json(out/'manifest.json',record)
        corpus=[json.loads(x) for x in Path('phase3/data/calibration.jsonl').read_text().splitlines()];base=[]
        for offset in range(0,len(corpus),6):
            for batch in group_batches(corpus[offset:offset+6]):
                recs,acts,_=runner.generate(batch)
                for r,a in zip(recs,acts):append_jsonl(out/'outputs.jsonl',r);np.savez_compressed(out/(r['id']+'.npz'),residuals=a,layers=runner.layers)
                base+=recs;print(key,'calibration',len(base),'/18',flush=True)
        first=group_batches(corpus[:6])[0];original={r['id']:r['output_ids'] for r in base};checks=[]
        for kind,layer in [('repeat',None),('zero_middle',runner.layers[1]),('zero_final',runner.layers[-1]),('no_capture',None)]:
            intervention=None if layer is None else dict(layer=layer,delta=np.zeros((2,runner.model.config.hidden_size),dtype=np.float32))
            recs,_,_=runner.generate(first,intervention,capture=kind!='no_capture')
            for r in recs:
                equal=r['output_ids']==original[r['id']];append_jsonl(out/'verification.jsonl',dict(r,kind=kind,tokens_equal=equal));checks.append(equal)
                assert equal,(kind,r['id'],'effective generation or hook equality failed')
        source=np.stack([np.load(out/(r['id']+'.npz'))['residuals'] for r in first])
        patch_checks=[]
        for li in [1,len(runner.layers)-1]:
            delta=source[0,li]-source[1,li]
            intervention=dict(layer=runner.layers[li],delta=np.stack([delta,delta]),replacement_targets=np.stack([source[0,li]+delta,source[0,li]]))
            recs,_,applied=runner.generate(first,intervention)
            exact=np.array_equal(applied['after'][1],source[0,li]);patch_checks.append(exact)
            for r in recs:append_jsonl(out/'patch-verification.jsonl',dict(r,stress_target_exact=exact))
            np.savez_compressed(out/f'patch-layer-{runner.layers[li]}.npz',**applied,requested_delta=delta)
            assert exact,'Full clean patch did not restore the retained clean residual'
        total=sum(r['seconds'] for r in base)
        record.update(status='pass',completed_at=now(),base=18,verification=8,nonzero_patch_verification=4,all_patch_targets_exact=all(patch_checks),all_token_equal=all(checks),generation_seconds=total,output_tokens=sum(r['output_tokens'] for r in base),censored=sum(r['finish_reason']=='length' for r in base),base_projection_hours=total/18*720/3600,controls_projection_hours=total/18*396/3600,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,wall_seconds=time.perf_counter()-started)
        write_json(out/'manifest.json',record);print(json.dumps({k:record[k] for k in ['status','base','verification','generation_seconds','output_tokens','censored','base_projection_hours','controls_projection_hours','peak_rss_kib']}),flush=True)
    except Exception:
        record.update(status='failed',traceback=traceback.format_exc(),failed_at=now());write_json(out/'manifest.json',record);raise


if __name__=='__main__':main()
