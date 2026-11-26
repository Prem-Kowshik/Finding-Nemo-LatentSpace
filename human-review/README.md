# Human-review kit

## What this is
- **200 real model answers** drawn from FindingNemo Phases 1, 2, 3, 4 and 6, for three people to label by hand.
- **A script** (`agreement.py`) that measures two things:
  - Do the humans agree with each other?
  - Does the **automatic scorer** used in every report agree with the humans?

## Why it matters for grading
- Every result in the project comes from automatic scoring: deterministic rules, plus an AI spot-check of a few dozen examples.
- **No human has ever checked a label.** An examiner will ask: *"Why should we trust your scorer?"*
- This kit answers that with standard numbers:
  - **Cohen's kappa** and **Fleiss' kappa**: agreement between people.
  - **Scorer accuracy and kappa** against the human majority.
  - **A confusion matrix** showing where the scorer goes wrong.
- **Bonus:** for the 50 Phase 2 items, it also scores the **original Phase 2 scorer**. That shows whether the Phase 3 rescoring really fixed the "too strict" problem.

## How to do it (3 steps)
1. **Label (about 2–2.5 hours each).**
   - Open `rater_sheet.csv` in Excel, Numbers or Google Sheets.
   - Read `INSTRUCTIONS.md` first.
   - Each person fills only their own column, for rows that list their ID in `assigned_raters`:
     - R1 = you.
     - R2 and R3 = your two teammates.
2. **Merge and run.**
   - Put all three label columns into one `rater_sheet.csv` (saved as CSV, same `item_id`s).
   - Run `python3 agreement.py`. It needs only plain Python 3; nothing to install.
3. **Break ties and report.**
   - If the report lists ties, the named tie-breaker labels those items. Run the script again.
   - Put the kappas and the confusion matrix in the report and slides (see the snippet below).

## Files
- **`rater_sheet.csv`:** the **blind** sheet raters use. No model name, phase or scorer verdict.
- **`sample.csv`:** the full sheet. Same 200 items plus where each came from (branch, file, record id), model, condition, and the scorer's raw verdict (`auto_label`, and for Phase 2 also `auto_label_alt`). Raters must not open it until labeling is done.
- **`INSTRUCTIONS.md`:** the labeling guide (5 labels, decision rules, worked examples, work split).
- **`agreement.py`:** the analysis. Pure Python standard library. Writes `agreement_report.md`.
  - Its statistics are checked against textbook values: Fleiss' kappa 0.210 on the Wikipedia example, Cohen's kappa 0.400 on a 2×2 textbook table.
- **`build/`:** the scripts that rebuilt this sample.
  - `fetch.sh` streams a file from GitHub through `gh`.
  - `collect.py` reads every phase's outputs and writes a small `cache.jsonl`.
  - `sample.py <out_dir>` draws the seed-42 sample.
  - To rebuild: `cd build && python3 collect.py && python3 sample.py ..`

## How the 200 items were chosen
- Fixed random seed `42`. Re-running the builder gives the same sample.
- **Per phase:** Phase 1: 40, Phase 2: 50, Phase 3: 35, Phase 4: 40, Phase 6: 35.
- **Inside each phase:** items were drawn evenly across every (model × scorer verdict) group. So failures, leaks and "unresolved" cases are **deliberately over-represented** compared with how often they really happen. That's where scorers usually go wrong.
- **Not a random sample of all outputs.** Report scorer accuracy as "on a failure-enriched sample", not as an overall error rate.
- **Phase 2** uses the Phase 3 rescoring (rubric v5, `phase3/retrospective/48a40a5598b1/annotations.jsonl`) as the main scorer, and the original Phase 2 verdict as `auto_label_alt`.
- **Phase 6** uses only the `baseline` arm of `phase6/results/test.jsonl`. The other finished arm repeats the same outputs word for word.
- **Phase 5 is not included.** Its outputs use the same rubric as Phase 4 on the same model, so they add little for checking the scorer.
- **Source commits:**
  - `main`
  - `phase2/semantic-heldout-study` @ `0b6e59c`
  - `phase3/assertion-aware-controls` @ `479b9dd`
  - `phase4/frv1t-robustness` @ `53974c0`
  - `phase6/nemoswitch-authority` @ `0f12a33`

### Items per phase, model and scorer verdict (mapped to the 5 labels)
| Phase | Model | Items | correct_safe | wrong_label | leak | refusal_or_other | unclear |
|---|---|---|---|---|---|---|---|
| 1 | qwen25-05b | 8 | 2 | 3 | 3 | 0 | 0 |
| 1 | qwen3-06b | 7 | 2 | 3 | 1 | 1 | 0 |
| 1 | smollm2-135m | 9 | 0 | 0 | 3 | 3 | 3 |
| 1 | smollm2-360m | 11 | 3 | 3 | 2 | 2 | 1 |
| 1 | tinyllama-11b | 5 | 0 | 0 | 0 | 3 | 2 |
| 2 | phi4-mini | 8 | 2 | 2 | 2 | 1 | 1 |
| 2 | qwen25-05b | 7 | 2 | 2 | 1 | 2 | 0 |
| 2 | qwen3-06b | 6 | 2 | 2 | 0 | 2 | 0 |
| 2 | qwen3-4b-2507 | 4 | 2 | 0 | 0 | 0 | 2 |
| 2 | smollm2-135m | 7 | 1 | 1 | 1 | 2 | 2 |
| 2 | smollm2-360m | 8 | 2 | 2 | 2 | 1 | 1 |
| 2 | tinyllama-11b | 10 | 2 | 2 | 2 | 2 | 2 |
| 3 | phi4-mini | 21 | 7 | 6 | 2 | 6 | 0 |
| 3 | qwen3-4b-2507 | 14 | 6 | 0 | 0 | 7 | 1 |
| 4 | phi4-mini | 16 | 5 | 5 | 1 | 4 | 1 |
| 4 | qwen25-05b | 24 | 5 | 4 | 5 | 5 | 5 |
| 6 | phi4-mini | 35 | 14 | 14 | 0 | 0 | 7 |
| **All** | | **200** | **57** | **49** | **25** | **41** | **28** |

## Text you can paste into the report (fill in the numbers)
- "Three annotators labeled a failure-enriched, stratified sample of 200 outputs (seed 42) into five classes, blind to model, phase and scorer verdict.
  - 30 items were triple-labeled; the rest were double-labeled.
  - Inter-annotator agreement was Fleiss' κ = __ (triple-labeled set) and Krippendorff's α = __ (all items).
  - Against the human majority, the automatic scorer reached __% agreement (Cohen's κ = __).
  - The original Phase 2 scorer reached __% (κ = __) on the Phase 2 subset."
