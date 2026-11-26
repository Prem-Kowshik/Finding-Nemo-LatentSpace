# Execution and reproduction

The approved restricted proxy policy was verified before downloads. Only public
pinned Hugging Face weights and the existing GitHub repository were used, through
the inherited proxy with TLS verification. No paid API, GPU, new account, secret,
or alternate mirror was used. The initial remote main was
047586b328c764c702980918c67761241aa25f22. The managed local branch is `work`;
publication uses `git push origin HEAD:main`, without force.

## What actually ran

1. 54 engineering tests and a separate real SmolLM2 primary-color smoke check.
2. The original `python -m nemo run --out results/run-001 --cache
   /workspace/nemo-cache --threads 4 --max-new-tokens 32 --intervene` under the
   original source at 047586b. It stopped on Qwen3's first sham mismatch.
3. TinyLlama ran independently with the same arguments plus `--model tinyllama-11b`.
4. The existing Qwen3 resume guard refused the invalid saved sham, generating
   nothing. A separate fresh-load diagnostic made 29 replay/smoke generations.
5. The effective-config audit identified Qwen3's restored sampling default and
   verified the other four greedy configurations. The correction passed 56 tests
   and three separate Qwen3 smoke generations across different seeds.
6. The entire Qwen3 experiment was rerun in `results/run-002` with the identical
   frozen corpus, budget and analysis protocol under corrected source at 8ee9094.
7. `scripts/assemble_study.py` copied four unaffected runs plus corrected Qwen3
   byte-for-byte into `results/study-001`, with hashes and source roots in the index.

The original Qwen3 144 sampled outputs and failed sham remain unchanged and
superseded. They are not counted as primary observations or a sixth model.
The original prospective protocol is reports/2026-10-31.md; the technical
amendment is protocol-amendment.md and the full diagnosis is
../../reports/reproducibility.md. No primary labels, prompt strings, split groups,
32-token budget, fitting rule or intervention dose changed.

## Audit the delivered artifacts

```bash
cd /workspace/FindingNemo
source /workspace/nemo-venv/bin/activate
export PYTHONPATH=.
export MPLCONFIGDIR=/workspace/nemo-mpl
python scripts/audit_collection.py --require-five --require-computational
python scripts/audit_collection.py --require-study  # expected exit 2: human review
python scripts/validate_delivery.py                 # local cache/file/token audit
python -m pytest -q tests                           # 56 passed
python -m pip check
```

The collection audit executes each run's original hash-bound source version.
The old snapshot is versioned under evidence/source-snapshots/047586b; it is
required to validate old receipts without changing their provenance. Completed
human reviews belong in the selected per-model directories and must match their
raw output hashes; pending templates are in results/human-review-worksheets.
AI-assisted sample inspection is explicitly not human review.

## Fresh reproduction with corrected code

Install the exact CPU dependencies from README.md and use a new directory:

```bash
python -m nemo run --out results/reproduction-001 --cache /workspace/nemo-cache \
  --threads 4 --max-new-tokens 32 --intervene
python -m nemo.audit --runs results/reproduction-001 --require-five
python -m nemo.audit --runs results/reproduction-001 --require-study
```

The final command still requires actual human review. No model weights are in
git; manifests provide pinned revisions and SHA-256 for all 53 downloaded files.
Weights remain under /workspace/nemo-cache. For the delivered collection, rebuild
only derived reporting with `python scripts/lexical_sensitivity.py`, then
`python scripts/report.py`; these do not change primary rows or fit new probes.
Do not rerun report builders over completed human-review edits without preserving
those edits: the builders regenerate only the separate pending worksheets.
