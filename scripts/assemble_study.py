"""Assemble byte-identical selected runs; preserve all original attempts."""
import json
import shutil
import subprocess
from pathlib import Path
from nemo.runtime import get_models
from nemo.common import digest,write_json,now
root=Path(__file__).resolve().parents[1]
selected=root/'results/study-001'
selected.mkdir(exist_ok=False)
entries=[]
for spec in get_models():
    source=root/'results'/('run-002' if spec['key']=='qwen3-06b' else 'run-001')/spec['key']
    manifest=json.loads((source/'manifest.json').read_text())
    analysis=json.loads((source/'analysis_manifest.json').read_text())
    inter=json.loads((source/'intervention_summary.json').read_text())
    assert manifest['status']=='complete' and analysis['status']=='complete' and inter['status'] in ['complete','skipped']
    dest=selected/spec['key'];shutil.copytree(source,dest,ignore=shutil.ignore_patterns('.intervention.lock'))
    hashes={str(p.relative_to(source)):digest(p) for p in sorted(source.rglob('*')) if p.is_file() and p.name!='.intervention.lock'}
    assert all(digest(dest/name)==value for name,value in hashes.items())
    entries.append({'key':spec['key'],'model':spec['id'],'revision':spec['revision'],'source_run':str(source.relative_to(root)),
       'selected_run':str(dest.relative_to(root)), 'audit_source_root':'.' if spec['key']=='qwen3-06b' else 'evidence/source-snapshots/047586b',
       'source_sha256':manifest['source_sha256'],'artifacts_sha256':hashes})
write_json(root/'results/study-index.json',{'assembled_at':now(),'assembly_commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
    'primary_generations':720,'models':entries,'excluded_runs':[{'path':'results/run-001/qwen3-06b','base_generations':144,'reason':'Effective do_sample=True violates frozen greedy protocol; immutable historical attempt retained.'}],
    'protocol_amendment':'evidence/execution/protocol-amendment.md','human_review':'outstanding'})
print('Assembled five primary runs, byte-identical to indexed source runs.')
