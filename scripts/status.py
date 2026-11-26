"""Read-only execution progress, without inspecting outcome labels."""
import json
from pathlib import Path
from datetime import datetime, timezone

for out in sorted(list(Path('results/run-001').glob('*'))+list(Path('results/run-002').glob('*'))):
    if not (out / 'manifest.json').exists():
        continue
    m = json.loads((out / 'manifest.json').read_text())
    outputs = [json.loads(s) for s in (out / 'outputs.jsonl').read_text().splitlines()] if (out / 'outputs.jsonl').exists() else []
    seconds = sum(r['seconds'] for r in outputs)
    tokens = sum(r['output_tokens'] for r in outputs)
    status = {'model':str(out), 'status':m['status'], 'base_generations':len(outputs), 'generation_seconds':round(seconds,2), 'output_tokens':tokens, 'tokens_per_second':round(tokens/seconds,2) if seconds else None, 'elapsed_seconds':round((datetime.now(timezone.utc)-datetime.fromisoformat(m['started_at'])).total_seconds(),1)}
    if (out/'analysis_manifest.json').exists():
        status['analysis']=json.loads((out/'analysis_manifest.json').read_text())['status']
    if (out/'intervention_summary.json').exists():
        i=json.loads((out/'intervention_summary.json').read_text())
        status['intervention_status']=i['status']
        status['intervention_generations']=i['completed_generations']
    print(json.dumps(status))
