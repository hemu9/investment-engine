"""Methodology-version lineage (`MethodologyVersion`, Slice A: schema +
repository), per docs/ENGINE_SPEC.md §64-65 and
docs/METHODOLOGY_VERSIONS_DESIGN.md.

`methodology_version` is an OPAQUE identity string. No semantic or
numeric ordering is ever parsed from it anywhere in this module --
"methodology_v2.4" is never treated as "later than" "methodology_v2.2"
by string or version-number comparison. Succession between versions is
determined ENTIRELY by `previous_version` links, resolved by
`InMemoryMethodologyVersionRepository`, never by comparing or parsing
labels. This is deliberate: the real history this lineage will
eventually record (`methodology_v2.1` -> `methodology_v2.2` ->
`methodology_v2.4`, with `methodology_v2.3` never adopted at all,
per docs/METHODOLOGY_VERSIONS_DESIGN.md §8) already has a numeric gap
that carries no ordering meaning -- a label-parsing approach would
either have to special-case that gap or draw a wrong conclusion from
it. Neither this module nor its repository special-cases any specific
version label.

`previous_version` is the immediately preceding ADOPTED methodology
version's own `methodology_version` identity, or `None` for the root
(first-ever adopted) version. A skipped, never-adopted label never
appears as a `previous_version` value or as a stored record at all --
its absence is not a "gap" in this chain, since the chain only ever
describes versions that were actually adopted (see
`InMemoryMethodologyVersionRepository`'s own docstring for the
enforced lineage shape).

`effective_at`/`effective_at_precision` describe WHEN a version began
governing, at whatever precision is honestly known -- never used to
derive succession (see above); purely informational world-time
context, per `EffectiveAtPrecision`'s own docstring.

`adoption_rfc_ref` is the file path of the Method Change RFC whose
approval established THIS specific top-level methodology version --
lightweight documentary provenance only, matching how ENGINE_SPEC
section numbers and RFC filenames are already cited as plain,
unvalidated strings throughout every other module in this codebase.
It is never parsed, and no repository convention in this codebase
requires a referenced document to exist on disk, so none is imposed
here either.

`recorded_at` is this record's own system-time: when this repository
actually persisted it, independent of `effective_at`. No ordering is
required between the two -- a version may be recorded well after it
became effective (as every version this design will eventually
bootstrap in Slice B will be), or effective in the future relative to
when it was recorded.

Deliberately NOT implemented here, and why: `active()`/`active_as_of()`
or any historical-replay resolver (no real caller exists yet -- "which
version is currently adopted" is designed to be derivable, as the
unique lineage tail, whenever one does; building the query before a
caller needs it would be exactly the complexity-without-earned-value
pattern docs/METHODOLOGY_VERSIONS_DESIGN.md §4 rejects); a `status`/
`ACTIVE`/`SUPERSEDED` field (would reintroduce the exact mutable-
supersession-flag anti-pattern `point_in_time.temporal` already fixed
once -- see that module's own docstring); a correction/supersession
mechanism for an already-stored record; the real historical rows
themselves (Slice B, not this slice).
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "EffectiveAtPrecision",
    "MethodologyVersion",
    "MethodologyVersionRepository",
    "InMemoryMethodologyVersionRepository",
]


class EffectiveAtPrecision(Enum):
    """How precisely `MethodologyVersion.effective_at` is actually known.

    EXACT      -- `effective_at` is required; the timestamp itself is
                  authoritative.
    DATE_ONLY  -- `effective_at` is required; only the calendar date is
                  authoritative. Stored normalized to 00:00:00 UTC (a
                  storage-representation convention only -- it does NOT
                  assert that adoption actually occurred at midnight) so
                  that an arbitrary time-of-day component can never make
                  two records describing the same date compare unequal.
                  The time-of-day component must never participate in
                  methodology ordering (succession is decided entirely
                  by `previous_version`, never by comparing
                  `effective_at` values -- see this module's own
                  docstring).
    UNKNOWN    -- `effective_at` must be `None`. Never a fabricated
                  sentinel timestamp: a genuinely unknown adoption date
                  must never be represented as though it were a known
                  one.
    """

    EXACT = "EXACT"
    DATE_ONLY = "DATE_ONLY"
    UNKNOWN = "UNKNOWN"


_DATE_ONLY_TIME_COMPONENTS = (0, 0, 0, 0)


def _validate_effective_at(effective_at: Optional[dt.datetime], precision: EffectiveAtPrecision) -> None:
    if not isinstance(precision, EffectiveAtPrecision):
        raise ValueError(f"effective_at_precision must be an EffectiveAtPrecision member, got {precision!r}")

    if precision is EffectiveAtPrecision.UNKNOWN:
        if effective_at is not None:
            raise ValueError(
                "effective_at must be None when effective_at_precision is UNKNOWN -- "
                "never a sentinel timestamp for a genuinely unknown adoption date"
            )
        return

    if effective_at is None:
        raise ValueError(f"effective_at is required when effective_at_precision is {precision.value}")
    require_timezone_aware("effective_at", effective_at)

    if precision is EffectiveAtPrecision.DATE_ONLY:
        if effective_at.utcoffset() != dt.timedelta(0) or (
            effective_at.hour,
            effective_at.minute,
            effective_at.second,
            effective_at.microsecond,
        ) != _DATE_ONLY_TIME_COMPONENTS:
            raise ValueError(
                "DATE_ONLY effective_at must be normalized to 00:00:00 UTC (a storage-representation "
                "convention only -- it does not assert that adoption actually occurred at midnight), "
                f"got {effective_at!r}"
            )


@dataclass(frozen=True)
class MethodologyVersion:
    """One append-only record in the top-level investment-methodology
    lineage. See this module's own docstring for the full field-by-field
    rationale; this docstring states only the shape.
    """

    methodology_version: str
    previous_version: Optional[str]

    effective_at: Optional[dt.datetime]
    effective_at_precision: EffectiveAtPrecision

    adoption_rfc_ref: str

    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        _validate_methodology_version_invariants(self)


def _validate_methodology_version_invariants(version: MethodologyVersion) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `version`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time. Does NOT check anything requiring
    the real referenced predecessor (existence, lineage-tail position)
    -- that is `InMemoryMethodologyVersionRepository.add()`'s job
    alone."""
    if not version.methodology_version or not version.methodology_version.strip():
        raise ValueError("methodology_version must be a non-empty string")
    if version.previous_version is not None and not version.previous_version.strip():
        raise ValueError("previous_version must be None or a non-empty string")
    if not version.adoption_rfc_ref or not version.adoption_rfc_ref.strip():
        raise ValueError("adoption_rfc_ref must be a non-empty string")

    require_timezone_aware("recorded_at", version.recorded_at)
    _validate_effective_at(version.effective_at, version.effective_at_precision)


class MethodologyVersionRepository(ABC):
    @abstractmethod
    def add(self, version: MethodologyVersion) -> None: ...

    @abstractmethod
    def get(self, methodology_version: str) -> Optional[MethodologyVersion]: ...

    @abstractmethod
    def all_versions(self) -> tuple[MethodologyVersion, ...]: ...


class InMemoryMethodologyVersionRepository(MethodologyVersionRepository):
    """Keyed by permanent `methodology_version` -- append-only, matching
    every other Phase 1-9 record. Enforces exactly one linear,
    single-rooted, single-tailed lineage:

      - **unique identity** -- no two stored records may share one
        `methodology_version`;
      - **single root** -- at most one stored record may have
        `previous_version = None`; `add()` rejects a second one;
      - **existing predecessor** -- a non-root record's
        `previous_version` must already be a stored record; a dangling
        reference is rejected;
      - **linear lineage, no branches** -- a non-root record's
        `previous_version` must be the lineage's CURRENT tail at the
        moment of insertion. Two records both claiming the same
        predecessor is rejected outright, since only one of them can
        ever match the tail (whichever is added second necessarily
        finds the first already occupying that predecessor's "child"
        position);
      - **no cycles, structurally, not by graph traversal** -- every
        non-root `add()` requires its `previous_version` to already
        exist in this repository. By induction, no record can ever
        reference a record added after itself, so a cycle can never
        form; this is a structural consequence of the existing-
        predecessor check above, not a separately implemented
        cycle-detection algorithm (see the regression test asserting
        this);
      - **`recorded_at` is monotonic along the chain** -- a non-root
        record's own `recorded_at` must be `>=` its predecessor's
        `recorded_at` (equality allowed, matching the `position.recorded_at
        >= snapshot.recorded_at` convention already used for
        `portfolio.snapshot`'s own cross-record dependency check): this
        engine cannot have recorded a later methodology version in the
        lineage before it recorded the version that version succeeds.
        This is checked independently of, and in addition to, the
        `effective_at`/`recorded_at` ordering freedom on a SINGLE record
        (`MethodologyVersion`'s own docstring) -- that freedom is about
        one record's own two timestamps; this is about `recorded_at`
        specifically, compared ACROSS two chained records.

    "Which version is currently adopted" is never stored: it is the
    unique record that is not any other stored record's
    `previous_version` -- the lineage's tail, recomputed fresh from the
    full stored set on demand (`_tail_methodology_version()`), never
    cached or mutated, mirroring `point_in_time.temporal`'s own
    "recompute current-ness from the full set, never mutate a
    supersession flag" discipline. `_tail_methodology_version()` and
    `_root_methodology_version()` are PRIVATE helpers used only to
    enforce the invariants above and to order `all_versions()` -- Slice
    A deliberately does not expose an `active()`/`active_as_of()`
    public query, since no real caller needs one yet
    (docs/METHODOLOGY_VERSIONS_DESIGN.md §4).
    """

    def __init__(self) -> None:
        self._by_id: dict[str, MethodologyVersion] = {}

    def add(self, version: MethodologyVersion) -> None:
        if version.methodology_version in self._by_id:
            raise ValueError(
                f"methodology_version {version.methodology_version!r} already exists; "
                "methodology versions are permanent"
            )

        _validate_methodology_version_invariants(version)

        if version.previous_version is None:
            existing_root = self._root_methodology_version()
            if existing_root is not None:
                raise ValueError(
                    f"cannot add {version.methodology_version!r} as a root (previous_version=None); "
                    f"a root already exists: {existing_root!r}"
                )
        else:
            predecessor = self._by_id.get(version.previous_version)
            if predecessor is None:
                raise ValueError(
                    f"{version.methodology_version!r} references previous_version "
                    f"{version.previous_version!r}, which does not exist"
                )
            tail = self._tail_methodology_version()
            if version.previous_version != tail:
                raise ValueError(
                    f"{version.methodology_version!r} references previous_version "
                    f"{version.previous_version!r}, but the current lineage tail is {tail!r}; "
                    "a new methodology version must extend the existing lineage's tail, "
                    "never branch from an earlier record"
                )
            if version.recorded_at < predecessor.recorded_at:
                raise ValueError(
                    f"{version.methodology_version!r} has recorded_at ({version.recorded_at}) which "
                    f"precedes its predecessor {predecessor.methodology_version!r}'s own recorded_at "
                    f"({predecessor.recorded_at}); this engine cannot have recorded a later methodology "
                    "version before it recorded the version that version succeeds"
                )

        self._by_id[version.methodology_version] = version

    def get(self, methodology_version: str) -> Optional[MethodologyVersion]:
        return self._by_id.get(methodology_version)

    def all_versions(self) -> tuple[MethodologyVersion, ...]:
        """Every stored version, in lineage order (root first, tail
        last) -- never version-label order, since `methodology_version`
        is an opaque identity (see this module's own docstring)."""
        ordered: list[MethodologyVersion] = []
        current = self._root_methodology_version()
        while current is not None:
            version = self._by_id[current]
            ordered.append(version)
            current = self._child_of(current)
        return tuple(ordered)

    def _root_methodology_version(self) -> Optional[str]:
        for methodology_version, version in self._by_id.items():
            if version.previous_version is None:
                return methodology_version
        return None

    def _tail_methodology_version(self) -> Optional[str]:
        referenced = {v.previous_version for v in self._by_id.values() if v.previous_version is not None}
        for methodology_version in self._by_id:
            if methodology_version not in referenced:
                return methodology_version
        return None

    def _child_of(self, methodology_version: str) -> Optional[str]:
        for candidate in self._by_id.values():
            if candidate.previous_version == methodology_version:
                return candidate.methodology_version
        return None
