"""Export untrusted cell text without treating it as HTML or spreadsheet formulas."""

import csv
import html
import json
import re

import pymupdf

from .extract import choose
from .verify import verify


def spreadsheet(value):
    if value.lstrip().startswith(("=", "+", "-", "@")) and not re.fullmatch(
        r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", value
    ):
        return "'" + value
    return value


def markdown(grid):
    def line(row):
        cells = []
        for text in row:
            value = html.escape(" ".join(text.split()), quote=False)
            cells.append(re.sub(r"([\\|\[\]*_\x60])", r"\\\1", value))
        return "| " + " | ".join(cells) + " |"

    # An empty heading keeps the first data row intact for continuation crops.
    header = [""] * len(grid[0])
    return "\n".join([line(header), line(["---"] * len(header)), *map(line, grid)])


def export_table(out, block, report):
    name = block["name"]
    method, grid, reason = choose(out, name)
    record = dict(region=name, method=method, reason=reason, rows=len(grid),
                  columns=len(grid[0]) if grid else 0)
    base = out / "tables" / name
    if method == "PaddleOCR":
        native = json.loads((out / "raw" / (name + ".camelot.json")).read_text())
        with pymupdf.open(base.with_suffix(".pdf")) as doc:
            page = doc[0]
            text = page.get_text(clip=page.rect)
        verification = verify(grid, native["grid"], text, uneven=bool(reason))
    else:
        verification = dict(status="unavailable", notes=[reason], findings=[])
    record["verification"] = verification
    report["tables"].append(record)
    block["method"] = method
    if reason:
        block["flag"] = f"{method} · {reason}"
    if verification["status"] == "review":
        block["flag"] = f"{method} · Table needs review"
    base.with_suffix(".json").write_text(json.dumps(dict(record, grid=grid), indent=2))
    if not grid:
        block["md"] += "\n\n> Table extraction needs review. See the original crop."
        return
    with base.with_suffix(".csv").open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([spreadsheet(c) for c in row] for row in grid)
    status = {"review": "review table warnings in JSON", "unavailable": "cross-check unavailable",
              "no flags": "no issues flagged, unverified"}[verification["status"]]
    block["md"] += (
        f"\n\n[CSV](tables/{name}.csv) · [JSON](tables/{name}.json)"
        f" · {method} ({status})\n\n" + markdown(grid)
    )
