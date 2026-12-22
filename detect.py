"""Run one isolated layout detector. No manual region inputs."""

import hashlib
import json
import sys
import time
from pathlib import Path

engine = sys.argv[1]
library = "--library" in sys.argv
holdout = library or "--holdout" in sys.argv
out = Path("results/layout")
out.mkdir(exist_ok=True)
digest = None
if not library:
    sample = json.loads(Path("dashboard/science.json").read_text())
    sample_id, = {key.split("-")[0] for key in sample}
    pages = sorted(int(key.split("-")[1]) for key in sample)
    source = Path("corpus", sample_id + ".pdf")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    assert digest == json.loads(Path("manifest.json").read_text())[sample_id]["sha256"]
start = time.perf_counter()
if engine == "heron":
    import torch
    from PIL import Image
    from transformers import RTDetrImageProcessor, RTDetrV2ForObjectDetection

    revision = "8f39ad3c0b4c58e9c2d2c84a38465abf757272d8"
    options = dict(revision=revision, local_files_only=True)
    repo = "docling-project/docling-layout-heron"
    proc = RTDetrImageProcessor.from_pretrained(repo, **options)
    model = RTDetrV2ForObjectDetection.from_pretrained(repo, **options).eval()
    torch.set_num_threads(4)

    def detect(n):
        path = Path(
            "results/holdout" if holdout else "results",
            f"{n}.png" if holdout else f"{sample_id}-{n}.png",
        )
        im = Image.open(path).convert("RGB")
        with torch.inference_mode():
            y = model(**proc(images=[im], return_tensors="pt"))
        r = proc.post_process_object_detection(
            y, target_sizes=torch.tensor([im.size[::-1]]), threshold=0.6
        )[0]
        return [
            dict(
                label=model.config.id2label[int(l)], box=b.tolist(), confidence=float(s)
            )
            for b, l, s in zip(r["boxes"], r["labels"], r["scores"])
        ]
elif engine == "mu":
    import pymupdf
    import pymupdf.layout

    revision = pymupdf.layout.git_sha
    doc = pymupdf.open(source)

    def detect(n):
        page = doc[n - 1]
        page.get_layout()
        return [
            dict(label=r[4], box=[x * 1288 / page.rect.height for x in r[:4]])
            for r in page.layout_information
        ]
else:
    raise ValueError(engine)
run = dict(
    source=digest, revision=str(revision), startup=time.perf_counter() - start, pages={}
)
if holdout:
    assert engine == "heron"
    from library import catalog
    from routing import select

    manifest = catalog() if library else json.loads(Path("manifest.json").read_text())
    folder = Path("results/holdout")
    for paper, r in manifest.items():
        if not library and paper == sample_id:
            continue
        dest = folder / (paper + ".json")
        if dest.exists() and "--force" not in sys.argv:
            previous = json.loads(dest.read_text())
            if previous["source"] == r["sha256"] and previous["revision"] == revision:
                continue
        data = dict(run, source=r["sha256"], pages={}, threshold=0.6)
        for n in range(1, r["pages"] + 1):
            key = f"{paper}-{n}"
            t = time.perf_counter()
            raw = detect(key)
            data["pages"][n] = dict(
                seconds=time.perf_counter() - t,
                raw=raw,
                filtered=select(raw),
                size=Image.open(folder / (key + ".png")).size,
            )
        dest.write_text(json.dumps(data))
        print(paper, len(data["pages"]), flush=True)
    sys.exit()
for n in pages:
    t = time.perf_counter()
    raw = detect(n)
    run["pages"][n] = dict(seconds=time.perf_counter() - t, raw=raw)
    print(
        n,
        [
            (x["label"], list(map(round, x["box"])))
            for x in raw
            if x["label"] in ("picture", "formula", "figure", "image")
        ],
    )
(out / (engine + ".json")).write_text(json.dumps(run, indent=2))
