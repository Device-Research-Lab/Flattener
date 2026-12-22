from science import notes, preview, hybrid_preview
import html
import json
import re
from pathlib import Path

from markdown_it import MarkdownIt

from evaluate import score
from models import names

root = Path("results")
truth = Path("ground_truth")
manifest = json.loads(Path("manifest.json").read_text())
order = (
    json.loads((truth / "order.json").read_text())
    if (truth / "order.json").exists()
    else {}
)
renderer = MarkdownIt("commonmark", {"html": False}).disable(
    ["link", "image", "autolink"]
)
data = {}
for k in ["poppler", "mu", "od", *names, "hybrid", "automatic"]:
    for path in sorted((root / k).glob("*.json")):
        key = path.stem
        i, n = key.split("-")
        r = json.loads(path.read_text())
        if r["config"]["source"] != manifest[i]["sha256"]:
            continue
        page = data.setdefault(
            key,
            dict(
                title=html.unescape(re.sub("<[^>]+>", "", manifest[i]["title"])),
                runs={},
            ),
        )
        md = r.get("md", "")
        if key in notes: page["review"] = notes[key]
        rendered = (
            preview(md, renderer) if key in notes else renderer.render(md)
            if k != "poppler"
            else "<pre>" + html.escape(md) + "</pre>"
        )
        if k in ("hybrid","automatic"): rendered=hybrid_preview(r["blocks"],renderer,k)
        r["html"] = re.sub(r"&lt;(/?(?:sup|sub|mark))&gt;", r"<\1>", rendered)
        ref = truth / (key + ".txt")
        if ref.exists() and md:
            r["score"] = score(
                ref.read_text(), md, order.get(key, []), full=key == "3363571-3"
            )
            if key == "3740267-1":
                from evaluate import clean

                r["score"]["continuity"] = (
                    "pass" if "sufficiently scalable" in clean(md) else "fail"
                )
            print(
                key,
                k,
                {a: v for a, v in r["score"].items() if a not in ("anchors", "diff")},
            )
        page["runs"][k] = r
assert data
scores=root/'layout/scores.json'
if scores.exists():
    for key,row in json.loads(scores.read_text()).items():
        if key in data:data[key]['layout']=row
(root / "report.json").write_text(json.dumps(data, indent=2))
template = Path("dashboard/index.html").read_text()
(root / "index.html").write_text(
    template.replace("/*DATA*/", json.dumps(data).replace("<", "\\u003c"))
)
