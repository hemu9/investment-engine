"""Synthetic checks of SQ-2's changes. Synthetic inputs only."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixq2 as s  # noqa: E402


def inst(val, end="2026-09-30", accn="Q"):
    return {"val": val, "end": end, "accn": accn, "form": "10-Q", "filed": "2026-11-01"}


class Upkeep(unittest.TestCase):
    def test_upkeep_capex_is_min_of_capex_and_depreciation(self):
        self.assertEqual(s.oc_m(100, 80, 30, 10), 60)   # growth capex 50 not charged
        self.assertEqual(s.oc_m(100, 20, 30, 10), 70)   # capex below depreciation: all charged
        self.assertEqual(s.oc_m(100, 80, None, 10), 10)  # no depreciation tag: SQ-1 basis


class Cyclical(unittest.TestCase):
    def test_revenue_drop_flags(self):
        c, why = s.is_cyclical([133, 37, 25, 15.5, 31, 28], [0.7, 0.2, -0.1, -0.37, 0.3])
        self.assertTrue(c)
        self.assertTrue(any("revenue fell" in w for w in why))

    def test_steady_grower_not_flagged(self):
        c, _ = s.is_cyclical([120, 110, 100, 91, 83, 75], [0.30, 0.29, 0.31, 0.28, 0.30])
        self.assertFalse(c)

    def test_margin_swing_alone_flags(self):
        c, why = s.is_cyclical([120, 110, 100, 91, 83, 75], [0.30, 0.05, 0.31, 0.28, 0.30])
        self.assertTrue(c)
        self.assertTrue(any("operating margin" in w for w in why))

    def test_insufficient(self):
        self.assertEqual(s.is_cyclical([100, None, None, None, None, None], [0.2, None, None, None, None])[0], None)


class Debt(unittest.TestCase):
    def test_lease_inclusive_concept_recognised(self):
        cf = {"facts": {"us-gaap": {
            "LongTermDebtAndCapitalLeaseObligations": {"units": {"USD": [inst(3559)]}},
            "LongTermDebtAndCapitalLeaseObligationsCurrent": {"units": {"USD": [inst(1327)]}}}}}
        parts, st = s.debt_sq2(cf, "Q", "2026-09-30")
        self.assertEqual(st, "found")
        self.assertEqual(sum(p["val"] for p in parts.values()), 4886)

    def test_no_concept_and_interest_evidence(self):
        self.assertEqual(s.debt_sq2({"facts": {}}, "Q", "2026-09-30"), (None, "no debt concept"))
        self.assertFalse(s.interest_positive({}, "2025-12-31"))
        self.assertTrue(s.interest_positive({"2025-12-31": {"val": 5}}, "2025-12-31"))
        self.assertFalse(s.interest_positive({"2025-12-31": {"val": 0}}, "2025-12-31"))


class Shares(unittest.TestCase):
    def test_cover_page_fallback(self):
        cf = {"facts": {"dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": [
            {"val": 705784744, "accn": "Q", "end": "2026-10-31"}, {"val": 50, "accn": "Q", "end": "2026-10-31"}]}}}}}
        self.assertEqual(s.cover_shares(cf, "Q")["val"], 705784744)
        self.assertIsNone(s.cover_shares(cf, "OTHER"))


if __name__ == "__main__":
    unittest.main()
