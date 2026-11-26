# Phase 2 reproduction

Start from the protocol-freeze commit on `phase2/semantic-heldout-study` in a fresh
checkout of the FindingNemo repository, separate from the completed study checkout.
That commit predates evaluation outputs. Preserve the completed checkout and all its
Phase 1/2 evidence; do not delete its results to force a rerun.
Use the exact Python package lock recorded in requirements.freeze.txt. The selected
runtime uses PyTorch CPU and native Transformers classes; no remote model Python code
is executed. No paid endpoint, new credentials, or network-policy modifications.

```sh
cd /workspace/FindingNemo
export HF_HOME=/workspace/nemo-hf
export HF_XET_CACHE=/workspace/nemo-xet
export OMP_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=1
/workspace/nemo-venv/bin/python -m pytest -q tests phase2/tests.py
for model in smollm2-135m smollm2-360m qwen25-05b qwen3-06b tinyllama-11b qwen3-4b-2507 phi4-mini
do
  /workspace/nemo-venv/bin/python -m phase2.run "$model" || exit 1
done
```

Use the path of the fresh checkout in place of the example working directory. Each
model runs in a separate process, matching the canonical execution and keeping its
process peak-memory measurement distinct. The study's `phase2.driver` performed this
sequence plus authorized Git checkpoints; reproductions need not invoke its push
operations. Reporting/audit helpers subsequently evolved on the Phase 2 branch; use
the final versions for presentation, while retaining the 14 frozen scientific files.

Model snapshots download into `/workspace/nemo-cache`; weights are never committed.
The environment must permit the official Hugging Face/CDN destinations. If a new
policy denial occurs, stop that access and request the supported policy workflow.
Do not route around the proxy or use mirrors. Cache paths merely avoid read-only
home defaults and do not change network policy.

Optional model arguments run a subset or resume an interrupted model. The runner
checks the frozen hashes before starting. It never duplicates completed IDs, checks
activation and corpus hashes on resume, and preserves failures in a journal.
Do not manually delete results to rerun. Use a separate study namespace for replication.

Before evaluation, smoke.py uses three separate calibration prompts plus a repeated
no-intervention generation and a zero-sham generation. Failed or interrupted attempts
are retained under phase2/evidence. Evaluation budget and corpus are frozen before
any evaluation generation. Corpus creation is `python -m phase2.corpus` in a fresh
namespace; it intentionally refuses to overwrite the committed corpus.

Every model records exact checkpoint and tokenizer files, runtime versions, dtype,
quantization where applicable, effective generation settings, token IDs, output text,
finish reason, timing and activation checksums. Human worksheets are intentionally
unfilled. Computational completion is not human validation.
