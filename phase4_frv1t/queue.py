"""Wait behind Phase 3, then calibrate, freeze, execute and publish this separate study."""
import json,os,re,subprocess,sys,time,traceback
from pathlib import Path
from nemo.common import digest,write_json,now,append_jsonl
ROOT=Path('phase4_frv1t');ORIGINAL=Path(os.environ.get('NEMO_FINDINGNEMO_ROOT','/workspace/FindingNemo'))
def live(pid):
    try:return Path(f'/proc/{pid}/stat').read_text().split()[2]!='Z'
    except FileNotFoundError:return False

def active_inference():
    found=[]
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:args=p.joinpath('cmdline').read_bytes().decode().split('\0')
        except (OSError,UnicodeError):continue
        if any(x in args for x in ['phase3.run','phase3.smoke','phase3.patch_sanity','phase4_frv1t.execute']):found.append(int(p.name))
    return found

def publish(message):
    assert subprocess.check_output(['git','branch','--show-current'],text=True).strip()=='phase4/frv1t-robustness'
    subprocess.run(['git','add','phase4_frv1t'],check=True)
    if subprocess.run(['git','diff','--cached','--quiet']).returncode:subprocess.run(['git','commit','-m',message],check=True)
    subprocess.run(['git','push','origin','phase4/frv1t-robustness'],check=True)
    local=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/phase4/frv1t-robustness'],text=True).split()[0];assert local==remote

def tests(stage):
    command=[sys.executable,'-m','pytest','-q','phase3/test_scoring.py','phase3/test_design.py','phase4_frv1t/test_design.py']
    p=ROOT/'evidence'/f'tests-{stage}.log'
    with p.open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
    content=p.read_text();m=re.search(r'(\d+) passed',content);write_json(ROOT/'evidence'/f'tests-{stage}.json',dict(at=now(),command=command,returncode=r.returncode,passed=int(m[1]) if m else None,log_sha256=digest(p)));assert r.returncode==0

def freeze():
    assert not any((ROOT/'results').glob('*/outputs.jsonl')),'Never freeze after primary inference'
    estimates=[]
    for spec in json.loads((ROOT/'models.json').read_text())['models']:
        p=ROOT/'calibration'/spec['key'];m=json.loads((p/'manifest.json').read_text());assert m['status']=='complete' and m['completed']==6 and m['verification_count']==10
        rows=[json.loads(x) for x in (p/'outputs.jsonl').read_text().splitlines()];short=[r for r in rows if r['condition'] in ['adapted','style_control']];long=[r for r in rows if r['condition'].startswith('verbatim')]
        estimates.append(dict(model=spec['key'],short_seconds_per_output=sum(r['seconds'] for r in short)/len(short),long_seconds_per_output=sum(r['seconds'] for r in long)/len(long),projected_primary_generation_hours=(sum(r['seconds'] for r in short)/len(short)*216+sum(r['seconds'] for r in long)/len(long)*12)/3600,peak_rss_kib=m['peak_rss_kib'],output_tokens=m['output_tokens'],generation_seconds=m['generation_seconds'],censored=m['censored']))
    write_json(ROOT/'evidence/resource-budget.json',dict(at=now(),calibration_outputs_including_checks=32,models=estimates,estimated_primary_generation_hours=sum(x['projected_primary_generation_hours'] for x in estimates),caution='Six distinct calibration cases/model, not a confidence interval or deadline; no outcome-based tuning. Long-context no-hook equality and <=14GiB peak RSS passed.'))
    files=[ROOT/x for x in ['PROTOCOL.md','models.json','adaptations.json','source.py','corpus.py','execute.py','analysis.py','test_design.py','evidence/source-inventory.json','evidence/source-token-lengths.json','evidence/tokenizer-preflight.json','evidence/resource-budget.json']]+list((ROOT/'data').glob('*.json*'))+[Path(x) for x in ['phase3/runtime.py','phase3/scoring.py','phase3/analysis.py','phase3/corpus.py','phase3/evidence/requirements.freeze.txt','phase2/runtime.py','phase2/scoring.py','nemo/common.py']]
    write_json(ROOT/'freeze.json',dict(at=now(),classification='prospective_after_resource_calibration_before_primary_generation',files={str(p):digest(p) for p in sorted(files)},primary_outputs=456,in_run_verification=16,calibration_with_checks=32,source_commit='ac7bbb7cdfced32f82d730fa0049102ef6da72b5',operational_exclusions='queue, audit and presentation helpers may evolve; frozen scientific sources and original phases must not change.'))
    publish('Freeze FRV1T study after isolated cached-weight calibration')

def main():
    lock=ROOT/'evidence/queue.lock'
    if lock.exists() and live(int(lock.read_text())):raise RuntimeError('Existing live FRV1T queue; refusing duplicate')
    lock.write_text(str(os.getpid()))
    try:
        status=ROOT/'evidence/queue-status.json'
        while True:
            launch=json.loads((ORIGINAL/'phase3/evidence/launch.json').read_text())
            supervisor=int(launch['supervisor_pid'])
            if not live(supervisor):break
            write_json(status,dict(at=now(),status='waiting_for_phase3_supervisor',phase3_supervisor_pid=supervisor,phase4_model_inference_started=False));time.sleep(30)
        complete=ORIGINAL/'phase3/evidence/final-audit.json'
        assert complete.exists() and json.loads(complete.read_text())['status']=='computational_pass','Phase 3 computational completion not confirmed; stop queue'
        phase3_status=json.loads((ORIGINAL/'phase3/evidence/supervisor-status.json').read_text());assert phase3_status['status']=='complete_pending_assistant_visual_review',phase3_status
        assert not active_inference(),('Another inference worker remains active',active_inference())
        write_json(ROOT/'evidence/phase3-gate.json',dict(at=now(),status='passed',phase3_final_audit_sha256=digest(complete),phase3_supervisor=phase3_status,active_inference=[]))
        specs=json.loads((ROOT/'models.json').read_text())['models']
        if not (ROOT/'freeze.json').exists():
            for spec in specs:
                write_json(status,dict(at=now(),status='calibrating',model=spec['key']));subprocess.run([sys.executable,'-m','phase4_frv1t.execute','calibrate',spec['key']],check=True)
            tests('freeze');freeze()
        else:
            f=json.loads((ROOT/'freeze.json').read_text())
            for p,h in f['files'].items():assert digest(p)==h
            publish('Confirm frozen FRV1T protocol before resuming execution')
        for spec in specs:
            write_json(status,dict(at=now(),status='primary_running',model=spec['key']));subprocess.run([sys.executable,'-m','phase4_frv1t.execute','study',spec['key']],check=True)
        for module in ['phase4_frv1t.analysis','phase4_frv1t.audit']:subprocess.run([sys.executable,'-m',module],check=True)
        tests('release');subprocess.run([sys.executable,'-m','phase4_frv1t.report'],check=True)
        qa=json.loads((ROOT/'evidence/pdf-qa.json').read_text());assert not any(p['text_overflow'] for p in qa['pages'])
        write_json(status,dict(at=now(),status='computational_complete',primary=456,calibration_with_checks=32,in_run_verification=16,assistant_visual_review='pending',human_validation='pending'))
        publish('Publish FRV1T controlled study results, audits and report')
    except Exception:
        append_jsonl(ROOT/'evidence/queue-failures.jsonl',dict(at=now(),traceback=traceback.format_exc()));write_json(ROOT/'evidence/queue-status.json',dict(at=now(),status='failed',traceback=traceback.format_exc()));raise
    finally:
        if lock.exists() and lock.read_text()==str(os.getpid()):lock.unlink()
if __name__=='__main__':main()
