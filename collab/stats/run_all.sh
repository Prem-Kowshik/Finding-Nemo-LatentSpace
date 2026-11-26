#!/usr/bin/env bash
# Reproduce the whole FindingNemo statistics-strengthening pass (NEXT_STEPS B).
# CPU-only, no model runs, read-only on the author's data. Writes CSVs + report
# ONLY under collab/stats/. Order matters: s5 reads s1's CSV; s2 reads s1+s4.
#
# Usage:  bash collab/stats/run_all.sh [python]
# Pass a CPU analysis venv python as $1 (create your own from
# requirements-resolved.txt: numpy/scipy/scikit-learn/pandas/statsmodels).
# Defaults to python3 on PATH, which must have those packages installed.
set -euo pipefail

PY="${1:-python3}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
cd "$ROOT"

echo "# interpreter: $PY"
"$PY" -c "import numpy,scipy,sklearn,pandas,statsmodels; print('# numpy',numpy.__version__,'scipy',scipy.__version__,'sklearn',sklearn.__version__,'pandas',pandas.__version__,'statsmodels',statsmodels.__version__)"

for step in \
  s1_paired_tests.py \
  s4_probe_selectivity.py \
  s7_phase23_stressflag.py \
  s3_random_directions.py \
  s6_wilson.py \
  s5_mde.py \
  s2_multiple_comparisons.py
do
  echo "=================================================================="
  echo "## running collab/stats/$step"
  echo "=================================================================="
  "$PY" -B "collab/stats/$step"
done

echo "## all steps complete. Tables + STATS-REPORT.md are in collab/stats/."
