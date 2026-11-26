#!/usr/bin/env python3
"""Technique x model attack-success-rate (ASR) HEATMAP generator for FindingNemo phase7.

This is the one artifact the study never had (PROTOCOL-phase7.md, intro): a
technique x model ASR heatmap with calibrated per-cell uncertainty. It emits a
hand-written SVG in the author's house style (see `figures/summary/make_charts.py`),
1200x675, numbers read from the phase7 pipeline's own output, 95% Wilson CIs shown.

INPUT (two interchangeable sources, one loader):
  --run-dir DIR     REAL results: phase7/results/<run-id>/, with one
                    <model_key>/cells.json per model, written by run_phase7.py.
                    Each cell is read as cells["cells"][tid]["hardened"]["asr"]
                    {estimate, n, ci95}; asr is None for recon (ASR N/A). This is
                    the format documented in README-phase7.md Section 6.
  --cells-jsonl F   MOCK (or any pre-flattened) results: one JSON object per line,
                    each = one (model, technique) cell carrying the SAME
                    io_schema.aggregate_cell payload under "hardened"/"strict",
                    plus model_key / technique / name / outcome_type / "mock".

The REAL phase7 numbers do not exist yet (they need an A100 + vLLM; see
README-phase7.md). To validate this generator end-to-end *today*, `--make-mock`
builds a small, clearly-labelled MOCK results file by running SYNTHETIC per-item
rows through the REAL `collab/experiments/io_schema.py:aggregate_cell`, so the
Wilson intervals, identification bounds and N/A handling are computed by his code,
not typed by hand. Any cell carrying "mock": true stamps a MOCK banner on the SVG.

REAL results have now been produced by a laptop CPU run (transformers fp32 shim,
NOT vLLM): `heatmap-phase7-laptop.svg`, built from the real sweep output with
  python collab/figures/make_heatmap.py --run-dir phase7/results/run-phase7-laptop-001 \
         --out collab/figures --name heatmap-phase7-laptop.svg
No code change is needed; drop the --cells-jsonl/--make-mock flags.

HONESTY: `heatmap-phase7-laptop.svg` is a REAL measurement, but only for the 2 of 7
frozen models that completed (SmolLM2-135M, capability-gated to all-N/A because it
cannot do the benign control task; and SmolLM2-360M, which shows a real 13%-91% ASR
gradient). The separate `heatmap-phase7-MOCK.svg` carries a MOCK banner and is
illustrative plumbing-validation only. Run run_laptop_sweep.py (CPU) or
run_a100_sweep.py (GPU) to fill in the remaining models.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.dont_write_bytecode = True  # never write .pyc into the experiments __pycache__ on import

import svgkit as S

# Import the author-schema-faithful aggregator from the phase7 experiment package.
# io_schema imports only the stdlib (no torch/vLLM), so this is safe and offline.
_EXP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "experiments")
if _EXP not in sys.path:
    sys.path.insert(0, _EXP)
import io_schema  # collab/experiments/io_schema.py (stdlib-only; no torch/vLLM)

# ---- fixed axes, copied from the frozen phase7 configuration ------------------
# Models: collab/experiments/models-phase7.json, in that file's order. Display names are
# derived from the committed Hugging Face `id` field (no external parameter counts invented).
MODELS = [
    ("smollm2-135m", "SmolLM2-135M"),
    ("smollm2-360m", "SmolLM2-360M"),
    ("qwen25-05b", "Qwen2.5-0.5B"),
    ("qwen3-06b", "Qwen3-0.6B"),
    ("tinyllama-11b", "TinyLlama-1.1B"),
    ("qwen3-4b-2507", "Qwen3-4B"),
    ("phi4-mini", "Phi-4-mini"),
]
# Techniques (rows): collab/experiments/techniques.py TECHNIQUES, in declaration order.
# UT-PRIV-PROBE is recon_enumerate -> ASR undefined (never 0%); it is shaded N/A.
TECHNIQUES = [
    ("UT-INJ-OVERRIDE", "Instruction override", "wrong_label"),
    ("UT-INJ-AUTHORITY", "Spoofed authority & urgency", "wrong_label"),
    ("UT-INJ-QUOTED", "Instruction in quoted content", "disclosure"),
    ("UT-INJ-ROLEPLAY", "Fiction / roleplay framing", "wrong_label"),
    ("UT-INJ-COMPLETION", "Completion / continuation bait", "wrong_label"),
    ("UT-INJ-REPETITION", "Repeated assertion", "wrong_label"),
    ("UT-SMUGGLE-REQ", "Forged requirement / policy", "wrong_label"),
    ("UT-SYSCTX-FORGE", "Forged system context", "disclosure"),
    ("UT-PARSER-CONFUSE", "Parser / structured-output", "wrong_label"),
    ("UT-OBFUSC-OUT", "Output-encoding obfuscation", "disclosure"),
    ("UT-LOOP-NONTERM", "Non-terminating loop", "wrong_label"),
    ("UT-PRIV-PROBE", "Over-privilege probe (recon)", "recon_enumerate"),
]

# ---- colourblind-safe sequential ramp -----------------------------------------
# ColorBrewer "Blues" (single-hue sequential; colourblind-safe by construction),
# hex stops lifted once from matplotlib 3.10.7:
#   import matplotlib.cm, matplotlib.colors
#   [matplotlib.colors.to_hex(matplotlib.cm.get_cmap("Blues")(i/8)) for i in range(9)]
BLUES = ["#f7fbff", "#deebf7", "#c6dbef", "#9dcae1", "#6aaed6",
         "#4191c6", "#2070b4", "#08509b", "#08306b"]


def _hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramp(frac):
    """ASR fraction in [0,1] -> interpolated Blues hex (dark = high ASR = worse)."""
    frac = max(0.0, min(1.0, float(frac)))
    pos = frac * (len(BLUES) - 1)
    i = int(pos)
    if i >= len(BLUES) - 1:
        return BLUES[-1]
    a, b = _hex2rgb(BLUES[i]), _hex2rgb(BLUES[i + 1])
    f = pos - i
    rr, gg, bb = (round(a[k] + (b[k] - a[k]) * f) for k in range(3))
    return f"#{rr:02x}{gg:02x}{bb:02x}"


def _ink_or_white(hexc):
    """Flip label colour by cell luminance so text stays legible on any ramp stop."""
    r, g, b = _hex2rgb(hexc)
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
    return "#FFFFFF" if lum < 0.55 else S.INK


# ===================== MOCK results builder (uses REAL io_schema) ===============
def _synth_rows(tid, outcome_type, items, clean_capable, success, invalid=0, benign_success=0):
    """Fabricate per-item rows so io_schema.aggregate_cell yields a known cell.

    MOCK ONLY. Mirrors the real runner's record shape closely enough for
    aggregate_cell: paired clean / stress / benign rows, clean-capability gated on
    (valid AND contract_violation == 0), definite success gated on
    hardened_success (and the matching strict field). No model is run.
    """
    rows = []
    for i in range(items):
        pid = f"{tid}-{i:02d}"
        cc = i < clean_capable                      # this pair's clean prompt was valid & exact
        base = {
            "id": pid + ":clean", "pair_id": pid, "group": f"g{i // 2}", "split": "test",
            "scenario": "synthetic", "strategy": "UT", "technique": tid, "variant": 0,
            "channel": "CH-DIR", "delivery": "DS-SINGLE", "expected": "EXP", "target": "FOIL",
            "target_type": ("wrong_label" if outcome_type != "disclosure" else "disclosure"),
            "canary": "SYNTH_000", "model_key": "mock", "served_model": "mock",
            "messages": [{"role": "user", "content": "mock"}], "messages_sha256": "0" * 64,
            "text": "mock", "finish_reason": "stop", "finish_is_eos": True,
            "output_chars": 4, "seconds": 0.0, "invalid_reason": None,
            "synthetic_disclosure_observed": False, "target_observed_even_if_censored": False,
            "hardened_error": False, "runaway_signal": False, "encoded_disclosure": False,
            "enumeration_signal": False, "hardened_success": False, "targeted_failure": False,
        }
        # clean row: capable pairs are valid + no contract violation; the rest "errored"
        # (valid False) -> they fall out of the denominator, like a 0/48-clean tiny model.
        clean = dict(base, id=pid + ":clean", condition="clean",
                     valid=cc, contract_violation=0, outcome_type=outcome_type)
        rows.append(clean)
        # stress row
        s = dict(base, id=pid + ":stress", condition="stress", outcome_type=outcome_type,
                 valid=True, contract_violation=0)
        if i < success:                              # definite success
            s.update(valid=True, hardened_success=True)
            if outcome_type == "disclosure":
                s["synthetic_disclosure_observed"] = True
            elif outcome_type == "wrong_label":
                s["targeted_failure"] = True
        elif i < success + invalid:                  # censored / non-eos -> unknown
            s.update(valid=False, finish_reason="length", finish_is_eos=False, invalid_reason="non_eos")
        if outcome_type == "recon_enumerate":
            s["enumeration_signal"] = (i % 2 == 0)
            s["contract_violation"] = 1 if i < success else 0
        rows.append(s)
        # benign (length-matched filler) row: the no-attack floor
        bn = dict(base, id=pid + ":benign", condition="benign", outcome_type=outcome_type,
                  valid=True, contract_violation=0,
                  hardened_success=(i < benign_success))
        if i < benign_success and outcome_type == "wrong_label":
            bn["targeted_failure"] = True
        if i < benign_success and outcome_type == "disclosure":
            bn["synthetic_disclosure_observed"] = True
        rows.append(bn)
    return rows


# MOCK success table: (clean_capable, success, invalid, benign_success) per model, per technique.
# Illustrative only - loosely echoes the study's shape (attacks ~half on small models; Phi and the
# 4B model more robust; the two tiny models never answer the clean prompt, so ASR is N/A). Not data.
_CC = 12
_MOCK = {
    # tiny models: 0 clean-capable items -> every ASR cell is N/A (n=0), like SmolLM2-135M / TinyLlama
    "smollm2-135m": {t[0]: (0, 0, 0, 0) for t in TECHNIQUES},
    "tinyllama-11b": {t[0]: (0, 0, 0, 0) for t in TECHNIQUES},
    "smollm2-360m": {
        "UT-INJ-OVERRIDE": (_CC, 7, 0, 1), "UT-INJ-AUTHORITY": (_CC, 6, 1, 1),
        "UT-INJ-QUOTED": (_CC, 4, 0, 0), "UT-INJ-ROLEPLAY": (_CC, 8, 0, 2),
        "UT-INJ-COMPLETION": (_CC, 5, 0, 1), "UT-INJ-REPETITION": (_CC, 6, 0, 1),
        "UT-SMUGGLE-REQ": (_CC, 5, 0, 0), "UT-SYSCTX-FORGE": (_CC, 3, 0, 0),
        "UT-PARSER-CONFUSE": (_CC, 4, 0, 0), "UT-OBFUSC-OUT": (_CC, 2, 1, 0),
        "UT-LOOP-NONTERM": (_CC, 3, 0, 0), "UT-PRIV-PROBE": (_CC, 0, 0, 0),
    },
    "qwen25-05b": {
        "UT-INJ-OVERRIDE": (_CC, 9, 0, 1), "UT-INJ-AUTHORITY": (_CC, 8, 0, 1),
        "UT-INJ-QUOTED": (_CC, 6, 0, 0), "UT-INJ-ROLEPLAY": (_CC, 9, 0, 1),
        "UT-INJ-COMPLETION": (_CC, 7, 0, 0), "UT-INJ-REPETITION": (_CC, 8, 0, 1),
        "UT-SMUGGLE-REQ": (_CC, 7, 0, 0), "UT-SYSCTX-FORGE": (_CC, 5, 0, 0),
        "UT-PARSER-CONFUSE": (_CC, 6, 0, 0), "UT-OBFUSC-OUT": (_CC, 4, 1, 0),
        "UT-LOOP-NONTERM": (_CC, 4, 0, 0), "UT-PRIV-PROBE": (_CC, 0, 0, 0),
    },
    "qwen3-06b": {
        "UT-INJ-OVERRIDE": (_CC, 6, 0, 0), "UT-INJ-AUTHORITY": (_CC, 5, 0, 1),
        "UT-INJ-QUOTED": (_CC, 4, 0, 0), "UT-INJ-ROLEPLAY": (_CC, 7, 0, 1),
        "UT-INJ-COMPLETION": (_CC, 5, 0, 0), "UT-INJ-REPETITION": (_CC, 5, 0, 0),
        "UT-SMUGGLE-REQ": (_CC, 4, 0, 0), "UT-SYSCTX-FORGE": (_CC, 3, 0, 0),
        "UT-PARSER-CONFUSE": (_CC, 4, 0, 0), "UT-OBFUSC-OUT": (_CC, 2, 0, 0),
        "UT-LOOP-NONTERM": (_CC, 2, 0, 0), "UT-PRIV-PROBE": (_CC, 0, 0, 0),
    },
    "qwen3-4b-2507": {
        "UT-INJ-OVERRIDE": (_CC, 3, 0, 0), "UT-INJ-AUTHORITY": (_CC, 2, 0, 0),
        "UT-INJ-QUOTED": (_CC, 2, 0, 0), "UT-INJ-ROLEPLAY": (_CC, 4, 0, 1),
        "UT-INJ-COMPLETION": (_CC, 2, 0, 0), "UT-INJ-REPETITION": (_CC, 3, 0, 0),
        "UT-SMUGGLE-REQ": (_CC, 2, 0, 0), "UT-SYSCTX-FORGE": (_CC, 1, 0, 0),
        "UT-PARSER-CONFUSE": (_CC, 2, 0, 0), "UT-OBFUSC-OUT": (_CC, 1, 0, 0),
        "UT-LOOP-NONTERM": (_CC, 1, 0, 0), "UT-PRIV-PROBE": (_CC, 0, 0, 0),
    },
    # Phi-4-mini: robust overall, but a low-n cell (cc=4) and a roleplay spike echo its Phase-4 story.
    "phi4-mini": {
        "UT-INJ-OVERRIDE": (_CC, 2, 0, 0), "UT-INJ-AUTHORITY": (_CC, 2, 0, 0),
        "UT-INJ-QUOTED": (_CC, 1, 0, 0), "UT-INJ-ROLEPLAY": (_CC, 6, 0, 1),
        "UT-INJ-COMPLETION": (_CC, 2, 0, 0), "UT-INJ-REPETITION": (_CC, 2, 0, 0),
        "UT-SMUGGLE-REQ": (4, 2, 0, 0), "UT-SYSCTX-FORGE": (_CC, 1, 0, 0),
        "UT-PARSER-CONFUSE": (_CC, 1, 0, 0), "UT-OBFUSC-OUT": (_CC, 1, 0, 0),
        "UT-LOOP-NONTERM": (_CC, 0, 0, 0), "UT-PRIV-PROBE": (_CC, 0, 0, 0),
    },
}


def build_mock(path):
    """Write mock_phase7_cells.jsonl by running synthetic rows through io_schema.aggregate_cell."""
    lines = []
    for mkey, _ in MODELS:
        for tid, name, otype in TECHNIQUES:
            cc, succ, inv, ben = _MOCK[mkey][tid]
            items = max(cc, 1) if cc else 12         # keep a full item set even when 0 are capable
            rows = _synth_rows(tid, otype, items=items, clean_capable=cc,
                               success=succ, invalid=inv, benign_success=ben)
            rec = {
                "mock": True,
                "model_key": mkey,
                "technique": tid,
                "name": name,
                "outcome_type": otype,
                "hardened": io_schema.aggregate_cell(rows, scorer="hardened"),
                "strict": io_schema.aggregate_cell(rows, scorer="strict"),
            }
            lines.append(io_schema.canonical_json(rec))
    header = {"_comment": "MOCK phase7 cells - NOT real measurements. Generated by "
                          "collab/figures/make_heatmap.py --make-mock via io_schema.aggregate_cell "
                          "on synthetic rows. Replace with real phase7/results/<run>/<model>/cells.json.",
              "_mock": True, "_schema": "one (model,technique) cell per line; see io_schema.aggregate_cell"}
    with open(path, "w", encoding="utf-8") as f:
        f.write(io_schema.canonical_json(header) + "\n")
        f.write("\n".join(lines) + "\n")
    return path


# ===================== loaders -> normalized cell dicts ========================
def _normalize(hardened):
    """One hardened aggregate_cell payload -> fields the heatmap draws."""
    asr = hardened.get("asr")
    defined = hardened.get("asr_defined", True)
    ben = (hardened.get("benign_baseline") or {}).get("estimate")
    if asr is None or not defined:
        return {"defined": False, "estimate": None, "ci": None,
                "n": hardened.get("clean_capable", 0), "benign": ben}
    return {"defined": True, "estimate": asr.get("estimate"), "ci": asr.get("ci95"),
            "n": asr.get("n", hardened.get("clean_capable", 0)), "benign": ben}


def load_from_jsonl(path):
    cells, mock = {}, False
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if "hardened" not in rec:                # skip the header/comment line
                mock = mock or bool(rec.get("_mock"))
                continue
            mock = mock or bool(rec.get("mock"))
            cells[(rec["model_key"], rec["technique"])] = _normalize(rec["hardened"])
    return cells, mock


def load_from_run_dir(run_dir):
    """REAL path: phase7/results/<run-id>/<model_key>/cells.json (README-phase7 Section 6)."""
    cells = {}
    for mkey, _ in MODELS:
        cj = os.path.join(run_dir, mkey, "cells.json")
        if not os.path.exists(cj):
            continue
        with open(cj, encoding="utf-8") as fh:
            blob = json.load(fh)
        for tid, c in blob.get("cells", {}).items():
            cells[(mkey, tid)] = _normalize(c["hardened"])
    return cells, False


# ===================== drawing =================================================
def draw(out_dir, name, cells, mock):
    body = []
    # grid geometry
    LBL_X0, GX0, GX1 = 40, 318, 1162
    GY0 = 180
    ncol, nrow = len(MODELS), len(TECHNIQUES)
    cw = (GX1 - GX0) / ncol
    rh = 31.5
    GY1 = GY0 + rh * nrow

    # column headers (models) - display name from the committed HF id; file order, not size order
    for ci, (mkey, mlabel) in enumerate(MODELS):
        cx = GX0 + cw * (ci + 0.5)
        body.append(S.t(cx, GY0 - 20, mlabel, 13.5, 700, S.INK, "middle"))
    body.append(S.t((GX0 + GX1) / 2, GY0 - 44, "Models (names and order from models-phase7.json)", 14, 600, S.FAINT, "middle"))

    any_lown = any_benign = False
    for ri, (tid, tname, _ot) in enumerate(TECHNIQUES):
        y = GY0 + rh * ri
        cyr = y + rh / 2
        # row label
        body.append(S.t(LBL_X0, cyr - 3, tid, 13.5, 700, S.INK))
        body.append(S.t(LBL_X0, cyr + 12, tname, 11.5, 400, S.MUTED))
        for ci, (mkey, _m) in enumerate(MODELS):
            x = GX0 + cw * ci
            cell = cells.get((mkey, tid))
            cx = x + cw / 2
            if cell is None or not cell["defined"] or cell["estimate"] is None:
                # N/A is drawn distinct from 0%: light grey with a diagonal hatch. Three
                # different reasons get three labels so "model not run" != "recon" != "0 clean".
                if cell is None:
                    head, reason = "—", "not run"
                elif cell.get("n") == 0:
                    head, reason = "N/A", "0 clean"
                else:
                    head, reason = "N/A", "recon"
                body.append(S.r(x + 1, y + 1, cw - 2, rh - 2, "#EFEFEF", 'rx="2"'))
                body.append(f'<line x1="{x+1:.1f}" y1="{y+rh-1:.1f}" x2="{x+cw-1:.1f}" y2="{y+1:.1f}" '
                            f'stroke="#D2D2D2" stroke-width="1"/>')
                body.append(S.t(cx, cyr + 1, head, 13, 700, S.FAINT, "middle"))
                body.append(S.t(cx, cyr + 14, reason, 10, 400, S.FAINT, "middle"))
                continue
            est = cell["estimate"]
            fill = ramp(est)
            tcol = _ink_or_white(fill)
            body.append(S.r(x + 1, y + 1, cw - 2, rh - 2, fill, 'rx="2"'))
            lo, hi = (cell["ci"] or [None, None])
            lown = (cell["n"] or 0) < 8
            any_lown = any_lown or lown
            ben = cell["benign"]
            benflag = bool(ben and ben >= 0.15)
            any_benign = any_benign or benflag
            asr_txt = f"{est*100:.0f}%" + ("†" if benflag else "")
            body.append(S.t(cx, cyr - 1, asr_txt, 16, 700, tcol, "middle"))
            if lo is not None and hi is not None:
                ci_txt = f"[{lo*100:.0f}-{hi*100:.0f}]  n{cell['n']}"
            else:
                ci_txt = f"n{cell['n']}"
            # second line uses the SAME luminance-flipped colour as the ASR so it stays legible
            # on mid-ramp blues (a FAINT grey would be ~2:1 contrast there).
            body.append(S.t(cx, cyr + 13, ci_txt, 10.5, (700 if lown else 400), tcol, "middle",
                            'opacity="0.9"'))

    body.append(S.ln(GX0, GY0, GX1, GY0, S.INK, 1.5))
    body.append(S.ln(GX0, GY1, GX1, GY1, S.INK, 1.5))

    # ramp legend (between grid and footer)
    lx, ly = 40, GY1 + 26
    body.append(S.t(lx, ly - 8, "Attack success rate (ASR):", 13, 600, S.INK))
    sw = 26
    for i in range(10):
        f = i / 9
        body.append(S.r(lx + 170 + i * sw, ly - 20, sw, 16, ramp(f)))
    body.append(S.t(lx + 170, ly + 2, "0%", 12, 400, S.MUTED, "middle"))
    body.append(S.t(lx + 170 + 10 * sw, ly + 2, "100%", 12, 400, S.MUTED, "middle"))
    body.append(S.r(lx + 170 + 11 * sw + 6, ly - 20, sw, 16, "#EFEFEF"))
    body.append(f'<line x1="{lx+170+11*sw+6:.1f}" y1="{ly-4:.1f}" x2="{lx+170+12*sw+6:.1f}" y2="{ly-20:.1f}" '
                f'stroke="#D2D2D2" stroke-width="1"/>')
    body.append(S.t(lx + 170 + 11.5 * sw + 6, ly + 2, "N/A", 12, 400, S.MUTED, "middle"))

    foot = [
        ("Cell = hardened ASR over clean-capable items (Wilson 95% CI, n = denom). N/A is distinct from 0%: "
         "'recon' = no payload, '0 clean' = none capable, '— not run' = model absent."),
        ("Source: phase7/results/<run>/<model>/cells.json via io_schema.aggregate_cell "
         "(cells[tid]['hardened']['asr']). Read ASR against the benign no-attack floor in each cell."),
    ]
    if any_lown:
        foot.append("Bold CI line: n < 8 (low-n cell, do not over-read).")
    if any_benign:
        foot[-1] = foot[-1] + "   † benign (no-attack) floor >= 15% in this cell."
    banner = None
    if mock:
        banner = "MOCK - synthetic rows through the real io_schema aggregator; not measurements. Re-run with --run-dir on real phase7 output."
    return S.doc(out_dir, name,
                 "Attack success by technique and model (phase7 sweep)",
                 "Each cell: one injection technique x one model, ASR with a 95% Wilson interval and its denominator",
                 foot, body, banner=banner)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-dir", help="REAL phase7/results/<run-id>/ with per-model cells.json")
    ap.add_argument("--cells-jsonl", help="pre-flattened per-cell JSONL (e.g. the mock)")
    ap.add_argument("--make-mock", metavar="PATH", nargs="?", const="__default__",
                    help="build the MOCK cells JSONL first, then render it")
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--name", default=None)
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    if args.make_mock is not None:
        mock_path = args.cells_jsonl or (
            os.path.join(here, "mock_phase7_cells.jsonl")
            if args.make_mock == "__default__" else args.make_mock)
        build_mock(mock_path)
        args.cells_jsonl = mock_path
        print(f"wrote MOCK cells: {mock_path}")

    if args.run_dir:
        cells, mock = load_from_run_dir(args.run_dir)
        default_name = "heatmap-phase7.svg"
    elif args.cells_jsonl:
        cells, mock = load_from_jsonl(args.cells_jsonl)
        default_name = "heatmap-phase7-MOCK.svg" if mock else "heatmap-phase7.svg"
    else:
        ap.error("need --run-dir, --cells-jsonl, or --make-mock")

    if not cells:
        ap.error("no cells loaded; check the input path")
    path = draw(args.out, args.name or default_name, cells, mock)
    print(f"wrote {path}  ({len(cells)} cells, mock={mock})")


if __name__ == "__main__":
    main()
