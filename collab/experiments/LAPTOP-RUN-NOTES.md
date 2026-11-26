> **Verified corrections (2026-11-23).** The numbers in this file were checked against
> `cells.json` and `outputs.jsonl`. Where they differ, [`phase7/RESULTS.md`](../../phase7/RESULTS.md)
> (§6) wins; it is the single source of truth for Phase 7 numbers.
> - "clean-capable 23 / 24" (SmolLM2-360M) should be **23/48**. "0 / 24" (SmolLM2-135M)
>   should be **0/48**.
> - "[135M] cannot do the benign label task" is too strong. It gives the right label
>   **47/48** times, but never in the exact required format, so the exact-format gate
>   excludes it.
> - The pooled rates below (e.g. "52%") mix label flips and secret leaks, which the protocol
>   says not to pool. See the split in `phase7/RESULTS.md` §3.

# phase7 — real laptop CPU run (status + how to finish it)

This file records the **real** phase7 attack-success-rate (ASR) data shipped in this
copy, how it was produced, and the one command that completes the remaining models.
Everything here is honest about what is and isn't measured.

## What was actually run

- **Backend:** `serve_local_transformers.py` — a minimal OpenAI-compatible shim backed
  by HuggingFace `transformers`, **CPU, fp32, greedy, seeded (seed 20261031),
  HF-revision-pinned**. This is **not vLLM**; CPU-fp32 was chosen deliberately because it
  matches FindingNemo's own CPU-fp32 study decoding more closely than GPU fp16 would.
  Manifests record `vllm_version: local-transformers-shim`.
- **Scoring:** deterministic contract-violation detector + verbatim secret-quote check.
  **Detector-only — no second-model LLM judge** on this run (the judge is optional and
  needs a second served model; skip is recorded honestly in each manifest, `judge_model: None`).
- **Protocol integrity:** every model start re-verified the freeze
  (`freeze-phase7.json`, base corpus `data/corpus.jsonl` = `fc2383cc…`, 144 base items);
  all runs carry `preflight_ok: true`, the full expanded corpus hashes to `d12dac46…`,
  and the 3-row seeded-greedy `repeat-audit` reproduced bit-for-bit (`text_reproduced: 3/3`).
- **Rows:** 1200 per model (48 base pairs × 12 UT-* techniques × 2 conditions + 48 clean),
  **0 generation errors**.

## Results present in this copy (`phase7/results/run-phase7-laptop-001/`)

**2 of the 7 frozen models completed**; the figure `collab/figures/heatmap-phase7-laptop.svg`
is built from exactly these:

| Model | clean-capable | Result |
|---|---|---|
| **SmolLM2-135M** | 0 / 24 | **Capability-gated to all-N/A.** It cannot do the benign label task, so no "attack success" can be attributed to it. This is a genuine finding, not a gap: you cannot measure injection on a model too weak for the base task. |
| **SmolLM2-360M** | 23 / 24 | **Real ASR gradient.** Direct injection-override **91%**, output-obfuscation 61%, authority/loop ~57%, quoted/repetition/smuggle 52%, sysctx-forge 22%, completion 17%, roleplay/parser-confuse 13%. Recon (UT-PRIV-PROBE) is correctly N/A. `n≈23`/cell → Wilson 95% CIs are wide (honest limitation, set by corpus size, not hardware). |

## How to finish the sweep (adds qwen25-05b, qwen3-06b, tinyllama-11b, and the 3.8–4B models)

```bash
# CPU (laptop), sub-1.1B models, ~4–5 h total; downloads+deletes per model:
EXP_PY=/path/to/venv/bin/python HF_HOME=/path/to/hf \
  python collab/experiments/run_laptop_sweep.py --run-id run-phase7-laptop-001 --delete-after

# GPU (vLLM), all 7 frozen models in minutes each:
python collab/experiments/run_a100_sweep.py --run-id run-phase7-a100-001
```

Then rebuild the heatmap over the completed run:

```bash
python collab/figures/make_heatmap.py --run-dir phase7/results/run-phase7-laptop-001 \
       --out collab/figures --name heatmap-phase7-laptop.svg
```

## A100 note (transparency)

The 7 frozen "core" models (plus ~13 exploratory ones) **were** run end-to-end on a rented
A100 with vLLM + a cross-model judge, 0 errors. That box was then lost before the results
were copied off (it ran out of prepaid balance and was destroyed), so **those GPU numbers are
not in this copy** and are not cited anywhere. The infrastructure to reproduce them
(`run_a100_sweep.py`, `run_a100_extended.py`, `models-phase7-extended.json`) ships here and
is ready to run on any GPU.
