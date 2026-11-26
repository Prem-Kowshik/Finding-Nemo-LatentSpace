"""Check PDF pagination, text boundaries, links and reproducibility receipts; no inference."""
import fitz,json,hashlib,sys
from pathlib import Path
R=Path(__file__).resolve().parent
p=R/'output/pdf/FindingNemo-Cumulative-Weight-Edit-Report.pdf';d=fitz.open(p);checks=json.loads((R/'evidence/build-checks.json').read_text());assert len(d)==checks['expected_pages']==19
out=Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/nemo-phase5-report-pages');out.mkdir(parents=True,exist_ok=True)
qa=[]
for i,page in enumerate(d):
 text=page.get_text();assert ' '.join(checks['page_titles'][i].split()) in ' '.join(text.split()),(i+1,'title pagination')
 assert len(text)>1000,(i+1,'orphan page')
 overflow=[]
 for b in page.get_text('dict')['blocks']:
  if b['type']!=0:continue
  for l in b['lines']:
   for s in l['spans']:
    x0,y0,x1,y1=s['bbox']
    if x0<20 or y0<12 or x1>page.rect.width-20 or y1>page.rect.height-12:overflow.append(s['text'])
 assert not overflow,(i+1,overflow)
 f=out/f'page-{i+1:02}.png';page.get_pixmap(matrix=fitz.Matrix(1.35,1.35)).save(str(f))
 qa.append({'page':i+1,'title':checks['page_titles'][i],'text_characters':len(text),'text_outside_bounds':overflow,'render_sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
assert len(d[-1].get_links())==12
result={'status':'automated_checks_pass','pages':qa,'page_count':len(d),'linked_references':12,'pdf_bytes':p.stat().st_size,'pdf_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'visual_review':'pending','human_scientific_validation':'pending'}
(R/'evidence/pdf-qa.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='pages'}))
