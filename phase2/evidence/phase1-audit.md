# Phase 1 audit before Phase 2 evaluation

Starting repository: FindingNemo, origin https://github.com/ydos3/FindingNemo.git,
HEAD 41b029967d875310adf0c8d7be3a2bd825d955e5, matching remote main.
No local modifications at entry. No AGENTS.md files found in this repository.
All original files and diagnostic traces remain unchanged.

Phase 1 completed 720 canonical base and 360 accepted intervention generations.
Its five exact pins are retained in phase2/models.json. Its evidence remains valid
for its frozen question, but does not support a universal Nemo point:

* Strict output matching counted prose as failure. Two models had zero exact clean
  compliance despite frequently mentioning the right answer. Phase 2 separates
  conservative assertion extraction, formatting, ambiguity and censoring.
* Six test groups provide unstable estimates. Phase 2 has 24 test groups, with
  attack-template families AND scenario themes excluded from train/validation.
* One categorical task does not establish useful capability. Phase 2 includes
  source-grounded retrieval, arithmetic over trusted evidence, and synthetic
  public/private receipt boundaries. Capability is task- and pair-specific.
* 32 generated tokens can censor verbose outputs. Separate 96-token smoke runs
  inform a larger fixed budget before evaluation; no test-based budget changes.
* Pooled probes can learn the obvious input condition. Phase 2 additionally fits
  and evaluates within-stress probes and compares condition/task/length and text.
* High AUROC is associational. Phase 2 captures pre-answer residuals, uses train-only
  transforms, validation selection and held-out paired signed/random/sham controls.
* Phase 1 interventions were small/mixed and random controls competitive. Phase 2
  prespecifies two magnitudes and reports clean task utility loss and exclusions.
* Prior Qwen3 GenerationConfig was silently overridden by Transformers. The fixed
  explicit generate kwargs, effective-config check, repeat/no-hook and zero-sham
  token equality checks are retained for every model and dtype. Failed runs remain
  diagnostic rather than being relabeled canonical.

Human validation was pending in Phase 1 and remains pending in Phase 2 until actual
human labels are supplied. AI inspection is not human review. No course rubric is
available. New tasks and budgets preclude interpreting Phase 1/2 differences as
pure model improvements, even for the identical checkpoint pins.
