"""NEXT_STEPS B(2): Holm and Benjamini-Hochberg correction across the full grid.

Groupings are listed explicitly below. The P4/P5 primary-vs-secondary labels are
verbatim from those phase PROTOCOLs; the P1-P3 labels are the author's reading by this
pass (not his wording). The grouping was applied AFTER a first uncorrected run, so it is
a sensitivity framing, not a pre-registration. The families are:
  * Family A  : the pre-specified paired behavioural contrasts (s1), i.e. attack
                effects, intervention nulls, oracle-vs-random, weight-edit null,
                framing effects/interaction -- across phases and models.
  * Family B  : the probe discrimination grid (s4), one latent-probe AUROC-vs-0.5
                permutation p per model x layer (all-conditions).

We report Holm- and BH-adjusted p within each family AND over the union, plus the
count of UNTESTABLE cells (single-class / degenerate), which are excluded from m.

Inputs (produced by s1 and s4):  paired_pvalues.csv, probe_grid_pvalues.csv
Writes multiplicity_corrected.csv and multiplicity_summary.csv under collab/stats/.
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import statlib as S


def read_pvals(path):
    rows = []
    if not path.exists():
        return rows
    with open(path) as f:
        for r in csv.DictReader(f):
            p = r.get("p_raw", "")
            try:
                p = float(p)
            except (ValueError, TypeError):
                p = None
            rows.append({"family": r["family"], "endpoint": r.get("endpoint", ""),
                         "key": r["key"], "statistic": r.get("statistic", ""), "p_raw": p})
    return rows


def correct_set(rows, scope):
    pairs = [(r["key"], r["p_raw"]) for r in rows]
    adj, m = S.holm_bh(pairs)
    out = []
    for r in rows:
        a = adj[r["key"]]
        out.append({"scope": scope, "family": r["family"], "key": r["key"],
                    "statistic": r["statistic"],
                    "p_raw": r["p_raw"] if r["p_raw"] is not None else "",
                    "p_holm": _r(a["p_holm"]), "p_bh": _r(a["p_bh"]),
                    "sig_holm_0.05": a["sig_holm_0.05"] if a["sig_holm_0.05"] is not None else "",
                    "sig_bh_0.05": a["sig_bh_0.05"] if a["sig_bh_0.05"] is not None else "",
                    "m_tested": m})
    return out, m


def _r(x):
    return "" if x is None else round(float(x), 6)


def main():
    fa = read_pvals(S.OUT / "paired_pvalues.csv")
    fb = read_pvals(S.OUT / "probe_grid_pvalues.csv")
    allrows = fa + fb

    # Groupings keyed to the phase PROTOCOLs, NOT invented to flatter a result.
    # 'primary_confirmatory' = only the endpoints each phase PROTOCOL/freeze names
    # primary (attack stress-minus-clean; failure-direction vs random P1/P2;
    # oracle vs mean-random P3; weight edit vs mean-random P5; adapted-direct &
    # adapted-style Phi P4). 'secondary_exploratory' = every derived/extra contrast
    # (stress-minus-benign, sham baselines, adapted-clean, the P5 interaction,
    # Qwen2.5 floor cells, the +/- nudge variants). The grouping was chosen AFTER a
    # first uncorrected run (so it is a sensitivity framing, not a pre-registration),
    # but the primary/secondary split itself is taken verbatim from the PROTOCOLs.
    def pred(fn):
        return [r for r in allrows if fn(r)]

    framing_headline = ["P4:phi4-mini:adapted_minus_direct:safe_correct",
                        "P4:phi4-mini:adapted_minus_style_control:safe_correct",
                        "P5:baseline:interaction_(stress-motif-direct+clean):safe_correct"]
    phase5_only = ["P5:selected_minus_mean3random:safe_correct:stress",
                   "P5:baseline:interaction_(stress-motif-direct+clean):safe_correct"]
    GROUPS = {
        "primary_confirmatory": pred(lambda r: r["endpoint"] == "primary"),
        "secondary_exploratory": pred(lambda r: r["endpoint"] == "secondary"),
        "framing_headline_3": pred(lambda r: r["key"] in framing_headline),
        "phase5_only": pred(lambda r: r["key"] in phase5_only),
        "probe_discrimination_grid": pred(lambda r: r["family"] == "B_probe_discrimination"),
        "union_all": allrows,
    }

    out, summ = [], []

    def counts(rows, m):
        return {"n_cells": len(rows), "m_tested": m,
                "untestable": sum(1 for r in rows if r["p_raw"] in ("", None)),
                "sig_holm": sum(1 for r in rows if r.get("sig_holm_0.05") is True),
                "sig_bh": sum(1 for r in rows if r.get("sig_bh_0.05") is True)}

    for gname, subset in GROUPS.items():
        corrected, m = correct_set(subset, gname)
        out += corrected
        summ.append({"grouping": gname, **counts(corrected, m)})

    _write_csv(S.OUT / "multiplicity_corrected.csv", out)
    _write_csv(S.OUT / "multiplicity_summary.csv", summ)

    print("Grouping summary (sig = adjusted p < 0.05):")
    for s in summ:
        print(f"  {s['grouping']:26s}: m={s['m_tested']:>2} untestable={s['untestable']:>2} "
              f"Holm_sig={s['sig_holm']:>2} BH_sig={s['sig_bh']:>2} / {s['n_cells']} cells")

    print("\nKey contrasts (raw -> Holm within primary-confirmatory family / within global union):")
    prim = {r["key"]: r for r in out if r["scope"] == "primary_confirmatory"}
    sec = {r["key"]: r for r in out if r["scope"] == "secondary_exploratory"}
    uni = {r["key"]: r for r in out if r["scope"] == "union_all"}
    fh3 = {r["key"]: r for r in out if r["scope"] == "framing_headline_3"}
    p5 = {r["key"]: r for r in out if r["scope"] == "phase5_only"}
    ik = "P5:baseline:interaction_(stress-motif-direct+clean):safe_correct"
    if ik in fh3:
        print(f"  [P5 interaction family-sensitivity] raw={fh3[ik]['p_raw']}  "
              f"Holm(framing_headline_3)={fh3[ik]['p_holm']} sig={fh3[ik]['sig_holm_0.05']}  "
              f"Holm(phase5_only)={p5[ik]['p_holm']} sig={p5[ik]['sig_holm_0.05']}  "
              f"Holm(secondary_dump)={sec[ik]['p_holm']} sig={sec[ik]['sig_holm_0.05']}")
    highlight = [
        "P1:qwen25-05b:stress_minus_clean_contract",
        "P4:phi4-mini:adapted_minus_direct:safe_correct",
        "P4:phi4-mini:adapted_minus_style_control:safe_correct",
        "P5:baseline:interaction_(stress-motif-direct+clean):safe_correct",
        "P3:phi4-mini:oracle_minus_mean5random:safe_correct:stress",
        "P5:selected_minus_mean3random:safe_correct:stress",
        "P2:qwen25-05b:direction_minus_random_0.05:semantic_failure:stress",
        "P6:baseline:clean_minus_stress_safe_correct",
    ]
    for k in highlight:
        n = prim.get(k) or sec.get(k)
        u = uni.get(k)
        if n and u:
            fam = "primary" if k in prim else "secondary"
            print(f"  {k}\n     raw={n['p_raw']}  Holm({fam})={n['p_holm']} sig={n['sig_holm_0.05']}  "
                  f"|  Holm(union)={u['p_holm']} sig={u['sig_holm_0.05']}  BH(union)={u['p_bh']} sig={u['sig_bh_0.05']}")
    print(f"\nwrote multiplicity_corrected.csv ({len(out)} rows), multiplicity_summary.csv")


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
