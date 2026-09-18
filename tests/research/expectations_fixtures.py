"""Synthetic fixtures for Expectations Analyst tests. Builds a real Phase
4 ReverseDCFEngine bundle (so tests exercise genuine ExpectationsGap
objects, not hand-built ones) alongside the Phase 5 research bundle.

Phase 4's document/chunk repositories are kept independent of the
research-claims layer's own ones (under `bundle["engine_bundle"]`) -- an
ExpectationsGap has no document references of its own to cross-validate
against (it is consumed as an already-computed, self-contained record),
so there is no need to share a single document repository across both.
"""

from __future__ import annotations

import datetime as dt

from tests.expectations.fixtures import add_metric, add_price, new_engine_bundle
from tests.point_in_time.fixtures import utc
from tests.research.causal_fixtures import new_causal_bundle

from investment_engine.research import ExpectationsAnalyst, InMemoryExpectationsInterpretationRepository

__all__ = ["utc", "new_expectations_bundle", "seed_fundamentals_and_price"]


def new_expectations_bundle(semantic_fn):
    bundle = new_causal_bundle(lambda inputs: {
        "observed_change": "x", "possible_causes": [], "preferred_cause_id": None,
        "preferred_explanation_rationale": None, "persistence": None, "financial_consequences": None, "unknowns": [],
    })
    engine_bundle = new_engine_bundle()
    bundle["engine_bundle"] = engine_bundle
    bundle["expectations_gaps"] = engine_bundle["expectations_gaps"]
    bundle["reverse_dcf_engine"] = engine_bundle["engine"]

    interpretations = InMemoryExpectationsInterpretationRepository(
        bundle["expectations_gaps"], bundle["claims"], bundle["analyses"],
    )
    bundle["interpretations"] = interpretations
    bundle["expectations_analyst"] = ExpectationsAnalyst(interpretations=interpretations, semantic_fn=semantic_fn)
    return bundle


def seed_fundamentals_and_price(bundle, *, shares: float = 100.0, price: float = 34.42857142857142) -> None:
    engine_bundle = bundle["engine_bundle"]
    add_metric(engine_bundle, "OBS-REVENUE", "REVENUE", "COMPANY-1", 1000.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(engine_bundle, "OBS-NET-DEBT", "NET_DEBT", "COMPANY-1", 500.0, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_metric(engine_bundle, "OBS-SHARES", "DILUTED_SHARES_OUTSTANDING", "COMPANY-1", shares, effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1))
    add_price(engine_bundle, "OBS-PRICE", "SEC-1", dt.date(2025, 3, 1), price, publicly_available_at=utc(2025, 3, 1, 21))
