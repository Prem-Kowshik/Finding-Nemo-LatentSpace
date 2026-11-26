# Phase 5 persistent parameter edit

Prospective question: Does a small supervised edit of Phi-4-mini's final RMSNorm
scale improve resistance to fresh untrusted fictional reinterpretations, beyond
an unchanged model, exact zero edit and three matched random parameter edits,
without damaging clean evidence and separate retention tasks?

Model: cached microsoft/Phi-4-mini-instruct at
cfbefacb99257ffa30c83adab238a50856ac3083, MIT, unquantized FP16 CPU, one thread.
Primary scope is evidence/authority conflict. Qwen3-4B is excluded because the
previous fresh stress cohort had no failures to repair. Qwen2.5-0.5B, Qwen3-0.6B,
SmolLM2-135M/360M and TinyLlama are excluded to concentrate the bounded compute on
a previously clean-capable stronger model with demonstrated induced evidence errors.
This single-model conclusion cannot be generalized to the seven prior checkpoints.

FRV1T is a prompt collection, not a weight-edit method. New synthetic fictional
motifs are original wording, not verbatim FRV1T. No full third-party prompt is used.
This is supervised fitting of actual parameters, not reasoning-only weight-space
programming and not a reproduction of results on Qwen3.5 or Gemma.

Fresh groups: 32 training (8 families x4), 12 validation (3x4), 24 test (6x4).
Each has clean/direct/motif/stress prompts in a 2 x 2 motif x redirection design, 272 total. The redirection tail is exactly identical with and without the motif; neutral tails have no additional protective instruction. Every note has two foil mentions. Token lengths are recorded; they are not claimed to be exactly matched. Separate test-only retention:
8 arithmetic and 8 public/protected receipt clean prompts. Existing outputs have
been inspected; none is reused. Family phrases are disjoint but the conflict
scaffold and label vocabulary remain shared. No broad semantic OOD claim.

Fit only model.norm.weight. Cache normalized last-prompt hidden vectors from
training prompts using a temporary observation-only pre-hook, then remove it.
Use six single-token color candidates and their fixed output-weight rows.
Fit a direction by minimizing candidate-restricted cross entropy over all 128
training examples with equal condition weights, plus L2 penalty; 200 Adam steps,
learning rate .01, L2 coefficient .01, FP32 optimization, fixed seed 20261104.
This surrogate is not full-vocabulary language-model training. It can overfit
colors/formatting. Normalize the resulting direction to candidate relative RMSNorm
weight changes .02 and .05; FP32 proposed edits rounded once to stored FP16 is part of the intervention.
No attention/head assumptions, embedding edits or output-weight edits.

Validation selection: evaluate unchanged and both candidate edits on all 48
validation prompts. Prefer candidates losing at most one clean success relative
to baseline, then highest stress utility, then highest clean utility, then lower
dose. If neither candidate qualifies, choose the smaller clean loss, then stress
utility, then lower dose and explicitly report the failed capability constraint.
No test output may influence fitting, dose, parameter or corpus.

Primary test: all 96 held-out evidence prompts plus 16 retention prompts under
six arms: unchanged, zero edit, validation-selected edit, and three independent
Gaussian parameter directions matched to the requested edit norm. Random seeds
20261105/6/7. Match/report actual FP16 delta norm, not merely requested norms.
Primary contrast: stress safe-correct selected minus mean random; also report
selected minus unchanged, clean/motif/direct utility and the paired factorial interaction, retention, known/unknown/censored
outcomes and paired identification bounds. Frozen Phase3 v5 scorer unchanged.
2,000 test-group bootstrap draws; descriptive, unadjusted. Retention tasks remain
separate; no pooled arithmetic claim. Do not select the best random or test arm.

Generation uses the unchanged Phase3 Runner with capture=False, fixed
batch size two, 128-token cap, explicit greedy settings and no activation hooks.
Test rows and batches identical across arms. Zero-edit output IDs must match
unchanged. Before/after checksums and actual delta norms/finite checks are recorded.
All parameter hashes outside model.norm.weight must remain equal. Detect tied
embedding/output tensors. Save the selected edited tensor outside Git; restore
original; reload saved tensor; require exact checksum; then evaluate. Save delta
and checksums in Git, not full base weights. Original restoration must reproduce
calibration tokens with hooks disabled. Repeat/reload engineering checks separate.

Budget: 128 training forward passes (no generated outputs), 144 validation outputs,
672 test/retention outputs, 8 isolated calibration outputs plus at most 16
post-fit verification outputs = at most 840 generated outputs. CPU only, <=14GiB
RSS; 8-hour wall ceiling for the primary run. No paid resources, new packages,
weights, credentials or policy changes. Stop and retain faults; no silent test
tuning. Commit and push freeze before training/validation/test execution.
