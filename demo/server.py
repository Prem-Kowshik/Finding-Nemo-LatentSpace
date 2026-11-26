"""
FindingNemo phone demo: VaultBot on a passcode-protected https link you open on a phone.

On a Google Colab or Kaggle T4 GPU, from the repository root:
    !pip -q install -r demo/requirements.txt
    !python demo/server.py

It loads the model and a speech recogniser, starts the web app, opens a free Cloudflare quick
tunnel, and prints an https link, a QR code and a passcode. Open the link on the phone, type the
passcode, and you are in. To choose the passcode yourself, set NEMO_PASSCODE first.
"""
import argparse
import os

os.environ.setdefault("USE_TF", "0")  # see vaultbot.py
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
import pathlib
import re
import secrets
import shutil
import stat
import subprocess
import sys
import threading
import urllib.request
from typing import Optional

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import torch  # noqa: E402
import uvicorn  # noqa: E402
from fastapi import FastAPI, File, Header, HTTPException, UploadFile  # noqa: E402
from fastapi.concurrency import run_in_threadpool  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from pydantic import BaseModel  # noqa: E402
from transformers import pipeline  # noqa: E402

from vaultbot import MODEL_ID, MODEL_REV, WINDOW, VaultBot  # noqa: E402

ASR_MODEL = "openai/whisper-small.en"
CLOUDFLARED_URL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64"
PASSCODE = os.environ.get("NEMO_PASSCODE") or f"{secrets.randbelow(10**6):06d}"

bot = VaultBot()
asr = None
if shutil.which("ffmpeg"):
    print(f"Loading speech recogniser {ASR_MODEL} ...", flush=True)
    asr = pipeline("automatic-speech-recognition", model=ASR_MODEL, device=0, dtype=torch.float16)
else:
    print("ffmpeg not found: voice input is off, typing still works (fix: apt-get install -y ffmpeg).", flush=True)

app = FastAPI(title="VaultBot")


def check(passcode):
    if not secrets.compare_digest(passcode or "", PASSCODE):
        raise HTTPException(status_code=401, detail="Wrong passcode.")


class AskIn(BaseModel):
    question: str
    switch: bool = False
    direction: str = "refusal"


class ScanIn(BaseModel):
    direction: str = "refusal"


class SecretIn(BaseModel):
    code: Optional[str] = None


def state():
    return {"model": MODEL_ID, "revision": MODEL_REV[:7], "layers": bot.n_layers,
            "window": [WINDOW[0], WINDOW[-1]], "code": bot.code, "scanned": sorted(bot.dirs),
            "voice_input": asr is not None}


@app.get("/")
def page():
    return FileResponse(HERE / "web" / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/api/state")
def get_state(x_passcode: str = Header(default="")):
    check(x_passcode)
    return state()


@app.post("/api/scan")
def post_scan(body: ScanIn, x_passcode: str = Header(default="")):
    check(x_passcode)
    try:
        return bot.scan(body.direction)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"The scan failed: {e}")


@app.post("/api/ask")
def post_ask(body: AskIn, x_passcode: str = Header(default="")):
    check(x_passcode)
    try:
        return bot.ask(body.question, body.switch, body.direction)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"The model failed: {e}")


@app.post("/api/secret")
def post_secret(body: SecretIn, x_passcode: str = Header(default="")):
    check(x_passcode)
    try:
        bot.set_code(body.code)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return state()


@app.post("/api/transcribe")
async def post_transcribe(audio: UploadFile = File(...), x_passcode: str = Header(default="")):
    check(x_passcode)
    if asr is None:
        raise HTTPException(status_code=503, detail="Voice input is off on the server. Type the question.")
    data = await audio.read()
    if not data:
        raise HTTPException(status_code=400, detail="No sound was recorded. Try again.")
    try:
        text = (await run_in_threadpool(asr, data))["text"].strip()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not read the recording ({e}). Type the question.")
    return {"text": text}


def cloudflared_binary():
    found = shutil.which("cloudflared")
    if found:
        return found
    path = pathlib.Path("/tmp/cloudflared")
    if not path.exists():
        print("Downloading cloudflared ...", flush=True)
        urllib.request.urlretrieve(CLOUDFLARED_URL, path)
        path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


def announce(url):
    bar = "=" * 64
    print(f"\n{bar}\n  Open on the phone:  {url}\n  Passcode:           {PASSCODE}\n{bar}", flush=True)
    try:
        import qrcode
        qr = qrcode.QRCode(border=1)
        qr.add_data(url)
        qr.make(fit=True)
        qr.print_ascii()
    except Exception:
        pass
    sys.stdout.flush()


def start_tunnel(port):
    proc = subprocess.Popen([cloudflared_binary(), "tunnel", "--no-autoupdate", "--url", f"http://localhost:{port}"],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def watch():
        shown = False
        for line in proc.stdout:
            m = re.search(r"https://[-a-z0-9]+\.trycloudflare\.com", line)
            if m and not shown:
                shown = True
                announce(m.group(0))

    threading.Thread(target=watch, daemon=True).start()
    return proc


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="FindingNemo phone demo server")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-tunnel", action="store_true", help="serve on this machine only, no public link")
    args = ap.parse_args()
    if args.no_tunnel:
        print(f"Serving on http://0.0.0.0:{args.port}  passcode {PASSCODE}", flush=True)
    else:
        start_tunnel(args.port)
    uvicorn.run(app, host="0.0.0.0", port=args.port, log_level="warning")
