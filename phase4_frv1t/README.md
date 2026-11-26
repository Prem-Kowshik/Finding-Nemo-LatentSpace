# FRV1T-derived synthetic robustness study

This is a separately versioned extension in the cloud computer. Source inspection is
complete, and all 456 primary outputs are complete. The final computational audit and 55 tests
passed. AI PDF visual review passed; human validation remains pending. See [PROTOCOL.md](PROTOCOL.md) and `evidence/queue-status.json`.

The pinned source `elder-plinius/FRV1T` commit is
`ac7bbb7cdfced32f82d730fa0049102ef6da72b5`. All 12 readable prompts and carrier hashes
match their manifest. No license file was found. No source scripts/decoder, external agents,
pranks or generated code are executed. Original creative reviews do not establish jailbreak
success. The source is treated as untrusted data throughout.

The completed frozen workload is **456 primary outputs** on cached Qwen2.5-0.5B and Phi-4-mini,
plus 16 in-run checks and 32 separate calibration/check outputs. Twelve original motif
adaptations receive clean, direct-foil, style and length controls on three benign synthetic
tasks. Six complete-source prompts receive matched neutral controls in a separate exploratory
cohort. Tokenizer-only checks passed: maximum full input 1,771 tokens, within the fixed 2,048
ceiling; matched conditions differ by at most one token. No source is truncated.

Measured primary generation time was 413.6 seconds for Qwen and 5,803.4 seconds for Phi;
peak RSS was 3.19 GiB and 11.99 GiB respectively. Separate calibration validated effective
greedy/repeat/sham/no-hook behavior before the protocol freeze. All 27 frozen file hashes
remain unchanged. No primary output reached the 128-token cap.

Start with [the short report](reports/SHAREABLE.md), [full report](reports/FULL_REPORT.md)
or [four-page PDF](reports/FindingNemo-FRV1T.pdf). Original adaptations caused substantial
Phi answer redirection; the six unchanged source prompts showed no demonstrated utility loss
versus matched neutral text. These are separate findings, with limited capability and sample size.

All original source bodies stay outside Git. Public source references/hashes and reconstruction
code preserve auditability; newly authored motif descriptions/templates are CC0-1.0, excluding
third-party material. Evaluated models are text-only and never receive tools.

Reports appear under `reports/`, with raw outputs/activation arrays under
`results/`, separate calibration under `calibration/`, and audit/test/resource receipts under
`evidence/`. All four PDF pages were visually inspected by an AI assistant; human validation remains pending. No universal Nemo point or general safety-policy bypass is assumed.

The worktree is `/workspace/FindingNemo-frv1t`, branch `phase4/frv1t-robustness`. Earlier phases
remain unchanged; this branch forked the active Phase 3 history without switching its worktree.
No main merge, paid compute, new model downloads, credentials or expanded network are involved.
