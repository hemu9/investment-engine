"""Tests for the Open-World Discovery prospective evaluation harness, per
docs/OPEN_WORLD_DISCOVERY_EVALUATION_DESIGN.md. Uses hand-built,
explicitly-synthetic SourceDocuments/SourceChunks -- these tests prove
the harness's mechanics only; they are not, and must never be presented
as, a real evaluation of Open-World Discovery's usefulness (design doc §0).
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.open_world_discovery import (
    CrossProcessMatchJudgment,
    DelayedOutcomeJudgment,
    EvaluationCase,
    EvaluationProcess,
    ImmediateQualityDimension,
    ImmediateQualityJudgment,
    JudgmentValue,
    MatchJudgmentValue,
    MissAttribution,
    MissAttributionRecord,
    compute_funnel_metrics,
    run_comparison_case,
)
from investment_engine.open_world_discovery.state_inception import StateInceptionExtractionInputs
from investment_engine.point_in_time.errors import ProvenanceError
from tests.open_world_discovery.fixtures import make_chunk, make_document, new_open_world_bundle, utc

_CASE_KWARGS = dict(
    methodology_version="methodology_v2.4",
    structured_model_name="structured-llm", structured_model_version="v1", structured_prompt_version="sp1",
    baseline_model_name="baseline-llm", baseline_model_version="v1", baseline_prompt_version="bp1",
)


def _add_document(bundle, document_version_id="DOC-1", *, as_of=None, source_type="EARNINGS_RELEASE"):
    as_of = as_of or utc(2026, 1, 1)
    document = make_document(
        document_version_id, "Some source text.", publicly_available_at=as_of, ingested_at=as_of, recorded_at=as_of,
        source_type=source_type,
    )
    bundle["documents"].add(document)
    return document


class OneEachSemanticFn:
    """A deterministic stub for BOTH the structured and baseline paths --
    each proposes exactly one observation, with visibly different text so
    a test can tell which path produced which output."""

    def __init__(self, text: str) -> None:
        self._text = text

    def __call__(self, inputs):
        key = "leads" if isinstance(inputs, StateInceptionExtractionInputs) else "observations"
        field = "claimed_state" if key == "leads" else "claimed_development"
        return {key: [{field: self._text}]}


class ZeroObservationsSemanticFn:
    def __call__(self, inputs):
        key = "leads" if isinstance(inputs, StateInceptionExtractionInputs) else "observations"
        return {key: []}


class TwoObservationsSemanticFn:
    def __call__(self, inputs):
        if isinstance(inputs, StateInceptionExtractionInputs):
            return {"leads": [{"claimed_state": "First structured observation."}, {"claimed_state": "Second structured observation."}]}
        return {"observations": [{"claimed_development": "First baseline observation."}, {"claimed_development": "Second baseline observation."}]}


def _new_case(**overrides):
    defaults = dict(
        case_id="CASE-1", document_version_id="DOC-1", offered_chunk_ids=(), pit_cutoff=utc(2026, 1, 5),
    )
    defaults.update(_CASE_KWARGS)
    defaults.update(overrides)
    return EvaluationCase(**defaults)


class RunComparisonCaseTests(unittest.TestCase):
    def test_both_processes_receive_the_same_document(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle, as_of=utc(2026, 1, 1))
        case = _new_case()
        run = run_comparison_case(
            case, documents=bundle["documents"], chunks=bundle["chunks"],
            structured_semantic_fn=OneEachSemanticFn("A structured observation."),
            baseline_semantic_fn=OneEachSemanticFn("A baseline observation."),
            recorded_at=utc(2026, 1, 6),
        )
        self.assertEqual(len(run.structured_leads), 1)
        self.assertEqual(len(run.baseline_observations), 1)
        self.assertEqual(run.structured_leads[0].supporting_evidence[0].source_id, document.document_version_id)
        self.assertEqual(run.baseline_observations[0].supporting_evidence[0].source_id, document.document_version_id)

    def test_document_published_after_pit_cutoff_is_rejected(self) -> None:
        bundle = new_open_world_bundle()
        _add_document(bundle, as_of=utc(2026, 2, 1))
        case = _new_case(pit_cutoff=utc(2026, 1, 1))
        with self.assertRaises(ProvenanceError):
            run_comparison_case(
                case, documents=bundle["documents"], chunks=bundle["chunks"],
                structured_semantic_fn=ZeroObservationsSemanticFn(), baseline_semantic_fn=ZeroObservationsSemanticFn(),
                recorded_at=utc(2026, 2, 2),
            )

    def test_chunk_published_after_pit_cutoff_is_rejected(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle, as_of=utc(2026, 1, 1))
        make_chunk(bundle, "CHUNK-1", document_version_id=document.document_version_id, publicly_available_at=utc(2026, 2, 1))
        case = _new_case(offered_chunk_ids=("CHUNK-1",), pit_cutoff=utc(2026, 1, 15))
        with self.assertRaises(ProvenanceError):
            run_comparison_case(
                case, documents=bundle["documents"], chunks=bundle["chunks"],
                structured_semantic_fn=ZeroObservationsSemanticFn(), baseline_semantic_fn=ZeroObservationsSemanticFn(),
                recorded_at=utc(2026, 2, 2),
            )

    def test_zero_one_n_outputs_are_all_valid_for_both_processes(self) -> None:
        bundle = new_open_world_bundle()
        _add_document(bundle, "DOC-ZERO", as_of=utc(2026, 1, 1))
        _add_document(bundle, "DOC-ONE", as_of=utc(2026, 1, 1))
        _add_document(bundle, "DOC-TWO", as_of=utc(2026, 1, 1))

        zero_run = run_comparison_case(
            _new_case(case_id="C-0", document_version_id="DOC-ZERO"),
            documents=bundle["documents"], chunks=bundle["chunks"],
            structured_semantic_fn=ZeroObservationsSemanticFn(), baseline_semantic_fn=ZeroObservationsSemanticFn(),
            recorded_at=utc(2026, 1, 6),
        )
        one_run = run_comparison_case(
            _new_case(case_id="C-1", document_version_id="DOC-ONE"),
            documents=bundle["documents"], chunks=bundle["chunks"],
            structured_semantic_fn=OneEachSemanticFn("x"), baseline_semantic_fn=OneEachSemanticFn("y"),
            recorded_at=utc(2026, 1, 6),
        )
        two_run = run_comparison_case(
            _new_case(case_id="C-2", document_version_id="DOC-TWO"),
            documents=bundle["documents"], chunks=bundle["chunks"],
            structured_semantic_fn=TwoObservationsSemanticFn(), baseline_semantic_fn=TwoObservationsSemanticFn(),
            recorded_at=utc(2026, 1, 6),
        )
        self.assertEqual((len(zero_run.structured_leads), len(zero_run.baseline_observations)), (0, 0))
        self.assertEqual((len(one_run.structured_leads), len(one_run.baseline_observations)), (1, 1))
        self.assertEqual((len(two_run.structured_leads), len(two_run.baseline_observations)), (2, 2))

    def test_shared_evidence_can_support_multiple_structured_leads(self) -> None:
        bundle = new_open_world_bundle()
        document = _add_document(bundle, as_of=utc(2026, 1, 1))
        chunk = make_chunk(bundle, "CHUNK-1", document_version_id=document.document_version_id, publicly_available_at=utc(2026, 1, 1))

        class _TwoLeadsSameChunk:
            def __call__(self, inputs):
                if isinstance(inputs, StateInceptionExtractionInputs):
                    return {"leads": [
                        {"claimed_state": "First.", "chunk_id": chunk.chunk_id},
                        {"claimed_state": "Second.", "chunk_id": chunk.chunk_id},
                    ]}
                return {"observations": []}

        run = run_comparison_case(
            _new_case(offered_chunk_ids=(chunk.chunk_id,)),
            documents=bundle["documents"], chunks=bundle["chunks"],
            structured_semantic_fn=_TwoLeadsSameChunk(), baseline_semantic_fn=ZeroObservationsSemanticFn(),
            recorded_at=utc(2026, 1, 6),
        )
        self.assertEqual(len(run.structured_leads), 2)
        self.assertTrue(all(lead.supporting_evidence[0].source_chunk_id == chunk.chunk_id for lead in run.structured_leads))

    def test_exact_replay_is_deterministic(self) -> None:
        bundle = new_open_world_bundle()
        _add_document(bundle, as_of=utc(2026, 1, 1))
        case = _new_case()
        first = run_comparison_case(
            case, documents=bundle["documents"], chunks=bundle["chunks"],
            structured_semantic_fn=OneEachSemanticFn("A structured observation."),
            baseline_semantic_fn=OneEachSemanticFn("A baseline observation."),
            recorded_at=utc(2026, 1, 6),
        )
        second = run_comparison_case(
            case, documents=bundle["documents"], chunks=bundle["chunks"],
            structured_semantic_fn=OneEachSemanticFn("A structured observation."),
            baseline_semantic_fn=OneEachSemanticFn("A baseline observation."),
            recorded_at=utc(2026, 1, 7),  # different recorded_at -- must not change identity
        )
        self.assertEqual(first.structured_leads[0].open_world_discovery_lead_id, second.structured_leads[0].open_world_discovery_lead_id)
        self.assertEqual(first.baseline_observations[0].baseline_observation_id, second.baseline_observations[0].baseline_observation_id)


class BaselineObservationTests(unittest.TestCase):
    def test_baseline_requires_evidence(self) -> None:
        with self.assertRaises(ValueError):
            from investment_engine.open_world_discovery import BaselineObservation
            BaselineObservation(
                baseline_observation_id="B-1", methodology_version="methodology_v2.4",
                company_id=None, security_id=None, claimed_development="Something.",
                supporting_evidence=(), publicly_available_at=utc(2026, 1, 1),
                ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1),
                model_name="m", model_version="v1", prompt_version="p1", input_hash="h1",
            )

    def test_baseline_is_never_an_open_world_discovery_lead(self) -> None:
        from investment_engine.open_world_discovery import BaselineObservation, OpenWorldDiscoveryLead
        self.assertFalse(issubclass(BaselineObservation, OpenWorldDiscoveryLead))
        self.assertFalse(issubclass(OpenWorldDiscoveryLead, BaselineObservation))


class JudgmentImmutabilityTests(unittest.TestCase):
    def test_match_judgment_does_not_alter_the_production_lead(self) -> None:
        bundle = new_open_world_bundle()
        _add_document(bundle, as_of=utc(2026, 1, 1))
        case = _new_case()
        run = run_comparison_case(
            case, documents=bundle["documents"], chunks=bundle["chunks"],
            structured_semantic_fn=OneEachSemanticFn("A structured observation."),
            baseline_semantic_fn=OneEachSemanticFn("A baseline observation."),
            recorded_at=utc(2026, 1, 6),
        )
        lead = run.structured_leads[0]
        before = (lead.open_world_discovery_lead_id, lead.claimed_state, lead.supporting_evidence)

        CrossProcessMatchJudgment(
            judgment_id="M-1", case_id=case.case_id, structured_lead_id=lead.open_world_discovery_lead_id,
            baseline_observation_id=run.baseline_observations[0].baseline_observation_id,
            match=MatchJudgmentValue.MATCH, rationale="Same underlying development.", recorded_at=utc(2026, 1, 7),
        )

        after = (lead.open_world_discovery_lead_id, lead.claimed_state, lead.supporting_evidence)
        self.assertEqual(before, after)

    def test_match_judgment_requires_at_least_one_side(self) -> None:
        with self.assertRaises(ValueError):
            CrossProcessMatchJudgment(
                judgment_id="M-1", case_id="CASE-1", structured_lead_id=None, baseline_observation_id=None,
                match=MatchJudgmentValue.UNCERTAIN, rationale=None, recorded_at=utc(2026, 1, 7),
            )

    def test_not_evaluable_is_a_preserved_value_not_coerced(self) -> None:
        judgment = ImmediateQualityJudgment(
            judgment_id="J-1", case_id="CASE-1", process=EvaluationProcess.STRUCTURED, observation_id="LEAD-1",
            dimension=ImmediateQualityDimension.PLAUSIBLE_ECONOMIC_RELEVANCE, value=JudgmentValue.NOT_EVALUABLE,
            rationale="Insufficient information to judge economic relevance yet.", recorded_at=utc(2026, 1, 7),
        )
        self.assertEqual(judgment.value, JudgmentValue.NOT_EVALUABLE)

    def test_delayed_judgment_never_touches_immediate_judgment_fields(self) -> None:
        immediate = ImmediateQualityJudgment(
            judgment_id="J-1", case_id="CASE-1", process=EvaluationProcess.STRUCTURED, observation_id="LEAD-1",
            dimension=ImmediateQualityDimension.SUPPORTED_BY_SOURCE, value=JudgmentValue.TRUE,
            rationale=None, recorded_at=utc(2026, 1, 6),
        )
        DelayedOutcomeJudgment(
            judgment_id="J-2", case_id="CASE-1", process=EvaluationProcess.STRUCTURED, observation_id="LEAD-1",
            later_proved_material=JudgmentValue.FALSE, rationale="Never materialized.", evaluated_at=utc(2026, 6, 1),
        )
        # The immediate judgment is untouched by the existence of a later, separate delayed one.
        self.assertEqual(immediate.value, JudgmentValue.TRUE)
        self.assertEqual(immediate.recorded_at, utc(2026, 1, 6))


class FunnelMetricsTests(unittest.TestCase):
    def test_denominators_include_unjudged_observations(self) -> None:
        judgments = [
            ImmediateQualityJudgment(
                judgment_id="J-1", case_id="CASE-1", process=EvaluationProcess.STRUCTURED, observation_id="LEAD-1",
                dimension=ImmediateQualityDimension.SUPPORTED_BY_SOURCE, value=JudgmentValue.TRUE,
                rationale=None, recorded_at=utc(2026, 1, 6),
            ),
        ]
        # LEAD-2 has no judgment recorded at all -- it must still count in the denominator.
        metrics = compute_funnel_metrics(
            EvaluationProcess.STRUCTURED, document_version_ids=("DOC-1",), observation_ids=("LEAD-1", "LEAD-2"),
            immediate_judgments=judgments,
        )
        self.assertEqual(metrics.raw_observations_surfaced, 2)
        self.assertEqual(metrics.evidence_supported_observations, 1)

    def test_not_evaluable_counted_separately_not_folded_into_true_or_false(self) -> None:
        judgments = [
            ImmediateQualityJudgment(
                judgment_id=f"J-{i}", case_id="CASE-1", process=EvaluationProcess.STRUCTURED, observation_id=f"LEAD-{i}",
                dimension=ImmediateQualityDimension.PLAUSIBLE_ECONOMIC_RELEVANCE, value=value,
                rationale=None, recorded_at=utc(2026, 1, 6),
            )
            for i, value in enumerate([JudgmentValue.TRUE, JudgmentValue.FALSE, JudgmentValue.NOT_EVALUABLE])
        ]
        metrics = compute_funnel_metrics(
            EvaluationProcess.STRUCTURED, document_version_ids=("DOC-1",), observation_ids=("LEAD-0", "LEAD-1", "LEAD-2"),
            immediate_judgments=judgments,
        )
        self.assertEqual(metrics.unresolved_by_dimension[ImmediateQualityDimension.PLAUSIBLE_ECONOMIC_RELEVANCE], 1)
        self.assertEqual(metrics.raw_observations_surfaced, 3)

    def test_process_filtering_does_not_mix_structured_and_baseline_judgments(self) -> None:
        judgments = [
            ImmediateQualityJudgment(
                judgment_id="J-S", case_id="CASE-1", process=EvaluationProcess.STRUCTURED, observation_id="LEAD-1",
                dimension=ImmediateQualityDimension.SUPPORTED_BY_SOURCE, value=JudgmentValue.TRUE,
                rationale=None, recorded_at=utc(2026, 1, 6),
            ),
            ImmediateQualityJudgment(
                judgment_id="J-B", case_id="CASE-1", process=EvaluationProcess.BASELINE, observation_id="OBS-1",
                dimension=ImmediateQualityDimension.SUPPORTED_BY_SOURCE, value=JudgmentValue.TRUE,
                rationale=None, recorded_at=utc(2026, 1, 6),
            ),
        ]
        structured_metrics = compute_funnel_metrics(
            EvaluationProcess.STRUCTURED, document_version_ids=("DOC-1",), observation_ids=("LEAD-1",),
            immediate_judgments=judgments,
        )
        baseline_metrics = compute_funnel_metrics(
            EvaluationProcess.BASELINE, document_version_ids=("DOC-1",), observation_ids=("OBS-1",),
            immediate_judgments=judgments,
        )
        self.assertEqual(structured_metrics.evidence_supported_observations, 1)
        self.assertEqual(baseline_metrics.evidence_supported_observations, 1)

    def test_later_material_fields_are_none_when_no_layer_b_data_supplied(self) -> None:
        # "no data yet" must never be confused with "zero" (design doc §9).
        metrics = compute_funnel_metrics(
            EvaluationProcess.STRUCTURED, document_version_ids=("DOC-1",), observation_ids=("LEAD-1",),
        )
        self.assertIsNone(metrics.later_material_observations)
        self.assertIsNone(metrics.later_material_not_yet_evaluable)

    def test_later_material_counts_are_computed_when_layer_b_data_exists(self) -> None:
        delayed = [
            DelayedOutcomeJudgment(
                judgment_id="D-1", case_id="CASE-1", process=EvaluationProcess.STRUCTURED, observation_id="LEAD-1",
                later_proved_material=JudgmentValue.TRUE, rationale=None, evaluated_at=utc(2026, 6, 1),
            ),
            DelayedOutcomeJudgment(
                judgment_id="D-2", case_id="CASE-1", process=EvaluationProcess.STRUCTURED, observation_id="LEAD-2",
                later_proved_material=JudgmentValue.NOT_EVALUABLE, rationale=None, evaluated_at=utc(2026, 6, 1),
            ),
        ]
        metrics = compute_funnel_metrics(
            EvaluationProcess.STRUCTURED, document_version_ids=("DOC-1",), observation_ids=("LEAD-1", "LEAD-2"),
            delayed_judgments=delayed,
        )
        self.assertEqual(metrics.later_material_observations, 1)
        self.assertEqual(metrics.later_material_not_yet_evaluable, 1)


class MissAttributionTests(unittest.TestCase):
    def test_all_eight_attribution_values_are_constructible(self) -> None:
        for attribution in MissAttribution:
            record = MissAttributionRecord(
                record_id=f"M-{attribution.value}", case_id="CASE-1",
                later_important_development="A hypothetical later-important development.",
                attribution=attribution, rationale=None, recorded_at=utc(2026, 6, 1),
            )
            self.assertEqual(record.attribution, attribution)


class NoForbiddenBoundaryTests(unittest.TestCase):
    def test_no_promotion_rejection_attention_causal_or_portfolio_functionality(self) -> None:
        import investment_engine.open_world_discovery.evaluation as module

        forbidden = (
            "PROMOTED_TO_RESEARCH", "REJECTED", "AttentionQueue", "CausalAnalyst",
            "ThesisWatchPromotionIntegration", "ChangeDiscoveryEngine", "PortfolioSnapshot",
            "HumanDecision", "AnalysisTask", "CognitionAssignment",
        )
        for name in forbidden:
            self.assertFalse(hasattr(module, name), f"{name!r} unexpectedly importable from {module.__name__!r}")


if __name__ == "__main__":
    unittest.main()
