import hashlib
import json
import time
from pathlib import Path


def infer(k, blocks, assets, *, formula=False):
    from mlx_vlm import generate, load
    from mlx_vlm.prompt_utils import apply_chat_template
    from PIL import Image, ImageOps

    model, processor = load("results/models/" + k, trust_remote_code=False)
    prompt = (
        "OCR:"
        if k == "paddle"
        else r"Transcribe this cropped display equation exactly as LaTeX. Return only the equation enclosed in \[ and \]. Preserve all indices, symbols, conditions, and equation numbers. Do not explain."
    )
    if formula:
        assert k == "paddle"
        prompt = "Formula Recognition:"
    query = apply_chat_template(processor, model.config, prompt, num_images=1)
    for _, _, _, name in blocks:
        if not formula and (name.startswith("fig") or name.startswith("text") != (k == "paddle")):
            continue
        path = assets / (name + ".png")
        dest = assets / (name + ".json")
        config = dict(
            model=json.loads(Path(k + ".json").read_text())["revision"],
            prompt=prompt,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            temperature=0,
            max_tokens=2000 if k == "paddle" and not formula else 512,
            minimum_height=256,
        )
        if (
            dest.exists()
            and json.loads(dest.read_text())["config"] == config
            and "error" not in json.loads(dest.read_text())
        ):
            continue
        im = Image.open(path).convert("RGB")
        im = ImageOps.pad(im, (im.width, max(256, im.height)), color="white")
        t = time.perf_counter()
        try:
            r = generate(
                model,
                processor,
                query,
                image=[im],
                max_tokens=config["max_tokens"],
                temperature=0,
                verbose=False,
            )
        except Exception as exc:
            dest.write_text(
                json.dumps(dict(config=config, md="", incomplete=True, error=str(exc)))
            )
            print(name, exc, flush=True)
            continue
        result = dict(
            config=config,
            seconds=time.perf_counter() - t,
            md=r.text,
            tokens=r.generation_tokens,
            incomplete=r.generation_tokens >= config["max_tokens"]
            or not r.text.strip(),
        )
        dest.write_text(json.dumps(result, indent=2))
        print(name, r.generation_tokens, result["incomplete"], flush=True)
