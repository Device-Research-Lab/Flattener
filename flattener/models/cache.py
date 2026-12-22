"""Fetch pinned model files before running offline inference workers."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

from flattener.paths import ROOT

MANIFESTS = Path(__file__).resolve().parent / "manifests"


def manifest(name):
    return json.loads((MANIFESTS / f"{name}.json").read_text())


def cache_root():
    return Path(os.environ.get("FLATTENER_MODELS", ROOT / "results/models")).resolve()


def model_dir(name):
    return cache_root() / name


def ensure_model(name):
    spec = manifest(name)
    folder = model_dir(name)
    folder.mkdir(parents=True, exist_ok=True)
    for filename, size in spec["files"].items():
        dest = folder / filename
        if dest.is_file() and dest.stat().st_size == size:
            continue
        if os.environ.get("HF_HUB_OFFLINE", "").lower() in {"1", "true", "yes", "on"}:
            raise FileNotFoundError(f"Offline and missing or incomplete: {dest}")
        url = f"https://huggingface.co/{spec['repo']}/resolve/{spec['revision']}/{filename}"
        print(f"Downloading {name}/{filename}", flush=True)
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
            path = Path(tmp.name)
        try:
            subprocess.run(
                ["curl", "-fsSL", "--retry", "3", "--proto", "=https", "-o", path, url],
                check=True,
            )
            if path.stat().st_size != size:
                raise ValueError(f"Unexpected download size for {filename}")
            path.replace(dest)
        finally:
            path.unlink(missing_ok=True)
