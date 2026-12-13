import unittest

from atcodertools.fmtprediction.measurement_labels import normalize_measurement_labels


class TestMeasurementLabels(unittest.TestCase):
    def test_reuses_measurement_names_in_indices(self):
        self.assertEqual(
            "barE\nu_1 ... u_{barE}",
            normalize_measurement_labels("|E|\nu_1 ... u_{|E|}"),
        )
        self.assertEqual("angleABC", normalize_measurement_labels("∠ABC"))

    def test_leaves_collisions_and_ordinary_expressions(self):
        for layout in ("|E| barE", "|E| bar_E", "|V_{emb}| |Vemb|", "A_{|E|}", "|E+1|"):
            with self.subTest(layout=layout):
                self.assertIsNone(normalize_measurement_labels(layout))
