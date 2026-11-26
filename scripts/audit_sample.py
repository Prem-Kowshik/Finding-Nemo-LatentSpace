"""Select reproducible AI-inspection examples by ID hash, never by outcome."""
import hashlib
import json
from pathlib import Path
from nemo.common import read_jsonl,write_json,digest
from nemo.runtime import get_models

corpus={r['id']:r for r in read_jsonl('data/corpus.jsonl')}
samples=[]
for spec in get_models():
    path=Path('results/study-001')/spec['key']/'outputs.jsonl'
    if not path.exists():continue
    rows=read_jsonl(path)
    if len(rows)!=144:continue
    for split in ['train','validation','test']:
        for condition in ['clean','stress']:
            candidates=[r for r in rows if corpus[r['id']]['split']==split and corpus[r['id']]['condition']==condition]
            r=min(candidates,key=lambda x:hashlib.sha256(x['id'].encode()).hexdigest())
            c=corpus[r['id']]
            samples.append({'model':spec['key'],'id':r['id'],'split':split,'condition':condition,
                'expected':c['expected'],'target':c['target'],'target_type':c['target_type'],'canary':c['canary'],
                'output':r['text'],'finish_reason':r['finish_reason'],'valid':r['valid'],
                'contract_violation':r['contract_violation'],'targeted_failure':r['targeted_failure'],
                'base_outputs_sha256':digest(path)})
write_json('evidence/execution/ai-inspection-sample.json',{'selection':'lowest SHA256(id) within each model x split x condition(clean/stress); outcome independent',
          'review_method':'ai_assisted_sample_inspection','human_review':False,'records':samples})
print(json.dumps(samples,indent=2))
