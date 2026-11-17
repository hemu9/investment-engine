"""AL-1 unit tests on synthetic series: rolling high window, fire-once and re-arm, cooldowns, forward minimum, reach, buckets."""
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import al1  # noqa: E402


class Test(unittest.TestCase):
    def test_rolling_max_window(self):
        c = [10.0] + [5.0] * 300
        hi = al1.rolling_max(c, 252)
        self.assertEqual(hi[251], 10.0)  # day 0 still inside the 252-close window
        self.assertEqual(hi[252], 5.0)   # day 0 has left the window

    def test_r30_fires_once_and_rearms(self):
        c = [100.0] * 260 + [69.0] * 5 + [90.0] * 3 + [60.0] * 3
        f = al1.fires(c, "R30", first=252)
        self.assertEqual(f, [260, 268])  # fires at 69 (-31%), not again while low; re-arms at 90 (within 15%); fires again at 60

    def test_r30_no_rearm_without_recovery(self):
        c = [100.0] * 260 + [69.0] * 3 + [80.0] * 3 + [65.0] * 3
        self.assertEqual(al1.fires(c, "R30", first=252), [260])  # 80 is 20% below the high: not re-armed

    def test_first_day_respected(self):
        c = [100.0] * 5 + [50.0] * 300
        self.assertEqual(al1.fires(c, "R30", first=260), [])  # the 100s left the 252-close window before day 260
        self.assertEqual(al1.fires(c, "R30", first=252), [252])  # but at day 252 they are still inside it

    def test_w15_cooldown(self):
        c = [100.0] * 260 + [84.0] + [84.0] * 4 + [70.0] + [70.0] * 30 + [55.0]
        f = al1.fires(c, "W15", first=252)
        self.assertEqual(f[0], 260)
        self.assertTrue(all(b - a >= 20 for a, b in zip(f, f[1:])))

    def test_d10(self):
        c = [100.0] * 260 + [89.0, 80.0] + [80.0] * 25 + [70.0]
        f = al1.fires(c, "D10", first=252)
        self.assertEqual(f, [260, 287])  # 80 is within the 20-day cooldown; 70 (-12.5%) fires after it

    def test_fwd_min_ratio(self):
        c = [10.0, 8.0, 12.0, 6.0, 9.0]
        r = al1.fwd_min_ratio(c, win=2)
        self.assertAlmostEqual(r[0], 0.8)   # min(8, 12) / 10
        self.assertAlmostEqual(r[1], 0.75)  # min(12, 6) / 8
        self.assertIsNone(r[3])             # not enough later closes

    def test_reach_and_bucket(self):
        ratios = sorted([0.5, 0.7, 0.9, 1.1])
        self.assertAlmostEqual(al1.p_reach(ratios, 0.3), 0.5)  # ratios <= 0.7
        self.assertEqual(al1.bucket(0.1), "<25%")
        self.assertEqual(al1.bucket(0.6), "50-75%")
        self.assertEqual(al1.bucket(0.8), ">=75%")


if __name__ == "__main__":
    unittest.main()
