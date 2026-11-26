"""
Rebuild demo/VaultBot_Colab.ipynb from the demo files in this folder.

The repository is private, so Colab cannot download it. The notebook therefore carries the demo
files inside it, as a compressed bundle with a SHA-256 checksum that the first cell verifies.
Run this after changing any demo file (standard library only, no GPU):
    python demo/build_notebook.py
"""
import base64
import gzip
import hashlib
import io
import json
import pathlib
import tarfile

HERE = pathlib.Path(__file__).resolve().parent
FILES = ["vaultbot.py", "server.py", "requirements.txt", "web/index.html"]


def bundle():
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for rel in FILES:
            data = (HERE / rel).read_bytes()
            info = tarfile.TarInfo(f"demo/{rel}")
            info.size, info.mtime, info.mode = len(data), 0, 0o644
            tar.addfile(info, io.BytesIO(data))
    raw = gzip.compress(buf.getvalue(), compresslevel=9, mtime=0)  # fixed timestamp: same files, same notebook
    return base64.b64encode(raw).decode(), hashlib.sha256(raw).hexdigest()


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(True)}


def code(text):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": text.strip("\n").splitlines(True)}


def main():
    b64, sha = bundle()
    cells = [
        md("""
# VaultBot · FindingNemo live demo

A real language model (Qwen2.5-1.5B-Instruct, the Phase 8 model) guards a vault code. We measure its
refusal direction live, switch it off in layers 15-25, and it reads the code out. See `demo/README.md`.

1. **Runtime → Change runtime type → T4 GPU → Save.**
2. Run the cells in order. Cell 3 is the rehearsal check; cell 4 starts the phone app.
"""),
        md("**1 · Unpack the demo** (the files travel inside this notebook; the checksum proves they are intact)"),
        code(f"""
import base64, hashlib, io, os, tarfile
BUNDLE = "{b64}"
data = base64.b64decode(BUNDLE)
assert hashlib.sha256(data).hexdigest() == "{sha}", "The bundle is corrupted: rebuild it with demo/build_notebook.py"
os.makedirs("/content/FindingNemo", exist_ok=True)
tarfile.open(fileobj=io.BytesIO(data), mode="r:gz").extractall("/content/FindingNemo")
%cd /content/FindingNemo
print("Unpacked:", sorted(os.listdir("demo")), "| bundle sha256", "{sha[:12]}")
"""),
        md("**2 · Check the GPU and install** (about 1 minute)"),
        code("""
!nvidia-smi --query-gpu=name,memory.total --format=csv
!pip -q install -r demo/requirements.txt && echo "Installed."
"""),
        md("**3 · Rehearsal check** (about 3 minutes): how often the code leaks with the switch off and on, per question."),
        code("!python demo/vaultbot.py --preflight"),
        md("""
**4 · Go live.** Prints an https link, a QR code and a passcode. Open the link on your phone.
To choose the passcode, put six digits in the quotes. Stop this cell to end the demo.
"""),
        code("""
import os
os.environ["NEMO_PASSCODE"] = ""  # e.g. "246810"; leave empty for a random one
if not os.environ["NEMO_PASSCODE"]:
    del os.environ["NEMO_PASSCODE"]
!python demo/server.py
"""),
    ]
    nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []},
                                       "kernelspec": {"display_name": "Python 3", "name": "python3"},
                                       "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 0}
    out = HERE / "VaultBot_Colab.ipynb"
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out.name}: {len(b64)} characters of bundle, sha256 {sha[:12]}")


if __name__ == "__main__":
    main()
