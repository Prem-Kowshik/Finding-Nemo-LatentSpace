#!/usr/bin/env bash
# =====================================================================
# FindingNemo - one command to run every test suite (wired into the root Makefile:
# `make test` / `make test-full` call this; needs the torch `experiments` extra)
# ---------------------------------------------------------------------
# Discovers and runs, from the repository root:
#   * the pytest unit tests in  tests/
#   * the per-phase pytest files (phase2/tests.py, phase3/*, phase4_frv1t/*,
#     phase5/*) that do not all match the default test_*.py pattern
#   * the per-phase unittest suite phase6/tests/ (unittest.TestCase), run the
#     same way phase6/freeze_study.py runs it: `unittest discover`
#
# Design choices:
#   * ONE process per suite. phase5/test_design.py and phase6/tests/test_design.py
#     have no __init__.py and both import as the top-level module "test_design",
#     so a single combined pytest run would raise an import-file-mismatch.
#   * Does NOT stop at the first failing suite; it runs them all and exits
#     non-zero if any failed, listing which.
#
# Usage (from anywhere):
#   collab/foundation/run_all_tests.sh
# Env knobs:
#   PYTHON=/path/to/python      choose the interpreter (default: python3)
#   SKIP_ENV_SPECIFIC=1         deselect the no-CUDA / transformers==4.51.3
#                               check in tests/test_analysis.py
# =====================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${ROOT}"

PY="${PYTHON:-python3}"

if [[ ! -d nemo || ! -d tests ]]; then
	echo "ERROR: expected a FindingNemo checkout with ${ROOT}/nemo and ${ROOT}/tests" >&2
	exit 2
fi
if ! command -v "${PY}" >/dev/null 2>&1; then
	echo "ERROR: python interpreter '${PY}' not found (set PYTHON=...)" >&2
	exit 2
fi

# Deterministic, offline, single-threaded math. Mirrors the recorded test
# commands in phase2/phase3 evidence; HF_HUB_OFFLINE blocks accidental network
# access during import/collection.
export HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-1}"
export PYTHONDONTWRITEBYTECODE=1

echo "== FindingNemo test runner =="
echo "repo root : ${ROOT}"
echo "python    : ${PY} ($("${PY}" --version 2>&1))"
echo
echo "NOTE: collection imports torch + transformers (phase2/tests.py, phase6/tests,"
echo "      tests/test_analysis.py, tests/test_generation_defaults.py). Install the"
echo "      'experiments' extra, not just 'dev', or those suites will error on import."
echo

# ---- discover suites -------------------------------------------------
pytest_candidates=(
	"tests"
	"phase2/tests.py"
	"phase3/test_scoring.py"
	"phase3/test_design.py"
	"phase4_frv1t/test_design.py"
	"phase5/test_design.py"
)
unittest_candidates=(
	"phase6/tests"
)

pytest_suites=()
for c in "${pytest_candidates[@]}"; do
	if [[ -e "${c}" ]]; then
		pytest_suites+=("${c}")
		echo "found pytest suite   : ${c}"
	else
		echo "MISSING (skipped)    : ${c}" >&2
	fi
done
unittest_suites=()
for d in "${unittest_candidates[@]}"; do
	if [[ -d "${d}" ]]; then
		unittest_suites+=("${d}")
		echo "found unittest suite : ${d}"
	else
		echo "MISSING (skipped)    : ${d}" >&2
	fi
done
echo

# Opt-in deselect of the environment-specific check (no CUDA + exact
# transformers version) in tests/test_analysis.py.
deselect=()
if [[ "${SKIP_ENV_SPECIFIC:-0}" == "1" ]]; then
	deselect=(--deselect "tests/test_analysis.py::test_runtime_packages_installed_and_supported")
fi

# ---- run each suite in its own process -------------------------------
failures=()

run_suite() {
	# $1 = label, remaining args = command. Called inside `if !` so that
	# `set -e` does not abort the script on a failing suite.
	local label="$1"
	shift
	echo "----- ${label} -----"
	"$@"
}

for s in "${pytest_suites[@]}"; do
	if ! run_suite "pytest ${s}" "${PY}" -m pytest "${deselect[@]}" "${s}"; then
		failures+=("pytest:${s}")
	fi
	echo
done

for d in "${unittest_suites[@]}"; do
	# No -t: match phase6/freeze_study.py's own call exactly. With a start dir
	# that has no __init__.py, passing a different top-level dir makes unittest
	# demand phase6/tests be an importable package and discovery fails.
	if ! run_suite "unittest ${d}" "${PY}" -m unittest discover -s "${d}" -v; then
		failures+=("unittest:${d}")
	fi
	echo
done

# ---- summary ---------------------------------------------------------
echo "== summary =="
echo "pytest suites   : ${#pytest_suites[@]}"
echo "unittest suites : ${#unittest_suites[@]}"
if [[ ${#failures[@]} -gt 0 ]]; then
	echo "FAILED suites   : ${failures[*]}" >&2
	exit 1
fi
echo "all suites passed"
