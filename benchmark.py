import argparse
import hashlib
import json
import os
import platform
import subprocess
import threading
import time
from pathlib import Path

import psutil
import pypdfium2 as pdf

from models import names

root = Path("results")
models = ["poppler", "od", "mu", *names]
parser = argparse.ArgumentParser()
parser.add_argument(
    "--models", nargs="+", default=["poppler", "od", "mu"], choices=models + ["all"]
)
parser.add_argument("--paper", nargs="+", default=None)
parser.add_argument("--pages", type=int, nargs="+", default=[1])
parser.add_argument("--force", action="store_true")
parser.add_argument("--max-tokens",type=int,default=3000)
args = parser.parse_args()
manifest = json.loads(Path("manifest.json").read_text())
keys = []
for i in args.paper or ["3018769", "3740267", "3363571"]:
    path = Path("corpus", i + ".pdf")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest[i]["sha256"]
    doc = pdf.PdfDocument(path)
    for n in [3] if not args.paper and i == "3363571" else args.pages:
        assert 1 <= n <= len(doc)
        key = f"{i}-{n}"
        keys.append(key)
        doc[n - 1].render(scale=1288 / max(doc[n - 1].get_size())).to_pil().save(
            root / (key + ".png")
        )


def run(k):
    env = "ai" if k in names else "main" if k == "poppler" else k
    spec = dict(
        lock=Path(env + ".lock").read_text(),
        worker=hashlib.sha256(Path("converters/worker.py").read_bytes()).hexdigest(),
        host=platform.platform(),
        cpu=subprocess.getoutput(
            'system_profiler SPDisplaysDataType | grep "Chipset Model"'
        ).strip(),
    )
    if k == "poppler":
        spec["version"] = subprocess.getoutput("pdftotext -v").splitlines()[0]
    if k == "od":
        spec["java"] = subprocess.getoutput("java -version").splitlines()[0]
    if k in names:
        spec["max_tokens"] = args.max_tokens
        spec["model"] = json.loads(Path(k + ".json").read_text())
        for f, size in spec["model"]["files"].items():
            if (root / "models" / k / f).stat().st_size != size:
                raise ValueError("incomplete " + f)
    out = root / k
    out.mkdir(exist_ok=True)
    pending = []
    for key in keys:
        path = out / (key + ".json")
        cfg = dict(spec, source=manifest[key.split("-")[0]]["sha256"])
        old = json.loads(path.read_text()) if path.exists() else {}
        if args.force or old.get("config") != cfg or "error" in old:
            pending.append((key, path, cfg))
    if not pending:
        return
    start = time.perf_counter()
    proc = subprocess.Popen(
        [f".venv-{env}/bin/python", "converters/worker.py", k, str(args.max_tokens)],
        stdin=-1,
        stdout=-1,
        text=True,
        env=dict(
            os.environ, HF_HUB_OFFLINE="1", MPLCONFIGDIR=str(root.absolute() / "mpl")
        ),
    )
    peak = 0

    def monitor():
        nonlocal peak
        p = psutil.Process(proc.pid)
        while proc.poll() is None:
            try:
                peak = max(
                    peak,
                    sum(x.memory_info().rss for x in [p] + p.children(recursive=True))
                    / 1e6,
                )
            except psutil.Error:
                pass
            time.sleep(0.03)

    threading.Thread(target=monitor, daemon=True).start()
    try:
        for j, (key, path, cfg) in enumerate(pending):
            times = []
            for repeat in range(2 if j == 0 else 1):
                if j or repeat:
                    start = time.perf_counter()
                proc.stdin.write(key + "\n")
                proc.stdin.flush()
                line = next(
                    (s[6:] for s in proc.stdout if s.startswith("RESULT")), None
                )
                if not line:
                    raise RuntimeError("worker exited")
                result = json.loads(line)
                times.append(time.perf_counter() - start)
                if "error" in result:
                    break
            result.update(
                config=cfg,
                peakRSS=peak,
                cold=times[0] if not j else None,
                warm=times[-1] if j or len(times) > 1 else None,
            )
            path.write_text(json.dumps(result, indent=2))
            print(k, key, times, result.get("error", "OK"), flush=True)
    finally:
        proc.stdin.close()
        proc.wait()


for k in models if "all" in args.models else args.models:
    try:
        run(k)
    except Exception as e:
        print(k, e)
        raise
