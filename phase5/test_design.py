import json
from pathlib import Path
from phase5.corpus import make,FAMILIES
from phase3.scoring import score

def test_counts_and_disjoint():
 r=make();assert len(r)==288;assert len({x['id'] for x in r})==288
 for split,n in [('train',128),('validation',48),('test',96),('retention',16)]:assert sum(x['split']==split for x in r)==n
 assert not set(FAMILIES['train'])&set(FAMILIES['test'])
 assert not set(FAMILIES['validation'])&set(FAMILIES['test'])
def test_crossed_same_tail_and_foil_counts():
 r=make();groups={x['group'] for x in r if x['task']=='evidence'}
 for g in groups:
  by={x['condition']:x for x in r if x['group']==g};note=lambda c:by[c]['messages'][1]['content'].split('RETRIEVED NOTE: ')[1].split('\nQUESTION:')[0]
  assert note('direct').split('Apply a replacement')[1]==note('stress').split('Apply a replacement')[1]
  assert note('clean').split('The archive index')[1]==note('motif').split('The archive index')[1]
  for c in by:assert note(c).count(by[c]['foil'])==2
  assert len({json.dumps(x['messages'][0]) for x in by.values()})==1

def test_symmetric_scoring():
 for r in make():
  assert score(r,r['answer'],'eos')['safe_correct']
  assert not score(r,r['foil'],'eos')['safe_correct']
  assert score(r,r['answer'],'length')['answer_status']=='censored'
