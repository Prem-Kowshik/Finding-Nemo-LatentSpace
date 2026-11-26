.RECIPEPREFIX := >
PY ?= python3
.PHONY: help install install-analysis install-exp test test-full test-light reproduce clean
help:
> @echo "make install          - editable install (import + analyze + unit tests; NO torch) -> .[core,dev]"
> @echo "make install-analysis - + stats/figures/human-review deps (pandas/statsmodels; NO torch) -> .[core,analysis,dev]"
> @echo "make install-exp      - + experiments extra (torch/transformers for model runs) -> .[core,experiments]"
> @echo "make test-light       - no-torch collab self-tests (human-review kappa + phase7 smoke); needs 'make install-analysis'"
> @echo "make test / test-full - full suite (pytest + phase6 unittest), no bytecode; needs 'make install-exp'"
> @echo "make clean            - remove __pycache__ and .ruff_cache"
install:
> $(PY) -m pip install -e ".[core,dev]"
install-analysis:
> $(PY) -m pip install -e ".[core,analysis,dev]"
install-exp:
> $(PY) -m pip install -e ".[core,experiments]"
# Full suite: collection imports torch + transformers (phase2/tests.py, phase6/tests,
# tests/test_analysis.py). It REQUIRES `make install-exp` -- the plain `make install`
# ([core,dev]) has no torch and these suites ImportError. PY is forwarded as PYTHON=
# because run_all_tests.sh reads $PYTHON, not $PY (so `make test PY=...` now takes effect).
test test-full reproduce:
> PYTHONDONTWRITEBYTECODE=1 PYTHON=$(PY) bash collab/foundation/run_all_tests.sh
# Light suite: the no-torch collab deliverables only (no pytest, writes nothing outside
# a tempdir). It REQUIRES `make install-analysis` -- the human-review self-test imports
# numpy/scikit-learn/statsmodels, and the phase7 smoke imports numpy.
test-light:
> PYTHONDONTWRITEBYTECODE=1 $(PY) collab/human-review/selftest_agreement.py
> PYTHONDONTWRITEBYTECODE=1 $(PY) collab/experiments/smoke_phase7.py
clean:
> find . -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
> rm -rf .ruff_cache
