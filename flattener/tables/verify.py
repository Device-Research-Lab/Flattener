"""Cross-check table transcriptions without rewriting the reader's cells."""

import re
import unicodedata
from collections import Counter
from decimal import Decimal, InvalidOperation


def numeric_tokens(text):
    """Keep signs, percentages and scientific exponents attached to values."""
    text = re.sub(r"[⁺⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+", lambda m: "^" + unicodedata.normalize("NFKC", m[0]), text)
    text = unicodedata.normalize("NFKC", text).replace("−", "-").replace("–", "-")
    text = re.sub(r"(?<=\d)\.[ \t]+(?=\d)", ".", text)
    for src, dst in [(r"\times", "×"), (r"\pm", "±"), (r"\cdot", "×"), (r"\leq", "≤"),
                     (r"\geq", "≥"), (r"\,", " "), (r"\text", ""), (r"\mathrm", "")]:
        text = text.replace(src, dst)
    text = re.sub(r"\\[()[\]]|[{}$\\]", "", text)
    text = re.sub(r"(?<=\d)\s*[×xX·*]\s*10\s*\^?\s*([+-]?)\s*(\d+)", r"e\1\2", text)
    text = re.sub(r"(?<![\w.])10\s*\^\s*([+-]?\d+)", r"1e\1", text)
    text = re.sub(r"(?<=\d)\s*-\s*(?=\d)", " ", text)
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)
    text = re.sub(r"(?<=\d)\s*%", "%", text)
    text = re.sub(r"([±<>≤≥+-])\s+(?=\d)", r"\1", text)
    return re.findall(r"(?:±|<=|>=|≤|≥|<|>)?[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?%?", text)


def number_key(token):
    try:
        return token[:len(token)-len(token.lstrip("±<>≤≥="))], Decimal(token.strip("±<>≤≥=%")), token.endswith("%")
    except InvalidOperation:
        return token


def _signature(cell):
    return re.sub(r"[\s{}$\\]", "", cell.casefold().replace("–", "-").replace("−", "-"))


def _anchor(source, signatures):
    """Require two matching cells and an unambiguous best row."""
    counts = Counter(_signature(v) for v in source if v.strip() not in ("", "-", "–"))
    scores = [sum((counts & row).values()) for row in signatures]
    best = max(scores, default=0)
    if best >= 2 and scores.count(best) == 1:
        return scores.index(best)
    return None


def _fragments(table):
    return [i for i, row in enumerate(table) if not any(re.search(r"\d", v) for v in row)
            and sum(v.strip() not in ("", "-", "–", "—") for v in row) <= 2]


def _last_label(row, column):
    return next((_signature(v) for v in reversed(row[:column]) if v.strip()), "")


def _layout_notes(rows, native):
    """Flag row boundaries without guessing which measurements should move."""
    def dense(row):
        return sum(bool(numeric_tokens(cell)) for cell in row[1:]) >= 2

    def isolated_labels(grid):
        for i in range(1, len(grid) - 1):
            label, *rest = grid[i]
            if (label.strip() and not any(v.strip() for v in rest)
                    and not numeric_tokens(label)
                    and dense(grid[i - 1]) and dense(grid[i + 1])):
                yield i, _signature(label)

    # Both readers can preserve a physical line that belongs to a wrapped label.
    labels = {label for _, label in isolated_labels(native)}
    for i, label in isolated_labels(rows):
        if label in labels and any(
            _signature(row[0]).endswith(label) and dense(row) for row in rows
        ):
            yield f"Row {i+1} contains only a label between data rows. Check for a split row."

    # Require both a matching pair of numbers and the combined row labels.
    # A range, a thousands separator or two numbers alone are weak evidence.
    scalar = re.compile(r"[+−-]?\d+(?:\.\d+)?%?")
    pairs = set()
    for first, second in zip(native, native[1:]):
        for j, (a, b) in enumerate(zip(first, second)):
            if not (j and scalar.fullmatch(a.strip()) and scalar.fullmatch(b.strip())):
                continue
            left, right = _last_label(first, j), _last_label(second, j)
            if left and right and any(ch.isalpha() for ch in left + right):
                pairs.add((j, left + right, _signature(a), _signature(b)))
    for i, row in enumerate(rows):
        for j, cell in enumerate(row):
            parts = cell.split()
            if j and len(parts) == 2 and (
                j, _last_label(row, j), _signature(parts[0]), _signature(parts[1])
            ) in pairs:
                yield (f"Row {i+1}, column {j+1} combines values and labels from "
                       "two PDF lines. Check for merged rows.")


def verify(grid, native, pdf_text, *, uneven=False):
    """Report candidate values and suspected coordinates. No reference data used."""
    rows = [row for row in grid if any(v.strip() for v in row)]
    native = [row for row in native if any(v.strip() for v in row)]
    notes = ["Inconsistent row widths"] if uneven else []
    findings = []
    if not pdf_text.strip() or not native or not rows:
        return dict(status="unavailable", notes=notes + ["No independent PDF grid"], findings=[])
    notes.extend(_layout_notes(rows, native))
    # A repeated number must be accounted for once per occurrence.
    have = Counter(number_key(t) for row in rows for v in row for t in numeric_tokens(v))
    support = Counter(number_key(t) for line in pdf_text.splitlines() for t in numeric_tokens(line))
    source = Counter(number_key(t) for row in native for v in row for t in numeric_tokens(v))
    absent = (source & support) - have
    signatures = [Counter(map(_signature, row)) for row in rows]
    for row in native:
        anchor = _anchor(row, signatures)
        if anchor is None:
            continue
        # Compare numeric permutations only if row identity is supported by
        # an unchanged label. A permutation preserves the table-wide counts.
        peer = rows[anchor]
        aligned = (len(row) == len(peer) and row[0].strip() and
                   _signature(row[0]) == _signature(peer[0]))
        swapped = (aligned and Counter(map(_signature, row)) == signatures[anchor])
        for col, cell in enumerate(row):
            actual = rows[anchor][col] if col < len(rows[anchor]) else ""
            seen = Counter(map(number_key, numeric_tokens(actual)))
            for token in numeric_tokens(cell):
                key = number_key(token)
                if seen[key]:
                    seen[key] -= 1
                elif absent[key]:
                    findings.append(dict(kind="missing", value=token, row=anchor+1, column=col+1))
                    absent[key] -= 1
                elif swapped and support[key]:
                    findings.append(dict(kind="column shift", value=token, row=anchor+1, column=col+1))
    # Text-only continuation lines can shift all rows counted from the bottom.
    gaps = _fragments(rows)
    if (len(gaps) >= 2 and gaps[-1] == len(rows)-1 and len(_fragments(native)) >= 2
            and len(rows[0]) >= 3):
        before = len(findings)
        native_signatures = [Counter(map(_signature, row)) for row in native]
        for i, row in enumerate(rows):
            shift = sum(j > i for j in gaps)
            if not shift or i in gaps or _anchor(row, native_signatures) is None:
                continue
            if not any(re.match(r"\s*[<>±+\-−]?\d", cell) for cell in row[1:]):
                continue
            for col, cell in enumerate(row):
                for token in numeric_tokens(cell):
                    if support[number_key(token)]:
                        findings.append(dict(kind="row shift", value=token, row=i+1,
                                             column=col+1, suggested_row=i+1+shift))
        if len(findings) > before:
            notes.append("Possible wrapped rows. Check the suggested positions against the crop.")
    return dict(status="review" if findings or notes else "no flags", notes=notes, findings=findings)
