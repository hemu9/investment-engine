"""`OpenWorldDiscoveryLead` (V1 capture slice only), per
docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md.

One permanent, immutable record of a DISCOVERY OBSERVATION: evidence was
found that describes a state not representable by any currently monitored
metric/company-state. Owns nothing beyond the observation itself -- no
validation lifecycle, no promotion/rejection decision, no propagation
hypothesis, no exposed-entity guess, no discovery-type discriminator (V1
supports exactly one discovery concept, STATE_INCEPTION, and every lead
IS one -- see the design doc §6 for why this is not a stored field). A
future, separate assessment record -- not built here -- will consume a
lead once promotion methodology is actually defined, mirroring how
`decision.human_decision.HumanDecision` reviews a `ThesisVersion` without
`ThesisVersion` itself carrying a decision field.

Modeled directly on `research.claims.ResearchClaim`'s own shape: reuses
`EvidenceReference` rather than inventing a parallel evidence pointer, and
follows the identical `publicly_available_at`/`ingested_at`/`recorded_at`
FACT-record timing shape (not `ChangeCandidate`/`ThesisWatchEvaluation`'s
DERIVED-record shape) -- a lead is evidence-grounded, like a claim, not a
computation over other records.

`company_id`/`security_id` are both `Optional` -- a deliberate difference
from `ChangeCandidate` (both required there): an open-world observation
may exist before any specific company/security is identified as the
exposed entity at all. Absence must remain valid; this module never
infers either from evidence content.

Deduplication (design doc §8): evidence independence (whether multiple
SOURCES are genuinely independent corroboration) is a different question
from whether two LEADS describe the same underlying state -- the latter
is NOT solved here. What IS solved is EXACT-source replay idempotency:
`SourceChunk.chunk_id` and `SourceDocument`/`SourceChunk.content_hash` are
real, pre-existing, cryptographically-verified identities (never derived
from LLM wording), so the repository can reject a second lead whose
PRIMARY evidence reference (`supporting_evidence[0]`) cites the exact same
`(source_id, source_chunk_id)` anchor another stored lead already cites.
This does NOT distinguish two DIFFERENT observations grounded in the same
whole, unchunked document (`source_chunk_id=None` on both) -- an accepted,
documented V1 limitation (design doc §8), not silently glossed over.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.point_in_time.documents import SourceChunkRepository, SourceDocumentRepository
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, validate_temporal_fields
from investment_engine.research.claims import EvidenceReference

__all__ = [
    "OpenWorldDiscoveryLead",
    "OpenWorldDiscoveryLeadRepository",
    "InMemoryOpenWorldDiscoveryLeadRepository",
]


def _require_non_blank(name: str, value: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")


def _require_non_blank_optional(name: str, value: Optional[str]) -> None:
    if value is not None and not value.strip():
        raise ValueError(f"{name} must be a non-empty string when present")


@dataclass(frozen=True)
class OpenWorldDiscoveryLead:
    """See this module's own docstring for the full rationale; this
    docstring states only the shape."""

    open_world_discovery_lead_id: str
    run_id: str
    methodology_version: str

    company_id: Optional[str]
    security_id: Optional[str]

    claimed_state: str
    supporting_evidence: tuple[EvidenceReference, ...]

    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    model_name: str
    model_version: str
    prompt_version: str
    input_hash: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "supporting_evidence", tuple(self.supporting_evidence))
        _validate_open_world_discovery_lead_invariants(self)

    @property
    def primary_evidence(self) -> EvidenceReference:
        """The lead's own evidence anchor for exact-replay identity
        purposes (this module's own docstring) -- always the first
        supporting_evidence entry, since supporting_evidence is required
        non-empty."""
        return self.supporting_evidence[0]


def _validate_open_world_discovery_lead_invariants(lead: OpenWorldDiscoveryLead) -> None:
    """Every LOCAL (construction-time-checkable) invariant, re-derived
    fresh from `lead`'s own current field values. Shared by
    `__post_init__` and the repository's `add()` so a tampered instance
    is still caught at storage time. Does NOT check anything requiring
    the real referenced evidence (existence, PIT ordering, exact-replay
    uniqueness) -- that is `InMemoryOpenWorldDiscoveryLeadRepository.add()`'s
    job alone."""
    _require_non_blank("open_world_discovery_lead_id", lead.open_world_discovery_lead_id)
    _require_non_blank("run_id", lead.run_id)
    _require_non_blank("methodology_version", lead.methodology_version)
    _require_non_blank_optional("company_id", lead.company_id)
    _require_non_blank_optional("security_id", lead.security_id)
    _require_non_blank("claimed_state", lead.claimed_state)
    _require_non_blank("model_name", lead.model_name)
    _require_non_blank("model_version", lead.model_version)
    _require_non_blank("prompt_version", lead.prompt_version)
    _require_non_blank("input_hash", lead.input_hash)

    if not lead.supporting_evidence:
        raise ValueError(
            "supporting_evidence must be non-empty -- a lead cannot exist without at least one real "
            "EvidenceReference; an LLM's own interpretation is never evidence (docs/ENGINE_SPEC.md §82.3)"
        )

    validate_temporal_fields(
        ingested_at=lead.ingested_at, recorded_at=lead.recorded_at, publicly_available_at=lead.publicly_available_at,
    )


class OpenWorldDiscoveryLeadRepository(ABC):
    @abstractmethod
    def add(self, lead: OpenWorldDiscoveryLead) -> None: ...

    @abstractmethod
    def get(self, open_world_discovery_lead_id: str) -> Optional[OpenWorldDiscoveryLead]: ...


class InMemoryOpenWorldDiscoveryLeadRepository(OpenWorldDiscoveryLeadRepository):
    """Keyed by permanent `open_world_discovery_lead_id` -- append-only,
    matching every other Phase 1-9/Governance record. `add()`
    independently re-validates every local invariant `__post_init__`
    already checked, then independently re-verifies:

      - every `supporting_evidence` reference resolves to a real,
        already-stored `SourceDocument` version (and `SourceChunk`, when
        cited) -- the identical validation
        `research.claims.InMemoryResearchClaimRepository._validate_evidence_reference`
        already performs, reused by the same pattern, not duplicated
        logic reinvented;
      - the lead's own `publicly_available_at`/`recorded_at` do not
        precede any cited evidence's own timestamps
        (`require_dependent_not_before_dependency`, unchanged);
      - no other stored lead's own primary evidence reference
        (`supporting_evidence[0]`) already cites the exact same
        `(source_id, source_chunk_id)` anchor -- exact-source replay
        idempotency (this module's own docstring); this is a real
        identity, never derived from LLM wording, and never attempts
        cross-source semantic equivalence (design doc §8).

    A rejected `add()` writes nothing: every check above runs before
    `self._by_id`/`self._by_primary_evidence_anchor` is touched.
    """

    def __init__(self, *, documents: SourceDocumentRepository, chunks: SourceChunkRepository) -> None:
        self._documents = documents
        self._chunks = chunks
        self._by_id: dict[str, OpenWorldDiscoveryLead] = {}
        self._by_primary_evidence_anchor: dict[tuple[str, Optional[str]], OpenWorldDiscoveryLead] = {}

    def add(self, lead: OpenWorldDiscoveryLead) -> None:
        if lead.open_world_discovery_lead_id in self._by_id:
            raise ProvenanceError(
                f"open_world_discovery_lead_id {lead.open_world_discovery_lead_id!r} already exists; "
                "leads are permanent"
            )

        _validate_open_world_discovery_lead_invariants(lead)

        for reference in lead.supporting_evidence:
            self._validate_evidence_reference(lead, reference)

        anchor = (lead.primary_evidence.source_id, lead.primary_evidence.source_chunk_id)
        if anchor in self._by_primary_evidence_anchor:
            raise ProvenanceError(
                f"OpenWorldDiscoveryLead {lead.open_world_discovery_lead_id!r}'s primary evidence anchor "
                f"(source_id={anchor[0]!r}, source_chunk_id={anchor[1]!r}) is already cited by lead "
                f"{self._by_primary_evidence_anchor[anchor].open_world_discovery_lead_id!r} -- reprocessing "
                "the exact same evidence anchor does not create a second lead (exact-source replay "
                "idempotency; see this module's own docstring for the documented whole-document limitation)"
            )

        self._by_id[lead.open_world_discovery_lead_id] = lead
        self._by_primary_evidence_anchor[anchor] = lead

    def _validate_evidence_reference(self, lead: OpenWorldDiscoveryLead, reference: EvidenceReference) -> None:
        document = self._documents.get_version(reference.source_id)
        if document is None:
            raise ProvenanceError(
                f"OpenWorldDiscoveryLead {lead.open_world_discovery_lead_id!r} references source_id "
                f"{reference.source_id!r}, which does not exist"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=lead.publicly_available_at, dependent_recorded_at=lead.recorded_at,
            dependency_publicly_available_at=document.publicly_available_at, dependency_recorded_at=document.recorded_at,
            dependent_label=f"OpenWorldDiscoveryLead {lead.open_world_discovery_lead_id!r}",
            dependency_label=f"its cited source document version {document.document_version_id!r}",
        )
        if reference.source_chunk_id is not None:
            chunk = self._chunks.get(reference.source_chunk_id)
            if chunk is None:
                raise ProvenanceError(
                    f"OpenWorldDiscoveryLead {lead.open_world_discovery_lead_id!r} references source_chunk_id "
                    f"{reference.source_chunk_id!r}, which does not exist"
                )
            if chunk.document_version_id != reference.source_id:
                raise ProvenanceError(
                    f"OpenWorldDiscoveryLead {lead.open_world_discovery_lead_id!r}'s source_chunk_id "
                    f"{reference.source_chunk_id!r} belongs to document_version_id "
                    f"{chunk.document_version_id!r}, not the cited source_id {reference.source_id!r}"
                )

    def get(self, open_world_discovery_lead_id: str) -> Optional[OpenWorldDiscoveryLead]:
        return self._by_id.get(open_world_discovery_lead_id)
