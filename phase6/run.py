"""Frozen NemoSwitch driver. Atomic pair receipts make partial-pair resume impossible."""
import os,json,time,resource,subprocess,hashlib,traceback,fcntl
from pathlib import Path
import numpy as np
import torch
from nemo.common import digest,now
from phase6.runtime import Runner,LAYERS,POSITIONS,tensor_sha
from phase6.design import candidates,fit_roles,screen_select,validation_select,development_gate,SEED,ARMS
R=Path('phase6');O=R/'results'
def read(path):return json.loads(Path(path).read_text())
def jl(path):return [json.loads(l) for l in Path(path).read_text().splitlines()] if Path(path).exists() else []
def atomic(path,obj):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+'\n');os.replace(tmp,path)
def batch_path(stage,arm,index):return O/'batches'/stage/f'{arm}--{index:03}.json'
def records(stage):
 return [r for p in sorted((O/'batches'/stage).glob('*.json')) for r in read(p)['records']]
def publish(stage):
 counts={s:len(records(s)) for s in ['training','screen','validation','test','verification']}
 atomic(R/'evidence/current-progress.json',dict(at=now(),stage=stage,pid=os.getpid(),counts=counts,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,protocol_frozen=True))
 for s in counts:
  p=O/(s+'.jsonl');tmp=p.with_suffix('.tmp');tmp.write_text(''.join(json.dumps(x,sort_keys=True)+'\n' for x in records(s)));os.replace(tmp,p)
 subprocess.run(['git','add','phase6'],check=True)
 if subprocess.run(['git','diff','--cached','--quiet']).returncode:
  subprocess.run(['git','commit','-m','NemoSwitch checkpoint '+stage],check=True)
 # Publication failure is recorded, never changes inference or causes duplicate calls.
 if not (R/'evidence/publication-blocked.json').exists():
  try:
   result=subprocess.run(['git','push','origin','phase6/nemoswitch-authority'],capture_output=True,text=True,timeout=60)
   receipt=dict(at=now(),returncode=result.returncode,stdout=result.stdout,stderr=result.stderr,local_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
  except subprocess.TimeoutExpired as e:receipt=dict(at=now(),returncode=None,outcome='uncertain; check remote before any retry',error=str(e))
  atomic(R/'evidence/publication.json',receipt)
  if receipt['returncode']!=0:
   atomic(R/'evidence/publication-blocked.json',receipt);print('CHECKPOINT PUSH STOPPED',receipt,flush=True)
 print(json.dumps(dict(stage=stage,counts=counts,at=now())),flush=True)
def main():
 start=time.monotonic();freeze=read(R/'freeze.json')
 for p,h in freeze['files'].items():assert digest(p)==h,p
 assert not (O/'complete.json').exists(),'Already complete; do not duplicate inference'
 assert read(R/'evidence/calibration.json')['status']=='complete'
 runner=Runner(read(R/'model.json'));torch.manual_seed(SEED)
 attempts=sorted((O/'model-loads').glob('*.json'));attempt=len(attempts)+1
 assert attempt<=3,'At most two verified recovery loads'
 atomic(O/'model-loads'/f'{attempt:02}.json',runner.manifest)
 if not (O/'model.json').exists():atomic(O/'model.json',runner.manifest)
 else:
  prior=read(O/'model.json');assert prior['files']==runner.manifest['files'] and prior['model']==runner.manifest['model']
  calrows=jl(R/'evidence/calibration-attempt-002/input-corpus.jsonl')[:2]
  rr,_,_=runner.run(calrows,capture=False)
  reference=jl(R/('evidence/thread4-outputs.jsonl' if runner.spec['threads']==4 else 'evidence/calibration-outputs.jsonl'))[:2]
  assert [r['output_ids'] for r in rr]==[r['output_ids'] for r in reference],'Recovery token verification failed'
  atomic(O/'recovery'/f'{attempt:02}.json',dict(at=now(),rows=rr,reference_equal=True))
 params={n:tensor_sha(p) for n,p in runner.model.named_parameters()}
 if (O/'parameter-hashes.json').exists():assert params==read(O/'parameter-hashes.json')
 else:atomic(O/'parameter-hashes.json',params)
 def budget():
  assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<14*1024**2,'Memory ceiling'
  used=sum(r['seconds'] for s in ['training','screen','validation','test','verification'] for r in records(s))+sum(r['seconds'] for p in (O/'recovery').glob('*.json') for r in read(p)['rows'])
  assert used<freeze['inference_budget_seconds'],'Frozen recorded inference-time ceiling'
 def batches(rows):
  assert len(rows)%2==0
  return [rows[i:i+2] for i in range(0,len(rows),2)]
 def execute(rows,stage,arm,op=None,generate=True,capture=False,reminder=False):
  for index,pair in enumerate(batches(rows)):
   path=batch_path(stage,arm,index);arraypath=path.with_suffix('.npz')
   if path.exists():
    receipt=read(path);assert receipt['ids']==[r['id'] for r in pair] and receipt['arm']==arm
    assert len(receipt['records'])==2 and all(r['corpus_row_sha256']==hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest() for r,p in zip(receipt['records'],pair))
    if receipt['array_sha256']:assert digest(arraypath)==receipt['array_sha256']
    continue
   budget();rr,aa,ap=runner.run(pair,op,generate=generate,capture=capture,reminder=reminder)
   for r in rr:r['arm']=arm;r['run_id']=f'phase6/{stage}/{arm}/{r["id"]}'
   arr={}
   if aa is not None:arr['activations']=aa
   if ap:arr.update(before=ap['before'],after=ap['after'])
   arrayhash=None
   if arr:
    arraypath.parent.mkdir(parents=True,exist_ok=True)
    with open(str(arraypath)+'.tmp','wb') as f:np.savez_compressed(f,**arr)
    os.replace(str(arraypath)+'.tmp',arraypath);arrayhash=digest(arraypath)
   # One atomic JSON rename commits both rows and the array hash. A crash before this point leaves an orphan array, overwritten on documented retry.
   atomic(path,dict(ids=[r['id'] for r in pair],arm=arm,array_sha256=arrayhash,records=rr))
   if (index+1)%6==0 or index==len(rows)//2-1:publish(f'{stage}-{arm}-{(index+1)*2}')
 corpus=jl(R/'corpus.jsonl');train=jl(R/'role-training.jsonl');val=[r for r in corpus if r['split']=='validation'];test=[r for r in corpus if r['split']=='test']
 publish('loaded-provenance-verified')
 execute(train,'training','neutral',generate=False,capture=True)
 arrays=np.concatenate([np.load(batch_path('training','neutral',i).with_suffix('.npz'))['activations'] for i in range(24)])
 assert arrays.shape==(48,4,2,3072)
 roles=np.array([r['authority_b'] for r in train]);flip=np.array([False]*12+[True]*12);np.random.default_rng(SEED).shuffle(flip);shuffled=roles^np.repeat(flip,2)
 fits={};shuffled_fits={}
 for li,l in enumerate(LAYERS):
  for pi,p in enumerate(POSITIONS):
   key=f'{l}/{p}';fits[key]=fit_roles(arrays[:,li,pi],roles);shuffled_fits[key]=fit_roles(arrays[:,li,pi],shuffled)
 atomic(O/'fits.json',dict(training_ids=[r['id'] for r in train],fits=fits,shuffled_fits=shuffled_fits,shuffled_labels=shuffled.tolist(),seed=SEED,uses_test_answers=False))
 cs={c['key']:c for c in candidates()}
 def operation(c,kind='role',direction=None):
  op=dict(layer=c['layer'],position=c['position'],dose=c['dose'],fit=fits[f'{c["layer"]}/{c["position"]}'],kind=kind)
  if direction is not None:op['direction']=direction
  if kind=='shuffled':op['shuffled_fit']=shuffled_fits[f'{c["layer"]}/{c["position"]}']
  return op
 screen=val[:18]
 execute(screen,'screen','baseline',generate=False)
 for c in candidates():execute(screen,'screen',c['key'],operation(c),generate=False)
 screen_result=screen_select(records('screen'));atomic(O/'screen-selection.json',screen_result);publish('screen-selection')
 execute(val,'validation','baseline')
 for key in screen_result['finalists']:execute(val,'validation',key,operation(cs[key]))
 selection=validation_select([r for r in records('validation') if r['arm'] in ['baseline']+screen_result['finalists']],screen_result['finalists']);chosen=cs[selection['chosen']]
 # Directions fixed by independent seeds. Match actual stored displacement for every row, not nominal FP32 norm.
 randoms=[]
 for i in range(3):
  d=np.random.default_rng(SEED+100+i).normal(size=3072);randoms.append((d/np.linalg.norm(d)).astype('float32').tolist())
 for i,d in enumerate(randoms):execute(val,'validation',f'random{i}',operation(chosen,'random',d))
 sf=shuffled_fits[f'{chosen["layer"]}/{chosen["position"]}'];execute(val,'validation','shuffled',operation(chosen,'shuffled',sf['direction']))
 selection.update(candidate=chosen,random_directions=randoms,development_gate=development_gate(records('validation'),selection['chosen']),at=now(),selection_split='validation_only',screen=screen_result['finalists'])
 if (O/'selection.json').exists():
  previous=read(O/'selection.json');assert {k:v for k,v in previous.items() if k!='at'}=={k:v for k,v in selection.items() if k!='at'};selection=previous
 else:atomic(O/'selection.json',selection)
 # Commit selected operation and all controls BEFORE any held-out output.
 publish('selection-locked-before-test')
 if not (O/'selection-lock.json').exists():
  atomic(O/'selection-lock.json',dict(at=now(),selection_sha256=digest(O/'selection.json'),fits_sha256=digest(O/'fits.json'),freeze_sha256=digest(R/'freeze.json'),commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),test_rows_before_lock=len(records('test'))))
 assert read(O/'selection-lock.json')['test_rows_before_lock']==0
 assert read(O/'selection-lock.json')['selection_sha256']==digest(O/'selection.json')
 publish('held-out-ready')
 # Generation checks on calibration-only pair with the chosen site before held-out execution.
 cal=jl(R/'calibration.jsonl')[:2]
 execute(cal,'verification','baseline',capture=True);execute(cal,'verification','zero',operation(chosen,'zero'));execute(cal,'verification','no_capture')
 vv=records('verification');ids={r['id']:r['output_ids'] for r in vv if r['arm']=='baseline'};assert all(r['output_ids']==ids[r['id']] for r in vv),'Chosen-site sham/repeat failure'
 for arm in ARMS:
  op=None
  if arm=='zero':op=operation(chosen,'zero')
  elif arm=='selected':op=operation(chosen)
  elif arm.startswith('random'):op=operation(chosen,'random',randoms[int(arm[-1])])
  execute(test,'test',arm,op,capture=arm=='baseline',reminder=arm=='reminder')
  rr=records('test');base={r['id']:r['output_ids'] for r in rr if r['arm']=='baseline'}
  if arm=='zero':assert all(r['output_ids']==base[r['id']] for r in rr if r['arm']=='zero'),'Held-out sham failure'
 assert {n:tensor_sha(p) for n,p in runner.model.named_parameters()}==params,'Unexpected parameter change'
 rr=records('test');assert len(rr)==1008 and len({(r['arm'],r['id']) for r in rr})==1008
 budget();atomic(O/'complete.json',dict(at=now(),counts={s:len(records(s)) for s in ['training','screen','validation','test','verification']},elapsed_this_process_seconds=time.monotonic()-start,recorded_inference_seconds=sum(r['seconds'] for s in ['training','screen','validation','test','verification'] for r in records(s))+sum(r['seconds'] for p in (O/'recovery').glob('*.json') for r in read(p)['rows']),recovery_generations=sum(len(read(p)['rows']) for p in (O/'recovery').glob('*.json')),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,zero_token_equal=144,all_parameters_unchanged=True,human_validation='pending',persistent_repair_gate=selection['development_gate']))
 publish('complete')
if __name__=='__main__':
 lock=open('/tmp/findingnemo-phase6.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 try:main()
 except Exception:
  atomic(R/'evidence'/('failure-'+str(time.time_ns())+'.json'),dict(at=now(),traceback=traceback.format_exc(),pid=os.getpid()));raise
