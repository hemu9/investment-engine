"""Fixtures for Thesis Watch (`thesis_watch.evaluation`) tests. Builds
on `tests/thesis/fixtures.py`'s full `ThesisVersion` object graph -- no
separate bundle composition is needed for that part.

Adds one thing no existing fixture provides: a "grounded" `ChangeCandidate`
+ `CausalAnalysis` pair, since the existing shared `CausalAnalysis`
fixture (`tests/research/adversarial_fixtures.make_causal_analysis`)
hardcodes `change_candidate_id=None`/`ObservedChangeProvenance.LLM_DESCRIBED`.
Thesis Watch's `ChangeCandidate` path specifically needs a real,
resolvable causal-grounding chain to exercise (direct construction here,
mirroring `causal_analyst.py`'s own deterministic construction path,
lines 503-508: `change_family`/`metric_id` copied verbatim from the real
`ChangeCandidate`) -- matching this codebase's own precedent of
constructing a fixture object directly when a test needs fields the
shared fixture does not expose (see `fixtures_validated_asymmetry.
make_survival_assessment`'s own docstring for the identical rationale).
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.change_discovery import (
    CandidateStatus,
    ChangeCandidate,
    ChangeFamily,
    ComparabilityStatus,
    Direction,
    EvidenceQuality,
    MaterialityStatus,
    NoveltyStatus,
    PersistenceHypothesis,
)
from investment_engine.forecasts import (
    CatalystAlignmentState,
    ConfirmabilityState,
    MispricingState,
    ValidatedAsymmetryAssessment,
)
from investment_engine.forecasts.validated_asymmetry import classify_validated_asymmetry
from investment_engine.research import CausalAnalysis, CausalEdge, ObservedChange, ObservedChangeProvenance, PossibleCause, SurvivalStatus
from investment_engine.research.validation import ValidationDimension, resolve_validation_profile
from investment_engine.underwriting import PayoffState

from tests.forecasts.fixtures_validated_asymmetry import make_survival_assessment
from tests.thesis.fixtures import make_thesis_version, new_thesis_bundle, utc
from tests.underwriting.fixtures import add_fact_claim, make_payoff_assessment, make_scenario_set

__all__ = [
    "utc",
    "new_thesis_watch_bundle",
    "make_change_candidate",
    "make_grounded_causal_analysis",
    "make_ungrounded_causal_analysis",
    "build_grounded_thesis_version",
    "build_ungrounded_thesis_version",
    "build_next_thesis_version",
]


def new_thesis_watch_bundle():
    return new_thesis_bundle()


def make_change_candidate(
    bundle, candidate_id: str, *, company_id: str = "COMPANY-1", security_id: str = "SEC-1",
    metric_id: str = "ORDERS", change_family: ChangeFamily = ChangeFamily.ORDERS,
    status: CandidateStatus = CandidateStatus.PROMOTED, evaluation_as_of: dt.datetime,
    change_summary: str = "Fixture-generated change.",
) -> ChangeCandidate:
    candidate = ChangeCandidate(
        candidate_id=candidate_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id, metric_id=metric_id, change_family=change_family,
        change_summary=change_summary,
        detected_at=evaluation_as_of, event_time=evaluation_as_of, publicly_available_at=evaluation_as_of,
        evaluation_as_of=evaluation_as_of,
        current_state=None, prior_state=None, historical_baselines=(),
        comparability_status=ComparabilityStatus.UNKNOWN, magnitude=None, direction=Direction.INCREASE,
        persistence_hypothesis=PersistenceHypothesis.UNKNOWN, novelty=NoveltyStatus.UNKNOWN,
        primary_source_ids=(), secondary_source_ids=(), evidence_quality=EvidenceQuality.UNKNOWN,
        materiality_status=MaterialityStatus.NEEDS_RESEARCH, data_health_status=None,
        status=status,
    )
    bundle["change_candidates"].add(candidate)
    return candidate


def make_grounded_causal_analysis(
    bundle, analysis_id: str, *, grounding_candidate: ChangeCandidate, company_id: str = "COMPANY-1",
    security_id: Optional[str] = "SEC-1", as_of_time: dt.datetime,
) -> CausalAnalysis:
    """A real `CausalAnalysis` whose `change_candidate_id` resolves to
    `grounding_candidate`, and whose `observed_change` copies its
    `metric_id`/`change_family` verbatim -- exactly what
    `causal_analyst.py`'s one production construction path does when a
    real `ChangeCandidate` is supplied."""
    claim = add_fact_claim(
        bundle, f"{analysis_id}-CLAIM-1", f"{analysis_id}-DOC-1", "Orders grew 20% QoQ.",
        company_id=company_id, security_id=security_id, publicly_available_at=as_of_time,
    )
    edge = CausalEdge(
        edge_id=f"{analysis_id}-EDGE-1", run_id="fixture-run", methodology_version="methodology_v2.2",
        from_node="ORDERS_INCREASE", to_node="REVENUE_GROWTH", relationship="drives", direction=Direction.INCREASE,
        evidence_ids=(claim.claim_id,), contradictory_evidence_ids=(),
        confidence=0.6, falsification_condition="Orders growth reverses within two quarters.",
    )
    cause = PossibleCause(cause_id=f"{analysis_id}-CAUSE-1", description="Durable demand increase.", edges=(edge,))
    analysis = CausalAnalysis(
        analysis_id=analysis_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        change_candidate_id=grounding_candidate.candidate_id, event_repricing_id=None,
        observed_change=ObservedChange(
            description="Orders increased 20% QoQ.", provenance=ObservedChangeProvenance.PHASE_2_CHANGE_CANDIDATE,
            change_candidate_id=grounding_candidate.candidate_id,
            change_family=grounding_candidate.change_family.value, metric_id=grounding_candidate.metric_id,
        ),
        possible_causes=(cause,), preferred_cause_id=None, preferred_explanation_rationale=None,
        persistence=None, financial_consequences=None, unknowns=(),
        as_of_time=as_of_time, detected_at=as_of_time, ingested_at=as_of_time, recorded_at=as_of_time,
    )
    bundle["analyses"].add(analysis)
    return analysis


def make_ungrounded_causal_analysis(
    bundle, analysis_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    as_of_time: dt.datetime,
) -> CausalAnalysis:
    """A real `CausalAnalysis` with `change_candidate_id=None`
    (`ObservedChangeProvenance.LLM_DESCRIBED`) -- the grounding-
    unresolvable case (docs/ENGINE_SPEC.md §46.1)."""
    claim = add_fact_claim(
        bundle, f"{analysis_id}-CLAIM-1", f"{analysis_id}-DOC-1", "Orders grew 20% QoQ.",
        company_id=company_id, security_id=security_id, publicly_available_at=as_of_time,
    )
    edge = CausalEdge(
        edge_id=f"{analysis_id}-EDGE-1", run_id="fixture-run", methodology_version="methodology_v2.2",
        from_node="ORDERS_INCREASE", to_node="REVENUE_GROWTH", relationship="drives", direction=Direction.INCREASE,
        evidence_ids=(claim.claim_id,), contradictory_evidence_ids=(),
        confidence=0.6, falsification_condition="Orders growth reverses within two quarters.",
    )
    cause = PossibleCause(cause_id=f"{analysis_id}-CAUSE-1", description="Durable demand increase.", edges=(edge,))
    analysis = CausalAnalysis(
        analysis_id=analysis_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id, change_candidate_id=None, event_repricing_id=None,
        observed_change=ObservedChange(description="Orders increased 20% QoQ.", provenance=ObservedChangeProvenance.LLM_DESCRIBED),
        possible_causes=(cause,), preferred_cause_id=None, preferred_explanation_rationale=None,
        persistence=None, financial_consequences=None, unknowns=(),
        as_of_time=as_of_time, detected_at=as_of_time, ingested_at=as_of_time, recorded_at=as_of_time,
    )
    bundle["analyses"].add(analysis)
    return analysis


def _empty_profile():
    return resolve_validation_profile(None, [])


def _finish_thesis_from_causal_analysis(
    bundle, *, thesis_version_id: str, causal_analysis_id: str, company_id: str, security_id: Optional[str],
    scenario_set_id: str, as_of: dt.datetime, thesis_id: Optional[str] = None,
    previous_thesis_version_id: Optional[str] = None,
):
    """The smallest real object graph a `ThesisVersion` can legally
    reference on top of an already-built `CausalAnalysis` -- mirrors
    `tests/thesis/test_thesis_version.py`'s own
    `_build_minimal_thesis_ingredients` exactly (an UNKNOWN-survival
    `ValidatedAsymmetryAssessment` refuses at `classify_validated_
    asymmetry`'s first gate, so no payoff/validation/mispricing/
    confirmability/catalyst evidence is needed to make it internally
    consistent)."""
    scenario_set = make_scenario_set(
        bundle, scenario_set_id, causal_analysis_id=causal_analysis_id, company_id=company_id,
        security_id=security_id, as_of=as_of,
    )
    payoff = make_payoff_assessment(
        bundle, f"{scenario_set_id}-PA", scenario_set_id=scenario_set_id, as_of=as_of,
        state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE,
        compared_branch_valuation_ranges={}, scenario_completeness_assessment_id=None,
        rationale="No completeness review on file yet.",
    )
    survival = make_survival_assessment(
        bundle, f"{scenario_set_id}-SURV", company_id=company_id, security_id=security_id,
        as_of_time=as_of, survival_status=SurvivalStatus.UNKNOWN,
    )
    outcome = classify_validated_asymmetry(
        survival_state=SurvivalStatus.UNKNOWN, is_self_funding=None, payoff_state=payoff.state,
        omitted_risk_cap_applies=False, required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND}),
        validation_profile=_empty_profile(), mispricing_state=MispricingState.NOT_ASSESSED,
        confirmability_state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED,
        catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED,
    )
    vaa_id = f"{scenario_set_id}-VAA"
    vaa = ValidatedAsymmetryAssessment(
        assessment_id=vaa_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        survival_assessment_id=survival.assessment_id, payoff_assessment_id=payoff.payoff_assessment_id,
        external_validation_assessment_id=None, expectations_interpretation_id=None,
        required_validation_dimensions=frozenset({ValidationDimension.COMMERCIAL_DEMAND}),
        validation_dimension_rationale="Thesis depends on continued enterprise demand.",
        survival_state=SurvivalStatus.UNKNOWN, is_self_funding=None, payoff_state=payoff.state,
        omitted_risk_cap_applies=False, validation_profile=_empty_profile(), mispricing_state=MispricingState.NOT_ASSESSED,
        confirmability_state=ConfirmabilityState.NO_CONFIRMATION_PATH_RECORDED, contributing_forecast_ids=(),
        contributing_expected_event_ids=(), catalyst_alignment_state=CatalystAlignmentState.NOT_ESTABLISHED,
        outcome=outcome, as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    bundle["validated_asymmetry_assessments"].add(vaa)
    return make_thesis_version(
        bundle, thesis_version_id, thesis_id=thesis_id, previous_thesis_version_id=previous_thesis_version_id,
        company_id=company_id, security_id=security_id, scenario_set_id=scenario_set_id,
        validated_asymmetry_assessment_id=vaa_id, as_of=as_of,
    )


def build_grounded_thesis_version(
    bundle, thesis_version_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    grounding_metric_id: str = "ORDERS", grounding_change_family: ChangeFamily = ChangeFamily.ORDERS,
    as_of: dt.datetime, grounding_candidate_id: Optional[str] = None, causal_analysis_id: Optional[str] = None,
    scenario_set_id: Optional[str] = None, grounding_evaluation_as_of: Optional[dt.datetime] = None,
    causal_analysis_as_of: Optional[dt.datetime] = None,
):
    """A full, real `ThesisVersion` whose causal-grounding chain
    (`scenario_set_id -> ScenarioSet.causal_analysis_id ->
    CausalAnalysis.change_candidate_id`) resolves to a real, PROMOTED
    `ChangeCandidate` with the given `metric_id`/`change_family` --
    the object graph Thesis Watch's `ChangeCandidate` relevance rule
    (docs/ENGINE_SPEC.md §46.1) actually walks. Returns
    `(thesis_version, grounding_candidate)`.

    `grounding_evaluation_as_of`/`causal_analysis_as_of` default to a
    naturally staggered chain (candidate before analysis before
    scenario_set/thesis, per the referential PIT ordering every
    repository in this chain enforces) but may be overridden -- e.g. to
    `as_of` itself, for a test that needs the grounding candidate's own
    `detected_at` to coincide exactly with the thesis's `recorded_at`."""
    grounding_candidate_id = grounding_candidate_id or f"{thesis_version_id}-GROUNDING-CANDIDATE"
    causal_analysis_id = causal_analysis_id or f"{thesis_version_id}-CA"
    scenario_set_id = scenario_set_id or f"{thesis_version_id}-SS"
    grounding_evaluation_as_of = grounding_evaluation_as_of or (as_of - dt.timedelta(days=3))
    causal_analysis_as_of = causal_analysis_as_of or (as_of - dt.timedelta(days=2))

    grounding_candidate = make_change_candidate(
        bundle, grounding_candidate_id, company_id=company_id, security_id=security_id or "SEC-1",
        metric_id=grounding_metric_id, change_family=grounding_change_family,
        evaluation_as_of=grounding_evaluation_as_of,
    )
    make_grounded_causal_analysis(
        bundle, causal_analysis_id, grounding_candidate=grounding_candidate, company_id=company_id,
        security_id=security_id, as_of_time=causal_analysis_as_of,
    )
    thesis = _finish_thesis_from_causal_analysis(
        bundle, thesis_version_id=thesis_version_id, causal_analysis_id=causal_analysis_id,
        company_id=company_id, security_id=security_id, scenario_set_id=scenario_set_id, as_of=as_of,
    )
    return thesis, grounding_candidate


def build_ungrounded_thesis_version(
    bundle, thesis_version_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    as_of: dt.datetime, causal_analysis_id: Optional[str] = None, scenario_set_id: Optional[str] = None,
):
    """A full, real `ThesisVersion` whose `CausalAnalysis.change_candidate_id`
    is `None` -- the grounding-unresolvable case (docs/ENGINE_SPEC.md
    §46.1's `UNKNOWN_RELEVANCE` branch)."""
    causal_analysis_id = causal_analysis_id or f"{thesis_version_id}-CA"
    scenario_set_id = scenario_set_id or f"{thesis_version_id}-SS"

    make_ungrounded_causal_analysis(
        bundle, causal_analysis_id, company_id=company_id, security_id=security_id, as_of_time=as_of - dt.timedelta(days=2),
    )
    return _finish_thesis_from_causal_analysis(
        bundle, thesis_version_id=thesis_version_id, causal_analysis_id=causal_analysis_id,
        company_id=company_id, security_id=security_id, scenario_set_id=scenario_set_id, as_of=as_of,
    )


def build_next_thesis_version(
    bundle, thesis_version_id: str, *, previous_thesis, as_of: dt.datetime,
    causal_analysis_id: Optional[str] = None, scenario_set_id: Optional[str] = None,
):
    """A further (ungrounded -- selector tests do not exercise the
    evaluator, so grounding is irrelevant) `ThesisVersion` chained onto
    `previous_thesis` via `previous_thesis_version_id`, sharing its
    `thesis_id`/`company_id`/`security_id`. Calling this twice with the
    SAME `previous_thesis` and two different `thesis_version_id`s
    constructs a fork (docs/THESIS_VERSION_SELECTION_DESIGN.md §6)."""
    causal_analysis_id = causal_analysis_id or f"{thesis_version_id}-CA"
    scenario_set_id = scenario_set_id or f"{thesis_version_id}-SS"

    make_ungrounded_causal_analysis(
        bundle, causal_analysis_id, company_id=previous_thesis.company_id, security_id=previous_thesis.security_id,
        as_of_time=as_of - dt.timedelta(days=2),
    )
    return _finish_thesis_from_causal_analysis(
        bundle, thesis_version_id=thesis_version_id, causal_analysis_id=causal_analysis_id,
        company_id=previous_thesis.company_id, security_id=previous_thesis.security_id,
        scenario_set_id=scenario_set_id, as_of=as_of, thesis_id=previous_thesis.thesis_id,
        previous_thesis_version_id=previous_thesis.thesis_version_id,
    )
