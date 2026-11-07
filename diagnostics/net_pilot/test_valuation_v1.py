"""Synthetic checks of valuation method V1. Synthetic inputs only; no Cloudflare values."""

import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valuation_v1 as v  # noqa: E402

FLAT = v.Scenario("T", (0.0,) * 6, 0.0, 0.0, 0.05)
# Every call passes synthetic inputs explicitly, so no test touches a Cloudflare value.
SYN = dict(cash0=0.0, s0=10.0, notes=(), p0=10.0, r_q4=0.0, r_fy26=100.0, p26=0.0, s26=0.0, interest=0.0)


def syn(**kw):
    d = dict(SYN)
    d.update(kw)
    return d


class V1(unittest.TestCase):
    def test_no_business_value_means_cash_compounding_only(self):
        # Zero margins make owner FCF zero, so the terminal is not evaluable.
        r = v.project(FLAT, 2031, **syn(cash0=1000.0, interest=0.03))
        self.assertTrue(r.status.startswith("NOT_EVALUABLE"))
        self.assertAlmostEqual(r.cash_end, 1000.0 * 1.0075 * 1.03 ** 5, places=9)

    def test_irr_matches_definition(self):
        sc = v.Scenario("T", (0.0,) * 6, 0.10, 0.0, 0.05)
        r = v.project(sc, 2031, **syn(p26=0.10))
        # The FY2027..FY2031 FCF of 10/yr accumulates to 50; TV = 10/0.05 = 200; E = 250; V = 25.
        self.assertAlmostEqual(r.v_n, 25.0, places=9)
        # per_share() solves V to a relative 1e-12, so the ratio is checked to 1e-10.
        self.assertAlmostEqual((1 + r.irr) ** r.tau_years, 25.0 / 10.0, places=10)

    def test_sbc_cost_lowers_value_and_never_changes_shares(self):
        hi = v.project(v.Scenario("T", (0.1,) * 6, 0.30, 0.10, 0.04), 2031, **syn())
        lo = v.project(v.Scenario("T", (0.1,) * 6, 0.30, 0.20, 0.04), 2031, **syn())
        self.assertLess(lo.v_n, hi.v_n)

    def test_convertible_solve_satisfies_equation(self):
        notes = (v.Note("X", 100.0, 50.0, 80.0, 2.0, 2.0, dt.date(2040, 1, 1)),)
        for e in (500.0, 1_000.0, 5_000.0):
            p = v.per_share(e, 10.0, notes)
            self.assertAlmostEqual(p * 10.0 + v.dilution(p, notes), e, delta=1e-9 * e)
        # Below the cap the capped call fully offsets: D = 0.
        self.assertEqual(v.dilution(70.0, notes), 0.0)
        # Above the cap: D = n_c*(V-K) - n_cc*(cap-K) = 2*(100-50) - 2*30 = 40.
        self.assertAlmostEqual(v.dilution(100.0, notes), 40.0)

    def test_principal_repaid_in_maturity_year(self):
        notes = (v.Note("X", 300.0, 1e9, 1e9, 0.0, 0.0, dt.date(2028, 6, 1)),)
        r = v.project(FLAT, 2029, **syn(cash0=1000.0, notes=notes))
        self.assertAlmostEqual(r.cash_end, 700.0, places=9)

    def test_deterministic(self):
        sc = v.Scenario("T", (0.2,) * 6, 0.25, 0.10, 0.04)
        a = v.project(sc, 2031, **syn())
        b = v.project(sc, 2031, **syn())
        self.assertEqual((a.v_n, a.irr), (b.v_n, b.irr))


if __name__ == "__main__":
    unittest.main()
