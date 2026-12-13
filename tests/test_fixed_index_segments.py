import unittest

from atcodertools.client.models.problem_content import ProblemContent
from atcodertools.client.models.sample import Sample
from atcodertools.fmtprediction.fixed_index_segments import normalize_fixed_index_segments
from atcodertools.fmtprediction.predict_format import predict_format

FORMAT = r"""N_1
u_{1,1} v_{1,1}
\vdots
u_{1,N_1-1} v_{1,N_1-1}
N_2
u_{2,1} v_{2,1}
\vdots
u_{2,N_2-1} v_{2,N_2-1}
"""


class TestFixedIndexSegments(unittest.TestCase):
    def test_independent_counts_form_two_parallel_patterns(self):
        text = "2\n1 2\n3\n4 5\n6 7\n"
        content = ProblemContent(FORMAT, [Sample(text, "")])
        result = predict_format(content)
        self.assertEqual(
            "[(Singular: Nfixedone),(Parallel: ufixedone,vfixedone | 1 to Nfixedone-1),"
            "(Singular: Nfixedtwo),(Parallel: ufixedtwo,vfixedtwo | 1 to Nfixedtwo-1)]",
            str(result.format))
        self.assertEqual(FORMAT, content.get_input_format())

    def test_does_not_change_ordinary_array_formats(self):
        for source in (r"N_1 A_1 A_2 \ldots A_{N_1}",
                       "H W\n" + r"A_{1,1} \ldots A_{H,W}"):
            with self.subTest(source=source):
                self.assertIsNone(normalize_fixed_index_segments(source))

    def test_rejects_wrong_bound_and_alias_collision(self):
        for altered in (FORMAT.replace("v_{2,N_2-1}", "v_{2,N_1-1}"),
                        FORMAT.replace("u_{1,", "n_{1,"),
                        FORMAT.replace("v_{2,", "Nfixedone_{2,")):
            with self.subTest(altered=altered):
                self.assertIsNone(normalize_fixed_index_segments(altered))
