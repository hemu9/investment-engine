"""SB-1 unit tests on synthetic data (plan §4.1): no close after T, stale-data guard, thirds, group rules, drawdown, divisions."""
import datetime as dt
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import sb1  # noqa: E402

T = dt.date(2019, 11, 8)


def chart(points):
    return {"rows": [(d, p, p) for d, p in points], "splits": []}


def daily(start, end, f):
    out, d = [], start
    while d <= end:
        out.append((d, f(d)))
        d += dt.timedelta(days=1)
    return out


class Test(unittest.TestCase):
    def test_trailing_ignores_closes_after_T(self):
        base = daily(T - dt.timedelta(days=400), T, lambda d: 100.0 if d < T else 80.0)
        after = [(T + dt.timedelta(days=i), 500.0) for i in range(1, 30)]
        self.assertAlmostEqual(sb1.trailing(chart(base), T), -0.2)
        self.assertAlmostEqual(sb1.trailing(chart(base + after), T), -0.2)

    def test_trailing_stale_ends(self):
        late_start = daily(T - dt.timedelta(days=300), T, lambda d: 100.0)
        self.assertIsNone(sb1.trailing(chart(late_start), T))  # no close near T - 365
        stale_end = daily(T - dt.timedelta(days=400), T - dt.timedelta(days=30), lambda d: 100.0)
        self.assertIsNone(sb1.trailing(chart(stale_end), T))  # last close 30 days before T

    def test_drawdown_window(self):
        pts = daily(T - dt.timedelta(days=400), T, lambda d: 200.0 if d == T - dt.timedelta(days=100) else 100.0)
        self.assertAlmostEqual(sb1.drawdown(chart(pts), T), -0.5)
        pts = daily(T - dt.timedelta(days=400), T, lambda d: 200.0 if d == T - dt.timedelta(days=380) else 100.0)
        self.assertAlmostEqual(sb1.drawdown(chart(pts), T), 0.0)  # the high is outside the 52-week window

    def test_thirds(self):
        f = sb1.thirds({i: float(i) for i in range(9)})
        self.assertEqual([f[i] for i in range(9)], ["out"] * 3 + ["mid"] * 3 + ["in"] * 3)
        f = sb1.thirds({i: float(i) for i in range(10)})
        self.assertEqual(sum(v == "out" for v in f.values()), 4)  # i < 10/3
        self.assertEqual(sum(v == "in" for v in f.values()), 3)  # i >= 20/3

    def test_groups(self):
        self.assertEqual(sb1.groups("Strong", "out"), "H1")
        self.assertEqual(sb1.groups("Strong", "in"), "H2")
        self.assertEqual(sb1.groups("Strong", "mid"), "H2m")
        self.assertEqual(sb1.groups("Weak", "out"), "H3")
        self.assertIsNone(sb1.groups("Middle", "out"))
        self.assertIsNone(sb1.groups("Weak", "in"))

    def test_divisions_pool_small(self):
        vals = {i: float(i) for i in range(20)}
        div = {i: ("D" if i < 15 else "I") for i in range(20)}
        f = sb1.thirds_by_division(vals, div)
        self.assertEqual(f[0], "out")
        self.assertEqual(f[14], "in")
        self.assertEqual([f[i] for i in range(15, 20)], ["out", "out", "mid", "mid", "in"])  # pooled "small" group of 5


if __name__ == "__main__":
    unittest.main()
