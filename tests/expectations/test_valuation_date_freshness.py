"""Valuation-date freshness metadata, per docs/VALUATION_DATE_FRESHNESS_AUDIT.md.

Accounting-period coherence (revenue/net_debt/diluted_shares sharing one
effective_at) and PIT safety were already structurally enforced before this
slice. Neither says anything about how CLOSE that shared accounting period
is to the evaluation's own as_of/market-price date -- a snapshot from years
ago was exactly as eligible to reach SOLVED as one from last week, with the
gap only recoverable by manually parsing `evidence` observation-id strings.
These tests prove `fundamentals_effective_at`, `market_price_effective_at`,
and `valuation_date_gap_days` make that gap an explicit, always-inspectable
part of the result -- without changing `gap_status`, PIT filtering, or
accounting-period coherence at all.
"""

from __future__ import annotations

import dataclasses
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


def _seed_coherent_snapshot(bundle, *, period_end: dt.datetime, filed_at: dt.datetime) -> None:
    add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=period_end, publicly_available_at=filed_at)
    add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=period_end, publicly_available_at=filed_at)
    add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=period_end, publicly_available_at=filed_at)


class FreshnessMetadataTests(unittest.TestCase):
    def test_fundamentals_and_market_price_dates_are_separately_retained(self) -> None:
        bundle = new_engine_bundle()
        _seed_coherent_snapshot(bundle, period_end=utc(2024, 12, 31), filed_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.fundamentals_effective_at, utc(2024, 12, 31))
        self.assertEqual(gap.market_price_effective_at, utc(2025, 3, 1))
        # Two genuinely different dates, not the query's own as_of collapsed
        # onto both.
        self.assertNotEqual(gap.fundamentals_effective_at, gap.market_price_effective_at)
        self.assertNotEqual(gap.fundamentals_effective_at, gap.as_of_time)

    def test_snapshot_age_is_calculated_correctly(self) -> None:
        bundle = new_engine_bundle()
        _seed_coherent_snapshot(bundle, period_end=utc(2025, 1, 1), filed_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 4, 10), 34.42857142857142, publicly_available_at=utc(2025, 4, 10, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 4, 11), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        # 2025-01-01 -> 2025-04-10 is exactly 99 days.
        self.assertEqual(gap.valuation_date_gap_days, 99)

    def test_a_fresh_coherent_snapshot_reports_a_small_gap(self) -> None:
        bundle = new_engine_bundle()
        _seed_coherent_snapshot(bundle, period_end=utc(2024, 12, 31), filed_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.valuation_date_gap_days, 60)
        self.assertLess(gap.valuation_date_gap_days, 120)

    def test_an_old_coherent_snapshot_exposes_its_staleness(self) -> None:
        # docs/VALUATION_DATE_FRESHNESS_AUDIT.md's own ITP-shaped case: a
        # genuinely coherent, PIT-safe snapshot that is nonetheless years
        # old relative to the market price used -- SOLVED exactly as before
        # (GapStatus is a pure computability signal), but the staleness is
        # now an explicit, unavoidable part of the result.
        bundle = new_engine_bundle()
        _seed_coherent_snapshot(bundle, period_end=utc(2020, 12, 31), filed_at=utc(2021, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2026, 9, 25), 34.42857142857142, publicly_available_at=utc(2026, 9, 25, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2026, 9, 27), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.fundamentals_effective_at, utc(2020, 12, 31))
        self.assertEqual(gap.market_price_effective_at, utc(2026, 9, 25))
        self.assertEqual(gap.valuation_date_gap_days, 2094)
        self.assertGreater(gap.valuation_date_gap_days, 365)

    def test_pit_behavior_is_unchanged_by_freshness_metadata(self) -> None:
        # Identical to the pre-existing PIT-leakage test: a future
        # restatement must still never leak into the solve. Adding
        # freshness fields must not alter this in any way.
        bundle = new_engine_bundle()
        add_metric(
            bundle, "OBS-REVENUE-ORIGINAL", "REVENUE", "COMPANY-1", 1000.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1),
        )
        add_metric(
            bundle, "OBS-REVENUE-RESTATED", "REVENUE", "COMPANY-1", 5000.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 6, 1),
            claim_id="CLAIM-REVENUE-Q4-2024",
        )
        add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.assumptions["base_revenue"], 1000.0)
        self.assertNotIn("OBS-REVENUE-RESTATED", gap.evidence)
        # The freshness fields reflect the PIT-correct (original), not the
        # future-leaked (restated), snapshot -- both share the same
        # effective_at here, so this also confirms no future publication
        # date leaked into fundamentals_effective_at.
        self.assertEqual(gap.fundamentals_effective_at, utc(2024, 12, 31))
        self.assertEqual(gap.valuation_date_gap_days, 60)

    def test_accounting_period_coherence_is_unchanged_and_blocked_gaps_have_no_freshness_fields(self) -> None:
        bundle = new_engine_bundle()
        # Mismatched periods: revenue/shares at 2024-12-31, net_debt at a
        # DIFFERENT, non-overlapping date -- must still be INSUFFICIENT_EVIDENCE,
        # exactly as before this slice, and must never fabricate freshness
        # metadata for a snapshot that was never actually resolved.
        add_metric(bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", 100.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
        add_metric(bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2023, 6, 30), publicly_available_at=utc(2023, 8, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.0, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.fundamentals_effective_at)
        self.assertIsNone(gap.market_price_effective_at)
        self.assertIsNone(gap.valuation_date_gap_days)

    def test_freshness_fields_survive_asdict_serialization_and_repository_round_trip(self) -> None:
        bundle = new_engine_bundle()
        _seed_coherent_snapshot(bundle, period_end=utc(2024, 12, 31), filed_at=utc(2025, 2, 1))
        add_price(bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), 34.42857142857142, publicly_available_at=utc(2025, 3, 1, 21))

        gap = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 2), assumptions=_assumptions(),
        )

        # A generic field-by-field introspection (the obvious,
        # no-bespoke-serializer path any downstream consumer would reach
        # for -- dataclasses.asdict() itself cannot be used here since this
        # dataclass's pre-existing `assumptions` field is a deep-frozen
        # mappingproxy that asdict's own deepcopy cannot handle, a
        # pre-existing limitation unrelated to this slice) must not drop
        # these fields.
        field_names = {f.name for f in dataclasses.fields(gap)}
        self.assertIn("fundamentals_effective_at", field_names)
        self.assertIn("market_price_effective_at", field_names)
        self.assertIn("valuation_date_gap_days", field_names)
        self.assertEqual(getattr(gap, "fundamentals_effective_at"), utc(2024, 12, 31))
        self.assertEqual(getattr(gap, "market_price_effective_at"), utc(2025, 3, 1))
        self.assertEqual(getattr(gap, "valuation_date_gap_days"), 60)

        # And the repository round-trip (the actual persistence path this
        # engine uses) preserves them too.
        reloaded = bundle["expectations_gaps"].get(gap.expectations_gap_id)
        self.assertIsNotNone(reloaded)
        self.assertEqual(reloaded.fundamentals_effective_at, utc(2024, 12, 31))
        self.assertEqual(reloaded.market_price_effective_at, utc(2025, 3, 1))
        self.assertEqual(reloaded.valuation_date_gap_days, 60)

    def test_valuation_date_gap_days_cannot_be_set_without_a_fundamentals_effective_at(self) -> None:
        from investment_engine.expectations.enums import TargetVariable as TV
        from investment_engine.expectations.expectations_gap import ExpectationsGap
        from investment_engine.expectations.reverse_dcf import SolverDiagnostics
        from investment_engine.repricing.enums import ValuationConsensusStatus

        with self.assertRaises(ValueError):
            ExpectationsGap(
                expectations_gap_id="X", run_id="r", methodology_version="v", model_name="m",
                company_id="C", security_id="S", as_of_time=utc(2025, 1, 1), detected_at=utc(2025, 1, 1),
                market_price=None, market_price_source_id=None, target_variable=TV.REVENUE_GROWTH,
                solved_variable=None, implied_revenue_growth=None, implied_margin=None, implied_terminal_growth=None,
                other_implied_variables={}, consensus_forecast=None, internal_base_case=None,
                implied_vs_consensus=None, implied_vs_internal=None,
                consensus_and_internal_status=ValuationConsensusStatus.NOT_YET_ASSESSED,
                sensitivity_ranges=(), evidence=(), assumptions={},
                uncertainty=SolverDiagnostics(False, 0, None, None, None, "blocked"),
                gap_status=GapStatus.INSUFFICIENT_EVIDENCE, data_health_status=None,
                fundamentals_effective_at=None, valuation_date_gap_days=60,
            )


if __name__ == "__main__":
    unittest.main()
