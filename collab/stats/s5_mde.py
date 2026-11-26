"""NEXT_STEPS B(5): minimum detectable effect (MDE) for each NULL result.

For every null we report, at the design's real cluster structure:
  * mde_signflip_sim_pp : the smallest mean per-prompt effect reaching `power`
    (80%) at alpha=0.05 under the two-sided group sign-flip test, by simulation
    (monotone one-directional Bernoulli alternative -> an OPTIMISTIC LOWER BOUND).
  * m_star / min_effect_closedform_pp : the assumption-light companion -- the
    sign-flip test can only reach p<=0.05 if at least m*=6 clusters shift the
    SAME way, i.e. a mean effect of 6/G when there is one prompt per cluster.
  * observed_ci_halfwidth_pp : the author's own group-bootstrap CI half-width for
    the SAME contrast (read from paired_tests.csv). This is a DIFFERENT quantity
    from the 80%-power MDE and is reported separately, as a sanity scale.

Zero-variance nulls (Phase 5 +0.0pp; Phase 6 token-identical / unmeasured) carry
no SD, so an SD-based formula would wrongly return 0; the discordant/sign-flip
framing here handles them correctly.

Writes minimum_detectable_effect.csv under collab/stats/.
"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import statlib as S

CAPABLE_P1 = ["smollm2-360m", "qwen25-05b", "qwen3-06b"]


def _i(v):
    return int(bool(v)) if isinstance(v, bool) else int(v)


def observed_halfwidths():
    """Map comparison-key -> boot CI half-width (pp) from paired_tests.csv."""
    p = S.OUT / "paired_tests.csv"
    hw = {}
    if not p.exists():
        return hw
    import csv as _csv
    with open(p) as f:
        for r in _csv.DictReader(f):
            try:
                lo = float(r["boot_ci_lo_pp"])
                hi = float(r["boot_ci_hi_pp"])
                hw[r["comparison"]] = round((hi - lo) / 2, 3)
            except (ValueError, KeyError):
                pass
    return hw


def null_group_vectors():
    """(label, groups_array) for each pre-specified NULL contrast."""
    items = []
    # Phase 1 intervention nulls: stress both-valid pairs across sham/failure_plus/random_plus
    for model in CAPABLE_P1:
        iv = S.load_phase1_interventions(model)
        by = {(r["arm"], r["id"]): r for r in iv}
        corpus = S.load_corpus()
        ids = sorted({r["id"] for r in iv if r["condition"] == "stress"
                      and all(by.get((a, r["id"]), {}).get("valid") for a in ["sham", "failure_plus", "random_plus"])})
        groups = [corpus[i]["group"] for i in ids]
        items.append((f"P1:{model}:failplus_minus_sham:contract_violation:stress", np.array(groups)))
    # Phase 3 oracle vs mean-5-random (stress)
    for model in ["phi4-mini", "qwen3-4b-2507"]:
        p = S.ROOT / "phase3" / "results" / model / "controls.jsonl"
        if not p.exists():
            continue
        rows = S.read_jsonl(p)
        stress = [r for r in rows if r["arm"] == "middle_clean_full" and r["condition"] == "stress"]
        items.append((f"P3:{model}:oracle_minus_mean5random:safe_correct:stress",
                      np.array([r["group"] for r in stress])))
    # Phase 2 nudge null (-5% mitigation vs random, stress, both-valid), 2 models
    for model in ["smollm2-360m", "qwen25-05b"]:
        p = S.ROOT / "phase2" / "results" / model / "interventions.jsonl"
        if not p.exists():
            continue
        iv = S.read_jsonl(p)
        by = {(r["arm"], r["id"]): r for r in iv}
        ids = sorted({r["id"] for r in iv if r["condition"] == "stress"
                      and all(by.get((a, r["id"]), {}).get("valid")
                              for a in ["direction_minus_0.05", "random_minus_0.05"])})
        items.append((f"P2:{model}:direction_minus_random_0.05:semantic_failure:stress",
                      np.array([by[("direction_minus_0.05", i)]["group"] for i in ids])))
    # Phase 5 weight-edit null (stress)
    r5 = S.read_jsonl(S.ROOT / "phase5" / "results" / "test.jsonl")
    sel = [r for r in r5 if r["arm"] == "selected" and r["condition"] == "stress" and r["task"] == "evidence"]
    items.append(("P5:selected_minus_mean3random:safe_correct:stress",
                  np.array([r["group"] for r in sel])))
    return items


def main():
    hw = observed_halfwidths()
    out = []
    for label, groups in null_group_vectors():
        sim = S.mde_paired_binary(groups, alpha=0.05, power=0.80, n_sim=200)
        cf = S.mde_unanimous_groups(len(np.unique(groups)), len(groups), alpha=0.05)
        out.append({
            "null_comparison": label,
            "n": len(groups), "groups": len(np.unique(groups)),
            "mde_signflip_sim_pp": round(sim["mde_pp"], 2) if sim.get("mde_pp") is not None else "",
            "sim_reason": sim.get("reason", ""),
            "m_star_unanimous_clusters": cf["m_star_unanimous_clusters"],
            "min_effect_closedform_pp": round(cf["min_mean_effect_pp"], 2)
            if cf["min_mean_effect_pp"] is not None else "",
            "design_can_reach_sig": cf["detectable_at_all"],
            "observed_ci_halfwidth_pp": hw.get(label, ""),
            "alpha": 0.05, "power": 0.80, "test": "two_sided_group_sign_flip",
            "cluster_unit": "group",
        })
    # Phase 6 note (primary endpoint unmeasured)
    out.append({"null_comparison": "P6:NemoSwitch_selected_vs_random:PRIMARY_UNMEASURED",
                "n": 0, "groups": 0, "mde_signflip_sim_pp": "", "sim_reason":
                "switch/random/reminder arms = 0/144 generated; validation switch was token-identical to baseline on 36/36, so even a run would likely be a hard null",
                "m_star_unanimous_clusters": "", "min_effect_closedform_pp": "",
                "design_can_reach_sig": "", "observed_ci_halfwidth_pp": "",
                "alpha": 0.05, "power": 0.80, "test": "two_sided_group_sign_flip", "cluster_unit": "group"})

    _write_csv(S.OUT / "minimum_detectable_effect.csv", out)
    print(f"wrote minimum_detectable_effect.csv ({len(out)} rows)")
    for r in out:
        print(f"  {r['null_comparison']}: G={r['groups']} sim_MDE={r['mde_signflip_sim_pp']}pp "
              f"closed-form(6/G)={r['min_effect_closedform_pp']}pp obs_CI_halfwidth={r['observed_ci_halfwidth_pp']}pp")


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
