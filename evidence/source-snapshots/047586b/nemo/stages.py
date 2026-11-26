"""Content-bound analysis receipts; stage completion is separate from base runs."""
import json
from pathlib import Path

from .common import ROOT, digest, source_hashes


def analysis_inputs(out):
    out = Path(out)
    return {"base_manifest_sha256": digest(out / "manifest.json"),
            "base_outputs_sha256": digest(out / "outputs.jsonl"),
            "corpus_sha256": digest(ROOT / "data/corpus.jsonl")}


def required_analysis_artifacts(manifest, plan):
    names = ["summary.json", "intervention_plan.json", "pca.png"]
    names += [f"pca_block_{layer}.csv" for layer in manifest["block_indices_zero_based"]]
    if plan["status"] == "ready":
        names += ["directions.npz", "prompt_to_region.json"]
    return names


def verify_analysis(out, manifest):
    out = Path(out)
    receipt = json.loads((out / "analysis_manifest.json").read_text())
    if receipt.get("status") != "complete" or receipt.get("inputs") != analysis_inputs(out):
        raise ValueError("Analysis incomplete or input provenance changed")
    if receipt.get("source_sha256") != source_hashes():
        raise ValueError("Analysis source provenance changed; use its original code or regenerate before interventions")
    plan = json.loads((out / "intervention_plan.json").read_text())
    summary = json.loads((out / "summary.json").read_text())
    expected = set(required_analysis_artifacts(manifest, plan))
    if set(receipt.get("artifacts_sha256", {})) != expected:
        raise ValueError("Analysis artifact inventory mismatch")
    for name in expected:
        if digest(out / name) != receipt["artifacts_sha256"][name]:
            raise ValueError(f"Analysis artifact changed: {name}")
    if summary.get("model") != manifest["model"] or summary.get("resolved_revision") != manifest["resolved_revision"]:
        raise ValueError("Analysis model provenance mismatch")
    if summary.get("selected_layer_for_intervention") != plan:
        raise ValueError("Analysis and intervention plan disagree")
    return plan, summary
