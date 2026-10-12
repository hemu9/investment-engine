"""S0b-1: diluted vs basic share semantics in `point_in_time.market_data`
(quality-first allocation RFC, owner decision D13, priority 1).

Two defects found on `master` and reproduced here before the fix:

1. `dei:EntityCommonStockSharesOutstanding` -- a BASIC share count at an
   INSTANT (the filing's cover-page date) -- was a member of
   `DILUTED_SHARES_CONCEPTS`. Whenever a filer lacked the diluted
   weighted-average tag, the basic instant count silently became
   `DILUTED_SHARES_OUTSTANDING`: the wrong quantity (basic, not diluted),
   on the wrong basis (instant, not a fiscal period).
2. Diluted-share duration facts were not period-classified. A 10-Q
   reports a quarter-only and a year-to-date weighted average ending on
   the same date, so two different quantities shared one
   `(metric_id, effective_at)` and surfaced as a false
   `CONFLICTING_EVIDENCE`. This is the collision the unmerged
   `docs/EXPECTATIONS_INPUT_COHERENCE_REVIEW.md` (commit `7c013c0`) found
   in 9 of the live experiment's 10 conflicts.

The fix mirrors the already-approved REVENUE period routing exactly
(`docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md`): annual weighted-average
diluted shares go to `DILUTED_SHARES_OUTSTANDING`, quarter-only ones to
`DILUTED_SHARES_OUTSTANDING_QUARTERLY`, and year-to-date or unclassifiable
spans are skipped with a recorded reason, never guessed.

All XBRL responses below are SYNTHETIC, SEC-response-shaped fixtures (a
synthetic filer, "SHARECO"). The quarter/YTD shape is taken from the
review's documented 10-Q pattern; the values are invented. They are not
market evidence.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations import GapStatus
from investment_engine.expectations.enums import TargetVariable
from investment_engine.expectations.reverse_dcf import ReverseDCFAssumptions
from investment_engine.point_in_time import market_data
from investment_engine.point_in_time.market_data import (
    DILUTED_SHARES_CONCEPTS,
    metric_observations_from_xbrl_facts,
)
from tests.expectations.fixtures import add_price, new_engine_bundle


def utc(year: int, month: int, day: int, hour: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, tzinfo=dt.timezone.utc)


CIK = 4242
ACCN_10K = "0004242-26-000010"
ACCN_10Q = "0004242-26-000020"
ACCEPTED_AT = {ACCN_10K: utc(2026, 2, 20, 21), ACCN_10Q: utc(2026, 7, 10, 21)}

DILUTED = ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding")
BASIC_COVER_PAGE = ("dei", "EntityCommonStockSharesOutstanding")

# Basic, instant, cover-page count only: no diluted weighted-average tag.
BASIC_ONLY = {
    BASIC_COVER_PAGE: {"units": {"shares": [
        {"end": "2026-02-13", "val": 41_000_000, "accn": ACCN_10K, "form": "10-K"},
    ]}},
}

# A 10-Q's quarter-only (91 days) and year-to-date (181 days) weighted
# averages ending on the same date, with different values, plus the prior
# 10-K's annual figure.
DILUTED_ANNUAL_QUARTER_AND_YTD = {
    DILUTED: {"units": {"shares": [
        {"start": "2025-01-01", "end": "2025-12-31", "val": 40_000_000, "accn": ACCN_10K, "form": "10-K"},
        {"start": "2026-01-01", "end": "2026-06-30", "val": 40_600_000, "accn": ACCN_10Q, "form": "10-Q"},
        {"start": "2026-04-01", "end": "2026-06-30", "val": 40_900_000, "accn": ACCN_10Q, "form": "10-Q"},
    ]}},
}


def _bundle():
    return new_engine_bundle()


def _ingest(bundle, concept_responses):
    return metric_observations_from_xbrl_facts(
        company_id="SHARECO", cik=CIK, concept_responses=concept_responses, filing_accepted_at=ACCEPTED_AT,
        documents=bundle["documents"], metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"], run_id="run-s0b1",
        methodology_version="phase4-methodology-v0", ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
    )


def _visible(bundle, metric_id: str):
    return bundle["metric_observations"].research_as_of(metric_id, "SHARECO", utc(2026, 9, 1))


class DilutedShareConceptFamilyTests(unittest.TestCase):
    def test_the_diluted_family_holds_only_the_diluted_weighted_average_concept(self) -> None:
        self.assertEqual(DILUTED_SHARES_CONCEPTS, (DILUTED,))
        self.assertNotIn(BASIC_COVER_PAGE, DILUTED_SHARES_CONCEPTS)

    def test_basic_cover_page_shares_never_become_diluted_shares(self) -> None:
        bundle = _bundle()
        result = _ingest(bundle, BASIC_ONLY)
        self.assertEqual(_visible(bundle, "DILUTED_SHARES_OUTSTANDING"), ())
        self.assertNotIn("DILUTED_SHARES_OUTSTANDING", result.concepts_used)
        self.assertTrue(any(s.startswith("DILUTED_SHARES_OUTSTANDING:") for s in result.skipped), result.skipped)

    def test_a_company_reporting_only_basic_shares_cannot_reach_a_reverse_dcf_solve(self) -> None:
        bundle = _bundle()
        _ingest(bundle, {
            **BASIC_ONLY,
            ("us-gaap", "Revenues"): {"units": {"USD": [
                {"start": "2025-01-01", "end": "2025-12-31", "val": 900_000_000, "accn": ACCN_10K},
            ]}},
        })
        add_price(bundle, "P-SHARECO", "SHARECO", dt.date(2026, 9, 1), 50.0, publicly_available_at=utc(2026, 9, 1, 21))
        gap = bundle["engine"].evaluate(
            company_id="SHARECO", security_id="SHARECO", as_of=utc(2026, 9, 2),
            assumptions=ReverseDCFAssumptions(
                target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.09,
                forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.15, fixed_terminal_growth=0.025,
                net_debt_override=0.0,
            ),
        )
        self.assertIs(gap.gap_status, GapStatus.INSUFFICIENT_EVIDENCE)
        self.assertIsNone(gap.implied_revenue_growth)


class DilutedSharePeriodRoutingTests(unittest.TestCase):
    def test_annual_quarter_and_ytd_diluted_shares_route_by_period_kind(self) -> None:
        bundle = _bundle()
        result = _ingest(bundle, DILUTED_ANNUAL_QUARTER_AND_YTD)
        annual = _visible(bundle, "DILUTED_SHARES_OUTSTANDING")
        quarterly = _visible(bundle, market_data.DILUTED_SHARES_QUARTERLY_METRIC_ID)
        self.assertEqual([(o.effective_at, o.reported_value) for o in annual], [(utc(2025, 12, 31), 40_000_000.0)])
        self.assertEqual([(o.effective_at, o.reported_value) for o in quarterly], [(utc(2026, 6, 30), 40_900_000.0)])
        self.assertTrue(any("YTD_HALF" in s for s in result.skipped), result.skipped)

    def test_quarter_and_ytd_sharing_an_end_date_no_longer_collide_under_one_metric(self) -> None:
        bundle = _bundle()
        _ingest(bundle, DILUTED_ANNUAL_QUARTER_AND_YTD)
        for metric_id in ("DILUTED_SHARES_OUTSTANDING", market_data.DILUTED_SHARES_QUARTERLY_METRIC_ID):
            by_date: dict = {}
            for o in _visible(bundle, metric_id):
                by_date.setdefault(o.effective_at, set()).add(o.reported_value)
            self.assertTrue(all(len(values) == 1 for values in by_date.values()), (metric_id, by_date))

    def test_an_instant_fact_under_the_diluted_concept_is_rejected_as_malformed(self) -> None:
        bundle = _bundle()
        result = _ingest(bundle, {DILUTED: {"units": {"shares": [
            {"end": "2025-12-31", "val": 40_000_000, "accn": ACCN_10K},
        ]}}})
        self.assertEqual(_visible(bundle, "DILUTED_SHARES_OUTSTANDING"), ())
        self.assertTrue(any("missing start/end" in s for s in result.skipped), result.skipped)


class InheritedPeriodWindowLimitationTests(unittest.TestCase):
    """Diluted shares are classified by exactly the same windows as revenue
    (S0b-1). D9 (annual-period RFC stage 2): under classification rule
    version 2 a 52-week fiscal year (363 elapsed days) is ANNUAL for shares
    exactly as for revenue, so such filers stay consistent rather than
    half-classified. The reported weighted average is stored as reported,
    never rescaled; a neighbouring span outside the windows is still skipped
    for shares like revenue."""

    def test_a_real_52_week_fiscal_year_diluted_share_fact_is_classified_like_revenue(self) -> None:
        from tests.point_in_time.test_market_data import REAL_ACCEPTED_AT, REAL_DILUTED_SHARES_RESPONSE

        bundle = _bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="AAPL", cik=320193, concept_responses={DILUTED: REAL_DILUTED_SHARES_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT, documents=bundle["documents"],
            metric_observations=bundle["metric_observations"], chunks=bundle["chunks"], period_identities=bundle["period_identities"], run_id="run-s0b1-aapl",
            methodology_version="phase4-methodology-v0", ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
        )
        (shares,) = bundle["metric_observations"].research_as_of("DILUTED_SHARES_OUTSTANDING", "AAPL", utc(2026, 9, 1))
        self.assertEqual(shares.reported_value, 889292000.0)  # the weighted average as reported, never rescaled
        record = bundle["period_identities"].get_exact(shares.observation_id)
        self.assertEqual((record.elapsed_days, record.annual_length_class.value), (363, "ELAPSED_363"))
        self.assertEqual(market_data._classify_duration_kind("2006-10-01", "2007-09-29"), "ANNUAL")  # the same rule as revenue
        self.assertFalse(any(s.startswith("DILUTED_SHARES_OUTSTANDING") for s in result.skipped), result.skipped)

    def test_a_span_outside_the_windows_is_still_skipped_for_shares_like_revenue(self) -> None:
        bundle = _bundle()
        result = metric_observations_from_xbrl_facts(
            company_id="SYNTH", cik=777, concept_responses={DILUTED: {"units": {"shares": [
                {"start": "2024-01-02", "end": "2024-12-31", "val": 100, "accn": ACCN_10K},  # 364: annual
                {"start": "2024-01-04", "end": "2024-12-31", "val": 100, "accn": ACCN_10K},  # 362: outside
                {"start": "2023-12-26", "end": "2024-12-31", "val": 100, "accn": ACCN_10K},  # 371: outside
            ]}}}, filing_accepted_at=ACCEPTED_AT, documents=bundle["documents"],
            metric_observations=bundle["metric_observations"], chunks=bundle["chunks"],
            period_identities=bundle["period_identities"], run_id="run-s2", methodology_version="phase4-methodology-v0",
            ingested_at=utc(2026, 9, 1), recorded_at=utc(2026, 9, 1),
        )
        self.assertEqual(len(bundle["metric_observations"].research_as_of("DILUTED_SHARES_OUTSTANDING", "SYNTH", utc(2030, 1, 1))), 1)
        self.assertEqual(sum("classified as OTHER" in s for s in result.skipped), 2, result.skipped)


if __name__ == "__main__":
    unittest.main()
