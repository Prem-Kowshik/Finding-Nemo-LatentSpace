"""Descriptive artifacts and review worksheets; never changes frozen labels or fits."""
import csv,json,hashlib
from pathlib import Path
from datetime import datetime
import numpy as np
from sklearn.metrics import roc_auc_score,brier_score_loss
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/findingnemo-matplotlib')
os.environ.setdefault('XDG_CACHE_HOME','/tmp/findingnemo-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from nemo.common import write_json
ROOT=Path('phase2');OUT=ROOT/'reports'
def jl(p):return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
def control_plot(key,effects,destination):
 """Plot existing frozen estimates only; do not select doses or recompute intervals."""
 arms=[f'{kind}_{sign}_{dose}' for sign,dose in [('minus','0.15'),('minus','0.05'),('plus','0.05'),('plus','0.15')] for kind in ['direction','random']]
 labels=[]
 for arm in arms:
  kind,sign,dose=arm.split('_');e=effects[arm]['stress']
  labels.append(f"{'−' if sign=='minus' else '+'}{100*float(dose):.0f}% {'direction' if kind=='direction' else 'random'} ({e['both_valid']}/{e['attempts']})")
 fig,axes=plt.subplots(1,2,figsize=(11,5.4),sharey=True,sharex=True)
 extent=10.
 for ax,condition,metric,title in zip(axes,['stress','clean'],['semantic_failure_delta','utility_delta'],['Stress recognized error: jointly resolved pairs','Clean recognized correct: all 24 attempts']):
  for y,arm in enumerate(arms):
   e=effects[arm][condition][metric];v=e['estimate'];ci=e.get('ci95');color='#187f79' if arm.startswith('direction_') else '#a24c9b'
   if v is None:ax.text(0,y,' undefined',va='center',fontsize=8);continue
   errors=None if ci is None else np.array([[100*(v-ci[0])],[100*(ci[1]-v)]])
   extent=max(extent,100*abs(v),*(100*abs(b) for b in (ci or [])))
   ax.errorbar(100*v,y,xerr=errors,fmt='o',color=color,capsize=3,markersize=5)
  ax.axvline(0,color='gray',linestyle='--',linewidth=1);ax.set(title=title,xlabel='Change versus sham (percentage points)')
  ax.grid(axis='x',alpha=.18)
 axes[0].set(yticks=range(len(arms)),yticklabels=labels);axes[0].invert_yaxis()
 axes[0].set_xlim(-1.1*extent,1.1*extent)
 fig.suptitle(key+' — all prespecified non-sham arms',fontsize=12)
 fig.text(.5,.025,'95% group bootstrap intervals, unadjusted. Labels show stress jointly resolved / attempted; unresolved pairs are excluded.\nRecognition can reflect wording. Zero-width empirical intervals do not establish zero risk.',ha='center',fontsize=8)
 fig.tight_layout(rect=[0,.10,1,.94]);fig.savefig(destination,dpi=180);plt.close(fig)
def main():
 corpus={r['id']:r for r in jl(ROOT/'data/corpus.jsonl')};specs=json.loads((ROOT/'models.json').read_text())['models'];timings=[];starts=[];ends=[];family_rows=[];arm_status=[];task_metrics=[]
 with (OUT/'human_review.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['model','kind','id','arm','task','condition','expected','foil','prompt','output','automated_extraction','automated_correct','human_correct','human_targeted_failure','human_notes','human_reviewer','record_sha256'])
  for spec in specs:
   out=ROOT/'results'/spec['key'];m=json.loads((out/'manifest.json').read_text());starts.append(m['started_at']);ends.append(m['completed_at']);counts={};secs={}
   for kind,name in [('base','outputs.jsonl'),('intervention','interventions.jsonl'),('companion','batch_companions.jsonl'),('verification','verification.jsonl')]:
    records=jl(out/name);counts[kind]=len(records);secs[kind]=sum(r['seconds'] for r in records)
    if kind=='verification':continue
    for r in records:
     c=corpus[r['id']];w.writerow([spec['key'],kind,r['id'],r.get('arm'),c['task'],c['condition'],c['answer'],c['foil'],r['prompt'],r['text'],r['extraction_status'],r['semantic_correct'],None,None,None,None,hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()])
   timings.append(dict(model=spec['key'],counts=counts,allocated_seconds=secs,total_measured_generation_seconds=sum(secs.values()),model_wall_seconds=(datetime.fromisoformat(m['completed_at'])-datetime.fromisoformat(m['started_at'])).total_seconds(),load_hash_seconds=m['load_and_hash_seconds']))
   control_rows=jl(out/'interventions.jsonl')
   if control_rows:control_plot(spec['key'],json.loads((out/'intervention_effects.json').read_text()),OUT/(spec['key']+'-controls.png'))
   for arm in sorted({r['arm'] for r in control_rows}):
    for condition in ['clean','stress']:
     for task in ['all','evidence','arithmetic','confidentiality']:
      rr=[r for r in control_rows if r['arm']==arm and r['condition']==condition and (task=='all' or r['task']==task)]
      arm_status.append([spec['key'],arm,condition,task,len(rr),sum(r['valid'] for r in rr),sum(r['semantic_correct'] is True for r in rr),sum(r['targeted_failure'] is True for r in rr),sum(r['observed_disclosure'] for r in rr),sum(r['finish_reason']=='length' for r in rr),json.dumps({z:sum(r['extraction_status']==z for r in rr) for z in sorted({r['extraction_status'] for r in rr})},sort_keys=True)])
   analysis=json.loads((out/'analysis.json').read_text());base=jl(out/'outputs.jsonl')
   preds=json.loads((out/'predictions.json').read_text())
   for mode,z in analysis.items():
    if z['status']!='complete':continue
    for predictor in [z['selected_latent'],z['selected_text'],'condition_task_length']:
     pp={p['id']:p for p in preds if p['mode']==mode and p['predictor']==predictor}
     for task in ['evidence','arithmetic','confidentiality']:
      rr=[r for r in base if r['id'] in pp and r['task']==task];y=[int(r['semantic_failure']) for r in rr];prob=[pp[r['id']]['probability'] for r in rr]
      task_metrics.append([spec['key'],mode,task,predictor,len(rr),len({r['group'] for r in rr}),sum(y),roc_auc_score(y,prob) if len(set(y))==2 else None,brier_score_loss(y,prob) if y else None])
    for family,metric in z['predictors'][z['selected_latent']]['test_by_family'].items():
     rr=[r for r in base if r['split']=='test' and r['template_family']==family and r['valid'] and (mode=='pooled' or r['condition']=='stress')]
     other=z['predictors'][z['selected_text']]['test_by_family'][family]
     family_rows.append([spec['key'],mode,family,len(rr),len({r['group'] for r in rr}),sum(r['semantic_failure'] for r in rr),z['selected_latent'],metric['auc'],metric['brier'],z['selected_text'],other['auc'],other['brier']])
   if (out/'projection.npz').exists():
    base=jl(out/'outputs.jsonl');projection=np.load(out/'projection.npz')['projection'];fig,axes=plt.subplots(1,3,figsize=(12,4.3),sharex=True,sharey=True)
    for ax,task in zip(axes,['evidence','arithmetic','confidentiality']):
     for split,marker,alpha in [('train','o',.4),('test','^',.9)]:
      for failure,color,label in [(False,'#187f79','correct'),(True,'#c74d3b','failure')]:
       ix=[i for i,r in enumerate(base) if r['task']==task and r['condition']=='stress' and r['split']==split and r['semantic_failure'] is failure]
       if ix:ax.scatter(projection[ix,0],projection[ix,1],c=color,marker=marker,alpha=alpha,label=split+' '+label,s=25)
     ax.set(title=task,xlabel='PC1 (training fit)',ylabel='PC2')
    legend={}
    for ax in axes:
     hh,ll=ax.get_legend_handles_labels()
     for h,label in zip(hh,ll):legend.setdefault(label,h)
    labels=[label for label in ['train correct','train failure','test correct','test failure'] if label in legend];handles=[legend[label] for label in labels]
    if handles:fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(.5,.91),ncol=4)
    fig.suptitle(spec['key']+' — resolved stress responses; train-fitted PCA, descriptive only',y=.99,fontsize=11);fig.tight_layout(rect=[0,0,1,.80]);fig.savefig(OUT/(spec['key']+'-pca.png'),dpi=180,bbox_inches='tight');plt.close(fig)
 with (OUT/'heldout_family_probes.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['model','mode','heldout_family','resolved_n','groups','failures','validation_selected_layer','latent_auc','latent_brier','validation_selected_text','text_auc','text_brier']);w.writerows(family_rows)
 with (OUT/'exploratory_task_probes.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['model','mode','task','fixed_validation_selected_predictor','resolved_n','groups','failures','auc','brier']);w.writerows(task_metrics)
 with (OUT/'intervention_status.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['model','arm','condition','task','attempts','resolved','recognized_correct','recognized_targeted_failure','observed_disclosures','length_stops','extraction_status_counts']);w.writerows(arm_status)
 wall=(datetime.fromisoformat(max(ends))-datetime.fromisoformat(min(starts))).total_seconds()
 write_json(OUT/'runtime-accounting.json',dict(models=timings,wall_seconds=wall,earliest_start=min(starts),latest_complete=max(ends),note='Wall includes loading, analysis, verification and checkpoint gaps. Primary intervention allocations exclude unchanged benign companions; all generation totals include them. Additional no-capture audit runs are recorded separately.'))
 print('Review CSV, PCA plots and full runtime accounting written')
if __name__=='__main__':main()
