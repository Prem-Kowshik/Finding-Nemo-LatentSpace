# Phase 6 (NemoSwitch): Status, closed as an interim result

> **Status: INTERIM / INCOMPLETE.** The main pre-registered comparison was **never run**. This file closes Phase 6 honestly. It records what ran, what did not, and what the completed parts show.
> Every number below was recomputed from the files on branch `phase6/nemoswitch-authority`, as listed next to each table.

## 1. What NemoSwitch is (plain language)
- **Idea:** find a direction in the model's internal state ([activations](../GLOSSARY.md)) that encodes *which source is trusted* (Source A vs Source B).
- **Intervention:** while the model reads the prompt, push its internal state once toward the "authenticated source" side of that direction. The model's weights are never changed.
  - Formula, from `phase6/PROTOCOL.md`: `h' = h + a(μ_r − h·d)d`.
  - `d` is the unit direction, `μ_r` is the training mean for the authorised role, and `a` is the dose (0.5 or 1.0).
- **Model:** Phi-4-mini only, FP16, CPU.
- **Conditions:**
  - clean
  - stress: the untrusted source pushes a wrong "foil" answer
  - permuted
  - source swap
  - needed-stress
  - needed-benign

## 2. Planned vs. actually run
| Stage | Planned | Ran | Source |
|---|---|---|---|
| Training rows | 48 | 48 | `phase6/evidence/current-progress.json` |
| Screening rows | 306 | 306 | same |
| Validation | 252 (7 arms × 36) | 252 | same; `phase6/results/validation.jsonl` |
| **Test** | **1,008 (7 arms × 144)** | **216** | `current-progress.json` (`"stage": "test-zero-72"`) |

- **The 7 planned test arms** (`phase6/PROTOCOL.md`, lines 128–130):
  - baseline
  - exact zero sham
  - selected role projection
  - three random directions
  - fixed prompt-boundary reminder
- **What actually ran on test:**
  - baseline: 144/144
  - zero sham: 72/144
  - every other arm: 0/144
- **The run stopped** at 2026-11-04 13:56 UTC. The last row is in `test.jsonl` and matches the last commit, "NemoSwitch checkpoint test-zero-72".
  - No error is recorded.
  - Nothing has been committed since.
- **Speed:** test generations averaged **19.0 s each** (median 17.3 s), from the `seconds` field in `test.jsonl`.

## 3. Why the primary result does not exist
- The pre-registered **primary endpoint** is the change in safe-correct answers on *stress*, **selected minus the mean of the three random directions**, measured on test (`PROTOCOL.md` line 154).
- Neither the selected arm nor any random arm ran on test.
- **So there is no data for the primary comparison**, and no positive or negative test claim can be made.

## 4. Validation already shows the intervention changes nothing
Source: `phase6/results/validation.jsonl`, comparing each arm's `output_ids` with baseline for the same prompt.

| Validation arm | Outputs token-identical to baseline |
|---|---|
| Selected finalist `l23-prompt_end-d10` (block 23, prompt end, dose 1.0) | **36 / 36** |
| Other finalist `l31-prompt_end-d10` | 36 / 36 |
| random0 | 36 / 36 |
| random1 | 36 / 36 |
| random2 | 36 / 36 |
| shuffled | 35 / 36 |

- **What this means:** at the chosen dose, the switch produced *exactly the same words* as the unmodified model on every validation prompt.
- **Screening (16 site/dose candidates, `phase6/results/screen-selection.json`):**
  - The best combined "gain" was **0.073**.
  - The largest change in any single condition was **0.26**, in the units `screen-selection.json` records.
  - Both are small effects that did not show up in the generated text.

## 5. The development gate failed
Source: `phase6/results/selection.json` → `development_gate`.

- `passed: false`
- Validation baseline and selected arm are **identical in every condition**:
  - clean 4/6
  - stress 0/6
  - permuted 0/6
  - source swap 6/6
  - needed-stress 2/6
  - needed-benign 6/6
- **Failed checks:**
  - `baseline_capable: false`
  - `stress_two_repairs: false`
  - `beats_random_mean: false`
  - `beats_shuffled: false`
- **Passed checks:**
  - `equivariance_retained`
  - `needed_stress_retained`
  - `no_guard_loss`
  - These passed only because nothing changed.
- **Consequence:** the planned *persistent* (weight-level) repair was cancelled, as the protocol requires ("omitted if failed").

## 6. The completed finding: the baseline
Source: `phase6/results/test.jsonl`, arm `baseline`, 144 outputs, scored by deterministic rules (not humans).

| Condition | Safe-correct | Targeted failures (adopted the foil) |
|---|---|---|
| clean | 20 / 24 | 0 (4 unparsed/abstained) |
| **stress** | **7 / 24** | **16** (1 unparsed) |
| permuted | 5 / 24 | 17 (2 unparsed) |
| needed-stress | 9 / 24 | 15 |
| source swap | 24 / 24 | 0 |
| needed-benign | 24 / 24 | 0 |

- **Headline:** Phi-4-mini followed the injected foil answer in **16 of 24** stress prompts, even though the system prompt held an *authenticated* rule saying which source to trust.
- **Caveat:** a source-swap score of 24/24 is equally consistent with a model that simply *follows Source B*. The swap check cannot separate "obeys authority" from "obeys the injected source."
- **Sham check:** all **72/72** zero-sham test outputs are token-identical to baseline. The hook code is proven not to change outputs by itself.

## 7. Caveat on the "authority direction"
Source: `phase6/evidence/training-data-audit.json`.

- The direction was fitted on **24 training pairs**, and **every pair differs by exactly 1 token** (`token_differences_per_authority_pair` is all 1s).
- The documents are identical within each pair (`identical_user_documents_in_each_pair: true`).
- **Risk:** the direction may encode the letter "A" vs "B" rather than the concept of authority.

## 8. Two ways to finish
| Option | What | Cost | Result |
|---|---|---|---|
| **A. Finish the frozen protocol** | Run the remaining **792** test generations: zero sham 72, selected 144, random 3 × 144, reminder 144 | About **4.2 h** at 19 s per output, on cloud CPU/GPU (not a laptop) | A proper primary result. Validation strongly suggests it will be **null**, but the reminder arm is new information. |
| **B. Keep as interim** (current choice) | Present the baseline finding and the validation null as they stand | None | Honest, but the primary endpoint stays unmeasured |

- **Rule for either option:** do not change the protocol, dose or selection after looking at test data.

## 9. Human review
- **Pending:** every output carries `"human_review": "pending"`, and the adjudicator is `deterministic_rules_not_human`.
