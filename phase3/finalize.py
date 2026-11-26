"""Queued post-run verification/report publication; does not run model inference."""
import json,os,re,subprocess,sys,time,traceback
from pathlib import Path
from nemo.common import write_json,now,digest,append_jsonl

ROOT=Path('phase3')
def main():
    status=ROOT/'evidence/finalization-status.json'
    write_json(status,dict(at=now(),status='auditing'))
    try:
        subprocess.run([sys.executable,'-m','phase3.audit'],check=True)
        command=[sys.executable,'-m','pytest','-q','tests','phase2/tests.py','phase3/test_scoring.py','phase3/test_design.py']
        start=time.perf_counter()
        with (ROOT/'evidence/tests-release.log').open('w') as log:result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        content=(ROOT/'evidence/tests-release.log').read_text();passed=re.search(r'(\d+) passed',content)
        write_json(ROOT/'evidence/tests-release.json',dict(at=now(),command=command,returncode=result.returncode,passed=int(passed[1]) if passed else None,wall_seconds=time.perf_counter()-start,log_sha256=digest(ROOT/'evidence/tests-release.log')))
        assert result.returncode==0,'Release tests failed; retain log and stop publication'
        write_json(status,dict(at=now(),status='building_reports'))
        subprocess.run([sys.executable,'-m','phase3.report'],check=True)
        qa=json.loads((ROOT/'evidence/pdf-qa.json').read_text());assert len(qa['pages'])==6
        assert not any(p['text_overflow'] for p in qa['pages']),'PDF text overflow requires correction'
        # Raster inspection is deliberately left pending for the assistant. This
        # receipt must not pretend that automated bounding-box checks are visual QA.
        write_json(status,dict(at=now(),status='computational_release_complete',visual_inspection='pending',human_validation='pending'))
        changed=subprocess.check_output(['git','diff','--name-only','0b6e59cfb02bdf1a6efa096421fa8f11d5218769'],text=True).splitlines();assert all(p.startswith('phase3/') for p in changed)
        assert subprocess.check_output(['git','branch','--show-current'],text=True).strip()=='phase3/assertion-aware-controls'
        files={str(p):digest(p) for p in sorted((ROOT/'reports').rglob('*')) if p.is_file()}
        write_json(ROOT/'evidence/release-artifacts.json',dict(at=now(),files=files,human_validation='pending',pdf_visual_review='pending',scientific_freeze_sha256=digest(ROOT/'freeze.json')))
        subprocess.run(['git','add','phase3'],check=True)
        if subprocess.run(['git','diff','--cached','--quiet']).returncode:subprocess.run(['git','commit','-m','Publish measured Phase 3 results, audits and six-page report'],check=True)
        subprocess.run(['git','push','origin','phase3/assertion-aware-controls'],check=True)
        print('PHASE3_COMPUTATIONAL_RELEASE_COMPLETE; assistant visual review pending',flush=True)
    except Exception:
        append_jsonl(ROOT/'evidence/finalization-failures.jsonl',dict(at=now(),traceback=traceback.format_exc()));write_json(status,dict(at=now(),status='failed',traceback=traceback.format_exc()));raise

if __name__=='__main__':main()
