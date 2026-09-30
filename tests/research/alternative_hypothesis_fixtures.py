"""Synthetic fixtures for AlternativeHypothesis / ExpectationsMap tests.
Builds on tests/research/adversarial_fixtures.py exactly as
synthesis_fixtures.py already does, so real ExpectationsGap/
ExpectationsInterpretation/AdversarialChallenge objects are available to
attach an AlternativeHypothesis or ExpectationsMap to -- never hand-built
stand-ins, matching every other Phase 5 fixtures module's own precedent.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from tests.expectations.fixtures import add_metric, add_price
from tests.research.adversarial_fixtures import (
    add_fact_claim,
    make_causal_analysis,
    make_expectations_interpretation,
    new_adversarial_bundle,
    utc,
)

from investment_engine.research import InMemoryResearchSynthesisRepository, ResearchSynthesizer
from investment_engine.research.alternative_hypothesis import InMemoryAlternativeHypothesisRepository
from investment_engine.research.alternative_hypothesis_analyst import AlternativeHypothesisAnalyst
from investment_engine.research.expectations_map import InMemoryExpectationsMapRepository

__all__ = [
    "utc", "add_fact_claim", "make_causal_analysis", "make_expectations_interpretation",
    "new_hypothesis_bundle", "solve_gap_with_dates",
]

_NULL_SYNTHESIS_OUTPUT = {
    "findings": [], "disagreements": [], "unknowns": [], "resolution_conditions": [],
    "contradicting_evidence_claim_ids": [], "synthesis_narrative": None,
}


def new_hypothesis_bundle(semantic_fn):
    bundle = new_adversarial_bundle(lambda inputs: {"challenges": [], "unknowns": []})
    # ResearchSynthesis wiring -- exactly synthesis_fixtures.py's own
    # `new_synthesis_bundle` shape, built directly on this bundle's
    # already-shared claims/analyses/interpretations/assessments so an
    # end-to-end ChangeCandidate -> ... -> ExpectationsMap chain can be
    # exercised from one bundle.
    syntheses = InMemoryResearchSynthesisRepository(
        bundle["claims"], bundle["analyses"], bundle["interpretations"], bundle["validation_assessments"],
        bundle["survival_assessments"], bundle["adversarial_assessments"], bundle["challenges"],
    )
    synthesizer = ResearchSynthesizer(syntheses=syntheses, semantic_fn=lambda inputs: _NULL_SYNTHESIS_OUTPUT)

    hypotheses = InMemoryAlternativeHypothesisRepository(
        bundle["claims"], bundle["interpretations"], bundle["challenges"],
    )
    expectations_maps = InMemoryExpectationsMapRepository(
        bundle["interpretations"], bundle["expectations_gaps"],
        research_syntheses=syntheses, alternative_hypotheses=hypotheses,
    )
    analyst = AlternativeHypothesisAnalyst(hypotheses=hypotheses, semantic_fn=semantic_fn)
    bundle["syntheses"] = syntheses
    bundle["synthesizer"] = synthesizer
    bundle["hypotheses"] = hypotheses
    bundle["expectations_maps"] = expectations_maps
    bundle["hypothesis_analyst"] = analyst
    return bundle


def solve_gap_with_dates(
    bundle, *, company_id: str = "COMPANY-1", security_id: str = "SEC-1",
    fundamentals_effective_at: dt.datetime, fundamentals_publicly_available_at: dt.datetime,
    price_date: dt.date, price_publicly_available_at: dt.datetime, as_of: dt.datetime,
    price: float = 34.42857142857142, **assumption_overrides,
):
    """Like adversarial_fixtures.solve_gap, but with fully controllable
    fundamentals/price dates -- needed to construct both a fresh gap and
    a deliberately STALE one (e.g. an SMG-style 800+ day gap between the
    fundamentals snapshot and the market price used) from the same real
    Phase 4 ReverseDCFEngine, never a hand-built ExpectationsGap stand-in.
    """
    from investment_engine.expectations import ReverseDCFAssumptions, TargetVariable

    engine_bundle = bundle["engine_bundle"]
    add_metric(engine_bundle, f"OBS-REVENUE-{company_id}-{fundamentals_effective_at.date()}", "REVENUE", company_id, 1000.0, effective_at=fundamentals_effective_at, publicly_available_at=fundamentals_publicly_available_at)
    add_metric(engine_bundle, f"OBS-NET-DEBT-{company_id}-{fundamentals_effective_at.date()}", "NET_DEBT", company_id, 500.0, effective_at=fundamentals_effective_at, publicly_available_at=fundamentals_publicly_available_at)
    add_metric(engine_bundle, f"OBS-SHARES-{company_id}-{fundamentals_effective_at.date()}", "DILUTED_SHARES_OUTSTANDING", company_id, 100.0, effective_at=fundamentals_effective_at, publicly_available_at=fundamentals_publicly_available_at)
    add_price(engine_bundle, f"OBS-PRICE-{company_id}-{price_date}", security_id, price_date, price, publicly_available_at=price_publicly_available_at)

    defaults = dict(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=0.0, upper_bound=0.5,
        discount_rate=0.10, forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20,
        fixed_terminal_growth=0.03,
    )
    defaults.update(assumption_overrides)
    assumptions = ReverseDCFAssumptions(**defaults)
    return bundle["reverse_dcf_engine"].evaluate(
        company_id=company_id, security_id=security_id, as_of=as_of, assumptions=assumptions,
    )
