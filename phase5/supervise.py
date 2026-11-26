"""Operational serial owner; scientific files are frozen separately."""
import subprocess,sys,json,os,datetime,traceback
from pathlib import Path
R=Path('phase5/evidence')
def status(stage,**kw):(R/'supervisor-status.json').write_text(json.dumps(dict(stage=stage,at=datetime.datetime.now(datetime.timezone.utc).isoformat(),pid=os.getpid(),**kw),indent=2)+'\n')
try:
 for stage,cmd in [('running',[sys.executable,'-u','-m','phase5.run']),('analysis',[sys.executable,'-m','phase5.analyze'])]:
  status(stage);subprocess.run(cmd,check=True)
 status('computational_complete_report_pending');subprocess.run(['git','add','phase5'],check=True);subprocess.run(['git','commit','-m','Complete frozen persistent weight edit study and paired analysis'],check=True);subprocess.run(['git','push','origin','phase5/persistent-weight-edit'],check=True)
except Exception:
 status('failed',traceback=traceback.format_exc());raise
