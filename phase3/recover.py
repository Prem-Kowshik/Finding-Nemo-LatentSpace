"""Operational recovery checks; frozen inference sources and canonical rows are unchanged."""
import json,subprocess,sys,traceback
from pathlib import Path
from nemo.common import now,write_json,append_jsonl,digest
ROOT=Path('phase3');OUT=ROOT/'evidence/recovery-20261103T1227'

def verify():
    import numpy as np
    from phase3.runtime import Runner,group_batches
    frozen=json.loads((ROOT/'freeze.json').read_text())
    for p,h in frozen['files'].items():assert digest(p)==h
    key='qwen3-4b-2507';spec=next(s for s in json.loads((ROOT/'models.json').read_text())['models'] if s['key']==key)
    rows=[json.loads(x) for x in (ROOT/'data/corpus.jsonl').read_text().splitlines()];byid={r['id']:r for r in rows};base=[json.loads(x) for x in (ROOT/'results'/key/'outputs.jsonl').read_text().splitlines()];known={r['id']:r for r in base}
    runner=Runner(spec);write_json(OUT/'reload-manifest.json',dict(at=now(),**runner.manifest))
    first=group_batches(rows[:6])[0];last=[byid[r['id']] for r in base[-2:]]
    checks=[('first_repeat',None,first),('first_zero_middle',runner.layers[1],first),('first_zero_final',runner.layers[-1],first),('first_no_capture',None,first),('latest_repeat',None,last),('latest_no_capture',None,last)]
    for kind,layer,pair in checks:
        change=None if layer is None else dict(layer=layer,delta=np.zeros((2,runner.model.config.hidden_size),np.float32))
        rr,_,_=runner.generate(pair,change,capture='no_capture' not in kind)
        for r in rr:
            equal=r['output_ids']==known[r['id']]['output_ids'];append_jsonl(OUT/'verification.jsonl',dict(r,recovery_kind=kind,tokens_equal=equal,classification='supplemental_engineering_not_primary'));assert equal,(kind,r['id'],'post-interruption generation mismatch')
        print('Recovery check passed:',kind,flush=True)
    write_json(OUT/'verification.json',dict(at=now(),status='pass',outputs=12,all_token_equal=True,canonical_rows_reused=len(base),canonical_rows_added=0))

def main():
    if len(sys.argv)>1 and sys.argv[1]=='verify':verify();return
    try:
        subprocess.run([sys.executable,'-u','-m','phase3.recover','verify'],check=True)
        write_json(OUT/'status.json',dict(at=now(),status='verified_resuming_original_supervisor'))
        subprocess.run([sys.executable,'-u','-m','phase3.supervise'],check=True)
        write_json(OUT/'status.json',dict(at=now(),status='supervisor_completed'))
    except Exception:
        append_jsonl(OUT/'failures.jsonl',dict(at=now(),traceback=traceback.format_exc()));write_json(OUT/'status.json',dict(at=now(),status='failed',traceback=traceback.format_exc()));raise

if __name__=='__main__':main()
