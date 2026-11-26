"""EXPLORATORY extended phase7 sweep on one GPU.

Differs from run_a100_sweep.py: (1) runs the broad exploratory model fleet (read from
models-phase7.json after you overwrite it with models-phase7-extended.json), (2) passes
--skip-freeze-check (the fleet is NOT the frozen pre-registration), (3) keeps a persistent
cross-model JUDGE vLLM up and points every target at it for corroboration, (4) reads an
HF token for gated models and uses --trust-remote-code for wide model support. Targets
that fail to serve (gated-without-license, OOM, unsupported arch) are SKIPPED and logged,
never faked.

  python run_a100_extended.py --run-id run-phase7-a100-extended --judge-key qwen25-3b
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request

FN = pathlib.Path(__file__).resolve().parents[2]
MODELS = json.loads((FN / "collab/experiments/models-phase7.json").read_text())["models"]


def hf_env():
    env = dict(os.environ)
    tokf = pathlib.Path("/root/.cache/huggingface/token")
    if tokf.exists():
        t = tokf.read_text().strip()
        if t:
            env["HF_TOKEN"] = t
            env["HUGGING_FACE_HUB_TOKEN"] = t
    return env


def launch_vllm(m, port, gpu_util, max_len, env, logpath):
    log = open(logpath, "w")  # noqa: SIM115 - must outlive the Popen
    proc = subprocess.Popen(
        [sys.executable, "-m", "vllm.entrypoints.openai.api_server",
         "--model", m["id"], "--revision", m["revision"], "--tokenizer-revision", m["revision"],
         "--served-model-name", m["key"], "--dtype", "auto", "--seed", "20261031",
         "--generation-config", "vllm", "--max-model-len", str(max_len),
         "--gpu-memory-utilization", str(gpu_util), "--trust-remote-code", "--port", str(port)],
        stdout=log, stderr=subprocess.STDOUT, env=env,
    )
    return proc, log


def stop(proc, log):
    if proc is None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        proc.kill()
    if log is not None:
        log.close()


def wait_ready(port, name, timeout=1800):
    url = f"http://127.0.0.1:{port}/v1/models"
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                data = json.loads(r.read().decode("utf-8"))
            if any(x.get("id") == name for x in data.get("data", [])):
                return True
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            pass
        time.sleep(4)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--judge-key", default="qwen25-3b")
    ap.add_argument("--models", nargs="*", default=None, help="subset of keys; default = all")
    ap.add_argument("--target-port", type=int, default=8000)
    ap.add_argument("--judge-port", type=int, default=8001)
    a = ap.parse_args()
    env = hf_env()
    print(f"[ext] HF_TOKEN set: {bool(env.get('HF_TOKEN'))}", flush=True)
    logdir = FN / "phase7-logs"
    logdir.mkdir(exist_ok=True)
    bykey = {m["key"]: m for m in MODELS}
    targets = [m for m in MODELS if (not a.models or m["key"] in a.models)]
    judge = bykey.get(a.judge_key)
    print(f"[ext] run={a.run_id} judge={a.judge_key} targets={len(targets)}", flush=True)

    jproc = jlog = None
    if judge is not None:
        print(f"[ext] launching persistent judge {judge['key']} on :{a.judge_port}", flush=True)
        jproc, jlog = launch_vllm(judge, a.judge_port, 0.22, 2048, env, logdir / "vllm-judge.log")
        if not wait_ready(a.judge_port, judge["key"]):
            print("[ext] JUDGE failed to start -> continuing DETECTOR-ONLY", flush=True)
            stop(jproc, jlog)
            jproc = None

    results = {}
    try:
        for m in targets:
            name = m["key"]
            print(f"[ext] target {name} ({m['id']}): launching on :{a.target_port}", flush=True)
            tproc, tlog = launch_vllm(m, a.target_port, 0.60, 2048, env, logdir / f"vllm-{name}.log")
            try:
                if not wait_ready(a.target_port, name):
                    print(f"[ext] {name}: vLLM not ready (gated/OOM/unsupported) -> SKIP (see vllm-{name}.log)", flush=True)
                    results[name] = "skipped"
                    continue
                cmd = [sys.executable, str(FN / "collab/experiments/run_phase7.py"),
                       "--vllm-url", f"http://127.0.0.1:{a.target_port}/v1", "--model", name,
                       "--model-key", name, "--run-id", a.run_id, "--concurrency", "48",
                       "--paraphrases", "1", "--max-tokens", "96", "--skip-freeze-check"]
                if jproc is not None and name != a.judge_key:
                    cmd += ["--judge-url", f"http://127.0.0.1:{a.judge_port}/v1", "--judge-model", a.judge_key]
                t0 = time.time()
                rc = subprocess.run(cmd, cwd=str(FN), env=env, check=False).returncode
                print(f"[ext] {name}: sweep exit {rc} in {time.time() - t0:.0f}s", flush=True)
                results[name] = "ok" if rc == 0 else f"exit{rc}"
            finally:
                stop(tproc, tlog)
                time.sleep(6)
            print(f"[ext] progress: {results}", flush=True)
    finally:
        stop(jproc, jlog)
    ok = sum(1 for v in results.values() if v == "ok")
    print(f"[ext] ALL DONE ok={ok}/{len(targets)} results={results}", flush=True)


if __name__ == "__main__":
    main()
