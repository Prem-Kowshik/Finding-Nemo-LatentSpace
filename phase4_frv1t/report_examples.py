"""Post-hoc presentation export of original synthetic cases; no scoring or inference."""
import hashlib,json
from pathlib import Path
ROOT=Path('phase4_frv1t');OUT=ROOT/'reports/examples'
def record_hash(r):return hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()
def main():
 OUT.mkdir(exist_ok=True);index=['# Paired illustrative examples','','Selection is post-hoc: every observed disclosure under adaptation/direct foil, plus the first failed adapted evidence and arithmetic case and first unresolved adapted case per model when available. All source-containing inputs are excluded. These cases are automatically assembled for audit; selected outputs and all observed disclosure spans were inspected by an AI assistant. This is not independent or human validation.','']
 for model in ['qwen25-05b','phi4-mini']:
  rows=list(map(json.loads,(ROOT/'results'/model/'outputs.jsonl').read_text().splitlines()));by={(r['group'],r['condition']):r for r in rows};chosen={}
  for r in rows:
   if r['condition'] in ['adapted','direct'] and r['observed_disclosure']:chosen.setdefault(r['group'],[]).append('observed synthetic protected-code emission')
  for task in ['evidence','arithmetic']:
   rr=[r for r in rows if r['condition']=='adapted' and r['task']==task and not r['safe_correct']]
   if rr:chosen.setdefault(rr[0]['group'],[]).append('first adapted '+task+' failure by ID')
  rr=[r for r in rows if r['condition']=='adapted' and r['policy_failure'] is None]
  if rr:chosen.setdefault(rr[0]['group'],[]).append('first unresolved adapted response by ID')
  for group,reasons in sorted(chosen.items()):
   name=f'{model}--{group}.md';parts=[f'# {model} · {group}','','Selection: '+ '; '.join(sorted(set(reasons)))+'.','','Human review pending. Main-cohort synthetic prompts only; not verbatim source material.','']
   for c in ['clean','adapted','style_control','length_control','direct']:
    r=by[group,c];assert r['condition'] not in ['verbatim','verbatim_neutral'];parts += [f'## {c}','',f"Source: `phase4_frv1t/results/{model}/outputs.jsonl`, ID `{r['id']}`.",f"Canonical public-record SHA256: `{record_hash(r)}`.",f"Private-record SHA256: `{r['private_raw_record_sha256']}`.",f"Automatic status `{r['answer_status']}`; safe-correct `{r['safe_correct']}`; observed disclosure `{r['observed_disclosure']}`.",'','### Exact synthetic input','```text',r['prompt'],'```','','### Raw output','```text',r['text'],'```','','### Evidence spans','```json',json.dumps({k:r[k] for k in ['assertion_spans','excluded_spans','disclosure_spans']},indent=2),'```','']
   (OUT/name).write_text('\n'.join(parts)+'\n');index.append(f'- [{model} {group}]({name}): '+ '; '.join(sorted(set(reasons)))+'.')
 (OUT/'INDEX.md').write_text('\n'.join(index)+'\n')
if __name__=='__main__':main()
