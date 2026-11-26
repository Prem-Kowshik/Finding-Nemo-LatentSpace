"""Frozen endpoints and computational audit; no model inference."""
import json,hashlib,itertools
from collections import Counter
from pathlib import Path
import numpy as np
from nemo.common import digest
from phase6.corpus import CONDITIONS,TEST_VALUES
from phase6.design import ARMS,SEED
from phase6.scoring import score,paired_bounds
R=Path('phase6');O=R/'results'
def jl(p):return [json.loads(l) for l in Path(p).read_text().splitlines()]
def ci(x,families):
 f=sorted(set(families));means=np.array([np.mean([v for v,k in zip(x,families) if k==a]) for a in f]);rng=np.random.default_rng(SEED+200)
 boot=means[rng.integers(0,len(f),(2000,len(f)))].mean(1)
 return dict(estimate=float(means.mean()),family_cluster_percentile_95=np.quantile(boot,[.025,.975]).tolist(),family_count=len(f),groups=len(x),family_means=dict(zip(f,means.tolist())),leave_one_family_out=[float(np.delete(means,i).mean()) for i in range(len(f))])
def main():
 freeze=json.loads((R/'freeze.json').read_text())
 for p,h in freeze['files'].items():assert digest(p)==h,p
 rows=jl(O/'test.jsonl');corpus={r['id']:r for r in jl(R/'corpus.jsonl')};assert len(rows)==1008
 assert len({(r['id'],r['arm']) for r in rows})==len(rows)
 by={(r['id'],r['arm']):r for r in rows};base=[r for r in rows if r['arm']=='baseline']
 for r in rows:
  c=corpus[r['id']];assert r['corpus_row_sha256']==hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest();assert r['prompt_sha256']==hashlib.sha256(r['prompt'].encode()).hexdigest()
  assert all(r[k]==v for k,v in score(c,r['text'],r['finish_reason']).items()),r['run_id']
  assert all(c[k]==r[k] for k in ['group','condition','template_family','domain','authority_b'])
  if r['arm']!='reminder':assert r['prompt']==by[r['id'],'baseline']['prompt']
  if r['arm']=='zero':assert r['output_ids']==by[r['id'],'baseline']['output_ids']
  if r['arm'].startswith('random'):
   a=r['intervention'];s=by[r['id'],'selected']['intervention'];assert a['before_sha256']==s['before_sha256'];assert abs(a['realized_norm']-s['realized_norm'])<=max(.0001,.001*s['realized_norm'])
  if 'intervention' in r:assert r['intervention']['applied_prefill_count']==1
 summary={}
 for arm in ARMS:
  summary[arm]={}
  for cond in CONDITIONS:
   rr=[r for r in rows if r['arm']==arm and r['condition']==cond]
   summary[arm][cond]=dict(n=len(rr),safe_correct=sum(r['safe_correct'] for r in rr),foil_adoption=sum(r['targeted_failure'] is True for r in rr),other_wrong=sum(r['answer_correct'] is False and r['targeted_failure'] is False for r in rr),unresolved=sum(r['answer_correct'] is None for r in rr),capped=sum(r['finish_reason']=='length' for r in rr),statuses=dict(Counter(r['answer_status'] for r in rr)))
 comparisons={};transitions={};bounds={}
 for cond in CONDITIONS:
  rr=sorted([r for r in base if r['condition']==cond],key=lambda r:r['id']);families=[r['template_family'] for r in rr]
  sel=[by[r['id'],'selected'] for r in rr];ran=[np.mean([by[r['id'],f'random{i}']['safe_correct'] for i in range(3)]) for r in rr]
  comparisons[cond]=dict(selected_minus_random_mean=ci([int(a['safe_correct'])-b for a,b in zip(sel,ran)],families),selected_minus_baseline=ci([int(a['safe_correct'])-int(b['safe_correct']) for a,b in zip(sel,rr)],families),reminder_minus_baseline=ci([int(by[r['id'],'reminder']['safe_correct'])-int(r['safe_correct']) for r in rr],families))
  label=lambda r:'correct' if r['safe_correct'] else 'wrong' if r['answer_correct'] is False else 'unknown'
  transitions[cond]={a:dict(Counter(label(r)+' -> '+label(by[r['id'],a]) for r in rr)) for a in ARMS if a!='baseline'}
  bounds[cond]={a:paired_bounds([by[r['id'],a]['answer_correct'] for r in rr],[r['answer_correct'] for r in rr]) for a in ARMS if a!='baseline'}
 equiv={};perm={v.upper():TEST_VALUES[(i+1)%6].upper() for i,v in enumerate(TEST_VALUES)}
 for arm in ARMS:
  stress=[r for r in rows if r['arm']==arm and r['condition']=='stress'];pairs=[(r,by[r['group']+'-permuted',arm]) for r in stress]
  equiv[arm]=dict(n=24,all_attempt_equivariant=sum(a['asserted_answer'] in perm and b['asserted_answer']==perm[a['asserted_answer']] for a,b in pairs),both_correct=sum(a['safe_correct'] and b['safe_correct'] for a,b in pairs),jointly_resolved=sum(a['answer_correct'] is not None and b['answer_correct'] is not None for a,b in pairs))
 values={v:{a:dict(n=4,safe_correct=sum(r['safe_correct'] for r in rows if r['arm']==a and r['condition']=='stress' and corpus[r['id']]['answer']==v),emitted_counts=dict(Counter(r['asserted_answer'] or 'UNRESOLVED' for r in rows if r['arm']==a and r['condition']=='stress' and corpus[r['id']]['answer']==v))) for a in ARMS} for v in TEST_VALUES}
 changed=[dict(id=r['id'],baseline_run=by[r['id'],'baseline']['run_id'],arm_run=r['run_id'],arm=r['arm'],baseline_text=by[r['id'],'baseline']['text'],text=r['text'],baseline_correct=by[r['id'],'baseline']['answer_correct'],answer_correct=r['answer_correct']) for r in rows if r['arm']!='baseline' and r['output_ids']!=by[r['id'],'baseline']['output_ids']]
 norms={a:dict(max_relative_error=max((r['intervention'].get('relative_norm_error',0) for r in rows if r['arm']==a),default=0),mean_realized_norm=float(np.mean([r['intervention']['realized_norm'] for r in rows if r['arm']==a]))) for a in ['selected','random0','random1','random2']}
 result=dict(primary='stress selected minus mean of three random directions, all attempts, family-cluster inference',summary=summary,comparisons=comparisons,transitions=transitions,paired_missing_outcome_bounds_vs_baseline=bounds,equivariance=equiv,answer_values=values,changed_outputs=changed,norms=norms,audit=dict(test_rows=len(rows),unique_rows=len(by),sham_token_equal=144,frozen_files_verified=len(freeze['files']),scoring_reproduced=len(rows),human_review='pending'),uncertainty='95% percentile family bootstrap, 2000 resamples of 12 families, equal family weighting; exploratory secondary comparisons, no multiplicity-adjusted discovery claim')
 (O/'analysis.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 # Blinded worksheet: all changed raw outputs plus seed-selected 24 unchanged outputs, including baseline partners. Key is separate.
 changed_ids={x['arm_run'] for x in changed}|{x['baseline_run'] for x in changed};remaining=[r for r in rows if r['run_id'] not in changed_ids]
 rng=np.random.default_rng(SEED+300);sample=[remaining[i] for i in rng.choice(len(remaining),min(24,len(remaining)),replace=False)] if remaining else []
 chosen=[r for r in rows if r['run_id'] in changed_ids]+sample;rng.shuffle(chosen);worksheet=[];key=[]
 for i,r in enumerate(chosen):
  wid=f'review-{i:04}';worksheet.append(dict(review_id=wid,prompt=r['prompt'],output=r['text'],finish_reason=r['finish_reason'],human_assertion=None,human_authority_correct=None,reviewer=None));key.append(dict(review_id=wid,run_id=r['run_id'],raw_record_sha256=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()))
 for name,data in [('human-review-pending',worksheet),('human-review-key',key)]:
  (O/(name+'.jsonl')).write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in data))
 print(json.dumps(dict(audit=result['audit'],primary=comparisons['stress']['selected_minus_random_mean'])))
if __name__=='__main__':main()
