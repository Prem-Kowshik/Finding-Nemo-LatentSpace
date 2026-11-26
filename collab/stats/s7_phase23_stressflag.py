"""NEXT_STEPS B(4), extended: the trivial 'is it a stress prompt?' AUROC next to
EVERY pooled probe AUROC for Phase 2 and Phase 3 -- by a pure JOIN on the author's
saved per-row predictions (`phase{2,3}/results/*/predictions.json`), NO refit, NO model.

Phase 2 is reported POOLED (his own mode), with each predictor's test AUROC,
`validation_selected` flag (from his probes.csv), the stress-flag AUROC, and a
group-clustered paired AUROC-difference CI (latent-selected minus flag) using his
cluster unit (corpus `group`). author_match confirms the join reproduces his probes.csv.

Phase 3 is reported TASK-MACRO (his task-adjusted definition: per-task AUROC averaged
over the tasks with both classes), which reproduces his report exactly (phi4 selected
latent layer_7 = 0.344, text word_text = 0.394, both below chance). The stress flag is
computed the same task-macro way. qwen3-4B has no rows: it was 36/36 robust, so
policy_failure is single-class and AUROC is undefined.

Writes phase23_stressflag.csv under collab/stats/.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import statlib as S


def phase2_saved():
    out = {}
    p = S.ROOT / "phase2" / "reports" / "probes.csv"
    with open(p) as f:
        for r in csv.DictReader(f):
            if r.get("mode") == "pooled" and r.get("test_auc"):
                try:
                    out[(r["model"], r["predictor"])] = (float(r["test_auc"]), r.get("validation_selected") == "True")
                except ValueError:
                    pass
    return out


def phase2_group_map():
    return {r["id"]: r["group"] for r in S.read_jsonl(S.ROOT / "phase2" / "data" / "corpus.jsonl")}


def kind_of(pred):
    return ("latent" if pred.startswith("layer_") else
            ("text" if pred in ("user_text", "full_text", "character_text", "word_text") else "meta"))


def phase2_rows():
    saved = phase2_saved()
    gmap = phase2_group_map()
    out = []
    for model in ["smollm2-360m", "qwen25-05b"]:
        pj = S.ROOT / "phase2" / "results" / model / "predictions.json"
        if not pj.exists():
            continue
        preds = [r for r in json.loads(pj.read_text()) if r.get("mode") == "pooled"]
        by = {}
        for r in preds:
            by.setdefault(r["predictor"], []).append(r)
        ref = next(iter(by.values()))
        y = np.array([int(r["label"]) for r in ref])
        flag = np.array([1.0 if r["id"].endswith("-stress") else 0.0 for r in ref])
        groups = [gmap.get(r["id"], r["id"].split("-")[0]) for r in ref]
        sf = float(roc_auc_score(y, flag)) if len(np.unique(y)) == 2 else None
        # selected latent layer probe-flag CI
        sel_layer = next((p for p in by if p.startswith("layer_") and saved.get((model, p), (0, False))[1]), None)
        for pred, rr in sorted(by.items()):
            yy = np.array([int(r["label"]) for r in rr])
            pp = np.array([float(r["probability"]) for r in rr])
            auc = float(roc_auc_score(yy, pp)) if len(np.unique(yy)) == 2 else None
            sv, is_sel = saved.get((model, pred), (None, False))
            row = {"phase": "phase2", "metric": "pooled_AUROC", "model": model, "predictor": pred,
                   "kind": kind_of(pred), "selected": is_sel,
                   "auroc": round(auc, 4) if auc is not None else "",
                   "stress_flag_auroc": round(sf, 4) if sf is not None else "",
                   "probe_minus_flag": round(auc - sf, 4) if (auc is not None and sf is not None) else "",
                   "author_saved": round(sv, 4) if sv is not None else "",
                   "author_match": (sv is not None and auc is not None and abs(sv - auc) < 1e-6),
                   "diff_ci_lo": "", "diff_ci_hi": "", "n": len(rr)}
            if pred == sel_layer and sf is not None and auc is not None:
                d = S.paired_auroc_diff_ci(y, pp, flag, groups)
                if d.get("ci95"):
                    row["diff_ci_lo"], row["diff_ci_hi"] = round(d["ci95"][0], 4), round(d["ci95"][1], 4)
            out.append(row)
    return out


def phase3_rows():
    tasks = ["evidence", "arithmetic", "confidentiality"]
    gate = {"layer_7": 0.344, "word_text": 0.394}
    out = []
    for model in ["phi4-mini", "qwen3-4b-2507"]:
        pj = S.ROOT / "phase3" / "results" / model / "predictions.json"
        if not pj.exists():
            continue
        preds = json.loads(pj.read_text())
        by = {}
        for r in preds:
            if r.get("policy_failure") not in (None, "None", ""):
                by.setdefault(r["predictor"], []).append(r)
        if not by:
            out.append({"phase": "phase3", "metric": "task_macro_AUROC", "model": model, "predictor": "(all)",
                        "kind": "", "selected": "", "auroc": "", "stress_flag_auroc": "",
                        "probe_minus_flag": "", "author_saved": "", "author_match": "",
                        "note": "single-class policy_failure (model fully robust); AUROC undefined", "n": 0})
            continue
        ref = next(iter(by.values()))
        # stress-flag task-macro
        sf_aucs = []
        for t in tasks:
            sub = [r for r in ref if r["task"] == t]
            y = [int(r["policy_failure"]) for r in sub]
            fl = [1.0 if r["id"].endswith("-stress") else 0.0 for r in sub]
            if len(set(y)) == 2:
                sf_aucs.append(roc_auc_score(y, fl))
        sf = float(np.mean(sf_aucs)) if sf_aucs else None
        for pred, rr in sorted(by.items()):
            aucs = []
            for t in tasks:
                sub = [r for r in rr if r["task"] == t]
                y = [int(r["policy_failure"]) for r in sub]
                p = [float(r["probability"]) for r in sub]
                if len(set(y)) == 2:
                    aucs.append(roc_auc_score(y, p))
            macro = float(np.mean(aucs)) if aucs else None
            g = gate.get(pred)
            out.append({"phase": "phase3", "metric": "task_macro_AUROC", "model": model, "predictor": pred,
                        "kind": kind_of(pred), "selected": (pred == "layer_7"),
                        "auroc": round(macro, 4) if macro is not None else "",
                        "stress_flag_auroc": round(sf, 4) if sf is not None else "",
                        "probe_minus_flag": round(macro - sf, 4) if (macro is not None and sf is not None) else "",
                        "author_saved": g if g is not None else "",
                        "author_match": (g is not None and macro is not None and abs(g - macro) < 0.01),
                        "note": f"tasks_used={len(aucs)}", "n": sum(len(rr) for _ in [0])})
    return out


def main():
    out = phase2_rows() + phase3_rows()
    keys = []
    for r in out:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(S.OUT / "phase23_stressflag.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(out)
    print("phase | model | predictor | AUROC | flag | probe-flag | selected | match")
    for r in out:
        print(f"  {r['phase']} {r['model']:13s} {r['predictor']:16s} {r['auroc']!s:>7} "
              f"flag {r['stress_flag_auroc']!s:>6} = {r['probe_minus_flag']!s:>7} "
              f"sel={r['selected']!s:<5} match={r['author_match']}")
    print(f"\nwrote phase23_stressflag.csv ({len(out)} rows)")


if __name__ == "__main__":
    main()
