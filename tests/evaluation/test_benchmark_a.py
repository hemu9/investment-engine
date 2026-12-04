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
    ThesisProvenance,
    BenchmarkAComparison,
    CaseEvidenceProvenance,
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
from investment_engine.forecasts import EventResolutionStatus
from investment_engine.orchestration.daily_engine import (
    ChangeDiscoveryOutcome,
    ChangeDiscoveryRequest,
    ExpectedEventResolutionOutcomeRecord,
    ExpectedEventResolutionRequest,
    RequestOutcomeStatus,
)
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis_watch.attention_queue import AttentionQueueItem, AttentionSeverity
from investment_engine.thesis_watch.daily_brief import ContextClaimRelationship, DailyAttentionBrief, DailyAttentionItem, OpenResearchItem, RenderedContextClaim
from investment_engine.thesis_watch.evaluation import ThesisWatchSignalType
from investment_engine.thesis_watch.research_queue import ResearchQuestion, ResearchQuestionSourceType

from tests.evaluation.corpus_cases import TEN_PERCENT_TEST_MATERIALITY_RULE, build_corpus
from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases
from tests.orchestration.fixtures import (
    add_definition,
    build_grounded_thesis_version,
    seed_synthetic_xbrl_annual_revenue,
    new_daily_engine_bundle,
    repos_from_bundle,
    utc,
)
from tests.orchestration.test_daily_input_acquisition import FakeXbrlFetcher
from tests.point_in_time.test_market_data import REAL_ACCEPTED_AT, REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE
from tests.categories import requires_corpus_v1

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
    # Annual-period RFC stage 1: the synthetic FY2024 baseline is written through the
    # XBRL producer, so both periods carry verified period identity (Change Discovery
    # never compares a governed XBRL period with a hand-seeded, non-governed one).
    seed_synthetic_xbrl_annual_revenue(
        bundle, company_id="MERCK-PIT", cik=_MERCK_CIK, start="2024-01-01", end="2024-12-31", value=55000000000,
        accn="0000000000-25-000001", accepted_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
    )
    fetcher = FakeXbrlFetcher(
        concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
        filing_accepted_at=REAL_ACCEPTED_AT,
    )
    case = HistoricalEvaluationCase(
        case_id=f"CASE-MERCK-PIT-{evaluation_date.date()}", company_id="MERCK-PIT", security_id="MRK-PIT",
        evaluation_date=evaluation_date, methodology_version="methodology_v2.4",
        thesis_version_id="TV-MERCK-PIT", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT, thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
    )
    return run_historical_case(
        case, repos=repos_from_bundle(bundle), recorded_at=case.evaluation_date,
        company_ciks={"MERCK-PIT": _MERCK_CIK}, metric_id_to_change_family={"REVENUE": ChangeFamily.DEMAND},
        fetcher=fetcher, materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
    )


def _promoted_outcome(candidate_id: str) -> ChangeDiscoveryOutcome:
    return ChangeDiscoveryOutcome(
        request=ChangeDiscoveryRequest(company_id="C", security_id="S", metric_id="REVENUE", change_family=ChangeFamily.DEMAND),
        outcome=RequestOutcomeStatus.CREATED, candidate_id=candidate_id, candidate_status=CandidateStatus.PROMOTED,
        thesis_watch_evaluation_ids=(), failure_category=None, failure_message=None,
    )


def _expected_event_resolution_outcome(
    resolution_id: str, outcome: RequestOutcomeStatus = RequestOutcomeStatus.CREATED, *, thesis_watch_evaluation_ids=None,
) -> ExpectedEventResolutionOutcomeRecord:
    """An outcome THIS run's own expected-event-resolution stage reports
    for `resolution_id`. Mirrors the real pipeline's signal identity
    (`ThesisWatchResolutionIntegration.evaluate_resolution`): the resolved
    event -- the signal -- is `f"{resolution_id}-EVENT"`, and by default the
    outcome reports that signal's own evaluation, matching
    `_attention_item(EXPECTED_EVENT, f"{resolution_id}-EVENT")`. CREATED
    (the default) makes that signal attributable to this run; REUSED -- an
    already-recorded resolution re-submitted, re-reporting an earlier run's
    evaluation -- never does (audit F1). `thesis_watch_evaluation_ids`
    overrides the reported evaluations, e.g. to model an outcome that
    re-reports an older signal's evaluation."""
    signal_id = f"{resolution_id}-EVENT"
    return ExpectedEventResolutionOutcomeRecord(
        request=ExpectedEventResolutionRequest(
            resolution_id=resolution_id, expected_event_id=f"EVT-FOR-{resolution_id}", result=EventResolutionStatus.OCCURRED,
            rationale="test fixture resolution", company_id="C", security_id="S",
        ),
        outcome=outcome, resolution_id=resolution_id, effective_status=None,
        thesis_watch_evaluation_ids=thesis_watch_evaluation_ids if thesis_watch_evaluation_ids is not None else (f"{signal_id}-TW",),
        failure_category=None, failure_message=None,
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


def _with_change_discovery_and_brief(base_run_result, *, change_discovery_outcomes, brief, expected_event_resolution_outcomes=()):
    """Takes a real `HistoricalCaseRunResult` from the corpus (already
    valid, already carrying a real `input_bundle`) and surgically
    replaces only the fields Benchmark A/the comparison actually read --
    avoids needing to hand-construct a `DailyEngineInputBundle` from
    scratch for pure comparison-logic tests that have nothing to do with
    acquisition. `expected_event_resolution_outcomes` is what makes an
    EXPECTED_EVENT brief item attributable to THIS run (audit H2); left
    empty, such an item is earlier state carried forward."""
    new_run_result = dataclasses.replace(
        base_run_result.run_result, change_discovery_outcomes=change_discovery_outcomes, daily_attention_brief=brief,
        expected_event_resolution_outcomes=expected_event_resolution_outcomes,
    )
    return dataclasses.replace(base_run_result, run_result=new_run_result)


@requires_corpus_v1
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


@requires_corpus_v1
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
                    _attention_item(ThesisWatchSignalType.EXPECTED_EVENT, "RES-ENGINE-ONLY-EVENT"),
                    _attention_item(ThesisWatchSignalType.CHANGE_CANDIDATE, "CAND-FROM-AN-EARLIER-RUN"),
                ),
            ),
            expected_event_resolution_outcomes=(_expected_event_resolution_outcome("RES-ENGINE-ONLY"),),
        )
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertEqual(cmp.surfaced_by_both_ids, ("CAND-BOTH",))
        self.assertEqual(cmp.benchmark_a_only_ids, ("CAND-A-ONLY",))
        self.assertEqual(cmp.full_engine_only_signal_ids, ("RES-ENGINE-ONLY-EVENT",))
        self.assertEqual(cmp.carried_forward_signal_ids, ("CAND-FROM-AN-EARLIER-RUN",))
        self.assertFalse(cmp.neither_surfaced_anything)

    def test_brief_signal_not_attributable_to_this_run_is_carried_forward_not_full_engine_only(self) -> None:
        # Audit H2: a CHANGE_CANDIDATE item this run's own Change Discovery
        # stage did not produce, and an EXPECTED_EVENT item no outcome of
        # this run reports, are both earlier state -- reported, never
        # credited to the full engine as this run's own signal.
        run_result = _with_change_discovery_and_brief(
            self._base,
            change_discovery_outcomes=(),
            brief=dataclasses.replace(
                _empty_brief(),
                unresolved_trigger_items=(
                    _attention_item(ThesisWatchSignalType.CHANGE_CANDIDATE, "CAND-OLD"),
                    _attention_item(ThesisWatchSignalType.EXPECTED_EVENT, "EVT-OLD"),
                ),
            ),
        )
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertEqual(cmp.full_engine_only_signal_ids, ())
        self.assertEqual(cmp.surfaced_by_both_ids, ())
        self.assertEqual(cmp.carried_forward_signal_ids, ("CAND-OLD", "EVT-OLD"))
        # The brief was not empty, so this is never reported as "nothing surfaced".
        self.assertFalse(cmp.neither_surfaced_anything)

    def test_an_evaluation_reported_only_by_a_reused_outcome_confers_no_current_run_credit(self) -> None:
        # Audit F1: a REUSED outcome re-reports an evaluation an earlier run
        # produced -- its signal is carried forward, never this run's own.
        run_result = _with_change_discovery_and_brief(
            self._base,
            change_discovery_outcomes=(),
            brief=dataclasses.replace(
                _empty_brief(),
                unresolved_trigger_items=(
                    _attention_item(ThesisWatchSignalType.EXPECTED_EVENT, "RES-REUSED-EVENT"),
                    _attention_item(ThesisWatchSignalType.EXPECTED_EVENT, "RES-CREATED-EVENT"),
                ),
            ),
            expected_event_resolution_outcomes=(
                _expected_event_resolution_outcome("RES-REUSED", outcome=RequestOutcomeStatus.REUSED),
                _expected_event_resolution_outcome("RES-CREATED"),
            ),
        )
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertEqual(cmp.full_engine_only_signal_ids, ("RES-CREATED-EVENT",))
        self.assertEqual(cmp.carried_forward_signal_ids, ("RES-REUSED-EVENT",))

    def test_a_created_outcome_re_reporting_an_older_signals_evaluation_confers_no_credit_on_it(self) -> None:
        # Audit F1: a CREATED resolution that is not (yet) the effective head
        # where it is evaluated re-reports the OLDER resolution's evaluation.
        # Only the CREATED resolution's own signal could ever be this run's.
        run_result = _with_change_discovery_and_brief(
            self._base,
            change_discovery_outcomes=(),
            brief=dataclasses.replace(
                _empty_brief(), unresolved_trigger_items=(_attention_item(ThesisWatchSignalType.EXPECTED_EVENT, "RES-OLD-EVENT"),),
            ),
            expected_event_resolution_outcomes=(
                _expected_event_resolution_outcome("RES-NEW", thesis_watch_evaluation_ids=("RES-OLD-EVENT-TW",)),
            ),
        )
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertEqual(cmp.full_engine_only_signal_ids, ())
        self.assertEqual(cmp.carried_forward_signal_ids, ("RES-OLD-EVENT",))

    def test_carried_forward_overlapping_this_runs_ids_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            BenchmarkAComparison(
                case_id="C", partition=EvaluationPartition.DEVELOPMENT,
                benchmark_a_candidate_ids=("X",), surfaced_by_both_ids=("X",), benchmark_a_only_ids=(),
                full_engine_only_signal_ids=(), carried_forward_signal_ids=("X",),
                evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED, materiality_rule=None,
            )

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


class SameTemporalUnitTests(unittest.TestCase):
    """Audit H2 regression, end to end through the real pipeline: Benchmark
    A (this run's own promotions) and the full engine must be compared
    over the SAME run. The brief is a current-state derivation, so an
    earlier run's unresolved promotion legitimately stays in every later
    brief for the same company -- it must be reported as carried forward,
    never credited to the full engine as a later run's own signal."""

    _REQUEST = ChangeDiscoveryRequest(company_id="CO-1", security_id="SEC-1", metric_id="REVENUE", change_family=ChangeFamily.DEMAND)

    @staticmethod
    def _bundle():
        from tests.orchestration.fixtures import seed_two_quarters

        bundle = new_daily_engine_bundle()
        thesis, _ = build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="CO-1", security_id="SEC-1",
        )
        seed_two_quarters(
            bundle, metric_id="REVENUE", company_id="CO-1", q1_value=100.0, q2_value=150.0,
            q1_at=utc(2025, 2, 1), q2_at=utc(2025, 5, 1),
        )
        return bundle, thesis

    @staticmethod
    def _case(case_id, evaluation_date):
        return HistoricalEvaluationCase(
            case_id=case_id, company_id="CO-1", security_id="SEC-1", evaluation_date=evaluation_date,
            methodology_version="methodology_v2.4", thesis_version_id="TV-1", human_decision_id=None,
            partition=EvaluationPartition.DEVELOPMENT, thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
            evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        )

    def _run_t1(self, bundle):
        return run_historical_case(
            self._case("T1", utc(2025, 5, 2)), repos=repos_from_bundle(bundle), recorded_at=utc(2025, 5, 2),
            additional_change_discovery_requests=(self._REQUEST,), materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
        )

    def test_an_earlier_runs_unresolved_promotion_is_never_full_engine_only_on_a_later_no_op_run(self) -> None:
        bundle, _ = self._bundle()
        t1 = compare_benchmark_a_to_full_engine(self._run_t1(bundle))
        self.assertEqual(t1.benchmark_a_candidate_ids, ("T1-1",))
        self.assertEqual(t1.surfaced_by_both_ids, ("T1-1",))

        # T2: same company, nothing new at all.
        t2_result = run_historical_case(self._case("T2", utc(2025, 6, 1)), repos=repos_from_bundle(bundle), recorded_at=utc(2025, 6, 1))
        # The engine's own state is untouched -- T1-1 genuinely remains in T2's cumulative brief ...
        t2_brief = t2_result.run_result.daily_attention_brief
        self.assertIn("T1-1", {i.queue_item.signal_id for i in t2_brief.unresolved_trigger_items})
        # ... but it is NOT a T2 full-engine signal (pre-fix: full_engine_only_signal_ids == ("T1-1",)).
        t2 = compare_benchmark_a_to_full_engine(t2_result)
        self.assertEqual(t2.benchmark_a_candidate_ids, ())
        self.assertNotIn("T1-1", t2.full_engine_only_signal_ids)
        self.assertNotIn("T1-1", t2.surfaced_by_both_ids)
        self.assertEqual(t2.full_engine_only_signal_ids, ())
        # It stays explicitly visible as carried-forward state, never silently dropped.
        self.assertEqual(t1.carried_forward_signal_ids, ())
        self.assertEqual(t2.carried_forward_signal_ids, ("T1-1",))
        self.assertFalse(t2.neither_surfaced_anything)  # the brief is not empty -- nothing hidden

    def test_a_later_run_re_promoting_the_same_change_compares_only_its_own_candidate(self) -> None:
        bundle, _ = self._bundle()
        self._run_t1(bundle)
        t2 = compare_benchmark_a_to_full_engine(run_historical_case(
            self._case("T2", utc(2025, 6, 1)), repos=repos_from_bundle(bundle), recorded_at=utc(2025, 6, 1),
            additional_change_discovery_requests=(self._REQUEST,), materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
        ))
        self.assertEqual(t2.benchmark_a_candidate_ids, ("T2-1",))
        self.assertEqual(t2.surfaced_by_both_ids, ("T2-1",))
        self.assertEqual(t2.full_engine_only_signal_ids, ())
        self.assertEqual(t2.carried_forward_signal_ids, ("T1-1",))

    def test_a_later_runs_own_expected_event_signal_is_still_full_engine_only(self) -> None:
        import tests.thesis_watch.attention_queue_fixtures as fx
        from tests.orchestration.fixtures import add_fact_claim

        bundle, thesis = self._bundle()
        fx.make_expected_event(
            bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, company_id="CO-1", security_id="SEC-1",
            as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1),
        )
        add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5), company_id="CO-1", security_id="SEC-1")
        self._run_t1(bundle)
        t2 = compare_benchmark_a_to_full_engine(run_historical_case(
            self._case("T2", utc(2025, 6, 6)), repos=repos_from_bundle(bundle), recorded_at=utc(2025, 6, 6),
            expected_event_resolution_requests=(ExpectedEventResolutionRequest(
                resolution_id="RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
                rationale="Confirmed.", company_id="CO-1", security_id="SEC-1", evidence_claim_ids=("CLAIM-1",),
            ),),
        ))
        # The full engine's own, genuinely-new T2 signal is still credited to it ...
        self.assertEqual(t2.full_engine_only_signal_ids, ("RES-1-EVENT",))
        # ... while T1's promotion stays carried forward, never re-credited.
        self.assertEqual(t2.carried_forward_signal_ids, ("T1-1",))
        self.assertEqual(t2.benchmark_a_candidate_ids, ())

    def _expected_event_bundle(self):
        import tests.thesis_watch.attention_queue_fixtures as fx
        from tests.orchestration.fixtures import add_fact_claim

        bundle, thesis = self._bundle()
        fx.make_expected_event(
            bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, company_id="CO-1", security_id="SEC-1",
            as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1),
        )
        add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5), company_id="CO-1", security_id="SEC-1")
        add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denied.", publicly_available_at=utc(2025, 6, 20), company_id="CO-1", security_id="SEC-1")
        return bundle

    @staticmethod
    def _resolution_request(resolution_id, *, result=EventResolutionStatus.OCCURRED, claim_id="CLAIM-1", supersedes=()):
        return ExpectedEventResolutionRequest(
            resolution_id=resolution_id, expected_event_id="EVT-1", result=result, rationale="Reviewed.",
            company_id="CO-1", security_id="SEC-1", evidence_claim_ids=(claim_id,), supersedes_resolution_ids=supersedes,
        )

    def _run(self, bundle, case_id, evaluation_date, *requests):
        return run_historical_case(
            self._case(case_id, evaluation_date), repos=repos_from_bundle(bundle), recorded_at=evaluation_date,
            expected_event_resolution_requests=tuple(requests),
        )

    def test_a_later_run_re_submitting_an_already_recorded_resolution_gets_no_new_credit(self) -> None:
        # Audit F1 regression, end to end: T1 creates RES-1 and surfaces RES-1-EVENT;
        # T2 re-submits the identical request (a documented, legitimate retry).
        bundle = self._expected_event_bundle()
        t1_result = self._run(bundle, "T1", utc(2025, 6, 6), self._resolution_request("RES-1"))
        t1 = compare_benchmark_a_to_full_engine(t1_result)
        self.assertEqual(t1.full_engine_only_signal_ids, ("RES-1-EVENT",))  # T1's own CREATED output

        t2_result = self._run(bundle, "T2", utc(2025, 7, 1), self._resolution_request("RES-1"))
        (outcome,) = t2_result.run_result.expected_event_resolution_outcomes
        self.assertIs(outcome.outcome, RequestOutcomeStatus.REUSED)
        # The trap: the REUSED outcome re-reports T1's own evaluation id.
        self.assertEqual(outcome.thesis_watch_evaluation_ids, t1_result.run_result.thesis_watch_evaluation_ids)
        t2 = compare_benchmark_a_to_full_engine(t2_result)
        # Pre-fix: full_engine_only_signal_ids == ("RES-1-EVENT",) -- T1's signal credited again.
        self.assertNotIn("RES-1-EVENT", t2.full_engine_only_signal_ids)
        self.assertEqual(t2.full_engine_only_signal_ids, ())
        # Still in the brief, and still explicitly visible -- never cleared or hidden.
        self.assertEqual(t2.carried_forward_signal_ids, ("RES-1-EVENT",))
        self.assertFalse(t2.neither_surfaced_anything)

    def test_a_genuinely_new_superseding_resolution_in_a_later_run_is_that_runs_own_output(self) -> None:
        bundle = self._expected_event_bundle()
        self._run(bundle, "T1", utc(2025, 6, 6), self._resolution_request("RES-1"))
        t2_result = self._run(
            bundle, "T2", utc(2025, 7, 1),
            self._resolution_request("RES-2", result=EventResolutionStatus.FAILED_TO_OCCUR, claim_id="CLAIM-2", supersedes=("RES-1",)),
        )
        (outcome,) = t2_result.run_result.expected_event_resolution_outcomes
        self.assertIs(outcome.outcome, RequestOutcomeStatus.CREATED)
        t2 = compare_benchmark_a_to_full_engine(t2_result)
        self.assertEqual(t2.full_engine_only_signal_ids, ("RES-2-EVENT",))
        self.assertEqual(t2.carried_forward_signal_ids, ("RES-1-EVENT",))

    def test_a_created_resolution_not_yet_effective_never_re_credits_the_older_signal(self) -> None:
        # Audit F1, the CREATED variant: under OPERATIONAL_REPLAY with a
        # recorded_at later than the run's as_of, T2's newly CREATED RES-2 is not
        # yet visible where it is evaluated, so the effective head is still T1's
        # RES-1 -- and the CREATED outcome re-reports T1's own evaluation.
        bundle = self._expected_event_bundle()
        self._run(bundle, "T1", utc(2025, 6, 6), self._resolution_request("RES-1"))
        t2_result = run_historical_case(
            self._case("T2", utc(2025, 7, 1)), repos=repos_from_bundle(bundle), recorded_at=utc(2025, 7, 10),
            mode=AsOfMode.OPERATIONAL_REPLAY,
            expected_event_resolution_requests=(self._resolution_request(
                "RES-2", result=EventResolutionStatus.FAILED_TO_OCCUR, claim_id="CLAIM-2", supersedes=("RES-1",),
            ),),
        )
        (outcome,) = t2_result.run_result.expected_event_resolution_outcomes
        self.assertIs(outcome.outcome, RequestOutcomeStatus.CREATED)
        self.assertEqual(outcome.thesis_watch_evaluation_ids, ("RES-1-EVENT-TW-TV-1",))  # T1's, re-reported
        t2 = compare_benchmark_a_to_full_engine(t2_result)
        self.assertEqual(t2.full_engine_only_signal_ids, ())
        self.assertEqual(t2.carried_forward_signal_ids, ("RES-1-EVENT",))


@requires_corpus_v1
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
            {
                "case_id", "partition", "benchmark_a_candidate_ids", "surfaced_by_both_ids", "benchmark_a_only_ids",
                "full_engine_only_signal_ids", "carried_forward_signal_ids", "evidence_provenance", "materiality_rule",
            },
        )


@requires_corpus_v1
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

        # Audit M3: HON-BRIDGE and DOW-PRICING-BRIDGE no longer promote -- each compared
        # a typed document-derived figure against a seeded synthetic baseline that never
        # stated a unit or comparison basis, a comparison Change Discovery now refuses.
        non_empty_cases = {case_id for case_id, n in both_counts.items() if n > 0}
        self.assertEqual(
            non_empty_cases,
            {"CASE-MERCK-SUCCESS", "CASE-DOW-NARRATIVE-NUANCE", "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"},
        )
        neither_cases = {c.case_id for c in comparisons if c.neither_surfaced_anything}
        self.assertEqual(len(neither_cases), 10)


@requires_corpus_v1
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


@requires_corpus_v1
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


@requires_corpus_v1
class ExpectedEventRemainsFullEngineOnlyTests(unittest.TestCase):
    def test_expected_event_signal_is_not_converted_into_benchmark_a(self) -> None:
        base = build_corpus()[2][1]
        brief = dataclasses.replace(_empty_brief(), unresolved_trigger_items=(_attention_item(ThesisWatchSignalType.EXPECTED_EVENT, "RES-1-EVENT"),))
        run_result = _with_change_discovery_and_brief(
            base, change_discovery_outcomes=(), brief=brief,
            expected_event_resolution_outcomes=(_expected_event_resolution_outcome("RES-1"),),
        )
        cmp = compare_benchmark_a_to_full_engine(run_result)
        self.assertEqual(cmp.benchmark_a_candidate_ids, ())
        self.assertEqual(cmp.full_engine_only_signal_ids, ("RES-1-EVENT",))
        self.assertEqual(cmp.surfaced_by_both_ids, ())
        self.assertEqual(cmp.carried_forward_signal_ids, ())


class ExistingComparisonUnchangedTests(unittest.TestCase):
    """BenchmarkAComparison's own signal-filtering behavior, locked in by
    the Slice 2 tests above, must be byte-for-byte unaffected by adding
    the enrichment layer alongside it."""

    def test_benchmark_a_comparison_fields_are_unchanged(self) -> None:
        # Extended deliberately by the audit H2 (carried_forward_signal_ids), H3
        # (evidence_provenance) and M3 (materiality_rule) corrections -- every
        # pre-existing field keeps its name and position.
        field_names = tuple(f.name for f in dataclasses.fields(BenchmarkAComparison))
        self.assertEqual(
            field_names,
            (
                "case_id", "partition", "benchmark_a_candidate_ids", "surfaced_by_both_ids", "benchmark_a_only_ids",
                "full_engine_only_signal_ids", "carried_forward_signal_ids", "evidence_provenance", "materiality_rule",
            ),
        )

    @requires_corpus_v1
    def test_all_13_cases_still_run_and_produce_the_same_filtering_result(self) -> None:
        results = [r for _, r in build_corpus()] + [r for _, r in build_bridge_variant_cases()]
        comparisons = compare_benchmark_a_across_cases(results)
        self.assertEqual(sum(len(c.benchmark_a_only_ids) for c in comparisons), 0)
        self.assertEqual(sum(len(c.full_engine_only_signal_ids) for c in comparisons), 0)
        self.assertEqual(len([c for c in comparisons if c.neither_surfaced_anything]), 10)  # 8 before audit M3


class EvidenceProvenanceSurvivesTests(unittest.TestCase):
    """Audit H3: whether a comparison rests on synthetic/fixture-authored
    inputs must survive onto Benchmark A's own output -- read off the
    case, never defaulted."""

    @requires_corpus_v1
    def test_every_development_comparison_states_its_synthetic_or_fixture_derived_basis(self) -> None:
        results = [r for _, r in build_corpus()] + [r for _, r in build_bridge_variant_cases()]
        comparisons = compare_benchmark_a_across_cases(results)
        self.assertEqual(len(comparisons), 13)
        for comparison in comparisons:
            self.assertIs(comparison.evidence_provenance, CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED, comparison.case_id)
        # In particular, every case that promotes anything at all:
        promoting = {c.case_id for c in comparisons if c.benchmark_a_candidate_ids}
        self.assertEqual(
            promoting,
            {"CASE-MERCK-SUCCESS", "CASE-DOW-NARRATIVE-NUANCE", "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"},
        )

    @requires_corpus_v1
    def test_provenance_is_copied_from_the_case_not_defaulted(self) -> None:
        base = build_corpus()[2][1]
        genuine_case = dataclasses.replace(
            base.case, thesis_provenance=ThesisProvenance.GENUINE_HISTORICAL, evidence_provenance=CaseEvidenceProvenance.GENUINE_HISTORICAL,
        )
        genuine = compare_benchmark_a_to_full_engine(dataclasses.replace(base, case=genuine_case))
        synthetic = compare_benchmark_a_to_full_engine(base)
        self.assertIs(genuine.evidence_provenance, CaseEvidenceProvenance.GENUINE_HISTORICAL)
        self.assertIs(synthetic.evidence_provenance, CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED)

    @requires_corpus_v1
    def test_enrichment_and_research_outputs_carry_the_cases_provenance(self) -> None:
        # The remaining Benchmark A outputs never shed the label either.
        results = dict(build_bridge_variant_cases())
        run_result = next(r for c, r in results.items() if c.case_id == "CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2")
        comparison = compare_benchmark_a_to_full_engine(run_result)
        self.assertEqual(comparison.surfaced_by_both_ids, ("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2-1",))
        enrichment = change_candidate_enrichment(run_result, comparison.surfaced_by_both_ids[0])
        self.assertIs(enrichment.evidence_provenance, CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED)
        self.assertIs(case_research_outputs(run_result).evidence_provenance, CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED)

    def test_comparison_rejects_a_missing_or_non_enum_provenance(self) -> None:
        with self.assertRaises(ValueError):
            BenchmarkAComparison(
                case_id="C", partition=EvaluationPartition.DEVELOPMENT, benchmark_a_candidate_ids=(),
                surfaced_by_both_ids=(), benchmark_a_only_ids=(), full_engine_only_signal_ids=(),
                carried_forward_signal_ids=(), evidence_provenance=None, materiality_rule=None,
            )


class PartitionAndPitStillHoldTests(unittest.TestCase):
    @requires_corpus_v1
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
