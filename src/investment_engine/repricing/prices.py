"""Raw price facts, per docs/ENGINE_SPEC.md §67's `price_observations` table.

A dedicated entity rather than reuse of Phase 1's MetricObservation:
prices are keyed by (security_id, trading_date), not
(metric_id, company_id, effective_at) — a company can have several
securities (share classes) with different prices on the same day, so
`company_id` is not part of a price's identity at all. The temporal and
evidence-anchor machinery is otherwise identical to MetricObservation's,
reused as-is from Phase 1.

Every PriceObservation is a FACT (source-reported "source X says the close
was Y") — there is no DERIVED/INFERENCE/JUDGMENT price in this phase.

Round-5 decision: every PriceObservation must declare its
`adjustment_basis` (PriceAdjustmentBasis). Unknown or unadjusted prices
must not silently produce a normal return — see repricing_engine.py's
`_resolve_day_price`, which refuses to compute from them.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.point_in_time.documents import SourceChunkRepository, SourceDocumentRepository
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.point_in_time.temporal import (
    AppendOnlyStore,
    AsOfMode,
    require_dependent_not_before_dependency,
    validate_temporal_fields,
)
from investment_engine.repricing.enums import PriceAdjustmentBasis


@dataclass(frozen=True)
class PriceObservation:
    """A single point-in-time closing-price observation for one security on
    one trading date.

    `claim_id` identifies which revision lineage this observation belongs
    to, defaulting to its own `observation_id` (independent unless a
    caller explicitly asserts continuity) — exactly the same convention as
    MetricObservation, and for the same reason: two independently sourced
    prices for the same security/date are NOT automatically the same claim
    merely because they agree on what they're about; they might disagree
    (a provider discrepancy), and both must remain visible rather than one
    silently overwriting the other.
    """

    observation_id: str
    security_id: str
    trading_date: dt.date
    close_price: float
    adjustment_basis: PriceAdjustmentBasis
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    claim_id: Optional[str] = None
    source_id: Optional[str] = None
    source_chunk_id: Optional[str] = None
    source_content_hash: Optional[str] = None
    source_published_at: Optional[dt.datetime] = None
    superseded_publicly_at: Optional[dt.datetime] = None
    superseded_in_system_at: Optional[dt.datetime] = None

    def __post_init__(self) -> None:
        if not isinstance(self.adjustment_basis, PriceAdjustmentBasis):
            raise ValueError(
                f"adjustment_basis must be a PriceAdjustmentBasis member, got {self.adjustment_basis!r} "
                f"({type(self.adjustment_basis).__name__}); never coerced from a string"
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
        if self.source_id is None:
            raise ValueError(
                "a PriceObservation must carry source_id (a document_version_id) — "
                "'Source X reported close Y' requires identifying X"
            )
        if not isinstance(self.close_price, (int, float)) or isinstance(self.close_price, bool):
            raise ValueError(f"close_price must be numeric, got {self.close_price!r}")
        object.__setattr__(self, "close_price", float(self.close_price))


class PriceObservationRepository(ABC):
    @abstractmethod
    def add(self, observation: PriceObservation) -> None: ...

    @abstractmethod
    def get(self, observation_id: str) -> Optional[PriceObservation]:
        """Exact, atemporal lookup of one immutable observation by its own
        ID — mirrors MetricObservationRepository.get()."""

    @abstractmethod
    def research_as_of(self, security_id: str, as_of: dt.datetime) -> tuple[PriceObservation, ...]:
        """One row per distinct (trading_date, claim_id) lineage for
        `security_id` whose current-as-of-`as_of` version is visible under
        RESEARCH_AS_OF semantics. Independent claims for the same date
        (different claim_id) are NOT collapsed into one another."""

    @abstractmethod
    def operational_replay_as_of(self, security_id: str, as_of: dt.datetime) -> tuple[PriceObservation, ...]: ...


class InMemoryPriceObservationRepository(PriceObservationRepository):
    """Keyed by (security_id, trading_date, claim_id): a new observation
    sharing all three components with an existing one is a revision of it;
    a different claim_id is an independent, potentially disagreeing claim,
    and both remain visible (docs/ENGINE_SPEC.md §3.4) — identical
    supersession semantics to InMemoryMetricObservationRepository.

    Requires a SourceDocumentRepository and SourceChunkRepository so a
    price's evidence references can be validated at add() time, exactly
    like a FACT MetricObservation's.
    """

    def __init__(
        self,
        document_repository: SourceDocumentRepository,
        chunk_repository: SourceChunkRepository,
    ) -> None:
        self._documents = document_repository
        self._chunks = chunk_repository
        self._store = AppendOnlyStore(
            key_fn=lambda o: (o.security_id, o.trading_date, o.claim_id)
        )
        self._by_id: dict[str, PriceObservation] = {}

    def add(self, observation: PriceObservation) -> None:
        if observation.observation_id in self._by_id:
            raise ProvenanceError(
                f"observation_id {observation.observation_id!r} already exists; observation "
                "identities are permanent and never reused"
            )
        self._validate_provenance(observation)
        self._store.add(observation)
        self._by_id[observation.observation_id] = observation

    def get(self, observation_id: str) -> Optional[PriceObservation]:
        return self._by_id.get(observation_id)

    def _validate_provenance(self, observation: PriceObservation) -> None:
        document = self._documents.get_version(observation.source_id)  # type: ignore[arg-type]
        if document is None:
            raise ProvenanceError(
                f"PriceObservation {observation.observation_id!r} references source_id "
                f"{observation.source_id!r} (a document_version_id), which does not exist"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=observation.publicly_available_at,
            dependent_recorded_at=observation.recorded_at,
            dependency_publicly_available_at=document.publicly_available_at,
            dependency_recorded_at=document.recorded_at,
            dependent_label=f"PriceObservation {observation.observation_id!r}",
            dependency_label=f"its source document version {document.document_version_id!r}",
        )
        if observation.source_chunk_id is not None:
            chunk = self._chunks.get(observation.source_chunk_id)
            if chunk is None:
                raise ProvenanceError(
                    f"PriceObservation {observation.observation_id!r} references "
                    f"source_chunk_id {observation.source_chunk_id!r}, which does not exist"
                )
            if chunk.document_version_id != observation.source_id:
                raise ProvenanceError(
                    f"PriceObservation {observation.observation_id!r}'s source_chunk_id "
                    f"{observation.source_chunk_id!r} belongs to document_version_id "
                    f"{chunk.document_version_id!r}, not the observation's own source_id "
                    f"{observation.source_id!r}"
                )
            if (
                observation.source_content_hash is not None
                and observation.source_content_hash != chunk.content_hash
            ):
                raise ProvenanceError(
                    f"PriceObservation {observation.observation_id!r}'s source_content_hash "
                    f"{observation.source_content_hash!r} does not match the referenced chunk's "
                    f"actual content_hash {chunk.content_hash!r}"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=observation.publicly_available_at,
                dependent_recorded_at=observation.recorded_at,
                dependency_publicly_available_at=chunk.publicly_available_at,
                dependency_recorded_at=chunk.recorded_at,
                dependent_label=f"PriceObservation {observation.observation_id!r}",
                dependency_label=f"its source chunk {chunk.chunk_id!r}",
            )

    def _for(self, security_id: str, as_of: dt.datetime, mode: AsOfMode) -> tuple[PriceObservation, ...]:
        # Filter to security_id BEFORE resolving current-ness (same
        # scoped-query-isolation rule Phase 1 review round 4 established
        # for MetricObservationRepository) — an ambiguous tie for a
        # different security must never block this scoped query.
        return tuple(
            self._store.as_of_matching(
                as_of, mode, lambda o: o.security_id == security_id  # type: ignore[attr-defined]
            )
        )

    def research_as_of(self, security_id: str, as_of: dt.datetime) -> tuple[PriceObservation, ...]:
        return self._for(security_id, as_of, AsOfMode.RESEARCH)

    def operational_replay_as_of(self, security_id: str, as_of: dt.datetime) -> tuple[PriceObservation, ...]:
        return self._for(security_id, as_of, AsOfMode.OPERATIONAL_REPLAY)
