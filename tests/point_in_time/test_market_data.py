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
  - Scotts Miracle-Gro Co (CIK 0000825542): the real motivating case for
    this session's concept-FAMILY fix. Its real `us-gaap:Revenues` tag
    has reported nothing since FY2015 ($3,016,500,000, accession
    0001546380-15-000033); its real
    `us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax` tag
    carries its real, current FY2025 figure ($3,413,100,000, accession
    0000825542-25-000022, filed 2025-11-25) -- two economically
    equivalent alternate concepts (a pre-/post-ASC-606 tag-name
    transition), never meant to be summed, used here to prove the fresh
    concept's real data is no longer permanently hidden by the stale
    one's mere presence.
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

# Merck & Co.'s real WeightedAverageNumberOfDilutedSharesOutstanding for the
# exact same two real filings/periods as REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE
# above -- used to confirm the diluted-shares duration classifier (ANNUAL vs
# QUARTER) works identically to REVENUE's, per
# docs/DILUTED_SHARES_SEMANTICS_AUDIT.md.
REAL_DILUTED_SHARES_ANNUAL_AND_QUARTERLY_RESPONSE = {
    "cik": 310158, "taxonomy": "us-gaap", "tag": "WeightedAverageNumberOfDilutedSharesOutstanding", "entityName": "Merck & Co., Inc.",
    "units": {"shares": [
        {"start": "2025-01-01", "end": "2025-12-31", "val": 2507000000, "accn": "0000310158-26-000063", "fy": 2025, "fp": "FY", "form": "10-K", "filed": "2026-02-24"},
        {"start": "2026-01-01", "end": "2026-03-31", "val": 2472000000, "accn": "0001628280-26-029802", "fy": 2026, "fp": "Q1", "form": "10-Q", "filed": "2026-05-04"},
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

# Scotts Miracle-Gro Co (CIK 825542): real, stale `Revenues` fact (nothing
# reported since FY2015) and real, current
# `RevenueFromContractWithCustomerExcludingAssessedTax` fact (FY2025) --
# the real motivating case for this task's concept-family fix.
REAL_SMG_REVENUES_STALE_RESPONSE = {
    "cik": 825542, "taxonomy": "us-gaap", "tag": "Revenues", "entityName": "Scotts Miracle-Gro Co",
    "units": {"USD": [
        {"start": "2014-10-01", "end": "2015-09-30", "val": 3016500000, "accn": "0001546380-15-000033", "fy": 2015, "fp": "FY", "form": "10-K", "filed": "2015-11-24"},
    ]},
}
REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE = {
    "cik": 825542, "taxonomy": "us-gaap", "tag": "RevenueFromContractWithCustomerExcludingAssessedTax", "entityName": "Scotts Miracle-Gro Co",
    "units": {"USD": [
        {"start": "2024-10-01", "end": "2025-09-30", "val": 3413100000, "accn": "0000825542-25-000022", "fy": 2025, "fp": "FY", "form": "10-K", "filed": "2025-11-25"},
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
    # Real <ACCEPTANCE-DATETIME> values for SMG's real FY2015 10-K and
    # real FY2025 10-K.
    "0001546380-15-000033": utc(2015, 11, 24, 21, 15, 21),
    "0000825542-25-000022": utc(2025, 11, 25, 21, 57, 4),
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

    def test_quarter_and_ytd_sharing_the_same_end_date_no_longer_conflict_because_ytd_gets_its_own_metric_id(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="MRK", cik=310158,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUE_QUARTER_AND_YTD_COLLISION_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        # Both the quarter-only fact (90 days) and the YTD fact (181 days)
        # sharing the identical 2026-06-30 end date are now ingested --
        # docs/REVENUE_TTM_CONSTRUCTION_REVIEW.md: YTD facts are no longer
        # discarded, only kept out of "REVENUE"/"REVENUE_QUARTERLY" -- no
        # VALUE_CONFLICT is possible because they are stored under two
        # DIFFERENT metric_ids, never colliding.
        self.assertEqual(len(result.observations), 2)
        quarterly = next(o for o in result.observations if o.metric_id == "REVENUE_QUARTERLY")
        ytd_half = next(o for o in result.observations if o.metric_id == "REVENUE_YTD_HALF")
        self.assertEqual(quarterly.reported_value, 16607000000.0)
        self.assertEqual(quarterly.effective_at, utc(2026, 6, 30))
        self.assertEqual(ytd_half.reported_value, 32893000000.0)
        self.assertEqual(ytd_half.effective_at, utc(2026, 6, 30))
        # No fact at all was stored under the ANNUAL "REVENUE" metric_id --
        # the two facts do not collide because they never shared a
        # metric_id/effective_at pair in the first place.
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

    def test_net_debt_is_derived_from_noncurrent_alone_plus_whatever_current_concepts_are_actually_present(self) -> None:
        # LongTermDebtNoncurrent, unlike a lone generic LongTermDebt, is
        # unambiguous by XBRL definition (it already excludes current
        # maturities), so it is trusted on its own; DebtCurrent is omitted
        # here entirely -- the resulting NET_DEBT correctly reflects only
        # the components that were ACTUALLY reported (Noncurrent - Cash),
        # never a fabricated $0 standing in for the omitted DebtCurrent.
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
        self.assertEqual(len(net_debt_obs), 1)
        obs = net_debt_obs[0]
        # 5,000,000,000 - 9,352,000,000 = -4,352,000,000 -- no DebtCurrent
        # contribution at all, not a fabricated $0 one.
        self.assertEqual(obs.reported_value, -4352000000.0)
        self.assertEqual(len(obs.derivation.input_observation_ids), 2)

    def test_net_debt_not_produced_when_no_long_term_debt_concept_exists_at_all(self) -> None:
        # "Missing debt must never be interpreted as zero": with NEITHER
        # LongTermDebtNoncurrent NOR the generic LongTermDebt reported at
        # all, a lone DebtCurrent + cash must never be silently treated as
        # "the whole capital structure" -- NET_DEBT is simply not produced.
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="SYN", cik=999999,
            concept_responses={
                ("us-gaap", "DebtCurrent"): SYNTHETIC_CURRENT_DEBT_RESPONSE,
                ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): REAL_CASH_RESPONSE,
                # No LongTermDebtNoncurrent, no LongTermDebt, no total tag.
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        net_debt_obs = [o for o in result.observations if o.metric_id == "NET_DEBT"]
        self.assertEqual(net_debt_obs, [])

    def test_net_debt_total_debt_concept_is_trusted_alone(self) -> None:
        # A single, independently-reported aggregate tag
        # (DebtLongtermAndShorttermCombinedAmount) is a real general
        # concept some filers use (docs/NET_DEBT_LIVE_DATA_FEASIBILITY_REVIEW.md,
        # confirmed real for Heartland Express) -- trusted alone, never
        # summed with anything else.
        bundle = _new_bundle()
        total_debt_response = {
            "cik": 999998, "taxonomy": "us-gaap", "tag": "DebtLongtermAndShorttermCombinedAmount",
            "units": {"USD": [{"end": "2007-09-29", "val": 6000000000, "accn": "0001193125-09-153165"}]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="SYN2", cik=999998,
            concept_responses={
                ("us-gaap", "DebtLongtermAndShorttermCombinedAmount"): total_debt_response,
                ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): REAL_CASH_RESPONSE,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        net_debt_obs = [o for o in result.observations if o.metric_id == "NET_DEBT"]
        self.assertEqual(len(net_debt_obs), 1)
        # 6,000,000,000 - 9,352,000,000 = -3,352,000,000
        self.assertEqual(net_debt_obs[0].reported_value, -3352000000.0)
        self.assertEqual(len(net_debt_obs[0].derivation.input_observation_ids), 2)

    def test_net_debt_generic_long_term_debt_alone_is_ambiguous_and_skipped(self) -> None:
        # No LongTermDebtNoncurrent, no total tag, and no corroborating
        # current/additional debt concept at all -- a lone generic
        # LongTermDebt's own scope (does it already include current
        # maturities?) cannot be determined from concept presence alone.
        bundle = _new_bundle()
        generic_only_response = {
            "cik": 999998, "taxonomy": "us-gaap", "tag": "LongTermDebt",
            "units": {"USD": [{"end": "2007-09-29", "val": 6000000000, "accn": "0001193125-09-153165"}]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="SYN2", cik=999998,
            concept_responses={
                ("us-gaap", "LongTermDebt"): generic_only_response,
                ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): REAL_CASH_RESPONSE,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        self.assertEqual([o for o in result.observations if o.metric_id == "NET_DEBT"], [])
        self.assertTrue(any("no corroborating current/additional debt concept" in s for s in result.skipped))

    def test_net_debt_generic_long_term_debt_with_exactly_one_corroborator_is_derived(self) -> None:
        # Mirrors OPTT's own real, corrected data
        # (docs/NET_DEBT_LIVE_DATA_FEASIBILITY_REVIEW.md): a lone generic
        # LongTermDebt tag accompanied by EXACTLY ONE distinct
        # current/additional debt concept is trusted -- minimal compounded
        # uncertainty, nothing else to conflate it with.
        bundle = _new_bundle()
        generic_response = {
            "cik": 999998, "taxonomy": "us-gaap", "tag": "LongTermDebt",
            "units": {"USD": [{"end": "2007-09-29", "val": 12012000, "accn": "0001193125-09-153165"}]},
        }
        convertible_response = {
            "cik": 999998, "taxonomy": "us-gaap", "tag": "ConvertibleNotesPayableCurrent",
            "units": {"USD": [{"end": "2007-09-29", "val": 10428000, "accn": "0001193125-09-153165"}]},
        }
        cash_response = {
            "cik": 999998, "taxonomy": "us-gaap", "tag": "CashAndCashEquivalentsAtCarryingValue",
            "units": {"USD": [{"end": "2007-09-29", "val": 8719000, "accn": "0001193125-09-153165"}]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="SYN2", cik=999998,
            concept_responses={
                ("us-gaap", "LongTermDebt"): generic_response,
                ("us-gaap", "ConvertibleNotesPayableCurrent"): convertible_response,
                ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): cash_response,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        net_debt_obs = [o for o in result.observations if o.metric_id == "NET_DEBT"]
        self.assertEqual(len(net_debt_obs), 1)
        # 12,012,000 + 10,428,000 - 8,719,000 = 13,721,000 -- the corrected,
        # coherent, POSITIVE net-debt sign OPTT's own real data produces,
        # the opposite sign from the withdrawn, temporally-incoherent
        # -8,304,941 figure the un-fixed engine actually returned.
        self.assertEqual(net_debt_obs[0].reported_value, 13721000.0)

    def test_net_debt_generic_long_term_debt_with_multiple_corroborators_is_ambiguous(self) -> None:
        # Mirrors SAFX's own real data (docs/NET_DEBT_LIVE_DATA_FEASIBILITY_REVIEW.md):
        # a lone generic LongTermDebt tag accompanied by TWO OR MORE
        # simultaneous current/additional debt concepts is left ambiguous
        # -- no general rule can confirm they are additive rather than
        # overlapping without reading the filing's own footnotes. No
        # issuer-specific handling is introduced to resolve this.
        bundle = _new_bundle()
        generic_response = {
            "cik": 999998, "taxonomy": "us-gaap", "tag": "LongTermDebt",
            "units": {"USD": [{"end": "2007-09-29", "val": 124014960, "accn": "0001193125-09-153165"}]},
        }
        debt_current_response = {
            "cik": 999998, "taxonomy": "us-gaap", "tag": "DebtCurrent",
            "units": {"USD": [{"end": "2007-09-29", "val": 176169, "accn": "0001193125-09-153165"}]},
        }
        lease_response = {
            "cik": 999998, "taxonomy": "us-gaap", "tag": "FinanceLeaseLiabilityNoncurrent",
            "units": {"USD": [{"end": "2007-09-29", "val": 132806188, "accn": "0001193125-09-153165"}]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="SYN2", cik=999998,
            concept_responses={
                ("us-gaap", "LongTermDebt"): generic_response,
                ("us-gaap", "DebtCurrent"): debt_current_response,
                ("us-gaap", "FinanceLeaseLiabilityNoncurrent"): lease_response,
                ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): REAL_CASH_RESPONSE,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        self.assertEqual([o for o in result.observations if o.metric_id == "NET_DEBT"], [])
        self.assertTrue(any("cannot confirm they are additive rather than overlapping" in s for s in result.skipped))

    def test_net_debt_prefers_unrestricted_cash_over_restricted_inclusive(self) -> None:
        # Real HTLD data shows these can genuinely differ ($18.475M vs.
        # $31.445M for the identical date) -- restricted cash is not
        # economically available to service debt, so the plain,
        # unrestricted-only tag must be preferred whenever both are
        # reported for the same period, never summed.
        bundle = _new_bundle()
        plain_cash_response = {
            "cik": 999998, "taxonomy": "us-gaap", "tag": "CashAndCashEquivalentsAtCarryingValue",
            "units": {"USD": [{"end": "2007-09-29", "val": 18475000, "accn": "0001193125-09-153165"}]},
        }
        restricted_inclusive_response = {
            "cik": 999998, "taxonomy": "us-gaap", "tag": "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
            "units": {"USD": [{"end": "2007-09-29", "val": 31445000, "accn": "0001193125-09-153165"}]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="SYN2", cik=999998,
            concept_responses={
                ("us-gaap", "LongTermDebtNoncurrent"): SYNTHETIC_LONG_TERM_DEBT_RESPONSE,
                ("us-gaap", "DebtCurrent"): SYNTHETIC_CURRENT_DEBT_RESPONSE,
                ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): plain_cash_response,
                ("us-gaap", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"): restricted_inclusive_response,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        net_debt_obs = [o for o in result.observations if o.metric_id == "NET_DEBT"]
        self.assertEqual(len(net_debt_obs), 1)
        # 5,000,000,000 + 1,000,000,000 - 18,475,000 (unrestricted, NOT
        # the 31,445,000 restricted-inclusive figure) = 5,981,525,000
        self.assertEqual(net_debt_obs[0].reported_value, 5981525000.0)

    def test_diluted_shares_quarter_and_ytd_no_longer_conflict(self) -> None:
        # The identical real MRK Q2 FY2026 collision REAL_REVENUE_QUARTER_AND_YTD_COLLISION_RESPONSE
        # demonstrates for REVENUE, now confirmed for DILUTED_SHARES_OUTSTANDING
        # (docs/EXPECTATIONS_INPUT_COHERENCE_REVIEW.md): a quarter-only and
        # a year-to-date-cumulative weighted-average-diluted-shares fact
        # sharing one period end date must not collide.
        bundle = _new_bundle()
        shares_collision_response = {
            "cik": 310158, "taxonomy": "us-gaap", "tag": "WeightedAverageNumberOfDilutedSharesOutstanding",
            "units": {"shares": [
                {"start": "2026-01-01", "end": "2026-06-30", "val": 2471000000, "accn": "0000310158-26-000212"},
                {"start": "2026-04-01", "end": "2026-06-30", "val": 2470000000, "accn": "0000310158-26-000212"},
            ]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="MRK", cik=310158,
            concept_responses={("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): shares_collision_response},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        self.assertEqual(len(result.observations), 1)
        obs = result.observations[0]
        self.assertEqual(obs.metric_id, "DILUTED_SHARES_OUTSTANDING_QUARTERLY")
        self.assertEqual(obs.reported_value, 2470000000.0)
        self.assertTrue(any("classified as YTD_HALF" in s for s in result.skipped))
        same_period = bundle["metric_observations"].research_as_of("DILUTED_SHARES_OUTSTANDING", "MRK", utc(2030, 1, 1))
        self.assertEqual(same_period, ())


class DilutedSharesSemanticsTests(unittest.TestCase):
    """docs/DILUTED_SHARES_SEMANTICS_AUDIT.md: `dei:EntityCommonStockSharesOutstanding`
    (a BASIC, INSTANT, cover-page-dated count) is not a genuine substitute
    for `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding` (a
    DILUTED, DURATION, fiscal-period-matched count) -- ReverseDCF's
    `equity_value / diluted_shares` divides an equity value by a share
    count that must be on the same diluted, per-period basis as the
    revenue/net_debt it is compared against. DILUTED_SHARES_CONCEPTS was
    narrowed to the single genuine concept; these tests prove the excluded
    concept can never re-enter as a silent substitute."""

    def test_basic_instant_shares_are_not_ingested_as_diluted_duration_shares(self) -> None:
        # dei:EntityCommonStockSharesOutstanding is no longer a member of
        # DILUTED_SHARES_CONCEPTS at all -- even if a caller supplies it,
        # it must not be silently absorbed as DILUTED_SHARES_OUTSTANDING.
        bundle = _new_bundle()
        instant_shares_response = {
            "cik": 320193, "taxonomy": "dei", "tag": "EntityCommonStockSharesOutstanding",
            "units": {"shares": [{"end": "2007-09-29", "val": 889292000, "accn": "0001193125-09-214859"}]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="AAPL", cik=320193,
            concept_responses={("dei", "EntityCommonStockSharesOutstanding"): instant_shares_response},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        self.assertEqual(result.observations, ())
        self.assertTrue(
            any(s.startswith("DILUTED_SHARES_OUTSTANDING: no concept") for s in result.skipped), result.skipped,
        )
        self.assertEqual(bundle["metric_observations"].research_as_of("DILUTED_SHARES_OUTSTANDING", "AAPL", utc(2030, 1, 1)), ())

    def test_weighted_average_diluted_shares_retain_correct_annual_and_quarterly_classification(self) -> None:
        # The identical real MRK FY2025-annual/Q1-FY2026-quarterly split
        # REVENUE already demonstrates, now confirmed for the sole
        # remaining DILUTED_SHARES_CONCEPTS member: real diluted-share
        # duration facts still classify correctly with the DEI concept
        # gone.
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="MRK", cik=310158,
            concept_responses={
                ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): REAL_DILUTED_SHARES_ANNUAL_AND_QUARTERLY_RESPONSE,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        self.assertEqual([s for s in result.skipped if s.startswith("DILUTED_SHARES_OUTSTANDING")], [])
        annual = [o for o in result.observations if o.metric_id == "DILUTED_SHARES_OUTSTANDING"]
        quarterly = [o for o in result.observations if o.metric_id == "DILUTED_SHARES_OUTSTANDING_QUARTERLY"]
        self.assertEqual(len(annual), 1)
        self.assertEqual(len(quarterly), 1)
        self.assertEqual(annual[0].reported_value, 2507000000.0)
        self.assertEqual(annual[0].effective_at, utc(2025, 12, 31))
        self.assertEqual(annual[0].category, MetricValueCategory.FACT)
        self.assertEqual(quarterly[0].reported_value, 2472000000.0)
        self.assertEqual(quarterly[0].effective_at, utc(2026, 3, 31))
        self.assertEqual(result.concepts_used["DILUTED_SHARES_OUTSTANDING"], "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding")

    def test_pit_cutoff_hides_a_future_diluted_shares_fact(self) -> None:
        bundle = _new_bundle()
        metric_observations_from_xbrl_facts(
            company_id="MRK", cik=310158,
            concept_responses={
                ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): REAL_DILUTED_SHARES_ANNUAL_AND_QUARTERLY_RESPONSE,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        # The FY2025 10-K's real acceptance instant.
        annual_filed_at = REAL_ACCEPTED_AT["0000310158-26-000063"]
        before = annual_filed_at - dt.timedelta(seconds=1)
        after = annual_filed_at + dt.timedelta(seconds=1)
        self.assertEqual(bundle["metric_observations"].research_as_of("DILUTED_SHARES_OUTSTANDING", "MRK", before), ())
        visible_after = bundle["metric_observations"].research_as_of("DILUTED_SHARES_OUTSTANDING", "MRK", after)
        self.assertEqual(len(visible_after), 1)
        self.assertEqual(visible_after[0].reported_value, 2507000000.0)

    def test_concept_ordering_cannot_change_semantic_share_type(self) -> None:
        # Even if a caller supplies the excluded instant/basic concept
        # ALONGSIDE the real duration/diluted concept, in either dict
        # insertion order, only the duration concept's fact becomes
        # DILUTED_SHARES_OUTSTANDING.
        instant_shares_response = {
            "cik": 320193, "taxonomy": "dei", "tag": "EntityCommonStockSharesOutstanding",
            "units": {"shares": [{"end": "2007-09-29", "val": 889292000, "accn": "0001193125-09-214859"}]},
        }
        duration_response = {
            "cik": 320193, "taxonomy": "us-gaap", "tag": "WeightedAverageNumberOfDilutedSharesOutstanding",
            "units": {"shares": [{"start": "2025-01-01", "end": "2025-12-31", "val": 2507000000, "accn": "0000310158-26-000063"}]},
        }
        orderings = (
            {
                ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): duration_response,
                ("dei", "EntityCommonStockSharesOutstanding"): instant_shares_response,
            },
            {
                ("dei", "EntityCommonStockSharesOutstanding"): instant_shares_response,
                ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): duration_response,
            },
        )
        for concept_responses in orderings:
            bundle = _new_bundle()
            result = metric_observations_from_xbrl_facts(
                company_id="MIXED", cik=999994, concept_responses=concept_responses,
                filing_accepted_at=REAL_ACCEPTED_AT,
                documents=bundle["documents"], metric_observations=bundle["metric_observations"],
                run_id="r", methodology_version="methodology_v2.4",
                ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
            )
            self.assertEqual(len(result.observations), 1, concept_responses)
            self.assertEqual(result.observations[0].reported_value, 2507000000.0)
            self.assertEqual(
                result.concepts_used["DILUTED_SHARES_OUTSTANDING"],
                "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",
            )

    def test_a_company_with_only_the_excluded_basic_instant_concept_fails_conservatively(self) -> None:
        # A company that (like many real filers) reports ONLY the DEI
        # cover-page instant count and never a real diluted weighted-
        # average -- must yield no DILUTED_SHARES_OUTSTANDING observation
        # at all (INSUFFICIENT_EVIDENCE downstream), never a fabricated
        # substitute built from the wrong-semantics concept.
        bundle = _new_bundle()
        instant_only_response = {
            "cik": 999993, "taxonomy": "dei", "tag": "EntityCommonStockSharesOutstanding",
            "units": {"shares": [{"end": "2026-08-15", "val": 12000000, "accn": "0000999993-26-000001"}]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="ONLYINSTANT", cik=999993,
            concept_responses={("dei", "EntityCommonStockSharesOutstanding"): instant_only_response},
            filing_accepted_at={"0000999993-26-000001": utc(2026, 8, 16)},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        self.assertEqual(result.observations, ())
        self.assertEqual(
            bundle["metric_observations"].research_as_of("DILUTED_SHARES_OUTSTANDING", "ONLYINSTANT", utc(2030, 1, 1)), (),
        )


class RevenueConceptFamilyTests(unittest.TestCase):
    """This task's own fix: REVENUE_CONCEPTS is a FAMILY of economically
    equivalent alternate concepts, every member of which is now ingested
    -- never just the first one with any historical data. Real Scotts
    Miracle-Gro Co (SMG) data is the motivating case: its real
    `Revenues` tag is stale since FY2015; its real
    `RevenueFromContractWithCustomerExcludingAssessedTax` tag carries its
    real, current FY2025 figure."""

    def test_earlier_concept_stale_later_concept_current_both_reach_the_repository(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="SMG", cik=825542,
            concept_responses={
                ("us-gaap", "Revenues"): REAL_SMG_REVENUES_STALE_RESPONSE,
                ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        revenue_obs = {o.effective_at: o.reported_value for o in result.observations if o.metric_id == "REVENUE"}
        self.assertEqual(revenue_obs, {utc(2015, 9, 30): 3016500000.0, utc(2025, 9, 30): 3413100000.0})
        # The real, current figure is genuinely resolvable downstream --
        # research_as_of, queried today, returns the FRESH one as latest.
        current = bundle["metric_observations"].research_as_of("REVENUE", "SMG", utc(2026, 9, 27))
        latest = max(current, key=lambda o: o.effective_at)
        self.assertEqual(latest.reported_value, 3413100000.0)

    def test_reversing_which_concept_holds_stale_vs_current_data_does_not_change_the_result(self) -> None:
        # Synthetic, clearly-labeled: the STALE value is placed under
        # whichever concept is SECOND in REVENUE_CONCEPTS, and the CURRENT
        # value under whichever is FIRST -- the opposite arrangement from
        # the real SMG case above. The result must be structurally
        # identical either way: both periods present, nothing preferred
        # merely for being named/positioned first.
        bundle = _new_bundle()
        stale_under_second_concept = {
            "cik": 999997, "taxonomy": "us-gaap", "tag": "RevenueFromContractWithCustomerExcludingAssessedTax",
            "units": {"USD": [{"start": "2014-01-01", "end": "2014-12-31", "val": 500000000, "accn": "0001999997-15-000001"}]},
        }
        current_under_first_concept = {
            "cik": 999997, "taxonomy": "us-gaap", "tag": "Revenues",
            "units": {"USD": [{"start": "2024-01-01", "end": "2024-12-31", "val": 900000000, "accn": "0001999997-25-000001"}]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="SYN3", cik=999997,
            concept_responses={
                ("us-gaap", "Revenues"): current_under_first_concept,
                ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): stale_under_second_concept,
            },
            filing_accepted_at={
                "0001999997-15-000001": utc(2015, 2, 1, 21, 0, 0),
                "0001999997-25-000001": utc(2025, 2, 1, 21, 0, 0),
            },
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        revenue_obs = {o.effective_at: o.reported_value for o in result.observations if o.metric_id == "REVENUE"}
        self.assertEqual(revenue_obs, {utc(2014, 12, 31): 500000000.0, utc(2024, 12, 31): 900000000.0})

    def test_pit_cutoff_hides_a_newer_concept_observation_filed_after_the_cutoff(self) -> None:
        bundle = _new_bundle()
        metric_observations_from_xbrl_facts(
            company_id="SMG", cik=825542,
            concept_responses={
                ("us-gaap", "Revenues"): REAL_SMG_REVENUES_STALE_RESPONSE,
                ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        # As of a moment BEFORE the fresh FY2025 filing's own real
        # <ACCEPTANCE-DATETIME> (2025-11-25 21:57:04 UTC), only the stale
        # FY2015 observation could ever have been known.
        before_fresh_filing = bundle["metric_observations"].research_as_of("REVENUE", "SMG", utc(2020, 1, 1))
        self.assertEqual(len(before_fresh_filing), 1)
        self.assertEqual(before_fresh_filing[0].reported_value, 3016500000.0)
        after_fresh_filing = bundle["metric_observations"].research_as_of("REVENUE", "SMG", utc(2026, 9, 27))
        self.assertEqual(len(after_fresh_filing), 2)

    def test_equivalent_concepts_agreeing_on_the_same_period_do_not_collide_or_conflict(self) -> None:
        # Two concepts reporting the IDENTICAL value for the IDENTICAL
        # period are two independent, corroborating claims -- both must
        # reach the repository (distinct observation_ids, per
        # `disambiguate_by_concept`), never silently deduplicated or
        # treated as one fact seen twice.
        bundle = _new_bundle()
        agree_a = {
            "cik": 999996, "taxonomy": "us-gaap", "tag": "Revenues",
            "units": {"USD": [{"start": "2024-01-01", "end": "2024-12-31", "val": 700000000, "accn": "0001999996-25-000001"}]},
        }
        agree_b = {
            "cik": 999996, "taxonomy": "us-gaap", "tag": "RevenueFromContractWithCustomerExcludingAssessedTax",
            "units": {"USD": [{"start": "2024-01-01", "end": "2024-12-31", "val": 700000000, "accn": "0001999996-25-000001"}]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="SYN4", cik=999996,
            concept_responses={("us-gaap", "Revenues"): agree_a, ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): agree_b},
            filing_accepted_at={"0001999996-25-000001": utc(2025, 2, 1, 21, 0, 0)},
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        revenue_obs = [o for o in result.observations if o.metric_id == "REVENUE"]
        self.assertEqual(len(revenue_obs), 2)
        self.assertEqual({o.observation_id for o in revenue_obs}, {
            "XBRL-999996-REVENUE-Revenues-0001999996-25-000001-2024-01-01-2024-12-31",
            "XBRL-999996-REVENUE-RevenueFromContractWithCustomerExcludingAssessedTax-0001999996-25-000001-2024-01-01-2024-12-31",
        })
        self.assertEqual({o.reported_value for o in revenue_obs}, {700000000.0})

    def test_mixed_family_annual_and_quarterly_classification_remains_correct(self) -> None:
        # Concept A supplies a real annual duration; concept B (a
        # DIFFERENT, later period) supplies a real quarter-only duration
        # -- both must still classify and route correctly even though
        # they now come from two different family members.
        bundle = _new_bundle()
        annual_from_a = {
            "cik": 999995, "taxonomy": "us-gaap", "tag": "Revenues",
            "units": {"USD": [{"start": "2024-01-01", "end": "2024-12-31", "val": 800000000, "accn": "0001999995-25-000001"}]},
        }
        quarter_from_b = {
            "cik": 999995, "taxonomy": "us-gaap", "tag": "RevenueFromContractWithCustomerExcludingAssessedTax",
            "units": {"USD": [{"start": "2025-01-01", "end": "2025-03-31", "val": 210000000, "accn": "0001999995-25-000005"}]},
        }
        result = metric_observations_from_xbrl_facts(
            company_id="SYN5", cik=999995,
            concept_responses={("us-gaap", "Revenues"): annual_from_a, ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): quarter_from_b},
            filing_accepted_at={
                "0001999995-25-000001": utc(2025, 2, 1, 21, 0, 0),
                "0001999995-25-000005": utc(2025, 5, 1, 21, 0, 0),
            },
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        annual = [o for o in result.observations if o.metric_id == "REVENUE"]
        quarterly = [o for o in result.observations if o.metric_id == "REVENUE_QUARTERLY"]
        self.assertEqual(len(annual), 1)
        self.assertEqual(annual[0].reported_value, 800000000.0)
        self.assertEqual(len(quarterly), 1)
        self.assertEqual(quarterly[0].reported_value, 210000000.0)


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


class RevenueTTMConstructionTests(unittest.TestCase):
    """docs/REVENUE_TTM_CONSTRUCTION_REVIEW.md: REVENUE_TTM = latest FY +
    current YTD - prior-year comparable YTD, DERIVED at ingestion time,
    never fabricated when a required leg is missing, ambiguous, or
    conflicts with itself."""

    def _ingest(self, company_id: str, cik: int, concept_responses, filing_accepted_at):
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id=company_id, cik=cik, concept_responses=concept_responses,
            filing_accepted_at=filing_accepted_at,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        return bundle, result

    def test_valid_fy_plus_current_ytd_minus_prior_ytd_construction(self) -> None:
        concept_responses = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [
                    {"start": "2024-01-01", "end": "2024-12-31", "val": 1000000, "accn": "0009999980-25-000001"},
                    {"start": "2024-01-01", "end": "2024-06-30", "val": 480000, "accn": "0009999980-25-000010"},
                    {"start": "2025-01-01", "end": "2025-06-30", "val": 520000, "accn": "0009999980-25-000010"},
                ]},
            },
        }
        filing_accepted_at = {
            "0009999980-25-000001": utc(2025, 2, 10, 21, 0),
            "0009999980-25-000010": utc(2025, 8, 8, 21, 0),
        }
        bundle, result = self._ingest("TTMCO", 999980, concept_responses, filing_accepted_at)
        ttm = [o for o in result.observations if o.metric_id == "REVENUE_TTM"]
        self.assertEqual(len(ttm), 1)
        self.assertEqual(ttm[0].reported_value, 1040000.0)  # 1,000,000 + 520,000 - 480,000
        self.assertEqual(ttm[0].effective_at, utc(2025, 6, 30))
        self.assertEqual(ttm[0].category, MetricValueCategory.DERIVED)
        self.assertEqual(len(ttm[0].derivation.input_observation_ids), 3)
        # publicly_available_at is the LATEST of the three real legs, not
        # the earliest -- the derived value cannot be known before every
        # input is public.
        self.assertEqual(ttm[0].publicly_available_at, utc(2025, 8, 8, 21, 0))

    def test_q1_construction_uses_the_discrete_quarter_as_a_one_quarter_ytd(self) -> None:
        concept_responses = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [
                    {"start": "2024-01-01", "end": "2024-12-31", "val": 1000000, "accn": "0009999981-25-000001"},
                    {"start": "2024-01-01", "end": "2024-03-31", "val": 200000, "accn": "0009999981-25-000005"},
                    {"start": "2025-01-01", "end": "2025-03-31", "val": 250000, "accn": "0009999981-25-000005"},
                ]},
            },
        }
        filing_accepted_at = {
            "0009999981-25-000001": utc(2025, 2, 10, 21, 0),
            "0009999981-25-000005": utc(2025, 5, 9, 21, 0),
        }
        bundle, result = self._ingest("Q1TTMCO", 999981, concept_responses, filing_accepted_at)
        ttm = [o for o in result.observations if o.metric_id == "REVENUE_TTM"]
        self.assertEqual(len(ttm), 1)
        self.assertEqual(ttm[0].reported_value, 1050000.0)  # 1,000,000 + 250,000 - 200,000
        self.assertEqual(ttm[0].effective_at, utc(2025, 3, 31))

    def test_missing_prior_ytd_does_not_fabricate_a_ttm(self) -> None:
        # Only the current-year 6-month YTD and the FY anchor exist -- no
        # prior-year comparable at all. Never approximated or skipped over.
        concept_responses = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [
                    {"start": "2024-01-01", "end": "2024-12-31", "val": 1000000, "accn": "0009999982-25-000001"},
                    {"start": "2025-01-01", "end": "2025-06-30", "val": 520000, "accn": "0009999982-25-000010"},
                ]},
            },
        }
        filing_accepted_at = {
            "0009999982-25-000001": utc(2025, 2, 10, 21, 0),
            "0009999982-25-000010": utc(2025, 8, 8, 21, 0),
        }
        bundle, result = self._ingest("NOPRIORCO", 999982, concept_responses, filing_accepted_at)
        self.assertEqual([o for o in result.observations if o.metric_id == "REVENUE_TTM"], [])
        # The current YTD and FY are still stored as real, independent
        # observations -- only the DERIVED TTM combination is withheld.
        self.assertTrue(any(o.metric_id == "REVENUE_YTD_HALF" for o in result.observations))
        self.assertTrue(any(o.metric_id == "REVENUE" for o in result.observations))

    def test_mismatched_fiscal_calendar_fails_closed(self) -> None:
        # The "prior-year comparable" on offer is actually ~2 fiscal years
        # before the current period (a genuine, disclosed real-world
        # pattern for some reorganized/spun-off filers), not the required
        # ~1 year -- the year-apart tolerance window correctly rejects it
        # as a candidate at all, so no TTM is fabricated from a
        # numerically-present but fiscally-wrong comparable.
        concept_responses = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [
                    {"start": "2024-01-01", "end": "2024-12-31", "val": 1000000, "accn": "0009999983-25-000001"},
                    {"start": "2023-01-01", "end": "2023-06-30", "val": 400000, "accn": "0009999983-25-000010"},
                    {"start": "2025-01-01", "end": "2025-06-30", "val": 520000, "accn": "0009999983-25-000010"},
                ]},
            },
        }
        filing_accepted_at = {
            "0009999983-25-000001": utc(2025, 2, 10, 21, 0),
            "0009999983-25-000010": utc(2025, 8, 8, 21, 0),
        }
        bundle, result = self._ingest("CALENDARMISMATCHCO", 999983, concept_responses, filing_accepted_at)
        self.assertEqual([o for o in result.observations if o.metric_id == "REVENUE_TTM"], [])

    def test_concept_mismatch_across_legs_never_produces_a_ttm(self) -> None:
        # The FY anchor is real ("Revenues") but the only current-YTD-shaped
        # fact comes from a DIFFERENT concept ("RevenueFromContractWithCustomerExcludingAssessedTax")
        # -- concept-family membership alone (the OPTT audit's own finding)
        # never establishes economic equivalence; TTM construction requires
        # the SAME concept across all three legs, never mixing.
        concept_responses = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [
                    {"start": "2024-01-01", "end": "2024-12-31", "val": 1000000, "accn": "0009999984-25-000001"},
                    {"start": "2024-01-01", "end": "2024-06-30", "val": 480000, "accn": "0009999984-25-000010"},
                ]},
            },
            ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): {
                "units": {"USD": [
                    {"start": "2025-01-01", "end": "2025-06-30", "val": 520000, "accn": "0009999984-25-000010"},
                ]},
            },
        }
        filing_accepted_at = {
            "0009999984-25-000001": utc(2025, 2, 10, 21, 0),
            "0009999984-25-000010": utc(2025, 8, 8, 21, 0),
        }
        bundle, result = self._ingest("CONCEPTMISMATCHCO", 999984, concept_responses, filing_accepted_at)
        self.assertEqual([o for o in result.observations if o.metric_id == "REVENUE_TTM"], [])

    def test_same_period_leg_conflict_blocks_construction_rather_than_being_hidden(self) -> None:
        # Two DIFFERENT accessions report DIFFERING values for the
        # IDENTICAL current-YTD period (a real restatement/recast, exactly
        # SMG's own real Hawthorne-divestiture case) -- TTM construction
        # must refuse rather than silently picking one side.
        concept_responses = {
            ("us-gaap", "Revenues"): {
                "units": {"USD": [
                    {"start": "2024-01-01", "end": "2024-12-31", "val": 1000000, "accn": "0009999985-25-000001"},
                    {"start": "2024-01-01", "end": "2024-06-30", "val": 480000, "accn": "0009999985-25-000010"},
                    {"start": "2025-01-01", "end": "2025-06-30", "val": 520000, "accn": "0009999985-25-000010"},
                    # A LATER filing restates the SAME current-YTD period
                    # with a DIFFERENT value.
                    {"start": "2025-01-01", "end": "2025-06-30", "val": 505000, "accn": "0009999985-26-000003"},
                ]},
            },
        }
        filing_accepted_at = {
            "0009999985-25-000001": utc(2025, 2, 10, 21, 0),
            "0009999985-25-000010": utc(2025, 8, 8, 21, 0),
            "0009999985-26-000003": utc(2026, 2, 9, 21, 0),
        }
        bundle, result = self._ingest("RESTATEDCO", 999985, concept_responses, filing_accepted_at)
        self.assertEqual([o for o in result.observations if o.metric_id == "REVENUE_TTM"], [])
        self.assertTrue(
            any("disagree" in s and "REVENUE_TTM" in s for s in result.skipped), result.skipped,
        )
        # Both real, independent restated observations are still stored
        # (never dropped) -- the conflict is preserved as visible evidence.
        ytd_half = [o for o in result.observations if o.metric_id == "REVENUE_YTD_HALF" and o.effective_at == utc(2025, 6, 30)]
        self.assertEqual(len(ytd_half), 2)
        self.assertEqual({o.reported_value for o in ytd_half}, {520000.0, 505000.0})


class NetDebtGenericMappingSafetyTests(unittest.TestCase):
    """docs/NET_DEBT_GENERIC_MAPPING_SAFETY_REVIEW.md: the nine newly-added
    debt concepts must never create a components-only completeness claim,
    never double-count an aggregate against its own components, and must
    treat synonymous convertible-debt tags as substitute (never additive)
    representations."""

    def _ingest(self, company_id, cik, concept_responses, filing_accepted_at):
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id=company_id, cik=cik, concept_responses=concept_responses,
            filing_accepted_at=filing_accepted_at,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        return bundle, result

    def test_alternate_noncurrent_anchor_plus_current_components(self) -> None:
        # LongTermDebtAndCapitalLeaseObligations is, by its own us-gaap
        # taxonomy definition, a NONCURRENT-only anchor structurally
        # equivalent to LongTermDebtNoncurrent -- trusted alone, additively
        # combined with whatever current-debt facts co-occur.
        accn = "0009999970-26-000001"
        concept_responses = {
            ("us-gaap", "LongTermDebtAndCapitalLeaseObligations"): {"units": {"USD": [{"end": "2026-06-30", "val": 200000000, "accn": accn}]}},
            ("us-gaap", "ShortTermBorrowings"): {"units": {"USD": [{"end": "2026-06-30", "val": 5000000, "accn": accn}]}},
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {"units": {"USD": [{"end": "2026-06-30", "val": 50000000, "accn": accn}]}},
        }
        _, result = self._ingest("TECHLIKE", 999970, concept_responses, {accn: utc(2026, 8, 24, 21, 0)})
        nd = [o for o in result.observations if o.metric_id == "NET_DEBT"]
        self.assertEqual(len(nd), 1)
        self.assertEqual(nd[0].reported_value, 155000000.0)  # 200M + 5M - 50M
        self.assertIn("LONG_TERM_DEBT_AND_CAPITAL_LEASE_OBLIGATIONS", nd[0].derivation.formula)

    def test_total_debt_suppresses_overlapping_components_never_double_counted(self) -> None:
        # NotesAndLoansPayable's own taxonomy definition explicitly spans
        # BOTH current and noncurrent portions -- if a current-debt
        # component ALSO happens to be present at the identical key, it
        # must NOT be additionally summed on top of the already-complete
        # total (that would double-count).
        accn = "0009999971-26-000001"
        concept_responses = {
            ("us-gaap", "NotesAndLoansPayable"): {"units": {"USD": [{"end": "2026-05-31", "val": 1968714000, "accn": accn}]}},
            ("us-gaap", "ShortTermBorrowings"): {"units": {"USD": [{"end": "2026-05-31", "val": 50000000, "accn": accn}]}},
            ("us-gaap", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"): {"units": {"USD": [{"end": "2026-05-31", "val": 200760000, "accn": accn}]}},
        }
        _, result = self._ingest("KBHLIKE", 999971, concept_responses, {accn: utc(2026, 7, 9, 21, 0)})
        nd = [o for o in result.observations if o.metric_id == "NET_DEBT"]
        self.assertEqual(len(nd), 1)
        # 1,968,714,000 - 200,760,000 = 1,767,954,000 -- NOT also minus/plus
        # the co-occurring $50M ShortTermBorrowings, which would double-count.
        self.assertEqual(nd[0].reported_value, 1767954000.0)
        self.assertEqual(len(nd[0].derivation.input_observation_ids), 2)
        self.assertIn("DEBT_TOTAL_NOTES_AND_LOANS_PAYABLE", nd[0].derivation.formula)
        self.assertNotIn("SHORT_TERM_BORROWINGS", nd[0].derivation.formula)

    def test_synonymous_convertible_concepts_agreeing_corroborate(self) -> None:
        accn = "0009999972-26-000001"
        concept_responses = {
            ("us-gaap", "LongTermDebtNoncurrent"): {"units": {"USD": [{"end": "2026-06-30", "val": 10000000, "accn": accn}]}},
            ("us-gaap", "ConvertibleNotesPayableCurrent"): {"units": {"USD": [{"end": "2026-06-30", "val": 5000000, "accn": accn}]}},
            ("us-gaap", "ConvertibleDebtCurrent"): {"units": {"USD": [{"end": "2026-06-30", "val": 5000000, "accn": accn}]}},
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {"units": {"USD": [{"end": "2026-06-30", "val": 1000000, "accn": accn}]}},
        }
        _, result = self._ingest("CONVAGREE", 999972, concept_responses, {accn: utc(2026, 8, 1, 21, 0)})
        nd = [o for o in result.observations if o.metric_id == "NET_DEBT"]
        self.assertEqual(len(nd), 1)
        # 10M + 5M (convertible counted ONCE, not 5M+5M=10M) - 1M = 14M
        self.assertEqual(nd[0].reported_value, 14000000.0)
        self.assertEqual(len(nd[0].derivation.input_observation_ids), 3)

    def test_synonymous_convertible_concepts_disagreeing_surface_conflict(self) -> None:
        accn = "0009999973-26-000001"
        concept_responses = {
            ("us-gaap", "LongTermDebtNoncurrent"): {"units": {"USD": [{"end": "2026-06-30", "val": 10000000, "accn": accn}]}},
            ("us-gaap", "ConvertibleNotesPayableCurrent"): {"units": {"USD": [{"end": "2026-06-30", "val": 5000000, "accn": accn}]}},
            ("us-gaap", "ConvertibleDebtCurrent"): {"units": {"USD": [{"end": "2026-06-30", "val": 4500000, "accn": accn}]}},
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {"units": {"USD": [{"end": "2026-06-30", "val": 1000000, "accn": accn}]}},
        }
        _, result = self._ingest("CONVCONFLICT", 999973, concept_responses, {accn: utc(2026, 8, 1, 21, 0)})
        self.assertEqual([o for o in result.observations if o.metric_id == "NET_DEBT"], [])
        self.assertTrue(
            any("convertible-debt" in s and "disagree" in s for s in result.skipped), result.skipped,
        )
        # Both disagreeing observations are preserved as visible evidence,
        # never silently dropped.
        conv_obs = [o for o in result.observations if o.metric_id in ("CONVERTIBLE_NOTES_PAYABLE_CURRENT", "CONVERTIBLE_DEBT_CURRENT")]
        self.assertEqual(len(conv_obs), 2)
        self.assertEqual({o.reported_value for o in conv_obs}, {5000000.0, 4500000.0})

    def test_component_only_evidence_remains_insufficient(self) -> None:
        # SecuredDebtCurrent/LinesOfCreditCurrent alone, with no
        # noncurrent-anchor, total, or generic-with-corroborator
        # representation present at all -- component evidence never
        # independently establishes total-debt completeness.
        accn = "0009999974-26-000001"
        concept_responses = {
            ("us-gaap", "SecuredDebtCurrent"): {"units": {"USD": [{"end": "2026-05-31", "val": 3014086, "accn": accn}]}},
            ("us-gaap", "LinesOfCreditCurrent"): {"units": {"USD": [{"end": "2026-05-31", "val": 11763555, "accn": accn}]}},
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {"units": {"USD": [{"end": "2026-05-31", "val": 7275981, "accn": accn}]}},
        }
        _, result = self._ingest("NTICLIKE", 999974, concept_responses, {accn: utc(2026, 7, 9, 21, 0)})
        self.assertEqual([o for o in result.observations if o.metric_id == "NET_DEBT"], [])

    def test_secured_debt_components_cannot_prove_total_completeness(self) -> None:
        # SecuredLongTermDebt alone (noncurrent) is definitionally partial
        # ("secured" implies unsecured debt could exist elsewhere) -- it
        # must never be promoted to a primary/total anchor merely because
        # it is the only noncurrent-shaped debt concept present.
        accn = "0009999975-26-000001"
        concept_responses = {
            ("us-gaap", "SecuredLongTermDebt"): {"units": {"USD": [{"end": "2026-05-31", "val": 389236, "accn": accn}]}},
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {"units": {"USD": [{"end": "2026-05-31", "val": 7275981, "accn": accn}]}},
        }
        _, result = self._ingest("SECUREDONLY", 999975, concept_responses, {accn: utc(2026, 7, 9, 21, 0)})
        # No NET_DEBT is fabricated from a partial-by-definition component
        # concept alone -- matches the existing, pre-established behavior
        # for any component-only, no-anchor case (see
        # test_net_debt_generic_long_term_debt_alone_is_ambiguous_and_skipped).
        self.assertEqual([o for o in result.observations if o.metric_id == "NET_DEBT"], [])

    def test_missing_debt_never_becomes_zero_with_new_concepts_present(self) -> None:
        # Cash exists; a new component concept (LinesOfCreditCurrent)
        # exists; but no anchor/total/generic representation exists at
        # all -- NET_DEBT must be withheld, never fabricated as
        # "0 - cash" or as "LinesOfCreditCurrent - cash" alone.
        accn = "0009999976-26-000001"
        concept_responses = {
            ("us-gaap", "LinesOfCreditCurrent"): {"units": {"USD": [{"end": "2026-05-31", "val": 11763555, "accn": accn}]}},
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {"units": {"USD": [{"end": "2026-05-31", "val": 7275981, "accn": accn}]}},
        }
        bundle, result = self._ingest("NOANCHORCO", 999976, concept_responses, {accn: utc(2026, 7, 9, 21, 0)})
        self.assertEqual([o for o in result.observations if o.metric_id == "NET_DEBT"], [])
        self.assertEqual(bundle["metric_observations"].research_as_of("NET_DEBT", "NOANCHORCO", utc(2030, 1, 1)), ())

    def test_pit_cutoff_hides_a_new_debt_concept_filed_after_as_of(self) -> None:
        accn = "0009999977-26-000001"
        concept_responses = {
            ("us-gaap", "LongTermDebtAndCapitalLeaseObligations"): {"units": {"USD": [{"end": "2026-06-30", "val": 200000000, "accn": accn}]}},
            ("us-gaap", "CashAndCashEquivalentsAtCarryingValue"): {"units": {"USD": [{"end": "2026-06-30", "val": 50000000, "accn": accn}]}},
        }
        bundle, result = self._ingest("PITDEBTCO", 999977, concept_responses, {accn: utc(2026, 8, 24, 21, 0)})
        nd = [o for o in result.observations if o.metric_id == "NET_DEBT"]
        self.assertEqual(len(nd), 1)
        before = utc(2026, 8, 24, 20, 0)
        after = utc(2026, 8, 24, 22, 0)
        self.assertEqual(bundle["metric_observations"].research_as_of("NET_DEBT", "PITDEBTCO", before), ())
        visible_after = bundle["metric_observations"].research_as_of("NET_DEBT", "PITDEBTCO", after)
        self.assertEqual(len(visible_after), 1)
        self.assertEqual(visible_after[0].reported_value, 150000000.0)


if __name__ == "__main__":
    unittest.main()
