"""Synthetic arrays test analysis mechanics, not model behavior or performance."""
import copy
import json

import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from nemo.analysis import evaluate_predictions, fit_selected, load_run, splits
from nemo.common import ROOT, digest, write_json
from nemo.corpus import build
from nemo.runtime import provenance


def test_scaler_fitted_only_on_train():
    x = np.array([[0.], [1.], [2.], [3.], [100.], [200.], [10000.]])
    y = np.array([0, 0, 1, 1, 0, 1, 1])
    factory = lambda c: make_pipeline(StandardScaler(), LogisticRegression(C=c))
    model, info = fit_selected(factory, x, y, np.array([0, 1, 2, 3]), np.array([4, 5]))
    assert model[0].mean_[0] == 1.5
    assert info["C"] == .1  # deterministic tie break
    assert len(info["trials"]) == 3


def test_one_class_training_skips_probe():
    model, status = fit_selected(lambda c: None, np.zeros((4, 3)), np.zeros(4), np.array([0, 1]), np.array([2, 3]))
    assert model is None
    assert status["status"] == "undefined"


def test_invalid_rows_excluded_from_fit():
    rows = [{"split": "train", "valid": True}, {"split": "train", "valid": False}, {"split": "test", "valid": True}]
    assert splits(rows)["train"].tolist() == [0]
    assert splits(rows)["validation"].size == 0


def test_absent_condition_not_misreported():
    rows = [{"condition": "stress", "group": "a"}]
    metrics = evaluate_predictions(rows, np.array([0]), np.array([0]), np.array([.1]))
    assert metrics["clean"]["n"] == 0
    assert metrics["stress"]["auroc"] is None


def test_partial_run_cannot_be_analyzed(tmp_path):
    write_json(tmp_path / "manifest.json", {"status": "failed"})
    with pytest.raises(ValueError, match="complete run"):
        load_run(tmp_path, build())


def test_changed_corpus_rejected(tmp_path):
    write_json(tmp_path / "manifest.json", {"status": "complete", "corpus_sha256": "wrong"})
    with pytest.raises(ValueError, match="Corpus checksum"):
        load_run(tmp_path, build())


def test_runtime_packages_installed_and_supported():
    import torch
    from transformers import LlamaForCausalLM, Qwen2ForCausalLM, Qwen3ForCausalLM
    # Class import checks only: no random model instantiation.
    assert all(c is not None for c in [LlamaForCausalLM, Qwen2ForCausalLM, Qwen3ForCausalLM])
    assert torch.cuda.is_available() is False
    assert provenance()["packages"]["transformers"] == "4.51.3"


@pytest.mark.parametrize("tuple_output", [False, True])
def test_intervention_only_changes_final_prefill_token(tuple_output):
    import torch
    from nemo.runtime import prefill_hook
    residual = torch.arange(12, dtype=torch.float32).reshape(1, 3, 4)
    saved, visited = {}, set()
    hook = prefill_hook(2, visited, saved, {"layer": 2, "delta": np.ones(4)})
    output = (residual, "untouched") if tuple_output else residual
    result = hook(None, None, output)
    tensor = result[0] if tuple_output else result
    assert torch.equal(tensor[:, :-1], residual[:, :-1])
    assert torch.equal(tensor[:, -1], residual[:, -1] + 1)
    assert np.array_equal(saved[2], residual[0, -1].numpy())
    second = hook(None, None, output)
    assert second is output
    if tuple_output:
        assert result[1] == "untouched"


def test_sham_is_exact_identity():
    import torch
    from nemo.runtime import prefill_hook
    residual = torch.arange(12, dtype=torch.float32).reshape(1, 3, 4)
    hook = prefill_hook(2, set(), {}, {"layer": 2, "delta": np.zeros(4)})
    assert torch.equal(hook(None, None, residual), residual)


def test_audit_never_counts_missing_models(tmp_path):
    from nemo.audit import audit
    result = audit(tmp_path)
    assert result["completed_generations"] == 0
    assert result["five_model_requirement_satisfied"] is False
    with pytest.raises(ValueError, match="0/5"):
        audit(tmp_path, require_five=True)
