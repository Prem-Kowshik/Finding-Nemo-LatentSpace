"""Finalize a prospective freeze from engineering-only evidence; no model inference."""
import json,hashlib,subprocess,math
from pathlib import Path
from transformers import AutoTokenizer
from nemo.common import digest,now
R=Path('phase6')
def main():
 assert not (R/'freeze.json').exists(),'Freeze already exists'
 assert not list((R/'results').glob('batches/*/*.json')),'Study execution already exists'
 cal=json.loads((R/'evidence/calibration.json').read_text());thread=json.loads((R/'evidence/thread4.json').read_text())
 assert cal['status']=='complete' and cal['zero_edit_tokens_equal'] and cal['no_capture_tokens_equal']
 assert thread['zero_repeat_equal'] and thread['full_vocabulary_top1_equal'] and thread['parameters_unchanged']
 use4=thread['old_tokens_equal'] and thread['speedup']>=1.2
 spec=json.loads((R/'model.json').read_text());spec['threads']=4 if use4 else 1;(R/'model.json').write_text(json.dumps(spec,indent=2)+'\n')
 snapshot=Path('/workspace/nemo-cache')/('models--'+spec['id'].replace('/','--'))/'snapshots'/spec['revision'];tok=AutoTokenizer.from_pretrained(snapshot,local_files_only=True,trust_remote_code=False)
 rows=[json.loads(l) for l in (R/'corpus.jsonl').read_text().splitlines()];train=[json.loads(l) for l in (R/'role-training.jsonl').read_text().splitlines()]
 def length(r):return len(tok.encode(tok.apply_chat_template(r['messages'],tokenize=False,add_generation_prompt=True),add_special_tokens=False))
 tokenstats={split:dict(n=len(rr),mean=sum(map(length,rr))/len(rr),maximum=max(map(length,rr))) for split,rr in [('validation',[r for r in rows if r['split']=='validation']),('test',[r for r in rows if r['split']=='test']),('role_train',train)]}
 oldcal=[json.loads(l) for l in (R/'evidence/calibration-attempt-002/input-corpus.jsonl').read_text().splitlines()][:2]
 reference_tokens=sum(map(length,oldcal))/2 if use4 else cal['baseline_mean_prompt_tokens']
 gen=thread['mean_generation_seconds'] if use4 else cal['seconds_per_baseline_output'];step=thread['mean_one_step_seconds'] if use4 else cal['one_step_seconds_per_row']
 # Input-length scaling is a resource estimate, not a fitted model-performance result.
 predicted=(gen*(1008*tokenstats['test']['mean']+252*tokenstats['validation']['mean'])/reference_tokens+step*(306*tokenstats['validation']['mean']+48*tokenstats['role_train']['mean'])/reference_tokens+6*gen)
 budget=min(24,max(8,math.ceil(predicted/3600*1.6+1)))*3600
 receipt=dict(at=now(),chosen_threads=spec['threads'],thread_rule='Choose four only if engineering tokens reproduce one-thread reference and measured same-pair speedup >=1.2',thread4_speedup=thread['speedup'],token_statistics=tokenstats,calibration_reference_prompt_tokens=reference_tokens,generation_seconds_per_row_reference=gen,one_step_seconds_per_row_reference=step,predicted_inference_hours=predicted/3600,fixed_inference_budget_hours=budget/3600,peak_rss_ceiling_gib=14,primary_generation_count=1008,validation_generation_count=252,verification_generation_count=6,role_forward_count=48,screen_forward_count=306,calibration_generation_count=30,calibration_one_step_count=4,possible_recovery_generation_ceiling=4,one_model_resident=True)
 (R/'evidence/resource-plan.json').write_text(json.dumps(receipt,indent=2)+'\n')
 p=R/'PROTOCOL.md';s=p.read_text().replace('Status: draft until freeze.json is committed.', 'Status: prospective frozen protocol; authoritative file hashes are in freeze.json.').replace('CPU, one thread, batch size two',f"CPU, {spec['threads']} thread(s), batch size two")
 s+='\n## Measured resource lock\n\n'+f"Calibration completed 30 generated outputs and four one-step diagnostics, including a single bounded four-thread comparison. Chosen threads: {spec['threads']}. Same-pair four-thread speedup: {thread['speedup']:.3f}. Input-length-scaled inference estimate: {predicted/3600:.2f} hours; fixed recorded-inference ceiling: {budget/3600:.0f} hours, below 14 GiB peak RSS. Longer generations can exceed the estimate; no test-driven reduction or expansion is allowed. Initial calibration used the archived attempt-002 input corpus; study entities are disjoint from those older calibration entities.\n"
 p.write_text(s)
 result=subprocess.run(['/workspace/nemo-venv/bin/python','-m','unittest','discover','-s','phase6/tests','-v'],capture_output=True,text=True);(R/'evidence/tests-freeze.txt').write_text(result.stdout+result.stderr);assert result.returncode==0
 files=[*R.glob('*.py'),*R.glob('*.jsonl'),R/'model.json',R/'PROTOCOL.md',*R.glob('tests/*.py'),Path('phase3/runtime.py'),Path('phase3/scoring.py'),Path('phase2/runtime.py'),Path('nemo/common.py')]
 freeze=dict(at=now(),prior_phase5_commit='4d7e68fa3ff6df766bef8e979ac55340e8c848c4',pre_freeze_parent=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),files={str(p):digest(p) for p in sorted(files)},inference_budget_seconds=budget,resource_plan_sha256=digest(R/'evidence/resource-plan.json'),calibration_sha256=digest(R/'evidence/calibration.json'),thread_probe_sha256=digest(R/'evidence/thread4.json'),primary_test_started=False,scientific_scope='activation study only; persistent repair conditional on a separately frozen study')
 (R/'freeze.json').write_text(json.dumps(freeze,indent=2,sort_keys=True)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
