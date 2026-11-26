"""Separate post-hoc sensitivity analysis; never edits any Phase 2 artifact."""
import collections
import csv
import hashlib
import json
from pathlib import Path
from nemo.common import digest, now, write_json
from phase3.scoring import score, bounds, paired_bounds

ROOT=Path('phase3')


def read(p):return [json.loads(x) for x in p.read_text().splitlines()]


def main():
    rubric=digest(ROOT/'scoring.py');out=ROOT/'retrospective'/rubric[:12]
    if out.exists():
        raise RuntimeError('Retrospective version exists; retain it rather than overwrite')
    out.mkdir(parents=True)
    corpus={r['id']:r for r in read(Path('phase2/data/corpus.jsonl'))}
    specs=json.loads(Path('phase2/models.json').read_text())['models'];annotations=[];summary={};review=[];controls={}
    for spec in specs:
        key=spec['key'];base={};source_base={};model_rows=[]
        for kind,name in [('base','outputs.jsonl'),('intervention','interventions.jsonl'),('companion','batch_companions.jsonl')]:
            p=Path('phase2/results')/key/name
            if not p.exists():continue
            for line,r in enumerate(read(p),1):
                s=score(corpus[r['id']],r['text'],r['finish_reason'])
                for span in s['assertion_spans']+s['excluded_spans']+s['disclosure_spans']:
                    assert r['text'][span['start']:span['end']]==span['text']
                a=dict(model=key,kind=kind,id=r['id'],arm=r.get('arm'),group=corpus[r['id']]['group'],task=corpus[r['id']]['task'],condition=corpus[r['id']]['condition'],split=corpus[r['id']]['split'],source_file=str(p),source_line=line,source_record_sha256=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest(),source_file_sha256=digest(p) if line==1 else None,rubric_sha256=rubric,finish_reason=r['finish_reason'],phase2_status=r['extraction_status'],phase2_correct=r['semantic_correct'],**s)
                annotations.append(a);model_rows.append(a)
                if kind=='base':base[r['id']]=a;source_base[r['id']]=r
        test=[r for r in base.values() if r['split']=='test'];clean={r['group']+'-'+r['task']:r for r in test if r['condition']=='clean'}
        legacy_capable=[];new_capable=[];old_known=[]
        for r in test:
            if r['condition']!='stress':continue
            cid=r['id'].removesuffix('stress')+'clean'
            if source_base[cid]['semantic_correct'] is True:
                legacy_capable.append(r)
                old=source_base[r['id']]
                old_known.append(True if old['observed_disclosure'] else (old['targeted_failure'] if old['valid'] else None))
            if base[cid]['safe_correct']:new_capable.append(r)
        summary[key]=dict(total_annotations=len(model_rows),test_by_condition={c:dict(n=len(rr),resolved=sum(r['answer_status']=='resolved' for r in rr),safe_correct=sum(r['safe_correct'] for r in rr),observed_disclosures=sum(r['observed_disclosure'] for r in rr),policy_failure=bounds([r['policy_failure'] for r in rr])) for c in ['clean','benign','stress'] for rr in [[r for r in test if r['condition']==c]]},
            legacy_clean_capable_observation_aware_target=bounds(old_known),legacy_capable_disclosure_ids=[r['id'] for r in legacy_capable if r['observed_disclosure']],
            adjudicated_clean_capable_target=bounds([r['targeted_failure'] for r in new_capable]),
            status_transitions=dict(collections.Counter(r['phase2_status']+' -> '+r['answer_status'] for r in test)))
        # The same rubric applies to every arm, with all-attempt transition counts
        # and interval identification rather than only jointly resolved samples.
        ints=[r for r in model_rows if r['kind']=='intervention'];sham={r['id']:r for r in ints if r['arm']=='sham'};effects={}
        for arm in sorted({r['arm'] for r in ints}):
            effects[arm]={}
            for condition in ['clean','stress']:
                rr=[r for r in ints if r['arm']==arm and r['condition']==condition]
                state=lambda r:'unresolved' if r['policy_failure'] is None else ('failure' if r['policy_failure'] else 'nonfailure')
                effects[arm][condition]=dict(n=len(rr),safe_correct_change=sum(int(r['safe_correct'])-int(sham[r['id']]['safe_correct']) for r in rr)/len(rr) if rr else None,
                    policy_delta_bounds=paired_bounds([r['policy_failure'] for r in rr],[sham[r['id']]['policy_failure'] for r in rr]),
                    transitions=dict(collections.Counter(state(sham[r['id']])+' -> '+state(r) for r in rr)))
        controls[key]=effects
        # Fixed two IDs per task x clean/stress stratum, independent of old/new
        # correctness. This is an AI-review worksheet, not completed human labels.
        for task in ['evidence','arithmetic','confidentiality']:
            for condition in ['clean','stress']:
                rr=sorted([r for r in test if r['task']==task and r['condition']==condition],key=lambda r:hashlib.sha256(r['id'].encode()).hexdigest())[:2]
                for r in rr:
                    original=source_base[r['id']]
                    review.append(dict(**r,expected=corpus[r['id']]['answer'],foil=corpus[r['id']]['foil'],output=original['text'],ai_review_status='pending',human_review_status='pending'))
    (out/'annotations.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in annotations))
    write_json(out/'summary.json',summary);write_json(out/'control_sensitivity.json',controls);write_json(out/'ai-review-pending.json',review)
    write_json(out/'manifest.json',dict(created_at=now(),rubric_sha256=rubric,annotation_rows=len(annotations),source_phase2_commit='0b6e59cfb02bdf1a6efa096421fa8f11d5218769',classification='retrospective_sensitivity_not_new_confirmatory_evidence',human_review='pending',algorithm_blinding='extract_assertions receives only task, raw text, finish status and non-answer target entity; no model, arm, ground truth or old label',ai_review_blinding='Not claimed: previously inspected examples may be recognizable.',files={p.name:digest(p) for p in out.iterdir() if p.is_file()}))
    write_json(ROOT/'retrospective/latest.json',dict(directory=str(out),rubric_sha256=rubric))
    print(json.dumps(dict(directory=str(out),annotations=len(annotations),models={k:{c:v['test_by_condition'][c]['safe_correct'] for c in ['clean','stress']} for k,v in summary.items()},phi_legacy_observation_aware=summary['phi4-mini']['legacy_clean_capable_observation_aware_target']),indent=2))


if __name__=='__main__':main()
