import unittest
from ppccommon.units import COIN, CENT, format_ppc, parse_ppc


class UnitsTest(unittest.TestCase):
    def test_constants_are_six_decimals(self):
        self.assertEqual(COIN, 1_000_000)
        self.assertEqual(CENT, 10_000)

    def test_format(self):
        self.assertEqual(format_ppc(50 * COIN), "50")
        self.assertEqual(format_ppc(1_500_000), "1.5")
        self.assertEqual(format_ppc(1), "0.000001")
        self.assertEqual(format_ppc(0), "0")
        self.assertEqual(format_ppc(-2_250_000), "-2.25")

    def test_parse_roundtrip(self):
        for units in (0, 1, 999_999, 1_000_000, 50_000_000, 123_456_789):
            self.assertEqual(parse_ppc(format_ppc(units)), units)

    def test_parse_rejects_bad_input(self):
        for bad in ("", "abc", "1.2.3", "0.0000001", "1e6"):
            with self.assertRaises(ValueError):
                parse_ppc(bad)

    def test_format_rejects_float(self):
        with self.assertRaises(TypeError):
            format_ppc(1.5)


if __name__ == "__main__":
    unittest.main()
