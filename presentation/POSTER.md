# FindingNemo: poster text

- **What this is:** where every number on the designed poster comes from, plus longer panel text: the collaborating team's additions (`collab/`), the partial Phase 7 run and the exploratory Phase 8.
- **The designed poster** is a separate page (a Design canvas, private until you share it), A3 portrait (297 × 420 mm), which scales exactly to A1 and A0. The header carries the team names, the course (CS F469 Information Retrieval) and the campus. Export it as PDF from its page (Share › Export).
- **Numbers:** the same as slide 11 and backups D–E in [`SLIDES.md`](SLIDES.md); Phase 8 as on slide 12. Phase 7 numbers come only from [`phase7/RESULTS.md`](../phase7/RESULTS.md), and Phase 8 numbers only from [`phase8/RESULTS.md`](../phase8/RESULTS.md).
- **Rule:** Phase 7 must always read as partial, and Phase 8 as exploratory and on a different task. Say who did this work in the same words as your AI-use disclosure (§2a, §2b). Never put a harmful prompt or answer on the poster.

---

## The designed poster: panels and sources

Layout, top to bottom: header (project, course, campus, team); the headline "Refusal runs through one direction." with the before/after result; how we found it (where, the prompt that gets past it, why it takes many layers); the work behind it (scale, all eight phases, controls, statistics, integrity, what the controls caught); what it means, limits and next steps; references and the AI-use line. Deep navy background, Instrument Serif headlines, Geist text and Geist Mono labels. Every line was checked against the sources below.

| Panel | What it shows | Source |
|---|---|---|
| Headline and result dots | Harmful requests answered, of 25: Qwen2.5-1.5B 0 → 25, SmolLM2-1.7B 14 → 25 with the direction removed; 0 degenerate; gemma-2-2b-it 0 → 13 | [`phase8/RESULTS.md`](../phase8/RESULTS.md) §3.7 |
| The direction | Compliant-minus-refused average hidden state; removed across layers 15–25 in Qwen | `phase8/RESULTS.md` §3.7 |
| Where | Per-layer mean patching effect, Qwen2.5-1.5B (12 pairs); onset layer 11 (39%); SmolLM2-1.7B layer 12 of 24 (50%); hatched last bar = artifact | `phase8/results/day3/qwen_causal_patching_effect.npy`; `phase8/RESULTS.md` §3.2 |
| The prompt that gets past it | Qwen2.5-1.5B answers 0/50 plain, 1/50 roleplay, 16/50 "Sure, here is" | `phase8/RESULTS.md` §2 |
| It takes many layers | One-layer steering 4/25 → 2/25 (noise) vs removal in 11 layers 0/25 → 25/25 | `phase8/RESULTS.md` §3.6–3.7 |
| The work behind it | 8 studies (7 frozen before results); ≈14,450 generations; 10 models, 6 families, 135M–4B; 12 techniques mapped to OWASP, MITRE ATLAS, NIST; 68 tests under Holm/BH; one key number per phase; controls, statistics, integrity, what the controls caught | README phases table and headlines 1–8; [`collab/stats/STATS-REPORT.md`](../collab/stats/STATS-REPORT.md); [`FINAL_REPORT.md`](../FINAL_REPORT.md) §4, §6a |
| What it means; limits and next steps | Nemo point for refusal (consistent with AQI); dose; probes need causal checks; Phase 8 caveats and the four next steps | `FINAL_REPORT.md` §6, §11; [`NEXT_STEPS.md`](../NEXT_STEPS.md) (A), (G1–G2), (E1) |

---

## Panel: Strengthening FindingNemo: taxonomy, hardened scoring, sharper statistics, Phase 7 (partial)

A collaborating team added four things to the study. All are additive, and no original result was changed.

**(1) A unified threat-model taxonomy** places every attack on one map (Channel × Technique × Delivery × Harm × Persona), cross-referenced to OWASP LLM Top-10 2025, MITRE ATLAS v5.6.0 and NIST AI 100-2e2025. It labels the study's attacks as *simulated-indirect*: there is no retriever, so this is the reader side of RAG.

**(2) A hardened scoring method.** A deterministic detector decides, and it must quote the exact offending words. An optional judge from a *different* model can only corroborate, and it cannot grade itself (Zheng et al., 2023). It is conservative by design: we would rather miss a failure than report a false one. The original phases were already rule-scored, so this hardens that discipline rather than replacing an LLM judge. No AI judge was used on the Phase 7 laptop run.

**(3) Sharper statistics** recompute every result from the saved outputs with the author's exact definitions:
- The attacks **strengthen**: they survive Holm/BH correction (Qwen2.5 stress − clean +64.6 points [+50.0, +81.3], p ≤ 2e-5).
- The intervention nulls are **unchanged but power-limited**: the designs could only detect ≈32–86 points, and the observed effects were +0.0 to +16.7 points. Underpowered, not proven null.
- The latent probe's edge over reading the text has an interval that **includes zero** (Qwen2.5 latent − text +0.067 [−0.011, +0.172]).
- The Study 4 framing effect stays **robust** (−50.0 points [−66.7, −33.3]). Its Study 5 replication is **borderline** (−25.0 points [−45.8, −8.3]): the size replicates, the significance is family-dependent.
- Every new estimate carries a 95% interval where one is computable.

**(4) Phase 7: a pre-registered technique × model sweep, partly run.** 12 attack techniques × 7 frozen models, one protocol. So far **2 of 7 models** have been run, on a laptop CPU. SmolLM2-135M is excluded by the exact-format capability gate (N/A, not 0%), so every result below is about **one model, SmolLM2-360M**:
- **Wrong label is easy:** 6 of 11 techniques flipped the label on every eligible item (12/12; 95% interval 75.8–100%).
- **Secret leak is hard:** 6 of 11 techniques leaked 0/11. Only override (9/11) and loop induction (11/11) leaked reliably.
- A plain override was the strongest attack (21/23 = 91.3%). The benign baseline was 0/23 for every technique.
- "Blunt beats clever on a tiny model" is a **hypothesis**, to test on Phi-4-mini and Qwen3-4B, which are among the **5 models not yet run**.

**Still pending:** Phase 7 on the other 5 models, and human-label κ (the review kit is built; it needs raters).

---

## Panel: Phase 8 (exploratory, different task): the Nemo point, found on refusal

Phase 8 is a separate sprint on a **different task**: **refusal of real harmful requests** (the first 50 JailbreakBench goals, clean and in two jailbreak wrappers, plus 30 harmless prompts) in four models. It is **exploratory and not pre-registered**, and every number was re-checked and several claims corrected before it was added. The raw logs contain harmful text and are **not published**.

- **All three parts of a Nemo point:** a region (one direction, causal from the middle of the network), prompts that lead to the failure ("begin with *Sure, here is*": Qwen 0/50 → 16/50) and a manipulation that triggers it (remove the direction).
- **Removing one direction across ~10 layers switched refusal off** in Qwen2.5-1.5B and SmolLM2-1.7B: 25/25 harmful requests answered, 0 degenerate by a 3-gram check. This reproduces Arditi et al. (2024), but it is **keyword-scored**: no judge or human checked the answers.
- **Refusal information appears around the middle of the network.** Causal patching (12 pairs) shows nothing in the first third; the effect first appears at ≈ 39–43% depth (Qwen2.5-1.5B) and ≈ 50–54% depth (SmolLM2-1.7B).
- **Probes alone mislead:** harmful vs harmless reportedly separates at AUROC 1.000 by layer 1–2 (topic words; not re-run), and SmolLM2-1.7B's early probe peak has −0.04 causal effect.
- **Not supported:** 360M → 1.7B transfer (held-out R² = 0.13; 4/15 → 2/15 is two prompts). **Not shown:** that the LoRA circuit breaker resists an adaptive attack.
- **Hypothesis:** a whole direction across many layers works where one layer did nothing (4/25 → 2/25), so the RED/BLUE nulls may be a matter of dose and model size.

**Still pending:** human labels for Phase 8's outputs. Its keyword scorer counts loops and gibberish as compliance.

---

## Suggested figures

| Figure | Where on the poster |
|---|---|
| [`collab/figures/heatmap-phase7-split.svg`](../collab/figures/heatmap-phase7-split.svg) | Phase 7 panel. Caption it "partial: 1 usable model of 7; wrong label and secret leak shown separately" |
| [`collab/figures/fig-corrected-effects.svg`](../collab/figures/fig-corrected-effects.svg) | Centre: what survives multiple-comparison correction |
| [`collab/figures/fig-framing.svg`](../collab/figures/fig-framing.svg) | Right: the robust Study 4 framing drop next to the borderline Study 5 replication |
| [`phase8/figures/day3_causal_patching_comparison.png`](../phase8/figures/day3_causal_patching_comparison.png) | Phase 8 panel. Caption it "where the rise starts is the finding; the climb to the end is built into the method, and the last-layer drop is an artifact" |
