"""PaddleOCR table recognition with a Camelot Stream cross-check and fallback."""

import hashlib
import json
import re
import time
from collections import Counter


def grid_issue(grid):
    if len(grid) < 2 or min(map(len, grid)) < 2:
        return "Missing rows or columns"
    if len(set(map(len, grid))) != 1:
        return "Inconsistent column counts"
    if sum(sum(bool(c.strip()) for c in row) >= 2 for row in grid) < 2:
        return "Too few populated rows"
    if any(re.search(r"\ufffd|[\ue000-\uf8ff]|\(cid:\d+\)", c) for row in grid for c in row):
        return "Unreadable characters"
    return ""


def fallback_reason(grid, text):
    if not text.strip():
        return "No embedded PDF text"
    issue = grid_issue(grid)
    if issue:
        return issue
    # Wrapped cells can be mistaken for separate, almost empty rows.
    if sum(bool(c.strip()) for c in grid[-1]) == 1:
        return "Isolated trailing line or footnote"
    if len(grid) >= 4:
        # Spanning headers can cause Camelot to invent columns throughout the body.
        if any(not any(c.strip() for c in col) for col in zip(*grid[len(grid) // 2:])):
            return "Empty column in table body"
    # A single label followed by a populated row often introduces a group.
    rows = [
        row for i, row in enumerate(grid)
        if not (
            len(row) >= 3 and row[0].strip() and not any(row[1:])
            and i + 1 < len(grid) and sum(map(bool, grid[i + 1])) >= len(row) * 0.75
        )
    ]
    sparse = sum(sum(bool(c.strip()) for c in row) <= 1 for row in rows)
    if sparse >= 2 and sparse >= len(rows) * 0.2:
        return "Possible split or wrapped rows"
    if sum(not c.strip() for row in rows for c in row) > 0.35 * len(rows) * len(grid[0]):
        return "Sparse grid"
    digits = Counter(re.findall(r"\d", text))
    found = Counter(re.findall(r"\d", "".join(c for row in grid for c in row)))
    if sum((digits - found).values()) > 0.1 * sum(digits.values()):
        return "Missing PDF digits"
    return ""


def format_span(match):
    # Camelot flags smaller fonts, including small caps and subscripts.
    # Only interpret numeric powers of ten as exponents.
    value = match[1]
    if match.string[:match.start()].rstrip().endswith("10") and re.fullmatch(
        r"[+−-]?\d+", value
    ):
        return "^{" + value + "}"
    return value


def camelot_crop(base):
    import pymupdf

    start = time.perf_counter()
    grids, text, error = [], "", ""
    try:
        import camelot

        with pymupdf.open(base.with_suffix(".pdf")) as doc:
            page = doc[0]
            text = page.get_text(clip=page.rect)
            area = f"0,{page.rect.height},{page.rect.width},0"
        if text.strip():
            # A clipped PDF can contain invisible content from the rest of the page.
            tables = camelot.read_pdf(
                str(base.with_suffix(".pdf")), flavor="stream", pages="1",
                table_areas=[area], flag_size=True, suppress_stdout=True,
            )
            grids = [t.data for t in tables]
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    best = max(grids, key=lambda g: sum(bool(c) for row in g for c in row), default=[])
    grid = [
        [re.sub(r"<s>([^<>]+)</s>", format_span, c) for c in row]
        for row in best if any(row)
    ]
    reason = "Camelot failed" if error else fallback_reason(grid, text)
    return dict(grid=grid, reason=reason, raw=grids, error=error,
                seconds=time.perf_counter() - start)


def paddle_grid(text):
    """Decode OTSL cells, keeping empty slots for merged-cell continuations."""
    rows = []
    for line in text.split("<nl>"):
        if not line.strip():
            continue
        cells = re.split(r"<(?:fcel|ecel|lcel|ucel|xcel)>", line)
        if len(cells) < 2 or cells[0].strip():
            return []
        rows.append([c.strip() for c in cells[1:]])
    return rows


def prepare_tables(out):
    for image in sorted((out / "tables").glob("*.png")):
        result = camelot_crop(image)
        (out / "raw" / (image.stem + ".camelot.json")).write_text(json.dumps(result))


def choose(out, name):
    raw = out / "raw"
    paddle = raw / (name + ".json")
    reason = "Missing PaddleOCR output"
    if paddle.exists():
        result = json.loads(paddle.read_text())
        digest = hashlib.sha256((out / "tables" / (name + ".png")).read_bytes()).hexdigest()
        reason = "Incomplete or stale PaddleOCR result"
        if result["config"]["sha256"] == digest and not result["incomplete"]:
            grid = paddle_grid(result["md"])
            width = max(map(len, grid), default=0)
            uneven = any(len(row) != width for row in grid)
            for row in grid:
                row.extend([""] * (width - len(row)))
            reason = grid_issue(grid)
            if not reason:
                return "PaddleOCR", grid, "Inconsistent row widths" if uneven else ""
    native = json.loads((raw / (name + ".camelot.json")).read_text())
    if not native["reason"] and not grid_issue(native["grid"]):
        return "Camelot Stream", native["grid"], reason
    return "Original only", [], reason + ". No reliable Camelot grid"
