import unittest

from atcodertools.fmtprediction.bracket_indices import normalize_bracket_indices


class TestBracketIndices(unittest.TestCase):
    def test_reuses_canonical_coordinates(self):
        self.assertEqual(
            "V_{L-1,B-1}", normalize_bracket_indices("V_{L - 1}[B - 1]").strip())
        self.assertEqual("C_{0,0} C_{0,1}", normalize_bracket_indices(
            "C[0][0]C[0][1]").strip())
        self.assertEqual("A_{1,2}", normalize_bracket_indices("A_{1,2}"))

    def test_leaves_unsupported_notation_untouched(self):
        for layout in ("A[1][2*W]", "A[1][2][3][4]", "foo_bar[1]", "A[ ][1]"):
            with self.subTest(layout=layout):
                self.assertEqual(layout, normalize_bracket_indices(layout))
