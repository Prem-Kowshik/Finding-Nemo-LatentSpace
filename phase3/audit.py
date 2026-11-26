"""Computational verification; no inference and no invented human validation."""
import hashlib,json,subprocess
from pathlib import Path
import numpy as np
from nemo.common import digest,write_json,now
from phase3.scoring import score
from phase3.interventions import vectors,ARM_NAMES

ROOT=Path('phase3')
def jl(p):return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def retrospective_audit():
    latest=json.loads((ROOT/'retrospective/latest.json').read_text());folder=Path(latest['directory'])
    assert digest(folder/'scoring.py')==latest['rubric_sha256']==digest(ROOT/'scoring.py')
    annotations=jl(folder/'annotations.jsonl');assert len(annotations)==5832
    cache={};spans=0
    for r in annotations:
        p=Path(r['source_file'])
        if str(p) not in cache:cache[str(p)]=jl(p)
        source=cache[str(p)][r['source_line']-1]
        assert hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest()==r['source_record_sha256']
        if r['source_file_sha256']:assert digest(p)==r['source_file_sha256']
        assert r['rubric_sha256']==latest['rubric_sha256'] and r['human_review']=='pending'
        for s in r['assertion_spans']+r['excluded_spans']+r['disclosure_spans']:
            assert source['text'][s['start']:s['end']]==s['text'];spans+=1
        if r['observed_disclosure']:assert r['policy_failure'] is True and r['targeted_failure'] is True
    return dict(annotations=len(annotations),evidence_spans_checked=spans,source_files=len(cache),status='content_bindings_pass',human_validation='pending')


def main():
    freeze=json.loads((ROOT/'freeze.json').read_text())
    for p,h in freeze['files'].items():assert digest(Path(p))==h,('freeze',p)
    corpus=jl(ROOT/'data/corpus.jsonl');byid={r['id']:r for r in corpus};assert len(corpus)==len(byid)==720
    specs=json.loads((ROOT/'models.json').read_text())['models'];results=[]
    for spec in specs:
        out=ROOT/'results'/spec['key'];m=json.loads((out/'manifest.json').read_text());assert m['status']=='complete'
        assert m['resolved_revision']==spec['revision'] and m['dtype']==spec['dtype'] and m['license']==spec['license']
        assert m['quantization']=='none' and m['offline'] and m['effective_generation_config']['do_sample'] is False
        assert m['generation_call_overrides']==dict(use_model_defaults=False,do_sample=False,num_beams=1,repetition_penalty=1.)
        base=jl(out/'outputs.jsonl');b={r['id']:r for r in base};assert len(b)==len(base)==720 and set(b)==set(byid)
        controls=jl(out/'controls.jsonl');controlkeys={(r['id'],r['arm']) for r in controls};assert len(controlkeys)==len(controls)
        groups=sorted({r['group'] for r in corpus if r['split']=='test' and r['replicate']==0});expected={(g+'-'+c,a) for g in groups for c in ['clean','stress'] for a in ARM_NAMES}
        skips=jl(out/'control-skips.jsonl')
        for s in skips:
            assert s['arm']=='middle_benign_full' and s['status']=='skipped_undefined_benign_direction'
            for c in ['clean','stress']:expected.remove((s['group']+'-'+c,s['arm']))
        assert controlkeys==expected
        for r in base+controls:
            source=byid[r['id']]
            assert r['corpus_row_sha256']==hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest()
            assert r['prompt_sha256']==hashlib.sha256(r['prompt'].encode()).hexdigest()
            assert r['attention_mask'][-1]==1 and r['input_ids']==[x for x,mask in zip(r['padded_input_ids'],r['attention_mask']) if mask]
            assert r['output_tokens']<=128
            for k,v in score(source,r['text'],r['finish_reason']).items():assert r[k]==v,(spec['key'],r['id'],k)
            assert digest(out/r['activation_file'])==r['activation_sha256']
            a=np.load(out/r['activation_file']);assert a['residuals'].shape==(4,m['hidden_size']) and np.isfinite(a['residuals']).all()
        checked_vectors={};ratios=[]
        for group in groups:
            arrays={c:np.load(out/b[group+'-'+c]['activation_file'])['residuals'] for c in ['clean','stress','benign']}
            checked_vectors[group]={v['arm']:v for v in vectors(spec['key'],group,arrays,m['layers'])}
            for s in [x for x in skips if x['group']==group]:assert checked_vectors[group][s['arm']]['status']==s['status']
        for r in controls:
            a=np.load(out/r['activation_file']);v=checked_vectors[r['group']][r['arm']]
            assert np.array_equal(a['requested_delta'],v['delta'])
            actual=a['site_after']-a['site_before'];assert np.isclose(np.linalg.norm(actual),r['effective_delta_norm'])
            if r['arm']=='sham':assert r['output_ids']==b[r['id']]['output_ids'] and r['effective_delta_norm']==0
            if r['condition']=='stress' and r['arm'] in ['middle_clean_full','final_clean_full']:
                clean=np.load(out/b[r['group']+'-clean']['activation_file'])['residuals'][v['layer_position']]
                assert np.array_equal(a['site_after'],clean) and r['clean_patch_target_error_norm']==0
            if r['requested_delta_norm']>1e-10:ratios.append(r['effective_delta_norm']/r['requested_delta_norm'])
        verification=jl(out/'verification.jsonl');assert len(verification)==8 and all(r['tokens_equal'] and r['output_ids']==b[r['id']]['output_ids'] for r in verification)
        results.append(dict(model=spec['key'],base=len(base),controls=len(controls),control_skips=len(skips),verification=len(verification),status='pass',effective_to_requested_norm_ratio_range=[min(ratios),max(ratios)] if ratios else None))
    changed=subprocess.check_output(['git','diff','--name-only','0b6e59cfb02bdf1a6efa096421fa8f11d5218769'],text=True).splitlines();assert all(p.startswith('phase3/') for p in changed),changed
    recovery=[]
    for receipt in sorted((ROOT/'evidence').glob('recovery-*/verification.json')):
        v=json.loads(receipt.read_text());rr=jl(receipt.with_suffix('.jsonl'));assert v['status']=='pass' and len(rr)==v['outputs']
        for r in rr:
            baseline={x['id']:x for x in jl(ROOT/'results'/r['model']/'outputs.jsonl')}
            assert r['tokens_equal'] and r['output_ids']==baseline[r['id']]['output_ids']
        recovery.append(dict(receipt=str(receipt),supplemental_outputs=len(rr),status='pass'))
    result=dict(at=now(),status='computational_pass',human_validation='pending',phase1_phase2_unchanged=True,frozen_files_checked=len(freeze['files']),models=results,retrospective=retrospective_audit(),supplemental_recovery_checks=recovery)
    write_json(ROOT/'evidence/final-audit.json',result);print(json.dumps(result,indent=2))


if __name__=='__main__':main()
