"""VM-1 unit tests (synthetic metrics)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vm  # noqa: E402


def mk(sic=7372, revs=(100, 90, 80, 70, 60, 50), oc=(10, 9, 8, 7, 6, 5), ttm_rev=110e6, ttm_oc=11e6, rpo=None, debt=0, leases=0, assets=1e9, acq=None, ocf=None):
    yrs = []
    for i, (r, o) in enumerate(zip(revs, oc)):
        yrs.append({"end": f"{2025 - i}-12-31", "rev": r * 1e6, "oc": o * 1e6, "ocf": (ocf[i] if ocf else o + 5) * 1e6,
                    "ni": 1e6, "acq": (acq[i] if acq else 0) * 1e6, "dep": 1e6})
    return {"status": "ok", "sic": str(sic), "years": yrs, "ttm": {"rev": ttm_rev, "oc": ttm_oc, "ocf": 20e6, "sbc": 1e6, "div": 2e6},
            "mv": 1e9, "g_base": 0.05, "bal": {"rpo": rpo, "debt": debt, "leases": leases, "assets": assets, "equity": 1e8}, "eq_hist": [], "ppe": {}}


class Types(unittest.TestCase):
    def test_financials_by_sic(self):
        self.assertEqual(vm.classify(mk(sic=6022))[0], "BANK")
        self.assertEqual(vm.classify(mk(sic=6331))[0], "INSURER")
        self.assertEqual(vm.classify(mk(sic=6798))[0], "REIT")
        self.assertEqual(vm.classify(mk(sic=6211))[0], "OTHER_FINANCIAL")

    def test_utility_commodity(self):
        self.assertEqual(vm.classify(mk(sic=4911))[0], "UTILITY")
        self.assertEqual(vm.classify(mk(sic=1311))[0], "COMMODITY")

    def test_fast_grower(self):
        m = mk(revs=(200, 150, 110, 80, 60, 50), ttm_oc=5e6, ttm_rev=210e6)
        self.assertEqual(vm.classify(m)[0], "FAST_GROWER")

    def test_cyclical(self):
        self.assertEqual(vm.classify(mk(revs=(100, 120, 95, 100, 90, 80)))[0], "CYCLICAL")

    def test_default_and_acquirer(self):
        t, f = vm.classify(mk(acq=(10, 10, 10, 0, 0, 0), ocf=(15, 14, 13, 12, 11, 10)))
        self.assertEqual((t, f), ("DEFAULT", ["ACQUIRER"]))

    def test_pre_revenue_and_infra(self):
        self.assertEqual(vm.classify(mk(ttm_rev=20e6))[0], "PRE_REVENUE")
        self.assertEqual(vm.classify(mk(rpo=400e6, debt=300e6, leases=200e6, assets=1e9))[0], "CONTRACTED_INFRA")


class Estimates(unittest.TestCase):
    def test_projection_solves(self):
        m = mk()
        r = vm.projection_r(m, 0.3, 0.05, 0.0, 0.2, 1e9, 100e6)
        self.assertEqual(r["status"], "solved")
        self.assertTrue(-0.5 < r["r"] < 1.0)

    def test_bank_formula(self):
        m = mk(sic=6022)
        m["eq_hist"] = [{"end": "2025-12-31", "ni": 12, "equity": 100, "tangible": 100}, {"end": "2024-12-31", "ni": 12, "equity": 100, "tangible": 100},
                        {"end": "2023-12-31", "ni": 12, "equity": 100, "tangible": 100}]
        m["mv"] = 100
        e = vm.estimates(m, "BANK", [], None)
        self.assertAlmostEqual(e["est"]["r"], 0.12)  # P = TBV: return = ROTE

    def test_default_smoothing(self):
        e = vm.estimates(mk(), "DEFAULT", [], None)
        self.assertEqual(e["method"], "VM-D")
        self.assertAlmostEqual(e["oc_star"], 0.1 * 110e6)


if __name__ == "__main__":
    unittest.main(verbosity=1)
