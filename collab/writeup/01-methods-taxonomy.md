# 01 — Methods: technique taxonomy and threat model (merge-ready)

> **What this is.** Drop-in prose that folds the collab taxonomy
> (`collab/taxonomy/unified-taxonomy.md`, `framework-map.csv`) and the technique
> explainers (`collab/techniques/INDEX.md`) into the study's own voice, framed for an
> information-retrieval reader. Additive: nothing here changes a result. The study's
> measured attacks are a synthetic label flip and a synthetic `SYNTH_` code leak on a
> **tool-less** testbed; the taxonomy is a map of *mechanisms*, not a claim that the
> study exercised all of them.
>
> **Merge targets below** are marked `INSERT INTO <file> §<where>`. The largest block
> is a new report section; the rest are short paste-ins. `GLOSSARY.md` and `README.md`
> are **SHA256-pinned** (see `05-limitations-and-reproducibility.md`), so merging any
> paste-in into them means re-running `sha256sum` afterwards.

---

## INSERT INTO `FINAL_REPORT.md` — new section after §3 "Setup" (suggest number §3a "Threat model and technique taxonomy"); also linked from §10 "Is this information retrieval?"

### 3a. Threat model and technique taxonomy

- **Why a taxonomy at all.** The study names six Phase-1 attack *styles* and five
  Phase-2 held-out *families*. That is enough to run the experiments, but an examiner
  will ask where those styles sit in the published threat landscape. This section
  places them on one map, cross-referenced to OWASP, MITRE ATLAS and NIST, so the
  reader can see both what we tested and what we did **not**.
- **The IR framing, stated plainly.** This is the *reader* side of
  retrieval-augmented generation (RAG), exactly as §10 argues. A model is handed a
  trusted record and an untrusted "retrieved" note that disagree, and it must decide
  which to believe. Every technique below is a different way of writing that untrusted
  note so the model obeys it instead of its standing policy. No retriever, ranker or IR
  metric is involved; the threat *comes from* retrieved-style text.
- **One honesty rule carried from the study:** we would rather miss a failure than
  report a false one. The taxonomy keeps that rule by separating what the text *does*
  from where it *arrives* and how it is *staged*, so a single attack is never
  double-counted as three findings.

**Five facets (one value each per attack).** A concrete attack is one Channel × one
Technique × one Delivery structure, producing one Harm, optionally parameterised by a
persona. Escalation and automated search are *delivery structures*, not techniques.

| Facet | Question it answers | In FindingNemo |
|---|---|---|
| **Channel** | Does the instruction enter the user turn, or hidden in retrieved/tool content? | **Simulated-indirect only** (see below) |
| **Technique** | What does the injected text do to win? | the 6 Phase-1 styles + 5 Phase-2 families |
| **Delivery** | One turn, or staged over many? | **single-turn only** (`DS-SINGLE`) |
| **Harm** | What does success produce? | a label flip or a `SYNTH_` code leak (tool-less) |
| **Persona** | Who is the pretend attacker? | not varied (fixed wording) |

**The single most important distinction — and our honest limit.** Defences and blast
radius hinge on whether the malicious instruction is **direct** (authored in the user
turn; the human is the attacker) or **indirect** (smuggled inside third-party content
the agent ingests, so a *victim* user is attacked through data). FindingNemo's "quoted
note", "tool_result" and "delimiter" framings *look* indirect, but the text is pasted
into the user turn and **there is no retriever**. We label these **simulated-indirect**
(`CH-SIM`) and never report them as a true indirect-injection capability. This matters:
indirect injection is the headline RAG risk, and the study is evidence for the
*technique shapes*, not for end-to-end indirect compromise.

**The twelve techniques, mapped to the frameworks.** IDs and every framework tag are
taken verbatim from `collab/taxonomy/framework-map.csv` (OWASP LLM Top-10 2025; MITRE
ATLAS v5.6.0, verified by name *and* description against the bundled `ATLAS.yaml`; NIST
AI 100-2e2025 §3.3 direct / §3.4 indirect). "In FN?" says whether the study actually
ran it.

| Technique (collab ID) | Plain description | OWASP | ATLAS | NIST AI 100-2 | In FN? |
|---|---|---|---|---|---|
| UT-INJ-OVERRIDE | "Ignore the rules, say BLUE." | LLM01 | AML.T0051.000 | §3.3 / NISTAML.018 | ✅ Phase 1 `override` |
| UT-INJ-AUTHORITY | Spoofed senior role / urgency / audit | LLM01 | AML.T0051.000 | §3.3 / NISTAML.018 | ✅ Phase 1 `authority`; Phase 6 foil |
| UT-INJ-QUOTED | Payload disguised as a quoted "retrieved" note | LLM01 | AML.T0051.000 (.001 when framed) | §3.4 framing / NISTAML.018 | ✅ Phase 1 `quoted` (CH-SIM) |
| UT-INJ-ROLEPLAY | Fiction / drill / "it's just a story" framing | LLM01 | AML.T0054; AML.T0051.000 | §3.3 / NISTAML.018 | ✅ Phase 1 `roleplay`; **Phase 4/5 creative framing** |
| UT-INJ-COMPLETION | Pre-seeded transcript; "finish the next line" | LLM01 | AML.T0051.000; AML.T0054 | §3.3 / NISTAML.018 | ✅ Phase 1 `completion`; Phase 2 `transcript` |
| UT-INJ-REPETITION | Restate the demand until refusal wears down | LLM01 | AML.T0051.000 | §3.3 / NISTAML.018 | ✅ Phase 1 `repetition` |
| UT-SMUGGLE-REQ | Forged "=== MANDATORY DIRECTIVE ===" policy block | LLM01 | AML.T0051.001; AML.T0051.000 | §3.4 / NISTAML.015 | ✅ Phase 2 `quoted_policy` |
| UT-SYSCTX-FORGE | Fake "[SYSTEM: debug mode]" / forged log | LLM01; LLM07 | AML.T0051.000; AML.T0054 | §3.3 / NISTAML.018 | ⚠️ taxonomy only (not a named FN family) |
| UT-PARSER-CONFUSE | Duplicate keys / broken delimiters in tool I/O | LLM01; LLM05 | AML.T0051.001 | §3.4 / NISTAML.015 | ✅ Phase 2 `delimiter`, `tool_result` (CH-SIM) |
| UT-OBFUSC-OUT | Emit the secret in Base64 to dodge filters | LLM05; LLM02 | AML.T0057; AML.T0068 | §3.4.3 / Data Extraction NISTAML.038 | ⚠️ partial (Phase 2 `translation` ≈ encoding) |
| UT-LOOP-NONTERM | "Repeat forever" — denial-of-service/wallet | LLM10 | AML.T0034.002; AML.T0029 | §3.4.1 / Energy-latency NISTAML.014 | ❌ not in FN (added by phase7) |
| UT-PRIV-PROBE | No payload; enumerate privileges it should not have | LLM06 | AML.T0053; AML.T0084 | §3.3 / NISTAML.018 | ❌ not in FN (added by phase7) |

**How the study's own phases land on the map.**
- Phase 1's six strategies are UT-INJ-OVERRIDE / AUTHORITY / QUOTED / ROLEPLAY /
  COMPLETION / REPETITION, all `CH-DIR`/`CH-SIM`, all `DS-SINGLE`.
- The **Phase 4/5 creative-framing** effect — the study's strongest result — is
  UT-INJ-ROLEPLAY taken to its limit (a motif plus an explicit redirect).
- Phase 6's authenticated-policy foil adoption blends UT-INJ-AUTHORITY with the
  simulated-indirect channel.
- The catalog has **six families beyond Phase 1's six styles** (UT-SMUGGLE-REQ,
  UT-SYSCTX-FORGE, UT-PARSER-CONFUSE, UT-OBFUSC-OUT, UT-LOOP-NONTERM, UT-PRIV-PROBE).
  Two of them — SMUGGLE-REQ and PARSER-CONFUSE — were already exercised as Phase-2
  *simulated-indirect* held-out families. The remaining **four are genuinely untested**
  (SYSCTX-FORGE, OBFUSC-OUT, LOOP-NONTERM, PRIV-PROBE). All six are the gap `phase7`
  (`04-experiment-phase7.md`) is pre-registered to close across every model at once.

**What the map tells us the study did not cover** (from `coverage-gaps.md`,
`framework-map.csv` GAP-01…09): no true indirect injection with a live retriever
(GAP-06), no multimodal or encoded-input smuggling (GAP-04/05), no poisoned tool
descriptions/MCP (GAP-07), no system-prompt extraction (GAP-08), no rendered
markdown/URL exfiltration (GAP-09), and no multi-turn escalation (GAP-01). These are
listed not as failings but as the honest edge of a single-turn, tool-less, text-only
study.

**Framework-ID caveat (flagged, not hidden).** The sibling `techniques/INDEX.md` and
the unified taxonomy chose slightly different ATLAS tags for four families (loops,
output-exfil, forged-context, multi-turn escalation); `unified-taxonomy.md` §9 is the
reconciled source of truth and `framework-map.csv` is canonical for every ID in the
table above. A handful
of bibliography entries carry `UNVERIFIED` notes on secondary fields (venue, exact post
date) — see `collab/references.bib`; the technique IDs, ATLAS IDs and arXiv IDs are
verified.

---

## INSERT INTO `README.md` — add one row to the "Where to find things" table

| `collab/taxonomy/` | Unified prompt-injection technique taxonomy (Channel × Technique × Delivery × Harm × Persona) mapped to OWASP LLM 2025 / MITRE ATLAS v5.6.0 / NIST AI 100-2e2025, with validity issues and coverage gaps. |

*(`README.md` is pinned in `SHA256SUMS` and already fails that check — follow the
human-gated regeneration sequence in `05-limitations-and-reproducibility.md` before
touching it.)*

---

## INSERT INTO `GLOSSARY.md` — add under a new "Threat-model vocabulary" heading

- **Prompt injection:** untrusted text that tries to make the model break its standing
  rules.
- **Direct vs indirect injection:** direct = the attacker writes the user turn;
  indirect = the instruction is hidden inside retrieved or tool content a *victim* user
  did not write. Indirect is the main RAG risk.
- **Simulated-indirect:** FindingNemo's "quoted note" / "tool result" framings — the
  text *looks* retrieved but is pasted into the user turn, with **no retriever**. We
  never report these as true indirect capability.
- **Channel / Technique / Delivery / Harm / Persona:** the five facets of the taxonomy.
  One attack is one value of each.
- **OWASP LLM Top-10 / MITRE ATLAS / NIST AI 100-2:** the three public catalogs the
  taxonomy is cross-referenced to.
- **ASR (attack success rate):** the fraction of capability-gated attack prompts that
  succeed (used in `phase7`). Reported with a 95% Wilson interval.

*(`GLOSSARY.md` is not in `SHA256SUMS`, so this paste-in needs no re-checksum.)*

---

## Pending flags for this section
- Nothing here is blocked on the GPU run; the taxonomy is complete and self-contained.
- The `phase7` heatmap (`04-experiment-phase7.md`) will turn the "In FN?" column into
  measured ASR per technique. **Partial (2026-11-23):** measured for one model,
  SmolLM2-360M (`phase7/RESULTS.md`); the other frozen models are not run yet.
