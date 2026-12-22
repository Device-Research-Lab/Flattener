"""Identify text left between detected regions. Never infer absent wording."""

import json

from papers import folder, ids, manifest, root


def recover(page, p, layout):
    import pymupdf as pdf

    w, h = p["size"]
    scale = h / page.rect.height
    boxes = [b["rect"] for b in p["blocks"]]
    boxes.extend(
        r["box"] for r in layout["raw"] if r["label"] in ("page_header", "page_footer")
    )
    missing = []
    for x, y, u, v, text, *_ in page.get_text("words", sort=True):
        if not text.strip():
            continue
        cx, cy = (x + u) / 2 * scale, (y + v) / 2 * scale
        if any(a <= cx <= c and b <= cy <= d for a, b, c, d in boxes):
            continue
        missing.append((pdf.Rect(x, y, u, v) * scale, text))
    groups = []
    for box, s in missing:
        if (
            groups
            and box.y0 - groups[-1][0].y1 < 13
            and box.x0 <= groups[-1][0].x1 + 32
            and box.x1 >= groups[-1][0].x0 - 32
        ):
            groups[-1][0].include_rect(box)
            groups[-1][1].append(s)
        else:
            groups.append([box, [s]])
    return [
        dict(
            rect=[
                max(0, int(a.x0) - 2),
                max(0, int(a.y0) - 2),
                min(w, int(a.x1) + 3),
                min(h, int(a.y1) + 3),
            ],
            native=" ".join(words),
        )
        for a, words in groups
    ]


if __name__ == "__main__":
    import pymupdf as pdf

    for i in ids:
        doc = pdf.open(root / i / "original.pdf")
        layout = json.loads((folder / (i + ".json")).read_text())
        for n in range(1, manifest[i]["pages"] + 1):
            path = root / i / "pages" / f"{n}.json"
            p = json.loads(path.read_text())
            if not p.get("unassigned"):
                continue
            p["extra"] = recover(doc[n - 1], p, layout["pages"][str(n)])
            if not p["extra"]:
                p["warnings"] = []
            else:
                print(i, n, len(p["extra"]))
            path.write_text(json.dumps(p, indent=2))
