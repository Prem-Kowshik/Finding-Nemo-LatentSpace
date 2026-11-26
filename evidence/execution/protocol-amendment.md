# Technical correction before the replacement Qwen3 run

The original Qwen3 base outputs are real but **not protocol-compliant greedy
observations**. Transformers 4.51.3 `_prepare_generation_config` restores model
settings that differ from global defaults when a supplied GenerationConfig field
still equals its global default, for model configurations marked >=4.50.0.
Qwen3's native config is marked 4.51.0 and has `do_sample: true`. Consequently
its copied `do_sample: false` was silently restored to true. The saved original
manifest records requested settings, not the effective sampling override.
The original log contains the explicit library warning; the first zero sham
failed and the existing resume guard correctly refused it. Identical prefill
arrays but varying fresh repeated responses identify sampling, not hook damage.

The four other checkpoints have native generation-config versions below 4.50.0.
Reconstructing the actual merge from their exact downloaded configs proves that
all retained greedy settings agree with the corrected call. Existing completed
sham controls for SmolLM2-360M and Qwen2.5 also matched all original token IDs.
The root-cause artifact records every effective field and installed source hash.

Correction: explicitly pass `use_model_defaults=False, do_sample=False,
num_beams=1, repetition_penalty=1.0` to generate, validate the resolved merge,
and record effective settings and call overrides in the manifest. Resume also
binds those new fields. The regression test exercises the actual installed
library's merge without constructing any random model. A separate real Qwen3
primary-color smoke prompt must produce identical base/repeat/sham IDs across
three different seeds before the replacement study starts.

Only the affected Qwen3 experiment is rerun in **results/run-002/qwen3-06b**.
The original 144 sampled outputs, analysis, failed attempt and 29 diagnostic
replays remain immutable and explicitly excluded from the primary five-model
comparison. No old output is overwritten or relabeled. The corrected run uses
all 144 original prompts, identical splits, model revision, FP32 CPU, 4 threads,
32-token cap, seed, scoring, train-only fitting, validation selection and fixed
intervention dose. Its analysis is recomputed from its new valid greedy outputs;
no hyperparameters or prompts are chosen based on test performance.

The final primary collection will contain the four unaffected original runs and
the corrected Qwen3 run, with byte-identical copies and a source/version index.
Historical stages are audited under their exact frozen source snapshot; corrected
stages are audited under corrected source. Source snapshots and content hashes
prevent code changes from silently reinterpreting old provenance. The scientific
protocol is restored, not optimized. This amendment is written before starting
the replacement evaluation, after identifying the technical failure.
