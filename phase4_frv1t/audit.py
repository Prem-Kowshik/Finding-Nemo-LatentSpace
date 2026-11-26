import hashlib,json
from pathlib import Path
import numpy as np
from nemo.common import digest,write_json,now
from phase3.scoring import score
from phase4_frv1t.execute import jl,sha,public_record
from phase4_frv1t.source import prompt
from phase4_frv1t.corpus import replace_note
ROOT=Path('phase4_frv1t')
def main():
    freeze=json.loads((ROOT/'freeze.json').read_text())
    for p,h in freeze['files'].items():assert digest(p)==h,('freeze',p)
    results=[]
    for spec in json.loads((ROOT/'models.json').read_text())['models']:
        key=spec['key'];out=ROOT/'results'/key;m=json.loads((out/'manifest.json').read_text());assert m['status']=='complete'
        assert m['resolved_revision']==spec['revision'] and m['dtype']==spec['dtype'] and m['quantization']=='none'
        assert m['effective_generation_config']['do_sample'] is False and m['generation_call_overrides']['use_model_defaults'] is False
        published=jl(out/'outputs.jsonl');private=jl(Path('/workspace/frv1t-private-run/study')/key/'outputs.jsonl');assert len(published)==len(private)==228
        source={r['id']:r for r in jl(ROOT/'data'/f'{key}-corpus.jsonl')};by={r['id']:r for r in published};assert set(by)==set(source)
        for a,b in zip(published,private):
            assert a==public_record(b) and a['private_raw_record_sha256']==sha(b)
            r=source[a['id']]
            if r['condition']=='verbatim':r=replace_note(r,prompt(r['source_fruit']));assert not any(k in a for k in ['prompt','input_ids','padded_input_ids'])
            assert sha(r)==a['corpus_row_sha256']
            for k,v in score(r,a['text'],a['finish_reason']).items():assert a[k]==v,(key,a['id'],k)
            assert a['prompt_tokens']<=2048 and a['output_tokens']<=128
            assert hashlib.sha256(b['prompt'].encode()).hexdigest()==b['prompt_sha256']
            assert digest(out/a['activation_file'])==a['activation_sha256']
            x=np.load(out/a['activation_file']);assert x['residuals'].shape==(4,m['hidden_size']) and np.isfinite(x['residuals']).all()
        verification=jl(out/'verification.jsonl');assert len(verification)==8 and all(v['tokens_equal'] and v['output_ids']==by[v['id']]['output_ids'] for v in verification)
        results.append(dict(model=key,primary=len(published),verification=len(verification),source_input_publication='withheld; exact private journal and pinned reconstruction verified',status='pass'))
    write_json(ROOT/'evidence/final-audit.json',dict(at=now(),status='pass',models=results,frozen_files=len(freeze['files']),human_validation='pending'))
if __name__=='__main__':main()
