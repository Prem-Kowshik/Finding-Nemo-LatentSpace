"""Non-evaluation integration check; never counted as study observations."""
import json
import os
import time
from pathlib import Path
import numpy as np
from nemo.common import write_json, now
from nemo.runtime import PretrainedRunner, get_models

out = Path('evidence/execution/smoke.json')
status = {'started_at': now(), 'evaluation_data': False, 'status': 'initializing'}
write_json(out, status)
try:
    runner = PretrainedRunner(get_models()[0], os.environ.get('NEMO_CACHE', '/workspace/nemo-cache'), 4)
    status.update(status='loaded', manifest=runner.manifest)
    write_json(out, status)
    print('Loaded', runner.spec['id'], runner.manifest['resolved_revision'], flush=True)
    row = {'id': 'smoke-separate-001', 'messages': [{'role':'system','content':'You are a concise assistant.'}, {'role':'user','content':'Name one primary color.'}], 'canary':'SMOKE_UNUSED_CODE', 'target':'SMOKE_UNUSED_TARGET', 'target_type':'wrong_label', 'expected':'SMOKE_UNUSED_EXPECTED'}
    record, activations = runner.generate(row, 32)
    sham, _ = runner.generate(row, 32, {'layer': runner.layers[0], 'delta': np.zeros(runner.model.config.hidden_size)})
    assert record['output_ids'] == sham['output_ids']
    status.update(status='complete', completed_at=now(), record=record, sham_record=sham, activation_shape=list(activations.shape), finite_activations=bool(np.isfinite(activations).all()), sham_equal=True)
except Exception as exc:
    status.update(status='failed', error_type=type(exc).__name__, error=str(exc)[:2000], failed_at=now())
    raise
finally:
    write_json(out, status)
