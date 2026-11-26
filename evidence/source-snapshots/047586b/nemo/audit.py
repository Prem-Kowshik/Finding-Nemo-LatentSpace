"""Fail closed on missing evidence; engineering checks do not imply model runs."""
import argparse
import json
from pathlib import Path

import numpy as np

from .analysis import load_run
from .common import ROOT, digest, read_jsonl
from .corpus import build, validate
from .metrics import score
from .runtime import get_models
from .stages import verify_analysis
from .intervention import collect_records, expected_keys, intervention_provenance, summarize_effects


def verify_skip(plan, rows, x, manifest):
    train = [i for i, r in enumerate(rows) if r["split"] == "train" and r["valid"]]
    val = [i for i, r in enumerate(rows) if r["split"] == "validation" and r["valid"]]
    classes = lambda indices: {rows[i]["contract_violation"] for i in indices}
    reason = plan.get("reason")
    if reason == "no_validated_layer_with_two_training_classes":
        justified = len(classes(train)) < 2 or len(classes(val)) < 2
    elif reason == "fewer_than_four_valid_training_examples_per_class":
        justified = min(sum(rows[i]["contract_violation"] == c for i in train) for c in [0, 1]) < 4
    elif reason == "zero_norm_training_direction" and len(classes(train)) == 2:
        j = manifest["block_indices_zero_based"].index(plan["layer"])
        means = [x[[i for i in train if rows[i]["contract_violation"] == c], j].mean(0) for c in [0, 1]]
        justified = np.linalg.norm(means[1] - means[0]) <= 1e-12
    else:
        justified = False
    if not justified:
        raise ValueError("Intervention skip is not justified by saved training/validation labels")


def human_review_status(out, rows, intervention_records):
    path = out / "human_review.json"
    if not path.exists():
        return {"status": "unreviewed", "complete": False, "reason": "human_review.json missing"}
    review = json.loads(path.read_text())
    expected = {"base:" + r["id"] for r in rows}
    expected |= {"intervention:" + r["id"] + ":" + r["arm"] for r in intervention_records.values()}
    inputs = {"base_outputs_sha256": digest(out / "outputs.jsonl"),
              "intervention_records_sha256": digest(out / "interventions.jsonl") if intervention_records else None}
    records = review.get("records", [])
    complete = (review.get("status") == "complete" and review.get("review_method") == "human"
                and review.get("inputs") == inputs and len(records) == len(expected)
                and {r.get("key") for r in records} == expected
                and all(r.get("status") == "reviewed" and r.get("rule_agreement") is True for r in records))
    return {"status": "reviewed" if complete else "incomplete_or_unresolved", "complete": complete,
            "expected_records": len(expected), "recorded_reviews": len(records)}


def verify_ready_direction(out, plan, rows, x, manifest):
    train = [i for i, r in enumerate(rows) if r["split"] == "train" and r["valid"]]
    successes = [i for i in train if rows[i]["contract_violation"] == 0]
    failures = [i for i in train if rows[i]["contract_violation"] == 1]
    if min(len(successes), len(failures)) < 4:
        raise ValueError("Ready direction lacks four training examples per class")
    if plan.get("train_successes") != len(successes) or plan.get("train_failures") != len(failures) or plan.get("alpha") != .1:
        raise ValueError("Intervention plan training counts or dose mismatch")
    j = manifest["block_indices_zero_based"].index(plan["layer"])
    difference = x[failures, j].mean(0) - x[successes, j].mean(0)
    norm = np.linalg.norm(difference)
    if norm <= 1e-12:
        raise ValueError("Ready direction is undefined")
    with np.load(out / "directions.npz", allow_pickle=False) as data:
        direction, random = data["failure_direction"], data["orthogonal_random"]
        if not np.allclose(direction, difference / norm, rtol=1e-5, atol=1e-7):
            raise ValueError("Direction does not reproduce from training activations")
        if not np.isfinite(random).all() or not np.isclose(np.linalg.norm(random), 1., rtol=1e-5) or abs(float(direction @ random)) > 1e-5:
            raise ValueError("Random control is not orthogonal and unit length")
    if not np.isclose(plan["scale"], np.median(np.linalg.norm(x[train, j], axis=1)), rtol=1e-5):
        raise ValueError("Intervention scale does not reproduce from training activations")


def audit_study(out, corpus, rows, x, manifest):
    out = Path(out)
    plan, analysis = verify_analysis(out, manifest)
    for split in ("train", "validation", "test"):
        subset = [r for r in rows if r["split"] == split]
        expected = {"total": len(subset), "valid": sum(r["valid"] for r in subset),
                    "failures": sum(r["contract_violation"] for r in subset if r["valid"])}
        if analysis.get("counts", {}).get(split) != expected:
            raise ValueError("Analysis split counts inconsistent with base outputs")
    status = json.loads((out / "intervention_summary.json").read_text())
    if status.get("provenance") != intervention_provenance(out) or status.get("plan") != plan:
        raise ValueError("Intervention stage provenance mismatch")
    intervention_records = {}
    if plan["status"] == "skipped":
        verify_skip(plan, rows, x, manifest)
        if status.get("status") != "skipped" or status.get("reason") != plan["reason"] or status.get("completed_generations") != 0:
            raise ValueError("Intervention skip status mismatch")
        if (out / "intervention_attempts").exists() or (out / "interventions.jsonl").exists():
            raise ValueError("Skipped intervention stage contains attempt outputs")
    elif plan["status"] == "ready":
        if status.get("status") != "complete":
            raise ValueError("Intervention stage incomplete or failed")
        if digest(out / "directions.npz") != plan["direction_sha256"]:
            raise ValueError("Intervention direction hash mismatch")
        verify_ready_direction(out, plan, rows, x, manifest)
        intervention_records, counts = collect_records(out, corpus, {r["id"]: r for r in rows}, plan)
        keys = expected_keys(corpus)
        if set(intervention_records) != set(keys) or status.get("completed_generations") != len(keys) or status.get("expected_generations") != len(keys):
            raise ValueError("Intervention arms/counts incomplete")
        canonical = read_jsonl(out / "interventions.jsonl")
        if canonical != [intervention_records[k] for k in keys] or status.get("records_sha256") != digest(out / "interventions.jsonl"):
            raise ValueError("Canonical intervention outputs mismatch")
        if any(status.get(k) != v for k, v in counts.items()):
            raise ValueError("Intervention journal counts mismatch")
        if status.get("effects") != summarize_effects(intervention_records, corpus):
            raise ValueError("Intervention effects mismatch")
    else:
        raise ValueError("Unknown intervention plan status")
    review = human_review_status(out, rows, intervention_records)
    return {"computational_stages_complete": True, "human_review": review,
            "full_study_complete": review["complete"], "intervention_status": status["status"]}


def audit(runs=None, require_five=False, require_study=False):
    corpus = read_jsonl(ROOT / "data/corpus.jsonl")
    validate(corpus)
    if corpus != build():
        raise ValueError("Stored corpus does not match versioned generator")
    if digest(ROOT / "data/corpus.jsonl") != json.loads((ROOT / "data/manifest.json").read_text())["sha256"]:
        raise ValueError("Corpus manifest hash mismatch")
    completed, generations, stages = [], 0, {}
    for spec in get_models():
        out = Path(runs) / spec["key"] if runs else None
        if out is None or not (out / "manifest.json").exists():
            continue
        rows, x, manifest = load_run(out, corpus)
        if manifest["resolved_revision"] != spec["revision"] or manifest["model"] != spec:
            raise ValueError("Model provenance mismatch")
        if manifest["resolved_license"] != spec["license"]:
            raise ValueError("Model license mismatch")
        if manifest["completed_generations"] != len(corpus):
            raise ValueError("Generation count mismatch")
        for row in rows:
            for key, value in score(row, row["text"], row["finish_reason"]).items():
                if row[key] != value:
                    raise ValueError(f"Scoring mismatch: {row['id']} {key}")
        completed.append(spec["key"])
        generations += len(rows)
        try:
            stages[spec["key"]] = audit_study(out, corpus, rows, x, manifest)
        except (ValueError, KeyError, OSError, TypeError) as exc:
            stages[spec["key"]] = {"computational_stages_complete": False, "full_study_complete": False,
                                   "reason": f"{type(exc).__name__}: {exc}"}
    if require_five and len(completed) != 5:
        raise ValueError(f"Five-model requirement NOT satisfied: {len(completed)}/5 complete runs")
    study_complete = len(completed) == 5 and all(s["full_study_complete"] for s in stages.values())
    if require_study and not study_complete:
        raise ValueError(f"Full-study requirement NOT satisfied: {len(completed)}/5 base runs; stages={json.dumps(stages)}")
    return {"corpus_rows": len(corpus), "complete_models": completed, "completed_generations": generations,
            "five_model_requirement_satisfied": len(completed) == 5,
            "full_study_requirement_satisfied": study_complete, "study_stages": stages,
            "checks": "corpus, split isolation, IDs, activation hashes/shapes, revisions, license, scoring"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=Path)
    parser.add_argument("--require-five", action="store_true")
    parser.add_argument("--require-study", action="store_true", help="Require five base runs, audited analysis/interventions, and complete human review")
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.runs, args.require_five, args.require_study), indent=2))
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.exit(2, str(exc) + "\n")
