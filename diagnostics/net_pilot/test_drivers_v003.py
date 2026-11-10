"""Synthetic checks of the v003 growth split (D-SPLIT). Synthetic inputs only; no Cloudflare values."""

import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drivers_v003 as d  # noqa: E402


class Split(unittest.TestCase):
    def test_parts_sum_to_growth(self):
        s = d.split(130, 100, 120)
        self.assertEqual(s["growth"], Fraction(3, 10))
        self.assertEqual(s["existing"], Fraction(1, 5))
        self.assertEqual(s["new"], Fraction(1, 10))
        self.assertEqual(s["existing"] + s["new"], s["growth"])

    def test_net_contraction_makes_existing_negative(self):
        s = d.split(105, 100, 95)
        self.assertEqual(s["existing"], Fraction(-1, 20))
        self.assertEqual(s["new"], Fraction(1, 10))

    def test_revenue_pair_reads_first_two_columns(self):
        self.assertEqual(d.revenue_pair("Revenue | $ | 1,200 | | | $ | 1,000 | | | $ | 4,400 | | | $ | 3,900"), (1200, 1000))
        self.assertEqual(d.revenue_pair("Revenue | $ | 7 | | | $ | 5"), (7, 5))


if __name__ == "__main__":
    unittest.main()
