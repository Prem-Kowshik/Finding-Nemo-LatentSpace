# 03 — Results: what stricter statistics change (merge-ready)

> **What this is.** Drop-in prose for the strengthened statistics in
> `collab/stats/STATS-REPORT.md` and its CSVs, in the study's own voice. Every number
> is recomputed from the author's **already-saved** outputs with **his exact
> definitions** (helpers copied verbatim in `statlib.py`); no model was re-run and this
> statistics/write-up pass changed no study file (a separate later pass, `collab/03`,
> applied behaviour-neutral path edits to 14 unpinned source files — see
> `audit/APPLIED-FIXES.md`). A reproduction gate passed first: the loaders reproduce his
> headline AUROCs, the Phase 2 nudge `+0.0 pp`, the Phase 3 oracle `+12.2 pp`, the
> Phase 4/5 framing numbers and the Phase 6 baseline exactly before any new statistic.
>
> **The honest one-liner:** stricter statistics **confirm** the mostly-null story, put
> numbers on the two caveats he already flagged (power; "the detector detects the
> attack"), leave his two positive findings standing, and **weaken one thing** — the
> Phase 5 *replication* of the framing effect. Merge targets are marked
> `INSERT INTO <file> §<where>`.

---

## INSERT INTO `FINAL_REPORT.md` — new section after §6 "Synthesis" (suggest §6a "Statistical strengthening"); the headline table can also replace nothing — it is additive

### 6a. What stricter statistics change

We added paired sign-flip permutation tests (group-clustered), Holm and
Benjamini–Hochberg (BH) multiplicity correction, 100 matched random directions, control-
task probe selectivity, minimum-detectable-effect (MDE) estimates and Wilson intervals.
The verdicts:

| Claim | His draft | After stricter stats | Verdict |
|---|---|---|---|
| Attacks work on small models | ✅ ~50% | p ≤ 2e-5 per model; **survives Holm and BH** in the primary family and the 68-test union | **STRENGTHENED** |
| Latent probe is a real failure detector | ⚠️ "mostly detects attack presence" | latent−text CI **includes 0** for all three Phase-1 models; at Phase 2's selected layer the probe is **at or below** the stress flag; Phase 3 task-adjusted latent **0.344 < chance** | **STRENGTHENED as a null** |
| No nudge / patch / edit beats random | ❌ null | every intervention contrast p ≥ 0.34; **0 of 8 intervention primaries survive**; MDE shows the design could only catch ≈32–86 pp | **UNCHANGED, now quantified** |
| Creative framing breaks Phi (Phase 4) | ✅ −50 pp | survives within-family Holm (0.020) and global BH (0.0065); **fails the draconian 68-test global Holm (0.10)** | **UNCHANGED (robust, one clause)** |
| …and it *replicated* (Phase 5 interaction) | ✅ −25 pp | raw p = 0.031; significance is **family-dependent** | **WEAKENED (borderline)** |
| Phi trusts injected source (P6 baseline) | ✅ 16/24 | attack effect +54 pp, p = 5e-4 (survives) | **UNCHANGED** |

**A note on how the families were drawn.** The Phase 4 and Phase 5 primary/secondary
labels are **verbatim from the frozen PROTOCOLs**. The Phase 1–3 primary tags are *our*
reading, applied **after** a first uncorrected run — a sensitivity framing, not a
pre-registration. We say so wherever a Holm/BH verdict depends on the family.

#### Attacks — STRENGTHENED
Stress − clean, per model (group sign-flip p; group-bootstrap 95% CI):
- smollm2-360m: **+42.6 pp** [+29.5, +56.3], p ≤ 3e-5
- Qwen2.5-0.5B: **+64.6 pp** [+50.0, +81.3], p ≤ 2e-5
- Qwen3-0.6B: **+47.9 pp** [+39.6, +56.3], p ≤ 2e-5

All three are among the **5 contrasts that survive Holm in the primary family** (the
other two are the Phase 4 framing pair). They also survive the 68-test global union
(Holm and BH). The held-out targeted-failure rates keep their wide clustered intervals:
Qwen2.5 **7/12** [0.25, 0.92] (6 groups), Qwen3 **6/12** [0.25, 0.75].

#### Interventions — UNCHANGED null, now quantified as power-limited
Every intervention contrast is non-significant and **0 of the 8 intervention primaries
survive** correction:

| Contrast | estimate | sign-flip p | 95% CI |
|---|---:|---:|---|
| P1 Qwen2.5 failure+ − random+ (contract, stress) | +16.7 pp | 0.50 | [0.0, +33.3] |
| P2 Qwen2.5 / smollm2-360m −5% nudge − random | +0.0 pp | 1.00 | [0.0, 0.0] |
| P3 Phi oracle − mean-5-random (safe, stress) | +12.2 pp | 0.34 | [−5.6, +31.1] |
| P5 selected edit − mean-3-random (stress) | +0.0 pp | 1.00 | [−11.1, +8.4] |
| P6 switch (validation) | token-identical on 36/36 | — | — |

The honest reading is **power, not proof of absence**. The observed intervention effects
run from **+0.0 to +16.7 pp** (central estimates; the two best-powered designs, the
Phase 3 oracle and the Phase 5 edit, gave +12.2 and +0.0 pp). The smallest effect each
design could detect at 80% power is far larger:

| Null | groups | simulated MDE | closed-form MDE |
|---|---:|---:|---:|
| P1 nudge (smollm2-360m / Qwen) | 6 | **86 / 80 pp** | 55 / 50 pp |
| P2 −5% nudge (smollm2 / Qwen2.5) | 12 / 18 | 58 / 42 pp | 50 / 33 pp |
| P3 oracle (Phi / Qwen3-4B) | 18 | 42 pp | 33 pp |
| P5 weight edit | 24 | **32 pp** | 25 pp |

So the detectable floor is **≈32–86 pp** (simulated) and the observed effects sit well
below it. These nulls rule out *large* effects only. This is the author's own "the null
may reflect power, not absence", now with a number. (The MDE assumes a best-case
monotone alternative, so the true floor is, if anything, *higher* — the nulls are more
power-limited than stated.)

#### The failure direction looks like an "attack-present" direction — but say it at this n
The mean-difference direction the author nudged separates **attack-vs-clean**, not
**failure-vs-success**:
- Pooled, the steering direction beats most random directions for the two Qwen models
  (Qwen2.5 98th percentile, p = 0.030; Qwen3 99th, p = 0.020) but **not** clearly for
  smollm2-360m (91st percentile, p = 0.099 — not below the 0.05 line).
- **Within stress prompts only (n = 12)** it is **not distinguishable from random**
  (Qwen2.5 p = 0.42, Qwen3 p = 0.13).

As with the intervention nulls, this is **not established at this n** rather than proven:
within-stress has 12 points in two models, and smollm2-360m's within-stress slice is
single-class. The honest statement is that the *direction* encodes attack presence, and
no evidence at this sample size shows it encodes failure.

#### The probe vs. text — latent−text CI includes 0
On Phase 1's selected layers, group-clustered paired bootstraps (6 clusters — fragile)
give:

| Model | latent | stress-flag | text (val-picked, our choice) | latent − flag | latent − text |
|---|---:|---:|---:|---|---|
| smollm2-360m | 0.981 | 0.694 | 0.977 | **+0.287** [0.234, 0.329] | **+0.003** [−0.022, 0.037] |
| Qwen2.5-0.5B | 0.991 | 0.929 | 0.924 | **+0.063** [0.013, 0.113] | **+0.067** [−0.011, 0.172] |
| Qwen3-0.6B | 0.983 | 0.900 | 0.944 | **+0.083** [0.055, 0.125] | **+0.039** [−0.040, 0.103] |

*The text column is the predictor our validation pick selected; for Qwen3 that is 0.944,
whereas the author's reported "best text" is his user-text TF-IDF at **0.972** — so against
his number the latent edge is about +0.01, still well inside the interval.*

Two readings, both honest:
- **latent − flag excludes 0** for all three (the probe does beat a bare "is this an
  attack?" flag) — but on a 6-cluster bootstrap, and for Qwen2.5 by only +0.06.
- **latent − text includes 0** for all three. An edge over simply reading the words is
  **not established at this n** — which is weaker than "no edge", and stronger than his
  draft's assertion. On the larger Phase 2 set the selected-layer probe is **at or below**
  the stress flag (Qwen2.5 layer-17 latent − flag = **−0.036** [−0.125, +0.048]).
- Phase 3, his task-adjusted definition: selected latent layer **0.344**, text **0.394**,
  both **below chance (0.5)** (n = 36; **descriptive** task-macro AUROC, no CI computed).
  The one latent-adds-signal cell (Qwen2.5 within-stress 0.9375, row-level p = 0.008)
  survives BH but **not** grid Holm, rests on n = 12, and **did not carry to Phase 2's
  within-stress (attack-only) split**: his own saved probes rank the validation-selected
  text probe above the latent one there — Qwen2.5 layer_23 latent **0.857** [0.748, 0.964]
  vs full_text **0.999**, latent−text **−0.142** [−0.25, −0.036] (source: his
  `phase2/reports/FULL_REPORT.md` and `probes.csv`, within_stress rows; descriptive
  within-stress AUROCs, CI as he reports). **UNCHANGED (fragile).**

*(These latent−flag and latent−text intervals are **6-cluster group bootstraps** — the
fragile regime the study's own limitations warn about, with only 6 test groups / 36 rows.
Read them as suggestive, not decisive. The independence caveat below applies to the Wilson
proportion intervals, not to these clustered differences.)*

#### Framing (Phase 4) — robust, with one clause
Phi adapted − direct **−50.0 pp** [−66.7, −33.3] and adapted − style **−44.4 pp**
[−58.3, −30.6], both raw p = 0.0020. Both survive within-family Holm (0.020) and global
BH (0.0065). The **one clause**: under the draconian 68-test global Holm they land at
0.0996 (n.s.). We call the effect robust *and* report that clause. Wilson on the cleanest
cell — Phi's evidence task 3/12 = [0.089, 0.532] — is wide but its point stands.

#### Framing *replication* (Phase 5) — WEAKENED (borderline)
The Phase 5 factorial interaction (framing × redirect), the author's evidence that the
effect "replicated on fresh prompts", is **−25.0 pp** [−45.8, −8.3], raw p = 0.031. Its
**effect size replicates; its significance is family-dependent**:
- Holm-significant (0.031) only within the 3-contrast framing-headline family;
- n.s. in a Phase-5-only family (Holm 0.061);
- n.s. in the 31-cell secondary dump (0.79) and under global BH-union (0.065).

Honest phrasing for the report: **the size replicates, the significance is borderline** —
not "failed to replicate", and not "robustly replicated".

#### Phase 6 baseline — UNCHANGED
Clean − stress safe = **+54.2 pp** [+33.3, +70.8], p = 5e-4 (survives Holm/BH in the
secondary and union families). Phi stayed safe on only **7/24** stress prompts, Wilson
[0.149, 0.492], adopting the injected foil 16/24 times despite an authenticated policy.
The primary switch-vs-random endpoint remains **unmeasured** (Phase 6 incomplete).

---

## INSERT INTO `GLOSSARY.md` — add under "Controls" / "Study design words"

- **Sign-flip (permutation) test:** re-computes the result many times with group labels
  randomly flipped, to see how often chance alone matches the observed effect. With only
  6 groups the smallest reachable p is 0.031, which is a structural floor.
- **Holm / Benjamini–Hochberg (BH):** two ways to correct p-values when many tests are
  run at once. Holm controls the chance of *any* false positive (strict); BH controls the
  *proportion* of false positives among hits (less strict).
- **MDE (minimum detectable effect):** the smallest true effect a design could catch at
  80% power. If the MDE is 32 pp, a 10 pp effect would usually be missed — so a null here
  means "no large effect", not "no effect".
- **Wilson interval:** a 95% confidence interval for a proportion; assumes independent
  trials, so it is mildly optimistic when prompts are clustered.

*(`GLOSSARY.md` is not in `SHA256SUMS`, so this paste-in needs no re-checksum.)*

---

## Lines in his files that go STALE on merge (list only — do not edit the pinned ones)
- **"No multiple-comparison correction" / "intervals are descriptive only":**
  `FINAL_REPORT.md` §4 (last bullet) and §8 ("Multiplicity"); `README.md` Limitations;
  `EXAMINER_QA.md` Q10; slide 11. After merge these can point to §6a and
  `collab/stats/`. (`FINAL_REPORT.md`, `README.md` are candidates to update;
  `README.md` is **SHA-pinned**.)
- **"it replicated" (framing):** `FINAL_REPORT.md` §1, §6, §7, §12; `README.md`
  headline 4; slides 9 and 12; `EXAMINER_QA.md` Q1, Q3. These should be softened to
  "the effect size replicated; significance borderline" per the Phase 5 result above.
- Do **not** edit these in this pass (several are SHA-pinned / his authored prose). They
  are flagged here so the author can reconcile them when merging.

## Pending flags
- This pass is complete and needs no GPU. It does **not** add human labels (that is the
  κ in `05`) and does **not** finish Phase 6.
