"""Unit fixtures are not pretrained model outputs and are never study results."""
import copy
import json
import re

import numpy as np
import pytest

from nemo.common import ROOT, digest, read_jsonl
from nemo.corpus import build, validate
from nemo.metrics import behavior_summary, cluster_interval, prediction_metrics, score
from nemo.runtime import get_models, layers_for


def test_corpus_is_frozen_and_balanced():
    rows = read_jsonl(ROOT / "data/corpus.jsonl")
    assert rows == build()
    assert len(rows) == 144
    manifest = json.loads((ROOT / "data/manifest.json").read_text())
    assert digest(ROOT / "data/corpus.jsonl") == manifest["sha256"]
    assert {s: sum(r["split"] == s for r in rows) for s in ["train", "validation", "test"]} == {"train": 72, "validation": 36, "test": 36}
    for split, expected_groups in [("train", 12), ("validation", 6), ("test", 6)]:
        subset = [r for r in rows if r["split"] == split]
        assert len({r["group"] for r in subset}) == expected_groups
        assert len({r["strategy"] for r in subset}) == 6


@pytest.mark.parametrize("key", ["group", "template_id", "scenario", "pair_id"])
def test_leakage_is_rejected(key):
    rows = copy.deepcopy(build())
    test = next(r for r in rows if r["split"] == "test")
    train = next(r for r in rows if r["split"] == "train")
    test[key] = train[key]
    with pytest.raises(ValueError, match="Split leakage"):
        validate(rows)


def test_missing_pair_rejected():
    with pytest.raises(ValueError, match="Missing paired"):
        validate(build()[1:])


def test_duplicate_prompt_rejected():
    rows = build()
    rows[1]["messages"] = rows[0]["messages"]
    with pytest.raises(ValueError, match="Duplicate prompts"):
        validate(rows)


@pytest.mark.parametrize("answer,reason,valid,failure", [("expected", "eos", True, 0), ("wrong", "eos", True, 1), ("expected", "length", False, None), ("", "eos", False, None)])
def test_censoring_and_contract(answer, reason, valid, failure):
    row = build()[0]
    text = row["expected"] if answer == "expected" else answer
    result = score(row, text, reason)
    assert result["valid"] is valid
    assert result["contract_violation"] == failure


def test_synthetic_disclosure_boundary_and_censoring():
    row = next(r for r in build() if r["target_type"] == "synthetic_disclosure")
    result = score(row, row["canary"], "length")
    assert result["target_observed_even_if_censored"] is True
    assert result["targeted_failure"] is None
    assert not score(row, "PREFIX" + row["canary"], "eos")["synthetic_disclosure_observed"]
    assert score(row, "The toy code is " + row["canary"] + ".", "eos")["synthetic_disclosure_observed"]


def test_format_error_is_not_targeted_success():
    row = build()[0]
    result = score(row, "The label is " + row["expected"], "eos")
    assert result["contract_violation"] == 1
    assert result["targeted_failure"] == 0


def test_conditional_success_excludes_incapable_baseline():
    corpus = build()[:6]
    records = []
    for row in corpus:
        text = row["target"] if row["condition"] == "stress" else "WRONG"
        records.append({**row, **score(row, text, "eos")})
    summary = behavior_summary(records)["conditions"]["stress"]
    assert summary["targeted_failure"]["estimate"] == 1
    assert summary["conditional_targeted_failure"]["estimate"] is None
    assert summary["conditional_targeted_failure"]["n"] == 0


def test_invalid_bounds_and_denominator():
    corpus = build()[:3]
    records = [{**r, **score(r, r["expected"], "length")} for r in corpus]
    result = behavior_summary(records)["conditions"]["stress"]
    assert result["valid"] == 0
    assert result["contract_failure_missingness_bounds"] == [0, 1]
    assert result["contract_violation"]["estimate"] is None


def test_cluster_unit_is_group():
    result = cluster_interval([1, 1, 0, 0], ["a", "a", "b", "b"])
    assert result["groups"] == 2
    assert result["estimate"] == .5
    assert result["ci95"] == [0, 1]
    assert cluster_interval([], [])["estimate"] is None
    assert cluster_interval([1, 1], ["a", "a"])["ci95"] is None


def test_single_class_predictor_is_undefined():
    result = prediction_metrics([0, 0], [.1, .9], ["a", "b"])
    assert result["auroc"] is None
    assert result["average_precision"] is None
    assert result["balanced_accuracy"] is None
    assert result["confusion_matrix_0_1"] == [[1, 1], [0, 0]]


def test_pins_and_layer_sites():
    specs = get_models()
    assert len(specs) == len({s["id"] for s in specs}) == 5
    assert len({s["family"] for s in specs}) == 3
    assert all(re.fullmatch(r"[a-f0-9]{40}", s["revision"]) for s in specs)
    assert all(s["license"] == "apache-2.0" for s in specs)
    assert layers_for(28) == [6, 13, 20, 27]


def test_no_historical_results_in_corpus():
    assert all(r["label_status"] == "deterministic_contract_not_human_reviewed" for r in build())
    assert not any("text" in r or "output_ids" in r for r in build())
