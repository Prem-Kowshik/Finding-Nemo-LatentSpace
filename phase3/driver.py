"""Serial model owner; never starts a duplicate worker or changes the protocol."""
import json,os,subprocess,sys
from pathlib import Path
from nemo.common import write_json,now


def main():
    lock=Path('phase3/evidence/driver.lock')
    if lock.exists():
        pid=int(lock.read_text())
        try:os.kill(pid,0)
        except ProcessLookupError:pass
        else:raise RuntimeError(f'Existing Phase 3 driver PID {pid}; refusing duplicate')
    lock.write_text(str(os.getpid()))
    try:
        for spec in json.loads(Path('phase3/models.json').read_text())['models']:
            subprocess.run([sys.executable,'-m','phase3.run',spec['key']],check=True)
        write_json('phase3/evidence/driver-complete.json',dict(at=now(),status='all_model_runs_complete',final_report_and_audit='pending'))
    finally:
        if lock.exists() and lock.read_text()==str(os.getpid()):lock.unlink()


if __name__=='__main__':main()
