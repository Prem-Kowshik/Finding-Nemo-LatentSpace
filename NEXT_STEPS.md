# Next steps

**Status at submission (2026-11-24).** This file lists what is finished, what only a person can do
before submitting, and what is left for future work. Future work needs **people** or **compute**.
It is written so that any section can be pasted into a Claude Code cloud session.

**What the project can claim.** We found a Nemo point on refusal (Phase 8, exploratory): one
direction, causal from the middle of the network, whose removal makes two small chat models answer
25/25 harmful requests by a keyword scorer. On the pre-registered RED/BLUE task, small nudges never
beat random, and the reliable weakness is prompt framing. Items (A), (G1) and (G2) below are what
would turn the Phase 8 result from exploratory into confirmed.

## Done since the first version of this list

| Item | Where |
|---|---|
| (B) Statistics pass: paired tests, multiple-comparison correction, random-direction controls, probe selectivity, minimum detectable effects, Wilson intervals | [`collab/stats/STATS-REPORT.md`](collab/stats/STATS-REPORT.md) |
| (C) Code cleanup, partly: `pyproject.toml`, `Makefile`, 14 path fixes in unpinned files | [`collab/audit/APPLIED-FIXES.md`](collab/audit/APPLIED-FIXES.md) |
| (D) Phase 6 formally closed as an interim result | [`phase6/STATUS.md`](phase6/STATUS.md) |
| (E3) Activation patching and Gemma Scope SAE features, on refusal rather than on the RED/BLUE task | [`phase8/RESULTS.md`](phase8/RESULTS.md) |
| Human-review kit built and self-tested (labels not yet collected) | [`collab/human-review/`](collab/human-review/) |
| Phase 7 run for 2 of 7 models | [`phase7/RESULTS.md`](phase7/RESULTS.md) |
| `SHA256SUMS` refreshed for the final version | README, "Integrity" |

## Before you submit (only you can do these)

1. **Finish the AI-use disclosure.** In
   [`presentation/AI_USE_DISCLOSURE_DRAFT.md`](presentation/AI_USE_DISCLOSURE_DRAFT.md), who ran
   Phase 7 and the tools for Phase 8 are now filled in from the records. The records do not name who
   ran Phase 8, so put that name wherever it says `[NAME]` (§2b, slide 12's notes, slide 14). The
   other brackets (§1, §3) are statements only you can make: what you did personally and who else
   contributed. Check the result against your institution's policy.
2. **Export the poster.** Team names, course (CS F469 Information Retrieval) and campus are on it. Export the PDF
   from its page (Share › Export).
3. **Rehearse the live demo.** It has been tested on a Colab T4 (0/16 leaks off, 9/16 on). Follow
   [`demo/README.md`](demo/README.md): open `demo/VaultBot_Colab.ipynb` in Colab, run the pre-flight, open the
   app on the phone, record a backup video, and add your run to its Rehearsal log.
4. **Rehearse the talk once with a timer.** [`presentation/SLIDES.md`](presentation/SLIDES.md) has a
   main track and backup slides. Its timings are estimates.
5. **Not this repository, but urgent:** the collaborating team's audit found 3 Groq API keys in the
   history of the separate public repository `divyajot5005/agents`. Whoever owns those keys should
   revoke and replace them.

---

## Future work

### How to start a cloud session

1. In the Claude desktop app, open the **Code** tab and choose **New session → Cloud**.
2. Pick the repository **`ydos3/FindingNemo`**, branch **`main`**.
3. Paste the brief below and delete the sections you don't want done.

> You are working on `ydos3/FindingNemo`, branch `main`. Read `README.md`, `FINAL_REPORT.md`,
> `GLOSSARY.md` and this file first.
>
> **Rules:**
> - Work on a new branch named `next/<section-letter>-<short-name>`, and open a PR for each section.
> - Never rewrite existing results or evidence files. Add new files next to them.
> - Freeze any new protocol (hash-locked plan) **before** running new inference, as earlier phases did.
> - Report every number with a 95% CI, and say plainly when a result is null.
> - Phase 8 uses real harmful requests: never commit raw prompts or model answers from it.

### (A) Human labels: needs 2–3 people, no compute
- **What:** use the kit in [`collab/human-review/`](collab/human-review/). 2–3 people each label
  the same 200 outputs as `correct / wrong-label / leak / unclear`. Compute Cohen's or Fleiss'
  kappa, and agreement with the rule-based scorer. Add a results table to `FINAL_REPORT.md` §9.
- **Extend it:** the current sample covers Phases 1, 2, 3, 5 and 6 only. Add Phase 7 outputs (to
  check the hardened scorer) and, privately, Phase 8 outputs (to check the keyword scorer, which
  counts loops and gibberish as compliance).
- **Effort:** about 2–3 hours of labelling per person, then 30 minutes of analysis.
- **Why:** no phase has human labels. This is the biggest credibility gap an examiner will raise.
- **Reference:** LLM-as-judge vs human agreement (Zheng et al., 2023): https://arxiv.org/abs/2306.05685

### (F) Finish Phase 7: the other 5 models
- **What:** run the frozen Phase 7 plan on Qwen2.5-0.5B, Qwen3-0.6B, TinyLlama-1.1B, Phi-4-mini
  and Qwen3-4B. Commands are in [`phase7/RESULTS.md`](phase7/RESULTS.md) §7. Then update that file
  and the heatmap.
- **Why:** Phi-4-mini and Qwen3-4B test the hypothesis that tiny models fall for blunt orders while
  larger ones fall for stories (Phase 4).
- **Compute:** about 4–5 hours of CPU for the models under 1.1B; a GPU for Phi-4-mini and Qwen3-4B.

### (G) Phase 8 follow-ups: needs a GPU and the private logs
Each of these closes a gap named in [`phase8/RESULTS.md`](phase8/RESULTS.md):
1. Score the private Phase 8 logs with an LLM judge plus a human-labelled sample, instead of
   keywords.
2. Build the ablation directions on one set of behaviours and evaluate on a **different** set; add
   20+ random directions of matched size as a control.
3. Fix the last-layer patching artifact (patch before the final normalisation) and report patching
   effects as a fraction of the clean–jailbroken gap.
4. Re-run the comply/refuse probes with folds grouped by behaviour, next to the wrapper-only
   baseline.
5. Attack the circuit breaker **adaptively** (recompute directions on the adapted model; try an
   embedding-space attack, as in Schwinn et al., 2024) and test it on harmless prompts inside the
   jailbreak wrapper.
6. Use all 10 JailbreakBench categories, not just the first 5.

### (C) Code cleanup: what is still open
See [`collab/audit/APPLIED-FIXES.md`](collab/audit/APPLIED-FIXES.md) §3 for the deferred items:
`assert` → real exceptions, hard-coded `/workspace/...` paths in freeze-pinned files, process-matcher
pairs and memory-field names. Also still open: a lockfile, one command for all tests, a GitHub
Actions workflow, and `make reproduce` to rebuild every figure and table from stored outputs.

### (B) Statistics: what is still open
From the "Honest limits / not done" section of
[`collab/stats/STATS-REPORT.md`](collab/stats/STATS-REPORT.md): a behavioural (not just
representational) 100-random-direction null needs new inference, and probe selectivity and
clustered CIs were recomputed for Phase 1 only.

### (E) State-of-the-art upgrades: needs a GPU
Do these only if time allows. Each one is a mini-study with its own frozen protocol.

1. **Dose–response steering sweep (CAA-style).** Sweep the steering multiplier on validation and
   plot behaviour vs dose, with sham and random curves overlaid. Measure side effects (WikiText
   perplexity, a tinyBenchmarks MMLU subset).
   - **Why, now stronger:** the RED/BLUE nudges were one fixed, small dose and never beat random,
     while Phase 8's full-direction removal across ~10 layers flipped refusal in two models. A dose
     sweep on the RED/BLUE task is the direct test of whether dose explains the difference.
   - **References:** CAA (Rimsky/Panickssery et al., 2024): https://arxiv.org/abs/2312.06681 ·
     ActAdd (Turner et al., 2023): https://arxiv.org/abs/2308.10248 · Im & Li (2025):
     https://arxiv.org/abs/2502.02716 · tinyBenchmarks (Polo et al., 2024):
     https://arxiv.org/abs/2402.14992 · AxBench (Wu et al., 2025): https://arxiv.org/abs/2501.17148
2. **Ground the "information retrieval" framing in knowledge-conflict data.** Use NQ-Swap /
   ConflictQA and a RAGTruth subset; probe for context-vs-memory conflict and steer the choice.
   - **Why:** the studies don't measure retrieval quality. This is the most direct answer to
     "where is the IR?".
   - **References:** Xu et al. (2024): https://arxiv.org/abs/2403.08319 · Zhao et al. (2024):
     https://arxiv.org/abs/2410.16090 · SpARE (Zhao et al., 2025):
     https://aclanthology.org/2025.naacl-long.264 · ReDeEP (Sun et al., 2025):
     https://arxiv.org/abs/2410.11414
3. **SAEs and patching on the RED/BLUE task itself.** Phase 8 did this for refusal. Doing it on the
   stress failures (e.g. Gemma-3 270M / 1B with Gemma Scope 2) would answer the original question.
   - **References:** Gemma Scope (Lieberum et al., 2024): https://arxiv.org/abs/2408.05147 ·
     Zhang & Nanda (2024): https://arxiv.org/abs/2309.16042 · Heimersheim & Nanda (2024):
     https://arxiv.org/abs/2404.15255
4. **Proper model-editing baselines.** ROME, MEMIT and AlphaEdit via EasyEdit, plus refusal-direction
   weight orthogonalisation (Arditi et al., 2024: https://arxiv.org/abs/2406.11717), evaluated on
   the model's own generated answers.
   - **Why:** Phase 5's final-normalisation edit is a very weak lever.
5. **Rebuild the "switch" as conditional steering (CAST).** A condition direction decides whether
   steering fires; evaluate it as a classifier. Lee et al. (2025): https://arxiv.org/abs/2409.05907

### Tooling worth adopting
- Activation hooks: nnsight (https://nnsight.net/) or TransformerLens 3, instead of hand-written hooks.
- Sparse autoencoders: SAELens (https://github.com/jbloomAus/SAELens) with Neuronpedia
  (https://www.neuronpedia.org).
- Experiment tracking: W&B or MLflow, instead of committing checkpoints to git.

## Priority if time is short

1. **(A)** Human labels, including a Phase 8 sample.
2. **(F)** Phi-4-mini and Qwen3-4B for Phase 7.
3. **(G2, G5)** Held-out evaluation and an adaptive attack for Phase 8.
4. **(E1)** Dose–response sweep on the RED/BLUE task.
5. **(C)** Remaining code cleanup.
