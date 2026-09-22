"""Fixtures for `DecisionCounterfactual` tests. `new_decision_bundle()`
(tests/decision/fixtures.py) already returns one fully unified bundle
spanning change_discovery, research, underwriting, forecasts, thesis,
and decision -- this module adds only the new
`DecisionCounterfactualRepository` wiring and a `DecisionCounterfactual`
builder.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.counterfactuals import DecisionCounterfactual, InMemoryDecisionCounterfactualRepository
from investment_engine.decision import DecisionExecutionContext
from tests.decision.fixtures import make_human_decision, new_decision_bundle, utc

__all__ = [
    "utc",
    "new_counterfactual_bundle",
    "make_human_decision",
    "make_decision_counterfactual",
]


def new_counterfactual_bundle():
    bundle = new_decision_bundle()
    bundle["decision_counterfactuals"] = InMemoryDecisionCounterfactualRepository(human_decisions=bundle["human_decisions"])
    return bundle


def make_decision_counterfactual(
    bundle, counterfactual_id: str, *, decision_id: str,
    company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    counterfactual_path: str = "hold",
    execution_context: Optional[DecisionExecutionContext] = None,
    as_of: dt.datetime,
    **overrides,
) -> DecisionCounterfactual:
    if execution_context is None:
        # Anchored to the real referenced HumanDecision's own
        # decision_timestamp by default -- matching what
        # InMemoryDecisionCounterfactualRepository.add() itself
        # requires. A test that wants to exercise the mismatch check
        # passes an explicit execution_context instead.
        decision = bundle["human_decisions"].get(decision_id)
        anchor_timestamp = decision.execution_context.decision_timestamp if decision is not None else as_of
        execution_context = DecisionExecutionContext(
            decision_timestamp=anchor_timestamp, market_session_state=None, earliest_executable_timestamp=None,
            evaluation_entry_price=None, execution_price_method=None, reference_execution_price=None,
            spread_slippage_assumption=None, liquidity_state=None,
        )
    defaults = dict(
        counterfactual_id=counterfactual_id, decision_id=decision_id,
        run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        counterfactual_path=counterfactual_path,
        execution_context=execution_context,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    defaults.update(overrides)
    counterfactual = DecisionCounterfactual(**defaults)
    bundle["decision_counterfactuals"].add(counterfactual)
    return counterfactual
