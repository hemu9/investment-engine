"""Round-2 review, issue 1: a latest-date price group whose independent
claims agree on price but declare different PriceAdjustmentBasis values
must be rejected outright — never resolved by picking one observation_id
and discarding the other's basis."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import GapStatus, ReverseDCFAssumptions, TargetVariable
from investment_engine.repricing.enums import PriceAdjustmentBasis
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc


def _seed_fundamentals(bundle) -> None:
    add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))


def _assumptions() -> ReverseDCFAssumptions:
    return ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
        discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )


class PriceAdjustmentBasisConflictTests(unittest.TestCase):
    def test_equal_prices_with_different_bases_are_conflicting_evidence_not_silently_picked(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)
        # Two independent claims for the SAME latest trading date, SAME
        # price, but DIFFERENT adjustment bases — round-1's bug would pick
        # whichever observation_id sorted first and silently use its
        # basis, discarding the disagreement entirely.
        add_price(
            bundle, "OBS-PRICE-A", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142,
            publicly_available_at=utc(2025, 3, 1, 20), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        add_price(
            bundle, "OBS-PRICE-B", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142,
            publicly_available_at=utc(2025, 3, 1, 21), adjustment_basis=PriceAdjustmentBasis.UNADJUSTED,
        )

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.CONFLICTING_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)
        self.assertIsNone(gap.solved_variable)
        # Both conflicting claims are preserved as evidence — neither
        # discarded.
        self.assertIn("OBS-PRICE-A", gap.evidence)
        self.assertIn("OBS-PRICE-B", gap.evidence)
        self.assertIsNone(gap.market_price_source_id)

    def test_two_claims_on_the_same_suitable_basis_still_resolve_normally(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)
        add_price(
            bundle, "OBS-PRICE-A", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142,
            publicly_available_at=utc(2025, 3, 1, 20), adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
        )
        add_price(
            bundle, "OBS-PRICE-B", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142,
            publicly_available_at=utc(2025, 3, 1, 21), adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
        )

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertAlmostEqual(gap.implied_revenue_growth, 0.10, places=5)

    def test_three_way_split_two_agreeing_bases_one_different_is_still_a_conflict(self) -> None:
        bundle = new_engine_bundle()
        _seed_fundamentals(bundle)
        add_price(
            bundle, "OBS-PRICE-A", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142,
            publicly_available_at=utc(2025, 3, 1, 19), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        add_price(
            bundle, "OBS-PRICE-B", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142,
            publicly_available_at=utc(2025, 3, 1, 20), adjustment_basis=PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
        )
        add_price(
            bundle, "OBS-PRICE-C", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142,
            publicly_available_at=utc(2025, 3, 1, 21), adjustment_basis=PriceAdjustmentBasis.UNKNOWN,
        )

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.CONFLICTING_EVIDENCE)
        self.assertEqual({"OBS-PRICE-A", "OBS-PRICE-B", "OBS-PRICE-C"} & set(gap.evidence), {"OBS-PRICE-A", "OBS-PRICE-B", "OBS-PRICE-C"})


if __name__ == "__main__":
    unittest.main()
