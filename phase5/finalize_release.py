"""Serial post-run audits and draft PDF. Stops before required visual QA/upload."""
import datetime, fcntl, json, os, subprocess, sys, time, traceback
from pathlib import Path
R=Path('phase5'); E=R/'evidence'
def status(stage,**extra):
    (E/'release-status.json').write_text(json.dumps(dict(stage=stage,pid=os.getpid(),at=datetime.datetime.now(datetime.timezone.utc).isoformat(),**extra),indent=2)+'\n')
def call(cmd,log):
    with (E/log).open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
def commit(message):
    subprocess.run(['git','add','phase5'],check=True)
    if subprocess.run(['git','diff','--cached','--quiet']).returncode:
        subprocess.run(['git','commit','-m',message],check=True)
    subprocess.run(['git','push','origin','phase5/persistent-weight-edit'],check=True)
def main():
    lock=open('/tmp/findingnemo-phase5-release.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    status('waiting_for_existing_supervisor',no_inference_started=True)
    while True:
        s=json.loads((E/'supervisor-status.json').read_text())
        if s['stage']=='failed':raise RuntimeError('Original supervisor failed; preserve and diagnose before recovery')
        p=subprocess.run(['ps','-p',str(s['pid']),'-o','stat='],capture_output=True,text=True)
        if s['stage']=='computational_complete_report_pending' and (p.returncode or p.stdout.strip().startswith('Z')):break
        time.sleep(45)
    python=sys.executable
    for module in ['supplement','audit','state_audit']:
        status('audit_'+module);call([python,'-m','phase5.'+module],'release-'+module+'.log')
    status('release_tests');call([python,'-m','pytest','-q','phase5/test_design.py','phase3/test_scoring.py'],'release-tests.log')
    status('readable_report');call([os.environ['CODEX_PRIMARY_RUNTIME_PYTHON'],'-m','phase5.report_results'],'release-report.log')
    commit('Audit persistent weight edits and publish all paired results')
    status('prepare_cumulative_source');call([python,'-m','phase5.prepare_report'],'release-prepare-report.log')
    status('render_cumulative_pdf')
    marker=E/'pdf-marker.log'
    if not marker.exists():call([os.environ['CODEX_PRIMARY_RUNTIME_NODE'],'/home/agent/.codex/skills/builtins/pdf/container_tools/mark_artifact_operation_started.mjs','--operation-kind','create','--expected-output-count','1','--output-format','pdf'],'pdf-marker.log')
    call([os.environ['CODEX_PRIMARY_RUNTIME_PYTHON'],'phase5/report/build.py'],'release-pdf-build.log')
    status('visual_qa_required',no_library_upload_yet=True)
    commit('Render cumulative weight-edit report draft for full visual QA')
if __name__=='__main__':
    try:main()
    except Exception:
        status('failed',traceback=traceback.format_exc());raise
