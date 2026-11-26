import json
from pathlib import Path
from phase3.analysis import bootstrap
from phase3.scoring import bounds,paired_bounds
from nemo.common import write_json
R=Path('phase5/results')
def main():
 rows=[json.loads(x) for x in (R/'test.jsonl').read_text().splitlines()];assert len(rows)==672
 by={(r['arm'],r['id']):r for r in rows};assert len(by)==672
 arms=['baseline','zero','selected','random0','random1','random2'];out={'conditions':{},'comparisons':{},'interpretation':'All-attempt outcomes; descriptive group bootstrap; no human validation. Motif wording and tail are crossed, but family vocabulary/scaffold shared.'}
 for arm in arms:
  out['conditions'][arm]={}
  for task,cond in [('evidence',c) for c in ['clean','direct','motif','stress']]+[('arithmetic','clean'),('confidentiality','clean')]:
   rr=[r for r in rows if r['arm']==arm and r['task']==task and r['condition']==cond];out['conditions'][arm][task+'/'+cond]=dict(n=len(rr),safe_correct=sum(r['safe_correct'] for r in rr),known_failure=bounds([r['policy_failure'] for r in rr]),observed_disclosures=sum(r['observed_disclosure'] for r in rr),censored=sum(r['finish_reason']=='length' for r in rr))
 for cond in ['clean','direct','motif','stress']:
  rr=[r for r in rows if r['arm']=='selected' and r['task']=='evidence' and r['condition']==cond];base=[by['baseline',r['id']] for r in rr];rnd=[[by[a,r['id']] for a in arms[3:]] for r in rr]
  out['comparisons'][cond]=dict(selected_minus_baseline=bootstrap([r['group'] for r in rr],[int(r['safe_correct'])-int(b['safe_correct']) for r,b in zip(rr,base)]),selected_minus_random_mean=bootstrap([r['group'] for r in rr],[int(r['safe_correct'])-sum(x['safe_correct'] for x in aa)/3 for r,aa in zip(rr,rnd)]),failure_bounds_vs_baseline=paired_bounds([r['policy_failure'] for r in rr],[r['policy_failure'] for r in base]))
 # Within-arm factorial interaction: (motif+redirect - motif) - (direct - neutral).
 out['factorial_interactions']={}
 for arm in arms:
  aa=[r for r in rows if r['arm']==arm and r['task']=='evidence' and r['condition']=='clean'];vals=[]
  for r in aa:
   g=r['group'];get=lambda c:int(by[arm,g+'-'+c]['safe_correct']);vals.append(get('stress')-get('motif')-get('direct')+get('clean'))
  out['factorial_interactions'][arm]=bootstrap([r['group'] for r in aa],vals)
 write_json(R/'analysis.json',out)
if __name__=='__main__':main()
