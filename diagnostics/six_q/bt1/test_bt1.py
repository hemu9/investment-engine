"""BT-1 plan §6.2: point-in-time filter tests (synthetic data)."""

import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bt1  # noqa: E402


class PIT(unittest.TestCase):
    def test_no_fact_filed_after_t(self):
        cf = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [
            {"start": "2016-01-01", "end": "2016-12-31", "val": 100, "accn": "A", "form": "10-K", "filed": "2017-02-20"},
            {"start": "2016-01-01", "end": "2016-12-31", "val": 90, "accn": "B", "form": "10-K", "filed": "2018-02-20"},
            {"start": "2017-01-01", "end": "2017-12-31", "val": 120, "accn": "B", "form": "10-K", "filed": "2018-02-20"}]}}},
            "dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": [{"end": "2018-02-01", "val": 5, "accn": "B", "form": "10-K", "filed": "2018-02-20"}]}}}}}
        p = bt1.pit_cf(cf, dt.date(2017, 11, 10))
        vals = [x for xs in p["facts"]["us-gaap"]["Revenues"]["units"].values() for x in xs]
        self.assertEqual([x["val"] for x in vals], [100])
        self.assertNotIn("EntityCommonStockSharesOutstanding", p["facts"]["dei"])

    def test_rebuilt_sub_report_date_ignores_cover_dates(self):
        cf = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [
            {"start": "2016-01-01", "end": "2016-12-31", "val": 1, "accn": "A", "form": "10-K", "filed": "2017-02-20"}]}}},
            "dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": [{"end": "2017-02-10", "val": 5, "accn": "A", "form": "10-K", "filed": "2017-02-20"}]}}}}}
        s = bt1.rebuilt_sub(cf, {"name": "X", "sic": "3571"})
        self.assertEqual(s["filings"]["recent"]["reportDate"], ["2016-12-31"])
        self.assertEqual(s["filings"]["recent"]["form"], ["10-K"])


class TickerRule(unittest.TestCase):  # BT1-AM-3
    def test_preferreds_and_notes(self):
        for name in ("DBA Sempra 5.750% Junior Subord", "CHS Inc - 8%  Cumulative Redeem", "EIDP, Inc. Preferred Stock $4.5",
                     "Assurant, Inc. 5.25% Subordinat", "Tennessee Valley Authority PARRS A 2029", "Qwest Corporation 6.500% Senior Notes due 2051"):
            self.assertTrue(bt1.not_common(name, 2), name)

    def test_common_shares_kept(self):
        for name in ("Abbott Laboratories", "DBA Sempra Sempra", "Arch Capital Group Ltd.", "NGL ENERGY PARTNERS LP"):
            self.assertFalse(bt1.not_common(name, 2), name)

    def test_depositary_units_only_when_other_ticker(self):
        self.assertFalse(bt1.not_common("Icahn Enterprises L.P. - Deposi", 1))
        self.assertTrue(bt1.not_common("Arch Capital Group Ltd. - Depos", 3))


if __name__ == "__main__":
    unittest.main(verbosity=1)
