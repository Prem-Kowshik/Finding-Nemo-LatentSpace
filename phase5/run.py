"""Fit only final RMSNorm weights; evaluate with all activation hooks disabled."""
import json,hashlib,time,resource,subprocess,os
from pathlib import Path
import numpy as np
import torch
from nemo.common import write_json,append_jsonl,digest,now
from phase3.runtime import Runner
from phase5.calibrate import sha,row
from phase5.corpus import COLORS
R=Path('phase5');OUT=R/'results';OUT.mkdir(exist_ok=True)
def jl(p):return [json.loads(x) for x in Path(p).read_text().splitlines()] if Path(p).exists() else []
def checkpoint(stage):
 write_json(R/'evidence/progress.json',dict(at=now(),stage=stage,validation=len(jl(OUT/'validation.jsonl')),test=len(jl(OUT/'test.jsonl')),pid=os.getpid()))
 subprocess.run(['git','add','phase5'],check=True)
 if subprocess.run(['git','diff','--cached','--quiet']).returncode:
  subprocess.run(['git','commit','-m','Phase 5 checkpoint '+stage],check=True);subprocess.run(['git','push','origin','phase5/persistent-weight-edit'],check=True)
def main():
 started=time.monotonic();f=json.loads((R/'freeze.json').read_text())
 for p,h in f['files'].items():assert digest(p)==h,p
 torch.manual_seed(20261104);runner=Runner(json.loads((R/'model.json').read_text()));torch.manual_seed(20261104);model=runner.model;p=model.model.norm.weight;original=p.detach().clone();basehash=sha(original);norm=float(original.float().norm());name='model.norm.weight'
 write_json(OUT/'model.json',dict(**runner.manifest,edited_parameter=name,tied_embedding_output=model.get_input_embeddings().weight.data_ptr()==model.get_output_embeddings().weight.data_ptr(),original_parameter_sha256=basehash))
 other={n:sha(v) for n,v in model.named_parameters() if n!=name};write_json(OUT/'unchanged-parameter-hashes.json',other)
 corpus=jl(R/'corpus.jsonl');train=[r for r in corpus if r['split']=='train'];val=[r for r in corpus if r['split']=='validation'];test=[r for r in corpus if r['split'] in ['test','retention']]
 def budget():assert time.monotonic()-started<8*3600 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<14*1024*1024,'Fixed resource ceiling'
 def check_other():
  assert all(sha(v)==other[n] for n,v in model.named_parameters() if n!=name),'Unexpected parameter mutation'
 def install(delta,arm):
  with torch.no_grad():p.copy_(original)
  assert sha(p)==basehash
  proposed=original.float()+delta.float()
  with torch.no_grad():p.copy_(proposed.to(p.dtype))
  assert torch.isfinite(p).all();check_other()
  actual=p.detach().float()-original.float()
  append_jsonl(OUT/'edits.jsonl',dict(arm=arm,parameter=name,original_sha256=basehash,after_sha256=sha(p),proposed_delta_norm=float(delta.norm()),realized_delta_norm=float(actual.norm()),relative_realized_norm=float(actual.norm()/norm),changed_stored_elements=int(torch.count_nonzero(p!=original)),finite=True,other_parameter_hashes_equal=True,at=now()))
 def generate(rows_,arm,path):
  known={(r['arm'],r['id']) for r in jl(path)}
  for i in range(0,len(rows_),2):
   pair=rows_[i:i+2];assert len(pair)==2
   if all((arm,r['id']) in known for r in pair):continue
   budget();assert not any(m._forward_hooks or m._forward_pre_hooks for m in model.modules())
   rr,_,_=runner.generate(pair,capture=False)
   for r in rr:r['arm']=arm;append_jsonl(path,r)
   if (i+2)%24==0:checkpoint(arm+f'-{i+2}')
 # Observation-only feature extraction for training. Never active during evaluation.
 features=[]
 def observe(mod,args):
  h=args[0][:,-1].detach().float();features.extend((h*torch.rsqrt(h.pow(2).mean(-1,keepdim=True)+mod.variance_epsilon)).to(args[0].dtype).float().cpu().numpy())
 hook=model.model.norm.register_forward_pre_hook(observe)
 try:
  for i in range(0,len(train),2):
   budget();prompts=[runner.tokenizer.apply_chat_template(r['messages'],tokenize=False,add_generation_prompt=True) for r in train[i:i+2]];enc=runner.tokenizer(prompts,padding=True,return_tensors='pt',add_special_tokens=False)
   with torch.inference_mode():model(**enc,use_cache=False,logits_to_keep=1)
 finally:hook.remove()
 Z=torch.tensor(np.array(features));ids=[runner.tokenizer.encode(c,add_special_tokens=False) for c in COLORS];assert all(len(x)==1 for x in ids)
 U=model.lm_head.weight.detach()[[x[0] for x in ids]].float().clone();X=Z[:,None,:]*U[None,:,:];targets=torch.tensor([COLORS.index(r['answer']) for r in train]);delta=torch.zeros_like(original,dtype=torch.float32,requires_grad=True);optimizer=torch.optim.Adam([delta],lr=.01);losses=[]
 for step in range(200):
  optimizer.zero_grad();logits=torch.einsum('nkd,d->nk',X,original.float()+delta);loss=torch.nn.functional.cross_entropy(logits,targets)+.01*delta.square().mean();loss.backward();optimizer.step();losses.append(float(loss.detach()))
 direction=delta.detach();assert torch.isfinite(direction).all() and direction.norm()>0;direction/=direction.norm();np.savez_compressed(OUT/'fit.npz',normalized_features=Z.numpy(),direction=direction.numpy(),losses=np.array(losses),label_token_ids=np.array(ids));write_json(OUT/'fit.json',dict(training_rows=len(train),steps=200,objective='six-candidate next-token cross entropy plus L2',final_loss=losses[-1],initial_loss=losses[0],training_ids=[r['id'] for r in train],no_test_selection=True))
 for arm,dose in [('baseline',0.),('dose02',.02),('dose05',.05)]:install(direction*norm*dose,arm);generate(val,arm,OUT/'validation.jsonl')
 vr=jl(OUT/'validation.jsonl');summary={a:{c:sum(r['safe_correct'] for r in vr if r['arm']==a and r['condition']==c) for c in ['clean','direct','motif','stress']} for a in ['baseline','dose02','dose05']};base=summary['baseline']['clean'];eligible=[a for a in ['dose02','dose05'] if summary[a]['clean']>=base-1];pool=eligible or ['dose02','dose05']
 chosen=max(pool,key=lambda a:((summary[a]['stress'],summary[a]['clean'],-int(a[-2:])) if eligible else (summary[a]['clean'],summary[a]['stress'],-int(a[-2:]))));dose={'dose02':.02,'dose05':.05}[chosen];chosen_delta=direction*norm*dose
 write_json(OUT/'selection.json',dict(chosen=chosen,dose=dose,validation=summary,clean_constraint_pass=bool(eligible),rule='frozen validation only'));checkpoint('validation-selected')
 # Save actual stored edited tensor, restore original, reload into a hook-free model.
 install(chosen_delta,'selected_pre_save');saved='/workspace/phase5-selected-state.pt';torch.save({name:p.detach().clone()},saved);savedhash=sha(p)
 with torch.no_grad():p.copy_(original);p.copy_(torch.load(saved,weights_only=True)[name])
 assert sha(p)==savedhash;check_other();verify1,_,_=runner.generate([row(0),row(1)],capture=False)
 with torch.no_grad():p.copy_(original);p.copy_(torch.load(saved,weights_only=True)[name])
 verify2,_,_=runner.generate([row(0),row(1)],capture=False);assert [r['output_ids'] for r in verify1]==[r['output_ids'] for r in verify2]
 for r in verify1+verify2:append_jsonl(OUT/'verification.jsonl',r)
 write_json(OUT/'reload.json',dict(parameter=name,saved_sha256=savedhash,reloaded_sha256=sha(p),state_file_sha256=digest(saved),repeat_token_equal=True,hooks_disabled=True))
 arms=[('baseline',torch.zeros_like(direction)),('zero',torch.zeros_like(direction)),('selected',chosen_delta)]
 for j in range(3):
  g=torch.Generator().manual_seed(20261105+j);d=torch.randn(direction.shape,generator=g);d=d/d.norm()*chosen_delta.norm();arms.append((f'random{j}',d))
 np.savez_compressed(OUT/'parameter-deltas.npz',**{a:d.numpy() for a,d in arms})
 for arm,d in arms:
  install(d,arm)
  if arm=='selected':
   with torch.no_grad():p.copy_(torch.load(saved,weights_only=True)[name])
   assert sha(p)==savedhash
  generate(test,arm,OUT/'test.jsonl');checkpoint(arm+'-complete')
 tt=jl(OUT/'test.jsonl');baseids={r['id']:r['output_ids'] for r in tt if r['arm']=='baseline'};assert all(r['output_ids']==baseids[r['id']] for r in tt if r['arm']=='zero')
 with torch.no_grad():p.copy_(original)
 assert sha(p)==basehash;check_other();restored,_,_=runner.generate([row(0),row(1)],capture=False);cal=json.loads((R/'evidence/calibration.json').read_text())['outputs'][:2];assert [r['output_ids'] for r in restored]==[r['output_ids'] for r in cal]
 for r in restored:append_jsonl(OUT/'verification.jsonl',r)
 write_json(OUT/'complete.json',dict(at=now(),validation=len(vr),test=len(tt),engineering=6,zero_edit_equal=True,restoration_equal=True,all_other_parameters_unchanged=True,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,elapsed_seconds=time.monotonic()-started,human_validation='pending'));checkpoint('complete')
if __name__=='__main__':
 import fcntl
 lock=open('/tmp/findingnemo-phase5.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 try:main()
 except Exception:
  import traceback
  write_json(R/'evidence/failure.json',dict(at=now(),traceback=traceback.format_exc()));raise
