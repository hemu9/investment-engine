"""`ThesisWatchResolutionIntegration` -- connects a real
`ExpectedEventResolution` to the EXISTING, UNCHANGED Thesis Watch
`ExpectedEvent` evaluator (`evaluate_expected_event`/
`record_expected_event_evaluation`, both untouched). Also the real
acceptance cases requested for the resolution mechanism as a whole.
"""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.forecasts import EventResolutionStatus
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis.thesis_version import ThesisVersion
from investment_engine.thesis_watch import ThesisWatchOutcome, ThesisWatchReasonCode, ThesisWatchSignalType
from tests.thesis_watch.resolution_fixtures import (
    add_fact_claim,
    build_grounded_thesis_version,
    build_ungrounded_thesis_version,
    make_change_candidate,
    make_expected_event,
    make_resolution,
    new_resolution_bundle,
    utc,
)


class UnknownResolutionIsNotYetASignalTests(unittest.TestCase):
    def test_unknown_resolution_is_rejected_as_a_signal(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 3, 15))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, as_of=utc(2025, 2, 1))

        with self.assertRaises(ValueError):
            bundle["resolution_integration"].evaluate_resolution(resolution, as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2))


class Case1EventOccursTests(unittest.TestCase):
    """A thesis expects a capacity expansion. PIT-valid evidence confirms
    it. Event resolves OCCURRED. Existing Thesis Watch processes it."""

    def test_capacity_expansion_confirmed_triggers_reevaluation(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(
            bundle, "EVT-CAPACITY", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15),
            expected_event="New manufacturing line reaches full production capacity.", expected_date=utc(2025, 6, 1),
        )
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Independent site visit confirmed the new line is running at rated capacity.", publicly_available_at=utc(2025, 6, 5))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-CAPACITY", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        evaluations = bundle["resolution_integration"].evaluate_resolution(resolution, as_of=utc(2025, 6, 7), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 7))

        self.assertEqual(len(evaluations), 1)
        evaluation = evaluations[0]
        self.assertEqual(evaluation.thesis_version_id, "TV-1")
        self.assertEqual(evaluation.signal_type, ThesisWatchSignalType.EXPECTED_EVENT)
        self.assertEqual(evaluation.result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(evaluation.reason_code, ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED)
        # Full provenance chain: the resolved calendar entry now exists and carries the resolution's own result.
        resolved_event = bundle["calendar"].get(evaluation.signal_id)
        self.assertEqual(resolved_event.resolution_status, EventResolutionStatus.OCCURRED)


class Case2EventFailsTests(unittest.TestCase):
    """The stored event has semantics that genuinely allow failure to be
    determined. Evidence establishes non-occurrence. Resolution is
    stored and Thesis Watch processes it."""

    def test_regulatory_approval_fails_to_materialize(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(
            bundle, "EVT-REG", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15),
            expected_event="Regulatory approval for the new product line is granted.", expected_date=utc(2025, 6, 1),
        )
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Regulator issued a formal rejection letter denying approval.", publicly_available_at=utc(2025, 6, 10))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-REG", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 11))

        evaluations = bundle["resolution_integration"].evaluate_resolution(resolution, as_of=utc(2025, 6, 12), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 12))

        self.assertEqual(len(evaluations), 1)
        self.assertEqual(evaluations[0].result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(evaluations[0].reason_code, ThesisWatchReasonCode.EXPECTED_EVENT_FAILED_TO_OCCUR)


class Case3StillUnresolvedTests(unittest.TestCase):
    """New evidence is relevant but insufficient. No false terminal
    result, and no Thesis Watch evaluation is produced from it (an
    UNKNOWN resolution is not a signal at all)."""

    def test_insufficient_evidence_produces_no_thesis_watch_signal(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Management said the project is 'progressing' with no further detail.", publicly_available_at=utc(2025, 6, 5))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        with self.assertRaises(ValueError):
            bundle["resolution_integration"].evaluate_resolution(resolution, as_of=utc(2025, 6, 7), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 7))
        # No resolved calendar entry, no Thesis Watch evaluation record exists anywhere.
        self.assertIsNone(bundle["calendar"].get("RES-1-EVENT"))


class Case4DeadlinePassesTests(unittest.TestCase):
    """Demonstrate that time alone does not fabricate a negative outcome."""

    def test_deadline_passing_with_no_evidence_cannot_construct_a_terminal_resolution(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))

        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, as_of=utc(2026, 1, 1))


class Case5FutureEvidenceTests(unittest.TestCase):
    """Evidence published after as_of cannot resolve the historical event."""

    def test_evidence_published_after_as_of_is_rejected(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        future_claim = add_fact_claim(bundle, "CLAIM-FUTURE", "DOC-FUTURE", "Confirmed.", publicly_available_at=utc(2025, 12, 1))

        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-FUTURE",), as_of=utc(2025, 6, 5))


class Case6ContradictoryEvidenceTests(unittest.TestCase):
    """The resolver does not arbitrarily choose one side -- both
    resolutions persist, and both may independently reach Thesis Watch."""

    def test_both_contradictory_resolutions_independently_reach_thesis_watch(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim_confirms = add_fact_claim(bundle, "CLAIM-CONFIRMS", "DOC-CONFIRMS", "Site visit confirms operational.", publicly_available_at=utc(2025, 6, 5))
        claim_denies = add_fact_claim(bundle, "CLAIM-DENIES", "DOC-DENIES", "Supplier contact states it has not started.", publicly_available_at=utc(2025, 6, 6))

        occurred = make_resolution(bundle, "RES-OCCURRED", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-CONFIRMS",), as_of=utc(2025, 6, 7))
        failed = make_resolution(bundle, "RES-FAILED", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-DENIES",), as_of=utc(2025, 6, 7))

        evaluations_occurred = bundle["resolution_integration"].evaluate_resolution(occurred, as_of=utc(2025, 6, 8), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 8))
        evaluations_failed = bundle["resolution_integration"].evaluate_resolution(failed, as_of=utc(2025, 6, 8), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 8))

        self.assertEqual(len(evaluations_occurred), 1)
        self.assertEqual(len(evaluations_failed), 1)
        self.assertNotEqual(evaluations_occurred[0].thesis_watch_evaluation_id, evaluations_failed[0].thesis_watch_evaluation_id)
        self.assertEqual(evaluations_occurred[0].reason_code, ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED)
        self.assertEqual(evaluations_failed[0].reason_code, ThesisWatchReasonCode.EXPECTED_EVENT_FAILED_TO_OCCUR)


class Case7HistoricalReplayTests(unittest.TestCase):
    def test_replay_at_t1_shows_no_resolution_yet(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        self.assertEqual(bundle["resolutions"].for_event("EVT-1"), ())

        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))
        bundle["resolution_integration"].evaluate_resolution(resolution, as_of=utc(2025, 6, 7), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 7))

        self.assertEqual(len(bundle["resolutions"].for_event("EVT-1")), 1)


class IdempotentReplayTests(unittest.TestCase):
    def test_invoking_the_integration_twice_reuses_the_same_evaluation(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        first = bundle["resolution_integration"].evaluate_resolution(resolution, as_of=utc(2025, 6, 7), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 7))
        second = bundle["resolution_integration"].evaluate_resolution(resolution, as_of=utc(2025, 6, 8), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 8))

        self.assertEqual(first, second)
        self.assertEqual(len(bundle["thesis_watch_evaluations"]._by_id), 1)  # no duplicate created

    def test_a_new_later_resolution_independently_retriggers_thesis_watch(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Delayed to Q3.", publicly_available_at=utc(2025, 6, 5))
        first_resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.DELAYED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))
        first_evaluations = bundle["resolution_integration"].evaluate_resolution(first_resolution, as_of=utc(2025, 6, 7), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 7))

        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Now confirmed online.", publicly_available_at=utc(2025, 9, 1))
        second_resolution = make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), supersedes_resolution_id="RES-1", as_of=utc(2025, 9, 2))
        second_evaluations = bundle["resolution_integration"].evaluate_resolution(second_resolution, as_of=utc(2025, 9, 3), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 9, 3))

        self.assertNotEqual(first_evaluations[0].thesis_watch_evaluation_id, second_evaluations[0].thesis_watch_evaluation_id)
        self.assertEqual(first_evaluations[0].reason_code, ThesisWatchReasonCode.EXPECTED_EVENT_DELAYED)
        self.assertEqual(second_evaluations[0].reason_code, ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED)


class NoScenarioSetScopeTests(unittest.TestCase):
    def test_event_with_no_scenario_set_id_evaluates_against_zero_theses(self) -> None:
        bundle = new_resolution_bundle()
        build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=None, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        evaluations = bundle["resolution_integration"].evaluate_resolution(resolution, as_of=utc(2025, 6, 7), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 7))
        self.assertEqual(evaluations, ())


class NoMutationTests(unittest.TestCase):
    """This subsystem never mutates ThesisVersion or HumanDecision, and
    never touches portfolio/trade state -- structurally, not by
    convention alone."""

    def test_thesis_version_object_is_unchanged_after_integration(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        before = dataclasses.replace(thesis)  # a frozen copy for comparison
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        bundle["resolution_integration"].evaluate_resolution(resolution, as_of=utc(2025, 6, 7), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 7))

        stored = bundle["thesis_versions"].get("TV-1")
        self.assertEqual(stored, before)
        self.assertIs(stored, thesis)

    def test_no_human_decision_object_or_repository_is_referenced_anywhere(self) -> None:
        import investment_engine.forecasts.expected_event_resolution as resolution_module
        import investment_engine.thesis_watch.resolution_integration as integration_module
        for module in (resolution_module, integration_module):
            with open(module.__file__) as f:
                source = f.read()
            self.assertNotIn("HumanDecision", source)
            self.assertNotIn("PortfolioSnapshot", source)


class GroundingIrrelevantForExpectedEventPathTests(unittest.TestCase):
    """The ExpectedEvent relevance rule is scenario_set_id identity only
    -- it does not care whether the thesis's causal grounding chain is
    resolvable, unlike the ChangeCandidate path."""

    def test_ungrounded_thesis_still_participates_via_scenario_set_id(self) -> None:
        bundle = new_resolution_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        evaluations = bundle["resolution_integration"].evaluate_resolution(resolution, as_of=utc(2025, 6, 7), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 7))
        self.assertEqual(len(evaluations), 1)
        self.assertEqual(evaluations[0].result, ThesisWatchOutcome.TRIGGER_REEVALUATION)


if __name__ == "__main__":
    unittest.main()
