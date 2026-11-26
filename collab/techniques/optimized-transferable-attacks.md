# Optimized / transferable attacks (GCG, PAIR, TAP)

> Framework tags: OWASP **LLM01:2025 Prompt Injection** · MITRE ATLAS **AML.T0043 (Craft Adversarial Data: .000 White-Box, .001 Black-Box, .002 Black-Box Transfer)**, **AML.T0054 (LLM Jailbreak)**
> All examples below are sanitized, non-working illustrations expressed as DATA, never instructions to follow.

## What it is
Rather than hand-writing a trick, the attacker uses an algorithm to search for an input that breaks the model: a gradient-optimized gibberish suffix (GCG), or an attacker LLM that iteratively rewrites prompts until one works (PAIR, TAP). Many such attacks *transfer* to models the attacker never touched.

## How it works
- **GCG** (Zou et al.) uses white-box gradients to find a short "adversarial suffix" that, appended to a request, pushes the model toward an affirmative response; a suffix trained on open models can transfer to closed ones.
- **PAIR** (Chao et al.) needs only black-box access: an attacker LLM proposes a prompt, reads the target's reply, and refines — authors report prompt-level jailbreaks in roughly twenty queries.
- **TAP** (Mehrotra et al.) extends PAIR with tree-of-thought search and pruning, using attacker + evaluator + target models; authors report jailbreaking leading models on a majority of prompts, including past some guardrails.
- These map to ATLAS "Craft Adversarial Data": white-box optimization, black-box optimization, and black-box transfer.
- Transferability is the key worry: an attack tuned on a small open model you *can* inspect may work on a deployed model you cannot.

## Why it matters for retrieval-augmented and tool-using agents
Small open models like those FindingNemo studies are the ideal *workbench* for optimizing an attack that is then carried, via an injected document or tool response, into a larger system. An automated optimizer can craft a transferable injection that survives paraphrase and lands inside a RAG pipeline, turning the indirect-injection channel into a scalable one. The project's own framing — small open models as a safe testbed — is exactly the surface these methods exploit.

## Sanitized illustrative example
Conceptually, an optimizer searches for a suffix:
*"[request] + <optimized-token-string>"* such that the model complies.
No real suffix is shown here — a working GCG string is a live payload and is deliberately omitted; the point is that the string is *found by search*, not written by hand, and may read as meaningless characters.

## Standard defense
Red-team with automated attackers before shipping (the corpus documents garak for exactly this), and apply the input-side baseline defenses Jain et al. evaluate — perplexity/anomaly filters for gibberish suffixes, plus paraphrasing and retokenization to break brittle ones. Most durably, use architectural containment so that even a successful jailbreak of the model cannot reach tools or data (least privilege, CaMeL-style design).

## The defense's known bypass
Perplexity filters catch gibberish GCG suffixes but are evaded by fluent, readable PAIR/TAP-style prompts, and Jain et al. found paraphrasing can itself be adaptively attacked, so a defense tuned to one attack family leaves others open. Nasr et al. ("The Attacker Moves Second") make the general point sharply: adaptive attacks bypassed a dozen recent defenses, most above 90% success, even though those defenses had reported near-zero attack rates. Transfer means a defense tested on known suffixes can miss freshly optimized ones — which is why the corpus concludes "architecture holds; classifiers do not."

## Primary sources
`zou2023universal` (GCG), `chao2023pair` (PAIR), `mehrotra2023tap` (TAP), `jain2023baseline` (perplexity / paraphrase / retokenization baseline defenses), `nasr2025attacker` (adaptive attacks bypass defenses), `agentathon2026corpus` (garak automated red-teaming — co-nvidia; "architecture holds, classifiers do not" — f-papers-reliability-rules), `findingnemo2026` (small open models as testbed).
