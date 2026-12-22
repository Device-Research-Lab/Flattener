"""Maintain input metadata separately from the original benchmark split."""

import hashlib
import json
import re
import sys
from pathlib import Path

folder = Path("results/holdout")
folder.mkdir(exist_ok=True, parents=True)


def catalog():
    documents = json.loads(Path("manifest.json").read_text())
    for k, m in documents.items():
        m.update(
            collection="OSTI", osti_id=k, url="https://www.osti.gov/servlets/purl/" + k
        )
    for path in [Path("stanford.json"), Path("corpus/local.json")]:
        if path.exists():
            documents.update(json.loads(path.read_text()))
    if not all(re.fullmatch("[A-Za-z0-9_]+", k) for k in documents):
        raise ValueError("Unsafe key")
    return documents


if __name__ == "__main__":
    import pypdfium2 as pdf

    for name in sys.argv[1:]:
        path = Path(name)
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if any(digest == m["sha256"] for m in catalog().values()):
            continue
        doc = pdf.PdfDocument(raw)
        if not len(doc):
            raise ValueError("Empty PDF")
        key = "local_" + digest[:16]
        index = Path("corpus/local.json")
        records = json.loads(index.read_text()) if index.exists() else {}
        records[key] = dict(
            title=doc.get_metadata_dict().get("Title") or path.stem,
            pages=len(doc),
            sha256=digest,
            collection="Local",
        )
        Path("corpus", key + ".pdf").write_bytes(raw)
        index.write_text(json.dumps(records, indent=2))
    for key, m in catalog().items():
        src = Path("corpus", key + ".pdf")
        if not src.exists() and key.startswith("sgw"):
            import subprocess

            subprocess.run(
                ["curl", "--proto", "=https", "-fsSL", m["url"], "-o", str(src)],
                check=True,
            )
        if hashlib.sha256(src.read_bytes()).hexdigest() != m["sha256"]:
            raise ValueError(key)
        doc = pdf.PdfDocument(src)
        if len(doc) != m["pages"]:
            raise ValueError(key)
        for n, page in enumerate(doc, 1):
            dest = folder / f"{key}-{n}.png"
            if not dest.exists():
                page.render(scale=1288 / max(page.get_size())).to_pil().save(dest)
