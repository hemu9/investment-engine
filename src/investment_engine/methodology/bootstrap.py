"""Bootstrap the three real, already-adopted methodology versions into a
`MethodologyVersionRepository`, per docs/METHODOLOGY_VERSIONS_DESIGN.md
§8 and docs/METHODOLOGY_VERSIONS_SLICE_B_CHECKPOINT.md.

**Explicit operation only -- no import-time side effects.** Nothing in
this module runs at import time beyond defining the function and its
constant lineage data. There is no hidden global repository, no
singleton, and no module-level construction of `MethodologyVersion`
instances (each is built fresh, inside the function, only when it is
actually called). A caller must explicitly invoke
`bootstrap_methodology_versions()` against a repository it already
owns; the package remains fully usable with an empty repository
everywhere else (tests, other contexts) without ever touching this
module.

**Authoritative sources, verified directly against the approved RFCs
themselves, not inferred from Git history:**

- `methodology_v2.1` -- adopted 2026-09-17, per
  `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md`'s own Decision line
  ("Approved by the user on 2026-09-17 for inclusion in the
  source-of-truth design...").
- `methodology_v2.2` -- adopted 2026-09-17 (the same calendar date as
  `v2.1`; no time-of-day is stated in either RFC, and none is invented
  here -- see `docs/METHODOLOGY_VERSIONS_DESIGN.md` §7/§8 for why
  succession between the two is decided by the `previous_version` chain,
  never by comparing these identical dates), per
  `docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`'s own header
  ("**Approval date:** 2026-09-17").
- `methodology_v2.4` -- adopted 2026-09-23, per
  `docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`'s
  own header ("**Approval date:** 2026-09-23").

None of the three RFCs states an exact time-of-day for its own
approval -- only a calendar date. `effective_at_precision` is therefore
`DATE_ONLY` for all three, per `EffectiveAtPrecision`'s own contract:
`effective_at` is stored normalized to 00:00:00 UTC (Slice A's
canonical `DATE_ONLY` representation), which is a storage convention
only and never asserts that any adoption actually happened at
midnight.

**`methodology_v2.3` never appears here, and never will.** Per
`docs/ENGINE_SPEC.md` §64 and
`docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`'s own
Decision section, `v2.3` was proposed during that RFC's drafting but
the user's actual approval advanced directly from `v2.2` to `v2.4`.
`v2.3` was never adopted, so it has -- and will always have -- no
`MethodologyVersion` record. Its absence between `v2.2` and `v2.4` is
not a chain gap (see `versions.py`'s own module docstring): the chain
only ever describes versions that were actually adopted, and
`methodology_version` is treated as an opaque identity throughout this
module -- nothing here parses "v2.1"/"v2.2"/"v2.4" as numbers or
assumes they must be contiguous.

**`recorded_at` is supplied by the caller, always.** It represents
when this bootstrap operation actually ran -- i.e., when the
`methodology_versions` ledger itself first came to possess these
records -- never the historical adoption date. Backdating it would
misrepresent this table's own `recorded_at` semantics: the ledger did
not exist as data until this bootstrap runs, so the engine cannot have
"recorded" these versions any earlier than that (`docs/
METHODOLOGY_VERSIONS_DESIGN.md` §8, directly reusing the same lesson
already established for `Position`'s own backfill semantics). No clock
or time-injection abstraction exists elsewhere in this codebase to
reuse, so a single explicit `recorded_at` keyword argument is used
instead of inventing one.

**Idempotency:** calling this function against a repository that
already contains exactly these three records, with exactly these
historical field values (identity, `previous_version`, `effective_at`,
`effective_at_precision`, `adoption_rfc_ref` -- `recorded_at` is
deliberately excluded from this comparison, since it correctly differs
between bootstrap calls made at different times), is a no-op that
returns the already-stored records unchanged -- it never re-adds them,
never duplicates them, and never touches their original `recorded_at`.
Calling it against a repository containing ANY other non-empty state
(a genuinely different history, or an incomplete/partial subset of
this lineage) raises `ValueError` rather than attempting to reconcile,
complete, or rewrite it. A partial-but-consistent prefix (e.g., only
`v2.1` present, matching exactly) is deliberately NOT auto-completed:
building "resume a partial bootstrap" logic would be exactly the
general migration/reconciliation framework this slice is not meant to
build, and a partial state occurring in practice would itself be a
signal something already went wrong that deserves a human look, not a
silent continuation. See the Slice B checkpoint for the full tradeoff
discussion.
"""

from __future__ import annotations

import datetime as dt

from investment_engine.methodology.versions import (
    EffectiveAtPrecision,
    MethodologyVersion,
    MethodologyVersionRepository,
)

__all__ = ["bootstrap_methodology_versions"]


def _date_only_utc(year: int, month: int, day: int) -> dt.datetime:
    return dt.datetime(year, month, day, tzinfo=dt.timezone.utc)


# The historical facts this bootstrap encodes. `previous_version=None`
# marks the root; every other entry's `previous_version` is the
# immediately preceding entry's own identity -- asserted here exactly
# as the real approved RFCs establish it, not derived from parsing the
# version labels themselves.
_ADOPTED_LINEAGE: tuple[dict, ...] = (
    {
        "methodology_version": "methodology_v2.1",
        "previous_version": None,
        "effective_at": _date_only_utc(2026, 9, 17),
        "adoption_rfc_ref": "docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md",
    },
    {
        "methodology_version": "methodology_v2.2",
        "previous_version": "methodology_v2.1",
        "effective_at": _date_only_utc(2026, 9, 17),
        "adoption_rfc_ref": "docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md",
    },
    {
        "methodology_version": "methodology_v2.4",
        "previous_version": "methodology_v2.2",
        "effective_at": _date_only_utc(2026, 9, 23),
        "adoption_rfc_ref": "docs/METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md",
    },
)


def _matches_expected_history(stored: MethodologyVersion, spec: dict) -> bool:
    return (
        stored.previous_version == spec["previous_version"]
        and stored.effective_at == spec["effective_at"]
        and stored.effective_at_precision is EffectiveAtPrecision.DATE_ONLY
        and stored.adoption_rfc_ref == spec["adoption_rfc_ref"]
    )


def bootstrap_methodology_versions(
    repository: MethodologyVersionRepository, *, recorded_at: dt.datetime,
) -> tuple[MethodologyVersion, ...]:
    """Insert the three real, adopted methodology-version records
    (`methodology_v2.1` -> `methodology_v2.2` -> `methodology_v2.4`,
    `methodology_v2.3` never included) into `repository`, through the
    ordinary `add()` API -- every Slice A repository invariant (unique
    identity, single root, existing predecessor, tail-only extension)
    is enforced exactly as it would be for any other caller.

    `recorded_at` must be timezone-aware and must represent the actual
    time this bootstrap operation runs -- never the historical adoption
    date, and never derived from `effective_at`.

    If `repository` is empty, all three records are added and returned,
    in lineage order.

    If `repository` already contains exactly these three records with
    matching historical field values (ignoring `recorded_at`, which
    legitimately differs between calls), nothing is added or changed;
    the already-stored records are returned, in lineage order.

    If `repository` contains anything else -- a different history, or
    an incomplete/partial subset of this lineage -- `ValueError` is
    raised. This function never rewrites, completes, or reconciles
    existing history; see this module's own docstring for why.
    """
    existing = repository.all_versions()

    if existing:
        expected_ids = tuple(spec["methodology_version"] for spec in _ADOPTED_LINEAGE)
        existing_ids = tuple(v.methodology_version for v in existing)
        if existing_ids != expected_ids:
            raise ValueError(
                "methodology_versions repository does not contain exactly the expected adopted "
                f"lineage {expected_ids!r}; found {existing_ids!r}. Refusing to add, rewrite, or "
                "reconcile conflicting or incomplete methodology history."
            )
        for stored, spec in zip(existing, _ADOPTED_LINEAGE):
            if not _matches_expected_history(stored, spec):
                raise ValueError(
                    f"methodology_versions repository already contains {stored.methodology_version!r} "
                    "with historical field values that do not match the expected bootstrap data; "
                    "refusing to silently reconcile conflicting history."
                )
        return existing

    inserted = []
    for spec in _ADOPTED_LINEAGE:
        version = MethodologyVersion(
            methodology_version=spec["methodology_version"],
            previous_version=spec["previous_version"],
            effective_at=spec["effective_at"],
            effective_at_precision=EffectiveAtPrecision.DATE_ONLY,
            adoption_rfc_ref=spec["adoption_rfc_ref"],
            recorded_at=recorded_at,
        )
        repository.add(version)
        inserted.append(version)
    return tuple(inserted)
