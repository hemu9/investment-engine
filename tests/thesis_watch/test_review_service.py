"""`ExpectedEventReviewService` -- the production caller-facing entry
point: record a resolution, derive effective state, invoke Thesis Watch
when eligible, return both. Not an AI resolver, not a scheduler."""

from __future__ import annotations

import unittest

from investment_engine.forecasts import EffectiveResolutionStatus, EventResolutionStatus
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis_watch import ThesisWatchReasonCode
from tests.thesis_watch.resolution_fixtures import add_fact_claim, build_grounded_thesis_version, make_expected_event, make_resolution, new_resolution_bundle, utc

_SERVICE_KWARGS = dict(run_id="fixture-run", methodology_version="methodology_v2.2", company_id="COMPANY-1", security_id="SEC-1", mode=AsOfMode.RESEARCH)


class InitialResolutionTests(unittest.TestCase):
    def test_unresolved_event_resolved_to_occurred_via_the_service(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed online.", publicly_available_at=utc(2025, 6, 5))

        outcome = bundle["review_service"].record_expected_event_resolution(
            resolution_id="RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-1",), rationale="Site visit confirms operational.",
            as_of_time=utc(2025, 6, 6), detected_at=utc(2025, 6, 6), ingested_at=utc(2025, 6, 6), recorded_at=utc(2025, 6, 6),
            **_SERVICE_KWARGS,
        )

        self.assertEqual(outcome.resolution.result, EventResolutionStatus.OCCURRED)
        self.assertEqual(outcome.effective.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(len(outcome.thesis_watch_evaluations), 1)
        self.assertEqual(outcome.thesis_watch_evaluations[0].reason_code, ThesisWatchReasonCode.EXPECTED_EVENT_OCCURRED)
        self.assertEqual(bundle["resolutions"].get("RES-1"), outcome.resolution)


class SupersessionViaServiceTests(unittest.TestCase):
    def test_correction_via_the_service_updates_effective_state_and_retriggers(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Preliminary confirmation.", publicly_available_at=utc(2025, 6, 5))
        first_outcome = bundle["review_service"].record_expected_event_resolution(
            resolution_id="RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-1",), rationale="Preliminary confirmation.",
            as_of_time=utc(2025, 6, 6), detected_at=utc(2025, 6, 6), ingested_at=utc(2025, 6, 6), recorded_at=utc(2025, 6, 6),
            **_SERVICE_KWARGS,
        )

        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Corrected: never actually started.", publicly_available_at=utc(2025, 8, 1))
        second_outcome = bundle["review_service"].record_expected_event_resolution(
            resolution_id="RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR,
            evidence_claim_ids=("CLAIM-2",), supersedes_resolution_ids=("RES-1",), rationale="Correction based on new information.",
            as_of_time=utc(2025, 8, 2), detected_at=utc(2025, 8, 2), ingested_at=utc(2025, 8, 2), recorded_at=utc(2025, 8, 2),
            **_SERVICE_KWARGS,
        )

        self.assertEqual(second_outcome.effective.resolution.resolution_id, "RES-2")
        self.assertNotEqual(first_outcome.thesis_watch_evaluations[0].thesis_watch_evaluation_id, second_outcome.thesis_watch_evaluations[0].thesis_watch_evaluation_id)


class AmbiguousViaServiceTests(unittest.TestCase):
    """Note on ordering: if the SAME service call created both competing
    heads back-to-back, the first would legitimately see itself as
    unambiguous (the second head does not exist yet at that instant) and
    would correctly fire Thesis Watch -- that is not a bug, it is an
    honest reflection of what was actually known at that moment,
    exactly like every other append-only record in this engine. This
    test instead exercises the case the task asks for directly: the
    service is asked to record a resolution while an ambiguous lineage
    ALREADY exists and is not resolved by the new record either."""

    def test_service_call_into_an_already_ambiguous_lineage_produces_no_evaluation(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim0 = add_fact_claim(bundle, "CLAIM-0", "DOC-0", "Still pending.", publicly_available_at=utc(2025, 3, 1))
        make_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN, evidence_claim_ids=("CLAIM-0",), as_of=utc(2025, 3, 2))
        claim_confirms = add_fact_claim(bundle, "CLAIM-CONFIRMS", "DOC-CONFIRMS", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        claim_denies = add_fact_claim(bundle, "CLAIM-DENIES", "DOC-DENIES", "Denies.", publicly_available_at=utc(2025, 6, 6))
        make_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-CONFIRMS",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 6, 7))
        make_resolution(bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-DENIES",), supersedes_resolution_ids=("RES-1",), as_of=utc(2025, 6, 7))
        # Confirmed ambiguous BEFORE the service is asked to do anything further.
        from investment_engine.forecasts import effective_resolution
        self.assertEqual(effective_resolution("EVT-1", utc(2025, 6, 8), resolutions=bundle["resolutions"]).status, EffectiveResolutionStatus.AMBIGUOUS)

        # A fourth resolution that supersedes only ONE of the two competing heads does not resolve the ambiguity.
        claim4 = add_fact_claim(bundle, "CLAIM-4", "DOC-4", "Further review, still contested.", publicly_available_at=utc(2025, 7, 1))
        outcome = bundle["review_service"].record_expected_event_resolution(
            resolution_id="RES-4", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN,
            evidence_claim_ids=("CLAIM-4",), supersedes_resolution_ids=("RES-2",), rationale="Reviewed further; still contested against RES-3.",
            as_of_time=utc(2025, 7, 2), detected_at=utc(2025, 7, 2), ingested_at=utc(2025, 7, 2), recorded_at=utc(2025, 7, 2),
            **_SERVICE_KWARGS,
        )

        self.assertEqual(outcome.effective.status, EffectiveResolutionStatus.AMBIGUOUS)
        self.assertEqual({r.resolution_id for r in outcome.effective.competing_resolutions}, {"RES-4", "RES-3"})
        self.assertEqual(outcome.thesis_watch_evaluations, ())


class UnknownReviewViaServiceTests(unittest.TestCase):
    def test_explicit_unknown_via_the_service_produces_no_evaluation(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Reviewed; inconclusive.", publicly_available_at=utc(2025, 6, 5))

        outcome = bundle["review_service"].record_expected_event_resolution(
            resolution_id="RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.UNKNOWN,
            evidence_claim_ids=("CLAIM-1",), rationale="Reviewed the filing; inconclusive.",
            as_of_time=utc(2025, 6, 6), detected_at=utc(2025, 6, 6), ingested_at=utc(2025, 6, 6), recorded_at=utc(2025, 6, 6),
            **_SERVICE_KWARGS,
        )

        self.assertEqual(outcome.effective.status, EffectiveResolutionStatus.RESOLVED)
        self.assertEqual(outcome.effective.resolution.result, EventResolutionStatus.UNKNOWN)
        self.assertEqual(outcome.thesis_watch_evaluations, ())


class ServiceIdempotencyTests(unittest.TestCase):
    def test_service_rejects_persisting_an_identical_resolution_twice(self) -> None:
        bundle = new_resolution_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        bundle["review_service"].record_expected_event_resolution(
            resolution_id="RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-1",), rationale="Confirmed.",
            as_of_time=utc(2025, 6, 6), detected_at=utc(2025, 6, 6), ingested_at=utc(2025, 6, 6), recorded_at=utc(2025, 6, 6),
            **_SERVICE_KWARGS,
        )
        with self.assertRaises(ValueError):
            bundle["review_service"].record_expected_event_resolution(
                resolution_id="RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
                evidence_claim_ids=("CLAIM-1",), rationale="Confirmed again.",
                as_of_time=utc(2025, 6, 9), detected_at=utc(2025, 6, 9), ingested_at=utc(2025, 6, 9), recorded_at=utc(2025, 6, 9),
                **_SERVICE_KWARGS,
            )


if __name__ == "__main__":
    unittest.main()
