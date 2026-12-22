"""Convert a local scientific PDF into Markdown and linked assets."""

import argparse
import subprocess
from pathlib import Path

from flattener.pipeline import flatten


def main():
    parser = argparse.ArgumentParser(prog="flattener", description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("-o", "--output", type=Path, help="New directory for this paper")
    parser.add_argument("--backend", choices=["auto", "mlx", "cuda", "cpu"], default="auto")
    args = parser.parse_args()
    try:
        output = args.output or Path("results/output") / args.pdf.stem
        print(flatten(args.pdf, output, args.backend))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
