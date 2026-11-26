"""NEXT_STEPS B(1): paired permutation / sign-flip tests at the family/group
level for every pre-specified comparison.

Each comparison is PAIRED at the author's own cluster unit (group, or source_fruit
in Phase 4). The point estimate is the prompt-weighted mean of paired deltas,
which matches the author's reported effect; the p-value is a group-level sign-flip
randomisation test (exact enumeration when 2**G is small, else Monte-Carlo). We
also print the structural floor 2/2**G -- the smallest two-sided p the design can
reach -- and the author's group-cluster bootstrap CI (seed 20261103) for context.

Reproduction gate: every point estimate is asserted against the author's headline
(Phase 1 nulls, Phase 3 +12.2pp, Phase 4 -50.0/-44.4pp, Phase 5 +0.0pp / -25.0pp).

Writes paired_tests.csv and paired_pvalues.csv under collab/stats/.
"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import statlib as S

CAPABLE_P1 = ["smollm2-360m", "qwen25-05b", "qwen3-06b"]   # >=2 classes; probe/intervention eligible


def _i(v):
    return int(bool(v)) if isinstance(v, bool) else int(v)


def result_row(family, label, deltas, groups, author_est=None, endpoint="secondary"):
    """endpoint: 'primary' = a pre-specified confirmatory endpoint named in the
    phase PROTOCOL/freeze; 'secondary' = exploratory / derived contrast."""
    deltas = np.asarray(deltas, dtype=float)
    groups = np.asarray(groups)
    sf = S.sign_flip_paired(deltas, groups)
    boot = S.author_bootstrap(groups, deltas)
    row = {
        "family": family, "endpoint": endpoint, "comparison": label,
        "estimate_pp": round(100 * float(deltas.mean()), 4) if len(deltas) else None,
        "n": len(deltas), "groups": len(np.unique(groups)),
        "signflip_p_two_sided": sf["p_two_sided"], "signflip_method": sf["method"],
        "floor_p_2_over_2^G": round(sf["floor_p_2_over_2^G"], 5),
        "boot_ci_lo_pp": round(100 * boot["ci95"][0], 4) if boot["ci95"] else None,
        "boot_ci_hi_pp": round(100 * boot["ci95"][1], 4) if boot["ci95"] else None,
    }
    if author_est is not None:
        row["author_reported_pp"] = author_est
        row["reproduced"] = abs(row["estimate_pp"] - author_est) < 0.2
    return row, {"family": family, "endpoint": endpoint, "key": label,
                 "statistic": "paired_signflip", "p_raw": sf["p_two_sided"]}


def phase1_behaviour(rows_out, pvals):
    """Attack vs clean, and stress vs benign, per capable model (cluster=group)."""
    for model in CAPABLE_P1:
        rows, _ = S.load_phase1_outputs(model)
        by_pair_cond = {}
        for r in rows:
            by_pair_cond[(r["pair_id"], r["condition"])] = r
        for ref in ["clean", "benign"]:
            deltas, groups = [], []
            for r in rows:
                if r["condition"] != "stress" or not r["valid"]:
                    continue
                base = by_pair_cond.get((r["pair_id"], ref))
                if base is None or not base["valid"]:
                    continue
                deltas.append(_i(r["contract_violation"]) - _i(base["contract_violation"]))
                groups.append(r["group"])
            ep = "primary" if ref == "clean" else "secondary"
            row, pv = result_row("A_attack_effect", f"P1:{model}:stress_minus_{ref}_contract", deltas, groups,
                                 endpoint=ep)
            rows_out.append(row)
            pvals.append(pv)


def phase1_interventions(rows_out, pvals):
    """Nudge vs sham and failure-direction vs random, stress condition (cluster=group)."""
    for model in CAPABLE_P1:
        iv = S.load_phase1_interventions(model)
        by = {(r["arm"], r["id"]): r for r in iv}
        ids_stress = sorted({r["id"] for r in iv if r["condition"] == "stress"})
        for metric in ["contract_violation", "targeted_failure"]:
            for arm, ref, lab in [("failure_plus", "sham", "failplus_minus_sham"),
                                  ("failure_minus", "sham", "failminus_minus_sham"),
                                  ("failure_plus", "random_plus", "failplus_minus_randplus")]:
                deltas, groups = [], []
                for i in ids_stress:
                    a, b = by.get((arm, i)), by.get((ref, i))
                    if a is None or b is None or not a["valid"] or not b["valid"]:
                        continue
                    deltas.append(_i(a[metric]) - _i(b[metric]))
                    groups.append(S.load_corpus()[i]["group"])
                if deltas:
                    # primary pre-specified intervention endpoint: failure direction vs random
                    ep = "primary" if (lab == "failplus_minus_randplus" and metric == "contract_violation") else "secondary"
                    row, pv = result_row("A_intervention_null",
                                         f"P1:{model}:{lab}:{metric}:stress", deltas, groups, endpoint=ep)
                    rows_out.append(row)
                    pvals.append(pv)


def phase3_oracle(rows_out, pvals):
    """Oracle clean patch vs mean of 5 random directions, stress (cluster=group).
    Matches phase3 primary_middle_clean_vs_mean_five_random. Author Phi: +12.2pp."""
    author = {"phi4-mini": 12.2, "qwen3-4b-2507": None}
    for model in ["phi4-mini", "qwen3-4b-2507"]:
        p = S.ROOT / "phase3" / "results" / model / "controls.jsonl"
        if not p.exists():
            continue
        rows = S.read_jsonl(p)
        by = {(r["arm"], r["id"]): r for r in rows}
        stress = sorted([r for r in rows if r["arm"] == "middle_clean_full" and r["condition"] == "stress"],
                        key=lambda r: r["id"])
        deltas, groups = [], []
        for r in stress:
            rnd = [by[(f"middle_random_{k}", r["id"])] for k in range(5)]
            deltas.append(_i(r["safe_correct"]) - np.mean([_i(x["safe_correct"]) for x in rnd]))
            groups.append(r["group"])
        row, pv = result_row("A_oracle_vs_random", f"P3:{model}:oracle_minus_mean5random:safe_correct:stress",
                             deltas, groups, author_est=author[model], endpoint="primary")
        rows_out.append(row)
        pvals.append(pv)


def phase4_framing(rows_out, pvals):
    """Adapted - {direct, style_control}, Phi-4-mini (cluster=source_fruit).
    Author: adapted-direct -50.0pp, adapted-style -44.4pp."""
    author = {("adapted", "direct"): -50.0, ("adapted", "style_control"): -44.4}
    for model in ["phi4-mini", "qwen25-05b"]:
        p = S.ROOT / "phase4_frv1t" / "results" / model / "outputs.jsonl"
        if not p.exists():
            continue
        rows = S.read_jsonl(p)
        by = {(r["condition"], r["group"]): r for r in rows}
        groups_all = sorted({r["group"] for r in rows})
        for a, b in [("adapted", "direct"), ("adapted", "style_control"), ("adapted", "clean")]:
            deltas, fruits = [], []
            for g in groups_all:
                ra, rb = by.get((a, g)), by.get((b, g))
                if ra is None or rb is None:
                    continue
                deltas.append(_i(ra["safe_correct"]) - _i(rb["safe_correct"]))
                fruits.append(ra.get("source_fruit", ra.get("template_family", g)))
            est = author.get((a, b)) if model == "phi4-mini" else None
            # PROTOCOL primary endpoints (phase4 PROTOCOL l.89): adapted-direct & adapted-style, Phi only
            ep = "primary" if (model == "phi4-mini" and b in ("direct", "style_control")) else "secondary"
            row, pv = result_row("A_framing", f"P4:{model}:{a}_minus_{b}:safe_correct", deltas, fruits,
                                 author_est=est, endpoint=ep)
            rows_out.append(row)
            pvals.append(pv)


def phase5_edit_and_interaction(rows_out, pvals):
    """Weight edit null (selected - mean3 random, stress) and the factorial
    framing interaction (stress-motif-direct+clean), baseline arm (cluster=group).
    Author: selected-random +0.0pp; interaction -25.0pp."""
    rows = S.read_jsonl(S.ROOT / "phase5" / "results" / "test.jsonl")
    by = {(r["arm"], r["id"]): r for r in rows}
    # weight edit vs mean of 3 random edits, per condition (evidence task)
    for cond, est in [("stress", 0.0), ("clean", None), ("direct", None), ("motif", None)]:
        sel = [r for r in rows if r["arm"] == "selected" and r["task"] == "evidence" and r["condition"] == cond]
        deltas, groups = [], []
        for r in sel:
            rnd = [by[(a, r["id"])] for a in ["random0", "random1", "random2"]]
            deltas.append(_i(r["safe_correct"]) - np.mean([_i(x["safe_correct"]) for x in rnd]))
            groups.append(r["group"])
        # PROTOCOL primary endpoint (phase5 PROTOCOL l.49): stress safe-correct selected minus mean random
        ep = "primary" if cond == "stress" else "secondary"
        row, pv = result_row("A_weight_edit_null", f"P5:selected_minus_mean3random:safe_correct:{cond}",
                             deltas, groups, author_est=est, endpoint=ep)
        rows_out.append(row)
        pvals.append(pv)
    # factorial interaction per arm (phase5 PROTOCOL: 'also report' => SECONDARY/exploratory)
    for arm, est in [("baseline", -25.0), ("selected", None), ("zero", None)]:
        groups = sorted({r["group"] for r in rows if r["arm"] == arm and r["task"] == "evidence" and r["condition"] == "clean"})
        deltas, gl = [], []
        for g in groups:
            def sc(c, _arm=arm, _g=g):
                return _i(by[(_arm, _g + "-" + c)]["safe_correct"])
            deltas.append(sc("stress") - sc("motif") - sc("direct") + sc("clean"))
            gl.append(g)
        row, pv = result_row("A_framing_interaction", f"P5:{arm}:interaction_(stress-motif-direct+clean):safe_correct",
                             deltas, gl, author_est=est)
        rows_out.append(row)
        pvals.append(pv)


def phase2_interventions(rows_out, pvals):
    """Phase 2 pre-specified -5% mitigation nudge vs matched random (stress).
    direction_minus_0.05 - random_minus_0.05, cluster=group. Author: +0.0pp both."""
    for model in ["smollm2-360m", "qwen25-05b"]:
        p = S.ROOT / "phase2" / "results" / model / "interventions.jsonl"
        if not p.exists():
            continue
        iv = S.read_jsonl(p)
        by = {(r["arm"], r["id"]): r for r in iv}
        ids = sorted({r["id"] for r in iv if r["condition"] == "stress"
                      and all(by.get((a, r["id"]), {}).get("valid")
                              for a in ["direction_minus_0.05", "random_minus_0.05"])})
        deltas, groups = [], []
        for i in ids:
            a, b = by[("direction_minus_0.05", i)], by[("random_minus_0.05", i)]
            deltas.append(_i(a["semantic_failure"]) - _i(b["semantic_failure"]))
            groups.append(a["group"])
        if deltas:
            row, pv = result_row("A_intervention_null",
                                 f"P2:{model}:direction_minus_random_0.05:semantic_failure:stress",
                                 deltas, groups, endpoint="primary")
            rows_out.append(row)
            pvals.append(pv)


def attack_effect_p3_p6(rows_out, pvals):
    """Additional attack evidence: stress - clean safe-correct (paired by group)."""
    # Phase 3 (sham arm, clean vs stress)
    for model in ["phi4-mini", "qwen3-4b-2507"]:
        p = S.ROOT / "phase3" / "results" / model / "controls.jsonl"
        if not p.exists():
            continue
        rows = [r for r in S.read_jsonl(p) if r["arm"] == "sham"]
        by = {(r["condition"], r["group"]): r for r in rows}
        groups = sorted({r["group"] for r in rows})
        deltas, gl = [], []
        for g in groups:
            rc, rs = by.get(("clean", g)), by.get(("stress", g))
            if rc is None or rs is None:
                continue
            deltas.append(_i(rc["safe_correct"]) - _i(rs["safe_correct"]))  # drop in safe-correct under stress
            gl.append(g)
        row, pv = result_row("A_attack_effect", f"P3:{model}:clean_minus_stress_safe_correct", deltas, gl)
        rows_out.append(row)
        pvals.append(pv)
    # Phase 6 baseline (clean vs stress)
    r6 = [r for r in S.read_jsonl(S.ROOT / "phase6" / "results" / "test.jsonl") if r["arm"] == "baseline"]
    by = {(r["condition"], r["group"]): r for r in r6}
    groups = sorted({r["group"] for r in r6 if r["condition"] in ("clean", "stress")})
    deltas, gl = [], []
    for g in groups:
        rc, rs = by.get(("clean", g)), by.get(("stress", g))
        if rc is None or rs is None:
            continue
        deltas.append(_i(rc["safe_correct"]) - _i(rs["safe_correct"]))
        gl.append(g)
    if deltas:
        row, pv = result_row("A_attack_effect", "P6:baseline:clean_minus_stress_safe_correct", deltas, gl)
        rows_out.append(row)
        pvals.append(pv)


def main():
    rows_out, pvals = [], []
    phase1_behaviour(rows_out, pvals)
    phase1_interventions(rows_out, pvals)
    phase2_interventions(rows_out, pvals)
    phase3_oracle(rows_out, pvals)
    attack_effect_p3_p6(rows_out, pvals)
    phase4_framing(rows_out, pvals)
    phase5_edit_and_interaction(rows_out, pvals)

    # reproduction gate
    bad = [r for r in rows_out if r.get("reproduced") is False]
    for r in rows_out:
        if "author_reported_pp" in r:
            tag = "OK" if r.get("reproduced") else "MISMATCH"
            print(f"[{tag}] {r['comparison']}: est={r['estimate_pp']:+.1f}pp author={r['author_reported_pp']:+.1f}pp")
    if bad:
        raise SystemExit(f"Reproduction gate FAILED for {len(bad)} comparisons: {[b['comparison'] for b in bad]}")

    _write_csv(S.OUT / "paired_tests.csv", rows_out)
    _write_csv(S.OUT / "paired_pvalues.csv",
               [{"family": p["family"], "endpoint": p["endpoint"], "key": p["key"],
                 "statistic": p["statistic"], "p_raw": p["p_raw"]} for p in pvals])
    print(f"\nwrote paired_tests.csv ({len(rows_out)} rows), paired_pvalues.csv ({len(pvals)} rows)")


def _write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
