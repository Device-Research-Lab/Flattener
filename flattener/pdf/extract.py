"""Extract original PDF assets and prepare text and equation crops."""

import json
import re
import shutil

from flattener.layout.plan import plan
from flattener.pdf.recover import recover

images = {"picture": "figures", "table": "tables", "source": "originals"}


def prepare(out, layout):
    import pymupdf as pdf

    cache = out / "raw"
    with pdf.open(out / "original.pdf") as doc:
        for sub in (*images.values(), "equations", "pages"):
            (out / sub).mkdir(exist_ok=True)
        refs = False
        for n, p in layout["pages"].items():
            page = doc[int(n) - 1]
            w, h = p["size"]
            units = page.rect.height / h
            groups = plan(
                p, n == "1", lambda box: page.get_text(clip=pdf.Rect(box) * units)
            )
            warnings = []
            words = page.get_text("words")
            for j, r in enumerate(groups):
                k = r["kind"]
                rect = pdf.Rect(r["rect"]) * units
                native = page.get_text(clip=rect, sort=True).strip()
                if re.fullmatch(
                    r"(?:[\d.IVX]+\s+)?(?:references|bibliography|literature cited)\s*:?",
                    " ".join(native.split()),
                    re.I,
                ):
                    refs = True
                    k = "section_header"
                elif k == "section_header" and re.match(
                    r"appendix|supplement", native, re.I
                ):
                    refs = False
                elif refs and native and k in ("text", "list_item", "note"):
                    k = "reference"
                elif k == "list_item" and native:
                    k = "list"

                r.update(kind=k, native=native)
                prefix = "fig" if k in images else "eq" if k == "formula" else "text"
                name = r["name"] = f"{prefix}_{n}_{j}"
                if k in ("reference", "list"):
                    continue
                if k in images:
                    base = out / images[k] / name
                    if page.get_contents():
                        with pdf.open() as target:
                            dest = target.new_page(width=rect.width, height=rect.height)
                            dest.show_pdf_page(dest.rect, doc, int(n) - 1, clip=rect)
                            target.save(str(base) + ".pdf", garbage=4, deflate=True)
                    else:
                        r["blank"] = True
                else:
                    base = cache / name
                page.get_pixmap(clip=rect, dpi=240 if k in images else 180).save(
                    str(base) + ".png"
                )
                if k == "formula":
                    shutil.copyfile(
                        str(base) + ".png", out / "equations" / (name + ".png")
                    )
            groups.sort(key=lambda b: b["kind"] == "note")
            boxes = [b["rect"] for b in groups] + [
                x["box"]
                for x in p["raw"]
                if x["label"] in ("page_header", "page_footer")
            ]
            missed = [
                z[4]
                for z in words
                if not any(
                    a <= (z[0] + z[2]) / 2 / units <= c
                    and b <= (z[1] + z[3]) / 2 / units <= d
                    for a, b, c, d in boxes
                )
            ]
            if missed:
                warnings.append(
                    f"{len(missed)} embedded words outside regions — check original"
                )
                # Preserve the complete page as a separate fallback, without inventing reading order.
                shutil.copyfile(
                    cache / f"page-{n}.png", out / "originals" / f"page-{n}.png"
                )
            if any(x["kind"] == "source" for x in groups):
                warnings.append("No detected blocks")
            record = dict(size=p["size"], blocks=groups, warnings=warnings, unassigned=missed)
            if missed:
                record["extra"] = recover(page, record, p)
            (out / "pages" / f"{n}.json").write_text(json.dumps(record, indent=2))
