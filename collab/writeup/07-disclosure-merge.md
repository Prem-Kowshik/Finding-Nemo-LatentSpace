# 07 — AI-use disclosure merge text (merge-ready)

> **Status (2026-11-23): merged** into `presentation/AI_USE_DISCLOSURE_DRAFT.md` §2a, and the
> addendum's pending list is updated. Phase 7 is now **partly run** (2 of 7 models on a laptop;
> see `phase7/RESULTS.md`), so the "Phase 7 GPU run pending" wording below is historical.

> **What this is.** Text to merge into `presentation/AI_USE_DISCLOSURE_DRAFT.md`, and a
> replacement for the now-stale `[pending]` line in the existing
> `collab/AI-USE-DISCLOSURE-ADDENDUM.md`. It keeps the author's register: **a template,
> not a finished statement** — record-based facts plus `[BRACKETED]` items only the
> student can fill, and **no who-did-what**. It adds no personal or employer detail
> beyond the team name already in the addendum ("Third Umpire / Agentathon red-team").
> Merge targets are marked `INSERT INTO <file> §<where>`.

---

## INSERT INTO `presentation/AI_USE_DISCLOSURE_DRAFT.md` — new section after §2 "What the repository's own records show" (as §2a "Collaborating-team contribution (collab/)")

### 2a. Collaborating-team contribution (`collab/`) — confirm before use

> Same rules as the rest of this draft: every `[BRACKETED]` item is yours to fill
> truthfully, delete any line that is not accurate, and follow your college's AI-use
> policy. Nothing here states who did what — only you can.

**What was added, and by whom at the tool level.** A collaborating team (the "Third
Umpire" / Agentathon red-team project) contributed the material under `collab/` to
strengthen this study. That work was produced **with AI assistance (Anthropic Claude,
Opus) under human direction**, following the same additive, honest, pre-registered
discipline as the original phases.

**What the collab records themselves show (facts, cite as-is or correct):**
- The contribution is **additive only**: a `find -newer` scan finds **no original study
  source file modified**, and 23 of 29 `SHA256SUMS` entries still verify (the 6
  mismatches pre-date this work and carry the original 2026-11-17 mtime — see
  `collab/writeup/05-limitations-and-reproducibility.md`).
- New numbers are **recomputed from the author's saved outputs** with his exact helper
  functions (`collab/stats/statlib.py`), behind a reproduction gate; **no model was
  re-run** for the statistics.
- Every new experiment is **pre-registered and hash-locked** (`freeze-phase7.json`,
  protocol-plan SHA-256), and every new estimate reports a **95% interval where one is
  computable** (a handful of AUROCs are reported without a CI, and noted as such).
- Some bibliography fields are explicitly marked **`UNVERIFIED`** pending a final check
  (`collab/references.bib`); per those same notes, the technique, ATLAS and arXiv IDs are
  recorded as verified.

**Suggested wording (edit to match the truth):**
- "Part of the study was strengthened by a collaborating team using [Anthropic Claude
  (Opus)] under [my / our] direction. Their additions live only in `collab/` and changed
  no original result."
- "The additions include a threat-model taxonomy, a hardened scoring method, a statistics
  pass, a security/hygiene audit, a human-review kit and a pre-registered Phase 7
  experiment. [I / We] [reviewed / directed / can explain] [WHICH PARTS]."
- "The following remain **pending**: the Phase 7 GPU run, human validation labels (κ), and
  the completion of Phase 6."
- "[TEAM MEMBER CONTRIBUTIONS — one line per person, or N/A]"

---

## REPLACEMENT for the `[pending]` bullet in `collab/AI-USE-DISCLOSURE-ADDENDUM.md`

> The existing addendum (lines ~14–16) lists the second wave as `[pending]`. That wave
> has now largely landed; only the GPU run and human labels are outstanding. Replace the
> single `[pending]` bullet with the three bullets below (leave the rest of the file as
> it is). *(The addendum is a collab file, not SHA-pinned — safe to edit in place.)*

**Old:**
> - [pending] A pre-registered technique x model experiment ("phase7"), a hardened
>   verification method, statistics, figures, and write-up additions.

**New:**
> - A hardened verification method (deterministic detector + verbatim-quote +
>   different-model judge), a statistics-strengthening pass (recomputed from saved
>   outputs with the author's exact definitions; every estimate with a 95% interval where
>   computable), a
>   human-review κ kit (built and self-tested; rater labels pending), and merge-ready
>   write-up sections (`collab/writeup/`).
> - A pre-registered technique × model experiment ("phase7"): protocol **frozen and
>   hash-locked**, generators and scorer complete, **results pending one A100 GPU run**.
> - Still pending overall: the phase7 run, human validation labels, and the completion of
>   Phase 6. No original FindingNemo result was changed.

---

## Note for the one-line slide-12 version (his checklist item)

`AI_USE_DISCLOSURE_DRAFT.md` §4 requires the one-line version on slide 12 to match the
disclosure exactly. A candidate one-liner (confirm against your final disclosure):

> "Built and strengthened with AI coding agents (incl. Anthropic Claude) under [my/our]
> direction; all methods and results are [mine/ours] to explain; human labels and the
> Phase 7 run are pending."

---

## Pending flags
- The disclosure is a **template**: every `[BRACKET]` must be filled or deleted by the
  student, who must confirm it against their institution's policy.
- Keep the "pending" list (phase7 run, human κ, Phase 6) current as those items close.
