import json,os,shutil
from pathlib import Path
models=[]
for p in Path('phase2/results').glob('*/manifest.json'):
 m=json.loads(p.read_text());models.append(dict(model=p.parent.name,status=m['status'],base=m.get('completed_base',0),interventions=m.get('completed_interventions',0),companions=m.get('completed_companion_controls',0),updated=m.get('last_update',m.get('started_at'))))
print(json.dumps(dict(models=models,base=sum(m['base'] for m in models),interventions=sum(m['interventions'] for m in models),disk_free_gib=round(shutil.disk_usage(os.environ.get('NEMO_WORKSPACE','/workspace')).free/2**30,2),memory_events=Path('/sys/fs/cgroup/memory.events').read_text().strip().replace('\n','; '))))
