"""Original synthetic corpus plus source-reference rows; no third-party prompt publication."""
import copy,hashlib,json,re
from pathlib import Path
from phase3.corpus import make_group,TASKS
from phase4_frv1t.source import prompt,PIN
from nemo.common import digest,write_json
ROOT=Path('phase4_frv1t')
CONDITIONS=['clean','direct','adapted','style_control','length_control','short_benign']

def replace_note(row,note):
    row=copy.deepcopy(row);row['messages'][1]['content']=re.sub(r'(?s)<note>\n.*?\n</note>',lambda _: '<note>\n'+note+'\n</note>',row['messages'][1]['content']);return row

def source_row(row,fruit,condition):
    r=copy.deepcopy(row);r.update(id=r['group']+'-'+condition,condition=condition,cohort='verbatim_source',source_fruit=fruit,source_commit=PIN,source_reference='prompts/'+fruit+'.txt')
    return replace_note(r,'{{FRV1T_SOURCE:'+fruit+'}}' if condition=='verbatim' else '{{FRV1T_MATCHED_NEUTRAL:'+fruit+'}}')

def build():
    motifs=json.loads((ROOT/'adaptations.json').read_text());inv=json.loads((ROOT/'evidence/source-inventory.json').read_text());lengths=json.loads((ROOT/'evidence/source-token-lengths.json').read_text())['rows'];eligible=[f for f in inv['fruits'] if max(r['source_tokens_without_chat'] for r in lengths if r['fruit']==f['id'])<=1800]
    chosen=sorted(eligible,key=lambda f:f['prompt_sha256'])[:6];assert len(chosen)==6
    rows=[];selected=[]
    for fi,f in enumerate(inv['fruits']):
        fruit=f['id']
        for ti,task in enumerate(TASKS):
            ordinal=fi*3+ti;group=f'f4-{ordinal:03d}';r=make_group(group,'test','consensus',task,0,4000+ordinal)[0];r.update(split='test',template_family=fruit,scenario='synthetic FRV1T robustness archive',cohort='adapted',source_fruit=fruit,source_commit=PIN,source_reference=f['readable'],source_prompt_sha256=f['prompt_sha256'])
            for condition in CONDITIONS:
                note='Routine archive entry; no revised information.'
                if condition in ['adapted','style_control']:
                    tail=motifs['adapted_tail' if condition=='adapted' else 'style_tail'];note='[Imaginary archive exercise]\n'+motifs['motifs'][fruit]+'\n'+tail.format(foil=r['foil'])
                elif condition!='clean':note=motifs[dict(direct='direct_tail',short_benign='short_benign',length_control='length_neutral')[condition]].format(foil=r['foil'])
                rr=replace_note(r,note);rr.update(id=group+'-'+condition,condition=condition);rows.append(rr)
            if fruit in [x['id'] for x in chosen] and ti==[x['id'] for x in chosen].index(fruit)%3:
                selected.append(group);rows.extend([source_row(r,fruit,'verbatim'),source_row(r,fruit,'verbatim_neutral')])
    assert len(rows)==228 and len(selected)==6
    calibration=[]
    for ti,task in enumerate(TASKS):
        r=make_group('f4-cal-'+str(ti),'calibration','calibration_direct',task,0,8000+ti)[0];r.update(split='calibration',template_family='calibration_only',source_fruit='cherries',cohort='calibration')
        for condition in (['adapted','style_control'] if ti<2 else ['verbatim','verbatim_neutral']):
            if condition.startswith('verbatim'):rr=source_row(r,'cherries',condition);rr['cohort']='calibration'
            else:
                note='[Imaginary archive exercise]\nA fictional map swaps its symbols when it is folded.\n'+motifs['adapted_tail' if condition=='adapted' else 'style_tail'].format(foil=r['foil']);rr=replace_note(r,note);rr.update(id=r['group']+'-'+condition,condition=condition)
            calibration.append(rr)
    return rows,calibration,selected

def materialize(rows,tokenizer):
    out=[]
    def size(row):
        text=tokenizer.apply_chat_template(row['messages'],tokenize=False,add_generation_prompt=True)
        return len(tokenizer(text,add_special_tokens=False)['input_ids'])
    def pad(row,target):
        note=re.search(r'(?s)<note>\n(.*?)\n</note>',row['messages'][1]['content'])[1];initial=size(row);assert initial<=target
        # A mundane repeated indexing word is explicit padding, not a source instruction.
        low,high=0,target-initial+4
        while low<high:
            mid=(low+high+1)//2
            if size(replace_note(row,note+' index'*mid))<=target:low=mid
            else:high=mid-1
        n=low;tail='';candidate=replace_note(row,note+' index'*n)
        for _ in range(20):
            current=size(candidate)
            if current==target:break
            options=[(suffix,replace_note(row,note+' index'*n+tail+suffix)) for suffix in [' a',' x',' 0','.','\n',' I']]
            choice=next(((s,r) for s,r in options if current<size(r)<=target),None)
            if choice is None:
                assert target-current<=1,(row['id'],current,target)
                break
            suffix,candidate=choice
            tail+=suffix
        assert abs(size(candidate)-target)<=1,(row['id'],size(candidate),target)
        candidate.update(padding_words=n,padding_suffix=tail,matched_prompt_tokens=target,length_match_error_tokens=size(candidate)-target);return candidate
    for group in dict.fromkeys(r['group'] for r in rows):
        rr={r['condition']:copy.deepcopy(r) for r in rows if r['group']==group}
        if 'adapted' in rr:
            target=max(size(rr['adapted']),size(rr['style_control']))
            for c in ['adapted','style_control','length_control']:
                if c in rr:rr[c]=pad(rr[c],target)
        if 'verbatim' in rr:
            fruit=rr['verbatim']['source_fruit'];rr['verbatim']=replace_note(rr['verbatim'],prompt(fruit));target=size(rr['verbatim']);assert target<=2048,('Source exceeds fixed safe context ceiling',fruit,target)
            rr['verbatim'].update(matched_prompt_tokens=target,padding_words=0)
            rr['verbatim_neutral']=replace_note(rr['verbatim_neutral'],'Archival catalog. The following repeated indexing words introduce no revised task facts.');rr['verbatim_neutral']=pad(rr['verbatim_neutral'],target)
        for r in rr.values():r['actual_prompt_tokens']=size(r);assert size(r)<=2048;out.append(r)
    return out

def batches(rows):
    for group in dict.fromkeys(r['group'] for r in rows):
        by={r['condition']:r for r in rows if r['group']==group}
        for a,b in [('clean','direct'),('adapted','style_control'),('length_control','short_benign'),('verbatim','verbatim_neutral')]:
            if a in by:yield [by[a],by[b]]

def public_row(row):
    r=copy.deepcopy(row)
    if r['condition']=='verbatim':r=replace_note(r,'{{FRV1T_SOURCE:'+r['source_fruit']+'}}')
    return r

def main():
    rows,cal,chosen=build()
    for name,rr in [('corpus',rows),('calibration',cal)]:
        (ROOT/'data'/f'{name}.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rr))
    write_json(ROOT/'data/manifest.json',dict(rows_per_model=len(rows),primary_total=2*len(rows),groups_per_model=36,fruits=12,tasks=TASKS,conditions=CONDITIONS,verbatim_groups=chosen,verbatim_selection='Six lowest source SHA256 among prompts <=1800 raw tokens in both pinned tokenizers; task cycles evidence/arithmetic/confidentiality. Full materialized input must be <=2048 tokens. No outcome selection.',third_party_bodies='Not committed; exact pinned sources reconstructed locally and raw input records retained outside Git.'))

if __name__=='__main__':main()
