"""Synthetic fixtures for Research Synthesizer tests. Builds on
tests/research/adversarial_fixtures.py, which already wires one shared
claims/documents repository across CausalAnalysis, ExpectationsGap/
ExpectationsInterpretation, ValidatorRelationship, SurvivalAssessment, and
AdversarialChallenge/AdversarialAssessment — exactly the full set of
Phase 5 components the Research Synthesizer assembles.
"""

from __future__ import annotations

from tests.research.adversarial_fixtures import (
    add_fact_claim,
    add_validator_relationship,
    make_causal_analysis,
    make_expectations_interpretation,
    make_external_validation_assessment,
    make_survival_assessment,
    new_adversarial_bundle,
    solve_gap,
    utc,
)

from investment_engine.research import AdversarialAnalyst, InMemoryResearchSynthesisRepository, ResearchSynthesizer

__all__ = [
    "utc", "add_fact_claim", "add_validator_relationship", "make_causal_analysis", "make_expectations_interpretation",
    "make_survival_assessment", "make_external_validation_assessment", "solve_gap", "new_synthesis_bundle",
    "run_adversarial",
]


def new_synthesis_bundle(semantic_fn):
    bundle = new_adversarial_bundle(lambda inputs: {"challenges": [], "unknowns": []})
    syntheses = InMemoryResearchSynthesisRepository(
        bundle["claims"], bundle["analyses"], bundle["interpretations"], bundle["validation_assessments"],
        bundle["survival_assessments"], bundle["adversarial_assessments"], bundle["challenges"],
    )
    synthesizer = ResearchSynthesizer(syntheses=syntheses, semantic_fn=semantic_fn)
    bundle["syntheses"] = syntheses
    bundle["synthesizer"] = synthesizer
    return bundle


def run_adversarial(bundle, analysis, *, challenges_output, claims=(), as_of, run_id):
    """Runs a fresh `AdversarialAnalyst` sharing the bundle's real
    `AdversarialChallengeRepository`/`AdversarialAssessmentRepository`, so
    synthesis tests can produce a genuine `AdversarialAssessment` +
    `AdversarialChallenge`s with test-specific content — `new_synthesis_bundle`
    itself wires the shared `bundle["adversarial_analyst"]` to always
    return zero challenges, which most synthesis tests don't need to
    override."""
    analyst = AdversarialAnalyst(
        challenges=bundle["challenges"], assessments=bundle["adversarial_assessments"],
        semantic_fn=lambda inputs: {"challenges": challenges_output, "unknowns": []},
    )
    return analyst.challenge(
        analysis, claims=claims, as_of=as_of, detected_at=as_of, run_id=run_id,
        methodology_version="methodology_v2.2", model_name="m", model_version="v1", prompt_version="p1",
    )
