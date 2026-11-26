"""Supplemental calibration of exact nonzero patches; excludes evaluation corpus."""
import json,resource,sys
from pathlib import Path
import numpy as np
from nemo.common import append_jsonl,write_json,now
from phase3.runtime import Runner,group_batches


def main():
    key=sys.argv[1];spec=next(s for s in json.loads(Path('phase3/models.json').read_text())['models'] if s['key']==key)
    out=Path('phase3/evidence/calibration')/(key+'-patch-sanity');out.mkdir(exist_ok=False)
    r=Runner(spec);write_json(out/'manifest.json',dict(r.manifest,status='running',started_at=now()))
    rows=[json.loads(x) for x in Path('phase3/data/calibration.jsonl').read_text().splitlines()];batch=group_batches(rows[:6])[0]
    base,source,_=r.generate(batch)
    for x in base:append_jsonl(out/'outputs.jsonl',dict(x,kind='base'))
    for kind,layer in [('repeat',None),('zero_middle',r.layers[1]),('zero_final',r.layers[-1]),('no_capture',None)]:
        delta=None if layer is None else dict(layer=layer,delta=np.zeros((2,r.model.config.hidden_size),np.float32))
        rr,_,_=r.generate(batch,delta,capture=kind!='no_capture')
        for x,b in zip(rr,base):
            equal=x['output_ids']==b['output_ids'];append_jsonl(out/'outputs.jsonl',dict(x,kind=kind,tokens_equal=equal));assert equal
    for li in [1,len(r.layers)-1]:
        d=source[0,li]-source[1,li];target=np.stack([source[0,li]+d,source[0,li]])
        rr,_,actual=r.generate(batch,dict(layer=r.layers[li],delta=np.stack([d,d]),replacement_targets=target))
        exact=np.array_equal(actual['after'][1],source[0,li]);assert exact
        for x in rr:append_jsonl(out/'outputs.jsonl',dict(x,kind='nonzero_patch',stress_target_exact=exact))
        np.savez_compressed(out/f'patch-{r.layers[li]}.npz',**actual,requested_delta=d)
    write_json(out/'manifest.json',dict(r.manifest,status='pass',completed_at=now(),outputs=14,all_token_checks_equal=True,all_nonzero_patch_targets_exact=True,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,classification='Additional calibration after exact target-replacement operator was implemented; old calibration retained.'))
    print(key,'PATCH SANITY PASS',flush=True)


if __name__=='__main__':main()
