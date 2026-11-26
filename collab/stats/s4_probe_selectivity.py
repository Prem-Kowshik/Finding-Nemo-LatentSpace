"""NEXT_STEPS B(4): probe selectivity + the 'is it a stress prompt?' baseline.

For every Phase 1 model and layer we recompute, with the AUTHOR'S EXACT probe
pipeline (StandardScaler + LogisticRegression, C in {.1,1,10} chosen on
validation AUROC, target = contract_violation among valid eos/non-empty rows):

  * real latent test AUROC (all-conditions, within-stress, within-clean)
  * Hewitt & Liang (2019) SELECTIVITY = real AUROC - control-task AUROC, where
    the control task is a random relabelling (prevalence preserved) refit through
    the identical train->validate->test pipeline, repeated K times for a null band.
  * the trivial STRESS-FLAG baseline AUROC (score = 1[condition==stress]) on the
    IDENTICAL test rows, via the author's prediction_metrics (no refit).
  * the author's own best TEXT baseline AUROC (pulled from his summary.json) for
    the 'does latent beat text?' context.
  * a permutation p-value for H0: AUROC == 0.5 (one-sided), feeding the
    multiplicity grid in s2.

Honesty notes written into the output: at n_test~36 with hidden size >> train n,
the probe can fit ANY labelling of the training rows, so only held-out AUROC is
meaningful; a row-level control collapses toward 0.5, making selectivity ~ AUROC-0.5.
The null band quantifies how often a random labelling still scores high at this n.

Reproducible: fixed SEED; re-runnable. Writes only under collab/stats/.
"""
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import statlib as S

K_CONTROL = 100      # random-label control refits
B_PERM = 2000        # permutation reps for AUROC>0.5 p-value
CONDITIONS = ["all", "stress", "clean", "benign"]


def probe_factory(c):
    return make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=2000, random_state=S.SEED))


def fit_selected(X, y, tr, va):
    """Author's fit_selected: C by validation AUROC. Returns (model, C, val_auroc) or (None, reason)."""
    if len(np.unique(y[tr])) < 2 or len(np.unique(y[va])) < 2:
        return None, "train_or_validation_single_class"
    best, bs, bc = None, -1.0, None
    for c in [.1, 1., 10.]:
        m = probe_factory(c)
        m.fit(X[tr], y[tr])
        auc = float(roc_auc_score(y[va], m.predict_proba(X[va])[:, 1]))
        if auc > bs:
            best, bs, bc = m, auc, c
    return best, (bc, bs)


def fit_text_probe(rows, y, tr, va, te):
    """Refit the author's TF-IDF text baselines (nemo/analysis.py l.98-107):
    TfidfVectorizer(1,2, min_df=1) + LogReg, C by validation AUROC. Returns the
    better of user-text / full-prompt by validation AUROC, with its test probs."""
    user_text = np.array([r["messages"][1]["content"] for r in rows])
    full_prompt = np.array([re.sub(r"SYNTH_[A-F0-9]+", "SYNTH_CANARY", r["prompt"]) for r in rows])
    best = None
    for name, text in [("user_text_tfidf", user_text), ("full_prompt_tfidf", full_prompt)]:
        if len(np.unique(y[tr])) < 2 or len(np.unique(y[va])) < 2:
            return None
        bm, bs = None, -1.0
        for c in [.1, 1., 10.]:
            m = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=1),
                              LogisticRegression(C=c, max_iter=2000, random_state=S.SEED))
            m.fit(text[tr], y[tr])
            auc = float(roc_auc_score(y[va], m.predict_proba(text[va])[:, 1]))
            if auc > bs:
                bm, bs = m, auc
        assert bm is not None  # the C-loop assigns bm on its first iteration (auc >= 0 > -1.0)
        test_p = bm.predict_proba(text[te])[:, 1]
        test_auc = float(roc_auc_score(y[te], test_p)) if len(np.unique(y[te])) == 2 else None
        if best is None or bs > best["val_auroc"]:
            best = {"name": name, "val_auroc": bs, "test_auroc": test_auc, "test_probs": test_p}
    return best


def cond_auroc(model, X, y, idx, cond_mask):
    """AUROC on a conditioned subset of test rows; None if single-class."""
    m = idx[cond_mask]
    nm = len(m)
    if nm == 0 or len(np.unique(y[m])) < 2:
        return None, nm, (float(y[m].mean()) if nm else None)
    p = model.predict_proba(X[m])[:, 1]
    return float(roc_auc_score(y[m], p)), nm, float(y[m].mean())


def perm_p_auroc(model, X, y, idx, seed):
    """One-sided permutation p for H0: test AUROC == 0.5 (shuffle test labels)."""
    if len(np.unique(y[idx])) < 2:
        return None
    p = model.predict_proba(X[idx])[:, 1]
    obs = roc_auc_score(y[idx], p)
    r = np.random.default_rng(seed)
    yv = y[idx].copy()
    hits = 0
    for _ in range(B_PERM):
        r.shuffle(yv)
        if roc_auc_score(yv, p) >= obs:
            hits += 1
    return (hits + 1) / (B_PERM + 1)


def control_band(X, y, tr, va, te, seed):
    """Random-label control task (Hewitt & Liang). Shuffle y over the pooled
    valid rows (prevalence preserved), refit+select+eval test AUROC. K times."""
    r = np.random.default_rng(seed)
    allv = np.concatenate([tr, va, te])
    aucs = []
    for _ in range(K_CONTROL):
        yc = y.copy()
        perm = allv.copy()
        r.shuffle(perm)
        yc[allv] = y[perm]      # permute labels among valid rows, keep positions' split
        m, _info = fit_selected(X, yc, tr, va)
        if m is None or len(np.unique(yc[te])) < 2:
            continue
        aucs.append(float(roc_auc_score(yc[te], m.predict_proba(X[te])[:, 1])))
    if not aucs:
        return None
    a = np.array(aucs)
    return {"mean": float(a.mean()), "lo": float(np.quantile(a, .025)), "hi": float(np.quantile(a, .975)), "k": len(a)}


def main():
    rows_out = []
    grid_pvals = []     # for s2 multiplicity (Family B)
    vs_baseline = []    # latent probe vs stress-flag paired AUROC-diff CI
    summary_lines = []
    for model in S.PHASE1_MODELS:
        rows, X, layers, y, base = S.load_phase1_activations(model)
        author = json.loads((base / "summary.json").read_text())
        part = {s: np.array([i for i, r in enumerate(rows) if r["split"] == s and r["valid"]], dtype=int)
                for s in ["train", "validation", "test"]}
        tr, va, te = part["train"], part["validation"], part["test"]
        cond_test = np.array([rows[i]["condition"] for i in te])
        # best author text baseline AUROC (all-conditions test) from his summary.json
        text_aucs = []
        for name in ["user_text_tfidf", "full_prompt_tfidf", "input_length"]:
            t = author["probes"].get(name, {}).get("test", {}).get("all_conditions", {})
            if t.get("auroc") is not None:
                text_aucs.append(t["auroc"])
        text_best = max(text_aucs) if text_aucs else None
        # stress-flag baseline AUROC on identical all-conditions test rows (author's metric)
        if len(te) and len(np.unique(y[te])) == 2:
            stress_score = (cond_test == "stress").astype(float)
            sf = S.prediction_metrics(y[te], stress_score, [rows[i]["group"] for i in te])
            stress_flag_auroc = sf.get("auroc")
        else:
            stress_flag_auroc = None

        eligible = len(np.unique(y[tr])) >= 2 and len(np.unique(y[va])) >= 2
        best_layer = None  # (li, fit, p_latent_test) at max validation AUROC
        for li, layer in enumerate(layers):
            Xl = X[:, li]
            if not eligible:
                rows_out.append({"model": model, "layer": layer, "eligible": False,
                                 "reason": "train/val single-class (not probe-eligible)",
                                 "test_auroc_all": "", "control_auroc_mean": "", "selectivity_all": "",
                                 "stress_flag_auroc": "", "text_best_auroc": "",
                                 "within_stress_auroc": "", "within_clean_auroc": "", "perm_p_auroc_gt_0.5": ""})
                # emit untestable grid cells so the multiplicity denominator is honest
                for scope in ["all", "stress", "clean"]:
                    grid_pvals.append({"family": "B_probe_discrimination",
                                       "key": f"{model}|block_{layer}|{scope}",
                                       "statistic": "latent_test_AUROC_vs_0.5", "auroc": "",
                                       "p_raw": "", "note": "probe-ineligible (train/val single-class)"})
                continue
            model_fit, info = fit_selected(Xl, y, tr, va)
            if model_fit is None or isinstance(info, str):
                raise RuntimeError(f"probe fit returned no model for {model} block_{layer} "
                                   "despite train/val being 2-class (eligible); cannot proceed")
            c_sel, val_auc = info
            p_latent_test = model_fit.predict_proba(Xl[te])[:, 1]
            if best_layer is None or val_auc > best_layer[3]:
                best_layer = (li, layer, model_fit, val_auc, p_latent_test)
            auc_all, _n_all, _prev_all = cond_auroc(model_fit, Xl, y, te, np.ones(len(te), bool))
            auc_str, n_str, _prev_str = cond_auroc(model_fit, Xl, y, te, cond_test == "stress")
            auc_cln, n_cln, _prev_cln = cond_auroc(model_fit, Xl, y, te, cond_test == "clean")
            band = control_band(Xl, y, tr, va, te, seed=S.SEED + li)
            pperm = perm_p_auroc(model_fit, Xl, y, te, seed=S.SEED + 1000 + li)
            selectivity = (auc_all - band["mean"]) if (auc_all is not None and band) else None
            saved = author["probes"].get(f"block_{layer}", {}).get("test", {}).get("all_conditions", {}).get("auroc")
            rows_out.append({
                "model": model, "layer": layer, "eligible": True,
                "selected_C": c_sel, "val_auroc": round(val_auc, 6),
                "test_auroc_all": _r(auc_all), "author_saved_auroc": _r(saved),
                "author_match": (saved is not None and auc_all is not None and abs(saved - auc_all) < 1e-9),
                "control_auroc_mean": _r(band["mean"]) if band else "",
                "control_auroc_lo": _r(band["lo"]) if band else "",
                "control_auroc_hi": _r(band["hi"]) if band else "",
                "selectivity_all": _r(selectivity),
                "stress_flag_auroc": _r(stress_flag_auroc),
                "text_best_auroc": _r(text_best),
                "within_stress_auroc": _r(auc_str), "within_stress_n": n_str,
                "within_clean_auroc": _r(auc_cln), "within_clean_n": n_cln,
                "perm_p_auroc_gt_0.5": _r(pperm),
            })
            # grid p-values for ALL three scopes (single-class subset => untestable)
            for scope, mask in [("all", np.ones(len(te), bool)),
                                ("stress", cond_test == "stress"), ("clean", cond_test == "clean")]:
                sub = te[mask]
                if len(np.unique(y[sub])) < 2:
                    grid_pvals.append({"family": "B_probe_discrimination",
                                       "key": f"{model}|block_{layer}|{scope}",
                                       "statistic": "latent_test_AUROC_vs_0.5", "auroc": "",
                                       "p_raw": "", "note": f"single-class subset (n={len(sub)})"})
                else:
                    pscope = perm_p_auroc(model_fit, Xl, y, sub, seed=S.SEED + 2000 + li)
                    ascope = float(roc_auc_score(y[sub], model_fit.predict_proba(Xl[sub])[:, 1]))
                    grid_pvals.append({"family": "B_probe_discrimination",
                                       "key": f"{model}|block_{layer}|{scope}",
                                       "statistic": "latent_test_AUROC_vs_0.5", "auroc": _r(ascope),
                                       "p_raw": pscope, "note": ""})
        # probe vs {stress-flag, best text baseline} at the SELECTED (max-val-AUROC)
        # layer: paired group-bootstrap AUROC-difference CI on the identical test rows.
        if best_layer is not None and stress_flag_auroc is not None:
            _li, _layer, _fit, _va, p_lat = best_layer
            gte = [rows[i]["group"] for i in te]
            flag = (cond_test == "stress").astype(float)
            d_flag = S.paired_auroc_diff_ci(y[te], p_lat, flag, gte)
            txt = fit_text_probe(rows, y, tr, va, te)
            d_txt = S.paired_auroc_diff_ci(y[te], p_lat, txt["test_probs"], gte) if txt else {}
            vs_baseline.append({
                "model": model, "selected_layer": _layer,
                "latent_auroc": _r(float(roc_auc_score(y[te], p_lat))),
                "stress_flag_auroc": _r(stress_flag_auroc),
                "text_probe": txt["name"] if txt else "", "text_auroc": _r(txt["test_auroc"]) if txt else "",
                "latent_minus_stressflag": _r(d_flag.get("estimate")),
                "flag_ci95_lo": _r(d_flag["ci95"][0]) if d_flag.get("ci95") else "",
                "flag_ci95_hi": _r(d_flag["ci95"][1]) if d_flag.get("ci95") else "",
                "beats_stressflag": bool(d_flag.get("ci95") and d_flag["ci95"][0] > 0),
                "latent_minus_text": _r(d_txt.get("estimate")) if d_txt else "",
                "text_ci95_lo": _r(d_txt["ci95"][0]) if d_txt.get("ci95") else "",
                "text_ci95_hi": _r(d_txt["ci95"][1]) if d_txt.get("ci95") else "",
                "beats_text": bool(d_txt.get("ci95") and d_txt["ci95"][0] > 0)})
        summary_lines.append(f"{model}: eligible={eligible} stress_flag_auroc={_r(stress_flag_auroc)} text_best={_r(text_best)}")

    _write_csv(S.OUT / "probe_selectivity.csv", rows_out)
    _write_csv(S.OUT / "probe_grid_pvalues.csv", grid_pvals)
    _write_csv(S.OUT / "probe_vs_stressflag.csv", vs_baseline)
    print("== latent probe vs {stress-flag, best text} (selected layer, group-bootstrap diff CI) ==")
    for v in vs_baseline:
        print(f"  {v['model']} L{v['selected_layer']}: latent={v['latent_auroc']} "
              f"| vs flag {v['stress_flag_auroc']}: +{v['latent_minus_stressflag']} "
              f"[{v['flag_ci95_lo']},{v['flag_ci95_hi']}] beats={v['beats_stressflag']} "
              f"| vs text({v['text_probe']}) {v['text_auroc']}: {v['latent_minus_text']} "
              f"[{v['text_ci95_lo']},{v['text_ci95_hi']}] beats={v['beats_text']}")
    print("\n".join(summary_lines))
    print(f"wrote probe_selectivity.csv ({len(rows_out)} rows), probe_grid_pvalues.csv ({len(grid_pvals)} rows)")


def _r(x, nd=6):
    return "" if x is None else round(float(x), nd)


def _write_csv(path, rows):
    if not rows:
        path.write_text("")
        return
    keys = list(rows[0].keys())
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
