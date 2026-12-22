"""Index new local PDFs, run the hybrid library pipeline and refresh offline review."""

import argparse
import os
import subprocess
from pathlib import Path


def run(env, *args):
    python = Path(".venv-" + env) / "bin/python"
    if not python.exists():
        raise SystemExit(f"Missing {python}. See README.md for setup.")
    subprocess.run(
        [str(python), *args],
        check=True,
        env=dict(os.environ, HF_HUB_OFFLINE="1", HF_HUB_DISABLE_IMPLICIT_TOKEN="1"),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "pdf", nargs="*", type=Path, help="Local PDFs to add to the library"
    )
    parser.add_argument(
        "--publish-only",
        action="store_true",
        help="Assemble saved results without loading models",
    )
    opt = parser.parse_args()
    paths = [p.resolve(strict=True) for p in opt.pdf]
    if paths and opt.publish_only:
        parser.error("Run inference before publishing new PDFs")
    os.chdir(Path(__file__).resolve().parent)
    if not opt.publish_only:
        run("main", "library.py", *paths)
        run("layout", "detect.py", "heron", "--library")
        run("main", "papers.py")
    run("mu", "recover.py")
    run("main", "publish_papers.py")
    print(Path("results/papers/index.html").resolve())
