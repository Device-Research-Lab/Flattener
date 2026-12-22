import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pymupdf

from flattener.pipeline import flatten


class Conversion(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / "test input.pdf"
        self.out = Path(tmp.name) / "converted"
        with pymupdf.open() as doc:
            page = doc.new_page(width=400, height=600)
            page.draw_rect((50, 40, 350, 120))
            page.draw_rect((50, 180, 350, 260))
            page.insert_text((80, 350), "x = 1")
            doc.save(self.source)

    def test_existing_output_is_preserved(self):
        self.out.mkdir()
        md = self.out / "paper.md"
        md.write_text("existing")
        with self.assertRaises(FileExistsError):
            flatten(self.source, self.out)
        self.assertEqual(md.read_text(), "existing")

    def test_assets_and_equation(self):
        def worker(script, folder, *args):
            if script == "flattener.layout.detect":
                blocks = [
                    dict(label=label, box=[30, y, 370, y + 110])
                    for label, y in [("picture", 30), ("table", 170), ("formula", 300)]
                ]
                page = dict(size=[400, 600], raw=blocks)
                (folder / "layout.json").write_text(json.dumps({"pages": {"1": page}}))
            else:
                crop = next((folder / "raw").glob("eq_*.png"))
                digest = hashlib.sha256(crop.read_bytes()).hexdigest()
                result = dict(config=dict(sha256=digest), md=r"\[x=1\]", incomplete=False)
                crop.with_suffix(".json").write_text(json.dumps(result))
                table = next((folder / "tables").glob("*.png"))
                result["config"]["sha256"] = hashlib.sha256(table.read_bytes()).hexdigest()
                result["md"] = "<fcel>A<fcel>B<nl><fcel>1<fcel>2<nl>"
                (folder / "raw" / (table.stem + ".json")).write_text(json.dumps(result))

        with patch("flattener.pipeline.worker", side_effect=worker), patch("flattener.pipeline.ensure_model") as fetch:
            md = flatten(self.source, self.out, "cpu").read_text(encoding="utf-8")
        self.assertEqual([c.args[0] for c in fetch.call_args_list], ["heron", "torch_olmocr", "torch_paddle"])
        for directory in ("figures", "tables"):
            for extension in ("pdf", "png"):
                path = next((self.out / directory).glob("*." + extension))
                self.assertIn(path.relative_to(self.out).as_posix(), md)
                self.assertGreater(path.stat().st_size, 0)
        self.assertIn("![Original equation](equations/", md)
        self.assertIn("Unverified olmOCR", md)
        self.assertIn("$$\nx=1\n$$", md)

        self.assertIn("| 1 | 2 |", md)
        for ext in ("csv", "json"):
            asset = next((self.out / "tables").glob("*." + ext))
            self.assertIn(asset.relative_to(self.out).as_posix(), md)
        report = json.loads((self.out / "quality-report.json").read_text())
        self.assertEqual(report["tables"][0]["method"], "PaddleOCR")
