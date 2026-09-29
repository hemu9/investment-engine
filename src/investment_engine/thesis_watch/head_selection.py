"""Current-structural-head selection, per
docs/THESIS_VERSION_SELECTION_DESIGN.md.

`select_current_thesis_heads` returns every `ThesisVersion` that is (a)
for the given company (exact) and security (Optional-tolerant), (b)
knowable to the engine at `as_of` under `mode`, and (c) not referenced
as any OTHER version satisfying (a)+(b)'s own
`previous_thesis_version_id` -- a structural lineage tip within the
PIT-eligible view.

**V1 terminology, stated precisely (design doc's own clarification):**
this function derives a `CURRENT STRUCTURAL HEAD` -- a purely
graph-structural fact about the stored `previous_thesis_version_id`
chain. It does NOT derive, claim, or imply `OPEN`/`LIVE THESIS` status
(whether a lineage is still being actively researched, as opposed to
abandoned, invalidated, or quietly superseded by an unrelated
replacement lineage) -- no field anywhere on `ThesisVersion` records
that, and this module does not invent one. A returned head may be a
years-old, effectively-abandoned lineage's own tip; this function
cannot tell the difference, and its name is chosen specifically not to
imply it can.

Multiple heads are not an error (design doc §6/§7): two independent
`thesis_id` lineages for the same company/security each contribute
their own tip, and a fork (two versions sharing one predecessor)
produces two equally-ranked tips within one lineage. Neither case is
arbitrated here -- no tie-break by version number, `recorded_at`,
`as_of_time`, or insertion order is applied to pick a single winner,
per the design's own explicit rejection of doing so.

PIT correctness (design doc §9): filtering to what is knowable at `T`
happens FIRST; "referenced as predecessor" is then computed only
within that already-filtered view -- mirroring
`point_in_time.temporal.resolve_current_state_per_key`'s own
select-then-resolve correction, never resolve-then-select. A version
recorded after `T` can therefore never make an earlier version look
"superseded" at an earlier replay time, and never itself appears as a
head at a time before it was knowable.

Does not call `point_in_time.temporal.timestamp_for_mode`/
`resolve_current_per_key` directly: those require a
`publicly_available_at` attribute, which `ThesisVersion` does not
carry (it uses `as_of_time` for that role, like every other Phase 5-9
record) -- verified, not assumed, against `TemporalRecord`'s own
Protocol shape. `thesis_version_timestamp_for_mode` below reimplements
the identical two-branch mapping locally (public: `attention_queue`,
`research_queue`, and `orchestration.daily_input_acquisition` all reuse
it directly rather than re-deriving the same mapping), exactly matching
the substitution every other `ThesisVersion`-referencing repository
already makes.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.point_in_time.temporal import AsOfMode, require_timezone_aware
from investment_engine.thesis.thesis_version import ThesisVersion, ThesisVersionRepository

__all__ = ["select_current_thesis_heads", "thesis_version_timestamp_for_mode"]


def thesis_version_timestamp_for_mode(thesis: ThesisVersion, mode: AsOfMode) -> dt.datetime:
    if mode is AsOfMode.RESEARCH:
        return thesis.as_of_time
    if mode is AsOfMode.OPERATIONAL_REPLAY:
        return thesis.recorded_at
    raise ValueError(f"unknown AsOfMode: {mode!r}")  # pragma: no cover - exhaustive enum


def select_current_thesis_heads(
    thesis_versions: ThesisVersionRepository,
    *,
    company_id: str,
    security_id: Optional[str],
    as_of: dt.datetime,
    mode: AsOfMode,
) -> tuple[ThesisVersion, ...]:
    """See this module's own docstring for the full rationale. Returns
    0, 1, or N `ThesisVersion`s, ordered by `(as_of_time, thesis_version_id)`
    -- the same "sort by `as_of_time` for caller convenience" convention
    `ThesisVersionRepository.for_thesis()` already uses, with
    `thesis_version_id` appended only as a deterministic tie-break for
    replay stability. This ordering carries no claim of preference or
    authority between multiple returned heads."""
    require_timezone_aware("as_of", as_of)

    scoped = thesis_versions.for_company(company_id)
    pit_eligible = [
        t for t in scoped
        if (security_id is None or t.security_id is None or t.security_id == security_id)
        and thesis_version_timestamp_for_mode(t, mode) <= as_of
    ]

    referenced_as_predecessor = {
        t.previous_thesis_version_id for t in pit_eligible if t.previous_thesis_version_id is not None
    }
    heads = [t for t in pit_eligible if t.thesis_version_id not in referenced_as_predecessor]

    return tuple(sorted(heads, key=lambda t: (t.as_of_time, t.thesis_version_id)))
