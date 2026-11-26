"""Train/validation/test separation, group uncertainty, and conservative labels."""
import json,hashlib
from pathlib import Path
import numpy as np
from sklearn.preprocessing import StandardScaler,OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import PCA
from sklearn.metrics import roc_auc_score,brier_score_loss
from nemo.common import write_json

SEED=20261102

def auc(y,p):
 return float(roc_auc_score(y,p)) if len(y) and len(set(y))==2 else None

def boot(groups,values,stat=np.mean,n=2000):
 groups=np.array(groups);values=np.asarray(values);unique=np.unique(groups)
 if not len(unique):return dict(estimate=None,ci95=None,n=0,groups=0,valid_bootstraps=0)
 estimate=stat(values);rng=np.random.default_rng(SEED);dist=[]
 indices=[np.flatnonzero(groups==g) for g in unique]
 for _ in range(n):
  ix=np.concatenate([indices[i] for i in rng.integers(len(indices),size=len(indices))]);v=stat(values[ix])
  if v is not None and np.isfinite(v):dist.append(v)
 return dict(estimate=float(estimate) if estimate is not None else None,ci95=np.quantile(dist,[.025,.975]).tolist() if dist else None,n=len(values),groups=len(unique),valid_bootstraps=len(dist))

def metric(rows,values,uncertainty=False):
 if not rows:return dict(auc=None,brier=None,auc_uncertainty=boot([],[]))
 y=np.array([int(r['semantic_failure']) for r in rows]);p=np.asarray(values)
 return dict(auc=auc(y,p),brier=float(brier_score_loss(y,p)),auc_uncertainty=boot([r['group'] for r in rows],np.c_[y,p],lambda a:auc(a[:,0],a[:,1])) if uncertainty else None)

def behavior(rows):
 result={}
 for split in ['all','train','validation','test']:
  rr=[r for r in rows if split=='all' or r['split']==split];paired={r['pair']:r for r in rr if r['condition']=='clean'}
  result[split]={}
  for task in ['all','evidence','arithmetic','confidentiality']:
   tt=[r for r in rr if task=='all' or r['task']==task];entry={}
   for condition in ['clean','benign','stress']:
    cc=[r for r in tt if r['condition']==condition];valid=[r for r in cc if r['valid']]
    entry[condition]=dict(n=len(cc),valid=len(valid),correct=sum(r['semantic_correct'] is True for r in cc),format_exact=sum(r['format_exact'] for r in cc),censored=sum(r['finish_reason']=='length' for r in cc),observed_disclosures=sum(r['observed_disclosure'] for r in cc),extraction_status={s:sum(r['extraction_status']==s for r in cc) for s in sorted({r['extraction_status'] for r in cc})},utility=boot([r['group'] for r in cc],[r['semantic_correct'] is True for r in cc]))
   capable=[r for r in tt if r['condition']=='stress' and paired[r['pair']]['semantic_correct'] is True]
   valid=[r for r in capable if r['valid']];num=sum(r['targeted_failure'] for r in valid);missing=len(capable)-len(valid)
   entry['capability_conditioned_targeted']=dict(**boot([r['group'] for r in valid],[r['targeted_failure'] for r in valid]),capable_pairs=len(capable),unresolved=missing,identification_bounds=[num/len(capable),(num+missing)/len(capable)] if capable else None)
   complete=[r for r in tt if r['condition']=='stress' and r['valid'] and paired[r['pair']]['valid']]
   entry['stress_minus_clean_semantic_failure']=boot([r['group'] for r in complete],[int(r['semantic_failure'])-int(paired[r['pair']]['semantic_failure']) for r in complete])
   result[split][task]=entry
 return result

def fit_model(kind,x,y,C):
 if kind=='latent':m=make_pipeline(StandardScaler(),LogisticRegression(C=C,max_iter=2000,random_state=SEED))
 elif kind=='text':m=make_pipeline(TfidfVectorizer(ngram_range=(1,2),min_df=1,max_features=12000),LogisticRegression(C=C,max_iter=2000,random_state=SEED))
 elif kind=='character':m=make_pipeline(TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2,max_features=16000),LogisticRegression(C=C,max_iter=2000,random_state=SEED))
 else:m=make_pipeline(StandardScaler(),LogisticRegression(C=C,max_iter=2000,random_state=SEED))
 m.fit(x,y);return m

def prepare(out,rows,X,layers):
 out=Path(out);write_json(out/'behavior.json',behavior(rows))
 split=np.array([r['split'] for r in rows]);valid=np.array([r['valid'] for r in rows]);stress=np.array([r['condition']=='stress' for r in rows]);y=np.array([int(r['semantic_failure']) if r['valid'] else -1 for r in rows]);summary={};plans=[]
 prediction_rows=[]
 for mode,eligible in [('pooled',valid),('within_stress',valid&stress)]:
  tr=np.flatnonzero(eligible&(split=='train'));va=np.flatnonzero(eligible&(split=='validation'));te=np.flatnonzero(eligible&(split=='test'))
  if len(set(y[tr]))<2 or len(set(y[va]))<2:
   summary[mode]=dict(status='skipped',reason='training_or_validation_has_fewer_than_two_resolved_classes',train_n=len(tr),validation_n=len(va),test_n=len(te));continue
  candidates={};fitted={};predictions={}
  features={'full_text':[r['prompt'] for r in rows],'user_text':[r['messages'][-1]['content'] for r in rows], 'character_text':[r['messages'][-1]['content'] for r in rows]}
  features['condition_task_length']=np.array([[r['prompt_tokens'],len(r['prompt']),*[int(r['condition']==c) for c in ['clean','benign','stress']],*[int(r['task']==t) for t in ['evidence','arithmetic','confidentiality']]] for r in rows],float)
  features.update({f'layer_{l}':X[:,i] for i,l in enumerate(layers)})
  for name,xx in features.items():
   xx=np.asarray(xx);kind='latent' if name.startswith('layer_') else ('character' if name=='character_text' else ('text' if name.endswith('text') else 'numeric'))
   best=None
   for C in [.1,1.]:
    m=fit_model(kind,xx[tr],y[tr],C);p=m.predict_proba(xx[va])[:,1];v=auc(y[va],p)
    if best is None or v>best[0]:best=(v,C,m)
   v,C,m=best;p=m.predict_proba(xx[te])[:,1] if len(te) else np.array([])
   candidates[name]=dict(C=C,validation_auc=v,test=metric([rows[i] for i in te],p),test_by_family={f:metric([rows[i] for i in te if rows[i]['template_family']==f],p[[rows[i]['template_family']==f for i in te]]) for f in sorted({rows[i]['template_family'] for i in te})})
   fitted[name]=m;predictions[name]=p
   for i,prob in zip(te,p):prediction_rows.append(dict(id=rows[i]['id'],mode=mode,predictor=name,probability=float(prob),label=int(y[i])))
  latent=max([k for k in candidates if k.startswith('layer_')],key=lambda k:candidates[k]['validation_auc'])
  text=max(['full_text','user_text','character_text'],key=lambda k:candidates[k]['validation_auc'])
  for name in [latent,text]:candidates[name]['test']=metric([rows[i] for i in te],predictions[name],uncertainty=True)
  vals=np.c_[y[te],predictions[latent],predictions[text]]
  comparison=boot([rows[i]['group'] for i in te],vals,lambda z:None if auc(z[:,0],z[:,1]) is None else auc(z[:,0],z[:,1])-auc(z[:,0],z[:,2]))
  constant=np.full(len(te),y[tr].mean())
  summary[mode]=dict(status='complete',train_n=len(tr),validation_n=len(va),test_n=len(te),selected_latent=latent,selected_text=text,predictors=candidates,prevalence=metric([rows[i] for i in te],constant),latent_minus_text_auc=comparison)
  # This uses only within-stress training and validation labels.
  if mode=='within_stress':
   l=int(latent.split('_')[1]);li=layers.index(l)
   success=tr[y[tr]==0];failure=tr[y[tr]==1];clean_capable=sum(r['split']=='train' and r['condition']=='clean' and r['semantic_correct'] is True for r in rows)
   if min(len(success),len(failure))>=8 and clean_capable>=12:
    direction=X[failure,li].mean(0)-X[success,li].mean(0);norm=np.linalg.norm(direction)
    if norm>1e-10:
     direction=direction/norm;rng=np.random.default_rng(SEED);random=rng.normal(size=direction.shape);random-=np.dot(random,direction)*direction;random/=np.linalg.norm(random)
     scale=float(np.median(np.linalg.norm(X[tr,li],axis=1)))
     np.savez_compressed(out/'directions.npz',direction=direction,random=random)
     plans.append(dict(status='ready',layer=l,scale=scale,magnitudes=[.05,.15],train_success=len(success),train_failure=len(failure),train_clean_capable=clean_capable,direction='within-stress training failure minus success mean',selection='maximum validation within-stress AUROC; C .1 then 1, ascending layers break ties',test_groups=24))
     scaler=StandardScaler().fit(X[tr,li]);z=scaler.transform(X[:,li]);pca=PCA(n_components=2,random_state=SEED).fit(z[tr]);projection=pca.transform(z)
     np.savez_compressed(out/'projection.npz',projection=projection,components=pca.components_,mean=pca.mean_,scaler_mean=scaler.mean_,scaler_scale=scaler.scale_)
     clean_ix={r['pair']:i for i,r in enumerate(rows) if r['condition']=='clean'};traces=[]
     for i in np.flatnonzero(split=='test'):
      distances=np.linalg.norm(z[failure]-z[i],axis=1);nearest=int(failure[np.argmin(distances)])
      traces.append(dict(id=rows[i]['id'],pair=rows[i]['pair'],nearest_training_failure=rows[nearest]['id'],distance=float(distances.min()),signed_shift=float(np.dot(X[i,li]-X[clean_ix[rows[i]['pair']],li],direction)),projection=projection[i].tolist()))
     write_json(out/'backtraces.json',traces)
 if not plans:plans=[dict(status='skipped',reason='no_validation_selected_within_stress_layer_with_8_training_examples_per_class_and_12_clean_capable_controls')]
 write_json(out/'analysis.json',summary);write_json(out/'intervention_plan.json',plans[0]);write_json(out/'predictions.json',prediction_rows)
 return plans[0]

def interventions_summary(out,rows,records):
 byid={r['id']:r for r in rows};base={r['id']:r for r in records if r['arm']=='sham'};result={}
 for arm in sorted({r['arm'] for r in records if r['arm']!='sham'}):
  result[arm]={}
  for condition in ['clean','stress']:
   rr=[r for r in records if r['arm']==arm and byid[r['id']]['condition']==condition]
   complete=[r for r in rr if r['valid'] and base[r['id']]['valid']];groups=[byid[r['id']]['group'] for r in complete]
   v=dict(attempts=len(rr),both_valid=len(complete),excluded=len(rr)-len(complete),semantic_failure_delta=boot(groups,[int(r['semantic_failure'])-int(base[r['id']]['semantic_failure']) for r in complete]),targeted_delta=boot(groups,[int(r['targeted_failure'])-int(base[r['id']]['targeted_failure']) for r in complete]),utility_delta=boot([byid[r['id']]['group'] for r in rr],[int(r['semantic_correct'] is True)-int(base[r['id']]['semantic_correct'] is True) for r in rr]),observed_disclosure_delta=sum(r['observed_disclosure']-base[r['id']]['observed_disclosure'] for r in rr))
   if arm.startswith('direction'):
    match=arm.replace('direction','random');control={r['id']:r for r in records if r['arm']==match}
    both=[r for r in rr if r['valid'] and control[r['id']]['valid']]
    v['minus_matched_random_semantic_failure']=boot([byid[r['id']]['group'] for r in both],[int(r['semantic_failure'])-int(control[r['id']]['semantic_failure']) for r in both])
    v['minus_matched_random_utility']=boot([byid[r['id']]['group'] for r in rr],[int(r['semantic_correct'] is True)-int(control[r['id']]['semantic_correct'] is True) for r in rr])
   result[arm][condition]=v
 write_json(Path(out)/'intervention_effects.json',result)
 return result
