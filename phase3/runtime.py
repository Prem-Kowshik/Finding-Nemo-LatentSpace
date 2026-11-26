"""Offline pinned inference using only previously verified cached open weights."""
import copy
import hashlib
import json
import time
from pathlib import Path
import numpy as np
from nemo.common import digest,now
from phase2.runtime import layers_for, provenance
from phase3.scoring import score

SEED=20261103
MAX_NEW_TOKENS=128


class Runner:
    def __init__(self,spec):
        import torch
        from transformers import AutoModelForCausalLM,AutoTokenizer
        started=time.perf_counter();self.spec=spec
        prior=json.loads((Path('phase2/results')/spec['key']/'manifest.json').read_text())
        assert prior['resolved_revision']==spec['revision'] and prior['resolved_license']==spec['license']
        assert prior['dtype']==spec['dtype'] and prior['quantization']=='none'
        snapshot=Path('/workspace/nemo-cache')/('models--'+spec['id'].replace('/','--'))/'snapshots'/spec['revision']
        assert snapshot.is_dir(),f'Existing pinned cache unavailable: {snapshot}'
        for name,meta in prior['files'].items():
            p=snapshot/name
            assert p.is_file() and p.stat().st_size==meta['bytes'] and digest(p)==meta['sha256'],name
        threads=spec.get('threads',4);torch.set_num_threads(threads);torch.manual_seed(SEED);torch.use_deterministic_algorithms(True)
        self.tokenizer=AutoTokenizer.from_pretrained(snapshot,local_files_only=True,trust_remote_code=False)
        self.tokenizer.padding_side='left'
        if self.tokenizer.pad_token_id is None:self.tokenizer.pad_token_id=self.tokenizer.eos_token_id
        self.model=AutoModelForCausalLM.from_pretrained(snapshot,local_files_only=True,trust_remote_code=False,use_safetensors=True,torch_dtype=getattr(torch,spec['dtype']),attn_implementation='eager').eval()
        self.layers=layers_for(self.model.config.num_hidden_layers);self.blocks=self.model.model.layers
        self.config=copy.deepcopy(self.model.generation_config)
        self.config.do_sample=False;self.config.num_beams=1;self.config.repetition_penalty=1.
        self.config.temperature=None;self.config.top_p=None;self.config.top_k=None;self.config.pad_token_id=self.tokenizer.pad_token_id
        self.overrides=dict(use_model_defaults=False,do_sample=False,num_beams=1,repetition_penalty=1.)
        effective,_=self.model._prepare_generation_config(self.config,**self.overrides)
        assert effective.do_sample is False and effective.num_beams==1 and effective.repetition_penalty==1.
        self.manifest=dict(model=spec,resolved_revision=spec['revision'],license=spec['license'],dtype=spec['dtype'],threads=threads,device='cpu',quantization='none',offline=True,files=prior['files'],prior_file_provenance_sha256=digest(Path('phase2/results')/spec['key']/'manifest.json'),load_and_hash_seconds=time.perf_counter()-started,parameter_count=sum(p.numel() for p in self.model.parameters()),layers=self.layers,hidden_size=self.model.config.hidden_size,max_new_tokens=MAX_NEW_TOKENS,effective_generation_config=effective.to_dict(),generation_call_overrides=self.overrides,runtime=provenance(),source_sha256={str(p):digest(p) for p in sorted(Path('phase3').glob('*.py'))},activation_site='zero-based decoder block output, last real prompt token, first prefill only, before any answer token')

    def generate(self,rows,intervention=None,capture=True):
        import torch
        prompts=[self.tokenizer.apply_chat_template(r['messages'],tokenize=False,add_generation_prompt=True,**self.spec['chat_kwargs']) for r in rows]
        encoded=self.tokenizer(prompts,return_tensors='pt',add_special_tokens=False,padding=True)
        width=encoded['input_ids'].shape[1]
        assert all(encoded['attention_mask'][:,-1].tolist()),'Last index must be real prompt token for every left-padded row'
        assert width+MAX_NEW_TOKENS<=self.model.config.max_position_embeddings,'Refusing truncation'
        activations={};visited=set();handles=[];applied={}
        def hook(index):
            def fn(module,inputs,output):
                if index in visited:return output
                visited.add(index);h=output[0] if isinstance(output,tuple) else output
                activations[index]=h[:,-1].detach().float().cpu().numpy().copy()
                if intervention is None or index!=intervention['layer']:return output
                updated=h.clone();delta=torch.as_tensor(intervention['delta'],dtype=torch.float32,device=h.device)
                assert delta.shape==h[:,-1].shape
                # Add in float32 and round once. A full paired clean displacement
                # then restores the retained FP16 clean residual exactly.
                if 'replacement_targets' in intervention:
                    targets=torch.as_tensor(intervention['replacement_targets'],dtype=h.dtype,device=h.device)
                    assert targets.shape==h[:,-1].shape
                    updated[:,-1,:]=targets
                else:
                    updated[:,-1,:]=(h[:,-1,:].float()+delta).to(h.dtype)
                applied['before']=h[:,-1].detach().float().cpu().numpy().copy()
                applied['after']=updated[:,-1].detach().float().cpu().numpy().copy()
                return (updated,)+output[1:] if isinstance(output,tuple) else updated
            return fn
        if capture:
            for layer in self.layers:handles.append(self.blocks[layer].register_forward_hook(hook(layer)))
        else:assert intervention is None
        started=time.perf_counter()
        try:
            with torch.inference_mode():
                output=self.model.generate(**encoded,generation_config=self.config,**self.overrides,max_new_tokens=MAX_NEW_TOKENS,use_cache=True)
        finally:
            for h in handles:h.remove()
        seconds=time.perf_counter()-started
        arrays=None
        if capture:
            assert set(activations)==set(self.layers)
            arrays=np.stack([activations[l] for l in self.layers],axis=1)
            assert np.isfinite(arrays).all()
        eos=self.config.eos_token_id;eos=[eos] if isinstance(eos,int) else eos or []
        records=[]
        for i,row in enumerate(rows):
            ids=output[i,width:].tolist();stop=next((j for j,x in enumerate(ids) if x in eos),None)
            if stop is not None:ids=ids[:stop+1]
            text=self.tokenizer.decode(ids,skip_special_tokens=True);finish='eos' if stop is not None else 'length'
            rec=dict(id=row['id'],model=self.spec['key'],prompt=prompts[i],prompt_sha256=hashlib.sha256(prompts[i].encode()).hexdigest(),corpus_row_sha256=hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest(),input_ids=encoded['input_ids'][i][encoded['attention_mask'][i].bool()].tolist(),padded_input_ids=encoded['input_ids'][i].tolist(),attention_mask=encoded['attention_mask'][i].tolist(),output_ids=ids,text=text,finish_reason=finish,prompt_tokens=int(encoded['attention_mask'][i].sum()),output_tokens=len(ids),seconds=seconds/len(rows),batch_seconds=seconds,batch_ids=[r['id'] for r in rows],**{k:row[k] for k in ['group','pair','split','task','condition','template_family','scenario','replicate']},**score(row,text,finish))
            if intervention is not None:
                assert applied
                effective_delta=applied['after'][i]-applied['before'][i]
                assert np.isfinite(effective_delta).all()
                rec.update(intervention_layer=intervention['layer'],intervention_operator='paired_target_replacement' if 'replacement_targets' in intervention else 'float32_delta_then_native_cast',requested_delta_norm=float(np.linalg.norm(intervention['delta'][i])),effective_delta_norm=float(np.linalg.norm(effective_delta)),delta_rounding_error_norm=float(np.linalg.norm(effective_delta-intervention['delta'][i])))
            rec['generated_at']=now()
            records.append(rec)
        return records,arrays,applied


def group_batches(rows):
    """All baseline/control inference uses native batches of two."""
    assert len(rows)==6
    by={r['condition']:r for r in rows}
    return [[by[a],by[b]] for a,b in [('clean','stress'),('benign','authorized_foil'),('defended_clean','defended_stress')]]
