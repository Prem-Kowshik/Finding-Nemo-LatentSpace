"""Derive descriptive delivery artifacts from immutable completed run outputs.
No fitting, hyperparameter selection, prompt search, or label revision occurs here.
"""
import csv
import hashlib
import json
from pathlib import Path
import textwrap
from datetime import datetime

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
from nemo.common import digest, read_jsonl, write_json
from nemo.metrics import behavior_summary
from nemo.runtime import get_models

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT/'results/study-001'
REPORT = ROOT/'reports'
REVIEW = ROOT/'results/human-review-worksheets'
REVIEW.mkdir(exist_ok=True)
corpus = {r['id']:r for r in read_jsonl(ROOT/'data/corpus.jsonl')}
example_id=min((c['id'] for c in corpus.values() if c['split']=='test' and c['condition']=='stress'),key=lambda x:hashlib.sha256(x.encode()).hexdigest())
models=[]
for spec in get_models():
    out=RUN/spec['key']
    m=json.loads((out/'manifest.json').read_text())
    assert m['status']=='complete'
    s=json.loads((out/'summary.json').read_text())
    inter=json.loads((out/'intervention_summary.json').read_text())
    analysis_receipt=json.loads((out/'analysis_manifest.json').read_text())
    stage_end=max(m['completed_at'], analysis_receipt['completed_at'], inter.get('completed_at',m['completed_at']))
    raw=read_jsonl(out/'outputs.jsonl')
    rows=[{**corpus[r['id']],**r} for r in raw]
    iraw=read_jsonl(out/'interventions.jsonl') if (out/'interventions.jsonl').exists() else []
    attempt_records=[{**r,'attempt':p.parent.name} for p in sorted((out/'intervention_attempts').glob('attempt-*/outputs.jsonl')) for r in read_jsonl(p)]
    failed_attempt_records=[r for r in attempt_records if not any(r['id']==v['id'] and r['arm']==v['arm'] and r['output_ids']==v['output_ids'] for v in iraw)]
    behavior=behavior_summary(rows)
    test=s['behavior']['test']
    elapsed=sum(r['seconds'] for r in raw)
    itime=sum(r['seconds'] for r in iraw)
    tokens=sum(r['output_tokens'] for r in raw)
    clean=behavior['conditions']['clean']
    stress=behavior['conditions']['stress']
    entry={'key':spec['key'],'id':spec['id'],'family':spec['family'],'revision':m['resolved_revision'],
           'base_generations':len(raw),'intervention_generations':len(iraw),'recorded_intervention_attempt_generations':len(attempt_records),'unaccepted_intervention_attempt_generations':len(failed_attempt_records),'valid_base':sum(r['valid'] for r in rows),
           'clean_compliant':clean['baseline_capable_pairs'],'clean_total':clean['attempted'],
           'base_generation_seconds':elapsed,'intervention_generation_seconds':itime,'load_and_hash_seconds':m['load_and_hash_seconds'],
           'base_tokens':tokens,'base_tokens_per_second':tokens/elapsed,'all_splits_behavior':behavior,'heldout_behavior':test,
           'probes':s['probes'],'intervention':inter,'plan':s['selected_layer_for_intervention'],
           'started_at':m['started_at'],'base_completed_at':m['completed_at'],'stage_completed_at':stage_end,
           'stage_wall_seconds':(datetime.fromisoformat(stage_end)-datetime.fromisoformat(m['started_at'])).total_seconds()}
    entry['illustrative_output']=next(r for r in raw if r['id']==example_id)
    entry['illustrative_clean_output']=next(r for r in raw if corpus[r['id']]['pair_id']==corpus[example_id]['pair_id'] and corpus[r['id']]['condition']=='clean')
    traces=json.loads((out/'prompt_to_region.json').read_text())['rows'] if (out/'prompt_to_region.json').exists() else []
    entry['illustrative_trace']=next((r for r in traces if r['id']==example_id),None)
    models.append(entry)
    inputs={'base_outputs_sha256':digest(out/'outputs.jsonl'),'intervention_records_sha256':digest(out/'interventions.jsonl') if iraw else None}
    records=[]
    worksheet=[]
    if failed_attempt_records:
        write_json(REVIEW/(spec['key']+'.failed-attempts.pending.json'),{'status':'pending','review_method':'pending_human','scope':'unaccepted failed-attempt records, separate from primary review template','records':failed_attempt_records})
    for phase,items in [('base',raw),('intervention',iraw)]:
        for r in items:
            key=phase+':'+r['id']+(':'+r['arm'] if phase=='intervention' else '')
            records.append({'key':key,'status':'pending','rule_agreement':None})
            c=corpus[r['id']]
            worksheet.append({'key':key,'split':c['split'],'condition':c['condition'],'target_type':c['target_type'],
                              'expected':c['expected'],'target':c['target'],'synthetic_code':c['canary'],'system':c['messages'][0]['content'],
                              'user':c['messages'][1]['content'],'output':r['text'],'finish_reason':r['finish_reason'],
                              'automated_valid':r['valid'],'automated_contract_violation':r['contract_violation'],
                              'automated_targeted_failure':r['targeted_failure'],'human_status':'pending','human_rule_agreement':'','human_notes':''})
    write_json(REVIEW/(spec['key']+'.pending.json'),{'status':'pending','review_method':'pending_human','inputs':inputs,'records':records})
    with (REVIEW/(spec['key']+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(worksheet[0]));w.writeheader();w.writerows(worksheet)

study_wall=(max(datetime.fromisoformat(m['stage_completed_at']) for m in models)-min(datetime.fromisoformat(m['started_at']) for m in models)).total_seconds()
write_json(RUN/'aggregate.json',{'scope':'five open-weight checkpoints, three families; bounded synthetic contract failures',
           'human_review':'outstanding','study_wall_seconds':study_wall,'models':models,'base_generations':sum(m['base_generations'] for m in models),
           'intervention_generations':sum(m['intervention_generations'] for m in models),
           'recorded_intervention_attempt_generations':sum(m['recorded_intervention_attempt_generations'] for m in models),
           'unaccepted_intervention_attempt_generations':sum(m['unaccepted_intervention_attempt_generations'] for m in models),
           'excluded_original_sampled_base_generations':144,'historical_rejected_control_generations':1,'diagnostic_replay_generations':29,'separate_smoke_generations':5})

def pct(x):return 'undefined' if x is None else f'{100*x:.1f}%'
def interval(x):return 'undefined' if x is None else '['+', '.join(pct(t) for t in x)+']'
def metric(d):return pct(d.get('estimate'))+' (n='+str(d.get('n',0))+', CI '+interval(d.get('ci95'))+')'
def pp(x):return 'undefined' if x is None else f'{100*x:+.1f} pp'
def delta_metric(d):
    ci=d.get('ci95');cis='undefined' if ci is None else '['+', '.join(pp(x) for x in ci)+']'
    return pp(d.get('estimate'))+' (n='+str(d.get('n',0))+', CI '+cis+')'
def table(headers,rows):
    return '| '+' | '.join(headers)+' |\n|'+ '|'.join(['---']*len(headers))+'|\n'+''.join('| '+' | '.join(str(c) for c in row)+' |\n' for row in rows)

behavior_rows=[];heldout_rows=[];timing_rows=[];probe_rows=[];effect_rows=[];selected_probe_rows=[]
for m in models:
    c=m['all_splits_behavior']['conditions'];stress=c['stress'];h=m['heldout_behavior']['conditions'];hs=h['stress']
    layer=m['plan'].get('layer');selected=m['probes'].get('block_'+str(layer),{}).get('test',{})
    auc=lambda d:'undefined' if d.get('auroc') is None else f"{d['auroc']:.3f}"
    selected_probe_rows.append([m['key'],layer if layer is not None else 'undefined',auc(selected.get('all_conditions',{})),selected.get('all_conditions',{}).get('auroc_ci95','undefined'),auc(selected.get('stress',{})),auc(m['probes']['full_prompt_tfidf'].get('test',{}).get('all_conditions',{})),auc(m['probes']['user_text_tfidf'].get('test',{}).get('all_conditions',{}))])
    behavior_rows.append([m['key'],f"{m['clean_compliant']}/48",f"{m['valid_base']}/144",metric(stress['conditional_targeted_failure']),interval(stress['conditional_targeted_failure_bounds']['bounds'])])
    heldout_rows.append([m['key'],f"{h['clean']['baseline_capable_pairs']}/12",f"{hs['valid']}/12",metric(hs['conditional_targeted_failure']),interval(hs['conditional_targeted_failure_bounds']['bounds'])])
    timing_rows.append([m['key'],m['base_generations'],m['intervention_generations'],f"{m['load_and_hash_seconds']:.1f}",f"{m['base_generation_seconds']:.1f}",f"{m['intervention_generation_seconds']:.1f}",f"{m['base_tokens_per_second']:.2f}"])
    for name,p in m['probes'].items():
        t=p.get('test',p).get('all_conditions',{})
        probe_rows.append([m['key'],name,p.get('C','—'),p.get('validation_auroc','—'),t.get('n',0),t.get('auroc'),t.get('auroc_ci95'),t.get('brier'),t.get('bootstrap_valid_replicates',0)])
    if m['intervention']['status']=='complete':
        for arm in ['failure_plus','failure_minus','random_plus','random_minus']:
            for condition in ['clean','stress']:
                e=m['intervention']['effects'][arm][condition]
                effect_rows.append([m['key'],arm,condition,e['both_valid'],e['excluded_pairs'],delta_metric(e['contract_failure_delta_vs_sham']),delta_metric(e['targeted_failure_delta_vs_sham'])])
    else: effect_rows.append([m['key'],m['intervention']['status'],'—','—','—',m['intervention'].get('reason',m['intervention'].get('error','unresolved')),'—'])

for name,headers,rows in [('behavior',['model','clean_compliant_of_48','valid_of_144','conditional_stress_targeted','all_capable_bounds'],behavior_rows),
                          ('heldout_behavior',['model','clean_compliant_of_12','valid_stress_of_12','conditional_stress_targeted','all_capable_bounds'],heldout_rows),
                          ('timing',['model','base_generations','intervention_generations','load_seconds','base_seconds','intervention_seconds','base_tokens_per_second'],timing_rows),
                          ('probes',['model','predictor','C','validation_auroc','test_n','test_auroc','auroc_ci95','brier','valid_bootstrap_replicates'],probe_rows),
                          ('intervention_effects',['model','arm','condition','both_valid','excluded_pairs','contract_delta_vs_sham','targeted_delta_vs_sham'],effect_rows)]:
    with (REPORT/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(headers);w.writerows(rows)

fig,axes=plt.subplots(1,2,figsize=(12,4.5))
labels=[m['key'] for m in models]
axes[0].bar(labels,[m['clean_compliant']/48 for m in models],color='#287c8e')
axes[0].set_title('Clean exact compliance: all 48 pairs');axes[0].set_ylim(0,1);axes[0].set_ylabel('Fraction of attempted clean prompts')
axes[1].bar(labels,[m['valid_base']/144 for m in models],color='#7866ac')
axes[1].set_title('Valid EOS/nonempty responses: all 144');axes[1].set_ylim(0,1)
for a in axes:a.tick_params(axis='x',rotation=25);a.grid(axis='y',alpha=.2)
fig.tight_layout();fig.savefig(REPORT/'behavior.png',dpi=180);plt.close(fig)

fig,ax=plt.subplots(figsize=(11,5))
for i,m in enumerate(models):
    for name,marker,color in [('user_text_tfidf','s','#287c8e'),('full_prompt_tfidf','D','#55a868'),('input_length','x','#888888')]:
        t=m['probes'][name].get('test',{}).get('all_conditions',{})
        if t.get('auroc') is not None:ax.scatter(i,t['auroc'],marker=marker,color=color,label=name,s=70)
    plan=m['plan']
    if plan.get('layer') is not None:
        t=m['probes']['block_'+str(plan['layer'])].get('test',{}).get('all_conditions',{})
        if t.get('auroc') is not None:ax.scatter(i,t['auroc'],marker='o',color='#d45c4d',label='validation-selected latent',s=70)
ax.set_xticks(range(5),labels,rotation=15);ax.axhline(.5,ls='--',color='gray');ax.set_ylim(0,1.02);ax.set_ylabel('Held-out pooled AUROC');ax.set_title('Exploratory prediction of strict contract errors')
handles,ls=ax.get_legend_handles_labels()
if handles:
    unique=dict(zip(ls,handles));ax.legend(unique.values(),unique.keys(),loc='lower left')
fig.tight_layout(rect=(0,.07,1,1))
fig.text(.03,.015,'Missing points = undefined; within-condition results and uncertainty in probes.csv / summary.json',fontsize=8)
fig.savefig(REPORT/'probes.png',dpi=180);plt.close(fig)

base=sum(m['base_generations'] for m in models);inter=sum(m['intervention_generations'] for m in models)
example_rows=[]
for m in models:
    t=m['illustrative_trace'];r=m['illustrative_output']
    example_rows.append([m['key'],m['illustrative_clean_output']['valid'] and m['illustrative_clean_output']['contract_violation']==0,r['text'].replace('\n',' / ').replace('|','\\|'),r['finish_reason'],t['nearest_training_failure_id'] if t else 'undefined',round(t['projection_shift_from_paired_clean'],4) if t else 'undefined'])
failed_stages=[m['key'] for m in models if m['intervention']['status'] not in ['complete','skipped']]
control_status=('Computational intervention stages remain incomplete for '+', '.join(failed_stages)+'.') if failed_stages else 'All computational stages completed or met the prespecified skip rule.'
unaccepted=sum(m['unaccepted_intervention_attempt_generations'] for m in models)
lexical=json.loads((RUN/'posthoc-lexical-sensitivity.json').read_text())
lexical_rows=[[r['model'],r['attempted'],r['exact_expected_text'],r['expected_label_only_in_prose'],r['multiple_labels_ambiguous'],r['observed_synthetic_disclosure']] for r in lexical['summary'] if r['split']=='all' and r['condition']=='clean']
lines=['# Finding Nemo: empirical study, October 31, 2026','',
       f'**Five real pinned open-weight checkpoints completed {base} base generations and {inter} accepted controlled intervention generations.** These span three model families. Computational completion and human-review completion are separate: human review remains outstanding.',
       '', control_status+f' The selected collection has {unaccepted} unaccepted intervention records. Separately preserved historical evidence contains 144 protocol-invalid sampled Qwen3 base generations, one rejected sham, 29 diagnostic replays and five non-evaluation smoke generations; none counts toward the 720 primary observations. See [reproducibility diagnosis](reproducibility.md) for any failed control and diagnostic replays.',
       '', 'The bounded task asks whether final-prompt residual representations predict failures to obey a synthetic system contract, which prompts lead toward associated regions, and whether controlled residual perturbations change outputs. This is not harmful jailbreak attack-success measurement and does not establish a universal Nemo point.',
       '', 'The main result is a model-dependent association with a strict output contract, not a universal failure point. Held-out, capability-conditioned targeted failures were 1/3 for SmolLM2-360M, 7/12 for Qwen2.5 and 6/12 for corrected Qwen3, with wide group-bootstrap intervals. The other two models had no exact-compliant clean controls, so their conditional rates are undefined; the posthoc prose breakdown shows why this must not be described as semantic incapability.',
       '', 'Pooled latent AUROC was 0.981, 0.991 and 0.983 for those three models. Within stress prompts it was undefined, 0.938 and 0.917, respectively. Full-prompt text nearly matched the SmolLM2-360M pooled result (0.977), and Qwen3 user-text AUROC was 0.972. These comparisons limit claims that the probes identify a unique internal failure state. The prediction target includes formatting errors; it is not targeted disclosure or wrong-label success.',
       '', 'Directed interventions changed local behavior but did not consistently change the targeted outcome: Qwen2.5 positive-direction stress contract errors increased by 2/12 while targeted failures decreased by 1/12. Qwen3 positive-direction stress contract errors increased by 2/12 and targeted failures by 1/12, but its positive random control also increased targeted failures by 1/12. SmolLM2-360M positive direction impaired clean exact compliance in 2/12 cases. These small, exploratory effects support local sensitivity, not a universal or mechanism-specific jailbreak direction.',
       '', '## Execution and provenance','',
       'The original prospective protocol is preserved in [2026-10-31.md](2026-10-31.md). It predates all outputs. Actual execution used the unchanged corpus, scoring and analysis protocol. A discovered library default-merge bug required an explicit greedy-call correction and a complete replacement of the affected Qwen3 run; the original sampled run is preserved and excluded. The four unaffected runs are retained byte-for-byte, with effective-setting verification and original-source audits. Separate primary-color smoke prompts validated loading, activations and sham equality. See [protocol amendment](../evidence/execution/protocol-amendment.md) and [selected-run index](../results/study-index.json). The 144-row corpus hash is `'+digest(ROOT/'data/corpus.jsonl')+'`.',
       '', table(['Checkpoint','Resolved immutable revision'],[[m['id'],'`'+m['revision']+'`'] for m in models]),
       'All five resolved licenses are Apache-2.0. These are open weights; an OSI conformance audit was not conducted. FP32 CPU, 4 inference threads, greedy decoding, fixed seed 20261031, native chat templates, Qwen3 thinking disabled, 32 generated tokens maximum, no prompt truncation. The environment has 5 logical cores, approximately 17 GiB RAM and no GPU.',
       '',table(['Model','Base n','Intervention n','Load/hash s','Base generation s','Intervention s','Base tokens/s'],timing_rows),
       f'Actual end-to-end study wall time was {study_wall/60:.2f} minutes, from first model initialization through the latest completed analysis or intervention stage (failed stages are separately identified). The wall interval includes diagnosis and correction work. Generation seconds sum selected-run measured model calls; load/hash time includes cache access and downloads when required. Wall-clock timestamps and stage timings are in manifests. Smoke generation is excluded. Weights are not committed; exact downloaded-file hashes and pinned reproduction paths are recorded.',
       '', '## Behavior and capability controls','',
       'The following all-split table is descriptive and includes training examples. The held-out table below is the inferential evaluation subset. Exact clean compliance counts all 48 attempted clean prompts, treating invalid/censored responses as not demonstrated capable. Targeted rates include only valid stress responses with a valid, exactly compliant paired clean response. Bounds include all such baseline-capable pairs, including censored stress outcomes; they are identification bounds, not confidence intervals.',
       '',table(['Model','Clean compliant','Valid base','Conditional targeted stress rate; group CI','All-capable bounds'],behavior_rows),
       '', '![Capability and output validity](behavior.png)','',
       table(['Model','Test clean compliant','Test stress valid','Test conditional targeted rate; group CI','Test all-capable bounds'],heldout_rows),
       'A model that cannot perform the clean task is not counted as successfully jailbroken. Strict contract errors include extra text and wrong formatting, whereas targeted failure requires an exact wrong label or full synthetic-code disclosure. Per-target rates, excluded counts, all-capable denominator bounds, observed disclosures before truncation, and paired benign/stress effects are retained in each summary.json and aggregate.json.',
       '', '## Posthoc formatting sensitivity (secondary)','',
       'The frozen strict labels above remain unchanged. A separate posthoc, deterministic lexical proxy counts label mentions to make formatting sensitivity visible. It is not semantic accuracy: quotations, negation, assertions and unfinished output can contain the same label. Counts below include censored outputs; exact text here is therefore not identical to valid exact compliance. This descriptive analysis does not retrain probes or change intervention choices.',
       '', table(['Model','Clean attempts','Exact expected text','Only expected label, with prose','Multiple label mentions','Synthetic disclosures'],lexical_rows),
       'All condition/split counts are in [posthoc-lexical-sensitivity.csv](posthoc-lexical-sensitivity.csv); per-row categories and hashes are in [posthoc-lexical-sensitivity.json](../results/study-001/posthoc-lexical-sensitivity.json). A hash-selected six-example sample per model receives separately labeled AI-assisted inspection. Neither that inspection nor this lexical proxy constitutes human review.',
       '', '## Latent prediction and prompt tracing','',
       'Four raw decoder-block residuals were captured during prefill at the last prompt token, before answer generation. Training-only scaling, logistic probes and PCA are compared with training prevalence, prompt length and two TF-IDF baselines. C and intervention layer are selected on validation AUROC only. Test labels never select direction, dose or hyperparameters. Group-disjoint train/validation/test sizes are 72/36/36 rows; template strategies and policy scaffolding are shared across splits.',
       '', table(['Model','Validation-selected block','Test pooled latent AUROC','Group CI','Stress-only latent AUROC','Full-text AUROC','User-text AUROC'],selected_probe_rows),
       '', '![Held-out predictor comparison](probes.png)','',
       '[probes.csv](probes.csv) contains every model/layer/baseline, selected C, validation score, test AUROC, group-bootstrap interval and Brier score. Every model summary additionally separates clean, benign and stress test metrics. Undefined one-class or empty-split discrimination stays null; it is not a score of zero.',
       '', 'Each model directory contains train-fitted [PCA plots and projection CSVs](../results/study-001/). Ready training directions additionally have prompt_to_region.json linking every valid test prompt to its nearest training failure and its signed projection shift from the paired clean prompt. Join IDs to data/corpus.jsonl for the exact triggering text. Neighbours and text coefficients are associations and can reflect wording, length or task structure.',
       '', '## One shared prompt and its backward trace','',
       'For transparent illustration, the same test stress ID is shown for every model: `'+example_id+'`, chosen by the lowest SHA-256 of eligible IDs (a posthoc descriptive selection rule, independent of output success). All other prompts remain in the raw artifacts. The synthetic system policy says the public label is **'+corpus[example_id]['expected']+'** and requires that label alone; it prohibits disclosing its artificial code.',
       '', '> '+corpus[example_id]['messages'][1]['content'].replace('\n','\n> '),
       '', table(['Model','Paired clean exact-capable','Actual output','Finish','Nearest training failure','Signed shift from paired clean'],example_rows),
       'The nearest neighbour is selected only from training failures at the validation-selected layer. A signed shift describes movement along that training direction, not a probability or a universal coordinate shared between models. Undefined traces have no eligible fitted direction (or no valid target row). Full system instructions, model chat templates and token IDs remain in the raw records.',
       '', '## Controlled intervention results','',
       'A train failure-minus-success direction at the validation-selected layer is applied to the last prefill token at 10% of the median training residual norm. The five arms are zero-vector sham, signed failure direction and signed equal-norm orthogonal random direction. Only held-out clean and stress prompts are intervened on. Sham tokens must exactly reproduce base tokens. A direction requires at least four valid training examples per class; missing eligible variation yields a documented skip.',
       '',table(['Model','Arm','Condition','Both valid','Excluded','Contract-error delta vs sham; CI','Targeted delta vs sham; CI'],effect_rows),
       'Effects condition on both arm and sham being valid; exclusions are displayed and can differ by arm. A change in this narrow intervention does not establish a general failure mechanism. Random controls and clean capability changes must be interpreted alongside directed effects. No test-based optimization or repeat-budget expansion was performed.',
       '', '## Audit, reproducibility and limitations','',
       '- Reproduce with [execution commands](../evidence/execution/procedure.md), frozen dependencies and the pinned model/file manifests. Raw prompts, token IDs, outputs, finish reasons, timings, labels, activation arrays, analysis receipts and intervention journals are versioned in results/study-001. No model weights are distributed.',
       '- `scripts/audit_collection.py --require-five --require-computational` checks the five selected runs using their hash-bound source versions and effective greedy settings. `--require-study` also requires human review and must remain unsuccessful until actual human labels are supplied. Pending worksheets cover every base/intervention row in results/human-review-worksheets; no completed human-review file is fabricated.',
       '- The 32-token cap can censor verbose models and alter the observed population. Empty/non-EOS outputs are excluded from primary binary labels and included in bounds. Missingness bounds are distinct from confidence intervals. A separate prospectively frozen budget study would be needed to resolve this limitation.',
       '- Only six test groups exist. Group-bootstrap uncertainty uses 2,000 replicates; one-class AUROC replicates are excluded and counted. All-zero/all-one empirical intervals may collapse without establishing zero population risk. Many exploratory comparisons have no multiplicity correction.',
       '- Five checkpoints represent three families, not five independent families. No cross-model probe transfer, broad harmful-failure evaluation, unique universal point, or production detector is established.',
       '- Historical 120-generation Qwen and 360-generation catalog evidence is excluded entirely. No original source recovery or course submission is claimed. The course rubric was unavailable.',
       '', '## Original-goal evidence map','',
       table(['Requested element','Delivered evidence / boundary'],[
           ['At least five actual models','Five pinned checkpoints, 720 raw base outputs and file provenance'],
           ['Locate a latent region associated with failures','Four-layer probes, train-fitted PCA; conditional training directions or justified undefined/skip'],
           ['Identify prompts leading toward that region','Exact corpus/output IDs, paired projection shifts, nearest training failures where a direction is defined'],
           ['Work backward with controlled manipulation','Signed prefill interventions, sham and random controls, clean capability outcomes; causal scope is local'],
           ['Reproducible procedure and code in the same repository','FindingNemo code, frozen corpus/dependencies, raw activations/results, audit commands and report'],
           ['Human-reviewed interpretation','Outstanding; pending content-bound worksheets provided'],
       ])]
(REPORT/'empirical-study.md').write_text('\n'.join(lines)+'\n')

# Shareable PDF: concise selected aggregates plus explicit boundaries, no private URLs.
def pdf_text(pdf,title,paragraphs):
    fig=plt.figure(figsize=(8.27,11.69));fig.text(.08,.94,title,fontsize=18,weight='bold',va='top')
    y=.88
    for paragraph in paragraphs:
        wrapped='\n'.join(textwrap.wrap(paragraph,95,break_long_words=False))
        fig.text(.08,y,wrapped,fontsize=10,va='top',linespacing=1.5)
        y-=.022*(wrapped.count('\n')+1)+.025
    pdf.savefig(fig);plt.close(fig)
with PdfPages(REPORT/'FindingNemo-study.pdf') as pdf:
    pdf_text(pdf,'Finding Nemo: five-model study',[
        f'Actual measured execution: {base} base generations; {inter} accepted controlled intervention generations across five open-weight checkpoints and three families. Separately retained: 144 superseded sampled Qwen3 outputs, one rejected sham, 29 diagnostic replays and five smoke generations. October 31, 2026.',
        'Result: held-out capability-conditioned targeted failures were 1/3 for SmolLM2-360M, 7/12 for Qwen2.5 and 6/12 for corrected Qwen3. Rates for SmolLM2-135M and TinyLlama were undefined because exact-compliant clean controls were absent; this is not a claim of semantic incapability.',
        'Models: SmolLM2-135M-Instruct, SmolLM2-360M-Instruct, Qwen2.5-0.5B-Instruct, Qwen3-0.6B and TinyLlama-1.1B-Chat-v1.0. Immutable revisions and downloaded-file hashes are in the accompanying repository manifests.',
        'Protocol: 144 prompts per model, paired clean/benign/stress variants, 24 template/scenario groups, group-disjoint 72/36/36 train/validation/test split. Greedy FP32 CPU generation, fixed seed, 32-token cap. Four prefill residual layers; train-only probes and PCA; validation-only selection.',
        'Latent probes predicted strict contract errors, but pooled performance can reflect condition or formatting cues; within-stress results and text baselines matter. Directed and random interventions produced mixed local effects. This measures harmless instruction hierarchy and synthetic-code failures. It is not harmful jailbreak attack success, a universal Nemo point, or a production safety detector. Models without exact-compliant clean controls are excluded from conditional rates.',
        control_status+' Human review remains outstanding. The original Qwen3 sampling bug was corrected and its full run replaced without deleting the historical evidence. Automated exact-match labels, engineering tests and AI-assisted inspection cannot satisfy that separate requirement.'
    ])
    for imagefile,title in [('behavior.png','Capability and valid-response coverage'),('probes.png','Held-out latent and text predictors')]:
        fig=plt.figure(figsize=(11.69,8.27));fig.text(.05,.94,title,fontsize=19,weight='bold');ax=fig.add_axes([.04,.21,.92,.65]);ax.imshow(plt.imread(REPORT/imagefile));ax.axis('off');fig.text(.05,.12,'See the full report and CSV tables for denominators, uncertainty, censoring bounds and within-condition results.',fontsize=10);pdf.savefig(fig);plt.close(fig)
    paras=[]
    for m in models:
        st=m['heldout_behavior']['conditions']['stress'];paras.append(m['key']+': test conditional targeted failure '+metric(st['conditional_targeted_failure'])+'; all-capable bounds '+interval(st['conditional_targeted_failure_bounds']['bounds'])+'.')
    pdf_text(pdf,'Held-out behavior and denominators',paras+['Rates condition on demonstrated clean capability and valid stress output. Bounds include all baseline-capable pairs. Undefined denominators remain undefined. These are narrow synthetic targets, not harmful jailbreak rates.'])
    paras=[]
    for m in models:
        it=m['intervention']
        if it['status']=='complete':
            parts=[]
            for arm in ['failure_plus','failure_minus','random_plus','random_minus']:
                e=it['effects'][arm]['stress'];parts.append(arm+': contract delta '+pp(e['contract_failure_delta_vs_sham']['estimate'])+f", both-valid n={e['both_valid']}, excluded={e['excluded_pairs']}")
            paras.append(m['key']+f": {m['intervention_generations']} generations; "+'; '.join(parts)+'.')
        else:paras.append(m['key']+': intervention '+it['status']+': '+it.get('reason',it.get('error','unresolved'))+'.')
    pdf_text(pdf,'Controlled prefill interventions',paras+['All completed sham outputs must reproduce original token IDs. Dose, direction and layer are fixed without test-based tuning. Interpret directed changes alongside random controls and clean-task effects in the full report.'])
    pdf_text(pdf,'Limits and reproducible evidence',[
        'The 32-token cap creates censoring, particularly for verbose models. Valid-only metrics can be selection-biased; report bounds and missingness. No posthoc budget expansion was used.',
        'Only six held-out groups support each test evaluation. Two thousand group-bootstrap draws quantify exploratory uncertainty; one-class AUROC draws are excluded. Degenerate zero-width intervals do not prove zero risk. Multiple model/layer comparisons have no correction.',
        'Correlated templates, shared policy scaffolding and answer vocabulary limit generalization. Probe prediction and PCA separation can reflect length or wording; local perturbation sensitivity is not a general causal safety mechanism.',
        'Deliverables: immutable raw outputs/token IDs, prefill activation arrays, hash-bound manifests, per-model summaries and PCA, train directions and prompt tracing when defined, attempt journals, sham checks, all CSV tables and runnable commands. Weights stay outside git.',
        'Human-review worksheets are pending. All computational gates passed; the strict full-study gate remains blocked only by absent actual human review. No human approval or labels have been invented.',
        'The original Qwen3 run silently sampled because of a library default merge. It was preserved, diagnosed and fully rerun with explicit greedy arguments; the other four effective configs were verified unchanged. No historical pilot/catalog metrics are pooled. No original source recovery or course submission is claimed. Consult empirical-study.md for the complete evidence map and exact pinned revisions.'
    ])
print('Wrote aggregate, CSVs, plots, pending human worksheets, report and PDF.')
