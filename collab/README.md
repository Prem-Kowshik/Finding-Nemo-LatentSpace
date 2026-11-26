# `collab/` — contributions from the Third Umpire / Agentathon team

This folder is an **additive** contribution to FindingNemo by a collaborating team
(red-team / AI-security work from the "Third Umpire" project), prepared with AI
assistance (Claude). **His RESULTS and EVIDENCE are unchanged, and every file pinned
by `SHA256SUMS` and the per-phase `freeze.json` manifests (phase2/3/4_frv1t/5/6) is
untouched.** 14 UNPINNED source files received behaviour-neutral path edits
(`os.environ.get("VAR", "<original literal>")`, so with the variable unset the default
behaviour is byte-identical) — see [`audit/APPLIED-FIXES.md`](audit/APPLIED-FIXES.md) —
and 2 new root files (`pyproject.toml`, `Makefile`) were added. Verify with
`git diff ed897dc`.

## "His" vs "ours"
- Everything OUTSIDE `collab/` is the original FindingNemo study. His results/evidence
  and every freeze-pinned file are unchanged; 14 unpinned source files got
  behaviour-neutral `os.environ.get(...)` path edits, and 2 new root packaging files
  (`pyproject.toml`, `Makefile`) were added (`git diff ed897dc`; details in
  [`audit/APPLIED-FIXES.md`](audit/APPLIED-FIXES.md)).
- Everything INSIDE `collab/` is our addition, kept separate so an examiner can tell
  exactly what was originally authored vs. what we contributed.

## Guardrails we worked under
- Additive only; original results/evidence never overwritten; nulls stay null.
- Every new number reports a 95% CI; any new experiment is pre-registered (frozen).
- Our contribution is disclosed in `AI-USE-DISCLOSURE-ADDENDUM.md`.

## Map
- `taxonomy/`   unified prompt-injection technique taxonomy (channel / technique /
  delivery / harm / persona-grid facets) mapped to OWASP LLM 2025, MITRE ATLAS
  v5.6.0, NIST AI 100-2e2025; plus validity issues and coverage gaps.
- `techniques/` plain-English explainer per technique family + `references.bib`.
- `audit/`      security + hygiene audit and a safety-tiered fix plan.
- `foundation/` packaging (`pyproject.toml`), analysis deps, unified test runner,
  reproducibility plan (file:line).
- `experiments/`, `stats/`, `figures/`, `writeup/` — added in later waves.

## Phase 7 results
- The Phase 7 laptop run (**partial**: 2 of 7 models, one usable) is written up in
  [`../phase7/RESULTS.md`](../phase7/RESULTS.md), the single source of truth for Phase 7
  numbers.
- Those results are merged into the report (`FINAL_REPORT.md`), the top-level `README.md`
  and the slides.

See `CHANGES.md` for the running PR-style log.
