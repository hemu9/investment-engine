"""Unit tests for WL-1 helpers (no network, no private files)."""
import datetime as dt
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent.parent / "net_pilot")]
import sixq as s1  # noqa: E402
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
        self.assertNotIn("6-K", weekly.KEEP_FORMS)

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


if __name__ == "__main__":
    unittest.main()
