"""Run queued local models as pinned downloads finish."""

import json
import subprocess
import sys
import time
from pathlib import Path

for k in sys.argv[1:]:
    files = json.loads(Path(k + ".json").read_text())["files"]
    for _ in range(1080):
        if all(
            f.exists() and f.stat().st_size == n
            for name, n in files.items()
            for f in [Path("results/models", k, name)]
        ):
            break
        time.sleep(5)
    else:
        raise TimeoutError(k)
    subprocess.run([sys.executable, "benchmark.py", "--models", k], check=True)
    subprocess.run([sys.executable, "dashboard.py"], check=True)
