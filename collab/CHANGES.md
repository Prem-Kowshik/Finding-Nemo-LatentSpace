# CHANGES — Third Umpire team contributions to FindingNemo (PR-style log)

Each entry is one reviewed branch. His RESULTS and EVIDENCE are never modified, and
every freeze-pinned file (`SHA256SUMS` + the per-phase `freeze.json` manifests) stays
untouched. From Wave-2 onward (see `collab/03`), 14 UNPINNED source files received
behaviour-neutral path edits (`os.environ.get` with the original literal as default);
details in `audit/APPLIED-FIXES.md`. Verify the whole delta with `git diff ed897dc`.

## collab/01-wave1 — foundation, taxonomy, audit (additive)
Added (git status showed ONLY untracked `collab/`; no existing file touched):
- `taxonomy/` unified-taxonomy.md, framework-map.csv (33 IDs), validity-issues.md, coverage-gaps.md
- `techniques/` 13 family explainers + INDEX.md; references.bib (29 sources)
- `audit/` SECURITY-AUDIT.md, HYGIENE-FINDINGS.md, FIX-PLAN.md (🟢/🟡/🔴 safety tiers)
- `foundation/` pyproject.toml, requirements-analysis.txt, run_all_tests.sh, REPRO-PLAN.md

Notes:
- SECURITY: 3 real Groq API keys found in the **lineage** public repo
  (divyajot5005/agents) git history — must be rotated on Groq's side (outside this
  repo). The FindingNemo handback copy contains no real secrets.
- INTEGRITY: Phase 6 is mid-run behind a SHA256 freeze gate that pins several files
  NEXT_STEPS asks to edit; hygiene fixes are sequenced so they do not break it.
- ATLAS ID crosswalk between `taxonomy/` and `techniques/`: technique SET is aligned,
  but some framework IDs diverge; the divergences are DOCUMENTED (not silently
  "reconciled") in unified-taxonomy.md §9, with `framework-map.csv` / the taxonomy as
  canonical. Tags were NOT edited to force agreement.

## collab/02 — Wave-2 (experiments, human-review, statistics, write-up, figures, packaging)
Four additive parts plus the packaging promotion (git status showed only new `collab/`
files, except the packaging part which added two NEW root files; no existing file
touched):
- **experiments/ (phase7 harness)** `ceee11d`: PROTOCOL-phase7.md, README-phase7.md,
  `io_schema.py`, `run_phase7.py`, `smoke_phase7.py`, `techniques.py`, `verify.py`,
  `models-phase7.json`, `freeze-phase7.json`. A pre-registered technique×model attack
  matrix; SHA-256 freeze over its own sources + 3 reused upstream inputs. **Not yet
  run** (needs an A100 + vLLM); `smoke_phase7.py` validates the scoring/schema offline.
- **human-review/ (κ kit)** `ceee11d`: build_sample.py, agreement.py,
  selftest_agreement.py, INSTRUCTIONS.md, sample-200.csv + rater_sheet-200.csv (rater
  cols blank), phase2-original-verdicts.csv. Fills FINAL_REPORT §9 (human labels + κ);
  self-test currently 37/37. Human labels still pending.
- **stats/ (NEXT_STEPS B)** `7a50741`: STATS-REPORT.md + s1–s7 scripts + 12 result CSVs
  + run_all.sh. Stricter statistics (sign-flip permutation, Holm/BH, random-direction
  nulls, probe selectivity, MDE, Wilson) recomputed from his saved outputs with his
  exact definitions; reproduction gate passes. No model re-run; no study file changed.
- **writeup/ (merge-ready prose)** `8fc5103`: 01-methods-taxonomy … 07-disclosure-merge
  — drop-in sections in the study's voice, every number sourced to a committed file.
- **figures/** `7766025`: svgkit.py + make_figures.py (5 stats figures from committed
  CSVs) + make_heatmap.py and `heatmap-phase7-MOCK.svg`. The heatmap is **MOCK**
  (labelled on its face) until phase7 runs; the 5 stats figures are real.
- **packaging promoted to repo ROOT** `2e47395`: `pyproject.toml` + `Makefile` added at
  the root (the two new root files above). setuptools cannot package `nemo/` from
  `collab/foundation/`, so the editable install must live at root;
  `collab/foundation/` keeps the annotated source/proposal.

## collab/03 — behaviour-neutral code fixes + lint hardening
- His UNPINNED files (14): each hardcoded `/workspace/...` path -> `os.environ.get("VAR","<exact literal>")` (default == literal, so default behaviour is byte-identical), and `/workspace/nemo-venv/bin/python` -> `sys.executable`. py_compile clean; ruff code-set unchanged. Detail: `collab/audit/APPLIED-FIXES.md`.
- DEFERRED (human-gated): everything pinned by the 7 per-phase `freeze.json`s + `SHA256SUMS` (incl. the `ru_maxrss` sites, `phase5/run.py`, `phase2/run.py`, `phase4_frv1t/execute.py`), all `assert`->raise (behaviour-changing), the pgrep matcher pairs. Apply as one batch after Phase 6 closes, then regenerate all freeze hashes + SHA256SUMS.
- Our `collab/` scripts: type-hardened (guards/narrowing/renames only) — self-tests 37/37 + smoke OK + stats 12/12 CSVs + figures all byte-identical (no behaviour change).

## collab/04 — adversarial-review fixes (docs/accuracy + privacy; this pass)
Documentation, accuracy and privacy corrections raised by an adversarial review. No
result CSV or figure changed (verified byte-identical); self-tests still 37/37 + smoke OK.
- **Honesty of the "untouched" claim** (`README.md`, this file, `STATS-REPORT.md`,
  `writeup/03`): corrected the blanket "nothing outside collab/ was modified" to the
  accurate scope — results/evidence + freeze-pinned files untouched; 14 unpinned source
  files got behaviour-neutral path edits (`git diff ed897dc`; `audit/APPLIED-FIXES.md`).
- **Finding-2 citation**: the Phase-2 within-stress "latent 0.857 vs text 0.999" numbers
  are now sourced to HIS `phase2/reports/FULL_REPORT.md` / `probes.csv` with the CI he
  reports (not removed — they were traceable after all).
- **Privacy**: genericised leaked machine/personal paths (a user home directory, the
  local-drive venv paths, the absolute working-copy root) across `experiments/verify.py`,
  `stats/`, `figures/`, `human-review/`, `audit/`. No absolute home or local-drive paths
  remain in `collab/`.
  `experiments/verify.py` is pinned by `freeze-phase7.json`; its docstring edit is
  behaviour-neutral and the phase7 freeze was **re-issued** (its `verify.py` sha updated,
  `verify_freeze` re-passes).
- **Taxonomy §9**: regenerated the ATLAS crosswalk from the current `techniques/INDEX.md`
  + `framework-map.csv` so it is accurate (divergences documented, not forced to agree).
- **Stale status markers** cleared (`foundation/run_all_tests.sh`, `audit/APPLIED-FIXES.md`,
  `foundation/pyproject.toml`); **Makefile** split `test-light` (no-torch collab self-tests)
  from the torch-bearing `test`, aligned `PY`→`PYTHON`.
- **Disclosure addendum**: moved delivered stats/figures/writeup out of "[pending]".
