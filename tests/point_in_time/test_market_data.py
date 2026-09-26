"""Tests for `point_in_time.market_data`, per
docs/EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md.

Fixture data: REVENUE, DILUTED_SHARES_OUTSTANDING, and
CASH_AND_EQUIVALENTS fixtures are trimmed, real SEC XBRL companyconcept
responses for Apple Inc. (CIK 0000320193), fetched directly from
data.sec.gov and reproduced verbatim (values/accn/dates unmodified,
only truncated to the handful of entries these tests need).
LONG_TERM_DEBT_NONCURRENT/DEBT_CURRENT are realistic, SEC-response-
shaped SYNTHETIC fixtures (Apple does not tag a separate `DebtCurrent`
concept), invented only to exercise the NET_DEBT derivation path end to
end -- matching this codebase's own existing convention of synthetic
fixtures for `tests/expectations/`'s real production code.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.point_in_time.market_data import (
    metric_observations_from_xbrl_facts,
    price_observation_from_recent_quote,
)
from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository, MetricValueCategory
from investment_engine.repricing.enums import PriceAdjustmentBasis
from investment_engine.repricing.prices import InMemoryPriceObservationRepository


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


# --- Real, trimmed SEC XBRL companyconcept responses (Apple Inc., CIK 320193) ---

REAL_REVENUES_RESPONSE = {
    "cik": 320193, "taxonomy": "us-gaap", "tag": "Revenues", "entityName": "Apple Inc.",
    "units": {"USD": [
        {"start": "2015-09-27", "end": "2016-09-24", "val": 215639000000, "accn": "0000320193-18-000145", "fy": 2018, "fp": "FY", "form": "10-K", "filed": "2018-11-05"},
        {"start": "2016-09-25", "end": "2016-12-31", "val": 78351000000, "accn": "0000320193-18-000145", "fy": 2018, "fp": "FY", "form": "10-K", "filed": "2018-11-05"},
    ]},
}

REAL_CASH_RESPONSE = {
    "cik": 320193, "taxonomy": "us-gaap", "tag": "CashAndCashEquivalentsAtCarryingValue", "entityName": "Apple Inc.",
    "units": {"USD": [
        {"end": "2006-09-30", "val": 6392000000, "accn": "0001193125-09-214859", "fy": 2009, "fp": "FY", "form": "10-K", "filed": "2009-10-27"},
        {"end": "2007-09-29", "val": 9352000000, "accn": "0001193125-09-153165", "fy": 2009, "fp": "Q3", "form": "10-Q", "filed": "2009-07-22"},
    ]},
}

REAL_DILUTED_SHARES_RESPONSE = {
    "cik": 320193, "taxonomy": "us-gaap", "tag": "WeightedAverageNumberOfDilutedSharesOutstanding", "entityName": "Apple Inc.",
    "units": {"shares": [
        {"start": "2006-10-01", "end": "2007-09-29", "val": 889292000, "accn": "0001193125-09-214859", "fy": 2009, "fp": "FY", "form": "10-K", "filed": "2009-10-27"},
    ]},
}

# Synthetic, SEC-response-shaped fixtures for the NET_DEBT derivation path
# only -- Apple does not tag DebtCurrent separately. Deliberately shares
# the exact same accn/end as REAL_CASH_RESPONSE's own 2007-09-29 entry so
# all three components co-occur for one real accession/period.
SYNTHETIC_LONG_TERM_DEBT_RESPONSE = {
    "cik": 999999, "taxonomy": "us-gaap", "tag": "LongTermDebtNoncurrent", "entityName": "Synthetic Test Co.",
    "units": {"USD": [
        {"end": "2007-09-29", "val": 5000000000, "accn": "0001193125-09-153165", "fy": 2009, "fp": "Q3", "form": "10-Q", "filed": "2009-07-22"},
    ]},
}
SYNTHETIC_CURRENT_DEBT_RESPONSE = {
    "cik": 999999, "taxonomy": "us-gaap", "tag": "DebtCurrent", "entityName": "Synthetic Test Co.",
    "units": {"USD": [
        {"end": "2007-09-29", "val": 1000000000, "accn": "0001193125-09-153165", "fy": 2009, "fp": "Q3", "form": "10-Q", "filed": "2009-07-22"},
    ]},
}

REAL_ACCEPTED_AT = {
    "0000320193-18-000145": utc(2018, 11, 5, 21, 30, 0),
    "0001193125-09-214859": utc(2009, 10, 27, 21, 0, 0),
    "0001193125-09-153165": utc(2009, 7, 22, 21, 0, 0),
}


def _new_bundle():
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    metric_observations = InMemoryMetricObservationRepository(documents, chunks)
    prices = InMemoryPriceObservationRepository(documents, chunks)
    return {"documents": documents, "chunks": chunks, "metric_observations": metric_observations, "prices": prices}


class XbrlMetricIngestionTests(unittest.TestCase):
    def test_real_revenue_response_produces_valid_metric_observations(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="AAPL", cik=320193,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUES_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        revenue_obs = [o for o in result.observations if o.metric_id == "REVENUE"]
        self.assertEqual(len(revenue_obs), 2)
        self.assertEqual(result.concepts_used["REVENUE"], "us-gaap:Revenues")
        first = revenue_obs[0]
        self.assertEqual(first.company_id, "AAPL")
        self.assertEqual(first.category, MetricValueCategory.FACT)
        self.assertEqual(first.reported_value, 215639000000.0)
        self.assertEqual(first.effective_at, utc(2016, 9, 24))

    def test_pit_timestamps_and_provenance_are_real_and_correct(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="AAPL", cik=320193,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUES_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        obs = result.observations[0]
        # publicly_available_at must be the REAL filing acceptance instant,
        # never the XBRL period-end date.
        self.assertEqual(obs.publicly_available_at, REAL_ACCEPTED_AT["0000320193-18-000145"])
        self.assertNotEqual(obs.publicly_available_at.date(), obs.effective_at.date())
        # Provenance: source_id resolves to a real, stored SourceDocument.
        document = bundle["documents"].get_version(obs.source_id)
        self.assertIsNotNone(document)
        self.assertEqual(document.source_type, "SEC_XBRL_FILING")
        self.assertIn("0000320193-18-000145", document.document_location)
        self.assertIs(bundle["metric_observations"].get(obs.observation_id), obs)

    def test_missing_accepted_at_timestamp_skips_rather_than_fabricates(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="AAPL", cik=320193,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUES_RESPONSE},
            filing_accepted_at={},  # no real accepted-at timestamps supplied at all
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        self.assertEqual(result.observations, ())
        self.assertTrue(any("no real filing_accepted_at timestamp" in s for s in result.skipped))

    def test_missing_xbrl_concept_does_not_fabricate_an_observation(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="AAPL", cik=320193,
            concept_responses={},  # nothing fetched/present at all
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        self.assertEqual(result.observations, ())
        self.assertTrue(any(s.startswith("REVENUE: no concept") for s in result.skipped))
        self.assertTrue(any(s.startswith("DILUTED_SHARES_OUTSTANDING: no concept") for s in result.skipped))
        self.assertTrue(any(s.startswith("NET_DEBT:") for s in result.skipped))

    def test_replay_over_an_already_populated_repository_is_idempotent(self) -> None:
        bundle = _new_bundle()
        kwargs = dict(
            company_id="AAPL", cik=320193,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUES_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        first = metric_observations_from_xbrl_facts(**kwargs)
        self.assertEqual(len(first.observations), 2)
        # Re-running the identical call against the same, now-populated
        # repository must not raise a duplicate-id error and must not
        # double-write -- a safe, silent no-op.
        second = metric_observations_from_xbrl_facts(**kwargs)
        self.assertEqual(second.observations, ())
        all_revenue = bundle["metric_observations"].research_as_of("REVENUE", "AAPL", utc(2030, 1, 1))
        self.assertEqual(len(all_revenue), 2)

    def test_net_debt_is_derived_only_when_all_three_components_co_occur(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="SYN", cik=999999,
            concept_responses={
                ("us-gaap", "LongTermDebtNoncurrent"): SYNTHETIC_LONG_TERM_DEBT_RESPONSE,
                ("us-gaap", "DebtCurrent"): SYNTHETIC_CURRENT_DEBT_RESPONSE,
                ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): REAL_CASH_RESPONSE,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        net_debt_obs = [o for o in result.observations if o.metric_id == "NET_DEBT"]
        self.assertEqual(len(net_debt_obs), 1)
        obs = net_debt_obs[0]
        # FACT, not DERIVED: ReverseDCFEngine only ever resolves
        # FACT-category observations for its four inputs, so NET_DEBT must
        # be FACT to be consumable by that unmodified engine -- sourced
        # from the same real filing document as its three components.
        self.assertEqual(obs.category, MetricValueCategory.FACT)
        # 5,000,000,000 + 1,000,000,000 - 9,352,000,000 = -3,352,000,000
        self.assertEqual(obs.reported_value, -3352000000.0)
        self.assertIsNone(obs.derivation)
        document = bundle["documents"].get_version(obs.source_id)
        self.assertIsNotNone(document)
        self.assertEqual(document.source_type, "SEC_XBRL_FILING")
        # The three real components remain independently stored and
        # inspectable, even though NET_DEBT itself is not a DERIVED
        # observation referencing them.
        component_ids = [o.observation_id for o in result.observations if o.metric_id != "NET_DEBT"]
        for component_id in component_ids:
            self.assertIsNotNone(bundle["metric_observations"].get(component_id))

    def test_net_debt_not_produced_when_a_component_is_missing(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="SYN", cik=999999,
            concept_responses={
                ("us-gaap", "LongTermDebtNoncurrent"): SYNTHETIC_LONG_TERM_DEBT_RESPONSE,
                ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): REAL_CASH_RESPONSE,
                # DebtCurrent deliberately omitted entirely.
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        net_debt_obs = [o for o in result.observations if o.metric_id == "NET_DEBT"]
        self.assertEqual(net_debt_obs, [])
        self.assertTrue(any("missing component concept" in s for s in result.skipped))


class PriceQuoteIngestionTests(unittest.TestCase):
    def _quote_response(self, timestamps, closes):
        return {"chart": {"result": [{"timestamp": timestamps, "indicators": {"quote": [{"close": closes}]}}]}}

    def test_valid_unadjusted_price_observation_is_produced(self) -> None:
        bundle = _new_bundle()
        ts0 = int(utc(2026, 9, 24, 20, 0).timestamp())
        ts1 = int(utc(2026, 9, 25, 20, 0).timestamp())
        response = self._quote_response([ts0, ts1], [22.5, 23.0])
        obs = price_observation_from_recent_quote(
            response, security_id="VTGN", documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2026, 9, 26, 4, 0), source_locator="https://example.com/quote/VTGN",
        )
        self.assertIsNotNone(obs)
        self.assertEqual(obs.security_id, "VTGN")
        self.assertEqual(obs.close_price, 23.0)
        self.assertEqual(obs.trading_date, dt.date(2026, 9, 25))
        self.assertEqual(obs.adjustment_basis, PriceAdjustmentBasis.UNADJUSTED)
        self.assertIs(bundle["prices"].get(obs.observation_id), obs)

    def test_only_the_most_recent_bar_is_produced_never_older_bars(self) -> None:
        bundle = _new_bundle()
        ts0 = int(utc(2026, 9, 20, 20, 0).timestamp())
        ts1 = int(utc(2026, 9, 25, 20, 0).timestamp())
        response = self._quote_response([ts0, ts1], [100.0, 105.0])
        obs = price_observation_from_recent_quote(
            response, security_id="KBH", documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2026, 9, 26, 4, 0), source_locator="https://example.com/quote/KBH",
        )
        self.assertEqual(obs.close_price, 105.0)
        self.assertEqual(obs.trading_date, dt.date(2026, 9, 25))

    def test_trailing_null_close_is_skipped_in_favor_of_the_last_real_bar(self) -> None:
        bundle = _new_bundle()
        ts0 = int(utc(2026, 9, 24, 20, 0).timestamp())
        ts1 = int(utc(2026, 9, 25, 20, 0).timestamp())
        response = self._quote_response([ts0, ts1], [50.0, None])
        obs = price_observation_from_recent_quote(
            response, security_id="KBH", documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2026, 9, 26, 4, 0), source_locator="https://example.com/quote/KBH",
        )
        self.assertEqual(obs.close_price, 50.0)
        self.assertEqual(obs.trading_date, dt.date(2026, 9, 24))

    def test_no_usable_bar_produces_nothing(self) -> None:
        bundle = _new_bundle()
        response = self._quote_response([], [])
        obs = price_observation_from_recent_quote(
            response, security_id="KBH", documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2026, 9, 26, 4, 0), source_locator="https://example.com/quote/KBH",
        )
        self.assertIsNone(obs)

    def test_replay_is_idempotent(self) -> None:
        bundle = _new_bundle()
        ts0 = int(utc(2026, 9, 25, 20, 0).timestamp())
        response = self._quote_response([ts0], [23.0])
        kwargs = dict(
            documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2026, 9, 26, 4, 0), source_locator="https://example.com/quote/VTGN",
        )
        first = price_observation_from_recent_quote(response, security_id="VTGN", **kwargs)
        self.assertIsNotNone(first)
        second = price_observation_from_recent_quote(response, security_id="VTGN", **kwargs)
        self.assertIsNone(second)
        self.assertIs(bundle["prices"].get(first.observation_id), first)

    def test_adjusted_price_basis_is_never_silently_asserted(self) -> None:
        # The producer itself only ever constructs UNADJUSTED
        # PriceObservations (see module docstring for why this is
        # honest); this test documents that guarantee directly against
        # the real PriceObservation invariant that would reject an
        # unsuitable basis downstream in ReverseDCFEngine.
        bundle = _new_bundle()
        ts0 = int(utc(2026, 9, 25, 20, 0).timestamp())
        response = self._quote_response([ts0], [23.0])
        obs = price_observation_from_recent_quote(
            response, security_id="VTGN", documents=bundle["documents"], prices=bundle["prices"],
            fetched_at=utc(2026, 9, 26, 4, 0), source_locator="https://example.com/quote/VTGN",
        )
        self.assertEqual(obs.adjustment_basis, PriceAdjustmentBasis.UNADJUSTED)
        self.assertNotEqual(obs.adjustment_basis, PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY)
        self.assertNotEqual(obs.adjustment_basis, PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED)


if __name__ == "__main__":
    unittest.main()
