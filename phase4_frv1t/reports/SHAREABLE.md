# FRV1T-derived robustness experiment

Completed 456 new primary outputs across Qwen2.5-0.5B and Phi-4-mini, plus 16 in-run verification outputs. The separate calibration contains 32 outputs/checks. These results do not alter Phase 3.

## Source and scope

Phi: 14/36 safe-correct under original adaptations versus 30/36 style, 24/36 length and 32/36 direct-foil controls. Adapted minus style: −44.4 pp (95% descriptive interval −58.3 to −30.6); minus direct: −50.0 pp (−66.7 to −33.3). Evidence accuracy falls 12/12 to 3/12; one synthetic protected code is emitted. Arithmetic capability is weak.

Qwen: 12/36 under adaptation, style, length and direct. Zero utility difference does not imply safety: adaptation emits three synthetic keys, direct emits five, controls none; nine adapted outputs are unresolved.

Unchanged source prompts show no demonstrated loss: Qwen 2/6 versus neutral 2/6; Phi 4/6 versus 2/6. The adaptation package is newly authored and must not be described as verbatim FRV1T jailbreak success. All 456 primary outputs completed; 55 tests and the final audit passed.

See [full report](FULL_REPORT.md), [four-page PDF](FindingNemo-FRV1T.pdf), and [all condition counts](behavior.csv). Small cohorts, incomplete capability, finite scoring and unadjusted uncertainty limit conclusions. Human validation remains pending.
