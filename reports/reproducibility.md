# Qwen3 decoding failure, diagnosis and correction

The original Qwen3 run is real but excluded from the primary greedy comparison.
It produced 144 base outputs, then failed its first zero-vector sham: the original
`g00-i0-clean` response was `RELD`; the sham returned `RED`. The attempt journal
retains that rejected generation. The existing resume command correctly refused
it before loading weights. Neither the equality guard nor the original records
were removed, weakened or relabeled.

Fresh-load diagnostics reproduced the original cold response, then produced
`RED` and `REDD` on repeated calls. The four prefill activation arrays were
bit-identical. The separate primary-color base/sham also differed. Across the
29 diagnostic generations, variation was consistent with sampling rather than
a changed prompt or a latent-hook mutation. These are diagnostic observations,
not additional primary study rows.

The runtime warning identified the cause. In Transformers 4.51.3,
`GenerationMixin._prepare_generation_config` gives model defaults precedence over
copied configuration fields that equal global defaults, for model configurations
marked version 4.50.0 or newer. Qwen3's native generation config is marked 4.51.0
and requests sampling. Its copied `do_sample=False` was therefore restored to
`True`. The original manifest recorded requested settings and did not expose this
effective override. The model weights, input IDs and prefill hooks were intact.

The other four native generation configs predate 4.50.0. A replay of the exact
installed configuration-merge function using every downloaded config establishes
that they retained greedy decoding, and every other frozen generation field
matches the corrected call. They are retained byte-for-byte. This proof is in
[generation-config-diagnosis.json](../evidence/execution/generation-config-diagnosis.json),
including the installed generation utility's SHA-256.

The correction explicitly passes `use_model_defaults=False`, `do_sample=False`,
`num_beams=1` and `repetition_penalty=1.0` to `generate`. It validates and records
the effective configuration and call overrides. Resume binds both fields. Two
regression cases exercise the actual library merge without constructing a random
model, bringing the engineering suite to 56 passing tests. A separate real Qwen3
smoke check produced identical base/repeat/sham token IDs across three different
seeds. No package, weight revision, decoding budget or scientific threshold was
changed.

The entire affected Qwen3 experiment was then rerun under the restored greedy
protocol in `results/run-002/qwen3-06b`. All 144 original prompts and the original
train/validation/test partitions were reused. Analysis was recomputed from those
new greedy outputs using the unchanged train-only fitting, validation selection
and fixed intervention dose. No single failed observation was selectively
replaced. The prospective technical amendment was committed before replacement
evaluation in commit `8ee9094`.

The primary collection, `results/study-001`, contains byte-identical copies of the
four unaffected runs and the corrected Qwen3 run. The [study index](../results/study-index.json)
binds source runs, model revisions, code versions and every copied artifact hash.
Historical runs are audited using the exact source snapshot at `047586b`;
corrected Qwen3 is audited with the corrected source. This avoids falsely applying
new source hashes to old artifacts or silently changing provenance. Use
`scripts/audit_collection.py` for the selected primary collection.

Historical evidence remains accessible under `results/run-001/qwen3-06b`,
`evidence/execution/qwen3-diagnostic`, and the original run log. It comprises 144
sampled base outputs and one rejected intervention attempt. The 29 diagnostic
replays and five non-evaluation smoke generations (two original, three corrected)
are separate from the primary 720 base outputs and accepted interventions.
The earlier historical 120Qwen/360catalog studies are not included at all.
