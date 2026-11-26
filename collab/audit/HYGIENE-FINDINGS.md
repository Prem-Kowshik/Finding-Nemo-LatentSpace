# HYGIENE FINDINGS — FindingNemo

Read-only inventory of the FindingNemo handback working copy (the repository root of
this checkout). Line numbers are exact. Search via `fd` / `tgrep` / Python `ast`; no
files were modified.

---

## 1. Cruft — NONE present (clean repo)

| Artifact | `fd`/`find` count | tracked in git? |
|---|---|---|
| `__pycache__/` dirs | **0** | 0 |
| `*.pyc` | **0** | 0 |
| `*.swp` / `*.swo` | **0** | 0 |
| `.DS_Store`, `.pytest_cache/`, `.intervention.lock` | **0** | 0 |

Method: `fd -HI`, cross-checked with `find` and `git ls-files`. The repo is
already clean of build/editor cruft; `.gitignore` covers `__pycache__/`, `*.pyc`,
`.pytest_cache/`, `.venv/`, `cache/`, `*.safetensors`, `pytorch_model*.bin`,
`**/.intervention.lock`. **No cleanup action needed** (do not create cruft by
running tests in-tree — see §6).

---

## 2. Hard-coded `/workspace/...` paths — 32 occurrences in 28 `.py` files

The NEXT_STEPS note cites 4 files; the real count is **28 source files** (plus
docs). Full list (file:line, verbatim targets):

**Cited in NEXT_STEPS (confirmed):**
- `nemo/__main__.py:14` — `--cache` default `"/workspace/nemo-cache"`
- `phase3/runtime.py:24` — `/workspace/nemo-cache` snapshot path
- `phase6/freeze_study.py:15` — `/workspace/nemo-cache`; **:30** — `/workspace/nemo-venv/bin/python`
- `phase5/run.py:64` — `/workspace/phase5-selected-state.pt`

**All others found:**
- `scripts/validate_delivery.py:13`, `scripts/smoke.py:13`, `scripts/generation_config_audit.py:13`, `scripts/diagnose_qwen3_sham.py:20`, `scripts/corrected_qwen3_smoke.py:9` — `/workspace/nemo-cache`
- `phase2/run.py:31`, `phase2/smoke.py:13`, `phase2/batch_smoke.py:11`, `phase2/verify_no_capture.py:15` — `/workspace/nemo-cache`
- `phase2/supervise.py:11`, `phase2/checkpoint.py:27` — `pgrep -f '^/workspace/nemo-venv/bin/python …'`
- `phase2/progress_snapshot.py:6` — `shutil.disk_usage('/workspace')`
- `phase4_frv1t/source.py:6` — `/workspace/frv1t-inspection`; `phase4_frv1t/execute.py:43`, `phase4_frv1t/audit.py:18` — `/workspace/frv1t-private-run`; `phase4_frv1t/queue.py:5` — `/workspace/FindingNemo`; `phase4_frv1t/prepare.py:10` — `/workspace/nemo-cache`
- `phase5/supervise.py:7`, `phase5/finalize_release.py:23` — `/workspace/nemo-venv/bin/python`; `phase5/state_audit.py:16,35,39` — `/workspace/nemo-cache`, `/workspace/phase5-selected-state.pt`; `phase5/calibrate.py:19,22` — `/workspace/p5-calibration-edit.pt`
- `phase6/operations/checkpoint_recovery.py:5` — `/workspace/FindingNemo-frv1t`
- `evidence/source-snapshots/047586b/nemo/__main__.py` — provenance copy (do NOT edit, see FIX-PLAN)
- `phase2/evidence/smoke-attempt004/source/smoke.py` — provenance copy (do NOT edit)

Docs also reference them (`README.md:177`, `phase4_frv1t/README.md:38`,
`phase4_frv1t/PROTOCOL.md:106`, `NEXT_STEPS.md:56`).
Sub-patterns: hard-coded venv interpreter `/workspace/nemo-venv/bin/python`,
`pgrep -f '^/workspace/...'` process matches, and `disk_usage('/workspace')`.

---

## 3. `assert` on runtime/safety paths — stripped by `python -O`

The study's integrity gates (token-equality, parameter-unchanged, hash
verification, memory/time ceilings) are implemented **entirely as `assert`**.
Under `python -O` / `PYTHONOPTIMIZE`, **all of them silently become no-ops.**
Exact linenos via Python `ast` (lines are `;`-joined, so grep under-counts):

| File | #asserts | Linenos (AST) |
|---|---|---|
| **`phase6/run.py`** | 21 | 37, 38, 39, 42, 46, 50, 53, 56, 58, 60, 66, 67, 68, 87, 115, 121, 122, 127, 135, 136, 137 |
| `phase6/runtime.py` | 14 | 44, 50, 65, 66, 68, 73, 80, 86, 100, 106, 116, 117, 118, 134 |
| `phase6/calibrate.py` | 5 | 13, 23, 30, 31, 32 |
| `phase6/thread_probe.py` | 5 | 10, 23, 24, 25, 26 |
| `phase5/run.py` | 15 | 19, 24, 26, 29, 32, 38, 40, 54, 58, 66, 68, 79, 81, 83 |
| `phase5/calibrate.py` | 5 | 16, 19, 21, 23, 25 |
| `phase3/runtime.py` | 15 | 22, 23, 25, 28, 40, 48, 49, 58, 63, 73, 83, 85, 94, 96, 105 |
| `phase3/recover.py` | 2 | 11, 21 |
| `phase4_frv1t/execute.py` | 11 | 28, 37, 40, 50, 51, 54, 55, 68, 69, 75, 84 |
| `phase4_frv1t/audit.py` | 15 | 12, 15–30 |

Highest-risk examples (**`phase6/run.py`**, the frozen study driver — note Phase
6 is mid-run, 216/1008):
- `:37` `assert digest(p)==h` — **frozen-file integrity gate** (per `freeze.json`)
- `:38` `assert not complete.json exists` — duplicate-run guard
- `:50` recovery token-equality verification
- `:56` memory ceiling; `:58` inference-time budget ceiling
- `:66–68` per-pair receipt integrity (sha256 of corpus rows / arrays)
- `:121,:122` selection-lock integrity (`selection_sha256`)
- `:127,:135,:136` sham / parameter-unchanged scientific gates
- `:137` row-count completeness (1008 unique)

Test files (separate; asserts there are fine as test assertions):
`tests/test_contract.py` (36), `tests/test_stages_resume.py` (34),
`phase3/audit.py` (33), `phase2/tests.py` (30), `phase6/report/build.py` (25).
Note `phase*/audit.py` and `*/report/build.py` are *verification/report*
scripts whose asserts are also `-O`-stripped.

No `except AssertionError` catch sites exist (searched) — so under `-O` the
checks simply vanish, they are not re-raised elsewhere.

---

## 4. `ru_maxrss` memory check (assumes Linux units)

`resource.getrusage(...).ru_maxrss` is **KiB on Linux but bytes on macOS**. The
14-GiB ceiling comparisons assume KiB; on macOS they misbehave:

- `phase6/run.py:56` — `assert ... ru_maxrss < 14*1024**2,'Memory ceiling'`
- `phase6/calibrate.py:32` — `assert ... ru_maxrss < 14*1024**2`
- `phase6/thread_probe.py:26` — `assert peak < 14*1024**2`
- `phase5/run.py:24` — `budget(): assert ... ru_maxrss < 14*1024*1024,'Fixed resource ceiling'`
- `phase4_frv1t/execute.py:83-85` — captures `peak = ...ru_maxrss` (used in budget)

Separately, many files **record** the value into a `peak_rss_kib` / `max_rss_kib`
field (label asserts KiB): `phase2/run.py:98`, `phase2/smoke.py:24`,
`phase2/batch_smoke.py:21`, `phase3/run.py:92`, `phase3/smoke.py:39`,
`phase3/patch_sanity.py:27`, `phase5/run.py:85`, `phase5/calibrate.py:26`,
`phase6/run.py:19,138`, `phase6/calibrate.py:40`, `phase4_frv1t/prepare.py:13`.
(This is the item NEXT_STEPS.md:58 flags.)

---

## 5. Packaging gaps

Present: `requirements.txt` (root) + four frozen snapshots
(`evidence/requirements.freeze.txt`, `evidence/execution/requirements.freeze.txt`,
`phase2/evidence/requirements.freeze.txt`, `phase3/evidence/requirements.freeze.txt`).

**Missing:** no `pyproject.toml`, no `setup.py/.cfg`, **no lockfile**
(`uv.lock`/`poetry.lock`/pinned `constraints.txt`), no pinned Python version.

Dependency vs. manifest mismatches (verified against the freeze):

| Dep | Imported in | In `requirements.txt`? | In freeze? |
|---|---|---|---|
| `torch` | 20 modules | **No** (README: "install CPU torch separately") | yes — `torch==2.7.1+cpu` |
| `reportlab` | `cumulative/build.py:9-17`, `phase5/report/build.py:9` | **No** | **No** |
| `PyMuPDF` (`import fitz`) | `cumulative/verify.py:2`, `phase5/report/verify.py:2` | **No** | **No** |
| `filelock` | — | `==4.2.4` | `==4.2.4` (matches) |
| `transformers` | core | `==4.51.3` | `==4.51.3` (matches) |

So the **PDF report/verify pipeline cannot run from `requirements.txt` alone**
(reportlab + PyMuPDF absent everywhere), and `torch` install is manual. This
matches NEXT_STEPS.md:52-54 ("add pyproject + lockfile including torch,
reportlab, PyMuPDF; pin Python version").

---

## 6. Test layout (for designing one unified runner)

| Location | Framework | test fns | How run today |
|---|---|---|---|
| `tests/test_analysis.py` | pytest | 10 | `pytest` (dir auto-discovered) |
| `tests/test_contract.py` | pytest | 13 | `pytest` |
| `tests/test_generation_defaults.py` | pytest | 1 | `pytest` |
| `tests/test_stages_resume.py` | pytest | 16 | `pytest` |
| `phase2/tests.py` | pytest-style | 10 | **not matched by pytest default discovery** (`tests.py` ≠ `test_*.py`); needs explicit path |
| `phase3/test_design.py` | plain funcs (pytest-collectable) | 6 | `pytest <path>` |
| `phase3/test_scoring.py` | pytest | 10 | `pytest <path>` |
| `phase4_frv1t/test_design.py` | plain funcs | 5 | `pytest <path>` |
| `phase5/test_design.py` | plain funcs | 3 | `pytest <path>` |
| `phase6/tests/test_design.py` | **unittest** (1 TestCase, 23 tests) | 23 | `python -m unittest discover -s phase6/tests` (invoked from `phase6/freeze_study.py:30`) |

Observations for a unified runner:
- Two frameworks coexist: pytest (`tests/`, phase2–5) and unittest (phase6).
- `phase2/tests.py` is missed by default pytest discovery (filename).
- Historical counts referenced in `README.md:157-158`: Phase2 81, Phase3 131,
  Phase4 55, Phase5 47; superseded `evidence/pytest.txt` (54) by
  `evidence/execution/pytest-correction.txt`.
- **Environment-specific assertions in `tests/test_analysis.py`** (NEXT_STEPS
  says remove/mark): `:63` `assert torch.cuda.is_available() is False` (no-CUDA),
  `:64` `assert provenance()["packages"]["transformers"] == "4.51.3"` (exact
  version pin). Both fail on a GPU box or a different transformers build.
- Running tests in-tree will create `__pycache__`/`.pytest_cache` (currently 0);
  the unified runner should set `PYTHONDONTWRITEBYTECODE=1` / `-p no:cacheprovider`
  or run out-of-tree to keep the handback clean.
