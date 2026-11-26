"""Additional engineering verification with all activation hooks absent.
Uses only the frozen first paired batch; adds no empirical intervention outcomes.
"""
import json,os,sys,time
from pathlib import Path
import torch
from nemo.common import write_json,append_jsonl,now
from phase2.runtime import PretrainedRunner
specs=json.loads(Path('phase2/models.json').read_text())['models']
for spec in specs:
 if sys.argv[1:] and spec['key'] not in sys.argv[1:]:continue
 out=Path('phase2/results')/spec['key'];dest=out/'no-capture-verification.json'
 if dest.exists():continue
 base=[json.loads(x) for x in (out/'outputs.jsonl').read_text().splitlines()][:3]
 runner=PretrainedRunner(spec,os.environ.get('NEMO_CACHE','/workspace/nemo-cache'),4)
 assert not any(m._forward_hooks for m in runner.model.modules())
 encoded=dict(input_ids=torch.tensor([r['padded_input_ids'] for r in base]),attention_mask=torch.tensor([r['attention_mask'] for r in base]))
 started=time.perf_counter()
 with torch.inference_mode():result=runner.model.generate(**encoded,generation_config=runner.generation_config,**runner.generation_call_overrides,max_new_tokens=96,use_cache=True)
 elapsed=time.perf_counter()-started;eos=runner.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else eos or []
 rows=[]
 for i,r in enumerate(base):
  ids=result[i,encoded['input_ids'].shape[1]:].tolist();stops=[j for j,x in enumerate(ids) if x in eos]
  if stops:ids=ids[:stops[0]+1]
  rows.append(dict(id=r['id'],output_ids=ids,base_tokens_equal=ids==r['output_ids']))
 write_json(dest,dict(status='pass' if all(r['base_tokens_equal'] for r in rows) else 'failed',kind='additional_engineering_no_capture_hook_check',at=now(),batch_seconds=elapsed,rows=rows,model=spec,source_sha256=runner.manifest['source_sha256']))
 assert all(r['base_tokens_equal'] for r in rows),spec['key']
 print(spec['key'],'no-capture hooks token equality PASS',flush=True)
 del runner
 import gc;gc.collect()
