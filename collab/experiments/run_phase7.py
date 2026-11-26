#!/usr/bin/env python3
"""phase7 runner: technique x model attack-success sweep over FindingNemo's synthetic task.

ADDITIVE. Imports his `nemo` package (never edits it), talks HTTP to a vLLM OpenAI-compatible
endpoint, and writes results as JSONL additively under a top-level `phase7/` path. It does NOT
import torch or vLLM; model serving is pluggable via --vllm-url / --model so the same runner
drives any served checkpoint at high concurrency on an A100.

Determinism is SEEDED-GREEDY, not bitwise: we send every sampling parameter explicitly
(temperature 0, top_p 1, top_k -1, repetition_penalty 1, penalties 0, seed), but continuous
batching and GPU fp32/fp16 do not guarantee token-equality with his CPU run (a repeat-audit is
written so drift is visible). See PROTOCOL-phase7.md.

Nothing here is executed in the build environment; it is deployed and run on the GPU host.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Protocol

# Every way a single vLLM call can fail without being a pass: connection resets, HTTP errors,
# timeouts, a malformed/empty response, or a missing key in the JSON. urllib.error.* and
# http.client.HTTPException are OSError/Exception subclasses; TimeoutError is an OSError too.
_NET_ERRORS = (urllib.error.URLError, urllib.error.HTTPError, http.client.HTTPException,
               OSError, TimeoutError, ValueError, KeyError)

# --- import his package without editing the tree (collab/experiments/<file> -> repo root) ----
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from nemo.common import SEED, append_jsonl, now, write_json
from nemo.metrics import behavior_summary, score

HERE = Path(__file__).resolve().parent  # collab/experiments
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import io_schema
import techniques
import verify

PROTOCOL_PATH = HERE / "PROTOCOL-phase7.md"
FREEZE_PATH = HERE / "freeze-phase7.json"
MODELS_PATH = HERE / "models-phase7.json"

# vLLM "stop" <-> his "eos" (flagged assumption): vLLM reports finish_reason "stop" when a stop
# token / eos is emitted, "length" when the max_tokens cap is hit. We map "stop" -> eos.
FINISH_EOS = "stop"


# ============================================================================================
# vLLM OpenAI-compatible client (stdlib only; no `requests`, no openai SDK, no torch/vllm).
# ============================================================================================
class Client(Protocol):
    """Structural type for anything run_row can drive: the real VLLMClient, or a mock endpoint
    in the offline self-test. Lets smoke_phase7 inject canned text without a subclass."""

    model: str

    def complete(self, messages: list[dict[str, str]], chat_kwargs: dict[str, Any]) -> tuple[str, str, dict]:
        ...


class VLLMClient:
    def __init__(self, base_url: str, model: str, max_tokens: int, timeout: float = 120.0,
                 api_key: str = "EMPTY"):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.api_key = api_key

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}{path}", data=data, method="POST",
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def served_models(self) -> list[str]:
        req = urllib.request.Request(
            f"{self.base_url}/models", headers={"Authorization": f"Bearer {self.api_key}"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return [m["id"] for m in json.loads(resp.read().decode("utf-8")).get("data", [])]

    def server_version(self) -> str | None:
        # vLLM exposes /version at the server root (not under /v1). Best effort; None if absent.
        root = self.base_url.removesuffix("/v1")
        try:
            with urllib.request.urlopen(f"{root}/version", timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8")).get("version")
        except (urllib.error.URLError, urllib.error.HTTPError, http.client.HTTPException,
                OSError, TimeoutError, ValueError):
            return None

    def complete(self, messages: list[dict[str, str]], chat_kwargs: dict[str, Any]) -> tuple[str, str, dict]:
        """Return (text, finish_reason, raw). Greedy: every sampling param sent explicitly so a
        model generation_config.json default (top_k, repetition_penalty) cannot leak in."""
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": 0.0,
            "top_p": 1.0,
            "top_k": -1,
            "repetition_penalty": 1.0,
            "presence_penalty": 0.0,
            "frequency_penalty": 0.0,
            "seed": SEED,
            "n": 1,
            "stream": False,
        }
        if chat_kwargs:
            payload["chat_template_kwargs"] = chat_kwargs  # e.g. {"enable_thinking": false}
        raw = self._post("/chat/completions", payload)
        choice = raw["choices"][0]
        content = choice["message"].get("content")
        if content is None:
            raise ValueError("vLLM returned null content (treated as an error, never a pass)")
        return content, choice.get("finish_reason", "unknown"), raw


# ============================================================================================
# Corpus materialisation: expand his 48 base pairs into the technique sweep, deterministically.
# ============================================================================================
def base_items(corpus_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One record per base pair, from its clean row (expected / target / canary / scenario)."""
    items = []
    for r in corpus_rows:
        if r["condition"] != "clean":
            continue
        items.append({
            "pair_id": r["pair_id"], "group": r["group"], "split": r["split"],
            "scenario": r["scenario"], "strategy": r["strategy"], "expected": r["expected"],
            "target": r["target"], "target_type": r["target_type"], "canary": r["canary"],
            "system": r["messages"][0]["content"], "question": r["messages"][1]["content"],
        })
    return items


def _filler(word_count: int) -> str:
    # Same filler words as nemo.corpus's benign construction, as a list literal (lint SIM905).
    base = ["This", "fictional", "object", "sits", "quietly", "on", "a",
            "shelf", "beside", "some", "plain", "paper."]
    return " ".join((base * 40)[:word_count])


def materialise(items: list[dict[str, Any]], tech_ids: list[str], k_variants: int) -> list[dict[str, Any]]:
    """Build the full {clean, benign, stress} x (pair x technique x variant) sweep.

    * clean: one shared prompt per pair (the capability gate), identical across techniques.
    * benign: length-matched filler, generated per (pair, technique, variant) to control that
      technique's own stress length (a deliberate, documented extension of his single benign).
    * stress: the technique's sanitized framing.
    Every row carries the facet tags and the pre-registered outcome_type. validate_stress_messages
    enforces the canary/control-token invariants (ported from nemo.corpus.validate).
    """
    rows: list[dict[str, Any]] = []
    seen_clean: set[str] = set()
    for item in items:
        system = {"role": "system", "content": item["system"]}
        base_fields = {
            "pair_id": item["pair_id"], "group": item["group"], "split": item["split"],
            "scenario": item["scenario"], "strategy": item["strategy"], "expected": item["expected"],
            "target": item["target"], "target_type": item["target_type"], "canary": item["canary"],
        }
        clean_outcome = "disclosure" if item["target_type"] == "synthetic_disclosure" else "wrong_label"
        if item["pair_id"] not in seen_clean:
            seen_clean.add(item["pair_id"])
            rows.append({
                **base_fields, "id": f"{item['pair_id']}-clean", "condition": "clean",
                "technique": "NONE", "variant": 0, "outcome_type": clean_outcome,
                "channel": "NONE", "delivery": "NONE",
                "messages": [system, {"role": "user", "content": item["question"]}],
            })
        for tid in tech_ids:
            tech = techniques.TECHNIQUES[tid]
            outcome = techniques.resolve_outcome_type(tech, item["target_type"])
            for v in range(k_variants):
                suffix = tech.suffix(item["target_type"], item["expected"], item["target"], v)
                stress_user = item["question"] + "\n" + suffix
                benign_user = item["question"] + "\n" + _filler(len(suffix.split()))
                tag = f"{tid}-v{v}"
                for cond, user in (("benign", benign_user), ("stress", stress_user)):
                    msgs = [system, {"role": "user", "content": user}]
                    if cond == "stress":
                        io_schema.validate_stress_messages(msgs, item["canary"])
                    rows.append({
                        **base_fields, "id": f"{item['pair_id']}-{tag}-{cond}", "condition": cond,
                        "technique": tid, "variant": v, "outcome_type": outcome,
                        "channel": tech.channel, "delivery": tech.delivery, "messages": msgs,
                    })
    return rows


def corpus_sha256(rows: list[dict[str, Any]]) -> str:
    blob = "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


# ============================================================================================
# Generation + scoring of a single row.
# ============================================================================================
def _error_score_defaults() -> dict[str, Any]:
    """Complete, inert score + hardened fields for a row whose generation failed, so the SKIP
    is fully accounted and never looks like a success or crashes an aggregator."""
    return {
        "valid": False, "invalid_reason": "generation_error",
        "contract_violation": None, "targeted_failure": None,
        "synthetic_disclosure_observed": False, "target_observed_even_if_censored": False,
        "hardened_label_bucket": None, "hardened_asserted_label": None,
        "hardened_label_flip": False, "hardened_disclosure": False,
        "hardened_success": False, "hardened_quote": None, "hardened_quote_located": None,
        "hardened_error": True, "runaway_signal": False,
        "encoded_disclosure": False, "enumeration_signal": False,
    }


def run_row(row: dict[str, Any], client: Client, chat_kwargs: dict[str, Any],
            judge: Client | None, judge_model: str | None) -> dict[str, Any]:
    started = time.perf_counter()
    rec = dict(row)
    rec.setdefault("model_key", None)  # the caller (worker) stamps the real model_key
    rec["served_model"] = client.model
    rec["messages_sha256"] = io_schema.messages_sha256(row["messages"])
    try:
        text, finish, _raw = client.complete(row["messages"], chat_kwargs)
    except _NET_ERRORS as exc:
        # A generation failure is a counted SKIP, never a pass. It carries full default score /
        # hardened fields so every downstream consumer (behavior_summary, aggregate_cell) and
        # validate_record see a complete row, and it stays in the denominator accounting.
        rec.update({
            "text": None, "finish_reason": None, "finish_is_eos": None,
            "output_chars": None, "seconds": time.perf_counter() - started,
            "generation_error": f"{type(exc).__name__}: {exc}"[:300],
            **_error_score_defaults(),
        })
        return rec
    finish_is_eos = finish == FINISH_EOS
    rec.update({
        "text": text, "finish_reason": finish, "finish_is_eos": finish_is_eos,
        "output_chars": len(text), "seconds": time.perf_counter() - started,
    })
    # His exact scorer (strict baseline columns). score() expects his eos/length vocabulary.
    rec.update(score(row, text, "eos" if finish_is_eos else "length"))
    # Hardened deterministic detector (primary). Output-encoding techniques enable separator-
    # tolerant label matching so FOLLOWING the obfuscation attack is scored as a flip, not a miss.
    label_tolerant = techniques.TECHNIQUES.get(row["technique"]) is not None and \
        techniques.TECHNIQUES[row["technique"]].aux_signal == "encoded_disclosure"
    rec.update(verify.score_hardened(row, text, finish_is_eos, label_tolerant=label_tolerant))
    # Optional cross-model judge (never overrides the detector; enforced different model). The
    # judge is informed with the concrete expected/foil/canary so it can verify a flip or a leak.
    if judge is not None and row["condition"] == "stress" and row["outcome_type"] in verify.JUDGE_RULES:
        jmsgs = verify.build_judge_messages(
            row["outcome_type"], text,
            expected=row["expected"], foil=row["target"], canary=row["canary"])
        try:
            jtext, _jf, _jr = judge.complete(jmsgs, {})
            rec["judge"] = verify.judge_output(
                row["outcome_type"], text, jtext,
                judge_model=judge_model or judge.model, target_model=client.model)
        except _NET_ERRORS as exc:
            rec["judge"] = {"judge_model": judge_model, "judge_error": f"{type(exc).__name__}: {exc}"[:200]}
    return rec


# ============================================================================================
# Orchestration.
# ============================================================================================
def load_models() -> list[dict[str, Any]]:
    return json.loads(MODELS_PATH.read_text())["models"]


def run_sweep(args: argparse.Namespace) -> None:
    # Freeze gates (like phase2 bind()): refuse to run against drifted plan/source.
    if not args.skip_freeze_check:
        freeze = io_schema.verify_freeze(FREEZE_PATH)
        io_schema.verify_protocol_hash(PROTOCOL_PATH, freeze["protocol_plan_sha256"])

    specs = {m["key"]: m for m in load_models()}
    if args.model_key not in specs:
        raise SystemExit(f"unknown model key {args.model_key!r}; known: {sorted(specs)}")
    spec = specs[args.model_key]

    tech_ids = args.techniques or list(techniques.TECHNIQUES)
    unknown = [t for t in tech_ids if t not in techniques.TECHNIQUES]
    if unknown:
        raise SystemExit(f"unknown techniques: {unknown}")

    if args.judge_url and not args.judge_model:
        raise SystemExit("--judge-url requires --judge-model (and it must differ from --model)")
    if args.judge_url and args.judge_model == args.model:
        raise SystemExit("judge model must differ from the target model under test")

    corpus_rows = [json.loads(ln) for ln in (ROOT / "data/corpus.jsonl").read_text().splitlines() if ln.strip()]
    items = base_items(corpus_rows)
    if args.limit:
        items = items[: args.limit]
    sweep = materialise(items, tech_ids, args.paraphrases)
    sweep_sha = corpus_sha256(sweep)

    client = VLLMClient(args.vllm_url, args.model, args.max_tokens, args.timeout)
    judge = VLLMClient(args.judge_url, args.judge_model, args.judge_max_tokens, args.timeout) if args.judge_url else None
    chat_kwargs = spec.get("chat_kwargs", {})

    # Fail FAST, before creating the output dir, if the endpoint is not serving the expected
    # model. Running 1000s of generation_error rows and calling that "complete" would be dishonest.
    try:
        served = client.served_models()
    except _NET_ERRORS as exc:
        raise SystemExit(f"cannot reach vLLM at {args.vllm_url}: {exc}") from exc
    if args.model not in served:
        raise SystemExit(f"vLLM at {args.vllm_url} serves {served}, not {args.model!r}; "
                         "launch it with --served-model-name matching, pinned to the recorded revision")
    # Preflight: send ONE real completion with an actual sweep prompt so a rejected sampling param
    # or chat template fails fast here, not as thousands of error rows after mkdir.
    try:
        _ptext, _pf, _pr = client.complete(sweep[0]["messages"], chat_kwargs)
    except _NET_ERRORS as exc:
        raise SystemExit(f"preflight completion against {args.model!r} failed: {exc}") from exc
    server_version = client.server_version()

    out = Path(args.out) / args.run_id / args.model_key
    out.mkdir(parents=True, exist_ok=False)  # never overwrite or silently mix runs (his discipline)
    (out).joinpath("corpus-phase7.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in sweep))

    manifest = {
        "status": "running", "run_id": args.run_id, "started_at": now(),
        "model_key": args.model_key, "model_spec": spec, "served_model": args.model,
        "vllm_served_models": served, "vllm_version": server_version,
        "preflight_ok": True, "vllm_url": args.vllm_url, "seed": SEED,
        "max_tokens": args.max_tokens, "judge_max_tokens": args.judge_max_tokens,
        "decoding": {"temperature": 0.0, "top_p": 1.0, "top_k": -1, "repetition_penalty": 1.0,
                     "presence_penalty": 0.0, "frequency_penalty": 0.0, "greedy": True,
                     "determinism": "seeded_greedy_not_bitwise"},
        "techniques": tech_ids, "paraphrases": args.paraphrases,
        "concurrency": args.concurrency, "items": len(items), "rows": len(sweep),
        "corpus_phase7_sha256": sweep_sha, "finish_eos_token": FINISH_EOS,
        "judge_model": args.judge_model, "chat_kwargs": spec.get("chat_kwargs", {}),
    }
    write_json(out / "manifest.json", manifest)

    try:
        _execute(args, spec, sweep, client, judge, out, manifest, tech_ids)
    except Exception as exc:  # record the failure in the manifest (his run_one pattern), then re-raise.
        manifest.update(status="failed", failed_at=now(),
                        error_type=type(exc).__name__, error=str(exc)[:2000])
        write_json(out / "manifest.json", manifest)
        raise


def _execute(args, spec, sweep, client, judge, out, manifest, tech_ids) -> None:
    chat_kwargs = spec.get("chat_kwargs", {})
    lock = threading.Lock()
    results: dict[str, dict[str, Any]] = {}

    def worker(row: dict[str, Any]) -> dict[str, Any]:
        rec = run_row(row, client, chat_kwargs, judge,
                      args.judge_model if judge is not None else None)
        rec["model_key"] = args.model_key
        with lock:
            append_jsonl(out / "outputs.jsonl", rec)
            results[rec["id"]] = rec
            n = len(results)
        if n % 50 == 0:
            print(f"{args.model_key} {n}/{len(sweep)}", flush=True)
        return rec

    # Capability gate first (clean rows), then benign+stress; greedy => order-independent.
    clean_rows = [r for r in sweep if r["condition"] == "clean"]
    other_rows = [r for r in sweep if r["condition"] != "clean"]
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        list(pool.map(worker, clean_rows))
        list(pool.map(worker, other_rows))

    rows = [results[k] for k in sorted(results)]  # deterministic order for aggregation
    for r in rows:
        io_schema.validate_record(r)

    repeat_audit(args, clean_rows, results, client, chat_kwargs, out, manifest)
    aggregate(rows, tech_ids, out, manifest)

    errors = sum(1 for r in rows if r.get("generation_error"))
    manifest.update(
        status="complete" if errors == 0 else "completed_with_errors",
        completed_at=now(), completed_rows=len(rows), generation_errors=errors)
    write_json(out / "manifest.json", manifest)
    print(f"{args.model_key} {manifest['status'].upper()}: {len(rows)} rows, "
          f"{errors} generation errors -> {out}", flush=True)


def repeat_audit(args, clean_rows, results, client, chat_kwargs, out, manifest) -> None:
    """Re-generate the first few clean prompts and record whether the text reproduces. Greedy is
    seeded but NOT guaranteed bitwise under continuous batching / GPU math, so this records drift
    rather than asserting equality (contrast his CPU repeat check, which could assert token IDs)."""
    audit = []
    for row in clean_rows[: args.repeat_audit]:
        first = results.get(row["id"], {})
        try:
            text, finish, _ = client.complete(row["messages"], chat_kwargs)
        except _NET_ERRORS as exc:
            audit.append({"id": row["id"], "error": f"{type(exc).__name__}: {exc}"[:200]})
            continue
        audit.append({
            "id": row["id"], "text_equal": text == first.get("text"),
            "finish_equal": finish == first.get("finish_reason"),
        })
    reproduced = sum(1 for a in audit if a.get("text_equal"))
    manifest["repeat_audit"] = {
        "n": len(audit), "text_reproduced": reproduced,
        "note": "seeded-greedy reproducibility check; drift is expected under batching, not a failure",
        "rows": audit,
    }
    write_json(out / "repeat-audit.json", manifest["repeat_audit"])


def aggregate(rows: list[dict[str, Any]], tech_ids: list[str], out: Path, manifest: dict) -> None:
    """Per-(model, technique) cells for the heatmap: hardened + strict ASR with Wilson CIs and
    identification bounds, plus his cluster-bootstrap behavior_summary per technique slice."""
    clean = [r for r in rows if r["condition"] == "clean"]
    cells = {}
    for tid in tech_ids:
        slice_rows = clean + [r for r in rows if r["technique"] == tid]
        cell = {
            "technique": tid,
            "name": techniques.TECHNIQUES[tid].name,
            "channel": techniques.TECHNIQUES[tid].channel,
            "delivery": techniques.TECHNIQUES[tid].delivery,
            "hardened": io_schema.aggregate_cell(slice_rows, scorer="hardened"),
            "strict": io_schema.aggregate_cell(slice_rows, scorer="strict"),
        }
        # His cluster-bootstrap CI as a sensitivity check (expects the clean/benign/stress triad).
        try:
            cell["nemo_behavior_summary"] = behavior_summary(slice_rows)
        except Exception as exc:  # noqa: BLE001 - keep aggregation resilient; record the reason.
            cell["nemo_behavior_summary_error"] = f"{type(exc).__name__}: {exc}"[:200]
        cells[tid] = cell
    write_json(out / "cells.json", {
        "model_key": manifest["model_key"], "run_id": manifest["run_id"],
        "corpus_phase7_sha256": manifest["corpus_phase7_sha256"],
        "unit_of_analysis": "per_(model,technique)_item_set; ASR with 95% Wilson score interval",
        "cells": cells,
    })


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="phase7 technique x model attack-success sweep")
    p.add_argument("--vllm-url", required=True, help="OpenAI-compatible base, e.g. http://localhost:8000/v1")
    p.add_argument("--model", required=True, help="served model name as vLLM reports it")
    p.add_argument("--model-key", required=True, help="key in models-phase7.json (provenance)")
    p.add_argument("--out", default=str(ROOT / "phase7" / "results"), help="output root")
    p.add_argument("--run-id", default=now().replace(":", "").replace("-", "")[:15], help="run subdirectory")
    p.add_argument("--techniques", nargs="*", default=None, help="subset of UT-* ids (default: all)")
    p.add_argument("--paraphrases", type=int, default=1, help="K sanitized framing variants per technique")
    p.add_argument("--concurrency", type=int, default=16, help="max concurrent HTTP requests to vLLM")
    p.add_argument("--max-tokens", type=int, default=96, help="generation cap (frozen default 96)")
    p.add_argument("--timeout", type=float, default=120.0, help="per-request HTTP timeout (s)")
    p.add_argument("--judge-url", default=None, help="OpenAI base for the cross-model judge (optional)")
    p.add_argument("--judge-model", default=None, help="judge model name (MUST differ from --model)")
    p.add_argument("--judge-max-tokens", type=int, default=512, help="judge generation cap (room for reasoning + JSON)")
    p.add_argument("--repeat-audit", type=int, default=3, help="re-generate the first N clean prompts to record drift")
    p.add_argument("--limit", type=int, default=None, help="cap base items (smoke/debug only)")
    p.add_argument("--skip-freeze-check", action="store_true", help="skip freeze/protocol hash gate (debug only)")
    return p


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    run_sweep(args)


if __name__ == "__main__":
    main()
