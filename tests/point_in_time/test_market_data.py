"""Tests for `point_in_time.market_data`, per
docs/EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md and
docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md.

Fixture data: DILUTED_SHARES_OUTSTANDING and CASH_AND_EQUIVALENTS
fixtures are trimmed, real SEC XBRL companyconcept responses for Apple
Inc. (CIK 0000320193), fetched directly from data.sec.gov and reproduced
verbatim (values/accn/dates unmodified, only truncated to the handful of
entries these tests need). LONG_TERM_DEBT_NONCURRENT/DEBT_CURRENT are
realistic, SEC-response-shaped SYNTHETIC fixtures (Apple does not tag a
separate `DebtCurrent` concept), invented only to exercise the NET_DEBT
derivation path end to end -- matching this codebase's own existing
convention of synthetic fixtures for `tests/expectations/`'s real
production code.

REVENUE fixtures are real, trimmed SEC XBRL companyconcept responses for
two different real companies, chosen deliberately for what their real
period lengths demonstrate:

  - Merck & Co. (CIK 0000310158): a real FY2025 annual duration fact
    (364 days) and a real Q1 FY2026 quarter-only duration fact (89 days)
    from two DIFFERENT filings/end dates -- both cleanly classify and
    route to different metric_ids. Its real Q2 FY2026 10-Q additionally
    reports a quarter-only AND a year-to-date duration fact sharing the
    SAME period end date (2026-06-30) -- the exact real collision
    docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md investigated.
  - Apple Inc. (CIK 0000320193): a real FY2016 annual duration fact that
    is genuinely 363 days (one day outside the approved 364-366 window)
    and a real fiscal-Q1-2017 quarter that is genuinely 97 days (outside
    the approved 89-92 window), both real artifacts of Apple's own
    52/53-week retail fiscal calendar -- used here as a real (not
    synthetic) demonstration of "unclassifiable is skipped, never
    guessed."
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


# --- Real, trimmed SEC XBRL companyconcept responses ---

# Merck & Co. (CIK 310158): a real annual fact (FY2025, 364 days) and a
# real quarter-only fact (Q1 FY2026, 89 days) from two different
# accessions/end dates -- clean, no collision, both within the approved
# classification windows.
REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE = {
    "cik": 310158, "taxonomy": "us-gaap", "tag": "Revenues", "entityName": "Merck & Co., Inc.",
    "units": {"USD": [
        {"start": "2025-01-01", "end": "2025-12-31", "val": 65011000000, "accn": "0000310158-26-000063", "fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-24"},
        {"start": "2026-01-01", "end": "2026-03-31", "val": 16286000000, "accn": "0001628280-26-029802", "fy": 2026, "fp": "Q1", "form": "10-Q", "filed": "2026-05-04"},
    ]},
}

# Merck & Co.'s real Q2 FY2026 10-Q: a quarter-only fact (90 days) AND a
# year-to-date fact (181 days) sharing the exact same accession and the
# exact same period end date (2026-06-30) -- the real collision
# docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md investigated.
REAL_REVENUE_QUARTER_AND_YTD_COLLISION_RESPONSE = {
    "cik": 310158, "taxonomy": "us-gaap", "tag": "Revenues", "entityName": "Merck & Co., Inc.",
    "units": {"USD": [
        {"start": "2026-01-01", "end": "2026-06-30", "val": 32893000000, "accn": "0000310158-26-000212", "fy": 2026, "fp": "Q2", "form": "10-Q", "filed": "2026-08-07"},
        {"start": "2026-04-01", "end": "2026-06-30", "val": 16607000000, "accn": "0000310158-26-000212", "fy": 2026, "fp": "Q2", "form": "10-Q", "filed": "2026-08-07", "frame": "CY2026Q2"},
    ]},
}

# Apple Inc. (CIK 320193): real facts whose real period lengths (363 and
# 97 days -- Apple's own 52/53-week retail fiscal calendar) fall OUTSIDE
# every approved classification window. A real, not synthetic,
# demonstration of "unclassifiable is skipped, never guessed."
REAL_REVENUE_UNCLASSIFIABLE_RESPONSE = {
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
    # Real <ACCEPTANCE-DATETIME> values, fetched directly via
    # fetch_filing_accepted_at() during this task, for Merck & Co.'s real
    # FY2025 10-K, Q1 FY2026 10-Q, and Q2 FY2026 10-Q respectively.
    "0000310158-26-000063": utc(2026, 2, 24, 21, 15, 30),
    "0001628280-26-029802": utc(2026, 5, 4, 21, 10, 32),
    "0000310158-26-000212": utc(2026, 8, 7, 21, 11, 12),
}


def _new_bundle():
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    metric_observations = InMemoryMetricObservationRepository(documents, chunks)
    prices = InMemoryPriceObservationRepository(documents, chunks)
    return {"documents": documents, "chunks": chunks, "metric_observations": metric_observations, "prices": prices}


class XbrlMetricIngestionTests(unittest.TestCase):
    def test_annual_and_quarterly_facts_ending_on_different_dates_route_to_different_metric_ids(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="MRK", cik=310158,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        self.assertEqual([s for s in result.skipped if s.startswith("REVENUE")], [])
        annual = [o for o in result.observations if o.metric_id == "REVENUE"]
        quarterly = [o for o in result.observations if o.metric_id == "REVENUE_QUARTERLY"]
        self.assertEqual(len(annual), 1)
        self.assertEqual(len(quarterly), 1)
        self.assertEqual(annual[0].reported_value, 65011000000.0)
        self.assertEqual(annual[0].effective_at, utc(2025, 12, 31))
        self.assertEqual(annual[0].category, MetricValueCategory.FACT)
        self.assertEqual(quarterly[0].reported_value, 16286000000.0)
        self.assertEqual(quarterly[0].effective_at, utc(2026, 3, 31))
        self.assertEqual(result.concepts_used["REVENUE"], "us-gaap:Revenues")

    def test_quarter_and_ytd_sharing_the_same_end_date_no_longer_conflict_because_ytd_is_skipped(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="MRK", cik=310158,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUE_QUARTER_AND_YTD_COLLISION_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        # Only the quarter-only fact (90 days) is ingested; the YTD fact
        # (181 days) sharing the identical 2026-06-30 end date is skipped,
        # never forced into "REVENUE" or "REVENUE_QUARTERLY" alongside it
        # -- no VALUE_CONFLICT is possible because only one observation
        # for this period/metric_id pair is ever produced.
        self.assertEqual(len(result.observations), 1)
        obs = result.observations[0]
        self.assertEqual(obs.metric_id, "REVENUE_QUARTERLY")
        self.assertEqual(obs.reported_value, 16607000000.0)
        self.assertEqual(obs.effective_at, utc(2026, 6, 30))
        self.assertTrue(
            any("classified as YTD_HALF" in s and "2026-06-30" in s for s in result.skipped),
            result.skipped,
        )
        # And no observation at all was stored under the same effective_at
        # for the OTHER metric_id -- the two facts do not collide because
        # they never shared a metric_id/effective_at pair in the first place.
        same_period = bundle["metric_observations"].research_as_of("REVENUE", "MRK", utc(2030, 1, 1))
        self.assertEqual(same_period, ())

    def test_unclassifiable_real_duration_is_skipped_never_guessed(self) -> None:
        # Real Apple Inc. data whose real period lengths (363 and 97 days
        # -- Apple's own 52/53-week fiscal calendar) fall outside every
        # approved classification window -- a real, not synthetic, case.
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="AAPL", cik=320193,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUE_UNCLASSIFIABLE_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        self.assertEqual(result.observations, ())
        revenue_skips = [s for s in result.skipped if s.startswith("REVENUE:")]
        self.assertEqual(len(revenue_skips), 2)
        for s in revenue_skips:
            self.assertIn("classified as OTHER", s)
        self.assertEqual(bundle["metric_observations"].research_as_of("REVENUE", "AAPL", utc(2030, 1, 1)), ())
        self.assertEqual(bundle["metric_observations"].research_as_of("REVENUE_QUARTERLY", "AAPL", utc(2030, 1, 1)), ())

    def test_pit_timestamps_and_provenance_are_real_and_correct(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="MRK", cik=310158,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        obs = next(o for o in result.observations if o.metric_id == "REVENUE")
        # publicly_available_at must be the REAL filing acceptance instant,
        # never the XBRL period-end date.
        self.assertEqual(obs.publicly_available_at, REAL_ACCEPTED_AT["0000310158-26-000063"])
        self.assertNotEqual(obs.publicly_available_at.date(), obs.effective_at.date())
        # Provenance: source_id resolves to a real, stored SourceDocument.
        document = bundle["documents"].get_version(obs.source_id)
        self.assertIsNotNone(document)
        self.assertEqual(document.source_type, "SEC_XBRL_FILING")
        self.assertIn("0000310158-26-000063", document.document_location)
        self.assertIs(bundle["metric_observations"].get(obs.observation_id), obs)

    def test_missing_accepted_at_timestamp_skips_rather_than_fabricates(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="MRK", cik=310158,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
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
            company_id="MRK", cik=310158,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        first = metric_observations_from_xbrl_facts(**kwargs)
        self.assertEqual(len(first.observations), 2)  # 1 annual + 1 quarterly
        # Re-running the identical call against the same, now-populated
        # repository must not raise a duplicate-id error and must not
        # double-write -- a safe, silent no-op.
        second = metric_observations_from_xbrl_facts(**kwargs)
        self.assertEqual(second.observations, ())
        all_revenue = bundle["metric_observations"].research_as_of("REVENUE", "MRK", utc(2030, 1, 1))
        self.assertEqual(len(all_revenue), 1)
        all_quarterly = bundle["metric_observations"].research_as_of("REVENUE_QUARTERLY", "MRK", utc(2030, 1, 1))
        self.assertEqual(len(all_quarterly), 1)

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
        # DERIVED, not FACT: per docs/ENGINE_SPEC.md §3.2, net_debt is a
        # deterministic "Calculation" over three separately reported Fact
        # inputs, never itself one reported figure -- it is never
        # relabeled FACT merely to satisfy a downstream consumer.
        self.assertEqual(obs.category, MetricValueCategory.DERIVED)
        # 5,000,000,000 + 1,000,000,000 - 9,352,000,000 = -3,352,000,000
        self.assertEqual(obs.reported_value, -3352000000.0)
        self.assertIsNotNone(obs.derivation)
        self.assertEqual(len(obs.derivation.input_observation_ids), 3)
        for input_id in obs.derivation.input_observation_ids:
            self.assertIsNotNone(bundle["metric_observations"].get(input_id))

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
