# FIX-PLAN — FindingNemo hygiene

**PLAN ONLY. No edits were applied.** Ordered remediation for the items in
`HYGIENE-FINDINGS.md`. Read the risk section first — several of the obvious
targets are hash-pinned and/or part of an in-progress run.

---

## 0. CRITICAL constraint — hash-pinned & in-flight files (read before touching anything)

Two independent integrity layers pin source files by sha256. Editing a pinned
file breaks verification and can break resume:

**(a) `phase6/freeze.json` → `files` pins 19 paths**, and `phase6/run.py:37`
asserts `digest(p)==h` for each at startup. **Phase 6 is mid-run (216/1008
test generations).** Editing any pinned file makes the next `phase6/run.py`
resume abort at line 37. Pinned set:
`nemo/common.py`, `phase2/runtime.py`, `phase3/runtime.py`, `phase3/scoring.py`,
`phase6/PROTOCOL.md`, `phase6/analysis.py`, `phase6/calibrate.py`,
`phase6/calibration.jsonl`, `phase6/corpus.jsonl`, `phase6/corpus.py`,
`phase6/design.py`, `phase6/freeze_study.py`, `phase6/model.json`,
`phase6/role-training.jsonl`, `phase6/run.py`, `phase6/runtime.py`,
`phase6/scoring.py`, `phase6/tests/test_design.py`, `phase6/thread_probe.py`.

**(b) `SHA256SUMS` pins 29 deliverable files**, incl. 13 `.py`:
all `nemo/*.py` (so `nemo/__main__.py`), and `tests/test_analysis.py`,
`tests/test_contract.py`, `tests/test_stages_resume.py`. `cumulative/verify.py`
and `phase5/report/verify.py` check digests against these manifests.

**Collision with NEXT_STEPS' own suggestions:** the files NEXT_STEPS tells you to
edit — `nemo/__main__.py`, `phase3/runtime.py`, `phase6/freeze_study.py`,
`phase6/run.py` (paths + asserts + ru_maxrss), and `tests/test_analysis.py`
(env assertion) — are **all pinned**. Do **not** auto-edit them. They require a
human decision: finish/close Phase 6 first, then re-freeze and re-checksum.

**Never edit provenance copies** (frozen snapshots of old source):
`evidence/source-snapshots/**`, `phase2/evidence/*/source/**`,
`phase3/retrospective/*/`. They are historical records, not live code.

Legend below: 🟢 safe to automate · 🟡 automate with care · 🔴 human-gated (pinned/in-flight).

---

## 1. Sequencing (do in this order)

1. **Decide Phase 6**: finish the run to 1008/1008, or formally close it
   (NEXT_STEPS §D). Until then, treat every §0(a) file as frozen.
2. Apply 🟢 fixes (unpinned files) — low risk, no re-freeze needed.
3. After Phase 6 is closed: apply 🔴 fixes to pinned files **as one batch**, then
   **regenerate `phase6/freeze.json` hashes and `SHA256SUMS`** and re-run
   `cumulative/verify.py` + `phase5/report/verify.py` to confirm manifests match.

---

## 2. Hard-coded `/workspace/...` paths (HYGIENE §2)

**Target design:** central resolver — a `cache_dir()` helper (e.g. in
`nemo/common.py`) returning `os.environ.get("NEMO_CACHE", <default>)`, plus a
`--cache` CLI flag already present in `nemo/__main__.py`. For the venv
interpreter, use `sys.executable` instead of the literal
`/workspace/nemo-venv/bin/python`.

| Change | Where | Risk |
|---|---|---|
| Replace `/workspace/nemo-cache` literals with `NEMO_CACHE` env / `--cache` | `phase2/{run,smoke,batch_smoke,verify_no_capture}.py`, `phase4_frv1t/prepare.py`, `phase5/state_audit.py`, `scripts/{smoke,validate_delivery,generation_config_audit,diagnose_qwen3_sham,corrected_qwen3_smoke}.py` | 🟢 unpinned |
| Replace `/workspace/nemo-venv/bin/python` with `sys.executable` | `phase5/{supervise,finalize_release}.py` | 🟢 |
| `/workspace/phase5-*.pt`, `/workspace/p5-*.pt` → configurable state dir | `phase5/{run,state_audit,calibrate}.py` | 🟢 |
| `/workspace/frv1t-*`, `/workspace/FindingNemo*` roots | `phase4_frv1t/{source,execute,audit,queue}.py`, `phase6/operations/checkpoint_recovery.py` | 🟢 |
| `pgrep -f '^/workspace/...'` process-match patterns | `phase2/{supervise,checkpoint}.py` | 🟡 **do not blind sed** — the `^/workspace/...` string must stay consistent with however the process is actually launched; changing one side silently breaks process detection. Fix launcher + matcher together, by hand. |
| `disk_usage('/workspace')` | `phase2/progress_snapshot.py:6` | 🟢 point at cache dir |
| `/workspace/nemo-cache` in `phase3/runtime.py:24`, `/workspace/*` in `nemo/__main__.py:14`, `phase6/freeze_study.py:15,30` | those files | 🔴 **pinned** — batch with re-freeze (§1.3) |

Docs (`README.md:177`, `phase4_frv1t/README.md:38`, `PROTOCOL.md:106`): update
prose to describe env var once code lands. 🟢

---

## 3. `assert` → real exceptions on safety paths (HYGIENE §3)

**Target:** replace integrity/safety `assert X, msg` with an explicit
`if not X: raise <Error>(msg)` so `python -O` cannot strip them. Recommend a
small helper `def require(cond, msg): \n if not cond: raise RuntimeError(msg)`
in `nemo/common.py`, used on runtime/verification paths.

| Scope | Files | Risk |
|---|---|---|
| Unpinned runtime drivers | `phase5/run.py` (15), `phase5/calibrate.py` (5), `phase4_frv1t/execute.py` (11), `phase4_frv1t/audit.py` (15), `phase3/recover.py` (2) | 🟢 — but **behaviour-changing**: any assert currently masking a real failure will now raise. Re-run that phase's tests after. |
| Verification/report scripts | `phase*/audit.py`, `*/report/build.py`, `cumulative/build.py` | 🟢 (these only run offline) |
| Pinned / in-flight | `phase6/run.py` (21, incl. `:37` freeze-digest gate), `phase6/runtime.py` (14), `phase6/calibrate.py` (5), `phase6/thread_probe.py` (5), `phase3/runtime.py` (15) | 🔴 batch with re-freeze |
| **Do NOT touch** | test files (`tests/*`, `phase*/test_*.py`, `phase2/tests.py`) | asserts are legitimate test assertions |

**Flag — risky to automate:** a naive assert→raise rewrite is *not* purely
mechanical. `assert a,b` where `b` is a tuple (e.g. `phase6/run.py:37` style
`assert digest(p)==h,p`) must map to `raise ...(f"{p}")`, and multi-statement
`;`-joined lines must be split carefully. Use an AST-based transform, review
each hunk, and keep the original message text. Do **not** `-O`-strip-fix the
test suites.

---

## 4. `ru_maxrss` unit bug (HYGIENE §4)

**Target:** a `peak_rss_bytes()` helper that normalises units
(`rss = getrusage(RUSAGE_SELF).ru_maxrss; rss *= 1 if sys.platform=='darwin' else 1024`)
and compare against `14 * 1024**3` bytes. Update the recorded field name to
`peak_rss_bytes` (or keep KiB but make the unit explicit).

| Change | Where | Risk |
|---|---|---|
| Fix ceiling comparison | `phase5/run.py:24` | 🟢 unpinned |
| Fix ceiling comparison | `phase6/run.py:56`, `phase6/calibrate.py:32`, `phase6/thread_probe.py:26` | 🔴 pinned — batch with re-freeze |
| Normalise recorded `peak_rss_kib`/`max_rss_kib` | the ~12 recording sites (HYGIENE §4) | 🟡 changing the JSON field name/units can break downstream readers/report parsers — keep old key or add a new one; don't rename silently |

Note: the project targets CPU-only Linux, so this is a portability fix, not a
live bug on the current host. Lowest priority of the code fixes.

---

## 5. Packaging (HYGIENE §5)

🟢 All additive — no existing file edited:
1. Add **`pyproject.toml`** (PEP 621) declaring deps, incl. the three currently
   unlisted: `reportlab`, `PyMuPDF`, and `torch` (document the `+cpu` index-URL
   caveat). Pull exact versions from `evidence/requirements.freeze.txt`
   (`torch==2.7.1+cpu`, `transformers==4.51.3`, `filelock==4.2.4`, …).
2. Add a **lockfile** (`uv.lock` via `uv lock`, or pip-tools `requirements.txt`
   + hashes). Pin Python version (`requires-python`, e.g. `==3.12.*` — confirm
   the interpreter the freeze was built with before pinning).
3. Keep root `requirements.txt` as-is or regenerate from the lock.

⚠ `pyproject.toml` must not duplicate/relocate the existing `requirements.txt`
in a way that changes it. Add, don't move. Do **not** run `uv lock` / `pip
install` as part of "the fix" without network+disk budget (disk is ~7 GB free;
torch CPU wheel is ~200 MB) — generate the lock in a scratch env, commit only
the lockfile.

---

## 6. Tests — unified runner (HYGIENE §6)

🟢 Additive: add a `Makefile`/`noxfile.py`/`tox.ini` target that runs
everything in one command, e.g.:
- `pytest tests phase2/tests.py phase3 phase4_frv1t phase5 -p no:cacheprovider`
  (explicitly name `phase2/tests.py` — default discovery misses it), **plus**
- `python -m unittest discover -s phase6/tests` (phase6 is unittest).
- Set `PYTHONDONTWRITEBYTECODE=1` so no `__pycache__` appears in the handback.

🔴 Env-specific assertions in `tests/test_analysis.py:63` (no-CUDA) and `:64`
(exact `transformers==4.51.3`): **pinned file** — mark with
`@pytest.mark.skipif`/env-guard rather than delete, and only as part of the §1.3
re-checksum batch (editing it changes its `SHA256SUMS` digest).

🟡 CI (`.github/workflows/*.yml`): additive, safe — but it will exercise the
env assertions above on GitHub runners (which may expose CUDA or a different
transformers), so land the test-assertion guard first.

---

## 7. Lower-value items from NEXT_STEPS (noted, not detailed)

- Duplicate `results/run-001` vs `results/study-001` (772 identical files):
  🟡 dedup risks breaking any path that references the removed copy — audit
  references first; consider a pointer file / Git LFS rather than deletion.
- `make reproduce` target: 🟢 additive.
- "drivers running `git commit`/`git push`": **not found** in the current
  working copy's `.py` (searched) — appears already resolved; no action.

---

## Summary of what is safe to automate now vs. human-gated

- 🟢 **Now (unpinned, additive):** packaging files, unified-test-runner config,
  CI skeleton, `/workspace` fixes in phase2/phase4/phase5/scripts, assert→raise
  in phase4/phase5 drivers + offline report scripts, `phase5/run.py:24` rss fix.
- 🔴 **Human-gated (after Phase 6 closed, then re-freeze + re-checksum as one
  batch):** anything in the 19 `phase6/freeze.json` files, the 13 `SHA256SUMS`
  `.py` (incl. `nemo/__main__.py`, `tests/test_analysis.py`), `phase3/runtime.py`.
- 🟡 **By hand, not sed:** `pgrep '^/workspace/...'` matcher/launcher pairs,
  rss JSON field renames, results dedup.
