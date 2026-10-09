"""Bootstrap the four real, already-adopted methodology versions into a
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
- `methodology_v2.5` -- adopted 2026-10-08, per
  `docs/METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md`'s own
  header ("APPROVED WITH AMENDMENTS by the owner, 2026-10-08") and its
  Decision section. As for every earlier row, `effective_at` is the
  adoption RFC's own approval date, not the date its canonicalization
  into `docs/ENGINE_SPEC.md` (§83) was merged.

None of the four RFCs states an exact time-of-day for its own
approval -- only a calendar date. `effective_at_precision` is therefore
`DATE_ONLY` for all four, per `EffectiveAtPrecision`'s own contract:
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

**Idempotency (a valid prefix is completed, never rewritten):** this
function treats the expected lineage as an ordered sequence
(`methodology_v2.1` -> `methodology_v2.2` -> `methodology_v2.4` ->
`methodology_v2.5`) and compares whatever is already stored against it as a PREFIX match on the
historically authoritative fields (`methodology_version`,
`previous_version`, `effective_at`, `effective_at_precision`,
`adoption_rfc_ref`) -- deliberately excluding `recorded_at`, which
correctly differs between separate bootstrap calls and must never be
required to match, let alone be rewritten, on an already-stored row.

- **Empty repository** -- all four records are inserted (through the
  ordinary `add()` API) using the supplied `recorded_at`, and returned.
- **Exact complete lineage already present** -- a no-op. No writes
  occur; the already-stored records, with their own original
  `recorded_at` values untouched, are returned exactly as they are.
- **Exact valid prefix already present** (e.g. only `v2.1`, or
  `v2.1` -> `v2.2`, or the three-record lineage an earlier revision of
  this function produced, before `v2.5` was adopted) -- the existing rows are left completely alone
  (never re-added, never touched, their original `recorded_at`
  preserved); only the missing rows are appended, through the ordinary
  `add()` API, using THIS call's supplied `recorded_at`.
- **Anything else** -- an existing record's historical fields disagree
  with what this bootstrap expects at that position, an unexpected
  record appears in the lineage, or the existing lineage is longer than
  the four expected records -- `ValueError` is raised, with **no
  writes performed at all**. The full existing lineage is validated
  against the expected sequence, entry by entry, before any `add()`
  call is made, specifically so a detected conflict never leaves the
  repository partially modified. This function never rewrites,
  completes-past-a-conflict, or reconciles existing history -- it only
  ever appends to a lineage it has already fully verified is a valid
  prefix of the real, adopted history. See the Slice B checkpoint for
  the full reasoning.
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
    {
        "methodology_version": "methodology_v2.5",
        "previous_version": "methodology_v2.4",
        "effective_at": _date_only_utc(2026, 10, 8),
        "adoption_rfc_ref": "docs/METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md",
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
    """Ensure the four real, adopted methodology-version records
    (`methodology_v2.1` -> `methodology_v2.2` -> `methodology_v2.4` ->
    `methodology_v2.5`, `methodology_v2.3` never included) exist in
    `repository`, inserting
    only whatever is genuinely missing, through the ordinary `add()`
    API -- every Slice A repository invariant (unique identity, single
    root, existing predecessor, tail-only extension) is enforced exactly
    as it would be for any other caller.

    `recorded_at` must be timezone-aware and must represent the actual
    time THIS call runs -- never the historical adoption date, and
    never derived from `effective_at`. It is used only for records this
    call actually inserts; an already-stored record's own `recorded_at`
    is never read, compared, or overwritten.

    Returns the full four-record lineage, in order, whether some, all,
    or none of it already existed before this call.

    Raises `ValueError`, with no writes performed at all, if the
    existing lineage is not an exact prefix of the expected four
    records (see this module's own docstring for the full case
    breakdown). Validation is completed in full, against every existing
    record, before any `add()` call is attempted, so a detected
    conflict never leaves `repository` partially modified.
    """
    existing = repository.all_versions()

    if len(existing) > len(_ADOPTED_LINEAGE):
        raise ValueError(
            "methodology_versions repository contains more records than the expected adopted "
            f"lineage of {len(_ADOPTED_LINEAGE)}; found {[v.methodology_version for v in existing]!r}. "
            "Refusing to add, rewrite, or reconcile history outside this bootstrap's scope."
        )

    for stored, spec in zip(existing, _ADOPTED_LINEAGE):
        if stored.methodology_version != spec["methodology_version"] or not _matches_expected_history(stored, spec):
            raise ValueError(
                f"methodology_versions repository already contains {stored.methodology_version!r} at "
                f"the position expected for {spec['methodology_version']!r}, with historical field "
                "values that do not match the expected bootstrap data; refusing to silently reconcile "
                "conflicting or out-of-order methodology history."
            )

    inserted = []
    for spec in _ADOPTED_LINEAGE[len(existing):]:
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

    return existing + tuple(inserted)
