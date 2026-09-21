"""Fixtures for `HumanDecision` tests. `new_thesis_bundle()`
(tests/thesis/fixtures.py) already returns one fully unified bundle
spanning change_discovery, research, underwriting, and forecasts --
this module adds only the new `HumanDecisionRepository` wiring and a
`HumanDecision` builder.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.decision import DecisionAction, DecisionExecutionContext, HumanDecision, InMemoryHumanDecisionRepository
from tests.thesis.fixtures import make_change_candidate, make_thesis_version, new_thesis_bundle, utc

__all__ = [
    "utc",
    "new_decision_bundle",
    "make_change_candidate",
    "make_thesis_version",
    "make_human_decision",
]


def new_decision_bundle():
    bundle = new_thesis_bundle()
    bundle["human_decisions"] = InMemoryHumanDecisionRepository(thesis_versions=bundle["thesis_versions"])
    return bundle


def make_human_decision(
    bundle, decision_id: str, *, previous_decision_id: Optional[str] = None,
    company_id: str = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    current_thesis_version_id: str, previous_thesis_version_id: Optional[str] = None,
    decision_action: DecisionAction = DecisionAction.WATCH,
    decision_reason: str = "No material thesis variable changed; monitoring only.",
    decision_rule_invoked: Optional[str] = None,
    expected_value_old: Optional[float] = None, expected_value_new: Optional[float] = None,
    portfolio_impact: Optional[str] = None,
    execution_context: Optional[DecisionExecutionContext] = None,
    as_of: dt.datetime,
    **overrides,
) -> HumanDecision:
    if execution_context is None:
        execution_context = DecisionExecutionContext(
            decision_timestamp=as_of, market_session_state=None, earliest_executable_timestamp=None,
            evaluation_entry_price=None, execution_price_method=None, reference_execution_price=None,
            spread_slippage_assumption=None, liquidity_state=None,
        )
    defaults = dict(
        decision_id=decision_id, previous_decision_id=previous_decision_id,
        run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id,
        current_thesis_version_id=current_thesis_version_id, previous_thesis_version_id=previous_thesis_version_id,
        decision_action=decision_action, decision_reason=decision_reason, decision_rule_invoked=decision_rule_invoked,
        expected_value_old=expected_value_old, expected_value_new=expected_value_new, portfolio_impact=portfolio_impact,
        execution_context=execution_context,
        as_of_time=as_of, detected_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    defaults.update(overrides)
    decision = HumanDecision(**defaults)
    bundle["human_decisions"].add(decision)
    return decision
