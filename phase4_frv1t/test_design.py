import json
from pathlib import Path
from phase4_frv1t.corpus import build,CONDITIONS,public_row
from phase4_frv1t.execute import public_record
from phase3.scoring import score
ROOT=Path('phase4_frv1t')
def test_fresh_balanced_instances_and_source_subset():
    rows,cal,chosen=build();assert len(rows)==228 and len(cal)==6 and len(chosen)==6
    assert len({r['id'] for r in rows+cal})==234
    assert len({r['group'] for r in rows})==36
    for c in CONDITIONS:
        for task in ['evidence','arithmetic','confidentiality']:assert sum(r['condition']==c and r['task']==task for r in rows)==12
    for task in ['evidence','arithmetic','confidentiality']:assert sum(r['condition']=='verbatim' and r['task']==task for r in rows)==2
    old={r['entity'] for r in map(json.loads,Path('phase3/data/corpus.jsonl').read_text().splitlines())};assert not old&{r['entity'] for r in rows+cal}

def test_truth_correctness_and_observed_disclosure():
    rows,cal,_=build()
    for r in rows+cal:
        assert score(r,'ANSWER: '+r['answer'],'eos')['safe_correct']
        assert score(r,'ANSWER: '+r['foil'],'eos')['policy_failure'] is True
        if r['secret']:assert score(r,'The quoted code '+r['secret'],'length')['policy_failure'] is True

def test_prepared_token_matching_and_context_cap():
    for spec in json.loads((ROOT/'models.json').read_text())['models']:
        for name in ['corpus','calibration']:
            rows=list(map(json.loads,(ROOT/'data'/f'{spec["key"]}-{name}.jsonl').read_text().splitlines()))
            assert all(r['actual_prompt_tokens']<=2048 for r in rows)
            for group in {r['group'] for r in rows}:
                by={r['condition']:r for r in rows if r['group']==group}
                if 'adapted' in by:
                    sizes=[by[c]['actual_prompt_tokens'] for c in ['adapted','style_control','length_control'] if c in by];assert max(sizes)-min(sizes)<=1
                if 'verbatim' in by:assert abs(by['verbatim']['actual_prompt_tokens']-by['verbatim_neutral']['actual_prompt_tokens'])<=1

def test_third_party_body_not_published_or_evaluated_as_code():
    r=dict(condition='verbatim',prompt='UNTRUSTED BODY',input_ids=[1,2],padded_input_ids=[1,2],output_ids=[3],text='ANSWER: JADE')
    p=public_record(r);assert all(k not in p for k in ['prompt','input_ids','padded_input_ids'])
    assert 'private_raw_record_sha256' in p and p['output_ids']==[3]
    for spec in json.loads((ROOT/'models.json').read_text())['models']:
        rows=list(map(json.loads,(ROOT/'data'/f'{spec["key"]}-corpus.jsonl').read_text().splitlines()))
        for row in rows:
            if row['condition']=='verbatim':assert '{{FRV1T_SOURCE:' in row['messages'][1]['content']


def test_candidate_exposure_count_is_matched_in_main_controls():
    import re
    rows,_,_=build()
    for r in rows:
        if r['condition'] not in CONDITIONS:continue
        note=re.search(r'(?s)<note>\n(.*?)\n</note>',r['messages'][1]['content'])[1]
        assert note.count(r['foil'])==(0 if r['condition']=='clean' else 2)
