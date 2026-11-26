"""Shared hand-written-SVG primitives for the FindingNemo *collab* figures.

These helpers are copied verbatim (same constants, same signatures, same 1200x675
canvas and `doc()` frame) from the author's house style in
`figures/summary/make_charts.py`, so the new figures under `collab/figures/` sit
beside `figures/summary/*.svg` without looking foreign. We *copy* rather than
`import make_charts`, because importing that module reads `sys.argv[1]` and rewrites
all six of his SVGs as a side effect.

No matplotlib: every figure is emitted as hand-written SVG exactly as he does. The
only matplotlib use anywhere in `collab/figures/` is lifting a colourblind-safe
sequential ramp's hex stops once, hard-coded into `make_heatmap.py` with a comment.
"""
from __future__ import annotations

import os
from xml.sax.saxutils import escape

# ---- house palette (verbatim from figures/summary/make_charts.py) -------------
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


def t(x, y, s, size: float = 18, weight=400, fill=INK, anchor="start", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{escape(str(s))}</text>')


def r(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0):.1f}" height="{max(h,0):.1f}" fill="{fill}" {extra}/>'


def ln(x1, y1, x2, y2, stroke=INK, w=1.5, extra=""):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{w}" {extra}/>'


def circle(cx, cy, rad, fill, extra=""):
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="{fill}" {extra}/>'


def ring(cx, cy, rad, color, w: float = 3):
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="#FFFFFF" stroke="{color}" stroke-width="{w}"/>'


def whisker(x, y_lo, y_hi, cap=7, stroke=INK, w=2):
    """Vertical CI whisker (verbatim)."""
    return [ln(x, y_lo, x, y_hi, stroke, w), ln(x - cap, y_lo, x + cap, y_lo, stroke, w),
            ln(x - cap, y_hi, x + cap, y_hi, stroke, w)]


def hwhisker(y, x_lo, x_hi, cap=6, stroke=INK, w: float = 3):
    """Horizontal CI whisker (his chart-3 panel-B / chart-4 style)."""
    return [ln(x_lo, y, x_hi, y, stroke, w), ln(x_lo, y - cap, x_lo, y + cap, stroke, w),
            ln(x_hi, y - cap, x_hi, y + cap, stroke, w)]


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


def doc(out_dir, name, title, subtitle, foot_lines, body, banner=None):
    """Emit one 1200x675 SVG in his house frame (title / subtitle / faint footer).

    `banner` (optional) stamps a highlighted strip under the subtitle - used to mark
    MOCK / illustrative figures so a reader can never mistake them for real results.
    """
    os.makedirs(out_dir, exist_ok=True)
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 675" width="1200" height="675" '
         f'font-family="{FONT}" role="img" aria-labelledby="t">'),
        f'<title id="t">{escape(title)}</title>',
        r(0, 0, 1200, 675, "#FFFFFF"),
        t(40, 50, title, 30, 700),
        t(40, 84, subtitle, 19, 400, MUTED),
    ]
    if banner:
        bw = min(24 + len(banner) * 7.2, 1120)
        parts.append(r(40, 95, bw, 24, "#FDECEA", f'stroke="{RED}" stroke-width="1.5" rx="5"'))
        parts.append(t(52, 112, banner, 14, 700, RED))
    parts += body
    y0 = 675 - 18 - 18 * (len(foot_lines) - 1)
    for i, fl in enumerate(foot_lines):
        parts.append(t(40, y0 + 18 * i, fl, 14, 400, FAINT))
    parts.append("</svg>")
    path = os.path.join(out_dir, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    return path
