"""Acceptance tests for Benchmark A (`docs/ENGINE_SPEC.md` §51) and its
comparison against the full engine's own `DailyAttentionBrief`.

Benchmark A's exact definition: every `candidate_id` a case's real
`HistoricalCaseRunResult.run_result.change_discovery_outcomes` reports
`candidate_status is CandidateStatus.PROMOTED` -- read directly off the
one run the full engine also produced, never a second acquisition,
never a new detector."""

from __future__ import annotations

import dataclasses
import inspect
import unittest

from investment_engine.change_discovery import CandidateStatus, ChangeFamily
from investment_engine.evaluation import (
    BenchmarkAComparison,
    EvaluationPartition,
    HistoricalEvaluationCase,
    benchmark_a_promoted_candidate_ids,
    compare_benchmark_a_across_cases,
    compare_benchmark_a_to_full_engine,
    run_historical_case,
)
from investment_engine.orchestration.daily_engine import ChangeDiscoveryOutcome, ChangeDiscoveryRequest, RequestOutcomeStatus
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis_watch.attention_queue import AttentionQueueItem, AttentionSeverity
from investment_engine.thesis_watch.daily_brief import DailyAttentionBrief, DailyAttentionItem
from investment_engine.thesis_watch.evaluation import ThesisWatchSignalType

from tests.evaluation.corpus_cases import build_corpus
from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases
from tests.orchestration.fixtures import (
    add_definition,
    build_grounded_thesis_version,
    make_document,
    make_fact_observation,
    new_daily_engine_bundle,
    repos_from_bundle,
    ten_percent_materiality_rule,
    utc,
)
from tests.orchestration.test_daily_input_acquisition import FakeXbrlFetcher
from tests.point_in_time.test_market_data import REAL_ACCEPTED_AT, REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE

_MERCK_CIK = 310158


def _real_merck_run_result(evaluation_date):
    """A minimal, self-contained variant of `corpus_cases.py`'s own real
    MERCK case construction, at a caller-chosen `evaluation_date` --
    reused here specifically to prove Benchmark A's PIT behavior by
    running the SAME real document/observation state at two different
    historical vantage points."""
    bundle = new_daily_engine_bundle()
    add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2018, 1, 1))
    build_grounded_thesis_version(
        bundle, "TV-MERCK-PIT", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
        as_of=utc(2025, 1, 10), company_id="MERCK-PIT", security_id="MRK-PIT",
    )
    baseline_doc = make_document(
        "REVENUE-BASELINE-DOC-MERCK-PIT", "FY2024 baseline filing",
        publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
    )
    bundle["documents"].add(baseline_doc)
    bundle["observations"].add(make_fact_observation(
        "REVENUE-BASELINE-OBS-MERCK-PIT", "REVENUE", "MERCK-PIT", 55000000000.0,
        effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
        source_id="REVENUE-BASELINE-DOC-MERCK-PIT",
    ))
    fetcher = FakeXbrlFetcher(
        concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
        filing_accepted_at=REAL_ACCEPTED_AT,
    )
    case = HistoricalEvaluationCase(
        case_id=f"CASE-MERCK-PIT-{evaluation_date.date()}", company_id="MERCK-PIT", security_id="MRK-PIT",
        evaluation_date=evaluation_date, methodology_version="methodology_v2.4",
        thesis_version_id="TV-MERCK-PIT", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT, is_real_historical_thesis=False,
    )
    return run_historical_case(
        case, repos=repos_from_bundle(bundle), recorded_at=case.evaluation_date,
        company_ciks={"MERCK-PIT": _MERCK_CIK}, metric_id_to_change_family={"REVENUE": ChangeFamily.DEMAND},
        fetcher=fetcher, materiality_rule=ten_percent_materiality_rule,
    )


def _promoted_outcome(candidate_id: str) -> ChangeDiscoveryOutcome:
    return ChangeDiscoveryOutcome(
        request=ChangeDiscoveryRequest(company_id="C", security_id="S", metric_id="REVENUE", change_family=ChangeFamily.DEMAND),
        outcome=RequestOutcomeStatus.CREATED, candidate_id=candidate_id, candidate_status=CandidateStatus.PROMOTED,
        thesis_watch_evaluation_ids=(), failure_category=None, failure_message=None,
    )


def _non_promoted_outcome(candidate_id: str, status: CandidateStatus) -> ChangeDiscoveryOutcome:
    return ChangeDiscoveryOutcome(
        request=ChangeDiscoveryRequest(company_id="C", security_id="S", metric_id="REVENUE", change_family=ChangeFamily.DEMAND),
        outcome=RequestOutcomeStatus.CREATED, candidate_id=candidate_id, candidate_status=status,
        thesis_watch_evaluation_ids=(), failure_category=None, failure_message=None,
    )


def _attention_item(signal_type: ThesisWatchSignalType, signal_id: str, severity: AttentionSeverity = AttentionSeverity.UNRESOLVED_TRIGGER) -> DailyAttentionItem:
    queue_item = AttentionQueueItem(
        company_id="C", security_id="S", signal_type=signal_type, signal_id=signal_id,
        thesis_watch_evaluation_ids=(f"{signal_id}-TW",), affected_thesis_version_ids=("TV-1",),
        severity=severity, reason="test fixture reason", superseded_thesis_version_ids=(),
        linked_decision_ids=(), linked_decision_thesis_context_ids=(),
        first_detected_at=utc(2025, 6, 1), most_recent_change_at=utc(2025, 6, 1),
    )
    return DailyAttentionItem(queue_item=queue_item, linked_alternative_hypothesis_ids=(), next_step="do something")


def _empty_brief() -> DailyAttentionBrief:
    return DailyAttentionBrief(
        as_of=utc(2025, 6, 1), company_id=None,
        unresolved_trigger_items=(), unknown_relevance_items=(), ambiguous_evidence_items=(), superseded_items=(),
        derived_research_questions=(), open_research_items=(),
    )


def _with_change_discovery_and_brief(base_run_result, *, change_discovery_outcomes, brief):
    """Takes a real `HistoricalCaseRunResult` from the corpus (already
    valid, already carrying a real `input_bundle`) and surgically
    replaces only the two fields Benchmark A/the comparison actually
    read -- avoids needing to hand-construct a `DailyEngineInputBundle`
    from scratch for pure comparison-logic tests that have nothing to do
    with acquisition."""
    new_run_result = dataclasses.replace(
        base_run_result.run_result, change_discovery_outcomes=change_discovery_outcomes, daily_attention_brief=brief,
    )
    return dataclasses.replace(base_run_result, run_result=new_run_result)


class BenchmarkADefinitionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._base = build_corpus()[2][1]  # CASE-MERCK-SUCCESS's real HistoricalCaseRunResult

    def test_promoted_change_candidate_appears_in_benchmark_a(self) -> None:
        run_result = _with_change_discovery_and_brief(
            self._base, change_discovery_outcomes=(_promoted_outcome("CAND-1"),), brief=_empty_brief(),
        )
        self.assertEqual(benchmark_a_promoted_candidate_ids(run_result), ("CAND-1",))

    def test_rejected_and_pending_candidates_do_not_appear(self) -> None:
        run_result = _with_change_discovery_and_brief(
            self._base,
            change_discovery_outcomes=(
                _non_promoted_outcome("CAND-REJECTED", CandidateStatus.REJECTED),
                _non_promoted_outcome("CAND-PENDING", CandidateStatus.PENDING),
            ),
            brief=_empty_brief(),
        )
        self.assertEqual(benchmark_a_promoted_candidate_ids(run_result), ())

    def test_benchmark_a_has_no_thesis_watch_human_decision_or_attention_parameter(self) -> None:
        params = list(inspect.signature(benchmark_a_promoted_candidate_ids).parameters)
        self.assertEqual(params, ["run_result"])
        params = list(inspect.signature(compare_benchmark_a_to_full_engine).parameters)
        self.assertEqual(params, ["run_result"])

    def test_benchmark_a_derives_from_the_same_run_result_deterministically(self) -> None:
        run_result = _with_change_discovery_and_brief(
            self._base, change_discovery_outcomes=(_promoted_outcome("CAND-1"),), brief=_empty_brief(),
        )
        first = benchmark_a_promoted_candidate_ids(run_result)
        second = benchmark_a_promoted_candidate_ids(run_result)
        self.assertEqual(first, second)
        self.assertEqual(compare_benchmark_a_to_full_engine(run_result), compare_benchmark_a_to_full_engine(run_result))


class ComparisonCategoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self._base = build_corpus()[2][1]

    def test_exact_candidate_identity_matching_surfaced_by_both(self) -> None:
        run_result = _with_change_discovery_and_brief(
            self._base,
            change_discovery_outcomes=(_promoted_outcome("CAND-BOTH"),),
            brief=dataclasses.replace(_empty_brief(), unresolved_trigger_items=(_attention_item(ThesisWatchSignalType.CHANGE_CANDIDATE, "CAND-BOTH"),)),
        )
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertEqual(cmp.surfaced_by_both_ids, ("CAND-BOTH",))
        self.assertEqual(cmp.benchmark_a_only_ids, ())
        self.assertEqual(cmp.full_engine_only_signal_ids, ())

    def test_all_four_categories_in_one_case(self) -> None:
        run_result = _with_change_discovery_and_brief(
            self._base,
            change_discovery_outcomes=(_promoted_outcome("CAND-BOTH"), _promoted_outcome("CAND-A-ONLY")),
            brief=dataclasses.replace(
                _empty_brief(),
                unresolved_trigger_items=(
                    _attention_item(ThesisWatchSignalType.CHANGE_CANDIDATE, "CAND-BOTH"),
                    _attention_item(ThesisWatchSignalType.EXPECTED_EVENT, "EVT-ENGINE-ONLY"),
                ),
            ),
        )
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertEqual(cmp.surfaced_by_both_ids, ("CAND-BOTH",))
        self.assertEqual(cmp.benchmark_a_only_ids, ("CAND-A-ONLY",))
        self.assertEqual(cmp.full_engine_only_signal_ids, ("EVT-ENGINE-ONLY",))
        self.assertFalse(cmp.neither_surfaced_anything)

    def test_neither_system_surfaces_anything(self) -> None:
        run_result = _with_change_discovery_and_brief(self._base, change_discovery_outcomes=(), brief=_empty_brief())
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertTrue(cmp.neither_surfaced_anything)
        self.assertEqual(cmp.benchmark_a_candidate_ids, ())
        self.assertEqual(cmp.surfaced_by_both_ids, ())
        self.assertEqual(cmp.benchmark_a_only_ids, ())
        self.assertEqual(cmp.full_engine_only_signal_ids, ())

    def test_fewer_full_engine_items_is_not_treated_as_better(self) -> None:
        # A benchmark-A-only candidate is not scored, flagged, or labeled "worse" by
        # this module -- it is only ever reported as a bare id, per the task's own
        # "do not treat fewer final items as automatically better" instruction.
        run_result = _with_change_discovery_and_brief(
            self._base, change_discovery_outcomes=(_promoted_outcome("CAND-A-ONLY"),), brief=_empty_brief(),
        )
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertEqual(cmp.benchmark_a_only_ids, ("CAND-A-ONLY",))
        for f in dataclasses.fields(cmp):
            self.assertNotIn("better", f.name)
            self.assertNotIn("worse", f.name)
            self.assertNotIn("quality", f.name)


class PitReplayTests(unittest.TestCase):
    def test_benchmark_a_respects_point_in_time(self) -> None:
        before = _real_merck_run_result(utc(2025, 1, 20))  # before the document's own publicly_available_at
        after = _real_merck_run_result(utc(2026, 3, 1))    # the real case's own evaluation_date
        self.assertEqual(benchmark_a_promoted_candidate_ids(before), ())
        self.assertNotEqual(benchmark_a_promoted_candidate_ids(after), ())


class PartitionInvariantTests(unittest.TestCase):
    def test_mixed_partitions_are_rejected(self) -> None:
        base_case, base_result = build_corpus()[2]
        development = base_result
        validation_case = dataclasses.replace(base_case, partition=EvaluationPartition.VALIDATION)
        validation_result = dataclasses.replace(base_result, case=validation_case)
        with self.assertRaises(ValueError):
            compare_benchmark_a_across_cases([development, validation_result])

    def test_single_partition_input_is_accepted(self) -> None:
        results = [r for _, r in build_corpus()]
        comparisons = compare_benchmark_a_across_cases(results)
        self.assertEqual(len(comparisons), len(results))
        self.assertTrue(all(c.partition is EvaluationPartition.DEVELOPMENT for c in comparisons))


class NoScoringFieldTests(unittest.TestCase):
    def test_benchmark_a_comparison_has_no_scoring_or_ranking_field(self) -> None:
        field_names = {f.name for f in dataclasses.fields(BenchmarkAComparison)}
        for forbidden in ("score", "rank", "winner", "composite"):
            self.assertFalse(any(forbidden in name for name in field_names), f"found a {forbidden!r}-like field: {field_names}")
        self.assertEqual(
            field_names,
            {"case_id", "partition", "benchmark_a_candidate_ids", "surfaced_by_both_ids", "benchmark_a_only_ids", "full_engine_only_signal_ids"},
        )


class RealCorpusUnchangedTests(unittest.TestCase):
    """Locks in the real, current comparison result across all 13
    DEVELOPMENT cases -- both as a regression guard and as this task's
    own required "results across all 13 DEVELOPMENT cases" evidence."""

    def test_current_13_cases_run_and_produce_the_observed_result(self) -> None:
        results = [r for _, r in build_corpus()] + [r for _, r in build_bridge_variant_cases()]
        self.assertEqual(len(results), 13)
        comparisons = compare_benchmark_a_across_cases(results)
        self.assertEqual(len(comparisons), 13)

        both_counts = {c.case_id: len(c.surfaced_by_both_ids) for c in comparisons}
        a_only_counts = {c.case_id: len(c.benchmark_a_only_ids) for c in comparisons}
        engine_only_counts = {c.case_id: len(c.full_engine_only_signal_ids) for c in comparisons}

        # As of this task: zero cases anywhere in the current corpus show any
        # divergence between Benchmark A and the full engine -- every case where
        # either system produced anything shows an EXACT match (both == 1,
        # a_only == 0, engine_only == 0); every other case shows neither system
        # producing anything at all. This is a real, current fact about a corpus
        # built for pipeline-mechanics verification, not a property this test
        # invented or a claim that the full engine adds no value in general.
        self.assertEqual(sum(a_only_counts.values()), 0)
        self.assertEqual(sum(engine_only_counts.values()), 0)

        non_empty_cases = {case_id for case_id, n in both_counts.items() if n > 0}
        self.assertEqual(
            non_empty_cases,
            {"CASE-MERCK-SUCCESS", "CASE-DOW-NARRATIVE-NUANCE", "CASE-HON-BACKLOG-GAP-BRIDGE",
             "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2", "CASE-DOW-PRICING-BRIDGE"},
        )
        neither_cases = {c.case_id for c in comparisons if c.neither_surfaced_anything}
        self.assertEqual(len(neither_cases), 8)
