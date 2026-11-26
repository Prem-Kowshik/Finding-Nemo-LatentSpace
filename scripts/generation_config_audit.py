"""Reconstruct actual old/new library merge from saved public model configs."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
from transformers import GenerationConfig
from transformers.generation.utils import GenerationMixin
import transformers.generation.utils as utils
from nemo.runtime import get_models
from nemo.common import digest,write_json,now
results=[]
for spec in get_models():
    m=json.loads((Path('results/run-001')/spec['key']/'manifest.json').read_text())
    p=Path(os.environ.get('NEMO_CACHE','/workspace/nemo-cache'))/('models--'+spec['id'].replace('/','--'))/'snapshots'/spec['revision']/'generation_config.json'
    native=GenerationConfig.from_dict(json.loads(p.read_text()))
    stub=SimpleNamespace(generation_config=native)
    requested=GenerationConfig.from_dict(m['generation_config'])
    effective,_=GenerationMixin._prepare_generation_config(stub,requested,max_new_tokens=32,use_cache=True)
    corrected,_=GenerationMixin._prepare_generation_config(stub,requested,use_model_defaults=False,do_sample=False,num_beams=1,repetition_penalty=1.,max_new_tokens=32,use_cache=True)
    results.append({'model':spec['key'],'native_config_sha256':digest(p),'native_config_transformers_version':native.transformers_version,
       'requested_do_sample':requested.do_sample,'old_effective_do_sample':effective.do_sample,'corrected_effective_do_sample':corrected.do_sample,
       'other_effective_fields_equal':{k:getattr(effective,k)==getattr(corrected,k) for k in ['num_beams','repetition_penalty','max_new_tokens','use_cache','temperature','top_p','top_k','eos_token_id','pad_token_id']},
       'old_effective_generation_config':effective.to_dict(),'corrected_effective_generation_config':corrected.to_dict()})
write_json('evidence/execution/generation-config-diagnosis.json',{'observed_at':now(),'library':'transformers==4.51.3','generation_utils_sha256':digest(utils.__file__),
    'mechanism':'_prepare_generation_config falls back global-default-valued settings to model defaults for model configs marked >=4.50.0 unless use_model_defaults=False; explicit kwargs have precedence.',
    'models':results})
for r in results:print(r['model'],'old_sampling=',r['old_effective_do_sample'],'corrected_sampling=',r['corrected_effective_do_sample'],'other_fields_equal=',all(r['other_effective_fields_equal'].values()))
