# 06 — Slides and poster additions (merge-ready)

> **Status (2026-11-23): merged.** These slides are now in `presentation/SLIDES.md`, where the
> taxonomy, stricter-statistics and Phase 7 setup slides are backup slides C–E. The slide numbers
> below are from before the merge; `presentation/SLIDES.md` has the final numbering.

> **What this is.** Extra slides in the exact format of `presentation/SLIDES.md`
> (**On the slide / Figure / Speaker notes / Timing**) plus a poster blurb, folding in
> the taxonomy, the hardened method and the sharpened statistics. Honest throughout: the
> phase7 slide is marked pending, and the stats slide preserves the nulls and the
> borderline replication. Merge targets are marked `INSERT INTO <file> §<where>`.
>
> **Deck bookkeeping that goes stale on merge (flag, don't silently edit):** the title
> line "12 slides + 2 backups", the "six studies/phases" counts (slide 1, slide 4), and
> the **Timing total** table all change if these slides are added. Slides 9 and 12 say
> the framing effect "replicated" — soften to "the effect size replicated; significance
> borderline" to match `03`. Decide placement (insert as 13–15, or as extra backups) and
> update the timing table accordingly.

---

## INSERT INTO `presentation/SLIDES.md` — after Slide 11, before Slide 12 "Conclusion" (or as backup slides C–E)

## Slide 13: We mapped the attacks, and named what we did not test

**On the slide**
- We placed all the study's attacks on **one map**, cross-referenced to the three public
  catalogs: **OWASP LLM Top-10 2025, MITRE ATLAS, NIST AI 100-2**
- Five facets: **where** it enters, **what** it does, **how** it's staged, **what harm**,
  **who** the pretend attacker is
- The study's attacks are **"simulated-indirect"**: they *look* retrieved, but there is
  **no retriever** — so this is the reader side of RAG, honestly labelled
- The map also names **four techniques we never tested** (forged system context,
  output-encoding leaks, denial-of-wallet loops, privilege probes) — plus two more
  (requirement-smuggling, parser confusion) we only touched as Phase-2 simulated-indirect
  → that gap is what Phase 7 is built to close

**Figure:** the facet table from `collab/taxonomy/unified-taxonomy.md` §1, or the 12-row
technique table from `collab/writeup/01-methods-taxonomy.md`

**Speaker notes (~55 s)**
- An examiner will ask where our six attack styles sit in the real threat landscape.
- So we built one map and cross-referenced every technique to OWASP, ATLAS and NIST.
- The honest headline: our "quoted note" attacks only *simulate* indirect injection —
  there's no retriever — so we never claim true indirect capability.
- The map is also a to-do list. It shows six technique families we didn't touch, and
  that's exactly the gap the next experiment fills.

**Timing:** 0:55

---

## Slide 14: We tightened the statistics, and it made the story more honest, not prettier

**On the slide**
- **Attacks: stronger.** Stress vs clean survives Holm and BH correction, p ≤ 2e-5 per
  model (Qwen2.5 **+64.6 points [+50.0, +81.3]**)
- **Nulls: unchanged, now quantified.** 0 of 8 intervention tests beat random; the design
  could only catch effects of **≈32–86 points**, and we saw 0–17 → *underpowered, not
  proven null*
- **The "detector": weaker.** The probe's edge over reading the **words** includes zero
  (latent − text **+0.067 [−0.011, +0.172]**) — no edge established at this sample size
- **The framing effect: still robust** (**−50.0 points [−66.7, −33.3]**, Holm 0.020, BH
  0.0065). Its **replication** is **borderline** (**−25.0 points [−45.8, −8.3]**,
  p = 0.031, family-dependent) — size replicates, significance doesn't
- Every number carries a 95% interval

**Figure:** the verdict table from `collab/stats/STATS-REPORT.md` (Strengthened /
Unchanged / Weakened)

**Speaker notes (~60 s)**
- We ran the stronger statistics we promised: permutation tests, Holm and BH correction,
  100 random directions, minimum-detectable-effect, Wilson intervals.
- Good news first: the attack result gets stronger. It survives every correction.
- The nulls stay null, but now we can say *why* — the experiments could only detect huge
  effects, 32 points and up, so a null is "no large effect", not "no effect".
- The detector gets weaker: once we put an interval on it, its edge over just reading the
  words includes zero.
- And our strongest positive, the framing effect, holds — it survives Holm and BH, and
  only buckles under the most draconian 68-test global correction (0.10). But I want to be
  honest that its *replication* is borderline. The size repeats; the significance is
  fragile.
- Tightening the stats didn't make the story prettier. It made it truer.

**Timing:** 1:00

---

## Slide 15: Next experiment, already pre-registered: a technique × model heatmap (pending GPU)

**On the slide**
- **Phase 7:** every technique in the map × every model, one frozen protocol, one
  **heatmap** of attack-success rate with a 95% interval per cell
- **Hardened scoring:** a *program* decides (not an AI judge); every "success" must quote
  the exact words; a second, **different** model only corroborates and can't grade itself
- Payload fixed, only the framing changes → a clean read of which attack beats which model
- **Status: frozen and ready, results pending one GPU run** — we show no numbers we don't
  have

**Figure:** the empty heatmap template from `collab/writeup/04-experiment-phase7.md`
(Table 7a-1), clearly captioned "pending A100 run"

**Speaker notes (~45 s)**
- The map showed gaps; this experiment fills them.
- It's a full technique-by-model sweep on our own task, pre-registered and hash-locked.
- The scoring is the careful part: a deterministic program makes the call, every finding
  quotes the exact offending words, and a second model only double-checks — and it has to
  be a different model, so nothing grades itself.
- It needs one GPU run. We've frozen the plan and we're not going to show you a single
  number until it actually runs. An empty, honest table is better than an invented one.

**Timing:** 0:45

---

## Poster blurb (drop into the poster's "Method strengthening / Contributions" panel)

**Strengthening FindingNemo: taxonomy, hardened scoring, sharpened statistics**

We folded three additions into the study, all additive and honest. **(1) A unified
threat-model taxonomy** places every attack on one map (Channel × Technique × Delivery ×
Harm × Persona), cross-referenced to OWASP LLM Top-10 2025, MITRE ATLAS v5.6.0 and NIST
AI 100-2e2025, and labels the study's attacks as *simulated-indirect* (no retriever —
the reader side of RAG). **(2) A hardened scoring stack** replaces a single LLM judge with
a deterministic detector that must quote the exact offending span, backed by a
*different*-model judge that only corroborates and cannot grade itself (Zheng et al.,
2023) — conservative by design, because we would rather miss a failure than report a false
one (the original phases were already rule-scored, so this hardens that discipline
instead of relying on a single LLM judge). **(3) Sharper statistics** recompute every
result from the saved outputs with the author's exact definitions: the attacks
**strengthen** (survive Holm/BH, p ≤ 2e-5; Qwen2.5 stress−clean +64.6 pp [+50.0, +81.3]);
the intervention nulls are **unchanged but shown power-limited** (detectable floor ≈32–86
pp vs 0–17 pp observed — underpowered, not proven null); the latent probe's edge over
reading the text has a CI that **includes zero** (latent−text +0.067 [−0.011, +0.172]);
the framing effect stays **robust** (−50.0 pp [−66.7, −33.3]) while its replication is
**borderline** (−25.0 pp [−45.8, −8.3]). Every number carries a 95% interval. A pre-registered
technique × model heatmap (Phase 7) and human-label κ are **pending** a GPU run and
raters, respectively. No original result was changed.

---

## Pending flags
- Slide 15's figure stays an empty template until the phase7 A100 run.
- If the deck adopts these slides, update the title count and the Timing-total table; both
  go stale on merge.
