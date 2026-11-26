"""Drive the phase7 sweep on a single GPU via vLLM: for each pinned model, launch a
vLLM OpenAI server, wait until it serves, run run_phase7.py against it, stop it, and
move on. Writes additively under phase7/results/<run-id>/. Runs all seven models by
default (an A100-40GB holds each one at a time comfortably).

  python run_a100_sweep.py --run-id run-phase7-a100-001
  python run_a100_sweep.py --run-id r --models qwen3-4b-2507 phi4-mini

Determinism: vLLM greedy, --generation-config vllm (ignore the model's own sampling
config), --seed 20261031, and run_phase7.py also sends every sampling param explicitly.
"""
import argparse
import json
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request

FN = pathlib.Path(__file__).resolve().parents[2]
MODELS = json.loads((FN / "collab/experiments/models-phase7.json").read_text())["models"]


def wait_ready(port, name, timeout=1800):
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
        time.sleep(4)
    return False


def run_model(m, run_id, port, logdir, gpu_util, max_model_len):
    name, mid, rev = m["key"], m["id"], m["revision"]
    log = open(logdir / f"vllm-{name}.log", "w")  # noqa: SIM115 - must outlive the Popen
    srv = subprocess.Popen(
        [sys.executable, "-m", "vllm.entrypoints.openai.api_server",
         "--model", mid, "--revision", rev, "--tokenizer-revision", rev,
         "--served-model-name", name, "--dtype", "auto", "--seed", "20261031",
         "--generation-config", "vllm", "--max-model-len", str(max_model_len),
         "--gpu-memory-utilization", str(gpu_util), "--port", str(port)],
        stdout=log, stderr=subprocess.STDOUT,
    )
    try:
        if not wait_ready(port, name):
            print(f"[{name}] vLLM never became ready (see {logdir}/vllm-{name}.log)", flush=True)
            return False
        print(f"[{name}] vLLM serving; starting sweep", flush=True)
        cmd = [sys.executable, str(FN / "collab/experiments/run_phase7.py"),
               "--vllm-url", f"http://127.0.0.1:{port}/v1", "--model", name,
               "--model-key", name, "--run-id", run_id, "--concurrency", "48",
               "--paraphrases", "1", "--max-tokens", "96"]
        t0 = time.time()
        rc = subprocess.run(cmd, cwd=str(FN), check=False).returncode
        print(f"[{name}] sweep exit {rc} in {time.time() - t0:.0f}s", flush=True)
        return rc == 0
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=30)
        except subprocess.TimeoutExpired:
            srv.kill()
        log.close()
        time.sleep(6)  # let the GPU free before the next launch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--models", nargs="*", default=None, help="model keys; default = all 7")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--gpu-util", type=float, default=0.90)
    ap.add_argument("--max-model-len", type=int, default=2048)
    a = ap.parse_args()
    keys = a.models or [m["key"] for m in MODELS]
    chosen = [m for m in MODELS if m["key"] in keys]
    if not chosen:
        print(f"[driver] no matching models for {keys}", flush=True)
        sys.exit(2)
    logdir = FN / "phase7-logs"
    logdir.mkdir(exist_ok=True)
    print(f"[driver] run={a.run_id} models={[m['key'] for m in chosen]}", flush=True)
    results = {}
    for m in chosen:
        results[m["key"]] = run_model(m, a.run_id, a.port, logdir, a.gpu_util, a.max_model_len)
        n_ok = sum(1 for v in results.values() if v)
        print(f"[driver] progress {n_ok}/{len(chosen)} ok  {results}", flush=True)
    print(f"[driver] ALL DONE results={results}", flush=True)
    sys.exit(0 if all(results.values()) else 1)


if __name__ == "__main__":
    main()
