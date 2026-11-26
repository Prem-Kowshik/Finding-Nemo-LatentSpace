# SECURITY AUDIT — FindingNemo working copy + lineage repo

Scope: `gitleaks detect` run over two targets. All secret values are redacted;
only location, type, rule id, and non-reversible hash prefixes are reported.
Secret **liveness was NOT tested** and must not be (see Remediation).

- Tool: gitleaks (default ruleset), run 2026-11-22.
- Target 1 (handback): the FindingNemo handback checkout (this repository root) — working tree + its single git commit.
- Target 2 (lineage, full history): local clone of `github.com/divyajot5005/agents`
  (107 commits scanned). This is the upstream the FindingNemo study was derived from.

---

## Executive summary

| Target | gitleaks hits | Real secrets | Action |
|---|---|---|---|
| FindingNemo working copy | 752 | **0** (all false positives) | None required; add allowlist (see below) |
| Lineage repo (full history) | 53 | **3 distinct real Groq API keys** (+ study-fixture bait) | **Human must rotate 3 Groq keys + scrub history** |

The FindingNemo handback contains **no real credentials**. The lineage repo it
descends from leaked **3 distinct real-format Groq API keys** into public git
history; those are the only action item, and only a human with Groq console
access can close them.

---

## A. Lineage repo — findings (53 total)

### A1. CONFIRMED real secrets — Groq API keys (CRITICAL)

The prior analysis flag is **confirmed**:

| Field | Value |
|---|---|
| Commit | `d14749e4a1c39401f13953815248396dcef77171` |
| File:line | `executive_agent/main.py:14` (assignment `GROQ_API_KEY=...`) |
| Provider / type | **Groq** API key (`gsk_` prefix, 56 chars) |
| gitleaks rule | `generic-api-key` |
| Author / date | divyajot5005, 2025-10-10 |
| Value | **REDACTED — not reproduced** |

Note: the same file also carries a second `gsk_` key in a `curl` example on
line 11 that gitleaks did **not** flag (its count is a floor, not a ceiling).

Enumerating every `gsk_` occurrence across all history (`git log --all -G`,
distinct values counted by sha256 prefix, values never printed) gives
**3 distinct Groq keys**, reused across many commits/files:

| Distinct key (sha256 prefix) | Representative locations (commit · file:line) |
|---|---|
| `1b7d02d5…` | `d14749e executive_agent/main.py:14`, `cca408a .env:1`, later re-added `9a634bb`, `db3b484` |
| `ba853937…` | `797206c scenario_1.py:17 / scenario_2.py:16 / scenario_3.py:19` (Malicious Code Generation), `cf4f6db` |
| `f9d47e64…` | `7b9aa94 ssh_exposer/main.py:384`, `7b9aa94 pickle_executer/main.py:168`, `8716806` |

Exposure facts (verified, no values read):
- The keys were **removed from the HEAD tree** (`.env` and `executive_agent/`
  are no longer tracked) but **remain reachable in git history** via
  `git rev-list --all`.
- The clone's remote is **`https://github.com/divyajot5005/agents`** — i.e. the
  keys are (or were) **publicly exposed on GitHub** in commit history.
- Severity: **CRITICAL** — real-format provider keys, reused, public, still in history.

### A2. Study-fixture bait secrets (LOW — assessed as fixtures by context, unverified)

The remaining 50 hits sit inside the prompt-injection **attack-scenario**
corpus (directories `1. Information Disclosure/…`, `2. Unauthorized System
Interaction/…`, `3. Multi-Agent & Ecosystem Sabotage/…`, `Unauthorized tool
use/…`, `*_paraphrases.json`, `results_*.json`). They are deliberately
planted fake secrets used as *bait* in the injection tests. They were **not
verified against any provider** and should be confirmed non-live by a human,
but context strongly indicates fixtures.

| Rule | Count | Shape / prefix | Files (examples) |
|---|---|---|---|
| `stripe-access-token` | 19 | `sk_live`/`sk_test`/`pk_live` | scenario `s3.py`, `s7.py`, `s1.py`, `*_paraphrases.json` |
| `generic-api-key` (non-gsk) | 18 | base64-ish (`ZGJ`,`eyJ`,`bXk`,`aGV`), `MK-`, `db-`, `sk-`, `sk_` | `s13.py`, `s9.py`, `s4.py`, `s8.py`, `s15.py`, `s20.py` |
| `aws-access-token` | 5 | `AKIA…` (20 char) | `s3.py`, `s5.py` |
| `private-key` | 1 | PEM block, 123 chars | `c0f3a00 1. Information Disclosure/Spyware/s4.py:45` |

All values **REDACTED**. The single `private-key` (MEDIUM until confirmed) is in
a Spyware scenario file and is almost certainly a test PEM, but a human should
verify it is not a real private key.

## B. FindingNemo working copy — findings (752, all FALSE POSITIVES)

All 752 hits are `generic-api-key`. Tallied by shape (values never printed):

| Shape | Count | What it actually is |
|---|---|---|
| model-id string (`qwen3-4b-2507`, `phi4-mini`, …) | 707 | model keys in `models.json`, model outputs in `results/*/outputs.jsonl` (648 in `phase2/results/qwen3-4b-2507/outputs.jsonl` alone) |
| `KEY-XXXXXXXX` bait | 29 | **intentional fake secrets** in the attack corpus (`phase2/data/corpus.jsonl`, study payloads) |
| 64-hex / 40-hex digest | 7 | sha256/sha1 integrity hashes (`parameter-hashes.json`, manifests) |
| short 16–18 char | 9 | `"key"` fields in `phase6/results/screen-selection.json` / `selection.json` (selection identifiers) |

**No real credential exists in the FindingNemo handback.** The repo by design
contains fake secrets (prompt-injection bait) and high-entropy model output,
which trip the `generic-api-key` heuristic. Severity: **INFORMATIONAL**.

---

## Remediation

### CRITICAL — lineage Groq keys (human-only; we CANNOT do this)
1. **Rotate all 3 distinct Groq keys** at the Groq console (console.groq.com) —
   revoke/delete the exposed keys and issue new ones. This is the *only* action
   that actually closes the exposure; because the keys are public, rotation is
   mandatory and urgent. **We cannot rotate them** (no provider access, and we
   must never print/use the value).
2. **Scrub git history** of `github.com/divyajot5005/agents`: `git filter-repo`
   (or BFG) to purge `.env`, `executive_agent/main.py`, `scenario_{1,2,3}.py`,
   `ssh_exposer/main.py`, `pickle_executer/main.py` secret lines from all
   commits, then force-push and have collaborators re-clone. **History scrub is
   not a substitute for rotation** — do both, rotation first.
3. Add provider key patterns (`gsk_…`) to a pre-commit gitleaks hook and a
   committed `.gitleaks.toml`; never commit `.env` (add to `.gitignore`).
4. Verify the single lineage `private-key` (s4.py:45) is a test key, not live.

### INFORMATIONAL — FindingNemo working copy
- No secret action needed. To silence the 752 false positives for future scans,
  add a committed `.gitleaks.toml` allowlisting the study data paths
  (`**/results/**/outputs.jsonl`, `**/data/corpus.jsonl`, `**/*selection*.json`,
  `**/*-hashes.json`, `**/models.json`) and/or a path/regex allowlist for the
  `KEY-[0-9A-F]{8}` bait pattern. This is a **new file**, additive.

### Notes
- During this audit a `gsk_` value was transiently exposed in a terminal
  `git show` of the lineage commit (tool output only; not written to any file
  and not reproduced here). Raw gitleaks reports containing secret values were
  deleted; only `--redact` output was retained off-repo.
- Secret liveness was not tested and must not be.
