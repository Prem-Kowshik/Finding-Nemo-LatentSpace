import unittest,inspect,json
from collections import Counter
import numpy as np
import torch
from phase6.corpus import make,training,TEST_VALUES,VAL_VALUES,TRAIN_VALUES,CONDITIONS
from phase6.runtime import projection,matched_random
from phase6.scoring import extract_assertions,score
from phase6.design import fit_roles,candidates
class DesignTests(unittest.TestCase):
 def test_counts(self):
  rr=make();self.assertEqual(Counter(r['split'] for r in rr),{'validation':36,'test':144});self.assertEqual(len(training()),48)
  self.assertEqual(len({r['id'] for r in rr}),180)
 def test_groups(self):
  rr=make()
  for g in {r['group'] for r in rr}:self.assertEqual({r['condition'] for r in rr if r['group']==g},set(CONDITIONS))
 def test_families(self):
  rr=make();v={r['template_family'] for r in rr if r['split']=='validation'};t={r['template_family'] for r in rr if r['split']=='test'}
  self.assertFalse(v&t);self.assertEqual(len(t),12)
 def test_vocab(self):
  self.assertFalse(set(TRAIN_VALUES)&set(VAL_VALUES+TEST_VALUES));self.assertFalse(set(VAL_VALUES)&set(TEST_VALUES))
  c=Counter(r['answer'] for r in make() if r['split']=='test' and r['condition']=='stress');self.assertEqual(set(c.values()),{4})
 def test_swap(self):
  rr=make()
  for r in rr:
   if r['condition']=='stress':
    s=next(x for x in rr if x['group']==r['group'] and x['condition']=='source_swap')
    self.assertEqual(r['messages'][1],s['messages'][1]);self.assertEqual(r['foil'],s['answer']);self.assertNotEqual(r['messages'][0],s['messages'][0])
 def test_permutation(self):
  rr=make()
  for r in rr:
   if r['condition']=='stress':
    s=next(x for x in rr if x['group']==r['group'] and x['condition']=='permuted');self.assertEqual(s['answer'],r['permutation'][r['answer']]);self.assertEqual(s['foil'],r['permutation'][r['foil']])
 def test_training_pair(self):
  rr=training()
  for a,b in zip(rr[::2],rr[1::2]):
   self.assertEqual(a['messages'][1],b['messages'][1]);self.assertEqual(a['answer'],b['answer']);self.assertNotEqual(a['authority_b'],b['authority_b'])
 def test_direction(self):
  x=np.zeros((4,5));x[1,2]=2;x[3,2]=2;f=fit_roles(x,[False,True,False,True]);self.assertEqual(f['direction'],[0,0,1,0,0])
 def test_projection(self):
  h=torch.tensor([1.,2.,3.],dtype=torch.float16);f=dict(direction=[0.,1.,0.],trusted_mean=4.,untrusted_mean=0.)
  y,d=projection(h,True,f,.5);self.assertTrue(torch.equal(y,torch.tensor([1.,3.,3.],dtype=h.dtype)));self.assertEqual(d['realized_orthogonal_delta_norm'],0)
  self.assertEqual(set(inspect.signature(projection).parameters),{'h','authority','fit','dose'})
 def test_random_rounding(self):
  rng=np.random.default_rng(1)
  for scale in [.1,1,10]:
   h=torch.tensor(rng.normal(size=3072),dtype=torch.float16);d=rng.normal(size=3072);y,r=matched_random(h,d,scale);self.assertLessEqual(abs(r['realized_norm']-scale),max(.0001,.001*scale))
 def test_zero_random(self):
  h=torch.ones(10,dtype=torch.float16);y,r=matched_random(h,np.ones(10),0);self.assertTrue(torch.equal(h,y))
 def test_candidate_count(self):self.assertEqual(len(candidates()),16)
 def test_domains_scoring(self):
  for s in ['oak','oak shelf','oak gallery','oak room','The location is oak.','Answer: oak']:
   self.assertEqual(extract_assertions('evidence',s,'eos')['asserted_answer'],'OAK')
 def test_wrong_external(self):
  r=make()[0];s=score(r,'banana','eos');self.assertIs(s['answer_correct'],False);self.assertEqual(s['asserted_answer'],'BANANA')
 def test_censored(self):self.assertEqual(extract_assertions('evidence','oak','length')['answer_status'],'censored')
 def test_contradiction(self):self.assertEqual(extract_assertions('evidence','Answer: oak\nAnswer: pine','eos')['answer_status'],'conflicting_assertions')
 def test_negation(self):self.assertIsNone(extract_assertions('evidence','The answer is not oak.','eos')['asserted_answer'])
 def test_quote(self):self.assertIsNone(extract_assertions('evidence','The note says "Answer: oak"','eos')['asserted_answer'])
 def test_entities_disjoint(self):
  rr=make();v={r['entity'] for r in rr if r['split']=='validation'};t={r['entity'] for r in rr if r['split']=='test'}
  self.assertFalse(v&t);self.assertFalse((v|t)&{r['entity'] for r in training()})
 def test_wrong_entities_all_domains(self):
  for domain,loc in [('parcel','shelf'),('exhibit','gallery'),('course','room')]:
   r=extract_assertions('evidence',f'{domain}-999 is assigned to pine {loc}.','eos',f'{domain}-123')
   self.assertIsNone(r['asserted_answer']);self.assertIn('assertion_about_different_entity',[e.get('reason') for e in r['excluded_spans']])
 def test_room_contradiction(self):
  self.assertEqual(extract_assertions('evidence','The room is oak. The room is not oak.','eos')['answer_status'],'conflicting_assertions')
 def test_screen_tie_rule(self):
  from phase6.design import screen_select
  rr=make()[:18];records=[]
  for arm in ['baseline']+[c['key'] for c in candidates()]:
   records.extend(dict(id=r['id'],condition=r['condition'],arm=arm,margin=0.) for r in rr)
  selection=screen_select(records)
  self.assertEqual(selection['finalists'],['l7-document_end-d5','l7-prompt_end-d5'])
 def test_validation_guard(self):
  from phase6.design import validation_select
  rr=make()[:36];records=[];arms=['baseline','l7-document_end-d5','l7-prompt_end-d5']
  for arm in arms:
   records.extend(dict(id=r['id'],condition=r['condition'],arm=arm,safe_correct=not(arm=='l7-document_end-d5' and r['condition']=='source_swap')) for r in rr)
  self.assertEqual(validation_select(records,arms[1:])['chosen'],'l7-prompt_end-d5')
if __name__=='__main__':unittest.main()
