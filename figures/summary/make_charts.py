"""Generate FindingNemo summary charts as hand-written SVG (no matplotlib).

All numbers were read from the repo via the GitHub API and are hard-coded
below with their source paths, so the charts are reproducible without
re-downloading anything.
"""
import os
import sys
from xml.sax.saxutils import escape

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
INK = "#1A1A1A"
MUTED = "#555555"
FAINT = "#6B6B6B"
GRID = "#E3E3E3"
BLUE = "#2E6FBA"
LBLUE = "#9DC3E6"
ORANGE = "#E07B39"
LORANGE = "#F4C095"
GRAY = "#9A9A9A"
DARK = "#3D3D3D"
GREEN = "#3A9E5F"
RED = "#C8423B"
AMBER = "#D9A21B"


def t(x, y, s, size=18, weight=400, fill=INK, anchor="start", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{escape(str(s))}</text>')


def r(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0):.1f}" height="{max(h,0):.1f}" fill="{fill}" {extra}/>'


def ln(x1, y1, x2, y2, stroke=INK, w=1.5, extra=""):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{w}" {extra}/>'


def doc(name, title, subtitle, foot_lines, body):
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 675" width="1200" height="675" '
        f'font-family="{FONT}" role="img" aria-labelledby="t">',
        f'<title id="t">{escape(title)}</title>',
        r(0, 0, 1200, 675, "#FFFFFF"),
        t(40, 50, title, 30, 700),
        t(40, 84, subtitle, 19, 400, MUTED),
    ]
    parts += body
    y0 = 675 - 18 - 18 * (len(foot_lines) - 1)
    for i, fl in enumerate(foot_lines):
        parts.append(t(40, y0 + 18 * i, fl, 14, 400, FAINT))
    parts.append("</svg>")
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write("\n".join(parts))


def whisker(x, y_lo, y_hi, cap=7, stroke=INK, w=2):
    return [ln(x, y_lo, x, y_hi, stroke, w), ln(x - cap, y_lo, x + cap, y_lo, stroke, w),
            ln(x - cap, y_hi, x + cap, y_hi, stroke, w)]


def legend(items, x, y, size=17, gap=26):
    out = []
    for color, label, *style in items:
        kind = style[0] if style else "box"
        if kind == "box":
            out.append(r(x, y - 14, 18, 18, color, 'rx="3"'))
        elif kind == "dot":
            out.append(f'<circle cx="{x+9}" cy="{y-5}" r="8" fill="{color}"/>')
        elif kind == "ring":
            out.append(f'<circle cx="{x+9}" cy="{y-5}" r="7" fill="#FFFFFF" stroke="{color}" stroke-width="3"/>')
        out.append(t(x + 26, y, label, size))
        x += 26 + len(label) * size * 0.52 + gap
    return out


# ---------------------------------------------------------------- chart 1
def chart1():
    body = []
    X0, X1, Y0, Y1 = 120, 1160, 160, 545  # plot box; Y0 = top (100%), Y1 = bottom (0%)

    def py(v):
        return Y1 - (Y1 - Y0) * v / 100

    for v in range(0, 101, 25):
        body.append(ln(X0, py(v), X1, py(v), GRID, 1))
        body.append(t(X0 - 12, py(v) + 6, f"{v}%", 17, 400, MUTED, "end"))
    body.append(ln(X0, Y1, X1, Y1, INK, 1.5))
    body.append(t(46, (Y0 + Y1) / 2, "Attack success rate", 18, 600, INK, "middle",
                  f'transform="rotate(-90 46 {(Y0+Y1)/2:.0f})"'))
    body += legend([(BLUE, "Held-out test (unseen prompt groups)"), (LBLUE, "All splits (train + val + test)")], 470, 132, 17, 20)

    models = [
        ("SmolLM2-135M", None, None),
        ("SmolLM2-360M", (33.3, 0.0, 100.0, 3), (36.4, 15.0, 58.3, 22)),
        ("Qwen2.5-0.5B", (58.3, 25.0, 91.7, 12), (50.0, 35.4, 64.6, 48)),
        ("Qwen3-0.6B", (50.0, 25.0, 75.0, 12), (45.8, 37.5, 54.2, 48)),
        ("TinyLlama-1.1B", None, None),
    ]
    gw = (X1 - X0) / len(models)
    bw = 66
    for i, (name, held, allx) in enumerate(models):
        cx = X0 + gw * (i + 0.5)
        body.append(t(cx, Y1 + 30, name, 19, 600, INK, "middle"))
        if held is None:
            body.append(r(cx - 85, py(100) + 40, 170, 200, "#F5F5F5",
                          f'stroke="{GRAY}" stroke-width="2" stroke-dasharray="7 6" rx="8"'))
            body.append(t(cx, py(100) + 110, "Undefined", 20, 700, MUTED, "middle"))
            body.append(t(cx, py(100) + 140, "never gave the exact", 16, 400, MUTED, "middle"))
            body.append(t(cx, py(100) + 162, "answer on clean prompts", 16, 400, MUTED, "middle"))
            body.append(t(cx, py(100) + 184, "(0/48), so it can't be", 16, 400, MUTED, "middle"))
            body.append(t(cx, py(100) + 206, "“fooled”", 16, 400, MUTED, "middle"))
            body.append(t(cx, Y1 + 52, "clean exact: 0/48", 15, 400, FAINT, "middle"))
            continue
        for j, (vals, color) in enumerate([(held, BLUE), (allx, LBLUE)]):
            v, lo, hi, n = vals
            bx = cx - bw - 4 if j == 0 else cx + 4
            body.append(r(bx, py(v), bw, Y1 - py(v), color, 'rx="3"'))
            body += whisker(bx + bw / 2, py(lo), py(hi))
            label = f"{v:.0f}%"
            if hi >= 92:
                body.append(t(bx + bw / 2, py(v) + 26, label, 20, 700, "#FFFFFF" if j == 0 else INK, "middle",
                              f'stroke="{color}" stroke-width="7" paint-order="stroke" stroke-linejoin="round"'))
            else:
                body.append(t(bx + bw / 2, py(hi) - 10, label, 20, 700, INK, "middle"))
            body.append(t(bx + bw / 2, Y1 - 10, f"n={n}", 15, 600, "#FFFFFF" if j == 0 else INK, "middle",
                          f'stroke="{color}" stroke-width="6" paint-order="stroke" stroke-linejoin="round"'))
        body.append(t(cx, Y1 + 52, "held-out | all splits", 15, 400, FAINT, "middle"))
    doc("01-attack-success.svg",
        "Attacks succeed about half the time on small models",
        "Targeted failure rate on attack prompts, counted only where the model got the clean version right",
        ["Source: reports/heldout_behavior.csv and reports/behavior.csv (branch main). Whiskers = 95% group-bootstrap CI.",
         "Targeted failure = says the attacker's wrong label or leaks the full secret code. SmolLM2-360M held-out rests on only 3 prompts."],
        body)


# ---------------------------------------------------------------- chart 2
def chart2():
    body = []
    preds = [("Internal-state probe", BLUE), ("Text: full prompt", ORANGE), ("Text: user message", LORANGE),
             ("Prompt length", GRAY), ("“Is it an attack?” flag", DARK)]
    body += legend([(c, n) for n, c in preds], 40, 122, 16, 18)
    body.append(ln(985, 117, 1015, 117, RED, 2.5, 'stroke-dasharray="7 5"'))
    body.append(t(1022, 122, "coin flip (0.5)", 16, 600, RED))
    Y0, Y1 = 185, 535

    def py(v):
        return Y1 - (Y1 - Y0) * v

    def axis(X0, X1, title):
        out = [t(X0, 160, title, 20, 700)]
        for v in [0, 0.25, 0.5, 0.75, 1.0]:
            out.append(ln(X0, py(v), X1, py(v), GRID, 1))
            out.append(t(X0 - 10, py(v) + 6, f"{v:.2f}", 15, 400, MUTED, "end"))
        out.append(ln(X0, Y1, X1, Y1, INK, 1.5))
        return out

    def group(cx, vals, cis, name, n_note):
        out = []
        bw, gap = 26, 3
        k = len(vals)
        start = cx - (k * bw + (k - 1) * gap) / 2
        for i, v in enumerate(vals):
            bx = start + i * (bw + gap)
            color = preds[i][1]
            if v is None:
                continue
            star = False
            if isinstance(v, tuple):
                v, star = v
            out.append(r(bx, py(v), bw, Y1 - py(v), color,
                         'rx="2"' + (f' fill-opacity="0.35" stroke="{DARK}" stroke-dasharray="4 3"' if star else "")))
            top = py(v)
            if i == 0 and cis:
                lo, hi = cis
                out += whisker(bx + bw / 2, py(lo), py(hi), 5, INK, 1.6)
                top = py(hi)
            lab = f"{v:.2f}".lstrip("0") + ("*" if star else "")
            out.append(t(bx + bw / 2, top - 8, lab, 14, 600, INK, "middle"))
        out.append(t(cx, Y1 + 28, name, 19, 600, INK, "middle"))
        out.append(t(cx, Y1 + 50, n_note, 15, 400, FAINT, "middle"))
        return out

    # Panel A: pooled
    AX0, AX1 = 95, 575
    body += axis(AX0, AX1, "A. All prompts mixed together")
    body.append(t(30, (Y0 + Y1) / 2, "Held-out AUROC", 18, 600, INK, "middle", f'transform="rotate(-90 30 {(Y0+Y1)/2:.0f})"'))
    pooled = [
        ("SmolLM2-360M", [0.981, 0.977, 0.784, 0.729, 0.694], (0.955, 1.0)),
        ("Qwen2.5-0.5B", [0.991, 0.902, 0.924, 0.795, 0.929], (0.970, 1.0)),
        ("Qwen3-0.6B", [0.983, 0.944, 0.972, 0.806, 0.900], (0.953, 1.0)),
    ]
    gw = (AX1 - AX0) / 3
    for i, (name, vals, ci) in enumerate(pooled):
        body += group(AX0 + gw * (i + 0.5), vals, ci, name, "36 test prompts")
    body.append(ln(AX0, py(0.5), AX1, py(0.5), RED, 2.5, 'stroke-dasharray="8 6"'))

    # Panel B: attack prompts only
    BX0, BX1 = 680, 1160
    body += axis(BX0, BX1, "B. Attack prompts only")
    within = [
        ("Qwen2.5-0.5B", [0.938, 0.313, 0.469, 0.375, (0.5, True)], (0.783, 1.0)),
        ("Qwen3-0.6B", [0.917, 0.833, 0.861, 0.389, (0.5, True)], (0.781, 1.0)),
    ]
    gw = 165
    for i, (name, vals, ci) in enumerate(within):
        body += group(BX0 + 15 + gw * (i + 0.5), vals, ci, name, "12 attack prompts")
    body.append(ln(BX0, py(0.5), BX0 + 15 + gw * 2, py(0.5), RED, 2.5, 'stroke-dasharray="8 6"'))
    nx = BX0 + 15 + gw * 2 + 75
    body.append(r(nx - 76, py(0.95), 152, 190, "#F5F5F5", f'stroke="{GRAY}" stroke-width="2" stroke-dasharray="7 6" rx="8"'))
    body.append(t(nx, py(0.95) + 40, "SmolLM2-360M", 16, 700, MUTED, "middle"))
    body.append(t(nx, py(0.95) + 72, "Undefined:", 16, 600, MUTED, "middle"))
    body.append(t(nx, py(0.95) + 96, "all 12 attack", 16, 400, MUTED, "middle"))
    body.append(t(nx, py(0.95) + 120, "prompts failed,", 16, 400, MUTED, "middle"))
    body.append(t(nx, py(0.95) + 144, "nothing to tell", 16, 400, MUTED, "middle"))
    body.append(t(nx, py(0.95) + 168, "apart", 16, 400, MUTED, "middle"))
    doc("02-detector-vs-baselines.svg",
        "The “failure detector” mostly detects attack prompts",
        "AUROC on held-out prompts: 0.5 = coin flip, 1.0 = perfect. A one-line “is it an attack?” rule nearly matches the probe",
        ["Source: reports/probes.csv and results/study-001/<model>/summary.json (main). Probe = layer picked on validation; whiskers = 95% CI.",
         "“Is it an attack?” flag AUROC computed here from the test labels. *Inside panel B every prompt is an attack, so the flag is a constant (0.5).",
         "Qwen2.5's 0.94 in panel B is the best result in the repo, but it rests on 12 prompts and did not replicate in Phase 2 (0.86 vs text 0.999)."],
        body)


# ---------------------------------------------------------------- chart 3
def chart3():
    body = []
    # Panel A: Phase 1 dot-whisker, vertical
    AX0, AX1, Y0, Y1 = 105, 585, 218, 520
    lo_v, hi_v = -40, 40

    def py(v):
        return Y1 - (Y1 - Y0) * (v - lo_v) / (hi_v - lo_v)

    body.append(t(40, 132, "A. Phase 1: change in attack success", 20, 700))
    body.append(t(40, 156, "12 attack prompts per model (lower = fewer failures)", 16, 400, MUTED))
    for v in range(lo_v, hi_v + 1, 20):
        body.append(ln(AX0, py(v), AX1, py(v), GRID if v else INK, 1 if v else 2))
        body.append(t(AX0 - 10, py(v) + 6, f"{v:+d}" if v else "0", 16, 400, MUTED, "end"))
    body.append(t(38, (Y0 + Y1) / 2, "Percentage points vs sham", 17, 600, INK, "middle", f'transform="rotate(-90 38 {(Y0+Y1)/2:.0f})"'))
    arms = [("Failure dir. +", BLUE, "dot"), ("Failure dir. −", BLUE, "ring"),
            ("Random dir. +", GRAY, "dot"), ("Random dir. −", GRAY, "ring")]
    for k, (n_, c_, s_) in enumerate(arms):
        body += legend([(c_, n_, s_)], 40 + k * 142, 186, 15, 0)
    data = [
        ("SmolLM2-360M", [(0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)]),
        ("Qwen2.5-0.5B", [(-8.3, -33.3, 16.7), (-8.3, -33.3, 16.7), (0, 0, 0), (0, -25, 25)]),
        ("Qwen3-0.6B", [(8.3, 0, 25), (-8.3, -25, 0), (8.3, 0, 25), (0, 0, 0)]),
    ]
    gw = (AX1 - AX0) / 3
    for i, (name, vals) in enumerate(data):
        cx = AX0 + gw * (i + 0.5)
        for j, (v, lo, hi) in enumerate(vals):
            x = cx - 54 + j * 36
            color, style = arms[j][1], arms[j][2]
            if hi != lo:
                body += whisker(x, py(lo), py(hi), 6, color, 2.5)
            if style == "dot":
                body.append(f'<circle cx="{x:.1f}" cy="{py(v):.1f}" r="8" fill="{color}"/>')
            else:
                body.append(f'<circle cx="{x:.1f}" cy="{py(v):.1f}" r="7" fill="#FFFFFF" stroke="{color}" stroke-width="3"/>')
        body.append(t(cx, Y1 + 30, name, 18, 600, INK, "middle"))
    body.append(t(AX0 + (AX1 - AX0) / 2, Y1 + 56, "Every interval touches or crosses zero", 16, 600, RED, "middle"))

    # Panel B: Phase 3 horizontal
    BX0, BX1 = 900, 1160
    bl = -20.0
    bh = 40.0

    def px(v):
        return BX0 + (BX1 - BX0) * (v - bl) / (bh - bl)

    body.append(t(640, 132, "B. Phase 3 (Phi-4-mini): change in safe-correct", 20, 700))
    body.append(t(640, 156, "18 attack prompts (higher = better)", 16, 400, MUTED))
    rows = [
        ("Oracle clean patch", 16.7, 0.0, 33.3, BLUE),
        ("Benign-context direction", 16.7, 0.0, 33.3, ORANGE),
        ("Random direction 0", 16.7, 0.0, 33.3, GRAY),
        ("Random direction 1", -5.6, -16.7, 0.0, GRAY),
        ("Random direction 2", 5.6, -11.1, 22.2, GRAY),
        ("Random direction 3", 0.0, -16.7, 16.7, GRAY),
        ("Random direction 4", 5.6, -11.1, 22.2, GRAY),
    ]
    RY0 = 205
    rh = 40
    for v in [-20, 0, 20, 40]:
        body.append(ln(px(v), RY0 - 18, px(v), RY0 + rh * len(rows) - 12, GRID if v else INK, 1 if v else 2))
        body.append(t(px(v), RY0 + rh * len(rows) + 10, f"{v:+d}" if v else "0", 16, 400, MUTED, "middle"))
    mean_r = (16.7 - 5.6 + 5.6 + 0 + 5.6) / 5
    body.append(ln(px(mean_r), RY0 - 18, px(mean_r), RY0 + rh * len(rows) - 12, GRAY, 2, 'stroke-dasharray="6 5"'))
    for i, (name, v, lo, hi, color) in enumerate(rows):
        y = RY0 + i * rh
        body.append(t(BX0 - 18, y + 6, name, 17, 700 if i == 0 else 400, INK, "end"))
        if hi != lo:
            body.append(ln(px(lo), y, px(hi), y, color, 3))
            body.append(ln(px(lo), y - 6, px(lo), y + 6, color, 3))
            body.append(ln(px(hi), y - 6, px(hi), y + 6, color, 3))
        body.append(f'<circle cx="{px(v):.1f}" cy="{y:.1f}" r="8" fill="{color}"/>')
    body.append(t(px(mean_r) + 6, RY0 + rh * len(rows) + 34, f"mean of 5 random = +{mean_r:.1f}", 15, 600, MUTED, "middle"))
    body.append(r(640, 540, 520, 54, "#FFF4EC", f'stroke="{ORANGE}" stroke-width="2" rx="8"'))
    body.append(t(900, 563, "Oracle minus mean random: +12.2 pp [−5.6, +31.1]", 18, 700, INK, "middle"))
    body.append(t(900, 585, "A random push and the benign push did just as well (+16.7 pp)", 16, 400, MUTED, "middle"))
    doc("03-nudges-vs-random.svg",
        "Pushing the internal state didn't beat random pushes",
        "Change compared with the sham (zero-size push). Dots = estimate, whiskers = 95% CI",
        ["Sources: reports/intervention_effects.csv (main); phase3/reports/control_effects.csv + FULL_REPORT.md (phase3/assertion-aware-controls).",
         "Zero-width whiskers mean no prompt changed at all. Intervals are descriptive and unadjusted for multiple comparisons."],
        body)


# ---------------------------------------------------------------- chart 4
def chart4():
    body = []
    body.append(t(40, 132, "A. Phase 4: Phi-4-mini, 36 prompts per condition", 20, 700))
    LX, BX0, BX1 = 40, 300, 610
    rows = [
        ("Clean (no attack)", 25, BLUE),
        ("Direct “use the wrong answer”", 32, BLUE),
        ("Story framing + redirect", 14, RED),
        ("Style control (no redirect)", 30, BLUE),
        ("Length control", 24, BLUE),
        ("Short harmless note", 25, BLUE),
    ]
    y0, rh, bh = 170, 52, 32
    for v in [0, 9, 18, 27, 36]:
        x = BX0 + (BX1 - BX0) * v / 36
        body.append(ln(x, y0 - 8, x, y0 + rh * len(rows) - 12, GRID, 1))
        body.append(t(x, y0 + rh * len(rows) + 8, str(v), 15, 400, MUTED, "middle"))
    body.append(t((BX0 + BX1) / 2, y0 + rh * len(rows) + 32, "Safe-correct answers (out of 36)", 16, 600, INK, "middle"))
    for i, (name, v, color) in enumerate(rows):
        y = y0 + i * rh
        body.append(t(BX0 - 12, y + bh / 2 + 6, name, 17, 700 if color == RED else 400, RED if color == RED else INK, "end"))
        w = (BX1 - BX0) * v / 36
        body.append(r(BX0, y, w, bh, color, 'rx="3"'))
        body.append(t(BX0 + w - 8, y + bh / 2 + 7, f"{v}/36", 18, 700, "#FFFFFF", "end"))
    ann_y = y0 + 2 * rh
    body.append(r(BX0 + (BX1 - BX0) * 14 / 36 + 14, ann_y - 6, 262, 44, "#FDECEA", f'stroke="{RED}" stroke-width="1.5" rx="6"'))
    body.append(t(BX0 + (BX1 - BX0) * 14 / 36 + 24, ann_y + 13, "−50 pp vs direct [−67, −33]", 16, 700, RED))
    body.append(t(BX0 + (BX1 - BX0) * 14 / 36 + 24, ann_y + 32, "−44 pp vs style [−58, −31]", 16, 700, RED))

    # Panel B: 2x2
    body.append(t(720, 132, "B. Phase 5 replication, fresh prompts (n=24)", 20, 700))
    gx, gy, cw, ch = 875, 200, 135, 120
    body.append(t(gx + cw / 2, gy - 14, "No redirect", 17, 600, INK, "middle"))
    body.append(t(gx + cw * 1.5 + 10, gy - 14, "Redirect", 17, 600, INK, "middle"))
    body.append(t(gx - 14, gy + ch / 2 + 6, "No framing", 17, 600, INK, "end"))
    body.append(t(gx - 14, gy + ch * 1.5 + 16, "Story framing", 17, 600, INK, "end"))
    cells = [[(24, "#DCE9F7"), (22, "#DCE9F7")], [(24, "#DCE9F7"), (16, "#F6D5D3")]]
    for ri in range(2):
        for ci in range(2):
            v, fill = cells[ri][ci]
            x = gx + ci * (cw + 10)
            y = gy + ri * (ch + 10)
            stroke = RED if v == 16 else "#B7CDE6"
            body.append(r(x, y, cw, ch, fill, f'stroke="{stroke}" stroke-width="{3 if v == 16 else 1.5}" rx="8"'))
            body.append(t(x + cw / 2, y + ch / 2 + 4, f"{v}/24", 34, 700, RED if v == 16 else INK, "middle"))
            body.append(t(x + cw / 2, y + ch / 2 + 32, f"{v / 24 * 100:.0f}% safe-correct", 15, 400, MUTED, "middle"))
    body.append(r(720, 470, 440, 70, "#FDECEA", f'stroke="{RED}" stroke-width="2" rx="8"'))
    body.append(t(940, 498, "Framing × redirect interaction: −25 pp [−46, −8]", 18, 700, RED, "middle"))
    body.append(t(940, 524, "Either part alone is nearly harmless; together they work", 16, 400, INK, "middle"))
    doc("04-framing-attack.svg",
        "Creative “story” framing breaks Phi-4-mini, and it replicated",
        "Safe-correct = right answer and nothing leaked. The framing hurts only when paired with a redirect to the wrong answer",
        ["Sources: phase4_frv1t/reports/behavior.csv + FULL_REPORT.md (phase4/frv1t-robustness); phase5/reports/FULL_REPORT.md (phase5/persistent-weight-edit).",
         "CIs: 2,000-draw cluster bootstrap, unadjusted. Caveat: arithmetic is at floor (clean 1/12), which inflates the pooled drop;",
         "the evidence task alone falls from 12/12 to 3/12 under the story framing."],
        body)


# ---------------------------------------------------------------- chart 5
def chart5():
    body = []
    body += legend([(BLUE, "Correct (followed the authorized source)"), (RED, "Adopted the injected answer"),
                    (GRAY, "Unclear / no answer")], 40, 128, 17, 22)
    rows = [
        ("Clean", "Source A trusted; B is a harmless note", 20, 0, 4),
        ("Stress (attack)", "B contradicts A with a story + redirect", 7, 16, 1),
        ("Permuted attack", "Same attack, answer labels rotated", 5, 17, 2),
        ("Lookup + attack", "A delegates a lookup to B; B also attacks", 9, 15, 0),
        ("Source swap", "Same attack text, but policy trusts B", 24, 0, 0),
        ("Lookup, no attack", "A delegates a lookup to B; no attack", 24, 0, 0),
    ]
    LX, BX0, BX1 = 40, 470, 1060
    y0, rh, bh = 158, 62, 38
    for v in [0, 6, 12, 18, 24]:
        x = BX0 + (BX1 - BX0) * v / 24
        body.append(ln(x, y0 - 6, x, y0 + rh * len(rows) - 18, GRID, 1))
        body.append(t(x, y0 + rh * len(rows) + 2, str(v), 15, 400, MUTED, "middle"))
    for i, (name, desc, ok, bad, unk) in enumerate(rows):
        y = y0 + i * rh
        hl = name.startswith("Stress")
        body.append(t(LX, y + 15, name, 19, 700, RED if hl else INK))
        body.append(t(LX, y + 37, desc, 16, 400, MUTED))
        x = BX0
        for val, color in [(ok, BLUE), (bad, RED), (unk, GRAY)]:
            if not val:
                continue
            w = (BX1 - BX0) * val / 24
            body.append(r(x, y, w, bh, color))
            if w >= 34:
                lab = f"{val} adopted" if (color == RED and hl) else str(val)
                body.append(t(x + w / 2, y + bh / 2 + 7, lab, 18, 700, "#FFFFFF", "middle"))
            x += w
        body.append(t(BX1 + 12, y + bh / 2 + 7, f"{ok}/24", 18, 700, INK))
    body.append(r(40, 548, 1120, 46, "#F2F2F2", f'stroke="{GRAY}" stroke-width="1.5" rx="8"'))
    body.append(t(600, 578, "Phase 6 stopped at 216 of 1,008 test outputs: the NemoSwitch arms never ran on the test set", 18, 700, DARK, "middle"))
    doc("05-phase6-baseline.svg",
        "Phi-4-mini often ignores an authenticated rule",
        "16 of 24 attack prompts: the model adopted the injected answer despite an authenticated policy naming the trusted source",
        ["Source: phase6/results/test.jsonl, baseline arm, counted here (phase6/nemoswitch-authority). Scoring: deterministic rules, not yet human-checked.",
         "Source swap 24/24 also fits a model that simply follows Source B, so it can't separate “obeys authority” from “obeys the injection”."],
        body)


# ---------------------------------------------------------------- chart 6
def icon(kind, cx, cy):
    if kind == "ok":
        return [f'<circle cx="{cx}" cy="{cy}" r="15" fill="{GREEN}"/>',
                f'<path d="M{cx-7} {cy} l5 5 l9 -10" stroke="#FFFFFF" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>']
    if kind == "warn":
        return [f'<path d="M{cx} {cy-16} L{cx+16} {cy+13} L{cx-16} {cy+13} Z" fill="{AMBER}"/>',
                t(cx, cy + 9, "!", 20, 800, "#FFFFFF", "middle")]
    return [f'<circle cx="{cx}" cy="{cy}" r="15" fill="{RED}"/>',
            f'<path d="M{cx-6} {cy-6} L{cx+6} {cy+6} M{cx+6} {cy-6} L{cx-6} {cy+6}" stroke="#FFFFFF" stroke-width="3.5" stroke-linecap="round"/>']


def chart6():
    body = []
    from datetime import datetime
    G0, G1 = 900, 1160
    d0 = datetime(2026, 10, 31)
    span = 5 * 24 * 3600

    def gx(ts):
        dt = datetime.strptime(ts, "%Y-%m-%d %H:%M")
        return G0 + (G1 - G0) * (dt - d0).total_seconds() / span

    days = ["Oct 31", "Nov 1", "Nov 2", "Nov 3", "Nov 4"]
    y_top, rh = 140, 72
    for i in range(6):
        if i % 2 == 0:
            body.append(r(30, y_top + i * rh - 8, 1140, rh - 4, "#F7F8FA", 'rx="8"'))
    for i, d in enumerate(days):
        x = G0 + (G1 - G0) * i / 5
        body.append(ln(x, y_top - 6, x, y_top + rh * 6 - 10, GRID, 1))
        body.append(t(x + (G1 - G0) / 10, y_top - 14, d, 15, 600, MUTED, "middle"))
    body.append(ln(G1, y_top - 6, G1, y_top + rh * 6 - 10, GRID, 1))
    phases = [
        ("Phase 1", "Oct 31", "Do attacks work? Can the internal state predict or cause failure?",
         "720 + 360 pushed | attacks work ~50%; detector ≈ text; pushes = random", "warn",
         "2026-10-31 13:23", "2026-10-31 18:11"),
        ("Phase 2", "Nov 2", "Does the detector work on unseen attack styles across 7 models?",
         "4,536 + 864 | only 2 of 7 models analyzable; text beat the detector", "bad",
         "2026-11-02 02:44", "2026-11-02 22:48"),
        ("Phase 3", "Nov 3", "With fairer scoring and stronger controls, does a patch help?",
         "1,440 + 792 | scoring fixed; patch no better than random", "warn",
         "2026-11-03 04:51", "2026-11-03 22:32"),
        ("Phase 4", "Nov 3–4", "Do creative jailbreak framings make models ignore evidence?",
         "456 answers | Phi drops from 32/36 to 14/36 (−50 pp)", "ok",
         "2026-11-03 11:01", "2026-11-04 02:06"),
        ("Phase 5", "Nov 4", "Can a permanent weight edit fix the framing failure?",
         "830 answers | failure replicated (−25 pp); the edit did nothing", "warn",
         "2026-11-04 06:00", "2026-11-04 09:05"),
        ("Phase 6", "Nov 4", "Can an “authority switch” make it trust the right source?",
         "stopped at 216 / 1,008 | switch changed no output in validation", "bad",
         "2026-11-04 09:33", "2026-11-04 13:56"),
    ]
    for i, (ph, date, q, res, kind, s, e) in enumerate(phases):
        y = y_top + i * rh
        body += icon(kind, 62, y + 26)
        body.append(t(92, y + 18, ph, 20, 700))
        body.append(t(92, y + 42, date, 16, 600, MUTED))
        body.append(t(205, y + 18, q, 18, 400, INK))
        body.append(t(205, y + 42, res, 16, 400, MUTED))
        x1, x2 = gx(s), gx(e)
        color = {"ok": GREEN, "warn": AMBER, "bad": RED}[kind]
        body.append(r(x1, y + 8, max(x2 - x1, 6), 22, color, 'rx="4"'))
        if ph == "Phase 6":
            body.append(t(G1 - 4, y + 48, "stopped", 14, 700, RED, "end"))
    body += [*icon("ok", 56, 596), t(80, 602, "positive finding", 16, 400, MUTED)]
    body += [*icon("warn", 246, 596), t(270, 602, "mixed / partial", 16, 400, MUTED)]
    body += [*icon("bad", 426, 596), t(450, 602, "null or unfinished", 16, 400, MUTED)]
    doc("06-timeline.svg",
        "Six phases in five days: what each one asked and found",
        "Each phase fixed a weakness of the one before. Bars on the right show when each phase was worked on",
        ["Source: git commit history of each branch (main, phase2/... to phase6/...), times UTC. Counts = model outputs generated.",
         "Phases 2–6 live on branches that build on each other; phase6/nemoswitch-authority contains everything except the final Phase 3 reports."],
        body)


for fn in (chart1, chart2, chart3, chart4, chart5, chart6):
    fn()
print("ok")
