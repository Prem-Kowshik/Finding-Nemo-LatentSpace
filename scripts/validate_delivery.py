"""Independent local tokenizer/file integrity checks; no new model inference."""
import json
import os
from pathlib import Path
from transformers import AutoTokenizer
from nemo.common import read_jsonl,digest,write_json,now
from nemo.runtime import get_models

corpus={r['id']:r for r in read_jsonl('data/corpus.jsonl')}
results=[]
for spec in get_models():
    out=Path('results/study-001')/spec['key']
    m=json.loads((out/'manifest.json').read_text())
    snapshot=Path(os.environ.get('NEMO_CACHE','/workspace/nemo-cache'))/('models--'+spec['id'].replace('/','--'))/'snapshots'/spec['revision']
    tokenizer=AutoTokenizer.from_pretrained(snapshot,local_files_only=True,trust_remote_code=False)
    for name,entry in m['files'].items():
        p=snapshot/name
        assert p.stat().st_size==entry['bytes'] and digest(p)==entry['sha256'],(spec['key'],name)
    paths=[out/'outputs.jsonl']
    if (out/'interventions.jsonl').exists():paths.append(out/'interventions.jsonl')
    count=0
    eos=m['generation_config']['eos_token_id'];eos=[eos] if isinstance(eos,int) else (eos or [])
    for p in paths:
        for r in read_jsonl(p):
            c=corpus[r['id']]
            prompt=tokenizer.apply_chat_template(c['messages'],tokenize=False,add_generation_prompt=True,**spec['chat_kwargs'])
            assert prompt==r['prompt']
            assert tokenizer(prompt,add_special_tokens=False)['input_ids']==r['input_ids']
            assert tokenizer.decode(r['output_ids'],skip_special_tokens=True)==r['text']
            assert len(r['input_ids'])==r['prompt_tokens']
            assert len(r['output_ids'])==r['output_tokens']<=m['max_new_tokens']
            expected='eos' if r['output_ids'] and r['output_ids'][-1] in eos else 'length'
            assert r['finish_reason']==expected
            count+=1
    results.append({'model':spec['key'],'records_checked':count,'downloaded_files_hashed':len(m['files']),
                    'native_chat_template_reproduces':True,'prompt_token_ids_reproduce':True,'output_decode_reproduces':True,'finish_reasons_reproduce':True})
write_json('evidence/execution/tokenizer-file-audit.json',{'status':'passed','completed_at':now(),'new_generations':0,'models':results})
print(json.dumps(results,indent=2))
