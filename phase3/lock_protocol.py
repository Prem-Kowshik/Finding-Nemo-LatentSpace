"""Create the one-time protocol lock only after isolated resource checks and tests."""
import json,subprocess
from pathlib import Path
from nemo.common import digest,write_json,now
from phase3.corpus import build

ROOT=Path('phase3')
def main():
    assert not (ROOT/'freeze.json').exists(),'Never overwrite a freeze'
    assert not any((ROOT/'results').glob('*/outputs.jsonl')),'Evaluation already exists; cannot preregister retrospectively'
    tests=json.loads((ROOT/'evidence/tests-preflight.json').read_text());assert tests['returncode']==0
    for key in ['phi4-mini','qwen3-4b-2507']:
        m=json.loads((ROOT/'evidence/calibration'/key/'manifest.json').read_text());assert m['status']=='pass' and m['all_token_equal'] and m['base']==18
    patch=json.loads((ROOT/'evidence/calibration/phi4-mini-patch-sanity/manifest.json').read_text());assert patch['status']=='pass'
    rows,cal=build()
    for name,expected in [('corpus',rows),('calibration',cal)]:assert [json.loads(x) for x in (ROOT/'data'/f'{name}.jsonl').read_text().splitlines()]==expected
    changed=subprocess.check_output(['git','diff','--name-only','0b6e59cfb02bdf1a6efa096421fa8f11d5218769'],text=True).splitlines();assert all(p.startswith('phase3/') for p in changed)
    scientific=['phase3/'+x for x in ['PROTOCOL.md','models.json','__init__.py','corpus.py','scoring.py','runtime.py','interventions.py','analysis.py','run.py','test_scoring.py','test_design.py','data/corpus.jsonl','data/calibration.jsonl','data/manifest.json','evidence/requirements.freeze.txt','evidence/resource-budget.json']]+['nemo/common.py','phase2/runtime.py','phase2/scoring.py']
    write_json(ROOT/'freeze.json',dict(at=now(),classification='prospective_before_any_primary_evaluation',phase2_baseline_commit='0b6e59cfb02bdf1a6efa096421fa8f11d5218769',files={p:digest(p) for p in scientific},primary_output_ceiling=2232,base_outputs=1440,control_output_ceiling=792,in_run_engineering_outputs=16,calibration_outputs=70,scorer='phase3-assertions-v5',operational_exclusions='ops, driver, supervisor, reporting, finalization and audit helpers may evolve without changing scientific sources or outcomes. Broad runtime source inventories supplement, not replace, this lock.'))
    print('Protocol lock written; COMMIT AND PUSH BEFORE RUNNING EVALUATION')

if __name__=='__main__':main()
