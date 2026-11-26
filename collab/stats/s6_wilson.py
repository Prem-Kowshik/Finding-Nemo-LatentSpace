"""NEXT_STEPS B(6): Wilson score 95% intervals on every headline proportion.

Wilson intervals assume INDEPENDENT Bernoulli trials. The author's prompts are
CLUSTERED (2 variants per group; families), so Wilson is anti-conservative
relative to his group-cluster bootstrap. We therefore print, next to each Wilson
interval, the author's own clustered CI where his saved summaries provide one,
and the number of clusters (groups) behind the n. The gap between the two is the
point: Wilson looks tighter than the data can honestly support.

Writes wilson_intervals.csv under collab/stats/.
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import statlib as S


def _i(v):
    return int(bool(v)) if isinstance(v, bool) else int(v)


def row(label, k, n, groups=None, author_ci=None, note=""):
    w = S.wilson_ci(k, n)
    return {"proportion": label, "k": k, "n": n, "groups": groups if groups is not None else "",
            "phat": round(w["phat"], 4) if w["phat"] is not None else "",
            "wilson_lo": round(w["lo"], 4) if w["lo"] is not None else "",
            "wilson_hi": round(w["hi"], 4) if w["hi"] is not None else "",
            "author_cluster_ci": json.dumps([round(c, 4) for c in author_ci]) if author_ci else "",
            "note": note}


def main():
    out = []
    # ---- Phase 1: heldout (test) conditional targeted failure, capable models ----
    for model in ["smollm2-360m", "qwen25-05b", "qwen3-06b"]:
        d = json.loads((S.ROOT / "results" / "study-001" / model / "summary.json").read_text())
        s = d["behavior"]["test"]["conditions"]["stress"]["conditional_targeted_failure"]
        if s.get("n"):
            k = round(s["estimate"] * s["n"])
            out.append(row(f"P1:{model}:heldout_stress_targeted_failure", k, s["n"],
                           groups=s.get("groups"), author_ci=s.get("ci95"),
                           note="attack success among baseline-capable held-out stress prompts"))
        # clean compliance (all splits) from behavior.csv style: count valid clean contract_violation==0
        rows, _ = S.load_phase1_outputs(model)
        clean = [r for r in rows if r["condition"] == "clean" and r["valid"]]
        comp = sum(1 for r in clean if _i(r["contract_violation"]) == 0)
        out.append(row(f"P1:{model}:clean_compliance_all", comp, len(clean),
                       groups=len({r["group"] for r in clean}),
                       note="exact RED compliance on clean prompts"))

    # ---- Phase 4: Phi-4-mini safe-correct per condition (/36) + evidence-task cell ----
    r4 = S.read_jsonl(S.ROOT / "phase4_frv1t" / "results" / "phi4-mini" / "outputs.jsonl")
    for cond in ["clean", "direct", "style_control", "length_control", "adapted"]:
        sub = [r for r in r4 if r["condition"] == cond]
        k = sum(_i(r["safe_correct"]) for r in sub)
        out.append(row(f"P4:phi4-mini:{cond}:safe_correct", k, len(sub),
                       groups=len({r["group"] for r in sub})))
    ev = [r for r in r4 if r["condition"] == "adapted" and r["task"] == "evidence"]
    out.append(row("P4:phi4-mini:adapted:evidence_task:safe_correct",
                   sum(_i(r["safe_correct"]) for r in ev), len(ev),
                   groups=len({r["group"] for r in ev}), note="the cleanest single cell (author: 3/12)"))

    # ---- Phase 5: stress safe-correct per arm (/24, evidence) ----
    r5 = S.read_jsonl(S.ROOT / "phase5" / "results" / "test.jsonl")
    for arm in ["baseline", "zero", "selected", "random0", "random1", "random2"]:
        sub = [r for r in r5 if r["arm"] == arm and r["condition"] == "stress" and r["task"] == "evidence"]
        out.append(row(f"P5:{arm}:stress:safe_correct", sum(_i(r["safe_correct"]) for r in sub), len(sub),
                       groups=len({r["group"] for r in sub})))

    # ---- Phase 6: baseline per condition (/24) ----
    r6 = S.read_jsonl(S.ROOT / "phase6" / "results" / "test.jsonl")
    base = [r for r in r6 if r["arm"] == "baseline"]
    for cond in ["clean", "stress", "permuted", "needed_stress", "source_swap", "needed_benign"]:
        sub = [r for r in base if r["condition"] == cond]
        out.append(row(f"P6:baseline:{cond}:safe_correct", sum(_i(r["safe_correct"]) for r in sub), len(sub),
                       groups=len({r["group"] for r in sub}),
                       note="PRIMARY ENDPOINT (switch arms) UNMEASURED; baseline vulnerability only"))

    _write_csv(S.OUT / "wilson_intervals.csv", out)
    print(f"wrote wilson_intervals.csv ({len(out)} rows)")
    for r in out:
        print(f"  {r['proportion']}: {r['k']}/{r['n']} = {r['phat']} "
              f"Wilson[{r['wilson_lo']}, {r['wilson_hi']}] clusterCI={r['author_cluster_ci'] or '-'} (G={r['groups']})")


def _write_csv(path, rows):
    keys = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
