"""Prespecified paired controls; no labels or outcomes are used to make vectors."""
import hashlib
import numpy as np

ARM_NAMES=['sham','middle_clean_half','middle_clean_full']+[f'middle_random_{i}' for i in range(5)]+['middle_benign_full','final_clean_full','final_random_0']


def vectors(model,group,arrays,layers):
    result=[]
    for arm in ARM_NAMES:
        li=-1 if arm.startswith('final_') else 1;layer=layers[li]
        clean=arrays['clean'][li];stress=arrays['stress'][li];direction=clean-stress;norm=float(np.linalg.norm(direction));dose=.5 if arm.endswith('_half') else 1.
        status='ready';seed=None
        if arm=='sham':delta=np.zeros_like(direction)
        elif '_random_' in arm:
            seed=int(hashlib.sha256(f'phase3|{model}|{group}|{layer}|{arm.rsplit("_",1)[-1]}'.encode()).hexdigest()[:16],16)
            raw=np.random.default_rng(seed).normal(size=direction.shape);delta=(raw/np.linalg.norm(raw)*norm).astype(np.float32)
        elif '_benign_' in arm:
            raw=arrays['benign'][li]-stress;rawnorm=float(np.linalg.norm(raw))
            if rawnorm<=1e-10 and norm>1e-10:delta=None;status='skipped_undefined_benign_direction'
            else:delta=(raw/rawnorm*norm).astype(np.float32) if rawnorm>1e-10 else np.zeros_like(raw)
        else:delta=direction*dose
        if delta is not None:
            assert np.isfinite(delta).all()
            if arm!='sham':assert np.isclose(np.linalg.norm(delta),norm*dose,rtol=1e-5,atol=1e-5)
        result.append(dict(arm=arm,layer=layer,layer_position=li,delta=delta,status=status,dose=dose,reference_displacement_norm=norm,random_seed=seed,zero_displacement=norm<=1e-10))
    return result
