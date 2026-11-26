"""One persistent serial driver followed by finalization; no duplicate inference."""
import subprocess,sys
from pathlib import Path
from nemo.common import write_json,now

def main():
    result=subprocess.run([sys.executable,'-m','phase3.driver'])
    if result.returncode:
        write_json('phase3/evidence/supervisor-status.json',dict(at=now(),status='driver_failed',returncode=result.returncode,action='inspect retained traces; do not launch a duplicate worker'));return result.returncode
    write_json('phase3/evidence/supervisor-status.json',dict(at=now(),status='finalizing'))
    result=subprocess.run([sys.executable,'-m','phase3.finalize'])
    write_json('phase3/evidence/supervisor-status.json',dict(at=now(),status='complete_pending_assistant_visual_review' if not result.returncode else 'finalization_failed',returncode=result.returncode))
    return result.returncode

if __name__=='__main__':sys.exit(main())
