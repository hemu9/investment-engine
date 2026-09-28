"""ReverseDCF's preference for a PIT-safe TTM revenue snapshot over the
annual one, falling back to annual only when TTM is genuinely unavailable
-- never when it is blocked by a genuine conflict.
Per docs/REVENUE_TTM_CONSTRUCTION_REVIEW.md.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import GapStatus, ReverseDCFAssumptions, TargetVariable
from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle, utc


def _assumptions(**overrides) -> ReverseDCFAssumptions:
    defaults = dict(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
        discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )
    defaults.update(overrides)
    return ReverseDCFAssumptions(**defaults)


class TTMPreferenceTests(unittest.TestCase):
    def test_ttm_preferred_over_annual_when_both_are_valid(self) -> None:
        bundle = new_engine_bundle()
        # Stale annual snapshot.
        add_metric(bundle, "OBS-REV-ANNUAL", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-ND-ANNUAL", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SH-ANNUAL", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        # Fresher, complete TTM snapshot ending 2025-06-30.
        add_metric(bundle, "OBS-REV-TTM", "REVENUE_TTM", "COMPANY-1", 1100.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_metric(bundle, "OBS-ND-TTM", "NET_DEBT", "COMPANY-1", 450.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_metric(bundle, "OBS-SH-TTM", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", "COMPANY-1", 105.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 9, 1), 34.0, publicly_available_at=utc(2025, 9, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 9, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.assumptions["base_revenue"], 1100.0)
        self.assertEqual(gap.assumptions["net_debt"], 450.0)
        self.assertEqual(gap.assumptions["diluted_shares"], 105.0)
        self.assertIn("OBS-REV-TTM", gap.evidence)
        self.assertNotIn("OBS-REV-ANNUAL", gap.evidence)

    def test_annual_fallback_when_ttm_is_genuinely_unavailable(self) -> None:
        # No REVENUE_TTM, REVENUE_QUARTERLY, or YTD data exists at all --
        # a genuinely missing TTM, not a concealed one. Falls back to
        # annual exactly as ReverseDCFEngine already did before this slice.
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REV", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-ND", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SH", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.assumptions["base_revenue"], 1000.0)
        self.assertIn("OBS-REV", gap.evidence)

    def test_no_annual_fallback_that_hides_a_known_ttm_conflict(self) -> None:
        # A valid, complete ANNUAL snapshot exists (would otherwise happily
        # SOLVE) -- but the raw quarterly legs that would have fed a TTM
        # construction genuinely disagree with themselves at their own
        # freshest period (two independent REVENUE_QUARTERLY claims for
        # the identical period). This must surface as CONFLICTING_EVIDENCE,
        # never a silent, unaware fallback to the (unrelated, still
        # internally coherent) annual snapshot.
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REV-ANNUAL", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-ND-ANNUAL", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SH-ANNUAL", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-Q1-ORIGINAL", "REVENUE_QUARTERLY", "COMPANY-1", 300.0, effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 5, 1))
        add_metric(
            bundle, "OBS-Q1-RESTATED", "REVENUE_QUARTERLY", "COMPANY-1", 280.0,
            effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 6, 1), claim_id="CLAIM-Q1-2025",
        )
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 9, 1), 34.0, publicly_available_at=utc(2025, 9, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 9, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.CONFLICTING_EVIDENCE)
        self.assertIn("genuinely disagree", gap.uncertainty.notes)
        self.assertIsNone(gap.assumptions.get("base_revenue"))

    def test_pit_cutoff_excludes_a_ttm_leg_filed_after_as_of(self) -> None:
        # REVENUE_TTM's own publicly_available_at is the LATEST of its
        # three real legs -- if that TTM observation itself is dated after
        # as_of, it must not be visible, and the engine must fall back to
        # annual exactly as if TTM did not exist yet.
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REV-ANNUAL", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-ND-ANNUAL", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SH-ANNUAL", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        # A TTM snapshot exists but is only published WELL AFTER the query.
        add_metric(bundle, "OBS-REV-TTM", "REVENUE_TTM", "COMPANY-1", 1100.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_metric(bundle, "OBS-ND-TTM", "NET_DEBT", "COMPANY-1", 450.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_metric(bundle, "OBS-SH-TTM", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", "COMPANY-1", 105.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        # as_of is BEFORE the TTM snapshot's own publicly_available_at.
        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.assumptions["base_revenue"], 1000.0)  # annual, not the not-yet-public TTM
        self.assertNotIn("OBS-REV-TTM", gap.evidence)

    def test_ttm_revenue_quarter_shares_and_net_debt_all_end_on_the_same_date(self) -> None:
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REV-ANNUAL", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-ND-ANNUAL", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SH-ANNUAL", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-REV-TTM", "REVENUE_TTM", "COMPANY-1", 1100.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_metric(bundle, "OBS-ND-TTM", "NET_DEBT", "COMPANY-1", 450.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_metric(bundle, "OBS-SH-TTM", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", "COMPANY-1", 105.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 9, 1), 34.0, publicly_available_at=utc(2025, 9, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 9, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.fundamentals_effective_at, utc(2025, 6, 30))
        for obs_id in ("OBS-REV-TTM", "OBS-ND-TTM", "OBS-SH-TTM"):
            self.assertIn(obs_id, gap.evidence)

    def test_freshness_metadata_reflects_the_ttm_snapshot_date_not_the_annual_one(self) -> None:
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REV-ANNUAL", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-ND-ANNUAL", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SH-ANNUAL", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-REV-TTM", "REVENUE_TTM", "COMPANY-1", 1100.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_metric(bundle, "OBS-ND-TTM", "NET_DEBT", "COMPANY-1", 450.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_metric(bundle, "OBS-SH-TTM", "DILUTED_SHARES_OUTSTANDING_QUARTERLY", "COMPANY-1", 105.0, effective_at=utc(2025, 6, 30), publicly_available_at=utc(2025, 8, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 9, 1), 34.0, publicly_available_at=utc(2025, 9, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 9, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        # 2025-06-30 -> 2025-09-01 is 63 days -- a much smaller gap than the
        # 2024-12-31 annual snapshot would have given (244 days).
        self.assertEqual(gap.fundamentals_effective_at, utc(2025, 6, 30))
        self.assertEqual(gap.market_price_effective_at, utc(2025, 9, 1))
        self.assertEqual(gap.valuation_date_gap_days, 63)

    def test_explicit_caller_revenue_metric_id_disables_ttm_preference(self) -> None:
        # A caller who explicitly customizes revenue_metric_id (e.g. the
        # pre-existing quarterly-only test suite) is never silently
        # overridden by TTM preference.
        bundle = new_engine_bundle()
        add_metric(bundle, "OBS-REV-QUARTERLY", "REVENUE_QUARTERLY", "COMPANY-1", 300.0, effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 5, 1))
        add_metric(bundle, "OBS-ND", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 5, 1))
        add_metric(bundle, "OBS-SH", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 5, 1))
        add_metric(bundle, "OBS-REV-TTM", "REVENUE_TTM", "COMPANY-1", 999999.0, effective_at=utc(2025, 3, 31), publicly_available_at=utc(2025, 5, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 5, 2), 34.0, publicly_available_at=utc(2025, 5, 2, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 5, 3),
            assumptions=_assumptions(revenue_metric_id="REVENUE_QUARTERLY"),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.assumptions["base_revenue"], 300.0)


if __name__ == "__main__":
    unittest.main()
