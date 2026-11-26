import json
from pathlib import Path
for spec in json.loads(Path('phase2/models.json').read_text())['models']:
 p=Path('phase2/results')/spec['key']/'manifest.json'
 if p.exists():
  m=json.loads(p.read_text());print(spec['key'],m['status'],'base',m.get('completed_base',0),'interventions',m.get('completed_interventions',0),m.get('last_update',m.get('started_at')))
 else:print(spec['key'],'not_started')
