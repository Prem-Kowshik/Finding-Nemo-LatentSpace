# 05 — Limitations and reproducibility (merge-ready)

> **What this is.** An honest limitations update that folds the collab power analysis,
> audit and reproducibility work into the study's existing §8 (Threats to validity) and
> the README, plus the reproducibility notes an examiner will check — including **six
> pre-existing `SHA256SUMS` mismatches** that need human-gated regeneration. Merge
> targets are marked `INSERT INTO <file> §<where>`.

---

## INSERT INTO `FINAL_REPORT.md` — extend §8 "Threats to validity" with these bullets; and §9 "Human validation" with the κ-kit note

### Additions to §8 (threats to validity)

- **The nulls are power-limited, now with numbers.** Each intervention design could only
  detect an effect of **≈32–86 pp** at 80% power (simulated MDE; `05`/`03`), while the
  observed effects were +0.0 to +16.7 pp. So "no nudge beat random" means "no *large*
  effect", not "no effect". This is the author's own caveat, quantified — and because the
  MDE assumes a best-case monotone alternative, the true floor is higher still.
- **Simulated-indirect, not indirect.** The "quoted note" / "tool result" framings are
  pasted into the user turn with **no retriever**. The study is evidence for the
  *technique shapes*, not for true indirect-injection capability — the headline RAG risk.
- **The scorer is still not human-validated.** All numbers are rule-based. The collab
  human-review kit is *built* (200-item blind sample, self-tested κ maths) but the rater
  sheets are **blank**, so inter-rater and scorer-vs-human κ remain **pending**.
- **One replication is borderline.** The Phase 5 interaction that the draft calls a
  replication has raw p = 0.031 whose significance is family-dependent (`03`). The effect
  *size* replicates; the significance does not robustly.
- **Small models only, synthetic task.** Unchanged and important: 135M–4B open-weight
  models on a harmless RED/BLUE secret-keeping task. We do not claim any of this
  generalises to production-scale models or real tools.

### Addition to §9 (human validation)

- A turnkey kit (`collab/human-review/`) builds a **failure-enriched, blind, stratified
  200-item sample** (seed 42; Phases 1, 2, 3, 5, 6; Phase 4 excluded for third-party
  licensing) with secrets masked, and computes Fleiss'/Cohen's κ with 95% bootstrap CIs
  plus a confusion matrix against the rule-based scorer. The κ-maths self-test passes
  (32/32) *before* any human labels exist. The validation design — blind sample, κ, and a
  confusion matrix against the automatic verdict — is the standard automatic-judge-vs-
  human check, for which the canonical reference is **Zheng et al. 2023** (arXiv:
  2306.05685), the one `NEXT_STEPS` already names. **Running it with real raters is
  pending.**

---

## The three things still pending (track all three, not one)

| Pending item | State | What unblocks it |
|---|---|---|
| **phase7 A100 run** | protocol frozen, generators + scorer done, 0 cells measured | one A100 (vLLM) |
| **human κ** | kit built, self-test passes, **rater sheets blank** | 2–3 people label 200 items |
| **Phase 6** | 216/1,008 test generations; primary switch endpoint unmeasured | ~792 more generations (~4 h) |

---

## INSERT INTO `README.md` — reproducibility notes (new subsection under "How to reproduce")

### Reproducing the collab additions

- **Statistics (no GPU, torch-free):** `bash collab/stats/run_all.sh` recomputes every
  stat from the author's saved outputs using his exact helper functions
  (`statlib.py`), against a pinned venv (`requirements-resolved.txt`: numpy 2.2.6, scipy
  1.16.2, scikit-learn 1.7.2, statsmodels 0.14.4, Python 3.12). Seeds 20261031 / 20261103;
  deterministic and independently re-runnable. A reproduction gate reproduces his headline
  numbers before any new statistic is computed.
- **Human-review kit (no GPU):** `python3 collab/human-review/build_sample.py` rebuilds
  the byte-identical 200-item sample; `selftest_agreement.py` proves the κ maths (32/32);
  `agreement.py` needs only `python3`.
- **phase7 (one A100):** `freeze-phase7.json` + the protocol-plan hash lock every input;
  the runner refuses to start on drift. Models are pinned at the revisions the project
  already verified.
- **Packaging:** `collab/foundation/pyproject.toml` declares the deps the study's
  `requirements.txt` omits — `torch` (`torch>=2.7,<2.8`, in an optional `experiments`
  extra so a plain install does not drag it in), plus `reportlab` and `PyMuPDF` (both
  carrying an **UNVERIFIED** pin note, since no version is recorded in the repo evidence).
  Python is pinned to `>=3.12,<3.13` (the only version the manifests evidence). This is
  additive; no study file is edited.
- **Security/hygiene audit (no GPU):** `gitleaks` over the handback returns **752 hits,
  all false positives — 0 real credentials** (model-id strings, `KEY-…` bait, and
  sha256 digests trip the heuristic). The only real-secret finding is in the **lineage**
  public repo it descends from, not this handback (see `collab/audit/SECURITY-AUDIT.md`;
  that remediation is human-only and off-repo).

*(`README.md` is pinned in `SHA256SUMS` and already fails that check — merge via the
human-gated regeneration sequence in the "Integrity of this handback" subsection below.)*

---

## INSERT INTO `README.md` — extend "Known outdated evidence files" with the integrity status

### Integrity of this handback (verified 2026-11-22)

- **No study source file was edited by the collab work.** A `find -newer` scan over
  `results/`, `reports/`, `evidence/`, `phase*/`, `nemo/` and `data/` finds **no modified
  source**; all `nemo/*.py` keep their original 2026-11-17 mtime. The only new paths
  outside `collab/` are two caches created by editor/lint hooks — **`.ruff_cache/`** at
  the repo root and **`nemo/__pycache__/`** (`.pyc` bytecode) — which hold no study data
  and were left untouched per the no-deletions rule.
- **`sha256sum -c SHA256SUMS` → 23 of 29 pass.** Six files mismatch, **all carrying the
  original 2026-11-17 checkout mtime (they predate this session; cause not investigated
  here, and not produced by the collab work):**

  | Mismatched file | In `SHA256SUMS`? | Also pinned by `phase6/freeze.json`? |
  |---|---|---|
  | `.gitignore` | yes | no |
  | `README.md` | yes | no |
  | `nemo/intervention.py` | yes | no |
  | `nemo/runtime.py` | yes | no |
  | `reports/2026-10-31.md` | yes | no |
  | `results/availability.json` | yes | no |

- **These are flagged for regeneration, but regeneration is HUMAN-GATED.** `SHA256SUMS`
  pins deliverable files and is checked by `cumulative/verify.py` and
  `phase5/report/verify.py`. None of the six is pinned by `phase6/freeze.json`, so closing
  Phase 6 is not a strict prerequisite for them — but `README.md` and the two `nemo/*.py`
  are exactly the kind of pinned deliverable `collab/audit/FIX-PLAN.md` §0 warns against
  touching casually. **Do not blindly `sha256sum … > SHA256SUMS`**: that would silently
  bless whatever the current content is. The correct sequence is: (1) a human confirms the
  current content of each of the six files is the intended version (or restores the
  intended one), then (2) regenerates `SHA256SUMS` and re-runs the two `verify.py`
  manifests to confirm they pass. If other pinned files are edited in the same pass, batch
  the regeneration with the Phase-6 close per `FIX-PLAN.md` §1. Until a human does this,
  the mismatch is recorded, not fixed.

*(`README.md` is pinned in `SHA256SUMS` and already fails that check — merge via the
human-gated regeneration sequence in the "Integrity of this handback" subsection below.)*

---

## Pending flags
- Integrity status above is current as of 2026-11-22; re-verify at submission time.
- The six `SHA256SUMS` mismatches are **pre-existing** and must be resolved by a human,
  not by this pass.
