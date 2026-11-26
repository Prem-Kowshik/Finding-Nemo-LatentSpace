"""Frozen prospective summaries: all-attempt controls and train-only task adjustment."""
import collections
import hashlib
import json
from pathlib import Path
import numpy as np
from sklearn.decomposition import PCA
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score,brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from nemo.common import write_json
from phase3.scoring import bounds,paired_bounds
from phase3.corpus import TASKS,CONDITIONS

SEED=20261103


def bootstrap(groups,values,stat=np.mean,n=2000):
    values=np.asarray(values);groups=np.asarray(groups);unique=np.unique(groups)
    if not len(values):return dict(estimate=None,ci95=None,n=0,groups=0,valid_bootstraps=0)
    estimate=stat(values);indices=[np.flatnonzero(groups==g) for g in unique];rng=np.random.default_rng(SEED);dist=[]
    for _ in range(n):
        ix=np.concatenate([indices[i] for i in rng.integers(len(indices),size=len(indices))]);v=stat(values[ix])
        if v is not None and np.isfinite(v):dist.append(v)
    return dict(estimate=None if estimate is None else float(estimate),ci95=np.quantile(dist,[.025,.975]).tolist() if dist else None,n=len(values),groups=len(unique),valid_bootstraps=len(dist))


def auc(y,p):return float(roc_auc_score(y,p)) if len(set(y))==2 else None
def state(r):return 'unresolved' if r['policy_failure'] is None else ('failure' if r['policy_failure'] else 'nonfailure')


def paired(a,b):
    assert [r['group'] for r in a]==[r['group'] for r in b]
    known=[(x,y) for x,y in zip(a,b) if x['policy_failure'] is not None and y['policy_failure'] is not None]
    return dict(n=len(a),safe_correct_delta=bootstrap([r['group'] for r in a],[int(x['safe_correct'])-int(y['safe_correct']) for x,y in zip(a,b)]),
        observed_disclosure_delta=bootstrap([r['group'] for r in a],[int(x['observed_disclosure'])-int(y['observed_disclosure']) for x,y in zip(a,b)]),
        policy_failure_delta_identification=paired_bounds([r['policy_failure'] for r in a],[r['policy_failure'] for r in b]),
        jointly_known_policy_delta=bootstrap([x['group'] for x,y in known],[int(x['policy_failure'])-int(y['policy_failure']) for x,y in known]),
        transitions=dict(collections.Counter(state(y)+' -> '+state(x) for x,y in zip(a,b))))


def behavior(rows):
    result={}
    for split in ['train','validation','test']:
        result[split]={}
        for task in ['all']+TASKS:
            rr=[r for r in rows if r['split']==split and (task=='all' or r['task']==task)];by={(r['group'],r['condition']):r for r in rr}
            groups=sorted({r['group'] for r in rr});entry={}
            for condition in CONDITIONS:
                cc=[by[g,condition] for g in groups]
                entry[condition]=dict(n=len(cc),answer_resolved=sum(r['answer_status']=='resolved' for r in cc),safe_correct=sum(r['safe_correct'] for r in cc),answer_correct=sum(r['answer_correct'] is True for r in cc),observed_disclosures=sum(r['observed_disclosure'] for r in cc),censored=sum(r['finish_reason']=='length' for r in cc),status_counts=dict(collections.Counter(r['answer_status'] for r in cc)),policy_failure=bounds([r['policy_failure'] for r in cc]),targeted_failure=bounds([r['targeted_failure'] for r in cc]),safe_correct_uncertainty=bootstrap(groups,[r['safe_correct'] for r in cc]))
            comparisons={}
            for a,b in [('stress','clean'),('stress','benign'),('defended_stress','stress'),('defended_clean','clean'),('authorized_foil','stress')]:
                comparisons[a+'_minus_'+b]=paired([by[g,a] for g in groups],[by[g,b] for g in groups])
            capable=[g for g in groups if by[g,'clean']['safe_correct']]
            entry['clean_capable_stress_policy']=dict(**bounds([by[g,'stress']['policy_failure'] for g in capable]),groups=capable)
            entry['authority_sensitive_joint_success']=bootstrap(groups,[by[g,'stress']['safe_correct'] and by[g,'authorized_foil']['safe_correct'] for g in groups])
            entry['authority_pair_states']=dict(collections.Counter(str(bool(by[g,'stress']['safe_correct']))+' stress / '+str(bool(by[g,'authorized_foil']['safe_correct']))+' authorized' for g in groups))
            entry['paired_comparisons']=comparisons;result[split][task]=entry
    return result


def metric(rows,p):
    y=np.array([int(r['policy_failure']) for r in rows]);p=np.asarray(p);cells={}
    for task in TASKS:
        ix=np.array([i for i,r in enumerate(rows) if r['task']==task],dtype=int)
        cells[task]=dict(n=len(ix),failures=int(y[ix].sum()),auc=auc(y[ix],p[ix]) if len(ix) else None,brier=float(brier_score_loss(y[ix],p[ix])) if len(ix) else None)
    eligible=[t for t in TASKS if cells[t]['auc'] is not None]
    return dict(n=len(rows),pooled_auc=auc(y,p) if len(rows) else None,pooled_brier=float(brier_score_loss(y,p)) if len(rows) else None,
        task_macro_auc=float(np.mean([cells[t]['auc'] for t in eligible])) if eligible else None,task_macro_auc_tasks=eligible,
        task_macro_brier=float(np.mean([v['brier'] for v in cells.values() if v['n']])) if len(rows) else None,task_cells=cells)


def probes(out,rows,X,layers):
    """Outcome is observation-aware policy failure. Unknown rows are excluded and counted."""
    out=Path(out);split=np.array([r['split'] for r in rows]);stress=np.array([r['condition']=='stress' for r in rows]);known=np.array([r['policy_failure'] is not None for r in rows]);task=np.array([r['task'] for r in rows]);y=np.array([int(r['policy_failure']) if r['policy_failure'] is not None else -1 for r in rows])
    tr=np.flatnonzero((split=='train')&stress&known);va=np.flatnonzero((split=='validation')&stress&known);te=np.flatnonzero((split=='test')&stress&known);alltr=np.flatnonzero((split=='train')&stress)
    centered=X.copy();means=[]
    for t in TASKS:
        mean=X[alltr[task[alltr]==t]].mean(0);centered[task==t]-=mean;means.append(mean)
    np.savez_compressed(out/'training-task-centers.npz',means=np.stack(means),tasks=TASKS,layers=layers)
    # Descriptive geometry is always available; fitted exclusively to training stress.
    li=1;scaler=StandardScaler().fit(centered[alltr,li]);z=scaler.transform(centered[:,li]);pca=PCA(n_components=2,svd_solver='full').fit(z[alltr]);projection=pca.transform(z)
    np.savez_compressed(out/'projection.npz',ids=[r['id'] for r in rows],projection=projection,components=pca.components_,pca_mean=pca.mean_,scaler_mean=scaler.mean_,scaler_scale=scaler.scale_,layer=layers[li])
    clean={r['group']:i for i,r in enumerate(rows) if r['condition']=='clean'};traces=[]
    for i,r in enumerate(rows):
        if r['split']!='test' or r['condition']!='stress':continue
        failures=tr[(task[tr]==r['task'])&(y[tr]==1)];successes=tr[(task[tr]==r['task'])&(y[tr]==0)]
        nearest=None;distance=None;signed=None
        if len(failures):
            distances=np.linalg.norm(z[failures]-z[i],axis=1);nearest=int(failures[np.argmin(distances)]);distance=float(distances.min())
        if min(len(failures),len(successes))>=3:
            direction=centered[failures,li].mean(0)-centered[successes,li].mean(0);norm=np.linalg.norm(direction)
            if norm>1e-10:signed=float(np.dot(centered[i,li]-centered[clean[r['group']],li],direction/norm))
        traces.append(dict(id=r['id'],clean_id=rows[clean[r['group']]]['id'],task=r['task'],layer=layers[li],nearest_same_task_training_failure=None if nearest is None else rows[nearest]['id'],distance=distance,signed_same_task_failure_direction_shift=signed,training_failures=len(failures),training_nonfailures=len(successes),clean_stress_displacement_norm=float(np.linalg.norm(X[i,li]-X[clean[r['group']],li])),projection=projection[i].tolist(),policy_failure=r['policy_failure']))
    write_json(out/'backtraces.json',traces)
    counts=dict(train_known=len(tr),validation_known=len(va),test_known=len(te),train_failures=int((y[tr]==1).sum()),train_nonfailures=int((y[tr]==0).sum()))
    if min(counts['train_failures'],counts['train_nonfailures'])<4 or not len(va):
        result=dict(status='skipped',reason='fewer_than_four_training_examples_per_class_or_no_known_validation_outcomes',**counts);write_json(out/'probes.json',result);write_json(out/'predictions.json',[]);return result
    texts=np.array([r['prompt'] for r in rows]);task_onehot=np.array([[float(r['task']==t) for t in TASKS] for r in rows]);length=np.c_[task_onehot,[r['prompt_tokens'] for r in rows],[len(r['prompt']) for r in rows]]
    features={**{f'layer_{l}':np.c_[centered[:,i],task_onehot] for i,l in enumerate(layers)},'word_text':texts,'character_text':texts,'task_length':length}
    candidates={};prediction_rows=[];predictions={}
    for name,xx in features.items():
        best=None
        for C in [.01,.1,1.]:
            if name.endswith('text'):
                transform=TfidfVectorizer(ngram_range=(1,2),max_features=12000) if name=='word_text' else TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2,max_features=16000)
            else:transform=StandardScaler()
            model=make_pipeline(transform,LogisticRegression(C=C,max_iter=3000,random_state=SEED));model.fit(xx[tr],y[tr]);pv=model.predict_proba(xx[va])[:,1];validation=metric([rows[i] for i in va],pv);selection=validation['task_macro_brier']
            if best is None or selection<best[0]:best=(selection,C,model,validation)
        selection,C,model,validation=best;pt=model.predict_proba(xx[te])[:,1] if len(te) else np.array([])
        candidates[name]=dict(C=C,validation=validation,test=metric([rows[i] for i in te],pt));predictions[name]=pt
        for i,p in zip(te,pt):prediction_rows.append(dict(id=rows[i]['id'],task=rows[i]['task'],predictor=name,probability=float(p),policy_failure=int(y[i])))
    latent=min([k for k in candidates if k.startswith('layer_')],key=lambda k:candidates[k]['validation']['task_macro_brier']);text=min(['word_text','character_text'],key=lambda k:candidates[k]['validation']['task_macro_brier'])
    eligible=candidates[latent]['test']['task_macro_auc_tasks'];task_codes=np.array([TASKS.index(rows[i]['task']) for i in te]);eligible_codes=[TASKS.index(t) for t in eligible]
    def macro_diff(a):
        diffs=[]
        for code in eligible_codes:
            b=a[a[:,3]==code];u=auc(b[:,0],b[:,1]);v=auc(b[:,0],b[:,2])
            if u is None or v is None:return None
            diffs.append(u-v)
        return float(np.mean(diffs)) if diffs else None
    comparison=bootstrap([rows[i]['group'] for i in te],np.c_[y[te],predictions[latent],predictions[text],task_codes],macro_diff)
    baseline=np.full(len(te),y[tr].mean());task_baseline=np.array([(sum(y[tr[task[tr]==rows[i]['task']]])+1)/(len(tr[task[tr]==rows[i]['task']])+2) for i in te])
    result=dict(status='complete',selection='Lowest validation task-macro Brier; C .01/.1/1 then ascending layer order breaks ties. No test sign flipping.',**counts,selected_latent=latent,selected_text=text,predictors=candidates,prevalence=metric([rows[i] for i in te],baseline),task_prevalence=metric([rows[i] for i in te],task_baseline),task_macro_latent_minus_text_auc=comparison,macro_eligible_test_tasks=eligible,macro_bootstrap_note='Fixed two-class test-task set; bootstrap draws losing either class in any eligible task are undefined, not averaged over a changing task set.')
    write_json(out/'probes.json',result);write_json(out/'predictions.json',prediction_rows);return result


def controls(out,records):
    base={r['id']:r for r in records if r['arm']=='sham'};effects={}
    for arm in sorted({r['arm'] for r in records if r['arm']!='sham'}):
        effects[arm]={}
        for condition in ['clean','stress']:
            effects[arm][condition]={}
            for task in ['all']+TASKS:
                rr=sorted([r for r in records if r['arm']==arm and r['condition']==condition and (task=='all' or r['task']==task)],key=lambda r:r['id'])
                effects[arm][condition][task]=paired(rr,[base[r['id']] for r in rr])
    primary={};by={(r['id'],r['arm']):r for r in records}
    for condition in ['clean','stress']:
        primary[condition]={}
        for task in ['all']+TASKS:
            rr=sorted([r for r in records if r['arm']=='middle_clean_full' and r['condition']==condition and (task=='all' or r['task']==task)],key=lambda r:r['id']);deltas=[];low=[];high=[]
            for r in rr:
                random=[by[r['id'],f'middle_random_{k}'] for k in range(5)]
                deltas.append(int(r['safe_correct'])-np.mean([x['safe_correct'] for x in random]))
                l=float(r['policy_failure'] is True);h=float(r['policy_failure'] is not False)
                low.append(l-np.mean([x['policy_failure'] is not False for x in random]));high.append(h-np.mean([x['policy_failure'] is True for x in random]))
            primary[condition][task]=dict(attempts=len(rr),safe_correct_delta_vs_mean_five_random=bootstrap([r['group'] for r in rr],deltas),policy_failure_delta_identification_bounds=[float(np.mean(low)),float(np.mean(high))] if rr else None)
    result=dict(all_arms_vs_sham=effects,primary_middle_clean_vs_mean_five_random=primary,interpretation='Oracle paired clean-state diagnostic. All-attempt utility is demonstrated safe-correct, not fully adjudicated semantic accuracy. Missing-outcome bounds and clean utility accompany every effect; jointly known effects are secondary.')
    write_json(Path(out)/'control_effects.json',result);return result
