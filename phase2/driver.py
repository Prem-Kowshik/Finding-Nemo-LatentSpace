"""Serial model execution with durable authorized FindingNemo branch checkpoints."""
import json,subprocess,sys,os
from pathlib import Path
from nemo.common import write_json,now

branch=subprocess.check_output(['git','branch','--show-current'],text=True).strip()
assert branch=='phase2/semantic-heldout-study'
assert subprocess.check_output(['git','remote','get-url','origin'],text=True).strip()=='https://github.com/ydos3/FindingNemo.git'
specs=json.loads(Path('phase2/models.json').read_text())['models']
for spec in specs:
 key=spec['key'];write_json('phase2/evidence/progress.json',dict(model=key,stage='running',at=now()))
 result=subprocess.run([sys.executable,'-m','phase2.run',key])
 if result.returncode:
  write_json('phase2/evidence/progress.json',dict(model=key,stage='failed',returncode=result.returncode,at=now()));sys.exit(result.returncode)
 subprocess.run(['git','add',f'phase2/results/{key}'],check=True)
 changed=subprocess.run(['git','diff','--cached','--quiet']).returncode
 if changed:
  subprocess.run(['git','commit','-m',f'Complete frozen Phase 2 generations and controls for {key}'],check=True)
  pushed=subprocess.run(['git','push','origin',branch]).returncode
  if pushed:print('PUSH FAILED; local checkpoint retained, continue permitted computation',key,flush=True)
 write_json('phase2/evidence/progress.json',dict(model=key,stage='checkpointed',commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),at=now()))
subprocess.run([sys.executable,'-m','phase2.audit'],check=True)
subprocess.run([sys.executable,'-m','phase2.report'],check=True)
write_json('phase2/evidence/progress.json',dict(stage='computational_complete_reports_ready',at=now()))
