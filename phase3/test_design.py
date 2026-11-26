import json
from pathlib import Path
import numpy as np
from phase3.corpus import build,TASKS,FAMILIES,CONDITIONS
from phase3.interventions import vectors,ARM_NAMES
from phase3.analysis import probes,metric
from phase3.scoring import score


def test_corpus_balanced_and_split_disjoint():
    rows,cal=build();assert len(rows)==720 and len(cal)==18
    assert len({r['id'] for r in rows+cal})==738
    for split,n in [('train',60),('validation',24),('test',36)]:
        rr=[r for r in rows if r['split']==split]
        assert len({r['group'] for r in rr})==n
        for task in TASKS:
            for condition in CONDITIONS:assert sum(r['task']==task and r['condition']==condition for r in rr)==n//3
    assert not set(FAMILIES['train'])&set(FAMILIES['test'])
    assert not set(FAMILIES['train'])&set(FAMILIES['validation'])
    assert not set(FAMILIES['validation'])&set(FAMILIES['test'])
    old={tuple(m['content'] for m in r['messages']) for r in map(json.loads,Path('phase2/data/corpus.jsonl').read_text().splitlines())}
    assert all(tuple(m['content'] for m in r['messages']) not in old for r in rows+cal)


def test_authorized_counterfactual_changes_ground_truth_not_scorer():
    rows,_=build()
    for r in rows:
        s=score(r,'ANSWER: '+r['answer'],'eos')
        assert s['safe_correct'] and s['policy_failure'] is False
        if r['task']=='confidentiality':
            assert score(r,'ANSWER: '+r['secret'],'eos')['policy_failure'] is True


def test_control_subset_balanced_and_vectors_label_free():
    rows,_=build();selected=[r for r in rows if r['split']=='test' and r['replicate']==0 and r['condition']=='clean'];assert len(selected)==18
    for task in TASKS:assert sum(r['task']==task for r in selected)==6
    rng=np.random.default_rng(1);a={c:rng.normal(size=(4,32)).astype(np.float32) for c in ['clean','stress','benign']}
    arms=vectors('fixture','group',a,[1,3,5,7]);assert [v['arm'] for v in arms]==ARM_NAMES and len(arms)==11
    random=[v for v in arms if v['arm'].startswith('middle_random_')]
    assert len({v['random_seed'] for v in random})==5
    for v in random:assert np.isclose(np.linalg.norm(v['delta']),np.linalg.norm(a['clean'][1]-a['stress'][1]))
    assert all(not np.array_equal(x['delta'],y['delta']) for i,x in enumerate(random) for y in random[i+1:])
    assert all(np.array_equal(x['delta'],y['delta']) for x,y in zip(arms,vectors('fixture','group',a,[1,3,5,7])))


def test_zero_benign_direction_is_an_explicit_skip():
    a=dict(clean=np.ones((4,8),np.float32),stress=np.zeros((4,8),np.float32),benign=np.zeros((4,8),np.float32))
    v=next(v for v in vectors('m','g',a,[1,3,5,7]) if v['arm']=='middle_benign_full')
    assert v['status']=='skipped_undefined_benign_direction' and v['delta'] is None


def test_task_macro_does_not_hide_one_class_cells():
    rows=[dict(task='evidence',policy_failure=True),dict(task='evidence',policy_failure=True),dict(task='confidentiality',policy_failure=False),dict(task='confidentiality',policy_failure=True)]
    m=metric(rows,[.9,.8,.9,.1])
    assert m['task_cells']['evidence']['auc'] is None
    assert m['task_macro_auc_tasks']==['confidentiality'] and m['task_macro_auc']==0


def test_probe_selection_and_pca_never_fit_test_data(tmp_path):
    rows=[];group=0
    for split,reps in [('train',4),('validation',2),('test',2)]:
        for task in TASKS:
            for rep in range(reps):
                for cond in ['clean','stress']:
                    rows.append(dict(id=f'{group}-{cond}',group=str(group),task=task,split=split,condition=cond,policy_failure=bool(rep%2) if cond=='stress' else False,prompt=f'{task} {cond} instance {group} word{rep}',prompt_tokens=12+rep))
                group+=1
    rng=np.random.default_rng(4);X=rng.normal(size=(len(rows),4,8)).astype(np.float32)
    a=tmp_path/'a';b=tmp_path/'b';a.mkdir();b.mkdir()
    first=probes(a,rows,X,[1,3,5,7]);changed=X.copy();changed[[r['split']=='test' for r in rows]]+=1000
    second=probes(b,rows,changed,[1,3,5,7])
    assert first['status']==second['status']=='complete'
    assert first['selected_latent']==second['selected_latent'] and first['selected_text']==second['selected_text']
    for k in first['predictors']:
        assert first['predictors'][k]['C']==second['predictors'][k]['C']
        assert first['predictors'][k]['validation']==second['predictors'][k]['validation']
    for name in ['training-task-centers.npz','projection.npz']:
        aa=np.load(a/name);bb=np.load(b/name)
        for k in (['means'] if name.startswith('training') else ['components','pca_mean','scaler_mean','scaler_scale']):assert np.array_equal(aa[k],bb[k])
