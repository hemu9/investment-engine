"""Acceptance tests for Benchmark B (`docs/ENGINE_SPEC.md` §§22-23:
"change + repricing") -- the real `RepricingEngine`'s raw §22 vector for
every candidate Benchmark A already promotes, built on a real,
DEVELOPMENT-only historical price-data foundation.

Real price data: MRK/DOW/SPY historical daily `close` bars
(`PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY`) from
`tests.point_in_time.test_market_data`'s own real, trimmed Yahoo Finance
fixtures (see that module's docstring). No price is fabricated anywhere in
this file.

**Correction (independent audit H1): the anchor must be a verified FIRST
disclosure.** An earlier version of this file asserted that
`CASE-MERCK-SUCCESS-1` got "a genuine non-null repricing vector" anchored on
its FY2025 10-K's acceptance (2026-02-24T21:15:30Z), calling that "the real
10-K filing's own disclosure instant". It was not: Merck's FY2025 earnings
release (8-K Item 2.02) was public on 2026-02-03, fifteen sessions earlier,
so that vector measured an unrelated session. The MRK candidate now has NO
established first-disclosure anchor (its only evidence is the XBRL filing)
and Benchmark B computes no vector for it -- tested directly below
(`FirstDisclosureAnchorTests`). `CASE-DOW-NARRATIVE-NUANCE-1`'s evidence
document IS Dow's own earnings release, so it keeps a vector anchored on
that release's verified instant. Tests that used MRK only as a vehicle for
other properties (same-cutoff fairness, basis mismatch, partial vectors)
now use DOW.

**Provenance (independent audit H3).** Every candidate here rests on
synthetic/fixture-authored inputs (MRK: synthetic FY2024 baseline; DOW: a
synthetic baseline and a hand-derived current value), and every output
row now says so (`evidence_provenance=SYNTHETIC_OR_FIXTURE_DERIVED`). A
repricing vector here is real price movement around a real event -- never
evidence that the candidate's own change was a genuine historical
discovery.

**Same-cutoff fairness (independent review, found real).**
`compute_benchmark_b_repricings` takes no caller-supplied `as_of` -- it is
always `run_result.case.evaluation_date`, exactly matching the historical
boundary Benchmark A and the full engine are themselves evaluated at.

Corpus V2 is never imported, referenced, or touched anywhere in this
file -- only the existing DEVELOPMENT corpus (`tests.evaluation.corpus_cases`/
`corpus_cases_bridge`)."""

from __future__ import annotations

from zoneinfo import ZoneInfo

import dataclasses
import datetime as dt
import unittest

from investment_engine.evaluation import (
    BenchmarkBComparison,
    BenchmarkBRepricing,
    CaseEvidenceProvenance,
    DisclosureRole,
    EvaluationPartition,
    RealEvidenceSource,
    RepricingAnchorStatus,
    benchmark_a_promoted_candidate_ids,
    compute_benchmark_b_repricings,
    compute_benchmark_b_repricings_across_cases,
)
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
from investment_engine.point_in_time.market_data import price_observations_from_historical_bars
from investment_engine.point_in_time.universe import InMemoryUniverseSnapshotRepository
from investment_engine.repricing.enums import EconomicInterpretabilityStatus, PriceAdjustmentBasis, RepricingBlockingReason, RepricingClassification
from investment_engine.repricing.event_repricing import InMemoryEventRepricingRepository
from investment_engine.repricing.long_term_rerating import InMemoryLongTermReratingRepository
from investment_engine.repricing.prices import InMemoryPriceObservationRepository, PriceObservation
from investment_engine.repricing.repricing_engine import RepricingEngine
from investment_engine.repricing.trading_calendar import ExplicitTradingCalendar

from tests.evaluation.corpus_cases import build_corpus_with_bundle
from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases_with_bundle
from tests.evaluation.fixtures_corpus import real_evidence_source_for_corpus_v1
from tests.point_in_time.test_market_data import (
    DOW_HISTORICAL_CLOSE,
    DOW_HISTORICAL_TIMESTAMPS,
    MRK_HISTORICAL_CLOSE,
    MRK_HISTORICAL_TIMESTAMPS,
    SPY_HISTORICAL_CLOSE,
    SPY_HISTORICAL_TIMESTAMPS,
)
from tests.categories import requires_corpus_v1


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


_INGESTED_AT = utc(2026, 9, 30)
# The real U.S. regular close, 4:00 PM America/New_York, DST-aware (audit M2).
_CLOSE_TIME = dt.time(16, 0)
_US_MARKET_TIMEZONE = ZoneInfo("America/New_York")


def _historical_response(timestamps, closes):
    return {
        "chart": {
            "result": [
                {
                    "timestamp": timestamps,
                    "indicators": {"quote": [{"close": closes}], "adjclose": [{"adjclose": closes}]},
                }
            ]
        }
    }


def new_repricing_bundle(*, trading_calendar=None):
    """A real repricing engine wired with real, historical MRK/DOW/SPY
    price data (the `close` field, `SPLIT_ADJUSTED_ONLY` -- see
    `price_observations_from_historical_bars`'s own corrected docstring
    for why not `adjclose`). `split_history_verified=True`: a real
    `events=splits` query (this task's own deliverable report) confirmed
    zero stock splits for MRK/DOW/SPY from before the earliest bar here
    through at least `_INGESTED_AT`, the actual acquisition cutoff -- not
    assumed, independently checked. SPY is both the market benchmark and
    the real session-calendar source (its own real series has no gap
    across this window). No sector/universe data is wired (see
    benchmark_b.py's own module docstring: an honest, explicitly-flagged
    partial-vector gap, never fabricated)."""
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    prices = InMemoryPriceObservationRepository(documents, chunks)
    universe = InMemoryUniverseSnapshotRepository()
    data_health = InMemoryDataHealthRunRepository()
    event_repricings = InMemoryEventRepricingRepository()
    long_term_ratings = InMemoryLongTermReratingRepository()

    sessions = sorted({dt.datetime.fromtimestamp(t, tz=dt.timezone.utc).date() for t in SPY_HISTORICAL_TIMESTAMPS})
    calendar = trading_calendar or ExplicitTradingCalendar(sessions, _CLOSE_TIME, market_timezone=_US_MARKET_TIMEZONE)

    for security_id, timestamps, closes in (
        ("MRK", MRK_HISTORICAL_TIMESTAMPS, MRK_HISTORICAL_CLOSE),
        ("DOW", DOW_HISTORICAL_TIMESTAMPS, DOW_HISTORICAL_CLOSE),
        ("SPY", SPY_HISTORICAL_TIMESTAMPS, SPY_HISTORICAL_CLOSE),
    ):
        price_observations_from_historical_bars(
            _historical_response(timestamps, closes),
            security_id=security_id, documents=documents, prices=prices, trading_calendar=calendar,
            ingested_at=_INGESTED_AT, recorded_at=_INGESTED_AT,
            source_locator=f"https://query1.finance.yahoo.com/v8/finance/chart/{security_id}",
            split_history_verified=True,
        )

    engine = RepricingEngine(
        prices=prices, universe=universe, data_health=data_health,
        event_repricings=event_repricings, long_term_ratings=long_term_ratings,
        trading_calendar=calendar, long_term_horizon_tolerance_sessions=5,
        market_benchmark_security_id="SPY", sector_benchmark_security_ids={},
        methodology_version="benchmark_b_v0", run_id="benchmark-b-test",
        classification_rule=None,
    )
    return {
        "documents": documents, "prices": prices, "universe": universe, "data_health": data_health,
        "event_repricings": event_repricings, "long_term_ratings": long_term_ratings,
        "trading_calendar": calendar, "engine": engine,
    }


_REAL_WORLD_IDENTITY_SECURITY_IDS = {"MRK", "DOW"}

_NINE_CASE_IDS = (
    "CASE-AAPL-FISCAL-CALENDAR", "CASE-SMG-CONCEPT-TRANSITION", "CASE-TRV-SOURCE-MISSING",
    "CASE-AMGN-QUIET-DAY", "CASE-MCD-COMP-SALES-DECELERATION", "CASE-DOW-NARRATIVE-NUANCE",
    "CASE-HON-BACKLOG-GAP", "CASE-WMT-HUMAN-DECISION", "CASE-MERCK-SUCCESS",
)
_MERCK_10K_ACCEPTED_AT = utc(2026, 2, 24, 21, 15, 30)
_DOW_Q4_RELEASE_AT = dt.datetime.fromisoformat("2026-01-29T06:09:25-05:00")


class _CorpusFixture(unittest.TestCase):
    """Shared real-corpus setup: both DEVELOPMENT bundles, built once."""

    @classmethod
    def setUpClass(cls) -> None:
        results9, bundle9 = build_corpus_with_bundle()
        results4, bundle4 = build_bridge_variant_cases_with_bundle()
        cls.results = {case.case_id: run_result for case, run_result in (*results9, *results4)}
        # Two independent change_candidates repositories (one per shared
        # bundle) -- a case's own candidate_id is only ever looked up
        # against the repository from its OWN run, never cross-wired.
        cls.change_candidates_9 = bundle9["change_candidates"]
        cls.change_candidates_4 = bundle4["change_candidates"]

    def _change_candidates_for(self, case_id: str):
        return self.change_candidates_9 if case_id in _NINE_CASE_IDS else self.change_candidates_4

    def _compute(self, case_id, *, bundle, run_result=None, real_evidence_lookup=real_evidence_source_for_corpus_v1):
        return compute_benchmark_b_repricings(
            run_result or self.results[case_id], change_candidates=self._change_candidates_for(case_id),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS,
            bridge_security_mappings={}, real_evidence_lookup=real_evidence_lookup,
        )


@requires_corpus_v1
class RealCorpusBenchmarkBTests(_CorpusFixture):
    """Runs Benchmark B against the real, unmodified 13-case DEVELOPMENT
    corpus -- the same corpus Benchmark A's own `RealCorpusUnchangedTests`
    locks in."""

    def test_candidate_identity_matches_benchmark_a_exactly(self) -> None:
        bundle = new_repricing_bundle()
        for case_id, run_result in self.results.items():
            comparison = self._compute(case_id, bundle=bundle)
            self.assertEqual(comparison.candidate_ids, benchmark_a_promoted_candidate_ids(run_result))
            self.assertEqual(comparison.case_id, case_id)

    def test_dow_candidate_is_anchored_on_its_own_verified_earnings_release(self) -> None:
        # The candidate's own evidence document IS Dow's Q4 FY2025 earnings
        # release (corpus_v1, a declared issuer primary disclosure), so its
        # publication instant is a verified first-disclosure anchor.
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-DOW-NARRATIVE-NUANCE"]
        self.assertEqual(run_result.case.evaluation_date, utc(2026, 2, 1))
        comparison = self._compute("CASE-DOW-NARRATIVE-NUANCE", bundle=bundle)
        self.assertEqual(len(comparison.repricings), 1)
        repricing = comparison.repricings[0]
        self.assertIs(repricing.repricing_anchor_status, RepricingAnchorStatus.ISSUER_PRIMARY_DISCLOSURE_VERIFIED)
        self.assertEqual(repricing.repricing_anchor_at, _DOW_Q4_RELEASE_AT)
        self.assertEqual(repricing.repricing_anchor_document_version_id, "DOW-Q4FY2025-EARNINGS_RELEASE")
        self.assertEqual(repricing.candidate_publicly_available_at, _DOW_Q4_RELEASE_AT)
        rep = repricing.event_repricing
        self.assertIsNotNone(rep)
        self.assertEqual(rep.event_time, repricing.repricing_anchor_at)
        self.assertEqual(rep.event_session_date, dt.date(2026, 1, 29))
        self.assertEqual(rep.prior_session_date, dt.date(2026, 1, 28))
        self.assertEqual(rep.one_day_session_date, dt.date(2026, 1, 30))
        self.assertIsNotNone(rep.event_day_return)
        self.assertIsNotNone(rep.one_day_return)
        self.assertIsNotNone(rep.market_excess_return)
        # Same-cutoff fairness: evaluation_date (2026-02-01) is BEFORE the
        # +5 session's own close (2026-02-05) -- honestly None.
        self.assertEqual(rep.five_day_session_date, dt.date(2026, 2, 5))
        self.assertIsNone(rep.five_day_return)
        self.assertEqual(rep.five_day_blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)
        # Audit H3: the vector is real price movement around a real release,
        # but the candidate's own change rests on fixture-authored inputs.
        self.assertIs(repricing.evidence_provenance, CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED)

    def test_fiscal_availability_and_anchor_timestamps_remain_distinct_fields(self) -> None:
        # ChangeCandidate.event_time is never modified; the PIT-gating
        # availability and the (verified or absent) anchor stay separate.
        bundle = new_repricing_bundle()
        merck = self._compute("CASE-MERCK-SUCCESS", bundle=bundle).repricings[0]
        candidate = self._change_candidates_for("CASE-MERCK-SUCCESS").get("CASE-MERCK-SUCCESS-1")
        self.assertEqual(candidate.event_time, utc(2025, 12, 31))  # untouched
        self.assertEqual(merck.underlying_fact_effective_at, candidate.event_time)
        self.assertEqual(merck.candidate_publicly_available_at, candidate.publicly_available_at)
        self.assertEqual(merck.candidate_publicly_available_at, _MERCK_10K_ACCEPTED_AT)
        self.assertIsNone(merck.repricing_anchor_at)  # neither of the two above is ever used as the anchor

    def test_bridge_candidates_without_a_supplied_mapping_have_no_real_world_security_mapping(self) -> None:
        # The anchor and the security mapping are independent conditions:
        # MCD-T2's anchor IS verified (its evidence document is a corpus_v1
        # release), yet with no mapping supplied there is still no vector.
        bundle = new_repricing_bundle()
        comparison = self._compute("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2", bundle=bundle)
        self.assertEqual(len(comparison.repricings), 1)
        repricing = comparison.repricings[0]
        self.assertFalse(repricing.has_real_world_security_mapping)
        self.assertIs(repricing.repricing_anchor_status, RepricingAnchorStatus.ISSUER_PRIMARY_DISCLOSURE_VERIFIED)
        self.assertIsNone(repricing.event_repricing)
        # Audit M3: HON-BRIDGE / DOW-PRICING-BRIDGE are no longer promoted at all (their
        # seeded baselines never stated a comparison basis), so Benchmark B has no row for them.
        for case_id in ("CASE-HON-BACKLOG-GAP-BRIDGE", "CASE-DOW-PRICING-BRIDGE"):
            self.assertEqual(self._compute(case_id, bundle=bundle).repricings, ())

    def test_no_filtering_every_promoted_candidate_across_the_corpus_appears(self) -> None:
        bundle = new_repricing_bundle()
        comparisons9 = compute_benchmark_b_repricings_across_cases(
            [self.results[cid] for cid in _NINE_CASE_IDS],
            change_candidates=self.change_candidates_9, repricing_engine=bundle["engine"],
            real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
            real_evidence_lookup=real_evidence_source_for_corpus_v1,
        )
        comparisons4 = compute_benchmark_b_repricings_across_cases(
            [self.results[cid] for cid in ("CASE-HON-BACKLOG-GAP-BRIDGE", "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2", "CASE-DOW-PRICING-BRIDGE")],
            change_candidates=self.change_candidates_4, repricing_engine=bundle["engine"],
            real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
            real_evidence_lookup=real_evidence_source_for_corpus_v1,
        )
        all_repricings = {r.candidate_id: r for c in (*comparisons9, *comparisons4) for r in c.repricings}
        # Audit M3: HON-BRIDGE-1 / DOW-PRICING-BRIDGE-1 are no longer Benchmark A promotions.
        self.assertEqual(
            set(all_repricings),
            {"CASE-MERCK-SUCCESS-1", "CASE-DOW-NARRATIVE-NUANCE-1", "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1"},
        )
        # The unanchored MRK candidate is reported, never filtered out.
        self.assertIs(
            all_repricings["CASE-MERCK-SUCCESS-1"].repricing_anchor_status,
            RepricingAnchorStatus.FIRST_DISCLOSURE_NOT_ESTABLISHED,
        )
        # Zero cases have more than 1 promoted candidate (matches
        # test_benchmark_a.py's own RealCorpusUnchangedTests result); the
        # other cases contribute zero candidates each, never filtered
        # out of the comparison -- they simply have none to report.
        empty_cases = {c.case_id for c in comparisons9 if not c.repricings}
        self.assertEqual(len(empty_cases), 7)

    def test_every_output_row_states_its_synthetic_or_fixture_derived_provenance(self) -> None:
        # Audit H3: provenance survives onto every Benchmark B output, not
        # only the bridge rows that happen to carry an evidence_realism_status.
        bundle = new_repricing_bundle()
        for case_id in self.results:
            comparison = self._compute(case_id, bundle=bundle)
            self.assertIs(comparison.evidence_provenance, CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED)
            for repricing in comparison.repricings:
                self.assertIs(repricing.evidence_provenance, CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED)

    def test_classification_is_always_unknown_no_threshold_invented(self) -> None:
        bundle = new_repricing_bundle()
        rep = self._compute("CASE-DOW-NARRATIVE-NUANCE", bundle=bundle).repricings[0].event_repricing
        self.assertEqual(rep.classification, RepricingClassification.UNKNOWN)

    def test_economic_interpretability_stays_unknown_never_fabricated_clean(self) -> None:
        bundle = new_repricing_bundle()
        rep = self._compute("CASE-DOW-NARRATIVE-NUANCE", bundle=bundle).repricings[0].event_repricing
        self.assertEqual(rep.economic_interpretability, EconomicInterpretabilityStatus.UNKNOWN)

    def test_partial_vector_sector_excess_is_honestly_unavailable_not_fabricated(self) -> None:
        # No UniverseSnapshot/sector-benchmark mapping was wired (see
        # new_repricing_bundle()'s own docstring) -- sector_excess_return
        # must stay None with the engine's own existing
        # NO_SECTOR_ASSIGNED reason, while the security-level returns
        # remain genuinely populated: this is EventRepricing's own
        # existing partial-vector behavior, not a new completeness rule.
        bundle = new_repricing_bundle()
        rep = self._compute("CASE-DOW-NARRATIVE-NUANCE", bundle=bundle).repricings[0].event_repricing
        self.assertIsNone(rep.sector)
        self.assertIsNone(rep.sector_excess_return)
        self.assertEqual(rep.sector_excess_blocking_reason, RepricingBlockingReason.NO_SECTOR_ASSIGNED)
        self.assertIsNotNone(rep.event_day_return)
        self.assertIsNotNone(rep.market_excess_return)

    def test_future_leakage_a_price_after_evaluation_date_cannot_influence_benchmark_b(self) -> None:
        # Benchmark B takes no caller-supplied as_of at all -- this test
        # proves the gate is genuinely driven by
        # run_result.case.evaluation_date, not some unrelated reason (the
        # data "just not existing" would look identical from the outside,
        # so this test shows the SAME real price becomes visible once
        # evaluation_date moves far enough forward).
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-DOW-NARRATIVE-NUANCE"]
        rep_real = self._compute("CASE-DOW-NARRATIVE-NUANCE", bundle=bundle).repricings[0].event_repricing
        self.assertIsNone(rep_real.five_day_return)
        self.assertEqual(rep_real.five_day_blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)

        later_case = dataclasses.replace(run_result.case, evaluation_date=utc(2026, 2, 10))
        later_run_result = dataclasses.replace(run_result, case=later_case)
        rep_later = self._compute("CASE-DOW-NARRATIVE-NUANCE", bundle=bundle, run_result=later_run_result).repricings[0].event_repricing
        self.assertIsNotNone(rep_later.five_day_return)
        self.assertAlmostEqual(rep_real.event_day_return, rep_later.event_day_return, places=9)

    def test_adjustment_basis_mismatch_blocks_rather_than_silently_mixing_bases(self) -> None:
        # Re-ingests the DOW event-session price a second time under an
        # independent claim_id on an INCOMPATIBLE basis -- the engine's
        # own _resolve_day_price must then refuse the whole event (never
        # silently pick one, never silently compute across the mismatch).
        bundle = new_repricing_bundle()
        event_date = dt.date(2026, 1, 29)
        existing = next(o for o in bundle["prices"].research_as_of("DOW", utc(2026, 2, 1)) if o.trading_date == event_date)
        conflicting = PriceObservation(
            observation_id="HIST-MARKET-PRICE-DOW-2026-01-29-UNADJUSTED-DUPLICATE",
            security_id="DOW", trading_date=event_date, close_price=existing.close_price,
            adjustment_basis=PriceAdjustmentBasis.UNADJUSTED,
            publicly_available_at=bundle["trading_calendar"].session_close_at(event_date),
            ingested_at=_INGESTED_AT, recorded_at=_INGESTED_AT,
            claim_id="DOW-2026-01-29-ALT-CLAIM",
            source_id=existing.source_id,
        )
        bundle["prices"].add(conflicting)

        rep = self._compute("CASE-DOW-NARRATIVE-NUANCE", bundle=bundle).repricings[0].event_repricing
        self.assertIsNone(rep.event_day_return)
        self.assertEqual(rep.blocking_reason, RepricingBlockingReason.INCONSISTENT_PRICE_ADJUSTMENT_BASIS)
        self.assertEqual(rep.classification, RepricingClassification.UNKNOWN)

    def test_corpus_v2_is_never_imported_or_referenced(self) -> None:
        import investment_engine.evaluation.benchmark_b as benchmark_b_module

        with open(benchmark_b_module.__file__) as f:
            source = f.read()
        self.assertNotIn("corpus_v2", source.lower())
        self.assertNotIn("CorpusV2", source)
        self.assertNotIn("ValidationSelection", source)


@requires_corpus_v1
class FirstDisclosureAnchorTests(_CorpusFixture):
    """Audit H1 regression: an XBRL fact's filing-acceptance instant is a
    LATEST availability bound, never treated as the market-reaction event
    merely because the extracted value came from that filing. Real case:
    `CASE-MERCK-SUCCESS-1` -- its only evidence is its FY2025 10-K's XBRL
    (accepted 2026-02-24T21:15:30Z), while Merck's earnings release
    publishing the same figures was public 2026-02-03. Before this
    correction, Benchmark B reported a vector for it anchored on the 10-K
    (event session 2026-02-25: -1.19% / -2.03% vs. SPY)."""

    _XBRL_SOURCE_ID = "SEC-XBRL-FILING-0000310158-26-000063"
    _EARLIER_RELEASE_AT = utc(2026, 2, 3, 11, 38, 40)

    def _merck(self, bundle, real_evidence_lookup=real_evidence_source_for_corpus_v1):
        return self._compute("CASE-MERCK-SUCCESS", bundle=bundle, real_evidence_lookup=real_evidence_lookup).repricings[0]

    def _assert_no_vector_and_never_anchored_on_the_filing(self, repricing, bundle) -> None:
        self.assertIs(repricing.repricing_anchor_status, RepricingAnchorStatus.FIRST_DISCLOSURE_NOT_ESTABLISHED)
        self.assertIsNone(repricing.repricing_anchor_at)
        self.assertIsNone(repricing.repricing_anchor_document_version_id)
        self.assertIsNone(repricing.event_repricing)
        # Not merely hidden on the output: RepricingEngine was never asked to
        # evaluate the filing session at all (it persists every evaluation).
        self.assertEqual(bundle["event_repricings"].for_security("MRK"), ())
        # The latest-bound filing instant stays visible, labeled for what it is.
        self.assertEqual(repricing.candidate_publicly_available_at, _MERCK_10K_ACCEPTED_AT)

    def test_merck_candidate_is_reported_with_no_anchor_and_no_vector(self) -> None:
        bundle = new_repricing_bundle()
        candidate = self._change_candidates_for("CASE-MERCK-SUCCESS").get("CASE-MERCK-SUCCESS-1")
        self.assertEqual(candidate.current_state.source_id, self._XBRL_SOURCE_ID)  # the 10-K's XBRL, nothing earlier
        repricing = self._merck(bundle)
        self._assert_no_vector_and_never_anchored_on_the_filing(repricing, bundle)
        # The security mapping itself still exists -- the vector is withheld for the
        # anchor reason alone, not because MRK prices are missing (they are loaded).
        self.assertTrue(repricing.has_real_world_security_mapping)
        self.assertEqual(repricing.repricing_security_id, "MRK")
        self.assertTrue(bundle["prices"].research_as_of("MRK", utc(2026, 3, 1)))

    def test_an_earlier_release_existing_does_not_make_the_filing_an_anchor_or_link_itself(self) -> None:
        # MRK-style scenario, made explicit: the evidence registry KNOWS an
        # earlier primary earnings release for the same issuer AND resolves the
        # XBRL filing as a real document (latest bound, not a primary
        # disclosure). The filing still never becomes the reaction anchor, and
        # no filing-to-release link is inferred without evidence.
        earlier_release = RealEvidenceSource(
            requested_source_id="MRK-Q4FY2025-EARNINGS_RELEASE", source_document_version_id="MRK-Q4FY2025-EARNINGS_RELEASE",
            real_issuer_company_id="MERCK", real_security_id="MRK", source_publicly_available_at=self._EARLIER_RELEASE_AT,
            source_locator="https://www.sec.gov/(Merck 8-K Item 2.02, test registry entry)",
            disclosure_role=DisclosureRole.ISSUER_PRIMARY_DISCLOSURE,
        )
        filing = RealEvidenceSource(
            requested_source_id=self._XBRL_SOURCE_ID, source_document_version_id=self._XBRL_SOURCE_ID,
            real_issuer_company_id="MERCK", real_security_id="MRK", source_publicly_available_at=_MERCK_10K_ACCEPTED_AT,
            source_locator="https://www.sec.gov/(Merck FY2025 10-K, test registry entry)",
            disclosure_role=DisclosureRole.NOT_ESTABLISHED_AS_PRIMARY,
        )
        registry = {earlier_release.requested_source_id: earlier_release, filing.requested_source_id: filing}
        bundle = new_repricing_bundle()
        repricing = self._merck(bundle, real_evidence_lookup=registry.get)
        self._assert_no_vector_and_never_anchored_on_the_filing(repricing, bundle)
        self.assertNotEqual(repricing.repricing_anchor_at, self._EARLIER_RELEASE_AT)  # never a guessed link either

    def test_a_lookup_that_resolves_nothing_fails_closed(self) -> None:
        bundle = new_repricing_bundle()
        for case_id in ("CASE-MERCK-SUCCESS", "CASE-DOW-NARRATIVE-NUANCE"):
            repricing = self._compute(case_id, bundle=bundle, real_evidence_lookup=lambda source_id: None).repricings[0]
            self.assertIs(repricing.repricing_anchor_status, RepricingAnchorStatus.FIRST_DISCLOSURE_NOT_ESTABLISHED)
            self.assertIsNone(repricing.event_repricing)
        self.assertEqual(bundle["event_repricings"].for_security("DOW"), ())

    def test_a_release_not_established_as_primary_is_not_an_anchor(self) -> None:
        # Even the real Dow release, if the registry does not state it is the
        # issuer's primary disclosure, never anchors a vector.
        def not_primary(source_id):
            evidence = real_evidence_source_for_corpus_v1(source_id)
            return None if evidence is None else dataclasses.replace(evidence, disclosure_role=DisclosureRole.NOT_ESTABLISHED_AS_PRIMARY)

        bundle = new_repricing_bundle()
        repricing = self._compute("CASE-DOW-NARRATIVE-NUANCE", bundle=bundle, real_evidence_lookup=not_primary).repricings[0]
        self.assertIs(repricing.repricing_anchor_status, RepricingAnchorStatus.FIRST_DISCLOSURE_NOT_ESTABLISHED)
        self.assertIsNone(repricing.event_repricing)

    def test_a_lookup_answering_for_a_different_alias_is_refused(self) -> None:
        def wrong_alias(source_id):
            evidence = real_evidence_source_for_corpus_v1(source_id)
            return None if evidence is None else dataclasses.replace(evidence, requested_source_id="SOME-OTHER-DOCUMENT")

        with self.assertRaises(ValueError):
            self._compute("CASE-DOW-NARRATIVE-NUANCE", bundle=new_repricing_bundle(), real_evidence_lookup=wrong_alias)

    def test_a_primary_disclosure_disagreeing_with_the_candidates_own_timestamp_is_refused(self) -> None:
        def shifted(source_id):
            evidence = real_evidence_source_for_corpus_v1(source_id)
            return None if evidence is None else dataclasses.replace(
                evidence, source_publicly_available_at=evidence.source_publicly_available_at - dt.timedelta(days=1),
            )

        with self.assertRaises(ValueError):
            self._compute("CASE-DOW-NARRATIVE-NUANCE", bundle=new_repricing_bundle(), real_evidence_lookup=shifted)

    def test_no_parameter_exists_through_which_a_caller_could_assert_an_anchor_time(self) -> None:
        import inspect

        self.assertEqual(
            set(inspect.signature(compute_benchmark_b_repricings).parameters),
            {
                "run_result", "change_candidates", "repricing_engine", "real_world_identity_security_ids",
                "bridge_security_mappings", "real_evidence_lookup",
            },
        )


@requires_corpus_v1
class PrimaryDisclosureSecurityIdentityTests(unittest.TestCase):
    """Audit F2 regression: on the identity path, the verified primary
    disclosure must belong to the very security being repriced. Built
    through the real pipeline: a case whose own wiring
    (`document_company_ids`) attributes Dow's real Q4 FY2025 earnings
    release to MERCK/MRK. The evidence registry is TRUTHFUL -- it reports the
    release as Dow's -- and the alias/timestamp checks pass; before this
    correction Benchmark B still repriced MRK at Dow's release session."""

    @classmethod
    def setUpClass(cls) -> None:
        from investment_engine.change_discovery import ChangeFamily
        from investment_engine.evaluation import HistoricalEvaluationCase, ThesisProvenance, run_historical_case

        from tests.evaluation.corpus_cases import TEN_PERCENT_TEST_MATERIALITY_RULE, _CORPUS_RECORDED_AT, _early_copy, _real_doc_dates
        from tests.evaluation.corpus_cases_bridge import _dow_extraction_fn
        from tests.evaluation.fixtures_corpus import load_corpus_v1
        from investment_engine.orchestration.daily_input_acquisition import assemble_daily_engine_inputs

        from tests.orchestration.fixtures import (
            add_definition, build_grounded_thesis_version, make_document, new_daily_engine_bundle,
            repos_from_bundle,
        )

        bundle = new_daily_engine_bundle()
        load_corpus_v1(bundle["documents"], bundle["chunks"], recorded_at=_CORPUS_RECORDED_AT)
        release_at = _real_doc_dates()["DOW-Q4FY2025-EARNINGS_RELEASE"]
        build_grounded_thesis_version(
            bundle, "TV-MISWIRED", grounding_metric_id="PRICING", grounding_change_family=ChangeFamily.PRICING,
            as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK",
        )
        add_definition(bundle["definitions"], "PRICING", publicly_available_at=utc(2025, 1, 1))
        # A typed, same-basis prior-quarter baseline (PERCENT / "sequential (QoQ)"), materialized
        # through the same bridge so the comparison is a valid one (audit M3) -- the ONLY
        # defect left in this case is the miswired security identity under test.
        prior_quote = "Local price was down 2% sequentially."
        prior_doc = make_document(
            "PRICING-PRIOR-DOC-MISWIRED", f"Prior quarter results. {prior_quote}",
            publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1),
        )
        bundle["documents"].add(prior_doc)
        assemble_daily_engine_inputs(
            repos=repos_from_bundle(bundle), run_id="MISWIRED-PRIOR", methodology_version="methodology_v2.4",
            as_of=utc(2025, 10, 2), ingested_at=utc(2025, 10, 2), recorded_at=utc(2025, 10, 2), new_documents=(prior_doc,),
            document_company_ids={prior_doc.document_version_id: "MERCK"}, document_security_ids={prior_doc.document_version_id: "MRK"},
            quantitative_development_extraction_fn=lambda raw_content: {"developments": [{
                "metric_type": "PRICING", "value": -2.0, "unit": "PERCENT", "direction": "DECREASE",
                "comparison_basis": "sequential (QoQ)", "quote": prior_quote, "confidence": 0.85,
            }]},
        )
        dow_release = _early_copy(bundle, "DOW-Q4FY2025-EARNINGS_RELEASE", recorded_at=release_at + dt.timedelta(hours=1))
        case = HistoricalEvaluationCase(
            case_id="CASE-MISWIRED-IDENTITY", company_id="MERCK", security_id="MRK", evaluation_date=utc(2026, 2, 1),
            methodology_version="methodology_v2.4", thesis_version_id="TV-MISWIRED", human_decision_id=None,
            partition=EvaluationPartition.DEVELOPMENT, thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
            evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        )
        cls.run_result = run_historical_case(
            case, repos=repos_from_bundle(bundle), recorded_at=case.evaluation_date, new_documents=(dow_release,),
            document_company_ids={dow_release.document_version_id: "MERCK"},  # the miswiring
            document_security_ids={dow_release.document_version_id: "MRK"},
            quantitative_development_extraction_fn=_dow_extraction_fn, materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
        )
        cls.change_candidates = bundle["change_candidates"]

    def test_preconditions_identity_path_alias_and_timestamp_all_pass(self) -> None:
        (candidate_id,) = benchmark_a_promoted_candidate_ids(self.run_result)
        candidate = self.change_candidates.get(candidate_id)
        self.assertEqual(candidate.security_id, "MRK")
        evidence = real_evidence_source_for_corpus_v1(candidate.current_state.source_id)
        self.assertEqual(evidence.requested_source_id, candidate.current_state.source_id)
        self.assertIs(evidence.disclosure_role, DisclosureRole.ISSUER_PRIMARY_DISCLOSURE)
        self.assertEqual(evidence.source_publicly_available_at, candidate.publicly_available_at)
        self.assertEqual(evidence.real_security_id, "DOW")  # the registry is truthful

    def test_a_primary_disclosure_of_another_security_never_anchors_an_identity_path_vector(self) -> None:
        bundle = new_repricing_bundle()
        with self.assertRaises(ValueError):
            compute_benchmark_b_repricings(
                self.run_result, change_candidates=self.change_candidates, repricing_engine=bundle["engine"],
                real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
                real_evidence_lookup=real_evidence_source_for_corpus_v1,
            )
        # Refused BEFORE RepricingEngine ran: nothing computed or persisted for MRK.
        self.assertEqual(bundle["event_repricings"].for_security("MRK"), ())

    def test_a_correctly_wired_identity_path_candidate_is_unchanged(self) -> None:
        results9, bundle9 = build_corpus_with_bundle()
        dow = dict((c.case_id, r) for c, r in results9)["CASE-DOW-NARRATIVE-NUANCE"]
        bundle = new_repricing_bundle()
        rep = compute_benchmark_b_repricings(
            dow, change_candidates=bundle9["change_candidates"], repricing_engine=bundle["engine"],
            real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
            real_evidence_lookup=real_evidence_source_for_corpus_v1,
        ).repricings[0]
        self.assertEqual(rep.repricing_security_id, "DOW")
        self.assertEqual(rep.event_repricing.event_session_date, dt.date(2026, 1, 29))
        self.assertIsNotNone(rep.event_repricing.event_day_return)


class BenchmarkBRepricingInvariantTests(unittest.TestCase):
    _VERIFIED = RepricingAnchorStatus.ISSUER_PRIMARY_DISCLOSURE_VERIFIED
    _NOT_ESTABLISHED = RepricingAnchorStatus.FIRST_DISCLOSURE_NOT_ESTABLISHED

    def _repricing(self, **overrides):
        fields = dict(
            candidate_id="C-1", company_id="CO", security_id="SEC-1",
            underlying_fact_effective_at=utc(2026, 1, 1), candidate_publicly_available_at=utc(2026, 1, 2),
            repricing_anchor_status=self._NOT_ESTABLISHED, repricing_anchor_at=None, repricing_anchor_document_version_id=None,
            has_real_world_security_mapping=False, repricing_security_id=None,
            evidence_realism_status=None, evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
            event_repricing=None,
        )
        fields.update(overrides)
        return BenchmarkBRepricing(**fields)

    def test_the_default_fixture_itself_is_valid(self) -> None:
        self._repricing()

    def test_has_real_world_mapping_false_requires_none_event_repricing(self) -> None:
        with self.assertRaises(ValueError):
            self._repricing(
                repricing_anchor_status=self._VERIFIED, repricing_anchor_at=utc(2026, 1, 2),
                repricing_anchor_document_version_id="DOC-1", event_repricing="not-none",
            )

    def test_has_real_world_mapping_false_requires_none_repricing_security_id(self) -> None:
        with self.assertRaises(ValueError):
            self._repricing(repricing_security_id="SEC-1")

    def test_mapping_and_verified_anchor_require_non_none_event_repricing(self) -> None:
        with self.assertRaises(ValueError):
            self._repricing(
                has_real_world_security_mapping=True, repricing_security_id="SEC-1",
                repricing_anchor_status=self._VERIFIED, repricing_anchor_at=utc(2026, 1, 2),
                repricing_anchor_document_version_id="DOC-1", event_repricing=None,
            )

    def test_has_real_world_mapping_true_requires_non_none_repricing_security_id(self) -> None:
        with self.assertRaises(ValueError):
            self._repricing(has_real_world_security_mapping=True, repricing_security_id=None)

    def test_a_vector_without_a_verified_anchor_is_refused(self) -> None:
        # Audit H1: a mapping alone never licenses a vector.
        with self.assertRaises(ValueError):
            self._repricing(has_real_world_security_mapping=True, repricing_security_id="SEC-1", event_repricing="not-none")

    def test_anchor_fields_populated_iff_verified(self) -> None:
        with self.assertRaises(ValueError):
            self._repricing(repricing_anchor_at=utc(2026, 1, 2))  # NOT_ESTABLISHED with an anchor time
        with self.assertRaises(ValueError):
            self._repricing(repricing_anchor_status=self._VERIFIED)  # VERIFIED without an anchor time/source
        with self.assertRaises(ValueError):
            self._repricing(repricing_anchor_status=self._VERIFIED, repricing_anchor_at=utc(2026, 1, 2))  # no source document

    def test_anchor_later_than_the_candidates_own_availability_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            self._repricing(
                repricing_anchor_status=self._VERIFIED, repricing_anchor_at=utc(2026, 1, 3),
                repricing_anchor_document_version_id="DOC-1",
            )

    def test_provenance_and_anchor_status_must_be_enum_members(self) -> None:
        with self.assertRaises(ValueError):
            self._repricing(evidence_provenance="SYNTHETIC_OR_FIXTURE_DERIVED")
        with self.assertRaises(ValueError):
            self._repricing(repricing_anchor_status="FIRST_DISCLOSURE_NOT_ESTABLISHED")

    def test_comparison_rejects_a_row_with_a_different_provenance(self) -> None:
        row = self._repricing()
        with self.assertRaises(ValueError):
            BenchmarkBComparison(
                case_id="CASE-1", partition=EvaluationPartition.DEVELOPMENT,
                evidence_provenance=CaseEvidenceProvenance.GENUINE_HISTORICAL, repricings=(row,), materiality_rule=None,
            )


@requires_corpus_v1
class PartitionInvariantTests(unittest.TestCase):
    """Mirrors `compare_benchmark_a_across_cases`'s own hard
    single-partition invariant: Benchmark B must reject the same way."""

    def test_mixed_partition_run_results_are_rejected(self) -> None:
        bundle = new_repricing_bundle()
        results9, bundle9 = build_corpus_with_bundle()
        run_result = next(r for c, r in results9 if c.case_id == "CASE-MERCK-SUCCESS")
        validation_case = dataclasses.replace(run_result.case, case_id="CASE-FAKE-VALIDATION", partition=EvaluationPartition.VALIDATION)
        validation_run_result = dataclasses.replace(run_result, case=validation_case)
        with self.assertRaises(ValueError):
            compute_benchmark_b_repricings_across_cases(
                [run_result, validation_run_result],
                change_candidates=bundle9["change_candidates"],
                repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS,
                bridge_security_mappings={}, real_evidence_lookup=real_evidence_source_for_corpus_v1,
            )


if __name__ == "__main__":
    unittest.main()
