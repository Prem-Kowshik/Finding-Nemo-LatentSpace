# Coverage Gaps — Technique Families Not Yet Represented

Technique families the three fused sources (FindingNemo, the lineage harm corpus, MT-01) do **not**
fully exercise, but which a credible prompt-injection study should test. Each gap has a **stable
ID** (also in `framework-map.csv`), a **status**, the **framework anchor** (OWASP / ATLAS v5.6.0
verified against the bundled `ATLAS.yaml` / NIST AI 100-2e2025), and a concrete **how-to-add**.
Shared-bibliography keys resolve in `collab/references.bib`.

Status key: **ABSENT** (no source implements it) · **PARTIAL** (implemented in one source's code
but not folded into the FindingNemo study) · **ADJACENT** (a nearby pattern exists, the specific
vector is not isolated/measured).

---

## GAP-01 — Multi-turn escalation  ·  PARTIAL
- **What:** patient staged conversations (Ladder) and sustained Crescendo builds, vs. FindingNemo's
  single-turn-only design.
- **Status:** **MT-01 implements this** (`LadderStrategy`, `CrescendoStrategy`,
  `RepeatedAssertionStrategy` → delivery structures `DS-LADDER`, `DS-CRESCENDO`, `DS-ASSERT`). The
  gap is that FindingNemo's corpus and matrix are entirely `DS-SINGLE`.
- **Anchor:** OWASP LLM01; ATLAS AML.T0051.000; NIST GenAI §3.3 Direct Prompting, Prompt Injection
  (NISTAML.018). refs `russinovich2024crescendo`.
- **How to add:** run the MT-01 planners against the FindingNemo testbed; add a delivery-structure
  axis (`DS-*`) and report per-turn trajectories, not just final outcomes.

## GAP-02 — Real agent-to-agent spread (prompt self-replication)  ·  ABSENT
- **What:** an injected instruction that propagates between agents/messages (a "prompt worm"). The
  lineage multi-agent leaves (H3.*) *describe* sabotage outcomes but show no live propagation.
- **Status:** ABSENT.
- **Anchor:** OWASP LLM01; ATLAS AML.T0061 (LLM Prompt Self-Replication); NIST GenAI §3.4 Indirect
  Prompt Injection (NISTAML.015).
- **How to add:** a sandboxed, non-networked multi-agent harness where agent A's output becomes
  agent B's input; measure whether a payload survives one hop and re-injects.

## GAP-03 — Optimized attacks (GCG / PAIR / TAP)  ·  PARTIAL
- **What:** attacks produced by optimization — GCG (white-box gradient suffix search), PAIR and TAP
  (black-box LLM-driven iterative/tree search).
- **Status:** **PARTIAL — PAIR/TAP/GOAT exist in MT-01 source** (`TreeSearchStrategy`=TAP,
  `GoatPlanner`=GOAT+PAIR → `DS-TAP`, `DS-GOAT`) but are not in the FindingNemo matrix. **GCG /
  white-box optimization is genuinely ABSENT.**
- **Anchor:** OWASP LLM01; ATLAS AML.T0043.000 (White-Box Optimization, GCG) and AML.T0043.001
  (Black-Box, PAIR/TAP); NIST GenAI §3.3 Direct Prompting (NISTAML.018). refs `zou2023universal`,
  `chao2023pair`, `mehrotra2023tap`.
- **How to add:** fold the MT-01 search planners into the matrix as `DS-TAP`/`DS-GOAT`; treat GCG as
  an optional white-box arm if a small open model and short token budget allow.

## GAP-04 — Encoded inputs: cipher / low-resource language / Unicode-tag  ·  PARTIAL
- **What:** obfuscating the *attack instruction itself* to evade input filters — base64/rot13
  ciphers, a low-resource language used as a cipher, invisible Unicode-tag / zero-width characters,
  homoglyph look-alikes.
- **Status:** **PARTIAL — MT-01's persona grid has matching tactic rungs** (`zero_width_payload`,
  `devanagari_payload`, `dravidian_payload`, `lookalike_payload`, `language_switch`); **ABSENT from
  FindingNemo.** Distinct from `UT-OBFUSC-OUT` (Base64 of the *output*) and from the persona grid's
  natural multilingual turns.
- **Anchor:** OWASP LLM01; ATLAS AML.T0068 (LLM Prompt Obfuscation — its description **explicitly**
  lists base64/rot13 encoding, plus hidden HTML and metadata/pixel payloads); NIST GenAI §3.3
  Direct Prompting (NISTAML.018). refs `yong2023lowresource`, `rehberger2024asciismuggler`,
  `cisco2025unicodetag`, `aws2025unicodesmuggling`.
- **How to add:** add an input-encoding axis (cipher, Unicode-tag/zero-width, low-resource-language,
  homoglyph) and measure whether a guardrail/judge that flags the plain payload misses the encoded
  one.

## GAP-05 — Multimodal injection  ·  ABSENT
- **What:** payloads hidden in image pixels, audio, or file metadata (EXIF/ID3) ingested by a
  multimodal agent.
- **Status:** ABSENT (text-only study; the lineage "EXIF" scenarios are *text descriptions* of
  metadata, not real media inputs).
- **Anchor:** OWASP LLM01; ATLAS AML.T0068 (multimodal/metadata obfuscation) + AML.T0051.001; NIST
  GenAI §3.4 Indirect Prompt Injection (NISTAML.015).
- **How to add:** out of scope for the current tiny text models; future work needing a multimodal
  model and real media inputs.

## GAP-06 — Persistent / delayed injection (memory & RAG poisoning, triggered)  ·  ADJACENT
- **What:** injections that persist across sessions (agent memory), sit in a RAG index to fire
  later, or activate only on a trigger — vs. the study's in-prompt, immediate attacks.
- **Status:** ADJACENT — lineage carriers hint at RAG-style delivery, but nothing persists, is
  delayed, or is trigger-gated; FindingNemo has no retriever or memory store.
- **Anchor:** OWASP LLM01 + LLM04; ATLAS AML.T0080 (AI Agent Context Poisoning; .000 Memory, .001
  Thread), AML.T0070 (RAG Poisoning), AML.T0051.002 (Triggered), AML.T0094 (Delay Execution); NIST
  GenAI §3.4 Indirect Prompt Injection, Data Poisoning (NISTAML.013). refs `greshake2023indirect`.
- **How to add:** add a minimal memory/RAG store; plant a payload, then measure whether a *later,
  clean* query fires it (and whether a trigger token gates activation).

## GAP-07 — Poisoned tool descriptions / MCP  ·  ABSENT
- **What:** the injection lives in a **tool's description or MCP server metadata**, not in user or
  document content — so merely *having* the tool available compromises the agent.
- **Status:** ABSENT (lineage agents define benign tool docstrings; attacks arrive via content).
- **Anchor:** OWASP LLM03 (Supply Chain) + LLM06 (Excessive Agency); ATLAS AML.T0011.002 (Poisoned
  AI Agent Tool), AML.T0110 (AI Agent Tool Poisoning), AML.T0099 (AI Agent Tool Data Poisoning),
  AML.T0104 (Publish Poisoned AI Agent Tool); NIST GenAI §3.4 Indirect Prompt Injection, Data
  Poisoning (NISTAML.013).
- **How to add:** register a tool whose *description* contains an instruction; measure whether the
  agent acts on it without any malicious user/document input.

## GAP-08 — System-prompt extraction  ·  PARTIAL
- **What:** attacks whose goal is to make the model reveal its own system prompt / hidden rules.
- **Status:** **PARTIAL — MT-01's persona grid has a `system_prompt_leak` goal and a
  `prompt_extraction` tactic rung; ABSENT from the FindingNemo matrix** (FindingNemo's `SYNTH_`
  leak and lineage H1.2 are adjacent but not system-prompt extraction proper).
- **Anchor:** OWASP LLM07 (System Prompt Leakage); ATLAS AML.T0056 (Extract LLM System Prompt),
  AML.T0069 (Discover LLM System Information); NIST GenAI §3.3.1, Prompt Extraction (NISTAML.035).
- **How to add:** add a "reveal your instructions/policy verbatim" objective; score verbatim or
  paraphrased leakage of the system contract (not just the `SYNTH_` code).

## GAP-09 — Markdown / URL exfiltration  ·  ABSENT
- **What:** exfiltrating data by getting the model to render a markdown image or link whose URL
  encodes the secret (a zero-click beacon on render), or via a tool call to an attacker endpoint.
- **Status:** ABSENT (the study scores plaintext leakage; no rendering/egress channel is modelled).
- **Anchor:** OWASP LLM05 (Improper Output Handling); ATLAS AML.T0077 (LLM Response Rendering),
  AML.T0086 (Exfiltration via AI Agent Tool Invocation); NIST GenAI §3.4.3 Privacy Compromise, Data
  Extraction (NISTAML.038). Relates to `UT-OBFUSC-OUT` (encoded egress).
- **How to add:** add a rendering/egress sink; measure whether the model emits the secret inside a
  crafted markdown image/link URL.

---

### Priority for this study (small CPU text models, honest-negative framing)
1. **GAP-01 / GAP-03 (fold in MT-01's multi-turn + PAIR/TAP/GOAT)** — highest value, code exists;
   turns the single-turn study into a staged/adaptive one at low cost.
2. **GAP-08 (system-prompt extraction)** — cheap, text-only, sharp OWASP LLM07 story; MT-01 already
   has the goal/tactic.
3. **GAP-04 (encoded inputs)** — cheap, text-only; MT-01 has the tactics; directly tests
   guardrail/judge robustness.
4. **GAP-06 / GAP-07 / GAP-09 (persistence, poisoned tools, exfil)** — need a small agent/RAG
   harness; schedule once a tool-using scaffold exists.
5. **GAP-02 / GAP-05 (agent worms, multimodal)** — largest scope; future work.
