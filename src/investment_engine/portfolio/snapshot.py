"""Portfolio Snapshot (`PortfolioSnapshot`/`Position`, Slice 1: schema +
repository), per docs/ENGINE_SPEC.md §44 and
docs/PORTFOLIO_SNAPSHOT_CHECKPOINT.md.

§44's own field list bundles two genuinely different tiers together:

    position                                  }  FACT -- what is actually
    portfolio_weight                          }  held, per data_model.md's
                                               }  own categorization
    ----------------------------------------------------------------------
    driver_clusters                           }
    shared_assumptions                        }
    normal_loss_estimate                      }  DERIVED/risk methodology --
    bear_loss_estimate                        }  no formula, threshold, or
    liquidity                                 }  clustering rule exists
    correlation_context                       }  anywhere in this codebase
    risk_state (NORMAL/WATCH/BREAK/UNKNOWN)   }

`docs/data_model.md`'s own persistent-state table confirms this split
directly: `portfolio_snapshots`/`positions` are tagged FACT (PIT anchor:
"effective_at (snapshot date), publicly_available_at" -- the same
convention `PriceObservation` already established for FACT-tier
records), while `causal_driver_exposures` (the driver-cluster half) is
a SEPARATE row, tagged DERIVED (§44-45). This slice implements ONLY the
FACT half: `PortfolioSnapshot`/`Position` record real holdings, nothing
else. No `driver_clusters`, `shared_assumptions`, `normal_loss_estimate`,
`bear_loss_estimate`, `correlation_context`, or `risk_state` field
exists anywhere in this module -- building any of them now would
require inventing portfolio-risk methodology (what counts as a shared
driver? what is the loss-estimate formula? what are the `risk_state`
transition rules?) that no canonical document specifies.
`docs/IMPLEMENTATION_PLAN.md`'s own "Deferred methodology decisions"
list names "portfolio-risk thresholds" as explicitly open.

`portfolio_weight` is `Optional[float]` and, when present, is a
directly caller-asserted fact -- this module never computes it from
`quantity` and a market price. `docs/data_model.md` §9.8 itself
confirms `positions`/`portfolio_weight` "exist in schema... despite the
system explicitly not doing capital allocation" and separately flags
(via `docs/IMPLEMENTATION_PLAN.md`'s own ambiguity #14) that the entry
mechanism for this data is unstated -- an engineering/ingestion
question, not a methodology one, and irrelevant to this slice, which
only defines the domain object a caller (human or future ingestion
pipeline) constructs directly, exactly like every other domain object
in this codebase. Computing a weight would require choosing a "total
portfolio value" convention (NAV? invested capital? gross exposure?
cash included?) that is nowhere specified -- exactly the sizing/
valuation-methodology invention this slice must not perform. Validated
only as a finite, non-negative number (no upper bound at 1.0 asserted
either, since a leverage/normalization convention is equally
unspecified); never interpreted.

`Position` is a nested, frozen value object -- like `ScenarioBranch`
within `ScenarioSet` -- not an independently-stored/queried repository
row, even though `data_model.md` lists `positions` as its own table
name: `data_model.md`'s own PIT-anchor description covers
`portfolio_snapshots`/`positions` together as ONE shared envelope
("effective_at (snapshot date), publicly_available_at"), and every
position within one snapshot genuinely shares that same point-in-time
moment. Cross-snapshot position CONTINUITY (is "AAPL, 100 shares" in
snapshot 2 the "same" logical position as in snapshot 1, e.g. for
computing a weight change over time) is deliberately not represented
here -- a disclosed design choice, deferred for exactly the same
reason Counterfactual Ledger deferred cross-time outcome tracking: no
canonical document specifies what continuity or comparison convention
would apply, and inventing one now would be premature.

An empty portfolio (`positions=()`, fully in cash) is a legitimate,
representable state -- this module never requires at least one
position, per CLAUDE.md's "do not hide missing data" discipline.

No cross-repository reference exists on this record at all: unlike
every other Phase 1-9 record, a `PortfolioSnapshot` does not reference
a `ThesisVersion`, `HumanDecision`, or any other upstream object --
`company_id`/`security_id` remain plain, unvalidated-against-a-master-
registry string identifiers, matching the identical convention already
used throughout this codebase (no `Company`/`Security` repository
exists anywhere to validate against). `InMemoryPortfolioSnapshotRepository.add()`
therefore re-validates only LOCAL invariants (including nested
`Position` invariants) at storage time -- there is no upstream
reference to independently re-verify.
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.point_in_time.temporal import validate_temporal_fields

__all__ = [
    "Position",
    "PortfolioSnapshot",
    "PortfolioSnapshotRepository",
    "InMemoryPortfolioSnapshotRepository",
]


def _require_finite_non_negative(name: str, value: Optional[float]) -> None:
    if value is None:
        return
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be None or a finite non-negative number, got {value!r}")


@dataclass(frozen=True)
class Position:
    """One real holding within a `PortfolioSnapshot`, per §44's own
    `position`/`portfolio_weight` field list -- a FACT, never a
    computed or inferred value. No `driver_clusters`/`risk_state`/etc.
    field exists here -- see the module docstring for why.

    `quantity` must be strictly positive: a security not currently held
    is simply absent from a snapshot's own `positions` tuple, not
    represented as a zero/negative-quantity row (and `Short-enabled
    analysis is not implied by these fields`, `docs/data_model.md` §9.8
    verbatim, rules out a negative quantity representing a short)."""

    company_id: str
    security_id: str
    quantity: float
    portfolio_weight: Optional[float]

    def __post_init__(self) -> None:
        _validate_position_invariants(self)


def _validate_position_invariants(position: Position) -> None:
    if not position.company_id or not position.company_id.strip():
        raise ValueError("company_id must be a non-empty string")
    if not position.security_id or not position.security_id.strip():
        raise ValueError("security_id must be a non-empty string")
    if not isinstance(position.quantity, (int, float)) or isinstance(position.quantity, bool) or not math.isfinite(position.quantity) or position.quantity <= 0:
        raise ValueError(f"quantity must be a finite positive number, got {position.quantity!r}")
    _require_finite_non_negative("portfolio_weight", position.portfolio_weight)


@dataclass(frozen=True)
class PortfolioSnapshot:
    """One point-in-time snapshot of real holdings, per §44. Append-only
    and immutable, matching every other Phase 1-9 record: a later
    snapshot is a new row, never an edit to a prior one.

    `positions` may legitimately be empty (`()`) -- an all-cash
    portfolio is a real, representable state, not an error or an
    omission.
    """

    portfolio_snapshot_id: str
    run_id: str
    methodology_version: str

    positions: tuple[Position, ...]

    snapshot_date: dt.date
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "positions", tuple(self.positions))
        _validate_portfolio_snapshot_invariants(self)


def _validate_portfolio_snapshot_invariants(snapshot: PortfolioSnapshot) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `snapshot`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    -- including a nested `Position` tampered via `object.__setattr__`
    -- is still caught at storage time."""
    validate_temporal_fields(ingested_at=snapshot.ingested_at, recorded_at=snapshot.recorded_at, publicly_available_at=snapshot.publicly_available_at)

    if not snapshot.portfolio_snapshot_id or not snapshot.portfolio_snapshot_id.strip():
        raise ValueError("portfolio_snapshot_id must be a non-empty string")

    seen_holdings: set[tuple[str, str]] = set()
    for position in snapshot.positions:
        if not isinstance(position, Position):
            raise ValueError(f"every entry in positions must be a Position, got {type(position).__name__}")
        _validate_position_invariants(position)
        holding_key = (position.company_id, position.security_id)
        if holding_key in seen_holdings:
            raise ValueError(
                f"PortfolioSnapshot {snapshot.portfolio_snapshot_id!r} lists security_id "
                f"{position.security_id!r} (company_id {position.company_id!r}) more than once -- each "
                "security may appear at most once per snapshot"
            )
        seen_holdings.add(holding_key)


class PortfolioSnapshotRepository(ABC):
    @abstractmethod
    def add(self, snapshot: PortfolioSnapshot) -> None: ...

    @abstractmethod
    def get(self, portfolio_snapshot_id: str) -> Optional[PortfolioSnapshot]: ...

    @abstractmethod
    def all_snapshots(self) -> tuple[PortfolioSnapshot, ...]: ...


class InMemoryPortfolioSnapshotRepository(PortfolioSnapshotRepository):
    """Keyed by permanent `portfolio_snapshot_id` -- append-only,
    matching every other Phase 1-9 record. No collaborator repository
    is required: unlike every other domain object in this codebase, a
    `PortfolioSnapshot` references no upstream record at all (see the
    module docstring). `add()` re-validates every local invariant
    (including every nested `Position`'s own invariants), so a
    `PortfolioSnapshot` -- or any `Position` nested inside it --
    tampered via `object.__setattr__` after construction is still
    caught at storage time, not only at construction time.
    """

    def __init__(self) -> None:
        self._by_id: dict[str, PortfolioSnapshot] = {}

    def add(self, snapshot: PortfolioSnapshot) -> None:
        if snapshot.portfolio_snapshot_id in self._by_id:
            raise ValueError(
                f"portfolio_snapshot_id {snapshot.portfolio_snapshot_id!r} already exists; snapshots are permanent"
            )
        _validate_portfolio_snapshot_invariants(snapshot)
        self._by_id[snapshot.portfolio_snapshot_id] = snapshot

    def get(self, portfolio_snapshot_id: str) -> Optional[PortfolioSnapshot]:
        return self._by_id.get(portfolio_snapshot_id)

    def all_snapshots(self) -> tuple[PortfolioSnapshot, ...]:
        """Every stored snapshot, ordered by `snapshot_date` for caller
        convenience -- mirroring `ThesisVersionRepository.for_thesis()`'s
        own precedent exactly: this is a sort, not a "current
        snapshot"/"latest" concept. Nothing here decides which snapshot
        is authoritative as of a given date; that policy belongs to
        whatever future component actually consumes this data (matching
        `for_thesis()`'s own documented reasoning)."""
        return tuple(sorted(self._by_id.values(), key=lambda s: s.snapshot_date))
