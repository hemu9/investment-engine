"""Evidence lineage / dependence, per docs/ENGINE_SPEC.md §81.5 (V2.2,
approved as `methodology_v2.2`) and docs/data_model.md §9.4.

Goal (stated in the approval task, not invented here): let downstream
research distinguish primary/originating evidence from derivative
reporting, evidence derived from other evidence, independent evidence
families, correlated/dependent evidence, and unknown dependence — so that,
e.g., ten wire reports of one press release are never silently counted as
ten independent validations.

This module does exactly one thing: it stores and resolves already-
established lineage FACTS about a `SourceDocument` version. It never
infers a relationship from surface signals (different document_version_id,
different publisher, similar text, shared keywords) — every
`origin_source_id`/`derived_from_source_ids`/`is_primary_observation`/
`is_derivative_reporting`/`evidence_independence_group`/`claim_directness`
value must come from actually-established evidence (e.g. the document
itself cites another source; an editorial/extraction process identified
the relationship). A document with no lineage assertion at all, or one
that asserts neither an origin nor an explicit independence group,
resolves to UNKNOWN independence — never silently treated as its own
independent family.

Round-2 correction (before Phase 5 consumption): `is_primary_observation`
records only that a document is not itself known to be a relayed/
derivative copy of another source — it says nothing about whether that
document's underlying content is independent of OTHER primary documents.
Two primary observations can still be economically dependent (the same
counterparty, the same underlying relationship or dataset, coordinated
disclosures, a shared undisclosed origin). The original round-1
implementation treated `is_primary_observation is True` as sufficient, by
itself, to place a document in its own independence-group — which meant
any two unrelated-looking primary documents were automatically counted as
independent of EACH OTHER merely because neither derived from the other.
That was wrong: origin/primary status and independence are separate
concepts, and only an EXPLICIT `evidence_independence_group` (or a
resolvable `origin_source_id` chain, which is itself an explicit fact, not
an inference) may now establish group membership. `is_primary_observation`
remains a real, useful field — it still anchors an origin chain for
OTHERS' `origin_source_id` references (see `_resolve`, step 3) — but it no
longer, by itself, produces a group for the document that carries it.

Deliberately NOT built here: any score, ranking, or classification of
"how validated" a company or claim is (that is a later, LLM-assisted
research responsibility — External Validation Analyst, Phase 5). This
module only answers "are these documents known to belong to the same
evidence family, known to be independent, or is that relationship
unknown" — a structural fact, not an investment judgment.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Optional, Sequence

from investment_engine._immutable import deep_freeze
from investment_engine.point_in_time.documents import SourceDocumentRepository
from investment_engine.point_in_time.errors import EvidenceLineageCycleError, ProvenanceError
from investment_engine.point_in_time.temporal import (
    AppendOnlyStore,
    AsOfMode,
    require_dependent_not_before_dependency,
    validate_temporal_fields,
)


class ClaimDirectness(Enum):
    """Whether a document is reporting a claim firsthand or relaying
    someone else's. A separate axis from independence: a directly-reported
    claim can still be non-independent of another directly-reported claim
    (e.g. two firsthand disclosures of the same underlying fact by the
    same counterparty), and a relayed report's independence is governed by
    what it relays, not by directness alone."""

    DIRECT = "DIRECT"
    RELAYED = "RELAYED"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class EvidenceLineageRecord:
    """One lineage annotation for one `SourceDocument` version
    (`document_version_id`, per docs/point_in_time/documents.py). Multiple
    versions may exist over time for the same `document_version_id` (a
    lineage assertion can itself be corrected — e.g. an origin is
    identified later) and are resolved with the same
    RESEARCH_AS_OF/OPERATIONAL_REPLAY_AS_OF machinery every other Phase 1
    entity uses.

    `is_primary_observation`/`is_derivative_reporting` are `Optional[bool]`
    — `None` means "not assessed," never a silent `False`. Neither field,
    by itself, establishes independence-group membership (round-2
    correction — see module docstring): `is_primary_observation=True`
    means only "not known to be derived from another source," not
    "confirmed independent of every other primary document." A record
    with no `origin_source_id` and no explicit `evidence_independence_group`
    carries no usable independence information at all, regardless of
    `is_primary_observation`; `resolve_independence_group` returns `None`
    (UNKNOWN) for it.
    """

    document_version_id: str
    is_primary_observation: Optional[bool]
    is_derivative_reporting: Optional[bool]
    claim_directness: ClaimDirectness
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    origin_source_id: Optional[str] = None
    derived_from_source_ids: tuple[str, ...] = ()
    evidence_independence_group: Optional[str] = None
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
        if not isinstance(self.claim_directness, ClaimDirectness):
            raise ValueError(
                f"claim_directness must be a ClaimDirectness member, got {self.claim_directness!r} "
                f"({type(self.claim_directness).__name__}); never coerced from a string"
            )
        if self.origin_source_id == self.document_version_id:
            raise ValueError(
                f"EvidenceLineageRecord {self.document_version_id!r} cannot declare itself as its own "
                "origin_source_id"
            )
        if self.document_version_id in self.derived_from_source_ids:
            raise ValueError(
                f"EvidenceLineageRecord {self.document_version_id!r} cannot list itself in "
                "derived_from_source_ids"
            )
        if self.is_primary_observation is True and self.is_derivative_reporting is True:
            raise ValueError(
                f"EvidenceLineageRecord {self.document_version_id!r} cannot be both an established primary "
                "observation and established derivative reporting at once"
            )
        object.__setattr__(self, "derived_from_source_ids", tuple(self.derived_from_source_ids))


class EvidenceLineageRepository(ABC):
    @abstractmethod
    def add(self, record: EvidenceLineageRecord) -> None: ...

    @abstractmethod
    def research_as_of(self, document_version_id: str, as_of: dt.datetime) -> Optional[EvidenceLineageRecord]: ...

    @abstractmethod
    def operational_replay_as_of(
        self, document_version_id: str, as_of: dt.datetime
    ) -> Optional[EvidenceLineageRecord]: ...


class InMemoryEvidenceLineageRepository(EvidenceLineageRepository):
    """Keyed by `document_version_id`: a new record sharing that key with
    an existing one is a correction of it (append-only, resolved by the
    shared temporal engine — never mutated, never overwritten in place).

    Requires a `SourceDocumentRepository` so `document_version_id`,
    `origin_source_id`, and every id in `derived_from_source_ids` can be
    validated to reference real, already-ingested document versions —
    lineage cannot be asserted about a document that doesn't exist, and a
    dependent lineage assertion cannot predate the document version it
    describes (same provenance/temporal-consistency discipline as
    `SourceChunk`).
    """

    def __init__(self, document_repository: SourceDocumentRepository) -> None:
        self._documents = document_repository
        self._store = AppendOnlyStore(key_fn=lambda r: r.document_version_id)

    def add(self, record: EvidenceLineageRecord) -> None:
        self._validate_provenance(record)
        self._store.add(record)

    def _validate_provenance(self, record: EvidenceLineageRecord) -> None:
        document = self._documents.get_version(record.document_version_id)
        if document is None:
            raise ProvenanceError(
                f"EvidenceLineageRecord references document_version_id {record.document_version_id!r}, "
                "which does not exist"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=record.publicly_available_at,
            dependent_recorded_at=record.recorded_at,
            dependency_publicly_available_at=document.publicly_available_at,
            dependency_recorded_at=document.recorded_at,
            dependent_label=f"EvidenceLineageRecord {record.document_version_id!r}",
            dependency_label=f"its own document version {document.document_version_id!r}",
        )
        referenced_ids = tuple(record.derived_from_source_ids)
        if record.origin_source_id is not None:
            referenced_ids += (record.origin_source_id,)
        for referenced_id in referenced_ids:
            referenced_document = self._documents.get_version(referenced_id)
            if referenced_document is None:
                raise ProvenanceError(
                    f"EvidenceLineageRecord {record.document_version_id!r} references "
                    f"document_version_id {referenced_id!r} (as origin_source_id or "
                    "derived_from_source_ids), which does not exist"
                )

    def research_as_of(self, document_version_id: str, as_of: dt.datetime) -> Optional[EvidenceLineageRecord]:
        matches = self._store.as_of_matching(
            as_of, AsOfMode.RESEARCH, lambda r: r.document_version_id == document_version_id  # type: ignore[attr-defined]
        )
        return matches[0] if matches else None  # type: ignore[return-value]

    def operational_replay_as_of(
        self, document_version_id: str, as_of: dt.datetime
    ) -> Optional[EvidenceLineageRecord]:
        matches = self._store.as_of_matching(
            as_of, AsOfMode.OPERATIONAL_REPLAY, lambda r: r.document_version_id == document_version_id  # type: ignore[attr-defined]
        )
        return matches[0] if matches else None  # type: ignore[return-value]


def resolve_independence_group(
    repository: EvidenceLineageRepository,
    document_version_id: str,
    as_of: dt.datetime,
    *,
    mode: AsOfMode = AsOfMode.RESEARCH,
) -> Optional[str]:
    """Resolve which independence-group key `document_version_id` belongs
    to, as of `as_of` — or `None` if that is genuinely UNKNOWN.

    Resolution order, each step consulting only already-established facts
    (never inferred from document identity or publisher):

    1. No lineage record at all for this document -> `None` (UNKNOWN).
    2. An explicit `evidence_independence_group` on the record -> returned
       directly; an explicit assertion always wins. This is the ONLY way
       to positively assert that a document is independent of another —
       see the round-2 correction below.
    3. An `origin_source_id` -> resolved TRANSITIVELY: if the origin has
       its own resolvable group, that group is returned; otherwise the
       origin's own `document_version_id` becomes the family's group key
       (the un-annotated origin is treated as the implicit root of its
       OWN derivative chain — this reflects the explicit, caller-asserted
       fact that these documents derive from it, not a claim about the
       origin's own independence from anything else). Cycles (A derives
       from B derives from A) raise `EvidenceLineageCycleError` rather
       than looping forever.
    4. Otherwise -> `None` (UNKNOWN). A record existing at all — including
       one with `is_primary_observation=True` — does not by itself
       establish independence; only step 2 or step 3 does.

    Round-2 correction (before Phase 5 consumption): step 4 previously
    also matched `is_primary_observation is True`, returning the
    document's own id as a self-group. That was wrong: two SEPARATE
    primary documents would then resolve to two DIFFERENT group keys and
    be silently counted as confirmed-independent by `assess_independence`,
    even though "primary" only means "not a known derivative" — it says
    nothing about whether the document shares an undisclosed counterparty,
    relationship, or dataset with some OTHER primary document. Genuine
    independence between two primary documents must now be asserted
    explicitly (step 2), e.g. by giving each its own distinct
    `evidence_independence_group` once independence has actually been
    established — never inferred merely from both being primary.

    Two documents whose groups both resolve to `None` are NOT thereby
    known to be independent OR dependent — `None` must never be compared
    for equality as if it were a real group; see `assess_independence`.
    """
    return _resolve(repository, document_version_id, as_of, mode, visiting=frozenset())


def _resolve(
    repository: EvidenceLineageRepository,
    document_version_id: str,
    as_of: dt.datetime,
    mode: AsOfMode,
    *,
    visiting: frozenset[str],
) -> Optional[str]:
    if document_version_id in visiting:
        raise EvidenceLineageCycleError(
            f"evidence-lineage cycle detected while resolving {document_version_id!r}: "
            f"{sorted(visiting)} -> {document_version_id}"
        )
    record = (
        repository.research_as_of(document_version_id, as_of)
        if mode is AsOfMode.RESEARCH
        else repository.operational_replay_as_of(document_version_id, as_of)
    )
    if record is None:
        return None
    if record.evidence_independence_group is not None:
        return record.evidence_independence_group
    if record.origin_source_id is not None:
        origin_group = _resolve(
            repository, record.origin_source_id, as_of, mode, visiting=visiting | {document_version_id}
        )
        return origin_group if origin_group is not None else record.origin_source_id
    # Round-2 correction: is_primary_observation is deliberately NOT
    # consulted here. See module/function docstrings — being "not a known
    # derivative" never by itself establishes independence from another
    # primary document.
    return None


@dataclass(frozen=True)
class IndependenceAssessment:
    """The result of partitioning a set of documents into known-
    independent families vs. unknowns. Deliberately not a score: it is a
    structural partition a later research role can use (e.g. "count
    distinct known families"), not an investment conclusion. Preserves
    every input id — nothing is dropped, nothing is silently promoted."""

    known_family_groups: Mapping[str, tuple[str, ...]]
    unknown_document_ids: tuple[str, ...]

    @property
    def known_family_count(self) -> int:
        return len(self.known_family_groups)


def assess_independence(
    repository: EvidenceLineageRepository,
    document_version_ids: Sequence[str],
    as_of: dt.datetime,
    *,
    mode: AsOfMode = AsOfMode.RESEARCH,
) -> IndependenceAssessment:
    """Partition `document_version_ids` into known independence families
    (documents that resolve to the SAME group key are the SAME family;
    different group keys are DIFFERENT, established-independent families —
    every group key comes from an explicit `evidence_independence_group`
    assertion or a resolvable `origin_source_id` chain, per
    `resolve_independence_group`, never from `is_primary_observation`
    alone) and an UNKNOWN bucket (documents whose lineage does not
    establish either). The UNKNOWN bucket is never split into
    one-family-per-item — that would silently promote unknown dependence
    to independence, which this function exists specifically to
    prevent."""
    groups: dict[str, list[str]] = {}
    unknown: list[str] = []
    for document_version_id in document_version_ids:
        group = resolve_independence_group(repository, document_version_id, as_of, mode=mode)
        if group is None:
            unknown.append(document_version_id)
        else:
            groups.setdefault(group, []).append(document_version_id)
    return IndependenceAssessment(
        known_family_groups=deep_freeze({key: tuple(ids) for key, ids in groups.items()}),
        unknown_document_ids=tuple(unknown),
    )
