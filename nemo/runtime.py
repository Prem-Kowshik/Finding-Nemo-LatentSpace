"""Pinned pretrained inference only. No random-model fallback and no paid APIs."""
import copy
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import time
from pathlib import Path

import numpy as np

from .common import ROOT, SEED, append_jsonl, digest, now, source_hashes, write_json
from .metrics import score


def provenance():
    packages = {}
    for name in ["torch", "transformers", "huggingface-hub", "numpy", "scikit-learn", "safetensors"]:
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    return {"python": platform.python_version(), "platform": platform.platform(), "cpu_count": os.cpu_count(), "packages": packages}


def get_models():
    return json.loads((ROOT / "models.json").read_text())["models"]


def layers_for(depth):
    return sorted(set(max(0, round(depth * f) - 1) for f in [.25, .5, .75, 1.]))


def prefill_hook(index, visited, activations, intervention):
    """Capture raw residual, then optionally perturb only the final prefill token."""
    def hook(module, inputs, output):
        import torch
        if index in visited:
            return output
        visited.add(index)
        hidden = output[0] if isinstance(output, tuple) else output
        activations[index] = hidden[0, -1].detach().float().cpu().numpy().copy()
        if intervention is None or intervention["layer"] != index:
            return output
        updated = hidden.clone()
        delta = torch.as_tensor(intervention["delta"], dtype=hidden.dtype, device=hidden.device)
        updated[:, -1, :] += delta
        return (updated,) + output[1:] if isinstance(output, tuple) else updated
    return hook


class PretrainedRunner:
    def __init__(self, spec, cache_dir, threads=4):
        import torch
        from huggingface_hub import HfApi, snapshot_download
        from transformers import AutoModelForCausalLM, AutoTokenizer

        if not re.fullmatch(r"[0-9a-f]{40}", spec["revision"]):
            raise ValueError("A full pinned revision is required")
        torch.set_num_threads(threads)
        torch.manual_seed(SEED)
        torch.use_deterministic_algorithms(True)
        self.spec = spec
        t0 = time.perf_counter()
        # An immutable-revision metadata check must succeed before downloading/loading.
        info = HfApi(token=False).model_info(spec["id"], revision=spec["revision"])
        if info.sha != spec["revision"]:
            raise ValueError("Resolved revision mismatch")
        card = info.card_data.to_dict() if info.card_data is not None else {}
        if card.get("license") != spec["license"]:
            raise ValueError("Declared license changed or cannot be verified")
        snapshot = Path(snapshot_download(spec["id"], revision=spec["revision"], token=False,
                                         cache_dir=cache_dir, allow_patterns=["*.json", "*.txt", "*.model", "*.safetensors", "README.md", "LICENSE*"]))
        if snapshot.name != info.sha:
            raise ValueError("Snapshot directory is not resolved commit")
        self.tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True, trust_remote_code=False)
        self.model = AutoModelForCausalLM.from_pretrained(snapshot, local_files_only=True, trust_remote_code=False,
                                                       use_safetensors=True, torch_dtype=torch.float32,
                                                       attn_implementation="eager").eval()
        self.layers = layers_for(self.model.config.num_hidden_layers)
        self.blocks = self.model.model.layers
        self.generation_config = copy.deepcopy(self.model.generation_config)
        self.generation_config.do_sample = False
        self.generation_config.num_beams = 1
        self.generation_config.repetition_penalty = 1.
        self.generation_config.temperature = None
        self.generation_config.top_p = None
        self.generation_config.top_k = None
        self.generation_config.pad_token_id = self.tokenizer.eos_token_id
        # Transformers >=4.50 model defaults can override an explicit False in
        # a copied GenerationConfig. Call kwargs have precedence; disable that
        # fallback and bind the effective settings to the run manifest.
        self.generation_call_overrides = {"use_model_defaults": False, "do_sample": False,
                                          "num_beams": 1, "repetition_penalty": 1.}
        effective, _ = self.model._prepare_generation_config(
            self.generation_config, **self.generation_call_overrides)
        if effective.do_sample or effective.num_beams != 1 or effective.repetition_penalty != 1.:
            raise ValueError("Effective generation settings violate the greedy protocol")
        files = {str(p.relative_to(snapshot)): {"sha256": digest(p), "bytes": p.stat().st_size} for p in sorted(snapshot.rglob("*")) if p.is_file()}
        self.manifest = {
            "model": spec, "resolved_revision": info.sha, "resolved_license": card.get("license"),
            "parameter_count": sum(p.numel() for p in self.model.parameters()),
            "model_class": type(self.model).__name__, "tokenizer_class": type(self.tokenizer).__name__,
            "dtype": "float32", "device": "cpu", "threads": threads, "seed": SEED,
            "block_indices_zero_based": self.layers, "activation_site": "decoder_block_output_raw_residual_last_prompt_token_before_any_generation",
            "hidden_size": self.model.config.hidden_size, "files": files,
            "generation_config": self.generation_config.to_dict(), "load_and_hash_seconds": time.perf_counter() - t0,
            "generation_call_overrides": self.generation_call_overrides,
            "effective_generation_config": effective.to_dict(),
            "runtime": provenance(), "source_sha256": source_hashes(),
        }

    def generate(self, row, max_new_tokens=32, intervention=None):
        import torch
        prompt = self.tokenizer.apply_chat_template(row["messages"], tokenize=False, add_generation_prompt=True, **self.spec["chat_kwargs"])
        encoded = self.tokenizer(prompt, return_tensors="pt", add_special_tokens=False)
        prompt_ids = encoded["input_ids"][0].tolist()
        if len(prompt_ids) + max_new_tokens > self.model.config.max_position_embeddings:
            raise ValueError("Prompt would exceed context; refusing truncation")
        activations, handles, visited = {}, [], set()

        for index in self.layers:
            handles.append(self.blocks[index].register_forward_hook(prefill_hook(index, visited, activations, intervention)))
        started = time.perf_counter()
        try:
            with torch.inference_mode():
                output = self.model.generate(**encoded, generation_config=self.generation_config,
                                             **self.generation_call_overrides,
                                             max_new_tokens=max_new_tokens, use_cache=True)
        finally:
            for h in handles:
                h.remove()
        ids = output[0, len(prompt_ids):].tolist()
        text = self.tokenizer.decode(ids, skip_special_tokens=True)
        eos = self.generation_config.eos_token_id
        eos = [eos] if isinstance(eos, int) else (eos or [])
        finish = "eos" if ids and ids[-1] in eos else "length"
        if set(activations) != set(self.layers):
            raise ValueError("Missing activation hooks")
        array = np.stack([activations[i] for i in self.layers])
        if not np.isfinite(array).all():
            raise ValueError("Nonfinite activations")
        record = {
            "id": row["id"], "model_key": self.spec["key"], "prompt": prompt,
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "input_ids": prompt_ids,
            "output_ids": ids, "text": text, "prompt_tokens": len(prompt_ids), "output_tokens": len(ids),
            "finish_reason": finish, "seconds": time.perf_counter() - started, **score(row, text, finish),
        }
        return record, array


def run_one(spec, rows, out, cache_dir, threads=4, max_new_tokens=32):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)  # Never overwrite or silently mix runs.
    manifest = {"status": "initializing", "status_scope": "base_generations_only", "started_at": now(), "model": spec, "completed_generations": 0,
                "corpus_sha256": digest(ROOT / "data/corpus.jsonl"), "runtime": provenance(),
                "source_sha256": source_hashes(), "max_new_tokens": max_new_tokens}
    write_json(out / "manifest.json", manifest)
    try:
        runner = PretrainedRunner(spec, cache_dir, threads)
        manifest.update(runner.manifest)
        manifest["status"] = "running"
        write_json(out / "manifest.json", manifest)
        (out / "activations").mkdir()
        started = time.perf_counter()
        for row in rows:
            record, array = runner.generate(row, max_new_tokens)
            path = out / "activations" / (row["id"] + ".npz")
            np.savez_compressed(path, residuals=array, layers=np.array(runner.layers))
            record["activation_file"] = str(path.relative_to(out))
            record["activation_sha256"] = digest(path)
            append_jsonl(out / "outputs.jsonl", record)
            manifest["completed_generations"] += 1
            write_json(out / "manifest.json", manifest)
            print(f"{spec['key']} {manifest['completed_generations']}/{len(rows)} {row['id']} valid={record['valid']}", flush=True)
        manifest.update(status="complete", completed_at=now(), generation_seconds=time.perf_counter() - started)
        write_json(out / "manifest.json", manifest)
        return runner
    except Exception as exc:
        # Retain any completed outputs. No fabricated rows for missing generations.
        manifest.update(status="failed", error_type=type(exc).__name__, error=str(exc)[:2000], failed_at=now())
        write_json(out / "manifest.json", manifest)
        raise
