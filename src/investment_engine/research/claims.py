"""The shared structured-research contract, per docs/ENGINE_SPEC.md §34
(structured reasoning contract) and the Phase 5 kickoff instruction to
define this before individual analysts proliferate their own incompatible
schemas.

`ResearchClaim` is the one representation every Phase 5 role (Evidence
Extractor, Causal Analyst, Expectations Analyst, External Validation
Analyst, Survival/Reality Assessor, Adversarial Analyst, Research
Synthesizer) stores its structured output as. Only the Evidence Extractor
is actually built in this pass (see evidence_extractor.py); this module
exists first so later roles do not each invent their own claim shape.

Category reuses `investment_engine.point_in_time.metrics.MetricValueCategory`
(FACT/DERIVED/INFERENCE/JUDGMENT) rather than defining a parallel
four-value enum — that enum's own docstring already reserves INFERENCE
for "a future LLM analyst role" and JUDGMENT for "a future human-decision
role"; this module is that future role, not a reason to duplicate the
vocabulary.

Evidence lineage/dependence is deliberately NOT duplicated as fields here.
A claim's `supporting_evidence`/`counterevidence` reference `source_id`s
(document_version_ids); a caller wanting independence/family information
about those sources calls
`investment_engine.point_in_time.evidence_lineage.resolve_independence_group`/
`assess_independence` directly against them. Composing with the existing,
already-corrected Phase 1 module is preferred over a second, parallel
lineage representation living on the claim itself.
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.point_in_time.documents import SourceChunkRepository, SourceDocumentRepository
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.point_in_time.metrics import MetricValueCategory
from investment_engine.point_in_time.temporal import (
    AppendOnlyStore,
    AsOfMode,
    require_dependent_not_before_dependency,
    validate_temporal_fields,
)

# Categories this shared contract currently defines construction rules
# for. DERIVED (a deterministic transformation over other claims/facts)
# and JUDGMENT (a human decision/label) are legitimate, real
# MetricValueCategory members but no Phase 5 role built in this pass
# produces either — mirroring point_in_time/metrics.py's own precedent of
# refusing to construct a category before its rules are actually designed,
# rather than silently allowing an under-specified one. Lift this
# restriction when the role that actually needs DERIVED/JUDGMENT claims
# (a future Causal Analyst / human-labeling workflow) is built.
_CONSTRUCTIBLE_CATEGORIES = frozenset({MetricValueCategory.FACT, MetricValueCategory.INFERENCE})


@dataclass(frozen=True)
class EvidenceReference:
    """A pointer to one piece of source evidence — never the evidence
    itself. `locator_note` is inert descriptive text (e.g. "paragraph 3")
    for a human or another deterministic step to use as a hint; it is
    never interpreted, executed, or treated as an instruction by this
    system (docs/ENGINE_SPEC.md §16)."""

    source_id: str
    source_chunk_id: Optional[str] = None
    source_content_hash: Optional[str] = None
    locator_note: Optional[str] = None


@dataclass(frozen=True)
class ResearchClaim:
    """One structured research claim/proposition, self-contained and
    independently auditable (matching every prior phase's "always fully
    populated" convention) — a reader never needs to cross-reference a
    separate batch record to know what produced this claim, when, or from
    what.

    Fields genuinely optional are `None`/empty by default rather than
    forced to a placeholder — per the kickoff instruction, "do not force
    every field to be populated when the information is genuinely
    missing." `claim_type` is free text: `ENGINE_SPEC.md` defines no
    canonical claim-type vocabulary (unlike §18's `change_family` list for
    Phase 2), so inventing a closed enum here would be an uncontrolled
    methodology decision this module refuses to make.
    """

    claim_id: str
    run_id: str
    methodology_version: str

    category: MetricValueCategory

    company_id: Optional[str]
    security_id: Optional[str]
    change_candidate_id: Optional[str]

    claim_type: str
    claim_text: str

    supporting_evidence: tuple[EvidenceReference, ...]
    counterevidence: tuple[EvidenceReference, ...]

    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    confidence: Optional[float] = None
    falsifier: Optional[str] = None
    contradicting_claim_ids: tuple[str, ...] = ()
    missing_information: tuple[str, ...] = ()

    # Open-world discovery's own trigger-provenance field, symmetric with
    # change_candidate_id above -- per docs/DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md
    # §5: exactly one of the two is ever set by the discovery bridge
    # (research.discovery_bridge), never both, but neither is enforced
    # mutually exclusive here (matching change_candidate_id's own
    # unvalidated-reference precedent -- see this module's own
    # InMemoryResearchClaimRepository.add(), which likewise performs no
    # referential check against a real OpenWorldDiscoveryLead, for the
    # identical reason that field performs none against a real
    # ChangeCandidate).
    open_world_discovery_lead_id: Optional[str] = None

    # §34's structured reasoning contract / "run/model metadata where
    # applicable" — persisted directly on each claim (not only on a
    # batch-level extraction record) so a single claim remains
    # self-contained.
    model_name: Optional[str] = None
    model_version: Optional[str] = None
    prompt_version: Optional[str] = None
    input_hash: Optional[str] = None
    latency_ms: Optional[float] = None
    token_usage: Optional[int] = None
    cost: Optional[float] = None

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
        if not isinstance(self.category, MetricValueCategory):
            raise ValueError(
                f"category must be a MetricValueCategory member, got {self.category!r} "
                f"({type(self.category).__name__}); never coerced from a string"
            )
        if self.category not in _CONSTRUCTIBLE_CATEGORIES:
            raise ValueError(
                f"MetricValueCategory.{self.category.name} has no defined construction rules for "
                "ResearchClaim in this pass (reserved for a later role); only FACT and INFERENCE can "
                "be constructed today"
            )
        if not self.claim_text or not self.claim_text.strip():
            raise ValueError("claim_text must be a non-empty string")
        if not self.claim_type or not self.claim_type.strip():
            raise ValueError("claim_type must be a non-empty string")
        if self.category is MetricValueCategory.FACT and not self.supporting_evidence:
            raise ValueError("a FACT claim must carry at least one supporting_evidence reference")
        if self.confidence is not None:
            if (
                not isinstance(self.confidence, (int, float))
                or isinstance(self.confidence, bool)
                or not math.isfinite(self.confidence)
                or not (0.0 <= self.confidence <= 1.0)
            ):
                raise ValueError(f"confidence must be None or a finite number in [0, 1], got {self.confidence!r}")
        object.__setattr__(self, "supporting_evidence", tuple(self.supporting_evidence))
        object.__setattr__(self, "counterevidence", tuple(self.counterevidence))
        object.__setattr__(self, "contradicting_claim_ids", tuple(self.contradicting_claim_ids))
        object.__setattr__(self, "missing_information", tuple(self.missing_information))


class ResearchClaimRepository(ABC):
    @abstractmethod
    def add(self, claim: ResearchClaim) -> None: ...

    @abstractmethod
    def content_hash_of(self, reference: EvidenceReference) -> str:
        """The content hash of what `reference` cites, computed by the system (see the in-memory implementation)."""

    @abstractmethod
    def get(self, claim_id: str) -> Optional[ResearchClaim]:
        """Exact, atemporal lookup by permanent claim_id."""

    @abstractmethod
    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ResearchClaim, ...]: ...

    @abstractmethod
    def operational_replay_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ResearchClaim, ...]: ...


class InMemoryResearchClaimRepository(ResearchClaimRepository):
    """Keyed by `claim_id`: every claim is a permanent, independent
    identity — this slice has no claim-revision/supersession concept (the
    Evidence Extractor only ever produces new claims, never corrects an
    existing one in place; a future capability, not built here). Two
    claims that disagree about the same company are simply two claims —
    neither silently replaces the other (docs/ENGINE_SPEC.md §3.4).

    Requires `SourceDocumentRepository`/`SourceChunkRepository` so every
    evidence reference can be validated to point at something that
    actually exists and predates the claim (Phase 1's established
    provenance discipline, reused unmodified) — this is also the
    mechanism that rejects a claim citing a not-yet-public source,
    preventing future-information leakage.
    """

    def __init__(
        self,
        document_repository: SourceDocumentRepository,
        chunk_repository: SourceChunkRepository,
    ) -> None:
        self._documents = document_repository
        self._chunks = chunk_repository
        self._store = AppendOnlyStore(key_fn=lambda c: c.claim_id)
        self._by_id: dict[str, ResearchClaim] = {}

    def add(self, claim: ResearchClaim) -> None:
        if claim.claim_id in self._by_id:
            raise ProvenanceError(f"claim_id {claim.claim_id!r} already exists; claim identities are permanent")
        for reference in (*claim.supporting_evidence, *claim.counterevidence):
            self._validate_evidence_reference(claim, reference)
        self._store.add(claim)
        self._by_id[claim.claim_id] = claim

    def _validate_evidence_reference(self, claim: ResearchClaim, reference: EvidenceReference) -> None:
        document = self._documents.get_version(reference.source_id)
        if document is None:
            raise ProvenanceError(
                f"ResearchClaim {claim.claim_id!r} references source_id {reference.source_id!r}, "
                "which does not exist"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=claim.publicly_available_at,
            dependent_recorded_at=claim.recorded_at,
            dependency_publicly_available_at=document.publicly_available_at,
            dependency_recorded_at=document.recorded_at,
            dependent_label=f"ResearchClaim {claim.claim_id!r}",
            dependency_label=f"its cited source document version {document.document_version_id!r}",
        )
        cited_hash = document.content_hash
        if reference.source_chunk_id is not None:
            chunk = self._chunks.get(reference.source_chunk_id)
            if chunk is None:
                raise ProvenanceError(
                    f"ResearchClaim {claim.claim_id!r} references source_chunk_id "
                    f"{reference.source_chunk_id!r}, which does not exist"
                )
            if chunk.document_version_id != reference.source_id:
                raise ProvenanceError(
                    f"ResearchClaim {claim.claim_id!r}'s source_chunk_id {reference.source_chunk_id!r} "
                    f"belongs to document_version_id {chunk.document_version_id!r}, not the cited "
                    f"source_id {reference.source_id!r}"
                )
            cited_hash = chunk.content_hash
        # The anchor must be the real hash of what is cited (docs/security.md §1), as MetricObservation and
        # PriceObservation already require: the cited chunk's, or the cited document version's when no chunk is cited.
        if reference.source_content_hash is not None and reference.source_content_hash != cited_hash:
            raise ProvenanceError(
                f"ResearchClaim {claim.claim_id!r}'s source_content_hash {reference.source_content_hash!r} does not "
                f"match the actual content_hash {cited_hash!r} of the cited "
                f"{'chunk ' + repr(reference.source_chunk_id) if reference.source_chunk_id is not None else 'document version ' + repr(reference.source_id)}"
            )

    def content_hash_of(self, reference: EvidenceReference) -> str:
        """The content hash of what `reference` cites, computed by the system and never taken from the reference:
        the cited chunk's hash, or the cited document version's own hash when no chunk is cited (the convention
        open_world_discovery also follows). Raises ProvenanceError if the cited source or chunk does not exist."""
        document = self._documents.get_version(reference.source_id)
        if document is None:
            raise ProvenanceError(f"source_id {reference.source_id!r} does not exist")
        if reference.source_chunk_id is None:
            return document.content_hash
        chunk = self._chunks.get(reference.source_chunk_id)
        if chunk is None or chunk.document_version_id != reference.source_id:
            raise ProvenanceError(
                f"source_chunk_id {reference.source_chunk_id!r} does not exist in document version {reference.source_id!r}"
            )
        return chunk.content_hash

    def get(self, claim_id: str) -> Optional[ResearchClaim]:
        return self._by_id.get(claim_id)

    def _for(self, company_id: str, as_of: dt.datetime, mode: AsOfMode) -> tuple[ResearchClaim, ...]:
        return tuple(
            self._store.as_of_matching(as_of, mode, lambda c: c.company_id == company_id)  # type: ignore[attr-defined]
        )

    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ResearchClaim, ...]:
        return self._for(company_id, as_of, AsOfMode.RESEARCH)

    def operational_replay_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[ResearchClaim, ...]:
        return self._for(company_id, as_of, AsOfMode.OPERATIONAL_REPLAY)
