import hashlib
import html
import json
import re
import subprocess
import unicodedata
from pathlib import Path

import pypdfium2 as pdf


def fetch(i):
    base = Path("corpus") / i
    for ext, url in [("pdf", "servlets/purl/"), ("json", "api/v1/records/")]:
        p = base.with_suffix("." + ext)
        if not p.exists():
            subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--retry",
                    "3",
                    "https://www.osti.gov/" + url + i,
                    "-o",
                    str(p) + ".part",
                ],
                check=True,
            )
            Path(str(p) + ".part").rename(p)
    m = json.loads(base.with_suffix(".json").read_text())[0]
    assert str(m["osti_id"]) == i
    p = base.with_suffix(".pdf")
    raw = p.read_bytes()
    assert raw.startswith(b"%PDF")
    doc = pdf.PdfDocument(raw)
    for page in doc:
        page.get_size()

    def norm(text):
        return "".join(
            c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum()
        )

    title = html.unescape(re.sub("<[^>]+>", "", m["title"]))
    matched = any(
        norm(title) in norm(doc[n].get_textpage().get_text_bounded())
        for n in range(min(len(doc), 3))
    )
    return dict(
        title=title,
        title_match=matched,
        authors=m.get("authors"),
        published=m.get("publication_date"),
        doi=m.get("doi"),
        pages=len(doc),
        sha256=hashlib.sha256(raw).hexdigest(),
        pdf_title=doc.get_metadata_dict()["Title"],
    )


if __name__ == "__main__":
    out = {}
    for i in Path("ids.txt").read_text().split():
        try:
            out[i] = fetch(i)
            print(i, out[i]["pages"], out[i]["title"])
        except Exception as e:
            print(i, e)
    dest = Path("manifest.json")
    if len(out) != len(Path("ids.txt").read_text().split()):
        raise SystemExit("incomplete corpus")
    if dest.exists():
        old = json.loads(dest.read_text())
        for i, m in old.items():
            if m["sha256"] != out[i]["sha256"]:
                raise SystemExit("source changed: " + i)
    dest.write_text(json.dumps(out, indent=2))
    print(sum(r["pages"] for r in out.values()))
