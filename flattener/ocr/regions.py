import hashlib
import json
import time
from pathlib import Path

from flattener.ocr.backends import model_key, reader
from flattener.models.cache import manifest


def infer(k, names, assets, backend, *, tables=False):
    from PIL import Image, ImageOps

    prompt = (
        "OCR:"
        if k == "paddle"
        else r"Transcribe this cropped display equation exactly as LaTeX. Return only the equation enclosed in \[ and \]. Preserve all indices, symbols, conditions, and equation numbers. Do not explain."
    )
    if tables:
        prompt = "Table Recognition:"
    read = reader(k, backend, prompt)
    for name in names:
        path = (assets.parent / "tables" if tables else assets) / (name + ".png")
        dest = assets / (name + ".json")
        config = dict(
            backend=backend,
            model=manifest(model_key(k, backend))["revision"],
            prompt=prompt,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            temperature=0,
            max_tokens=3072 if tables else (2000 if k == "paddle" else 512),
            minimum_height=0 if tables else 256,
        )
        if (
            dest.exists()
            and json.loads(dest.read_text())["config"] == config
            and "error" not in json.loads(dest.read_text())
        ):
            continue
        im = Image.open(path).convert("RGB")
        if not tables:
            im = ImageOps.pad(im, (im.width, max(256, im.height)), color="white")
        t = time.perf_counter()
        try:
            text, tokens = read(im, config["max_tokens"])
        except Exception as exc:
            dest.write_text(
                json.dumps(dict(config=config, md="", incomplete=True, error=str(exc)))
            )
            print(name, exc, flush=True)
            continue
        result = dict(
            config=config,
            seconds=time.perf_counter() - t,
            md=text,
            tokens=tokens,
            incomplete=tokens >= config["max_tokens"]
            or not text.strip(),
        )
        dest.write_text(json.dumps(result, indent=2))
        print(name, tokens, result["incomplete"], flush=True)


def ocr_jobs(out):
    jobs = {"paddle": [], "olmocr": []}
    for page in sorted((out / "pages").glob("*.json")):
        for block in json.loads(page.read_text())["blocks"]:
            name = block["name"]
            if name.startswith("eq_"):
                jobs["olmocr"].append(name)
            elif name.startswith("text_") and block["kind"] not in ("reference", "list"):
                jobs["paddle"].append(name)
    for image in sorted((out / "tables").glob("*.png")):
        jobs.setdefault("tables", []).append(image.stem)
    return {model: names for model, names in jobs.items() if names}


if __name__ == "__main__":
    import sys

    out = Path(sys.argv[1])
    for model, names in ocr_jobs(out).items():
        if model == "tables":
            infer("paddle", names, out / "raw", sys.argv[2], tables=True)
        else:
            infer(model, names, out / "raw", sys.argv[2])
