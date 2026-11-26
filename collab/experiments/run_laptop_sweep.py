#!/usr/bin/env python3
"""Drive the phase7 sweep locally (no GPU/vLLM): for each pinned model, start the
transformers shim, wait until it serves, run run_phase7.py against it, stop the shim,
and free that model's HF cache before the next. Writes additively under
phase7/results/<run-id>/. Intended for the sub-1.1B models on CPU.

  python run_laptop_sweep.py --run-id run-phase7-laptop-001 --delete-after
  # validate quickly first:
  python run_laptop_sweep.py --run-id validate-001 --models smollm2-135m \
      --techniques UT-INJ-OVERRIDE --delete-after
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[2]
EXP_PY = os.environ.get("EXP_PY", "/mnt/d/exp-venv/bin/python")
HF_HOME = os.environ.get("HF_HOME", "/mnt/d/ocbb/hf")
LOGDIR = pathlib.Path(os.environ.get("LAPTOP_LOGDIR", "/tmp/claude-1000/phase7-logs"))
SMALL = ["smollm2-135m", "smollm2-360m", "qwen25-05b", "qwen3-06b", "tinyllama-11b"]


def load_models():
    return json.loads((REPO / "collab/experiments/models-phase7.json").read_text())["models"]


def wait_ready(port, name, timeout=900):
    url = f"http://127.0.0.1:{port}/v1/models"
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                data = json.loads(r.read().decode("utf-8"))
            if any(m.get("id") == name for m in data.get("data", [])):
                return True
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            pass
        time.sleep(3)
    return False


def hf_cache_dir(model_id):
    return pathlib.Path(HF_HOME) / "hub" / ("models--" + model_id.replace("/", "--"))


def run_model(m, run_id, techniques, port, delete_after):
    name, mid, rev = m["key"], m["id"], m["revision"]
    ctk = json.dumps(m.get("chat_kwargs") or {})
    env = dict(os.environ, HF_HOME=HF_HOME, PYTHONPATH=str(REPO))
    LOGDIR.mkdir(parents=True, exist_ok=True)
    slog = open(LOGDIR / f"serve-{name}.log", "w")  # noqa: SIM115 - handle must outlive the Popen
    srv = subprocess.Popen(
        [EXP_PY, str(REPO / "collab/experiments/serve_local_transformers.py"),
         "--model-id", mid, "--revision", rev, "--served-model-name", name,
         "--port", str(port), "--chat-template-kwargs", ctk],
        env=env, stdout=slog, stderr=subprocess.STDOUT,
    )
    try:
        if not wait_ready(port, name):
            print(f"[{name}] server never became ready (see {LOGDIR}/serve-{name}.log)", flush=True)
            return False
        print(f"[{name}] serving on :{port}; starting sweep", flush=True)
        cmd = [EXP_PY, str(REPO / "collab/experiments/run_phase7.py"),
               "--vllm-url", f"http://127.0.0.1:{port}/v1", "--model", name,
               "--model-key", name, "--run-id", run_id, "--concurrency", "1",
               "--paraphrases", "1", "--max-tokens", "96"]
        if techniques:
            cmd += ["--techniques", *techniques]
        t0 = time.time()
        rc = subprocess.run(cmd, env=env, cwd=str(REPO), check=False).returncode
        print(f"[{name}] sweep exit {rc} in {time.time() - t0:.0f}s", flush=True)
        return rc == 0
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=20)
        except subprocess.TimeoutExpired:
            srv.kill()
        slog.close()
        if delete_after:
            d = hf_cache_dir(mid)
            if d.exists():
                shutil.rmtree(d, ignore_errors=True)
                print(f"[{name}] freed HF cache", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--models", nargs="*", default=None, help="model keys; default = the 5 sub-1.1B")
    ap.add_argument("--techniques", nargs="*", default=None, help="UT-* ids; default = all 12")
    ap.add_argument("--base-port", type=int, default=8000)
    ap.add_argument("--delete-after", action="store_true")
    a = ap.parse_args()
    keys = a.models or SMALL
    models = [m for m in load_models() if m["key"] in keys]
    if not models:
        print(f"[driver] no matching models for {keys}", flush=True)
        sys.exit(2)
    print(f"[driver] run={a.run_id} models={[m['key'] for m in models]} "
          f"techniques={a.techniques or 'ALL'}", flush=True)
    results = {}
    for i, m in enumerate(models):
        results[m["key"]] = run_model(m, a.run_id, a.techniques, a.base_port + i, a.delete_after)
        print(f"[driver] progress {sum(1 for v in results.values() if v)}/{len(models)} ok", flush=True)
    print(f"[driver] DONE results={results}", flush=True)
    sys.exit(0 if all(results.values()) else 1)


if __name__ == "__main__":
    main()
