"""Acceptance tests for Benchmark B (`docs/ENGINE_SPEC.md` §§22-23:
"change + repricing") -- the real `RepricingEngine`'s raw §22 vector for
every candidate Benchmark A already promotes, built on a real,
DEVELOPMENT-only historical price-data foundation.

Real price data: MRK/DOW/SPY historical daily `close` bars
(`PriceAdjustmentBasis.SPLIT_ADJUSTED_ONLY`) from
`tests.point_in_time.test_market_data`'s own real, trimmed Yahoo Finance
fixtures (see that module's docstring) -- the SAME real evidence used to
prove the acceptance bar for this task. No price is fabricated anywhere
in this file. MRK's window brackets the corrected repricing anchor
(`ChangeCandidate.publicly_available_at`, the real 2026-02-24 10-K
disclosure), not the fiscal `event_time` (2025-12-31) an earlier version
of this module wrongly anchored on.

**Correction (independent review, found real): same-cutoff fairness.**
`compute_benchmark_b_repricings` no longer takes a caller-supplied
`as_of` -- it is always `run_result.case.evaluation_date`, exactly
matching the historical boundary Benchmark A and the full engine are
themselves evaluated at. Under this corrected, real cutoff, BOTH real
candidates' `five_day_return` is honestly `None`
(`NO_PRICE_FOR_SESSION`): `CASE-MERCK-SUCCESS`'s own real
`evaluation_date` (2026-03-01) is before the +5 session's close
(2026-03-04), and `CASE-DOW-NARRATIVE-NUANCE`'s (2026-02-01) is before
its own +5 session's close (2026-02-05) -- the acceptance bar still
holds via `event_day_return`/`one_day_return`/`market_excess_return`,
all genuinely non-null for both.

Corpus V2 is never imported, referenced, or touched anywhere in this
file -- only the existing DEVELOPMENT corpus (`tests.evaluation.corpus_cases`/
`corpus_cases_bridge`)."""

from __future__ import annotations

import dataclasses
import datetime as dt
import unittest

from investment_engine.evaluation import (
    BenchmarkBRepricing,
    EvaluationPartition,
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
from tests.point_in_time.test_market_data import (
    DOW_HISTORICAL_CLOSE,
    DOW_HISTORICAL_TIMESTAMPS,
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
    calendar = trading_calendar or ExplicitTradingCalendar(sessions, _CLOSE_TIME)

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


class RealCorpusBenchmarkBTests(unittest.TestCase):
    """Runs Benchmark B against the real, unmodified 13-case DEVELOPMENT
    corpus -- the same corpus Benchmark A's own `RealCorpusUnchangedTests`
    locks in."""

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
        return self.change_candidates_9 if case_id in (
            "CASE-AAPL-FISCAL-CALENDAR", "CASE-SMG-CONCEPT-TRANSITION", "CASE-TRV-SOURCE-MISSING",
            "CASE-AMGN-QUIET-DAY", "CASE-MCD-COMP-SALES-DECELERATION", "CASE-DOW-NARRATIVE-NUANCE",
            "CASE-HON-BACKLOG-GAP", "CASE-WMT-HUMAN-DECISION", "CASE-MERCK-SUCCESS",
        ) else self.change_candidates_4

    def test_candidate_identity_matches_benchmark_a_exactly(self) -> None:
        bundle = new_repricing_bundle()
        for case_id, run_result in self.results.items():
            comparison = compute_benchmark_b_repricings(
                run_result, change_candidates=self._change_candidates_for(case_id),
                repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
            )
            self.assertEqual(comparison.candidate_ids, benchmark_a_promoted_candidate_ids(run_result))
            self.assertEqual(comparison.case_id, case_id)

    def test_real_merck_candidate_gets_a_genuine_non_null_repricing_vector(self) -> None:
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-MERCK-SUCCESS"]
        self.assertEqual(run_result.case.evaluation_date, utc(2026, 3, 1))
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
        )
        self.assertEqual(len(comparison.repricings), 1)
        repricing = comparison.repricings[0]
        self.assertEqual(repricing.candidate_id, "CASE-MERCK-SUCCESS-1")
        self.assertTrue(repricing.has_real_world_security_mapping)
        rep = repricing.event_repricing
        self.assertIsNotNone(rep)
        # Corrected anchor (independent review, found real): §22's real
        # anchor is ChangeCandidate.publicly_available_at (the real 10-K
        # filing's own disclosure instant, 2026-02-24T21:15:30Z) -- NOT
        # event_time (the fiscal 2025-12-31 year-end) and NOT
        # case.evaluation_date (2026-03-01).
        self.assertEqual(repricing.repricing_anchor_at, utc(2026, 2, 24, 21, 15, 30))
        self.assertEqual(repricing.underlying_fact_effective_at, utc(2025, 12, 31))
        self.assertNotEqual(repricing.repricing_anchor_at, repricing.underlying_fact_effective_at)
        self.assertNotEqual(repricing.repricing_anchor_at, run_result.case.evaluation_date)
        self.assertEqual(rep.event_time, repricing.repricing_anchor_at)
        # 2026-02-24T21:15:30Z is AFTER this corpus's ~21:00 UTC session
        # close -- a genuine after-hours release -- so the event session
        # is the NEXT real trading day (2026-02-25), never 2026-02-24
        # itself (whose close already happened before the filing) and
        # never the (irrelevant) fiscal 2025-12-31 date.
        self.assertEqual(rep.event_session_date, dt.date(2026, 2, 25))
        self.assertEqual(rep.prior_session_date, dt.date(2026, 2, 24))
        self.assertEqual(rep.one_day_session_date, dt.date(2026, 2, 26))
        self.assertIsNotNone(rep.event_day_return)
        self.assertIsNotNone(rep.one_day_return)
        self.assertIsNotNone(rep.market_excess_return)
        self.assertAlmostEqual(rep.prior_close, 123.93, places=4)
        self.assertAlmostEqual(rep.event_close, 122.459999, places=4)
        self.assertEqual(rep.event_reference_id, "CASE-MERCK-SUCCESS-1")
        # Same-cutoff fairness (independent review, found real): the +5
        # session's calendar DATE is still computable (pure calendar
        # arithmetic), but its real evaluation_date (2026-03-01) is
        # BEFORE that session's own close (2026-03-04) -- the real price
        # genuinely was not yet knowable at Benchmark A/the full engine's
        # own historical cutoff, so the return stays honestly None.
        self.assertEqual(rep.five_day_session_date, dt.date(2026, 3, 4))
        self.assertIsNone(rep.five_day_return)
        self.assertEqual(rep.five_day_blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)

    def test_real_dow_candidate_gets_a_genuine_non_null_repricing_vector(self) -> None:
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-DOW-NARRATIVE-NUANCE"]
        self.assertEqual(run_result.case.evaluation_date, utc(2026, 2, 1))
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-DOW-NARRATIVE-NUANCE"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
        )
        self.assertEqual(len(comparison.repricings), 1)
        repricing = comparison.repricings[0]
        # DOW's two timestamps already coincide -- this anchor correction
        # changes nothing about its own real result.
        self.assertEqual(repricing.underlying_fact_effective_at, repricing.repricing_anchor_at)
        rep = repricing.event_repricing
        self.assertIsNotNone(rep)
        self.assertEqual(rep.event_session_date, dt.date(2026, 1, 29))
        self.assertEqual(rep.prior_session_date, dt.date(2026, 1, 28))
        self.assertEqual(rep.one_day_session_date, dt.date(2026, 1, 30))
        self.assertIsNotNone(rep.event_day_return)
        self.assertIsNotNone(rep.one_day_return)
        self.assertIsNotNone(rep.market_excess_return)
        # Same-cutoff fairness: evaluation_date (2026-02-01) is BEFORE the
        # +5 session's own close (2026-02-05) -- honestly None, exactly
        # as it was for MERCK above.
        self.assertEqual(rep.five_day_session_date, dt.date(2026, 2, 5))
        self.assertIsNone(rep.five_day_return)
        self.assertEqual(rep.five_day_blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)

    def test_after_hours_public_availability_resolves_to_next_session(self) -> None:
        # Dedicated test for the exact property the task's own correction
        # named: an after-hours publicly_available_at must resolve to the
        # NEXT real session, never the same-day close that already
        # happened before the release, and never silently fall back to
        # the fiscal event_time.
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-MERCK-SUCCESS"]
        candidate = self._change_candidates_for("CASE-MERCK-SUCCESS").get("CASE-MERCK-SUCCESS-1")
        self.assertEqual(candidate.publicly_available_at, utc(2026, 2, 24, 21, 15, 30))
        session_close = bundle["trading_calendar"].session_close_at(dt.date(2026, 2, 24))
        self.assertLess(session_close, candidate.publicly_available_at)  # confirms this really is after-hours
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
        )
        rep = comparison.repricings[0].event_repricing
        self.assertEqual(rep.event_session_date, dt.date(2026, 2, 25))

    def test_fiscal_and_repricing_anchor_remain_distinct_fields(self) -> None:
        # ChangeCandidate.event_time itself is never modified by this
        # module -- only which field Benchmark B passes to RepricingEngine
        # changes. Both concepts stay visible, separately, on the output.
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-MERCK-SUCCESS"]
        candidate = self._change_candidates_for("CASE-MERCK-SUCCESS").get("CASE-MERCK-SUCCESS-1")
        self.assertEqual(candidate.event_time, utc(2025, 12, 31))  # untouched
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
        )
        repricing = comparison.repricings[0]
        self.assertEqual(repricing.underlying_fact_effective_at, candidate.event_time)
        self.assertEqual(repricing.repricing_anchor_at, candidate.publicly_available_at)

    def test_bridge_candidates_have_no_real_world_security_mapping(self) -> None:
        bundle = new_repricing_bundle()
        for case_id in ("CASE-HON-BACKLOG-GAP-BRIDGE", "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2", "CASE-DOW-PRICING-BRIDGE"):
            run_result = self.results[case_id]
            comparison = compute_benchmark_b_repricings(
                run_result, change_candidates=self._change_candidates_for(case_id),
                repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
            )
            self.assertEqual(len(comparison.repricings), 1)
            repricing = comparison.repricings[0]
            self.assertFalse(repricing.has_real_world_security_mapping)
            self.assertIsNone(repricing.event_repricing)

    def test_no_filtering_every_promoted_candidate_across_the_corpus_appears(self) -> None:
        bundle = new_repricing_bundle()
        comparisons9 = compute_benchmark_b_repricings_across_cases(
            [self.results[cid] for cid in self._nine_case_ids()],
            change_candidates=self.change_candidates_9, repricing_engine=bundle["engine"],
            real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
        )
        comparisons4 = compute_benchmark_b_repricings_across_cases(
            [self.results[cid] for cid in ("CASE-HON-BACKLOG-GAP-BRIDGE", "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2", "CASE-DOW-PRICING-BRIDGE")],
            change_candidates=self.change_candidates_4, repricing_engine=bundle["engine"],
            real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
        )
        all_candidate_ids = {cid for c in (*comparisons9, *comparisons4) for cid in c.candidate_ids}
        self.assertEqual(
            all_candidate_ids,
            {
                "CASE-MERCK-SUCCESS-1", "CASE-DOW-NARRATIVE-NUANCE-1", "CASE-HON-BACKLOG-GAP-BRIDGE-1",
                "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1", "CASE-DOW-PRICING-BRIDGE-1",
            },
        )
        # Zero cases have more than 1 promoted candidate (matches
        # test_benchmark_a.py's own RealCorpusUnchangedTests result); the
        # other 8 cases contribute zero candidates each, never filtered
        # out of the comparison -- they simply have none to report.
        empty_cases = {c.case_id for c in comparisons9 if not c.repricings}
        self.assertEqual(len(empty_cases), 7)

    @staticmethod
    def _nine_case_ids():
        return (
            "CASE-AAPL-FISCAL-CALENDAR", "CASE-SMG-CONCEPT-TRANSITION", "CASE-TRV-SOURCE-MISSING",
            "CASE-AMGN-QUIET-DAY", "CASE-MCD-COMP-SALES-DECELERATION", "CASE-DOW-NARRATIVE-NUANCE",
            "CASE-HON-BACKLOG-GAP", "CASE-WMT-HUMAN-DECISION", "CASE-MERCK-SUCCESS",
        )

    def test_classification_is_always_unknown_no_threshold_invented(self) -> None:
        bundle = new_repricing_bundle()
        for case_id in ("CASE-MERCK-SUCCESS", "CASE-DOW-NARRATIVE-NUANCE"):
            run_result = self.results[case_id]
            comparison = compute_benchmark_b_repricings(
                run_result, change_candidates=self._change_candidates_for(case_id),
                repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
            )
            rep = comparison.repricings[0].event_repricing
            self.assertEqual(rep.classification, RepricingClassification.UNKNOWN)

    def test_economic_interpretability_stays_unknown_never_fabricated_clean(self) -> None:
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-MERCK-SUCCESS"]
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
        )
        rep = comparison.repricings[0].event_repricing
        self.assertEqual(rep.economic_interpretability, EconomicInterpretabilityStatus.UNKNOWN)

    def test_partial_vector_sector_excess_is_honestly_unavailable_not_fabricated(self) -> None:
        # No UniverseSnapshot/sector-benchmark mapping was wired (see
        # new_repricing_bundle()'s own docstring) -- sector_excess_return
        # must stay None with the engine's own existing
        # NO_SECTOR_ASSIGNED reason, while the security-level returns
        # remain genuinely populated: this is EventRepricing's own
        # existing partial-vector behavior, not a new completeness rule.
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-MERCK-SUCCESS"]
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
        )
        rep = comparison.repricings[0].event_repricing
        self.assertIsNone(rep.sector)
        self.assertIsNone(rep.sector_excess_return)
        self.assertEqual(rep.sector_excess_blocking_reason, RepricingBlockingReason.NO_SECTOR_ASSIGNED)
        self.assertIsNotNone(rep.event_day_return)
        self.assertIsNotNone(rep.market_excess_return)

    def test_future_leakage_a_price_after_evaluation_date_cannot_influence_benchmark_b(self) -> None:
        # Correction (independent review, found real): Benchmark B
        # previously accepted an arbitrary caller-supplied as_of (tests
        # used 2026-09-30), letting future sessions the historical
        # evaluation could never have known about leak into the result.
        # There is no longer a parameter to pass a later as_of at all --
        # this test proves the gate is genuinely driven by
        # run_result.case.evaluation_date, not some unrelated reason (the
        # data "just not existing" would look identical from the outside,
        # so this test shows the SAME real price becomes visible once
        # evaluation_date moves far enough forward).
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-MERCK-SUCCESS"]

        at_real_evaluation_date = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
        )
        rep_real = at_real_evaluation_date.repricings[0].event_repricing
        self.assertIsNone(rep_real.five_day_return)
        self.assertEqual(rep_real.five_day_blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)

        later_case = dataclasses.replace(run_result.case, evaluation_date=utc(2026, 3, 10))
        later_run_result = dataclasses.replace(run_result, case=later_case)
        at_later_evaluation_date = compute_benchmark_b_repricings(
            later_run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
        )
        rep_later = at_later_evaluation_date.repricings[0].event_repricing
        self.assertIsNotNone(rep_later.five_day_return)
        self.assertAlmostEqual(rep_real.event_day_return, rep_later.event_day_return, places=9)

    def test_adjustment_basis_mismatch_blocks_rather_than_silently_mixing_bases(self) -> None:
        # Re-ingests the MRK event-session price a second time under an
        # independent claim_id on an INCOMPATIBLE basis -- the engine's
        # own _resolve_day_price must then refuse the whole event (never
        # silently pick one, never silently compute across the mismatch).
        bundle = new_repricing_bundle()
        existing_doc_id = f"HIST-MARKET-QUOTE-MRK-2026-02-25-{_INGESTED_AT.isoformat()}"
        self.assertIsNotNone(bundle["documents"].get_version(existing_doc_id))
        conflicting = PriceObservation(
            observation_id="HIST-MARKET-PRICE-MRK-2026-02-25-UNADJUSTED-DUPLICATE",
            security_id="MRK", trading_date=dt.date(2026, 2, 25), close_price=122.459999,
            adjustment_basis=PriceAdjustmentBasis.UNADJUSTED,
            publicly_available_at=bundle["trading_calendar"].session_close_at(dt.date(2026, 2, 25)),
            ingested_at=_INGESTED_AT, recorded_at=_INGESTED_AT,
            claim_id="MRK-2026-02-25-ALT-CLAIM",
            source_id=existing_doc_id,
        )
        bundle["prices"].add(conflicting)

        run_result = self.results["CASE-MERCK-SUCCESS"]
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
        )
        rep = comparison.repricings[0].event_repricing
        self.assertIsNone(rep.event_day_return)
        self.assertEqual(rep.blocking_reason, RepricingBlockingReason.INCONSISTENT_PRICE_ADJUSTMENT_BASIS)
        self.assertEqual(rep.classification, RepricingClassification.UNKNOWN)

    def test_corpus_v2_is_never_imported_or_referenced(self) -> None:
        import investment_engine.evaluation.benchmark_b as benchmark_b_module

        source = open(benchmark_b_module.__file__).read()
        self.assertNotIn("corpus_v2", source.lower())
        self.assertNotIn("CorpusV2", source)
        self.assertNotIn("ValidationSelection", source)


class BenchmarkBRepricingInvariantTests(unittest.TestCase):
    def test_has_real_world_mapping_false_requires_none_event_repricing(self) -> None:
        with self.assertRaises(ValueError):
            BenchmarkBRepricing(
                candidate_id="C-1", company_id="CO", security_id="SEC-1",
                underlying_fact_effective_at=utc(2026, 1, 1), repricing_anchor_at=utc(2026, 1, 2),
                has_real_world_security_mapping=False, repricing_security_id=None,
                evidence_realism_status=None, event_repricing="not-none",
            )

    def test_has_real_world_mapping_false_requires_none_repricing_security_id(self) -> None:
        with self.assertRaises(ValueError):
            BenchmarkBRepricing(
                candidate_id="C-1", company_id="CO", security_id="SEC-1",
                underlying_fact_effective_at=utc(2026, 1, 1), repricing_anchor_at=utc(2026, 1, 2),
                has_real_world_security_mapping=False, repricing_security_id="SEC-1",
                evidence_realism_status=None, event_repricing=None,
            )

    def test_has_real_world_mapping_true_requires_non_none_event_repricing(self) -> None:
        with self.assertRaises(ValueError):
            BenchmarkBRepricing(
                candidate_id="C-1", company_id="CO", security_id="SEC-1",
                underlying_fact_effective_at=utc(2026, 1, 1), repricing_anchor_at=utc(2026, 1, 2),
                has_real_world_security_mapping=True, repricing_security_id="SEC-1",
                evidence_realism_status=None, event_repricing=None,
            )

    def test_has_real_world_mapping_true_requires_non_none_repricing_security_id(self) -> None:
        with self.assertRaises(ValueError):
            BenchmarkBRepricing(
                candidate_id="C-1", company_id="CO", security_id="SEC-1",
                underlying_fact_effective_at=utc(2026, 1, 1), repricing_anchor_at=utc(2026, 1, 2),
                has_real_world_security_mapping=True, repricing_security_id=None,
                evidence_realism_status=None, event_repricing="not-none",
            )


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
                repricing_engine=bundle["engine"], real_world_identity_security_ids=_REAL_WORLD_IDENTITY_SECURITY_IDS, bridge_security_mappings={},
            )


if __name__ == "__main__":
    unittest.main()
