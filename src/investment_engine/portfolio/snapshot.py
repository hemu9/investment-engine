"""Portfolio Snapshot (`PortfolioSnapshot`/`Position`, Slice 1: schema +
repositories), per docs/ENGINE_SPEC.md §44 and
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

**Identity correction (pre-acceptance):** `Position` was originally an
anonymous nested value object inside `PortfolioSnapshot`
(`PortfolioSnapshot.positions: tuple[Position, ...]`), keyed only by
`(company_id, security_id)` within its parent. This was corrected: §44
says the portfolio causal model operates PER POSITION, and
`docs/data_model.md` names `portfolio_snapshots`, `positions`, and
`causal_driver_exposures` as three SEPARATE persistent-state records --
without a stable, permanent `position_id`, a later
`causal_driver_exposures` row, a per-position `risk_state`, an
Opportunity Cost comparison, or an audit trail has no single immutable
record to reference. `(company_id, security_id)` is deliberately never
used as identity: the same security can legitimately recur across many
snapshots, and a tuple of mutable-looking business keys is not a
permanent id.

`Position` now carries its own permanent `position_id` and an explicit
`portfolio_snapshot_id` reference to its owning `PortfolioSnapshot`,
and is independently addressable via `PositionRepository`.

**System-time correction (pre-acceptance):** `Position` was first
given NO timing fields of its own at all, on the theory that
`docs/data_model.md`'s shared PIT-anchor description
("`portfolio_snapshots`/`positions`... effective_at (snapshot date),
publicly_available_at") meant the whole envelope could be read via
`portfolio_snapshot_id`. That went too far. `docs/data_model.md` §2.1's
own `OPERATIONAL_REPLAY_AS_OF(T)` is defined using each record's OWN
`recorded_at` -- without one on `Position` itself, a `Position`
backfilled later into an old `PortfolioSnapshot` would be
indistinguishable from a `Position` this engine actually possessed
when that snapshot was originally recorded, contaminating historical
operational replay. `Position` now carries its own `ingested_at`/
`recorded_at` -- WHEN THIS ENGINE ACTUALLY RECEIVED/PERSISTED this
specific position record -- while `snapshot_date`/`publicly_available_at`
(WHAT WAS TRUE, AND PUBLICLY KNOWN, AS OF WHEN) remain on
`PortfolioSnapshot` alone, reached via `portfolio_snapshot_id`, never
duplicated onto `Position`. This is the same FACT/system-time split
`PriceObservation` already draws between its own `trading_date` and
`ingested_at`/`recorded_at` -- "prefer references over duplicated
parent state" applies to the WORLD-time half of the envelope, not to
each record's own, genuinely independent system-time half.

`PositionRepository.add()` additionally enforces
`position.recorded_at >= snapshot.recorded_at` (system-time-only,
never a `publicly_available_at` comparison, since `Position` has none
of its own) -- a `Position` cannot claim to have been recorded by this
engine before the `PortfolioSnapshot` record it references even
existed. No stronger equality rule is enforced: a later, legitimately
backfilled `Position` retains a later `recorded_at` than its snapshot,
and that visible gap is exactly what makes operational replay
auditable, not a defect to be hidden.

`position_id` is explicitly NOT continuity: a `Position` in a later
snapshot representing what might be "the same" economic holding is a
new, independent, snapshot-scoped fact and may receive an entirely new
`position_id`. Cross-snapshot continuity (is "100 shares of AAPL" in
this month's snapshot the same logical position as last month's, e.g.
for computing a weight change over time) remains explicitly
undecided and unrepresented -- deferred for exactly the same reason
Counterfactual Ledger deferred cross-time outcome tracking: no
canonical document specifies a continuity or comparison convention,
and inventing one now would be premature.

An empty portfolio (no `Position`s recorded for a given
`portfolio_snapshot_id`) is a legitimate, representable state -- this
module never requires at least one position, per CLAUDE.md's "do not
hide missing data" discipline.

`PortfolioSnapshot` itself references no upstream record at all (the
first record in this codebase with none). `Position` references
exactly one upstream record -- its own `PortfolioSnapshot`, via
`portfolio_snapshot_id` -- re-verified at `PositionRepository.add()`
time exactly like every other cross-reference in this codebase.
`company_id`/`security_id` remain plain, unvalidated-against-a-master-
registry string identifiers, matching the identical convention already
used throughout this codebase (no `Company`/`Security` repository
exists anywhere to validate against).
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
    "PositionRepository",
    "InMemoryPositionRepository",
]


def _require_finite_non_negative(name: str, value: Optional[float]) -> None:
    if value is None:
        return
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be None or a finite non-negative number, got {value!r}")


@dataclass(frozen=True)
class PortfolioSnapshot:
    """One point-in-time snapshot event, per §44. Append-only and
    immutable, matching every other Phase 1-9 record: a later snapshot
    is a new row, never an edit to a prior one. Owns the snapshot-level
    PIT envelope and identity; the `Position`s recorded against it
    (via `Position.portfolio_snapshot_id`) are a separate, independently
    addressable set of records -- see the module docstring.
    """

    portfolio_snapshot_id: str
    run_id: str
    methodology_version: str

    snapshot_date: dt.date
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _validate_portfolio_snapshot_invariants(self)


def _validate_portfolio_snapshot_invariants(snapshot: PortfolioSnapshot) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `snapshot`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time."""
    validate_temporal_fields(ingested_at=snapshot.ingested_at, recorded_at=snapshot.recorded_at, publicly_available_at=snapshot.publicly_available_at)

    if not snapshot.portfolio_snapshot_id or not snapshot.portfolio_snapshot_id.strip():
        raise ValueError("portfolio_snapshot_id must be a non-empty string")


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
    module docstring). `add()` re-validates every local invariant, so a
    `PortfolioSnapshot` tampered via `object.__setattr__` after
    construction is still caught at storage time, not only at
    construction time.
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


@dataclass(frozen=True)
class Position:
    """One atomic, persisted, snapshot-scoped holding fact, per §44's
    own `position`/`portfolio_weight` field list -- never a computed or
    inferred value, and never itself implying continuity across
    snapshots (see the module docstring). No `driver_clusters`/
    `risk_state`/etc. field exists here.

    `quantity` must be strictly positive: a security not currently held
    is simply absent (no `Position` recorded for it in this snapshot),
    not represented as a zero/negative-quantity row (and `Short-enabled
    analysis is not implied by these fields`, `docs/data_model.md` §9.8
    verbatim, rules out a negative quantity representing a short).

    `ingested_at`/`recorded_at` are this record's OWN system-time
    envelope -- when this engine actually received/persisted THIS
    position, independent of `PortfolioSnapshot.publicly_available_at`/
    `snapshot_date` (what was true, and publicly known, as of when),
    which remain reachable only via `portfolio_snapshot_id`. No
    `publicly_available_at` field exists on `Position` at all -- see
    the module docstring for why duplicating it here was rejected.
    """

    position_id: str
    portfolio_snapshot_id: str

    company_id: str
    security_id: str
    quantity: float
    portfolio_weight: Optional[float]

    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _validate_position_invariants(self)


def _validate_position_invariants(position: Position) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `position`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time. Does NOT check anything requiring
    the real referenced `PortfolioSnapshot` (existence, or the
    `recorded_at` dependency ordering against it) -- that is
    `InMemoryPositionRepository.add()`'s job alone."""
    validate_temporal_fields(ingested_at=position.ingested_at, recorded_at=position.recorded_at)

    if not position.position_id or not position.position_id.strip():
        raise ValueError("position_id must be a non-empty string")
    if not position.portfolio_snapshot_id or not position.portfolio_snapshot_id.strip():
        raise ValueError("portfolio_snapshot_id must be a non-empty string")
    if not position.company_id or not position.company_id.strip():
        raise ValueError("company_id must be a non-empty string")
    if not position.security_id or not position.security_id.strip():
        raise ValueError("security_id must be a non-empty string")
    if not isinstance(position.quantity, (int, float)) or isinstance(position.quantity, bool) or not math.isfinite(position.quantity) or position.quantity <= 0:
        raise ValueError(f"quantity must be a finite positive number, got {position.quantity!r}")
    _require_finite_non_negative("portfolio_weight", position.portfolio_weight)


class PositionRepository(ABC):
    @abstractmethod
    def add(self, position: Position) -> None: ...

    @abstractmethod
    def get(self, position_id: str) -> Optional[Position]: ...

    @abstractmethod
    def for_snapshot(self, portfolio_snapshot_id: str) -> tuple[Position, ...]: ...


class InMemoryPositionRepository(PositionRepository):
    """Keyed by permanent `position_id` -- append-only, matching every
    other Phase 1-9 record. Takes one collaborator
    (`portfolio_snapshots: PortfolioSnapshotRepository`) to
    independently re-verify the referenced `portfolio_snapshot_id`
    exists. `add()` re-validates every local invariant, then
    independently re-verifies:

      - the referenced `portfolio_snapshot_id` exists in the real
        `PortfolioSnapshotRepository`;
      - `position.recorded_at >= snapshot.recorded_at` -- a
        system-time-only dependency check (never a
        `publicly_available_at` comparison, since `Position` has none
        of its own): this engine cannot have recorded a `Position`
        before it recorded the `PortfolioSnapshot` that `Position`
        references. A later, legitimately backfilled `Position` keeps
        its own later `recorded_at` -- that gap is never narrowed or
        hidden, since it is exactly what makes
        `OPERATIONAL_REPLAY_AS_OF(T)` (`docs/data_model.md` §2.1)
        auditable;
      - within that SAME snapshot, no other already-stored `Position`
        shares this one's `(company_id, security_id)` pair -- the same
        security may recur across DIFFERENT snapshots freely, since
        `position_id` carries no cross-snapshot continuity meaning at
        all (see the module docstring).

    No "current position" or latest-snapshot resolver is provided --
    `for_snapshot()` returns every `Position` recorded against one
    `portfolio_snapshot_id`, nothing more, mirroring
    `PortfolioSnapshotRepository.all_snapshots()`'s own "return
    everything, let the caller decide" discipline.
    """

    def __init__(self, *, portfolio_snapshots: PortfolioSnapshotRepository) -> None:
        self._portfolio_snapshots = portfolio_snapshots
        self._by_id: dict[str, Position] = {}

    def add(self, position: Position) -> None:
        if position.position_id in self._by_id:
            raise ValueError(f"position_id {position.position_id!r} already exists; positions are permanent")

        _validate_position_invariants(position)

        snapshot = self._portfolio_snapshots.get(position.portfolio_snapshot_id)
        if snapshot is None:
            raise ValueError(
                f"Position {position.position_id!r} references portfolio_snapshot_id "
                f"{position.portfolio_snapshot_id!r}, which does not exist"
            )
        if position.recorded_at < snapshot.recorded_at:
            raise ValueError(
                f"Position {position.position_id!r} has recorded_at ({position.recorded_at}) which precedes "
                f"its referenced PortfolioSnapshot {snapshot.portfolio_snapshot_id!r}'s own recorded_at "
                f"({snapshot.recorded_at}); this engine cannot have recorded a position before it recorded "
                "the snapshot that position references"
            )

        for existing in self._by_id.values():
            if (
                existing.portfolio_snapshot_id == position.portfolio_snapshot_id
                and existing.company_id == position.company_id
                and existing.security_id == position.security_id
            ):
                raise ValueError(
                    f"Position {position.position_id!r} duplicates security_id {position.security_id!r} "
                    f"(company_id {position.company_id!r}) already recorded in PortfolioSnapshot "
                    f"{position.portfolio_snapshot_id!r} as Position {existing.position_id!r} -- each security "
                    "may appear at most once per snapshot"
                )

        self._by_id[position.position_id] = position

    def get(self, position_id: str) -> Optional[Position]:
        return self._by_id.get(position_id)

    def for_snapshot(self, portfolio_snapshot_id: str) -> tuple[Position, ...]:
        return tuple(p for p in self._by_id.values() if p.portfolio_snapshot_id == portfolio_snapshot_id)
