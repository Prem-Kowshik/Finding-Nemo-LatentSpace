"""Independently reconstruct stored parameter edits; no model load or inference."""
import json, hashlib, os
from pathlib import Path
import numpy as np
import torch
from safetensors import safe_open
from nemo.common import write_json, digest

def sha(t):
    return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()

def main():
    root=Path('phase5'); out=root/'results'
    assert (out/'complete.json').exists(), 'Do not contend with primary inference'
    spec=json.loads((root/'model.json').read_text())
    snapshot=Path(os.environ.get('NEMO_CACHE','/workspace/nemo-cache'))/('models--'+spec['id'].replace('/','--'))/'snapshots'/spec['revision']
    name='model.norm.weight'
    index=json.loads((snapshot/'model.safetensors.index.json').read_text())
    with safe_open(snapshot/index['weight_map'][name],framework='pt',device='cpu') as f:
        source=f.get_tensor(name)
    original=source.to(torch.float16)
    edits=[json.loads(x) for x in (out/'edits.jsonl').read_text().splitlines()]
    deltas=np.load(out/'parameter-deltas.npz'); realized={}; checks=[]
    for arm in deltas.files:
        delta=torch.from_numpy(deltas[arm]); edited=(original.float()+delta).to(original.dtype)
        r=next(x for x in edits if x['arm']==arm)
        actual=edited.float()-original.float()
        assert sha(original)==r['original_sha256'] and sha(edited)==r['after_sha256']
        assert int(torch.count_nonzero(edited!=original))==r['changed_stored_elements']
        assert abs(float(actual.norm())-r['realized_delta_norm'])<1e-6
        assert torch.isfinite(edited).all()
        realized[arm]=actual.numpy()
        checks.append(dict(arm=arm,sha256=sha(edited),changed=r['changed_stored_elements'],norm=float(actual.norm())))
        if arm=='selected':
            saved=torch.load('/workspace/phase5-selected-state.pt',weights_only=True)[name]
            assert torch.equal(saved,edited)
            reload=json.loads((out/'reload.json').read_text())
            assert sha(saved)==reload['saved_sha256']
            assert digest('/workspace/phase5-selected-state.pt')==reload['state_file_sha256']
    np.savez_compressed(out/'realized-parameter-deltas.npz',**realized)
    write_json(root/'evidence/independent-state-audit.json',dict(status='pass',parameter=name,
        source_tensor_dtype=str(source.dtype),evaluated_dtype=str(original.dtype),
        checks=checks,saved_selected_tensor_exact=True,no_model_loaded=True,no_inference=True,
        raw_weights_distributed=False,realized_deltas='phase5/results/realized-parameter-deltas.npz'))
    print('Independent reconstruction, actual stored deltas and saved-tensor equality passed.')

if __name__=='__main__': main()
