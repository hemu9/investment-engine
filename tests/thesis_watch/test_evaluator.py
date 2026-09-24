"""Tests for the deterministic Thesis Watch evaluator
(`evaluate_change_candidate`/`evaluate_expected_event`/
`record_change_candidate_evaluation`/`record_expected_event_evaluation`),
Slice B, per docs/ENGINE_SPEC.md §46.1 and
docs/THESIS_WATCH_EVALUATION_DESIGN.md. No schema/repository tests here
-- see test_evaluation.py (Slice A).
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.change_discovery import CandidateStatus, ChangeFamily
from investment_engine.forecasts import EventResolutionStatus
from investment_engine.thesis_watch import (
    InMemoryThesisWatchEvaluationRepository,
    ThesisWatchOutcome,
    ThesisWatchReasonCode,
    ThesisWatchSignalType,
    evaluate_change_candidate,
    evaluate_expected_event,
    record_change_candidate_evaluation,
    record_expected_event_evaluation,
)
from tests.forecasts.fixtures import make_expected_event
from tests.thesis_watch.fixtures import (
    build_grounded_thesis_version,
    build_ungrounded_thesis_version,
    make_change_candidate,
    new_thesis_watch_bundle,
    utc,
)


def _evaluate_candidate(bundle, thesis, candidate):
    return evaluate_change_candidate(
        thesis, candidate, scenario_sets=bundle["scenario_sets"], causal_analyses=bundle["analyses"],
        change_candidates=bundle["change_candidates"],
    )


class ChangeCandidateEvaluatorTests(unittest.TestCase):
    def test_exact_metric_match_triggers(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(
            bundle, "TV-1", as_of=as_of, grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        )
        incoming = make_change_candidate(
            bundle, "CC-INCOMING", metric_id="ORDERS", change_family=ChangeFamily.MARGIN,
            evaluation_as_of=as_of + dt.timedelta(days=1),
        )
        result, reason = _evaluate_candidate(bundle, thesis, incoming)
        self.assertEqual(result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(reason, ThesisWatchReasonCode.METRIC_MATCH)

    def test_no_metric_match_but_grounding_family_match_triggers(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(
            bundle, "TV-1", as_of=as_of, grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        )
        incoming = make_change_candidate(
            bundle, "CC-INCOMING", metric_id="BACKLOG_UNITS", change_family=ChangeFamily.ORDERS,
            evaluation_as_of=as_of + dt.timedelta(days=1),
        )
        result, reason = _evaluate_candidate(bundle, thesis, incoming)
        self.assertEqual(result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(reason, ThesisWatchReasonCode.GROUNDING_FAMILY_MATCH)

    def test_metric_and_family_unrelated_does_not_trigger(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(
            bundle, "TV-1", as_of=as_of, grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        )
        incoming = make_change_candidate(
            bundle, "CC-INCOMING", metric_id="MARGIN_PCT", change_family=ChangeFamily.MARGIN,
            evaluation_as_of=as_of + dt.timedelta(days=1),
        )
        result, reason = _evaluate_candidate(bundle, thesis, incoming)
        self.assertEqual(result, ThesisWatchOutcome.NO_TRIGGER)
        self.assertEqual(reason, ThesisWatchReasonCode.NO_GROUNDING_OVERLAP)

    def test_unresolvable_grounding_is_unknown_relevance(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=as_of)
        incoming = make_change_candidate(bundle, "CC-INCOMING", evaluation_as_of=as_of + dt.timedelta(days=1))
        result, reason = _evaluate_candidate(bundle, thesis, incoming)
        self.assertEqual(result, ThesisWatchOutcome.UNKNOWN_RELEVANCE)
        self.assertEqual(reason, ThesisWatchReasonCode.GROUNDING_UNRESOLVABLE)

    def test_family_match_against_an_unrelated_candidate_elsewhere_does_not_leak_in(self) -> None:
        # A third, unrelated PROMOTED candidate elsewhere in the company shares
        # change_family with the incoming candidate but is NEVER the thesis's own
        # grounding -- it must have zero influence on the outcome (docs/ENGINE_SPEC.md
        # §46.1: change_family is checked only against the SPECIFIC grounding
        # candidate, never as a broad company-wide category shortcut).
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(
            bundle, "TV-1", as_of=as_of, grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        )
        make_change_candidate(
            bundle, "CC-UNRELATED-ELSEWHERE", metric_id="MARGIN_PCT", change_family=ChangeFamily.MARGIN,
            evaluation_as_of=as_of - dt.timedelta(days=10),
        )
        incoming = make_change_candidate(
            bundle, "CC-INCOMING", metric_id="MARGIN_PCT", change_family=ChangeFamily.MARGIN,
            evaluation_as_of=as_of + dt.timedelta(days=1),
        )
        result, reason = _evaluate_candidate(bundle, thesis, incoming)
        self.assertEqual(result, ThesisWatchOutcome.NO_TRIGGER)
        self.assertEqual(reason, ThesisWatchReasonCode.NO_GROUNDING_OVERLAP)

    def test_same_incoming_candidate_can_yield_different_results_against_different_theses(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis_matching, _ = build_grounded_thesis_version(
            bundle, "TV-MATCH", as_of=as_of, grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        )
        thesis_unrelated, _ = build_grounded_thesis_version(
            bundle, "TV-UNRELATED", as_of=as_of, grounding_metric_id="MARGIN_PCT", grounding_change_family=ChangeFamily.MARGIN,
        )
        incoming = make_change_candidate(
            bundle, "CC-INCOMING", metric_id="ORDERS", change_family=ChangeFamily.ORDERS,
            evaluation_as_of=as_of + dt.timedelta(days=1),
        )
        result_match, reason_match = _evaluate_candidate(bundle, thesis_matching, incoming)
        result_unrelated, reason_unrelated = _evaluate_candidate(bundle, thesis_unrelated, incoming)
        self.assertEqual((result_match, reason_match), (ThesisWatchOutcome.TRIGGER_REEVALUATION, ThesisWatchReasonCode.METRIC_MATCH))
        self.assertEqual((result_unrelated, reason_unrelated), (ThesisWatchOutcome.NO_TRIGGER, ThesisWatchReasonCode.NO_GROUNDING_OVERLAP))

    def test_non_promoted_candidate_is_rejected(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        pending = make_change_candidate(
            bundle, "CC-PENDING", status=CandidateStatus.PENDING, evaluation_as_of=as_of + dt.timedelta(days=1),
        )
        with self.assertRaises(ValueError):
            _evaluate_candidate(bundle, thesis, pending)

    def test_evaluator_does_not_mutate_thesis_or_dependencies(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        incoming = make_change_candidate(bundle, "CC-INCOMING", evaluation_as_of=as_of + dt.timedelta(days=1))
        before = (thesis.thesis_version_id, thesis.scenario_set_id, grounding.metric_id, grounding.change_family)
        _evaluate_candidate(bundle, thesis, incoming)
        after = (thesis.thesis_version_id, thesis.scenario_set_id, grounding.metric_id, grounding.change_family)
        self.assertEqual(before, after)


class ExpectedEventEvaluatorTests(unittest.TestCase):
    def test_matching_scenario_occurred_triggers(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        event = make_expected_event(
            bundle, "EVT-1", company_id=thesis.company_id, security_id=thesis.security_id,
            scenario_set_id=thesis.scenario_set_id, as_of=as_of, resolution_status=EventResolutionStatus.OCCURRED,
        )
        result, reason = evaluate_expected_event(thesis, event)
        self.assertEqual(result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(reason, ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED)

    def test_matching_scenario_delayed_triggers(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        event = make_expected_event(
            bundle, "EVT-1", company_id=thesis.company_id, security_id=thesis.security_id,
            scenario_set_id=thesis.scenario_set_id, as_of=as_of, resolution_status=EventResolutionStatus.DELAYED,
        )
        result, reason = evaluate_expected_event(thesis, event)
        self.assertEqual(result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(reason, ThesisWatchReasonCode.EXPECTED_EVENT_DELAYED)

    def test_matching_scenario_failed_to_occur_triggers(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        event = make_expected_event(
            bundle, "EVT-1", company_id=thesis.company_id, security_id=thesis.security_id,
            scenario_set_id=thesis.scenario_set_id, as_of=as_of, resolution_status=EventResolutionStatus.FAILED_TO_OCCUR,
        )
        result, reason = evaluate_expected_event(thesis, event)
        self.assertEqual(result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(reason, ThesisWatchReasonCode.EXPECTED_EVENT_FAILED_TO_OCCUR)

    def test_nonmatching_scenario_set_id_is_rejected_not_no_trigger(self) -> None:
        # docs/ENGINE_SPEC.md §46.1 / docs/THESIS_WATCH_EVALUATION_DESIGN.md fact 7:
        # a non-matching event is out of the evaluator's valid input domain entirely,
        # never a NO_TRIGGER verdict.
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        other_scenario_thesis, _ = build_grounded_thesis_version(bundle, "TV-OTHER", as_of=as_of)
        event = make_expected_event(
            bundle, "EVT-1", company_id=other_scenario_thesis.company_id, security_id=other_scenario_thesis.security_id,
            scenario_set_id=other_scenario_thesis.scenario_set_id, as_of=as_of,
            resolution_status=EventResolutionStatus.OCCURRED,
        )
        with self.assertRaises(ValueError):
            evaluate_expected_event(thesis, event)

    def test_unresolved_event_is_rejected_not_evaluated(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        event = make_expected_event(
            bundle, "EVT-1", company_id=thesis.company_id, security_id=thesis.security_id,
            scenario_set_id=thesis.scenario_set_id, as_of=as_of, resolution_status=EventResolutionStatus.UNKNOWN,
        )
        with self.assertRaises(ValueError):
            evaluate_expected_event(thesis, event)


class DeterminismTests(unittest.TestCase):
    def test_same_frozen_inputs_produce_the_same_result_and_reason(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        incoming = make_change_candidate(
            bundle, "CC-INCOMING", metric_id=grounding.metric_id, change_family=grounding.change_family,
            evaluation_as_of=as_of + dt.timedelta(days=1),
        )
        first = _evaluate_candidate(bundle, thesis, incoming)
        second = _evaluate_candidate(bundle, thesis, incoming)
        third = _evaluate_candidate(bundle, thesis, incoming)
        self.assertEqual(first, second)
        self.assertEqual(second, third)

    def test_evaluate_change_candidate_does_not_persist(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        incoming = make_change_candidate(bundle, "CC-INCOMING", evaluation_as_of=as_of + dt.timedelta(days=1))
        _evaluate_candidate(bundle, thesis, incoming)
        repo = InMemoryThesisWatchEvaluationRepository(
            thesis_versions=bundle["thesis_versions"], change_candidates=bundle["change_candidates"],
            expected_events=bundle["calendar"],
        )
        self.assertIsNone(repo.get("TWE-1"))

    def test_evaluate_expected_event_does_not_persist(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        event = make_expected_event(
            bundle, "EVT-1", company_id=thesis.company_id, security_id=thesis.security_id,
            scenario_set_id=thesis.scenario_set_id, as_of=as_of, resolution_status=EventResolutionStatus.OCCURRED,
        )
        evaluate_expected_event(thesis, event)
        repo = InMemoryThesisWatchEvaluationRepository(
            thesis_versions=bundle["thesis_versions"], change_candidates=bundle["change_candidates"],
            expected_events=bundle["calendar"],
        )
        self.assertIsNone(repo.get("TWE-1"))


class RecordEvaluationWrapperTests(unittest.TestCase):
    def _repo(self, bundle) -> InMemoryThesisWatchEvaluationRepository:
        return InMemoryThesisWatchEvaluationRepository(
            thesis_versions=bundle["thesis_versions"], change_candidates=bundle["change_candidates"],
            expected_events=bundle["calendar"],
        )

    def test_record_change_candidate_evaluation_persists_the_computed_result(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(
            bundle, "TV-1", as_of=as_of, grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        )
        incoming = make_change_candidate(
            bundle, "CC-INCOMING", metric_id="ORDERS", evaluation_as_of=as_of + dt.timedelta(days=1),
        )
        repo = self._repo(bundle)
        evaluation = record_change_candidate_evaluation(
            thesis, incoming, thesis_watch_evaluations=repo, scenario_sets=bundle["scenario_sets"],
            causal_analyses=bundle["analyses"], change_candidates=bundle["change_candidates"],
            thesis_watch_evaluation_id="TWE-1", recorded_at=as_of + dt.timedelta(days=1),
            methodology_version="methodology_v2.4",
        )
        self.assertEqual(evaluation.result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(evaluation.reason_code, ThesisWatchReasonCode.METRIC_MATCH)
        self.assertIs(repo.get("TWE-1"), evaluation)

    def test_record_expected_event_evaluation_persists_the_computed_result(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        event = make_expected_event(
            bundle, "EVT-1", company_id=thesis.company_id, security_id=thesis.security_id,
            scenario_set_id=thesis.scenario_set_id, as_of=as_of, resolution_status=EventResolutionStatus.DELAYED,
        )
        repo = self._repo(bundle)
        evaluation = record_expected_event_evaluation(
            thesis, event, thesis_watch_evaluations=repo, thesis_watch_evaluation_id="TWE-1",
            recorded_at=as_of, methodology_version="methodology_v2.4",
        )
        self.assertEqual(evaluation.result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(evaluation.reason_code, ThesisWatchReasonCode.EXPECTED_EVENT_DELAYED)
        self.assertIs(repo.get("TWE-1"), evaluation)


class BoundaryTests(unittest.TestCase):
    """Confirms no forbidden object/behavior is ever constructed or
    referenced by this slice's tests (docs/THESIS_WATCH_EVALUATION_DESIGN.md
    §12's anti-overengineering constraints)."""

    def test_no_thesis_version_creation_decision_or_portfolio_object_is_referenced(self) -> None:
        import investment_engine.thesis_watch.evaluation as module

        with open(module.__file__, encoding="utf-8") as handle:
            source = handle.read()
        for forbidden in ("AnalysisTask", "CognitionAssignment", "AttentionQueue", "PortfolioSnapshot", "HumanDecision"):
            self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()
