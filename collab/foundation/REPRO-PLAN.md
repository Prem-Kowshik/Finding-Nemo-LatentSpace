# REPRO-PLAN — making FindingNemo runs reproducible

**Status: proposal only. Nothing here is applied.** Every change below is a
precise, file:line edit for a later reviewed step. Line numbers were read from
the tree on 2026-11-22; the phase files are dense one-liners, so each row also
quotes a short anchor so the edit can be relocated if lines drift.

---

## 0. The hash-lock constraint (read first — it governs every edit)

The pipeline is self-verifying by content hash. This is a feature, but it means
*editing a file in place can invalidate already-published results.*

- `nemo/common.py:43-44` hashes **every** `nemo/*.py`:
  `source_hashes()` → `{p: digest(p) for p in (ROOT/"nemo").glob("*.py")}`.
- Those hashes are re-checked and the stage **refuses to proceed** if they
  changed:
  - `nemo/stages.py:28` — `if receipt.get("source_sha256") != source_hashes(): raise ValueError("Analysis source provenance changed; ...")`
  - `nemo/intervention.py:31-33` — `verify_runner` rejects a changed `nemo/runtime.py`, `nemo/metrics.py`, `nemo/corpus.py`.
  - `nemo/intervention.py:67-68` — `collect_records` rejects a changed source hash on resume.
- The phases pin a **freeze.json** of file hashes and assert them before any
  run: `phase3/run.py:34` (`assert digest(Path(p))==h,('Frozen source changed',p)`),
  `phase4_frv1t/execute.py:40`, `phase2/audit.py:12`, `phase5/run.py:19`,
  `phase6/run.py:37`.

**Implication for this plan.** Any edit to `nemo/*.py` (even adding a brand-new
`.py` beside it — the glob picks it up) changes `source_hashes()` and breaks
re-analysis/resume/audit against the stored Phase 1 results. Therefore:

1. Prefer helpers in a **new module outside the hashed glob** (e.g.
   `collab/foundation/` or a new top-level `nemo_tools/` package — *not* inside
   `nemo/`), imported by new entry points.
2. Where a `nemo/*.py` edit is unavoidable, the step must **re-baseline**: re-run
   `python -m nemo run/analyze/intervene` to regenerate manifests, and record a
   written protocol amendment (the project already did this once — README
   "Controls caught a real bug").
3. Several fixes below need **no code edit at all** — only a different CLI flag or
   env var at call time (noted per item).

---

## 1. Seed / determinism injection points

Good news: RNG is **already seeded everywhere**. The reproducibility work here is
to (a) record that these exist, (b) unify the stray hard-coded literals, and
(c) close the one genuine gap (process-level determinism for the phases).

`nemo/common.py:8` defines the master seed: `SEED = 20261031`.

| Site | file:line | anchor |
|---|---|---|
| torch generator seed | `nemo/runtime.py:63`, `phase2/runtime.py:64` | `torch.manual_seed(SEED)` |
| torch deterministic algs | `nemo/runtime.py:64`, `phase2/runtime.py:65` | `torch.use_deterministic_algorithms(True)` |
| greedy decode forced | `nemo/runtime.py:85-99` | `do_sample = False` + effective-config guard |
| probe RNG | `nemo/analysis.py:104,113` | `LogisticRegression(..., random_state=SEED)` |
| random direction | `nemo/analysis.py:161` | `np.random.default_rng(SEED).normal(...)` |
| corpus shuffle | `nemo/corpus.py:49` | `rng = random.Random(SEED)` |
| bootstrap CIs | `nemo/metrics.py:38,110` | `rng = np.random.default_rng(SEED)` |
| phase2 bootstrap/probe/PCA | `phase2/analysis.py:21,52-55,94,98` | `default_rng(SEED)` / `random_state=SEED` |
| phase3 bootstrap/probe | `phase3/analysis.py:23,111` | `default_rng(SEED)` / `random_state=SEED` |
| phase3 control deltas | `phase3/interventions.py:17` | `np.random.default_rng(seed).normal(...)` |
| phase3 torch det. | `phase3/runtime.py:29` | `torch.manual_seed(SEED);torch.use_deterministic_algorithms(True)` |
| phase6 torch/shuffle/randoms | `phase6/run.py:40,88,110` | `torch.manual_seed(SEED)` / `default_rng(SEED)` / `default_rng(SEED+100+i)` |
| phase6 analysis/calibrate | `phase6/analysis.py:13,56`, `phase6/calibrate.py:19`, `phase6/thread_probe.py:15` | `default_rng(SEED+200/+300)` / `default_rng(20261105)` |
| diagnostic script seed | `scripts/corrected_qwen3_smoke.py:13` | `torch.manual_seed(seed)` |

**Gaps / fixes (no behavioural change, just hygiene):**

- **Hard-coded literals diverge from `SEED`.** `phase5/run.py:20` uses
  `torch.manual_seed(20261104)`, `phase5/run.py:73` `Generator().manual_seed(20261105+j)`,
  `phase5/calibrate.py:17` `Generator().manual_seed(20261104)`,
  `phase6/calibrate.py:19` / `phase6/thread_probe.py:15` `default_rng(20261105)`.
  Proposal: lift these to a **named constant per phase** (e.g.
  `PHASE5_SEED = 20261104`) at the top of the module and reference it, so the
  seed is greppable and documented. **Hash-lock note (see §0):** `phase5/run.py`,
  `phase5/calibrate.py`, `phase6/calibrate.py` and `phase6/thread_probe.py` are
  all listed in their own phase `freeze.json`, so editing them changes those
  hashes and requires re-baselining that phase — these are not free edits.
- **Determinism is set for Phase 1/2/3/5 but NOT Phase 6.** Verified by grep:
  `torch.use_deterministic_algorithms(True)` appears only in `nemo/runtime.py:64`,
  `phase2/runtime.py:65` and `phase3/runtime.py:29`. **Phase 5 is covered** — it
  routes inference through `from phase3.runtime import Runner` (`phase5/run.py:7`).
  **Phase 6 is the gap** — it uses its own `phase6/runtime.py` Runner
  (`phase6/run.py:40`), which only calls `torch.manual_seed(SEED)` and never sets
  deterministic algorithms. Nothing anywhere sets `transformers.set_seed(...)`,
  `random.seed(...)`, `PYTHONHASHSEED` or `CUBLAS_WORKSPACE_CONFIG`. Proposal:
  add a single `seed_everything(SEED)` helper (new module, outside `nemo/`)
  called at the top of each `*/run.py` `main()`, and add
  `use_deterministic_algorithms(True)` to `phase6/runtime.py` (a frozen file →
  re-baseline Phase 6). CPU-only greedy runs are already deterministic, so this
  is belt-and-braces.

---

## 2. Hard-coded `/workspace/...` paths → CLI flag or env var

These assume the original cloud sandbox layout and break on any other machine.
NEXT_STEPS names four files; the full inventory in runnable code is below
(evidence/results/log copies excluded — those are frozen audit trail).

**Already parameterised (no edit, just pass the flag):**
- `nemo/__main__.py:14` — `parser.add_argument("--cache", default="/workspace/nemo-cache")`.
  Only the *default* is hard-coded; `python -m nemo run --cache <dir>` already
  works. Proposal: change the default to
  `os.environ.get("NEMO_CACHE", str(ROOT / ".cache" / "nemo"))`.

**Need a flag/env var (snapshot path assembled by hand):**

| file:line | anchor | proposed source |
|---|---|---|
| `phase3/runtime.py:24` | `snapshot=Path('/workspace/nemo-cache')/('models--'+...)` | `NEMO_CACHE` env |
| `phase4_frv1t/prepare.py:10` | `Path('/workspace/nemo-cache')/('models--'+...)` | `NEMO_CACHE` env |
| `phase5/state_audit.py:16` | `Path('/workspace/nemo-cache')/...` | `NEMO_CACHE` env |
| `phase6/freeze_study.py:15` | `Path('/workspace/nemo-cache')/...` | `NEMO_CACHE` env |
| `scripts/generation_config_audit.py:13`, `scripts/validate_delivery.py:13`, `scripts/corrected_qwen3_smoke.py:9`, `scripts/diagnose_qwen3_sham.py:20`, `scripts/smoke.py:13` | `'/workspace/nemo-cache'` | `NEMO_CACHE` env |
| `phase2/run.py:31`, `phase2/smoke.py:13`, `phase2/batch_smoke.py:11`, `phase2/verify_no_capture.py:15` | `PretrainedRunner(spec,'/workspace/nemo-cache',...)` | `NEMO_CACHE` env |

**Artifact/output paths (saved-state files):**

| file:line | anchor | proposed source |
|---|---|---|
| `phase5/run.py:64` | `saved='/workspace/phase5-selected-state.pt'` | `--state-path` / `PHASE5_STATE` env |
| `phase5/calibrate.py:19,22` | `'/workspace/p5-calibration-edit.pt'` | `PHASE5_CAL` env |
| `phase5/state_audit.py:35,39` | `'/workspace/phase5-selected-state.pt'` | `PHASE5_STATE` env |
| `phase4_frv1t/execute.py:43`, `phase4_frv1t/audit.py:18` | `Path('/workspace/frv1t-private-run')` | `FRV1T_PRIVATE` env |
| `phase4_frv1t/source.py:6` | `REPO=Path('/workspace/frv1t-inspection')` | `FRV1T_INSPECTION` env |
| `phase4_frv1t/queue.py:5`, `phase6/operations/checkpoint_recovery.py:5` | `Path('/workspace/FindingNemo...')` | derive from `ROOT` |

**Interpreter paths (hard-coded venv):** `phase6/freeze_study.py:30`,
`phase5/supervise.py:7`, `phase5/finalize_release.py:23` call
`'/workspace/nemo-venv/bin/python'`; `phase2/checkpoint.py:27` and
`phase2/supervise.py:11` `pgrep` for `'^/workspace/nemo-venv/bin/python -m ...'`.
Proposal: use `sys.executable` (and `pgrep` on `sys.executable` for the
supervisors).

**Disk check:** `phase2/progress_snapshot.py:6` reads
`shutil.disk_usage('/workspace')`; point it at `ROOT`.

*(Checked and clean: `cumulative/` and `human-review/` contain no `/workspace`
paths. The `evidence/`, `results/` and `phase*/evidence` trees do, but those are
the frozen audit trail and are left untouched on purpose.)*

---

## 3. `assert` → real exception on safety / runtime paths

`python -O` strips every `assert`. The audit/validate scripts then pass
**vacuously**, and — worse — the live inference guards disappear. Triage:

### Tier A — convert to `raise` (inference & integrity guards that must hold at runtime)

NEXT_STEPS specifically names `phase6/run.py`. The critical ones:

| file:line | anchor | why it matters |
|---|---|---|
| `phase6/run.py:56` | `assert resource.getrusage(...).ru_maxrss<14*1024**2,'Memory ceiling'` | OOM guard (also see §4) |
| `phase6/run.py:135` | `if arm=='zero':assert all(... )== ... ,'Held-out sham failure'` | the zero-nudge must reproduce base tokens — the project's core control |
| `phase6/run.py:136` | `assert {...tensor_sha...}==params,'Unexpected parameter change'` | detects silent weight mutation |
| `phase6/run.py:38,39,42,50,58` | not-complete / calibration-complete / recovery-attempts / recovery-token / inference-budget | fail-closed guards |
| `phase5/run.py:24` | `def budget():assert ... ,'Fixed resource ceiling'` | time + RSS ceiling (§4) |
| `phase5/run.py:26,29,32,66,79,81,83` | `'Unexpected parameter mutation'` / sham-token equality / finite | the Phase 5 safety invariants |
| `phase3/runtime.py:40` | `assert effective.do_sample is False and effective.num_beams==1 ...` | **the greedy-protocol guard** — the exact bug the README says controls caught |
| `phase3/runtime.py:48,49` | `'Last index must be real prompt token...'` / `'Refusing truncation'` | correctness of activation site + no silent truncation |
| `phase3/runtime.py:22-28` | revision/license/dtype + snapshot/digest checks | pin enforcement (see §5) |
| `phase6/runtime.py:44,65-73,86-106,134` | stored-norm / marker / truncation / finite / no-residual-hooks / single-token | intervention-site integrity |
| `phase2/batching.py:35,36` | `set(acts)==set(runner.layers)` / `np.isfinite(arrays).all()` | activation completeness |
| `phase2/run.py:34,37,45` & `phase3/run.py:28,42,48,76,81,85` | resume/token-equality/patch-exactness | no silent result corruption on resume |

**Never-overwrite guards** (fail-closed; must survive `-O`):
`phase3/lock_protocol.py:9-10` (`'Never overwrite a freeze'`, `'...cannot preregister retrospectively'`),
`phase2/corpus.py:61` (`assert not p.exists()`),
`phase6/freeze_study.py:8-9` (`'Freeze already exists'`, `'Study execution already exists'`),
`nemo/runtime.py:156` already uses `mkdir(..., exist_ok=False)` (good — not an assert).

Pattern for each: replace `assert COND, "msg"` with
`if not COND: raise RuntimeError("msg")` (or `ValueError` to match `nemo/`'s
style). Note the §0 hash-lock: `phase3/runtime.py` is under a phase freeze, so
re-baseline that phase after editing.

### Tier B — audit / validation scripts (lower priority, but they lie under `-O`)

`phase2/audit.py`, `phase3/audit.py`, `phase4_frv1t/audit.py`, `phase5/audit.py`,
`phase6/analysis.py`, `scripts/audit_collection.py`, `scripts/validate_delivery.py`,
`scripts/assemble_study.py`, and the `*/report/build.py` number-checks. These are
*all asserts*; under `-O` they become no-ops and an audit "passes" without
checking anything. Minimum fix: **run audits without `-O`** (document it), or
convert the top-level checks to raises. Exclude the test files (`tests/*`,
`*/test_*.py`, `phase6/tests/*`) — asserts are correct there.

---

## 4. Linux-only `ru_maxrss` memory ceiling

`resource.getrusage(RUSAGE_SELF).ru_maxrss` is in **KiB on Linux** but in
**bytes on macOS/BSD**. The code hard-codes a 14-GiB ceiling expressed in KiB,
so on macOS the same numbers mean ~14 MB and the guard trips immediately (or,
for the recording-only sites, logs a number 1024× off).

**Ceiling checks (fail-closed; fix before cross-platform use):**

| file:line | anchor |
|---|---|
| `phase5/run.py:24` | `resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<14*1024*1024` |
| `phase6/run.py:56` | `assert resource.getrusage(...).ru_maxrss<14*1024**2,'Memory ceiling'` |
| `phase6/calibrate.py:32` | `assert resource.getrusage(...).ru_maxrss<14*1024**2` |
| `phase6/thread_probe.py:26` | `peak=...ru_maxrss;assert peak<14*1024**2` |
| `phase4_frv1t/execute.py:83-84` | `peak=...ru_maxrss` … `assert peak<=14*1024*1024,'... 14 GiB RSS ceiling ...'` |

**Recording-only (same unit bug, no guard):** `phase2/run.py:98`,
`phase2/smoke.py:24`, `phase2/batch_smoke.py:21`, `phase3/run.py:92`,
`phase3/smoke.py:39`, `phase3/patch_sanity.py:27`, `phase4_frv1t/prepare.py:13`,
`phase5/run.py:85`, `phase5/calibrate.py:26`, `phase6/run.py:19`,
`phase6/calibrate.py:40`.

**Proposal:** one portable helper in a new module (outside `nemo/`):

```python
import resource, sys
def peak_rss_bytes():
    kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return kib if sys.platform == "darwin" else kib * 1024  # macOS already bytes
```

Then compare against `14 * 1024**3` bytes and record `peak_rss_bytes()`. Keep the
numeric ceiling identical to the frozen runs so the guard's meaning is unchanged.

---

## 5. Enforcing models.json pinned revisions at load time

`models.json` already pins each model to a 40-hex commit (`revision`) and its
`license`. Enforcement at load is **already strong in `nemo/` and uses real
exceptions** — keep it as the template; the phases are weaker.

**Reference implementation (already correct, `nemo/runtime.py`):**
- `:60-61` — `if not re.fullmatch(r"[0-9a-f]{40}", spec["revision"]): raise ValueError("A full pinned revision is required")`
- `:68-70` — `info = HfApi(token=False).model_info(spec["id"], revision=spec["revision"])` then `if info.sha != spec["revision"]: raise ValueError("Resolved revision mismatch")`
- `:71-73` — license cross-check → `raise ValueError("Declared license changed ...")`
- `:74-77` — `snapshot_download(..., revision=spec["revision"])` and `if snapshot.name != info.sha: raise ValueError("Snapshot directory is not resolved commit")`
- `nemo/__main__.py` loads specs via `get_models()` (`nemo/runtime.py:28-29`,
  reading `models.json`), so every Phase 1 run passes through these checks.

**Weaker spots to harden:**
- `phase3/runtime.py:22` — `assert prior['resolved_revision']==spec['revision'] and prior['resolved_license']==spec['license']` — an **assert** (stripped by `-O`; see §3). Convert to `raise`, and add the 40-hex `re.fullmatch` guard before use.
- Phase runtimes that build the snapshot path by hand
  (`phase3/runtime.py:24`, `phase4_frv1t/prepare.py:10`, `phase5/state_audit.py:16`,
  `phase6/freeze_study.py:15`) trust the on-disk `models--…/snapshots/<rev>`
  directory without re-confirming `info.sha`. Proposal: route all phases through
  a **single shared loader** (new module) that reproduces `nemo/runtime.py:60-77`
  exactly, so revision+license+snapshot-name enforcement is identical everywhere.
- Add a cheap preflight assertion that every entry in `models.json` is 40-hex
  (already checked implicitly by `phase6/report/build.py:46`
  `assert all(len(m['revision'])==40 for m in models)` — make it a real check in
  a loader, not a report-time assert).

**Each phase pins its own models — the loader must cover all the sources:**

- Root `models.json` holds only the **5 Phase-1 models**. Later phases pin their
  own: `phase2/models.json`, `phase3/models.json`, `phase4_frv1t/models.json`
  (plural), and `phase5/model.json`, `phase6/model.json` (singular — read at
  `phase5/run.py:20`, `phase6/run.py:40`, `phase6/calibrate.py:11`). The 4B
  models (Phi-4-mini, Qwen3-4B) live in those per-phase files, not in root
  `models.json`.
- The per-phase model configs **are** covered by their phase `freeze.json`
  (`phase3/models.json`, `phase4_frv1t/models.json`, `phase5/model.json`,
  `phase6/model.json` all appear in the freeze key lists). The root `models.json`
  is **not separately hashed**; instead each Phase-1 run **embeds the spec
  verbatim** in its manifest — `nemo/runtime.py:102` `"model": spec` plus
  `:103` `"resolved_revision"` / `"resolved_license"`.
- So the shared loader proposed above must apply the identical 40-hex +
  `info.sha` + license checks to **whichever** file a phase reads, not assume a
  single `models.json`.

No change to any `models.json`/`model.json` is proposed; they are the source of
truth.

---

## 6. Related reproducibility gaps (small, worth bundling)

- **`phase4_frv1t/run.py` does not exist**, but `README.md:174` tells readers to
  run `python -m phase4_frv1t.run`. The real entry points are
  `phase4_frv1t/execute.py` (+ `queue.py`). Fix: add a thin `phase4_frv1t/run.py`
  wrapper **or** correct the doc. Adding the file is safe re: §0 — I read
  `phase4_frv1t/freeze.json`; it enumerates specific files (`execute.py`,
  `corpus.py`, `source.py`, `test_design.py`, `models.json`, …) but **no**
  `run.py`, so a new `run.py` is not hashed and does not break the freeze.
- **Drivers run git themselves.** `python -O`-independent but non-reproducible:
  `phase2/driver.py:18-19`, `phase2/checkpoint.py:34-35`, `phase3/ops.py:19-20`,
  `phase3/finalize.py:30-31`, `phase4_frv1t/execute.py:32-33`,
  `phase4_frv1t/queue.py:22-23`, `phase5/run.py:16`, `phase5/supervise.py:9`,
  `phase5/finalize_release.py:12-13`, `phase6/run.py:24-28`,
  `phase6/operations/checkpoint_recovery.py:24` all `git add/commit/push`.
  Proposal: gate every commit/push behind a `--publish` flag (default off) or an
  env var, so a reproduction run never mutates git history or hits the network.
- **`tests/test_analysis.py:58-64`** asserts `torch.cuda.is_available() is False`
  and `transformers == "4.51.3"`. Keep the test, but mark it environment-specific
  (`@pytest.mark.env`) so it can be deselected off the pinned box; the runner in
  this folder already exposes `SKIP_ENV_SPECIFIC=1` for exactly this.

---

### Order of work (lowest risk first)

1. §2 call-time flags/env that need **no** code edit (`--cache`), and §3 Tier-B
   "run audits without `-O`" — zero source change.
2. New helper module(s) outside `nemo/` for §1 `seed_everything`, §4 portable
   RSS, §5 shared loader — additive, no hash-lock impact.
3. §3 Tier-A assert→raise and §5 phase hardening — **requires per-phase
   re-baseline** (see §0); do one phase at a time, re-run, amend protocol.
