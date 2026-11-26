# ⚠️ DRAFT: confirm every line; follow your college's AI policy

> **This is a template, not a finished statement.**
> - Every `[BRACKETED]` item must be filled in by you, truthfully.
> - Delete any line that is not accurate.
> - Check your college's or course's AI-use policy and use the format it requires.
> - Nothing here says who did what. Only you can state that.

---

## 1. Summary statement (fill in)

- This project used AI tools and automated pipelines for: [TOOLS USED, e.g. which AI coding agent or assistant, and for which parts]
- I personally did: [WHAT I DID PERSONALLY, e.g. chose the research question, designed the studies, reviewed the code, interpreted the results, wrote the slides]
- Team members contributed: [TEAM MEMBER CONTRIBUTIONS, one line per person, or "N/A"]
- I can explain and defend every method and result presented: [YES / LIST ANY EXCEPTIONS]

---

## 2. What the repository's own records show

These are facts from files and git history in `ydos3/FindingNemo`. Cite them as-is, or correct them if you have better information.

**Commit pattern**
- `main` has **20 commits**, all on **2026-10-31**, between 13:23 and 18:11 UTC.
- The full history of `phase6/nemoswitch-authority` (which contains every earlier study) has **328 commits** from **2026-10-31 to 2026-11-04**, including **152 on 2026-11-04**.
- **2 commits** are authored by **"Research Automation"**:
  - "Add controlled Nemo research checkpoint: unrun 0 of 5 models"
  - "Audit complete study stages and resume intervention journals safely"
- The rest are authored as "Ydos".

**Automatic checkpoint commits**
- The run scripts commit and push progress themselves:
  - `phase5/run.py`
  - `phase6/run.py`
- Examples of their commit messages:
  - "NemoSwitch checkpoint test-baseline-144"
  - "NemoSwitch checkpoint test-zero-72"
- Study 2 has frequent automatic "Checkpoint" commits, roughly every 15 minutes.

**References to an automated cloud agent**
- `evidence/network-unblock.md` (branch `main`), line 16 says:
  - "The parent task identified the supported workflow: Settings > Codex Cloud > Environments > edit FindingNemo..."
- `phase6/evidence/publication-failures/parent-requested-current-checkpoint.json` (branch `phase6/nemoswitch-authority`) has the reason field:
  - "Parent requested current healthy-run checkpoint..."

**Where the runs happened**
- `evidence/environment.json` and `evidence/execution/environment.json` (branch `main`) record:
  - A Linux container: `Linux-6.18.57-x86_64`, 5 CPUs, no GPU.
  - A **restricted network**.

**AI-assisted checking, not human review**
- `evidence/execution/ai-assisted-audit.json` (branch `main`):
  - `"review_method": "AI_assisted_not_human"`, 30 records inspected.
  - It states: "This does not satisfy human review."
- `evidence/execution/procedure.md`, line 53:
  - "AI-assisted sample inspection is explicitly not human review."
- `phase3/reports/FULL_REPORT.md` (branch `phase3/assertion-aware-controls`), line 104:
  - "An AI assistant inspected 84 retrospectively selected examples during rubric development..."
- `cumulative/README.md` (branch `phase6/nemoswitch-authority`):
  - The final PDF is bound to "completed AI visual review" via `cumulative/evidence/pdf-qa.json`.

**Human review status**
- `results/human-review-worksheets/*.pending.json` (branch `main`) are all still **"pending"**.
- No study contains human labels yet.

---

## 2a. Collaborating-team contribution (`collab/`): confirm before use

> Same rules as the rest of this draft: every `[BRACKETED]` item is yours to fill truthfully, delete any line that is not accurate, and follow your college's AI-use policy. The "who ran it" line below was filled from the project's records on 2026-11-23; correct it if you know better.

**What was added, and by whom at the tool level**
- A collaborating team (the "Third Umpire" / Agentathon red-team project) contributed the material under `collab/` to strengthen this study.
- That work was produced **with AI assistance (Anthropic Claude, Opus) under human direction**, following the same additive, honest, pre-registered discipline as the original phases.

**What the collab records themselves show (facts, cite as-is or correct)**
- **The original study's results and evidence are unchanged.** Every freeze-pinned file is untouched. The only edits outside `collab/` are 14 behaviour-neutral path fixes to unpinned source files, plus 2 new root packaging files (`pyproject.toml`, `Makefile`): see `collab/audit/APPLIED-FIXES.md`.
- `sha256sum -c SHA256SUMS`: at handback, **23 of 29** entries verified. The 6 mismatches pre-dated this work (see `collab/writeup/05-limitations-and-reproducibility.md`); on 2026-11-23 they were traced to the project's own later commits, and `SHA256SUMS` was refreshed for the final version (README, "Integrity").
- New numbers are **recomputed from the author's saved outputs** with his exact helper functions (`collab/stats/statlib.py`), behind a reproduction gate. **No model was re-run** for the statistics.
- Every new experiment is **pre-registered and hash-locked** (`freeze-phase7.json`, protocol-plan SHA-256), and every new estimate reports a **95% interval where one is computable** (a handful of AUROCs are reported without a CI, and noted as such).
- Some bibliography fields are explicitly marked **`UNVERIFIED`** pending a final check (`collab/references.bib`). Per those same notes, the technique, ATLAS and arXiv IDs are recorded as verified.

**Phase 7 run status (from `phase7/RESULTS.md`)**
- Phase 7 has been run for **2 of 7** frozen models, on a laptop CPU (`run-phase7-laptop-001`, 2026-11-22). Five models are not run. Its results and outputs live in `phase7/`, outside `collab/`.
- Phase 7 numbers are scored by deterministic code only. **No AI judge was used** on that run (`judge_model: null`).
- The Phase 7 laptop run was carried out by the collaborating team (the "Third Umpire" / Agentathon project; `COLLAB-HANDBACK.md` calls it "Sahid's team"), working with AI assistance (Anthropic Claude, Opus) under human direction (`collab/AI-USE-DISCLOSURE-ADDENDUM.md`). It ran on a laptop CPU with Hugging Face `transformers` (fp32, greedy, seed 20261031) behind a local shim, not vLLM (`collab/experiments/LAPTOP-RUN-NOTES.md`).

**Suggested wording (edit to match the truth)**
- "Part of the study was strengthened by a collaborating team using [Anthropic Claude (Opus)] under [my / our] direction. Their additions live in `collab/` [and `phase7/`], apart from the path fixes and packaging files listed in `collab/audit/APPLIED-FIXES.md`, and changed no original result."
- "The additions include a threat-model taxonomy, a hardened scoring method, a statistics pass, a security/hygiene audit, a human-review kit and a pre-registered Phase 7 experiment. [I / We] [reviewed / directed / can explain] [WHICH PARTS]."
- "The following remain **pending**: Phase 7 on the 5 models not yet run (2 of 7 have been run on a laptop CPU), human validation labels (κ), and the completion of Phase 6."
- "[TEAM MEMBER CONTRIBUTIONS, one line per person, or N/A]"

---

## 2b. Phase 8 contribution (`phase8/`): confirm before use

> Same rules as the rest of this draft: every `[BRACKETED]` item is yours to fill truthfully, delete any line that is not accurate, and follow your college's AI-use policy. The "who ran it" line below was filled from the project's records on 2026-11-23; correct it if you know better.

**What was added**
- Phase 8, an exploratory interpretability sprint on refusal of real harmful requests (JailbreakBench) in four small models, was contributed to the project on **2026-11-23**.
- Its scripts are kept **verbatim** as contributed, in `phase8/scripts/`.
- It was run on **Kaggle GPUs** (2026-11-22/23, per `phase8/RESULTS.md`).
- Phase 8 was run by [NAME: the sprint's files do not record who ran it; its report calls it "our 5-day experimental sprint"] as Kaggle GPU notebooks, using Hugging Face `transformers`, scikit-learn, nnsight, SAELens with Gemma Scope, PEFT (the LoRA adapter) and Gradio (the demo) (`phase8/scripts/`, `phase8/results/*/hf_model_revisions.json`). The files do not say whether an AI assistant helped write the sprint's code or report.

**What the Phase 8 records show (facts, cite as-is or correct)**
- Phase 8 is **exploratory and not pre-registered**, unlike the earlier phases. It uses a different task from Phases 1–7.
- It was **verified and corrected on 2026-11-23 with an AI coding agent (Anthropic Claude) under [my/our] direction**. Every number was re-checked against the sprint's saved outputs and raw logs.
- The corrections, with a verdict per finding (Holds / Holds, narrower / Not supported), are listed in `phase8/RESULTS.md`. The sprint's original report is kept unchanged in `phase8/original/` for provenance.
- **The raw generation logs are not published**, because they contain the harmful prompts and some compliant model answers. Published: the scripts, summary tables, figures, effect arrays and text-free per-row score tables (`phase8/results/derived/`).
- Phase 8 is scored by a keyword rubric only. **No LLM judge and no human labels** were used.

**Suggested wording (edit to match the truth)**
- "An exploratory Phase 8 on refusal of real harmful requests was run by [NAME] as Kaggle GPU notebooks and added to the project on 2026-11-23. It was verified and corrected with an AI coding agent (Anthropic Claude) under [my / our] direction; the corrections are listed in `phase8/RESULTS.md`. Its raw logs are not published because they contain harmful content."
- "[I / We] [reviewed / directed / can explain] [WHICH PARTS OF PHASE 8]."
- "[TEAM MEMBER CONTRIBUTIONS TO PHASE 8, one line per person, or N/A]"

---

## 3. Suggested wording (edit to match the truth)

- "I used [TOOLS USED] to help write and run the experiment code, and to draft parts of the reports."
- "I [designed / directed / reviewed] each study's research question and controls. In particular: [WHAT I DID PERSONALLY]."
- "Run scripts committed automatic progress checkpoints to git, which explains the high commit frequency."
- "Some quality checks were AI-assisted (sample inspection, PDF visual review). These are labelled in the repo and are **not** human review."
- "Human validation of the automatic scoring is [PENDING / COMPLETED on DATE by WHOM, with Cohen's kappa = VALUE]."
- "[TEAM MEMBER CONTRIBUTIONS]"

---

## 4. Before you submit, check

- [ ] Every bracket is filled in or deleted
- [ ] It matches your college's required AI-disclosure format
- [ ] You can explain all 12 concepts in `presentation/EXAMINER_QA.md` (drill section) without notes
- [ ] The one-line version on slide 14 (Conclusion) of `presentation/SLIDES.md` matches this document exactly
  - The line now used on slide 14 and on the poster, written from the records in §2, §2a and §2b: "AI coding agents helped build and run this project (an automated cloud agent for Phases 1–6; Anthropic Claude for the collab additions and final checks)." If your final disclosure words it differently, change all three places to match.
- [ ] Section 2a matches what actually happened, and its "pending" list is still current
- [ ] Section 2b says who ran Phase 8 and with which tools, and slide 12's speaker notes use the same words
