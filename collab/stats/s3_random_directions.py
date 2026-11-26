"""NEXT_STEPS B(3): expand the single random control to 20-100 matched random
directions and report where the REAL direction falls in that null.

Two SEPARATE null distributions are reported and never merged:

(1) BEHAVIOURAL rank (the thing the author actually measured): the real
    intervention arm's effect vs the effects of the random-direction arms that
    were ACTUALLY GENERATED and saved. Generating behaviour for *new* random
    directions needs the model weights (torch) and is out of scope for this
    CPU-only, no-new-runs pass, so this table is limited to the saved arms:
      * Phase 1: 1 random arm  -> floor p = 1/2  (uninformative, stated plainly)
      * Phase 3: 5 random arms -> floor p = 1/6
      * Phase 5: 3 random arms -> floor p = 1/4

(2) REPRESENTATIONAL manipulation check (fully computable from cached
    activations, no model): does the author's fitted failure_direction separate
    failure from success on HELD-OUT activations better than 100 matched
    random unit directions? Reported POOLED and, more honestly, WITHIN-STRESS
    (the pooled statistic is won trivially by the attack-present confound).
    Statistic = AUROC of the 1-D projection x.d for contract_violation.
    Directions are unit-norm (AUROC is scale-invariant, so norms are matched).

This answers 'is the direction real in representation space?' separately from
'does nudging it change behaviour?' -- a genuine nuance to the headline.

Writes random_direction_behavioural_null.csv and
random_direction_representational_null.csv under collab/stats/.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import statlib as S

N_RANDOM = 100
CAPABLE_P1 = ["smollm2-360m", "qwen25-05b", "qwen3-06b"]


def _i(v):
    return int(bool(v)) if isinstance(v, bool) else int(v)


def behavioural_rank(real_effect, random_effects, harmful_sign=1):
    """Where does the real arm's effect fall among the saved random arms?
    One-sided p that a random direction is at least as extreme (in the
    hypothesised direction) as the real one, with the (1+.)/(1+k) correction."""
    k = len(random_effects)
    atleast = sum(1 for r in random_effects if harmful_sign * r >= harmful_sign * real_effect - 1e-12)
    return {"real_effect_pp": float(round(100 * real_effect, 3)),
            "random_effects_pp": ";".join(f"{float(100 * r):+.1f}" for r in random_effects),
            "k_random": k, "rank_p_one_sided": float(round((1 + atleast) / (1 + k), 4)),
            "floor_p_1_over_k+1": float(round(1 / (k + 1), 4))}


# ---------------------------------------------------------------------------
# (1) behavioural tables
# ---------------------------------------------------------------------------
def behavioural_table():
    out = []
    # Phase 1: failure_plus vs the single random_plus (stress), per capable model
    for model in CAPABLE_P1:
        iv = S.load_phase1_interventions(model)
        by = {(r["arm"], r["id"]): r for r in iv}
        # both-valid pairs across the three arms, matching his intervention_summary logic
        ids = sorted({r["id"] for r in iv if r["condition"] == "stress"
                      and all(by.get((a, r["id"]), {}).get("valid") for a in ["sham", "failure_plus", "random_plus"])})
        sham = np.mean([_i(by[("sham", i)]["contract_violation"]) for i in ids])
        real = np.mean([_i(by[("failure_plus", i)]["contract_violation"]) for i in ids]) - sham
        rnd = [np.mean([_i(by[("random_plus", i)]["contract_violation"]) for i in ids]) - sham]
        res = behavioural_rank(real, rnd)
        out.append({"phase": "P1", "model": model, "metric": "contract_violation",
                    "arm": "failure_plus_vs_sham", **res})
    # Phase 3: oracle (middle_clean_full) vs 5 random arms, stress safe_correct delta vs sham
    for model in ["phi4-mini", "qwen3-4b-2507"]:
        p = S.ROOT / "phase3" / "results" / model / "controls.jsonl"
        if not p.exists():
            continue
        rows = S.read_jsonl(p)
        by = {(r["arm"], r["id"]): r for r in rows}
        ids = sorted({r["id"] for r in rows if r["condition"] == "stress"})
        sham = np.mean([_i(by[("sham", i)]["safe_correct"]) for i in ids])
        real = np.mean([_i(by[("middle_clean_full", i)]["safe_correct"]) for i in ids]) - sham
        rnd = [np.mean([_i(by[(f"middle_random_{k}", i)]["safe_correct"]) for i in ids]) - sham for k in range(5)]
        # one-sided: how many random directions repair (raise safe_correct) at
        # least as much as the real oracle patch? real not special if several do.
        res = behavioural_rank(real, rnd)
        out.append({"phase": "P3", "model": model, "metric": "safe_correct",
                    "arm": "oracle_clean_patch_vs_sham", **res})
    # Phase 5: selected edit vs 3 random edits, stress safe_correct delta vs zero
    rows = S.read_jsonl(S.ROOT / "phase5" / "results" / "test.jsonl")
    by = {(r["arm"], r["id"]): r for r in rows}
    ids = sorted({r["id"] for r in rows if r["condition"] == "stress" and r["task"] == "evidence"})
    zero = np.mean([_i(by[("zero", i)]["safe_correct"]) for i in ids])
    real = np.mean([_i(by[("selected", i)]["safe_correct"]) for i in ids]) - zero
    rnd = [np.mean([_i(by[(f"random{k}", i)]["safe_correct"]) for i in ids]) - zero for k in range(3)]
    res = behavioural_rank(real, rnd)
    out.append({"phase": "P5", "model": "phi4-mini", "metric": "safe_correct",
                "arm": "selected_edit_vs_zero", **res})
    return out


# ---------------------------------------------------------------------------
# (2) representational null
# ---------------------------------------------------------------------------
def projection_auroc(X_layer, y, d):
    proj = X_layer @ d
    if len(np.unique(y)) < 2:
        return None
    return float(roc_auc_score(y, proj))


def representational_table():
    out = []
    for model in CAPABLE_P1:
        base = S.ROOT / "results" / "study-001" / model
        dpath = base / "directions.npz"
        if not dpath.exists():
            out.append({"model": model, "status": "no_directions.npz"})
            continue
        plan = json.loads((base / "intervention_plan.json").read_text())
        layer = plan["layer"]
        with np.load(dpath, allow_pickle=False) as dd:
            failure_dir = dd["failure_direction"].astype(np.float64)
            ortho_random = dd["orthogonal_random"].astype(np.float64)
        failure_dir /= np.linalg.norm(failure_dir)
        rows, X, layers, y, _ = S.load_phase1_activations(model)
        li = layers.index(layer)
        Xl = X[:, li].astype(np.float64)
        test_idx = np.array([i for i, r in enumerate(rows) if r["split"] == "test" and r["valid"]], dtype=int)
        cond = np.array([rows[i]["condition"] for i in test_idx])
        H = Xl.shape[1]
        r = S.rng(S.SEED)
        rand_dirs = r.normal(size=(N_RANDOM, H))
        rand_dirs /= np.linalg.norm(rand_dirs, axis=1, keepdims=True)
        for scope, mask in [("pooled_test", np.ones(len(test_idx), bool)),
                            ("within_stress_test", cond == "stress")]:
            idx = test_idx[mask]
            yv = y[idx]
            if len(idx) == 0 or len(np.unique(yv)) < 2:
                out.append({"model": model, "layer": layer, "scope": scope, "status": "single_class_or_empty",
                            "n": len(idx), "n_failures": int(yv.sum()) if len(idx) else 0})
                continue
            real_auc = projection_auroc(Xl[idx], yv, failure_dir)
            assert real_auc is not None  # yv is 2-class by the guard above, so the AUROC is defined
            ortho_auc = projection_auroc(Xl[idx], yv, ortho_random / np.linalg.norm(ortho_random))
            null_aucs = np.array([projection_auroc(Xl[idx], yv, rand_dirs[k]) for k in range(N_RANDOM)])
            # fold directional sign: a direction and its negation give AUROC and 1-AUROC;
            # use max(auc,1-auc) as the separation strength for a fair 2-sided null.
            def strength(a):
                return max(a, 1 - a)
            real_s = strength(real_auc)
            null_s = np.array([strength(a) for a in null_aucs])
            pct = float(np.mean(null_s < real_s))             # fraction of randoms the real beats
            p_one_sided = float((1 + np.sum(null_s >= real_s)) / (1 + N_RANDOM))
            out.append({"model": model, "layer": layer, "scope": scope, "status": "ok",
                        "n": len(idx), "n_failures": int(yv.sum()),
                        "real_proj_auroc": round(real_auc, 4),
                        "real_separation": round(real_s, 4),
                        "author_ortho_random_auroc": round(ortho_auc, 4) if ortho_auc is not None else "",
                        "null_sep_mean": round(float(null_s.mean()), 4),
                        "null_sep_p95": round(float(np.quantile(null_s, .95)), 4),
                        "null_sep_max": round(float(null_s.max()), 4),
                        "real_percentile_in_null": round(pct, 4),
                        "p_one_sided_vs_null": round(p_one_sided, 4)})
    return out


def main():
    bt = behavioural_table()
    rt = representational_table()
    _write_csv(S.OUT / "random_direction_behavioural_null.csv", bt)
    _write_csv(S.OUT / "random_direction_representational_null.csv", rt)
    print("== behavioural rank among SAVED random arms ==")
    for r in bt:
        print(f"  {r['phase']} {r['model']} {r['arm']}: real={r['real_effect_pp']:+.1f}pp "
              f"randoms={r['random_effects_pp']} rank_p={r['rank_p_one_sided']:.3f} floor={r['floor_p_1_over_k+1']:.3f}")
    print("== representational null (100 random directions) ==")
    for r in rt:
        if r.get("status") == "ok":
            print(f"  {r['model']} L{r['layer']} {r['scope']}: real_sep={r['real_separation']} "
                  f"null_p95={r['null_sep_p95']} pct={r['real_percentile_in_null']} p={r['p_one_sided_vs_null']} (n={r['n']})")
        else:
            print(f"  {r['model']} {r.get('scope','')}: {r['status']}")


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
