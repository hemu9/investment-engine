"""Fixtures for `PortfolioContext`/Decision<->Portfolio-linkage tests.
`new_thesis_bundle()` (tests/thesis/fixtures.py) already returns one
fully unified bundle spanning change_discovery, research, underwriting,
and forecasts -- this module adds the portfolio repositories and wires
a portfolio-aware `InMemoryHumanDecisionRepository` on top of it (unlike
`tests.decision.fixtures.new_decision_bundle()`, which wires one WITHOUT
portfolio collaborators, for tests that don't need this linkage).
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.decision.human_decision import InMemoryHumanDecisionRepository
from investment_engine.portfolio import InMemoryPortfolioSnapshotRepository, InMemoryPositionRepository, PortfolioSnapshot, Position
from tests.decision.fixtures import make_change_candidate, make_human_decision, make_thesis_version
from tests.thesis.fixtures import new_thesis_bundle, utc

__all__ = [
    "utc",
    "new_portfolio_linked_bundle",
    "make_change_candidate",
    "make_thesis_version",
    "make_human_decision",
    "make_portfolio_snapshot",
    "make_position",
]


def new_portfolio_linked_bundle():
    bundle = new_thesis_bundle()
    portfolio_snapshots = InMemoryPortfolioSnapshotRepository()
    positions = InMemoryPositionRepository(portfolio_snapshots=portfolio_snapshots)
    bundle["portfolio_snapshots"] = portfolio_snapshots
    bundle["positions"] = positions
    bundle["human_decisions"] = InMemoryHumanDecisionRepository(
        thesis_versions=bundle["thesis_versions"], portfolio_snapshots=portfolio_snapshots, positions=positions,
    )
    return bundle


def make_portfolio_snapshot(
    bundle, portfolio_snapshot_id: str, *, snapshot_date: dt.date, as_of: Optional[dt.datetime] = None, **overrides,
) -> PortfolioSnapshot:
    as_of = as_of or utc(snapshot_date.year, snapshot_date.month, snapshot_date.day)
    defaults = dict(
        portfolio_snapshot_id=portfolio_snapshot_id, run_id="fixture-run", methodology_version="methodology_v2.4",
        snapshot_date=snapshot_date, publicly_available_at=as_of, ingested_at=as_of, recorded_at=as_of,
    )
    defaults.update(overrides)
    snapshot = PortfolioSnapshot(**defaults)
    bundle["portfolio_snapshots"].add(snapshot)
    return snapshot


def make_position(
    bundle, position_id: str, *, portfolio_snapshot_id: str, company_id: str = "COMPANY-1", security_id: str = "SEC-1",
    quantity: float = 100.0, portfolio_weight: Optional[float] = None,
    ingested_at: Optional[dt.datetime] = None, recorded_at: Optional[dt.datetime] = None,
) -> Position:
    ingested_at = ingested_at or utc(2025, 6, 1)
    recorded_at = recorded_at or ingested_at
    position = Position(
        position_id=position_id, portfolio_snapshot_id=portfolio_snapshot_id,
        company_id=company_id, security_id=security_id, quantity=quantity, portfolio_weight=portfolio_weight,
        ingested_at=ingested_at, recorded_at=recorded_at,
    )
    bundle["positions"].add(position)
    return position
