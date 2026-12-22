"""Build portable paper folders and an offline review from local inference artifacts."""

import html
import hashlib
import json
import re
import shutil
import zipfile
from collections import Counter
from pathlib import Path

from markdown_it import MarkdownIt

from papers import cache, folder, ids, images, manifest, root
from routing import area, overlap
from science import preview

review_flags = json.loads(Path("review_flags.json").read_text())
renderer = MarkdownIt("commonmark", {"html": False}).disable(
    ["link", "image", "autolink"]
)


def math_md(s):
    return re.sub(r"\\\((.*?)\\\)", lambda m: "$" + m[1].strip() + "$", s, flags=re.S)


def bibliography(s):
    return "\n\n".join(
        " ".join(entry.split())
        for entry in re.split(r"\n(?=\s*(?:\[\d+\]|\(\d+\)|\d+\.\s))", s.strip())
    )


def words(s):
    return re.findall(r"[^\W\d_]{3,}", s.casefold())


def check(native, raw):
    """Conservative warning heuristics. The embedded text is not a reference."""
    a, b = words(native), words(raw)
    if len(b) > 40:
        grams = Counter(tuple(b[j : j + 6]) for j in range(len(b) - 5))
        source_grams = Counter(tuple(a[j : j + 6]) for j in range(len(a) - 5))
        if max((grams-source_grams).values(), default=0) >= 5:
            return "Repeated OCR sequence"
    if len(a) >= 25 and len(b) < 0.58 * len(a):
        return "Short OCR output"
    if len(a) >= 25 and len(b) > 2 * len(a):
        return "Long OCR output"
    if len(a) >= 25 and sum((Counter(a) & Counter(b)).values()) < 0.62 * len(a):
        return "PDF and OCR disagree"
    return ""


def margin(b, page):
    x, y, u, v = b["rect"]
    if (
        b["kind"] not in ("text", "section_header", "key_value_region")
        or v - y > page["size"][1] * 0.055
    ):
        return ""
    if v <= page["size"][1] * 0.1 or y >= page["size"][1] * 0.9:
        return " ".join(b["native"].casefold().split())
    return ""


def refine(page, repeated=()):
    blocks = page["blocks"]
    # Suppress child text detections already inside a larger text region.
    parents = {"key_value_region", "text", "reference", "list", "note"}
    keep = []
    for b in blocks:
        if margin(b, page) in repeated:
            continue
        r = b["rect"]
        if b["kind"] in parents and any(
            t["kind"] in parents
            and area(t["rect"]) > area(r)
            and overlap(t["rect"], r) > 0.90 * area(r)
            for t in blocks
        ):
            continue
        keep.append(b)
    for j, extra in enumerate(page.get("extra", [])):
        if not extra["native"].strip(". ").strip() or (
            extra["rect"][1] > 0.93 * page["size"][1] and extra["native"].isdigit()
        ):
            continue
        x, y, u, v = extra["rect"]
        # Place missing lines next to the closest aligned block, retaining their provenance.
        aligned = [
            k for k, b in enumerate(keep) if min(b["rect"][2], u) > max(b["rect"][0], x)
        ]
        pos = (
            min(aligned, key=lambda k: abs(sum(keep[k]["rect"][1::2]) - y - v))
            if aligned
            else len(keep)
        )
        if pos < len(keep) and sum(keep[pos]["rect"][1::2]) <= y + v:
            pos += 1
        keep.insert(
            pos, dict(extra, name="extra_" + str(j), col="recovered", kind="recovered")
        )
    return keep


def convert(i, b, report):
    name, k = b["name"], b["kind"]
    if not re.fullmatch("[A-Za-z0-9_]+", name):
        raise ValueError(name)
    native = b.pop("native", "")
    b["flag"] = ""
    if k in images:
        base = images[k] + "/" + name
        label = {
            "table": "Original table",
            "source": "Source page",
            "picture": "Original figure",
        }[k]
        b["method"] = "PDF crop"
        b["md"] = f"![{label}]({base}.png)"
        b["html"] = f'<img alt="{label}" src="{i}/{base}.png">'
        if not b.get("blank"):
            b["md"] += f"\n\n[Open PDF region]({base}.pdf)"
            b["html"] = (
                f'<a target="_blank" href="{i}/{base}.pdf">'
                + b["html"]
                + "Open PDF region ↗</a>"
            )
        return
    if k in ("reference", "list", "recovered"):
        text = bibliography(native)
        b["method"] = "PDF text"
        if k == "recovered":
            b["flag"] = "Recovered from PDF outside detected blocks"
    else:
        result = json.loads((cache / (name + ".json")).read_text())
        if (
            result["config"]["sha256"]
            != hashlib.sha256((cache / (name + ".png")).read_bytes()).hexdigest()
        ):
            raise ValueError("Stale result " + name)
        raw = result["md"].strip()
        b["method"] = "olmOCR" if k == "formula" else "PaddleOCR"
        b["raw"] = raw
        text = math_md(raw)
        b["flag"] = "Incomplete OCR" if result["incomplete"] else check(native, raw)
        if b["flag"]:
            b["embedded"] = native
            if k != "formula":
                if native and not re.search("[\ufffd\ue000-\uf8ff]", native):
                    text = " ".join(native.split())
                    b["method"] = "PDF text fallback"
                else:
                    dst = root / i / "originals" / (name + ".png")
                    shutil.copyfile(cache / (name + ".png"), dst)
                    b["md"] = f"![Review original region](originals/{name}.png)"
                    b["method"] = "Source image fallback"
                    b["html"] = (
                        f'<img alt="Original region" src="{i}/originals/{name}.png">'
                    )
                    return
    if k == "formula":
        base = "equations/" + name
        fingerprint = hashlib.sha256((result["config"]["sha256"] + raw).encode()).hexdigest()
        warn = review_flags.get(fingerprint) or b["flag"] or "Unverified olmOCR transcription"
        b["flag"] = warn
        report["equations"].append(dict(region=name, status=warn))
        tex = text.removeprefix("\\[").removesuffix("\\]").strip()
        b["md"] = f"![Original equation]({base}.png)\n\n> {warn}"
        b["html"] = (
            f'<img class="formula" alt="Original equation" src="{i}/{base}.png"><div class="warn">{html.escape(warn)}</div>'
        )
        if not result["incomplete"]:
            b["md"] += f"\n\n$$\n{tex}\n$$"
            b["html"] += preview(raw, renderer)
        return
    if k == "title":
        text = "# " + text.lstrip("# ")
    if k == "section_header":
        text = (
            "### " if re.match(r"^(?:[A-H]\.|\d+\.\d+)", text) else "## "
        ) + text.lstrip("# ")
    if k == "note":
        text = "> " + text.replace("\n", "\n> ")
    b["md"] = text
    b["html"] = preview(text, renderer)


def join(parts):
    result = ""
    prev = None
    for b in parts:
        sep = "\n\n"
        if (
            prev
            and prev["kind"] == b["kind"] == "text"
            and not re.search(r'[.!?:][”")\]]?$', prev["md"])
        ):
            sep = " "
        result += sep + b["md"]
        prev = b
    return result.strip()


def build(i):
    out = root / i
    pages = []
    report = dict(
        equations=[],
        pages=[],
        notes=[
            "Check inline notation and reading order. Flags are heuristics, not accuracy scores.",
            "Lists and bibliographies use embedded text when available. Tables and figures are PDF crops.",
        ],
    )
    layout = json.loads((folder / (i + ".json")).read_text())
    files = ["original.pdf", "metadata.json", "quality-report.json", "paper.md"]
    source_pages = [
        json.loads((out / "pages" / f"{n}.json").read_text())
        for n in range(1, manifest[i]["pages"] + 1)
    ]
    frequency = Counter(
        t for p in source_pages for t in {margin(b, p) for b in p["blocks"]} if t
    )
    repeated = {s for s, num in frequency.items() if num >= 3}
    report["running_margins"] = sorted(repeated)
    for n, page in enumerate(source_pages, 1):
        blocks = page["blocks"] = refine(page, repeated) or page["blocks"]
        page.pop("extra", None)
        for b in blocks:
            convert(i, b, report)
            if b["flag"]:
                page["warnings"].append(b["flag"])
        page["warnings"] = list(dict.fromkeys(page["warnings"]))
        page["md"] = join(blocks)
        if page.get("unassigned") and "".join(page["unassigned"]).strip():
            page["md"] += (
                f"\n\n[Review original page {n} for layout gaps](originals/page-{n}.png)"
            )
        if not page["md"].strip():
            raise ValueError((i, n, "empty"))
        pages.append(page)
        files.append(f"pages/{n}.json")
        files.extend(
            re.findall(
                r"\]\(((?:figures|tables|equations|originals)/[a-zA-Z0-9_-]+\.(?:png|pdf))\)",
                page["md"],
            )
        )
        report["pages"].append(
            dict(
                page=n,
                regions=len(blocks),
                warnings=page["warnings"],
                methods=dict(Counter(b["method"] for b in blocks)),
                kinds=dict(Counter(b["kind"] for b in blocks)),
            )
        )
    md = (
        "\n\n".join(
            f"<!-- PDF page {j} -->\n\n" + p["md"] for j, p in enumerate(pages, 1)
        )
        + "\n"
    )
    (out / "paper.md").write_text(md)
    metadata = dict(
        manifest[i],
        layout_revision=layout["revision"],
        models={
            k: json.loads(Path(k + ".json").read_text())["revision"]
            for k in ["paddle", "olmocr"]
        },
    )
    for key, val in [("metadata", metadata), ("quality-report", report)]:
        (out / (key + ".json")).write_text(json.dumps(val, indent=2))
    with zipfile.ZipFile(root / (i + ".zip.part"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in dict.fromkeys(files):
            z.write(out / f, i + "/" + f)
    (root / (i + ".zip.part")).replace(root / (i + ".zip"))
    return dict(
        title=metadata["title"], collection=metadata["collection"], pages=pages, md=md
    )


def publish():
    data = {i: build(i) for i in ids}
    (root / "comparison.json").write_text(json.dumps(data, ensure_ascii=False))
    from library_report import report

    report(data)
    template = Path("dashboard/papers.html").read_text()
    (root / "index.html").write_text(
        template.replace("/*DATA*/", json.dumps(data).replace("<", "\\u003c"))
    )


if __name__ == "__main__":
    publish()
