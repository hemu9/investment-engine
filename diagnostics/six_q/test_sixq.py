"""Synthetic checks of SQ-1. Synthetic inputs only, except the committed universe and base-rate files."""

import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixq as s  # noqa: E402
import sixq_fetch as f  # noqa: E402


def fact(val, end, start=None, accn="A", form="10-K", filed="2026-02-01"):
    d = {"val": val, "end": end, "accn": accn, "form": form, "filed": filed}
    if start:
        d["start"] = start
    return d


class Arithmetic(unittest.TestCase):
    def test_pv_no_growth_equals_closed_form(self):
        # g = 0: annuity of 10 at r for 10 years plus 10/y discounted 10 years.
        r, y = 0.10, 0.05
        ann = sum(1 / 1.1 ** t for t in range(1, 11))
        self.assertAlmostEqual(s.pv(10.0, 0.0, r, y), 10 * ann + 10 / y / 1.1 ** 10, places=9)

    def test_solvers_invert_pv(self):
        mv = s.pv(5.0, 0.12, 0.10, 0.05)
        g, st = s.solve_g(5.0, mv, 0.10, 0.05)
        self.assertEqual(st, "solved")
        self.assertAlmostEqual(g, 0.12, places=9)
        r, st = s.solve_r(5.0, mv, 0.12, 0.05)
        self.assertEqual(st, "solved")
        self.assertAlmostEqual(r, 0.10, places=9)

    def test_solver_bounds(self):
        self.assertEqual(s.solve_g(1.0, 1e12, 0.10, 0.05)[1], "at_or_above_bound")
        self.assertEqual(s.solve_g(1.0, 1e-6, 0.10, 0.05)[1], "at_or_below_bound")


class BaseRates(unittest.TestCase):
    DIST = [(None, -25, 0.0), (-25, -20, 0.0), (-20, -15, 0.0), (-15, -10, 0.0), (-10, -5, 0.0), (-5, 0, 0.0),
            (0, 5, 0.5), (5, 10, 0.3), (10, 15, 0.1), (15, 20, 0.05), (20, 25, 0.0), (25, 30, 0.0), (30, 35, 0.0),
            (35, 40, 0.0), (40, 45, 0.0), (45, None, 0.05)]

    def test_tail_interpolates_within_bin(self):
        self.assertAlmostEqual(s.tail(self.DIST, 5)[0], 0.5)
        self.assertAlmostEqual(s.tail(self.DIST, 7.5)[0], 0.35)
        self.assertAlmostEqual(s.tail(self.DIST, 30)[0], 0.05)
        self.assertEqual(s.tail(self.DIST, 50), (0.05, True))

    def test_percentile_is_inverse_of_tail(self):
        g, st = s.percentile_growth(self.DIST, 0.25)
        self.assertEqual(st, "solved")
        self.assertAlmostEqual(s.tail(self.DIST, g)[0], 0.25, places=9)

    def test_committed_base_rates_are_consistent(self):
        br = s.base_rates()
        self.assertEqual(len(br["ranges"]), 11)
        for r in br["ranges"]:
            self.assertEqual(sum(r["observations"]["10y"].values()), r["totals"]["10y"], r["name"])
        self.assertEqual(s.size_class(2100, br)["name"], "Sales: $2,000-3,000 Mn")
        self.assertEqual(s.size_class(60000, br)["name"], "Sales: >$50,000 Mn")
        self.assertEqual(s.size_class(30000, br)["name"], "Sales: >$25,000 Mn")


class Facts(unittest.TestCase):
    CF = {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [
            fact(100, "2025-12-31", "2025-01-01", accn="K25"),
            fact(80, "2024-12-31", "2024-01-01", accn="K24", filed="2025-02-01"),
            fact(81, "2024-12-31", "2024-01-01", accn="K25"),  # restated later: as-first-reported keeps 80
            fact(60, "2026-09-30", "2026-01-01", accn="Q3", form="10-Q", filed="2026-11-01"),
            fact(50, "2025-09-30", "2025-01-01", accn="Q3", form="10-Q", filed="2026-11-01"),
            fact(22, "2026-09-30", "2026-07-01", accn="Q3", form="10-Q", filed="2026-11-01"),  # 3-month columns
            fact(18, "2025-09-30", "2025-07-01", accn="Q3", form="10-Q", filed="2026-11-01"),
        ]}}}}}

    def test_annual_as_first_reported(self):
        a = s.annual_series(self.CF, ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"])
        self.assertEqual(a["2024-12-31"]["val"], 80)
        self.assertEqual(a["2025-12-31"]["concept"], "Revenues")

    def test_ytd_pair_and_ttm(self):
        # AM-4: the year-to-date (longest) window is used, not the 3-month one.
        p = s.ytd_pair(self.CF, ["Revenues"], "Q3", "2026-09-30")
        self.assertEqual((p["cur"], p["prior"]), (60, 50))
        self.assertEqual(100 + p["cur"] - p["prior"], 110)


class Gates(unittest.TestCase):
    def sub(self, forms):
        rows = {"accessionNumber": [], "form": [], "filingDate": [], "reportDate": []}
        for i, (form, filed) in enumerate(forms):
            rows["accessionNumber"].append(f"X{i}")
            rows["form"].append(form)
            rows["filingDate"].append(filed)
            rows["reportDate"].append("2025-12-31")
        return {"filings": {"recent": rows}}

    def test_foreign_and_stale_and_ok(self):
        run = dt.date(2026, 11, 10)
        self.assertFalse(s.accounting_gate(self.sub([("20-F", "2026-03-01")]), None, run)[0])
        self.assertFalse(s.accounting_gate(self.sub([("10-K", "2025-01-01")]), None, run)[0])
        cf = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [fact(1, "2025-12-31", "2025-01-01", accn="X0")]}}}}}
        self.assertTrue(s.accounting_gate(self.sub([("10-K", "2026-02-20")]), cf, run)[0])
        self.assertFalse(s.accounting_gate(self.sub([("10-K", "2026-02-20")]), {"facts": {}}, run)[0])

    def test_exclusions_never_requested(self):
        ex = set(s.excluded())
        self.assertEqual(ex, {"MSFT", "V", "AXP", "CRM", "PGR", "CB", "KNSL", "AJG", "BRO", "AON", "ICE", "CME", "CBOE", "NDAQ", "IBKR"})
        self.assertFalse(ex & set(s.eligible_tickers()))
        self.assertTrue(f._forbidden("https://query1.finance.yahoo.com/v8/finance/chart/MSFT?period1=1", set()))
        self.assertTrue(f._forbidden("https://data.sec.gov/submissions/CIK0000789019.json", {789019}))
        self.assertFalse(f._forbidden("https://query1.finance.yahoo.com/v8/finance/chart/NET?period1=1", set()))
        self.assertEqual(len(s.eligible_tickers()) + len(ex), 144)


if __name__ == "__main__":
    unittest.main()
