"""SQ-4 tests (SQ4_RULES.md), on stored data only.

    python3 -I diagnostics/six_q/test_sixq4.py
"""

import datetime as dt
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "uw1")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq4 as s4  # noqa: E402
import uw1  # noqa: E402

RUN = dt.date(2026, 11, 10)
BR = s1.base_rates()
CPI = s1.bls_deflator(s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_2015.json"), s1.load_verified("data/six_q/raw/bls/CUSR0000SA0_latest.json"))
SQ3 = json.loads((HERE / "sixq3_output.json").read_text())["companies"]
BS1 = json.loads((HERE / "bs1" / "bs1_sq3.json").read_text())
TT = json.loads((HERE / "ttan" / "ttan_output.json").read_text())["sq3"]


def run(t, stored, fn):
    cik = uw1.CMAP[t]
    sub = json.loads(s1.load_verified(f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json"))
    cf = json.loads(s1.load_verified(f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"))
    price = (stored["price"]["session"], stored["price"]["close"])
    return fn(t, sub, cf, price, CPI["deflator_to_2015"], BR, RUN)


class SQ4(unittest.TestCase):
    def test_acm_twelve_months(self):
        r = run("ACM", BS1["ACM"], s4.compute4)
        self.assertTrue(r["basis"].startswith("TTM to "), r["basis"])
        self.assertAlmostEqual(r["owner_cash_ttm_usd_m"]["strict"], 161.6, delta=2.0)
        self.assertNotEqual(r["Q4"].get("why"), "cash not tagged")

    def test_gddy_unchanged(self):
        a, b = run("GDDY", SQ3["GDDY"], s3.compute3), run("GDDY", SQ3["GDDY"], s4.compute4)
        for k in ("basis", "owner_cash_usd_m", "market_value_usd_b", "Q1", "Q2", "Q3", "Q4", "Q6"):
            self.assertEqual(a[k], b[k], k)

    def test_ttan_zero_debt(self):
        r = run("TTAN", TT, s4.compute4)
        self.assertNotEqual(r["Q4"]["label"], "Unknown", r["Q4"])
        self.assertEqual(r["Q4"]["debt_usd_m"], 0.0)

    def test_ntnx_share_scale(self):
        r = run("NTNX", BS1["NTNX"], s4.compute4)
        self.assertEqual(r["status"], "NOT_EVALUABLE: share scale")

    def test_bridge_refused_when_fy_disagrees(self):
        f = lambda c, s, e, v, a="X": {"start": s, "end": e, "val": v, "accn": a, "form": "10-Q", "filed": "2026-08-01", "fy": 2026, "fp": "Q2"}  # noqa: E731
        cf = {"facts": {"us-gaap": {
            "ShareBasedCompensation": {"units": {"USD": [{"start": "2025-01-01", "end": "2025-12-31", "val": 100, "accn": "K", "form": "10-K", "filed": "2026-02-01", "fy": 2025, "fp": "FY"}]}},
            "AllocatedShareBasedCompensationExpense": {"units": {"USD": [
                {"start": "2025-01-01", "end": "2025-12-31", "val": 150, "accn": "K", "form": "10-K", "filed": "2026-02-01", "fy": 2025, "fp": "FY"},
                f(None, "2026-01-01", "2026-06-30", 80), f(None, "2025-01-01", "2025-06-30", 70)]}}}}}
        self.assertIsNone(s4.ytd_one4(cf, "ShareBasedCompensation", "X", "2026-06-30"))
        cf["facts"]["us-gaap"]["AllocatedShareBasedCompensationExpense"]["units"]["USD"][0]["val"] = 101
        r = s4.ytd_one4(cf, "ShareBasedCompensation", "X", "2026-06-30")
        self.assertEqual((r["cur"], r["prior"]), (80, 70))

    def test_fix_stale_rpo_removed(self):
        r = s4.underwrite4("FIX", SQ3["FIX"], "close", BR, RUN)
        self.assertIsNone(r["backing"]["rpo_latest_usd_m"])
        self.assertIn("SQ-4 D4", r["backing"].get("rpo_removed", ""))


if __name__ == "__main__":
    unittest.main(verbosity=1)
