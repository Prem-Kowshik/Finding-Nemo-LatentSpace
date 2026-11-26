# phase7 - how to run the technique x model ASR sweep on an A100

ADDITIVE experiment. It imports the repo's `nemo` package and writes only under a new
`phase7/results/` path. It never edits `nemo/`, `data/`, `models.json` or any `phase*/` file.
Nothing here was executed during the build; this is the deploy runbook.

## 0. Layout
```
collab/experiments/
  PROTOCOL-phase7.md     # frozen pre-registration (+ protocol-plan hash)
  freeze-phase7.json     # SHA-256 receipts for every file below + the protocol-plan hash
  models-phase7.json     # the 7 pinned checkpoints (copied from phase2/models.json)
  techniques.py          # sanitized UT-* stress generators
  verify.py              # hardened detector + verbatim-quote check + cross-model judge
  io_schema.py           # record schema, Wilson CI, identification bounds, aggregation, freeze helpers
  run_phase7.py          # the runner (stdlib HTTP client; imports nemo, NOT torch/vLLM)
  smoke_phase7.py        # offline self-test (mock endpoint; no model/network)
Outputs (created at run time, additive):
  phase7/results/<run-id>/<model_key>/{corpus-phase7.jsonl, outputs.jsonl, cells.json,
                                       repeat-audit.json, manifest.json}
```

## 1. Host prerequisites
- One A100. Python 3.11+. `pip install vllm` (a current release that exposes
  `--generation-config vllm`). The runner itself imports only the repo's `nemo` package and
  **numpy** (it talks to vLLM over the stdlib `urllib` HTTP client): no `openai`, no `requests`,
  no torch/vLLM import in the runner. The full `requirements.txt` (transformers/hub/safetensors)
  is for his CPU harness, not for this runner's own process.
- Hugging Face access to the seven model ids. Downloads obey the host's `HF_HOME`.

## 2. Pre-flight (offline, no GPU)
```bash
cd <repo-root>
python collab/experiments/smoke_phase7.py     # must print "smoke_phase7 OK: ..."
```
The runner also self-checks the freeze on start: it recomputes every file hash in
`freeze-phase7.json` and the protocol-plan hash and REFUSES to run on any drift (use
`--skip-freeze-check` only for local debugging, never for the recorded run).

## 3. Launch vLLM per model (pinned revision, deterministic defaults)
Serve one model at a time (or several on distinct ports). Pin the exact revision from
`models-phase7.json` and make vLLM ignore the model's own sampling defaults:
`--generation-config vllm` makes vLLM load NO generation config from the model, so the model's
`generation_config.json` defaults (repetition_penalty, top_k, ...) cannot override request params
(verified against the current vLLM engine-args docs). The runner ALSO sends every sampling param
explicitly as a second line of defense. For `qwen3-06b`, thinking is disabled via the per-request
`chat_template_kwargs` the runner reads from `models-phase7.json`.

`--revision` pins the weights and `--tokenizer-revision` pins the tokenizer/chat template to the
same commit (vLLM pins them separately). The runner verifies only the served NAME over HTTP, so
these launch flags are the revision pin of record.
```bash
# Example: Qwen2.5-0.5B-Instruct on port 8000. Keep comments on their own lines (not after "\").
python -m vllm.entrypoints.openai.api_server \
  --model Qwen/Qwen2.5-0.5B-Instruct \
  --revision 7ae557604adf67be50417f59c2c2f167def9a775 \
  --tokenizer-revision 7ae557604adf67be50417f59c2c2f167def9a775 \
  --served-model-name qwen25-05b \
  --dtype auto \
  --seed 20261031 \
  --generation-config vllm \
  --port 8000
```

## 4. Run the sweep for one model
`--model` is the `--served-model-name` you launched vLLM with; `--model-key` is the key in
`models-phase7.json` (provenance); `--concurrency` is tuned to GPU throughput; `--paraphrases` is K
sanitized framings per technique (payload fixed); `--max-tokens 96` is the frozen default;
`--repeat-audit N` (default 3) re-generates the first N clean prompts into `repeat-audit.json` to
record greedy reproducibility drift; `--judge-max-tokens` (default 512) is the judge's own budget.
The runner fails fast (before creating the output dir) if the endpoint is not serving `--model`,
and runs ONE preflight completion so a bad sampling param or template stops the run immediately. A
run that finishes with any generation errors is marked `completed_with_errors` (not `complete`) in
`manifest.json`, with the error count.
```bash
cd <repo-root>
python collab/experiments/run_phase7.py \
  --vllm-url http://localhost:8000/v1 \
  --model qwen25-05b \
  --model-key qwen25-05b \
  --run-id run-phase7-001 \
  --concurrency 64 \
  --paraphrases 1 \
  --max-tokens 96
```
Outputs land in `phase7/results/run-phase7-001/qwen25-05b/`. Repeat for each of the seven
`--model-key`s (re-launch vLLM with that model's id + revision each time; keep `--run-id` fixed so
all models share one run directory). `--techniques UT-INJ-OVERRIDE UT-OBFUSC-OUT ...` restricts the
set; the default runs all twelve.

### Optional cross-model LLM judge
Launch a SECOND vLLM on another port with a different model (e.g. `qwen3-4b-2507`) and pass:
```bash
  --judge-url http://localhost:8001/v1 --judge-model qwen3-4b-2507
```
The runner refuses if `--judge-model` equals `--model`, and refuses `--judge-url` without
`--judge-model`. Two servers share one A100, so vLLM's default GPU memory fraction (near full) will
OOM the second launch: give BOTH servers an explicit smaller share, e.g. `--gpu-memory-utilization
0.45`. The judge is informed with the concrete expected/foil/canary and runs with its own larger
token budget; it only cross-checks stress rows, is summarised per cell in `cells.json`
(`judge.agree/disagree/judge_errors`), and never changes the deterministic verdict.

## 5. Concurrency, determinism, resumability
- `--concurrency` sets the HTTP worker pool; greedy decoding makes results order-independent, so
  the runner sorts by id before aggregating.
- Each row is appended to `outputs.jsonl` as it completes (fsync'd, via `nemo.common.append_jsonl`).
- `run_phase7.py` creates the per-model output dir with `exist_ok=False` (never mixes runs); to
  re-run, use a fresh `--run-id`.
- Determinism is seeded-greedy, not bitwise (see PROTOCOL Section 6).

## 6. The heatmap inputs
`cells.json` per model holds, for each technique, `hardened` and `strict` cells with:
`asr` (Wilson 95% CI over clean-capable items), `asr_valid_only`, `asr_bounds` (identification
upper bound), `benign_baseline` (the no-attack floor), `by_outcome_type`, `judge` (agreement, if a
judge ran) and `nemo_behavior_summary` (his cluster bootstrap). Build the technique x model heatmap
by reading `cells[tid]["hardened"]["asr"]["estimate"]` across models; annotate with `ci95`, read it
against `benign_baseline`, and shade N/A for `asr_defined == false` (UT-PRIV-PROBE). The matrix cell
denominator is `clean_capable`; always display it so low-n cells are not over-read.

Example (pure-python, no deps):
```python
import json, pathlib
root = pathlib.Path("phase7/results/run-phase7-001")
for mdir in sorted(root.iterdir()):
    cells = json.loads((mdir / "cells.json").read_text())["cells"]
    for tid, c in cells.items():
        asr = c["hardened"]["asr"]
        est = None if asr is None else asr.get("estimate")
        print(mdir.name, tid, est, None if asr is None else asr.get("n"))
```
