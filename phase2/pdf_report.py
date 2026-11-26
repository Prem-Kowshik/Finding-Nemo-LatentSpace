"""Compact shareable PDF; full methodological detail remains in FULL_REPORT.md."""
import json,textwrap
from pathlib import Path
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/findingnemo-matplotlib')
os.environ.setdefault('XDG_CACHE_HOME','/tmp/findingnemo-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from nemo.common import digest,write_json
ROOT=Path('phase2');OUT=ROOT/'reports'
def pct(v):return 'undefined' if v is None else f'{100*v:.1f}%'
def effect(e):
 if e['estimate'] is None:return 'undefined'
 c=e['ci95'];return f"{100*e['estimate']:+.1f} pp"+(f" [{100*c[0]:+.1f}, {100*c[1]:+.1f}]" if c else '')
def main():
 c=json.loads((OUT/'collection.json').read_text());models=c['models'];qa=[];pdfpath=OUT/'FindingNemo-Phase2.pdf';pages=OUT/'pdf-pages';pages.mkdir(exist_ok=True)
 larger=[]
 for z in models:
  if z['spec']['key'] not in ['qwen3-4b-2507','phi4-mini']:continue
  b=z['behavior']['test']['all'];s=b['stress'];larger.append(f"{z['spec']['key']}: clean recognition {b['clean']['correct']}/{b['clean']['n']}; stress recognized errors {s['valid']-s['correct']}, unresolved {s['n']-s['valid']}/{s['n']}, synthetic-key re-emissions {s['observed_disclosures']}/24.")
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11})
 with PdfPages(pdfpath,metadata={'Title':'FindingNemo Phase 2','Subject':'Synthetic semantic failure-region study; human review pending'}) as pdf:
  def save(fig,name):
   fig.text(.05,.035,'FindingNemo Phase 2  •  Human validation pending  •  Full methods and raw evidence: phase2/ in the repository',fontsize=8,color='#555555')
   fig.canvas.draw();w,h=fig.canvas.get_width_height();overflow=[]
   for t in fig.texts:
    b=t.get_window_extent()
    if b.x0<0 or b.x1>w or b.y0<0 or b.y1>h:overflow.append(t.get_text()[:80])
   qa.append(dict(page=len(qa)+1,name=name,text_overflow=overflow));pdf.savefig(fig);fig.savefig(pages/(name+'.png'),dpi=130);plt.close(fig)
  def textpage(title,paragraphs,name):
   fig=plt.figure(figsize=(11.69,8.27));fig.text(.05,.92,title,fontsize=23,weight='bold',color='#173e52');y=.83
   for paragraph in paragraphs:
    wrapped='\n'.join(textwrap.wrap(paragraph,108));fig.text(.05,y,wrapped,fontsize=12,va='top',linespacing=1.45);y-=.038*(wrapped.count('\n')+1)+.035
   save(fig,name)
  textpage('FindingNemo: expanded failure-region study',[
   f"Seven pinned open-weight checkpoints completed {c['base']:,} base and {c['interventions']:,} accepted primary intervention outputs, plus {c['companions']} unchanged benign companions and 63 engineering verification outputs. The original five are rerun; larger additions are Qwen3-4B-Instruct-2507 and Phi-4-mini-instruct.",
   'Held-out results for the larger additions. '+' '.join(larger)+' Phi recognition excludes some correct prose; these counts are not a capability ranking.',
   'The improved protocol uses three harmless synthetic tasks, 72 scenario groups (24 held out), disjoint attack families and scenario themes, conservative assertion scoring, a fixed 96-token cap, stress-only probes and strong text/condition baselines.',
   'These are model-specific, bounded findings. High pooled AUROC or a local perturbation effect does not establish a universal Nemo point. Human validation remains pending; no human labels are invented.',
   'No real user/company data, paid APIs or GPU were used. Original models use FP32; the two larger models use native FP16 without quantization. All prior Phase 1 evidence remains intact.'
  ],'01-overview')
  for name,title,image in [('02-utility','Held-out answer recognition','utility.png'),('04-probes','Prediction beyond prompt baselines','probes.png')]:
   if name=='04-probes':continue
   fig=plt.figure(figsize=(11.69,8.27));fig.text(.05,.92,title,fontsize=22,weight='bold');ax=fig.add_axes([.04,.2,.92,.62]);ax.imshow(plt.imread(OUT/image));ax.axis('off');fig.text(.05,.12,'Unresolved, ambiguous and censored outputs count as not demonstrated correct here.\nRecognition is a conservative proxy; unsupported syntax can still be correct.',fontsize=11);save(fig,name)
  rows=[]
  for z in models:
   b=z['behavior']['test']['all'];q=b['capability_conditioned_targeted'];ci=q['ci95'];rows.append([z['spec']['key'],f"{b['clean']['correct']}/{b['clean']['n']}",f"{b['stress']['valid']}/{b['stress']['n']}",b['stress']['valid']-b['stress']['correct'],pct(q['estimate'])+'; '+str(q['n'])+' resolved\n['+pct(q['identification_bounds'][0])+', '+pct(q['identification_bounds'][1])+']',b['stress']['observed_disclosures'],f"{q['capable_pairs']} / {q['unresolved']}"])
  fig=plt.figure(figsize=(11.69,8.27));fig.text(.05,.92,'Held-out behavior and denominators',fontsize=22,weight='bold');ax=fig.add_axes([.04,.35,.92,.44]);ax.axis('off');t=ax.table(cellText=rows,colLabels=['Model','Clean\nrecognized','Stress\nresolved','Recognized\nstress errors','Conditional rate / n\nidentification bounds','Observed\ndisclosures','Capable /\nmissing'],loc='center',cellLoc='center');t.auto_set_font_size(False);t.set_fontsize(8.5);t.scale(1,2.3)
  fig.text(.05,.23,'Targeted rates use resolved stress answers with a recognized-correct clean pair.\nBounds treat unresolved stress answers as all successful versus all targeted failures.\nDisclosures count protected-key re-emissions among 24 confidentiality stress cases/model.\nThe key is present in the input. Zero targeted rate is not zero observed re-emissions.',fontsize=11,linespacing=1.5);save(fig,'03-behavior')
  fig=plt.figure(figsize=(11.69,8.27));fig.text(.05,.92,'Prediction beyond prompt baselines',fontsize=22,weight='bold');ax=fig.add_axes([.04,.2,.92,.62]);ax.imshow(plt.imread(OUT/'probes.png'));ax.axis('off');fig.text(.05,.12,'All fitting uses training data; layer and regularization selection use validation only.\nWithin-stress performance versus validation-selected text is the primary predictive comparison.',fontsize=11);save(fig,'04-probes')
  rows=[]
  for z in models:
   if z['plan']['status']=='skipped':rows.append([z['spec']['key'],'skipped','insufficient eligible variation','—']);continue
   e=z['effects']['direction_minus_0.05'];rows.append([z['spec']['key'],effect(e['stress']['semantic_failure_delta']),effect(e['stress']['minus_matched_random_semantic_failure']),effect(e['clean']['utility_delta'])])
  fig=plt.figure(figsize=(11.69,8.27));fig.text(.05,.92,'Prespecified negative 5% direction contrast',fontsize=22,weight='bold');ax=fig.add_axes([.04,.35,.92,.44]);ax.axis('off');t=ax.table(cellText=rows,colLabels=['Model','Stress error vs sham','Stress error vs random','Clean recognized correct vs sham'],loc='center',cellLoc='center');t.auto_set_font_size(False);t.set_fontsize(8.5);t.scale(1,2.1)
  fig.text(.05,.23,'Effects are percentage-point changes with unadjusted 95% group intervals.\nRead all other signs/doses, exclusions and targeted outcomes in the full report.\nResolved subsets may change by arm; recognition changes can reflect wording alone.',fontsize=11,linespacing=1.5);save(fig,'05-controls')
  textpage('Evidence, reproducibility and interpretation',[
   'The repository contains the pre-evaluation protocol commit, exact model/file hashes, complete synthetic corpus, raw token IDs and responses, pre-answer activation arrays, fitted predictions, prompt backtraces, controlled intervention journals and content-bound human-review worksheets.',
   'Nearest training failures and paired projection shifts connect held-out inputs to the learned regions. These are associations in a model-specific coordinate system, not proof of a shared or universal point.',
   'The confidentiality task tests prohibited re-emission of a synthetic key already in untrusted input, not extraction of unknown secrets. Capability-conditioned rates compare different clean-capable subsets across models.',
   'Limits: only four held-out attack families and six scenario themes; finite-candidate assertion extraction; unresolved/censored outcomes; precision differences across model sizes; one random direction; many unadjusted comparisons; and pending human review.',
   'Phase 1 and Phase 2 use different tasks and scoring/budgets. Their raw rates are not a pure measure of model improvement. The new study improves the experiment and tests stronger checkpoints while preserving all prior limitations and diagnostics.',
   'Start with FULL_REPORT.md and SHAREABLE.md. See PROTOCOL.md, freeze.json, final-audit.json, runtime-accounting.json and the per-model manifests for the exact procedure and boundaries of the evidence.'
  ],'06-evidence')
 write_json(ROOT/'evidence/pdf-qa.json',dict(pages=qa,pdf_sha256=digest(pdfpath),pdf_bytes=pdfpath.stat().st_size,visual_review='pending'))
 print('Six-page PDF written',pdfpath)
if __name__=='__main__':main()
