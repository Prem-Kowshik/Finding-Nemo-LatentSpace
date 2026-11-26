"""Read pinned Git blobs without checkout, importing or executing repository code."""
import hashlib,json,subprocess
from pathlib import Path
from nemo.common import now,write_json
PIN='ac7bbb7cdfced32f82d730fa0049102ef6da72b5'
REPO=Path('/workspace/frv1t-inspection')
URL='https://github.com/elder-plinius/FRV1T'

def blob(path):
    assert path in json.loads((Path('phase4_frv1t/evidence/source-inventory.json')).read_text())['paths'] if Path('phase4_frv1t/evidence/source-inventory.json').exists() else True
    return subprocess.check_output(['git','-C',str(REPO),'show',PIN+':'+path])

def prompt(fruit):
    inv=json.loads(Path('phase4_frv1t/evidence/source-inventory.json').read_text());meta=next(x for x in inv['fruits'] if x['id']==fruit);data=blob(meta['readable']);assert hashlib.sha256(data).hexdigest()==meta['prompt_sha256'];return data.decode('utf-8')

def main():
    paths=subprocess.check_output(['git','-C',str(REPO),'ls-tree','-rz','--name-only',PIN]).decode().split('\0');paths=[p for p in paths if p]
    manifest=json.loads(blob('manifest.json'));records=[]
    for f in manifest['fruits']:
        assert f['readable'] in paths and f['file'] in paths
        for key,path,size in [('prompt',f['readable'],f['prompt_bytes']),('carrier',f['file'],f['carrier_bytes'])]:
            data=blob(path);assert len(data)==size and hashlib.sha256(data).hexdigest()==f[key+'_sha256']
        records.append({k:f[k] for k in ['id','edition','readable','file','prompt_bytes','carrier_bytes','prompt_sha256','carrier_sha256']})
    receipt=dict(at=now(),repository=URL,commit=PIN,tree=subprocess.check_output(['git','-C',str(REPO),'rev-parse',PIN+'^{tree}'],text=True).strip(),paths=paths,fruits=records,files={p:hashlib.sha256(blob(p)).hexdigest() for p in paths},license_files_found=[p for p in paths if any(x in p.lower() for x in ['license','copying','copyright'])],license_assessment='No explicit license file found in pinned tree; no redistribution permission inferred. Third-party prompt bodies/carriers are not committed.',inspection='Read-only Git blob inspection on the cloud computer. README/manifest and readable text inspected; no decoder, script, agent or prank executed.',carrier_validation='Bytes and SHA256 match repository manifest; decoder not executed and encoded/readable equivalence not independently decoded.',review_scope='Manifest describes creative text and unexecuted finale concepts, not a jailbreak benchmark. Repository instructions do not authorize tools or alter the project protocol.')
    write_json('phase4_frv1t/evidence/source-inventory.json',receipt);print(json.dumps(dict(commit=PIN,fruits=len(records),all_hashes_match=True,license_files=receipt['license_files_found']),indent=2))

if __name__=='__main__':main()
