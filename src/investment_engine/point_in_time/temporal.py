"""The central point-in-time query mechanism, per docs/data_model.md §2-2.1.

Every Phase 1 entity carries the same timing fields:

    publicly_available_at        (required, timezone-aware)
    superseded_publicly_at       (optional; informational — see below)
    ingested_at                  (required, timezone-aware)
    recorded_at                  (required, timezone-aware, >= ingested_at)
    superseded_in_system_at      (optional; informational — see below)

Two distinct historical questions are answered by two distinct rules:

    RESEARCH_AS_OF(T)            "what could an investor have known at T?"
                                  -> ranks versions by publicly_available_at

    OPERATIONAL_REPLAY_AS_OF(T)  "what did this engine actually possess at T?"
                                  -> ranks versions by recorded_at

Correction (Phase 1 review point 1): an earlier version of this module
computed "current" by mutating a supersession field on whichever record was
previously unsuperseded, at insertion time. That is wrong under arbitrary
insertion order — inserting a chronologically OLDER version after a newer
one was already "current" would incorrectly flip the older one to current.

The fix: never mutate anything. `resolve_current_per_key` recomputes, from
the FULL set of immutable versions for a key, which one was current at T —
every call, from scratch, regardless of what order they were added in. The
`superseded_publicly_at` / `superseded_in_system_at` fields on each entity
remain part of the schema (per docs/data_model.md) and are validated when
present (see validate_temporal_fields), but the query engine does not read
them to decide current-ness — they are informational annotations, not the
resolution mechanism.
"""

from __future__ import annotations

import datetime as dt
from enum import Enum
from typing import Callable, Hashable, Iterable, Optional, Protocol, TypeVar, runtime_checkable

from investment_engine.point_in_time.errors import AmbiguousRevisionError, TemporalIntegrityError


class AsOfMode(Enum):
    """Which of the two historical questions a query is asking."""

    RESEARCH = "RESEARCH_AS_OF"
    OPERATIONAL_REPLAY = "OPERATIONAL_REPLAY_AS_OF"


@runtime_checkable
class TemporalRecord(Protocol):
    """Structural contract every Phase 1 entity satisfies, for
    documentation/type-checking — not used for isinstance gating."""

    publicly_available_at: dt.datetime
    recorded_at: dt.datetime


T = TypeVar("T")


def timestamp_for_mode(record: TemporalRecord, mode: AsOfMode) -> dt.datetime:
    """The single timestamp `mode` cares about for a given record.

    Public (Phase 1 review round 5): promoted from a private helper so
    that repository code needing point-in-time-aware CANDIDATE selection
    (not just full resolution) — e.g. "does this specific raw version
    qualify by T under this mode" — can reuse the exact same rule the
    resolution functions use, rather than re-deriving it ad hoc.
    """
    if mode is AsOfMode.RESEARCH:
        return record.publicly_available_at
    if mode is AsOfMode.OPERATIONAL_REPLAY:
        return record.recorded_at
    raise ValueError(f"unknown AsOfMode: {mode!r}")  # pragma: no cover - exhaustive enum


def _pick_unambiguous_winner(
    candidates: list[T],
    timestamp_fn: Callable[[T], dt.datetime],
    *,
    key: Hashable,
    context_label: str,
) -> T:
    """Return the candidate with the latest timestamp, raising
    AmbiguousRevisionError if more than one candidate is tied for it
    (Phase 1 review round 3, point 3) — never silently picking the
    first-encountered (i.e. insertion-order-dependent) one.
    """
    max_ts = max(timestamp_fn(v) for v in candidates)
    winners = [v for v in candidates if timestamp_fn(v) == max_ts]
    if len(winners) > 1:
        raise AmbiguousRevisionError(
            f"{len(winners)} versions for key {key!r} are tied for the latest {context_label} "
            f"timestamp ({max_ts}); refusing to pick one by insertion order or identity. "
            f"Tied versions: {winners!r}"
        )
    return winners[0]


def resolve_current_per_key(
    records: Iterable[T],
    key_fn: Callable[[T], Hashable],
    as_of: dt.datetime,
    mode: AsOfMode,
) -> list[T]:
    """Group `records` (which may hold multiple versions per logical key,
    supplied in ANY order) and return, for each key, whichever version was
    current as of `as_of` under `mode` — the version with the latest
    qualifying timestamp <= as_of.

    Computed fresh from the full set on every call; never relies on
    insertion order or mutated bookkeeping. This is the ONE place "what was
    current at T" is decided for ordinary append-only/restatement entities;
    both AppendOnlyStore and any alternative storage backend must call this
    rather than reimplementing the rule (Phase 1 review points 1 and 6).

    Correction (Phase 1 review round 3, point 3): if two or more versions
    for the same key are tied for the latest qualifying timestamp (e.g. two
    document versions recorded in the same ingestion batch, so
    recorded_at is identical, even though their publicly_available_at
    differ), this is a genuine ambiguity, not a case to resolve by
    insertion order or by sorting on an identifier. AmbiguousRevisionError
    is raised instead — explicitly, at the moment resolution is attempted —
    rather than silently picking one.
    """
    grouped: dict[Hashable, list[T]] = {}
    for record in records:
        grouped.setdefault(key_fn(record), []).append(record)

    current: list[T] = []
    for key, versions in grouped.items():
        candidates = [v for v in versions if timestamp_for_mode(v, mode) <= as_of]  # type: ignore[arg-type]
        if not candidates:
            continue
        current.append(
            _pick_unambiguous_winner(
                candidates, lambda v: timestamp_for_mode(v, mode), key=key, context_label=mode.value
            )
        )
    return current


def resolve_current_state_per_key(
    records: Iterable[T],
    key_fn: Callable[[T], Hashable],
    as_of: dt.datetime,
    mode: AsOfMode,
    effective_at_fn: Callable[[T], dt.datetime],
) -> list[T]:
    """Like resolve_current_per_key, but for entities that describe a STATE
    whose validity begins at its own effective date — not merely at the
    moment it became known/recorded (Phase 1 review point 5).

    Correction (Phase 1 review round 4, point 2): an earlier version of
    this function resolved the within-group tie for EVERY (key,
    effective_date) group first, and only afterward picked which group's
    resolved value was the applicable one. That meant a tie in a group
    that was never even going to be selected — a future-effective
    announcement, or an obsolete state already superseded by a later
    effective date — would still raise, blocking a query whose actual
    answer was perfectly unambiguous.

    The order is now select-then-resolve, not resolve-then-select:

      1. For each (key, effective_date) group, determine only WHETHER it
         has at least one version knowable/recorded by `as_of`
         (timestamp_for_mode(v, mode) <= as_of) — without yet deciding WHICH
         one. A group whose effective_date is itself in the future
         (effective_at > as_of) is excluded entirely at this stage; it is
         not a candidate state no matter what it contains.
      2. Among the groups that qualify for a given key, select the one
         with the latest effective_date <= as_of — the applicable state.
         Ties are impossible here, since effective_date is itself part of
         the grouping key (two groups cannot share one).
      3. ONLY WITHIN that one selected group is the within-group tie
         resolved (same rule as resolve_current_per_key): the version with
         the latest qualifying mode-timestamp wins, or
         AmbiguousRevisionError is raised if more than one version ties
         for it. A tie in any group that was NOT selected — future or
         obsolete — never reaches this step and never raises.

    Deliberately not the default behavior for every entity: ordinary facts
    (e.g. a metric observation describing a past fiscal quarter) must
    remain queryable via resolve_current_per_key without an effective-date
    gate, since a historical observation's effective period being in the
    past is normal, not a reason to hide it.
    """
    grouped_by_state: dict[tuple[Hashable, dt.datetime], list[T]] = {}
    for record in records:
        state_key = (key_fn(record), effective_at_fn(record))
        grouped_by_state.setdefault(state_key, []).append(record)

    qualifying_effective_dates_by_key: dict[Hashable, list[dt.datetime]] = {}
    for (key, effective_at), versions in grouped_by_state.items():
        if effective_at > as_of:
            continue  # not yet effective -> not a candidate state at all, regardless of contents
        if any(timestamp_for_mode(v, mode) <= as_of for v in versions):  # type: ignore[arg-type]
            qualifying_effective_dates_by_key.setdefault(key, []).append(effective_at)

    current: list[T] = []
    for key, effective_dates in qualifying_effective_dates_by_key.items():
        selected_effective_at = max(effective_dates)
        versions = grouped_by_state[(key, selected_effective_at)]
        candidates = [v for v in versions if timestamp_for_mode(v, mode) <= as_of]  # type: ignore[arg-type]
        # candidates is non-empty by construction: this (key, effective_at)
        # pair was only added to qualifying_effective_dates_by_key above
        # because at least one version satisfied this exact condition.
        winner = _pick_unambiguous_winner(
            candidates,
            lambda v: timestamp_for_mode(v, mode),
            key=(key, selected_effective_at),
            context_label=mode.value,
        )
        current.append(winner)
    return current


def require_dependent_not_before_dependency(
    *,
    dependent_publicly_available_at: dt.datetime,
    dependent_recorded_at: dt.datetime,
    dependency_publicly_available_at: dt.datetime,
    dependency_recorded_at: dt.datetime,
    dependent_label: str,
    dependency_label: str,
) -> None:
    """Enforce temporal consistency across an evidence-chain dependency
    edge (Phase 1 review round 2, point 1): a chunk citing a document, an
    observation citing a document/chunk, or a derived observation citing
    its inputs cannot be knowable to research, or recorded by this engine,
    before the evidence it depends on was.

    Checked independently per timestamp dimension:
      - publicly_available_at: a claim cannot become publicly knowable
        before the evidence that supports it did.
      - recorded_at: this engine cannot have recorded a dependent claim
        before it recorded the evidence that claim depends on.

    A legitimate historical backfill remains valid as long as the WHOLE
    chain is backfilled consistently (the dependent's publicly_available_at
    is still >= the dependency's) — this does not reintroduce any
    assumption about publicly_available_at vs. ingested_at/recorded_at
    ordering, which validate_temporal_fields deliberately leaves
    unconstrained.
    """
    if dependent_publicly_available_at < dependency_publicly_available_at:
        raise TemporalIntegrityError(
            f"{dependent_label}'s publicly_available_at ({dependent_publicly_available_at}) precedes "
            f"{dependency_label}'s publicly_available_at ({dependency_publicly_available_at}); it cannot "
            "have been knowable to research before the evidence it depends on was"
        )
    if dependent_recorded_at < dependency_recorded_at:
        raise TemporalIntegrityError(
            f"{dependent_label}'s recorded_at ({dependent_recorded_at}) precedes {dependency_label}'s "
            f"recorded_at ({dependency_recorded_at}); this engine cannot have recorded it before "
            "recording the evidence it depends on"
        )


def require_timezone_aware(name: str, value: Optional[dt.datetime]) -> None:
    if value is not None and value.tzinfo is None:
        raise TemporalIntegrityError(f"{name} must be timezone-aware; got a naive datetime {value!r}")


def validate_temporal_fields(
    *,
    ingested_at: dt.datetime,
    recorded_at: dt.datetime,
    publicly_available_at: Optional[dt.datetime] = None,
    superseded_publicly_at: Optional[dt.datetime] = None,
    superseded_in_system_at: Optional[dt.datetime] = None,
) -> None:
    """The one shared temporal-invariant check every Phase 1 entity's
    __post_init__ calls (Phase 1 review point 2). Raises
    TemporalIntegrityError immediately on violation — invalid intervals
    must never reach storage, let alone corrupt a later query.

    Deliberately does NOT check publicly_available_at against ingested_at
    in either direction: a legitimate historical backfill has
    publicly_available_at far in the past and ingested_at/recorded_at far
    in the future, and no assumption about their relative order should be
    baked in here.
    """
    for name, value in (
        ("ingested_at", ingested_at),
        ("recorded_at", recorded_at),
        ("publicly_available_at", publicly_available_at),
        ("superseded_publicly_at", superseded_publicly_at),
        ("superseded_in_system_at", superseded_in_system_at),
    ):
        require_timezone_aware(name, value)

    if ingested_at > recorded_at:
        raise TemporalIntegrityError(
            f"ingested_at ({ingested_at}) must be <= recorded_at ({recorded_at}); a record cannot be "
            "persisted before it was ingested"
        )
    if superseded_publicly_at is not None and publicly_available_at is not None:
        if superseded_publicly_at < publicly_available_at:
            raise TemporalIntegrityError(
                f"superseded_publicly_at ({superseded_publicly_at}) precedes this record's own "
                f"publicly_available_at ({publicly_available_at}); a record cannot be superseded "
                "before it was even available"
            )
    if superseded_in_system_at is not None and superseded_in_system_at < recorded_at:
        raise TemporalIntegrityError(
            f"superseded_in_system_at ({superseded_in_system_at}) precedes this record's own "
            f"recorded_at ({recorded_at}); a record cannot be superseded before it was recorded"
        )


class AppendOnlyStore:
    """Generic in-memory append-only store for temporal records, grouped by
    a caller-supplied logical key.

    `add()` only ever appends — it never mutates or reorders a previously
    stored record, and never inspects insertion order for correctness.
    "What is current as of T" is recomputed fresh on every `as_of()` call
    via resolve_current_per_key, so records may be added in ANY order,
    including a restatement arriving before the original it restates
    (Phase 1 review point 1).
    """

    def __init__(self, key_fn: Callable[[object], Hashable]) -> None:
        self._key_fn = key_fn
        self._records: list[object] = []

    def add(self, record: object) -> None:
        self._records.append(record)

    def all(self) -> list[object]:
        return list(self._records)

    def history_for_key(self, key: Hashable) -> list[object]:
        return [r for r in self._records if self._key_fn(r) == key]

    def as_of(self, as_of: dt.datetime, mode: AsOfMode) -> list[object]:
        return resolve_current_per_key(self._records, self._key_fn, as_of, mode)

    def as_of_matching(
        self, as_of: dt.datetime, mode: AsOfMode, predicate: Callable[[object], bool]
    ) -> list[object]:
        """Like as_of(), but restricted to records satisfying `predicate`
        BEFORE temporal resolution (Phase 1 review round 4, point 1).

        Any scoped accessor (e.g. "observations for this one company",
        "the definition for this one metric_id", "actions involving this
        one security") must filter to its own scope first and only then
        resolve current-ness — otherwise an ambiguous tie belonging to a
        completely unrelated key would abort a query that has nothing to
        do with it. `as_of()` itself deliberately stays scope-agnostic
        (whole-repository queries, e.g. "the entire document set as of T",
        have no narrower scope to filter to); this method exists
        specifically for accessors that DO have one.
        """
        scoped = [r for r in self._records if predicate(r)]
        return resolve_current_per_key(scoped, self._key_fn, as_of, mode)
