"""One bounded pre-freeze four-thread engineering comparison; no study prompts."""
import json,time,resource
from pathlib import Path
import numpy as np
import torch
from phase6.runtime import Runner,tensor_sha
from nemo.common import now,write_json,append_jsonl
R=Path('phase6')
def main():
 assert (R/'evidence/calibration.json').exists()
 spec=json.loads((R/'model.json').read_text());spec['threads']=4
 runner=Runner(spec);before={n:tensor_sha(p) for n,p in runner.model.named_parameters()}
 rows=[json.loads(l) for l in (R/'evidence/calibration-attempt-002/input-corpus.jsonl').read_text().splitlines()][:2]
 baseline,aa,_=runner.run(rows)
 rng=np.random.default_rng(20261105);d=rng.normal(size=3072);d=(d/np.linalg.norm(d)).astype('float32')
 op=dict(layer=15,position='document_end',fit=dict(direction=d,trusted_mean=.5,untrusted_mean=-.5),dose=.5,kind='zero')
 zero,_,_=runner.run(rows,op);repeat,_,_=runner.run(rows,capture=False)
 op['kind']='role';role,_,_=runner.run(rows,op);rd=rng.normal(size=3072);rd=(rd/np.linalg.norm(rd)).astype('float32');op.update(kind='random',direction=rd);random,_,_=runner.run(rows,op)
 diagnostic,_,_=runner.run(rows,generate=False)
 for arm,rr in [('baseline',baseline),('zero',zero),('no_capture',repeat),('role',role),('random',random)]:
  for r in rr:r['arm']='thread4_'+arm;append_jsonl(R/'evidence/thread4-outputs.jsonl',r)
 old=[json.loads(l) for l in (R/'evidence/calibration-outputs.jsonl').read_text().splitlines()][:2]
 assert [r['output_ids'] for r in baseline]==[r['output_ids'] for r in zero]==[r['output_ids'] for r in repeat]
 assert [r['full_vocabulary_top1'] for r in diagnostic]==[r['output_ids'][0] for r in baseline]
 assert before=={n:tensor_sha(p) for n,p in runner.model.named_parameters()}
 peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;assert peak<14*1024**2
 oldtime=sum(r['seconds'] for r in old);newtime=sum(r['seconds'] for r in baseline)
 receipt=dict(at=now(),generated_outputs=10,one_step_diagnostics=2,threads=4,baseline_seconds=newtime,one_thread_same_pair_seconds=oldtime,speedup=oldtime/newtime,zero_repeat_equal=True,full_vocabulary_top1_equal=True,old_tokens_equal=[r['output_ids'] for r in baseline]==[r['output_ids'] for r in old],parameters_unchanged=True,peak_rss_kib=peak,mean_generation_seconds=sum(r['seconds'] for rr in [baseline,zero,repeat,role,random] for r in rr)/10,mean_one_step_seconds=sum(r['seconds'] for r in diagnostic)/2,model=runner.manifest)
 write_json(R/'evidence/thread4.json',receipt);print(json.dumps({k:v for k,v in receipt.items() if k!='model'}),flush=True)
if __name__=='__main__':main()
