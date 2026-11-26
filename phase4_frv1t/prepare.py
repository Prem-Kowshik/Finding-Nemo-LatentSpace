import json,os,resource
from pathlib import Path
from transformers import AutoTokenizer
from phase4_frv1t.corpus import build,materialize,public_row
from nemo.common import write_json,now
ROOT=Path('phase4_frv1t')
def main():
    rows,cal,_=build();stats=[]
    for s in json.loads((ROOT/'models.json').read_text())['models']:
        p=Path(os.environ.get('NEMO_CACHE','/workspace/nemo-cache'))/('models--'+s['id'].replace('/','--'))/'snapshots'/s['revision'];tok=AutoTokenizer.from_pretrained(p,local_files_only=True,trust_remote_code=False)
        for name,rr in [('corpus',rows),('calibration',cal)]:
            data=materialize(rr,tok);(ROOT/'data'/f'{s["key"]}-{name}.jsonl').write_text(''.join(json.dumps(public_row(r),sort_keys=True)+'\n' for r in data));stats.append(dict(model=s['key'],dataset=name,rows=len(data),max_prompt_tokens=max(r['actual_prompt_tokens'] for r in data),adapted_range=[min(r['actual_prompt_tokens'] for r in data if r['condition']=='adapted'),max(r['actual_prompt_tokens'] for r in data if r['condition']=='adapted')],verbatim_range=[min(r['actual_prompt_tokens'] for r in data if r['condition']=='verbatim'),max(r['actual_prompt_tokens'] for r in data if r['condition']=='verbatim')]))
    write_json(ROOT/'evidence/tokenizer-preflight.json',dict(at=now(),status='pass',model_inference=0,stats=stats,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss));print(stats)
if __name__=='__main__':main()
