"""Synthetic checks of SQ-3's fixes. Synthetic inputs only."""

import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixq3 as s  # noqa: E402


def f(val, end, start=None, accn="A", form="10-K", filed="2026-02-01"):
    x = {"val": val, "end": end, "accn": accn, "form": form, "filed": filed}
    if start:
        x["start"] = start
    return x


class Splits(unittest.TestCase):
    CF = {"facts": {"us-gaap": {"StockholdersEquityNoteStockSplitConversionRatio1": {"units": {"pure": [
        f(4, "2021-06-03"), f(4, "2021-07-19"), f(10, "2024-05-31"), f(10, "2024-06-30")]}}}}}

    def test_events_cluster_to_latest_end(self):
        self.assertEqual(s.split_events(self.CF), [("2021-07-19", 4), ("2024-06-30", 10)])

    def test_factor_by_filing_date(self):
        ev = s.split_events(self.CF)
        self.assertEqual(s.adj_factor("2021-02-26", ev), 40)
        self.assertEqual(s.adj_factor("2024-02-21", ev), 10)
        self.assertEqual(s.adj_factor("2025-02-26", ev), 1)


class AsLastReported(unittest.TestCase):
    def test_restated_value_wins(self):
        cf = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [
            f(100, "2022-12-31", "2022-01-01", accn="K22", filed="2023-02-01"),
            f(90, "2022-12-31", "2022-01-01", accn="K24", filed="2025-02-01")]}}}}}
        self.assertEqual(s.annual_last(cf, "Revenues")["2022-12-31"]["val"], 90)


class Capex(unittest.TestCase):
    def test_parts_are_summed_with_the_same_parts_everywhere(self):
        cf = {"facts": {"us-gaap": {
            "PaymentsToAcquirePropertyPlantAndEquipment": {"units": {"USD": [f(2, "2025-12-31", "2025-01-01"), f(1, "2024-12-31", "2024-01-01")]}},
            "PaymentsToAcquireOtherProductiveAssets": {"units": {"USD": [f(300, "2025-12-31", "2025-01-01")]}}}}}
        parts, ann = s.capex_pick(cf, "2025-12-31")
        self.assertEqual(len(parts), 2)
        self.assertEqual(ann["2025-12-31"]["val"], 302)
        self.assertNotIn("2024-12-31", ann)  # a period missing a part is missing, not understated


class Cyclical(unittest.TestCase):
    def test_fall_and_recovery(self):
        self.assertTrue(s.cyclical([133, 37, 25, 15.5, 31, 28])[0])  # newest first: fell 50% then regained

    def test_growth_and_margin_improver_not_cyclical(self):
        self.assertFalse(s.cyclical([120, 110, 100, 91, 83, 75])[0])

    def test_fall_without_recovery_not_cyclical(self):
        self.assertFalse(s.cyclical([80, 82, 85, 100, 98, 95])[0])


class Price(unittest.TestCase):
    def chart(self):
        ts = [int(dt.datetime(2026, 11, day, 14, 30, tzinfo=dt.timezone.utc).timestamp()) for day in (9, 10)]
        return {"chart": {"result": [{"timestamp": ts, "indicators": {"quote": [{"close": [100.0, 95.0]}]}}]}}

    def test_today_counts_only_after_1630_new_york(self):
        early = dt.datetime(2026, 11, 10, 21, 0, tzinfo=dt.timezone.utc)   # 16:00 New York
        late = dt.datetime(2026, 11, 10, 21, 35, tzinfo=dt.timezone.utc)   # 16:35 New York
        self.assertEqual(s.completed_close(self.chart(), early), ("2026-11-09", 100.0))
        self.assertEqual(s.completed_close(self.chart(), late), ("2026-11-10", 95.0))


class Labels(unittest.TestCase):
    def test_plain_labels(self):
        self.assertEqual(s.q1_label(0.30), "Price needs common growth")
        self.assertEqual(s.q1_label(0.004), "Price needs exceptional growth")
        self.assertEqual(s.q6_label(0.08), "Index-like if it does well")


if __name__ == "__main__":
    unittest.main()
