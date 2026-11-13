"""UW-B unit tests (synthetic data)."""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "cand")]
import uwb  # noqa: E402
import recheck_survivors as rc  # noqa: E402


class Exhibit(unittest.TestCase):
    def test_named_ex991(self):
        self.assertEqual(uwb.choose_exhibit(["a8k.htm", "ex991.htm", "ex992.htm", "R1.htm"], "a8k.htm"), "ex991.htm")

    def test_only_other_htm(self):
        names = ["0001-index.html", "confidentialfiscalq32026ea.htm", "kvyo-20261104.htm", "R1.htm"]
        self.assertEqual(uwb.choose_exhibit(names, "kvyo-20261104.htm"), "confidentialfiscalq32026ea.htm")

    def test_ambiguous(self):
        self.assertIsNone(uwb.choose_exhibit(["p.htm", "a.htm", "b.htm"], "p.htm"))


class Sentences(unittest.TestCase):
    def test_needs_money_or_percent(self):
        tx = ("We provide a B2C CRM platform for customers of all kinds around the world today. "
              "Revenue was $387.2 million, up 25% year-over-year, as customers grew. "
              "Revenue | 387,207 | 310,880 | table row with customers and digits 1 2 3.")
        self.assertEqual(uwb.release_sentences(tx), ["Revenue was $387.2 million, up 25% year-over-year, as customers grew."])


class Buybacks(unittest.TestCase):
    def test_stale_ttm_falls_back_to_ytd(self):
        g = {"PaymentsForRepurchaseOfCommonStock": {"units": {"USD": [
            {"start": "2023-01-01", "end": "2023-12-31", "val": 0, "filed": "2024-02-01"},
            {"start": "2026-01-01", "end": "2026-09-30", "val": 484433000, "filed": "2026-11-04"}]}}}
        b = uwb.buybacks_window(g, rc, "2025-12-31", "2026-09-30")
        self.assertEqual((b["usd_m"], b["basis"][:12]), (484.4, "year to date"))

    def test_not_determinable(self):
        self.assertIsNone(uwb.buybacks_window({}, rc, "2025-12-31", "2026-09-30")["usd_m"])


class Verdict(unittest.TestCase):
    def test_words(self):
        self.assertEqual(uwb.verdict({"answer": False, "lopsided_on_price": False}), "No, not at this price.")
        self.assertEqual(uwb.verdict({"answer": False, "lopsided_on_price": True}), "Lopsided on price, but it fails the stress test.")
        self.assertEqual(uwb.verdict({"answer": True, "lopsided_on_price": True}), "Yes, on these numbers.")


if __name__ == "__main__":
    unittest.main(verbosity=1)
