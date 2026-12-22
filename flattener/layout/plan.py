"""Plan columns, reading order, and region boundaries."""

import re

from flattener.layout.geometry import area, overlap, select


def column_split(rows, w):
    # Search for a gutter supported by overlapping left/right text lines.
    prose = [
        b["rect"]
        for b in rows
        if b["kind"] in ("text", "reference", "list_item")
        and 0.16 * w < b["rect"][2] - b["rect"][0] < 0.54 * w
    ]
    candidates = []
    for pct in range(39, 62):
        x = w * pct / 100
        left = [b for b in prose if b[2] <= x]
        right = [b for b in prose if b[0] >= x]
        support = sum(
            max(0, min(a[3], b[3]) - max(a[1], b[1])) for a in left for b in right
        )
        if support > 18:
            candidates.append((support, -abs(50 - pct), x))
    return max(candidates)[2] if candidates else None


def plan(p, first=False, read=lambda box: ""):
    w, h = p["size"]
    raw = [
        x
        for x in p["raw"]
        if x["label"] not in ("picture", "formula", "page_header", "page_footer")
    ]
    rows = []
    # Prefer an explicit footnote over a duplicate text box.
    for item in sorted(
        raw + select(p["raw"]),
        key=lambda b: (b["label"] != "footnote", -b.get("confidence", 1)),
    ):
        x, y, u, v = box = [
            max(0, min(round(c), [w, h][j % 2])) for j, c in enumerate(item["box"])
        ]
        kind = item["label"]
        if area(box) < 4:
            continue
        if any(
            overlap(box, b["rect"]) > 0.88 * max(area(box), area(b["rect"]))
            for b in rows
        ):
            continue
        if kind == "footnote":
            kind = "note"
        if first and kind == "text" and y > 0.55 * h:
            line = read(box).strip()
            if re.search(
                r"^(?:[∗*]\s*(?:Research|This|Work)|Work at the|[¹²³\d]\s*(?:Department|Center|School|Institute))",
                line,
                re.I,
            ):
                kind = "note"
        if kind == "section_header" and any(
            t["label"] == "text" and overlap(box, t["box"]) > 0.9 * area(box)
            for t in raw
        ):
            kind = "text"
        rows.append(dict(kind=kind, rect=box))
    rows = [
        r
        for r in rows
        if not any(
            t != r
            and t["kind"] in ("picture", "table")
            and area(t["rect"]) > area(r["rect"]) * 1.1
            and overlap(t["rect"], r["rect"]) > 0.94 * area(r["rect"])
            for t in rows
        )
    ]
    if not rows:
        rows = [dict(kind="source", rect=[0, 0, w, h])]
    if first:
        candidates = [
            b
            for b in rows
            if b["kind"] in ("title", "section_header", "text")
            and b["rect"][1] < 0.35 * h
            and b["rect"][2] - b["rect"][0] > 0.46 * w
            and b["rect"][3] - b["rect"][1] < 0.11 * h
        ]
        if candidates:
            pick = max(
                candidates,
                key=lambda b: (
                    b["kind"] == "title",
                    b["kind"] == "section_header",
                    -b["rect"][1],
                ),
            )
            pick["kind"] = "title"
    split = column_split(rows, w)
    for r in rows:
        x, y, u, v = r["rect"]
        r["col"] = (
            "wide" if not split or x < split < u else "left" if u <= split else "right"
        )
    for r in rows:
        if r["kind"] == "caption":
            x, y, u, v = r["rect"]
            near = [
                b
                for b in rows
                if b["kind"] in ("table", "picture")
                and min(u, b["rect"][2]) > max(x, b["rect"][0])
            ]
            if near:
                gap = lambda b: min(abs(y - b["rect"][3]), abs(v - b["rect"][1]))
                t = min(near, key=gap)
                if gap(t) < 0.035 * h:
                    r["col"] = t["col"]
    wide = sorted(
        [r for r in rows if r["col"] == "wide" and r["kind"] != "note"],
        key=lambda r: r["rect"][1],
    )

    def order(r):
        y = r["rect"][1]
        if r["kind"] == "note":
            return (999, 0, y)
        band = sum(t["rect"][1] < y for t in wide)
        return (2 * band + int(r["col"] == "wide"), int(r["col"] == "right"), y)

    groups = []
    for r in sorted(rows, key=order):
        x, y, u, v = r["rect"]
        if groups:
            prev = groups[-1]
            a, b, c, d = prev["rect"]
            if (
                prev["col"] == r["col"]
                and prev["kind"] == r["kind"]
                and r["kind"] in ("text", "note", "list_item")
                and -8 < y - d < 0.028 * h
                and v - b < 0.43 * h
                and min(c, u) > max(a, x)
            ):
                prev["rect"] = [min(x, a), min(y, b), max(u, c), max(v, d)]
                continue
        groups.append(r)
    for r in groups:
        x, y, u, v = r["rect"]
        left, top, right, bottom = x - 6, y - 6, u + 6, v + 6
        for other in groups:
            a, b, c, d = other["rect"]
            if other == r:
                continue
            if c > x and a < u:
                if d <= y:
                    top = max(top, (d + y) // 2)
                if b >= v:
                    bottom = min(bottom, (v + b + 1) // 2)
            if d > y and b < v:
                if c <= x:
                    left = max(left, (c + x) // 2)
                if a >= u:
                    right = min(right, (u + a + 1) // 2)
        r["crop"] = [max(0, left), max(0, top), min(w, right), min(h, bottom)]
    for r in groups:
        r["rect"] = r.pop("crop")
    return groups
