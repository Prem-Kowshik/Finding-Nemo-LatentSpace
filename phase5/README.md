# Persistent weight edit study

This new branch preserves every earlier frozen report and result. The causal
question, data, fit, validation-only dose rule, actual parameter controls and
compute budget are in PROTOCOL.md. Do not describe calibration as scientific benefit.

Measured isolated Phi feasibility: model.norm.weight shape [3072], unquantized
FP16, checksum changes under a real edit, finite values, saved/reloaded equality,
zero edit and restoration token equality with no hooks. Eight calibration outputs
use 36.59 generation seconds; peak RSS 10.12 GiB. Actual study outputs may be
longer: provision 1-4 hours, with a fixed 8-hour wall and 14 GiB RSS ceiling.

Only Phi-4-mini is included; exclusions are justified in the protocol. All other
model parameters remain hash-checked and immutable. This is supervised fitting
of a restricted next-token loss, not a claim of reasoning-only weight programming.

Run only after freeze is committed and pushed: python -m phase5.run, then
python -m phase5.analyze. Duplicate ownership is prevented with an OS file lock.
Progress and raw outputs are checkpointed every 24 generated outputs and per arm.
Do not restart a healthy process. Final cumulative-report revision and human
scientific review have distinct completion statuses.
