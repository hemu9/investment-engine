"""Dated UniverseSnapshot records, per docs/ENGINE_SPEC.md §8.

Deliberate design choice: UniverseSnapshotRepository exposes NO "current
universe" accessor — every query method requires an explicit `as_of`. This
is what makes survivorship-bias leakage structurally hard rather than
merely discouraged (Phase 1 Test E): there is no convenience method whose
accidental use would silently substitute today's surviving companies for a
historical universe.

Correction (Phase 1 review point 5): universe state is not just a fact that
becomes knowable at `publicly_available_at` — it also describes a state
that only takes effect at its own `snapshot_date`. A snapshot announced
early (e.g. an index-reclassification effective next quarter, published
today) must not become "the current universe state" before its effective
date arrives, even though it is already publicly known. Visibility
therefore requires BOTH: known by T (publicly_available_at <= T, or
recorded_at <= T for operational replay) AND effective by T
(snapshot_date <= T) — see temporal.resolve_current_state_per_key.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.point_in_time.temporal import (
    AppendOnlyStore,
    AsOfMode,
    resolve_current_state_per_key,
    timestamp_for_mode,
    validate_temporal_fields,
)


def _effective_datetime(snapshot: "UniverseSnapshot") -> dt.datetime:
    return dt.datetime.combine(snapshot.snapshot_date, dt.time.min, tzinfo=dt.timezone.utc)


@dataclass(frozen=True)
class UniverseSnapshot:
    """Minimum fields per docs/ENGINE_SPEC.md §8."""

    security_id: str
    company_id: str
    ticker: str
    company_name: str
    cik: Optional[str]
    exchange: str
    security_type: str
    market_cap: Optional[float]
    liquidity: Optional[float]
    country: Optional[str]
    sector: Optional[str]
    industry: Optional[str]
    is_active: bool
    snapshot_date: dt.date
    source_published_at: Optional[dt.datetime]
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    superseded_publicly_at: Optional[dt.datetime] = None
    superseded_in_system_at: Optional[dt.datetime] = None

    def __post_init__(self) -> None:
        validate_temporal_fields(
            ingested_at=self.ingested_at,
            recorded_at=self.recorded_at,
            publicly_available_at=self.publicly_available_at,
            superseded_publicly_at=self.superseded_publicly_at,
            superseded_in_system_at=self.superseded_in_system_at,
        )


class UniverseSnapshotRepository(ABC):
    @abstractmethod
    def add(self, snapshot: UniverseSnapshot) -> None: ...

    @abstractmethod
    def research_as_of(self, as_of: dt.datetime) -> tuple[UniverseSnapshot, ...]:
        """The universe as it was knowable AND effective as of `as_of` —
        one row per security_id. No parameter defaults to "today"; a
        caller must always name a point in time."""

    @abstractmethod
    def operational_replay_as_of(self, as_of: dt.datetime) -> tuple[UniverseSnapshot, ...]:
        """The universe this engine had actually recorded AND that was
        effective by `as_of`."""

    @abstractmethod
    def find_by_ticker_as_of(
        self, ticker: str, as_of: dt.datetime, mode: AsOfMode = AsOfMode.RESEARCH
    ) -> Optional[UniverseSnapshot]:
        """Resolve a ticker to whichever active security held it at `as_of`.

        A ticker is NOT a permanent identifier of a security: it can be
        reused by an unrelated company after the original holder is
        delisted. This method proves that by construction — it filters to
        `is_active` snapshots visible at `as_of`, so two different
        security_ids can legitimately answer to the same ticker string at
        different points in time without this method ever conflating them.
        """


class InMemoryUniverseSnapshotRepository(UniverseSnapshotRepository):
    def __init__(self) -> None:
        self._store = AppendOnlyStore(key_fn=lambda s: s.security_id)

    def add(self, snapshot: UniverseSnapshot) -> None:
        self._store.add(snapshot)

    def _current(self, as_of: dt.datetime, mode: AsOfMode) -> list[UniverseSnapshot]:
        return resolve_current_state_per_key(  # type: ignore[return-value]
            self._store.all(), lambda s: s.security_id, as_of, mode, _effective_datetime
        )

    def research_as_of(self, as_of: dt.datetime) -> tuple[UniverseSnapshot, ...]:
        return tuple(self._current(as_of, AsOfMode.RESEARCH))

    def operational_replay_as_of(self, as_of: dt.datetime) -> tuple[UniverseSnapshot, ...]:
        return tuple(self._current(as_of, AsOfMode.OPERATIONAL_REPLAY))

    def find_by_ticker_as_of(
        self, ticker: str, as_of: dt.datetime, mode: AsOfMode = AsOfMode.RESEARCH
    ) -> Optional[UniverseSnapshot]:
        # Correction (Phase 1 review round 5, point 2): the round-4 fix
        # picked candidate security_ids from ANY raw snapshot matching the
        # ticker, with no regard to whether that snapshot was itself
        # knowable/effective by `as_of` — so a ticker assignment first
        # public/recorded in the FUTURE could pull an entirely unrelated
        # security into a historical query's scope, dragging in whatever
        # unrelated ambiguity that security's OWN history happened to have
        # (even in a completely different ticker/period).
        #
        # Candidate selection must itself be point-in-time-aware: a
        # security only becomes a candidate for `ticker` at `as_of` if it
        # has at least one snapshot that is BOTH knowable/recorded by
        # `as_of` (per `mode`) AND effective by `as_of` — i.e. a snapshot
        # that could actually describe "this security holds `ticker` as of
        # some point <= as_of". A not-yet-eligible future assignment can
        # never satisfy this and is therefore never even considered.
        #
        # Once a security IS a legitimate candidate, its COMPLETE history
        # is still preserved for resolution (not filtered to only
        # ticker-matching versions) — filtering individual versions by
        # ticker before resolution would risk resurrecting an OLD,
        # superseded ticker assignment for a security that has since moved
        # to a different ticker, symmetric to the corporate-action bug.
        all_snapshots = self._store.all()
        candidate_security_ids = {
            s.security_id  # type: ignore[attr-defined]
            for s in all_snapshots
            if s.ticker == ticker  # type: ignore[attr-defined]
            and timestamp_for_mode(s, mode) <= as_of  # type: ignore[arg-type]
            and _effective_datetime(s) <= as_of  # type: ignore[arg-type]
        }
        if not candidate_security_ids:
            return None
        scoped_snapshots = [
            s for s in all_snapshots if s.security_id in candidate_security_ids  # type: ignore[attr-defined]
        ]
        visible = resolve_current_state_per_key(
            scoped_snapshots, lambda s: s.security_id, as_of, mode, _effective_datetime
        )
        matches = [s for s in visible if s.ticker == ticker and s.is_active]  # type: ignore[attr-defined]
        if len(matches) > 1:
            raise ValueError(
                f"ticker {ticker!r} resolves to {len(matches)} active securities as of {as_of} "
                f"({[m.security_id for m in matches]}); this indicates a data error, not a "
                "legitimate symbol reuse (reused tickers must have non-overlapping active windows)"
            )
        return matches[0] if matches else None
