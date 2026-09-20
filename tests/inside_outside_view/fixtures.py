"""Synthetic fixtures for §29 Inside/Outside View Comparator tests.
Combines the existing Phase 5 Research Synthesizer fixtures (for a real,
minimal `ResearchSynthesis`) with the existing Phase 6 reference-class
fixtures (for a real `ReferenceClassSpecification`/
`ReferenceClassSelectionResult`), plus the new comparator repository and
role — deliberately reusing real objects/repositories throughout rather
than stand-ins, matching every prior phase's fixture convention.
"""

from __future__ import annotations

from typing import Optional

from investment_engine.inside_outside_view import InMemoryInsideOutsideComparisonRepository, InsideOutsideViewComparator
from investment_engine.research import ResearchSynthesis, ResearchSynthesizer
from tests.reference_class.fixtures import add_case, add_outcome, make_candidate, make_specification, new_reference_class_bundle, utc
from tests.research.synthesis_fixtures import add_fact_claim, make_causal_analysis, new_synthesis_bundle

__all__ = [
    "utc", "add_fact_claim", "make_causal_analysis",
    "add_case", "add_outcome", "make_candidate", "make_specification",
    "new_inside_outside_bundle", "make_minimal_synthesis",
]


def new_inside_outside_bundle(semantic_fn):
    """One shared bundle wiring BOTH sides: the Phase 5 research
    repositories (`syntheses`, `analyses`, `claims`, ...) and the Phase 6
    reference-class repositories (`specifications`, `cases`, `outcomes`,
    `results`, `selector`), plus the new `comparisons` repository and
    `comparator` role under test. `semantic_fn` is the comparator's own
    injected LLM function — never used on the deterministic
    INSUFFICIENT_REFERENCE_CLASS path."""
    bundle = new_synthesis_bundle(lambda inputs: {"findings": [], "disagreements": [], "unknowns": [], "resolution_conditions": [], "contradicting_evidence_claim_ids": [], "synthesis_narrative": None})
    bundle.update(new_reference_class_bundle())
    comparisons = InMemoryInsideOutsideComparisonRepository(
        syntheses=bundle["syntheses"], specifications=bundle["specifications"], results=bundle["results"],
    )
    comparator = InsideOutsideViewComparator(
        comparisons=comparisons, syntheses=bundle["syntheses"], specifications=bundle["specifications"],
        results=bundle["results"], semantic_fn=semantic_fn,
    )
    bundle["comparisons"] = comparisons
    bundle["comparator"] = comparator
    return bundle


def make_minimal_synthesis(
    bundle, synthesis_id: str, *, finding_texts: tuple[str, ...] = (),
    company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1", as_of=None, run_id: Optional[str] = None,
) -> ResearchSynthesis:
    """Builds one real, minimal `ResearchSynthesis` (one fact claim, one
    `CausalAnalysis` with a single `EDGE-1`, zero optional Phase 5
    components) with a caller-chosen set of findings, each citing
    `EDGE-1` — real, stored objects throughout, going through the actual
    `ResearchSynthesizer` role rather than hand-constructing the frozen
    dataclass directly."""
    as_of = as_of or utc(2025, 3, 10)
    run_id = run_id or synthesis_id
    claim = add_fact_claim(
        bundle, f"{synthesis_id}-CLAIM-1", f"{synthesis_id}-DOC-1", "Orders grew 20% QoQ.",
        company_id=company_id, security_id=security_id, publicly_available_at=as_of,
    )
    analysis = make_causal_analysis(
        bundle, f"{synthesis_id}-ANALYSIS-1", company_id=company_id, security_id=security_id,
        evidence_claim_id=claim.claim_id, as_of_time=as_of,
    )
    findings = [
        {
            "finding_text": text, "supporting_claim_ids": [], "supporting_causal_edge_ids": ["EDGE-1"],
            "supporting_validator_relationship_ids": [], "supporting_challenge_ids": [],
        }
        for text in finding_texts
    ]
    synthesizer = ResearchSynthesizer(
        syntheses=bundle["syntheses"],
        semantic_fn=lambda inputs: {
            "findings": findings, "disagreements": [], "unknowns": [], "resolution_conditions": [],
            "contradicting_evidence_claim_ids": [], "synthesis_narrative": None,
        },
    )
    result = synthesizer.synthesize(
        analysis, claims=[claim], as_of=as_of, detected_at=as_of, run_id=run_id,
        methodology_version="methodology_v2.2", model_name="test-llm", model_version="v1", prompt_version="p1",
    )
    return result.synthesis
