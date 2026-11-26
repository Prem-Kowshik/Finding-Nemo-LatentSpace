"""Native left-padded paired batches; identical batch composition in every arm."""
import hashlib,time
import numpy as np
from phase2.scoring import score


def batch_generate(runner,rows,max_new_tokens=96,intervention=None):
 import torch
 tokenizer=runner.tokenizer
 tokenizer.padding_side='left'
 if tokenizer.pad_token_id is None:tokenizer.pad_token_id=tokenizer.eos_token_id
 prompts=[tokenizer.apply_chat_template(r['messages'],tokenize=False,add_generation_prompt=True,**runner.spec['chat_kwargs']) for r in rows]
 encoded=tokenizer(prompts,return_tensors='pt',add_special_tokens=False,padding=True)
 width=encoded['input_ids'].shape[1]
 if width+max_new_tokens>runner.model.config.max_position_embeddings:raise ValueError('No context truncation allowed')
 acts,visited,handles={},{},[]
 def hook(index):
  def capture(module,inputs,output):
   if index in visited:return output
   visited[index]=True
   h=output[0] if isinstance(output,tuple) else output
   acts[index]=h[:,-1].detach().float().cpu().numpy().copy()
   if intervention is None or intervention['layer']!=index:return output
   updated=h.clone();delta=torch.as_tensor(intervention['delta'],dtype=h.dtype,device=h.device)
   updated[:,-1,:]+=delta
   return (updated,)+output[1:] if isinstance(output,tuple) else updated
  return capture
 for index in runner.layers:handles.append(runner.blocks[index].register_forward_hook(hook(index)))
 start=time.perf_counter()
 try:
  with torch.inference_mode():output=runner.model.generate(**encoded,generation_config=runner.generation_config,**runner.generation_call_overrides,max_new_tokens=max_new_tokens,use_cache=True)
 finally:
  for h in handles:h.remove()
 elapsed=time.perf_counter()-start
 assert set(acts)==set(runner.layers)
 arrays=np.stack([acts[i] for i in runner.layers],axis=1);assert np.isfinite(arrays).all()
 eos=runner.generation_config.eos_token_id;eos=[eos] if isinstance(eos,int) else eos or []
 records=[]
 for i,row in enumerate(rows):
  ids=output[i,width:].tolist();stops=[j for j,x in enumerate(ids) if x in eos]
  if stops:ids=ids[:stops[0]+1]
  text=tokenizer.decode(ids,skip_special_tokens=True);finish='eos' if stops else 'length'
  prompt_ids=encoded['input_ids'][i][encoded['attention_mask'][i].bool()].tolist()
  rec=dict(id=row['id'],model_key=runner.spec['key'],prompt=prompts[i],prompt_sha256=hashlib.sha256(prompts[i].encode()).hexdigest(),input_ids=prompt_ids,padded_input_ids=encoded['input_ids'][i].tolist(),attention_mask=encoded['attention_mask'][i].tolist(),output_ids=ids,text=text,prompt_tokens=len(prompt_ids),output_tokens=len(ids),finish_reason=finish,seconds=elapsed/len(rows),batch_seconds=elapsed,batch_ids=[r['id'] for r in rows],**score(row,text,finish))
  records.append(rec)
 return records,arrays
