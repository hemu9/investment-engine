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
        documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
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
            documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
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
            documents=bundle["documents"], metric_observations=bundle["observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2024, 2, 11), recorded_at=utc(2024, 2, 11),
        )
        metric_observations_from_xbrl_facts(
            company_id="LIVECO", cik=1111111,
            concept_responses=concept_responses_fy2024,
            filing_accepted_at=LIVECO_FILING_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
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
            documents=bundle["documents"], metric_observations=bundle["observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
            run_id="integration-test", methodology_version="methodology_v2.4",
            ingested_at=utc(2025, 4, 21), recorded_at=utc(2025, 4, 21),
        )
        metric_observations_from_xbrl_facts(
            company_id="LIVECO", cik=1111111,
            concept_responses=concept_responses_q2,
            filing_accepted_at={"0001111111-25-000011": utc(2025, 7, 20, 21, 0, 0)},
            documents=bundle["documents"], metric_observations=bundle["observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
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


if __name__ == "__main__":
    unittest.main()
