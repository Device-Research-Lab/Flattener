import unittest

from evaluate import clean, score


class Tests(unittest.TestCase):
    def test_script(self):
        self.assertEqual(clean("10<sup>4</sup> MoS<sub>2</sub>"), "10⁴ MoS₂")

    def test_passage(self):
        s = score("one two", "before one two after", ["one", "two"])
        self.assertEqual((s["we"], s["ce"], s["order"]), (0, 0, 1))

    def test_order(self):
        self.assertEqual(score("abc", "abc", ["b", "a", "z"])["order"], 0)

    def test_full(self):
        self.assertEqual(score("a b", "a b c", [], True)["we"], 1)
