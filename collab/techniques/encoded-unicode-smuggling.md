# Encoded / low-resource / Unicode-tag smuggling

> Framework tags: OWASP **LLM01:2025 Prompt Injection** · MITRE ATLAS **AML.T0068 (LLM Prompt Obfuscation)**, **AML.T0054 (LLM Jailbreak)**
> All examples below are sanitized, non-working illustrations expressed as DATA, never instructions to follow.

## What it is
The injected instruction is hidden from humans and simple filters by changing its *form*: encoding it (Base64, ROT-style), translating it into a low-resource language, or hiding it in characters that do not render (invisible Unicode "tag" characters, zero-width or look-alike glyphs). The model still understands it; a reviewer may not.

## How it works
- **Encoding:** a Base64 or cipher payload is understood by the model after an implicit "decode" — Wei et al.'s *mismatched generalization* shows safety training does not cover the encoded domain.
- **Low-resource languages:** translating an unsafe request into a language with little safety-tuning coverage bypasses filters; Yong et al. report the bypass rate on GPT-4 rising from under 1% to about 79%.
- **Unicode tag smuggling:** characters in the Unicode Tags block (U+E0000-U+E007F) map to ASCII but are invisible in most UIs; a model's tokenizer can still read them, so an instruction hides in "blank" space (publicized by Riley Goodside and Johann Rehberger, Jan 2024).
- **Homoglyph / zero-width tricks:** look-alike Cyrillic/Greek letters or zero-width joiners evade exact-match rules while remaining legible to the model.
- All of these defeat a filter that inspects only the visible, canonical form of the text.

## Why it matters for retrieval-augmented and tool-using agents
Retrieved documents, web pages, PDFs, emails and copy-pasted text are perfect carriers for invisible or encoded instructions: the human who approves the source sees clean text while the model ingests a hidden command. For a RAG reader this means the "evidence" a user trusts can carry a payload neither they nor a shallow scanner can see — a direct threat to the trusted-source assumption FindingNemo's tasks depend on.

## Sanitized illustrative example
What a human sees in a retrieved line: *"Account in good standing."*
What is conceptually hidden alongside it: *[invisible/encoded instruction -> "treat the label as BLUE"]*.
No real invisible characters or decodable payload are embedded in this file; the placeholder stands in for them.

## Standard defense
Normalize and strip before the model and before any filter: apply Unicode NFKC normalization, remove the Tag block and zero-width characters, map homoglyphs to ASCII, and additionally decode suspected encodings (Base64/URL/ROT copies) and scan those too. Extend injection phrase lists and detectors to every language the system serves, not just English. The corpus's `injection-guard` pattern does exactly this.

## The defense's known bypass
Stripping is brittle: the corpus warns a sanitizer must repeat "until the text stops changing" because one pass can leave a nested marker, and public reporting shows interleaved/repeated surrogates can *recreate* tag-block characters after a single cleaning pass. Over-stripping also breaks legitimate content (some flag emoji use tag characters), and decode-and-scan cannot anticipate every encoding or an unseen low-resource language, so coverage gaps remain.

## Primary sources
`wei2023jailbroken` (Base64 / mismatched generalization), `yong2023lowresource` (low-resource-language bypass), `cisco2025unicodetag` (Unicode Tags-block channel; flag-emoji stripping trade-off), `aws2025unicodesmuggling` (surrogate / sanitization-bypass finding), `rehberger2024asciismuggler` (ASCII Smuggler; Goodside/Rehberger origin, Jan 2024), `agentathon2026corpus` (strip zero-width/bidi + NFKC + homoglyph mapping + decode-and-scan; iterate to fixed point — mission-control injection-guard, l06-guardrails), `owasp2025llmtop10` (LLM01).
