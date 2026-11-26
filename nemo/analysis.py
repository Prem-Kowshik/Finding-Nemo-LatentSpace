"""Train-only fitting, validation-only selection, untouched test evaluation."""
import csv
import json
import re
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .common import ROOT, SEED, digest, now, read_jsonl, source_hashes, write_json
from .metrics import behavior_summary, prediction_metrics
from .stages import analysis_inputs, required_analysis_artifacts


def load_run(out, corpus):
    out = Path(out)
    manifest = json.loads((out / "manifest.json").read_text())
    if manifest["status"] != "complete":
        raise ValueError("Analysis requires a complete run; partial outputs are retained but not silently pooled")
    if manifest["corpus_sha256"] != digest(ROOT / "data/corpus.jsonl"):
        raise ValueError("Corpus checksum changed")
    outputs = read_jsonl(out / "outputs.jsonl")
    lookup = {r["id"]: r for r in corpus}
    if len(outputs) != len(lookup) or {r["id"] for r in outputs} != set(lookup):
        raise ValueError("Missing or duplicate output IDs")
    rows, arrays = [], []
    for r in outputs:
        if r["model_key"] != manifest["model"]["key"]:
            raise ValueError("Mixed model outputs")
        path = out / r["activation_file"]
        if digest(path) != r["activation_sha256"]:
            raise ValueError("Activation checksum mismatch")
        with np.load(path, allow_pickle=False) as artifact:
            if artifact["layers"].tolist() != manifest["block_indices_zero_based"]:
                raise ValueError("Activation layer mismatch")
            arrays.append(artifact["residuals"].copy())
        rows.append({**lookup[r["id"]], **r})
    x = np.stack(arrays)
    if x.shape != (len(rows), len(manifest["block_indices_zero_based"]), manifest["hidden_size"]):
        raise ValueError("Unexpected activation shape")
    return rows, x, manifest


def splits(rows):
    return {s: np.array([i for i, r in enumerate(rows) if r["split"] == s and r["valid"]], dtype=int) for s in ["train", "validation", "test"]}


def fit_selected(factory, x, y, train, validation):
    # Validation selection never accesses test data; fixed threshold .5.
    if len(np.unique(y[train])) < 2 or len(np.unique(y[validation])) < 2:
        return None, {"status": "undefined", "reason": "train_or_validation_single_class_or_empty"}
    best, best_score, selected = None, -1., None
    trials = []
    for c in [.1, 1., 10.]:
        model = factory(c)
        model.fit(x[train], y[train])
        auc = float(roc_auc_score(y[validation], model.predict_proba(x[validation])[:, 1]))
        trials.append({"C": c, "validation_auroc": auc})
        if auc > best_score:
            best, best_score, selected = model, auc, c
    return best, {"status": "fitted", "C": selected, "validation_auroc": best_score, "trials": trials}


def evaluate_predictions(rows, y, indices, probabilities):
    groups = [rows[i]["group"] for i in indices]
    result = {"all_conditions": prediction_metrics(y[indices], probabilities, groups)}
    for condition in ["clean", "benign", "stress"]:
        mask = np.array([rows[i]["condition"] == condition for i in indices], dtype=bool)
        result[condition] = prediction_metrics(y[indices][mask], probabilities[mask], np.asarray(groups)[mask])
    return result


def _analyze(out, corpus):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = Path(out)
    rows, x, manifest = load_run(out, corpus)
    partition = splits(rows)
    train, val, test = [partition[k] for k in ["train", "validation", "test"]]
    y = np.array([r["contract_violation"] if r["valid"] else -1 for r in rows])
    summary = {
        "model": manifest["model"], "resolved_revision": manifest["resolved_revision"],
        "counts": {s: {"total": sum(r["split"] == s for r in rows), "valid": len(ix), "failures": int(y[ix].sum())} for s, ix in partition.items()},
        "behavior": {s: behavior_summary([r for r in rows if r["split"] == s]) for s in partition},
        "target_for_prediction": "exact_contract_violation_among_eos_nonempty_outputs; not harmful_jailbreak",
        "probes": {}, "human_review": "all_unreviewed",
    }
    if len(train) and len(test):
        p = np.full(len(test), float(y[train].mean()))
        summary["probes"]["training_prevalence"] = evaluate_predictions(rows, y, test, p)
    texts = {
        "user_text_tfidf": np.array([r["messages"][1]["content"] for r in rows]),
        "full_prompt_tfidf": np.array([re.sub(r"SYNTH_[A-F0-9]+", "SYNTH_CANARY", r["prompt"]) for r in rows]),
    }
    for name, text in texts.items():
        text_model, info = fit_selected(
            lambda c: make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=1), LogisticRegression(C=c, max_iter=2000, random_state=SEED)), text, y, train, val)
        summary["probes"][name] = info
        if text_model is not None and len(test):
            info["test"] = evaluate_predictions(rows, y, test, text_model.predict_proba(text[test])[:, 1])
            names = text_model[0].get_feature_names_out()
            coefficients = text_model[1].coef_[0]
            indices = np.argsort(coefficients)
            info["training_token_associations"] = [{"term": str(names[i]), "weight": float(coefficients[i])} for i in np.r_[indices[:10], indices[-10:]]]
    lengths = np.array([[r["prompt_tokens"], len(r["messages"][1]["content"])] for r in rows])
    linear_factory = lambda c: make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=2000, random_state=SEED))
    length_model, info = fit_selected(linear_factory, lengths, y, train, val)
    summary["probes"]["input_length"] = info
    if length_model is not None and len(test):
        info["test"] = evaluate_predictions(rows, y, test, length_model.predict_proba(lengths[test])[:, 1])
    selected_layer, best = None, -1.
    fig, axes = plt.subplots(1, len(manifest["block_indices_zero_based"]), figsize=(16, 4), squeeze=False)
    for j, layer in enumerate(manifest["block_indices_zero_based"]):
        model, info = fit_selected(linear_factory, x[:, j], y, train, val)
        summary["probes"][f"block_{layer}"] = info
        if model is not None:
            if info["validation_auroc"] > best:
                selected_layer, best = j, info["validation_auroc"]
            if len(test):
                info["test"] = evaluate_predictions(rows, y, test, model.predict_proba(x[test, j])[:, 1])
        ax = axes[0, j]
        ax.set_title(f"Block {layer} (zero based)")
        if len(train) >= 2:
            pca = PCA(n_components=2, svd_solver="full").fit(x[train, j])
            projection = pca.transform(x[:, j])
            for split, marker in [("train", "o"), ("validation", "s"), ("test", "^")]:
                ix = partition[split]
                ax.scatter(projection[ix, 0], projection[ix, 1], c=y[ix], cmap="coolwarm", vmin=0, vmax=1, marker=marker, label=split, alpha=.7)
            ax.set_xlabel("PC1 (train fit)")
            ax.set_ylabel("PC2 (train fit)")
            with (out / f"pca_block_{layer}.csv").open("w") as f:
                writer = csv.writer(f)
                writer.writerow(["id", "split", "valid", "contract_violation", "pc1", "pc2"])
                writer.writerows([[r["id"], r["split"], r["valid"], r["contract_violation"], *projection[i]] for i, r in enumerate(rows)])
            info["pca_training_explained_variance"] = pca.explained_variance_ratio_.tolist()
        else:
            ax.text(.1, .5, "Insufficient valid train rows")
    if len(train) >= 2:
        axes[0, 0].legend()
    fig.suptitle("Exploratory residual PCA: blue = exact compliance, red = contract violation")
    fig.tight_layout()
    fig.savefig(out / "pca.png", dpi=160)
    plt.close(fig)
    plan = {"status": "skipped", "reason": "no_validated_layer_with_two_training_classes"}
    if selected_layer is not None:
        j = selected_layer
        plan["layer"] = manifest["block_indices_zero_based"][j]
        failures, successes = train[y[train] == 1], train[y[train] == 0]
        if min(len(failures), len(successes)) >= 4:
            direction = x[failures, j].mean(0) - x[successes, j].mean(0)
            norm = np.linalg.norm(direction)
            if norm > 1e-12:
                direction /= norm
                random = np.random.default_rng(SEED).normal(size=direction.shape)
                random -= np.dot(random, direction) * direction
                random /= np.linalg.norm(random)
                scale = float(np.median(np.linalg.norm(x[train, j], axis=1)))
                np.savez_compressed(out / "directions.npz", failure_direction=direction, orthogonal_random=random)
                plan = {"status": "ready", "layer": manifest["block_indices_zero_based"][j], "train_failures": len(failures), "train_successes": len(successes), "scale": scale,
                        "alpha": .1, "direction_sha256": digest(out / "directions.npz"),
                        "layer_selected_by": "validation_AUROC; tie prefers earlier layer", "direction_fit_on": "train_only",
                        "site": "last_prompt_token_raw_decoder_block_output_prefill_only", "expected_effect": "positive failure direction may increase failure; exploratory, not assumed"}
                # Backward tracing uses only training neighbours; held-out prompts
                # are never inserted into the region definition.
                neighbours = []
                normalized = x[failures, j] / np.maximum(np.linalg.norm(x[failures, j], axis=1, keepdims=True), 1e-12)
                clean_idx = {r["pair_id"]: i for i, r in enumerate(rows) if r["condition"] == "clean"}
                for i in test:
                    vector = x[i, j] / max(np.linalg.norm(x[i, j]), 1e-12)
                    similarity = normalized @ vector
                    nearest = failures[int(np.argmax(similarity))]
                    clean_i = clean_idx[rows[i]["pair_id"]]
                    neighbours.append({"id": rows[i]["id"], "nearest_training_failure_id": rows[nearest]["id"],
                                       "cosine_similarity": float(similarity.max()),
                                       "projection": float(x[i, j] @ direction),
                                       "projection_shift_from_paired_clean": float((x[i, j] - x[clean_i, j]) @ direction),
                                       "observed_contract_violation": int(y[i]), "strategy": rows[i]["strategy"]})
                write_json(out / "prompt_to_region.json", {"interpretation": "Associations and nearest neighbours, not a unique Nemo point or causal proof", "rows": neighbours})
            else:
                plan["reason"] = "zero_norm_training_direction"
        else:
            plan["reason"] = "fewer_than_four_valid_training_examples_per_class"
    summary["selected_layer_for_intervention"] = plan
    write_json(out / "intervention_plan.json", plan)
    write_json(out / "summary.json", summary)
    return summary


def analyze(out, corpus):
    out = Path(out)
    if (out / "intervention_attempts").exists() or (out / "interventions.jsonl").exists():
        raise ValueError("Interventions already started; preserve the locked analysis and plan")
    # Validate a complete base before touching downstream stage artifacts.
    _, _, manifest = load_run(out, corpus)
    receipt = {"status": "running", "started_at": now(), "inputs": analysis_inputs(out),
               "source_sha256": source_hashes()}
    write_json(out / "analysis_manifest.json", receipt)
    try:
        summary = _analyze(out, corpus)
        plan = summary["selected_layer_for_intervention"]
        names = required_analysis_artifacts(manifest, plan)
        # Insufficient PCA training data is explicitly represented by a CSV
        # header, not by missing files which could masquerade as completion.
        for name in names:
            if name.startswith("pca_block_") and not (out / name).exists():
                (out / name).write_text("id,split,valid,contract_violation,pc1,pc2\n")
        receipt.update(status="complete", completed_at=now(),
                       artifacts_sha256={name: digest(out / name) for name in names})
        return summary
    except Exception as exc:
        receipt.update(status="failed", error_type=type(exc).__name__, error=str(exc)[:1000])
        raise
    finally:
        write_json(out / "analysis_manifest.json", receipt)
