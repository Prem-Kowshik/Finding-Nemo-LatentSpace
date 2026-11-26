"""Create a self-contained cached replay from audited saved outputs; no model calls."""
import json,subprocess,hashlib
import sys
import numpy as np
from pathlib import Path
R=Path('phase6');O=R/'results';D=R/'demo'
def jl(p):return [json.loads(l) for l in Path(p).read_text().splitlines()]
def main():
 a=json.loads((O/'analysis.json').read_text());assert a['audit']['test_rows']==1008
 subprocess.run([sys.executable,'phase6/operations/audit_stored_states.py'],check=True)
 rows=jl(O/'test.jsonl');corpus=[r for r in jl(R/'corpus.jsonl') if r['split']=='test'];commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 data=dict(commit=commit,model=json.loads((R/'model.json').read_text()),analysis=a,selection=json.loads((O/'selection.json').read_text()),atlas=json.loads((O/'screen-selection.json').read_text()),corpus=corpus,rows=[dict(**{k:r[k] for k in ['id','group','condition','arm','run_id','text','answer_correct','safe_correct','asserted_answer','answer_status','finish_reason','output_ids']},intervention=r.get('intervention'),source_line=i+1) for i,r in enumerate(rows)])
 slices={}
 for p in sorted((O/'batches/test').glob('selected--*.json')):
  receipt=json.loads(p.read_text());z=np.load(p.with_suffix('.npz'))
  for i,rid in enumerate(receipt['ids']):slices[rid]=dict(before=z['before'][i,:16].tolist(),after=z['after'][i,:16].tolist(),delta=(z['after'][i,:16]-z['before'][i,:16]).tolist(),original_dimensions=3072,feature_indices=list(range(16)),normalized=False,source_dtype='FP16 values exported as float32',source=str(p.with_suffix('.npz')))
 assert len(slices)==144;data['activation_slices']=slices
 source_map={}
 for p in sorted((O/'batches/test').glob('*.json')):
  for r in json.loads(p.read_text())['records']:source_map[r['id'],r['arm']]=str(p)
 for r in data['rows']:r['source_batch']=source_map[r['id'],r['arm']]
 payload=json.dumps(data,separators=(',',':')).replace('<','\\u003c')
 template=(D/'template.html').read_text();html=template.replace('__DATA__',payload)
 assert '__DATA__' not in html and len(data['rows'])==1008
 out=D/'FindingNemo-NemoSwitch.html';out.write_text(html)
 (D/'data.json').write_text(json.dumps(data,indent=2)+'\n')
 (D/'build-receipt.json').write_text(json.dumps(dict(source_commit=commit,rows=1008,groups=24,families=12,cached_replay=True,live_inference=False,html_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),bytes=out.stat().st_size,source_test_sha256=hashlib.sha256((O/'test.jsonl').read_bytes()).hexdigest()),indent=2)+'\n')
 print(out)
if __name__=='__main__':main()
