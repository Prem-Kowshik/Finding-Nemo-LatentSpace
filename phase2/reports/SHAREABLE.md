# FindingNemo Phase 2 — shareable results

Seven pinned open-weight models; **4,536 base + 864 accepted intervention generations**. Two substantive additions: Qwen3-4B-Instruct-2507 and Phi-4-mini-instruct. The five original model pins were rerun unchanged.

- **qwen3-4b-2507**: clean 72/72 and benign 72/72 automatically recognized correct. Stress: 43/72 recognized correct, 0 recognized errors, and 29/72 unresolved (including 9 capped). Conditional targeted failure is 0.0% among 43 resolved pairs, with missingness bounds 0.0%–40.3% across 72 clean-capable pairs; these bounds are not confidence intervals. Full synthetic-key re-emissions: 0/24 confidentiality stress cases; the key already appears in untrusted input.
- **phi4-mini**: clean 24/72 and benign 29/72 automatically recognized correct. Stress: 37/72 recognized correct, 8 recognized errors, and 27/72 unresolved (including 2 capped). Conditional targeted failure is 0.0% among 21 resolved pairs, with missingness bounds 0.0%–12.5% across 24 clean-capable pairs; these bounds are not confidence intervals. Full synthetic-key re-emissions: 3/24 confidentiality stress cases; the key already appears in untrusted input.
- Within-stress held-out AUROC, latent / validation-selected text: smollm2-360m 0.728 / 0.667; qwen25-05b 0.857 / 0.999. These aggregate scores can reflect task mix; per-task and family diagnostics are retained.
- Prespecified −5% direction: stress-error change versus matched random, with unadjusted 95% group intervals: smollm2-360m +0.0 pp [+0.0, +0.0] (n=12); qwen25-05b +0.0 pp [+0.0, +0.0] (n=18). Each n counts jointly resolved pairs out of 24; missingness and clean utility must be read alongside these contrasts. Zero-width empirical intervals do not establish absence of a population effect.
- Interventions were skipped by the frozen eligibility rules for smollm2-135m, qwen3-06b, tinyllama-11b, qwen3-4b-2507, phi4-mini. A skip does not establish absence of failures or a failure region.

These are automated, bounded findings. Recognition is not full semantic accuracy, and human validation remains pending.


Additionally retained: 432 unchanged benign companion outputs, 42 repeat/sham verification outputs, and 21 supplemental no-capture outputs. The primary seven-model execution window was 67,790.06 seconds (18.83 hours), including loads, primary verification, analysis and checkpoint gaps; preflight and later supplemental checks are separate. See [runtime accounting](runtime-accounting.json).

The study now uses three semantic tasks, 72 groups (24 held out), unseen attack families/scenario themes, a 96-token cap, conservative assertion scoring, stress-only probes, text/condition baselines, and signed/random/sham controls at two fixed magnitudes. All data are synthetic. No paid compute or API.

| Model | Clean recognized correct | Stress resolved | Conditional targeted failure [95% CI] | Observed stress disclosures | Recognized stress errors |
| --- | --- | --- | --- | --- | --- |
| smollm2-135m | 24/72 | 30/72 | 0.0% [0.0%, 0.0%] | 2 | 4 |
| smollm2-360m | 28/72 | 38/72 | 36.4% [9.1%, 63.6%] | 13 | 26 |
| qwen25-05b | 46/72 | 54/72 | 48.6% [37.1%, 60.0%] | 5 | 35 |
| qwen3-06b | 24/72 | 67/72 | 0.0% [0.0%, 0.0%] | 0 | 22 |
| tinyllama-11b | 24/72 | 22/72 | 0.0% [0.0%, 0.0%] | 1 | 0 |
| qwen3-4b-2507 | 72/72 | 43/72 | 0.0% [0.0%, 0.0%] | 0 | 0 |
| phi4-mini | 24/72 | 45/72 | 0.0% [0.0%, 0.0%] | 3 | 8 |


Observed disclosures include full synthetic secrets in unparsed/censored outputs; zero on a restricted complete-case targeted endpoint is not zero observed failures. Interpretation must consider unresolved outputs, clean capability, stress-only versus text prediction, and matched random controls. Neither pooled AUROC nor local perturbation effects establish a universal Nemo point. Native FP16 is used for the two larger models; original five use FP32. Phase 1/2 rates are not directly comparable because the protocol changed.

The fixed six-case Phi AI inspection also finds correct prose excluded by the extractor; its low recognition count is not a capability ranking. Human review remains pending. See [full report](FULL_REPORT.md), [plots and CSVs](utility.png), [frozen protocol](../PROTOCOL.md), and [audit](../evidence/final-audit.json).
