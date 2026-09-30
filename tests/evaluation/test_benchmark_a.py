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
    CaseResearchOutputs,
    ChangeCandidateEnrichment,
    EvaluationPartition,
    HistoricalEvaluationCase,
    benchmark_a_promoted_candidate_ids,
    case_research_outputs,
    change_candidate_enrichment,
    compare_benchmark_a_across_cases,
    compare_benchmark_a_to_full_engine,
    run_historical_case,
)
from investment_engine.orchestration.daily_engine import ChangeDiscoveryOutcome, ChangeDiscoveryRequest, RequestOutcomeStatus
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis_watch.attention_queue import AttentionQueueItem, AttentionSeverity
from investment_engine.thesis_watch.daily_brief import ContextClaimRelationship, DailyAttentionBrief, DailyAttentionItem, OpenResearchItem, RenderedContextClaim
from investment_engine.thesis_watch.evaluation import ThesisWatchSignalType
from investment_engine.thesis_watch.research_queue import ResearchQuestion, ResearchQuestionSourceType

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


def _attention_item(
    signal_type: ThesisWatchSignalType, signal_id: str, severity: AttentionSeverity = AttentionSeverity.UNRESOLVED_TRIGGER,
    *, affected_thesis_version_ids=("TV-1",), linked_decision_ids=(), linked_decision_thesis_context_ids=(),
    linked_alternative_hypothesis_ids=(), linked_context=(), next_step="do something",
) -> DailyAttentionItem:
    queue_item = AttentionQueueItem(
        company_id="C", security_id="S", signal_type=signal_type, signal_id=signal_id,
        thesis_watch_evaluation_ids=(f"{signal_id}-TW",), affected_thesis_version_ids=affected_thesis_version_ids,
        severity=severity, reason="test fixture reason", superseded_thesis_version_ids=(),
        linked_decision_ids=linked_decision_ids, linked_decision_thesis_context_ids=linked_decision_thesis_context_ids,
        first_detected_at=utc(2025, 6, 1), most_recent_change_at=utc(2025, 6, 1),
    )
    return DailyAttentionItem(
        queue_item=queue_item, linked_alternative_hypothesis_ids=linked_alternative_hypothesis_ids,
        next_step=next_step, linked_context=linked_context,
    )


def _rendered_context_claim(claim_id: str) -> RenderedContextClaim:
    return RenderedContextClaim(
        claim_id=claim_id, relationship=ContextClaimRelationship.ATTRIBUTED_EXPLANATION,
        claim_text="a real quote the source document offers as context",
        source_document_id="DOC-1", publicly_available_at=utc(2025, 6, 1), company_id="C", security_id="S",
    )


def _research_question(
    source_artifact_ids=("TW-1",), affected_thesis_version_id="TV-1",
    related_alternative_hypothesis_id=None, related_expected_event_id=None,
) -> ResearchQuestion:
    return ResearchQuestion(
        company_id="C", security_id="S", source_type=ResearchQuestionSourceType.UNADDRESSED_ALTERNATIVE_HYPOTHESIS,
        question="What determines relevance here?", why_it_matters="It affects thesis validity.",
        evidence_needed="A clearer causal link.", affected_thesis_version_id=affected_thesis_version_id,
        related_alternative_hypothesis_id=related_alternative_hypothesis_id, related_expected_event_id=related_expected_event_id,
        source_artifact_ids=source_artifact_ids, linked_decision_ids=(), linked_decision_thesis_context_ids=(),
        is_open=True, first_detected_at=utc(2025, 6, 1), most_recent_change_at=utc(2025, 6, 1),
    )


def _open_research_item(candidate="metric X") -> OpenResearchItem:
    return OpenResearchItem(
        company_id="C", security_id="S", candidate=candidate, next_question="Why did this change?",
        why_question_matters="It bears on the thesis.", evidence_needed="Management commentary.",
        research_cost="LOW", decision_impact="Could change the thesis.",
    )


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


class EnrichmentTests(unittest.TestCase):
    """Filtering (BenchmarkAComparison) and enrichment
    (ChangeCandidateEnrichment) are a real, separate distinction:
    identical candidate visibility does NOT imply the downstream engine
    added nothing. Each test here fixes visibility (the candidate is
    always in surfaced_by_both_ids) and varies only what accompanies
    it."""

    def setUp(self) -> None:
        self._base = build_corpus()[2][1]

    def _run_result_with_item(self, item: DailyAttentionItem):
        return _with_change_discovery_and_brief(
            self._base, change_discovery_outcomes=(_promoted_outcome("CAND-1"),),
            brief=dataclasses.replace(_empty_brief(), unresolved_trigger_items=(item,)),
        )

    def test_gains_thesis_linkage_while_remaining_both(self) -> None:
        run_result = self._run_result_with_item(_attention_item(
            ThesisWatchSignalType.CHANGE_CANDIDATE, "CAND-1", affected_thesis_version_ids=("TV-1", "TV-2"),
        ))
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertIn("CAND-1", cmp.surfaced_by_both_ids)
        enrichment = change_candidate_enrichment(run_result, "CAND-1")
        self.assertEqual(enrichment.affected_thesis_version_ids, ("TV-1", "TV-2"))

    def test_gains_decision_linkage(self) -> None:
        run_result = self._run_result_with_item(_attention_item(
            ThesisWatchSignalType.CHANGE_CANDIDATE, "CAND-1", linked_decision_ids=("DEC-1",),
        ))
        enrichment = change_candidate_enrichment(run_result, "CAND-1")
        self.assertEqual(enrichment.linked_decision_ids, ("DEC-1",))

    def test_gains_linked_context(self) -> None:
        run_result = self._run_result_with_item(_attention_item(
            ThesisWatchSignalType.CHANGE_CANDIDATE, "CAND-1", linked_context=(_rendered_context_claim("CLAIM-1"),),
        ))
        enrichment = change_candidate_enrichment(run_result, "CAND-1")
        self.assertEqual(enrichment.linked_context_claim_ids, ("CLAIM-1",))
        # The real claim TEXT is never copied into the enrichment record.
        for f in dataclasses.fields(enrichment):
            self.assertNotIn("claim_text", f.name)
            self.assertNotIn("_text", f.name)

    def test_gains_alternative_hypothesis_linkage(self) -> None:
        run_result = self._run_result_with_item(_attention_item(
            ThesisWatchSignalType.CHANGE_CANDIDATE, "CAND-1", linked_alternative_hypothesis_ids=("HYP-1",),
        ))
        enrichment = change_candidate_enrichment(run_result, "CAND-1")
        self.assertEqual(enrichment.linked_alternative_hypothesis_ids, ("HYP-1",))

    def test_gains_a_next_step(self) -> None:
        with_step = self._run_result_with_item(_attention_item(ThesisWatchSignalType.CHANGE_CANDIDATE, "CAND-1", next_step="review this"))
        without_step = self._run_result_with_item(_attention_item(
            ThesisWatchSignalType.CHANGE_CANDIDATE, "CAND-1", severity=AttentionSeverity.SUPERSEDED, next_step=None,
        ))
        self.assertTrue(change_candidate_enrichment(with_step, "CAND-1").has_next_step)
        self.assertFalse(change_candidate_enrichment(without_step, "CAND-1").has_next_step)

    def test_enrichment_never_scores_or_judges(self) -> None:
        field_names = {f.name for f in dataclasses.fields(ChangeCandidateEnrichment)}
        for forbidden in ("score", "rank", "good", "useful", "quality", "value"):
            self.assertFalse(any(forbidden in name for name in field_names), f"found a {forbidden!r}-like field: {field_names}")


class ResearchOutputTests(unittest.TestCase):
    """Research outputs are reported at the case level, never
    force-matched to a ChangeCandidate id -- ResearchQuestion has no
    signal_id, and OpenResearchItem has no id field at all."""

    def setUp(self) -> None:
        self._base = build_corpus()[2][1]

    def test_derived_research_questions_are_represented_separately(self) -> None:
        brief = dataclasses.replace(_empty_brief(), derived_research_questions=(_research_question(source_artifact_ids=("TW-1",)),))
        run_result = _with_change_discovery_and_brief(self._base, change_discovery_outcomes=(), brief=brief)
        outputs = case_research_outputs(run_result)
        self.assertEqual(len(outputs.derived_research_question_identities), 1)
        self.assertEqual(
            outputs.derived_research_question_identities[0],
            ("C", "S", "UNADDRESSED_ALTERNATIVE_HYPOTHESIS", "TV-1", None, None, ("TW-1",)),
        )
        # Not force-matched to any candidate id -- the comparison's own ids are untouched.
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertEqual(cmp.benchmark_a_candidate_ids, ())

    def test_two_structurally_distinct_questions_are_not_collapsed_onto_one_signature(self) -> None:
        # Same company/security/source_type/source_artifact_ids (both empty) --
        # differ ONLY by which alternative hypothesis they're about. Confirmed
        # reachable in real research_queue() construction (distinct
        # related_alternative_hypothesis_id values, no assessment_id in either).
        q1 = _research_question(source_artifact_ids=(), related_alternative_hypothesis_id="HYP-1")
        q2 = _research_question(source_artifact_ids=(), related_alternative_hypothesis_id="HYP-2")
        brief = dataclasses.replace(_empty_brief(), derived_research_questions=(q1, q2))
        run_result = _with_change_discovery_and_brief(self._base, change_discovery_outcomes=(), brief=brief)
        outputs = case_research_outputs(run_result)
        self.assertEqual(len(outputs.derived_research_question_identities), 2)
        self.assertEqual(len(set(outputs.derived_research_question_identities)), 2)  # genuinely distinct, not deduplicated away

    def test_sorting_does_not_crash_when_optional_identity_fields_are_none(self) -> None:
        # A prior version of this function crashed here: Python 3 cannot compare
        # None to str, and three of the seven identity fields are Optional[str].
        q1 = _research_question(source_artifact_ids=(), related_alternative_hypothesis_id="HYP-1")
        q2 = _research_question(source_artifact_ids=(), related_alternative_hypothesis_id=None)
        q3 = _research_question(source_artifact_ids=(), affected_thesis_version_id=None, related_expected_event_id="EVT-1")
        brief = dataclasses.replace(_empty_brief(), derived_research_questions=(q1, q2, q3))
        run_result = _with_change_discovery_and_brief(self._base, change_discovery_outcomes=(), brief=brief)
        outputs = case_research_outputs(run_result)  # must not raise
        self.assertEqual(len(outputs.derived_research_question_identities), 3)

    def test_open_research_items_are_represented_separately(self) -> None:
        brief = dataclasses.replace(_empty_brief(), open_research_items=(_open_research_item("metric X"),))
        run_result = _with_change_discovery_and_brief(self._base, change_discovery_outcomes=(), brief=brief)
        outputs = case_research_outputs(run_result)
        self.assertEqual(outputs.open_research_item_identities, (("C", "S", "metric X"),))

    def test_case_research_outputs_has_no_stable_id_invented(self) -> None:
        # CaseResearchOutputs' own identity tuples are built entirely from
        # fields that already exist on ResearchQuestion/OpenResearchItem --
        # neither upstream dataclass has a single-object identity field
        # (e.g. "question_id"/"item_id"/"research_question_id") of its own;
        # company_id/security_id are foreign-key-style fields, not that.
        rq_fields = {f.name for f in dataclasses.fields(ResearchQuestion)}
        self.assertNotIn("question_id", rq_fields)
        self.assertNotIn("research_question_id", rq_fields)
        ori_fields = {f.name for f in dataclasses.fields(OpenResearchItem)}
        self.assertNotIn("item_id", ori_fields)
        self.assertNotIn("open_research_item_id", ori_fields)


class ExpectedEventRemainsFullEngineOnlyTests(unittest.TestCase):
    def test_expected_event_signal_is_not_converted_into_benchmark_a(self) -> None:
        base = build_corpus()[2][1]
        brief = dataclasses.replace(_empty_brief(), unresolved_trigger_items=(_attention_item(ThesisWatchSignalType.EXPECTED_EVENT, "EVT-1"),))
        run_result = _with_change_discovery_and_brief(base, change_discovery_outcomes=(), brief=brief)
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertEqual(cmp.benchmark_a_candidate_ids, ())
        self.assertEqual(cmp.full_engine_only_signal_ids, ("EVT-1",))
        self.assertEqual(cmp.surfaced_by_both_ids, ())


class ExistingComparisonUnchangedTests(unittest.TestCase):
    """BenchmarkAComparison's own signal-filtering behavior, locked in by
    the Slice 2 tests above, must be byte-for-byte unaffected by adding
    the enrichment layer alongside it."""

    def test_benchmark_a_comparison_fields_are_unchanged(self) -> None:
        field_names = tuple(f.name for f in dataclasses.fields(BenchmarkAComparison))
        self.assertEqual(
            field_names,
            ("case_id", "partition", "benchmark_a_candidate_ids", "surfaced_by_both_ids", "benchmark_a_only_ids", "full_engine_only_signal_ids"),
        )

    def test_all_13_cases_still_run_and_produce_the_same_filtering_result(self) -> None:
        results = [r for _, r in build_corpus()] + [r for _, r in build_bridge_variant_cases()]
        comparisons = compare_benchmark_a_across_cases(results)
        self.assertEqual(sum(len(c.benchmark_a_only_ids) for c in comparisons), 0)
        self.assertEqual(sum(len(c.full_engine_only_signal_ids) for c in comparisons), 0)
        self.assertEqual(len([c for c in comparisons if c.neither_surfaced_anything]), 8)


class PartitionAndPitStillHoldTests(unittest.TestCase):
    def test_all_13_cases_remain_development(self) -> None:
        cases = [c for c, _ in build_corpus()] + [c for c, _ in build_bridge_variant_cases()]
        self.assertEqual(len(cases), 13)
        self.assertTrue(all(c.partition is EvaluationPartition.DEVELOPMENT for c in cases))

    def test_enrichment_and_research_output_functions_take_only_already_produced_run_result(self) -> None:
        params = list(inspect.signature(change_candidate_enrichment).parameters)
        self.assertEqual(params, ["run_result", "candidate_id"])
        params = list(inspect.signature(case_research_outputs).parameters)
        self.assertEqual(params, ["run_result"])

    def test_pit_replay_still_holds_for_the_underlying_comparison(self) -> None:
        before = _real_merck_run_result(utc(2025, 1, 20))
        after = _real_merck_run_result(utc(2026, 3, 1))
        self.assertEqual(benchmark_a_promoted_candidate_ids(before), ())
        self.assertNotEqual(benchmark_a_promoted_candidate_ids(after), ())
