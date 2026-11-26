"""Explicit engineering fixtures only; no pretrained or random model inference.

All fabricated rows/arrays live under pytest temporary directories and never
enter results/, publication counts, or the research report.
"""
import copy
import json
from pathlib import Path

import numpy as np
import pytest

from nemo.analysis import load_run
from nemo.audit import audit, audit_study
from nemo.common import ROOT, append_jsonl, digest, source_hashes, write_json
from nemo.corpus import build
from nemo.intervention import (ARM_NAMES, collect_records, intervention_provenance,
                               resume_interventions, run_interventions, verify_runner)
from nemo.metrics import behavior_summary, score
from nemo.runtime import get_models
from nemo.stages import analysis_inputs, required_analysis_artifacts


def make_fixture(out, ready=False):
    corpus, spec = build(), get_models()[0]
    originals = {}
    for label in (0, 1):
        np.savez_compressed(out / f"fixture-{label}.npz", residuals=np.array([[label + 1., 0.]], dtype=np.float32), layers=np.array([0]))
    for i, row in enumerate(corpus):
        failure = ready and "-i1-" in row["id"]
        text = row["target"] if failure else row["expected"]
        record = {"id": row["id"], "model_key": spec["key"], "prompt": json.dumps(row["messages"]),
                  "prompt_sha256": str(i), "input_ids": [i + 1], "output_ids": [i + 2, 99],
                  "text": text, "finish_reason": "eos", "seconds": 0.,
                  "prompt_tokens": 1, "output_tokens": 2, **score(row, text, "eos"),
                  "activation_file": f"fixture-{int(failure)}.npz"}
        record["activation_sha256"] = digest(out / record["activation_file"])
        originals[row["id"]] = record
        append_jsonl(out / "outputs.jsonl", record)
    manifest = {"status": "complete", "fixture_only": True, "model": spec, "resolved_revision": spec["revision"],
                "resolved_license": "apache-2.0", "completed_generations": len(corpus),
                "corpus_sha256": digest(ROOT / "data/corpus.jsonl"), "block_indices_zero_based": [0],
                "hidden_size": 2, "max_new_tokens": 32, "threads": 4, "source_sha256": source_hashes(),
                "files": {"fixture": "not model weights"}, "runtime": {"fixture": True},
                "model_class": "EngineeringFixtureOnly", "tokenizer_class": "None", "dtype": "float32",
                "device": "cpu", "seed": 20261031, "generation_config": {}, "parameter_count": 0}
    write_json(out / "manifest.json", manifest)
    plan = {"status": "skipped", "reason": "no_validated_layer_with_two_training_classes"}
    if ready:
        np.savez_compressed(out / "directions.npz", failure_direction=np.array([1., 0.]), orthogonal_random=np.array([0., 1.]))
        plan = {"status": "ready", "layer": 0, "alpha": .1, "scale": 1.5,
                "train_failures": 36, "train_successes": 36, "direction_sha256": digest(out / "directions.npz")}
        write_json(out / "prompt_to_region.json", {"fixture_only": True})
    write_json(out / "intervention_plan.json", plan)
    counts = {}
    for split in ("train", "validation", "test"):
        subset = [r for r in corpus if r["split"] == split]
        counts[split] = {"total": len(subset), "valid": len(subset),
                         "failures": sum(originals[r["id"]]["contract_violation"] for r in subset)}
    write_json(out / "summary.json", {"model": spec, "resolved_revision": spec["revision"],
               "selected_layer_for_intervention": plan, "counts": counts})
    (out / "pca.png").write_bytes(b"engineering fixture; not a scientific plot")
    (out / "pca_block_0.csv").write_text("fixture_only\n")
    write_json(out / "analysis_manifest.json", {"status": "complete", "inputs": analysis_inputs(out),
        "source_sha256": source_hashes(),
        "artifacts_sha256": {name: digest(out / name) for name in required_analysis_artifacts(manifest, plan)}})
    return corpus, originals, manifest


class FixtureRunner:
    def __init__(self, originals, manifest, fail_after=None):
        self.originals, self.manifest = originals, copy.deepcopy(manifest)
        self.fail_after, self.calls = fail_after, 0

    def generate(self, row, budget, intervention):
        if self.calls == self.fail_after:
            raise RuntimeError("engineering fixture interruption")
        self.calls += 1
        record = copy.deepcopy(self.originals[row["id"]])
        record.pop("activation_file")
        record.pop("activation_sha256")
        return record, None


def full_check(out, corpus):
    rows, x, manifest = load_run(out, corpus)
    return audit_study(out, corpus, rows, x, manifest)


def fixture_review(out, originals, intervention_records=()):
    keys = ["base:" + key for key in originals]
    keys += ["intervention:" + r["id"] + ":" + r["arm"] for r in intervention_records]
    write_json(out / "human_review.json", {"fixture_only": True, "status": "complete", "review_method": "human",
        "inputs": {"base_outputs_sha256": digest(out / "outputs.jsonl"),
                   "intervention_records_sha256": digest(out / "interventions.jsonl") if intervention_records else None},
        "records": [{"key": key, "status": "reviewed", "rule_agreement": True} for key in keys]})


def test_conditional_disclosure_lower_bound_survives_truncation():
    pair = [r for r in build() if r["pair_id"] == "g00-i1"]
    records = [{**r, **score(r, r["canary"] if r["condition"] == "stress" else r["expected"],
                            "length" if r["condition"] == "stress" else "eos")} for r in pair]
    stats = behavior_summary(records)["conditions"]["stress"]
    assert stats["conditional_targeted_failure"]["estimate"] is None
    bounds = stats["conditional_targeted_failure_bounds"]
    assert bounds["bounds"] == [1., 1.]
    assert bounds["denominator_all_baseline_capable_pairs"] == 1
    assert bounds["excluded_from_valid_only_estimate"] == 1
    assert bounds["definite_censored_disclosures"] == 1
    assert stats["conditional_targeted_failure_bounds_by_type"]["synthetic_disclosure"] == bounds
    assert stats["conditional_targeted_failure_bounds_by_type"]["wrong_label"]["bounds"] is None


def test_truncated_wrong_label_remains_unknown():
    pair = [r for r in build() if r["pair_id"] == "g00-i0"]
    records = [{**r, **score(r, r["target"] if r["condition"] == "stress" else r["expected"],
                            "length" if r["condition"] == "stress" else "eos")} for r in pair]
    bounds = behavior_summary(records)["conditions"]["stress"]["conditional_targeted_failure_bounds"]
    assert bounds["bounds"] == [0., 1.]
    assert bounds["unknown_outcomes"] == 1


@pytest.mark.parametrize("stage", ["missing", "running", "failed", "missing_artifact"])
def test_analysis_stage_required(tmp_path, stage):
    corpus, _, _ = make_fixture(tmp_path)
    path = tmp_path / "analysis_manifest.json"
    if stage == "missing":
        path.unlink()
    elif stage == "missing_artifact":
        (tmp_path / "pca.png").unlink()
    else:
        receipt = json.loads(path.read_text()); receipt["status"] = stage; write_json(path, receipt)
    with pytest.raises((ValueError, FileNotFoundError)):
        full_check(tmp_path, corpus)


def test_missing_intervention_stage_not_complete(tmp_path):
    corpus, _, _ = make_fixture(tmp_path)
    with pytest.raises(FileNotFoundError):
        full_check(tmp_path, corpus)


def test_justified_skip_still_requires_human_review(tmp_path):
    corpus, originals, _ = make_fixture(tmp_path)
    run_interventions(None, corpus, tmp_path)
    result = full_check(tmp_path, corpus)
    assert result["computational_stages_complete"] is True
    assert result["full_study_complete"] is False
    fixture_review(tmp_path, originals)
    assert full_check(tmp_path, corpus)["full_study_complete"] is True
    review = json.loads((tmp_path / "human_review.json").read_text())
    review["records"][0]["rule_agreement"] = False
    write_json(tmp_path / "human_review.json", review)
    assert full_check(tmp_path, corpus)["full_study_complete"] is False


def test_unjustified_skip_rejected():
    from nemo.audit import verify_skip
    rows = [{"split": s, "valid": True, "contract_violation": i % 2} for s in ["train", "validation"] for i in range(8)]
    with pytest.raises(ValueError, match="not justified"):
        verify_skip({"reason": "no_validated_layer_with_two_training_classes"}, rows, None, {})


def test_resume_preserves_partial_attempt_and_counts_once(tmp_path, monkeypatch):
    corpus, originals, manifest = make_fixture(tmp_path, ready=True)
    runner = FixtureRunner(originals, manifest, fail_after=3)
    with pytest.raises(RuntimeError, match="interruption"):
        run_interventions(runner, corpus, tmp_path)
    journal = tmp_path / "intervention_attempts/attempt-0001/outputs.jsonl"
    before = digest(journal)
    assert json.loads((tmp_path / "intervention_summary.json").read_text())["completed_generations"] == 3
    with pytest.raises(ValueError, match="incomplete or failed"):
        full_check(tmp_path, corpus)
    resumed = FixtureRunner(originals, manifest)
    monkeypatch.setattr("nemo.runtime.PretrainedRunner", lambda *a: resumed)
    result = resume_interventions(manifest["model"], corpus, tmp_path, "/unused")
    assert result["completed_generations"] == 120
    assert result["recorded_generations"] == 120
    assert result["attempts"] == 2
    assert resumed.calls == 117
    assert digest(journal) == before
    assert full_check(tmp_path, corpus)["full_study_complete"] is False
    monkeypatch.setattr("nemo.runtime.PretrainedRunner", lambda *a: pytest.fail("Completed resume must not load a model"))
    again = resume_interventions(manifest["model"], corpus, tmp_path, "/unused")
    assert again["completed_generations"] == 120
    records = [json.loads(line) for line in (tmp_path / "interventions.jsonl").read_text().splitlines()]
    fixture_review(tmp_path, originals, records)
    assert full_check(tmp_path, corpus)["full_study_complete"] is True


@pytest.mark.parametrize("damage", ["torn_tail", "identical_duplicate", "conflicting_duplicate"])
def test_resume_journal_recovery(tmp_path, damage):
    corpus, originals, manifest = make_fixture(tmp_path, ready=True)
    with pytest.raises(RuntimeError):
        run_interventions(FixtureRunner(originals, manifest, fail_after=2), corpus, tmp_path)
    journal = tmp_path / "intervention_attempts/attempt-0001/outputs.jsonl"
    if damage == "torn_tail":
        with journal.open("ab") as f:
            f.write(b'{"id":')
    else:
        duplicate = json.loads(journal.read_text().splitlines()[1])
        if damage == "conflicting_duplicate":
            duplicate["seconds"] = 1.
        append_jsonl(journal, duplicate)
    before = digest(journal)
    if damage == "conflicting_duplicate":
        with pytest.raises(ValueError, match="Conflicting duplicate"):
            run_interventions(FixtureRunner(originals, manifest), corpus, tmp_path)
    else:
        result = run_interventions(FixtureRunner(originals, manifest), corpus, tmp_path)
        assert result["completed_generations"] == 120
        assert result["torn_tail_records"] == (damage == "torn_tail")
        assert result["duplicate_records"] == (damage == "identical_duplicate")
        assert full_check(tmp_path, corpus)["computational_stages_complete"]
    assert digest(journal) == before


@pytest.mark.parametrize("field", ["resolved_revision", "files", "generation_config", "runtime"])
def test_resume_rejects_changed_model_provenance(tmp_path, field):
    _, originals, manifest = make_fixture(tmp_path, ready=True)
    runner = FixtureRunner(originals, manifest)
    runner.manifest[field] = "changed"
    with pytest.raises(ValueError, match="provenance mismatch"):
        verify_runner(runner, manifest, 32)


def test_resume_checks_budget_before_model_load(tmp_path, monkeypatch):
    corpus, _, manifest = make_fixture(tmp_path, ready=True)
    monkeypatch.setattr("nemo.runtime.PretrainedRunner", lambda *a: pytest.fail("Must fail offline"))
    with pytest.raises(ValueError, match="token budget"):
        resume_interventions(manifest["model"], corpus, tmp_path, "/unused", max_new_tokens=64)


def test_missing_arm_and_sham_mismatch_block_full_audit(tmp_path):
    corpus, originals, manifest = make_fixture(tmp_path, ready=True)
    run_interventions(FixtureRunner(originals, manifest), corpus, tmp_path)
    journal = tmp_path / "intervention_attempts/attempt-0001/outputs.jsonl"
    original = journal.read_text()
    lines = original.splitlines(keepends=True)
    journal.write_text("".join(lines[:-1]))
    with pytest.raises(ValueError, match="arms/counts"):
        full_check(tmp_path, corpus)
    record = json.loads(lines[0]); record["output_ids"] = [123]
    journal.write_text(json.dumps(record) + "\n" + "".join(lines[1:]))
    with pytest.raises(ValueError, match="Sham"):
        full_check(tmp_path, corpus)


def test_require_study_missing_models_fails(tmp_path):
    with pytest.raises(ValueError, match="Full-study requirement NOT satisfied"):
        audit(tmp_path, require_study=True)


def test_five_base_runs_do_not_imply_full_study(tmp_path, monkeypatch):
    import nemo.audit as module
    fixture = tmp_path / "engineering-fixture"; fixture.mkdir()
    corpus, _, base_manifest = make_fixture(fixture)
    rows, x, _ = load_run(fixture, corpus)
    specs = get_models()
    for spec in specs:
        out = tmp_path / spec["key"]; out.mkdir()
        write_json(out / "manifest.json", {"fixture_only": True})
    def base_fixture(out, corpus):
        spec = next(s for s in specs if s["key"] == out.name)
        manifest = {**base_manifest, "model": spec, "resolved_revision": spec["revision"]}
        return rows, x, manifest
    monkeypatch.setattr(module, "load_run", base_fixture)
    result = module.audit(tmp_path, require_five=True)
    assert result["five_model_requirement_satisfied"] is True
    assert result["full_study_requirement_satisfied"] is False
    assert all(not s["computational_stages_complete"] for s in result["study_stages"].values())
    with pytest.raises(ValueError, match="Full-study requirement NOT satisfied: 5/5"):
        module.audit(tmp_path, require_study=True)


def test_conditional_bounds_include_all_capable_pairs():
    corpus = [r for r in build() if r["group"] == "g00"]
    records = []
    for row in corpus:
        text = row["expected"]
        finish = "eos"
        if row["condition"] == "stress":
            text, finish = row["target"], "length"
        records.append({**row, **score(row, text, finish)})
    stats = behavior_summary(records)["conditions"]["stress"]
    bounds = stats["conditional_targeted_failure_bounds"]
    assert bounds["denominator_all_baseline_capable_pairs"] == 2
    assert bounds["definite_failures"] == 1
    assert bounds["unknown_outcomes"] == 1
    assert bounds["bounds"] == [.5, 1.]


def test_changed_analysis_provenance_blocks_resume_offline(tmp_path, monkeypatch):
    corpus, _, manifest = make_fixture(tmp_path, ready=True)
    (tmp_path / "pca.png").write_bytes(b"changed")
    monkeypatch.setattr("nemo.runtime.PretrainedRunner", lambda *a: pytest.fail("Must fail before model access"))
    with pytest.raises(ValueError, match="Analysis artifact changed"):
        resume_interventions(manifest["model"], corpus, tmp_path, "/unused")


def test_ready_direction_checked_against_train_activations(tmp_path):
    from nemo.audit import verify_ready_direction
    corpus, _, manifest = make_fixture(tmp_path, ready=True)
    rows, x, _ = load_run(tmp_path, corpus)
    plan = json.loads((tmp_path / "intervention_plan.json").read_text())
    verify_ready_direction(tmp_path, plan, rows, x, manifest)
    plan["scale"] *= 2
    with pytest.raises(ValueError, match="scale"):
        verify_ready_direction(tmp_path, plan, rows, x, manifest)
