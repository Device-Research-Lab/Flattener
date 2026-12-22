"""Report observed completion and review flags, without inferring scientific accuracy."""

import json
from collections import Counter
from pathlib import Path


def report(data):
    records = []
    totals = Counter()
    for i, d in data.items():
        pages = d["pages"]
        blocks = [b for p in pages for b in p["blocks"]]
        stats = Counter(b["kind"] for b in blocks)
        stats.update(
            pages=len(pages),
            review=sum(bool(p["warnings"]) for p in pages),
            fallback=sum("fallback" in b["method"] for b in blocks),
        )
        counts = ["pages", "picture", "formula", "table", "review", "fallback"]
        totals.update(stats)
        records.append([i] + [stats[c] for c in counts])
    records.append(["**Total**"] + [totals[c] for c in counts])
    lines = [
        "# Full-paper conversion run",
        "",
        "[Open the offline reader](results/papers/index.html). Select **Paper library** for all documents and **flagged pages** for review.",
        "",
        "| Document | Pages | Picture regions | Display regions | Table regions | Flagged pages | Text fallbacks |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    lines.extend("| " + " | ".join(map(str, row)) + " |" for row in records)
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "These are conversion counts. They do not measure fidelity. Logos may count as pictures. Compound tables and figures can span several regions. Each flagged page is counted once, including those with unverified display equations.",
            "",
            "## Review reasons by page",
            "",
        ]
    )
    counts = Counter()
    for d in data.values():
        for p in d["pages"]:
            counts.update(
                set(
                    "Embedded words outside regions" if "outside regions" in s else s
                    for s in p["warnings"]
                )
            )
    lines.extend(f"* {reason} — {count}" for reason, count in counts.most_common())
    lines += [
        "",
        "A text fallback uses embedded text or the original crop when OCR is suspect. Text recovered between boxes is labeled separately. Original equations remain alongside unverified candidates. No document was sent to a hosted model.",
    ]
    Path("LIBRARY.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    report(json.loads(Path("results/papers/comparison.json").read_text()))
