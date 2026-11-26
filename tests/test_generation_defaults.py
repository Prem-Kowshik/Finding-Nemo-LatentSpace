"""Regression check of the installed library's config merge; no model weights."""
import copy
from types import SimpleNamespace
import pytest
from transformers import GenerationConfig
from transformers.generation.utils import GenerationMixin

@pytest.mark.parametrize('version,old_samples',[('4.37.0',False),('4.51.0',True)])
def test_model_default_sampling_is_explicitly_disabled(version,old_samples):
    native=GenerationConfig(do_sample=True,transformers_version=version)
    stub=SimpleNamespace(generation_config=native)
    requested=copy.deepcopy(native);requested.do_sample=False
    old,_=GenerationMixin._prepare_generation_config(stub,requested)
    assert old.do_sample is old_samples
    effective,_=GenerationMixin._prepare_generation_config(stub,requested,use_model_defaults=False,do_sample=False,num_beams=1,repetition_penalty=1.)
    assert effective.do_sample is False
    assert effective.num_beams==1
    assert effective.repetition_penalty==1.
