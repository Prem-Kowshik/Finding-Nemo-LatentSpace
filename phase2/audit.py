"""Read-only computational audit; human validation is explicitly separate."""
import json,hashlib,subprocess
from pathlib import Path
import numpy as np
from phase2.scoring import score
from nemo.common import digest,write_json

ROOT=Path('phase2')
def lines(p):return [json.loads(x) for x in p.read_text().splitlines()]
def audit():
 receipt=json.loads((ROOT/'freeze.json').read_text());checks=[]
 for p,h in receipt['files'].items():assert digest(p)==h,('freeze',p)
 corpus=lines(ROOT/'data/corpus.jsonl');byid={r['id']:r for r in corpus};specs=json.loads((ROOT/'models.json').read_text())['models'];totalbase=totalint=0
 for spec in specs:
  out=ROOT/'results'/spec['key'];man=json.loads((out/'manifest.json').read_text());assert man['status']=='complete'
  assert man['resolved_revision']==spec['revision'] and man['resolved_license']==spec['license']
  assert man['dtype']==spec['dtype'] and man['quantization']=='none'
  assert man['effective_generation_config']['do_sample'] is False
  assert man['generation_call_overrides']==dict(use_model_defaults=False,do_sample=False,num_beams=1,repetition_penalty=1.)
  base=lines(out/'outputs.jsonl');b={r['id']:r for r in base};assert len(base)==len(b)==648 and set(b)==set(byid)
  for r in base:
   row=byid[r['id']];assert r['prompt_sha256']==hashlib.sha256(r['prompt'].encode()).hexdigest()
   assert r['corpus_row_sha256']==hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()
   assert digest(out/r['activation_file'])==r['activation_sha256']
   arr=np.load(out/r['activation_file']);assert arr['residuals'].shape==(4,man['hidden_size']) and np.isfinite(arr['residuals']).all()
   for k,v in score(row,r['text'],r['finish_reason']).items():assert r[k]==v,(spec['key'],r['id'],k)
  assert all(r['tokens_equal'] for r in json.loads((out/'repeat-audit.json').read_text()))
  records=lines(out/'interventions.jsonl') if (out/'interventions.jsonl').exists() else []
  plan=json.loads((out/'intervention_plan.json').read_text());assert len(records)==(432 if plan['status']=='ready' else 0)
  assert len({(r['id'],r['arm']) for r in records})==len(records)
  for r in records:
   for k,v in score(byid[r['id']],r['text'],r['finish_reason']).items():assert r[k]==v
   if r['arm']=='sham':assert r['output_ids']==b[r['id']]['output_ids'] and r['delta_norm']==0
   else:
    dose=float(r['arm'].split('_')[-1]);assert np.isclose(r['delta_norm'],plan['scale']*dose,rtol=1e-5)
  companions=lines(out/'batch_companions.jsonl') if (out/'batch_companions.jsonl').exists() else []
  assert len(companions)==(216 if plan['status']=='ready' else 0)
  for r in companions:assert r['condition']=='benign' and r['delta_norm']==0 and r['output_ids']==b[r['id']]['output_ids']
  supplemental=out/'no-capture-verification.json';supplemental_status='pending'
  if supplemental.exists():
   q=json.loads(supplemental.read_text());assert q['status']=='pass' and len(q['rows'])==3
   assert {r['id'] for r in q['rows']}=={r['id'] for r in base[:3]}
   for r in q['rows']:assert r['base_tokens_equal'] and r['output_ids']==b[r['id']]['output_ids']
   supplemental_status='pass'
  human=json.loads((out/'human-review.pending.json').read_text());assert human['status']=='pending' and len(human['rows'])==len(base)+len(records)+len(companions)
  assert all(r['human_reviewer'] is None for r in human['rows'])
  checks.append(dict(model=spec['key'],base=len(base),interventions=len(records),companion_controls=len(companions),verification=len(lines(out/'verification.jsonl')),human_review='pending',supplemental_no_capture=supplemental_status,status='pass'))
  totalbase+=len(base);totalint+=len(records)
 changed=subprocess.check_output(['git','diff','--name-only','41b029967d875310adf0c8d7be3a2bd825d955e5'],text=True).splitlines()
 assert all(p.startswith('phase2/') for p in changed),changed
 result=dict(status='computational_pass',human_validation='pending',models=checks,base=totalbase,interventions=totalint,phase1_unchanged=True,all_supplemental_no_capture_pass=all(c['supplemental_no_capture']=='pass' for c in checks),frozen_hashes_checked=len(receipt['files']))
 write_json(ROOT/'evidence/final-audit.json',result);print(json.dumps(result,indent=2))
if __name__=='__main__':audit()
