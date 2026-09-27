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

    def test_mismatched_accounting_periods_block_with_insufficient_evidence(self) -> None:
        # A second, real-shaped NET_DEBT snapshot for a LATER period
        # (2025-06-30) is ingested for the same company -- as of a query
        # time after that later filing, NET_DEBT resolves to 2025-06-30
        # while REVENUE/DILUTED_SHARES_OUTSTANDING still resolve to
        # 2024-12-31 (no newer annual revenue was ever ingested). The gate
        # must block this exactly as it blocked the real OPTT/CNVS
        # mismatch, reusing GapStatus.INSUFFICIENT_EVIDENCE.
        bundle = new_reverse_dcf_bundle()
        _ingest_liveco_metrics(bundle)

        later_net_debt_responses = {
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
            concept_responses=later_net_debt_responses,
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

        self.assertEqual(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIn("different accounting periods", gap.uncertainty.notes)
        self.assertIn("2024-12-31", gap.uncertainty.notes)
        self.assertIn("2025-06-30", gap.uncertainty.notes)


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


if __name__ == "__main__":
    unittest.main()
