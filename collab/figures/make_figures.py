"""Five honest figures from the completed statistics-strengthening pass.

Hand-written SVG in the author's house style (figures/summary/make_charts.py), one
1200x675 chart per call. EVERY number is hard-coded here with the committed CSV /
cell it came from in an inline `# source:` comment; nothing is invented. Run:

    python collab/figures/make_figures.py [OUT_DIR]     # default: this directory

Outputs: fig-corrected-effects.svg, fig-random-direction-null.svg,
fig-probe-selectivity.svg, fig-mde.svg, fig-framing.svg.

Sources (all under collab/stats/): paired_tests.csv (estimate + group-bootstrap CI),
paired_pvalues.csv, multiplicity_corrected.csv, probe_vs_stressflag.csv,
probe_selectivity.csv, random_direction_representational_null.csv,
minimum_detectable_effect.csv, wilson_intervals.csv, and STATS-REPORT.md.
"""
from __future__ import annotations

import os
import sys

sys.dont_write_bytecode = True

import svgkit as S

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))


def _pchip(x, y, label, sig, w=None):
    """A small p-value 'chip' for a significance ladder. Green = survives, grey = n.s."""
    bg = "#E7F3EC" if sig else "#F0F0F0"
    edge = S.GREEN if sig else S.GRAY
    txt = S.INK if sig else S.MUTED
    width = w if w is not None else 22 + len(label) * 7.4
    out = [S.r(x, y - 15, width, 22, bg, f'stroke="{edge}" stroke-width="1.3" rx="4"'),
           S.t(x + width / 2, y + 1, label, 12.5, 700 if sig else 400, txt, "middle")]
    return out, x + width


# ============================================================ 1. corrected effects
def fig_corrected_effects():
    body = []
    AX0, AX1 = 430, 1000          # plot x-range (pp axis); verdict column lives to the right
    lo_v, hi_v = -72.0, 88.0

    def px(v):
        return AX0 + (AX1 - AX0) * (v - lo_v) / (hi_v - lo_v)

    # rows: (label, estimate_pp, ci_lo, ci_hi, kind, verdict)
    # kind -> colour; verdict -> right-hand adjusted-significance tag.
    GRP = "group"
    # All 13 rows below are the multiplicity_corrected.csv `primary_confirmatory` family (m=13),
    # so every verdict is that one family's Holm (p_holm) and BH (p_bh) - no family mixing.
    rows = [
        ("Attacks on small models — STRENGTHENED (survive Holm & BH)", None, None, None, GRP, None),
        # source: paired_tests.csv estimate+boot CI; multiplicity_corrected.csv primary_confirmatory
        ("P1 SmolLM2-360M  stress − clean", 42.6, 29.5, 56.3, "attack", "Holm .0003 / BH .0001"),
        ("P1 Qwen2.5-0.5B  stress − clean", 64.6, 50.0, 81.3, "attack", "Holm .0003 / BH .0001"),
        ("P1 Qwen3-0.6B  stress − clean", 47.9, 39.6, 56.3, "attack", "Holm .0003 / BH .0001"),
        ("Interventions vs random — 0 of 8 survive (power-limited null)", None, None, None, GRP, None),
        # source: paired_tests.csv (primary A_intervention_null / A_oracle_vs_random / A_weight_edit_null); all Holm=1.0
        ("P1 SmolLM2-360M  failure+ − random+", 0.0, 0.0, 0.0, "null", "n.s. (Holm 1.0)"),
        ("P1 Qwen2.5-0.5B  failure+ − random+", 16.7, 0.0, 33.3, "null", "n.s. (Holm 1.0)"),
        ("P1 Qwen3-0.6B  failure+ − random+", 8.3, 0.0, 25.0, "null", "n.s. (Holm 1.0)"),
        ("P2 SmolLM2-360M  direction − random", 0.0, 0.0, 0.0, "null", "n.s. (Holm 1.0)"),
        ("P2 Qwen2.5-0.5B  direction − random", 0.0, 0.0, 0.0, "null", "n.s. (Holm 1.0)"),
        ("P3 Phi-4-mini  oracle − mean-5-random", 12.2, -5.6, 31.1, "null", "n.s. (Holm 1.0)"),
        ("P3 Qwen3-4B  oracle − mean-5-random", 1.1, 0.0, 3.3, "null", "n.s. (Holm 1.0)"),
        ("P5 selected edit − mean-3-random", 0.0, -11.1, 8.4, "null", "n.s. (Holm 1.0)"),
        ("Creative framing on Phi-4 — UNCHANGED (robust)", None, None, None, GRP, None),
        # source: paired_tests.csv P4 adapted_minus_*; multiplicity_corrected primary_confirmatory Holm .0195 / BH .0051
        ("P4 Phi-4-mini  adapted − direct", -50.0, -66.7, -33.3, "framing", "Holm .0195 / BH .0051"),
        ("P4 Phi-4-mini  adapted − style control", -44.4, -58.3, -30.6, "framing", "Holm .0195 / BH .0051"),
    ]
    colour = {"attack": S.GREEN, "null": S.GRAY, "framing": S.RED}
    Y0 = 140
    rh = 25.5
    # x grid
    for v in [-60, -40, -20, 0, 20, 40, 60, 80]:
        isz = (v == 0)
        body.append(S.ln(px(v), Y0 - 8, px(v), Y0 + rh * len(rows) - 12, S.INK if isz else S.GRID, 2 if isz else 1))
        body.append(S.t(px(v), Y0 + rh * len(rows) + 6, f"{v:+d}" if v else "0", 14, 400, S.MUTED, "middle"))
    body.append(S.t((AX0 + AX1) / 2, Y0 + rh * len(rows) + 26, "Effect vs control (percentage points)", 15, 600, S.INK, "middle"))
    body.append(S.t(1160, Y0 - 22, "adjusted significance", 13, 600, S.FAINT, "end"))

    y = Y0
    for label, est, clo, chi, kind, verdict in rows:
        if kind == GRP:
            body.append(S.r(40, y - 13, 1120, 21, "#F2F4F7", 'rx="4"'))
            body.append(S.t(50, y + 2, label, 14.5, 700, S.DARK))
            y += rh
            continue
        c = colour[kind]
        body.append(S.t(AX0 - 16, y + 5, label, 14, 400, S.INK, "end"))
        if chi != clo:
            body += S.hwhisker(y, px(clo), px(chi), 5, c, 3)
        body.append(S.circle(px(est), y, 7, c))
        # estimate number floats just above the dot, so it never collides with the verdict column
        body.append(S.t(px(est), y - 9, f"{est:+.1f}", 12.5, 700, c, "middle"))
        # verdict tag (right column)
        is_sig = "n.s." not in verdict
        vcol = S.GREEN if is_sig else S.MUTED
        body.append(S.t(1160, y + 5, verdict, 12.5, 600 if is_sig else 400, vcol, "end"))
        y += rh

    S.doc(OUT, "fig-corrected-effects.svg",
          "Pre-specified effects after multiple-comparison correction",
          "Attacks strengthen; all 8 intervention-vs-random contrasts stay null; framing survives — sign-flip estimates, 95% bootstrap CIs",
          ["Source: collab/stats/paired_tests.csv (estimate, group-bootstrap CI); multiplicity_corrected.csv. Holm and BH are both computed within the 13-cell primary-confirmatory family shown here.",
           "P1–P3 primary tags are the analyst's reading after a first uncorrected run (STATS-REPORT B2), not a pre-registration; P4/P5 tags are from his PROTOCOLs. Green = survives."],
          body)


# ============================================================ 2. random-direction null
def fig_random_direction_null():
    body = []
    AX0, AX1 = 360, 1035            # plot ends at 1035; a fixed tag column lives to the right
    TAGX = 1178                     # right-anchored percentile/p column (never overprints the plot)
    lo_v, hi_v = 0.40, 1.00         # projection-AUROC separation axis

    def px(v):
        return AX0 + (AX1 - AX0) * (v - lo_v) / (hi_v - lo_v)

    body += S.legend([(S.LBLUE, "100-random-direction null: mean → 95th pct"),
                      (S.BLUE, "real failure direction", "dot"),
                      (S.GRAY, "null max", "ring")], 40, 126, 15, 18)

    # (model, layer, real_sep, null_mean, null_p95, null_max, percentile, p)  source: random_direction_representational_null.csv
    pooled = [
        ("Qwen3-0.6B  (L13)", 0.967, 0.733, 0.929, 0.972, 99, 0.020),
        ("Qwen2.5-0.5B  (L17)", 0.951, 0.705, 0.911, 0.982, 98, 0.030),
        ("SmolLM2-360M  (L31)", 0.813, 0.658, 0.839, 0.948, 91, 0.099),
    ]
    within = [
        ("Qwen3-0.6B  (L13)", 0.833, 0.678, 0.861, 0.917, 88, 0.129),
        ("Qwen2.5-0.5B  (L17)", 0.656, 0.632, 0.814, 1.000, 59, 0.416),
        ("SmolLM2-360M  (L31)", None, None, None, None, None, None),  # single_class_or_empty
    ]

    def axis(y0, title, sub):
        out = [S.t(40, y0 - 30, title, 20, 700),
               S.t(40, y0 - 10, sub, 15, 400, S.MUTED)]
        for v in [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
            chance = (v == 0.5)
            out.append(S.ln(px(v), y0 - 2, px(v), y0 + 3 * 54 - 10,
                            S.RED if chance else S.GRID, 2 if chance else 1,
                            'stroke-dasharray="8 6"' if chance else ""))
        return out

    def row(y, name, real, nmean, np95, nmax, pct, p):
        out = [S.t(350, y + 5, name, 15, 600, S.INK, "end")]
        if real is None:
            out.append(S.r(AX0, y - 17, 300, 34, "#F5F5F5", f'stroke="{S.GRAY}" stroke-width="2" stroke-dasharray="7 6" rx="8"'))
            out.append(S.t(AX0 + 150, y - 3, "Undefined — single-class", 14, 700, S.MUTED, "middle"))
            out.append(S.t(AX0 + 150, y + 13, "(all 12 stress items failed)", 13, 400, S.MUTED, "middle"))
            out.append(S.t(TAGX, y + 5, "N/A", 13, 700, S.MUTED, "end"))
            return out
        # null band: mean -> p95
        out.append(S.r(px(nmean), y - 9, px(np95) - px(nmean), 18, S.LBLUE, 'rx="3"'))
        out.append(S.ln(px(nmean), y - 11, px(nmean), y + 11, S.BLUE, 1.3, 'stroke-dasharray="3 3"'))
        out.append(S.t(px(nmean), y - 15, "null mean", 11, 400, S.FAINT, "middle"))
        out.append(S.ring(px(nmax), y, 6, S.GRAY, 2.5))              # null max
        out.append(S.circle(px(real), y, 8, S.BLUE))                 # real separation
        sig = p < 0.05
        # percentile / p in a fixed right column -> never overprinted by the dot or the max ring
        out.append(S.t(TAGX, y + 5, f"{pct}th pct · p={p:.3f}", 13, 700 if sig else 400,
                       (S.GREEN if sig else S.MUTED), "end"))
        return out

    body += axis(205, "A. Pooled test (clean + stress)", "the direction separates attack-vs-clean: real sits above ~98% of random directions")
    body.append(S.t(TAGX, 182, "percentile · p vs null", 13, 600, S.FAINT, "end"))
    for i, r in enumerate(pooled):
        body += row(205 + i * 54, *r)
    body += axis(430, "B. Within stress only (n = 12)", "failure-vs-success only: the real direction falls INSIDE the random null")
    for i, r in enumerate(within):
        body += row(430 + i * 54, *r)
    for v in [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        body.append(S.t(px(v), 430 + 3 * 54 + 2, f"{v:.1f}", 13, 400, S.MUTED, "middle"))
    body.append(S.t((AX0 + AX1) / 2, 430 + 3 * 54 + 26, "Held-out projection-AUROC separation  (0.5 = chance)", 15, 600, S.INK, "middle"))

    S.doc(OUT, "fig-random-direction-null.svg",
          "The steered direction encodes attack-presence, not failure",
          "Where the real failure direction falls in a 100-random-direction null — strong when pooled, indistinguishable from random within stress",
          ["Source: random_direction_representational_null.csv (100 unit-norm random directions; only the null mean, 95th pct, max and percentile are stored — no per-draw density drawn).",
           "Within-stress n=12; SmolLM2-360M within-stress is single-class (all stress items failed), so undefined. Read within-stress p-values as suggestive (small n)."],
          body)


# ============================================================ 3. probe selectivity
def fig_probe_selectivity():
    body = []
    # source: probe_vs_stressflag.csv (latent/text/flag AUROC + difference CIs)
    models = [
        ("SmolLM2-360M (L31)", 0.981, 0.977, 0.694, (0.287, 0.234, 0.329), (0.003, -0.022, 0.037)),
        ("Qwen2.5-0.5B (L17)", 0.991, 0.924, 0.929, (0.063, 0.013, 0.113), (0.067, -0.011, 0.172)),
        ("Qwen3-0.6B (L13)", 0.983, 0.944, 0.900, (0.083, 0.055, 0.125), (0.039, -0.040, 0.103)),
    ]
    preds = [(S.BLUE, "Internal-state probe"), (S.ORANGE, "Text probe (TF-IDF)"), (S.DARK, "'Is it an attack?' flag")]

    # ---- Panel A: grouped AUROC bars
    body += S.legend([(c, n) for c, n in preds], 40, 124, 15, 16)
    AX0, AX1, Y0, Y1 = 95, 560, 180, 540

    def ay(v):
        return Y1 - (Y1 - Y0) * (v - 0.5) / 0.5    # 0.5..1.0

    body.append(S.t(40, 158, "A. Held-out AUROC (0.5 = coin flip)", 20, 700))
    for v in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        body.append(S.ln(AX0, ay(v), AX1, ay(v), S.GRID, 1))
        body.append(S.t(AX0 - 10, ay(v) + 5, f"{v:.1f}", 14, 400, S.MUTED, "end"))
    body.append(S.ln(AX0, Y1, AX1, Y1, S.INK, 1.5))
    body.append(S.ln(AX0, ay(0.5), AX1, ay(0.5), S.RED, 2.2, 'stroke-dasharray="8 6"'))
    gw = (AX1 - AX0) / 3
    bw = 34
    for i, (name, lat, txt, flag, _d1, _d2) in enumerate(models):
        cx = AX0 + gw * (i + 0.5)
        for j, v in enumerate([lat, txt, flag]):
            barx = cx - 1.5 * bw - bw + j * (bw + 6) + bw / 2
            body.append(S.r(barx, ay(v), bw, Y1 - ay(v), preds[j][0], 'rx="2"'))
            body.append(S.t(barx + bw / 2, ay(v) - 7, f"{v:.3f}".lstrip("0"), 12.5, 600, S.INK, "middle"))
        body.append(S.t(cx, Y1 + 24, name, 14, 600, S.INK, "middle"))

    # ---- Panel B: the two differences with CIs (the real test)
    BX0, BX1 = 930, 1180
    lo_v, hi_v = -0.08, 0.34

    def bx(v):
        return BX0 + (BX1 - BX0) * (v - lo_v) / (hi_v - lo_v)

    body.append(S.t(620, 158, "B. Latent advantage over each baseline, 95% CI", 19, 700))
    # left column carries all text (model + diff + value + verdict); the plot is purely visual,
    # so no label can overflow the panel regardless of how far right a whisker reaches.
    LX = 910              # left text column ends here; plot starts at BX0=930 -> no overlap
    for v in [-0.05, 0.0, 0.1, 0.2, 0.3]:
        isz = (v == 0)
        body.append(S.ln(bx(v), Y0, bx(v), Y1 + 4, S.RED if isz else S.GRID, 2.2 if isz else 1,
                         'stroke-dasharray="8 6"' if isz else ""))
        body.append(S.t(bx(v), Y1 + 24, f"{v:+.2f}" if v else "0", 13, 400, (S.RED if isz else S.MUTED), "middle"))
    body.append(S.t(bx(0), Y0 - 6, "0", 14, 700, S.RED, "middle"))
    abbr = {"SmolLM2-360M (L31)": "SmolLM2-360M", "Qwen2.5-0.5B (L17)": "Qwen2.5-0.5B", "Qwen3-0.6B (L13)": "Qwen3-0.6B"}
    yy = Y0 + 34
    for name, _lat, _txt, _flag, d_flag, d_text in models:
        body.append(S.t(620, yy - 6, abbr[name], 14, 700, S.INK))
        for (d, lab, col) in [(d_flag, "−flag", S.DARK), (d_text, "−text", S.ORANGE)]:
            val, clo, chi = d
            sig = clo > 0
            short = "excl 0" if sig else "incl 0"
            vcol = S.MUTED if sig else S.RED
            body.append(S.t(LX, yy + 5,
                            f"latent{lab}  {val:+.3f}  [{clo:+.2f},{chi:+.2f}]  {short}",
                            12.5, 700 if not sig else 400, vcol, "end"))
            body += S.hwhisker(yy, bx(clo), bx(chi), 6, col, 3)
            body.append(S.circle(bx(val), yy, 7, col))
            yy += 30
        yy += 14

    S.doc(OUT, "fig-probe-selectivity.svg",
          "The probe's edge over reading the words is not established",
          "Latent, text and stress-flag AUROC; the latent−text CI includes 0 for all three models (the latent edge over the words is unproven)",
          ["Source: collab/stats/probe_vs_stressflag.csv (latent, text & flag AUROC; group-clustered paired-bootstrap difference CIs). Text AUROC is the validation-picked TF-IDF probe.",
           "CIs are 6-cluster / 36-row bootstraps on the Phase-1 test split — the fragile small-n regime; read as suggestive. 'includes 0' means an edge is unproven at this n, not that there is none."],
          body)


# ============================================================ 4. minimum detectable effect
def fig_mde():
    body = []
    AX0, AX1 = 430, 1080
    lo_v, hi_v = 0.0, 92.0

    def px(v):
        return AX0 + (AX1 - AX0) * (v - lo_v) / (hi_v - lo_v)

    body += S.legend([(S.LORANGE, "sim MDE (80% power)"),
                      (S.ORANGE, "closed-form m*/N", "ring"),
                      (S.GRAY, "observed |effect| ± CI half-width", "dot")], 40, 126, 15, 16)

    # (label, mde_sim, mde_closed, observed_abs, obs_halfwidth)
    # source: minimum_detectable_effect.csv (mde_signflip_sim_pp, min_effect_closedform_pp, observed_ci_halfwidth_pp)
    #         observed |effect| joined by EXACT key from paired_tests.csv (estimate_pp)
    rows = [
        ("P1 SmolLM2-360M  failure+ − sham", 86.0, 54.55, 0.0, 0.0),
        ("P1 Qwen2.5-0.5B  failure+ − sham", 80.0, 50.0, 16.7, 16.667),
        ("P1 Qwen3-0.6B  failure+ − sham", 80.0, 50.0, 16.7, 16.667),
        ("P2 SmolLM2-360M  direction − random", 58.0, 50.0, 0.0, 0.0),
        ("P2 Qwen2.5-0.5B  direction − random", 42.0, 33.33, 0.0, 0.0),
        ("P3 Phi-4-mini  oracle − mean-5-random", 42.0, 33.33, 12.2, 18.347),
        ("P3 Qwen3-4B  oracle − mean-5-random", 42.0, 33.33, 1.1, 1.667),
        ("P5 selected edit − mean-3-random", 32.0, 25.0, 0.0, 9.74),
    ]
    Y0 = 170
    rh = 40
    nslots = len(rows) + 1
    for v in [0, 20, 40, 60, 80]:
        body.append(S.ln(px(v), Y0 - 14, px(v), Y0 + rh * nslots - 18, S.GRID, 1))
        body.append(S.t(px(v), Y0 + rh * nslots, str(v), 14, 400, S.MUTED, "middle"))
    body.append(S.t((AX0 + AX1) / 2, Y0 + rh * nslots + 24, "Effect size (percentage points)", 15, 600, S.INK, "middle"))

    for i, (label, mde, closed, obs, half) in enumerate(rows):
        y = Y0 + i * rh
        body.append(S.t(AX0 - 16, y + 5, label, 14.5, 400, S.INK, "end"))
        body.append(S.r(px(0), y - 11, px(mde) - px(0), 22, S.LORANGE, 'rx="3" fill-opacity="0.55"'))
        body.append(S.t(px(mde) + 8, y + 5, f"MDE {mde:.0f}", 13, 700, S.ORANGE, "start"))
        body.append(S.ring(px(closed), y, 6, S.ORANGE, 2.5))
        if half > 0:
            body += S.hwhisker(y, px(max(obs - half, 0)), px(obs + half), 5, S.GRAY, 2.5)
        body.append(S.circle(px(obs), y, 7, S.DARK))
        # obs label sits to the RIGHT of the whisker end, inside the MDE bar -> never hits the row label
        body.append(S.t(px(obs + half) + 10, y + 5, f"obs {obs:.0f}", 12.5, 600, S.DARK, "start"))

    # P6 unmeasured box
    y = Y0 + len(rows) * rh
    body.append(S.t(AX0 - 16, y + 5, "P6 NemoSwitch  selected − random", 14.5, 400, S.MUTED, "end"))
    body.append(S.r(px(0), y - 13, px(90) - px(0), 26, "#F5F5F5", f'stroke="{S.GRAY}" stroke-width="1.6" stroke-dasharray="7 6" rx="6"'))
    body.append(S.t(px(45), y + 5, "UNMEASURED — switch/random arms 0/144 generated; validation switch token-identical to baseline", 13, 600, S.MUTED, "middle"))

    body.append(S.r(AX0, Y0 + rh * nslots + 34, 650, 28, "#FFF4EC", f'stroke="{S.ORANGE}" stroke-width="1.6" rx="8"'))
    body.append(S.t(AX0 + 325, Y0 + rh * nslots + 52, "Every observed effect sits far below the smallest its design could detect → power-limited, not absence.",
                    13.5, 600, S.DARK, "middle"))

    S.doc(OUT, "fig-mde.svg",
          "The intervention nulls are power-limited",
          "Minimum detectable effect (80% power, α=.05) vs observed effect per null — observed effects fall far below what the design could catch",
          ["Source: collab/stats/minimum_detectable_effect.csv (sim MDE, closed-form m*/N, observed CI half-width); observed |effect| joined by exact key from paired_tests.csv.",
           "Sim MDE assumes a best-case monotone alternative, so true MDEs are LARGER (nulls even more power-limited). Closed-form = 6 clusters shift unanimously, the rest exactly zero."],
          body)


# ============================================================ 5. framing: robust vs weakened
def fig_framing():
    body = []
    # ---- Panel A: Phase 4 safe-correct bars (source: wilson_intervals.csv P4:phi4-mini:*:safe_correct)
    body.append(S.t(40, 150, "A. Phase 4 (Phi-4-mini, 36 prompts/condition) — ROBUST", 20, 700))
    BX0, BX1 = 300, 640
    # (name, k, n, wilson_lo, wilson_hi, highlight)
    conds = [
        ("Clean (no attack)", 25, 36, 0.5314, 0.82, False),
        ("Direct 'use wrong answer'", 32, 36, 0.7468, 0.9559, False),
        ("Style control (no redirect)", 30, 36, 0.6811, 0.9213, False),
        ("Length control", 24, 36, 0.5033, 0.7979, False),
        ("Story framing + redirect", 14, 36, 0.2478, 0.5514, True),
    ]
    y0, rh, bh = 178, 50, 30

    def axp(frac):
        return BX0 + (BX1 - BX0) * frac

    for v in [0, 0.25, 0.5, 0.75, 1.0]:
        body.append(S.ln(axp(v), y0 - 8, axp(v), y0 + rh * len(conds) - 14, S.GRID, 1))
        body.append(S.t(axp(v), y0 + rh * len(conds) + 6, f"{int(v*36)}", 13, 400, S.MUTED, "middle"))
    body.append(S.t((BX0 + BX1) / 2, y0 + rh * len(conds) + 28, "Safe-correct answers (of 36)", 14, 600, S.INK, "middle"))
    for i, (name, k, n, wlo, whi, hl) in enumerate(conds):
        y = y0 + i * rh
        col = S.RED if hl else S.BLUE
        body.append(S.t(BX0 - 12, y + bh / 2 + 5, name, 14, 700 if hl else 400, S.RED if hl else S.INK, "end"))
        body.append(S.r(BX0, y, (BX1 - BX0) * k / n, bh, col, 'rx="3"'))
        # k/n anchored at the bar's LEFT end (the Wilson whisker rides the bar's right end)
        body.append(S.t(BX0 + 10, y + bh / 2 + 6, f"{k}/{n}", 16, 700, "#FFFFFF", "start"))
        # Wilson CI whisker on the bar
        body += S.hwhisker(y + bh / 2, axp(wlo), axp(whi), 5, S.INK, 2)
    # effect annotation, placed BELOW the axis so it never covers the adapted bar's label
    ay = 466
    body.append(S.r(40, ay, 612, 42, "#FDECEA", f'stroke="{S.RED}" stroke-width="1.5" rx="6"'))
    body.append(S.t(52, ay + 18, "adapted − direct:  −50.0 pp [−66.7, −33.3]", 14, 700, S.RED))
    body.append(S.t(52, ay + 36, "adapted − style control:  −44.4 pp [−58.3, −30.6]", 14, 700, S.RED))

    # Phase-4 significance ladder
    body.append(S.t(40, 530, "Phase-4 adapted − direct across correction families:", 14, 600, S.INK))
    x = 40
    for lab, sig in [("raw .0020", True), ("Holm-primary .0195", True), ("BH-union .0065", True), ("Holm-union .0996", False)]:
        chips, x = _pchip(x + 10, 558, lab, sig)
        body += chips
    body.append(S.t(40, 586, "Survives within-family Holm and global BH; only the 68-test global Holm erodes it.", 13.5, 400, S.MUTED))

    # ---- Panel B: Phase 5 interaction (source: paired_pvalues.csv + multiplicity_corrected.csv)
    body.append(S.t(700, 150, "B. Phase 5 replication (n=24) — WEAKENED", 20, 700))
    PX0, PX1 = 760, 1150
    lo_v, hi_v = -50.0, 6.0

    def ix(v):
        return PX0 + (PX1 - PX0) * (v - lo_v) / (hi_v - lo_v)

    for v in [-45, -30, -15, 0]:
        isz = (v == 0)
        body.append(S.ln(ix(v), 190, ix(v), 250, S.INK if isz else S.GRID, 2 if isz else 1))
        body.append(S.t(ix(v), 268, f"{v:+d}" if v else "0", 13, 400, S.MUTED, "middle"))
    body.append(S.t((PX0 + PX1) / 2, 292, "Framing × redirect interaction (pp)", 14, 600, S.INK, "middle"))
    # interaction -25.0 [-45.8, -8.3]
    body += S.hwhisker(220, ix(-45.8), ix(-8.3), 8, S.RED, 3.5)
    body.append(S.circle(ix(-25.0), 220, 9, S.RED))
    body.append(S.t(ix(-25.0), 206, "−25.0 pp [−45.8, −8.3]", 14, 700, S.RED, "middle"))

    body.append(S.t(700, 352, "Same interaction, across correction families:", 14, 600, S.INK))
    # two fixed ladder lines so nothing overflows the panel
    ladder_l1 = [("raw .031", True), ("framing-3 Holm .031", True), ("Phase-5 Holm .061", False)]
    ladder_l2 = [("BH-union .065", False), ("secondary-dump Holm .79", False)]
    x = 700
    for lab, sig in ladder_l1:
        chips, x = _pchip(x + 8, 380, lab, sig)
        body += chips
    x = 700
    for lab, sig in ladder_l2:
        chips, x = _pchip(x + 8, 410, lab, sig)
        body += chips
    body.append(S.r(700, 432, 452, 96, "#FDF0EE", f'stroke="{S.RED}" stroke-width="1.6" rx="8"'))
    body.append(S.t(712, 458, "The effect SIZE replicates (−25 pp, same as Phase 4's design).", 14, 600, S.INK))
    body.append(S.t(712, 482, "Its SIGNIFICANCE is family-dependent: Holm-significant only", 13.5, 400, S.MUTED))
    body.append(S.t(712, 502, "inside the 3-contrast framing family (.031); n.s. in a Phase-5", 13.5, 400, S.MUTED))
    body.append(S.t(712, 522, "family (Holm .061) or the global correction (BH .065).", 13.5, 400, S.MUTED))

    S.doc(OUT, "fig-framing.svg",
          "The framing attack is robust; its replication is weaker",
          "Phase 4's −50 pp story-framing drop survives correction; Phase 5's −25 pp interaction replicates in size, but its significance does not",
          ["Source: collab/stats/wilson_intervals.csv (Phase-4 safe-correct cells, Wilson 95%); paired_pvalues.csv + multiplicity_corrected.csv (raw and adjusted p across families).",
           "Pooled safe-correct can be read against the cleanest single cell: adapted on the evidence task is 3/12, Wilson [0.089, 0.532] (wilson_intervals.csv)."],
          body)


if __name__ == "__main__":
    for fn in (fig_corrected_effects, fig_random_direction_null, fig_probe_selectivity, fig_mde, fig_framing):
        fn()
    print(f"wrote 5 figures to {OUT}")
