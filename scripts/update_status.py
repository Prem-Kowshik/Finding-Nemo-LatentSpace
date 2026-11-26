"""Publish observed progress without altering experimental artifacts."""
import json
from pathlib import Path
from nemo.common import now,write_json
from nemo.runtime import get_models

models=[]
for spec in get_models():
    out=(Path('results/study-001')/spec['key']) if Path('results/study-001').exists() else (Path('results')/('run-002' if spec['key']=='qwen3-06b' else 'run-001')/spec['key'])
    m=json.loads((out/'manifest.json').read_text()) if (out/'manifest.json').exists() else {}
    i=json.loads((out/'intervention_summary.json').read_text()) if (out/'intervention_summary.json').exists() else {}
    a=json.loads((out/'analysis_manifest.json').read_text()) if (out/'analysis_manifest.json').exists() else {}
    recorded=sum(len(p.read_text().splitlines()) for p in (out/'intervention_attempts').glob('attempt-*/outputs.jsonl'))
    models.append({'model':spec['id'],'key':spec['key'],'revision_requested':spec['revision'],'revision_loaded':m.get('resolved_revision'),
        'status':m.get('status','not_started'),'completed_generations':m.get('completed_generations',0),
        'analysis_status':a.get('status','not_started'),'intervention_status':i.get('status','not_started'),
        'completed_intervention_generations':i.get('completed_generations',0),'recorded_intervention_attempt_generations':recorded,'intervention_error':i.get('error'),'summary':str(out/'summary.json') if a.get('status')=='complete' else None})
complete=sum(m['status']=='complete' for m in models)
computational=complete==5 and all(m['analysis_status']=='complete' and m['intervention_status'] in ['complete','skipped'] for m in models)
x={'status':'computational_complete_human_review_outstanding' if computational else ('base_complete_downstream_incomplete_human_review_outstanding' if complete==5 else 'partial_actual_execution'), 'observed_at':now(),
   'completed_model_runs':complete,'completed_generations':sum(m['completed_generations'] for m in models),
   'completed_intervention_generations':sum(m['completed_intervention_generations'] for m in models),'recorded_intervention_attempt_generations':sum(m['recorded_intervention_attempt_generations'] for m in models),'computational_stages_complete':computational,
   'excluded_original_sampled_base_generations':144,'historical_rejected_control_generations':1,'diagnostic_replay_generations':29,'separate_smoke_generations':5,'human_review':'outstanding','full_study_complete':False,'current_download_blocker':None,
   'historical_download_blocker':'../evidence/download_blocker.json','historical_availability':'../evidence/execution/pre-execution-availability.json','models':models}
write_json('results/availability.json',x)
print(json.dumps({k:v for k,v in x.items() if k!='models'},indent=2))
