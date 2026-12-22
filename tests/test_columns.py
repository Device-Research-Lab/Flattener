import unittest

from flattener.layout.plan import plan


def page(*items):
    return dict(size=[1000, 1300], raw=[dict(label=k, box=b) for k, b in items])


class TestOrder(unittest.TestCase):
    def test_single_column(self):
        rows = plan(
            page(
                ("text", [85, 80, 905, 500]),
                ("formula", [240, 530, 680, 580]),
                ("text", [85, 610, 905, 1150]),
            )
        )
        self.assertEqual([r["col"] for r in rows], ["wide"] * 3)

    def test_span_and_note(self):
        rows = plan(
            page(
                ("text", [500, 125, 940, 480]),
                ("text", [80, 140, 475, 440]),
                ("picture", [100, 515, 910, 800]),
                ("caption", [112, 809, 402, 840]),
                ("footnote", [50, 445, 465, 463]),
                ("text", [80, 870, 480, 1000]),
            )
        )
        self.assertEqual(
            [r["col"] for r in rows], ["left", "right", "wide", "wide", "left", "left"]
        )
        self.assertEqual(rows[-1]["kind"], "note")

    def test_empty(self):
        self.assertEqual(plan(page())[0]["kind"], "source")

    def test_title(self):
        rows = plan(
            page(
                ("text", [135, 210, 870, 280]), ("section_header", [75, 100, 920, 180])
            ),
            True,
        )
        self.assertEqual([r["kind"] for r in rows], ["title", "text"])
