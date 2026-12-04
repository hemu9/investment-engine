"""`orchestration.daily_engine.run_daily_engine()` -- the production
daily orchestration entry point. Each test class below corresponds to
one of the task's own 10 acceptance cases, named identically for
traceability, plus dedicated classes for the idempotency/failure-
isolation/PIT-replay/no-fabrication guarantees the module docstring
makes."""

from __future__ import annotations

import dataclasses
import importlib
import unittest

from investment_engine.change_discovery import CandidateStatus, ChangeFamily
from investment_engine.forecasts import EventResolutionStatus
from investment_engine.point_in_time.errors import AmbiguousRevisionError
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.orchestration import (
    ChangeDiscoveryRequest,
    ExpectedEventResolutionRequest,
    FailureCategory,
    RequestOutcomeStatus,
    StageName,
    StageStatus,
    run_daily_engine,
)

from tests.orchestration.fixtures import (
    add_fact_claim,
    build_grounded_thesis_version,
    build_next_thesis_version,
    build_ungrounded_thesis_version,
    make_document,
    make_expectations_map,
    make_human_decision,
    make_hypothesis,
    make_assessment,
    make_fact_observation,
    new_daily_engine_bundle,
    record_resolution,
    repos_from_bundle,
    seed_two_quarters,
    ten_percent_materiality_rule,
    utc,
)


def _run(bundle, **kwargs):
    repos = repos_from_bundle(bundle)
    defaults = dict(
        repos=repos, run_id="RUN-1", methodology_version="methodology_v2.4",
        as_of=utc(2025, 7, 2), recorded_at=utc(2025, 7, 2), mode=AsOfMode.OPERATIONAL_REPLAY,
        materiality_rule=ten_percent_materiality_rule,
    )
    defaults.update(kwargs)
    return run_daily_engine(**defaults)


class Case1OrdinaryQuietDayTests(unittest.TestCase):
    def test_no_fresh_inputs_succeeds_with_an_empty_brief(self) -> None:
        bundle = new_daily_engine_bundle()
        result = _run(bundle)

        self.assertEqual(result.research_claim_outcomes, ())
        self.assertEqual(result.change_discovery_outcomes, ())
        self.assertEqual(result.expected_event_resolution_outcomes, ())
        self.assertFalse(result.has_failures)
        self.assertEqual(result.daily_attention_brief.unresolved_trigger_items, ())
        self.assertEqual(result.daily_attention_brief.ambiguous_evidence_items, ())
        self.assertEqual(result.daily_attention_brief.derived_research_questions, ())

        skipped = {s.stage: s.status for s in result.stages}
        self.assertEqual(skipped[StageName.RESEARCH_CLAIM_INGESTION], StageStatus.SKIPPED_NO_INPUT)
        self.assertEqual(skipped[StageName.CHANGE_DISCOVERY], StageStatus.SKIPPED_NO_INPUT)
        self.assertEqual(skipped[StageName.EXPECTED_EVENT_RESOLUTION], StageStatus.SKIPPED_NO_INPUT)
        self.assertEqual(skipped[StageName.CURRENT_STATE_DERIVATION], StageStatus.EXECUTED)


class Case2PromotedChangeCandidateTests(unittest.TestCase):
    def test_new_promoted_change_reaches_thesis_watch_and_the_brief(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10),
        )
        seed_two_quarters(bundle, q1_value=100.0, q2_value=130.0, q1_at=utc(2025, 4, 1), q2_at=utc(2025, 7, 1))

        result = _run(bundle, change_discovery_requests=(
            ChangeDiscoveryRequest(company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE", change_family=ChangeFamily.DEMAND),
        ))

        self.assertEqual(len(result.change_discovery_outcomes), 1)
        outcome = result.change_discovery_outcomes[0]
        self.assertEqual(outcome.outcome, RequestOutcomeStatus.CREATED)
        self.assertEqual(outcome.candidate_status, CandidateStatus.PROMOTED)
        self.assertEqual(len(outcome.thesis_watch_evaluation_ids), 1)
        self.assertEqual(result.created_change_candidate_ids, (outcome.candidate_id,))

        brief = result.daily_attention_brief
        self.assertEqual(len(brief.unresolved_trigger_items), 1)
        self.assertEqual(brief.unresolved_trigger_items[0].queue_item.signal_id, outcome.candidate_id)


class PerStagePointInTimeSemanticsTests(unittest.TestCase):
    """Pins the run's real per-stage semantics, as daily_engine's module docstring now states them. This test does not
    say the behaviour is desirable. Changing it is a point-in-time-semantics question for an RFC (public-maturity plan
    D2; audit finding E1).

    Change Discovery takes no `mode`: it reads RESEARCH_AS_OF(as_of) even in an OPERATIONAL_REPLAY run. So a fact
    that was public by `as_of` but recorded by this system only afterwards (a backfill) is still used, and here it is
    promoted. A faithful operational replay at `as_of` would not have seen it."""

    def test_an_operational_replay_run_still_uses_a_fact_recorded_after_as_of(self) -> None:
        from tests.orchestration.fixtures import add_definition

        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10),
        )
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 4, 1))
        for quarter, value, public, recorded in (("Q1", 100.0, utc(2025, 4, 1), utc(2025, 4, 1)),
                                                  ("Q2", 130.0, utc(2025, 7, 1), utc(2025, 7, 5))):
            bundle["documents"].add(make_document(
                f"DOC-{quarter}", f"{quarter} filing", publicly_available_at=public, ingested_at=recorded,
                recorded_at=recorded, source_type="EARNINGS_RELEASE",
            ))
            bundle["observations"].add(make_fact_observation(
                f"OBS-{quarter}", "REVENUE", "COMPANY-1", value, effective_at=public, publicly_available_at=public,
                ingested_at=recorded, recorded_at=recorded, source_id=f"DOC-{quarter}",
            ))

        # as_of is 2 July (see _run); OBS-Q2 was public on 1 July but recorded only on 5 July.
        result = _run(bundle, mode=AsOfMode.OPERATIONAL_REPLAY, change_discovery_requests=(
            ChangeDiscoveryRequest(company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE", change_family=ChangeFamily.DEMAND),
        ))

        (outcome,) = result.change_discovery_outcomes
        self.assertEqual(outcome.candidate_status, CandidateStatus.PROMOTED)
        candidate = bundle["change_candidates"].get(outcome.candidate_id)
        self.assertEqual(candidate.current_state.observation_id, "OBS-Q2")
        self.assertGreater(bundle["observations"].get("OBS-Q2").recorded_at, utc(2025, 7, 2))


class Case3ExpectedEventResolutionTests(unittest.TestCase):
    def test_valid_event_judgment_is_persisted_and_reaches_thesis_watch(self) -> None:
        bundle = new_daily_engine_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        import tests.thesis_watch.attention_queue_fixtures as fx
        fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))

        result = _run(bundle, as_of=utc(2025, 6, 6), recorded_at=utc(2025, 6, 6), expected_event_resolution_requests=(
            ExpectedEventResolutionRequest(
                resolution_id="RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
                rationale="Confirmed by independent evidence.", company_id="COMPANY-1", security_id="SEC-1",
                evidence_claim_ids=("CLAIM-1",),
            ),
        ))

        self.assertEqual(len(result.expected_event_resolution_outcomes), 1)
        outcome = result.expected_event_resolution_outcomes[0]
        self.assertEqual(outcome.outcome, RequestOutcomeStatus.CREATED)
        self.assertEqual(outcome.resolution_id, "RES-1")
        self.assertEqual(len(outcome.thesis_watch_evaluation_ids), 1)
        self.assertEqual(result.created_resolution_ids, ("RES-1",))

        brief = result.daily_attention_brief
        self.assertEqual(len(brief.unresolved_trigger_items), 1)


class Case4AmbiguousExpectedEventTests(unittest.TestCase):
    def test_ambiguous_resolution_surfaces_as_ambiguity_never_an_arbitrary_pick(self) -> None:
        """Both requests share one `as_of` (module default: `request.
        as_of_time or as_of`), so their FINAL effective state is
        AMBIGUOUS regardless of processing order within this one batch.
        Within-batch processing IS sequential, though: the first request
        (`RES-1`) is briefly the sole head at the instant it is recorded
        and therefore does reach Thesis Watch (a real, permanent
        `ThesisWatchEvaluation`, per `ExpectedEventReviewService`'s own
        existing, unchanged synchronous contract); the second (`RES-2`)
        does not, since the event is already AMBIGUOUS by the time it is
        recorded. Neither fact is a bug or something this orchestrator
        papers over -- `attention_queue()`'s own fresh re-derivation
        (module docstring's own"Historical event vs. current attention
        state" distinction) correctly reclassifies RES-1's evaluation as
        `AMBIGUOUS_EVIDENCE` the moment a caller reads the CURRENT state,
        exactly matching `test_attention_queue.py::
        Case3ExpectedEventAmbiguityTests`'s own identical, pre-existing
        precedent."""
        bundle = new_daily_engine_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        import tests.thesis_watch.attention_queue_fixtures as fx
        fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 6))

        result = _run(bundle, as_of=utc(2025, 6, 7), recorded_at=utc(2025, 6, 7), expected_event_resolution_requests=(
            ExpectedEventResolutionRequest(
                resolution_id="RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
                rationale="Confirmed.", company_id="COMPANY-1", security_id="SEC-1", evidence_claim_ids=("CLAIM-1",),
            ),
            ExpectedEventResolutionRequest(
                resolution_id="RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR,
                rationale="Denied.", company_id="COMPANY-1", security_id="SEC-1", evidence_claim_ids=("CLAIM-2",),
            ),
        ))

        for outcome in result.expected_event_resolution_outcomes:
            self.assertEqual(outcome.outcome, RequestOutcomeStatus.CREATED)
        self.assertEqual(len(result.expected_event_resolution_outcomes[0].thesis_watch_evaluation_ids), 1)
        self.assertEqual(result.expected_event_resolution_outcomes[1].thesis_watch_evaluation_ids, ())

        # The FINAL, current-state read is unambiguous about the ambiguity: never silently
        # resolved to one side, and never duplicated into "unresolved_trigger_items" either.
        self.assertEqual(result.daily_attention_brief.unresolved_trigger_items, ())
        self.assertEqual(len(result.daily_attention_brief.ambiguous_evidence_items), 1)


class Case5ResearchQuestionTests(unittest.TestCase):
    def test_unaddressed_alternative_hypothesis_appears_in_the_final_brief(self) -> None:
        bundle = new_daily_engine_bundle()
        build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_hypothesis(bundle, "HYP-A", statement="A", mechanism="m", challenged_consensus_assumption="c", as_of=utc(2025, 1, 1))
        make_expectations_map(bundle, "EM-1", alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 2))
        make_assessment(bundle, "VPA-1", thesis_version_id="TV-1", expectations_map_id="EM-1", unaddressed_alternative_hypothesis_ids=("HYP-A",), as_of=utc(2025, 1, 15))

        result = _run(bundle, as_of=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1))

        self.assertEqual(len(result.daily_attention_brief.derived_research_questions), 1)
        self.assertEqual(result.daily_attention_brief.derived_research_questions[0].related_alternative_hypothesis_id, "HYP-A")


class Case6ExistingHumanDecisionTests(unittest.TestCase):
    def test_decision_linkage_survives_and_no_trade_is_generated(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND, as_of=utc(2025, 1, 10),
        )
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 2, 1))
        seed_two_quarters(bundle, q1_value=100.0, q2_value=130.0, q1_at=utc(2025, 4, 1), q2_at=utc(2025, 7, 1))

        result = _run(bundle, change_discovery_requests=(
            ChangeDiscoveryRequest(company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE", change_family=ChangeFamily.DEMAND),
        ))

        item = result.daily_attention_brief.unresolved_trigger_items[0]
        self.assertEqual(item.queue_item.linked_decision_ids, ("D-1",))
        field_names = {f.name for cls in (type(result), type(item)) for f in dataclasses.fields(cls)}
        for forbidden in ("buy", "sell", "trade", "size", "quantity"):
            self.assertFalse(any(forbidden in name for name in field_names), field_names)


class Case7DuplicateRunTests(unittest.TestCase):
    def test_identical_change_discovery_request_run_twice_creates_no_duplicate(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND, as_of=utc(2025, 1, 10),
        )
        seed_two_quarters(bundle, q1_value=100.0, q2_value=130.0, q1_at=utc(2025, 4, 1), q2_at=utc(2025, 7, 1))
        request = ChangeDiscoveryRequest(company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE", change_family=ChangeFamily.DEMAND)

        first = _run(bundle, change_discovery_requests=(request,))
        second = _run(bundle, change_discovery_requests=(request,))

        self.assertEqual(first.change_discovery_outcomes[0].outcome, RequestOutcomeStatus.CREATED)
        self.assertEqual(second.change_discovery_outcomes[0].outcome, RequestOutcomeStatus.REUSED)
        self.assertEqual(first.change_discovery_outcomes[0].candidate_id, second.change_discovery_outcomes[0].candidate_id)
        # Exactly one candidate was created under THIS run_id (the fixture's own pre-existing
        # grounding candidate, from a different run_id, is a separate, unrelated record).
        run_1_candidates = [c for c in bundle["change_candidates"].for_company("COMPANY-1") if c.run_id == "RUN-1"]
        self.assertEqual(len(run_1_candidates), 1)

    def test_identical_expected_event_resolution_run_twice_creates_no_duplicate(self) -> None:
        bundle = new_daily_engine_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        import tests.thesis_watch.attention_queue_fixtures as fx
        fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        request = ExpectedEventResolutionRequest(
            resolution_id="RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            rationale="Confirmed.", company_id="COMPANY-1", security_id="SEC-1", evidence_claim_ids=("CLAIM-1",),
        )

        first = _run(bundle, as_of=utc(2025, 6, 6), recorded_at=utc(2025, 6, 6), expected_event_resolution_requests=(request,))
        second = _run(bundle, as_of=utc(2025, 6, 6), recorded_at=utc(2025, 6, 6), expected_event_resolution_requests=(request,))

        self.assertEqual(first.expected_event_resolution_outcomes[0].outcome, RequestOutcomeStatus.CREATED)
        self.assertEqual(second.expected_event_resolution_outcomes[0].outcome, RequestOutcomeStatus.REUSED)
        self.assertEqual(len(bundle["resolutions"].for_event("EVT-1")), 1)

    def test_reused_resolution_id_with_different_content_is_an_isolated_invalid_input_failure(self) -> None:
        bundle = new_daily_engine_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        import tests.thesis_watch.attention_queue_fixtures as fx
        fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 6))

        _run(bundle, as_of=utc(2025, 6, 6), recorded_at=utc(2025, 6, 6), expected_event_resolution_requests=(
            ExpectedEventResolutionRequest(
                resolution_id="RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
                rationale="Confirmed.", company_id="COMPANY-1", security_id="SEC-1", evidence_claim_ids=("CLAIM-1",),
            ),
        ))
        second = _run(bundle, as_of=utc(2025, 6, 6), recorded_at=utc(2025, 6, 6), expected_event_resolution_requests=(
            ExpectedEventResolutionRequest(
                resolution_id="RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR,
                rationale="Different judgment, same id.", company_id="COMPANY-1", security_id="SEC-1", evidence_claim_ids=("CLAIM-2",),
            ),
        ))

        self.assertEqual(second.expected_event_resolution_outcomes[0].outcome, RequestOutcomeStatus.FAILED)
        self.assertEqual(second.expected_event_resolution_outcomes[0].failure_category, FailureCategory.INVALID_INPUT)
        self.assertTrue(second.has_failures)


class Case8PartialFailureTests(unittest.TestCase):
    def test_one_invalid_request_does_not_prevent_others_from_succeeding(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND, as_of=utc(2025, 1, 10),
        )
        seed_two_quarters(bundle, q1_value=100.0, q2_value=130.0, q1_at=utc(2025, 4, 1), q2_at=utc(2025, 7, 1))

        good_change = ChangeDiscoveryRequest(company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE", change_family=ChangeFamily.DEMAND)
        result = _run(
            bundle,
            change_discovery_requests=(good_change,),
            expected_event_resolution_requests=(
                ExpectedEventResolutionRequest(
                    resolution_id="RES-BAD", expected_event_id="NONEXISTENT-EVENT", result=EventResolutionStatus.OCCURRED,
                    rationale="text", company_id="COMPANY-A", security_id="SEC-1", evidence_claim_ids=("NONEXISTENT-CLAIM",),
                ),
            ),
        )

        self.assertEqual(result.change_discovery_outcomes[0].outcome, RequestOutcomeStatus.CREATED)
        self.assertEqual(result.expected_event_resolution_outcomes[0].outcome, RequestOutcomeStatus.FAILED)
        self.assertEqual(result.expected_event_resolution_outcomes[0].failure_category, FailureCategory.INVALID_INPUT)
        self.assertTrue(result.has_failures)
        self.assertEqual(len(result.failures), 1)
        # The valid Change Discovery outcome, and the final brief, are both still fully produced.
        self.assertEqual(len(result.daily_attention_brief.unresolved_trigger_items), 1)

    def test_ambiguous_revision_error_propagates_and_aborts_the_whole_run(self) -> None:
        """The one documented existing invariant that requires global
        abort rather than per-request isolation (module docstring).
        `AmbiguousRevisionError`'s own real construction recipe is
        already covered by `tests/change_discovery/
        test_ambiguous_revision_propagation.py`; this test asserts only
        the orchestrator's OWN propagation contract -- that this specific
        exception type is never caught/isolated at the per-request
        boundary -- via a direct mock of the one call site."""
        bundle = new_daily_engine_bundle()
        from unittest import mock
        with mock.patch(
            "investment_engine.orchestration.daily_engine.ChangeDiscoveryEngine.evaluate",
            side_effect=AmbiguousRevisionError("simultaneous revision tie"),
        ):
            with self.assertRaises(AmbiguousRevisionError):
                _run(bundle, change_discovery_requests=(
                    ChangeDiscoveryRequest(company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE", change_family=ChangeFamily.DEMAND),
                ))


class Case9HistoricalReplayTests(unittest.TestCase):
    def test_t1_run_excludes_t2_information_and_remains_reproducible(self) -> None:
        bundle = new_daily_engine_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        import tests.thesis_watch.attention_queue_fixtures as fx
        fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        t1_result_before = _run(bundle, as_of=utc(2025, 6, 6, 12), recorded_at=utc(2025, 6, 6, 12))
        self.assertEqual(len(t1_result_before.daily_attention_brief.unresolved_trigger_items), 1)

        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 7))
        record_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 6, 7))

        t2_result = _run(bundle, as_of=utc(2025, 6, 8), recorded_at=utc(2025, 6, 8))
        self.assertEqual(len(t2_result.daily_attention_brief.ambiguous_evidence_items), 1)

        t1_result_replay = _run(bundle, as_of=utc(2025, 6, 6, 12), recorded_at=utc(2025, 6, 6, 12))
        self.assertEqual(len(t1_result_replay.daily_attention_brief.unresolved_trigger_items), 1)
        self.assertEqual(t1_result_replay.daily_attention_brief.ambiguous_evidence_items, ())
        self.assertEqual(
            t1_result_before.daily_attention_brief.unresolved_trigger_items[0].queue_item.signal_id,
            t1_result_replay.daily_attention_brief.unresolved_trigger_items[0].queue_item.signal_id,
        )


class Case10MultiParentConvergenceTests(unittest.TestCase):
    def test_convergence_resolution_updates_the_brief_while_t1_replay_remains_ambiguous(self) -> None:
        bundle = new_daily_engine_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        import tests.thesis_watch.attention_queue_fixtures as fx
        fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 6))

        result = _run(bundle, as_of=utc(2025, 6, 7), recorded_at=utc(2025, 6, 7), expected_event_resolution_requests=(
            ExpectedEventResolutionRequest(
                resolution_id="RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
                rationale="Confirmed.", company_id="COMPANY-1", security_id="SEC-1", evidence_claim_ids=("CLAIM-1",),
            ),
            ExpectedEventResolutionRequest(
                resolution_id="RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR,
                rationale="Denied.", company_id="COMPANY-1", security_id="SEC-1", evidence_claim_ids=("CLAIM-2",),
            ),
        ))
        t1 = utc(2025, 6, 8)
        t1_brief = _run(bundle, as_of=t1, recorded_at=t1).daily_attention_brief
        # RES-1 (processed first, above) reached Thesis Watch before RES-2 existed; the CURRENT
        # read at T1 correctly reclassifies that evaluation as AMBIGUOUS_EVIDENCE (Case4's own
        # identical finding) -- the baseline this convergence test builds on.
        self.assertEqual(t1_brief.unresolved_trigger_items, ())
        self.assertEqual(len(t1_brief.ambiguous_evidence_items), 1)

        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "Independent audit confirms occurrence.", publicly_available_at=utc(2025, 8, 1))
        t2 = utc(2025, 8, 2)
        t2_result = _run(bundle, as_of=t2, recorded_at=t2, expected_event_resolution_requests=(
            ExpectedEventResolutionRequest(
                resolution_id="RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
                rationale="Converges the contradiction.", company_id="COMPANY-1", security_id="SEC-1",
                evidence_claim_ids=("CLAIM-3",), supersedes_resolution_ids=("RES-1", "RES-2"),
            ),
        ))

        # Two items, not one: the convergence resolution (RES-3) gets its own new resolved-event
        # signal ("RES-3-EVENT"), independent of the original "RES-1-EVENT" signal -- Thesis
        # Watch's own pre-existing idempotency rule, not something this convergence fix changes
        # (identical finding to test_attention_queue.py::Case3bConvergenceClosesAmbiguityTests).
        # What matters: the ambiguity is gone from BOTH -- neither is AMBIGUOUS_EVIDENCE any more.
        self.assertEqual(len(t2_result.daily_attention_brief.unresolved_trigger_items), 2)
        self.assertEqual(t2_result.daily_attention_brief.ambiguous_evidence_items, ())

        t1_replay = _run(bundle, as_of=t1, recorded_at=t1)
        self.assertEqual(t1_replay.daily_attention_brief.unresolved_trigger_items, ())
        self.assertEqual(len(t1_replay.daily_attention_brief.ambiguous_evidence_items), 1)


class ResearchClaimIngestionTests(unittest.TestCase):
    def test_new_research_claim_is_persisted_idempotently(self) -> None:
        from investment_engine.research.claims import EvidenceReference, MetricValueCategory, ResearchClaim
        bundle = new_daily_engine_bundle()
        bundle["documents"].add(make_document(
            "DOC-NEW", "text", publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1),
        ))
        claim = ResearchClaim(
            claim_id="CLAIM-NEW", run_id="fixture-run", methodology_version="methodology_v2.4",
            category=MetricValueCategory.FACT,
            company_id="COMPANY-1", security_id="SEC-1", change_candidate_id=None,
            claim_type="OTHER", claim_text="A new fact.",
            supporting_evidence=(EvidenceReference(source_id="DOC-NEW"),), counterevidence=(),
            publicly_available_at=utc(2025, 1, 1), ingested_at=utc(2025, 1, 1), recorded_at=utc(2025, 1, 1),
        )

        first = _run(bundle, new_research_claims=(claim,))
        second = _run(bundle, new_research_claims=(claim,))

        self.assertEqual(first.research_claim_outcomes[0].outcome, RequestOutcomeStatus.CREATED)
        self.assertEqual(second.research_claim_outcomes[0].outcome, RequestOutcomeStatus.REUSED)
        self.assertIsNotNone(bundle["claims"].get("CLAIM-NEW"))


class NoFabricationTests(unittest.TestCase):
    """This module never constructs a ThesisVersion or a HumanDecision,
    and defines no trade/score field anywhere -- structurally, not by
    convention alone."""

    def test_no_thesis_version_or_human_decision_construction_in_the_module(self) -> None:
        import inspect
        from investment_engine.orchestration import daily_engine
        source = inspect.getsource(daily_engine)
        self.assertNotIn("ThesisVersion(", source)
        self.assertNotIn("HumanDecision(", source)

    def test_no_score_or_priority_field_anywhere_in_result_types(self) -> None:
        from investment_engine.orchestration import daily_engine
        for cls in (daily_engine.DailyEngineRunResult, daily_engine.ChangeDiscoveryOutcome, daily_engine.ExpectedEventResolutionOutcomeRecord):
            field_names = {f.name for f in dataclasses.fields(cls)}
            for forbidden in ("score", "priority", "rank", "recommendation"):
                self.assertFalse(any(forbidden in name for name in field_names), (cls, field_names))
