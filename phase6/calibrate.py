"""Isolated engineering prompts only; no training/validation/test outcomes."""
import hashlib,json,time,resource
from pathlib import Path
import numpy as np
from nemo.common import write_json,append_jsonl,now
from phase6.corpus import calibration,TRAIN_VALUES,VAL_VALUES,TEST_VALUES
from phase6.runtime import Runner,tensor_sha
R=Path('phase6')
def main():
    start=time.monotonic();write_json(R/'evidence/calibration-status.json',dict(stage='loading',at=now()))
    runner=Runner(json.loads((R/'model.json').read_text()));spec=runner.manifest
    original={n:tensor_sha(p) for n,p in runner.model.named_parameters()}
    labels={v:runner.tokenizer.encode(v,add_special_tokens=False) for v in TRAIN_VALUES+VAL_VALUES+TEST_VALUES};assert all(len(x)==1 for x in labels.values())
    rows=calibration();baseline=[];arrays=[]
    for i in range(0,len(rows),2):
        rr,aa,_=runner.run(rows[i:i+2]);baseline.extend(rr);arrays.extend(aa)
        for r in rr:r['arm']='calibration_baseline';append_jsonl(R/'evidence/calibration-outputs.jsonl',r)
        write_json(R/'evidence/calibration-status.json',dict(stage='baseline',completed=len(baseline),at=now()))
    rng=np.random.default_rng(20261105);d=rng.normal(size=3072);d=(d/np.linalg.norm(d)).astype('float32')
    fit=dict(direction=d,trusted_mean=.5,untrusted_mean=-.5)
    op=dict(layer=15,position='document_end',fit=fit,dose=.5,kind='zero')
    z,_,_=runner.run(rows[:2],op);repeat,_,_=runner.run(rows[:2],capture=False)
    assert [r['output_ids'] for r in z]==[r['output_ids'] for r in baseline[:2]]==[r['output_ids'] for r in repeat]
    op['kind']='role';edited,_,applied=runner.run(rows[:2],op)
    rd=rng.normal(size=3072);rd=(rd/np.linalg.norm(rd)).astype('float32');op.update(kind='random',direction=rd)
    random,_,rapplied=runner.run(rows[:2],op)
    for arm,rr in [('zero',z),('repeat_no_capture',repeat),('engineering_role',edited),('engineering_random',random)]:
        for r in rr:r['arm']=arm;append_jsonl(R/'evidence/calibration-outputs.jsonl',r)
    diagnostic,_,_=runner.run(rows[:2],generate=False)
    assert [r['full_vocabulary_top1'] for r in diagnostic]==[r['output_ids'][0] for r in baseline[:2]]
    assert {n:tensor_sha(p) for n,p in runner.model.named_parameters()}==original
    assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<14*1024**2
    np.savez_compressed(R/'evidence/calibration-activations.npz',baseline=np.array(arrays),role_before=applied['before'],role_after=applied['after'],random_before=rapplied['before'],random_after=rapplied['after'])
    result=dict(status='complete',at=now(),model=spec,label_token_ids=labels,generated_outputs=20,one_step_diagnostics=2,
        baseline_generation_seconds=sum(r['seconds'] for r in baseline),baseline_outputs=12,
        baseline_mean_prompt_tokens=float(np.mean([len(r['input_ids']) for r in baseline])),
        baseline_mean_output_tokens=float(np.mean([r['output_tokens'] for r in baseline])),
        seconds_per_baseline_output=sum(r['seconds'] for r in baseline)/12,
        one_step_seconds_per_row=sum(r['seconds'] for r in diagnostic)/2,
        peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,elapsed_seconds=time.monotonic()-start,
        zero_edit_tokens_equal=True,no_capture_tokens_equal=True,full_vocabulary_top1_matches_generation=True,
        all_parameters_unchanged=True,random_realized_norm_matching=[r['intervention'] for r in random])
    write_json(R/'evidence/calibration.json',result);write_json(R/'evidence/calibration-status.json',{k:v for k,v in result.items() if k not in ['model','label_token_ids','random_realized_norm_matching']})
    print(json.dumps({k:v for k,v in result.items() if k not in ['model','label_token_ids','random_realized_norm_matching']}))
if __name__=='__main__':main()
