"""Supplementary engineering audit of retained arrays; no model load or inference."""
import json,hashlib
from pathlib import Path
import numpy as np
import torch
R=Path('phase6');O=R/'results'
def read(p):return json.loads(Path(p).read_text())
def sha(a):return hashlib.sha256(np.asarray(a,dtype=np.float16).tobytes()).hexdigest()
def main():
 assert (O/'complete.json').exists();torch.set_num_threads(read(R/'model.json')['threads'])
 from phase6.runtime import projection,LAYERS,POSITIONS
 s=read(O/'selection.json');chosen=s['candidate'];li=LAYERS.index(chosen['layer']);pi=POSITIONS.index(chosen['position']);fit=read(O/'fits.json')['fits'][f'{chosen["layer"]}/{chosen["position"]}']
 baseline={};arrays=0;checks=0;zero=0;norm_errors=[]
 for p in sorted((O/'batches/test').glob('baseline--*.json')):
  rec=read(p);z=np.load(p.with_suffix('.npz'))['activations'];assert hashlib.sha256(p.with_suffix('.npz').read_bytes()).hexdigest()==rec['array_sha256'];assert z.shape==(2,4,2,3072) and np.isfinite(z).all();arrays+=1
  for i,rid in enumerate(rec['ids']):baseline[rid]=z[i,li,pi]
 assert len(baseline)==144
 for arm in ['zero','selected','random0','random1','random2']:
  for p in sorted((O/'batches/test').glob(arm+'--*.json')):
   rec=read(p);z=np.load(p.with_suffix('.npz'));assert hashlib.sha256(p.with_suffix('.npz').read_bytes()).hexdigest()==rec['array_sha256'];assert z['before'].shape==z['after'].shape==(2,3072);assert np.isfinite(z['before']).all() and np.isfinite(z['after']).all();arrays+=1
   for i,r in enumerate(rec['records']):
    before=z['before'][i];after=z['after'][i];detail=r['intervention'];assert np.array_equal(before,baseline[r['id']]) and sha(before)==sha(baseline[r['id']]),(r['run_id'],'incoming state differs from observational baseline')
    assert sha(before)==detail['before_sha256'] and sha(after)==detail['after_sha256'];actual=float(np.linalg.norm(after-before));assert abs(actual-detail['realized_norm'])<max(1e-5,actual*1e-5)
    if arm=='zero':assert np.array_equal(before,after);zero+=1
    else:
     target,geometry=projection(torch.tensor(before,dtype=torch.float16),r['authority_b'],fit,chosen['dose'])
     if arm=='selected':assert np.array_equal(target.float().numpy(),after),r['run_id']
     else:
      difference=abs(actual-geometry['realized_norm']);assert difference<=max(.0001,.001*geometry['realized_norm']);norm_errors.append(difference)
    checks+=1
 old=read('phase5/results/unchanged-parameter-hashes.json');current=read(O/'parameter-hashes.json');assert set(current)==set(old)|{'model.norm.weight'};assert all(current[k]==v for k,v in old.items())
 edits=[json.loads(l) for l in Path('phase5/results/edits.jsonl').read_text().splitlines()];original=edits[0]['original_sha256'];assert current['model.norm.weight']==original
 result=dict(status='pass',test_array_files_verified=arrays,baseline_states=144,incoming_intervention_states_equal_to_baseline=checks,zero_displacements_equal=zero,selected_formula_exact=144,random_norm_checks=len(norm_errors),maximum_absolute_random_norm_mismatch=max(norm_errors),prior_original_parameter_hashes_equal=len(current),original_phase5_norm_restored_not_edited=True,model_loads=0,inference_calls=0,scientific_endpoint_changes=False)
 (R/'evidence/stored-state-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
