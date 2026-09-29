"""`ThesisWatchResolutionIntegration` -- connects the AUTHORITATIVE
effective resolution of an `ExpectedEvent` (never an arbitrary
caller-supplied resolution object) to the EXISTING, UNCHANGED Thesis
Watch `ExpectedEvent` evaluator (`evaluate_expected_event`/
`record_expected_event_evaluation`, both untouched). Also the real
acceptance cases requested for the resolution mechanism as a whole,
including the hardened ambiguity-handling requirement: a branching,
unresolved lineage must never silently feed one side into Thesis Watch.
"""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.forecasts import EventResolutionStatus
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis_watch import ThesisWatchOutcome, ThesisWatchReasonCode, ThesisWatchSignalType
from tests.thesis_watch.resolution_fixtures import (
    add_fact_claim,
    build_grounded_thesis_version,
    build_ungrounded_thesis_version,
    make_expected_event,
    make_resolution,
    new_resolution_bundle,
    utc,
)


def _evaluate(bundle, expected_event_id, *, as_of, recorded_at=None):
    return bundle["resolution_integration"].evaluate_resolution(
        expected_event_id, as_of=as_of, mode=AsOfMode.RESEARCH, recorded_at=recorded_at or as_of,
    )


class NoResolutionYetTests(unittest.TestCase):
    def test_no_resolution_at_all_produces_no_signal(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))

        evaluations = _evaluate(bundle, "EVT-1", as_of=utc(2025, 2, 1))
        self.assertEqual(evaluations, ())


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

        evaluations = _evaluate(bundle, "EVT-CAPACITY", as_of=utc(2025, 6, 7))

        self.assertEqual(len(evaluations), 1)
        evaluation = evaluations[0]
        self.assertEqual(evaluation.thesis_version_id, "TV-1")
        self.assertEqual(evaluation.signal_type, ThesisWatchSignalType.EXPECTED_EVENT)
        self.assertEqual(evaluation.result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(evaluation.reason_code, ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED)
        resolved_event = bundle["calendar"].get(evaluation.signal_id)
        self.assertEqual(resolved_event.resolution_status, EventResolutionStatus.OCCURRED)
        self.assertEqual(evaluation.signal_id, f"{resolution.resolution_id}-EVENT")


class Case2SupersessionTests(unittest.TestCase):
    """OCCURRED at T1 -> later evidence legitimately corrects it to
    FAILED_TO_OCCUR via explicit supersession. Historical replay at T1
    must still show OCCURRED. Thesis Watch reflects the CURRENT
    (superseding) state, and independently re-triggers on it."""

    def test_correction_via_supersession_updates_the_effective_state_and_retriggers(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Preliminary report suggested completion.", publicly_available_at=utc(2025, 6, 5))
        original = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))
        first_evaluations = _evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 7))
        self.assertEqual(first_evaluations[0].reason_code, ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED)

        # Historical replay at T1 (before the correction existed) still shows the original state.
        from investment_engine.forecasts import EffectiveResolutionStatus, effective_resolution
        t1_view = effective_resolution("EVT-1", utc(2025, 6, 6, 12), resolutions=bundle["resolutions"])
        self.assertEqual(t1_view.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(t1_view.resolution.result, EventResolutionStatus.OCCURRED)

        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Corrected: the line never actually started.", publicly_available_at=utc(2025, 8, 1))
        corrected = make_resolution(
            bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR,
            evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 8, 2),
        )
        second_evaluations = _evaluate(bundle, "EVT-1", as_of=utc(2025, 8, 3))

        self.assertEqual(second_evaluations[0].reason_code, ThesisWatchReasonCode.EXPECTED_EVENT_FAILED_TO_OCCUR)
        self.assertNotEqual(first_evaluations[0].thesis_watch_evaluation_id, second_evaluations[0].thesis_watch_evaluation_id)

        # T1 replay is STILL OCCURRED even after the correction exists -- never rewritten.
        t1_view_again = effective_resolution("EVT-1", utc(2025, 6, 6, 12), resolutions=bundle["resolutions"])
        self.assertEqual(t1_view_again.resolution.result, EventResolutionStatus.OCCURRED)


class Case3ConflictingBranchTests(unittest.TestCase):
    """Two competing resolutions attempt to supersede the same prior
    record (or otherwise both stand unsuperseded) -- the system must not
    silently pick one. No Thesis Watch evaluation is produced while the
    ambiguity stands."""

    def test_two_children_of_the_same_predecessor_produce_no_thesis_watch_signal(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim0 = add_fact_claim(bundle, "CLAIM-0", "DOC-0", "Still in progress.", publicly_available_at=utc(2025, 3, 1))
        r1 = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=("CLAIM-0",), as_of=utc(2025, 3, 2))

        claim_confirms = add_fact_claim(bundle, "CLAIM-CONFIRMS", "DOC-CONFIRMS", "Site visit confirms operational.", publicly_available_at=utc(2025, 6, 5))
        claim_denies = add_fact_claim(bundle, "CLAIM-DENIES", "DOC-DENIES", "Supplier contact states it has not started.", publicly_available_at=utc(2025, 6, 6))
        r2 = make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-CONFIRMS",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 6, 7))
        r3 = make_resolution(bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-DENIES",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 6, 7))

        from investment_engine.forecasts import EffectiveResolutionStatus, effective_resolution
        effective = effective_resolution("EVT-1", utc(2025, 6, 8), resolutions=bundle["resolutions"])
        self.assertEqual(effective.status, EffectiveResolutionStatus.AMBIGUOUS)
        self.assertEqual({r.resolution_id for r in effective.competing_resolutions}, {"RES-2", "RES-3"})

        evaluations = _evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 8))
        self.assertEqual(evaluations, ())


class Case4InvalidCrossEventSupersessionTests(unittest.TestCase):
    def test_resolution_for_event_a_cannot_supersede_event_bs_resolution(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-A", subject_id="SUBJECT-A", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        make_expected_event(bundle, "EVT-B", subject_id="SUBJECT-B", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim_b = add_fact_claim(bundle, "CLAIM-B", "DOC-B", "text", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-B", expected_event_id="EVT-B", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-B",), as_of=utc(2025, 2, 2))

        claim_a = add_fact_claim(bundle, "CLAIM-A", "DOC-A", "text", publicly_available_at=utc(2025, 4, 1))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-A", expected_event_id="EVT-A", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-A",), supersedes_resolution_ids=("RES-B",), as_of=utc(2025, 4, 2))


class Case5UnknownReviewTests(unittest.TestCase):
    """Caller explicitly records UNKNOWN with evidence/rationale --
    downstream, this is RESOLVED-but-UNKNOWN, never a signal."""

    def test_explicit_unknown_review_produces_no_thesis_watch_signal(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Reviewed the latest filing; still ambiguous.", publicly_available_at=utc(2025, 6, 5))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        from investment_engine.forecasts import EffectiveResolutionStatus, effective_resolution
        effective = effective_resolution("EVT-1", utc(2025, 6, 7), resolutions=bundle["resolutions"])
        self.assertEqual(effective.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(effective.resolution.result, EventResolutionStatus.UNKNOWN)

        evaluations = _evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 7))
        self.assertEqual(evaluations, ())


class Case6ThesisWatchExactlyOnceTests(unittest.TestCase):
    def test_valid_terminal_resolution_flows_into_thesis_watch_exactly_once(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        first = _evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 7))
        second = _evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 8))
        self.assertEqual(first, second)
        self.assertEqual(len(first), 1)


class Case7AmbiguousResolutionTests(unittest.TestCase):
    def test_no_signal_from_two_independent_unrelated_resolutions_neither_superseding(self) -> None:
        """Two resolutions for the same event, neither referencing the
        other via supersedes_resolution_ids at all -- both are heads,
        hence AMBIGUOUS, hence no signal."""
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 6))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 7))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 6, 7))

        evaluations = _evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 8))
        self.assertEqual(evaluations, ())


class Case8ConvergenceThesisWatchTests(unittest.TestCase):
    """A multi-parent convergence resolution (this task's own new
    capability) is, from Thesis Watch's point of view, just another
    real, non-UNKNOWN effective resolution -- it flows through the
    unchanged `evaluate_resolution` exactly once/idempotently, and the
    two prior, now-superseded evaluations (there are none here, since
    the ambiguous heads never independently qualified) are never
    retracted."""

    def test_convergence_resolution_triggers_thesis_watch_exactly_once(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 6))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 7))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 6, 7))

        # Ambiguous as of now -- no signal.
        self.assertEqual(_evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 8)), ())

        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "Independent audit confirms occurrence.", publicly_available_at=utc(2025, 7, 1))
        make_resolution(
            bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-3",), supersedes_resolution_ids=("RES-1", "RES-2"), as_of=utc(2025, 7, 2),
        )

        first = _evaluate(bundle, "EVT-1", as_of=utc(2025, 7, 3))
        second = _evaluate(bundle, "EVT-1", as_of=utc(2025, 7, 4))
        self.assertEqual(len(first), 1)
        self.assertEqual(first, second)
        self.assertEqual(first[0].result, ThesisWatchOutcome.TRIGGER_REEVALUATION)

        # Historical replay before the convergence remains ambiguous -- no retroactive signal.
        self.assertEqual(_evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 8)), ())


class NoScenarioSetScopeTests(unittest.TestCase):
    def test_event_with_no_scenario_set_id_evaluates_against_zero_theses(self) -> None:
        bundle = new_resolution_bundle()
        build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=None, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        evaluations = _evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 7))
        self.assertEqual(evaluations, ())


class NoMutationTests(unittest.TestCase):
    """This subsystem never mutates ThesisVersion or HumanDecision, and
    never touches portfolio/trade state -- structurally, not by
    convention alone."""

    def test_thesis_version_object_is_unchanged_after_integration(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        before = dataclasses.replace(thesis)
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        _evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 7))

        stored = bundle["thesis_versions"].get("TV-1")
        self.assertEqual(stored, before)
        self.assertIs(stored, thesis)

    def test_original_expected_event_is_unchanged_after_integration(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        original = make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        _evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 7))

        stored_original = bundle["calendar"].get("EVT-1")
        self.assertEqual(stored_original.resolution_status, EventResolutionStatus.UNKNOWN)
        self.assertEqual(stored_original, original)

    def test_no_human_decision_object_or_repository_is_referenced_anywhere(self) -> None:
        import investment_engine.forecasts.expected_event_resolution as resolution_module
        import investment_engine.thesis_watch.resolution_integration as integration_module
        import investment_engine.thesis_watch.review_service as review_module
        for module in (resolution_module, integration_module, review_module):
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
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        evaluations = _evaluate(bundle, "EVT-1", as_of=utc(2025, 6, 7))
        self.assertEqual(len(evaluations), 1)
        self.assertEqual(evaluations[0].result, ThesisWatchOutcome.TRIGGER_REEVALUATION)


if __name__ == "__main__":
    unittest.main()
