"""Acceptance tests for Benchmark B (`docs/ENGINE_SPEC.md` §§22-23:
"change + repricing") -- the real `RepricingEngine`'s raw §22 vector for
every candidate Benchmark A already promotes, built on a real,
DEVELOPMENT-only historical price-data foundation.

Real price data: MRK/DOW/SPY historical daily bars from
`tests.point_in_time.test_market_data`'s own real, trimmed Yahoo Finance
fixtures (see that module's docstring) -- the SAME real evidence used to
prove the acceptance bar for this task. No price is fabricated anywhere
in this file.

Corpus V2 is never imported, referenced, or touched anywhere in this
file -- only the existing DEVELOPMENT corpus (`tests.evaluation.corpus_cases`/
`corpus_cases_bridge`)."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.evaluation import (
    BenchmarkBRepricing,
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
from investment_engine.repricing.prices import InMemoryPriceObservationRepository
from investment_engine.repricing.repricing_engine import RepricingEngine
from investment_engine.repricing.trading_calendar import ExplicitTradingCalendar

from tests.evaluation.corpus_cases import build_corpus_with_bundle
from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases_with_bundle
from tests.point_in_time.test_market_data import (
    DOW_HISTORICAL_ADJCLOSE,
    DOW_HISTORICAL_CLOSE,
    DOW_HISTORICAL_TIMESTAMPS,
    MRK_HISTORICAL_ADJCLOSE,
    MRK_HISTORICAL_CLOSE,
    MRK_HISTORICAL_TIMESTAMPS,
    SPY_HISTORICAL_ADJCLOSE,
    SPY_HISTORICAL_TIMESTAMPS,
)


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


_INGESTED_AT = utc(2026, 9, 30)
_EVALUATION_AS_OF = utc(2026, 9, 30)
_CLOSE_TIME = dt.time(21, 0)


def _historical_response(timestamps, closes, adjcloses):
    return {
        "chart": {
            "result": [
                {
                    "timestamp": timestamps,
                    "indicators": {"quote": [{"close": closes}], "adjclose": [{"adjclose": adjcloses}]},
                }
            ]
        }
    }


def new_repricing_bundle(*, trading_calendar=None):
    """A real repricing engine wired with real, historical MRK/DOW/SPY
    price data -- the Benchmark B price-data foundation. SPY is both the
    market benchmark and the real session-calendar source (its own real
    series has no gap across this window). No sector/universe data is
    wired (see benchmark_b.py's own module docstring: an honest,
    explicitly-flagged partial-vector gap, never fabricated)."""
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    prices = InMemoryPriceObservationRepository(documents, chunks)
    universe = InMemoryUniverseSnapshotRepository()
    data_health = InMemoryDataHealthRunRepository()
    event_repricings = InMemoryEventRepricingRepository()
    long_term_ratings = InMemoryLongTermReratingRepository()

    sessions = sorted({dt.datetime.fromtimestamp(t, tz=dt.timezone.utc).date() for t in SPY_HISTORICAL_TIMESTAMPS})
    calendar = trading_calendar or ExplicitTradingCalendar(sessions, _CLOSE_TIME)

    for security_id, timestamps, closes, adjcloses in (
        ("MRK", MRK_HISTORICAL_TIMESTAMPS, MRK_HISTORICAL_CLOSE, MRK_HISTORICAL_ADJCLOSE),
        ("DOW", DOW_HISTORICAL_TIMESTAMPS, DOW_HISTORICAL_CLOSE, DOW_HISTORICAL_ADJCLOSE),
        ("SPY", SPY_HISTORICAL_TIMESTAMPS, SPY_HISTORICAL_ADJCLOSE, SPY_HISTORICAL_ADJCLOSE),
    ):
        price_observations_from_historical_bars(
            _historical_response(timestamps, closes, adjcloses),
            security_id=security_id, documents=documents, prices=prices, trading_calendar=calendar,
            ingested_at=_INGESTED_AT, recorded_at=_INGESTED_AT,
            source_locator=f"https://query1.finance.yahoo.com/v8/finance/chart/{security_id}",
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


_REAL_WORLD_TICKERS = {"MRK": "MRK", "DOW": "DOW"}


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
                repricing_engine=bundle["engine"], real_world_ticker_by_security_id=_REAL_WORLD_TICKERS,
                as_of=_EVALUATION_AS_OF,
            )
            self.assertEqual(comparison.candidate_ids, benchmark_a_promoted_candidate_ids(run_result))
            self.assertEqual(comparison.case_id, case_id)

    def test_real_merck_candidate_gets_a_genuine_non_null_repricing_vector(self) -> None:
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-MERCK-SUCCESS"]
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_ticker_by_security_id=_REAL_WORLD_TICKERS,
            as_of=_EVALUATION_AS_OF,
        )
        self.assertEqual(len(comparison.repricings), 1)
        repricing = comparison.repricings[0]
        self.assertEqual(repricing.candidate_id, "CASE-MERCK-SUCCESS-1")
        self.assertTrue(repricing.has_real_world_security_mapping)
        rep = repricing.event_repricing
        self.assertIsNotNone(rep)
        # The real anchor is ChangeCandidate.event_time (fiscal
        # 2025-12-31), per the owner's own explicit instruction -- NOT
        # case.evaluation_date (2026-03-01) or publicly_available_at
        # (2026-02-24, the real 10-K filing date; see this module's own
        # flagged discrepancy).
        self.assertEqual(repricing.event_time, utc(2025, 12, 31))
        self.assertNotEqual(repricing.event_time, run_result.case.evaluation_date)
        self.assertEqual(rep.event_session_date, dt.date(2025, 12, 31))
        self.assertEqual(rep.prior_session_date, dt.date(2025, 12, 30))
        self.assertEqual(rep.one_day_session_date, dt.date(2026, 1, 2))
        self.assertEqual(rep.five_day_session_date, dt.date(2026, 1, 8))
        self.assertIsNotNone(rep.event_day_return)
        self.assertIsNotNone(rep.one_day_return)
        self.assertIsNotNone(rep.five_day_return)
        self.assertIsNotNone(rep.market_excess_return)
        self.assertAlmostEqual(rep.prior_close, 103.915138, places=4)
        self.assertAlmostEqual(rep.event_close, 103.131317, places=4)
        self.assertEqual(rep.event_reference_id, "CASE-MERCK-SUCCESS-1")

    def test_real_dow_candidate_gets_a_genuine_non_null_repricing_vector(self) -> None:
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-DOW-NARRATIVE-NUANCE"]
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-DOW-NARRATIVE-NUANCE"),
            repricing_engine=bundle["engine"], real_world_ticker_by_security_id=_REAL_WORLD_TICKERS,
            as_of=_EVALUATION_AS_OF,
        )
        self.assertEqual(len(comparison.repricings), 1)
        repricing = comparison.repricings[0]
        rep = repricing.event_repricing
        self.assertIsNotNone(rep)
        self.assertEqual(rep.event_session_date, dt.date(2026, 1, 29))
        self.assertEqual(rep.prior_session_date, dt.date(2026, 1, 28))
        self.assertEqual(rep.one_day_session_date, dt.date(2026, 1, 30))
        self.assertEqual(rep.five_day_session_date, dt.date(2026, 2, 5))
        self.assertIsNotNone(rep.event_day_return)
        self.assertIsNotNone(rep.one_day_return)
        self.assertIsNotNone(rep.five_day_return)
        self.assertIsNotNone(rep.market_excess_return)

    def test_bridge_candidates_have_no_real_world_security_mapping(self) -> None:
        bundle = new_repricing_bundle()
        for case_id in ("CASE-HON-BACKLOG-GAP-BRIDGE", "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2", "CASE-DOW-PRICING-BRIDGE"):
            run_result = self.results[case_id]
            comparison = compute_benchmark_b_repricings(
                run_result, change_candidates=self._change_candidates_for(case_id),
                repricing_engine=bundle["engine"], real_world_ticker_by_security_id=_REAL_WORLD_TICKERS,
                as_of=_EVALUATION_AS_OF,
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
            real_world_ticker_by_security_id=_REAL_WORLD_TICKERS, as_of=_EVALUATION_AS_OF,
        )
        comparisons4 = compute_benchmark_b_repricings_across_cases(
            [self.results[cid] for cid in ("CASE-HON-BACKLOG-GAP-BRIDGE", "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2", "CASE-DOW-PRICING-BRIDGE")],
            change_candidates=self.change_candidates_4, repricing_engine=bundle["engine"],
            real_world_ticker_by_security_id=_REAL_WORLD_TICKERS, as_of=_EVALUATION_AS_OF,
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
                repricing_engine=bundle["engine"], real_world_ticker_by_security_id=_REAL_WORLD_TICKERS,
                as_of=_EVALUATION_AS_OF,
            )
            rep = comparison.repricings[0].event_repricing
            self.assertEqual(rep.classification, RepricingClassification.UNKNOWN)

    def test_economic_interpretability_stays_unknown_never_fabricated_clean(self) -> None:
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-MERCK-SUCCESS"]
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_ticker_by_security_id=_REAL_WORLD_TICKERS,
            as_of=_EVALUATION_AS_OF,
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
            repricing_engine=bundle["engine"], real_world_ticker_by_security_id=_REAL_WORLD_TICKERS,
            as_of=_EVALUATION_AS_OF,
        )
        rep = comparison.repricings[0].event_repricing
        self.assertIsNone(rep.sector)
        self.assertIsNone(rep.sector_excess_return)
        self.assertEqual(rep.sector_excess_blocking_reason, RepricingBlockingReason.NO_SECTOR_ASSIGNED)
        self.assertIsNotNone(rep.event_day_return)
        self.assertIsNotNone(rep.market_excess_return)

    def test_pit_exclusion_an_as_of_before_the_five_day_session_hides_it(self) -> None:
        # The central PIT-correctness test: setting as_of to a moment
        # BEFORE the +5 session's own real close must make five_day_return
        # None (NO_PRICE_FOR_SESSION) even though that same price genuinely
        # exists in the repository for a LATER as_of -- proving the engine
        # never leaks a not-yet-visible future price into an earlier query.
        bundle = new_repricing_bundle()
        run_result = self.results["CASE-MERCK-SUCCESS"]
        early_as_of = bundle["trading_calendar"].session_close_at(dt.date(2026, 1, 2))  # the +1 session's own close -- before +5 (2026-01-08)
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_ticker_by_security_id=_REAL_WORLD_TICKERS,
            as_of=early_as_of,
        )
        rep = comparison.repricings[0].event_repricing
        self.assertIsNotNone(rep.one_day_return)  # +1 session's own close: visible by its own as_of
        self.assertIsNone(rep.five_day_return)
        self.assertEqual(rep.five_day_blocking_reason, RepricingBlockingReason.NO_PRICE_FOR_SESSION)

        # The SAME candidate, evaluated at the later as_of this test suite
        # otherwise always uses, genuinely gets the +5 return -- proving
        # the prior assertion was really about PIT visibility, not a
        # permanently missing price.
        later_comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_ticker_by_security_id=_REAL_WORLD_TICKERS,
            as_of=_EVALUATION_AS_OF,
        )
        self.assertIsNotNone(later_comparison.repricings[0].event_repricing.five_day_return)

    def test_adjustment_basis_mismatch_blocks_rather_than_silently_mixing_bases(self) -> None:
        # Re-ingests the MRK event-session price a second time under an
        # independent claim_id on an INCOMPATIBLE basis -- the engine's
        # own _resolve_day_price must then refuse the whole event (never
        # silently pick one, never silently compute across the mismatch).
        from investment_engine.repricing.prices import PriceObservation

        bundle = new_repricing_bundle()
        existing_doc_id = "HIST-MARKET-QUOTE-MRK-2025-12-31"
        self.assertIsNotNone(bundle["documents"].get_version(existing_doc_id))
        conflicting = PriceObservation(
            observation_id="HIST-MARKET-PRICE-MRK-2025-12-31-UNADJUSTED-DUPLICATE",
            security_id="MRK", trading_date=dt.date(2025, 12, 31), close_price=103.131317,
            adjustment_basis=PriceAdjustmentBasis.UNADJUSTED,
            publicly_available_at=bundle["trading_calendar"].session_close_at(dt.date(2025, 12, 31)),
            ingested_at=_INGESTED_AT, recorded_at=_INGESTED_AT,
            claim_id="MRK-2025-12-31-ALT-CLAIM",
            source_id=existing_doc_id,
        )
        bundle["prices"].add(conflicting)

        run_result = self.results["CASE-MERCK-SUCCESS"]
        comparison = compute_benchmark_b_repricings(
            run_result, change_candidates=self._change_candidates_for("CASE-MERCK-SUCCESS"),
            repricing_engine=bundle["engine"], real_world_ticker_by_security_id=_REAL_WORLD_TICKERS,
            as_of=_EVALUATION_AS_OF,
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
                candidate_id="C-1", company_id="CO", security_id="SEC-1", event_time=utc(2026, 1, 1),
                has_real_world_security_mapping=False, event_repricing="not-none",
            )

    def test_has_real_world_mapping_true_requires_non_none_event_repricing(self) -> None:
        with self.assertRaises(ValueError):
            BenchmarkBRepricing(
                candidate_id="C-1", company_id="CO", security_id="SEC-1", event_time=utc(2026, 1, 1),
                has_real_world_security_mapping=True, event_repricing=None,
            )


class PartitionInvariantTests(unittest.TestCase):
    """Mirrors `compare_benchmark_a_across_cases`'s own hard
    single-partition invariant: Benchmark B must reject the same way."""

    def test_mixed_partition_run_results_are_rejected(self) -> None:
        import dataclasses

        from investment_engine.evaluation import EvaluationPartition

        bundle = new_repricing_bundle()
        results9, bundle9 = build_corpus_with_bundle()
        run_result = next(r for c, r in results9 if c.case_id == "CASE-MERCK-SUCCESS")
        validation_case = dataclasses.replace(run_result.case, case_id="CASE-FAKE-VALIDATION", partition=EvaluationPartition.VALIDATION)
        validation_run_result = dataclasses.replace(run_result, case=validation_case)
        with self.assertRaises(ValueError):
            compute_benchmark_b_repricings_across_cases(
                [run_result, validation_run_result],
                change_candidates=bundle9["change_candidates"],
                repricing_engine=bundle["engine"], real_world_ticker_by_security_id=_REAL_WORLD_TICKERS,
                as_of=_EVALUATION_AS_OF,
            )


if __name__ == "__main__":
    unittest.main()
