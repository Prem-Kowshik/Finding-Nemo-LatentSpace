"""Strict five-run audit using each run's content-bound original source version."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from nemo.common import digest,write_json
from nemo.runtime import get_models
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--require-five',action='store_true');p.add_argument('--require-computational',action='store_true');p.add_argument('--require-study',action='store_true');args=p.parse_args()
index=json.loads((root/'results/study-index.json').read_text())
assert {e['key'] for e in index['models']}=={s['key'] for s in get_models()}
assert len(index['models'])==5
config_audit=json.loads((root/'evidence/execution/generation-config-diagnosis.json').read_text())
config_by_key={r['model']:r for r in config_audit['models']}
results=[]
code='''import json,sys
import nemo.audit as a
spec=next(s for s in a.get_models() if s['key']==sys.argv[2])
a.get_models=lambda:[spec]
print(json.dumps(a.audit(sys.argv[1])))
'''
for entry in index['models']:
    out=root/entry['selected_run'];source=root/entry['source_run']
    for name,h in entry['artifacts_sha256'].items():
        assert digest(out/name)==h and digest(source/name)==h,(entry['key'],name)
    m=json.loads((out/'manifest.json').read_text())
    assert m['source_sha256']==entry['source_sha256']
    if entry['key']=='qwen3-06b':
        assert m['effective_generation_config']['do_sample'] is False
        assert m['generation_call_overrides']=={'use_model_defaults':False,'do_sample':False,'num_beams':1,'repetition_penalty':1.0}
    else:
        cfg=config_by_key[entry['key']]
        assert cfg['old_effective_do_sample'] is False and all(cfg['other_effective_fields_equal'].values())
    cwd=root/entry['audit_source_root']
    env=os.environ.copy();env['PYTHONPATH']=str(cwd)
    completed=subprocess.run([sys.executable,'-c',code,str(out.parent),entry['key']],cwd=cwd,env=env,capture_output=True,text=True,check=True)
    result=json.loads(completed.stdout)
    assert result['complete_models']==[entry['key']] and result['completed_generations']==144
    results.append({'key':entry['key'],'audit_source_root':entry['audit_source_root'],'base_generations':144,**result['study_stages'][entry['key']]})
base=len(results)==5
computational=base and all(r['computational_stages_complete'] for r in results)
full=computational and all(r['full_study_complete'] for r in results)
report={'primary_collection':'results/study-001','base_generations':sum(r['base_generations'] for r in results),'five_model_requirement_satisfied':base,
        'computational_stages_complete':computational,'full_study_requirement_satisfied':full,'human_review':'outstanding' if not full else 'complete','models':results,
        'checks':'selected-source artifact equality; source-version hashes; corpus/splits; pinned models; effective greedy decoding; outputs/activation hashes; analysis/intervention provenance; directions; arms; sham equality; human-review evidence'}
print(json.dumps(report,indent=2))
if (args.require_five and not base) or (args.require_computational and not computational) or (args.require_study and not full):sys.exit(2)
