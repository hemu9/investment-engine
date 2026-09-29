"""`ExpectedEventResolution` (`forecasts.expected_event_resolution`), the
missing upstream mechanism `thesis_watch/evaluation.py`'s own
`ExpectedEvent`-path gate was previously blocked on.

Critical distinction under test throughout: EVENT OCCURRENCE (did the
predicted observable actually happen -- this module's own job) vs.
THESIS INTERPRETATION (what that means for the investment thesis --
Thesis Watch's own, unchanged job, exercised only via the separate
`ThesisWatchResolutionIntegration`). No test here asserts anything about
buy/sell, thesis correctness, or a HumanDecision.
"""

from __future__ import annotations

import unittest

from investment_engine.forecasts import EffectiveResolutionStatus, EventResolutionStatus, ExpectedEventResolution, effective_resolution
from investment_engine.point_in_time.temporal import AsOfMode
from tests.thesis_watch.resolution_fixtures import add_fact_claim, make_expected_event, make_resolution, new_resolution_bundle, utc

_MODEL_KWARGS = dict(run_id="fixture-run", methodology_version="methodology_v2.2")


class OccurrenceResolutionTests(unittest.TestCase):
    def test_valid_occurrence_resolution_with_cited_evidence(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Site visit confirmed the new capacity line is online and shipping.", publicly_available_at=utc(2025, 3, 20))

        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=(claim.claim_id,), as_of=utc(2025, 3, 21))

        self.assertEqual(bundle["resolutions"].get("RES-1"), resolution)
        self.assertEqual(resolution.result, EventResolutionStatus.OCCURRED)
        self.assertEqual(resolution.evidence_claim_ids, ("CLAIM-1",))


class FailureResolutionTests(unittest.TestCase):
    def test_valid_failure_resolution_with_cited_evidence(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Management disclosed on the Q1 call that the capacity expansion project was cancelled.", publicly_available_at=utc(2025, 4, 1))

        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=(claim.claim_id,), as_of=utc(2025, 4, 2))

        self.assertEqual(resolution.result, EventResolutionStatus.FAILED_TO_OCCUR)


class InsufficientEvidenceTests(unittest.TestCase):
    """No false terminal result: evidence exists but does not settle it."""

    def test_still_unresolved_is_a_legitimate_stored_state(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Management reiterated the capacity expansion is 'progressing' with no further detail.", publicly_available_at=utc(2025, 3, 20))

        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=(claim.claim_id,), as_of=utc(2025, 3, 21))

        self.assertEqual(resolution.result, EventResolutionStatus.UNKNOWN)
        # UNKNOWN may legitimately cite evidence considered but insufficient, or none at all.
        self.assertEqual(resolution.evidence_claim_ids, ("CLAIM-1",))

    def test_unknown_result_is_valid_with_zero_evidence(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, as_of=utc(2025, 2, 1))
        self.assertEqual(resolution.evidence_claim_ids, ())


class DeadlineAloneInsufficientTests(unittest.TestCase):
    """The central mechanical guarantee: passage of a deadline, with no
    cited evidence, can never produce a non-UNKNOWN result."""

    def test_terminal_result_with_no_evidence_at_all_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ExpectedEventResolution(
                resolution_id="RES-BAD", expected_event_id="EVT-1", supersedes_resolution_ids=(),
                **_MODEL_KWARGS, company_id="COMPANY-1", security_id="SEC-1",
                result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=(), resolving_change_candidate_id=None,
                rationale="The expected date simply passed.",
                as_of_time=utc(2025, 4, 1), detected_at=utc(2025, 4, 1), ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
            )

    def test_occurred_with_no_evidence_at_all_is_also_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ExpectedEventResolution(
                resolution_id="RES-BAD-2", expected_event_id="EVT-1", supersedes_resolution_ids=(),
                **_MODEL_KWARGS, company_id="COMPANY-1", security_id="SEC-1",
                result=EventResolutionStatus.OCCURRED, evidence_claim_ids=(), resolving_change_candidate_id=None,
                rationale="It probably happened by now.",
                as_of_time=utc(2025, 4, 1), detected_at=utc(2025, 4, 1), ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
            )

    def test_a_date_far_past_the_deadline_with_zero_evidence_still_only_permits_unknown(self) -> None:
        """A deadline passing by a large margin still cannot, by itself,
        justify FAILED_TO_OCCUR -- there is no code path anywhere in this
        module that inspects expected_date/expected_window_end at all."""
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, as_of=utc(2026, 1, 1))
        self.assertEqual(resolution.result, EventResolutionStatus.UNKNOWN)


class PointInTimeTests(unittest.TestCase):
    def test_future_evidence_cannot_resolve_a_historical_event(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        future_claim = add_fact_claim(bundle, "CLAIM-FUTURE", "DOC-FUTURE", "Confirmed online.", publicly_available_at=utc(2025, 6, 1))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-FUTURE",), as_of=utc(2025, 3, 20))

    def test_resolution_cannot_predate_the_expected_event_itself(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 3, 1), expected_date=utc(2025, 6, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 1, 2))

    def test_historical_replay_at_t1_correctly_shows_unresolved(self) -> None:
        """An event unresolved at T1 but resolvable at T2 must remain
        correctly unresolved when queried as of T1 -- there is simply no
        resolution record yet at that point, and nothing here fabricates one."""
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        t1_view = bundle["resolutions"].for_event("EVT-1")
        self.assertEqual(t1_view, ())

        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed online per site visit.", publicly_available_at=utc(2025, 4, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 4, 2))

        t2_view = bundle["resolutions"].for_event("EVT-1")
        self.assertEqual(len(t2_view), 1)
        self.assertEqual(t2_view[0].result, EventResolutionStatus.OCCURRED)


class CompanySecurityMismatchTests(unittest.TestCase):
    def test_company_mismatched_event_is_rejected(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", company_id="OTHER-COMPANY", security_id="OTHER-SEC", publicly_available_at=utc(2025, 3, 1))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-1", expected_event_id="EVT-1", company_id="OTHER-COMPANY", security_id="OTHER-SEC", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 3, 20))

    def test_company_mismatched_evidence_claim_is_rejected(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", company_id="OTHER-COMPANY", security_id="OTHER-SEC", publicly_available_at=utc(2025, 3, 1))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 3, 20))


class IrrelevantEvidenceTests(unittest.TestCase):
    """No structural bridge exists to force irrelevant evidence to
    resolve an event -- this module never inspects claim CONTENT (no
    keyword/semantic matching anywhere), so 'irrelevance' is caught only
    at the level this codebase already polices content elsewhere: an
    invented, nonexistent claim id is rejected outright; genuinely
    off-topic but real, PIT-valid, correctly-associated evidence is
    accepted structurally (the same limitation `ResearchClaim` citation
    has everywhere else in this codebase -- content is never
    semantically validated)."""

    def test_invented_claim_id_is_rejected(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("GHOST-CLAIM",), as_of=utc(2025, 3, 20))

    def test_nonexistent_expected_event_is_rejected(self) -> None:
        bundle = new_resolution_bundle()
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 1, 1))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-1", expected_event_id="GHOST-EVENT", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 3, 20))


class ContradictoryEvidenceTests(unittest.TestCase):
    """The resolver does not arbitrarily choose one side: two
    resolutions citing different evidence and reaching opposite
    conclusions both persist, independently, for a human to adjudicate."""

    def test_contradictory_resolutions_both_persist_independently(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim_confirms = add_fact_claim(bundle, "CLAIM-CONFIRMS", "DOC-CONFIRMS", "Analyst site visit confirms the line is running.", publicly_available_at=utc(2025, 4, 1))
        claim_denies = add_fact_claim(bundle, "CLAIM-DENIES", "DOC-DENIES", "A separate supplier contact states the line has not started.", publicly_available_at=utc(2025, 4, 2))

        occurred = make_resolution(bundle, "RES-CONFIRMS", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-CONFIRMS",), as_of=utc(2025, 4, 3))
        failed = make_resolution(bundle, "RES-DENIES", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-DENIES",), as_of=utc(2025, 4, 3))

        history = bundle["resolutions"].for_event("EVT-1")
        self.assertEqual(len(history), 2)
        results = {r.result for r in history}
        self.assertEqual(results, {EventResolutionStatus.OCCURRED, EventResolutionStatus.FAILED_TO_OCCUR})


class IdempotencyTests(unittest.TestCase):
    def test_identical_determination_from_identical_evidence_twice_is_rejected(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed online.", publicly_available_at=utc(2025, 4, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 4, 2))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 4, 5))

    def test_new_evidence_before_terminal_produces_a_genuinely_new_record(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Still in progress.", publicly_available_at=utc(2025, 3, 20))
        first = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 3, 21))

        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Confirmed online.", publicly_available_at=utc(2025, 4, 1))
        second = make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 4, 2))

        self.assertNotEqual(first.resolution_id, second.resolution_id)
        self.assertEqual(len(bundle["resolutions"].for_event("EVT-1")), 2)


class SupersessionTests(unittest.TestCase):
    """A terminal result can legitimately be superseded -- explicitly,
    never silently."""

    def test_explicit_supersession_of_an_earlier_terminal_result(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Preliminary report suggested completion.", publicly_available_at=utc(2025, 3, 20))
        original = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 3, 21))

        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Corrected: the earlier report was mistaken; the line never started.", publicly_available_at=utc(2025, 5, 1))
        corrected = make_resolution(
            bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR,
            evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 5, 2),
        )

        self.assertEqual(corrected.supersedes_resolution_ids, ("RES-1",))
        history = bundle["resolutions"].for_event("EVT-1")
        self.assertEqual(len(history), 2)
        # The original, superseded record is untouched -- still OCCURRED, never mutated.
        self.assertEqual(bundle["resolutions"].get("RES-1").result, EventResolutionStatus.OCCURRED)

    def test_supersedes_reference_must_be_about_the_same_event(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        make_expected_event(bundle, "EVT-2", subject_id="SUBJECT-2", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 3, 20))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 3, 21))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 4, 1))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-2", expected_event_id="EVT-2", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 4, 2))


class SerializationPersistenceTests(unittest.TestCase):
    def test_resolution_retrievable_after_storage(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 3, 1))
        resolution = make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 3, 20))
        self.assertEqual(bundle["resolutions"].get("RES-1"), resolution)

    def test_duplicate_resolution_id_is_rejected(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 3, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 3, 20))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 3, 25))

    def test_rationale_required_non_empty(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, rationale="   ", as_of=utc(2025, 2, 1))

    def test_all_returns_every_resolution_across_every_event_in_order(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        make_expected_event(bundle, "EVT-2", subject_id="SUBJECT-2", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 2, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 1, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-2", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 1, 2))

        self.assertEqual(
            [r.resolution_id for r in bundle["resolutions"].all()],
            ["RES-2", "RES-1"],
        )


class SelfSupersessionAndCycleTests(unittest.TestCase):
    def test_self_supersession_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ExpectedEventResolution(
                resolution_id="RES-1", expected_event_id="EVT-1", supersedes_resolution_ids=("RES-1",),
                **_MODEL_KWARGS, company_id="COMPANY-1", security_id="SEC-1",
                result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=(), resolving_change_candidate_id=None,
                rationale="text",
                as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            )

    def test_a_cycle_cannot_be_constructed_through_normal_repository_operations(self) -> None:
        """Every id named in supersedes_resolution_ids must already exist in the
        repository before it can be referenced (append-only, exactly
        ThesisVersion's own precedent) -- for a cycle R1 -> R2 -> R1 to
        exist, R2 would have to exist before R1 (so R1 can reference it)
        AND R1 would have to exist before R2 (so R2 can reference it),
        which a single, strictly-ordered sequence of add() calls cannot
        produce."""
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 2, 1))
        # RES-2 cannot be built yet (it does not exist), so RES-1 cannot supersede it.
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), supersedes_resolution_ids=("RES-2",), as_of=utc(2025, 2, 2))

    def test_predecessor_company_mismatch_is_rejected(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", company_id="OTHER-COMPANY", security_id="OTHER-SEC", publicly_available_at=utc(2025, 3, 1))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-2", expected_event_id="EVT-1", company_id="OTHER-COMPANY", security_id="OTHER-SEC", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 3, 2))

    def test_superseding_record_must_pit_follow_the_superseded_record(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 4, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 4, 2))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 1, 5))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 1, 6))

    def test_duplicate_supersession_claim_is_idempotent(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 3, 1))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 3, 2))
        with self.assertRaises(ValueError):
            make_resolution(bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 3, 5))


class EffectiveResolutionTests(unittest.TestCase):
    def test_no_resolution_yet(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        result = effective_resolution("EVT-1", utc(2025, 2, 1), resolutions=bundle["resolutions"])
        self.assertEqual(result.status, EffectiveResolutionStatus.NO_RESOLUTION)
        self.assertIsNone(result.resolution)
        self.assertEqual(result.competing_resolutions, ())

    def test_single_resolution_is_the_effective_state(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2))

        result = effective_resolution("EVT-1", utc(2025, 2, 3), resolutions=bundle["resolutions"])
        self.assertEqual(result.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(result.resolution.resolution_id, "RES-1")

    def test_superseded_resolution_is_not_the_head(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 3, 1))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 3, 2))

        result = effective_resolution("EVT-1", utc(2025, 3, 3), resolutions=bundle["resolutions"])
        self.assertEqual(result.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(result.resolution.resolution_id, "RES-2")

    def test_branching_produces_ambiguous(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim0 = add_fact_claim(bundle, "CLAIM-0", "DOC-0", "text", publicly_available_at=utc(2025, 1, 5))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=("CLAIM-0",), as_of=utc(2025, 1, 6))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 2, 1))
        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "text", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 2, 2))
        make_resolution(bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.DELAYED, evidence_claim_ids=("CLAIM-3",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 2, 2))

        result = effective_resolution("EVT-1", utc(2025, 2, 3), resolutions=bundle["resolutions"])
        self.assertEqual(result.status, EffectiveResolutionStatus.AMBIGUOUS)
        self.assertEqual(len(result.competing_resolutions), 2)
        self.assertEqual({r.resolution_id for r in result.competing_resolutions}, {"RES-2", "RES-3"})

    def test_historical_replay_at_t1_shows_the_pre_correction_state(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "text", publicly_available_at=utc(2025, 5, 1))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 5, 2))

        t1 = effective_resolution("EVT-1", utc(2025, 3, 1), resolutions=bundle["resolutions"])
        self.assertEqual(t1.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(t1.resolution.resolution_id, "RES-1")

        t2 = effective_resolution("EVT-1", utc(2025, 6, 1), resolutions=bundle["resolutions"])
        self.assertEqual(t2.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(t2.resolution.resolution_id, "RES-2")

    def test_unknown_result_is_a_legitimate_effective_state_distinct_from_no_resolution(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Reviewed; still unclear.", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2))

        result = effective_resolution("EVT-1", utc(2025, 2, 3), resolutions=bundle["resolutions"])
        self.assertEqual(result.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(result.resolution.result, EventResolutionStatus.UNKNOWN)


class PointInTimeModeTests(unittest.TestCase):
    """Correctness fix: `effective_resolution()` previously had no `mode`
    parameter at all and always filtered on `as_of_time`, regardless of
    caller intent -- a bug against the same dual RESEARCH_AS_OF/
    OPERATIONAL_REPLAY_AS_OF rule already canonical elsewhere
    (docs/data_model.md §2.1, docs/THESIS_VERSION_SELECTION_DESIGN.md §9).
    These tests construct one resolution whose `as_of_time` and
    `recorded_at` genuinely diverge and prove the same ledger produces a
    DIFFERENT PIT-visible state under each mode."""

    def test_research_mode_uses_as_of_time_operational_replay_uses_recorded_at(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 2, 1))
        # Publicly knowable (as_of_time) well before this engine actually recorded it.
        make_resolution(
            bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2), recorded_at=utc(2025, 5, 1),
        )
        query_time = utc(2025, 3, 1)  # after as_of_time, before recorded_at

        research = effective_resolution("EVT-1", query_time, resolutions=bundle["resolutions"], mode=AsOfMode.RESEARCH)
        self.assertEqual(research.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(research.resolution.resolution_id, "RES-1")

        replay = effective_resolution("EVT-1", query_time, resolutions=bundle["resolutions"], mode=AsOfMode.OPERATIONAL_REPLAY)
        self.assertEqual(replay.status, EffectiveResolutionStatus.NO_RESOLUTION)

    def test_default_mode_is_research_matching_prior_behavior(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "text", publicly_available_at=utc(2025, 2, 1))
        make_resolution(
            bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2), recorded_at=utc(2025, 5, 1),
        )
        default = effective_resolution("EVT-1", utc(2025, 3, 1), resolutions=bundle["resolutions"])
        explicit_research = effective_resolution("EVT-1", utc(2025, 3, 1), resolutions=bundle["resolutions"], mode=AsOfMode.RESEARCH)
        self.assertEqual(default, explicit_research)


class MultiParentConvergenceTests(unittest.TestCase):
    """`supersedes_resolution_ids` (a tuple, replacing the original
    singular `supersedes_resolution_id`) lets one later resolution
    explicitly converge two or more competing heads into one
    authoritative state -- the fix for the "no sequence of single-parent
    supersessions can ever reduce a branched lineage back to one head"
    limitation surfaced by the prior lineage-hardening slice."""

    def test_two_head_convergence_produces_one_effective_head(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim0 = add_fact_claim(bundle, "CLAIM-0", "DOC-0", "text", publicly_available_at=utc(2025, 1, 5))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=("CLAIM-0",), as_of=utc(2025, 1, 6))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Confirms.", publicly_available_at=utc(2025, 2, 1))
        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "Denies.", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 2, 2))
        make_resolution(bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.DELAYED, evidence_claim_ids=("CLAIM-3",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 2, 2))
        self.assertEqual(effective_resolution("EVT-1", utc(2025, 2, 3), resolutions=bundle["resolutions"]).status, EffectiveResolutionStatus.AMBIGUOUS)

        claim4 = add_fact_claim(bundle, "CLAIM-4", "DOC-4", "Independent audit confirms occurrence; the delay report was stale.", publicly_available_at=utc(2025, 4, 1))
        make_resolution(
            bundle, "RES-4", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-4",), supersedes_resolution_ids=("RES-2", "RES-3"), as_of=utc(2025, 4, 2),
        )

        result = effective_resolution("EVT-1", utc(2025, 4, 3), resolutions=bundle["resolutions"])
        self.assertEqual(result.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(result.resolution.resolution_id, "RES-4")

    def test_historical_replay_before_convergence_still_shows_ambiguous(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Confirms.", publicly_available_at=utc(2025, 2, 1))
        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "Denies.", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 2, 2))
        make_resolution(bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-3",), as_of=utc(2025, 2, 2))
        claim4 = add_fact_claim(bundle, "CLAIM-4", "DOC-4", "Resolves the contradiction.", publicly_available_at=utc(2025, 4, 1))
        make_resolution(
            bundle, "RES-4", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-4",), supersedes_resolution_ids=("RES-2", "RES-3"), as_of=utc(2025, 4, 2),
        )

        t1 = effective_resolution("EVT-1", utc(2025, 3, 1), resolutions=bundle["resolutions"])
        self.assertEqual(t1.status, EffectiveResolutionStatus.AMBIGUOUS)
        self.assertEqual({r.resolution_id for r in t1.competing_resolutions}, {"RES-2", "RES-3"})

        t2 = effective_resolution("EVT-1", utc(2025, 5, 1), resolutions=bundle["resolutions"])
        self.assertEqual(t2.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(t2.resolution.resolution_id, "RES-4")

    def test_partial_convergence_leaves_the_event_ambiguous(self) -> None:
        """Active heads = {RES-2, RES-3, RES-5}; RES-6 supersedes only
        {RES-2, RES-3} -- the event must remain AMBIGUOUS between RES-6
        and the uncited survivor RES-5, never silently treated as resolved."""
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "A.", publicly_available_at=utc(2025, 2, 1))
        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "B.", publicly_available_at=utc(2025, 2, 1))
        claim5 = add_fact_claim(bundle, "CLAIM-5", "DOC-5", "C.", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 2, 2))
        make_resolution(bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-3",), as_of=utc(2025, 2, 2))
        make_resolution(bundle, "RES-5", expected_event_id="EVT-1", result=EventResolutionStatus.DELAYED, evidence_claim_ids=("CLAIM-5",), as_of=utc(2025, 2, 2))

        claim6 = add_fact_claim(bundle, "CLAIM-6", "DOC-6", "Resolves RES-2 vs RES-3 only.", publicly_available_at=utc(2025, 4, 1))
        make_resolution(
            bundle, "RES-6", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-6",), supersedes_resolution_ids=("RES-2", "RES-3"), as_of=utc(2025, 4, 2),
        )

        result = effective_resolution("EVT-1", utc(2025, 4, 3), resolutions=bundle["resolutions"])
        self.assertEqual(result.status, EffectiveResolutionStatus.AMBIGUOUS)
        self.assertEqual({r.resolution_id for r in result.competing_resolutions}, {"RES-5", "RES-6"})

    def test_convergence_citing_a_cross_event_parent_is_rejected(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        make_expected_event(bundle, "EVT-2", subject_id="SUBJECT-2", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "A.", publicly_available_at=utc(2025, 2, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "B.", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-2", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 2, 2))

        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "C.", publicly_available_at=utc(2025, 3, 1))
        with self.assertRaises(ValueError):
            make_resolution(
                bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
                evidence_claim_ids=("CLAIM-3",), supersedes_resolution_ids=("RES-1", "RES-2"), as_of=utc(2025, 3, 2),
            )

    def test_duplicate_parent_id_in_supersedes_resolution_ids_is_rejected(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "A.", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2))

        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "B.", publicly_available_at=utc(2025, 3, 1))
        with self.assertRaises(ValueError):
            make_resolution(
                bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
                evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1", "RES-1"), as_of=utc(2025, 3, 2),
            )

    def test_self_reference_among_multiple_parents_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ExpectedEventResolution(
                resolution_id="RES-1", expected_event_id="EVT-1", supersedes_resolution_ids=("RES-OTHER", "RES-1"),
                **_MODEL_KWARGS, company_id="COMPANY-1", security_id="SEC-1",
                result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=(), resolving_change_candidate_id=None,
                rationale="text",
                as_of_time=utc(2025, 2, 1), detected_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            )

    def test_a_multi_parent_cycle_cannot_be_constructed_through_normal_repository_operations(self) -> None:
        """Exactly the same append-only/existence argument as the
        single-parent cycle test, generalized: one of the cited parents
        (RES-2) does not exist yet, so the whole convergence record is
        rejected."""
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "A.", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 2, 2))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "B.", publicly_available_at=utc(2025, 3, 1))
        with self.assertRaises(ValueError):
            make_resolution(
                bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
                evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1", "RES-2"), as_of=utc(2025, 3, 2),
            )

    def test_unknown_convergence_of_two_conflicting_heads_is_a_legitimate_reviewed_state(self) -> None:
        """Evidence establishes only that the two prior determinations
        conflict, not which one is correct -- converging into an explicit
        UNKNOWN is a real, reviewed-but-unresolved state, distinct from
        AMBIGUOUS (the ambiguity has been reviewed and honestly found
        unresolvable, not merely left uninspected) and distinct from
        NO_RESOLUTION."""
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "A.", publicly_available_at=utc(2025, 2, 1))
        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "B.", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 2, 2))
        make_resolution(bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-3",), as_of=utc(2025, 2, 2))

        make_resolution(
            bundle, "RES-4", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN,
            supersedes_resolution_ids=("RES-2", "RES-3"), as_of=utc(2025, 4, 2),
        )

        result = effective_resolution("EVT-1", utc(2025, 4, 3), resolutions=bundle["resolutions"])
        self.assertEqual(result.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(result.resolution.resolution_id, "RES-4")
        self.assertEqual(result.resolution.result, EventResolutionStatus.UNKNOWN)

    def test_no_mutation_of_superseded_records_on_convergence(self) -> None:
        bundle = new_resolution_bundle()
        make_expected_event(bundle, "EVT-1", as_of=utc(2025, 1, 1), expected_date=utc(2025, 3, 15))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "A.", publicly_available_at=utc(2025, 2, 1))
        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "B.", publicly_available_at=utc(2025, 2, 1))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 2, 2))
        make_resolution(bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-3",), as_of=utc(2025, 2, 2))
        claim4 = add_fact_claim(bundle, "CLAIM-4", "DOC-4", "C.", publicly_available_at=utc(2025, 4, 1))
        make_resolution(
            bundle, "RES-4", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-4",), supersedes_resolution_ids=("RES-2", "RES-3"), as_of=utc(2025, 4, 2),
        )

        self.assertEqual(bundle["resolutions"].get("RES-2").result, EventResolutionStatus.OCCURRED)
        self.assertEqual(bundle["resolutions"].get("RES-3").result, EventResolutionStatus.FAILED_TO_OCCUR)
        self.assertEqual(bundle["resolutions"].get("RES-2").supersedes_resolution_ids, ())
        self.assertEqual(bundle["resolutions"].get("RES-3").supersedes_resolution_ids, ())
        self.assertEqual(len(bundle["resolutions"].for_event("EVT-1")), 3)


if __name__ == "__main__":
    unittest.main()
