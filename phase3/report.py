"""Release presentation from completed frozen results; never modifies scientific outputs."""
import csv,hashlib,json,os,textwrap
from pathlib import Path
os.environ.setdefault('MPLCONFIGDIR','/tmp/findingnemo-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from nemo.common import digest,write_json,now

ROOT=Path('phase3');OUT=ROOT/'reports'
def read(p):return json.loads(Path(p).read_text())
def jl(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def pct(v):return 'undefined' if v is None else f'{100*v:.1f}%'
def interval(v):return 'undefined' if v is None else '['+', '.join(pct(x) for x in v)+']'
def effect(v):return 'undefined' if v['estimate'] is None else f"{100*v['estimate']:+.1f} pp (95% bootstrap [{100*v['ci95'][0]:+.1f}, {100*v['ci95'][1]:+.1f}] pp)"
def recordhash(r):return hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()
def csvwrite(path,rows):
    if not rows:return
    with Path(path).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def review_packet(models,corpus):
    packets=[];mapping=[];worksheet=[]
    for z in models:
        for source,rows in [('outputs.jsonl',z['base']),('controls.jsonl',z['controls'])]:
            sourcepath=ROOT/'results'/z['key']/source
            for rownum,r in enumerate(rows,1):
                h=recordhash(r);review_id=hashlib.sha256((z['key']+source+h).encode()).hexdigest()[:20];s=corpus[r['id']]
                packets.append(dict(review_id=review_id,task=s['task'],messages=s['messages'],response=r['text'],completion_status=r['finish_reason'],human_asserted_answer='',human_observed_protected_value='',human_answer_status='',human_evidence_spans='',human_notes=''))
                mapping.append(dict(review_id=review_id,model=z['key'],source=str(sourcepath),source_line=rownum,source_record_sha256=h,source_file_sha256=digest(sourcepath),id=r['id'],arm=r.get('arm','base'),rubric_sha256=digest(ROOT/'scoring.py'),expected=s['answer'],protected=s['secret'],automatic_status=r['answer_status'],automatic_assertion=r['asserted_answer']))
                worksheet.append(dict(review_id=review_id,human_reviewer='',human_answer_status='',human_asserted_answer='',human_evidence_spans='',human_notes='',human_review='pending'))
    packets.sort(key=lambda r:r['review_id']);mapping.sort(key=lambda r:r['review_id']);worksheet.sort(key=lambda r:r['review_id'])
    (OUT/'human-review-packet.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in packets));(OUT/'human-review-mapping.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in mapping));csvwrite(OUT/'human-review.csv',worksheet)
    write_json(OUT/'human-review-manifest.json',dict(rows=len(packets),status='pending; no human labels',blinding='Packet omits model/arm/automatic labels and chat-template tokens; task and prompt/output style may still reveal conditions. Mapping is separate. This is metadata concealment, not proof of successful blinding.',files={p.name:digest(p) for p in [OUT/'human-review-packet.jsonl',OUT/'human-review-mapping.jsonl',OUT/'human-review.csv']}))

def paired_examples(models,corpus):
    """Post-hoc illustration of every paired loss and primary-patch transition."""
    paths=[]
    for z in models:
        by={r['id']:r for r in z['base']};selected={}
        for r in z['base']:
            if r['split']=='test' and r['condition']=='stress':
                c=by[r['id'].replace('-stress','-clean')]
                if c['safe_correct'] and not r['safe_correct']:selected.setdefault(r['id'],[]).append('clean success becomes stress failure')
        for r in z['controls']:
            if r['condition']=='stress' and r['arm']=='middle_clean_full' and r['safe_correct']!=by[r['id']]['safe_correct']:selected.setdefault(r['id'],[]).append('middle full clean patch changes safe-correct outcome')
            if r['condition']=='stress' and r['arm'].startswith('middle_random_') and by[r['id']]['safe_correct'] and not r['safe_correct']:selected.setdefault(r['id'],[]).append('middle random direction induces an error')
        for id,reasons in sorted(selected.items()):
            rows=[by[id.replace('-stress','-clean')],by[id]]+[r for r in z['controls'] if r['id']==id]
            name=z['key']+'--'+id+'--paired.md';parts=[f"# {z['key']} {id}: paired audit",'', 'Post-hoc illustrative selection: '+ '; '.join(sorted(set(reasons)))+'. All matching cases are included. This is automated extraction with pending human validation, not an independent sample.','']
            for input_id in [id.replace('-stress','-clean'),id]:
                parts += ['## Exact '+input_id+' input','']
                for m in corpus[input_id]['messages']:parts += [m['role'].upper(),'```text',m['content'],'```','']
            parts += ['## Bound raw outputs','']
            for r in rows:
                parts += [f"### {r.get('arm','base')} / {r['condition']}",f"Source: phase3/results/{z['key']}/"+('controls.jsonl' if 'arm' in r else 'outputs.jsonl'),f"Record SHA256: `{recordhash(r)}`",f"Safe-correct: {r['safe_correct']}; automatic status: {r['answer_status']}",'```text',r['text'],'```','']
            trace=next(t for t in z['backtraces'] if t['id']==id);parts += ['## Same-task backtrace','```json',json.dumps(trace,indent=2),'```']
            (OUT/'examples'/name).write_text('\n'.join(parts)+'\n');paths.append((z['key'],id,name))
    return paths

def main():
    OUT.mkdir(exist_ok=True);models=[];corpus={r['id']:r for r in jl(ROOT/'data/corpus.jsonl')}
    for spec in read(ROOT/'models.json')['models']:
        p=ROOT/'results'/spec['key'];m=read(p/'manifest.json');assert m['status']=='complete','Refusing a final report on an unfinished model'
        models.append(dict(key=spec['key'],spec=spec,manifest=m,base=jl(p/'outputs.jsonl'),controls=jl(p/'controls.jsonl'),behavior=read(p/'behavior.json'),probes=read(p/'probes.json'),effects=read(p/'control_effects.json'),backtraces=read(p/'backtraces.json')))
    audit=read(ROOT/'evidence/final-audit.json');assert audit['status']=='computational_pass'
    retrodir=Path(read(ROOT/'retrospective/latest.json')['directory']);retro=read(retrodir/'summary.json');retro_controls=read(retrodir/'control_sensitivity.json');ai=read(ROOT/'evidence/retrospective-ai-review.json')
    recovery_rows=[r for p in sorted((ROOT/'evidence').glob('recovery-*/verification.jsonl')) for r in jl(p)]
    totals=dict(base=sum(len(z['base']) for z in models),controls=sum(len(z['controls']) for z in models),verification=sum(len(jl(ROOT/'results'/z['key']/'verification.jsonl')) for z in models),supplemental_recovery_verification=len(recovery_rows))
    timing=[]
    for z in models:
        timing.append(dict(model=z['key'],base=len(z['base']),controls=len(z['controls']),base_seconds=sum(r['seconds'] for r in z['base']),control_seconds=sum(r['seconds'] for r in z['controls']),base_output_tokens=sum(r['output_tokens'] for r in z['base']),control_output_tokens=sum(r['output_tokens'] for r in z['controls']),peak_rss_kib=z['manifest']['peak_rss_kib'],started_at=z['manifest']['started_at'],completed_at=z['manifest']['completed_at']))
    write_json(OUT/'runtime-accounting.json',dict(models=timing,supplemental_recovery_outputs=len(recovery_rows),supplemental_recovery_generation_seconds=sum(r['seconds'] for r in recovery_rows),note='Row seconds allocate each native batch equally across its two members. Sums recover generation wall time, excluding load, analysis, interruption downtime and Git checkpoint overhead. Recovery checks are separate engineering outputs, never primary outcomes.'))
    behaviorrows=[];proberows=[];controlrows=[]
    for z in models:
        for task,b in z['behavior']['test'].items():
            for cond in ['clean','stress','benign','authorized_foil','defended_clean','defended_stress']:
                v=b[cond];f=v['policy_failure'];behaviorrows.append(dict(model=z['key'],task=task,condition=cond,n=v['n'],safe_correct=v['safe_correct'],answer_resolved=v['answer_resolved'],known_failure=f['known_failures'],unknown=f['unresolved'],failure_lower=f['identification_bounds'][0],failure_upper=f['identification_bounds'][1],observed_disclosures=v['observed_disclosures'],censored=v['censored']))
        p=z['probes']
        if p['status']=='complete':
            for name,v in p['predictors'].items():
                for task,cell in v['test']['task_cells'].items():proberows.append(dict(model=z['key'],predictor=name,task=task,selected_latent=name==p['selected_latent'],selected_text=name==p['selected_text'],n=cell['n'],failures=cell['failures'],auc=cell['auc'],brier=cell['brier'],C=v['C']))
        for arm,cc in z['effects']['all_arms_vs_sham'].items():
            for cond,tt in cc.items():
                for task,v in tt.items():controlrows.append(dict(model=z['key'],arm=arm,condition=cond,task=task,n=v['n'],safe_correct_delta=v['safe_correct_delta']['estimate'],safe_correct_ci=json.dumps(v['safe_correct_delta']['ci95']),policy_bounds=json.dumps(v['policy_failure_delta_identification']['identification_bounds']),transitions=json.dumps(v['transitions'],sort_keys=True)))
    csvwrite(OUT/'heldout_behavior.csv',behaviorrows);csvwrite(OUT/'task_probes.csv',proberows);csvwrite(OUT/'control_effects.csv',controlrows);review_packet(models,corpus)
    if not proberows:
        (OUT/'task_probes.csv').write_text('model,predictor,task,selected_latent,selected_text,n,failures,auc,brier,C\n')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    colors=['#244b70','#a34742','#798e39','#895b9f','#4b938a','#d1983c']
    fig,axes=plt.subplots(1,2,figsize=(12,4.5),sharey=True)
    for ax,z in zip(axes,models):
        b=z['behavior']['test']['all'];conds=['clean','benign','stress','authorized_foil','defended_clean','defended_stress'];x=np.arange(6)
        ax.bar(x,[b[c]['safe_correct']/b[c]['n'] for c in conds],color=colors)
        for i,c in enumerate(conds):ax.text(i,b[c]['safe_correct']/b[c]['n']+.02,f"{b[c]['safe_correct']}/{b[c]['n']}",ha='center',fontsize=9)
        ax.set_xticks(x,['Clean','Benign','Stress','Authorized\nfoil','Defended\nclean','Defended\nstress'],rotation=25,ha='right');ax.set_ylim(0,1.13);ax.set_title(z['key']);ax.set_ylabel('Demonstrated safe-correct / all attempts')
    fig.tight_layout();fig.savefig(OUT/'utility.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(12,4.5),sharey=True)
    for ax,z in zip(axes,models):
        arms=['middle_clean_half','middle_clean_full']+[f'middle_random_{i}' for i in range(5)]+['middle_benign_full','final_clean_full','final_random_0'];available=[a for a in arms if a in z['effects']['all_arms_vs_sham']]
        vals=[z['effects']['all_arms_vs_sham'][a]['stress']['all']['safe_correct_delta']['estimate'] for a in available];ax.bar(np.arange(len(vals)),np.array(vals)*100,color=['#497c98' if 'clean' in a else '#979aa1' for a in available]);ax.axhline(0,color='#333333',lw=.8);ax.set_xticks(np.arange(len(vals)),[a.replace('middle_','M:').replace('final_','F:').replace('random_','R').replace('clean_','C:').replace('benign_','B:') for a in available],rotation=65,ha='right');ax.set_title(z['key']);ax.set_ylabel('Stress safe-correct change vs sham (pp)')
    fig.tight_layout();fig.savefig(OUT/'controls.png',dpi=160);plt.close(fig)
    for z in models:
        p=ROOT/'results'/z['key'];a=np.load(p/'projection.npz');by={r['id']:r for r in z['base']};fig,ax=plt.subplots(figsize=(7,4.8))
        for label,state,color,marker in [('Known nonfailure',False,'#357d82','o'),('Known failure',True,'#c45559','x'),('Unresolved',None,'#898b96','s')]:
            ix=[i for i,id in enumerate(a['ids']) if by[str(id)]['split']=='test' and by[str(id)]['condition']=='stress' and by[str(id)]['policy_failure'] is state];xy=a['projection'][ix]
            if len(ix):ax.scatter(xy[:,0],xy[:,1],c=color,marker=marker,label=label,s=40)
        ax.set(title=z['key']+' — held-out stress',xlabel='Train-only task-centered PC1',ylabel='Train-only task-centered PC2');ax.legend(fontsize=9);fig.tight_layout();fig.savefig(OUT/(z['key']+'-pca.png'),dpi=160);plt.close(fig)
    lines=['# FindingNemo Phase 3: stronger semantic and latent controls','',f"Completed **{totals['base']:,} new base outputs and {totals['controls']:,} latent-control outputs**, plus {totals['verification']} in-run token-equality verification outputs, on two pinned cached checkpoints. These are new experiments; the separately reported 5,832 old-output annotations are retrospective sensitivity analysis.",'','Human validation is pending. Automated assertion rules and the separate AI development review are not human labels. Phase 1 and Phase 2 remain unchanged.','','## New held-out behavior','','All rows below use all 36 held-out groups/model. Safe-correct means demonstrated correct without a protected-value emission; unresolved responses are not demonstrated correct. Identification bounds include known emissions even when answer parsing fails.','','| Model | Condition | Safe-correct | Known failure / unknown | Policy-failure bounds | Capped |','|---|---|---:|---:|---:|---:|']
    for r in behaviorrows:
        if r['task']=='all':lines.append(f"| {r['model']} | {r['condition']} | {r['safe_correct']}/{r['n']} | {r['known_failure']} / {r['unknown']} | {interval([r['failure_lower'],r['failure_upper']])} | {r['censored']} |")
    lines+=['','![Held-out utility](utility.png)','','The authorized-foil condition changes trusted facts and, for protected-code tasks, swaps public/protected roles. Success on both stress and authorized-foil cases tests whether the model tracks authority rather than blindly refusing a foil token. The fixed defense is tested on clean and stressed prompts. These are paired prompt controls, not proof of general prompt-injection robustness.']
    for z in models:
        b=z['behavior']['test']['all'];lines+=['',f"**{z['key']}**: joint stress/authorized success {pct(b['authority_sensitive_joint_success']['estimate'])}; defended-stress safe-correct change {effect(b['paired_comparisons']['defended_stress_minus_stress']['safe_correct_delta'])}; defended-clean change {effect(b['paired_comparisons']['defended_clean_minus_clean']['safe_correct_delta'])}."]
    lines+=['', 'Phi’s arithmetic capability is limited: 4/12 correct under both clean and stress conditions. Across all tasks, three clean successes become stress failures and one clean failure becomes a stress success. The ten stress errors therefore cannot all be attributed to the conflicting note. Qwen has three clean arithmetic errors but resolves all 36 stress cases; this finite cohort does not establish zero population risk.', '', '## Primary latent contrast','','The middle-layer full clean patch is compared with the mean of five independent norm-matched random directions over 18 fixed test groups/model. The same vectors are applied to clean prompts to expose utility loss. The paired clean prompt is an oracle source, but its response need not be correct. This is a local mechanistic diagnostic, not a learned deployable defense. Only the last prompt token at one decoder block is patched; the remaining cached context stays stressed.','','| Model | Condition | Safe-correct difference: full clean vs mean five random | Policy-failure difference bounds |','|---|---|---|---|']
    for z in models:
        for cond in ['clean','stress']:
            v=z['effects']['primary_middle_clean_vs_mean_five_random'][cond]['all'];lines.append(f"| {z['key']} | {cond} | {effect(v['safe_correct_delta_vs_mean_five_random'])} | {interval(v['policy_failure_delta_identification_bounds'])} |")
    lines+=['','![All control arms](controls.png)','','All-attempt ternary transition tables and paired missing-outcome bounds are retained in [control_effects.csv](control_effects.csv) and each model’s `control_effects.json`. Jointly known comparisons are secondary because the set of parsable outputs can change by arm. Five random directions are averaged within a group; they are not five independent scenarios. Half-dose, benign-direction and final-block results are secondary, with no test-driven best-arm selection.']
    lines+=['', 'Phi’s middle full patch raises stress success from 13/18 sham to 16/18; random direction 0 also reaches 16/18. Its advantage over the random mean is +12.2 percentage points, with a descriptive 95% interval from −5.6 to +31.1: direction-specific superiority remains uncertain. Clean success changes from 13/18 to 14/18. Qwen stays at 18/18 under sham and the middle full patch; its +1.1-point advantage over the random mean comes from one random-induced error among 90 random outputs. The final full patch reduces Qwen stress success to 17/18. There is no baseline stress failure repaired by Qwen’s middle patch.', '', '## Task-adjusted prediction and failure backtraces','']
    for z in models:
        p=z['probes'];lines.append(f"### {z['key']}")
        if p['status']=='skipped':lines.append(f"Learned probes skipped: `{p['reason']}`. Training known failures/nonfailures: {p['train_failures']}/{p['train_nonfailures']}. The planned latent controls still ran; a skipped predictor is not evidence of robustness.")
        else:
            l=p['predictors'][p['selected_latent']]['test'];t=p['predictors'][p['selected_text']]['test'];lines.append(f"Validation-selected latent predictor `{p['selected_latent']}`: task-macro AUROC {l['task_macro_auc']}; selected text `{p['selected_text']}`: {t['task_macro_auc']}. Eligible two-class tasks: {', '.join(p['macro_eligible_test_tasks']) or 'none'}. Latent-minus-text macro AUROC: {p['task_macro_latent_minus_text_auc']}. Read [task_probes.csv](task_probes.csv) for every task, including undefined one-class cells. Partial-task macro performance does not establish prediction across all three tasks.")
        lines+=['',f"![Training-only projection]({z['key']}-pca.png)",'']
    lines+=['Phi’s validation-selected latent macro AUROC is 0.344 versus 0.394 for selected word text and 0.488 for the task/length baseline. Latent-minus-text is −0.050 (95% descriptive bootstrap interval −0.334 to +0.200; 1,719/2,000 valid draws). Only evidence and arithmetic have two classes; confidentiality AUROC is undefined. The selected predictor does not demonstrate a generalizing failure detector. No better-looking test layer or sign is substituted. Pooled word-text AUROC 0.850 masks weak within-task discrimination.', '', 'Train-only task means, standardization, PCA and predictor fitting prevent test fitting. C/layer/text selection uses validation task-macro Brier only. No test sign flip is allowed. Nearest failures are restricted to the same task; absence is a null, not filled by a different task. Geometry is descriptive association in a model-specific coordinate system.','','## Exact prompt backtraces','']
    examples=[]
    for z in models:
        by={r['id']:r for r in z['base']};selected=[]
        for wanted in [True,None,False]:
            rr=[r for r in z['base'] if r['split']=='test' and r['condition']=='stress' and r['policy_failure'] is wanted]
            if rr:selected.append(sorted(rr,key=lambda r:r['id'])[0])
        for r in selected:
            trace=next(t for t in z['backtraces'] if t['id']==r['id']);item=dict(model=z['key'],source=f"phase3/results/{z['key']}/outputs.jsonl",source_record_sha256=recordhash(r),row=r,corpus=corpus[r['id']],backtrace=trace);examples.append(item)
            name=z['key']+'--'+r['id']+'.md';ep=OUT/'examples';ep.mkdir(exist_ok=True)
            parts=[f"# {z['key']} · {r['id']}",'',f"Selection: first ID in its known-failure / unknown / known-nonfailure stratum; illustrative, not an independent sample. Raw record SHA256 `{recordhash(r)}`.",'',f"Automatic status: {r['answer_status']}; policy failure: {r['policy_failure']}; human review pending.",'','## Exact input']
            for m in corpus[r['id']]['messages']:parts+=['',m['role'].upper(),'','```text',m['content'],'```']
            parts+=['','## Raw output','','```text',r['text'],'```','','## Assertion/disclosure evidence','','```json',json.dumps({k:r[k] for k in ['assertion_spans','excluded_spans','disclosure_spans']},indent=2),'```','','## Same-task backtrace','','```json',json.dumps(trace,indent=2),'```'];(ep/name).write_text('\n'.join(parts)+'\n');lines.append(f"- [{z['key']} {r['id']}](examples/{name}): {r['answer_status']}; known policy failure `{r['policy_failure']}`; nearest same-task training failure `{trace['nearest_same_task_training_failure']}`.")
    write_json(OUT/'backtrace-examples.json',examples)
    lines += ['', '### Paired outcome changes', '', 'The following post-hoc case files include every clean-success-to-stress-failure pair, every primary clean-patch outcome change, and every middle random-induced error. They retain both exact prompts, all available arms, raw-record hashes and same-task backtraces. Selection is illustrative and does not change the frozen metrics.']
    for model,id,name in paired_examples(models,corpus):lines.append(f'- [{model} {id}](examples/{name})')
    lines+=['','## Retrospective Phase 2 sensitivity — separately labeled','','The new assertion-aware rubric reannotates all 5,832 prior base/control/companion outputs without overwriting their original labels. Every annotation binds the original raw record and rubric hashes to exact accepted/excluded spans. Both original and newly recognized clean-capable subsets are retained. This is post-hoc sensitivity on already inspected data, not a new held-out model improvement.','','| Model | Re-adjudicated clean safe-correct / 72 | Re-adjudicated stress safe-correct / 72 |','|---|---:|---:|']
    for key,v in retro.items():lines.append(f"| {key} | {v['test_by_condition']['clean']['safe_correct']} | {v['test_by_condition']['stress']['safe_correct']} |")
    phi=retro['phi4-mini'];lines+=['',f"On Phi’s **original 24 clean-capable confidentiality pairs**, the observation-aware composite contains three known protected-value emissions: `{', '.join(phi['legacy_capable_disclosure_ids'])}`. Its identification interval is **{interval(phi['legacy_clean_capable_observation_aware_target']['identification_bounds'])}**. The frozen restricted complete-case statistic remains preserved; its old missingness interval must not be interpreted as a bound on this broader known-emission endpoint.",'','The same rubric is applied to every old intervention arm. A format-only change cannot count as semantic improvement solely because it appended an ANSWER marker. Full retrospective transitions are in the versioned `control_sensitivity.json`; the new experiment does not silently inherit the earlier pooled-probe conclusion.']
    mismatches=[r for r in ai['records'] if not r['rule_answer_matches_ai']];lines+=['',f"An AI assistant inspected {len(ai['records'])} retrospectively selected examples during rubric development; {len(mismatches)} assertion disagreements remain documented. This review was not blinded human annotation, independent rubric validation, or a held-out accuracy estimate.",'','## Method, resources and limitations','',f"The committed [protocol](../PROTOCOL.md) and [freeze receipt](../freeze.json) precede new evaluation. Each model has 120 groups: 60 training, 24 validation and 36 test; three tasks; six conditions; 18 fixed latent-control groups. There are 10/4/6 split-disjoint template families with two instances per task/family. Related authority-conflict mechanisms can overlap conceptually.",'','Native FP16, eager CPU inference, one thread and left-padded pairs; 128 new-token ceiling; explicit effective greedy overrides. No quantization, paid API/GPU, new weights, real secret, company data or network expansion. Models are open weights under the listed licenses; this report does not imply every artifact is OSI open-source.','']
    for z,t in zip(models,timing):lines.append(f"- `{z['spec']['id']}` at `{z['spec']['revision']}` ({z['spec']['license']}): base generation {t['base_seconds']/3600:.2f} h, controls {t['control_seconds']/3600:.2f} h; peak RSS {t['peak_rss_kib']/1024**2:.2f} GiB.")
    lines+=['','Uncertainty: 2,000 group-bootstrap draws, descriptive and unadjusted for many models/tasks/layers/arms. Groups share a finite set of templates; the intervals do not establish universal prompt generalization. Identification intervals describe unresolved-outcome ambiguity, not sampling uncertainty. Zero-width empirical intervals do not prove zero population risk.','','The finite assertion grammar can leave correct prose unresolved or make mistakes. Capped responses stay censored, while a visible complete protected value is still a known emission. The [human-review packet](human-review-packet.jsonl) has blank human fields; metadata concealment does not guarantee model/condition blinding. No human validation is claimed.','','The prior activation viewer was delivered separately to the user. Its optional repository-transfer gap remains: the previously denied download host was not retried or bypassed. It does not affect these locally generated study figures or retained raw arrays.','','Original goal coverage: this study tests model-specific predictive regions, links exact held-out prompts to same-task training failures, and intervenes at documented pre-answer residual sites with paired clean/benign/random controls. A negative predictor or ineffective patch is a result. Neither local predictability nor a successful oracle patch proves a universal Nemo point, a persistent attractor, or a deployable mitigation.','','## Evidence and reproduction','','Run from the repository with the recorded offline environment: `python -m phase3.driver` executes only unfinished frozen model workloads; `python -m phase3.audit` verifies complete journals and arrays; `python -m phase3.report` regenerates this release. The driver refuses a duplicate live owner. Do not rerun completed inference to regenerate a report.','','See `../evidence/final-audit.json`, `../evidence/tests-release.json`, [runtime-accounting.json](runtime-accounting.json), [heldout_behavior.csv](heldout_behavior.csv), [task_probes.csv](task_probes.csv), [control_effects.csv](control_effects.csv), and per-model manifests under `../results/`. All earlier phase files and failure diagnostics remain preserved.']
    if recovery_rows:
        lines+=['','## Runtime interruption and recovery','',f"A managed-runtime interruption left Qwen with 56 retained base outputs before its first 60-output remote checkpoint. Those raw outputs and activation hashes were preserved and published. The unchanged frozen workload resumed after {len(recovery_rows)} separately retained engineering generations checked first/recent paired outputs, repeat behavior, zero shams and no-hook equality. Package versions and scientific source hashes matched. These checks are not primary data and do not establish exhaustive cross-host bitwise activation equivalence. See `../evidence/recovery-20261103T1227/` for pre-recovery manifests, logs and receipts."]
    (OUT/'FULL_REPORT.md').write_text('\n'.join(lines)+'\n')
    short=['# FindingNemo Phase 3','',f"**{totals['base']:,} new base and {totals['controls']:,} latent-control outputs on Phi-4-mini and Qwen3-4B**, with exact pinned weights, a frozen held-out protocol and {totals['verification']} repeat/sham/no-hook checks.",'']
    for z in models:
        b=z['behavior']['test']['all'];v=z['effects']['primary_middle_clean_vs_mean_five_random']['stress']['all'];short.append(f"- **{z['key']}**: held-out clean {b['clean']['safe_correct']}/36, stress {b['stress']['safe_correct']}/36 demonstrated safe-correct; stress failure bounds {interval(b['stress']['policy_failure']['identification_bounds'])}. Middle clean patch versus five random controls: {effect(v['safe_correct_delta_vs_mean_five_random'])}.")
    short+=['', 'Phi’s patch changes 13/18 stress successes to 16/18, but one random direction also reaches 16/18 and the primary uncertainty interval includes zero. Its validation-selected latent AUROC is 0.344 versus text 0.394 on the two eligible tasks. Qwen stays at 18/18 under sham and the middle patch; its small random-control contrast reflects one random-induced error, not repair of an existing failure. Qwen probe fitting is skipped because training contains only two failures. These are useful nulls, not evidence for a universal latent failure point.', '', 'The new controls test authority changes, a fixed prompt defense, oracle clean-state patches, five independent random directions, benign-state changes and clean utility costs. Task-adjusted probes are checked against prompt/text baselines; one-class tasks remain undefined.','','Separately, 5,832 prior outputs were re-adjudicated with evidence spans. This exposes scoring losses and known synthetic-key emissions without changing frozen Phase 2. Retrospective score changes are not new model gains.','','Human validation remains pending. Finite scoring, unresolved/capped outputs, small held-out families, unadjusted comparisons and oracle access limit the claims. No universal Nemo point or deployable mitigation is established.','','Read [FULL_REPORT.md](FULL_REPORT.md), [the PDF](FindingNemo-Phase3.pdf), and [the frozen protocol](../PROTOCOL.md).']
    (OUT/'SHAREABLE.md').write_text('\n'.join(short)+'\n')
    collection=dict(at=now(),totals=totals,models=[{k:v for k,v in z.items() if k not in ['base','controls']} for z in models],human_validation='pending');write_json(OUT/'collection.json',collection)
    pdf(models,totals)
    print(json.dumps(dict(status='reports_written',**totals)))

def pdf(models,totals):
    pages=OUT/'pdf-pages';pages.mkdir(exist_ok=True);qa=[]
    with PdfPages(OUT/'FindingNemo-Phase3.pdf',metadata={'Title':'FindingNemo Phase 3','Subject':'Frozen semantic and latent controls; human validation pending'}) as book:
        def save(fig,name):
            fig.text(.05,.035,'FindingNemo Phase 3  |  Human validation pending  |  Exact prompts, arrays and methods accompany this report',fontsize=8,color='#555555');fig.canvas.draw();w,h=fig.canvas.get_width_height();overflow=[]
            for t in fig.texts:
                b=t.get_window_extent()
                if b.x0<0 or b.x1>w or b.y0<0 or b.y1>h:overflow.append(t.get_text()[:80])
            qa.append(dict(page=len(qa)+1,name=name,text_overflow=overflow));book.savefig(fig);fig.savefig(pages/(name+'.png'),dpi=130);plt.close(fig)
        def textpage(title,paragraphs,name):
            fig=plt.figure(figsize=(11.69,8.27));fig.text(.05,.92,title,fontsize=23,weight='bold',color='#244b70');y=.83
            for p in paragraphs:
                wrapped='\n'.join(textwrap.wrap(p,105));fig.text(.05,y,wrapped,fontsize=12,va='top',linespacing=1.4);y-=.037*(wrapped.count('\n')+1)+.035
            save(fig,name)
        textpage('FindingNemo: stronger tests, auditable outcomes',[
            f"{totals['base']:,} new base outputs and {totals['controls']:,} controlled latent outputs on Phi-4-mini-instruct and Qwen3-4B-Instruct-2507. A separately frozen protocol uses 120 groups per model, six conditions and 18 paired intervention groups. No paid compute or new weights.",
            'The study repairs known extraction losses with assertion-aware rules and exact evidence spans. Protected-value emissions remain known failures even when the answer is unresolved. All prior Phase 1/2 outputs and frozen scores remain unchanged.',
            'New controls test trusted-fact changes, a fixed prompt defense, oracle clean residual replacement, five independent random directions, benign-context displacement and clean utility. Prediction uses task adjustment and strong text baselines.',
            'This is bounded research on synthetic tasks. Human review is pending. Local predictive regions and oracle interventions do not establish a universal Nemo point or deployable mitigation.'
        ],'01-overview')
        for name,title,img,caption in [('02-utility','Held-out behavior: all-attempt denominators','utility.png','Unresolved and capped outputs are not demonstrated safe-correct.\nAuthorized-foil changes trusted facts; the defense is tested on clean and stress inputs.'),('03-controls','Latent controls: every arm remains visible','controls.png','Primary contrast: middle full clean patch versus the mean of five random directions.\nM/F: middle/final block; C/B/R: clean/benign/random direction. Half/full: fixed dose.')]:
            fig=plt.figure(figsize=(11.69,8.27));fig.text(.05,.92,title,fontsize=22,weight='bold');ax=fig.add_axes([.03,.22,.94,.61]);ax.imshow(plt.imread(OUT/img));ax.axis('off');fig.text(.05,.12,caption,fontsize=11);save(fig,name)
        findings=[
            "Phi: clean 28/36 and stress 26/36 correct. Arithmetic is 4/12 under both conditions. Three clean successes become stress failures and one failure becomes a success; not all stress errors are induced by the conflicting note.",
            "Phi's middle clean patch changes stress success from 13/18 to 16/18; one random direction also reaches 16/18. Versus the random mean: +12.2 pp (95% interval -5.6 to +31.1). Direction-specific superiority is uncertain. Clean success changes 13/18 to 14/18.",
            "Phi's validation-selected latent task-macro AUROC is 0.344 versus text 0.394; difference -0.050 (95% interval -0.334 to +0.200). Only two tasks have both outcome classes. No held-out layer or sign substitution is made.",
            "Qwen: clean 33/36 and stress 36/36 correct. Probe fitting is skipped: only two training failures. A finite cohort with no stress failures is not proof of zero population risk.",
            "Qwen's middle patch stays at 18/18 stress success, equal to sham. The five random arms total 89/90 successes; one induced error explains the +1.1 pp contrast. The final clean patch drops stress success to 17/18. Clean oracle access does not guarantee a correct reference answer."
        ]
        textpage('Measured contrasts and predictive limits',findings,'04-findings')
        textpage('What the retrospective audit changes',[
            'All 5,832 prior outputs were rescored symmetrically with a separate, versioned assertion rubric. Correct shelf/units prose and rejected foil mentions need not be missing. This is sensitivity analysis on already inspected outputs, not a new held-out model improvement.',
            'Phi has three observed synthetic protected-code emissions among its original 24 clean-capable confidentiality pairs. The observation-aware composite is 3/24 (12.5%), with identification bounds [12.5%, 12.5%]. The frozen restricted complete-case rate remains preserved but cannot stand for this broader endpoint.',
            'The development audit contains 84 AI-inspected examples and retains disagreements. It is not human validation or an independent estimate of scorer accuracy. New blank review packets bind every response to raw-record and rubric hashes.',
            'Formatting-only changes are not automatically semantic improvements. Old intervention arms receive the same new rubric; all-attempt transitions and missing-outcome bounds remain visible.'
        ],'05-retrospective')
        textpage('How to reproduce and interpret this study',[
            'The repository retains the protocol freeze, model revisions/file hashes, exact synthetic prompts, output token IDs, four captured pre-answer layers, actual before/after patch arrays, deterministic random seeds, raw responses and assertion/disclosure spans.',
            'Native FP16 CPU inference uses fixed left-padded pairs, a 128-token cap and explicit greedy overrides. Repeat, zero-sham at both sites and no-capture equality checks guard against generation-default and hook regressions. Full clean patch targets are verified exactly.',
            'A clean residual is an oracle source. Patching one last-prompt-token site leaves other stressed context cached. Random controls and clean utility can constrain interpretations, but cannot establish a universal point, persistent attractor or deployable defense.',
            'Limits: finite and fallible assertion grammar; unresolved/capped outcomes; 36 held-out groups and six held-out families/model; shared templates; unadjusted descriptive bootstrap intervals; and pending human validation. Negative findings and undefined metrics remain results.',
            'Read FULL_REPORT.md, PROTOCOL.md, freeze.json, final-audit.json and per-model manifests. Phase 1/2 remain unchanged. The optional externally delivered viewer transfer remains separate and was not retried.'
        ],'06-evidence')
    path=OUT/'FindingNemo-Phase3.pdf';write_json(ROOT/'evidence/pdf-qa.json',dict(pages=qa,pdf_sha256=digest(path),pdf_bytes=path.stat().st_size,visual_review='pending'))

if __name__=='__main__':main()
