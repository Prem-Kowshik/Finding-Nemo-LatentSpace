"""Capture a consistent completed-batch prefix in Git without pausing inference.
Writes Git index blobs, never overwrites live output or manifest files.
"""
import json,subprocess,sys
from pathlib import Path
from datetime import datetime,timezone
from nemo.common import digest,write_json,now
key=sys.argv[1];out=Path('phase2/results')/key
assert subprocess.check_output(['git','branch','--show-current'],text=True).strip()=='phase2/semantic-heldout-study'
assert subprocess.run(['git','diff','--cached','--quiet']).returncode==0
m=json.loads((out/'manifest.json').read_text());n=m['completed_base'];assert m['status'] in ['base_running','interventions'] and (n<648 or m.get('completed_interventions',0)<420)
raw=(out/'outputs.jsonl').read_text().splitlines(keepends=True)[:n];rows=[json.loads(l) for l in raw];assert len(rows)==n
for r in rows:assert digest(out/r['activation_file'])==r['activation_sha256']
subprocess.run(['git','add',*[str(out/r['activation_file']) for r in rows]],check=True)
def blob(path,content):
 sha=subprocess.check_output(['git','hash-object','-w','--stdin'],input=content,text=True).strip()
 subprocess.run(['git','update-index','--add','--cacheinfo',f'100644,{sha},{path}'],check=True)
blob(out/'outputs.jsonl',''.join(raw));blob(out/'manifest.json',json.dumps(m,indent=2,sort_keys=True)+'\n')
if m['status']=='interventions':
 for name in ['behavior.json','analysis.json','predictions.json','intervention_plan.json','directions.npz','projection.npz','backtraces.json','repeat-audit.json','verification.jsonl']:
  if (out/name).exists():subprocess.run(['git','add',str(out/name)],check=True)
 for name,count in [('interventions.jsonl',m.get('completed_interventions',0)),('batch_companions.jsonl',m.get('completed_companion_controls',0))]:
  text=(out/name).read_text().splitlines(keepends=True)[:count];assert len(text)==count;blob(out/name,''.join(text))
seconds=sum(r['seconds'] for r in rows);elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(m['started_at'])).total_seconds()
receipt=dict(at=now(),model=key,status=m['status'],base=n,interventions=m.get('completed_interventions',0),allocated_base_generation_seconds=seconds,wall_seconds=elapsed,protocol_commit=m['protocol_commit'],note='Consistent completed-batch prefix captured directly in Git index. Live inference files are not changed.')
specs=json.loads(Path('phase2/models.json').read_text())['models'];keys=[x['key'] for x in specs]
proc=subprocess.check_output(['pgrep','-af','^/workspace/nemo-venv/bin/python -m phase2.run'],text=True).strip();pid=proc.split()[0]
progress=dict(receipt,completed_base_rows=n,completed_intervention_rows=m.get('completed_interventions',0),completed_companion_rows=m.get('completed_companion_controls',0),last_completed_batch_at=m.get('last_update'),last_completed_base_row_id=rows[-1]['id'],process=proc,process_status=subprocess.check_output(['ps','-p',pid,'-o','etime=,stat=,pcpu=,rss='],text=True).strip(),remaining_model_sequence=keys[keys.index(key)+1:],note='Read-only consistent progress snapshot; inference was not paused or restarted. Per-row wall timestamps are not recorded; the manifest timestamps each completed batch.')
health=progress['process_status'].split();assert proc.endswith(' '+key)
progress['process_health']=dict(elapsed=health[0],state=health[1],cpu_percent=float(health[2]),rss_kib=int(health[3]),rss_gib=int(health[3])/1048576)
progress['observed_throughput']=dict(completed_batches=n//3,base_generation_seconds=seconds,mean_batch_seconds=seconds/(n/3),base_rows_per_second=n/seconds,aggregate_output_token_ids_per_second=sum(len(r['output_ids']) for r in rows)/seconds,base_remaining_hours_at_observed_mean=(648-n)*seconds/n/3600,full_eligible_intervention_and_companion_hours_at_base_mean=648*seconds/n/3600,note='Timing sums recover completed paired-batch generation wall time. Output-token count includes EOS and sums across three rows. Remaining base time is a rough linear projection, not a confidence interval or deadline; future task lengths and contention may differ. Intervention stage occurs only if frozen eligibility passes. The next model has no actual evaluation-throughput estimate yet.')
write_json('phase2/evidence/current-progress.json',progress);subprocess.run(['git','add','phase2/evidence/current-progress.json'],check=True)
p=Path('phase2/evidence/checkpoints')/f"{key}-base{n:04d}-controls{m.get('completed_interventions',0):04d}.json";write_json(p,receipt);subprocess.run(['git','add',str(p)],check=True)
subprocess.run(['git','commit','-q','-m',f"Checkpoint {key}: {n} base and {m.get('completed_interventions',0)} primary controls"],check=True)
subprocess.run(['git','push','origin','phase2/semantic-heldout-study'],check=True)
receipt['commit']=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();print(json.dumps(receipt,indent=2))
