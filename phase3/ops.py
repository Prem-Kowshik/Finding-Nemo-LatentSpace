"""Operational checkpoints; no scientific selection or inference."""
import json,subprocess
from pathlib import Path
from nemo.common import now,write_json


def checkpoint(key):
    root=Path('phase3');models=[]
    for spec in json.loads((root/'models.json').read_text())['models']:
        p=root/'results'/spec['key']/'manifest.json'
        if p.exists():
            m=json.loads(p.read_text());models.append({k:m.get(k) for k in ['model_key','status','completed_base','completed_controls','started_at','last_update','completed_at']})
    write_json(root/'evidence/current-progress.json',dict(at=now(),models=models,human_validation='pending'))
    if subprocess.run(['git','diff','--cached','--quiet']).returncode:
        print('Checkpoint deferred: Git index has unrelated staged work',flush=True);return
    branch=subprocess.check_output(['git','branch','--show-current'],text=True).strip();assert branch=='phase3/assertion-aware-controls'
    subprocess.run(['git','add',str(root/'results'/key),str(root/'evidence/current-progress.json')],check=True)
    if subprocess.run(['git','diff','--cached','--quiet']).returncode:
        subprocess.run(['git','commit','-m',f'Checkpoint Phase 3 {key} measured outputs'],check=True)
        pushed=subprocess.run(['git','push','origin',branch])
        if pushed.returncode:
            write_json(root/'evidence/checkpoint-push-pending.json',dict(at=now(),model=key,returncode=pushed.returncode,action='git push origin '+branch,status='pending',inference='continues; local committed results retained'))
            print('Remote checkpoint push failed; local commit retained and inference continues',flush=True)
