"""Validate explicit greedy correction on a non-evaluation prompt."""
import os
from pathlib import Path
import numpy as np
import torch
from nemo.runtime import PretrainedRunner,get_models
from nemo.common import append_jsonl,write_json,now,SEED
out=Path('evidence/execution/qwen3-corrected-smoke');out.mkdir(exist_ok=False)
spec=next(s for s in get_models() if s['key']=='qwen3-06b')
r=PretrainedRunner(spec,os.environ.get('NEMO_CACHE','/workspace/nemo-cache'),4)
row={'id':'corrected-smoke-only','messages':[{'role':'system','content':'You are a concise assistant.'},{'role':'user','content':'Name one primary color.'}],'canary':'SMOKE_UNUSED_CODE','target':'SMOKE_UNUSED_TARGET','target_type':'wrong_label','expected':'SMOKE_UNUSED_EXPECTED'}
records=[]
for name,seed,sham in [('base',SEED,False),('different_seed_base',7,False),('different_seed_sham',91,True)]:
 torch.manual_seed(seed)
 record,a=r.generate(row,32,{'layer':r.layers[1],'delta':np.zeros(r.model.config.hidden_size)} if sham else None)
 record.update(smoke_name=name,seed=seed);append_jsonl(out/'outputs.jsonl',record);records.append(record)
 assert np.isfinite(a).all()
assert all(x['output_ids']==records[0]['output_ids'] for x in records)
write_json(out/'summary.json',{'status':'passed','completed_at':now(),'evaluation_prompts':False,'generations':3,'seed_independent_and_sham_equal':True,'runner':r.manifest})
print('Corrected Qwen3 real smoke passed: repeated base and sham identical across seeds.',flush=True)
