"""Integration tests demonstrating that the new live-data producers
(`point_in_time.market_data`) feed real, unmodified downstream engines:
`ReverseDCFEngine` (expectations/reverse_dcf.py) and
`ChangeDiscoveryEngine` (change_discovery/discovery_engine.py). Neither
engine is modified by this task; these tests only prove the wiring
works, using data shaped exactly like the two producers actually emit.

Debt/cash/shares values below are a realistic, SEC-response-shaped
SYNTHETIC company ("LIVECO") -- the real AAPL fixtures used in
test_market_data.py cannot exercise the full NET_DEBT derivation (AAPL
has no DebtCurrent tag), so a synthetic company completes this specific
end-to-end demonstration, consistent with this codebase's existing
tests/expectations/ convention of synthetic company fixtures against
real production engines.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.change_discovery import ChangeFamily, ComparabilityStatus
from investment_engine.expectations import GapStatus
from investment_engine.expectations.enums import TargetVariable
from investment_engine.expectations.identifiability import IdentifiabilityStatus, ModelApplicabilityStatus
from investment_engine.expectations.reverse_dcf import ReverseDCFAssumptions
from investment_engine.point_in_time.market_data import (
    metric_observations_from_xbrl_facts,
    price_observation_from_recent_quote,
)
from tests.change_discovery.fixtures import add_definition
from tests.change_discovery.fixtures import new_engine_bundle as new_change_discovery_bundle
from tests.expectations.fixtures import new_engine_bundle as new_reverse_dcf_bundle


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


LIVECO_CONCEPT_RESPONSES = {
    ("us-gaap", "Revenues"): {
        "units": {"USD": [
            {"start": "2024-01-01", "end": "2024-12-31", "val": 1000000000, "accn": "0001111111-25-000001"},
        ]},
    },
    ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): {
        "units": {"shares": [
            {"start": "2024-01-01", "end": "2024-12-31", "val": 100000000, "accn": "0001111111-25-000001"},
        ]},
    },
    ("us-gaap", "LongTermDebtNoncurrent"): {
        "units": {"USD": [
            {"end": "2024-12-31", "val": 200000000, "accn": "0001111111-25-000001"},
        ]},
    },
    ("us-gaap", "DebtCurrent"): {
        "units": {"USD": [
            {"end": "2024-12-31", "val": 50000000, "accn": "0001111111-25-000001"},
        ]},
    },
    ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {
        "units": {"USD": [
            {"end": "2024-12-31", "val": 100000000, "accn": "0001111111-25-000001"},
        ]},
    },
}
LIVECO_FILING_ACCEPTED_AT = {"0001111111-25-000001": utc(2025, 2, 10, 21, 30, 0)}


def _ingest_liveco_metrics(bundle) -> None:
    result = metric_observations_from_xbrl_facts(
        company_id="LIVECO", cik=1111111,
        concept_responses=LIVECO_CONCEPT_RESPONSES,
        filing_accepted_at=LIVECO_FILING_ACCEPTED_AT,
        documents=bundle["documents"], metric_observations=bundle["metric_observations"],
        run_id="integration-test", methodology_version="methodology_v2.4",
        ingested_at=utc(2025, 2, 11), recorded_at=utc(2025, 2, 11),
    )
    assert result.skipped == (), f"unexpected skips: {result.skipped}"


class ReverseDCFConsumesProducedObservationsTests(unittest.TestCase):
    def _ingest_price(self, bundle, close_price: float):
        quote_response = {
            "chart": {"result": [{
                "timestamp": [int(utc(2025, 2, 12, 20, 0).timestamp())],
                "indicators": {"quote": [{"close": [close_price]}]},
            }]},
        }
        obs = price_observation_from_recent_quote(
            quote_response, security_id="LIVECO",
            documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2025, 2, 13, 4, 0), source_locator="https://query1.finance.yahoo.com/v8/finance/chart/LIVECO",
        )
        self.assertIsNotNone(obs)

    def test_an_applicable_company_reaches_a_solved_expectations_gap(self) -> None:
        bundle = new_reverse_dcf_bundle()
        _ingest_liveco_metrics(bundle)
        self._ingest_price(bundle, close_price=20.0)

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
            model_applicability_rationale="LIVECO is a mature, revenue-generating company; a flat-margin "
            "revenue-growth reverse DCF is a reasonable model choice.",
        )
        gap = bundle["engine"].evaluate(
            company_id="LIVECO", security_id="LIVECO", as_of=utc(2025, 2, 14), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertIsNotNone(gap.implied_margin)
        self.assertEqual(gap.market_price, 20.0)
        self.assertEqual(gap.identifiability.model_applicability, ModelApplicabilityStatus.APPLICABLE)
        self.assertNotEqual(gap.identifiability.status, IdentifiabilityStatus.MODEL_INAPPLICABLE)
        # Evidence traces back to the real observations the producers wrote.
        self.assertIn("XBRL-1111111-NET_DEBT-0001111111-25-000001-2024-12-31", gap.evidence)

    def test_an_inapplicable_company_remains_model_inapplicable_even_with_real_data(self) -> None:
        # Simulates VTGN's own real situation (Live Run #1): real
        # observations resolve cleanly, but the caller honestly asserts
        # the flat-margin revenue-growth DCF does not apply (e.g. a
        # pre-revenue biotech) -- this must never be silently overridden
        # into a fabricated SOLVED result merely because data exists.
        bundle = new_reverse_dcf_bundle()
        _ingest_liveco_metrics(bundle)
        self._ingest_price(bundle, close_price=20.0)

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=False,
            model_applicability_rationale="LIVECO is pre-revenue-equivalent in this scenario; a flat-margin "
            "revenue-growth DCF does not apply, mirroring VTGN's own real Live Run #1 outcome.",
        )
        gap = bundle["engine"].evaluate(
            company_id="LIVECO", security_id="LIVECO", as_of=utc(2025, 2, 14), assumptions=assumptions,
        )

        self.assertEqual(gap.identifiability.status, IdentifiabilityStatus.MODEL_INAPPLICABLE)
        self.assertEqual(gap.identifiability.model_applicability, ModelApplicabilityStatus.INAPPLICABLE)


class ReverseDCFResolvesOnlyAnnualRevenueTests(unittest.TestCase):
    def test_a_more_recent_quarterly_fact_is_ignored_in_favor_of_the_annual_fact(self) -> None:
        # Per docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md: a quarter-only
        # REVENUE fact must never be resolved as ReverseDCFEngine's
        # base_revenue, even when it is MORE RECENT (a higher effective_at)
        # than the latest real annual fact -- if the period-kind routing
        # were broken, this quarterly fact ($300M, 2025-03-31) would
        # wrongly become "the latest REVENUE" ahead of the real annual
        # figure ($1,000M, 2024-12-31), corrupting base_revenue exactly
        # the way the real MRK validation was corrupted.
        bundle = new_reverse_dcf_bundle()
        _ingest_liveco_metrics(bundle)  # annual REVENUE = $1,000,000,000 (2024-12-31)

        quarterly_concept_responses = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [
                    {"start": "2025-01-01", "end": "2025-03-31", "val": 300000000, "accn": "0001111111-25-000002"},
                ]},
            },
        }
        result = metric_observations_from_xbrl_facts(
            company_id="LIVECO", cik=1111111,
            concept_responses=quarterly_concept_responses,
            filing_accepted_at={"0001111111-25-000002": utc(2025, 4, 10, 21, 30, 0)},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2025, 4, 11), recorded_at=utc(2025, 4, 11),
        )
        quarterly_obs = [o for o in result.observations if o.metric_id == "REVENUE_QUARTERLY"]
        self.assertEqual(len(quarterly_obs), 1)
        self.assertEqual(quarterly_obs[0].reported_value, 300000000.0)

        self._ingest_price(bundle, close_price=20.0)
        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
            model_applicability_rationale="LIVECO is a mature, revenue-generating company.",
        )
        gap = bundle["engine"].evaluate(
            company_id="LIVECO", security_id="LIVECO", as_of=utc(2025, 5, 2), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        # base_revenue resolved to the real ANNUAL fact, never the more
        # recent quarterly one -- proving ReverseDCFEngine's default
        # revenue_metric_id="REVENUE" only ever sees period-kind-classified
        # annual facts.
        self.assertEqual(gap.assumptions["base_revenue"], 1000000000.0)

    def _ingest_price(self, bundle, close_price: float):
        quote_response = {
            "chart": {"result": [{
                "timestamp": [int(utc(2025, 4, 30, 20, 0).timestamp())],
                "indicators": {"quote": [{"close": [close_price]}]},
            }]},
        }
        obs = price_observation_from_recent_quote(
            quote_response, security_id="LIVECO",
            documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2025, 5, 1, 4, 0), source_locator="https://query1.finance.yahoo.com/v8/finance/chart/LIVECO",
        )
        self.assertIsNotNone(obs)


class ChangeDiscoveryConsumesProducedObservationsTests(unittest.TestCase):
    def test_change_discovery_computes_a_real_period_over_period_comparison(self) -> None:
        bundle = new_change_discovery_bundle()
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2020, 1, 1))

        # Two consecutive real-shaped REVENUE facts for the same company,
        # produced by the XBRL producer, for two different filings/periods.
        concept_responses_fy2023 = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [
                    {"start": "2023-01-01", "end": "2023-12-31", "val": 900000000, "accn": "0001111111-24-000001"},
                ]},
            },
        }
        concept_responses_fy2024 = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [
                    {"start": "2024-01-01", "end": "2024-12-31", "val": 1000000000, "accn": "0001111111-25-000001"},
                ]},
            },
        }
        metric_observations_from_xbrl_facts(
            company_id="LIVECO", cik=1111111,
            concept_responses=concept_responses_fy2023,
            filing_accepted_at={"0001111111-24-000001": utc(2024, 2, 10, 21, 30, 0)},
            documents=bundle["documents"], metric_observations=bundle["observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2024, 2, 11), recorded_at=utc(2024, 2, 11),
        )
        metric_observations_from_xbrl_facts(
            company_id="LIVECO", cik=1111111,
            concept_responses=concept_responses_fy2024,
            filing_accepted_at=LIVECO_FILING_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2025, 2, 11), recorded_at=utc(2025, 2, 11),
        )

        candidate = bundle["engine"].evaluate(
            company_id="LIVECO", security_id="LIVECO", metric_id="REVENUE",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 2, 14),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertIsNotNone(candidate.current_state)
        self.assertEqual(candidate.current_state.reported_value, 1000000000.0)
        self.assertIsNotNone(candidate.prior_state)
        self.assertEqual(candidate.prior_state.reported_value, 900000000.0)
        self.assertAlmostEqual(candidate.magnitude, (1000000000.0 - 900000000.0) / 900000000.0 * 100.0, places=6)

    def test_change_discovery_evaluates_a_like_for_like_quarterly_series(self) -> None:
        # Per docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md §7: a caller who
        # evaluates metric_id="REVENUE_QUARTERLY" gets a clean,
        # quarter-over-quarter comparable series -- no ChangeDiscoveryEngine
        # code change was needed for this; the fix is entirely that the
        # producer never mixes quarter-only and YTD/annual facts under one
        # metric_id in the first place.
        bundle = new_change_discovery_bundle()
        add_definition(bundle["definitions"], "REVENUE_QUARTERLY", publicly_available_at=utc(2020, 1, 1))

        concept_responses_q1 = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [
                    {"start": "2025-01-01", "end": "2025-03-31", "val": 240000000, "accn": "0001111111-25-000010"},
                ]},
            },
        }
        concept_responses_q2 = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [
                    {"start": "2025-04-01", "end": "2025-06-30", "val": 264000000, "accn": "0001111111-25-000011"},
                ]},
            },
        }
        metric_observations_from_xbrl_facts(
            company_id="LIVECO", cik=1111111,
            concept_responses=concept_responses_q1,
            filing_accepted_at={"0001111111-25-000010": utc(2025, 4, 20, 21, 0, 0)},
            documents=bundle["documents"], metric_observations=bundle["observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2025, 4, 21), recorded_at=utc(2025, 4, 21),
        )
        metric_observations_from_xbrl_facts(
            company_id="LIVECO", cik=1111111,
            concept_responses=concept_responses_q2,
            filing_accepted_at={"0001111111-25-000011": utc(2025, 7, 20, 21, 0, 0)},
            documents=bundle["documents"], metric_observations=bundle["observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2025, 7, 21), recorded_at=utc(2025, 7, 21),
        )

        candidate = bundle["engine"].evaluate(
            company_id="LIVECO", security_id="LIVECO", metric_id="REVENUE_QUARTERLY",
            change_family=ChangeFamily.DEMAND, as_of=utc(2025, 7, 22),
        )

        self.assertEqual(candidate.comparability_status, ComparabilityStatus.COMPARABLE)
        self.assertIsNotNone(candidate.current_state)
        self.assertEqual(candidate.current_state.reported_value, 264000000.0)
        self.assertIsNotNone(candidate.prior_state)
        self.assertEqual(candidate.prior_state.reported_value, 240000000.0)
        self.assertAlmostEqual(candidate.magnitude, (264000000.0 - 240000000.0) / 240000000.0 * 100.0, places=6)


class ReverseDCFAccountingPeriodCoherenceTests(unittest.TestCase):
    """docs/EXPECTATIONS_INPUT_COHERENCE_REVIEW.md: a SOLVED result must
    never combine revenue/net_debt/diluted_shares resolved from different
    accounting periods."""

    def _ingest_price(self, bundle, close_price: float, quote_date: dt.datetime, fetched_at: dt.datetime):
        quote_response = {
            "chart": {"result": [{
                "timestamp": [int(quote_date.timestamp())],
                "indicators": {"quote": [{"close": [close_price]}]},
            }]},
        }
        obs = price_observation_from_recent_quote(
            quote_response, security_id="LIVECO",
            documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=fetched_at, source_locator="https://query1.finance.yahoo.com/v8/finance/chart/LIVECO",
        )
        self.assertIsNotNone(obs)

    def test_same_period_accounting_inputs_may_reach_solved(self) -> None:
        # LIVECO's own existing fixture already has revenue/net_debt/shares
        # all reported for the identical 2024-12-31 period end -- this is
        # the coherent baseline case the new gate must NOT block.
        bundle = new_reverse_dcf_bundle()
        _ingest_liveco_metrics(bundle)
        self._ingest_price(bundle, 20.0, utc(2025, 2, 12, 20, 0), utc(2025, 2, 13, 4, 0))

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="LIVECO", security_id="LIVECO", as_of=utc(2025, 2, 14), assumptions=assumptions,
        )
        self.assertEqual(gap.gap_status, GapStatus.SOLVED)

    def _ingest_full_snapshot(
        self, bundle, *, accn: str, period_end: str, revenue: float, shares: float,
        ltd: float, debt_current: float, cash: float, accepted_at: dt.datetime, ingested_at: dt.datetime,
    ) -> None:
        period_start = f"{int(period_end[:4])}-01-01"  # assumes a calendar-year annual period, matching LIVECO's own fixture
        concept_responses = {
            ("us-gaap", "Revenues"): {"units": {"USD": [{"start": period_start, "end": period_end, "val": revenue, "accn": accn}]}},
            ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): {
                "units": {"shares": [{"start": period_start, "end": period_end, "val": shares, "accn": accn}]},
            },
            ("us-gaap", "LongTermDebtNoncurrent"): {"units": {"USD": [{"end": period_end, "val": ltd, "accn": accn}]}},
            ("us-gaap", "DebtCurrent"): {"units": {"USD": [{"end": period_end, "val": debt_current, "accn": accn}]}},
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {"units": {"USD": [{"end": period_end, "val": cash, "accn": accn}]}},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="LIVECO", cik=1111111,
            concept_responses=concept_responses,
            filing_accepted_at={accn: accepted_at},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=ingested_at, recorded_at=ingested_at,
        )
        # This helper deliberately omits REVENUE (ingested separately by
        # each test, via its own concept family) -- the resulting "no
        # REVENUE concept populated" skip message is expected here, not a
        # real failure; anything else is not.
        unexpected = tuple(s for s in result.skipped if not s.startswith("REVENUE:"))
        assert unexpected == (), f"unexpected skips: {unexpected}"

    def test_newer_incomplete_snapshot_falls_back_to_older_complete_snapshot(self) -> None:
        # A NET_DEBT-only snapshot for a LATER period (2025-06-30, no
        # matching revenue/shares at that date) is ingested alongside
        # LIVECO's own existing, fully coherent 2024-12-31 snapshot. The
        # newer period is INCOMPLETE (missing revenue/shares entirely at
        # that date), so the freshest COMPLETE coherent snapshot -- the
        # older 2024-12-31 one -- is correctly used instead of blocking.
        bundle = new_reverse_dcf_bundle()
        _ingest_liveco_metrics(bundle)

        later_net_debt_only = {
            ("us-gaap", "LongTermDebtNoncurrent"): {
                "units": {"USD": [{"end": "2025-06-30", "val": 250000000, "accn": "0001111111-25-000099"}]},
            },
            ("us-gaap", "DebtCurrent"): {
                "units": {"USD": [{"end": "2025-06-30", "val": 60000000, "accn": "0001111111-25-000099"}]},
            },
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {
                "units": {"USD": [{"end": "2025-06-30", "val": 120000000, "accn": "0001111111-25-000099"}]},
            },
        }
        metric_observations_from_xbrl_facts(
            company_id="LIVECO", cik=1111111,
            concept_responses=later_net_debt_only,
            filing_accepted_at={"0001111111-25-000099": utc(2025, 7, 15, 21, 0, 0)},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2025, 7, 16), recorded_at=utc(2025, 7, 16),
        )
        self._ingest_price(bundle, 20.0, utc(2025, 7, 20, 20, 0), utc(2025, 7, 21, 4, 0))

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="LIVECO", security_id="LIVECO", as_of=utc(2025, 7, 22), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        # Used the older, complete 2024-12-31 snapshot's real net_debt
        # ($150,000,000 = 200M + 50M - 100M), never the newer, incomplete
        # period's $190,000,000 (250M + 60M - 120M).
        self.assertEqual(gap.assumptions["net_debt"], 150000000.0)
        self.assertIn("XBRL-1111111-NET_DEBT-0001111111-25-000001-2024-12-31", gap.evidence)

    def test_newest_coherent_snapshot_wins(self) -> None:
        # TWO complete, internally coherent snapshots exist (2024-12-31
        # and a fresher 2025-12-31) -- the newest one must be chosen, not
        # merely "a" coherent one.
        bundle = new_reverse_dcf_bundle()
        _ingest_liveco_metrics(bundle)  # complete snapshot at 2024-12-31
        self._ingest_full_snapshot(
            bundle, accn="0001111111-26-000002", period_end="2025-12-31",
            revenue=1200000000, shares=101000000, ltd=210000000, debt_current=55000000, cash=90000000,
            accepted_at=utc(2026, 2, 10, 21, 30, 0), ingested_at=utc(2026, 2, 11),
        )
        self._ingest_price(bundle, 25.0, utc(2026, 2, 12, 20, 0), utc(2026, 2, 13, 4, 0))

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="LIVECO", security_id="LIVECO", as_of=utc(2026, 2, 14), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.assumptions["base_revenue"], 1200000000.0)  # the NEWER snapshot, not 1,000,000,000
        self.assertEqual(gap.assumptions["net_debt"], 175000000.0)  # 210M + 55M - 90M
        self.assertEqual(gap.assumptions["diluted_shares"], 101000000.0)

    def test_concept_ordering_and_insertion_order_cannot_force_an_older_snapshot(self) -> None:
        # The resolver operates purely on each observation's own real
        # `effective_at`, never on which XBRL concept produced it or the
        # order ingestion happened to run in -- ingest the FRESHER
        # complete snapshot FIRST (reversed from a realistic chronological
        # ingestion order) and confirm the freshest snapshot still wins.
        bundle = new_reverse_dcf_bundle()
        self._ingest_full_snapshot(
            bundle, accn="0001111111-26-000002", period_end="2025-12-31",
            revenue=1200000000, shares=101000000, ltd=210000000, debt_current=55000000, cash=90000000,
            accepted_at=utc(2026, 2, 10, 21, 30, 0), ingested_at=utc(2026, 2, 11),
        )
        _ingest_liveco_metrics(bundle)  # the OLDER 2024-12-31 snapshot, ingested SECOND
        self._ingest_price(bundle, 25.0, utc(2026, 2, 12, 20, 0), utc(2026, 2, 13, 4, 0))

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="LIVECO", security_id="LIVECO", as_of=utc(2026, 2, 14), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.assumptions["base_revenue"], 1200000000.0)

    def test_pit_cutoff_prevents_look_ahead_to_a_fresher_snapshot(self) -> None:
        # A fresher, complete snapshot exists but was only publicly
        # available AFTER `as_of` -- it must never be selectable, even
        # though it would otherwise be the "freshest" one.
        bundle = new_reverse_dcf_bundle()
        _ingest_liveco_metrics(bundle)  # complete snapshot at 2024-12-31, available 2025-02-10
        self._ingest_full_snapshot(
            bundle, accn="0001111111-26-000002", period_end="2025-12-31",
            revenue=1200000000, shares=101000000, ltd=210000000, debt_current=55000000, cash=90000000,
            accepted_at=utc(2026, 2, 10, 21, 30, 0), ingested_at=utc(2026, 2, 11),
        )
        self._ingest_price(bundle, 20.0, utc(2025, 2, 12, 20, 0), utc(2025, 2, 13, 4, 0))

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
        )
        # as_of is BEFORE the 2025-12-31 snapshot's own real acceptance
        # instant (2026-02-10) -- only the older, already-public
        # 2024-12-31 snapshot could ever have been known at this point.
        gap = bundle["engine"].evaluate(
            company_id="LIVECO", security_id="LIVECO", as_of=utc(2025, 2, 14), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.assumptions["base_revenue"], 1000000000.0)  # the older, PIT-visible snapshot only

    def test_no_overlapping_period_is_insufficient_evidence(self) -> None:
        # REVENUE/DILUTED_SHARES_OUTSTANDING exist only at 2024-12-31;
        # NET_DEBT exists only at a completely different date (2023-06-30)
        # -- a fresh company with NO complete snapshot at any date at all
        # (unlike LIVECO's own fixture, which always has one). No
        # candidate accounting period is ever complete, so this remains
        # INSUFFICIENT_EVIDENCE, exactly as an entirely missing input
        # always has.
        bundle = new_reverse_dcf_bundle()
        revenue_and_shares_only = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [{"start": "2024-01-01", "end": "2024-12-31", "val": 500000000, "accn": "0002222222-25-000001"}]},
            },
            ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): {
                "units": {"shares": [{"start": "2024-01-01", "end": "2024-12-31", "val": 50000000, "accn": "0002222222-25-000001"}]},
            },
        }
        net_debt_only_different_period = {
            ("us-gaap", "LongTermDebtNoncurrent"): {
                "units": {"USD": [{"end": "2023-06-30", "val": 180000000, "accn": "0002222222-23-000005"}]},
            },
            ("us-gaap", "DebtCurrent"): {
                "units": {"USD": [{"end": "2023-06-30", "val": 40000000, "accn": "0002222222-23-000005"}]},
            },
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {
                "units": {"USD": [{"end": "2023-06-30", "val": 70000000, "accn": "0002222222-23-000005"}]},
            },
        }
        metric_observations_from_xbrl_facts(
            company_id="NOOVERLAP", cik=2222222,
            concept_responses=revenue_and_shares_only,
            filing_accepted_at={"0002222222-25-000001": utc(2025, 2, 10, 21, 30, 0)},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2025, 2, 11), recorded_at=utc(2025, 2, 11),
        )
        metric_observations_from_xbrl_facts(
            company_id="NOOVERLAP", cik=2222222,
            concept_responses=net_debt_only_different_period,
            filing_accepted_at={"0002222222-23-000005": utc(2023, 7, 15, 21, 0, 0)},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2023, 7, 16), recorded_at=utc(2023, 7, 16),
        )
        quote_response = {
            "chart": {"result": [{
                "timestamp": [int(utc(2025, 2, 12, 20, 0).timestamp())],
                "indicators": {"quote": [{"close": [20.0]}]},
            }]},
        }
        price_obs = price_observation_from_recent_quote(
            quote_response, security_id="NOOVERLAP",
            documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2025, 2, 13, 4, 0), source_locator="https://query1.finance.yahoo.com/v8/finance/chart/NOOVERLAP",
        )
        self.assertIsNotNone(price_obs)

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="NOOVERLAP", security_id="NOOVERLAP", as_of=utc(2025, 2, 14), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIn("no accounting period has a complete, coherent", gap.uncertainty.notes)
        # Partial evidence (what WAS resolved) is still preserved.
        self.assertTrue(any("REVENUE" in e for e in gap.evidence))
        self.assertTrue(any("NET_DEBT" in e for e in gap.evidence))

    def test_every_solved_result_has_identical_fundamentals_effective_at(self) -> None:
        bundle = new_reverse_dcf_bundle()
        _ingest_liveco_metrics(bundle)
        self._ingest_price(bundle, 20.0, utc(2025, 2, 12, 20, 0), utc(2025, 2, 13, 4, 0))

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="LIVECO", security_id="LIVECO", as_of=utc(2025, 2, 14), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        revenue_obs = next(o for o in gap.evidence if o.startswith("XBRL-1111111-REVENUE-"))
        net_debt_obs = next(o for o in gap.evidence if o.startswith("XBRL-1111111-NET_DEBT-"))
        shares_obs = next(o for o in gap.evidence if o.startswith("XBRL-1111111-DILUTED_SHARES_OUTSTANDING-"))
        self.assertTrue(revenue_obs.endswith("2024-12-31"))
        self.assertTrue(net_debt_obs.endswith("2024-12-31"))
        self.assertTrue(shares_obs.endswith("2024-12-31"))


class OptRealDataCorrectedNetDebtTests(unittest.TestCase):
    """Real SEC XBRL facts for Ocean Power Technologies, Inc. (CIK
    1378140), frozen from data fetched directly during
    docs/NET_DEBT_LIVE_DATA_FEASIBILITY_REVIEW.md, all for the identical
    real 2026-04-30 fiscal-year-end period (accession 0001493152-26-039261)
    -- demonstrates the corrected, coherent net debt (a lone generic
    LongTermDebt tag plus its exactly-one real corroborator,
    ConvertibleNotesPayableCurrent) is now POSITIVE ($13,721,000), the
    opposite sign from the withdrawn, temporally-incoherent -$8,304,941
    the un-fixed engine actually produced by combining this same real
    revenue/shares with a real net-debt observation from 2013."""

    def test_optt_real_data_produces_the_corrected_coherent_net_debt_sign_and_value(self) -> None:
        bundle = new_reverse_dcf_bundle()
        concept_responses = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [{"start": "2025-05-01", "end": "2026-04-30", "val": 3737000, "accn": "0001493152-26-039261"}]},
            },
            ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): {
                "units": {"shares": [{"start": "2025-05-01", "end": "2026-04-30", "val": 194349416, "accn": "0001493152-26-039261"}]},
            },
            ("us-gaap", "LongTermDebt"): {
                "units": {"USD": [{"end": "2026-04-30", "val": 12012000, "accn": "0001493152-26-039261"}]},
            },
            ("us-gaap", "ConvertibleNotesPayableCurrent"): {
                "units": {"USD": [{"end": "2026-04-30", "val": 10428000, "accn": "0001493152-26-039261"}]},
            },
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {
                "units": {"USD": [{"end": "2026-04-30", "val": 8719000, "accn": "0001493152-26-039261"}]},
            },
        }
        ingestion = metric_observations_from_xbrl_facts(
            company_id="OPTT", cik=1378140,
            concept_responses=concept_responses,
            filing_accepted_at={"0001493152-26-039261": utc(2026, 7, 14, 21, 0, 0)},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 7, 15), recorded_at=utc(2026, 7, 15),
        )
        net_debt_obs = [o for o in ingestion.observations if o.metric_id == "NET_DEBT"]
        revenue_obs = [o for o in ingestion.observations if o.metric_id == "REVENUE"]
        self.assertEqual(len(net_debt_obs), 1)
        self.assertEqual(net_debt_obs[0].reported_value, 13721000.0)
        # Same real accn/end as revenue -- a genuinely coherent snapshot.
        self.assertEqual(net_debt_obs[0].effective_at, revenue_obs[0].effective_at)

        quote_response = {
            "chart": {"result": [{
                "timestamp": [int(utc(2026, 9, 25, 20, 0).timestamp())],
                "indicators": {"quote": [{"close": [2.01]}]},
            }]},
        }
        price_obs = price_observation_from_recent_quote(
            quote_response, security_id="OPTT",
            documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2026, 9, 26, 4, 0), source_locator="https://query1.finance.yahoo.com/v8/finance/chart/OPTT",
        )
        self.assertIsNotNone(price_obs)

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH,
            lower_bound=-0.90, upper_bound=5.00,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.0, fixed_fcf_margin=0.15, fixed_terminal_growth=0.025,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="OPTT", security_id="OPTT", as_of=utc(2026, 9, 27), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.assumptions["net_debt"], 13721000.0)
        self.assertGreater(gap.assumptions["net_debt"], 0.0)  # the corrected sign: net debt, not net cash


class RevenueConceptFamilyEndToEndTests(unittest.TestCase):
    """This task's own fix (REVENUE_CONCEPTS as a concept FAMILY, every
    member ingested) proven all the way through the unmodified
    ReverseDCFEngine snapshot resolver -- not just at the ingestion
    layer."""

    def _ingest_shares_and_net_debt(self, bundle, *, company_id: str, cik: int, accn: str, period_end: str, shares: float, ltd: float, debt_current: float, cash: float, accepted_at: dt.datetime, ingested_at: dt.datetime) -> None:
        period_start = f"{int(period_end[:4])}-01-01"
        concept_responses = {
            ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): {
                "units": {"shares": [{"start": period_start, "end": period_end, "val": shares, "accn": accn}]},
            },
            ("us-gaap", "LongTermDebtNoncurrent"): {"units": {"USD": [{"end": period_end, "val": ltd, "accn": accn}]}},
            ("us-gaap", "DebtCurrent"): {"units": {"USD": [{"end": period_end, "val": debt_current, "accn": accn}]}},
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {"units": {"USD": [{"end": period_end, "val": cash, "accn": accn}]}},
        }
        result = metric_observations_from_xbrl_facts(
            company_id=company_id, cik=cik, concept_responses=concept_responses,
            filing_accepted_at={accn: accepted_at},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=ingested_at, recorded_at=ingested_at,
        )
        # This helper deliberately omits REVENUE (ingested separately by
        # each test, via its own concept family) -- the resulting "no
        # REVENUE concept populated" skip message is expected here, not a
        # real failure; anything else is not.
        unexpected = tuple(s for s in result.skipped if not s.startswith("REVENUE:"))
        assert unexpected == (), f"unexpected skips: {unexpected}"

    def test_a_fresher_concept_lets_the_snapshot_resolver_reach_a_current_solved_result(self) -> None:
        # A company whose legacy `Revenues` tag is stale (2024) and whose
        # current, real revenue lives only under
        # `RevenueFromContractWithCustomerExcludingAssessedTax` (2025) --
        # before this fix, the 2025 figure would never have reached the
        # repository at all, and the snapshot resolver (however correct)
        # would have had nothing current to find.
        bundle = new_reverse_dcf_bundle()
        stale_revenues = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [{"start": "2024-01-01", "end": "2024-12-31", "val": 500000000, "accn": "0003333333-25-000001"}]},
            },
        }
        fresh_revenue_from_contract = {
            ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): {
                "units": {"USD": [{"start": "2025-01-01", "end": "2025-12-31", "val": 600000000, "accn": "0003333333-26-000001"}]},
            },
        }
        metric_observations_from_xbrl_facts(
            company_id="CONCEPTCO", cik=3333333, concept_responses=stale_revenues,
            filing_accepted_at={"0003333333-25-000001": utc(2025, 2, 10, 21, 0, 0)},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2025, 2, 11), recorded_at=utc(2025, 2, 11),
        )
        metric_observations_from_xbrl_facts(
            company_id="CONCEPTCO", cik=3333333, concept_responses=fresh_revenue_from_contract,
            filing_accepted_at={"0003333333-26-000001": utc(2026, 2, 10, 21, 0, 0)},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 2, 11), recorded_at=utc(2026, 2, 11),
        )
        self._ingest_shares_and_net_debt(
            bundle, company_id="CONCEPTCO", cik=3333333, accn="0003333333-26-000001", period_end="2025-12-31",
            shares=50000000, ltd=100000000, debt_current=20000000, cash=30000000,
            accepted_at=utc(2026, 2, 10, 21, 0, 0), ingested_at=utc(2026, 2, 11),
        )
        quote_response = {
            "chart": {"result": [{
                "timestamp": [int(utc(2026, 2, 12, 20, 0).timestamp())],
                "indicators": {"quote": [{"close": [15.0]}]},
            }]},
        }
        price_obs = price_observation_from_recent_quote(
            quote_response, security_id="CONCEPTCO",
            documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2026, 2, 13, 4, 0), source_locator="https://query1.finance.yahoo.com/v8/finance/chart/CONCEPTCO",
        )
        self.assertIsNotNone(price_obs)

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="CONCEPTCO", security_id="CONCEPTCO", as_of=utc(2026, 2, 14), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        # The FRESH 2025 figure was used, not the stale 2024 one -- the
        # snapshot resolver's existing "freshest complete coherent
        # snapshot" behavior now actually sees it.
        self.assertEqual(gap.assumptions["base_revenue"], 600000000.0)

    def test_genuinely_conflicting_concepts_for_the_same_period_reach_conflicting_evidence(self) -> None:
        # Two family members reporting DIFFERENT values for the IDENTICAL
        # real period -- never silently resolved by concept name or
        # recency; both real, independent claims reach the repository and
        # the existing, unmodified snapshot resolver correctly refuses
        # via CONFLICTING_EVIDENCE, exactly like any other independent-
        # claims disagreement.
        bundle = new_reverse_dcf_bundle()
        conflicting_responses = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [{"start": "2024-01-01", "end": "2024-12-31", "val": 500000000, "accn": "0004444444-25-000001"}]},
            },
            ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): {
                "units": {"USD": [{"start": "2024-01-01", "end": "2024-12-31", "val": 480000000, "accn": "0004444444-25-000001"}]},
            },
        }
        metric_observations_from_xbrl_facts(
            company_id="CONFLICTCO", cik=4444444, concept_responses=conflicting_responses,
            filing_accepted_at={"0004444444-25-000001": utc(2025, 2, 10, 21, 0, 0)},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2025, 2, 11), recorded_at=utc(2025, 2, 11),
        )
        self._ingest_shares_and_net_debt(
            bundle, company_id="CONFLICTCO", cik=4444444, accn="0004444444-25-000001", period_end="2024-12-31",
            shares=40000000, ltd=90000000, debt_current=10000000, cash=20000000,
            accepted_at=utc(2025, 2, 10, 21, 0, 0), ingested_at=utc(2025, 2, 11),
        )
        quote_response = {
            "chart": {"result": [{
                "timestamp": [int(utc(2025, 2, 12, 20, 0).timestamp())],
                "indicators": {"quote": [{"close": [15.0]}]},
            }]},
        }
        price_observation_from_recent_quote(
            quote_response, security_id="CONFLICTCO",
            documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2025, 2, 13, 4, 0), source_locator="https://query1.finance.yahoo.com/v8/finance/chart/CONFLICTCO",
        )

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="CONFLICTCO", security_id="CONFLICTCO", as_of=utc(2025, 2, 14), assumptions=assumptions,
        )

        self.assertEqual(gap.gap_status, GapStatus.CONFLICTING_EVIDENCE)
        self.assertIn("revenue", gap.uncertainty.notes)
        self.assertIn("disagree", gap.uncertainty.notes)


class SMGRealDataValidationTests(unittest.TestCase):
    """Real SEC XBRL data for Scotts Miracle-Gro Co (CIK 825542) -- the
    exact company this whole slice was written to fix. Frozen from data
    fetched directly during this task; see
    tests/point_in_time/test_market_data.py's own SMG fixtures for the
    real revenue facts this reuses."""

    def test_smg_real_revenue_is_now_current_but_a_different_input_still_legitimately_blocks_solved(self) -> None:
        from tests.point_in_time.test_market_data import (
            REAL_ACCEPTED_AT, REAL_SMG_REVENUES_STALE_RESPONSE, REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE,
        )
        bundle = new_reverse_dcf_bundle()
        metric_observations_from_xbrl_facts(
            company_id="SMG", cik=825542,
            concept_responses={
                ("us-gaap", "Revenues"): REAL_SMG_REVENUES_STALE_RESPONSE,
                ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        # The real, current FY2025 revenue is now genuinely visible and
        # would be selected as the freshest -- confirmed directly, without
        # forcing SOLVED (no diluted_shares/net_debt were ingested for
        # this exact test, deliberately -- this test is about REVENUE
        # concept-family resolution specifically, not the whole snapshot).
        current_revenue = bundle["metric_observations"].research_as_of("REVENUE", "SMG", utc(2026, 9, 27))
        self.assertEqual(len(current_revenue), 2)
        latest = max(current_revenue, key=lambda o: o.effective_at)
        self.assertEqual(latest.reported_value, 3413100000.0)
        self.assertEqual(latest.effective_at, utc(2025, 9, 30))

        # Without diluted_shares/net_debt for the same 2025-09-30 period,
        # ReverseDCFEngine correctly still refuses -- REVENUE's own
        # concept-family fix does not, and must not, force a SOLVED result
        # by itself.
        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH,
            lower_bound=-0.90, upper_bound=5.00,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.0, fixed_fcf_margin=0.15, fixed_terminal_growth=0.025,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="SMG", security_id="SMG", as_of=utc(2026, 9, 27), assumptions=assumptions,
        )
        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)


class DilutedSharesSemanticsEndToEndTests(unittest.TestCase):
    """docs/DILUTED_SHARES_SEMANTICS_AUDIT.md, proven through the real,
    unmodified ReverseDCFEngine: a company whose only share data is the
    excluded basic/instant DEI concept must fail conservatively rather
    than silently valuing off the wrong share quantity; a company with the
    correct diluted/duration concept is unaffected."""

    def test_a_company_with_only_basic_instant_shares_is_insufficient_evidence_not_a_fabricated_solve(self) -> None:
        bundle = new_reverse_dcf_bundle()
        concept_responses = dict(LIVECO_CONCEPT_RESPONSES)
        del concept_responses[("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding")]
        concept_responses[("dei", "EntityCommonStockSharesOutstanding")] = {
            "units": {"shares": [{"end": "2025-02-05", "val": 95000000, "accn": "0001111111-25-000001"}]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="ONLYINSTANTCO", cik=2222229,
            concept_responses=concept_responses,
            filing_accepted_at=LIVECO_FILING_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2025, 2, 11), recorded_at=utc(2025, 2, 11),
        )
        self.assertTrue(any(s.startswith("DILUTED_SHARES_OUTSTANDING: no concept") for s in result.skipped))
        quote_response = {
            "chart": {"result": [{
                "timestamp": [int(utc(2025, 2, 12, 20, 0).timestamp())],
                "indicators": {"quote": [{"close": [20.0]}]},
            }]},
        }
        price_observation_from_recent_quote(
            quote_response, security_id="ONLYINSTANTCO",
            documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2025, 2, 13, 4, 0), source_locator="https://query1.finance.yahoo.com/v8/finance/chart/ONLYINSTANTCO",
        )

        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.FCF_MARGIN,
            lower_bound=0.0, upper_bound=0.9,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.05, fixed_fcf_margin=0.0, fixed_terminal_growth=0.02,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="ONLYINSTANTCO", security_id="ONLYINSTANTCO", as_of=utc(2025, 2, 14), assumptions=assumptions,
        )
        # Never a fabricated SOLVED built on the wrong share-count
        # semantics -- missing correct share evidence blocks the whole
        # evaluation, exactly like any other missing fundamental.
        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)

    def test_itp_style_real_diluted_shares_concept_still_reaches_a_coherent_solved_result(self) -> None:
        # Real ITP data (Intra-Cellular Therapies is NOT this -- "ITP" here
        # is the frozen-corpus ticker for Intchains Group -- the exact
        # figures from the frozen 16-company corpus run this task's own
        # audit re-verified): WeightedAverageNumberOfDilutedSharesOutstanding
        # for FY2024, matching the SAME period as revenue/net_debt.
        # Confirms this slice's DILUTED_SHARES_CONCEPTS narrowing does not
        # disturb an already-correct, already-SOLVED corpus case.
        bundle = new_reverse_dcf_bundle()
        concept_responses = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [{"start": "2024-01-01", "end": "2024-12-31", "val": 75837943, "accn": "0001213900-25-031072"}]},
            },
            ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): {
                "units": {"shares": [{"start": "2024-01-01", "end": "2024-12-31", "val": 10065920, "accn": "0001213900-25-031072"}]},
            },
            ("us-gaap", "LongTermDebtNoncurrent"): {
                "units": {"USD": [{"end": "2024-12-31", "val": 1112904, "accn": "0001213900-25-031072"}]},
            },
            ("us-gaap", "DebtCurrent"): {
                "units": {"USD": [{"end": "2024-12-31", "val": 3559902, "accn": "0001213900-25-031072"}]},
            },
            ("us-gaap", "ShortTermBorrowings"): {
                "units": {"USD": [{"end": "2024-12-31", "val": 4451616, "accn": "0001213900-25-031072"}]},
            },
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {
                "units": {"USD": [{"end": "2024-12-31", "val": 6950576, "accn": "0001213900-25-031072"}]},
            },
        }
        result = metric_observations_from_xbrl_facts(
            company_id="ITP", cik=1358190, concept_responses=concept_responses,
            filing_accepted_at={"0001213900-25-031072": utc(2025, 3, 17, 21, 0, 0)},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        assert result.skipped == (), f"unexpected skips: {result.skipped}"
        shares_obs = bundle["metric_observations"].research_as_of("DILUTED_SHARES_OUTSTANDING", "ITP", utc(2026, 9, 27))
        self.assertEqual(len(shares_obs), 1)
        self.assertIn("WeightedAverageNumberOfDilutedSharesOutstanding", shares_obs[0].observation_id)
        self.assertEqual(shares_obs[0].effective_at, utc(2024, 12, 31))

        quote_response = {
            "chart": {"result": [{
                "timestamp": [int(utc(2026, 9, 25, 20, 0).timestamp())],
                "indicators": {"quote": [{"close": [0.16]}]},
            }]},
        }
        price_observation_from_recent_quote(
            quote_response, security_id="ITP",
            documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2026, 9, 26, 4, 0), source_locator="https://query1.finance.yahoo.com/v8/finance/chart/ITP",
        )
        assumptions = ReverseDCFAssumptions(
            target_variable=TargetVariable.REVENUE_GROWTH,
            lower_bound=-0.90, upper_bound=5.00,
            discount_rate=0.10, forecast_years=5,
            fixed_revenue_growth=0.0, fixed_fcf_margin=0.15, fixed_terminal_growth=0.025,
            model_applicability_assessment=True,
        )
        gap = bundle["engine"].evaluate(
            company_id="ITP", security_id="ITP", as_of=utc(2026, 9, 27), assumptions=assumptions,
        )
        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertEqual(gap.assumptions["diluted_shares"], 10065920.0)


if __name__ == "__main__":
    unittest.main()
