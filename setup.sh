#!/bin/sh
set -eu
mkdir -p corpus ground_truth results
for env in main od mu ai layout; do
    test -x ".venv-$env/bin/python" || uv venv --python 3.12 ".venv-$env"
    uv pip sync --python ".venv-$env/bin/python" "$env.lock"
done
.venv-main/bin/python corpus.py
npm ci --prefix dashboard --ignore-scripts --no-audit --no-fund
