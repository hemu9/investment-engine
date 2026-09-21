"""Synthetic fixtures for Phase 8 underwriting tests. Reuses real Phase
5 (Causal Analyst, Expectations Analyst) and Phase 6 (Reference Class,
Inside/Outside Comparator) objects/repositories throughout rather than
hand-building stand-ins, matching every prior phase's fixture
convention.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.underwriting import (
    BranchValuationCitation,
    InMemoryPayoffAssessmentRepository,
    InMemoryScenarioCompletenessAssessmentRepository,
    InMemoryScenarioSetRepository,
    OmittedRiskResolutionStatus,
    OmittedRiskReview,
    PayoffAssessment,
    PayoffState,
    ScenarioBranch,
    ScenarioCompletenessAssessment,
    ScenarioLabel,
    ScenarioSet,
)
from tests.inside_outside_view.fixtures import add_fact_claim, make_minimal_synthesis, new_inside_outside_bundle, utc
from tests.reference_class.fixtures import make_candidate, make_specification
from tests.research.adversarial_fixtures import make_causal_analysis, make_expectations_interpretation, solve_gap

__all__ = [
    "utc", "new_underwriting_bundle", "add_fact_claim", "make_causal_analysis", "make_insufficient_reference_class_result",
    "make_expectations_interpretation_via_solved_gap", "make_bull_base_bear_branches", "make_scenario_set",
    "make_completeness_assessment", "make_ready_causal_analysis", "make_minimal_synthesis", "make_insufficient_comparison",
    "make_full_branch_citations", "make_payoff_assessment",
]


def make_ready_causal_analysis(bundle, analysis_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1", as_of: dt.datetime):
    """A real `CausalAnalysis` backed by a real supporting `ResearchClaim`
    -- the minimum upstream object every `ScenarioSet` in these tests
    needs, since `causal_analysis_id` is a required field."""
    claim = add_fact_claim(bundle, f"{analysis_id}-CLAIM-1", f"{analysis_id}-DOC-1", "Orders grew 20% QoQ.", company_id=company_id, security_id=security_id, publicly_available_at=as_of)
    return make_causal_analysis(bundle, analysis_id, company_id=company_id, security_id=security_id, evidence_claim_id=claim.claim_id, as_of_time=as_of)


_NO_OP_COMPARATOR_SEMANTIC_FN = lambda inputs: {  # noqa: E731 -- never invoked on the INSUFFICIENT_REFERENCE_CLASS path used by these fixtures
    "comparison_state": "AGREEMENT", "rationale": "unused", "disagreements": [], "unresolved_questions": [], "grounded_source_ids": [],
}


def new_underwriting_bundle():
    bundle = new_inside_outside_bundle(_NO_OP_COMPARATOR_SEMANTIC_FN)
    scenario_sets = InMemoryScenarioSetRepository(
        causal_analyses=bundle["analyses"],
        reference_class_selection_results=bundle["results"],
        inside_outside_comparisons=bundle["comparisons"],
        expectations_interpretations=bundle["interpretations"],
    )
    completeness = InMemoryScenarioCompletenessAssessmentRepository(
        scenario_sets=scenario_sets, reference_class_selection_results=bundle["results"],
    )
    payoffs = InMemoryPayoffAssessmentRepository(scenario_sets=scenario_sets, completeness_assessments=completeness)
    bundle["scenario_sets"] = scenario_sets
    bundle["completeness"] = completeness
    bundle["payoffs"] = payoffs
    return bundle


def make_insufficient_reference_class_result(bundle, query_id: str, *, company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1", as_of: dt.datetime):
    """A real, deterministically-`INSUFFICIENT_REFERENCE_CLASS`
    `ReferenceClassSelectionResult` -- one preregistered candidate, zero
    cases in `candidate_case_universe`, so `sample_size=0` and no
    candidate is ever selected. Chosen specifically because this path
    needs no real historical cases/outcomes and never calls the
    comparator's semantic function, keeping the fixture minimal."""
    candidate = make_candidate(f"{query_id}-CANDIDATE-1", hierarchy_position=1)
    specification = make_specification(
        bundle, query_id, candidate_classes=(candidate,), candidate_case_universe=(f"{query_id}-NONEXISTENT-CASE",),
        company_id=company_id, security_id=security_id, preregistered_at=as_of,
    )
    return bundle["selector"].select(specification, as_of=as_of, detected_at=as_of, run_id=query_id)


def make_insufficient_comparison(bundle, run_id: str, *, research_synthesis_id: str, reference_class_selection_result_id: str, as_of: dt.datetime):
    """A real `InsideOutsideComparison` on the deterministic
    `INSUFFICIENT_REFERENCE_CLASS` pass-through path (no semantic call
    made -- see `new_underwriting_bundle`'s no-op comparator function)."""
    result = bundle["comparator"].compare(
        research_synthesis_id=research_synthesis_id, reference_class_selection_result_id=reference_class_selection_result_id,
        as_of=as_of, detected_at=as_of, run_id=run_id, methodology_version="methodology_v2.2",
        model_name="test-llm", model_version="v1", prompt_version="p1",
    )
    return result.comparison


def make_expectations_interpretation_via_solved_gap(
    bundle, interpretation_id: str, *, company_id: str = "COMPANY-1", security_id: str = "SEC-1", as_of: dt.datetime,
):
    """Solves a real `ExpectationsGap` via the frozen Phase 4 reverse-DCF
    engine (matching `solve_gap`'s own precedent), then wraps it in a
    real `ExpectationsInterpretation`."""
    gap = solve_gap(bundle, company_id=company_id, security_id=security_id, as_of=as_of)
    return make_expectations_interpretation(bundle, interpretation_id, gap, as_of_time=as_of)


def make_bull_base_bear_branches(
    *, id_prefix: str, probabilities: tuple[float, float, float] = (0.25, 0.5, 0.25),
    horizon_start: Optional[dt.datetime] = None, horizon_end: Optional[dt.datetime] = None,
) -> tuple[ScenarioBranch, ScenarioBranch, ScenarioBranch]:
    bull_p, base_p, bear_p = probabilities
    return (
        ScenarioBranch(
            scenario_branch_id=f"{id_prefix}-BULL", label=ScenarioLabel.BULL, probability=bull_p,
            key_assumptions=("Demand accelerates faster than consensus.",),
            conditions_required=("New enterprise logos close ahead of schedule.",),
            revenue_range=(120.0, 150.0), margin_range=(0.22, 0.28), fcf_range=(15.0, 30.0),
            capital_needs="No incremental financing required.",
            valuation_method="reverse_dcf_forward", valuation_range=(40.0, 55.0),
            horizon_start=horizon_start, horizon_end=horizon_end,
        ),
        ScenarioBranch(
            scenario_branch_id=f"{id_prefix}-BASE", label=ScenarioLabel.BASE, probability=base_p,
            key_assumptions=("Demand grows in line with current trend.",),
            conditions_required=("Existing pipeline converts at historical rates.",),
            revenue_range=(100.0, 120.0), margin_range=(0.18, 0.22), fcf_range=(5.0, 15.0),
            capital_needs="No incremental financing required.",
            valuation_method="reverse_dcf_forward", valuation_range=(28.0, 40.0),
            horizon_start=horizon_start, horizon_end=horizon_end,
        ),
        ScenarioBranch(
            scenario_branch_id=f"{id_prefix}-BEAR", label=ScenarioLabel.BEAR, probability=bear_p,
            key_assumptions=("Demand stalls amid macro weakness.",),
            conditions_required=("A major customer delays or cancels renewal.",),
            revenue_range=(80.0, 100.0), margin_range=(0.08, 0.15), fcf_range=(-5.0, 5.0),
            capital_needs="May require a modest revolver draw.",
            valuation_method="reverse_dcf_forward", valuation_range=(15.0, 25.0),
            horizon_start=horizon_start, horizon_end=horizon_end,
        ),
    )


def make_scenario_set(
    bundle, scenario_set_id: str, *, causal_analysis_id: str, company_id: str = "COMPANY-1",
    security_id: Optional[str] = "SEC-1", as_of: dt.datetime, branches: Optional[tuple[ScenarioBranch, ...]] = None,
    **overrides,
) -> ScenarioSet:
    defaults = dict(
        scenario_set_id=scenario_set_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id, causal_analysis_id=causal_analysis_id,
        reference_class_selection_result_id=None, inside_outside_comparison_id=None, expectations_interpretation_id=None,
        branches=branches or make_bull_base_bear_branches(id_prefix=scenario_set_id),
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    defaults.update(overrides)
    scenario_set = ScenarioSet(**defaults)
    bundle["scenario_sets"].add(scenario_set)
    return scenario_set


def make_completeness_assessment(
    bundle, completeness_assessment_id: str, *, scenario_set_id: str, as_of: dt.datetime,
    reviews: Optional[tuple[OmittedRiskReview, ...]] = None, **overrides,
) -> ScenarioCompletenessAssessment:
    defaults = dict(
        completeness_assessment_id=completeness_assessment_id, scenario_set_id=scenario_set_id,
        reviews=reviews or (
            OmittedRiskReview(risk_category="financing failure", applicable=False, rationale="Ample cash and no near-term maturities."),
            OmittedRiskReview(
                risk_category="customer concentration", applicable=True, rationale="Top customer is 35% of revenue.",
                resolution_status=OmittedRiskResolutionStatus.RESOLVED,
            ),
        ),
        probability_anchor_notes="Base-case probability anchored to the reference class's historical conversion rate.",
        reference_class_selection_result_id=None,
        company_specific_adjustment_notes="Adjusted down for a smaller sales team than the reference-class median.",
        probability_uncertainty_note="Sample size is small; treat probabilities as directional, not precise.",
        tail_loss_mechanism_note="A failed renewal of the largest customer is the primary tail-loss path.",
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    defaults.update(overrides)
    assessment = ScenarioCompletenessAssessment(**defaults)
    bundle["completeness"].add(assessment)
    return assessment


def make_full_branch_citations(scenario_set: ScenarioSet) -> dict[ScenarioLabel, BranchValuationCitation]:
    """Derives a citation for every branch DIRECTLY from the real,
    already-stored `scenario_set` -- never hand-typed -- so tests
    exercising the happy path never accidentally duplicate a
    `valuation_range`/`scenario_branch_id` value that could drift from
    the fixture branches above."""
    return {
        label: BranchValuationCitation(
            scenario_branch_id=scenario_set.branch(label).scenario_branch_id,
            valuation_range=scenario_set.branch(label).valuation_range,
        )
        for label in ScenarioLabel
    }


def make_payoff_assessment(
    bundle, payoff_assessment_id: str, *, scenario_set_id: str, as_of: dt.datetime,
    state: PayoffState = PayoffState.FAVORABLE_ASYMMETRY,
    compared_branch_valuation_ranges: Optional[dict] = None,
    scenario_completeness_assessment_id: Optional[str] = None,
    rationale: str = "Bull upside is a multiple of base while bear downside is bounded near liquidation value.",
    **overrides,
) -> PayoffAssessment:
    scenario_set = bundle["scenario_sets"].get(scenario_set_id)
    defaults = dict(
        payoff_assessment_id=payoff_assessment_id, scenario_set_id=scenario_set_id, state=state,
        compared_branch_valuation_ranges=(
            compared_branch_valuation_ranges
            if compared_branch_valuation_ranges is not None
            else (make_full_branch_citations(scenario_set) if scenario_set is not None else {})
        ),
        scenario_completeness_assessment_id=scenario_completeness_assessment_id,
        rationale=rationale,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    defaults.update(overrides)
    assessment = PayoffAssessment(**defaults)
    bundle["payoffs"].add(assessment)
    return assessment
