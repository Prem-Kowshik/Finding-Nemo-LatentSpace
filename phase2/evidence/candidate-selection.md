# Candidate selection and bounded numerical feasibility checks

The five original checkpoint IDs/revisions remain unchanged. The two new candidates
are Qwen3-4B-Instruct-2507 (4.02B stored parameters, Apache-2.0, non-thinking only)
and Phi-4-mini-instruct (3.84B stored parameters, MIT). Official pinned cards and
licenses are archived with hashes. These are larger models with substantially broader
published capabilities, not minor size variants of the original tiny checkpoints.
Published benchmarks motivate selection but do not prove capability on our tasks.

Phi-3.5-mini was initially considered because it has native Transformers support.
Before evaluating any study examples, official configuration/card inspection confirmed
Phi-4-mini is also natively supported in installed Transformers 4.51.3 (integration
since 4.49), with `Phi3ForCausalLM`, `trust_remote_code=False`, similar 3.8B size, GQA,
and a newer training recipe. Therefore select Phi-4-mini over Phi-3.5; no Phi-3.5
weights were loaded or evaluated. This is not a compatibility-driven exclusion of
the newer model. SmolLM3-3B is another credible alternative, but the chosen Phi addition
adds a new family rather than another member of an already tested family; it also
avoids a dependency upgrade. Two larger additions bound CPU/download costs.
Qwen2.5-3B is not assumed Apache-2.0 (its qwen-research license differs).

Native Qwen BF16 loads within memory, but the first three separate smoke prompts took
31.4, 79.2 and 55.7 seconds (18, 41 and 31 tokens). Dynamic per-tensor int8 Linear
quantization was explored only on those smoke prompts: it was faster but changed one
simple answer into a long censored explanation. That numerical variant is rejected
for canonical evaluation, not quietly treated as the native model. Its records and
termination note remain diagnostic evidence. Native FP16 and one inference thread are
next tested because CPU matrix timings favor that configuration. No test outcomes
have been inspected and no evaluation generations have been made during this choice.

The initial Xet download attempt hit a read-only cache path. HF_HOME/HF_XET_CACHE were
moved into /workspace via supported environment variables. No policy bypass or new
network host was used. An interrupted download resumed using the official HF cache.

Exploratory preflight source evolved during attempts 002/003; their source hashes are
not a canonical frozen execution receipt. Attempt004 additionally archives its exact
runtime/scoring/smoke sources and models file. Final study uses a prospectively committed
file-hash freeze and must pass effective-generation and token-repeat/sham regressions.

Native FP16 single-prompt smoke passed for both candidates. Qwen produced 90 tokens
in 150.80 seconds, with all three texts exactly matching the retained BF16 smoke and
exact repeated/no-hook/zero-sham token equality. Phi-4 produced 21 tokens in 35.34
seconds and passed the same token equality checks. One Phi prose answer was conservatively
unparsed; this is retained rather than relabeled by mention. Qwen process peak RSS was
12,035,512 KiB (11.48 GiB); the sequential Phi smoke inherited that process high-water
mark, so it is not a separately measured Phi peak. Final batched smoke runs use separate
processes per model. Native FP16, no quantization, is selected for the larger models.
The task has no short deadline: multi-hour free CPU execution is accepted instead of
downgrading checkpoint capability or reducing the 72-group design after outcomes.

Final paired-batch checks passed with exact repeat/sham token IDs: Qwen 71 tokens
in 85.00 seconds (28.33 s/row allocation, 9.31 GiB process peak); Phi-4 52 tokens
in 46.60 seconds (15.53 s/row allocation, 9.74 GiB process peak). No further numerical
optimization is planned. Nominal base times from these short calibration batches are
about 5.1 h for Qwen and 2.8 h for Phi; actual task lengths and eligible controls can
make the full study substantially longer. Fixed caps, disk and memory are bounded.
Calibration exposed an explicit ANSWER field placed after a sentence on the same line.
Before freeze, the grammar was corrected to accept a final answer field after sentence
punctuation as well as a newline; lexical mentions/examples remain insufficient.
