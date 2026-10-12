"""Metric definitions and observations, per docs/ENGINE_SPEC.md §17-19 and
docs/data_model.md §1.1 / §1.

An observation must distinguish:
  - what a source reported            -> MetricValueCategory.FACT
  - a deterministic transformation     -> MetricValueCategory.DERIVED
  - later interpretation               -> MetricValueCategory.INFERENCE (reserved;
                                           no Phase 1 code path produces this —
                                           there is no LLM/analyst component yet)
  - a human judgment                   -> MetricValueCategory.JUDGMENT (reserved; same)

A FACT observation is a source-grounded claim, never "verified truth"
(docs/data_model.md §1.1): there is deliberately no "is_true"/"verified"
field anywhere in this module. Investment-specific materiality rules are
explicitly out of scope for Phase 1.

Correction (Phase 1 review round 1, point 3): a FACT observation's
`source_id` now refers to an exact SourceDocument.document_version_id (see
documents.py), and repository-level validation rejects an observation
whose evidence references (source_id / source_chunk_id /
source_content_hash / derivation input_observation_ids) do not resolve to
something that actually exists. Provenance violations are explicit
construction/storage-time errors, not silently accepted data.

Corrections (Phase 1 review round 2):

  point 1 — an observation's own publicly_available_at/recorded_at are now
  validated against the document/chunk/inputs it depends on: a claim
  cannot be knowable to research, or recorded by this engine, before its
  own supporting evidence was (see temporal.require_dependent_not_before_dependency).

  point 3 — observations are no longer grouped for supersession purposes
  by (metric_id, company_id, effective_at) alone. Two independently
  sourced observations about the same metric/company/period are NOT the
  same claim merely because they agree on what they're about — they might
  disagree (docs/ENGINE_SPEC.md §3.4: disagreement is information, never
  silently resolved). A new `claim_id` field makes revision lineage
  explicit: only observations sharing the SAME (metric_id, company_id,
  effective_at, category, claim_id) supersede one another. `claim_id`
  defaults to the observation's own `observation_id` — i.e. independent
  unless a caller explicitly asserts continuity. This module does not
  rank, merge, or otherwise resolve disagreeing claims; that is explicitly
  out of scope (no source-ranking or conflict-resolution methodology is
  introduced here).

  point 4 — `add()` now rejects a duplicate `observation_id`, and the
  repository exposes an exact `get(observation_id)` lookup, independent of
  any as-of resolution. Derivation inputs are resolved through this exact
  lookup, so a later revision of an input (a new observation_id, even
  sharing the same claim_id) can never change what an existing derived
  observation's input reference resolves to.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional

from investment_engine._immutable import deep_freeze
from investment_engine.point_in_time.documents import SourceChunkRepository, SourceDocumentRepository
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.point_in_time.temporal import (
    AppendOnlyStore,
    AsOfMode,
    require_dependent_not_before_dependency,
    require_timezone_aware,
    validate_temporal_fields,
)


class MetricValueCategory(Enum):
    FACT = "FACT"
    DERIVED = "DERIVED"
    INFERENCE = "INFERENCE"  # reserved for a future LLM analyst role; unused in Phase 1
    JUDGMENT = "JUDGMENT"  # reserved for a future human-decision role; unused in Phase 1


@dataclass(frozen=True)
class MetricDefinition:
    metric_id: str
    name: str
    unit: Optional[str]
    description: str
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


@dataclass(frozen=True)
class DerivationInfo:
    """Required on every DERIVED observation: what it was computed from and
    by which reproducible methodology (docs/ENGINE_SPEC.md §64's versioning
    discipline, applied here at the observation level).

    Correction (Phase 1 review round 3, point 1): `input_observation_ids`
    is type-hinted as a tuple, but a type hint does not stop a caller from
    passing a mutable `list` — Python stores whatever object is given, by
    reference. Mutating that list after construction would silently change
    an already-stored derivation's evidence chain (and could introduce a
    since-added, future observation_id into what is supposed to be a
    frozen historical record). __post_init__ copies whatever iterable is
    given into a genuinely new tuple, so the caller's original object can
    never affect this instance again.
    """

    input_observation_ids: tuple[str, ...]
    methodology_version: str
    formula: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "input_observation_ids", tuple(self.input_observation_ids))


@dataclass(frozen=True)
class MetricObservation:
    """A single point-in-time metric observation.

    FACT observations must carry source provenance and evidence-anchor
    fields. `source_id` here is an exact SourceDocument.document_version_id
    (not the logical series id) — "Source X reported Y" must anchor to the
    precise version that was actually read. DERIVED observations must
    carry `derivation` instead. Neither category ever carries both.

    `claim_id` identifies which revision lineage this observation belongs
    to. It defaults to this observation's own `observation_id` — i.e. an
    observation is independent unless a caller explicitly reuses the same
    `claim_id` across observation_ids to assert "this is a correction of
    that." Supersession (which version is "current" as of T) only ever
    happens between observations sharing the same
    (metric_id, company_id, effective_at, category, claim_id); observations
    that merely share a metric/company/period are treated as independent,
    potentially disagreeing claims, and both remain visible
    (docs/ENGINE_SPEC.md §3.4).
    """

    observation_id: str
    metric_id: str
    company_id: str
    category: MetricValueCategory
    reported_value: Any
    effective_at: dt.datetime
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    claim_id: Optional[str] = None
    source_id: Optional[str] = None
    source_chunk_id: Optional[str] = None
    source_content_hash: Optional[str] = None
    extractor_model_version: Optional[str] = None
    derivation: Optional[DerivationInfo] = None
    source_published_at: Optional[dt.datetime] = None
    superseded_publicly_at: Optional[dt.datetime] = None
    superseded_in_system_at: Optional[dt.datetime] = None

    def __post_init__(self) -> None:
        # Correction (Phase 1 review round 3, point 2): `self.category is
        # MetricValueCategory.FACT` is False for the *string* "FACT" (or
        # any non-enum value) — silently falling through both branches
        # below with NO category-specific validation at all, including no
        # requirement that a FACT's source_id actually exist. Validating
        # the type up front closes that hole regardless of which check
        # would otherwise have been skipped.
        if not isinstance(self.category, MetricValueCategory):
            raise ValueError(
                f"category must be a MetricValueCategory member, got {self.category!r} "
                f"({type(self.category).__name__}); values are never coerced from strings or "
                "other types, since that could silently bypass category-specific validation"
            )
        validate_temporal_fields(
            ingested_at=self.ingested_at,
            recorded_at=self.recorded_at,
            publicly_available_at=self.publicly_available_at,
            superseded_publicly_at=self.superseded_publicly_at,
            superseded_in_system_at=self.superseded_in_system_at,
        )
        if self.claim_id is None:
            object.__setattr__(self, "claim_id", self.observation_id)
        object.__setattr__(self, "reported_value", deep_freeze(self.reported_value))
        if self.category is MetricValueCategory.FACT:
            if self.source_id is None:
                raise ValueError(
                    "a FACT observation must carry source_id (a document_version_id) — "
                    "'Source X reported Y' requires identifying X (docs/data_model.md §1.1)"
                )
            if self.derivation is not None:
                raise ValueError("a FACT observation must not carry derivation info")
        elif self.category is MetricValueCategory.DERIVED:
            if self.derivation is None:
                raise ValueError("a DERIVED observation must carry derivation info (docs/data_model.md §1)")
            if self.source_id is not None:
                raise ValueError(
                    "a DERIVED observation must not carry source_id — it is computed, not sourced"
                )
        else:
            # INFERENCE and JUDGMENT are legitimate enum members (reserved
            # for a future LLM-analyst / human-decision role) but Phase 1
            # defines no validation rules for them — no evidence-anchor
            # requirement, no derivation requirement, nothing. Constructing
            # one today would silently produce an object with none of the
            # invariants FACT/DERIVED enforce. Rather than allow that gap,
            # Phase 1 refuses to construct them until their rules are
            # explicitly designed (flagged as an open design decision in
            # the completion report, not resolved here).
            raise ValueError(
                f"MetricValueCategory.{self.category.name} has no defined construction rules in "
                "Phase 1 (it is reserved for a later phase); only FACT and DERIVED can be "
                "constructed today"
            )


class MetricDefinitionRepository(ABC):
    @abstractmethod
    def add(self, definition: MetricDefinition) -> None: ...

    @abstractmethod
    def research_as_of(self, metric_id: str, as_of: dt.datetime) -> Optional[MetricDefinition]: ...


class InMemoryMetricDefinitionRepository(MetricDefinitionRepository):
    def __init__(self) -> None:
        self._store = AppendOnlyStore(key_fn=lambda d: d.metric_id)

    def add(self, definition: MetricDefinition) -> None:
        self._store.add(definition)

    def research_as_of(self, metric_id: str, as_of: dt.datetime) -> Optional[MetricDefinition]:
        # Filter to this metric_id BEFORE resolving current-ness (Phase 1
        # review round 4, point 1) — an unrelated metric_id's ambiguous
        # revision must not block this lookup.
        matches = self._store.as_of_matching(
            as_of, AsOfMode.RESEARCH, lambda d: d.metric_id == metric_id  # type: ignore[attr-defined]
        )
        return matches[0] if matches else None


class MetricObservationRepository(ABC):
    @abstractmethod
    def add(self, observation: MetricObservation) -> None: ...

    @abstractmethod
    def get(self, observation_id: str) -> Optional[MetricObservation]:
        """Exact, atemporal lookup of one immutable observation by its own
        ID — never affected by later revisions sharing its claim_id. This
        is what derivation input references must resolve through, so a
        later revision of an input can never change what an existing
        derived observation's reference resolves to (Phase 1 review round
        2, point 4)."""

    @abstractmethod
    def research_as_of(
        self, metric_id: str, company_id: str, as_of: dt.datetime
    ) -> tuple[MetricObservation, ...]:
        """One row per distinct (effective_at, category, claim_id) lineage
        for (metric_id, company_id) whose current-as-of-`as_of` version is
        visible under RESEARCH_AS_OF semantics. Independent claims (same
        metric/company/period, different claim_id or category) are NOT
        collapsed into one another — both can appear."""

    @abstractmethod
    def operational_replay_as_of(
        self, metric_id: str, company_id: str, as_of: dt.datetime
    ) -> tuple[MetricObservation, ...]: ...

    @abstractmethod
    def research_as_of_period_window(
        self, metric_id: str, company_id: str, as_of: dt.datetime, *, category: "MetricValueCategory",
        after: dt.datetime, not_after: dt.datetime,
    ) -> tuple[MetricObservation, ...]:
        """S0b-7 read-only scoped query: `research_as_of`, restricted BEFORE
        revision resolution to whole lineages of (metric_id, company_id,
        category) whose `effective_at` is a timezone-aware datetime with
        `after < effective_at <= not_after`. Every scope field is part of the
        lineage key, so whole lineages are selected or excluded, never single
        versions; resolution is the shared temporal resolver under
        RESEARCH_AS_OF, unchanged. A revision tie inside the scope still
        raises AmbiguousRevisionError; one outside it cannot block this query."""

    @abstractmethod
    def research_as_of_unusable_period_dates(
        self, metric_id: str, company_id: str, as_of: dt.datetime, *, category: "MetricValueCategory",
    ) -> tuple[MetricObservation, ...]:
        """S0b-7 read-only scoped query: the RESEARCH_AS_OF-visible lineages of
        (metric_id, company_id, category) whose `effective_at` is not a
        timezone-aware datetime, so cannot be compared with any period window.
        Same whole-lineage scoping and shared resolver as above."""

    @abstractmethod
    def research_as_of_at_period(
        self, metric_id: str, company_id: str, as_of: dt.datetime, *, effective_at: dt.datetime,
    ) -> tuple[MetricObservation, ...]:
        """Net-debt contract read-only scoped query (owner review of #32,
        2026-10-12): `research_as_of`, restricted BEFORE revision resolution
        to the whole lineages of (metric_id, company_id) whose `effective_at`
        equals `effective_at`. Every scope field is part of the lineage key,
        so whole lineages are selected or excluded, never single versions;
        resolution is the shared temporal resolver under RESEARCH_AS_OF,
        unchanged. A revision tie inside the scope still raises
        AmbiguousRevisionError; one at another period cannot block this
        query."""

    @abstractmethod
    def operational_replay_as_of_at_period(
        self, metric_id: str, company_id: str, as_of: dt.datetime, *, effective_at: dt.datetime,
    ) -> tuple[MetricObservation, ...]:
        """`research_as_of_at_period`, under OPERATIONAL_REPLAY_AS_OF."""


def _is_usable_period_date(value: Any) -> bool:
    return isinstance(value, dt.datetime) and value.tzinfo is not None and value.utcoffset() is not None


class InMemoryMetricObservationRepository(MetricObservationRepository):
    """Keyed by (metric_id, company_id, effective_at, category, claim_id):
    a new observation sharing all five components with an existing one is
    a revision of it; anything differing in category or claim_id is an
    independent claim, never a supersession (Phase 1 review round 2,
    point 3) — a FACT and a DERIVED observation about the same period
    never compete, and two independently sourced observations about the
    same period both remain visible rather than one silently replacing the
    other.

    Requires a SourceDocumentRepository and SourceChunkRepository so that
    FACT observations' evidence references, and DERIVED observations'
    input references, can be validated at add() time rather than allowing
    a broken evidence chain to be silently stored (Phase 1 review round 1,
    point 3), and so that temporal consistency across the evidence chain
    can be validated (Phase 1 review round 2, point 1).
    """

    def __init__(
        self,
        document_repository: SourceDocumentRepository,
        chunk_repository: SourceChunkRepository,
    ) -> None:
        self._documents = document_repository
        self._chunks = chunk_repository
        self._store = AppendOnlyStore(
            key_fn=lambda o: (o.metric_id, o.company_id, o.effective_at, o.category, o.claim_id)
        )
        self._by_id: dict[str, MetricObservation] = {}

    def add(self, observation: MetricObservation) -> None:
        if observation.observation_id in self._by_id:
            raise ProvenanceError(
                f"observation_id {observation.observation_id!r} already exists; observation "
                "identities are permanent and never reused — a revision must receive a new "
                "observation_id (Phase 1 review round 2, point 4)"
            )
        self._validate_provenance(observation)
        self._store.add(observation)
        self._by_id[observation.observation_id] = observation

    def get(self, observation_id: str) -> Optional[MetricObservation]:
        return self._by_id.get(observation_id)

    def _validate_provenance(self, observation: MetricObservation) -> None:
        if observation.category is MetricValueCategory.FACT:
            document = self._documents.get_version(observation.source_id)  # type: ignore[arg-type]
            if document is None:
                raise ProvenanceError(
                    f"MetricObservation {observation.observation_id!r} references source_id "
                    f"{observation.source_id!r} (a document_version_id), which does not exist"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=observation.publicly_available_at,
                dependent_recorded_at=observation.recorded_at,
                dependency_publicly_available_at=document.publicly_available_at,
                dependency_recorded_at=document.recorded_at,
                dependent_label=f"MetricObservation {observation.observation_id!r}",
                dependency_label=f"its source document version {document.document_version_id!r}",
            )
            if observation.source_chunk_id is not None:
                chunk = self._chunks.get(observation.source_chunk_id)
                if chunk is None:
                    raise ProvenanceError(
                        f"MetricObservation {observation.observation_id!r} references "
                        f"source_chunk_id {observation.source_chunk_id!r}, which does not exist"
                    )
                if chunk.document_version_id != observation.source_id:
                    raise ProvenanceError(
                        f"MetricObservation {observation.observation_id!r}'s source_chunk_id "
                        f"{observation.source_chunk_id!r} belongs to document_version_id "
                        f"{chunk.document_version_id!r}, not the observation's own source_id "
                        f"{observation.source_id!r}"
                    )
                if (
                    observation.source_content_hash is not None
                    and observation.source_content_hash != chunk.content_hash
                ):
                    raise ProvenanceError(
                        f"MetricObservation {observation.observation_id!r}'s source_content_hash "
                        f"{observation.source_content_hash!r} does not match the referenced chunk's "
                        f"actual content_hash {chunk.content_hash!r}"
                    )
                require_dependent_not_before_dependency(
                    dependent_publicly_available_at=observation.publicly_available_at,
                    dependent_recorded_at=observation.recorded_at,
                    dependency_publicly_available_at=chunk.publicly_available_at,
                    dependency_recorded_at=chunk.recorded_at,
                    dependent_label=f"MetricObservation {observation.observation_id!r}",
                    dependency_label=f"its source chunk {chunk.chunk_id!r}",
                )
        elif observation.category is MetricValueCategory.DERIVED:
            missing = [
                input_id
                for input_id in observation.derivation.input_observation_ids  # type: ignore[union-attr]
                if input_id not in self._by_id
            ]
            if missing:
                raise ProvenanceError(
                    f"MetricObservation {observation.observation_id!r}'s derivation references "
                    f"nonexistent input_observation_ids {missing}"
                )
            for input_id in observation.derivation.input_observation_ids:  # type: ignore[union-attr]
                input_observation = self._by_id[input_id]
                require_dependent_not_before_dependency(
                    dependent_publicly_available_at=observation.publicly_available_at,
                    dependent_recorded_at=observation.recorded_at,
                    dependency_publicly_available_at=input_observation.publicly_available_at,
                    dependency_recorded_at=input_observation.recorded_at,
                    dependent_label=f"MetricObservation {observation.observation_id!r}",
                    dependency_label=f"its input observation {input_id!r}",
                )

    def _for(
        self, metric_id: str, company_id: str, as_of: dt.datetime, mode: AsOfMode
    ) -> tuple[MetricObservation, ...]:
        # Filter to (metric_id, company_id) BEFORE resolving current-ness
        # (Phase 1 review round 4, point 1) — an ambiguous tie for a
        # different company/metric must never block this scoped query.
        visible = self._store.as_of_matching(
            as_of,
            mode,
            lambda o: o.metric_id == metric_id and o.company_id == company_id,  # type: ignore[attr-defined]
        )
        return tuple(visible)

    def research_as_of(
        self, metric_id: str, company_id: str, as_of: dt.datetime
    ) -> tuple[MetricObservation, ...]:
        return self._for(metric_id, company_id, as_of, AsOfMode.RESEARCH)

    def operational_replay_as_of(
        self, metric_id: str, company_id: str, as_of: dt.datetime
    ) -> tuple[MetricObservation, ...]:
        return self._for(metric_id, company_id, as_of, AsOfMode.OPERATIONAL_REPLAY)

    def research_as_of_period_window(
        self, metric_id: str, company_id: str, as_of: dt.datetime, *, category: "MetricValueCategory",
        after: dt.datetime, not_after: dt.datetime,
    ) -> tuple[MetricObservation, ...]:
        require_timezone_aware("after", after)
        require_timezone_aware("not_after", not_after)
        return tuple(self._store.as_of_matching(
            as_of, AsOfMode.RESEARCH,
            lambda o: (
                o.metric_id == metric_id and o.company_id == company_id and o.category is category  # type: ignore[attr-defined]
                and _is_usable_period_date(o.effective_at)  # type: ignore[attr-defined]
                and after < o.effective_at <= not_after  # type: ignore[attr-defined]
            ),
        ))

    def research_as_of_unusable_period_dates(
        self, metric_id: str, company_id: str, as_of: dt.datetime, *, category: "MetricValueCategory",
    ) -> tuple[MetricObservation, ...]:
        return tuple(self._store.as_of_matching(
            as_of, AsOfMode.RESEARCH,
            lambda o: (
                o.metric_id == metric_id and o.company_id == company_id and o.category is category  # type: ignore[attr-defined]
                and not _is_usable_period_date(o.effective_at)  # type: ignore[attr-defined]
            ),
        ))

    def _at_period(
        self, metric_id: str, company_id: str, as_of: dt.datetime, effective_at: dt.datetime, mode: AsOfMode,
    ) -> tuple[MetricObservation, ...]:
        # The same equality the callers previously applied AFTER resolution, now applied before it.
        return tuple(self._store.as_of_matching(
            as_of, mode,
            lambda o: (
                o.metric_id == metric_id and o.company_id == company_id  # type: ignore[attr-defined]
                and o.effective_at == effective_at  # type: ignore[attr-defined]
            ),
        ))

    def research_as_of_at_period(
        self, metric_id: str, company_id: str, as_of: dt.datetime, *, effective_at: dt.datetime,
    ) -> tuple[MetricObservation, ...]:
        return self._at_period(metric_id, company_id, as_of, effective_at, AsOfMode.RESEARCH)

    def operational_replay_as_of_at_period(
        self, metric_id: str, company_id: str, as_of: dt.datetime, *, effective_at: dt.datetime,
    ) -> tuple[MetricObservation, ...]:
        return self._at_period(metric_id, company_id, as_of, effective_at, AsOfMode.OPERATIONAL_REPLAY)
