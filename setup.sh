#!/bin/sh
set -eu
for env in mu ai layout; do
    test -x ".venv-$env/bin/python" || uv venv --python 3.12 ".venv-$env"
    uv pip sync --python ".venv-$env/bin/python" "$env.lock"
done
.venv-layout/bin/python detect.py --download
.venv-ai/bin/python models.py
