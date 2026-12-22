"""Convert a local scientific PDF into Markdown and linked assets."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pymupdf

from models import cache_root, ensure_model
from region_ocr import ocr_jobs
from papers import prepare
from publish_papers import build

BASE = Path(__file__).resolve().parent


def worker(script, *args):
    subprocess.run(
        [sys.executable, script, *args],
        cwd=BASE,
        check=True,
        env=dict(os.environ, HF_HUB_OFFLINE="1", FLATTENER_MODELS=str(cache_root())),
    )


def flatten(source, out):
    out = out.resolve()
    if out.exists():
        raise FileExistsError(f"Choose a new output directory: {out}")
    with pymupdf.open(source) as doc:
        if not doc.is_pdf or doc.needs_pass or not len(doc):
            raise ValueError("Expected a nonempty, unlocked PDF")
        ensure_model("heron")
        raw = out / "raw"
        raw.mkdir(parents=True)
        shutil.copyfile(source, out / "original.pdf")
        count = len(doc)
        for n, page in enumerate(doc, 1):
            scale = 1288 / max(page.rect.width, page.rect.height)
            page.get_pixmap(matrix=pymupdf.Matrix(scale, scale)).save(raw / f"page-{n}.png")
    worker("detect.py", raw, str(count))
    layout = json.loads((raw / "layout.json").read_text())
    prepare(out, layout)
    jobs = ocr_jobs(out)
    for name in jobs:
        ensure_model(name)
    if jobs:
        worker("region_ocr.py", out)
    build(out, count)
    return out / "paper.md"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("-o", "--output", type=Path, help="New directory for this paper")
    args = parser.parse_args()
    try:
        print(flatten(args.pdf, args.output or Path("results/output") / args.pdf.stem))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
