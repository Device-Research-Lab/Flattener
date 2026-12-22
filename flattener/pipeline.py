"""Convert a local scientific PDF into Markdown and linked assets."""

import json
import os
import shutil
import subprocess
import sys

import pymupdf

from flattener.markdown import build
from flattener.models.cache import cache_root, ensure_model
from flattener.ocr.backends import model_key, select_backend
from flattener.ocr.regions import ocr_jobs
from flattener.paths import ROOT
from flattener.pdf.extract import prepare
from flattener.tables.extract import prepare_tables


def worker(module, *args):
    subprocess.run(
        [sys.executable, "-m", module, *args],
        cwd=ROOT,
        check=True,
        env=dict(os.environ, HF_HUB_OFFLINE="1", FLATTENER_MODELS=str(cache_root())),
    )


def flatten(source, out, backend="auto"):
    out = out.resolve()
    if out.exists():
        raise FileExistsError(f"Choose a new output directory: {out}")
    with pymupdf.open(source) as doc:
        if not doc.is_pdf or doc.needs_pass or not len(doc):
            raise ValueError("Expected a nonempty, unlocked PDF")
        backend = select_backend(backend)
        print(f"OCR backend: {backend}", flush=True)
        ensure_model("heron")
        raw = out / "raw"
        raw.mkdir(parents=True)
        shutil.copyfile(source, out / "original.pdf")
        count = len(doc)
        for n, page in enumerate(doc, 1):
            scale = 1288 / max(page.rect.width, page.rect.height)
            page.get_pixmap(matrix=pymupdf.Matrix(scale, scale)).save(raw / f"page-{n}.png")
    worker("flattener.layout.detect", raw, str(count))
    layout = json.loads((raw / "layout.json").read_text())
    prepare(out, layout)
    prepare_tables(out)
    jobs = ocr_jobs(out)
    for name in dict.fromkeys("paddle" if k == "tables" else k for k in jobs):
        ensure_model(model_key(name, backend))
    if jobs:
        worker("flattener.ocr.regions", out, backend)
    build(out, count)
    return out / "paper.md"
