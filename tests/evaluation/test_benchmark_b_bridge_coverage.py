"""Expanded Benchmark B DEVELOPMENT coverage: the 3 bridge candidates
(`CASE-HON-BACKLOG-GAP-BRIDGE-1`, `CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1`,
`CASE-DOW-PRICING-BRIDGE-1`) attached to real HON/MCD/DOW market data via
their own evidence-grounded `BridgeCandidateSecurityMapping` (see
`test_bridge_security_mapping.py`), reusing every existing Benchmark B
safeguard unmodified: repricing anchor = the verified issuer-primary-
disclosure instant (independent audit H1 -- for these three candidates,
whose own evidence document IS the issuer's earnings release, that equals
`ChangeCandidate.publicly_available_at`), cutoff = `case.evaluation_date`,
verified split history through the actual acquisition cutoff, no
future-session leakage, stable revision lineage, no fabricated sector
data, no threshold, no filtering. Every output row also carries its case's
`evidence_provenance` (audit H3): all of these candidates rest on curated
extraction and synthetic theses (HON/DOW also on synthetic baselines), so a
non-null vector here is real price movement around a real release -- never
evidence of genuine historical discovery.

**HON's real corporate action (found via this task's own real
`events=splits` check, reported in the deliverable): a real spin-off/
split-shaped adjustment (ratio 1907:2000) occurred on 2026-06-29 --
AFTER `CASE-HON-BACKLOG-GAP-BRIDGE-1`'s real window (Jan 2026) but
BEFORE this task's real acquisition cutoff (2026-09-30).** Unlike
MRK/DOW/SPY/MCD (all confirmed split-free through the same cutoff), HON
cannot honestly get `split_history_verified=True` -- so every HON price
observation conservatively gets `publicly_available_at=ingested_at`
(2026-09-30), which is AFTER `CASE-HON-BACKLOG-GAP-BRIDGE`'s own real
`evaluation_date` (2026-02-01). Under the existing same-cutoff-fairness
invariant, this means NO HON price (not even the event-session price
itself) is visible to the repricing evaluation at all -- the candidate
has a verified real security mapping, but its repricing comes back fully
`UNPRICED` (`NO_PRICE_FOR_SESSION`). This is a genuinely different,
more specific finding than "no real-world security mapping" (the
synthetic "-BRIDGE" security_id cases), and this module tests both as
structurally distinct outcomes.

**Correction (independent review, found real): the real ticker a bridge
candidate is repriced against is now consumed through the actual,
evidence-grounded `BridgeCandidateSecurityMapping` for its exact
`candidate_id`, never a loose `{security_id: ticker}` dict entry.** A
prior version of this file built `_REAL_WORLD_TICKERS` as a plain dict
that could, in principle, have asserted any string at all (e.g.
`"HON-BRIDGE": "TSLA"`) with nothing to stop it; the typed mapping this
module now builds via `construct_bridge_candidate_security_mapping()`
can only ever be constructed from real, independently-verified evidence
(see `test_bridge_security_mapping.py`), and `compute_benchmark_b_repricings`
itself re-verifies `candidate_id`/`evaluation_security_id` agreement
before using it.

Corpus V2 is never imported, referenced, or touched anywhere in this
file."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.evaluation import (
    BridgeCandidateSecurityMapping,
    CaseEvidenceProvenance,
    EvidenceRealismStatus,
    RepricingAnchorStatus,
    compute_benchmark_b_repricings,
    construct_bridge_candidate_security_mapping,
)
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
from investment_engine.point_in_time.market_data import price_observations_from_historical_bars
from investment_engine.point_in_time.universe import InMemoryUniverseSnapshotRepository
from investment_engine.repricing.enums import RepricingBlockingReason, RepricingClassification
from investment_engine.repricing.event_repricing import InMemoryEventRepricingRepository
from investment_engine.repricing.long_term_rerating import InMemoryLongTermReratingRepository
from investment_engine.repricing.prices import InMemoryPriceObservationRepository
from investment_engine.repricing.repricing_engine import RepricingEngine
from investment_engine.repricing.trading_calendar import ExplicitTradingCalendar

from tests.evaluation.corpus_cases import build_corpus_with_bundle
from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases_with_bundle
from tests.evaluation.fixtures_corpus import real_evidence_source_for_corpus_v1
from tests.point_in_time.test_market_data import (
    DOW_HISTORICAL_CLOSE,
    DOW_HISTORICAL_TIMESTAMPS,
    HON_HISTORICAL_CLOSE,
    HON_HISTORICAL_TIMESTAMPS,
    MCD_HISTORICAL_CLOSE,
    MCD_HISTORICAL_TIMESTAMPS,
    MRK_HISTORICAL_CLOSE,
    MRK_HISTORICAL_TIMESTAMPS,
    SPY_HISTORICAL_CLOSE,
    SPY_HISTORICAL_TIMESTAMPS,
)


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


_INGESTED_AT = utc(2026, 9, 30)
_CLOSE_TIME = dt.time(21, 0)


def _historical_response(timestamps, closes):
    return {
        "chart": {
            "result": [
                {"timestamp": timestamps, "indicators": {"quote": [{"close": closes}], "adjclose": [{"adjclose": closes}]}}
            ]
        }
    }


def new_five_candidate_repricing_bundle():
    """A real repricing engine wired with real MRK/DOW/SPY/HON/MCD
    historical price data. `split_history_verified` is set per-security
    from this task's own real `events=splits` findings -- True for
    MRK/DOW/SPY/MCD (confirmed zero splits through the 2026-09-30
    acquisition cutoff), False for HON (a real spin-off/split-shaped
    event on 2026-06-29 falls inside that same window -- see module
    docstring)."""
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    prices = InMemoryPriceObservationRepository(documents, chunks)
    universe = InMemoryUniverseSnapshotRepository()
    data_health = InMemoryDataHealthRunRepository()
    event_repricings = InMemoryEventRepricingRepository()
    long_term_ratings = InMemoryLongTermReratingRepository()

    sessions = sorted({dt.datetime.fromtimestamp(t, tz=dt.timezone.utc).date() for t in SPY_HISTORICAL_TIMESTAMPS})
    calendar = ExplicitTradingCalendar(sessions, _CLOSE_TIME)

    for security_id, timestamps, closes, split_verified in (
        ("MRK", MRK_HISTORICAL_TIMESTAMPS, MRK_HISTORICAL_CLOSE, True),
        ("DOW", DOW_HISTORICAL_TIMESTAMPS, DOW_HISTORICAL_CLOSE, True),
        ("SPY", SPY_HISTORICAL_TIMESTAMPS, SPY_HISTORICAL_CLOSE, True),
        ("HON", HON_HISTORICAL_TIMESTAMPS, HON_HISTORICAL_CLOSE, False),
        ("MCD", MCD_HISTORICAL_TIMESTAMPS, MCD_HISTORICAL_CLOSE, True),
    ):
        price_observations_from_historical_bars(
            _historical_response(timestamps, closes),
            security_id=security_id, documents=documents, prices=prices, trading_calendar=calendar,
            ingested_at=_INGESTED_AT, recorded_at=_INGESTED_AT,
            source_locator=f"https://query1.finance.yahoo.com/v8/finance/chart/{security_id}",
            split_history_verified=split_verified,
        )

    engine = RepricingEngine(
        prices=prices, universe=universe, data_health=data_health,
        event_repricings=event_repricings, long_term_ratings=long_term_ratings,
        trading_calendar=calendar, long_term_horizon_tolerance_sessions=5,
        market_benchmark_security_id="SPY", sector_benchmark_security_ids={},
        methodology_version="benchmark_b_v0", run_id="benchmark-b-bridge-coverage-test",
        classification_rule=None,
    )
    return {
        "documents": documents, "prices": prices, "universe": universe, "data_health": data_health,
        "event_repricings": event_repricings, "long_term_ratings": long_term_ratings,
        "trading_calendar": calendar, "engine": engine,
    }


# MRK/DOW already use their own real ticker as ChangeCandidate.security_id
# -- an identity mapping, nothing to remap or verify further.
_REAL_WORLD_IDENTITY_SECURITY_IDS = {"MRK", "DOW"}

_BRIDGE_CANDIDATE_IDS = (
    "CASE-HON-BACKLOG-GAP-BRIDGE-1",
    "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1",
    "CASE-DOW-PRICING-BRIDGE-1",
)


class ExpandedBridgeCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        results9, bundle9 = build_corpus_with_bundle()
        results4, bundle4 = build_bridge_variant_cases_with_bundle()
        cls.results = {case.case_id: run_result for case, run_result in (*results9, *results4)}
        cls.change_candidates_9 = bundle9["change_candidates"]
        cls.change_candidates_4 = bundle4["change_candidates"]
        # The ONLY way a non-identity remap reaches compute_benchmark_b_repricings:
        # a real, evidence-grounded BridgeCandidateSecurityMapping, keyed by
        # the exact candidate_id it was built for.
        cls.bridge_security_mappings = {
            candidate_id: construct_bridge_candidate_security_mapping(
                cls.change_candidates_4.get(candidate_id), real_evidence_lookup=real_evidence_source_for_corpus_v1,
            )
            for candidate_id in _BRIDGE_CANDIDATE_IDS
        }

    def _change_candidates_for(self, case_id: str):
        return self.change_candidates_9 if case_id in (
            "CASE-AAPL-FISCAL-CALENDAR", "CASE-SMG-CONCEPT-TRANSITION", "CASE-TRV-SOURCE-MISSING",
            "CASE-AMGN-QUIET-DAY", "CASE-MCD-COMP-SALES-DECELERATION", "CASE-DOW-NARRATIVE-NUANCE",
            "CASE-HON-BACKLOG-GAP", "CASE-WMT-HUMAN-DECISION", "CASE-MERCK-SUCCESS",
        ) else self.change_candidates_4

    def test_mcd_bridge_t2_gets_a_non_null_vector_anchored_on_its_verified_release(self) -> None:
        bundle = new_five_candidate_repricing_bundle()
        run_result = self.results["CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"]
        self.assertEqual(run_result.case.evaluation_date, utc(2026, 5, 10))
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings=self.bridge_security_mappings,
            real_evidence_lookup=real_evidence_source_for_corpus_v1,
        )
        self.assertEqual(len(comparison.repricings), 1)
        repricing = comparison.repricings[0]
        self.assertTrue(repricing.has_real_world_security_mapping)
        self.assertIs(repricing.repricing_anchor_status, RepricingAnchorStatus.ISSUER_PRIMARY_DISCLOSURE_VERIFIED)
        self.assertEqual(repricing.repricing_anchor_document_version_id, "MCD-Q1FY2026-EARNINGS_RELEASE")
        self.assertEqual(repricing.repricing_anchor_at, dt.datetime.fromisoformat("2026-05-07T07:01:19-04:00"))
        # FULLY_REAL is a document-level statement about the comparison's two
        # source documents; the case itself still rests on curated extraction
        # and a synthetic thesis (audit H3) -- both are reported, neither hidden.
        self.assertIs(repricing.evidence_realism_status, EvidenceRealismStatus.FULLY_REAL)
        self.assertIs(repricing.evidence_provenance, CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED)
        rep = repricing.event_repricing
        self.assertEqual(rep.event_time, repricing.repricing_anchor_at)
        self.assertEqual(rep.event_session_date, dt.date(2026, 5, 7))
        self.assertEqual(rep.prior_session_date, dt.date(2026, 5, 6))
        self.assertEqual(rep.one_day_session_date, dt.date(2026, 5, 8))
        self.assertIsNotNone(rep.event_day_return)
        self.assertIsNotNone(rep.one_day_return)
        self.assertIsNotNone(rep.market_excess_return)
        # Same-cutoff fairness: +5 session (2026-05-14) is after this
        # case's own real evaluation_date (2026-05-10) -- honestly None.
        self.assertEqual(rep.five_day_session_date, dt.date(2026, 5, 14))
        self.assertIsNone(rep.five_day_return)
        self.assertEqual(rep.five_day_blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)

    def test_dow_pricing_bridge_reuses_the_real_dow_ticker_and_matches_the_original_dow_case(self) -> None:
        bundle = new_five_candidate_repricing_bundle()
        run_result = self.results["CASE-DOW-PRICING-BRIDGE"]
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-DOW-PRICING-BRIDGE"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings=self.bridge_security_mappings,
            real_evidence_lookup=real_evidence_source_for_corpus_v1,
        )
        repricing = comparison.repricings[0]
        self.assertIs(repricing.repricing_anchor_status, RepricingAnchorStatus.ISSUER_PRIMARY_DISCLOSURE_VERIFIED)
        self.assertEqual(repricing.repricing_anchor_document_version_id, "DOW-Q4FY2025-EARNINGS_RELEASE")
        rep = repricing.event_repricing
        self.assertEqual(rep.event_session_date, dt.date(2026, 1, 29))
        self.assertIsNotNone(rep.event_day_return)
        self.assertIsNotNone(rep.one_day_return)
        self.assertIsNone(rep.five_day_return)

        # Same real event, same real DOW ticker data as CASE-DOW-NARRATIVE-NUANCE
        # -- the two candidates' event_day/one_day returns must match
        # exactly (same underlying real prices), even though they are
        # otherwise unrelated candidates (different metric, different
        # synthetic thesis -- corpus_cases_bridge.py's own docstring).
        original_run_result = self.results["CASE-DOW-NARRATIVE-NUANCE"]
        original_comparison = compute_benchmark_b_repricings(
            original_run_result, change_candidates=self._change_candidates_for("CASE-DOW-NARRATIVE-NUANCE"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings=self.bridge_security_mappings,
            real_evidence_lookup=real_evidence_source_for_corpus_v1,
        )
        original_rep = original_comparison.repricings[0].event_repricing
        self.assertAlmostEqual(rep.event_day_return, original_rep.event_day_return, places=12)
        self.assertAlmostEqual(rep.one_day_return, original_rep.one_day_return, places=12)

    def test_hon_bridge_has_a_real_security_mapping_but_is_honestly_unpriced(self) -> None:
        # The central finding of this task's own real events=splits check:
        # HON has a verified real security mapping (unlike the structurally
        # synthetic-only cases), but its real prices cannot be honestly
        # backdated past its own real 2026-06-29 corporate action, so
        # under the same-cutoff-fairness invariant NO HON price -- not
        # even the event session's own -- is visible as of
        # CASE-HON-BACKLOG-GAP-BRIDGE's real evaluation_date (2026-02-01).
        bundle = new_five_candidate_repricing_bundle()
        run_result = self.results["CASE-HON-BACKLOG-GAP-BRIDGE"]
        self.assertEqual(run_result.case.evaluation_date, utc(2026, 2, 1))
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-HON-BACKLOG-GAP-BRIDGE"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings=self.bridge_security_mappings,
            real_evidence_lookup=real_evidence_source_for_corpus_v1,
        )
        self.assertEqual(len(comparison.repricings), 1)
        repricing = comparison.repricings[0]
        # Real security mapping EXISTS (distinct from the "-BRIDGE"
        # synthetic-only cases, which have none at all), and the anchor is
        # verified (HON's own earnings release) ...
        self.assertTrue(repricing.has_real_world_security_mapping)
        self.assertIs(repricing.repricing_anchor_status, RepricingAnchorStatus.ISSUER_PRIMARY_DISCLOSURE_VERIFIED)
        self.assertIsNotNone(repricing.event_repricing)
        rep = repricing.event_repricing
        # ... but the vector is fully UNPRICED: the engine's own
        # top-level blocking_reason fires because even the event
        # session's own price is invisible at this as_of.
        self.assertEqual(rep.classification, RepricingClassification.UNKNOWN)
        self.assertEqual(rep.blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)
        self.assertIsNone(rep.event_day_return)
        self.assertIsNone(rep.one_day_return)
        self.assertIsNone(rep.five_day_return)
        self.assertIsNone(rep.market_excess_return)
        # The event session's own DATE is still computed (pure calendar
        # arithmetic, no price lookup needed) -- proving this is a price-
        # visibility gap, not a session-resolution failure.
        self.assertEqual(rep.event_session_date, dt.date(2026, 1, 29))

    def test_real_split_was_found_via_a_real_query_not_assumed(self) -> None:
        # Regression guard for the specific real finding this task's own
        # deliverable reports: a real HON corporate action on 2026-06-29,
        # between its real event window and the real 2026-09-30
        # acquisition cutoff. If this ever becomes stale (e.g. these
        # fixtures are refreshed from a later live query), the next
        # review should re-verify events=splits directly rather than
        # trust this comment -- this test only locks in the CONSEQUENCE
        # (HON unpriced under split_history_verified=False), not the
        # external fact itself.
        actual_bundle = new_five_candidate_repricing_bundle()
        # Sanity: if HON were (incorrectly) ingested with
        # split_history_verified=True, its price WOULD be visible at the
        # real evaluation_date -- proving the prior test's None result is
        # really caused by the honest split-safety flag, not some other
        # unrelated reason (e.g. a data entry mistake).
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        prices = InMemoryPriceObservationRepository(documents, chunks)
        price_observations_from_historical_bars(
            _historical_response(HON_HISTORICAL_TIMESTAMPS, HON_HISTORICAL_CLOSE),
            security_id="HON", documents=documents, prices=prices,
            trading_calendar=actual_bundle["trading_calendar"],
            ingested_at=_INGESTED_AT, recorded_at=_INGESTED_AT,
            source_locator="https://query1.finance.yahoo.com/v8/finance/chart/HON",
            split_history_verified=True,
        )
        visible_if_verified = prices.research_as_of("HON", utc(2026, 2, 1))
        self.assertTrue(any(o.trading_date == dt.date(2026, 1, 29) for o in visible_if_verified))

        # The actual bundle (split_history_verified=False, the honest
        # choice) has NO HON price visible at all by the same as_of.
        visible_actual = actual_bundle["prices"].research_as_of("HON", utc(2026, 2, 1))
        self.assertEqual(visible_actual, ())

    def test_no_threshold_no_filtering_classification_and_interpretability_stay_unknown(self) -> None:
        bundle = new_five_candidate_repricing_bundle()
        for case_id in ("CASE-HON-BACKLOG-GAP-BRIDGE", "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2", "CASE-DOW-PRICING-BRIDGE"):
            run_result = self.results[case_id]
            comparison = compute_benchmark_b_repricings(
                run_result, change_candidates=self._change_candidates_for(case_id),
                repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings=self.bridge_security_mappings,
                real_evidence_lookup=real_evidence_source_for_corpus_v1,
            )
            # No candidate is ever dropped/filtered regardless of outcome.
            self.assertEqual(len(comparison.repricings), 1)
            rep = comparison.repricings[0].event_repricing
            self.assertEqual(rep.classification, RepricingClassification.UNKNOWN)

    def test_no_sector_data_introduced(self) -> None:
        bundle = new_five_candidate_repricing_bundle()
        run_result = self.results["CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"]
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings=self.bridge_security_mappings,
            real_evidence_lookup=real_evidence_source_for_corpus_v1,
        )
        rep = comparison.repricings[0].event_repricing
        self.assertIsNone(rep.sector)
        self.assertIsNone(rep.sector_excess_return)
        self.assertEqual(rep.sector_excess_blocking_reason, RepricingBlockingReason.NO_SECTOR_ASSIGNED)

    def test_repricing_security_id_exactly_equals_the_mapping_artifacts_real_ticker(self) -> None:
        # Direct proof that the ticker actually handed to RepricingEngine
        # is exactly the mapping artifact's own real_world_repricing_security_id
        # -- never a value this function invents or copies from elsewhere.
        bundle = new_five_candidate_repricing_bundle()
        for case_id, candidate_id in (
            ("CASE-HON-BACKLOG-GAP-BRIDGE", "CASE-HON-BACKLOG-GAP-BRIDGE-1"),
            ("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2", "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1"),
            ("CASE-DOW-PRICING-BRIDGE", "CASE-DOW-PRICING-BRIDGE-1"),
        ):
            run_result = self.results[case_id]
            comparison = compute_benchmark_b_repricings(
                run_result, change_candidates=self._change_candidates_for(case_id),
                repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS,
                bridge_security_mappings=self.bridge_security_mappings,
                real_evidence_lookup=real_evidence_source_for_corpus_v1,
            )
            repricing = comparison.repricings[0]
            mapping = self.bridge_security_mappings[candidate_id]
            self.assertEqual(repricing.repricing_security_id, mapping.real_world_repricing_security_id)
            self.assertEqual(repricing.evidence_realism_status, mapping.realism_status)
            # The candidate's OWN (synthetic) security_id is untouched and
            # distinct from the real repricing security actually used.
            self.assertNotEqual(repricing.security_id, repricing.repricing_security_id)
            if repricing.event_repricing is not None:
                self.assertEqual(repricing.event_repricing.security_id, mapping.real_world_repricing_security_id)

    def test_identity_mapped_candidates_report_no_bridge_realism_but_carry_case_provenance(self) -> None:
        # MRK/DOW never went through bridge_security_mapping's own
        # evidence-realism characterization at all -- None, never a
        # guessed or defaulted FULLY_REAL. Correction (independent audit
        # H3): that None previously left these rows indistinguishable from
        # genuine evidence; both rows now state, on their own face, that
        # their case rests on synthetic/fixture-authored inputs.
        bundle = new_five_candidate_repricing_bundle()
        for case_id in ("CASE-MERCK-SUCCESS", "CASE-DOW-NARRATIVE-NUANCE"):
            run_result = self.results[case_id]
            comparison = compute_benchmark_b_repricings(
                run_result, change_candidates=self._change_candidates_for(case_id),
                repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS,
                bridge_security_mappings=self.bridge_security_mappings,
                real_evidence_lookup=real_evidence_source_for_corpus_v1,
            )
            repricing = comparison.repricings[0]
            self.assertIsNone(repricing.evidence_realism_status)
            self.assertIs(repricing.evidence_provenance, CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED)
            self.assertEqual(repricing.repricing_security_id, repricing.security_id)

    def test_evidence_realism_status_matches_the_tasks_own_expected_categories(self) -> None:
        for candidate_id, expected_status in (
            ("CASE-HON-BACKLOG-GAP-BRIDGE-1", EvidenceRealismStatus.REAL_CURRENT_PERIOD_SYNTHETIC_PRIOR_BASELINE),
            ("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1", EvidenceRealismStatus.FULLY_REAL),
            ("CASE-DOW-PRICING-BRIDGE-1", EvidenceRealismStatus.REAL_CURRENT_PERIOD_SYNTHETIC_PRIOR_BASELINE),
        ):
            candidate = self.change_candidates_4.get(candidate_id)
            mapping = construct_bridge_candidate_security_mapping(candidate, real_evidence_lookup=real_evidence_source_for_corpus_v1)
            self.assertEqual(mapping.realism_status, expected_status)

    def test_a_genuine_provenance_claim_contradicting_a_synthetic_baseline_mapping_is_refused(self) -> None:
        # Audit H3: a case cannot claim every input is genuine while its own
        # candidate's evidence-grounded mapping reports a synthetic prior baseline.
        import dataclasses

        bundle = new_five_candidate_repricing_bundle()
        run_result = self.results["CASE-HON-BACKLOG-GAP-BRIDGE"]
        claimed_genuine = dataclasses.replace(
            run_result.case, is_real_historical_thesis=True, evidence_provenance=CaseEvidenceProvenance.GENUINE_HISTORICAL,
        )
        with self.assertRaises(ValueError):
            compute_benchmark_b_repricings(
                dataclasses.replace(run_result, case=claimed_genuine),
                change_candidates=self._change_candidates_for("CASE-HON-BACKLOG-GAP-BRIDGE"),
                repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS,
                bridge_security_mappings=self.bridge_security_mappings,
                real_evidence_lookup=real_evidence_source_for_corpus_v1,
            )

    def test_a_bridge_anchor_must_be_the_mappings_own_verified_current_period_source(self) -> None:
        # Audit H1: the anchor's source document must be exactly the document
        # the candidate's own mapping verified -- never a different real release.
        import dataclasses

        def other_release(source_id):
            evidence = real_evidence_source_for_corpus_v1(source_id)
            return None if evidence is None else dataclasses.replace(evidence, source_document_version_id="MCD-Q4FY2025-EARNINGS_RELEASE")

        bundle = new_five_candidate_repricing_bundle()
        with self.assertRaises(ValueError):
            compute_benchmark_b_repricings(
                self.results["CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"],
                change_candidates=self._change_candidates_for("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"),
                repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS,
                bridge_security_mappings=self.bridge_security_mappings, real_evidence_lookup=other_release,
            )

    def test_a_bridge_anchor_must_identify_the_mappings_own_real_security(self) -> None:
        # Audit F2: the security-identity invariant holds on the bridge path too.
        # The mapping (built with the true lookup) reprices MCD; a lookup that now
        # attributes the same release document to a different real security is
        # refused before RepricingEngine runs.
        import dataclasses

        def other_security(source_id):
            evidence = real_evidence_source_for_corpus_v1(source_id)
            return None if evidence is None else dataclasses.replace(evidence, real_security_id="MRK")

        bundle = new_five_candidate_repricing_bundle()
        with self.assertRaises(ValueError):
            compute_benchmark_b_repricings(
                self.results["CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"],
                change_candidates=self._change_candidates_for("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"),
                repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS,
                bridge_security_mappings=self.bridge_security_mappings, real_evidence_lookup=other_security,
            )
        self.assertEqual(bundle["event_repricings"].for_security("MCD"), ())
        self.assertEqual(bundle["event_repricings"].for_security("MRK"), ())

    def test_corpus_v2_is_never_imported_or_referenced(self) -> None:
        import investment_engine.evaluation.bridge_security_mapping as mapping_module
        import tests.evaluation.fixtures_corpus as fixtures_module

        for module in (mapping_module, fixtures_module):
            source = open(module.__file__).read()
            self.assertNotIn("corpus_v2", source.lower())
            self.assertNotIn("CorpusV2", source)


class StructuralMappingEnforcementTests(unittest.TestCase):
    """Direct structural proof (independent review's own explicit ask):
    `HON-BRIDGE -> TSLA` cannot be supplied through Benchmark B; the real
    repricing security actually used always equals the mapping artifact's
    own `real_world_repricing_security_id`; `candidate_id` and
    `evaluation_security_id` must both match the candidate being
    repriced."""

    @classmethod
    def setUpClass(cls) -> None:
        results4, bundle4 = build_bridge_variant_cases_with_bundle()
        cls.results = {case.case_id: run_result for case, run_result in results4}
        cls.change_candidates = bundle4["change_candidates"]

    def test_construct_mapping_has_no_caller_override_for_the_real_security_id(self) -> None:
        # Structural proof, not just a convention: the ONLY sanctioned
        # constructor has no parameter through which a caller could assert
        # "real_world_repricing_security_id=TSLA" at all -- it is always
        # derived from the real_evidence_lookup's own returned
        # RealEvidenceSource.real_security_id.
        import inspect

        from investment_engine.evaluation import construct_bridge_candidate_security_mapping

        signature = inspect.signature(construct_bridge_candidate_security_mapping)
        self.assertEqual(set(signature.parameters), {"candidate", "real_evidence_lookup"})

    def test_the_old_bare_ticker_dict_parameter_no_longer_exists(self) -> None:
        # Correction (independent review, found real): a bare
        # {security_id: ticker} dict -- which could have asserted
        # "HON-BRIDGE": "TSLA" with nothing to stop it -- is no longer an
        # accepted parameter at all. Passing one raises TypeError, not a
        # silently-ignored extra argument.
        bundle = new_five_candidate_repricing_bundle()
        run_result = self.results["CASE-HON-BACKLOG-GAP-BRIDGE"]
        with self.assertRaises(TypeError):
            compute_benchmark_b_repricings(
                run_result, change_candidates=self.change_candidates, repricing_engine=bundle["engine"],
                real_world_ticker_by_security_id={"HON-BRIDGE": "TSLA"},
            )

    def test_a_hand_built_mapping_under_the_wrong_candidate_id_key_is_rejected(self) -> None:
        # Simulates a caller accidentally (or maliciously) filing one
        # candidate's real, evidence-grounded mapping under a DIFFERENT
        # candidate's own candidate_id key in the dict.
        hon_candidate = self.change_candidates.get("CASE-HON-BACKLOG-GAP-BRIDGE-1")
        hon_mapping = construct_bridge_candidate_security_mapping(
            hon_candidate, real_evidence_lookup=real_evidence_source_for_corpus_v1
        )
        mismatched_mappings = {"CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1": hon_mapping}  # wrong key

        bundle = new_five_candidate_repricing_bundle()
        run_result = self.results["CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"]
        with self.assertRaises(ValueError):
            compute_benchmark_b_repricings(
                run_result, change_candidates=self.change_candidates, repricing_engine=bundle["engine"],
                real_world_identity_security_ids=frozenset(), bridge_security_mappings=mismatched_mappings,
                real_evidence_lookup=real_evidence_source_for_corpus_v1,
            )

    def test_a_mapping_with_a_mismatched_evaluation_security_id_is_rejected(self) -> None:
        # Simulates a mapping that is internally self-consistent (correct
        # candidate_id key) but claims a DIFFERENT evaluation_security_id
        # than the real candidate it is supposedly for -- e.g. built
        # against a stale or unrelated ChangeCandidate snapshot.
        import dataclasses

        hon_candidate = self.change_candidates.get("CASE-HON-BACKLOG-GAP-BRIDGE-1")
        hon_mapping = construct_bridge_candidate_security_mapping(
            hon_candidate, real_evidence_lookup=real_evidence_source_for_corpus_v1
        )
        relabeled_mapping = dataclasses.replace(hon_mapping, evaluation_security_id="SOME-OTHER-NAMESPACE")
        mismatched_mappings = {"CASE-HON-BACKLOG-GAP-BRIDGE-1": relabeled_mapping}

        bundle = new_five_candidate_repricing_bundle()
        run_result = self.results["CASE-HON-BACKLOG-GAP-BRIDGE"]
        with self.assertRaises(ValueError):
            compute_benchmark_b_repricings(
                run_result, change_candidates=self.change_candidates, repricing_engine=bundle["engine"],
                real_world_identity_security_ids=frozenset(), bridge_security_mappings=mismatched_mappings,
                real_evidence_lookup=real_evidence_source_for_corpus_v1,
            )


if __name__ == "__main__":
    unittest.main()
