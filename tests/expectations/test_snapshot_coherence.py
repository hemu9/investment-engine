"""S0b-2: `ReverseDCFEngine` resolves its fundamentals as ONE coherent
accounting-period snapshot (quality-first allocation RFC, owner decision
D13, priorities 2-3).

On `master` each fundamental (revenue, net debt, diluted shares) was
resolved independently as "latest as of T". Nothing compared their
period-ends, so a decade-old `NET_DEBT` could be combined with current
revenue and shares and reported as `SOLVED`. That is exactly what Live
Expectations Experiment #001 found for both of its two "solved" companies
(unmerged doc, commit `4ba729f`).

The rule now enforced:

- **Anchor.** The snapshot period is the latest reported period-end among
  the repository-resolved duration inputs (revenue, diluted shares),
  under the query's RESEARCH_AS_OF visibility.
- **Exact equality.** Every repository-resolved fundamental must have an
  observation dated to exactly that period-end. Exact equality is a
  structural GAAP fact: an annual filing's income statement, balance
  sheet and diluted weighted-average shares share one period-end. It is
  not a tolerance.
- **No fallback.** If the latest period lacks an input, the evaluation is
  `INSUFFICIENT_EVIDENCE`. It never falls back to an older "complete"
  period, which would re-create the staleness defect.
- **Newer balance sheets do not invalidate the snapshot.** A later
  quarter-end `NET_DEBT` does not invalidate a coherent annual snapshot;
  the snapshot uses the balance sheet at its own period-end.
- **Overrides** stay exempt, as before.

All values are synthetic and are not market evidence.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import GapStatus, ReverseDCFAssumptions, TargetVariable
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc

CO, SEC = "COHERENT-CO", "COHERENT-SEC"


def _assumptions(**overrides) -> ReverseDCFAssumptions:
    values = dict(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
        forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
    )
    values.update(overrides)
    return ReverseDCFAssumptions(**values)


def _fundamental(bundle, obs_id, metric_id, value, period_end, filed):
    add_metric(bundle, obs_id, metric_id, CO, value, effective_at=period_end, publicly_available_at=filed)


def _price(bundle, day: dt.date = dt.date(2026, 9, 25), value: float = 30.0):
    add_price(bundle, f"PRICE-{day.isoformat()}", SEC, day, value,
              publicly_available_at=dt.datetime(day.year, day.month, day.day, 21, tzinfo=dt.timezone.utc))


def _evaluate(bundle, as_of=utc(2026, 9, 26), **overrides):
    return bundle["engine"].evaluate(company_id=CO, security_id=SEC, as_of=as_of, assumptions=_assumptions(**overrides))


class StaleInputTests(unittest.TestCase):
    def test_stale_net_debt_with_current_revenue_and_shares_is_refused_not_solved(self) -> None:
        # The live experiment's OPTT/CNVS pattern: 2026 revenue and shares, 2013 net debt.
        bundle = new_engine_bundle()
        _fundamental(bundle, "REV-FY26", "REVENUE", 1000.0, utc(2026, 4, 30), utc(2026, 7, 15))
        _fundamental(bundle, "SH-FY26", "DILUTED_SHARES_OUTSTANDING", 100.0, utc(2026, 4, 30), utc(2026, 7, 15))
        _fundamental(bundle, "ND-FY13", "NET_DEBT", -8.0, utc(2013, 1, 31), utc(2013, 4, 15))
        _price(bundle)

        gap = _evaluate(bundle)

        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)
        self.assertIn("2026-04-30", gap.uncertainty.notes)
        self.assertIn("2013-01-31", gap.uncertainty.notes)
        # Evidence is preserved for the blocked evaluation, including the stale input itself.
        self.assertEqual(set(gap.evidence), {"REV-FY26", "SH-FY26", "ND-FY13", "PRICE-2026-09-25"})

    def test_stale_revenue_from_an_abandoned_concept_with_current_shares_is_refused(self) -> None:
        # The SMG pattern: the only visible REVENUE is years old; shares and net debt are current.
        bundle = new_engine_bundle()
        _fundamental(bundle, "REV-FY15", "REVENUE", 900.0, utc(2015, 9, 30), utc(2015, 11, 25))
        _fundamental(bundle, "SH-FY25", "DILUTED_SHARES_OUTSTANDING", 57.0, utc(2025, 9, 30), utc(2025, 11, 25))
        _fundamental(bundle, "ND-FY25", "NET_DEBT", 2000.0, utc(2025, 9, 30), utc(2025, 11, 25))
        _price(bundle)

        gap = _evaluate(bundle)

        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIn("2025-09-30", gap.uncertainty.notes)
        self.assertIn("2015-09-30", gap.uncertainty.notes)

    def test_stale_diluted_shares_with_current_revenue_and_net_debt_is_refused(self) -> None:
        bundle = new_engine_bundle()
        _fundamental(bundle, "REV-FY25", "REVENUE", 1000.0, utc(2025, 12, 31), utc(2026, 2, 20))
        _fundamental(bundle, "SH-FY19", "DILUTED_SHARES_OUTSTANDING", 100.0, utc(2019, 12, 31), utc(2020, 2, 20))
        _fundamental(bundle, "ND-FY25", "NET_DEBT", 50.0, utc(2025, 12, 31), utc(2026, 2, 20))
        _price(bundle)

        gap = _evaluate(bundle)

        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIn("2019-12-31", gap.uncertainty.notes)

    def test_no_fallback_to_an_older_complete_snapshot(self) -> None:
        # FY2024 is complete; FY2025 lacks net debt. The engine must not silently use FY2024.
        bundle = new_engine_bundle()
        for year, filed in ((2024, utc(2025, 2, 20)), (2025, utc(2026, 2, 20))):
            _fundamental(bundle, f"REV-{year}", "REVENUE", 1000.0 + year, utc(year, 12, 31), filed)
            _fundamental(bundle, f"SH-{year}", "DILUTED_SHARES_OUTSTANDING", 100.0, utc(year, 12, 31), filed)
        _fundamental(bundle, "ND-2024", "NET_DEBT", 50.0, utc(2024, 12, 31), utc(2025, 2, 20))
        _price(bundle)

        gap = _evaluate(bundle)

        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)
        self.assertNotIn("REV-2024", gap.evidence)


class CoherentSnapshotTests(unittest.TestCase):
    def test_a_coherent_annual_snapshot_solves_even_when_newer_quarterly_net_debt_exists(self) -> None:
        bundle = new_engine_bundle()
        _fundamental(bundle, "REV-FY25", "REVENUE", 1000.0, utc(2025, 12, 31), utc(2026, 2, 20))
        _fundamental(bundle, "SH-FY25", "DILUTED_SHARES_OUTSTANDING", 100.0, utc(2025, 12, 31), utc(2026, 2, 20))
        _fundamental(bundle, "ND-FY25", "NET_DEBT", 50.0, utc(2025, 12, 31), utc(2026, 2, 20))
        _fundamental(bundle, "ND-Q2-26", "NET_DEBT", 5000.0, utc(2026, 6, 30), utc(2026, 8, 5))
        _price(bundle)

        gap = _evaluate(bundle)

        self.assertIs(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.fundamentals_effective_at, utc(2025, 12, 31))
        self.assertIn("ND-FY25", gap.evidence)
        self.assertNotIn("ND-Q2-26", gap.evidence)
        self.assertEqual(gap.assumptions["net_debt"], 50.0)

    def test_newer_interim_periods_do_not_move_the_annual_anchor_and_freshness_is_reported_separately(self) -> None:
        # Accounting period vs data freshness: a 10-Q's quarterly revenue and quarterly
        # weighted-average shares are newer than the annual snapshot, but they are different
        # metrics (period kinds). The annual model keeps its coherent FY snapshot, and the
        # snapshot's AGE is disclosed through valuation_date_gap_days rather than refused.
        bundle = new_engine_bundle()
        _fundamental(bundle, "REV-FY25", "REVENUE", 1000.0, utc(2025, 12, 31), utc(2026, 2, 20))
        _fundamental(bundle, "SH-FY25", "DILUTED_SHARES_OUTSTANDING", 100.0, utc(2025, 12, 31), utc(2026, 2, 20))
        _fundamental(bundle, "ND-FY25", "NET_DEBT", 50.0, utc(2025, 12, 31), utc(2026, 2, 20))
        _fundamental(bundle, "REVQ-Q2-26", "REVENUE_QUARTERLY", 270.0, utc(2026, 6, 30), utc(2026, 8, 5))
        _fundamental(bundle, "SHQ-Q2-26", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", 98.0, utc(2026, 6, 30), utc(2026, 8, 5))
        _price(bundle)

        gap = _evaluate(bundle)

        self.assertIs(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.fundamentals_effective_at, utc(2025, 12, 31))
        self.assertEqual(gap.valuation_date_gap_days, (dt.datetime(2026, 9, 25, tzinfo=dt.timezone.utc) - utc(2025, 12, 31)).days)
        self.assertFalse({"REVQ-Q2-26", "SHQ-Q2-26"} & set(gap.evidence))

    def test_the_snapshot_anchor_follows_point_in_time_visibility(self) -> None:
        bundle = new_engine_bundle()
        for year, filed in ((2024, utc(2025, 2, 20)), (2025, utc(2026, 2, 20))):
            _fundamental(bundle, f"REV-{year}", "REVENUE", 1000.0, utc(year, 12, 31), filed)
            _fundamental(bundle, f"SH-{year}", "DILUTED_SHARES_OUTSTANDING", 100.0, utc(year, 12, 31), filed)
            _fundamental(bundle, f"ND-{year}", "NET_DEBT", 50.0, utc(year, 12, 31), filed)
        _price(bundle, dt.date(2026, 1, 15))
        _price(bundle, dt.date(2026, 9, 25))

        before = _evaluate(bundle, as_of=utc(2026, 1, 16))
        after = _evaluate(bundle, as_of=utc(2026, 9, 26))

        self.assertEqual(before.fundamentals_effective_at, utc(2024, 12, 31))
        self.assertTrue({"REV-2024", "SH-2024", "ND-2024"} <= set(before.evidence))
        self.assertEqual(after.fundamentals_effective_at, utc(2025, 12, 31))
        self.assertTrue({"REV-2025", "SH-2025", "ND-2025"} <= set(after.evidence))

    def test_a_conflict_at_the_snapshot_period_is_still_conflicting_evidence(self) -> None:
        bundle = new_engine_bundle()
        _fundamental(bundle, "REV-FY25", "REVENUE", 1000.0, utc(2025, 12, 31), utc(2026, 2, 20))
        _fundamental(bundle, "SH-FY25", "DILUTED_SHARES_OUTSTANDING", 100.0, utc(2025, 12, 31), utc(2026, 2, 20))
        _fundamental(bundle, "ND-FY25-A", "NET_DEBT", 50.0, utc(2025, 12, 31), utc(2026, 2, 20))
        _fundamental(bundle, "ND-FY25-B", "NET_DEBT", 75.0, utc(2025, 12, 31), utc(2026, 2, 21))
        _price(bundle)

        gap = _evaluate(bundle)

        self.assertIs(gap.gap_status, GapStatus.CONFLICTING_EVIDENCE)
        self.assertTrue({"ND-FY25-A", "ND-FY25-B"} <= set(gap.evidence))


class OverrideTests(unittest.TestCase):
    def test_an_overridden_input_is_exempt_from_the_coherence_rule(self) -> None:
        bundle = new_engine_bundle()
        _fundamental(bundle, "REV-FY26", "REVENUE", 1000.0, utc(2026, 4, 30), utc(2026, 7, 15))
        _fundamental(bundle, "SH-FY26", "DILUTED_SHARES_OUTSTANDING", 100.0, utc(2026, 4, 30), utc(2026, 7, 15))
        _fundamental(bundle, "ND-FY13", "NET_DEBT", -8.0, utc(2013, 1, 31), utc(2013, 4, 15))
        _price(bundle)

        gap = _evaluate(bundle, net_debt_override=0.0)

        self.assertIs(gap.gap_status, GapStatus.SOLVED)
        self.assertNotIn("ND-FY13", gap.evidence)
        self.assertEqual(gap.fundamentals_effective_at, utc(2026, 4, 30))

    def test_overrides_do_not_excuse_incoherence_between_the_remaining_inputs(self) -> None:
        bundle = new_engine_bundle()
        _fundamental(bundle, "REV-FY15", "REVENUE", 900.0, utc(2015, 9, 30), utc(2015, 11, 25))
        _fundamental(bundle, "SH-FY25", "DILUTED_SHARES_OUTSTANDING", 57.0, utc(2025, 9, 30), utc(2025, 11, 25))
        _price(bundle)

        gap = _evaluate(bundle, net_debt_override=0.0)

        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)


if __name__ == "__main__":
    unittest.main()
