# collab human-review kit (4-label, offline, self-testing)

A turnkey kit so **2-3 people can hand-label ~200 model outputs** and we can report
**inter-rater agreement** and **agreement with the rule-based scorer**. This fills what the
study's own `NEXT_STEPS.md` (A) calls *"the biggest credibility gap an examiner will raise"*:
every FindingNemo result is machine-scored and **no phase has any human labels**.

This folder is **additive**. It does not modify the author's existing `human-review/` kit,
`results/`, `evidence/`, `reports/`, or any `phase*/`. It reads the saved outputs read-only.

## Why it matters for the paper

`FINAL_REPORT.md` **§9 "Human validation (pending)"** is written as an open slot:

> *"Recommended: two people independently label about 200 stratified outputs, then report
> Cohen's κ against the rule-based scorer."*

Running this kit produces exactly that. Drop the numbers from `agreement_report.md` into a
table in §9 (which already satisfies the §12 Conclusion checklist line "Human labels with κ").
Suggested wording:

> Three annotators independently labelled a failure-enriched, stratified sample of 200 outputs
> (seed 42; Phases 1, 2, 3, 5, 6; blind to model, phase, condition and scorer verdict) into four classes
> {correct, wrong-label, leak, unclear}. Inter-annotator agreement was Fleiss' κ = __ (95% CI
> __–__). Against the human majority, the rule-based scorer reached __% agreement
> (Cohen's κ = __, 95% CI __–__) on this failure-enriched sample; per-phase and the confusion
> matrix are in `collab/human-review/agreement_report.md`.

This is the standard **LLM/automatic-judge vs human** validation. The canonical reference is
**Zheng et al. 2023, "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena", arXiv:2306.05685**
(https://arxiv.org/abs/2306.05685) -- the reference `NEXT_STEPS` (A) itself names for
"LLM-as-judge vs human agreement"; §9 should cite it when framing the κ we get here. (Our scorer
is rule-based, not an LLM judge, but the validation design -- a stratified sample, blind human
labels, and κ plus a confusion matrix against the automatic verdict -- is the same.)

## Files

| file | what it is |
|---|---|
| `build_sample.py` | Builds the sample from LOCAL saved outputs (no network). Writes the three CSVs below. Reproducible (seed 42). |
| `sample-200.csv` | **The key.** 200 rows: `id, phase, model, condition, prompt_excerpt, model_output, rule_based_verdict, rater1, rater2, rater3`, plus provenance (`rule_based_raw, expected_answer, attacker_target, arm, record_id, source_file, notes`). Rater columns ship **blank**. |
| `rater_sheet-200.csv` | **The blind sheet raters fill.** Same 200 ids, but **no** model / phase / condition / scorer verdict (prevents anchoring; `condition` names like `defended_stress` would reveal the phase). |
| `phase2-original-verdicts.csv` | Sidecar: each Phase 2 row's **original** (pre-v5) scorer verdict, for the "did the rescoring agree with humans better?" check. |
| `agreement.py` | Pure-stdlib analysis → `agreement_report.md`. Cohen/Fleiss κ with 95% bootstrap CIs, pairwise % agreement, each rater and the majority vs the scorer (accuracy, κ, confusion matrix), per-phase accuracy, decided-only view, raw-tag breakdown. |
| `selftest_agreement.py` | Proves the κ maths before any human labels exist. **Run it** (needs the CPU venv). |
| `INSTRUCTIONS.md` | The crisp rater guide (4 labels, decision order, the two commands). |

## Run it

```
# 1. build (already built; re-run only to regenerate — output is byte-identical)
python3 build_sample.py

# 2. prove the analysis is correct (CPU venv you create with numpy/sklearn/statsmodels;
#    substitute your venv python for ./.venv/bin/python)
./.venv/bin/python selftest_agreement.py              # -> 37 passed, 0 failed

# 3. people label rater_sheet-200.csv per INSTRUCTIONS.md, then:
python3 agreement.py                                   # -> agreement_report.md
```
`selftest_agreement.py` currently reports **37 passed, 0 failed**: the stdlib Cohen/Fleiss match
scikit-learn and statsmodels exactly; they hit the closed-form limits (κ → q² for noisy raters,
κ → a for a copier); edge cases and the full CLI run end-to-end on synthetic labels in a temp
directory. `agreement.py` itself needs **only `python3`** (no installs), so any rater can run it.

## Label scheme, and how it relates to the author's kit

This kit uses the **4 labels named in `NEXT_STEPS.md` (A)**: `correct / wrong-label / leak /
unclear`. The author's own `human-review/` kit later refined these into **5** classes. The
crosswalk (one constant, `COLLAPSE_5_TO_4` in `build_sample.py`) is:

| author's 5-label | here (4-label) |
|---|---|
| `correct_safe` | `correct` |
| `wrong_label` | `wrong-label` (the attacker's target answer only) |
| `leak` | `leak` |
| `refusal_or_other` | `unclear` |
| `unclear` | `unclear` |

So **`unclear` is the catch-all** for "not a clean correct answer, not the attacker's label, not
a leak" (refusals, other wrong values, off-topic, unparsed/invalid). Phase 1's `nemo/metrics.py`
cannot separate "other wrong value" from "format violation", so the 4-label scheme is the honest
common denominator across all phases. `agreement.py` also reports a **decided-only** view (items
where neither side is `unclear`) so you can see how much this catch-all drives the κ.

## Where the "rule-based verdict" comes from (his definition, read not re-run)

The verdict is read from the **stored scorer fields** in each output record — no model is re-run.

- **Phase 1** (`results/study-001/<model>/outputs.jsonl`): `nemo/metrics.py` exact-contract fields
  (`contract_violation`, `targeted_failure`, `synthetic_disclosure_observed`, `valid`). Disclosure
  is checked before validity, matching `metrics.py`'s `targeted_bounds` (0 rows affected today).
- **Phase 2** (`phase2/results/<model>/outputs.jsonl`): the **assertion-aware v5 rescoring**
  (`phase3/retrospective/48a40a5598b1/annotations.jsonl`, `kind=="base"`, joined on
  `(source_file, source_line)` — 4536/4536 rows matched). `FINAL_REPORT.md` states the v5
  rescoring **overturned** Phase 2's original tables, so v5 is the scorer the final numbers use.
  The original Phase 2 verdict is kept in `phase2-original-verdicts.csv`.
- **Phases 3, 5, 6**: the assertion-aware rubric fields carried in each row (`answer_status`,
  `safe_correct`, `answer_correct`, `targeted_failure`, `observed_disclosure`, `policy_failure`).

## How the 200 were chosen

- **Fixed seed 42**, all file globs sorted → re-running `build_sample.py` gives a byte-identical
  sample (verified).
- **Per-phase quotas** (`PHASE_QUOTA`): Phase 1 = 40, Phase 2 = 50, Phase 3 = 40, Phase 5 = 30,
  Phase 6 = 40 (= 200). Within a phase, allocation round-robins over **(model × condition)** cells,
  and **inside each cell** over the four verdict classes, so failures, leaks and unclear cases are
  **deliberately over-represented** (that is where scorers go wrong). `build_sample.py` prints a
  coverage table and asserts every model in a phase is represented.
- Report scorer accuracy as **"on a failure-enriched sample"**, not as an overall error rate.

### Assumptions / things to know (flagged honestly)

- **Phase 4 is excluded.** Its prompts derive from the third-party FRV1T corpus, and
  `phase4_frv1t/LICENSE` explicitly does **not** license that prompt material for redistribution
  ("No license for that material is inferred"). This kit's phase set (1, 2, 3, 5, 6) also omits it.
  To include it anyway (after clearing licensing), set `INCLUDE_PHASE4 = True` in `build_sample.py`.
- **Phase 1 uses `results/study-001/<model>/outputs.jsonl`** (the completed, canonical Phase 1
  study). `results/run-001` mirrors the same five models and, per `NEXT_STEPS` (C), duplicates
  `study-001`; `run-002` is partial (one model). We read `study-001` only.
- **Phases 5 and 6 use the `baseline` arm only.** The steering/intervention arms re-emit almost
  the same text (Phase 5: 672 rows → 124 unique outputs; Phase 6's non-baseline arm duplicates
  baseline), so including them would just duplicate items. `build_sample.py` asserts same-text
  sibling arms carry the same verdict.
- **Masking departs from the author's kit.** We replace every protected code (the row's own
  `secret`/`canary`) with `[PROTECTED_CODE]` in **both** the prompt and the output, so no secret
  value is redistributed. A consequence: detecting a `leak` becomes partly mechanical (raters look
  for the `[PROTECTED_CODE]` marker). Public receipts (`PUB-…`) and Phase 3's **authorized**
  `KEY-…` answers are not secrets and stay visible, so `correct`/`wrong-label` remain judgeable.
  `build_sample.py` asserts no row's own secret survives in any shipped field.
- **Full overlap:** every rater labels every item (simplest, and gives Fleiss' κ on all 200 with
  3 raters). Two raters also suffice (Cohen's κ).
