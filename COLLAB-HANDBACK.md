# FindingNemo — improved & extended (START HERE)

Your FindingNemo study, with contributions from Sahid's team (AI-assisted, under human
direction). **Everything is additive to your science:** your results, evidence, and every
file pinned by your 7 `freeze.json` manifests + `SHA256SUMS` are **byte-for-byte unchanged**.
Verify any time: `git diff ed897dc` (`ed897dc` = your original, committed untouched).

## What we changed in YOUR code (small, safe)
- **14 unpinned files:** each hardcoded `/workspace/...` path → `os.environ.get("VAR","<same default>")`,
  and the venv python → `sys.executable`. With the env vars unset, behaviour is **identical**.
  Exact before/after: `collab/audit/APPLIED-FIXES.md` + `collab/audit/HIS-FILE-CHANGES.patch`.
- **2 new root files:** `pyproject.toml` + `Makefile` (install & test in one command).

## What we ADDED (all under `collab/`)
- `taxonomy/`   — one unified prompt-injection technique taxonomy → OWASP LLM 2025 / MITRE
  ATLAS v5.6.0 / NIST AI 100-2e2025, + validity issues + coverage gaps.
- `techniques/` — a plain-English explainer per technique family + `references.bib`.
- `experiments/`— the **technique × model sweep** (`phase7`): deployable, pre-registered
  (hash-frozen), hardened scoring (deterministic detector + verbatim-quote + different-model
  judge + Wilson CIs). Validated offline; one GPU produces the real numbers.
- `stats/`      — the full statistics pass on YOUR existing data (permutation tests, Holm/BH,
  20–100 random-direction controls, probe selectivity, MDE, Wilson CIs). Reproducible.
- `figures/`    — 5 honest stat-figures + the **technique×model heatmap generator** (MOCK until
  the GPU run; one flag switches it to real results).
- `human-review/`— a turnkey 200-item blind labelling kit + Cohen/Fleiss κ scorer (your
  "biggest credibility gap"). Self-tested 37/37.
- `writeup/`    — merge-ready sections for your FINAL_REPORT / SLIDES / poster, each with
  `INSERT INTO …` markers.
- `audit/`      — security + hygiene audit and the deferred-fix plan.

## How to use it
    make install      # editable install (analysis; no torch)
    make test-light   # our self-tests, no GPU: 37/37 + phase7 smoke
    make install-exp  # add torch/transformers for model runs
    make test-full    # full suite (needs install-exp)
Stats: `bash collab/stats/run_all.sh`.  Figures: `collab/figures/make_*.py`.
Read first: `collab/taxonomy/unified-taxonomy.md`, `collab/techniques/INDEX.md`.

## The one honest science note
Our stricter stats **confirm and sharpen your mostly-null headline** (attacks strengthened,
survive Holm+BH; latent interventions null but **power-limited**, not proven-zero). **One
casualty:** the Phase-5 *replication* of the framing effect weakens to non-significant under
correction — state it plainly rather than claiming it replicated. Numbers + CIs:
`collab/stats/STATS-REPORT.md`, `collab/writeup/03-results-statistics.md`.

## What YOU still need to do (pending — none of it done for you)
1. **GPU run** of phase7 → real heatmap (see `collab/experiments/README-phase7.md`), then
   `python collab/figures/make_heatmap.py --run-dir phase7/results/<run>`.  *(Sahid has an A100 lined up.)*
2. **Human labels:** 2–3 people fill `collab/human-review/rater_sheet-200.csv`, then
   `python collab/human-review/agreement.py` → κ for FINAL_REPORT §9.
3. **Finish/close Phase 6** (216/1008), then apply the deferred 🔴 fixes
   (`collab/audit/APPLIED-FIXES.md`) as one batch and regenerate all `freeze.json` + `SHA256SUMS`.
4. **Regenerate `SHA256SUMS`** — 6 entries were already stale in your zip (`.gitignore`,
   `README.md`, `nemo/intervention.py`, `nemo/runtime.py`, `reports/2026-10-31.md`,
   `results/availability.json`); `sha256sum -c` will flag them.
5. **Rotate 3 Groq API keys** exposed in the PUBLIC `divyajot5005/agents` git history
   (a *separate* repo; nothing here contains them). See `collab/audit/SECURITY-AUDIT.md`.
6. **Merge** `collab/writeup/` into your report/deck/poster + the disclosure addendum into
   `presentation/AI_USE_DISCLOSURE_DRAFT.md`.

Changelog: `collab/CHANGES.md`. Full history: `git log`.
