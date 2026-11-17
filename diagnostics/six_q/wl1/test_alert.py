"""Unit tests for the daily alert's pure logic (no network, no private files, no notifications)."""
import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import alert  # noqa: E402

D0 = dt.date(2026, 1, 1)


def bars(closes):
    return [(D0 + dt.timedelta(days=i), c) for i, c in enumerate(closes)]


class T(unittest.TestCase):
    def test_completed_excludes_open_session(self):
        b = [(dt.date(2026, 11, 16), 1.0), (dt.date(2026, 11, 17), 2.0)]
        ny = alert.s1.NY
        self.assertEqual(len(alert.completed(b, dt.datetime(2026, 11, 17, 15, 0, tzinfo=ny))), 1)
        self.assertEqual(len(alert.completed(b, dt.datetime(2026, 11, 17, 16, 20, tzinfo=ny))), 2)

    def test_last_session_due(self):
        ny = alert.s1.NY
        self.assertEqual(alert.last_session_due(dt.datetime(2026, 11, 17, 10, 0, tzinfo=ny)), dt.date(2026, 11, 16))  # Tue before close -> Mon
        self.assertEqual(alert.last_session_due(dt.datetime(2026, 11, 16, 10, 0, tzinfo=ny)), dt.date(2026, 11, 13))  # Mon before close -> Fri
        self.assertEqual(alert.last_session_due(dt.datetime(2026, 11, 15, 12, 0, tzinfo=ny)), dt.date(2026, 11, 13))  # Sunday -> Fri

    def test_first_run_reports_what_is_already_true(self):
        w = [{"ticker": "AAA", "level": None}]
        a, st = alert.process(w, {"AAA": bars([100.0] * 10 + [65.0])}, {}, D0)
        self.assertEqual([(x["kind"], x["already"]) for x in a], [("drop", True)])
        self.assertFalse(st["AAA"]["armed"])

    def test_drop_fires_once_and_rearms(self):
        w = [{"ticker": "AAA", "level": None}]
        b = bars([100.0] * 10)
        _, st = alert.process(w, {"AAA": b}, {}, D0)  # first run: nothing true
        b = bars([100.0] * 10 + [69.0, 68.0, 90.0, 60.0])
        a, st = alert.process(w, {"AAA": b}, st, D0)  # catch-up over four sessions
        self.assertEqual([x["close"] for x in a], [69.0, 60.0])  # 68 is silent; 90 re-arms (within 15%); 60 fires again
        self.assertTrue(all(not x["already"] for x in a))

    def test_level_both_meanings_and_stale(self):
        today = dt.date(2026, 11, 17)
        w = [{"ticker": "PAS", "level": 50.0, "level_meaning": "price at or below which it would pass every gate", "level_basis": "pool price 60 on 2026-11-13, figures TTM to 2026-06-30"},
             {"ticker": "STP", "level": 50.0, "level_meaning": "price at or above which it stops passing every gate", "level_basis": "pool price 40 on 2026-11-13, figures TTM to 2026-09-30"}]
        _, st = alert.process(w, {"PAS": bars([60.0]), "STP": bars([40.0])}, {}, today)
        a, st = alert.process(w, {"PAS": bars([60.0, 49.0, 55.0, 48.0]), "STP": bars([40.0, 51.0])}, st, today)
        got = [(x["ticker"], x["close"], x["meaning"], x["stale"]) for x in a if x["kind"] == "level"]
        self.assertEqual(got, [("PAS", 49.0, "now passes every gate", True), ("PAS", 48.0, "now passes every gate", True),
                               ("STP", 51.0, "no longer passes every gate", False)])  # PAS figures 140 days old; re-armed at 55

    def test_summary_is_one_short_notification(self):
        a = [{"ticker": f"T{i}", "date": "2026-11-17", "kind": "drop", "close": 1.0, "high": 2.0, "below": -0.5, "already": False} for i in range(30)]
        title, msg, full = alert.summary(a)
        self.assertEqual(title, "Watchlist: 30 alerts")
        self.assertLessEqual(len(msg), 200)
        self.assertEqual(len(full.splitlines()), 30)

    def test_figures_age(self):
        self.assertEqual(alert.figures_age("pool price 1 on 2026-11-13, figures TTM to 2026-09-30", dt.date(2026, 11, 17)), 48)
        self.assertIsNone(alert.figures_age("pool price 1 on 2026-11-13, figures FY0 (fallback)", dt.date(2026, 11, 17)))

    def test_plain_words_and_popup_text(self):
        d = {"ticker": "ABC", "date": "2026-11-18", "kind": "drop", "close": 48.2, "high": 69.8, "below": 48.2 / 69.8 - 1, "already": False}
        lv = {"ticker": "XYZ", "date": "2026-11-18", "kind": "level", "close": 301.1, "level": 302.33, "meaning": "now passes every gate",
              "figures_age_days": 140, "stale": True, "already": True}
        self.assertEqual(alert.plain(d), "closed at $48.20 on 2026-11-18, 31% below its 52-week high of $69.80")
        self.assertIn("at or below its price level of $302.33: on its last figures it now passes every gate", alert.plain(lv))
        t = alert.dialog_text([d, lv] + [d] * 6, limit=5)
        self.assertTrue(t.startswith("ABC: down 31% from its 52-week high\nXYZ: now passes every gate (STALE figures) (already true)"))
        self.assertIn("+3 more", t)
        self.assertIn("stale", alert.next_step(lv))

    def test_page(self):
        d = {"ticker": "ABC", "date": "2026-11-18", "kind": "drop", "close": 48.2, "high": 69.8, "below": -0.31, "already": False}
        cat = {"ABC": {"name": "Abc Corp", "date": "2026-11-13", "verdict": "Not lopsided", "page": "https://claude.ai/artifact/x"}}
        h = alert.render([{"run": "2026-11-18T16:30:00-05:00", "alerts": [d]}], cat, dt.date(2026, 11, 18), "2026-11-18T16:30:00-05:00", 14)
        for want in ("Newest: 2026-11-18 16:30", "Abc Corp", "Latest verdict (2026-11-13): Not lopsided", "underwriting page",
                     "<code>underwrite ABC</code>", "cp(this,'underwrite ABC')", "14 names watched", "never buy"):
            self.assertIn(want, h)
        self.assertIn("No alerts yet.", alert.render([], {}, dt.date(2026, 11, 18)))


if __name__ == "__main__":
    unittest.main()
