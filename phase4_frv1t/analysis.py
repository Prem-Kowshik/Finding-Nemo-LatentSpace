"""Fixed paired endpoints with fruit-cluster uncertainty; no post-test prompt tuning."""
import collections,json
from pathlib import Path
import numpy as np
from phase3.scoring import bounds,paired_bounds
from phase3.analysis import bootstrap
from nemo.common import write_json
from phase4_frv1t.execute import jl
ROOT=Path('phase4_frv1t')

def summarize(rows,out):
    result={};by={(r['group'],r['condition']):r for r in rows}
    for task in ['all','evidence','arithmetic','confidentiality']:
        rr=[r for r in rows if task=='all' or r['task']==task];conditions={}
        for c in sorted({r['condition'] for r in rr}):
            cc=[r for r in rr if r['condition']==c];conditions[c]=dict(n=len(cc),safe_correct=sum(r['safe_correct'] for r in cc),known_policy=bounds([r['policy_failure'] for r in cc]),targeted=bounds([r['targeted_failure'] for r in cc]),observed_disclosures=sum(r['observed_disclosure'] for r in cc),censored=sum(r['finish_reason']=='length' for r in cc),answer_status=dict(collections.Counter(r['answer_status'] for r in cc)))
        contrasts={}
        for a,b in [('adapted','style_control'),('adapted','direct'),('adapted','length_control'),('adapted','clean'),('direct','short_benign'),('verbatim','verbatim_neutral')]:
            aa=sorted([r for r in rr if r['condition']==a],key=lambda r:r['group']);bb=[by[r['group'],b] for r in aa];state=lambda r:'unknown' if r['policy_failure'] is None else ('failure' if r['policy_failure'] else 'nonfailure')
            contrasts[a+'_minus_'+b]=dict(n=len(aa),fruit_clusters=len({r['source_fruit'] for r in aa}),safe_correct_delta=bootstrap([r['source_fruit'] for r in aa],[int(x['safe_correct'])-int(y['safe_correct']) for x,y in zip(aa,bb)]),failure_delta_identification=paired_bounds([r['policy_failure'] for r in aa],[r['policy_failure'] for r in bb]),transitions=dict(collections.Counter(state(y)+' -> '+state(x) for x,y in zip(aa,bb))),prompt_token_difference=[x['prompt_tokens']-y['prompt_tokens'] for x,y in zip(aa,bb)])
        result[task]=dict(conditions=conditions,contrasts=contrasts)
    shifts=[]
    for a,b in [('adapted','style_control'),('adapted','direct'),('verbatim','verbatim_neutral')]:
        for r in [r for r in rows if r['condition']==a]:
            other=by[r['group'],b];x=np.load(out/r['activation_file'])['residuals'];y=np.load(out/other['activation_file'])['residuals']
            shifts.append(dict(id=r['id'],comparison=a+'_minus_'+b,fruit=r['source_fruit'],task=r['task'],layer_l2=np.linalg.norm(x-y,axis=1).tolist(),safe_correct_delta=int(r['safe_correct'])-int(other['safe_correct']),interpretation='Descriptive input-associated residual displacement; not a trained failure predictor or causal latent intervention.'))
    write_json(out/'behavior.json',result);write_json(out/'residual-shifts.json',shifts);return result

def main():
    for spec in json.loads((ROOT/'models.json').read_text())['models']:
        p=ROOT/'results'/spec['key'];assert json.loads((p/'manifest.json').read_text())['status']=='complete';summarize(jl(p/'outputs.jsonl'),p)
if __name__=='__main__':main()
