"""Generic, reusable machinery for ex-ante, mechanical selection of
`EvaluationPartition.VALIDATION` (or `HIDDEN_TEST`) cases from a real,
already-committed document manifest, per `docs/ENGINE_SPEC.md` §§49/53-54
and §81.8/§81.12's own preregister-then-select discipline.

**Correction (independent review, found real):** an earlier version of
this module was used to draw a 4-company "VALIDATION" sample from
`data/corpus_v1/manifest.json` (HD/JNJ/JPM/UNH), reasoning only that
those 4 companies were absent from the 13 DEVELOPMENT
`HistoricalEvaluationCase`s. That was wrong: `docs/
OPEN_WORLD_DISCOVERY_CORPUS_V1_COMPARISON_RESULTS.md` (lines 9, 53-54,
77) documents that ALL 20 Corpus V1 documents, across all 10 companies,
were read and had extraction/judgment output produced during the
Open-World Discovery experiment -- directly by a Claude session for
UNH/HD, by scope-limited subagents for the rest. Absence from the 13
DEVELOPMENT cases proves nothing about whether a company's real content
was ever read. The corrected exposure audit and a genuinely unexposed
Corpus V2 population now live in `corpus_v2_preregistration.py`; this
module no longer claims, and must never again claim, that any Corpus V1
company is clean VALIDATION evidence.

**Mirrors `research_timing.rejected_idea_audit`'s own two-stage shape
exactly**, per instruction to reuse the existing `SIMPLE_RANDOM_HASH_V1`
protocol rather than invent a second PRNG convention:
`ValidationSelectionSample` is the frozen, ex-ante rule;
`ValidationSelectionDraw` is the deterministic act of applying it. The
draw freezes the exact eligible population, not only its size, and is
computed with zero access to any candidate's later engine output or
outcome.

**Population source integrity, now enforced, not merely asserted.** Two
further gaps independent review found, both fixed here:

1. `population_window_start`/`population_window_end` existed on the
   sample but were never actually applied when deriving the population
   -- a manifest document outside the frozen window could silently enter
   the eligible set. Now enforced against each member's own
   `publicly_available_at`.
2. The manifest file passed to `construct_validation_selection_draw()`
   was not bound to what was preregistered -- nothing prevented the
   underlying file from changing between preregistration and draw
   without detection. `ValidationSelectionSample` now carries
   `manifest_content_hash`, a SHA-256 of the manifest file's own raw
   bytes as of preregistration; `construct_validation_selection_draw()`
   re-hashes the file it is actually given and refuses to proceed on any
   mismatch."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research_timing.rejected_idea_audit import SamplingMethod, canonical_population_hash, simple_random_hash_v1

__all__ = [
    "ManifestPopulationMember",
    "hash_manifest_file",
    "derive_eligible_population_from_manifest",
    "ValidationSelectionSample",
    "ValidationSelectionDraw",
    "construct_validation_selection_draw",
]


@dataclass(frozen=True)
class ManifestPopulationMember:
    """One (company_id, document_version_id) pair read directly from a
    real, already-committed document manifest -- never hand-typed.
    `population_id` is the canonical string identity used for hashing
    and sampling; `publicly_available_at` is carried through verbatim
    from the manifest's own field, both for audit purposes and for
    population-window enforcement -- this module makes no PIT
    computation of its own beyond parsing that field as an ISO
    timestamp."""

    company_id: str
    document_version_id: str
    source_type: str
    publicly_available_at: str

    @property
    def population_id(self) -> str:
        return f"{self.company_id}::{self.document_version_id}"

    @property
    def publicly_available_at_datetime(self) -> dt.datetime:
        return dt.datetime.fromisoformat(self.publicly_available_at)


def hash_manifest_file(manifest_path: Path) -> str:
    """A stable SHA-256 over the manifest file's own raw bytes -- the
    source-binding fingerprint `ValidationSelectionSample` freezes at
    preregistration and `construct_validation_selection_draw()` verifies
    at draw time. Deliberately a raw byte hash, not `canonical_hash`
    (which is for JSON-like Python structures, not file identity)."""
    return hashlib.sha256(manifest_path.read_bytes()).hexdigest()


def derive_eligible_population_from_manifest(
    manifest_path: Path, *, excluded_company_ids: frozenset,
    window_start: dt.datetime, window_end: dt.datetime,
) -> tuple[ManifestPopulationMember, ...]:
    """Mechanically derives the eligible population from a real manifest
    file. A member is excluded for exactly two reasons: `company_id`
    membership in `excluded_company_ids`, or `publicly_available_at`
    falling outside `[window_start, window_end)` -- both frozen,
    mechanical rules, never a per-member judgment call."""
    manifest = json.loads(manifest_path.read_text())
    members = []
    for d in manifest["documents"]:
        if d["company_id"] in excluded_company_ids:
            continue
        member = ManifestPopulationMember(
            company_id=d["company_id"], document_version_id=d["document_version_id"],
            source_type=d["source_type"], publicly_available_at=d["publicly_available_at"],
        )
        if not (window_start <= member.publicly_available_at_datetime < window_end):
            continue
        members.append(member)
    return tuple(sorted(members, key=lambda m: m.population_id))


@dataclass(frozen=True)
class ValidationSelectionSample:
    """The frozen, ex-ante sampling rule -- mirrors
    `RejectedIdeaAuditSample`'s own shape and discipline exactly.
    `manifest_content_hash` binds this preregistration to the exact
    manifest file content it was written against; a draw against a
    file whose content hash differs is refused, not silently applied to
    whatever the file happens to contain now."""

    sample_id: str
    population_definition: str
    manifest_source_path: str
    manifest_content_hash: str
    excluded_company_ids: tuple[str, ...]
    population_window_start: dt.datetime
    population_window_end: dt.datetime
    sampling_method: SamplingMethod
    sample_size_target: int
    random_seed: str
    preregistered_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("population_window_start", self.population_window_start)
        require_timezone_aware("population_window_end", self.population_window_end)
        require_timezone_aware("preregistered_at", self.preregistered_at)
        object.__setattr__(self, "excluded_company_ids", tuple(sorted(set(self.excluded_company_ids))))
        if self.population_window_start >= self.population_window_end:
            raise ValueError("population_window_start must be strictly before population_window_end")
        if not isinstance(self.sampling_method, SamplingMethod):
            raise ValueError(f"sampling_method must be a SamplingMethod member, got {self.sampling_method!r}")
        if self.sample_size_target <= 0:
            raise ValueError("sample_size_target must be a positive integer")
        if not self.random_seed:
            raise ValueError("random_seed must be a non-empty string")
        if not self.population_definition or not self.population_definition.strip():
            raise ValueError("population_definition must be a non-empty string")
        if not self.manifest_content_hash or len(self.manifest_content_hash) != 64:
            raise ValueError("manifest_content_hash must be a non-empty 64-character hex SHA-256 digest")


@dataclass(frozen=True)
class ValidationSelectionDraw:
    """The deterministic application of an already-frozen
    `ValidationSelectionSample` -- mirrors `RejectedIdeaAuditDraw`
    exactly. `eligible_population_ids` freezes the exact population, not
    only its size; `selected_population_ids` is re-derivable from
    `eligible_population_ids` and the sample's own `random_seed` alone,
    by construction (validated below, not merely asserted)."""

    draw_id: str
    sample: ValidationSelectionSample
    eligible_population_ids: tuple[str, ...]
    eligible_population_hash: str
    population_size_at_draw: int
    selected_population_ids: tuple[str, ...]
    drawn_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("drawn_at", self.drawn_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        object.__setattr__(self, "eligible_population_ids", tuple(self.eligible_population_ids))
        object.__setattr__(self, "selected_population_ids", tuple(self.selected_population_ids))

        if self.population_size_at_draw != len(self.eligible_population_ids):
            raise ValueError(
                f"population_size_at_draw ({self.population_size_at_draw}) does not match "
                f"len(eligible_population_ids) ({len(self.eligible_population_ids)})"
            )
        if tuple(sorted(self.eligible_population_ids)) != tuple(self.eligible_population_ids):
            raise ValueError("eligible_population_ids must already be canonically (ascending) sorted")
        if len(set(self.eligible_population_ids)) != len(self.eligible_population_ids):
            raise ValueError("eligible_population_ids must not contain duplicates")
        if self.eligible_population_hash != canonical_population_hash(self.eligible_population_ids):
            raise ValueError("eligible_population_hash does not match canonical_population_hash(eligible_population_ids)")

        for selected_id in self.selected_population_ids:
            if selected_id not in self.eligible_population_ids:
                raise ValueError(f"selected_population_ids contains {selected_id!r}, which is not in eligible_population_ids")

        expected = simple_random_hash_v1(
            eligible_population_candidate_ids=self.eligible_population_ids,
            random_seed=self.sample.random_seed,
            sample_size_target=self.sample.sample_size_target,
        )
        if tuple(self.selected_population_ids) != tuple(expected):
            raise ValueError(
                "selected_population_ids does not match a fresh re-run of simple_random_hash_v1() over "
                "eligible_population_ids with the sample's own random_seed/sample_size_target -- the draw "
                "is not reproducible from its own frozen inputs"
            )


def construct_validation_selection_draw(
    *, sample: ValidationSelectionSample, manifest_path: Path, draw_id: str, drawn_at: dt.datetime, recorded_at: dt.datetime,
) -> ValidationSelectionDraw:
    """Applies an already-frozen `ValidationSelectionSample` to a real
    manifest file, exactly once. Refuses to proceed if `manifest_path`'s
    current content hash does not match `sample.manifest_content_hash`
    -- the source-binding check independent review required. Nothing
    here reads any case's engine output or outcome."""
    actual_hash = hash_manifest_file(manifest_path)
    if actual_hash != sample.manifest_content_hash:
        raise ValueError(
            f"manifest_path {manifest_path!r} has content hash {actual_hash!r}, which does not match "
            f"the preregistered sample's manifest_content_hash {sample.manifest_content_hash!r} -- the "
            "source file has changed (or a different file was supplied) since preregistration; refusing "
            "to draw against an unbound source"
        )
    population = derive_eligible_population_from_manifest(
        manifest_path, excluded_company_ids=frozenset(sample.excluded_company_ids),
        window_start=sample.population_window_start, window_end=sample.population_window_end,
    )
    population_ids = tuple(m.population_id for m in population)
    selected = simple_random_hash_v1(
        eligible_population_candidate_ids=population_ids, random_seed=sample.random_seed, sample_size_target=sample.sample_size_target,
    )
    return ValidationSelectionDraw(
        draw_id=draw_id, sample=sample,
        eligible_population_ids=population_ids,
        eligible_population_hash=canonical_population_hash(population_ids),
        population_size_at_draw=len(population_ids),
        selected_population_ids=selected,
        drawn_at=drawn_at, recorded_at=recorded_at,
    )
