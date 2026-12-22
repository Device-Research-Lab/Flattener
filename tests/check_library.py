"""Validate every exported asset and page against the source manifest."""

import hashlib
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from library import catalog

root = Path("results/papers")
data = json.loads((root / "comparison.json").read_text())
assert data.keys() == catalog().keys()
for key, metadata in catalog().items():
    d = data[key]
    assert len(d["pages"]) == metadata["pages"]
    with ZipFile(root / (key + ".zip")) as z:
        assert z.testzip() is None
        assert (
            hashlib.sha256(z.read(key + "/original.pdf")).hexdigest()
            == metadata["sha256"]
        )
        assert z.read(key + "/paper.md").decode() == d["md"]
        for path in re.findall(
            r"\]\(((?:figures|tables|equations|originals)/[\w.-]+)\)", d["md"]
        ):
            assert key + "/" + path in z.namelist(), path
        for n, page in enumerate(d["pages"], 1):
            assert page["md"].strip() and page["md"] in d["md"]
            assert (root.parent / "holdout" / f"{key}-{n}.png").exists()
            for b in page["blocks"]:
                x, y, u, v = b["rect"]
                w, h = page["size"]
                assert 0 <= x < u <= w and 0 <= y < v <= h, (key, n, b["name"])
                assert b["md"].strip() and b["html"].strip(), (key, n, b["name"])
                if b["kind"] == "formula":
                    assert b["flag"] and "equations/" in b["md"]
    print(key, len(d["pages"]), "OK")
