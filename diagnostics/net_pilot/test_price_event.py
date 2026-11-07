"""Synthetic checks of rule M-1 (R0 §2). Synthetic fixtures only; no real data."""

import datetime as dt
import sys
import unittest
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from price_event import _pct2, rule_m1  # noqa: E402


def series(*closes):
    start = dt.date(2025, 1, 1)
    return [(start + dt.timedelta(days=i), Decimal(str(c))) for i, c in enumerate(closes)]


class RuleM1(unittest.TestCase):
    def test_simple_drawdown(self):
        d, p, pc, q, qc = rule_m1(series(100, 120, 90, 110, 60, 80))
        self.assertEqual((pc, qc), (Decimal("120"), Decimal("60")))
        self.assertEqual(d, Fraction(1, 2))

    def test_peak_must_precede_trough(self):
        # The lowest close comes first; it cannot be a trough for a later peak.
        d, p, pc, q, qc = rule_m1(series(50, 100, 80))
        self.assertEqual((pc, qc), (Decimal("100"), Decimal("80")))

    def test_tie_keeps_earliest_peak_then_trough(self):
        d, p, pc, q, qc = rule_m1(series(100, 50, 100, 50))
        self.assertEqual((p, q), (dt.date(2025, 1, 1), dt.date(2025, 1, 2)))
        d2, p2, _, q2, _ = rule_m1(series(100, 100, 50, 50))
        self.assertEqual((p2, q2), (dt.date(2025, 1, 1), dt.date(2025, 1, 3)))

    def test_monotone_rise_reports_no_decline(self):
        d, *_ = rule_m1(series(10, 11, 12))
        self.assertLessEqual(d, 0)

    def test_exact_comparison(self):
        # The second decline exceeds 1/3 by less than float or 28-digit
        # decimal resolution; only an exact comparison selects it.
        d, p, pc, q, qc = rule_m1(series("3", "2", "300", "199.99999999999999999999999999999999"))
        self.assertEqual((pc, qc), (Decimal("300"), Decimal("199.99999999999999999999999999999999")))
        self.assertGreater(d, Fraction(1, 3))

    def test_percent_rendering_is_exact(self):
        self.assertEqual(_pct2(Fraction(1, 3)), "33.33")
        self.assertEqual(_pct2(Fraction(1, 2)), "50.00")
        self.assertEqual(_pct2(Fraction(-1, 8)), "-12.50")
        self.assertEqual(_pct2(Fraction(1, 40000)), "0.00")   # 0.0025 -> half-even down
        self.assertEqual(_pct2(Fraction(3, 40000)), "0.01")   # 0.0075 -> half-even up


if __name__ == "__main__":
    unittest.main()
