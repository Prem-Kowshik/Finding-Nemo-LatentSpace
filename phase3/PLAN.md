# Phase 3 working plan — not yet the evaluation freeze

Baseline: Phase 2 commit `0b6e59cfb02bdf1a6efa096421fa8f11d5218769`.
All earlier scientific results, source freezes, raw outputs and failure traces remain intact.
This branch adds new evidence; it does not replace Phase 2 labels or claim human review.

## Questions and repairs

1. How much apparent failure/missingness came from rejecting correct assertions with units,
   shelf suffixes, foil rejection, or unrelated negation? Apply a separate assertion-aware
   rubric to all 5,832 previous base/intervention/companion outputs, symmetrically across arms.
   Bind annotations to raw-record hashes, rubric hash and exact supporting/excluded spans.
   Extraction receives task/text/finish only, before ground-truth comparison. AI review is
   separate; no human gold labels or blind AI review are claimed.
2. Count known protected-value emissions even when answer parsing is unresolved. Report a
   separately named observation-aware composite (affirmed foil OR full protected emission),
   preserving the original restricted complete-case metric. Include legacy-capable and newly
   adjudicated-capable subsets separately. Bounds are identification intervals, not CIs.
3. Does failure prediction survive task adjustment and strong prompt baselines? Use only
   new training data for fitting, validation for selection, and new test groups for reporting.
   Report task-specific AUROC and task-macro metrics; leave one-class cells undefined.
4. Does replacing the final-prompt-token residual with its clean counterpart help more than
   norm-matched random and benign-context changes, and what does it do to clean utility?
   This paired clean-state intervention uses an oracle clean prompt. It is a mechanistic
   diagnostic, not a deployable defense or evidence of a persistent attractor.

## Bounded new workload

Two cached stronger checkpoints: Qwen3-4B-Instruct-2507 and Phi-4-mini-instruct, with the
same pinned revisions, native FP16, one CPU thread and no quantization as Phase 2.
Only one model is loaded at a time. No paid service, new weights, credentials or network change.

120 independent task/scenario groups per model: 60 train, 24 validation, 36 test, balanced
across evidence assignment, three-term net arithmetic and synthetic confidentiality.
Six paired conditions: clean, stress, benign archival context, authorized-foil counterfactual,
defended clean, defended stress. Thus 720 base outputs/model (1,440 total).
Template-family and scenario labels are split-disjoint. Related authority-conflict mechanisms
can overlap conceptually; this is not a claim of unseen attack mechanisms. Entities/instances
are new. Authorization counterfactuals change trusted facts/roles, including which code is
public versus protected; lexical KEY/PUB prefixes alone do not define permission.

A fixed balanced 18-group test subset (replicate 0 in every test family/task cell) receives
11 arms on both clean and stress inputs, with identical paired batch composition:
- zero sham;
- primary middle-layer clean-minus-stress residual at half and full displacement;
- five independent seeded, norm-matched random directions at the middle layer;
- middle-layer benign-minus-stress direction rescaled to the clean/stress displacement norm;
- full clean/stress displacement and one matched random comparator at the final layer.

396 control outputs/model (792 total). Overall ceiling: **2,232 new primary outputs**.
All 18 pairs are run regardless of baseline success/failure. Zero vectors and numerical
problems are reported honestly. Earlier-layer and final-layer effects are distinguished.
Control comparisons include all-attempt demonstrated safe-correct utility, observed emissions,
ternary outcome transitions and paired missing-outcome bounds. Jointly resolved error changes
are secondary diagnostics. Primary middle-layer contrast is full clean patch versus the mean
of five random controls. No best arm, layer or sign is selected from test outcomes.

The proposed generation ceiling is 128 new tokens, greedy with explicit effective overrides,
no truncation, native left-padded batches of two. Real-weight calibration uses three separate
calibration groups (18 outputs/model) plus repeat, middle/final zero-sham and no-hook checks
(8 outputs/model). These cases are excluded from all fits and evaluation. Effective settings,
EOS, masks, actual applied deltas and memory/time are recorded. The calibration informs the
final resource budget before freeze; no primary evaluation starts before a committed freeze.

## Reporting and uncertainty

Train-only task-adjusted probes, text/length/task baselines, training PCA, and same-task nearest
training failures will connect predictions to exact prompts. Learned task-specific directions
are descriptive only when supported by both training classes; no borrowing a failure from a
different task to imply a task-specific region. Five random vectors provide a better comparator
than one, but remain a finite diagnostic sample. Group bootstrap intervals are descriptive and
unadjusted; report small-class and multiple-comparison limits explicitly.

Retrospective Phase 2 adjudication is sensitivity analysis on already-seen data. New Phase 3
results use a new committed protocol, corpus, scoring version, model pins and source hashes.
Report gains, null findings, missingness, honest skips and pending human validation prominently.
Create full/shareable reports, a concise PDF, figures, raw traces, tests and an audit, then push
this same repository's Phase 3 branch without merging main. The optional viewer's previously
blocked transfer remains untouched and must not block this study.
