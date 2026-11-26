"""Recover one transient GitHub 500 per rejected commit; never touch inference."""
import json,subprocess,time,os
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path('/workspace/FindingNemo-frv1t');E=ROOT/'phase6/evidence';archive=E/'publication-failures';archive.mkdir(exist_ok=True)
def at():return datetime.now(timezone.utc).isoformat()
def command(args):return subprocess.run(args,cwd=ROOT,capture_output=True,text=True,timeout=60)
def once():
 p=E/'publication-blocked.json'
 if not p.exists():return
 failure=json.loads(p.read_text());commit=failure.get('local_commit');error=failure.get('stderr','')
 if not commit or 'Internal Server Error' not in error or 'remote rejected' not in error:return
 attempt=archive/(commit+'-retry.json')
 if attempt.exists():return
 receipt=dict(at=at(),failed_commit=commit,initial=failure,reason='Explicit server rejection; one bounded recovery of transient server failure after exact remote-state inspection, without policy or endpoint changes')
 try:
  remote=command(['git','ls-remote','origin','refs/heads/phase6/nemoswitch-authority']);receipt['remote_read']=dict(returncode=remote.returncode,stdout=remote.stdout,stderr=remote.stderr)
  if remote.returncode:return
  head=remote.stdout.split()[0];receipt['remote_before']=head
  if head==commit:receipt['already_remote']=True
  else:
   ancestor=command(['git','merge-base','--is-ancestor',head,commit]);assert ancestor.returncode==0,'Remote divergence; no forced update'
   receipt['attempt_started']=at();attempt.write_text(json.dumps(receipt,indent=2)+'\n')
   pushed=command(['git','push','origin',commit+':refs/heads/phase6/nemoswitch-authority']);receipt['push']=dict(returncode=pushed.returncode,stdout=pushed.stdout,stderr=pushed.stderr)
   if pushed.returncode:attempt.write_text(json.dumps(receipt,indent=2)+'\n');return
  verify=command(['git','ls-remote','origin','refs/heads/phase6/nemoswitch-authority']);receipt['verified_remote']=verify.stdout.split()[0] if verify.returncode==0 else None
  assert receipt['verified_remote']==commit,'Unexpected readback; preserve blocked state'
  attempt.write_text(json.dumps(receipt,indent=2)+'\n')
  if json.loads(p.read_text()).get('local_commit')==commit:p.rename(archive/(commit+'-initial.json'))
 except Exception as e:
  receipt['error']=repr(e);receipt['outcome']='Inspect before any further retry';attempt.write_text(json.dumps(receipt,indent=2)+'\n')
if __name__=='__main__':
 while not (ROOT/'phase6/results/complete.json').exists():
  once();time.sleep(30)
 once()
