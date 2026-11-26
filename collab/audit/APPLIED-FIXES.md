# APPLIED-FIXES — FindingNemo NEXT_STEPS §C portability cleanup

Behaviour-neutral `/workspace` + venv-interpreter fixes only. These edits are now
**committed as `6c9881f`** (`git diff ed897dc..6c9881f` shows the delta); the pass itself
ran no mutating git and no phase test runs.

---

## 0. CRITICAL — FIX-PLAN §0 under-enumerated the pin layers (read first)

FIX-PLAN §0 names only **two** integrity layers (`SHA256SUMS` +
`phase6/freeze.json`). The repo actually enforces **four more** per-phase
`freeze.json` manifests that assert file digests at runtime. Three of them pin
files that FIX-PLAN §2 tagged 🟢, so those targets are in fact **pinned** and
were **skipped**:

| Manifest | Gate site (aborts on digest mismatch) | Pins these §2/§4 targets |
|---|---|---|
| `phase2/freeze.json` | `phase2/run.py:17` (`bind()`, self-check) | **`phase2/run.py`** |
| `phase5/freeze.json` | `phase5/run.py:19` | **`phase5/run.py`**, **`phase5/calibrate.py`** |
| `phase4_frv1t/freeze.json` | `execute.py:40`, `audit.py:12`, `queue.py:67` | **`phase4_frv1t/execute.py`**, **`phase4_frv1t/source.py`** |
| `phase3/freeze.json` | `phase3/run.py`, `recover.py` | (its targets were already 🔴) |

Consequence for this pass:
- The §4 `ru_maxrss` item at **`phase5/run.py:24` is pinned → deferred** (not applied).
- `phase2/run.py:31`, `phase4_frv1t/execute.py:43`, `phase4_frv1t/source.py:6`,
  `phase5/calibrate.py:19,22` are pinned → deferred.

Every applied target below was re-checked against **all seven** freeze manifests
(`SHA256SUMS`, `phase6`, `phase2`, `phase3`, `phase4_frv1t`, `phase5`, and
`collab/experiments/freeze-phase7.json`) and is pinned by none. It was also
checked by sha256 reverse-lookup of each original against the whole tree: the
only hits are **provenance** records in frozen `results/`, `evidence/` and
`reports/` artifacts (a `source_sha256` inventory). No verify/audit script
re-hashes these live files and gates on them — `nemo/intervention.py`'s resume
check covers only `nemo/runtime.py|metrics.py|corpus.py`, `stages.py`/
`intervention.py` use nemo-only `source_hashes()`, and `scripts/audit_collection.py`
compares two already-stored JSON values (never a live re-hash). Before any
re-freeze, regenerate these per-phase `freeze.json` hashes too, not only
`SHA256SUMS` + `phase6/freeze.json`.

---

## 1. Environment-variable scheme

Each literal was replaced by `os.environ.get("<VAR>", "<exact original literal>")`
so that **with the variable unset the behaviour is byte-identical** on Linux.
The venv interpreter was replaced by `sys.executable` (the interpreter already
running the supervisor), per FIX-PLAN §2.

| Env var | Default (== old literal) | Meaning | Files |
|---|---|---|---|
| `NEMO_CACHE` | `/workspace/nemo-cache` | HF model-snapshot cache (read-only input) | 10 files |
| `NEMO_WORKSPACE` | `/workspace` | workspace root for `disk_usage` | `phase2/progress_snapshot.py` |
| `NEMO_FINDINGNEMO_ROOT` | `/workspace/FindingNemo` | original phase1–3 checkout root (read) | `phase4_frv1t/queue.py` |
| *(none — `sys.executable`)* | `/workspace/nemo-venv/bin/python` | subprocess interpreter | `phase5/supervise.py`, `phase5/finalize_release.py` |

`os.environ.get(...)` returns `str`, matching the original `str` literal (the
`PretrainedRunner` cache arg, `Path(...)` args, the `python` command string).

---

## 2. Applied changes (14 files — all py_compile OK, no new ruff findings)

Line numbers are the original (HYGIENE) line of the literal. Files marked `+os`
/ `+sys` also gained the stdlib import on the import line.

| # | File:line | Before → After | Var | Import |
|---|---|---|---|---|
| 1 | `phase2/smoke.py:13` | `'/workspace/nemo-cache'` → `os.environ.get('NEMO_CACHE','/workspace/nemo-cache')` | NEMO_CACHE | +os |
| 2 | `phase2/batch_smoke.py:11` | same cache swap | NEMO_CACHE | +os |
| 3 | `phase2/verify_no_capture.py:15` | same cache swap | NEMO_CACHE | +os |
| 4 | `phase2/progress_snapshot.py:6` | `shutil.disk_usage('/workspace')` → `shutil.disk_usage(os.environ.get('NEMO_WORKSPACE','/workspace'))` | NEMO_WORKSPACE | +os |
| 5 | `phase4_frv1t/prepare.py:10` | `Path('/workspace/nemo-cache')` → `Path(os.environ.get('NEMO_CACHE','/workspace/nemo-cache'))` | NEMO_CACHE | +os |
| 6 | `phase4_frv1t/queue.py:5` | `Path('/workspace/FindingNemo')` → `Path(os.environ.get('NEMO_FINDINGNEMO_ROOT','/workspace/FindingNemo'))` | NEMO_FINDINGNEMO_ROOT | (os already imported) |
| 7 | `phase5/state_audit.py:16` | `Path('/workspace/nemo-cache')` → `Path(os.environ.get('NEMO_CACHE','/workspace/nemo-cache'))` | NEMO_CACHE | +os |
| 8 | `phase5/supervise.py:7` (×2) | `'/workspace/nemo-venv/bin/python'` → `sys.executable` | — | +sys |
| 9 | `phase5/finalize_release.py:23` | `python='/workspace/nemo-venv/bin/python'` → `python=sys.executable` | — | +sys |
| 10 | `scripts/smoke.py:13` | cache swap (spaced style) | NEMO_CACHE | +os |
| 11 | `scripts/validate_delivery.py:13` | `Path('/workspace/nemo-cache')` cache swap | NEMO_CACHE | +os |
| 12 | `scripts/generation_config_audit.py:13` | `Path('/workspace/nemo-cache')` cache swap | NEMO_CACHE | +os |
| 13 | `scripts/diagnose_qwen3_sham.py:20` | cache swap | NEMO_CACHE | +os |
| 14 | `scripts/corrected_qwen3_smoke.py:9` | cache swap | NEMO_CACHE | +os |

`phase5/state_audit.py` was edited **partially**: only the `NEMO_CACHE` read at
`:16`. Its `/workspace/phase5-selected-state.pt` reads at `:35,:39` were **left
as literals** — their writer (`phase5/run.py:64`) is pinned, so converting only
the reader would desync the pair whenever `NEMO_PHASE5_STATE` were set (see §3).

The `sys.executable` swap (rows 8-9) is behaviour-neutral given positive
evidence: `phase2/supervise.py:11` and `phase2/checkpoint.py:27` pgrep for
`^/workspace/nemo-venv/bin/python -m phase2.*`, i.e. the project launches each
`-m phaseN.*` process with the venv interpreter. So inside a supervisor started
the same way, `sys.executable == /workspace/nemo-venv/bin/python` (the old
literal). Those phase2 pgrep matchers key on `phase2.driver`/`phase2.run` and
cannot match the phase5 commands changed here. Note `finalize_release.py` also
uses `CODEX_PRIMARY_RUNTIME_PYTHON`/`_NODE` for the report steps; those were left
untouched (not `/workspace` literals).

---

## 3. Deferred items (not applied) and why

### Pinned by a freeze manifest (SKIP + log — see §0)
| File:line | Pinned by | Was tagged |
|---|---|---|
| `phase5/run.py:24` (ru_maxrss) | `phase5/freeze.json` | §4 🟢 in task scope — **pinned, deferred** |
| `phase5/run.py:64` (phase5-selected-state.pt) | `phase5/freeze.json` | §2 🟢 |
| `phase5/calibrate.py:19,22` (p5-calibration-edit.pt) | `phase5/freeze.json` | §2 🟢 |
| `phase2/run.py:31` (nemo-cache) | `phase2/freeze.json` | §2 🟢 |
| `phase4_frv1t/execute.py:43` (frv1t-private-run) | `phase4_frv1t/freeze.json` | §2 🟢 |
| `phase4_frv1t/source.py:6` (frv1t-inspection) | `phase4_frv1t/freeze.json` | §2 🟢 |
| `nemo/__main__.py:14`, `phase3/runtime.py:24`, `phase6/freeze_study.py:15,30` | SHA256SUMS / phase6 & phase4 freezes | §2 🔴 (already human-gated) |

### Deferred to avoid a half-converted reader/writer pair (writer is pinned)
- **`phase4_frv1t/audit.py:18`** reads `/workspace/frv1t-private-run/study/...`,
  written by the pinned `execute.py:43`. Left as a literal (no other `/workspace`
  literal in the file ⇒ file untouched).
- **`phase5/state_audit.py:35,39`** read `/workspace/phase5-selected-state.pt`,
  written by the pinned `phase5/run.py:64`. Left as literals (cache `:16` still done).

### Deferred: Phase 6 in-flight live helper (skip-when-unsure)
- **`phase6/operations/checkpoint_recovery.py:5`** (`/workspace/FindingNemo-frv1t`).
  Tagged 🟢 in §2, but rule 2 says "all `phase6/*`", Phase 6 is mid-run (216/1008),
  and this file loops live until `phase6/results/complete.json` exists. Skipped
  and logged rather than edited during the run.

### Deferred by task rules (unchanged scope)
- **All `assert`→`raise` changes** (§3) — behaviour-changing, untestable here.
- **🟡 `pgrep -f '^/workspace/...'` matcher/launcher pairs** (`phase2/supervise.py:11`,
  `phase2/checkpoint.py:27`) — must fix launcher+matcher together by hand.
- **🟡 `peak_rss_kib`/`max_rss_kib` recording-site renames** (§4) — JSON field
  rename can break downstream readers.
- **`SHA256SUMS` + all `freeze.json` regeneration** — human-gated, after Phase 6 close.
- **Docs prose** (`README.md:177`, `phase4_frv1t/README.md:38`,
  `phase4_frv1t/PROTOCOL.md:106` [itself in the phase4 freeze], `NEXT_STEPS.md:56`) —
  code-only pass; update once env vars are blessed.

---

## 4. Known limitation of this partial conversion

`NEMO_CACHE` is honoured only by the unpinned readers edited above. Pinned
readers of the same cache — e.g. `phase2/run.py:31`, `phase3/runtime.py:24`,
`nemo/__main__.py:14` — still hard-code `/workspace/nemo-cache`. With the var
**unset** everything resolves identically (the intended state); if someone
**sets** `NEMO_CACHE` to a non-default path, the pinned readers will not follow
until they are re-frozen. This is unavoidable without touching pinned files and
is the reason a full cut-over must wait for the re-freeze batch (FIX-PLAN §1.3).

---

## 5. Verification

- **py_compile:** all 14 files compile under `python3` (see below). Bytecode was
  written to a scratchpad via `PYTHONPYCACHEPREFIX` so **no `__pycache__` entered
  the tree** from this work.
- **ruff:** the repo fails ruff at baseline (a broad active rule set — 413 rules
  enabled; the config *source* was not conclusively located — `pyproject.toml
  [tool.ruff]` sets only `line-length=160` + excludes, so the extra selections
  come from a ruff config this pass did not pin down).
  These dense one-liner files already carry I001/C408/F401/PLW1510/SIM115/UP017/
  etc. **`ruff check` does not exit 0 on them and cannot without reformatting**,
  which is out of scope. Verified instead that **each edited file's set of ruff
  codes is byte-identical before and after** (per-file baseline vs after compared;
  all 14 = `SAME`). The transient `F401 os/sys unused` seen between the two edits
  of a file disappears once the paired literal-swap lands.

Environment notes: `python` is absent on PATH; `python3` is **3.14.4** (repo
targets 3.12). The two `__pycache__` dirs present in the tree
(`nemo/`, `collab/experiments/`) hold **`cpython-312`** bytecode and were **not
produced by this session's commands** (this session ran only python3.14, with
bytecode redirected out of the tree via `PYTHONPYCACHEPREFIX`); they carry the
collaborator's 15:37 mtime and are git-ignored.

Process disclosure: four **read-only** `git` commands were run —
`rev-parse --is-inside-work-tree` and `ls-files --error-unmatch` while orienting,
then `check-ignore` and `status --porcelain` **after** the edits to confirm the
stray `__pycache__` dirs stay out of the review diff. No mutating git, no
`add`/`commit`/`push`, no `ruff --fix`, no phase tests.
