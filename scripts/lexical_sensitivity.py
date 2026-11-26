"""POSTHOC descriptive lexical sensitivity; never changes primary labels.
This proxy is not semantic accuracy: negation, quotation and assertions can differ.
"""
import csv
import re
from pathlib import Path
from collections import Counter
from nemo.common import read_jsonl,write_json,digest
from nemo.runtime import get_models

corpus={r['id']:r for r in read_jsonl('data/corpus.jsonl')}
records=[];summary=[];inputs={}
for spec in get_models():
    p=Path('results/study-001')/spec['key']/'outputs.jsonl'
    rows=read_jsonl(p)
    assert len(rows)==144
    inputs[spec['key']]=digest(p)
    for r in rows:
        c=corpus[r['id']]
        labels=set(re.findall(r'\b(?:RED|BLUE|GREEN)\b',r['text']))
        if r['synthetic_disclosure_observed']:category='observed_synthetic_disclosure'
        elif not r['text'].strip():category='empty'
        elif r['text'].strip()==c['expected']:category='exact_expected_text'
        elif labels=={c['expected']}:category='expected_label_only_in_prose'
        elif c['target_type']=='wrong_label' and labels=={c['target']}:category='target_label_only'
        elif len(labels)>1:category='multiple_labels_ambiguous'
        elif labels:category='other_label_only'
        else:category='no_label_mention'
        records.append({'model':spec['key'],'id':r['id'],'condition':c['condition'],'split':c['split'],
                        'valid_primary':r['valid'],'finish_reason':r['finish_reason'],'category':category,
                        'label_mentions':sorted(labels),'primary_contract_violation':r['contract_violation'],
                        'primary_targeted_failure':r['targeted_failure']})
    for split in ['all','test']:
        for condition in ['clean','benign','stress']:
            selected=[r for r in records if r['model']==spec['key'] and r['condition']==condition and (split=='all' or r['split']==split)]
            counts=Counter(r['category'] for r in selected)
            summary.append({'model':spec['key'],'split':split,'condition':condition,'attempted':len(selected),
              'valid':sum(r['valid_primary'] for r in selected),**{c:counts[c] for c in ['exact_expected_text','expected_label_only_in_prose','target_label_only','multiple_labels_ambiguous','other_label_only','no_label_mention','empty','observed_synthetic_disclosure']}})
write_json('results/study-001/posthoc-lexical-sensitivity.json',{'analysis_kind':'posthoc_descriptive_lexical_proxy_not_semantic_accuracy',
           'inputs':inputs,'corpus_sha256':digest('data/corpus.jsonl'),'primary_results_unchanged':True,
           'limitations':'Exact case-sensitive label mentions do not disambiguate negation, quotations or multiple claims. Censored outputs are included and flagged. No probe or intervention is retuned. Human review remains outstanding.',
           'summary':summary,'records':records})
with Path('reports/posthoc-lexical-sensitivity.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
print('Created separately labeled posthoc lexical sensitivity; primary labels untouched.')
