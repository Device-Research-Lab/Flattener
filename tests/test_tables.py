import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import pymupdf

from flattener.ocr.regions import ocr_jobs
from flattener.tables.export import markdown, spreadsheet
from flattener.tables.extract import choose, fallback_reason, prepare_tables, paddle_grid
from flattener.tables.verify import numeric_tokens, verify


class TableTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)
        self.raw = self.out / "raw"
        self.raw.mkdir()
        self.image = self.out / "tables" / "fig_1_0.png"
        self.image.parent.mkdir()

    def test_stream_fallback_and_paddle_priority(self):
        rows = [["Site", "Depth"], ["Alpha", "100"], ["Beta", "230"], ["Gamma", "345"]]
        with pymupdf.open() as doc:
            page = doc.new_page(width=300, height=160)
            for i, row in enumerate(rows):
                for j, cell in enumerate(row):
                    page.insert_text((20 + j * 150, 24 + 30 * i), cell)
            page.get_pixmap().save(self.image)
            doc.save(self.image.with_suffix(".pdf"))
        prepare_tables(self.out)
        self.assertEqual(choose(self.out, self.image.stem)[:2], ("Camelot Stream", rows))
        self.assertEqual(ocr_jobs(self.out), {"tables": [self.image.stem]})
        self.write_paddle("<fcel>Site<fcel>Depth<nl><fcel>Alpha<fcel>999<nl>")
        method, grid, reason = choose(self.out, self.image.stem)
        self.assertEqual((method, grid[-1], reason), ("PaddleOCR", ["Alpha", "999"], ""))

    def write_paddle(self, text):
        digest = hashlib.sha256(self.image.read_bytes()).hexdigest()
        result = dict(config=dict(sha256=digest), incomplete=False, md=text)
        (self.raw / (self.image.stem + ".json")).write_text(json.dumps(result))

    def test_ragged_rows(self):
        self.image.write_bytes(b"fixture")
        self.write_paddle("<fcel>A<fcel>B<nl><fcel>1<fcel>2<fcel>3<nl>")
        method, grid, reason = choose(self.out, self.image.stem)
        self.assertEqual(method, "PaddleOCR")
        self.assertEqual(grid[0], ["A", "B", ""])
        self.assertTrue(reason)

    def test_incomplete_or_stale_fallback(self):
        self.image.write_bytes(b"crop")
        prepare_tables(self.out)
        self.assertEqual(ocr_jobs(self.out), {"tables": [self.image.stem]})
        for incomplete, data in [(True, b"crop"), (False, b"other")]:
            result = dict(config=dict(sha256=hashlib.sha256(data).hexdigest()),
                          incomplete=incomplete, md="<fcel>A<fcel>B<nl><fcel>1<fcel>2<nl>")
            (self.raw / "fig_1_0.json").write_text(json.dumps(result))
            self.assertEqual(choose(self.out, self.image.stem)[:2], ("Original only", []))

    def test_groups_and_missing_digits(self):
        rows = [["Type", "X", "Y"], ["Group", "", ""], ["A", "1", "2"],
                ["Group B", "", ""], ["B", "3", "4"]]
        self.assertFalse(fallback_reason(rows, "1234"))
        self.assertTrue(fallback_reason(rows, "123456"))
        self.assertTrue(fallback_reason(rows, ""))
        self.assertEqual(paddle_grid("<fcel>A<lcel><nl>"), [["A", ""]])

    def test_exports(self):
        self.assertEqual(spreadsheet(" =1"), "' =1")
        self.assertEqual(spreadsheet("-1.2"), "-1.2")
        self.assertIn(r"&lt;x&gt;\|", markdown([["<x>|", "b"]]))

    def test_numbers(self):
        self.assertEqual(numeric_tokens("1.06×10⁻¹⁴ ±3.3×10⁻¹⁴"), ["1.06e-14", "±3.3e-14"])
        self.assertEqual(numeric_tokens("1,200, −4.2, 6%"), ["1200", "-4.2", "6%"])
        self.assertEqual(numeric_tokens("0. 2159"), ["0.2159"])

    def test_missing_column(self):
        native = [["Well", "A", "B"], ["North", "1", "7"], ["South", "2", "7"]]
        grid = [native[0], native[1], ["South", "2", ""]]
        result = verify(grid, native, "North 1 7\nSouth 2 7")
        self.assertEqual(result["findings"], [
            dict(kind="missing", row=3, column=3, value="7")
        ])
        self.assertEqual(grid[2][-1], "")
        self.assertEqual(verify(grid, native, "")["status"], "unavailable")
        self.assertEqual(verify(native, native, "1 7 2 7")["status"], "no flags")

    def test_swap(self):
        native = [["Well", "A", "B"], ["North", "1", "2"]]
        result = verify([native[0], ["North", "2", "1"]], native, "North 1 2")
        self.assertEqual([a["column"] for a in result["findings"]], [2, 3])

    def test_wrapped_rows(self):
        grid = [["Name", "X", "Y"], ["Site", "2", "3"], ["continued", "", ""],
                ["Other", "4", "5"], ["continued", "", ""]]
        result = verify(grid, grid, "2 3 4 5")
        self.assertEqual([a["suggested_row"] for a in result["findings"]], [4, 4, 5, 5])

    def test_isolated_label_requires_support(self):
        grid = [["East", "10", "20"], ["Lake", "", ""], ["West Lake", "30", "40"]]
        text = "East 10 20\nLake\nWest Lake 30 40"
        result = verify(grid, grid, text)
        self.assertIn("Row 2", result["notes"][0])
        self.assertEqual(result["findings"], [])
        self.assertEqual(verify(grid, grid[::2], text)["status"], "no flags")
        grid[1][0] = "Annual totals"
        self.assertEqual(verify(grid, grid, text)["status"], "no flags")

    def test_merged_labels_and_values(self):
        grid = [["Net flow", "", "12 34"], ["Total", "", "46"]]
        native = [["Net", "", "12"], ["flow", "", "34"], grid[1]]
        text = "Net 12\nflow 34\nTotal 46"
        result = verify(grid, native, text)
        self.assertEqual(result["status"], "review")
        self.assertIn("Row 1, column 3", result["notes"][0])
        self.assertEqual(result["findings"], [])
        self.assertEqual(grid[0][-1], "12 34")
        grid[0][0] = "Range"
        self.assertEqual(verify(grid, native, text)["status"], "no flags")

    def test_text_only_groups_do_not_imply_shifted_numbers(self):
        grid = [["Name", "Metric", "Unit"], ["Group", "", ""], ["Other", "", ""]]
        self.assertEqual(verify(grid, grid, "Name Metric Unit Group Other")["status"], "no flags")
