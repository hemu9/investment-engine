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

MRK/DOW/SPY `_HISTORICAL_*` fixtures below are real, trimmed Yahoo
Finance chart-endpoint historical daily bars (`timestamp`/`close`,
fetched directly from query1.finance.yahoo.com and reproduced verbatim
(values/dates unmodified, only truncated to the real trading days these
tests need) -- the Benchmark B price-data foundation's own real
evidence. MRK's window brackets `CASE-MERCK-SUCCESS-1`'s
`ChangeCandidate.publicly_available_at` (2026-02-24T21:15:30Z, its FY2025
10-K's EDGAR acceptance), not its fiscal `event_time` (2025-12-31).
**Correction (independent audit H1):** an earlier version of this
docstring called that 10-K acceptance the "real public-disclosure
instant". It is only a latest availability bound -- Merck's FY2025
earnings release (8-K Item 2.02) was public on 2026-02-03 -- so
Benchmark B no longer treats it as a market-reaction anchor at all
(`evaluation/benchmark_b.py`'s module docstring); these MRK bars are kept
for the price-producer tests below and to prove that no repricing is ever
computed on that filing session. DOW's window is unchanged (its candidate
is anchored on its own verified earnings release). A couple of real MRK `adjclose` values are also kept
(`MRK_HISTORICAL_ADJCLOSE_SAMPLE`) solely to prove, by a real, concrete
numeric divergence, that the historical-bars producer reads `close` --
never `adjclose` (see that producer's own corrected docstring for why
`adjclose`, fetched today, is a look-ahead-contaminated FACT claim, even
though the derived RETURN ratio is usually numerically fine). SPY (the
market benchmark, spanning both MRK's and DOW's windows) genuinely has
no bar on 2026-01-19 (a real US market holiday, Martin Luther King Jr.
Day) -- left in deliberately as real evidence that a calendar built from
this series reflects actual trading sessions, not a naive weekday count.
"""

from __future__ import annotations

from zoneinfo import ZoneInfo

import datetime as dt
import unittest

from investment_engine.point_in_time.documents import (
    InMemorySourceChunkRepository,
    InMemorySourceDocumentRepository,
    RawDocumentContent,
    SourceDocument,
)
from investment_engine.point_in_time.market_data import (
    metric_observations_from_xbrl_facts,
    price_observation_from_recent_quote,
    price_observations_from_historical_bars,
    trading_sessions_from_historical_bars,
)
from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository, MetricValueCategory
from investment_engine.point_in_time.period_identity import InMemoryReportedPeriodIdentityRepository
from investment_engine.repricing.trading_calendar import ExplicitTradingCalendar
from investment_engine.repricing.enums import PriceAdjustmentBasis
from investment_engine.repricing.prices import InMemoryPriceObservationRepository, PriceObservation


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

# Scotts Miracle-Gro Co (CIK 825542): a real, stale `Revenues` fact (the
# filer reported nothing under that tag after FY2015) and a real, current
# `RevenueFromContractWithCustomerExcludingAssessedTax` fact (FY2025) --
# the motivating case for the S0b-4 revenue concept-family fix. Trimmed
# real SEC XBRL companyconcept responses, as captured in commit f1fd472
# (excluded lineage) and re-landed here as fixture data only, under owner
# decisions D13/U9 (quality-first allocation RFC); the ingestion logic was
# re-implemented, not cherry-picked.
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
    # Real <ACCEPTANCE-DATETIME> values for SMG's FY2015 and FY2025 10-Ks
    # (captured with the fixtures above, commit f1fd472).
    "0001546380-15-000033": utc(2015, 11, 24, 21, 15, 21),
    "0000825542-25-000022": utc(2025, 11, 25, 21, 57, 4),
}


# The real NYSE/Nasdaq regular close, 4:00 PM America/New_York -- DST-aware (audit M2):
# 21:00 UTC under EST, 20:00 UTC under EDT. Never inferred from the price series itself.
_US_MARKET_TIMEZONE = ZoneInfo("America/New_York")


def _new_bundle():
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    metric_observations = InMemoryMetricObservationRepository(documents, chunks)
    prices = InMemoryPriceObservationRepository(documents, chunks)
    period_identities = InMemoryReportedPeriodIdentityRepository(
        documents=documents, chunks=chunks, metric_observations=metric_observations,
    )
    return {"documents": documents, "chunks": chunks, "metric_observations": metric_observations, "prices": prices,
            "period_identities": period_identities}


class XbrlMetricIngestionTests(unittest.TestCase):
    def test_annual_and_quarterly_facts_ending_on_different_dates_route_to_different_metric_ids(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="MRK", cik=310158,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        self.assertEqual([s for s in result.skipped if s.startswith("REVENUE:")], [])
        # S0b-6: the Q1 2026 quarter starts the day after FY2025 ends, so a TTM is
        # attempted, and refused with a recorded reason: no Q1 2025 figure exists.
        self.assertTrue(any(s.startswith("REVENUE_TTM:") and "no prior comparable period" in s
                            for s in result.skipped), result.skipped)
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

    def test_quarter_and_ytd_sharing_the_same_end_date_never_conflict_because_ytd_has_its_own_metric_id(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="MRK", cik=310158,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUE_QUARTER_AND_YTD_COLLISION_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        # The quarter-only fact (90 days) goes to REVENUE_QUARTERLY. The YTD
        # fact (181 days) sharing the identical 2026-06-30 end date was skipped
        # before S0b-6; it is now stored under its own REVENUE_YTD_HALF id (a
        # TTM input, U6), never forced into "REVENUE" or "REVENUE_QUARTERLY"
        # alongside it -- so no VALUE_CONFLICT is possible: each period/metric_id
        # pair still has exactly one observation.
        by_metric = {o.metric_id: o for o in result.observations}
        self.assertEqual(sorted(by_metric), ["REVENUE_QUARTERLY", "REVENUE_YTD_HALF"])
        obs = by_metric["REVENUE_QUARTERLY"]
        self.assertEqual(obs.reported_value, 16607000000.0)
        self.assertEqual(obs.effective_at, utc(2026, 6, 30))
        self.assertEqual(by_metric["REVENUE_YTD_HALF"].reported_value, 32893000000.0)
        self.assertEqual(by_metric["REVENUE_YTD_HALF"].effective_at, utc(2026, 6, 30))
        # No FY2025 figure is in this response, so no TTM -- with the reason recorded.
        self.assertTrue(any(s.startswith("REVENUE_TTM:") and "no annual figure ending '2025-12-31'" in s
                            for s in result.skipped), result.skipped)
        # And no observation at all was stored under the same effective_at
        # for the OTHER metric_id -- the two facts do not collide because
        # they never shared a metric_id/effective_at pair in the first place.
        same_period = bundle["metric_observations"].research_as_of("REVENUE", "MRK", utc(2030, 1, 1))
        self.assertEqual(same_period, ())

    def test_a_real_52_week_year_is_annual_and_an_unclassifiable_span_is_still_skipped(self) -> None:
        # Real Apple Inc. data: FY2016 spans 363 elapsed days (a 52-week
        # year) and fiscal Q1 2017 spans 97. D9 (annual-period RFC stage 2):
        # rule version 2 recognizes the 363-day year as ANNUAL, never
        # annualized or rescaled; the 97-day span is still outside every
        # approved window and is skipped, never guessed.
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="AAPL", cik=320193,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUE_UNCLASSIFIABLE_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        (annual,) = result.observations
        self.assertEqual((annual.metric_id, annual.reported_value, annual.effective_at),
                         ("REVENUE", 215639000000.0, utc(2016, 9, 24)))
        record = bundle["period_identities"].get_exact(annual.observation_id)
        self.assertEqual((record.elapsed_days, record.annual_length_class.value, record.classification_rule_version),
                         (363, "ELAPSED_363", "2"))
        revenue_skips = [s for s in result.skipped if s.startswith("REVENUE:")]
        self.assertEqual(len(revenue_skips), 1)
        self.assertIn("'2016-09-25'..'2016-12-31'", revenue_skips[0])
        self.assertIn("classified as OTHER", revenue_skips[0])
        self.assertEqual(bundle["metric_observations"].research_as_of("REVENUE_QUARTERLY", "AAPL", utc(2030, 1, 1)), ())

    def test_pit_timestamps_and_provenance_are_real_and_correct(self) -> None:
        bundle = _new_bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="MRK", cik=310158,
            concept_responses={("us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
            documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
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
            documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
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
            documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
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
            documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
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
            documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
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
            documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"],
            run_id="r", methodology_version="methodology_v2.4",
            ingested_at=utc(2026, 9, 27), recorded_at=utc(2026, 9, 27),
        )
        net_debt_obs = [o for o in result.observations if o.metric_id == "NET_DEBT"]
        self.assertEqual(net_debt_obs, [])
        # S0b-5: the explanatory skip now names the missing piece precisely -- no complete
        # debt representation (noncurrent alone is not total debt), never assumed zero.
        self.assertTrue(any("no complete debt representation" in s and "never assumed to be zero" in s
                            for s in result.skipped), result.skipped)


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


# --- Real, trimmed Yahoo Finance historical chart-endpoint bars (see module docstring) ---
# Source and terms (public-maturity plan D5): 126 daily closes and 2 adjusted closes for MRK, DOW, HON, MCD and SPY,
# fetched from Yahoo Finance's chart endpoint and committed on 2026-09-30. They are factual prices, kept unchanged as a
# small test fixture. They are third-party data: this project's license does not cover them (see NOTICE), and
# Yahoo's terms apply. No further Yahoo data is to be committed. New price fixtures are synthetic unless their source
# permits redistribution.
# MRK's window brackets the 2026-02-24 10-K acceptance / 2026-02-25 session --
# a latest-bound filing instant, NOT Merck's FY2025 disclosure (its earnings
# release was public 2026-02-03; see module docstring, audit H1).

MRK_HISTORICAL_TIMESTAMPS = [1771338600, 1771425000, 1771511400, 1771597800, 1771857000, 1771943400, 1772029800, 1772116200, 1772202600, 1772461800, 1772548200, 1772634600, 1772721000, 1772807400, 1773063000, 1773149400]
MRK_HISTORICAL_CLOSE = [121.57, 121.660004, 121.860001, 122.260002, 123.82, 123.93, 122.459999, 119.300003, 123.82, 121.410004, 119.830002, 120.279999, 116.07, 115.790001, 117.110001, 117.089996]
# Real adjclose for 2026-02-24/25 only, used solely to prove the producer
# reads `close`, never `adjclose` -- a real, concrete divergence (MRK's
# later real dividends, ex-dates 2026-03-16/06-15/09-15, each $0.85,
# already retroactively reduce these two fetched-today adjclose values).
MRK_HISTORICAL_ADJCLOSE_SAMPLE = {
    dt.date(2026, 2, 24): 121.423759,
    dt.date(2026, 2, 25): 119.983482,
}

DOW_HISTORICAL_TIMESTAMPS = [1769005800, 1769092200, 1769178600, 1769437800, 1769524200, 1769610600, 1769697000, 1769783400, 1770042600, 1770129000, 1770215400, 1770301800, 1770388200, 1770647400, 1770733800, 1770820200, 1770906600, 1770993000]
DOW_HISTORICAL_CLOSE = [28.41, 28.33, 28.25, 28.18, 27.809999, 27.780001, 27.16, 27.549999, 28.879999, 30.49, 32.400002, 30.6, 31.780001, 32.080002, 33.599998, 34.0, 32.650002, 32.490002]

# HON: same real trading days as DOW above (Jan21-Feb13 2026) -- bracket
# CASE-HON-BACKLOG-GAP-BRIDGE-1's real disclosure window. HON's real
# stock split (confirmed via a real events=splits query) occurred on
# 2026-06-29 -- AFTER this window but BEFORE the real acquisition cutoff
# this task uses (2026-09-30) -- see test_bridge_security_mapping.py /
# the task's own deliverable report for why this makes
# split_history_verified=False the only honest choice for HON, unlike
# MRK/DOW/SPY/MCD (all confirmed split-free through the same cutoff).
HON_HISTORICAL_TIMESTAMPS = [1769005800, 1769092200, 1769178600, 1769437800, 1769524200, 1769610600, 1769697000, 1769783400, 1770042600, 1770129000, 1770215400, 1770301800, 1770388200, 1770647400, 1770733800, 1770820200, 1770906600, 1770993000]
HON_HISTORICAL_CLOSE = [229.858414, 233.392761, 232.260101, 231.945465, 231.683273, 227.205032, 238.321976, 238.615631, 238.657578, 242.170944, 246.827484, 245.254333, 250.005249, 251.536438, 255.207138, 254.535919, 251.525955, 253.15155]

# MCD: real trading days bracketing CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1's
# real 2026-05-07 disclosure window.
MCD_HISTORICAL_TIMESTAMPS = [1777296600, 1777383000, 1777469400, 1777555800, 1777642200, 1777901400, 1777987800, 1778074200, 1778160600, 1778247000, 1778506200, 1778592600, 1778679000, 1778765400, 1778851800, 1779111000, 1779197400, 1779283800, 1779370200, 1779456600]
MCD_HISTORICAL_CLOSE = [290.209991, 292.390015, 290.079987, 293.589996, 286.640015, 284.100006, 285.170013, 284.100006, 283.700012, 275.75, 274.600006, 274.839996, 275.700012, 274.970001, 276.390015, 282.470001, 280.799988, 280.269989, 284.179993, 282.269989]

# SPY (market benchmark) spans the union of the DOW/HON window, the
# (corrected) MRK window, and the MCD window above -- it also doubles as
# the real session calendar's own source series (see trading_calendar.py's
# own warning against inferring a calendar from one single, possibly
# gap-prone security). The array is not contiguous across all three
# windows (no bars between 2026-03-10 and 2026-04-27) -- harmless, since
# no candidate's own session-offset arithmetic ever spans across that gap.
SPY_HISTORICAL_TIMESTAMPS = [1769005800, 1769092200, 1769178600, 1769437800, 1769524200, 1769610600, 1769697000, 1769783400, 1770042600, 1770129000, 1770215400, 1770301800, 1770388200, 1770647400, 1770733800, 1770820200, 1770906600, 1770993000, 1771338600, 1771425000, 1771511400, 1771597800, 1771857000, 1771943400, 1772029800, 1772116200, 1772202600, 1772461800, 1772548200, 1772634600, 1772721000, 1772807400, 1773063000, 1773149400, 1777296600, 1777383000, 1777469400, 1777555800, 1777642200, 1777901400, 1777987800, 1778074200, 1778160600, 1778247000, 1778506200, 1778592600, 1778679000, 1778765400, 1778851800, 1779111000, 1779197400, 1779283800, 1779370200, 1779456600]
SPY_HISTORICAL_CLOSE = [685.400024, 688.97998, 689.22998, 692.72998, 695.48999, 695.419983, 694.039978, 691.969971, 695.409973, 689.530029, 686.190002, 677.619995, 690.619995, 693.950012, 692.119995, 691.960022, 681.27002, 681.75, 682.849976, 686.289978, 684.47998, 689.429993, 682.390015, 687.349976, 693.150024, 689.299988, 685.98999, 686.380005, 680.330017, 685.130005, 681.309998, 672.380005, 678.27002, 677.179993, 715.169983, 711.690002, 711.580017, 718.659973, 720.650024, 718.01001, 723.77002, 733.830017, 731.580017, 737.619995, 739.299988, 738.179993, 742.309998, 748.169983, 739.169983, 738.650024, 733.72998, 741.25, 742.719971, 745.640015]


def _historical_quote_response(timestamps, closes, adjcloses=None):
    return {
        "chart": {
            "result": [
                {
                    "timestamp": timestamps,
                    "indicators": {
                        "quote": [{"close": closes}],
                        "adjclose": [{"adjclose": adjcloses if adjcloses is not None else closes}],
                    },
                }
            ]
        }
    }


class HistoricalDailyBarsTests(unittest.TestCase):
    """`price_observations_from_historical_bars`/`trading_sessions_from_historical_bars`
    -- the Benchmark B price-data foundation. Real MRK/SPY bars (see
    module docstring); dates/values are the real, unmodified series."""

    def test_real_close_bars_become_split_adjusted_only_observations(self) -> None:
        bundle = _new_bundle()
        sessions = [dt.datetime.fromtimestamp(t, tz=dt.timezone.utc).date() for t in MRK_HISTORICAL_TIMESTAMPS]
        calendar = ExplicitTradingCalendar(sessions, dt.time(16, 0), market_timezone=_US_MARKET_TIMEZONE)
        response = _historical_quote_response(MRK_HISTORICAL_TIMESTAMPS, MRK_HISTORICAL_CLOSE)
        produced = price_observations_from_historical_bars(
            response, security_id="MRK", documents=bundle["documents"], prices=bundle["prices"],
            trading_calendar=calendar, ingested_at=utc(2026, 9, 30), recorded_at=utc(2026, 9, 30),
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/MRK",
            split_history_verified=True,
        )
        self.assertEqual(len(produced), len(MRK_HISTORICAL_TIMESTAMPS))
        feb24 = next(o for o in produced if o.trading_date == dt.date(2026, 2, 24))
        self.assertAlmostEqual(feb24.close_price, 123.93, places=4)
        self.assertEqual(feb24.adjustment_basis, PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY)
        self.assertNotEqual(feb24.adjustment_basis, PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED)

    def test_reads_close_never_adjclose_even_when_the_response_has_both(self) -> None:
        # Correction (independent review, found real): the producer
        # previously read `adjclose`, which -- fetched today -- is
        # retroactively rescaled for dividends paid between the historical
        # date and today, a real look-ahead-contaminated FACT claim (see
        # this producer's own corrected docstring). It now reads `close`
        # only. Real, concrete divergence: MRK's real adjclose for
        # 2026-02-24/25 differs from `close` by ~$2.50 (three real
        # subsequent $0.85 dividends already baked in) -- if this
        # function ever again reads `adjclose`, this test catches it.
        bundle = _new_bundle()
        sessions = [dt.datetime.fromtimestamp(t, tz=dt.timezone.utc).date() for t in MRK_HISTORICAL_TIMESTAMPS]
        calendar = ExplicitTradingCalendar(sessions, dt.time(16, 0), market_timezone=_US_MARKET_TIMEZONE)
        adjcloses = [
            MRK_HISTORICAL_ADJCLOSE_SAMPLE.get(dt.datetime.fromtimestamp(t, tz=dt.timezone.utc).date(), c)
            for t, c in zip(MRK_HISTORICAL_TIMESTAMPS, MRK_HISTORICAL_CLOSE)
        ]
        response = _historical_quote_response(MRK_HISTORICAL_TIMESTAMPS, MRK_HISTORICAL_CLOSE, adjcloses)
        produced = price_observations_from_historical_bars(
            response, security_id="MRK", documents=bundle["documents"], prices=bundle["prices"],
            trading_calendar=calendar, ingested_at=utc(2026, 9, 30), recorded_at=utc(2026, 9, 30),
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/MRK",
            split_history_verified=True,
        )
        feb24 = next(o for o in produced if o.trading_date == dt.date(2026, 2, 24))
        feb25 = next(o for o in produced if o.trading_date == dt.date(2026, 2, 25))
        self.assertAlmostEqual(feb24.close_price, 123.93, places=4)
        self.assertAlmostEqual(feb25.close_price, 122.459999, places=4)
        self.assertNotAlmostEqual(feb24.close_price, MRK_HISTORICAL_ADJCLOSE_SAMPLE[dt.date(2026, 2, 24)], places=1)
        self.assertNotAlmostEqual(feb25.close_price, MRK_HISTORICAL_ADJCLOSE_SAMPLE[dt.date(2026, 2, 25)], places=1)

    def test_publicly_available_at_is_the_real_sessions_own_close_not_ingestion_time(self) -> None:
        # Central PIT-correctness property (RESEARCH_AS_OF semantics):
        # for a genuine historical backfill performed today, the real
        # public-availability moment of a trading day's close is that
        # trading day's close, never "whenever this backfill script
        # happened to run" -- see market_data.py's own docstring for why
        # reusing price_observation_from_recent_quote()'s fetched_at
        # convention here would be dishonest.
        bundle = _new_bundle()
        sessions = [dt.datetime.fromtimestamp(t, tz=dt.timezone.utc).date() for t in MRK_HISTORICAL_TIMESTAMPS]
        calendar = ExplicitTradingCalendar(sessions, dt.time(16, 0), market_timezone=_US_MARKET_TIMEZONE)
        response = _historical_quote_response(MRK_HISTORICAL_TIMESTAMPS, MRK_HISTORICAL_CLOSE)
        ingestion_time = utc(2026, 9, 30, 12, 0)
        produced = price_observations_from_historical_bars(
            response, security_id="MRK", documents=bundle["documents"], prices=bundle["prices"],
            trading_calendar=calendar, ingested_at=ingestion_time, recorded_at=ingestion_time,
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/MRK",
            split_history_verified=True,
        )
        feb24 = next(o for o in produced if o.trading_date == dt.date(2026, 2, 24))
        self.assertEqual(feb24.publicly_available_at, calendar.session_close_at(dt.date(2026, 2, 24)))
        self.assertNotEqual(feb24.publicly_available_at, ingestion_time)
        self.assertEqual(feb24.ingested_at, ingestion_time)
        self.assertEqual(feb24.recorded_at, ingestion_time)

    def test_replay_is_idempotent(self) -> None:
        bundle = _new_bundle()
        sessions = [dt.datetime.fromtimestamp(t, tz=dt.timezone.utc).date() for t in MRK_HISTORICAL_TIMESTAMPS]
        calendar = ExplicitTradingCalendar(sessions, dt.time(16, 0), market_timezone=_US_MARKET_TIMEZONE)
        response = _historical_quote_response(MRK_HISTORICAL_TIMESTAMPS, MRK_HISTORICAL_CLOSE)
        kwargs = dict(
            security_id="MRK", documents=bundle["documents"], prices=bundle["prices"], trading_calendar=calendar,
            ingested_at=utc(2026, 9, 30), recorded_at=utc(2026, 9, 30),
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/MRK",
            split_history_verified=True,
        )
        first = price_observations_from_historical_bars(response, **kwargs)
        self.assertEqual(len(first), len(MRK_HISTORICAL_TIMESTAMPS))
        second = price_observations_from_historical_bars(response, **kwargs)
        self.assertEqual(second, ())  # every bar already present with an identical value: a true no-op

    def test_a_null_close_bar_is_skipped_never_fabricated(self) -> None:
        bundle = _new_bundle()
        timestamps = [int(utc(2026, 1, 2, 15, 0).timestamp()), int(utc(2026, 1, 3, 15, 0).timestamp())]
        closes = [106.45, None]
        calendar = ExplicitTradingCalendar([dt.date(2026, 1, 2), dt.date(2026, 1, 3)], dt.time(16, 0), market_timezone=_US_MARKET_TIMEZONE)
        response = _historical_quote_response(timestamps, closes)
        produced = price_observations_from_historical_bars(
            response, security_id="MRK", documents=bundle["documents"], prices=bundle["prices"],
            trading_calendar=calendar, ingested_at=utc(2026, 9, 30), recorded_at=utc(2026, 9, 30),
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/MRK",
            split_history_verified=True,
        )
        self.assertEqual(len(produced), 1)
        self.assertEqual(produced[0].trading_date, dt.date(2026, 1, 2))

    def test_trading_sessions_from_historical_bars_reflects_real_calendar_gaps(self) -> None:
        # SPY's own real series has no bar on 2026-02-16 (a real US market
        # holiday, Presidents Day) despite it falling on a weekday --
        # proving the extracted session set is the real trading calendar,
        # not every weekday in range.
        response = _historical_quote_response(SPY_HISTORICAL_TIMESTAMPS, SPY_HISTORICAL_CLOSE)
        sessions = trading_sessions_from_historical_bars(response)
        self.assertNotIn(dt.date(2026, 2, 16), sessions)
        self.assertIn(dt.date(2026, 2, 13), sessions)
        self.assertIn(dt.date(2026, 2, 17), sessions)
        self.assertEqual(sessions, tuple(sorted(sessions)))

    def test_a_revised_provider_value_is_recorded_not_silently_swallowed(self) -> None:
        # Correction (independent review, found real): the previous
        # version's (security_id, trading_date)-only observation_id made
        # a later call with a CHANGED value for an already-recorded date
        # silently no-op, discarding the revision. A genuine revision must
        # instead be recorded as a NEW, independent observation sharing
        # the original's claim_id -- never overwritten, never dropped.
        bundle = _new_bundle()
        calendar = ExplicitTradingCalendar([dt.date(2026, 2, 24), dt.date(2026, 2, 25)], dt.time(16, 0), market_timezone=_US_MARKET_TIMEZONE)
        first_ts = int(utc(2026, 2, 24, 15, 0).timestamp())
        first_response = _historical_quote_response([first_ts], [123.93])
        original_ingested_at = utc(2026, 9, 30)
        first = price_observations_from_historical_bars(
            first_response, security_id="MRK", documents=bundle["documents"], prices=bundle["prices"],
            trading_calendar=calendar, ingested_at=original_ingested_at, recorded_at=original_ingested_at,
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/MRK",
            split_history_verified=True,
        )
        self.assertEqual(len(first), 1)
        original = first[0]
        self.assertEqual(original.publicly_available_at, calendar.session_close_at(dt.date(2026, 2, 24)))

        # A later re-ingestion with a GENUINELY CHANGED provider value for
        # the exact same trading_date (e.g. a provider correction).
        # split_history_verified is irrelevant to a REVISION's own
        # publicly_available_at (always ingested_at, never backdated).
        revised_ingested_at = utc(2026, 10, 15)
        revised_response = _historical_quote_response([first_ts], [124.50])
        second = price_observations_from_historical_bars(
            revised_response, security_id="MRK", documents=bundle["documents"], prices=bundle["prices"],
            trading_calendar=calendar, ingested_at=revised_ingested_at, recorded_at=revised_ingested_at,
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/MRK",
            split_history_verified=True,
        )
        self.assertEqual(len(second), 1)
        revision = second[0]

        # The original observation is still there, immutable and
        # unmutated -- never overwritten, never deleted.
        self.assertIs(bundle["prices"].get(original.observation_id), original)
        self.assertEqual(original.close_price, 123.93)

        # The revision is a genuinely NEW, independent record...
        self.assertNotEqual(revision.observation_id, original.observation_id)
        self.assertEqual(revision.close_price, 124.50)
        # ...sharing the SAME claim lineage as the original (a correction,
        # not an unrelated independent claim)...
        self.assertEqual(revision.claim_id, original.claim_id)
        # ...and honestly dated to when the REVISED figure became known
        # (now), never retroactively claimed as knowable at the original
        # historical close.
        self.assertEqual(revision.publicly_available_at, revised_ingested_at)
        self.assertNotEqual(revision.publicly_available_at, original.publicly_available_at)

        # RESEARCH_AS_OF resolves to the version that was ACTUALLY visible
        # at each as_of -- the original between the two ingestions, the
        # revision afterward -- never the other way around.
        mid_window_as_of = utc(2026, 10, 1)
        visible_before_revision = bundle["prices"].research_as_of("MRK", mid_window_as_of)
        self.assertEqual(len(visible_before_revision), 1)
        self.assertEqual(visible_before_revision[0].close_price, 123.93)

        visible_after_revision = bundle["prices"].research_as_of("MRK", utc(2026, 11, 1))
        self.assertEqual(len(visible_after_revision), 1)
        self.assertEqual(visible_after_revision[0].close_price, 124.50)

    def test_an_identical_revalue_on_replay_is_a_true_no_op(self) -> None:
        # The flip side of the revision test: re-running with the SAME
        # value for an already-recorded date must still be a safe no-op
        # (never a spurious "revision" of an unchanged fact).
        bundle = _new_bundle()
        calendar = ExplicitTradingCalendar([dt.date(2026, 2, 24)], dt.time(16, 0), market_timezone=_US_MARKET_TIMEZONE)
        ts = int(utc(2026, 2, 24, 15, 0).timestamp())
        kwargs = dict(
            security_id="MRK", documents=bundle["documents"], prices=bundle["prices"], trading_calendar=calendar,
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/MRK", split_history_verified=True,
        )
        first = price_observations_from_historical_bars(
            _historical_quote_response([ts], [123.93]), ingested_at=utc(2026, 9, 30), recorded_at=utc(2026, 9, 30), **kwargs
        )
        self.assertEqual(len(first), 1)
        second = price_observations_from_historical_bars(
            _historical_quote_response([ts], [123.93]), ingested_at=utc(2026, 10, 15), recorded_at=utc(2026, 10, 15), **kwargs
        )
        self.assertEqual(second, ())

    def test_split_history_unverified_refuses_to_backdate(self) -> None:
        # Correction (independent review, found real): `close` fetched
        # today can be retroactively rescaled by a stock split that
        # occurred AFTER the historical bar, just as `adjclose` was for
        # dividends -- `SPLIT_ADJUSTED_ONLY` names what the FIELD is, not
        # that THIS bar's exact fetched value is safe to backdate.
        # split_history_verified=False means the caller cannot make that
        # assertion -- every bar must then honestly read "only known now",
        # never a retroactive historical claim.
        bundle = _new_bundle()
        calendar = ExplicitTradingCalendar([dt.date(2026, 2, 24), dt.date(2026, 2, 25)], dt.time(16, 0), market_timezone=_US_MARKET_TIMEZONE)
        response = _historical_quote_response(
            [int(utc(2026, 2, 24, 15, 0).timestamp()), int(utc(2026, 2, 25, 15, 0).timestamp())],
            [123.93, 122.459999],
        )
        ingestion_time = utc(2026, 9, 30)
        produced = price_observations_from_historical_bars(
            response, security_id="MRK", documents=bundle["documents"], prices=bundle["prices"],
            trading_calendar=calendar, ingested_at=ingestion_time, recorded_at=ingestion_time,
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/MRK",
            split_history_verified=False,
        )
        self.assertEqual(len(produced), 2)
        for obs in produced:
            self.assertEqual(obs.publicly_available_at, ingestion_time)
            self.assertNotEqual(obs.publicly_available_at, calendar.session_close_at(obs.trading_date))

    def test_a_later_split_never_falsely_backdates_the_rescaled_value(self) -> None:
        # Regression case: a security that DID undergo a later stock split
        # between the historical bar and the fetch/ingestion cutoff.
        # Simulates a real 2-for-1 split: the bar's TRUE historical close
        # was $200, but a current fetch (after the split) shows $100 for
        # that same historical date (Yahoo's own documented retroactive
        # rescaling, exactly like AAPL's real 2020 split already
        # established for `price_observation_from_recent_quote`). An
        # honest caller who correctly knows about this split passes
        # split_history_verified=False -- proving the producer does NOT
        # claim the present $100 (normalized) value was knowable at the
        # original historical close, where the real traded price was $200.
        bundle = _new_bundle()
        calendar = ExplicitTradingCalendar([dt.date(2026, 1, 5)], dt.time(16, 0), market_timezone=_US_MARKET_TIMEZONE)
        split_rescaled_close = 100.0  # the true historical close ($200) retroactively halved by the later split
        response = _historical_quote_response([int(utc(2026, 1, 5, 15, 0).timestamp())], [split_rescaled_close])
        ingestion_time = utc(2026, 9, 30)  # after the hypothetical split
        produced = price_observations_from_historical_bars(
            response, security_id="SPLIT-CO", documents=bundle["documents"], prices=bundle["prices"],
            trading_calendar=calendar, ingested_at=ingestion_time, recorded_at=ingestion_time,
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/SPLIT-CO",
            split_history_verified=False,
        )
        self.assertEqual(len(produced), 1)
        obs = produced[0]
        self.assertEqual(obs.close_price, split_rescaled_close)
        # The critical honesty property: this function never claims the
        # split-rescaled $100 was knowable at the 2026-01-05 session close
        # -- it was not; the real traded price that day was $200. It is
        # only honestly claimed knowable NOW (ingestion time).
        self.assertEqual(obs.publicly_available_at, ingestion_time)
        self.assertNotEqual(obs.publicly_available_at, calendar.session_close_at(dt.date(2026, 1, 5)))

    def test_lineage_lookup_ignores_an_unrelated_independent_claim_for_the_same_date(self) -> None:
        # Correction (independent review, found real): PriceObservationRepository
        # explicitly permits multiple independent claim_ids for the same
        # (security_id, trading_date). A lookup keyed on trading_date
        # ALONE (across every claim) could silently select an unrelated
        # provider's claim instead of this function's own lineage,
        # corrupting both idempotency and revision detection. The lookup
        # now filters to THIS function's own deterministic claim_id before
        # indexing by date.
        bundle = _new_bundle()
        calendar = ExplicitTradingCalendar([dt.date(2026, 2, 24)], dt.time(16, 0), market_timezone=_US_MARKET_TIMEZONE)
        trading_date = dt.date(2026, 2, 24)

        # An UNRELATED, independent claim for the exact same
        # (security_id, trading_date), under a scheme this producer never
        # generates -- simulating e.g. a different data source's own
        # already-recorded price for this same day.
        unrelated_doc_id = "MANUALLY-ENTERED-QUOTE-MRK-2026-02-24"
        unrelated_raw = RawDocumentContent("an unrelated provider's own quote record")
        bundle["documents"].add(SourceDocument(
            document_version_id=unrelated_doc_id, source_id=unrelated_doc_id, source_type="PROVIDER_FEED",
            document_location="https://example.com/unrelated-quote", raw_content=unrelated_raw,
            content_hash=unrelated_raw.content_hash(),
            publicly_available_at=calendar.session_close_at(trading_date),
            ingested_at=utc(2026, 2, 24, 22, 0), recorded_at=utc(2026, 2, 24, 22, 0),
        ))
        unrelated_claim = PriceObservation(
            observation_id="MANUALLY-ENTERED-PRICE-MRK-2026-02-24",
            security_id="MRK", trading_date=trading_date, close_price=999.0,
            adjustment_basis=PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY,
            publicly_available_at=calendar.session_close_at(trading_date),
            ingested_at=utc(2026, 2, 24, 22, 0), recorded_at=utc(2026, 2, 24, 22, 0),
            claim_id="UNRELATED-PROVIDER-CLAIM-MRK-2026-02-24",
            source_id=unrelated_doc_id,
        )
        bundle["prices"].add(unrelated_claim)

        ingestion_time = utc(2026, 9, 30)
        response = _historical_quote_response([int(utc(2026, 2, 24, 15, 0).timestamp())], [123.93])
        kwargs = dict(
            security_id="MRK", documents=bundle["documents"], prices=bundle["prices"], trading_calendar=calendar,
            ingested_at=ingestion_time, recorded_at=ingestion_time,
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/MRK", split_history_verified=True,
        )
        first = price_observations_from_historical_bars(response, **kwargs)

        # This producer's own claim was correctly treated as FRESH (never
        # mistaken for a "revision" of, or blocked by, the unrelated
        # claim) -- it is genuinely backdated to the historical close,
        # exactly as a first-time ingestion should be.
        self.assertEqual(len(first), 1)
        own = first[0]
        self.assertEqual(own.close_price, 123.93)
        self.assertEqual(own.publicly_available_at, calendar.session_close_at(trading_date))
        self.assertNotEqual(own.claim_id, unrelated_claim.claim_id)

        # The unrelated claim is completely untouched.
        self.assertIs(bundle["prices"].get(unrelated_claim.observation_id), unrelated_claim)
        self.assertEqual(unrelated_claim.close_price, 999.0)

        # A later call with a GENUINELY CHANGED value for this producer's
        # OWN lineage is correctly detected as a revision of ITS OWN prior
        # claim -- never confused with, or blocked by, the unrelated one.
        revised_ingested_at = utc(2026, 10, 15)
        revised_response = _historical_quote_response([int(utc(2026, 2, 24, 15, 0).timestamp())], [125.00])
        second = price_observations_from_historical_bars(
            revised_response, security_id="MRK", documents=bundle["documents"], prices=bundle["prices"],
            trading_calendar=calendar, ingested_at=revised_ingested_at, recorded_at=revised_ingested_at,
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/MRK", split_history_verified=True,
        )
        self.assertEqual(len(second), 1)
        revision = second[0]
        self.assertEqual(revision.claim_id, own.claim_id)
        self.assertEqual(revision.close_price, 125.00)
        self.assertEqual(revision.publicly_available_at, revised_ingested_at)
        # The unrelated claim remains untouched throughout.
        self.assertIs(bundle["prices"].get(unrelated_claim.observation_id), unrelated_claim)


if __name__ == "__main__":
    unittest.main()
