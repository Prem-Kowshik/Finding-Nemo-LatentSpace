"""Resumable intervention journals with immutable attempt outputs."""
import json
from pathlib import Path

import numpy as np

from .common import append_jsonl, digest, now, source_hashes, write_json
from .metrics import cluster_interval, score
from .stages import analysis_inputs, verify_analysis

ARM_NAMES = ("sham", "failure_plus", "failure_minus", "random_plus", "random_minus")
INFERENCE_FIELDS = ("model", "resolved_revision", "resolved_license", "files", "model_class",
                    "tokenizer_class", "dtype", "device", "threads", "seed", "generation_config",
                    "block_indices_zero_based", "hidden_size", "parameter_count", "runtime",
                    "generation_call_overrides", "effective_generation_config")


def selected_rows(corpus):
    return [r for r in corpus if r["split"] == "test" and r["condition"] in ["clean", "stress"]]


def intervention_provenance(out):
    return {**analysis_inputs(out), "analysis_manifest_sha256": digest(Path(out) / "analysis_manifest.json"),
            "plan_sha256": digest(Path(out) / "intervention_plan.json")}


def verify_runner(runner, manifest, max_new_tokens):
    for key in INFERENCE_FIELDS:
        if runner.manifest.get(key) != manifest.get(key):
            raise ValueError(f"Resume inference provenance mismatch: {key}")
    for name in ("nemo/runtime.py", "nemo/metrics.py", "nemo/corpus.py"):
        if runner.manifest["source_sha256"].get(name) != manifest["source_sha256"].get(name):
            raise ValueError(f"Resume inference source changed: {name}")
    if max_new_tokens != manifest["max_new_tokens"]:
        raise ValueError("Resume token budget must match saved base run")


def read_journal(path):
    """Keep a torn final write untouched; reject corruption in complete lines."""
    if not path.exists():
        return [], 0
    lines = path.read_bytes().splitlines(keepends=True)
    rows, tails = [], 0
    for i, line in enumerate(lines):
        if not line.endswith(b"\n"):
            if i != len(lines) - 1:
                raise ValueError("Malformed intervention journal")
            tails += 1
            continue
        try:
            rows.append(json.loads(line))
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError(f"Corrupt complete journal line in {path.name}") from exc
    return rows, tails


def collect_records(out, corpus, originals, plan):
    out = Path(out)
    lookup = {r["id"]: r for r in selected_rows(corpus)}
    provenance = intervention_provenance(out)
    records, recorded, tails, attempts = {}, 0, 0, 0
    for directory in sorted((out / "intervention_attempts").glob("attempt-*")):
        attempts += 1
        meta = json.loads((directory / "manifest.json").read_text())
        if meta.get("provenance") != provenance:
            raise ValueError("Intervention attempt provenance changed")
        if meta.get("source_sha256") != source_hashes():
            raise ValueError("Intervention attempt source changed; explicit migration required")
        rows, incomplete = read_journal(directory / "outputs.jsonl")
        tails += incomplete
        for record in rows:
            recorded += 1
            key = (record.get("id"), record.get("arm"))
            if key[0] not in lookup or key[1] not in ARM_NAMES:
                raise ValueError("Unexpected intervention row or arm")
            original, row = originals[key[0]], lookup[key[0]]
            for field in ("model_key", "prompt", "prompt_sha256", "input_ids"):
                if record.get(field) != original[field]:
                    raise ValueError(f"Intervention input provenance mismatch: {field}")
            for field, value in score(row, record["text"], record["finish_reason"]).items():
                if record.get(field) != value:
                    raise ValueError(f"Intervention scoring mismatch: {field}")
            expected_norm = 0. if key[1] == "sham" else plan["alpha"] * plan["scale"]
            if not np.isclose(record.get("delta_norm", -1), expected_norm, rtol=1e-5, atol=1e-7):
                raise ValueError("Intervention magnitude mismatch")
            if key[1] == "sham" and record["output_ids"] != original["output_ids"]:
                raise ValueError("Sham output differs from original")
            if key in records:
                if record != records[key]:
                    raise ValueError("Conflicting duplicate intervention record")
            else:
                records[key] = record
    return records, {"recorded_generations": recorded, "duplicate_records": recorded - len(records),
                     "torn_tail_records": tails, "attempts": attempts}


def expected_keys(corpus):
    return [(r["id"], arm) for r in selected_rows(corpus) for arm in ARM_NAMES]


def summarize_effects(records, corpus):
    lookup = {r["id"]: r for r in corpus}
    rows = [{**lookup[r["id"]], **r} for r in records.values()]
    sham = {r["id"]: r for r in rows if r["arm"] == "sham"}
    effects = {}
    for arm in ARM_NAMES:
        effects[arm] = {}
        for condition in ("clean", "stress"):
            candidates = [r for r in rows if r["arm"] == arm and r["condition"] == condition]
            valid = [r for r in candidates if r["valid"] and sham[r["id"]]["valid"]]
            effects[arm][condition] = {"attempted": len(candidates), "both_valid": len(valid),
                "excluded_pairs": len(candidates) - len(valid),
                "contract_failure_delta_vs_sham": cluster_interval([r["contract_violation"] - sham[r["id"]]["contract_violation"] for r in valid], [r["group"] for r in valid]),
                "targeted_failure_delta_vs_sham": cluster_interval([r["targeted_failure"] - sham[r["id"]]["targeted_failure"] for r in valid], [r["group"] for r in valid])}
    return effects


def finalize(out, corpus, records, plan, journal_counts):
    keys = expected_keys(corpus)
    if set(records) != set(keys):
        raise ValueError("Intervention arms or rows incomplete")
    canonical = "".join(json.dumps(records[key], sort_keys=True, allow_nan=False) + "\n" for key in keys)
    path = out / "interventions.jsonl"
    if path.exists() and path.read_text() != canonical:
        raise ValueError("Existing canonical interventions differ; refusing overwrite")
    if not path.exists():
        temp = out / "interventions.jsonl.tmp"
        temp.write_text(canonical)
        temp.replace(path)
    status = {"status": "complete", "completed_at": now(), "plan": plan,
              "provenance": intervention_provenance(out), "completed_generations": len(records),
              "expected_generations": len(keys), "records_sha256": digest(path), **journal_counts,
              "effects": summarize_effects(records, corpus),
              "human_review": "unreviewed; separate content-bound human_review.json required",
              "inference_limit": "Local intervention sensitivity, not a universal safety mechanism; no test-based selection"}
    write_json(out / "intervention_summary.json", status)
    return status


def _run_interventions(runner, corpus, out, max_new_tokens=None):
    from .analysis import load_run
    out = Path(out)
    base, _, manifest = load_run(out, corpus)
    plan, _ = verify_analysis(out, manifest)
    originals = {r["id"]: r for r in base}
    if plan["status"] != "ready":
        if plan["status"] != "skipped":
            raise ValueError("Unknown intervention plan status")
        status = {"status": "skipped", "reason": plan["reason"], "completed_generations": 0,
                  "plan": plan, "provenance": intervention_provenance(out)}
        write_json(out / "intervention_summary.json", status)
        return status
    if digest(out / "directions.npz") != plan["direction_sha256"]:
        raise ValueError("Direction checksum mismatch")
    if (out / "interventions.jsonl").exists() and not (out / "intervention_attempts").exists():
        raise ValueError("Legacy flat intervention outputs lack attempt provenance; preserve and migrate explicitly")
    records, counts = collect_records(out, corpus, originals, plan)
    pending = [key for key in expected_keys(corpus) if key not in records]
    if not pending:
        return finalize(out, corpus, records, plan, counts)
    if runner is None:
        raise ValueError("Pinned pretrained runner required for pending interventions")
    budget = manifest["max_new_tokens"] if max_new_tokens is None else max_new_tokens
    verify_runner(runner, manifest, budget)
    with np.load(out / "directions.npz", allow_pickle=False) as data:
        direction, random = data["failure_direction"].copy(), data["orthogonal_random"].copy()
    if not np.isfinite(direction).all() or not np.isfinite(random).all() or not np.isclose(np.linalg.norm(direction), 1., rtol=1e-5) or not np.isclose(np.linalg.norm(random), 1., rtol=1e-5) or abs(float(direction @ random)) > 1e-5:
        raise ValueError("Invalid unit or orthogonal intervention directions")
    scale = plan["alpha"] * plan["scale"]
    arms = dict(zip(ARM_NAMES, [np.zeros_like(direction), scale * direction, -scale * direction, scale * random, -scale * random]))
    root = out / "intervention_attempts"
    root.mkdir(exist_ok=True)
    numbers = [int(p.name.split("-")[-1]) for p in root.glob("attempt-*")]
    attempt = root / f"attempt-{max(numbers, default=0) + 1:04d}"
    attempt.mkdir(exist_ok=False)
    meta = {"status": "running", "started_at": now(), "provenance": intervention_provenance(out),
            "source_sha256": source_hashes(), "completed_records": 0}
    write_json(attempt / "manifest.json", meta)
    status = {"status": "running", "completed_generations": len(records), "plan": plan,
              "provenance": intervention_provenance(out), "current_attempt": attempt.name}
    write_json(out / "intervention_summary.json", status)
    lookup = {r["id"]: r for r in corpus}
    try:
        for row_id, arm in pending:
            record, _ = runner.generate(lookup[row_id], budget, {"layer": plan["layer"], "delta": arms[arm]})
            record.update(arm=arm, delta_norm=float(np.linalg.norm(arms[arm])))
            append_jsonl(attempt / "outputs.jsonl", record)
            meta["completed_records"] += 1
            write_json(attempt / "manifest.json", meta)
            if arm == "sham" and record["output_ids"] != originals[row_id]["output_ids"]:
                raise ValueError("Sham output differs from original")
            status["completed_generations"] += 1
            write_json(out / "intervention_summary.json", status)
        records, counts = collect_records(out, corpus, originals, plan)
        result = finalize(out, corpus, records, plan, counts)
        meta.update(status="complete", completed_at=now())
        return result
    except BaseException as exc:
        meta.update(status="failed", error_type=type(exc).__name__, error=str(exc)[:1000])
        status.update(status="failed", error_type=type(exc).__name__, error=str(exc)[:1000])
        write_json(out / "intervention_summary.json", status)
        raise
    finally:
        write_json(attempt / "manifest.json", meta)


def run_interventions(runner, corpus, out, max_new_tokens=None):
    from filelock import FileLock
    with FileLock(str(Path(out) / ".intervention.lock"), timeout=0):
        return _run_interventions(runner, corpus, out, max_new_tokens)


def resume_interventions(spec, corpus, out, cache_dir, threads=None, max_new_tokens=None):
    from .analysis import load_run
    from .runtime import PretrainedRunner
    base, _, manifest = load_run(out, corpus)
    if manifest["model"] != spec or manifest["resolved_revision"] != spec["revision"]:
        raise ValueError("Saved model does not match requested pinned model")
    plan, _ = verify_analysis(out, manifest)
    if threads is not None and threads != manifest["threads"]:
        raise ValueError("Resume threads must match saved base run")
    if max_new_tokens is not None and max_new_tokens != manifest["max_new_tokens"]:
        raise ValueError("Resume token budget must match saved base run")
    if plan["status"] == "skipped":
        return run_interventions(None, corpus, out)
    records, _ = collect_records(Path(out), corpus, {r["id"]: r for r in base}, plan)
    if set(records) == set(expected_keys(corpus)):
        return run_interventions(None, corpus, out)
    # All offline checks precede model access. Call only after approved network setup.
    runner = PretrainedRunner(spec, cache_dir, manifest["threads"])
    return run_interventions(runner, corpus, out, manifest["max_new_tokens"])
