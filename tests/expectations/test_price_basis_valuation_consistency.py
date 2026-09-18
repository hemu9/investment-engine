"""Round-3 review: Phase 4 compares an ABSOLUTE price level
(`equity_value / diluted_shares`) against `market_price`, not a RETURN
between two dates. Reusing Phase 3's return-oriented "suitable adjustment
basis" set ({SPLIT_AND_DIVIDEND_ADJUSTED, SPLIT_ADJUSTED_ONLY}) here was a
real correctness bug: `diluted_shares` (a Phase 1 FACT) is always on the
contemporaneous, as-reported basis for the historical date, but a
split/dividend-adjusted price has been retroactively rescaled by a factor
that may not even have existed yet as of `as_of` — an economically
inconsistent comparison and a point-in-time leakage risk. Only
PriceAdjustmentBasis.UNADJUSTED is now accepted."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import GapStatus, ReverseDCFAssumptions, TargetVariable
from investment_engine.repricing.enums import PriceAdjustmentBasis
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc


def _seed_fundamentals(bundle, *, shares: float = 100.0) -> None:
    add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", shares, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))


def _assumptions() -> ReverseDCFAssumptions:
    return ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
        discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )


class SingleBasisSuitabilityTests(unittest.TestCase):
    """Each basis, alone (no conflict), tested individually."""

    def _evaluate_with_basis(self, basis: PriceAdjustmentBasis):
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)
        add_price(
            bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142,
            publicly_available_at=utc(2025, 3, 1, 21), adjustment_basis=basis,
        )
        return bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

    def test_unadjusted_price_is_the_only_suitable_basis_and_resolves_normally(self) -> None:
        gap = self._evaluate_with_basis(PriceAdjustmentBasis.UNADJUSTED)
        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertAlmostEqual(gap.implied_revenue_growth, 0.10, places=5)
        self.assertIn("OBS-PRICE", gap.evidence)

    def test_split_adjusted_only_price_is_now_unsuitable_for_absolute_valuation(self) -> None:
        gap = self._evaluate_with_basis(PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY)
        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)
        self.assertIsNone(gap.solved_variable)
        self.assertIn("OBS-PRICE", gap.evidence)
        self.assertIsNone(gap.market_price_source_id)

    def test_split_and_dividend_adjusted_price_is_now_unsuitable_for_absolute_valuation(self) -> None:
        gap = self._evaluate_with_basis(PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED)
        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)
        self.assertIsNone(gap.solved_variable)
        self.assertIn("OBS-PRICE", gap.evidence)

    def test_unknown_basis_price_remains_unsuitable(self) -> None:
        gap = self._evaluate_with_basis(PriceAdjustmentBasis.UNKNOWN)
        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)


class SplitLeakageScenarioTests(unittest.TestCase):
    """A concrete failure example: a company reports 100 diluted shares
    outstanding as of the historical fundamentals date (Phase 1 FACT — no
    split-adjustment concept). By the time this reverse-DCF evaluation
    runs, the only available price series for that historical trading
    date is split-adjusted for a 2:1 split that happened AFTER `as_of`
    (e.g. a data provider's standard adjusted-close feed). The
    split-adjusted price is exactly half of what actually traded that
    day. Using it against the un-split-adjusted share count would leak
    the future split's ratio into a point-in-time evaluation and produce
    a fabricated implied growth rate. The engine must refuse instead."""

    def test_a_split_adjusted_price_is_never_silently_paired_with_a_pre_split_share_count(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle, shares=100.0)
        # The actual historical close was 68.86; a later 2:1 split makes
        # the retroactively adjusted series show 34.43 for the same date.
        # Only the (leaking) adjusted figure is available here.
        add_price(
            bundle, "OBS-PRICE-SPLIT-ADJUSTED", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142,
            publicly_available_at=utc(2025, 3, 1, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
        )

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        # Must be refused, not solved against a mismatched basis.
        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)
        self.assertIsNone(gap.market_price)
        self.assertIn("OBS-PRICE-SPLIT-ADJUSTED", gap.evidence)

    def test_the_same_scenario_solves_once_the_raw_unadjusted_price_is_supplied(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle, shares=100.0)
        add_price(
            bundle, "OBS-PRICE-RAW", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142,
            publicly_available_at=utc(2025, 3, 1, 21), adjustment_basis=PriceAdjustmentBasis.UNADJUSTED,
        )

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertAlmostEqual(gap.implied_revenue_growth, 0.10, places=5)


if __name__ == "__main__":
    unittest.main()
