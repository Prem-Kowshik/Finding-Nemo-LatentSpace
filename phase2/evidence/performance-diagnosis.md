# Read-only diagnosis of larger-model CPU utilization

Recorded during the healthy Qwen3-4B evaluation. No model, precision, thread setting,
generation setting, workload, or scientific source was changed by this diagnosis.

The approximately 100% process CPU usage is expected from the explicitly frozen
configuration. `models.json` sets `threads: 1` for Qwen3-4B and Phi-4-mini. In
`runtime.py`, the model specification overrides the constructor's default of four,
and `torch.set_num_threads(threads)` applies the result. Thus the shell's
`OMP_NUM_THREADS=4` does not make these models four-thread PyTorch runs. The original
five omit the override and use four threads, consistent with their approximately
380–390% process CPU usage. The quota remains four CPU cores; this is not a lost-core
or GPU-fallback observation.

Retained pre-freeze real-weight measurements:

| Configuration | Calibration | Generation time | Output token IDs | Status |
| --- | --- | ---: | ---: | --- |
| Qwen3-4B native BF16, four threads | Three single prompts, attempt002 | 166.31 s | 90 | Text baseline retained |
| Qwen3-4B native FP16, one thread | Same three single prompts, attempt004 | 150.80 s | 90 | Same texts; exact repeat/sham checks passed |
| Qwen3-4B native FP16, one thread | First paired batch, batch-smoke | 85.00 s | 71 | Exact repeated/sham token checks passed |
| Phi-4-mini native FP16, one thread | First paired batch, batch-smoke | 46.60 s | 52 | Exact repeated/sham token checks passed |

The native single-prompt comparison changes **both dtype and thread count**; it is not
an isolated thread-count experiment. The candidate-selection note cites matrix timing
as motivation for trying FP16/one-thread. A retained full-model native-FP16/four-thread
comparison was not found, so these records do not establish that one thread is globally
optimal or that using four would be faster. More CPU utilization does not itself show
higher decoding throughput.

Dynamic INT8 Linear/four-thread attempt003 was faster on two prompts but changed the
first simple answer into a 96-token censored explanation. That numerical variant was
rejected before freeze; it is not an acceptable interchangeable speed setting for this
canonical study. No faster alternative with unchanged canonical precision and full
repeat/sham validation was established before freeze.

At the 07:44 UTC actual-evaluation checkpoint, Qwen3-4B had 42 rows across 14 complete
paired batches: 1,834.44 generation seconds, 131.03 seconds per batch, 0.779 aggregate
output token IDs/second, 99.8% CPU and 8.22 GiB process RSS. These task prompts differ
from the smoke prompts; output lengths and batch padding affect throughput. The rough
linear remaining-base estimate was 7.35 hours, not a deadline or confidence interval.
Eligibility-dependent controls and the subsequent Phi run remain separate work.

Evidence: `smoke-attempt002/qwen3-4b-2507/{manifest.json,outputs.jsonl}`,
`smoke-attempt003/qwen3-4b-2507/{manifest.json,outputs.jsonl}`,
`smoke-attempt004/qwen3-4b-2507/{manifest.json,outputs.jsonl}`,
`batch-smoke/{qwen3-4b-2507,phi4-mini}/{manifest.json,outputs.jsonl,summary.json}`,
`candidate-selection.md`, `../models.json`, `../runtime.py`, and `current-progress.json`.
