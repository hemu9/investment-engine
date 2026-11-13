"""FX-2 unit tests (synthetic companyfacts)."""

import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "uw1")]
import sixq4 as s4  # noqa: E402


def fact(end, val, start=None, accn="A1", form="10-Q", filed="2026-11-01"):
    f = {"end": end, "val": val, "accn": accn, "form": form, "filed": filed}
    if start:
        f["start"] = start
    return f


def cf_with(concepts):
    return {"facts": {"us-gaap": {c: {"units": {"USD": fs}} for c, fs in concepts.items()}, "dei": {}}}


class FX2(unittest.TestCase):
    def test_d13_prior_from_same_filing(self):
        cf = cf_with({"Revenues": [fact("2025-12-31", 100, "2025-01-01", "K1", "10-K"), fact("2026-09-30", 80, "2026-01-01", "Q3"),
                                   fact("2025-09-30", 70, "2025-01-01", "OLD")]})
        self.assertIsNone(s4._ytd_by_date(cf, "Revenues", "2026-09-30"))
        cf["facts"]["us-gaap"]["Revenues"]["units"]["USD"].append(fact("2025-09-30", 72, "2025-01-01", "Q3"))
        self.assertEqual(s4._ytd_by_date(cf, "Revenues", "2026-09-30")["prior"], 72)

    def test_d14_debt_near_date(self):
        out = {"basis": "TTM to 2026-09-30", "Q4": {"label": "Net cash", "debt_basis": "no debt evident (no debt-like balance, no interest)"},
               "owner_cash_usd_m": {"strict": 10, "upkeep": 10}}
        s4.fx2_post(out, cf_with({"ConvertibleNotesPayable": [fact("2026-09-27", 5e8)]}))
        self.assertEqual(out["Q4"]["label"], "Unknown")

    def test_d15_case_a(self):
        cf = cf_with({"LongTermDebt": [fact("2026-09-30", 1000e6)], "LongTermDebtNoncurrent": [fact("2026-09-30", 1000e6)], "DebtCurrent": [fact("2026-09-30", 200e6)]})
        out = {"basis": "TTM to 2026-09-30", "Q4": {"label": "Net cash", "debt_usd_m": 1000.0, "net_cash_usd_m": 100.0, "debt_basis": "tagged", "interest_cover": 10},
               "owner_cash_usd_m": {"strict": 500, "upkeep": 500}}
        s4.fx2_post(out, cf)
        self.assertEqual((out["Q4"]["debt_usd_m"], out["Q4"]["net_cash_usd_m"], out["Q4"]["label"]), (1200.0, -100.0, "Manageable debt"))

    def test_d15_case_b_no_double_count(self):
        cf = cf_with({"LongTermDebt": [fact("2026-09-30", 1200e6)], "LongTermDebtNoncurrent": [fact("2026-09-30", 1000e6)],
                      "LongTermDebtCurrent": [fact("2026-09-30", 200e6)], "DebtCurrent": [fact("2026-09-30", 200e6)]})
        out = {"basis": "TTM to 2026-09-30", "Q4": {"label": "Net cash", "debt_usd_m": 1200.0, "net_cash_usd_m": 100.0, "debt_basis": "tagged", "interest_cover": 10},
               "owner_cash_usd_m": {"strict": 500, "upkeep": 500}}
        s4.fx2_post(out, cf)
        self.assertEqual(out["Q4"]["debt_usd_m"], 1200.0)

    def test_d6_prepayments(self):
        cf = cf_with({"ContractWithCustomerLiabilityCurrent": [fact("2026-09-30", 300e6), fact("2025-09-30", 100e6)]})
        out = {"basis": "TTM to 2026-09-30", "Q4": {}, "owner_cash_usd_m": {"strict": 250.0, "upkeep": 250.0}}
        s4.fx2_post(out, cf)
        self.assertEqual(out["prepayments_d6"]["owner_cash_ex_prepayments_usd_m"], 50.0)

    def test_d16_convertible_in_zero_debt_list(self):
        self.assertIn("ConvertibleDebt", s4.DEBT_ALL)

    def test_d17_old_float(self):
        cf = {"facts": {"dei": {"EntityPublicFloat": {"units": {"USD": [{"end": "2023-06-30", "val": 1e9, "accn": "X"}]}}}}}
        r, why = s4.share_scale(cf, 1e8, 5e9, dt.date(2026, 11, 13))
        self.assertIsNone(r)

    def test_d5_software_added(self):
        cf = cf_with({"PaymentsToAcquirePropertyPlantAndEquipment": [fact("2025-12-31", 50, "2025-01-01", "K", "10-K")],
                      "PaymentsToDevelopSoftware": [fact("2025-12-31", 20, "2025-01-01", "K", "10-K")]})
        parts, a = s4.capex_pick4(cf, "2025-12-31")
        self.assertEqual((a["2025-12-31"]["val"], parts[-1]), (70, "PaymentsToDevelopSoftware"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
