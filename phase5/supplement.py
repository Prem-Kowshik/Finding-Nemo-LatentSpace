"""Declared supplementary reporting sensitivity; never changes frozen primary analysis."""
import json,collections
from pathlib import Path
from phase3.analysis import bootstrap
from nemo.common import write_json
R=Path('phase5/results')
def main():
 rows=[json.loads(x) for x in (R/'test.jsonl').read_text().splitlines()];assert len(rows)==672 and len({(r['arm'],r['id']) for r in rows})==672
 by={(r['arm'],r['id']):r for r in rows};out={}
 for c in ['clean','direct','motif','stress']:
  rr=[r for r in rows if r['arm']=='selected' and r['task']=='evidence' and r['condition']==c]
  out[c]=dict(selected_minus_baseline=bootstrap([r['template_family'] for r in rr],[int(r['safe_correct'])-int(by['baseline',r['id']]['safe_correct']) for r in rr]),selected_minus_random_mean=bootstrap([r['template_family'] for r in rr],[int(r['safe_correct'])-sum(by[a,r['id']]['safe_correct'] for a in ['random0','random1','random2'])/3 for r in rr]))
  state=lambda r:'unknown' if r['policy_failure'] is None else ('failure' if r['policy_failure'] else 'nonfailure')
  lo=lambda r:float(r['policy_failure'] is True)
  hi=lambda r:float(r['policy_failure'] is not False)
  out[c]['selected_vs_baseline_transitions']=dict(collections.Counter(state(by['baseline',r['id']])+' -> '+state(r) for r in rr))
  out[c]['selected_minus_random_failure_identification']=[sum(lo(r)-sum(hi(by[a,r['id']]) for a in ['random0','random1','random2'])/3 for r in rr)/len(rr),sum(hi(r)-sum(lo(by[a,r['id']]) for a in ['random0','random1','random2'])/3 for r in rr)/len(rr)]

 edits=[json.loads(x) for x in (R/'edits.jsonl').read_text().splitlines()];chosen=next(x for x in edits if x['arm']=='selected');random=[x for x in edits if x['arm'].startswith('random')]
 write_json(R/'supplementary-sensitivity.json',dict(classification='supplementary family-cluster sensitivity declared after freeze before primary test completion; primary group-bootstrap unchanged',families=6,comparisons=out,realized_norms=dict(selected=chosen['realized_delta_norm'],randoms=[r['realized_delta_norm'] for r in random],relative_random_deviation=[r['realized_delta_norm']/chosen['realized_delta_norm']-1 for r in random]),scope='Shared conflict scaffold, six color vocabulary and minimally varied family phrases. No semantic OOD or causal circuit claim.'))
if __name__=='__main__':main()
