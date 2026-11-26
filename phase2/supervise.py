"""Operational monitoring only; never changes frozen inference or analysis.
Waits for the already-running driver, checkpoints safe batch prefixes, then runs
supplemental verification and reporting serially. No inference restart/recovery.
"""
import json,subprocess,sys,time
from pathlib import Path
from nemo.common import write_json,now
ROOT=Path('phase2');seen={};last_save=time.monotonic()
keys=[s['key'] for s in json.loads((ROOT/'models.json').read_text())['models']]
def driver_alive():
 return subprocess.run(['pgrep','-f','^/workspace/nemo-venv/bin/python -m phase2.driver$'],stdout=subprocess.DEVNULL).returncode==0
while driver_alive():
 states=[]
 for key in keys:
  path=ROOT/'results'/key/'manifest.json'
  if not path.exists():continue
  m=json.loads(path.read_text());states.append(dict(model=key,status=m['status'],base=m.get('completed_base',0),controls=m.get('completed_interventions',0),companions=m.get('completed_companion_controls',0),updated=m.get('last_update')))
  n=m.get('completed_base',0);c=m.get('completed_interventions',0);stage=m['status']
  safe=(stage=='base_running' and 3<=n<=620) or (stage=='interventions' and 2<=c<=400)
  count=n if stage=='base_running' else c;old=seen.get((key,stage),0)
  if safe and ((count-old>=120 and time.monotonic()-last_save>=240) or (count-old>=2 and time.monotonic()-last_save>=900)):
   if subprocess.run(['git','diff','--cached','--quiet']).returncode==0:
    r=subprocess.run([sys.executable,'-m','phase2.checkpoint',key])
    if r.returncode:raise RuntimeError('Operational checkpoint failed; primary driver was not altered')
    seen[(key,stage)]=count;last_save=time.monotonic()
 write_json(ROOT/'evidence/supervisor-progress.json',dict(at=now(),models=states,primary_driver_alive=True))
 print(json.dumps(states),flush=True);time.sleep(45)
assert all(json.loads((ROOT/'results'/k/'manifest.json').read_text())['status']=='complete' for k in keys),'Driver stopped before all models completed; retained all outputs'
for module in ['phase2.verify_no_capture','phase2.audit','phase2.report','phase2.report_extras','phase2.pdf_report']:
 print('POSTPROCESS',module,flush=True);subprocess.run([sys.executable,'-m',module],check=True)
write_json(ROOT/'evidence/supervisor-progress.json',dict(at=now(),status='computational_and_supplemental_checks_complete',human_validation='pending',pdf_visual_review='pending'))
print('POSTPROCESS COMPLETE; final visual review and commit remain',flush=True)
