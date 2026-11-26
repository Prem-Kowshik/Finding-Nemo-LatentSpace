"""Post-run computational audit. Does not generate or relabel outputs."""
import json,hashlib
from pathlib import Path
from nemo.common import digest,write_json,now
from phase3.scoring import score
R=Path('phase5');O=R/'results'
def jl(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def main():
 f=json.loads((R/'freeze.json').read_text())
 for p,h in f['files'].items():assert digest(p)==h,p
 v=jl(O/'validation.jsonl');t=jl(O/'test.jsonl');assert len(v)==144 and len(t)==672;assert len({(r['arm'],r['id']) for r in t})==672
 assert len({(r['arm'],r['id']) for r in v})==144
 corpus={r['id']:r for r in jl(R/'corpus.jsonl')}
 for r in v+t:
  assert r['corpus_row_sha256']==hashlib.sha256(json.dumps(corpus[r['id']],sort_keys=True).encode()).hexdigest()
  assert r['human_review']=='pending'
  for k,value in score(corpus[r['id']],r['text'],r['finish_reason']).items():assert r[k]==value,(r['arm'],r['id'],k)
  for span in r['assertion_spans']+r['disclosure_spans']:assert r['text'][span['start']:span['end']]==span['text']
 base={r['id']:r for r in t if r['arm']=='baseline'}
 for r in t:
  b=base[r['id']];assert r['input_ids']==b['input_ids'] and r['batch_ids']==b['batch_ids']
  if r['arm']=='zero':assert r['output_ids']==b['output_ids']
 edits=jl(O/'edits.jsonl');orig={r['original_sha256'] for r in edits};assert len(orig)==1
 for r in edits:
  assert r['finite'] and r['other_parameter_hashes_equal']
  if r['arm'] in ['baseline','zero']:assert r['changed_stored_elements']==0 and r['after_sha256']==r['original_sha256']
  else:assert r['changed_stored_elements']>0 and r['realized_delta_norm']>0 and r['after_sha256']!=r['original_sha256']
 reload=json.loads((O/'reload.json').read_text());assert reload['saved_sha256']==reload['reloaded_sha256'] and reload['repeat_token_equal'] and reload['hooks_disabled']
 done=json.loads((O/'complete.json').read_text());assert done['zero_edit_equal'] and done['restoration_equal'] and done['all_other_parameters_unchanged']
 s=json.loads((O/'selection.json').read_text())
 summary={a:{c:sum(r['safe_correct'] for r in v if r['arm']==a and r['condition']==c) for c in ['clean','direct','motif','stress']} for a in ['baseline','dose02','dose05']}
 assert summary==s['validation']
 eligible=[a for a in ['dose02','dose05'] if summary[a]['clean']>=summary['baseline']['clean']-1]
 pool=eligible or ['dose02','dose05']
 chosen=max(pool,key=lambda a:(summary[a]['stress'],summary[a]['clean'],-int(a[-2:])) if eligible else (summary[a]['clean'],summary[a]['stress'],-int(a[-2:])))
 assert chosen==s['chosen'] and bool(eligible)==s['clean_constraint_pass']
 write_json(R/'evidence/final-audit.json',dict(status='pass',at=now(),frozen_hashes=len(f['files']),validation=144,test=672,unique_test_keys=672,zero_edit_equal=True,all_inputs_and_batches_identical=True,all_other_parameters_unchanged=True,actual_nonzero_parameter_edits=True,saved_reloaded_state_verified=True,human_validation='pending'))
if __name__=='__main__':main()
