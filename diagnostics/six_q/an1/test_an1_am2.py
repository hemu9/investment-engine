"""AN1-AM-2: latest figure across concepts (synthetic data)."""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "uw1"), str(HERE.parent / "cand")]
import an1  # noqa: E402


def q(start, end, val, filed):
    return {"start": start, "end": end, "val": val, "filed": filed}


# As NVIDIA: the first revenue concept in AN-1's list stops in January 2020; current revenue is tagged under 'Revenues'.
G = {"RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [q("2019-10-28", "2020-01-26", 3.1, "2020-02-20"), q("2018-10-29", "2019-01-27", 2.2, "2019-02-20")]}},
     "Revenues": {"units": {"USD": [q("2026-04-27", "2026-07-26", 96.2, "2026-08-26"),
                                                                             q("2025-04-28", "2025-07-27", 46.7, "2025-08-27")]}},
     "InventoryNet": {"units": {"USD": [{"end": "2011-05-31", "val": 1, "filed": "2011-07-01"}, {"end": "2010-05-31", "val": 1, "filed": "2010-07-01"}]}},
     "InventoryGross": {"units": {"USD": [{"end": "2026-07-26", "val": 9, "filed": "2026-08-26"}, {"end": "2025-07-27", "val": 4, "filed": "2025-08-27"}]}}}


class AM2(unittest.TestCase):
    def test_revenue_takes_latest_quarter(self):
        self.assertEqual(an1.quarter_rev_first(G)["end"], "2020-01-26")  # the frozen fault (review 4 C1)
        self.assertEqual(an1.quarter_rev(G)["end"], "2026-07-26")

    def test_balance_takes_latest_concept(self):
        self.assertEqual(an1.latest_instant_first(G, ["InventoryNet", "InventoryGross"])["end"], "2011-05-31")
        self.assertEqual(an1.latest_instant(G, ["InventoryNet", "InventoryGross"])["end"], "2026-07-26")


if __name__ == "__main__":
    unittest.main(verbosity=1)
