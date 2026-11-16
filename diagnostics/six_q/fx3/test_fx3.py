"""FX-3 acceptance tests F1, F3, F5-F8 (F2 and F4 are checked on WL-1's recomputed pool). No network."""
import datetime as dt
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
REPO = SQ.parent.parent
sys.path[:0] = [str(SQ / "uwb"), str(SQ / "wl1"), str(SQ / "eff1"), str(SQ / "vm"), str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402


class FX3(unittest.TestCase):
    def test_F1_despac_stops_before_more_fetching(self):
        import uwb
        c0 = f._count("sec")
        with self.assertRaises(uwb.Stop) as cm:
            uwb.gather("SHAZ", 2068385)  # submissions are stored and fresh: no request needed
        self.assertIn("D26", str(cm.exception))
        self.assertEqual(f._count("sec"), c0)

    def test_F3_label_for_no_owner_cash(self):
        import uwb
        self.assertEqual(uwb.verdict({"answer": False, "lopsided_on_price": False}, -10.0), "Can't be priced on today's cash.")
        self.assertEqual(uwb.verdict({"answer": True, "lopsided_on_price": True}, 10.0), "Yes, on these numbers.")
        cat = json.loads((SQ / "catalog" / "catalog.json").read_text())["latest_by_company"]
        for t in ("GOOGL", "TTAN"):
            self.assertEqual(cat[t]["verdict"], "Can't be priced on today's cash", t)
        self.assertEqual(cat["GDDY"]["verdict"], "Yes: lopsided and survives stress")

    def test_F5_one_count(self):
        man = Path.home() / "investment-engine-private" / "manifest.json"
        priv = json.loads(man.read_text()) if man.exists() else []
        tracked = sum(1 for e in s1.manifest() if e["source"] == "sec")
        self.assertEqual(f._count("sec"), tracked + sum(1 for e in priv if e["source"] == "sec"))
        import weekly
        import bulk
        self.assertEqual(weekly.count("sec"), f._count("sec"))
        self.assertEqual(bulk.sec_used(), f._count("sec"))

    def test_F6_six_k_kept(self):
        import weekly
        m = weekly.LINE.match("6-K              TAIWAN SEMICONDUCTOR MANUFACTURING CO LTD                     1046179     20261110    edgar/data/1046179/x.txt")
        self.assertIsNotNone(m)
        self.assertIn(m.group(1), weekly.KEEP_FORMS)

    def test_F7_revenue_break(self):
        import vm
        def fct(start, end, val):
            return {"start": start, "end": end, "val": val, "filed": end[:4] + "-12-31", "form": "10-K", "fy": int(end[:4]), "fp": "FY", "accn": "a" + end}
        g = {"Revenues": {"units": {"USD": [fct(f"{y}-01-01", f"{y}-12-31", 1.6e9) for y in range(2012, 2017)]}},
             "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [fct(f"{y}-01-01", f"{y}-12-31", 9e9) for y in range(2017, 2022)]}}}
        m = vm.metrics({"facts": {"us-gaap": g}}, dt.date(2022, 6, 1), "2000", None, 1.0, s1.base_rates())
        kept = [y["end"] for y in m["years"] if y["end"]]
        self.assertEqual(min(kept), "2017-12-31")
        self.assertEqual(m["revenue_break"]["older"], "2016-12-31")

    def test_F8_prenote_annual_basis(self):
        """Refined during build: no stored run gives a clean positive case. JBL (cyclical, through-cycle mean) and INTU
        (capitalised software tagged only annually) must both stop with their reason and write nothing; NVDA (12-month basis) still works."""
        out = HERE / "_prenote_test.md"
        r = subprocess.run([sys.executable, "-I", "-B", str(SQ / "wl1" / "prenote.py"), "JBL", "--out", str(out)], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("through-cycle", r.stdout + r.stderr)
        self.assertFalse(out.exists())
        try:
            r = subprocess.run([sys.executable, "-I", "-B", str(SQ / "wl1" / "prenote.py"), "NVDA", "--out", str(out)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("$112.1B", out.read_text())
        finally:
            out.unlink(missing_ok=True)
        r = subprocess.run([sys.executable, "-I", "-B", str(SQ / "wl1" / "prenote.py"), "INTU", "--out", str(out)], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no quarterly figures", r.stdout + r.stderr)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
