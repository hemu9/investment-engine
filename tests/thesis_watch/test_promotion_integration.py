"""Tests for `ThesisWatchPromotionIntegration` wired into
`ChangeDiscoveryEngine` (Slice C, ChangeCandidate path only), per
docs/THESIS_VERSION_SELECTION_DESIGN.md. Exercises the real
`_build_and_store()` call site via the public `evaluate()` API -- not
a synthetic reimplementation of the wiring.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeDiscoveryEngine,
    definition_governed_only,
    ChangeFamily,
    InMemoryRejectionMemoryRepository,
    MaterialityInputs,
    MaterialityStatus,
)
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
from investment_engine.point_in_time.metrics import InMemoryMetricDefinitionRepository
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis_watch import (
    InMemoryThesisWatchEvaluationRepository,
    ThesisWatchOutcome,
    ThesisWatchPromotionIntegration,
    ThesisWatchReasonCode,
    ThesisWatchSignalType,
)
from tests.change_discovery.fixtures import add_definition, make_document, make_fact_observation, new_repo_bundle
from tests.thesis_watch.fixtures import (
    build_grounded_thesis_version,
    build_next_thesis_version,
    build_ungrounded_thesis_version,
    new_thesis_watch_bundle,
    utc,
)


def _always_material(inputs: MaterialityInputs) -> MaterialityStatus:
    return MaterialityStatus.MATERIAL


def _always_not_material(inputs: MaterialityInputs) -> MaterialityStatus:
    return MaterialityStatus.NOT_MATERIAL


def _new_promotion_bundle(*, materiality_rule=_always_material, methodology_version: str = "methodology_v2.4"):
    """One ChangeDiscoveryEngine and one Thesis Watch stack sharing the
    SAME ChangeCandidateRepository, so a candidate the engine promotes
    is the exact same object Thesis Watch's own evaluator/repository
    see -- not a synthetic stand-in."""
    # Distinct keys from bundle["documents"]/bundle["observations"]:
    # new_thesis_watch_bundle() already provides its OWN Phase 1 document/
    # claim repositories (used internally by make_grounded_causal_analysis/
    # make_ungrounded_causal_analysis for ResearchClaim evidence) --
    # overwriting bundle["documents"] here would silently break those.
    # Change Discovery's own MetricObservation-based evidence chain is a
    # separate, independent Phase 1/2 concern and gets its own keys.
    bundle = new_thesis_watch_bundle()
    cd_documents, cd_chunks, cd_observations = new_repo_bundle()
    bundle["cd_definitions"] = InMemoryMetricDefinitionRepository()
    bundle["cd_documents"] = cd_documents
    bundle["cd_observations"] = cd_observations
    bundle["cd_data_health"] = InMemoryDataHealthRunRepository()
    bundle["cd_rejections"] = InMemoryRejectionMemoryRepository()
    bundle["thesis_watch_evaluations"] = InMemoryThesisWatchEvaluationRepository(
        thesis_versions=bundle["thesis_versions"], change_candidates=bundle["change_candidates"],
        expected_events=bundle["calendar"],
    )
    bundle["thesis_watch_integration"] = ThesisWatchPromotionIntegration(
        thesis_versions=bundle["thesis_versions"], scenario_sets=bundle["scenario_sets"],
        causal_analyses=bundle["analyses"], thesis_watch_evaluations=bundle["thesis_watch_evaluations"],
    )
    bundle["engine"] = ChangeDiscoveryEngine(
        observations=bundle["cd_observations"], definitions=bundle["cd_definitions"], documents=bundle["cd_documents"],
        data_health=bundle["cd_data_health"], candidates=bundle["change_candidates"], rejections=bundle["cd_rejections"],
        methodology_version=methodology_version, run_id="run-1", comparison_semantics=definition_governed_only,
        materiality_rule=materiality_rule,
        thesis_watch=bundle["thesis_watch_integration"],
    )
    return bundle


def _seed_metric(bundle, *, metric_id: str, company_id: str = "COMPANY-1", q1: float = 100.0, q2: float = 130.0, q2_available_at: dt.datetime):
    q1_available_at = q2_available_at - dt.timedelta(days=90)
    add_definition(bundle["cd_definitions"], metric_id, publicly_available_at=q1_available_at - dt.timedelta(days=1))
    bundle["cd_documents"].add(make_document(
        f"{metric_id}-DOC-Q1", "Q1 filing", publicly_available_at=q1_available_at,
        ingested_at=q1_available_at, recorded_at=q1_available_at,
    ))
    bundle["cd_documents"].add(make_document(
        f"{metric_id}-DOC-Q2", "Q2 filing", publicly_available_at=q2_available_at,
        ingested_at=q2_available_at, recorded_at=q2_available_at,
    ))
    bundle["cd_observations"].add(make_fact_observation(
        f"{metric_id}-OBS-Q1", metric_id, company_id, q1, effective_at=q1_available_at - dt.timedelta(days=1),
        publicly_available_at=q1_available_at, ingested_at=q1_available_at, recorded_at=q1_available_at,
        source_id=f"{metric_id}-DOC-Q1",
    ))
    bundle["cd_observations"].add(make_fact_observation(
        f"{metric_id}-OBS-Q2", metric_id, company_id, q2, effective_at=q2_available_at - dt.timedelta(days=1),
        publicly_available_at=q2_available_at, ingested_at=q2_available_at, recorded_at=q2_available_at,
        source_id=f"{metric_id}-DOC-Q2",
    ))


class PromotedCandidateIntegrationTests(unittest.TestCase):
    def test_promoted_candidate_with_one_matching_head_creates_one_evaluation(self) -> None:
        bundle = _new_promotion_bundle()
        thesis_as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(
            bundle, "TV-1", as_of=thesis_as_of, grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        )
        candidate_as_of = utc(2026, 6, 20)
        _seed_metric(bundle, metric_id="ORDERS", q2_available_at=candidate_as_of - dt.timedelta(days=1))

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="ORDERS",
            change_family=ChangeFamily.ORDERS, as_of=candidate_as_of,
        )

        self.assertEqual(candidate.status, CandidateStatus.PROMOTED)
        evaluation = bundle["thesis_watch_evaluations"].get_by_signal(
            thesis.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id,
        )
        self.assertIsNotNone(evaluation)
        self.assertEqual(evaluation.result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(evaluation.reason_code, ThesisWatchReasonCode.METRIC_MATCH)

    def test_promoted_candidate_with_multiple_independent_heads_creates_one_evaluation_per_head_with_independent_outcomes(self) -> None:
        bundle = _new_promotion_bundle()
        thesis_as_of = utc(2026, 6, 1)
        matching_thesis, _ = build_grounded_thesis_version(
            bundle, "TV-MATCH", as_of=thesis_as_of, company_id="COMPANY-1",
            grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        )
        unresolvable_thesis = build_ungrounded_thesis_version(
            bundle, "TV-UNRESOLVABLE", as_of=thesis_as_of, company_id="COMPANY-1",
        )
        candidate_as_of = utc(2026, 6, 20)
        _seed_metric(bundle, metric_id="ORDERS", q2_available_at=candidate_as_of - dt.timedelta(days=1))

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="ORDERS",
            change_family=ChangeFamily.ORDERS, as_of=candidate_as_of,
        )

        eval_match = bundle["thesis_watch_evaluations"].get_by_signal(
            matching_thesis.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id,
        )
        eval_unresolvable = bundle["thesis_watch_evaluations"].get_by_signal(
            unresolvable_thesis.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id,
        )
        self.assertEqual(eval_match.result, ThesisWatchOutcome.TRIGGER_REEVALUATION)
        self.assertEqual(eval_match.reason_code, ThesisWatchReasonCode.METRIC_MATCH)
        self.assertEqual(eval_unresolvable.result, ThesisWatchOutcome.UNKNOWN_RELEVANCE)
        self.assertEqual(eval_unresolvable.reason_code, ThesisWatchReasonCode.GROUNDING_UNRESOLVABLE)

    def test_forked_lineage_creates_one_evaluation_per_structural_head(self) -> None:
        bundle = _new_promotion_bundle()
        t1, t2 = utc(2026, 6, 1), utc(2026, 6, 2)
        root = build_ungrounded_thesis_version(bundle, "TV-1", as_of=t1, company_id="COMPANY-1")
        head_a = build_next_thesis_version(bundle, "TV-2A", previous_thesis=root, as_of=t2)
        head_b = build_next_thesis_version(bundle, "TV-2B", previous_thesis=root, as_of=t2)
        candidate_as_of = utc(2026, 6, 20)
        _seed_metric(bundle, metric_id="ORDERS", q2_available_at=candidate_as_of - dt.timedelta(days=1))

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="ORDERS",
            change_family=ChangeFamily.ORDERS, as_of=candidate_as_of,
        )

        eval_a = bundle["thesis_watch_evaluations"].get_by_signal(head_a.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id)
        eval_b = bundle["thesis_watch_evaluations"].get_by_signal(head_b.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id)
        eval_root = bundle["thesis_watch_evaluations"].get_by_signal(root.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id)
        self.assertIsNotNone(eval_a)
        self.assertIsNotNone(eval_b)
        self.assertIsNone(eval_root)  # root is superseded within its own lineage -- not a head

    def test_unrelated_thesis_lineage_receives_no_evaluation(self) -> None:
        bundle = _new_promotion_bundle()
        thesis_as_of = utc(2026, 6, 1)
        unrelated = build_ungrounded_thesis_version(bundle, "TV-UNRELATED", as_of=thesis_as_of, company_id="COMPANY-OTHER", security_id="SEC-OTHER")
        candidate_as_of = utc(2026, 6, 20)
        _seed_metric(bundle, metric_id="ORDERS", q2_available_at=candidate_as_of - dt.timedelta(days=1))

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="ORDERS",
            change_family=ChangeFamily.ORDERS, as_of=candidate_as_of,
        )

        self.assertIsNone(bundle["thesis_watch_evaluations"].get_by_signal(
            unrelated.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id,
        ))

    def test_zero_selected_heads_is_valid_and_produces_no_error(self) -> None:
        bundle = _new_promotion_bundle()
        candidate_as_of = utc(2026, 6, 20)
        _seed_metric(bundle, metric_id="ORDERS", q2_available_at=candidate_as_of - dt.timedelta(days=1))

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="ORDERS",
            change_family=ChangeFamily.ORDERS, as_of=candidate_as_of,
        )
        self.assertEqual(candidate.status, CandidateStatus.PROMOTED)  # no exception raised despite zero heads

    def test_non_promoted_candidate_does_not_enter_thesis_watch(self) -> None:
        bundle = _new_promotion_bundle(materiality_rule=_always_not_material)
        thesis_as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(
            bundle, "TV-1", as_of=thesis_as_of, grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        )
        candidate_as_of = utc(2026, 6, 20)
        _seed_metric(bundle, metric_id="ORDERS", q2_available_at=candidate_as_of - dt.timedelta(days=1))

        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="ORDERS",
            change_family=ChangeFamily.ORDERS, as_of=candidate_as_of,
        )

        self.assertEqual(candidate.status, CandidateStatus.REJECTED)
        self.assertIsNone(bundle["thesis_watch_evaluations"].get_by_signal(
            thesis.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id,
        ))

    def test_thesis_version_remains_immutable_and_no_new_version_is_created(self) -> None:
        bundle = _new_promotion_bundle()
        thesis_as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(
            bundle, "TV-1", as_of=thesis_as_of, grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        )
        before = bundle["thesis_versions"].for_company("COMPANY-1")
        candidate_as_of = utc(2026, 6, 20)
        _seed_metric(bundle, metric_id="ORDERS", q2_available_at=candidate_as_of - dt.timedelta(days=1))
        bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="ORDERS",
            change_family=ChangeFamily.ORDERS, as_of=candidate_as_of,
        )
        after = bundle["thesis_versions"].for_company("COMPANY-1")
        self.assertEqual(before, after)
        self.assertEqual(len(after), 1)
        self.assertIs(after[0], thesis)

    def test_no_portfolio_object_is_referenced_by_the_integration_module(self) -> None:
        import investment_engine.thesis_watch.caller_integration as module

        with open(module.__file__, encoding="utf-8") as handle:
            source = handle.read()
        for forbidden in ("PortfolioSnapshot", "HumanDecision", "AnalysisTask", "CognitionAssignment", "AttentionQueue"):
            self.assertNotIn(forbidden, source)


class IdempotentReplayTests(unittest.TestCase):
    def test_invoking_the_integration_twice_for_the_same_candidate_does_not_duplicate(self) -> None:
        bundle = _new_promotion_bundle()
        thesis_as_of = utc(2026, 6, 1)
        thesis, _ = build_grounded_thesis_version(
            bundle, "TV-1", as_of=thesis_as_of, grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        )
        candidate_as_of = utc(2026, 6, 20)
        _seed_metric(bundle, metric_id="ORDERS", q2_available_at=candidate_as_of - dt.timedelta(days=1))
        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="ORDERS",
            change_family=ChangeFamily.ORDERS, as_of=candidate_as_of,
        )

        # The engine's own evaluate() call already invoked the integration once
        # (via _build_and_store). Re-invoke it directly a second time with the
        # SAME already-stored candidate -- simulating a legitimate retry of the
        # same promotion path -- and confirm no exception and no duplicate.
        first = bundle["thesis_watch_evaluations"].get_by_signal(
            thesis.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id,
        )
        second_call_results = bundle["thesis_watch_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=candidate_as_of,
            mode=AsOfMode.OPERATIONAL_REPLAY, recorded_at=candidate.detected_at,
        )
        self.assertEqual(len(second_call_results), 1)
        self.assertIs(second_call_results[0], first)

    def test_pit_replay_uses_the_historical_head_set_not_todays(self) -> None:
        bundle = _new_promotion_bundle()
        t1, t2 = utc(2026, 6, 1), utc(2026, 6, 2)
        v1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=t1, company_id="COMPANY-1")
        candidate_as_of = utc(2026, 6, 20)
        _seed_metric(bundle, metric_id="ORDERS", q2_available_at=candidate_as_of - dt.timedelta(days=1))
        candidate = bundle["engine"].evaluate(
            company_id="COMPANY-1", security_id="SEC-1", metric_id="ORDERS",
            change_family=ChangeFamily.ORDERS, as_of=candidate_as_of,
        )
        eval_v1_first = bundle["thesis_watch_evaluations"].get_by_signal(
            v1.thesis_version_id, ThesisWatchSignalType.CHANGE_CANDIDATE, candidate.candidate_id,
        )
        self.assertIsNotNone(eval_v1_first)

        # A LATER version supersedes v1 within its own lineage, recorded AFTER
        # candidate_as_of. Replaying the SAME historical as_of must still only
        # ever have selected v1 -- confirmed by re-invoking directly at the
        # same historical as_of and getting the identical, already-persisted result.
        build_next_thesis_version(bundle, "TV-2", previous_thesis=v1, as_of=t2 + dt.timedelta(days=30))
        replayed = bundle["thesis_watch_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=candidate_as_of,
            mode=AsOfMode.OPERATIONAL_REPLAY, recorded_at=candidate.detected_at,
        )
        self.assertEqual(len(replayed), 1)
        self.assertIs(replayed[0], eval_v1_first)


if __name__ == "__main__":
    unittest.main()
