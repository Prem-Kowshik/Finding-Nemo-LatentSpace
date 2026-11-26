# AI-use disclosure — addendum (collaborating team contribution)

> To be merged into `presentation/AI_USE_DISCLOSURE_DRAFT.md` before submission.

A collaborating team (the "Third Umpire" / Agentathon red-team project) contributed
the material under `collab/` to strengthen this study. That work was produced with
AI assistance (Anthropic Claude, Opus) under human direction, following the same
additive, honest, pre-registered discipline as the original phases:

- A unified prompt-injection technique taxonomy, per-family explainers, and
  framework mappings (every external claim cited; some citation fields marked
  UNVERIFIED pending a final check).
- A security + hygiene audit and reproducibility / packaging scaffolding.
- **Delivered:** a hardened verification method (deterministic detector + fail-closed
  cross-model judge), the statistics-strengthening pass (STATS-REPORT + CSVs), the five
  real stats figures, the merge-ready write-up sections, the human-review κ kit
  (self-test 37/37), and the pre-registered technique×model "phase7" harness (code +
  frozen protocol, validated offline by `smoke_phase7.py`).
- **Partly delivered (2026-11-23):** a laptop CPU run of phase7 for 2 of the 7 frozen
  models (`phase7/RESULTS.md`; real heatmaps `collab/figures/heatmap-phase7-laptop.svg`
  and `heatmap-phase7-split.svg`; the MOCK heatmap is superseded). SmolLM2-360M gives
  a real result; SmolLM2-135M is excluded by the exact-format gate.
- **Pending:** the other 5 phase7 models (including Phi-4-mini and Qwen3-4B), the human κ
  labels, Phase 6 completion, the SHA256SUMS / freeze regeneration that follows Phase 6,
  and the Groq API-key rotation (upstream lineage repo).

The original FindingNemo study — its results and evidence — is unchanged; every
freeze-pinned file is untouched, and the only edits outside `collab/` are 14
behaviour-neutral path fixes to unpinned source files plus 2 new root packaging files
(`pyproject.toml`, `Makefile`) — see `collab/audit/APPLIED-FIXES.md` / `git diff ed897dc`.
