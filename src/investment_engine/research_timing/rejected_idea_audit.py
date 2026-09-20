"""`REJECTED_IDEA_AUDIT_SAMPLE` / `REJECTED_IDEA_AUDIT_DRAW`, per
docs/ENGINE_SPEC.md §81.12.

Mirrors §81.8's own preregister-then-select discipline:
`RejectedIdeaAuditSample` is the frozen, ex-ante rule; `RejectedIdeaAuditDraw`
is the deterministic act of applying it. The draw freezes the exact
eligible population, not only its size — the core anti-cherry-picking
boundary — and is computed with zero access to any candidate's
later-realized outcome, mirroring `HistoricalCase`/`CaseOutcome`'s
structural separation.

**Population source integrity (§81.12).** This module does NOT expose a
production population-builder/drawer that accepts a caller-supplied
population and presents it as an honestly derived rejected-idea
population. A real production population must be deterministically
derived from a persisted candidate/decision repository by applying
`population_definition`/the population window/`drawn_at` against it —
that repository does not exist yet (§39/§81.14), so that derivation is
deferred. What this module DOES provide — the immutable schema, the
repository's internal-consistency validation, and the
`SIMPLE_RANDOM_HASH_V1` deterministic sampling primitive — is usable now,
including for tests that hand-construct a population; it is simply not,
by itself, a claim that any given population was honestly derived from a
real source.

`sampling_method` supports exactly one executable value in this slice:
`SIMPLE_RANDOM_HASH_V1`. `STRATIFIED_RANDOM`/`SYSTEMATIC` are named in
§81.12 as reserved, canonically-unspecified vocabulary — deliberately
absent from `SamplingMethod` here rather than represented as an enum
member that always fails validation; extending the enum is the correct
way to add either once its own sampling semantics and any typed
stratification-rule representation are canonically specified.
"""

from __future__ import annotations

import datetime as dt
import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "SamplingMethod",
    "simple_random_hash_v1",
    "canonical_population_hash",
    "RejectedIdeaAuditSample",
    "RejectedIdeaAuditSampleRepository",
    "InMemoryRejectedIdeaAuditSampleRepository",
    "RejectedIdeaAuditDraw",
    "RejectedIdeaAuditDrawRepository",
    "InMemoryRejectedIdeaAuditDrawRepository",
]


class SamplingMethod(Enum):
    """The one method this slice actually implements. §81.12 additionally
    names `STRATIFIED_RANDOM`/`SYSTEMATIC` as reserved vocabulary for a
    future methodology addition; they are intentionally not members here
    — constructing a sample with either name must fail at this enum's own
    construction boundary, not be silently accepted and left unexecuted."""

    SIMPLE_RANDOM_HASH_V1 = "SIMPLE_RANDOM_HASH_V1"


def simple_random_hash_v1(
    *, eligible_population_candidate_ids: Sequence[str], random_seed: str, sample_size_target: int,
) -> tuple[str, ...]:
    """The canonical §81.12 deterministic sampling-without-replacement
    primitive. Pure function — the same inputs always reproduce the same
    output, with no runtime PRNG involved:

    1. Canonicalize the eligible ids by sorting ascending as strings.
    2. For each id, compute SHA-256(UTF8(random_seed) + b"|" + UTF8(id)).
    3. Rank ascending by that digest (as a big-endian unsigned integer),
       tie-broken by ascending candidate id.
    4. Return the first min(sample_size_target, population_size).
    """
    if not random_seed:
        raise ValueError("random_seed must be a non-empty string")
    if sample_size_target <= 0:
        raise ValueError("sample_size_target must be a positive integer")

    canonical_ids = sorted(eligible_population_candidate_ids)
    if len(set(canonical_ids)) != len(canonical_ids):
        raise ValueError("eligible_population_candidate_ids must not contain duplicates")

    def _digest_key(candidate_id: str) -> tuple[int, str]:
        digest = hashlib.sha256(random_seed.encode("utf-8") + b"|" + candidate_id.encode("utf-8")).digest()
        return (int.from_bytes(digest, byteorder="big"), candidate_id)

    ranked = sorted(canonical_ids, key=_digest_key)
    take = min(sample_size_target, len(ranked))
    return tuple(ranked[:take])


def canonical_population_hash(candidate_ids: Sequence[str]) -> str:
    """A stable content hash over the exact canonical (already ascending,
    deduplicated) population tuple, using this codebase's existing
    canonical-hashing convention (`investment_engine._immutable.
    canonical_hash`) rather than inventing a parallel one."""
    return canonical_hash(list(candidate_ids))


@dataclass(frozen=True)
class RejectedIdeaAuditSample:
    """The frozen, ex-ante sampling rule, per §81.12. Deliberately has no
    `stratification_rules` field in this slice — §81.12 requires any
    stratification rule to have a typed, enforceable representation
    before it can be used, and no such representation is canonically
    specified yet; a `sampling_method = SIMPLE_RANDOM_HASH_V1` sample
    (the only supported method here) needs none."""

    audit_sample_id: str
    run_id: str
    methodology_version: str

    population_definition: str
    population_window_start: dt.datetime
    population_window_end: dt.datetime

    sampling_method: SamplingMethod
    sample_size_target: int
    random_seed: str

    preregistered_at: dt.datetime

    def __post_init__(self) -> None:
        _validate_rejected_idea_audit_sample_invariants(self)


class RejectedIdeaAuditSampleRepository(ABC):
    @abstractmethod
    def add(self, sample: RejectedIdeaAuditSample) -> None: ...

    @abstractmethod
    def get(self, audit_sample_id: str) -> Optional[RejectedIdeaAuditSample]: ...


class InMemoryRejectedIdeaAuditSampleRepository(RejectedIdeaAuditSampleRepository):
    """Keyed by permanent `audit_sample_id` — no revision concept: `add()`
    unconditionally refuses a duplicate id, matching every other frozen
    preregistration record in this codebase. `add()` independently
    re-validates every material canonical invariant against the sample's
    OWN current field values — never merely trusting that
    `__post_init__` already ran successfully at construction time — so a
    sample tampered via `object.__setattr__` after construction is still
    caught at storage."""

    def __init__(self) -> None:
        self._by_id: dict[str, RejectedIdeaAuditSample] = {}

    def add(self, sample: RejectedIdeaAuditSample) -> None:
        if sample.audit_sample_id in self._by_id:
            raise ValueError(f"audit_sample_id {sample.audit_sample_id!r} already exists; samples are permanent and immutable")
        _validate_rejected_idea_audit_sample_invariants(sample)
        self._by_id[sample.audit_sample_id] = sample

    def get(self, audit_sample_id: str) -> Optional[RejectedIdeaAuditSample]:
        return self._by_id.get(audit_sample_id)


def _validate_rejected_idea_audit_sample_invariants(sample: RejectedIdeaAuditSample) -> None:
    """Every canonical `RejectedIdeaAuditSample` invariant, re-derived
    fresh from `sample`'s own current field values. Shared by
    `RejectedIdeaAuditSample.__post_init__` (construction time) and
    `InMemoryRejectedIdeaAuditSampleRepository.add()` (storage time)."""
    require_timezone_aware("population_window_start", sample.population_window_start)
    require_timezone_aware("population_window_end", sample.population_window_end)
    require_timezone_aware("preregistered_at", sample.preregistered_at)

    if not sample.audit_sample_id or not sample.audit_sample_id.strip():
        raise ValueError("audit_sample_id must be a non-empty string")
    if not sample.population_definition or not sample.population_definition.strip():
        raise ValueError(
            "population_definition must be a non-empty string — what counts as 'rejected/non-promoted' "
            "must be preregistered, not left implicit (§81.12)"
        )
    if sample.population_window_start > sample.population_window_end:
        raise ValueError(
            f"population_window_start ({sample.population_window_start}) must not be after "
            f"population_window_end ({sample.population_window_end})"
        )
    if not isinstance(sample.sampling_method, SamplingMethod):
        raise ValueError(
            f"sampling_method must be a SamplingMethod member, got {sample.sampling_method!r} — reserved "
            "vocabulary values (STRATIFIED_RANDOM/SYSTEMATIC) are not executable in this slice"
        )
    if not isinstance(sample.sample_size_target, int) or isinstance(sample.sample_size_target, bool) or sample.sample_size_target <= 0:
        raise ValueError(f"sample_size_target must be a positive integer, got {sample.sample_size_target!r}")
    if not sample.random_seed or not sample.random_seed.strip():
        raise ValueError("random_seed must be a non-empty string")


@dataclass(frozen=True)
class RejectedIdeaAuditDraw:
    """The deterministic application of an already-frozen
    `RejectedIdeaAuditSample`, per §81.12. Freezes the exact eligible
    population, not only its size — `eligible_population_candidate_ids`
    is the canonical, ascending-ordered, deduplicated tuple;
    `eligible_population_hash` is a stable content hash over that exact
    tuple. This is the core anti-cherry-picking boundary: every sampled
    id must be a real member of the frozen population, and
    `population_size_at_draw` must equal the population's own length.

    A frozen population may legitimately be empty —
    `eligible_population_candidate_ids=()`, `population_size_at_draw=0`,
    `sampled_rejected_candidate_ids=()` — exactly what
    `min(sample_size_target, population_size_at_draw)` requires when the
    population size is zero; no placeholder or fake candidate is ever
    substituted.

    Constructing one directly here validates only internal consistency
    (this object's own fields); cross-checking against the referenced
    `RejectedIdeaAuditSample` (sample size, PIT, and re-deriving the
    sampling result itself) is the repository's job, below."""

    audit_draw_id: str
    audit_sample_id: str

    eligible_population_candidate_ids: tuple[str, ...]
    eligible_population_hash: str
    population_size_at_draw: int
    sampled_rejected_candidate_ids: tuple[str, ...]

    drawn_at: dt.datetime
    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "eligible_population_candidate_ids", tuple(self.eligible_population_candidate_ids))
        object.__setattr__(self, "sampled_rejected_candidate_ids", tuple(self.sampled_rejected_candidate_ids))
        _validate_rejected_idea_audit_draw_invariants(self)


class RejectedIdeaAuditDrawRepository(ABC):
    @abstractmethod
    def add(self, draw: RejectedIdeaAuditDraw) -> None: ...

    @abstractmethod
    def get(self, audit_draw_id: str) -> Optional[RejectedIdeaAuditDraw]: ...


class InMemoryRejectedIdeaAuditDrawRepository(RejectedIdeaAuditDrawRepository):
    """Keyed by permanent `audit_draw_id` — draws are permanent, matching
    every other frozen selection record in this codebase. `add()`
    independently re-validates every internal invariant fresh from the
    draw's own current field values (never merely trusting that
    `__post_init__` already ran successfully at construction time), and
    re-verifies, against the ACTUAL referenced `RejectedIdeaAuditSample`:
    the sample exists; the draw does not precede the sample's own
    preregistration; the sampled count equals
    `min(sample_size_target, population_size_at_draw)`; and — the
    strongest check — re-running the sample's own `sampling_method`
    against the frozen `eligible_population_candidate_ids`/`random_seed`
    reproduces `sampled_rejected_candidate_ids` EXACTLY, rejecting any
    tampered or hand-substituted sampled set or order."""

    def __init__(self, *, audit_samples: RejectedIdeaAuditSampleRepository) -> None:
        self._audit_samples = audit_samples
        self._by_id: dict[str, RejectedIdeaAuditDraw] = {}

    def add(self, draw: RejectedIdeaAuditDraw) -> None:
        if draw.audit_draw_id in self._by_id:
            raise ValueError(f"audit_draw_id {draw.audit_draw_id!r} already exists; draws are permanent and immutable")

        _validate_rejected_idea_audit_draw_invariants(draw)

        sample = self._audit_samples.get(draw.audit_sample_id)
        if sample is None:
            raise ValueError(
                f"RejectedIdeaAuditDraw {draw.audit_draw_id!r} references audit_sample_id "
                f"{draw.audit_sample_id!r}, which does not exist"
            )
        if draw.drawn_at < sample.preregistered_at:
            raise ValueError(
                f"RejectedIdeaAuditDraw {draw.audit_draw_id!r} has drawn_at ({draw.drawn_at}), which is before "
                f"its own RejectedIdeaAuditSample {sample.audit_sample_id!r}'s preregistered_at "
                f"({sample.preregistered_at}) — a draw cannot occur before the sample it applies was preregistered"
            )

        expected_sample_size = min(sample.sample_size_target, draw.population_size_at_draw)
        if len(draw.sampled_rejected_candidate_ids) != expected_sample_size:
            raise ValueError(
                f"RejectedIdeaAuditDraw {draw.audit_draw_id!r} has {len(draw.sampled_rejected_candidate_ids)} "
                f"sampled ids, expected min(sample_size_target={sample.sample_size_target}, "
                f"population_size_at_draw={draw.population_size_at_draw}) = {expected_sample_size}"
            )

        if sample.sampling_method is SamplingMethod.SIMPLE_RANDOM_HASH_V1:
            expected_sample = simple_random_hash_v1(
                eligible_population_candidate_ids=draw.eligible_population_candidate_ids,
                random_seed=sample.random_seed, sample_size_target=sample.sample_size_target,
            )
            if tuple(draw.sampled_rejected_candidate_ids) != expected_sample:
                raise ValueError(
                    f"RejectedIdeaAuditDraw {draw.audit_draw_id!r}'s sampled_rejected_candidate_ids does not match "
                    "the deterministic SIMPLE_RANDOM_HASH_V1 result recomputed from its own eligible population "
                    "and its sample's random_seed"
                )
        else:
            raise ValueError(
                f"RejectedIdeaAuditSample {sample.audit_sample_id!r} has sampling_method="
                f"{sample.sampling_method!r}, which has no execution/validation path in this slice"
            )

        self._by_id[draw.audit_draw_id] = draw

    def get(self, audit_draw_id: str) -> Optional[RejectedIdeaAuditDraw]:
        return self._by_id.get(audit_draw_id)


def _validate_rejected_idea_audit_draw_invariants(draw: RejectedIdeaAuditDraw) -> None:
    """Every canonical `RejectedIdeaAuditDraw` INTERNAL invariant (i.e.
    checkable from the draw's own fields alone, without reference to its
    `RejectedIdeaAuditSample`), re-derived fresh from `draw`'s own
    current field values. Shared by `RejectedIdeaAuditDraw.__post_init__`
    (construction time) and `InMemoryRejectedIdeaAuditDrawRepository
    .add()` (storage time). An empty eligible population
    (`eligible_population_candidate_ids=()`) is legitimate and is not
    rejected here — see the class docstring."""
    require_timezone_aware("drawn_at", draw.drawn_at)
    require_timezone_aware("as_of_time", draw.as_of_time)
    require_timezone_aware("detected_at", draw.detected_at)
    require_timezone_aware("ingested_at", draw.ingested_at)
    require_timezone_aware("recorded_at", draw.recorded_at)

    if not draw.audit_draw_id or not draw.audit_draw_id.strip():
        raise ValueError("audit_draw_id must be a non-empty string")
    if not draw.audit_sample_id or not draw.audit_sample_id.strip():
        raise ValueError("audit_sample_id must be a non-empty string")

    if list(draw.eligible_population_candidate_ids) != sorted(draw.eligible_population_candidate_ids):
        raise ValueError("eligible_population_candidate_ids must be in canonical ascending order")
    if len(set(draw.eligible_population_candidate_ids)) != len(draw.eligible_population_candidate_ids):
        raise ValueError("eligible_population_candidate_ids must not contain duplicate ids")

    if draw.population_size_at_draw != len(draw.eligible_population_candidate_ids):
        raise ValueError(
            f"population_size_at_draw ({draw.population_size_at_draw}) must equal "
            f"len(eligible_population_candidate_ids) ({len(draw.eligible_population_candidate_ids)})"
        )

    expected_hash = canonical_population_hash(draw.eligible_population_candidate_ids)
    if draw.eligible_population_hash != expected_hash:
        raise ValueError(
            f"eligible_population_hash {draw.eligible_population_hash!r} does not match the canonical hash "
            f"of eligible_population_candidate_ids ({expected_hash!r})"
        )

    if len(set(draw.sampled_rejected_candidate_ids)) != len(draw.sampled_rejected_candidate_ids):
        raise ValueError("sampled_rejected_candidate_ids must not contain duplicate ids")

    eligible_set = set(draw.eligible_population_candidate_ids)
    for candidate_id in draw.sampled_rejected_candidate_ids:
        if candidate_id not in eligible_set:
            raise ValueError(
                f"sampled_rejected_candidate_id {candidate_id!r} is not a member of "
                "eligible_population_candidate_ids"
            )
