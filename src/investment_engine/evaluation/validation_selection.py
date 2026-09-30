"""Ex-ante, mechanical selection of `EvaluationPartition.VALIDATION`
cases, per `docs/ENGINE_SPEC.md` §§49/53-54 and §81.8/§81.12's own
preregister-then-select discipline.

**Mirrors `research_timing.rejected_idea_audit`'s own two-stage shape
exactly, applied to VALIDATION case selection instead of rejected-idea
auditing**, per the owner's own explicit instruction to reuse the
existing `SIMPLE_RANDOM_HASH_V1` protocol rather than invent a second
PRNG convention: `ValidationSelectionSample` is the frozen, ex-ante rule
(population definition, window, sampling method, sample size, seed,
preregistration time); `ValidationSelectionDraw` is the deterministic
act of applying it. The draw freezes the exact eligible population, not
only its size -- the same anti-cherry-picking boundary §81.12 already
established -- and is computed with zero access to any candidate's later
engine output or outcome.

**Population source integrity.** The eligible population is never a
caller-supplied id list. It is mechanically derived, by
`derive_eligible_population_from_manifest()`, directly from the real,
already-committed `data/corpus_v1/manifest.json` document corpus --
filtered only by `excluded_company_ids`, a set this module never
computes itself (this module has no dependency on `tests.evaluation.
corpus_cases`, keeping `src/` from importing test code; the caller is
responsible for deriving that set honestly from the real DEVELOPMENT
corpus, e.g. from `tests.evaluation.corpus_cases.build_corpus()` /
`corpus_cases_bridge.build_bridge_variant_cases()`, never by hand-typing
it).

**What this module does NOT do.** It does not evaluate any selected
case. It does not read, construct, or reference any case's engine
output, human judgment, or eventual investment outcome -- selection
happens strictly before any of those exist. It does not decide company
attractiveness, interestingness, or expected difficulty; eligibility is
determined solely by (a) real presence in the manifest and (b) absence
from the already-used-in-DEVELOPMENT set, both facts fixed independently
of anything this module or a future evaluator might conclude about a
selected case."""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research_timing.rejected_idea_audit import SamplingMethod, canonical_population_hash, simple_random_hash_v1

__all__ = [
    "ManifestPopulationMember",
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
    from the manifest's own field for audit purposes only -- this module
    makes no PIT computation or claim of its own."""

    company_id: str
    document_version_id: str
    source_type: str
    publicly_available_at: str

    @property
    def population_id(self) -> str:
        return f"{self.company_id}::{self.document_version_id}"


def derive_eligible_population_from_manifest(
    manifest_path: Path, *, excluded_company_ids: frozenset,
) -> tuple[ManifestPopulationMember, ...]:
    """Mechanically derives the eligible VALIDATION population from a
    real manifest file. Every member is a real, already-committed
    document; nothing here is invented, and nothing is excluded for any
    reason other than `company_id` membership in the caller-supplied
    `excluded_company_ids` set."""
    manifest = json.loads(manifest_path.read_text())
    members = [
        ManifestPopulationMember(
            company_id=d["company_id"], document_version_id=d["document_version_id"],
            source_type=d["source_type"], publicly_available_at=d["publicly_available_at"],
        )
        for d in manifest["documents"]
        if d["company_id"] not in excluded_company_ids
    ]
    return tuple(sorted(members, key=lambda m: m.population_id))


@dataclass(frozen=True)
class ValidationSelectionSample:
    """The frozen, ex-ante sampling rule -- mirrors
    `RejectedIdeaAuditSample`'s own shape and discipline exactly.
    Preregistered before the eligible population is even computed:
    `population_definition`/`manifest_source_path`/`excluded_company_ids`
    fully determine the population mechanically, with no discretion left
    for draw time."""

    sample_id: str
    population_definition: str
    manifest_source_path: str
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
    """Applies an already-frozen `ValidationSelectionSample` to the real
    manifest, exactly once. Nothing here reads any case's engine output
    or outcome -- the only inputs are the frozen sample and the real,
    already-committed manifest file."""
    population = derive_eligible_population_from_manifest(manifest_path, excluded_company_ids=frozenset(sample.excluded_company_ids))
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
