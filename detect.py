"""Detect page regions with Docling Heron."""

import json
import sys
from pathlib import Path

import torch
from PIL import Image
from transformers import RTDetrImageProcessor, RTDetrV2ForObjectDetection

REPO = "docling-project/docling-layout-heron"
REVISION = "8f39ad3c0b4c58e9c2d2c84a38465abf757272d8"


def main():
    download = sys.argv[1] == "--download"
    options = dict(revision=REVISION, local_files_only=not download)
    proc = RTDetrImageProcessor.from_pretrained(REPO, **options)
    model = RTDetrV2ForObjectDetection.from_pretrained(REPO, **options).eval()
    if download:
        return
    torch.set_num_threads(4)
    folder = Path(sys.argv[1])
    pages = {}
    for n in range(1, int(sys.argv[2]) + 1):
        with Image.open(folder / f"page-{n}.png") as im, torch.inference_mode():
            y = model(**proc(images=[im.convert("RGB")], return_tensors="pt"))
            r = proc.post_process_object_detection(
                y, target_sizes=torch.tensor([im.size[::-1]]), threshold=0.6
            )[0]
            raw = [
                dict(label=model.config.id2label[int(label)], box=box.tolist(), confidence=float(score))
                for box, label, score in zip(r["boxes"], r["labels"], r["scores"])
            ]
            pages[n] = dict(size=im.size, raw=raw)
    (folder / "layout.json").write_text(json.dumps(dict(revision=REVISION, pages=pages)))


if __name__ == "__main__":
    main()
