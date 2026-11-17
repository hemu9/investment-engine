"""Unit tests for WL-1 helpers (no network, no private files)."""
import datetime as dt
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import prenote  # noqa: E402
import weekly  # noqa: E402
import wl1  # noqa: E402


class T(unittest.TestCase):
    def test_index_line(self):
        ln = "10-Q             NRG ENERGY, INC.                                              1013871     20261109    edgar/data/1013871/0001013871-26-000025.txt"
        m = weekly.LINE.match(ln)
        self.assertEqual((m.group(1), int(m.group(3)), m.group(4)), ("10-Q", 1013871, "20261109"))
        m2 = weekly.LINE.match("SC 13D/A          SOME CO  INC                                                  12345       20261109    edgar/data/12345/x.txt")
        self.assertEqual(m2.group(1), "SC 13D/A")
        self.assertNotIn("SC 13D/A", weekly.KEEP_FORMS)
        self.assertIn("6-K", weekly.KEEP_FORMS)  # FX-3: foreign filers' results are reported (was excluded before FX-3)

    def test_next_results(self):
        sub = {"filings": {"recent": {"form": ["8-K", "8-K", "8-K"], "items": ["2.02,9.01", "5.02", "2.02"],
                                       "filingDate": ["2025-11-19", "2025-12-01", "2025-08-20"]}}}
        self.assertEqual(weekly.next_results(sub, dt.date(2026, 11, 15)), dt.date(2026, 11, 18))
        self.assertIsNone(weekly.next_results(sub, dt.date(2026, 12, 15)))

    def test_thresholds_match_solver(self):
        oc, mv = 1e9, 12e9
        thr = s1.pv(oc, wl1.BEAR_G, 0.0, wl1.BEAR_Y)
        self.assertGreater(s1.solve_r(oc, thr * 0.999, wl1.BEAR_G, wl1.BEAR_Y)[0], 0)
        self.assertLess(s1.solve_r(oc, thr * 1.001, wl1.BEAR_G, wl1.BEAR_Y)[0], 0)
        b = s1.pv(oc, 0.08, wl1.BULL_HURDLE, wl1.BULL_Y)
        self.assertAlmostEqual(s1.solve_r(oc, b, 0.08, wl1.BULL_Y)[0], 0.15, places=6)
        self.assertGreater(mv, 0)

    def test_check_row4_and_confirmed_date(self):
        """Offline: a confirmed date fires an ACTION naming the note; an ended curiosity slot fires an ACTION."""
        import contextlib
        import io
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            P = Path(d)
            (P / "holdings_2026-01-01.txt").write_text("NVDA    1    $100.00\n")
            (P / "watchlist.json").write_text(json.dumps({"built": "2026-11-16", "watchlist": [
                {"row": 4, "ticker": "NVDA", "cik": 1045810, "question": "Q?", "ends": "2026-12-31", "level": None,
                 "level_meaning": "no price level"}], "large_holdings_outside_framework": []}))
            (P / "results_dates.json").write_text(json.dumps({"NVDA": {"date": "2026-11-17", "source": "company"}}))
            saved = (weekly.PRIV, weekly.PMAN, weekly.filings, weekly.price, weekly.submissions, weekly.today)
            try:
                weekly.PRIV, weekly.PMAN = P, P / "manifest.json"
                weekly.filings = lambda days, ciks: ([], [])
                weekly.price = lambda t: ("2026-11-13 16:00 New York", 100.0)
                weekly.submissions = lambda cik, max_age_days=30: None
                for day, want in ((dt.date(2026, 11, 16), "results confirmed 2026-11-17"), (dt.date(2027, 1, 4), "curiosity slot ended")):
                    weekly.today = lambda day=day: day
                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        weekly.check()
                    self.assertIn(want, buf.getvalue())
            finally:
                weekly.PRIV, weekly.PMAN, weekly.filings, weekly.price, weekly.submissions, weekly.today = saved


    def test_prenote_reach(self):  # owner-approved 2026-11-17: wording only, no gate changes
        self.assertEqual(prenote.reach(112.1e9, 46.7e9)[0], "out of reach")  # NVDA's 2026-11-17 bar: 2.4x its best quarter
        self.assertEqual(prenote.reach(93.4e9, 46.7e9)[0], "above")  # exactly 2x is not yet out of reach
        self.assertEqual(prenote.reach(50e9, 46.7e9)[0], "above")
        self.assertEqual(prenote.reach(46.7e9, 46.7e9)[0], "within")
        self.assertEqual(prenote.reach(-1e9, 46.7e9)[0], "met")
        self.assertEqual(prenote.reach(1e9, -2e9)[0], "above")  # never "out of reach" against a negative record
        self.assertIn("2.4×", prenote.reach(112.1e9, 46.7e9)[1])


if __name__ == "__main__":
    unittest.main()
