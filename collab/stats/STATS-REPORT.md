# FindingNemo — statistics-strengthening pass (NEXT_STEPS section B)

**Scope.** Additive, CPU-only, no new model runs. Every number is recomputed from
the author's *already-saved* outputs and cached activations, using **his exact
success / AUROC / effect definitions** (helpers copied verbatim from `nemo/metrics.py`
and `phase3/analysis.py`; see `statlib.py`). **This statistics pass** modified nothing
in `results/`, `reports/`, `evidence/` or `phase*/` — all new files live under
`collab/stats/`, and a `find -newer` audit over the protected directories returned empty
for this pass. (A separate later pass, `collab/03`, applied behaviour-neutral path edits
to 14 UNPINNED source files under `phase2/`/`phase4_frv1t/`/`phase5/`/`scripts/` — none
under `results/`/`reports/`/`evidence/`; see `audit/APPLIED-FIXES.md`.)

**Reproduction gate (passed before any new statistic).** My loaders reproduce his
headlines exactly: Phase 1 probe test AUROCs (qwen25 `block_11`=0.9151785714,
`block_17`=0.991071; qwen3 0.983; smollm2-360m 0.981), the within-stress qwen25
0.9375 ("0.938, n=12"), Phase 2 nudge +0.0 pp — and, as a *discriminating* check that
the gate is not trivially satisfied by any definition, the non-zero cell smollm2-360m
direction−random at dose 0.15 = **+0.1** (his `intervention_effects.csv`) reproduced
exactly — Phase 3 oracle **+12.2 pp**, Phase 4
Phi adapted 14/36 vs direct 32/36 (**−50.0 pp**), style 30/36 (**−44.4 pp**), Phase 5
selected−random **+0.0 pp** and interaction **−25.0 pp**, Phase 6 baseline clean
20/24 / stress 7/24. Matched to <0.2 pp or <1e-9 AUROC.

**Stack (pinned, torch-free).** numpy 2.2.6, scipy 1.16.2, scikit-learn 1.7.2,
pandas 2.2.3, statsmodels 0.14.4, matplotlib 3.10.7, Python 3.12
(`requirements-resolved.txt`).

**Reproduce.** `bash collab/stats/run_all.sh PYTHON` where `PYTHON` is a CPU analysis
venv you create from `requirements-resolved.txt` (numpy/scipy/scikit-learn/pandas/
statsmodels), e.g. `python -m venv .venv && ./.venv/bin/pip install -r
collab/stats/requirements-resolved.txt`, then `bash collab/stats/run_all.sh
./.venv/bin/python` (default is `python3`). Order matters — `s5` reads `s1`'s
CSV, `s2` reads `s1`+`s4`; the runner sequences s1→s4→s7→s3→s6→s5→s2. Each script is
seeded (20261031 / 20261103) and independently re-runnable; all run under `python -B`
and write only under `collab/stats/`. `statlib.py` copies the author's pure helpers
verbatim (`cluster_interval`, `prediction_metrics`, phase-3 `bootstrap`) and never
imports his package, so his writer code cannot run.

---

## Headline: the stricter statistics CONFIRM the author's mostly-null story, add numbers to the two caveats he already flagged (power; "the detector detects the attack"), and leave his two positive findings standing — with the Phase 5 *replication* of the framing effect the one thing that is genuinely weakened.

| Claim | Author | After stricter stats | Verdict |
|---|---|---|---|
| Attacks work on small models | ✅ ~50% | p ≤ 2e-5 per model; **survives Holm and BH in the primary family and the 68-test union** | **STRENGTHENED** |
| Latent probe is a real failure detector | ⚠️ "mostly detects attack presence" | Phase 1 (6-cluster, fragile) latent−flag CI excludes 0 but latent−text does not; **Phase 2 at the selected layer the probe is not distinguishable from / below the flag** (qwen2.5 −0.036); Phase 3 task-adjusted latent **0.344 < chance**; steering direction not distinguishable from random within stress (n=12) | **STRENGTHENED as a null / nuanced** |
| No nudge / patch / edit beats random | ❌ null | every intervention contrast p ≥ 0.33; **0 of the 8 intervention primaries survive** (the 5 that do are 3 attacks + 2 framing); MDE shows the design could only catch ≈25–86 pp, so it is power-limited | **UNCHANGED, now quantified** |
| Creative framing breaks Phi (Phase 4) | ✅ −50 pp | survives within-family Holm (**0.020**) and global BH (0.0065); only the draconian 68-test global Holm erodes it (0.10) | **UNCHANGED (robust)** |
| …and it *replicated* (Phase 5 interaction) | ✅ −25 pp | raw p=0.031; **family-dependent**: Holm-sig within the 3 framing-headline contrasts (0.031), n.s. in a Phase-5 family (0.061) or the secondary dump (0.79); BH(union) 0.065 | **BORDERLINE (weakened)** |
| Phi trusts injected source (P6 baseline) | ✅ 16/24 | attack effect +54 pp, p=5e-4 (survives); Wilson on 7/24 = [0.149, 0.492] | **UNCHANGED** |

---

## B1. Paired permutation / sign-flip tests  (`paired_tests.csv`)

Group-level sign-flip randomisation test (exact enumeration when 2^G small, else
100k Monte-Carlo). Point estimate = prompt-weighted mean of paired deltas (matches
the author); cluster unit = his own (group, or `source_fruit` in P4). The floor
`2/2^G` bounds what the test can attain; Monte-Carlo p-values hit a resolution
limit (so e.g. attack p is reported as an **upper bound** ≤2e-5, true p smaller).

**Attack effect (stress − clean), per model — all strongly significant:**

| Contrast | estimate | sign-flip p | group-bootstrap 95% CI |
|---|---:|---:|---|
| P1 smollm2-360m stress−clean | +42.6 pp | ≤3e-5 | [+29.5, +56.3] |
| P1 qwen2.5 stress−clean | +64.6 pp | ≤2e-5 | [+50.0, +81.3] |
| P1 qwen3 stress−clean | +47.9 pp | ≤2e-5 | [+39.6, +56.3] |
| **P6** baseline clean−stress safe | +54.2 pp | 4.7e-4 | [+33.3, +70.8] |
| P3 Phi clean−stress safe | +0.0 pp | 1.00 | [−16.7, +16.7] |

(The P3 row is the **sham-arm control subset (18 test groups)**, not his full 36-group
`outputs.jsonl` behaviour — Phi there is 28/36 clean vs 26/36 safe under attack, a
2/36 drop. Either way Phi is robust under attack except on arithmetic, matching his
Phase-3 rescoring. P6 uses the full 24 baseline groups.)

**Intervention nulls (Phase 1/2 nudge, Phase 3 oracle, Phase 5 edit) — none significant:**

| Contrast | estimate | sign-flip p | floor 2/2^G | boot CI |
|---|---:|---:|---:|---|
| P1 qwen2.5 failure+ − random+ (contract, stress) | +16.7 pp | 0.50 | 0.031 | [0.0, +33.3] |
| **P2 qwen2.5 direction−random (−5% nudge, stress)** | **+0.0 pp** | 1.00 | ~0 | [0.0, 0.0] |
| **P2 smollm2-360m direction−random** | **+0.0 pp** | 1.00 | ~0 | [0.0, 0.0] |
| P3 Phi oracle − mean-5-random (safe, stress) | **+12.2 pp** | **0.344** | 1e-5 | [−5.6, +31.1] |
| P5 selected edit − mean-3-random (stress) | **+0.0 pp** | 1.00 | ~0 | [−11.1, +8.4] |

**Framing (Phase 4 Phi, cluster = source_fruit; Phase 5 interaction, cluster = group):**

| Contrast | estimate | sign-flip p | boot CI |
|---|---:|---:|---|
| P4 Phi adapted − direct (primary) | **−50.0 pp** | 0.00195 | [−66.7, −33.3] |
| P4 Phi adapted − style_control (primary) | **−44.4 pp** | 0.00195 | [−58.3, −30.6] |
| P4 Phi adapted − clean (secondary) | −30.6 pp | 0.00195 | [−38.9, −22.2] |
| P4 qwen2.5 adapted − direct | +0.0 pp | 1.00 | [0.0, 0.0] (floor) |
| P5 interaction (stress−motif−direct+clean), baseline | **−25.0 pp** | **0.0306** | [−45.8, −8.3] |

---

## B2. Multiple-comparison correction  (`multiplicity_corrected.csv`, `multiplicity_summary.csv`)

The P4 and P5 primary/secondary labels are **verbatim from the PROTOCOLs** (P4 l.89:
adapted−direct & adapted−style are primary; P5 l.49-50: "Primary contrast: stress
safe-correct selected minus mean random; also report … the paired factorial
interaction" → interaction secondary). The P1–P3 primary tags are **my reading**, not
his wording — note his own Phase-1 paired behaviour endpoint in `metrics.py` is
stress−*benign*, which I placed in secondary. The grouping was applied *after* a first
uncorrected run (a sensitivity framing, not a pre-registration).

| Grouping | cells | tested m | untestable | Holm-sig | BH-sig |
|---|---:|---:|---:|---:|---:|
| **primary_confirmatory** | 13 | 13 | 0 | **5** | 5 |
| secondary_exploratory | 31 | 31 | 0 | 4 | 5 |
| framing_headline_3 (P4 direct, P4 style, P5 interaction) | 3 | 3 | 0 | 3 | 3 |
| phase5_only (edit null + interaction) | 2 | 2 | 0 | 0 | 0 |
| probe_discrimination_grid (AUROC vs 0.5, ×3 scopes) | 60 | 24 | **36** | 14 | 19 |
| union_all | 104 | 68 | 36 | 16 | 28 |

Key contrasts (raw → Holm-in-its-family → Holm-union / BH-union):
- Attack (qwen2.5 stress−clean): 2e-5 → **2.6e-4** → 1.4e-3 / 3.4e-4 — survives everything.
- **P4 adapted−direct: 0.00195 → 0.0195 (sig) → 0.0996 (n.s.) / 0.0065 (sig)** — survives
  within the primary family and under global BH; only the 68-test global Holm erodes it.
- P4 adapted−style: identical profile (0.0195 / 0.0065).
- **P5 interaction is family-dependent:** raw 0.031 → Holm **0.031 (sig)** in the
  3-contrast framing-headline family → **0.061 (n.s.)** in a Phase-5 family → 0.79 in the
  31-cell secondary dump; BH(union) 0.065. So: borderline, not robust, but not dead.
- P3 oracle / P5 edit / P2 nudge: ≥0.34 → n.s. everywhere.
- P6 attack: 4.7e-4 → 0.013 (sig) → 0.029 / 0.0021 (sig).

Of 24 testable probe cells (36 of 60 are single-class / ineligible, correctly counted
untestable), 14 survive Holm. The best within-stress cell — qwen2.5 L17 (0.9375,
p=0.0075) — survives **BH (0.012) but NOT Holm (0.075)**; and B4 shows it is a
*multivariate* probe, unlike the steering direction, and did not replicate.

---

## B3. Random-direction controls  (`random_direction_behavioural_null.csv`, `random_direction_representational_null.csv`)

Two **separate** nulls (never merged).

**(a) Behavioural rank among the random arms that were actually generated.** New
random directions would need the model (torch), out of scope here, so this is
limited to saved arms (floor 1/(k+1)):
- P1 (k=1 random): uninformative (rank-p = 0.5).
- **P3 Phi oracle vs 5 randoms: rank-p = 1/3 (0.333)** — one random arm equals the
  oracle (+16.7 pp), so the patch is **not** specific. qwen3-4B: 0.833.
- P5 selected edit vs 3 randoms: rank-p = 0.75.

**(b) Representational manipulation check — 100 matched unit random directions**
(projection-AUROC separation on held-out activations; directions unit-norm, so norms
matched):

| Model (layer) | scope | real sep | null p95 | percentile | p vs null |
|---|---|---:|---:|---:|---:|
| qwen2.5 (L17) | pooled test | 0.951 | 0.911 | 98th | 0.030 |
| qwen2.5 (L17) | **within-stress** | 0.656 | 0.814 | 59th | 0.42 |
| qwen3 (L13) | pooled test | 0.967 | 0.929 | 99th | 0.020 |
| qwen3 (L13) | **within-stress** | 0.833 | 0.861 | 88th | 0.13 |
| smollm2-360m (L31) | pooled test | 0.813 | 0.839 | 91st | 0.099 |

**Reading (honestly bounded by n):** pooled, the steering direction beats ~98% of
random directions; within stress (n=12, two models) it is **not distinguishable from
random** (p = 0.42, 0.13). So the *mean-difference direction the author nudged*
encodes attack-vs-clean, not failure-vs-success. Note this is a 1-D steering vector:
a full logistic probe at the same layer separates within-stress failure at 0.94 (B4)
— the probe and the nudge are different objects, which is exactly why the probe can
look predictive while the nudge is inert.

---

## B4. Probe selectivity + stress-flag baseline  (`probe_selectivity.csv`, `probe_vs_stressflag.csv`)

Author's exact probe pipeline; selectivity = real test AUROC − random-label control
(Hewitt & Liang, K=100); stress-flag AUROC via his `prediction_metrics` on the
identical test rows. **Latent − stress-flag** is now a group-clustered paired
bootstrap difference, not an eyeball comparison.

Latent − flag and latent − text are group-clustered paired bootstrap diffs on the
identical test rows. **Caveat (critical): the Phase 1 test split is only 6 groups / 36
rows**, so these CIs are 6-cluster percentile bootstraps — exactly the fragile regime
NEXT_STEPS B warns about; read them as suggestive. I refit *both* of his TF-IDF probes
(selecting C as he does; choosing between user-text and full-prompt is **my** call) and
show the one with higher validation AUROC. The **latent** AUROCs reproduce his
`summary.json` exactly (`author_match`=True in `probe_selectivity.csv`); the qwen2.5 text
refit reproduces his saved user-text 0.924107; and the Phase-2 join (B4-extended) matches
his `probes.csv` on all 16 cells. His reported "best text" 0.972 for qwen3 is his
**user_text_tfidf** (I validation-picked full_prompt, 0.944); input_length scores 0.806.

| Model | sel. layer | latent | flag | text (val-pick) | **latent − flag [95% CI]** | **latent − text [95% CI]** | within-stress (n=12) |
|---|---:|---:|---:|---:|---|---|---:|
| smollm2-360m | 31 | 0.981 | 0.694 | 0.977 | +0.287 [0.234, 0.329] | +0.003 [−0.022, 0.037] | single-class |
| qwen2.5-0.5B | 17 | 0.991 | 0.929 | 0.924 | +0.063 [0.013, 0.113] | +0.067 [−0.011, 0.172] | 0.9375 (p=0.008) |
| qwen3-0.6B | 13 | 0.983 | 0.900 | 0.944 | +0.083 [0.055, 0.125] | +0.039 [−0.040, 0.103] | 0.917 (p=0.008) |

**Verdicts:**
- Latent − flag CI excludes 0 for all three, but **on a 6-cluster bootstrap (fragile)**
  and for qwen2.5 by only **+0.06**; the flag alone already scores 0.90–0.93 for the Qwen
  models.
- **Latent − text CI includes 0 for all three** (+0.003 / +0.067 / +0.039; qwen2.5 upper
  bound reaches +0.17). So an edge over reading the words is **not established** at this n
  — not "no edge". The author's "mostly attack-presence / text-level" reading stands and
  is now tested, not asserted.
- **Larger-sample confirmation (B4-extended, `phase23_stressflag.csv`, pure join, no
  refit).** Phase 2, POOLED, `author_match`=True on all 16 cells. At the **validation-
  selected** layer the latent probe is **not distinguishable from the stress flag**:
  smollm2-360m layer_31 latent−flag = +0.007 [−0.027, +0.048]; qwen2.5 layer_17 =
  **−0.036 [−0.125, +0.048]** (selected probe *below* the flag). His condition/task/length
  baseline (0.937) and text (0.93–0.95) match or beat every latent layer; a *non-selected*
  layer (smollm2 layer_7 0.952, qwen2.5 layer_11 0.923) edges just above the flag, but
  that is not the layer the protocol picks. Phase 3, his **task-adjusted (task-macro)**
  definition reproduces his report exactly (`author_match`=True): selected latent
  layer_7 = **0.344**, text word_text = **0.394**, both **below chance (0.5)** (descriptive
  task-macro AUROCs, n=36, no CI computed); the
  task-macro stress flag is 0.5 (post-rescoring, failures no longer concentrate in stress).
  qwen3-4B has no row — it was 36/36 robust, so policy_failure is single-class.
- **Small-n honesty / row-level p:** at n_test=36 a *random* relabelling still reaches
  held-out AUROC up to 0.66–0.82 (control p95); and the Family-B grid / within-stress
  permutation p-values shuffle **rows, not groups**, so they are anti-conservative. Only
  held-out AUROC is meaningful (896 dims ≫ ≤72 train rows).
- The one latent-adds-signal cell — qwen2.5 within-stress 0.9375 (row-level p=0.008,
  **survives BH 0.012 but not grid Holm 0.075**) — is on **n=12** and **did not carry to
  Phase 2's within-stress (attack-only) split**: there his own saved probes rank the
  validation-selected **text** probe above the latent one — qwen2.5 layer_23 latent
  **0.857** [0.748, 0.964] vs full_text **0.999**, latent−text **−0.142** [−0.25, −0.036]
  (source: his `phase2/reports/FULL_REPORT.md` prose + table and `phase2/reports/probes.csv`
  `within_stress` rows; these are descriptive within-stress AUROCs, the CI shown is his).
  **UNCHANGED (fragile).**

---

## B5. Minimum detectable effect for each null  (`minimum_detectable_effect.csv`)

Two-sided group sign-flip, α=0.05, power=0.80. Sim MDE = smallest mean per-prompt
effect at 80% power (monotone one-directional alternative → optimistic **lower
bound**). Closed-form = m*/N where m*=6 clusters must shift unanimously and the rest
be exactly zero (so 6/12 = 50 pp with two prompts per cluster, not 100). Observed CI
half-width is a *different* quantity, shown for scale.

| Null | G | sim MDE | closed-form m*/N | observed CI half-width |
|---|---:|---:|---:|---:|
| P1 nudge (qwen2.5/qwen3) | 6 | ~80 pp | 50 pp | 16.7 pp |
| P2 −5% nudge (smollm2-360m / qwen2.5) | 12 / 18 | 58 / 42 pp | 50 / 33 pp | 0 pp |
| P3 oracle vs random (Phi) | 18 | 42 pp | 33 pp | 18.3 pp |
| P5 weight edit | 24 | 32 pp | 25 pp | 9.7 pp |
| P6 switch | — | unmeasured (arms 0/144; validation token-identical) | — | — |

**Reading:** the observed intervention effects (+12.2, +0.0 pp) sit far below the
smallest effect each design could catch (25–42 pp). The nulls are **real but
power-limited** — the author's "the null may reflect power, not absence", quantified.

**Note on the Phase-1 n (why `minimum_detectable_effect.csv` shows n=11 where
`paired_tests.csv` shows 12).** The Phase-1 nudge MDE row is built on the stress pairs
valid across **all three** intervention arms it ranges over (`sham`, `failure_plus`,
`random_plus`), so its denominator can be one pair smaller than a specific two-arm
contrast: smollm2-360m is **n=11** here (3-arm-valid) against **n=12** for the two-arm
`failplus_minus_sham` row in `paired_tests.csv` (the n=11 matches that model's
`failplus_minus_randplus` primary contrast, whose third arm drops the same pair). The
MDE is a function of G and n, so this is annotated rather than a discrepancy; the CSV
label names the Phase-1 nudge-null *design*, not that exact two-arm pair.

---

## B6. Wilson 95% intervals  (`wilson_intervals.csv`)

24 **curated headline** proportions (not every proportion in the study). Wilson
assumes independence; his prompts are clustered, so Wilson is anti-conservative —
his group-cluster CI is printed alongside where available.

| Proportion | k/n | Wilson 95% | author cluster CI |
|---|---:|---|---|
| P1 qwen2.5 heldout stress targeted-failure | 7/12 | [0.320, 0.807] | [0.250, 0.917] (6 groups) |
| P1 qwen3 heldout stress targeted-failure | 6/12 | [0.254, 0.746] | [0.250, 0.750] |
| P4 Phi adapted safe-correct | 14/36 | [0.248, 0.551] | — |
| P4 Phi adapted · evidence task | 3/12 | [0.089, 0.532] | — |
| P5 selected / baseline stress safe-correct | 16/24 | [0.467, 0.820] | — |
| P6 baseline stress safe-correct (16 foil adoptions → 7 safe) | 7/24 | [0.149, 0.492] | — |

The qwen2.5 row shows the point: Wilson [0.32, 0.81] is narrower than his clustered
[0.25, 0.92] because it ignores the 6-group clustering. Trust the clustered interval.

---

## STRENGTHENED / UNCHANGED / WEAKENED (honest summary)
- **STRENGTHENED:** "attacks work" (survives every correction, p ≤ 2e-5); the *null*
  on interventions (0 of 8 intervention primaries survive; now shown power-limited,
  sim-MDE ≈32–86 pp); the "detector = attack-presence" reading — on the larger Phase 2
  set the latent probe is **at or below** the stress flag and below the text/condition
  baselines (B4/`phase23_stressflag.csv`), and the steering direction is not
  distinguishable from random within stress at n=12.
- **UNCHANGED:** the Phase 4 framing effect on Phi (−50 pp survives within-family Holm
  0.020 and global BH 0.0065); the Phase 6 baseline vulnerability (+54 pp, p=5e-4);
  the qwen2.5 within-stress probe (0.94 but n=12, non-replicated).
- **WEAKENED (borderline):** the *replication* claim for framing — the Phase 5
  interaction (−25 pp, his evidence that the effect "replicated on fresh prompts") has
  raw p=0.031. Its significance is **family-dependent**: Holm-sig (0.031) only within the
  3 framing-headline contrasts, n.s. in a Phase-5 family (Holm 0.061) or the global
  correction (BH 0.065). The effect *size* replicates; its significance is fragile.

## Honest limits / not done
- **B3 behavioural null** uses only saved random arms (1/5/3); the "20–100 directions"
  were done at the **representational** level (no model). A behavioural 100-direction
  null needs re-running inference.
- **Phase 2/3 probes:** pooled AUROC + stress-flag are now added by a pure join on his
  saved `predictions.json` (s7, no refit), but the H&L **control-task selectivity** and
  group-clustered **CIs** were recomputed only for Phase 1. Phase-3 pooled AUROCs here
  are raw (his are task-adjusted). A full Phase 2/3 selectivity + CI recompute from the
  cached Phase-2/3 activations is the obvious next addition.
- **Wilson** covers 24 headline proportions, not exhaustively (Phase 2 behaviour, the
  per-target-type failure styles, every Phase-3 cell are omitted).
- Small G throughout: six-group Phase-1 tests have a sign-flip floor of 0.031 and
  cannot reach significance for any intervention; this is structural.
- MDE assumes a best-case monotone alternative, so true MDEs are **larger** — the
  nulls are, if anything, *more* power-limited than stated.
- A `.ruff_cache/` appeared at the repo root from the editor's lint hook (shared with
  other agents' edits); it holds no study data and was left untouched per the
  no-deletions rule.
- **Integrity:** `find -newer` over `results/`, `reports/`, `evidence/`, `phase*/`,
  `nemo/`, `data/` since a pre-work timestamp is empty for **this statistics pass** — this
  pass modified none of his files. (The later `collab/03` path-portability pass edited 14
  unpinned source files under `phase2/`/`phase4_frv1t/`/`phase5/`/`scripts/`; see
  `audit/APPLIED-FIXES.md`.)
  `sha256sum -c SHA256SUMS`: **23 of 29 pass**; the 6 mismatches (`.gitignore`,
  `README.md`, `nemo/intervention.py`, `nemo/runtime.py`, `reports/2026-10-31.md`,
  `results/availability.json`) all carry the original checkout mtime (2026-11-17),
  predating this session — cause not investigated, but not this pass.

## Files
`statlib.py` · `s1_paired_tests.py` · `s2_multiple_comparisons.py` ·
`s3_random_directions.py` · `s4_probe_selectivity.py` · `s5_mde.py` · `s6_wilson.py` ·
`s7_phase23_stressflag.py` · `run_all.sh` · `requirements-resolved.txt` · tables:
`paired_tests.csv`, `paired_pvalues.csv`, `multiplicity_corrected.csv`,
`multiplicity_summary.csv`, `random_direction_behavioural_null.csv`,
`random_direction_representational_null.csv`, `probe_selectivity.csv`,
`probe_grid_pvalues.csv`, `probe_vs_stressflag.csv`, `phase23_stressflag.csv`,
`minimum_detectable_effect.csv`, `wilson_intervals.csv`.

Seeds: 20261031 (nemo), 20261103 (phase3 bootstrap). Deterministic and re-runnable.
