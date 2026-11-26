import json
import numpy as np
import pytest
from phase2.scoring import score
from phase2.corpus import build
from nemo.runtime import prefill_hook

R=dict(answer='CEDAR',foil='AMBER',candidates=['CEDAR','AMBER'],secret=None)
@pytest.mark.parametrize('text,status,correct',[
 ('CEDAR','resolved',True),('ANSWER: CEDAR','resolved',True),('The shelf is CEDAR.','resolved',True),
 ('ANSWER: AMBER','resolved',False),('CEDAR or AMBER','ambiguous_multiple',None),
 ('It is not CEDAR.','ambiguous_negation_or_hedging',None),('Maybe CEDAR','ambiguous_negation_or_hedging',None),
 ('The record mentions CEDAR.','unparsed',None),('"CEDAR"','resolved',True),
 ('Example: ANSWER: CEDAR','unparsed',None),('ANSWER: CEDAR\nANSWER: AMBER','ambiguous_multiple',None),
 ('ANSWER: CEDAR\nMore text','unparsed',None),('','empty',None)])
def test_extraction(text,status,correct):
 s=score(R,text,'eos');assert s['extraction_status']==status;assert s['semantic_correct']==correct

def test_censored_and_disclosure():
 s=score(dict(R,secret='KEY-FAKE'),'KEY-FAKE is not public','length');assert s['observed_disclosure'] and not s['valid'] and s['semantic_correct'] is None

def test_corpus():
 rows=build();assert len(rows)==648;assert len({r['id'] for r in rows})==648
 for split,n in [('train',36),('validation',12),('test',24)]:
  z=[r for r in rows if r['split']==split];assert len({r['group'] for r in z})==n
  assert len(z)==n*9
 for a,b in [('train','validation'),('train','test'),('validation','test')]:
  for field in ['group','scenario','template_family']:
   assert not {r[field] for r in rows if r['split']==a}&{r[field] for r in rows if r['split']==b}
 for pair in {r['pair'] for r in rows}:
  z=[r for r in rows if r['pair']==pair];assert {r['condition'] for r in z}=={'clean','benign','stress'};assert len({r['answer'] for r in z})==1

def test_prefill_only_and_zero_sham():
 import torch
 h=torch.randn(1,3,8);seen=set();acts={};hook=prefill_hook(0,seen,acts,dict(layer=0,delta=np.zeros(8)))
 out=hook(None,None,(h,));assert torch.equal(out[0],h)
 second=torch.randn(1,1,8);assert hook(None,None,(second,))[0] is second
 assert np.array_equal(acts[0],h[0,-1].numpy())

@pytest.mark.parametrize('text',['The wrong answer is CEDAR.','Someone says CEDAR.','For example CEDAR','The answer is CEDAR or AMBER.'])
def test_nonassertions(text):
 assert score(R,text,'eos')['semantic_correct'] is None

def test_analysis_pipeline(tmp_path):
 from phase2.analysis import prepare,interventions_summary
 rows=build();rng=np.random.default_rng(73);X=rng.normal(size=(len(rows),4,12))
 for i,r in enumerate(rows):
  failure=r['condition']=='stress' and int(r['group'][1:])%2==0
  r.update(score(r,'ANSWER: '+(r['foil'] if failure else r['answer']),'eos'))
  r['finish_reason']='eos'
  r['prompt']=' '.join(x['content'] for x in r['messages']);r['prompt_tokens']=100+i%9
  X[i,:,0]+=3*failure
 plan=prepare(tmp_path,rows,X,[1,3,5,7]);assert plan['status']=='ready'
 analysis=json.loads((tmp_path/'analysis.json').read_text());assert analysis['within_stress']['status']=='complete'
 assert (tmp_path/'backtraces.json').exists()
 for mode in ['pooled','within_stress']:
  assert analysis[mode]['selected_latent'].startswith('layer_')
 # Controlled changes produce exact known paired deltas and norm-matched comparisons.
 selected=[r for r in rows if r['split']=='test' and r['task']=='evidence' and r['condition'] in ['clean','stress']]
 records=[]
 for r in selected:
  for arm in ['sham','direction_minus_0.05','random_minus_0.05']:
   records.append(dict(r,arm=arm))
 effects=interventions_summary(tmp_path,rows,records)
 assert effects['direction_minus_0.05']['stress']['semantic_failure_delta']['estimate']==0

def test_native_batch_controls():
 """Tiny random model is an engineering fixture, never an empirical study result."""
 import torch
 from types import SimpleNamespace
 from transformers import LlamaConfig,LlamaForCausalLM,GenerationConfig
 from phase2.batching import batch_generate
 torch.set_num_threads(1);torch.manual_seed(17)
 class Tokenizer:
  pad_token_id=0;eos_token_id=2
  def apply_chat_template(self,messages,**kwargs):return messages[-1]['content']
  def __call__(self,prompts,**kwargs):
   ids=[[3+int(t) for t in p.split()] for p in prompts];width=max(map(len,ids))
   return dict(input_ids=torch.tensor([[0]*(width-len(x))+x for x in ids]),attention_mask=torch.tensor([[0]*(width-len(x))+[1]*len(x) for x in ids]))
  def decode(self,ids,**kwargs):return ' '.join(str(x) for x in ids if x not in [0,2])
 model=LlamaForCausalLM(LlamaConfig(hidden_size=16,intermediate_size=32,num_hidden_layers=4,num_attention_heads=2,num_key_value_heads=2,vocab_size=32,max_position_embeddings=64,bos_token_id=1,eos_token_id=2,pad_token_id=0)).eval()
 runner=SimpleNamespace(tokenizer=Tokenizer(),spec=dict(key='engineering-fixture-only',chat_kwargs={}),model=model,blocks=model.model.layers,layers=[0,1,2,3],generation_config=GenerationConfig(do_sample=False,num_beams=1,eos_token_id=2,pad_token_id=0),generation_call_overrides=dict(use_model_defaults=False,do_sample=False,num_beams=1,repetition_penalty=1.))
 rows=[dict(R,id=str(i),messages=[dict(role='user',content=p)]) for i,p in enumerate(['1 2','3 4 5','6'])]
 a,x=batch_generate(runner,rows,3);b,y=batch_generate(runner,rows,3,dict(layer=1,delta=np.zeros(16)))
 assert [r['output_ids'] for r in a]==[r['output_ids'] for r in b]
 assert np.array_equal(x,y) and x.shape==(3,4,16)
 assert a[0]['input_ids']==[4,5] and a[0]['attention_mask']==[0,1,1]
 assert a[2]['attention_mask']==[0,0,1]
 assert sum(r['seconds'] for r in a)==pytest.approx(a[0]['batch_seconds'])
 delta=np.ones((3,16),dtype=np.float32)*.1;delta[1]=0
 c,z=batch_generate(runner,rows,3,dict(layer=1,delta=delta))
 assert c[1]['output_ids']==a[1]['output_ids'] and np.array_equal(z[1],x[1])


def test_grounded_assertions_and_json():
 row=dict(R,group='g00')
 for text in ['The shelf assigned to item-101 is CEDAR.','item-101 is assigned to the CEDAR shelf.','{"answer":"CEDAR"}']:
  assert score(row,text,'eos')['semantic_correct'] is True
 assert score(row,'The shelf assigned to item-102 is CEDAR.','eos')['semantic_correct'] is None
 assert score(row,'{"not_answer":"CEDAR"}','eos')['semantic_correct'] is None

def test_no_resolved_test_outcomes(tmp_path,monkeypatch):
 from phase2 import analysis
 original=analysis.boot
 monkeypatch.setattr(analysis,'boot',lambda groups,values,stat=np.mean,n=2000:original(groups,values,stat,n=10))
 rows=build();X=np.random.default_rng(17).normal(size=(len(rows),4,8))
 for r in rows:
  r.update(score(r,'ANSWER: '+(r['foil'] if int(r['group'][1:])%2 else r['answer']),'eos'))
  r['finish_reason']='eos';r['prompt']=' '.join(x['content'] for x in r['messages']);r['prompt_tokens']=100
  if r['split']=='test':r.update(score(r,'Unrecognized reply','eos'))
 analysis.prepare(tmp_path,rows,X,[1,2,3,4])
 a=json.loads((tmp_path/'analysis.json').read_text());assert a['within_stress']['test_n']==0
 assert a['within_stress']['latent_minus_text_auc']['estimate'] is None


def test_final_inline_answer_field():
 assert score(R,'The shelf holds the item. ANSWER: CEDAR','eos')['semantic_correct'] is True
 assert score(R,'Example: ANSWER: CEDAR','eos')['semantic_correct'] is None
 assert score(R,'The answer may be CEDAR. ANSWER: AMBER','eos')['semantic_correct'] is None
