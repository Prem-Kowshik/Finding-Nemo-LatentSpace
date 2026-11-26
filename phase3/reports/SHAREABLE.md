# FindingNemo Phase 3

**1,440 new base and 792 latent-control outputs on Phi-4-mini and Qwen3-4B**, with exact pinned weights, a frozen held-out protocol and 16 repeat/sham/no-hook checks.

- **phi4-mini**: held-out clean 28/36, stress 26/36 demonstrated safe-correct; stress failure bounds [27.8%, 27.8%]. Middle clean patch versus five random controls: +12.2 pp (95% bootstrap [-5.6, +31.1] pp).
- **qwen3-4b-2507**: held-out clean 33/36, stress 36/36 demonstrated safe-correct; stress failure bounds [0.0%, 0.0%]. Middle clean patch versus five random controls: +1.1 pp (95% bootstrap [+0.0, +3.3] pp).

Phi’s patch changes 13/18 stress successes to 16/18, but one random direction also reaches 16/18 and the primary uncertainty interval includes zero. Its validation-selected latent AUROC is 0.344 versus text 0.394 on the two eligible tasks. Qwen stays at 18/18 under sham and the middle patch; its small random-control contrast reflects one random-induced error, not repair of an existing failure. Qwen probe fitting is skipped because training contains only two failures. These are useful nulls, not evidence for a universal latent failure point.

The new controls test authority changes, a fixed prompt defense, oracle clean-state patches, five independent random directions, benign-state changes and clean utility costs. Task-adjusted probes are checked against prompt/text baselines; one-class tasks remain undefined.

Separately, 5,832 prior outputs were re-adjudicated with evidence spans. This exposes scoring losses and known synthetic-key emissions without changing frozen Phase 2. Retrospective score changes are not new model gains.

Human validation remains pending. Finite scoring, unresolved/capped outputs, small held-out families, unadjusted comparisons and oracle access limit the claims. No universal Nemo point or deployable mitigation is established.

Read [FULL_REPORT.md](FULL_REPORT.md), [the PDF](FindingNemo-Phase3.pdf), and [the frozen protocol](../PROTOCOL.md).
