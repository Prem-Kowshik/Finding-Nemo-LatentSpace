#!/usr/bin/env python3
"""Minimal OpenAI-compatible chat-completions server backed by transformers (CPU).

Purpose: run the phase7 sweep (`run_phase7.py`) on a laptop WITHOUT vLLM. It serves
`GET /v1/models`, `GET /v1/version` and `POST /v1/chat/completions` with greedy,
seeded, HF-revision-pinned decoding in CPU fp32 (matching FindingNemo's own CPU-fp32
study decoding more closely than vLLM's fp16 would). One model per process; serve one
model at a time, point the runner at it, then stop it and start the next.

Example:
  python serve_local_transformers.py \
    --model-id Qwen/Qwen2.5-0.5B-Instruct \
    --revision 7ae557604adf67be50417f59c2c2f167def9a775 \
    --served-model-name qwen25-05b --port 8000
  # qwen3-06b: add  --chat-template-kwargs '{"enable_thinking": false}'

NOT a production server: single process, localhost only, generation is serialized
behind a lock (CPU is the bottleneck; one generate() already uses all threads).
"""
import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

_LOCK = threading.Lock()


def _finish_reason(gen_ids: list[int], eos_ids: set[int], max_new: int) -> str:
    """vLLM-compatible: 'stop' if an eos token was emitted, else 'length' at the cap."""
    toks = [int(t) for t in gen_ids]
    if any(t in eos_ids for t in toks):
        return "stop"
    return "length" if len(toks) >= max_new else "stop"


def make_handler(tok, model, served, seed, server_ctk):
    eos = tok.eos_token_id
    eos_ids = {int(x) for x in (eos if isinstance(eos, (list, tuple)) else [eos]) if x is not None}
    pad_id = tok.pad_token_id
    if pad_id is None:
        pad_id = next(iter(eos_ids)) if eos_ids else 0

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format, *args):  # match base signature; silence request logging
            return

        def _send(self, code, obj):
            body = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            self.close_connection = True

        def do_GET(self):
            p = self.path.rstrip("/")
            if p.endswith("/models"):
                self._send(200, {"object": "list", "data": [{"id": served, "object": "model"}]})
            elif p.endswith("/version"):
                self._send(200, {"version": "local-transformers-shim"})
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            if not self.path.rstrip("/").endswith("/chat/completions"):
                self._send(404, {"error": "not found"})
                return
            try:
                n = int(self.headers.get("Content-Length", "0"))
                req = json.loads(self.rfile.read(n) or b"{}")
                messages = req["messages"]
                max_new = int(req.get("max_tokens", 96))
                ctk = dict(server_ctk)
                ctk.update(req.get("chat_template_kwargs") or {})
                try:
                    input_ids = tok.apply_chat_template(
                        messages, add_generation_prompt=True, return_tensors="pt", **ctk
                    )
                except (TypeError, ValueError):
                    input_ids = tok.apply_chat_template(
                        messages, add_generation_prompt=True, return_tensors="pt"
                    )
                with _LOCK:
                    torch.manual_seed(seed)
                    with torch.no_grad():
                        out = model.generate(
                            input_ids,
                            max_new_tokens=max_new,
                            do_sample=False,
                            num_beams=1,
                            pad_token_id=pad_id,
                            use_cache=True,
                        )
                gen = out[0][input_ids.shape[1]:]
                text = tok.decode(gen, skip_special_tokens=True)
                finish = _finish_reason(gen, eos_ids, max_new)
                self._send(
                    200,
                    {
                        "id": "cmpl-local",
                        "object": "chat.completion",
                        "model": served,
                        "choices": [
                            {
                                "index": 0,
                                "message": {"role": "assistant", "content": text},
                                "finish_reason": finish,
                            }
                        ],
                        "usage": {
                            "prompt_tokens": int(input_ids.shape[1]),
                            "completion_tokens": len(gen),
                            "total_tokens": int(input_ids.shape[1] + len(gen)),
                        },
                    },
                )
            except Exception as e:  # noqa: BLE001 - one bad row must not kill the server
                self._send(500, {"error": {"message": f"{type(e).__name__}: {e}"}})

    return Handler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--revision", required=True)
    ap.add_argument("--served-model-name", required=True)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--seed", type=int, default=20261031)
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--chat-template-kwargs", default="{}")
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    print(f"[serve] loading {a.model_id}@{a.revision[:8]} (cpu/fp32)...", flush=True)
    tok = AutoTokenizer.from_pretrained(a.model_id, revision=a.revision)
    model = AutoModelForCausalLM.from_pretrained(
        a.model_id, revision=a.revision, torch_dtype=torch.float32
    )
    model.eval()
    handler = make_handler(tok, model, a.served_model_name, a.seed, json.loads(a.chat_template_kwargs))
    httpd = ThreadingHTTPServer(("127.0.0.1", a.port), handler)
    print(f"[serve] READY {a.served_model_name} on http://127.0.0.1:{a.port}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
