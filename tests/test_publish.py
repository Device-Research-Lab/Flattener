import unittest

from flattener.markdown import check, join, math_md, refine


class TestPublish(unittest.TestCase):
    def test_repeat(self):
        self.assertTrue(check("", "alpha beta gamma " * 20))

    def test_math(self):
        self.assertEqual(math_md(r"current \( I_d \)"), "current $I_d$")

    def test_keep_outer(self):
        a = dict(rect=[0, 0, 60, 60], kind="text")
        b = dict(rect=[2, 2, 10, 8], kind="text")
        self.assertEqual(refine(dict(size=[100, 100], blocks=[b, a])), [a])

    def test_continuation(self):
        self.assertEqual(
            join(
                [dict(kind="text", md="this is"), dict(kind="text", md="a sentence.")]
            ),
            "this is a sentence.",
        )
