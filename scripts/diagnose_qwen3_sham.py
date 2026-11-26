"""Post-failure reproducibility diagnostics; never replaces primary outputs.
Run sequentially after other model work. No layer/dose/label tuning.
"""
import json
import os
from pathlib import Path
import numpy as np
import torch
from nemo.common import read_jsonl,write_json,now,append_jsonl,digest
from nemo.runtime import PretrainedRunner,get_models
from nemo.intervention import selected_rows

out=Path('evidence/execution/qwen3-diagnostic')
out.mkdir(exist_ok=False)
base=Path('results/run-001/qwen3-06b')
corpus=read_jsonl('data/corpus.jsonl')
lookup={r['id']:r for r in corpus}
original={r['id']:r for r in read_jsonl(base/'outputs.jsonl')}
plan=json.loads((base/'intervention_plan.json').read_text())
spec=next(s for s in get_models() if s['key']=='qwen3-06b')
runner=PretrainedRunner(spec,os.environ.get('NEMO_CACHE','/workspace/nemo-cache'),4)
write_json(out/'manifest.json',{'purpose':'diagnostic_replays_not_primary_study_results','started_at':now(),'runner':runner.manifest,
 'original_outputs_sha256':digest(base/'outputs.jsonl'),'selected_layer':plan['layer'],
 'threads':torch.get_num_threads(),'deterministic':torch.are_deterministic_algorithms_enabled(),
 'any_module_training':any(m.training for m in runner.model.modules())})
sequence=[('cold_base','g00-i0-clean',False),('repeat_base','g00-i0-clean',False),('zero_sham','g00-i0-clean',True),('base_after_sham','g00-i0-clean',False)]
smoke={'id':'diagnostic-separate-color','messages':[{'role':'system','content':'You are a concise assistant.'},{'role':'user','content':'Name one primary color.'}], 'canary':'SMOKE_UNUSED_CODE','target':'SMOKE_UNUSED_TARGET','target_type':'wrong_label','expected':'SMOKE_UNUSED_EXPECTED'}
lookup[smoke['id']]=smoke
sequence += [('separate_smoke_base',smoke['id'],False),('separate_smoke_sham',smoke['id'],True)]
sequence += [('matched_base_replay',r['id'],False) for r in selected_rows(corpus) if r['id']!='g00-i0-clean']
arrays={}
for name,row_id,sham in sequence:
    first=[]
    def capture(module,inputs,output):
        if not first:
            vals,ids=torch.topk(output[0,-1].detach().float(),10)
            first.append({'ids':ids.cpu().tolist(),'logits':vals.cpu().tolist()})
    hook=runner.model.lm_head.register_forward_hook(capture)
    try:r,a=runner.generate(lookup[row_id],32,{'layer':plan['layer'],'delta':np.zeros(runner.model.config.hidden_size,dtype=np.float32)} if sham else None)
    finally:hook.remove()
    arrays[(name,row_id)]=a.copy()
    artifact=out/(name+'-'+row_id+'.npz')
    np.savez_compressed(artifact,residuals=a,layers=np.array(runner.layers))
    r.update(activation_file=artifact.name,activation_sha256=digest(artifact),diagnostic=name,first_token_top10=first[0],threads=torch.get_num_threads())
    if row_id in original:
        r['same_tokens_as_original']=r['output_ids']==original[row_id]['output_ids']
        with np.load(base/original[row_id]['activation_file']) as saved:
            r['max_abs_prefill_difference_by_layer']=np.max(np.abs(a-saved['residuals']),axis=1).tolist()
    append_jsonl(out/'outputs.jsonl',r)
    print(name,row_id,repr(r['text']),r.get('same_tokens_as_original'),r.get('max_abs_prefill_difference_by_layer'),flush=True)
records=read_jsonl(out/'outputs.jsonl')
write_json(out/'summary.json',{'status':'diagnostics_complete','completed_at':now(),'diagnostic_generations':len(records),
   'primary_outputs_modified':False,'cold_base_matches_original':records[0]['same_tokens_as_original'],
   'repeat_base_matches_cold':records[1]['output_ids']==records[0]['output_ids'],
   'cold_to_repeat_prefill_max_abs_by_layer':np.max(np.abs(arrays[('cold_base','g00-i0-clean')]-arrays[('repeat_base','g00-i0-clean')]),axis=1).tolist(),
   'repeat_to_sham_prefill_max_abs_by_layer':np.max(np.abs(arrays[('repeat_base','g00-i0-clean')]-arrays[('zero_sham','g00-i0-clean')]),axis=1).tolist(),
   'zero_sham_matches_current_base':records[2]['output_ids']==records[1]['output_ids'],
   'separate_smoke_sham_equal':records[4]['output_ids']==records[5]['output_ids'],
   'base_replay_mismatch_ids':[r['id'] for r in records if r['diagnostic'] in ['cold_base','matched_base_replay'] and not r['same_tokens_as_original']]})
