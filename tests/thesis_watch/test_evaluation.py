"""Tests for `ThesisWatchEvaluation`/`InMemoryThesisWatchEvaluationRepository`
(Slice A only), per docs/ENGINE_SPEC.md §46.1 and
docs/THESIS_WATCH_EVALUATION_DESIGN.md. No evaluator logic here -- see
test_evaluator.py (Slice B) for `evaluate_change_candidate`/
`evaluate_expected_event`.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.change_discovery import ChangeFamily
from investment_engine.forecasts import EventResolutionStatus
from investment_engine.thesis_watch import (
    InMemoryThesisWatchEvaluationRepository,
    ThesisWatchEvaluation,
    ThesisWatchOutcome,
    ThesisWatchReasonCode,
    ThesisWatchSignalType,
)
from tests.forecasts.fixtures import make_expected_event
from tests.thesis_watch.fixtures import (
    build_grounded_thesis_version,
    build_ungrounded_thesis_version,
    make_change_candidate,
    new_thesis_watch_bundle,
    utc,
)


def _new_repo(bundle) -> InMemoryThesisWatchEvaluationRepository:
    return InMemoryThesisWatchEvaluationRepository(
        thesis_versions=bundle["thesis_versions"],
        change_candidates=bundle["change_candidates"],
        expected_events=bundle["calendar"],
    )


def _evaluation(**overrides) -> ThesisWatchEvaluation:
    defaults = dict(
        thesis_watch_evaluation_id="TWE-1",
        thesis_version_id="TV-1",
        signal_type=ThesisWatchSignalType.CHANGE_CANDIDATE,
        signal_id="CC-1",
        result=ThesisWatchOutcome.TRIGGER_REEVALUATION,
        reason_code=ThesisWatchReasonCode.METRIC_MATCH,
        methodology_version="methodology_v2.4",
        recorded_at=utc(2026, 6, 1),
    )
    defaults.update(overrides)
    return ThesisWatchEvaluation(**defaults)


class ThesisWatchEvaluationConstructionTests(unittest.TestCase):
    def test_valid_trigger_evaluation_is_accepted(self) -> None:
        evaluation = _evaluation()
        self.assertEqual(evaluation.result, ThesisWatchOutcome.TRIGGER_REEVALUATION)

    def test_blank_thesis_watch_evaluation_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(thesis_watch_evaluation_id="   ")

    def test_blank_thesis_version_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(thesis_version_id="")

    def test_blank_signal_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(signal_id="   ")

    def test_blank_methodology_version_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(methodology_version="")

    def test_naive_recorded_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(recorded_at=dt.datetime(2026, 6, 1))

    def test_invalid_signal_type_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(signal_type="CHANGE_CANDIDATE")  # type: ignore[arg-type]

    def test_invalid_result_type_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(result="TRIGGER_REEVALUATION")  # type: ignore[arg-type]

    def test_invalid_reason_code_type_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(reason_code="METRIC_MATCH")  # type: ignore[arg-type]

    def test_frozen_dataclass_rejects_attribute_assignment(self) -> None:
        evaluation = _evaluation()
        with self.assertRaises(Exception):
            evaluation.result = ThesisWatchOutcome.NO_TRIGGER  # type: ignore[misc]

    def test_no_update_or_mutation_method_exists_on_the_dataclass(self) -> None:
        evaluation = _evaluation()
        for forbidden in ("update", "set_result", "mutate", "supersede"):
            self.assertFalse(hasattr(evaluation, forbidden))


class ThesisWatchEvaluationResultReasonConsistencyTests(unittest.TestCase):
    """§46.1: exactly one reason code implies each result -- an invalid
    pairing can never legitimately occur and must never be persisted."""

    def test_metric_match_requires_trigger_reevaluation(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(result=ThesisWatchOutcome.NO_TRIGGER, reason_code=ThesisWatchReasonCode.METRIC_MATCH)

    def test_grounding_family_match_requires_trigger_reevaluation(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(
                result=ThesisWatchOutcome.UNKNOWN_RELEVANCE, reason_code=ThesisWatchReasonCode.GROUNDING_FAMILY_MATCH,
            )

    def test_no_grounding_overlap_requires_no_trigger(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(
                result=ThesisWatchOutcome.TRIGGER_REEVALUATION, reason_code=ThesisWatchReasonCode.NO_GROUNDING_OVERLAP,
            )
        valid = _evaluation(result=ThesisWatchOutcome.NO_TRIGGER, reason_code=ThesisWatchReasonCode.NO_GROUNDING_OVERLAP)
        self.assertEqual(valid.result, ThesisWatchOutcome.NO_TRIGGER)

    def test_grounding_unresolvable_requires_unknown_relevance(self) -> None:
        with self.assertRaises(ValueError):
            _evaluation(
                result=ThesisWatchOutcome.NO_TRIGGER, reason_code=ThesisWatchReasonCode.GROUNDING_UNRESOLVABLE,
            )
        valid = _evaluation(
            result=ThesisWatchOutcome.UNKNOWN_RELEVANCE, reason_code=ThesisWatchReasonCode.GROUNDING_UNRESOLVABLE,
        )
        self.assertEqual(valid.result, ThesisWatchOutcome.UNKNOWN_RELEVANCE)

    def test_expected_event_reason_codes_all_require_trigger_reevaluation(self) -> None:
        for reason in (
            ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED,
            ThesisWatchReasonCode.EXPECTED_EVENT_DELAYED,
            ThesisWatchReasonCode.EXPECTED_EVENT_FAILED_TO_OCCUR,
        ):
            with self.assertRaises(ValueError):
                _evaluation(result=ThesisWatchOutcome.NO_TRIGGER, reason_code=reason)
            valid = _evaluation(result=ThesisWatchOutcome.TRIGGER_REEVALUATION, reason_code=reason)
            self.assertEqual(valid.result, ThesisWatchOutcome.TRIGGER_REEVALUATION)


class ThesisWatchEvaluationRepositoryHappyPathTests(unittest.TestCase):
    def test_valid_change_candidate_evaluation_persists_and_is_retrievable(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        repo = _new_repo(bundle)
        evaluation = _evaluation(
            thesis_version_id=thesis.thesis_version_id, signal_type=ThesisWatchSignalType.CHANGE_CANDIDATE,
            signal_id=grounding.candidate_id, recorded_at=as_of,
        )
        repo.add(evaluation)
        self.assertIs(repo.get("TWE-1"), evaluation)

    def test_valid_expected_event_evaluation_persists_and_is_retrievable(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        event = make_expected_event(
            bundle, "EVT-1", company_id=thesis.company_id, security_id=thesis.security_id,
            scenario_set_id=thesis.scenario_set_id, as_of=as_of, resolution_status=EventResolutionStatus.OCCURRED,
        )
        repo = _new_repo(bundle)
        evaluation = _evaluation(
            thesis_version_id=thesis.thesis_version_id, signal_type=ThesisWatchSignalType.EXPECTED_EVENT,
            signal_id=event.expected_event_id, reason_code=ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED,
            recorded_at=as_of,
        )
        repo.add(evaluation)
        self.assertIs(repo.get("TWE-1"), evaluation)

    def test_get_returns_none_for_unknown_id(self) -> None:
        bundle = new_thesis_watch_bundle()
        repo = _new_repo(bundle)
        self.assertIsNone(repo.get("DOES-NOT-EXIST"))

    def test_get_by_signal_returns_the_matching_evaluation(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        repo = _new_repo(bundle)
        evaluation = _evaluation(thesis_version_id=thesis.thesis_version_id, signal_id=grounding.candidate_id, recorded_at=as_of)
        repo.add(evaluation)
        found = repo.get_by_signal(thesis.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, grounding.candidate_id)
        self.assertIs(found, evaluation)

    def test_get_by_signal_returns_none_when_no_match(self) -> None:
        bundle = new_thesis_watch_bundle()
        repo = _new_repo(bundle)
        self.assertIsNone(repo.get_by_signal("DOES-NOT-EXIST", ThesisWatchSignalType.CHANGE_CANDIDATE, "CC-X"))

    def test_unknown_relevance_round_trips_unchanged(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=as_of)
        candidate = make_change_candidate(bundle, "CC-1", evaluation_as_of=as_of - dt.timedelta(days=1))
        repo = _new_repo(bundle)
        evaluation = _evaluation(
            thesis_version_id=thesis.thesis_version_id, signal_id=candidate.candidate_id,
            result=ThesisWatchOutcome.UNKNOWN_RELEVANCE, reason_code=ThesisWatchReasonCode.GROUNDING_UNRESOLVABLE,
            recorded_at=as_of,
        )
        repo.add(evaluation)
        retrieved = repo.get("TWE-1")
        self.assertEqual(retrieved.result, ThesisWatchOutcome.UNKNOWN_RELEVANCE)


class ThesisWatchEvaluationRepositoryIdentityTests(unittest.TestCase):
    def test_duplicate_thesis_watch_evaluation_id_is_rejected(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        repo = _new_repo(bundle)
        repo.add(_evaluation(thesis_version_id=thesis.thesis_version_id, signal_id=grounding.candidate_id, recorded_at=as_of))
        with self.assertRaises(ValueError):
            repo.add(_evaluation(
                thesis_watch_evaluation_id="TWE-1", thesis_version_id=thesis.thesis_version_id,
                signal_id=grounding.candidate_id, recorded_at=as_of,
            ))

    def test_duplicate_natural_key_is_rejected_even_with_a_different_evaluation_id(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        repo = _new_repo(bundle)
        repo.add(_evaluation(thesis_version_id=thesis.thesis_version_id, signal_id=grounding.candidate_id, recorded_at=as_of))
        with self.assertRaises(ValueError):
            repo.add(_evaluation(
                thesis_watch_evaluation_id="TWE-2", thesis_version_id=thesis.thesis_version_id,
                signal_id=grounding.candidate_id, recorded_at=as_of,
            ))
        # Zero mutation on the rejected duplicate: only the original evaluation is stored.
        self.assertIsNone(repo.get("TWE-2"))

    def test_same_signal_against_a_different_thesis_version_is_accepted(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis_a, grounding = build_grounded_thesis_version(bundle, "TV-A", as_of=as_of)
        thesis_b, _ = build_grounded_thesis_version(bundle, "TV-B", as_of=as_of)
        repo = _new_repo(bundle)
        repo.add(_evaluation(
            thesis_watch_evaluation_id="TWE-A", thesis_version_id=thesis_a.thesis_version_id,
            signal_id=grounding.candidate_id, recorded_at=as_of,
        ))
        # The SAME grounding candidate id is re-used as a signal_id here purely as a
        # convenient, already-existing referenced ChangeCandidate for thesis_b's own
        # evaluation -- the assertion under test is that a distinct thesis_version_id
        # is sufficient for a second, independent evaluation of the same signal_id.
        second = _evaluation(
            thesis_watch_evaluation_id="TWE-B", thesis_version_id=thesis_b.thesis_version_id,
            signal_id=grounding.candidate_id, recorded_at=as_of,
        )
        repo.add(second)
        self.assertIs(repo.get("TWE-B"), second)

    def test_different_signal_against_the_same_thesis_version_is_accepted(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        other_candidate = make_change_candidate(bundle, "CC-OTHER", evaluation_as_of=as_of - dt.timedelta(days=1))
        repo = _new_repo(bundle)
        repo.add(_evaluation(
            thesis_watch_evaluation_id="TWE-1", thesis_version_id=thesis.thesis_version_id,
            signal_id=grounding.candidate_id, recorded_at=as_of,
        ))
        second = _evaluation(
            thesis_watch_evaluation_id="TWE-2", thesis_version_id=thesis.thesis_version_id,
            signal_id=other_candidate.candidate_id, recorded_at=as_of,
        )
        repo.add(second)
        self.assertIs(repo.get("TWE-2"), second)


class ThesisWatchEvaluationRepositoryReferentialIntegrityTests(unittest.TestCase):
    def test_missing_thesis_version_is_rejected(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        candidate = make_change_candidate(bundle, "CC-1", evaluation_as_of=as_of - dt.timedelta(days=1))
        repo = _new_repo(bundle)
        with self.assertRaises(ValueError):
            repo.add(_evaluation(thesis_version_id="DOES-NOT-EXIST", signal_id=candidate.candidate_id, recorded_at=as_of))

    def test_missing_referenced_change_candidate_is_rejected(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        repo = _new_repo(bundle)
        with self.assertRaises(ValueError):
            repo.add(_evaluation(
                thesis_version_id=thesis.thesis_version_id, signal_id="DOES-NOT-EXIST", recorded_at=as_of,
            ))

    def test_missing_referenced_expected_event_is_rejected(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        repo = _new_repo(bundle)
        with self.assertRaises(ValueError):
            repo.add(_evaluation(
                thesis_version_id=thesis.thesis_version_id, signal_type=ThesisWatchSignalType.EXPECTED_EVENT,
                signal_id="DOES-NOT-EXIST", reason_code=ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED,
                recorded_at=as_of,
            ))


class ThesisWatchEvaluationRepositoryTimingTests(unittest.TestCase):
    def test_recorded_at_equal_to_thesis_version_recorded_at_is_accepted(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        repo = _new_repo(bundle)
        repo.add(_evaluation(thesis_version_id=thesis.thesis_version_id, signal_id=grounding.candidate_id, recorded_at=as_of))
        self.assertIsNotNone(repo.get("TWE-1"))

    def test_recorded_at_before_thesis_version_recorded_at_is_rejected(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        repo = _new_repo(bundle)
        with self.assertRaises(ValueError):
            repo.add(_evaluation(
                thesis_version_id=thesis.thesis_version_id, signal_id=grounding.candidate_id,
                recorded_at=as_of - dt.timedelta(days=1),
            ))

    def test_recorded_at_equal_to_change_candidate_detected_at_is_accepted(self) -> None:
        # Covers the documented WEAKER guarantee (docs/THESIS_WATCH_EVALUATION_DESIGN.md
        # §5, fact 12a): ChangeCandidate.detected_at is not an independent
        # system-time timestamp, but the invariant is still enforced against it.
        # Built with a zero-staggered chain (grounding_evaluation_as_of ==
        # causal_analysis_as_of == as_of): in ANY validly-constructed chain,
        # thesis.recorded_at >= ... >= candidate.detected_at always holds
        # (every hop's own referential PIT check enforces it), so the
        # ChangeCandidate boundary can only be tested at its own exact
        # equality point by making it coincide with the thesis boundary,
        # not by making it the exclusively tighter constraint.
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(
            bundle, "TV-1", as_of=as_of, grounding_evaluation_as_of=as_of, causal_analysis_as_of=as_of,
        )
        self.assertEqual(grounding.detected_at, as_of)
        self.assertEqual(thesis.recorded_at, as_of)
        repo = _new_repo(bundle)
        evaluation = _evaluation(thesis_version_id=thesis.thesis_version_id, signal_id=grounding.candidate_id, recorded_at=as_of)
        repo.add(evaluation)
        self.assertIsNotNone(repo.get("TWE-1"))

    def test_recorded_at_before_change_candidate_detected_at_is_rejected(self) -> None:
        # Given thesis.recorded_at >= candidate.detected_at always holds in a
        # valid chain (see the equality test's own comment above), recording
        # before the candidate's detected_at is necessarily also recording
        # before the thesis's own recorded_at -- both are genuine,
        # independently-real PIT violations, and add() is only required to
        # raise for at least one of them, which this asserts.
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        repo = _new_repo(bundle)
        with self.assertRaises(ValueError):
            repo.add(_evaluation(
                thesis_version_id=thesis.thesis_version_id, signal_id=grounding.candidate_id,
                recorded_at=grounding.detected_at - dt.timedelta(days=1),
            ))

    def test_recorded_at_equal_to_expected_event_recorded_at_is_accepted(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        event = make_expected_event(
            bundle, "EVT-1", company_id=thesis.company_id, security_id=thesis.security_id,
            scenario_set_id=thesis.scenario_set_id, as_of=as_of, resolution_status=EventResolutionStatus.OCCURRED,
        )
        repo = _new_repo(bundle)
        evaluation = _evaluation(
            thesis_version_id=thesis.thesis_version_id, signal_type=ThesisWatchSignalType.EXPECTED_EVENT,
            signal_id=event.expected_event_id, reason_code=ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED,
            recorded_at=event.recorded_at,
        )
        repo.add(evaluation)
        self.assertIsNotNone(repo.get("TWE-1"))

    def test_recorded_at_before_expected_event_recorded_at_is_rejected(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        event = make_expected_event(
            bundle, "EVT-1", company_id=thesis.company_id, security_id=thesis.security_id,
            scenario_set_id=thesis.scenario_set_id, as_of=as_of, resolution_status=EventResolutionStatus.OCCURRED,
        )
        repo = _new_repo(bundle)
        with self.assertRaises(ValueError):
            repo.add(_evaluation(
                thesis_version_id=thesis.thesis_version_id, signal_type=ThesisWatchSignalType.EXPECTED_EVENT,
                signal_id=event.expected_event_id, reason_code=ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED,
                recorded_at=event.recorded_at - dt.timedelta(days=1),
            ))


class ThesisWatchEvaluationRepositoryMethodologyVersionTests(unittest.TestCase):
    """No cross-repository MethodologyVersion existence check is
    enforced here, consistent with every other Phase 1-9 repository in
    this codebase: `methodology_version` is recorded as plain
    documentary provenance (like `ChangeCandidate.methodology_version`,
    `ThesisVersion.methodology_version`, etc.), never validated against
    a live `MethodologyVersionRepository` at the point of use."""

    def test_arbitrary_methodology_version_string_is_accepted(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", as_of=as_of)
        repo = _new_repo(bundle)
        evaluation = _evaluation(
            thesis_version_id=thesis.thesis_version_id, signal_id=grounding.candidate_id,
            methodology_version="methodology_v2.4", recorded_at=as_of,
        )
        repo.add(evaluation)
        self.assertEqual(repo.get("TWE-1").methodology_version, "methodology_v2.4")


if __name__ == "__main__":
    unittest.main()
