"""`RESEARCH_TIMING_RECORD`, per docs/ENGINE_SPEC.md §81.12, §81.4.

Preserves four independently meaningful timestamps for one research
artifact's lifecycle — `research_opened_at`, evidence availability (an
envelope, not a single guessed instant), `analysis_completed_at`, and
`usable_at` — distinguishing correctness from timeliness. Distinct from,
and orthogonal to, §81.3's execution-timing chain (`analysis_started_at`/
`decision_timestamp`/`earliest_executable_timestamp`), which governs when
a decision could be acted on in the market rather than when the research
itself moved through its own lifecycle.

Evidence availability reuses §81.4's envelope (`EXACT`/`BOUNDED`/
`DATE_ONLY`/`UNKNOWN`) rather than a parallel model — see
`EvidenceAvailabilityPrecision`. Per §81.12's "Evidence-envelope
dependency": this module does not build a general resolver over
`controlling_evidence_ids` across arbitrary evidence types, since today's
evidence models (`point_in_time.documents.SourceDocument`,
`research.claims.ResearchClaim`) expose only a single exact
`publicly_available_at` and carry no genuine BOUNDED/DATE_ONLY/UNKNOWN
uncertainty information to resolve. `exact_evidence_availability_envelope`
is the one narrow, honest helper this slice provides: it packages an
already-known exact timestamp into an `EXACT` envelope. It never infers
a non-EXACT envelope, and this module never queries an evidence
repository itself.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "EvidenceAvailabilityPrecision",
    "ResearchTimingRecord",
    "ResearchTimingRecordRepository",
    "InMemoryResearchTimingRecordRepository",
    "exact_evidence_availability_envelope",
]


class EvidenceAvailabilityPrecision(Enum):
    """§81.4's closed availability-precision vocabulary, reused verbatim
    rather than inventing a parallel model."""

    EXACT = "EXACT"
    BOUNDED = "BOUNDED"
    DATE_ONLY = "DATE_ONLY"
    UNKNOWN = "UNKNOWN"


def exact_evidence_availability_envelope(
    evidence_available_at: dt.datetime,
) -> tuple[dt.datetime, dt.datetime, EvidenceAvailabilityPrecision, dt.datetime]:
    """Packages an already-known exact availability timestamp (e.g. a
    `SourceDocument`/`ResearchClaim`'s own `publicly_available_at`) into
    an honest `EXACT` envelope: `(earliest, latest, precision,
    evidence_available_at)`, all equal. Does not query, resolve, or
    depend on any evidence repository — the caller supplies the exact
    timestamp it already knows; this only packages it into the envelope
    shape §81.4/§81.12 require. Never infers `BOUNDED`/`DATE_ONLY`/
    `UNKNOWN` — those require genuine upstream uncertainty this helper is
    never given (§81.12 "Evidence-envelope dependency")."""
    require_timezone_aware("evidence_available_at", evidence_available_at)
    return (evidence_available_at, evidence_available_at, EvidenceAvailabilityPrecision.EXACT, evidence_available_at)


@dataclass(frozen=True)
class ResearchTimingRecord:
    """One research artifact's timing lifecycle, per §81.12.
    `subject_kind`/`subject_id` are an opaque reference to whichever
    research artifact this timing describes (a `CausalAnalysis`,
    `ResearchSynthesis`, `ReferenceClassSelectionResult`,
    `InsideOutsideComparison`, or a later thesis object, §39) — never a
    duplicated copy of that artifact's own fields.

    `controlling_evidence_ids` preserves which real evidence records'
    availability controls this result (a reference, never a copy — the
    underlying records carry their own availability justification and
    are not restated here). The envelope
    (`evidence_availability_earliest`/`_latest`/`_precision`, and the
    conditionally-populated `evidence_available_at`) is the aggregated
    result across those records; this module does not compute that
    aggregation from a live evidence repository in this slice — callers
    supply it already resolved (see `exact_evidence_availability_envelope`
    for the one honest case this slice can construct on its own).
    """

    research_timing_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    subject_kind: str
    subject_id: str

    research_opened_at: dt.datetime

    controlling_evidence_ids: tuple[str, ...]
    evidence_availability_earliest: Optional[dt.datetime]
    evidence_availability_latest: Optional[dt.datetime]
    evidence_availability_precision: EvidenceAvailabilityPrecision
    evidence_available_at: Optional[dt.datetime]

    analysis_completed_at: dt.datetime
    usable_at: dt.datetime

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("research_opened_at", self.research_opened_at)
        require_timezone_aware("evidence_availability_earliest", self.evidence_availability_earliest)
        require_timezone_aware("evidence_availability_latest", self.evidence_availability_latest)
        require_timezone_aware("evidence_available_at", self.evidence_available_at)
        require_timezone_aware("analysis_completed_at", self.analysis_completed_at)
        require_timezone_aware("usable_at", self.usable_at)
        require_timezone_aware("as_of_time", self.as_of_time)
        require_timezone_aware("detected_at", self.detected_at)
        require_timezone_aware("ingested_at", self.ingested_at)
        require_timezone_aware("recorded_at", self.recorded_at)

        if not self.research_timing_id or not self.research_timing_id.strip():
            raise ValueError("research_timing_id must be a non-empty string")
        if not self.company_id or not self.company_id.strip():
            raise ValueError("company_id must be a non-empty string")
        if not self.subject_kind or not self.subject_kind.strip():
            raise ValueError("subject_kind must be a non-empty string")
        if not self.subject_id or not self.subject_id.strip():
            raise ValueError("subject_id must be a non-empty string")

        object.__setattr__(self, "controlling_evidence_ids", tuple(self.controlling_evidence_ids))
        if not self.controlling_evidence_ids:
            raise ValueError(
                "controlling_evidence_ids must be non-empty — evidence availability must be traceable to real "
                "evidence records (§81.4, §81.12)"
            )
        if len(set(self.controlling_evidence_ids)) != len(self.controlling_evidence_ids):
            raise ValueError(f"controlling_evidence_ids must be unique, got {self.controlling_evidence_ids}")

        if not isinstance(self.evidence_availability_precision, EvidenceAvailabilityPrecision):
            raise ValueError(
                f"evidence_availability_precision must be an EvidenceAvailabilityPrecision member, got "
                f"{self.evidence_availability_precision!r}"
            )

        # §81.4/§81.12 envelope discipline: evidence_available_at is
        # populated if and only if precision is EXACT, and then only as
        # the exact same instant as both bounds -- never a fabricated
        # single value alongside a genuinely uncertain envelope.
        if self.evidence_availability_precision is EvidenceAvailabilityPrecision.EXACT:
            if self.evidence_available_at is None:
                raise ValueError("evidence_available_at is required when evidence_availability_precision = EXACT")
            if self.evidence_availability_earliest is None or self.evidence_availability_latest is None:
                raise ValueError("evidence_availability_earliest/latest are required when precision = EXACT")
            if not (self.evidence_availability_earliest == self.evidence_availability_latest == self.evidence_available_at):
                raise ValueError(
                    "EXACT precision requires evidence_availability_earliest == evidence_availability_latest == "
                    "evidence_available_at"
                )
        else:
            if self.evidence_available_at is not None:
                raise ValueError(
                    f"evidence_available_at must be None when evidence_availability_precision = "
                    f"{self.evidence_availability_precision.value} — a non-EXACT envelope must never carry a "
                    "fabricated exact instant"
                )

        if self.evidence_availability_precision in (EvidenceAvailabilityPrecision.BOUNDED, EvidenceAvailabilityPrecision.DATE_ONLY):
            if self.evidence_availability_earliest is None or self.evidence_availability_latest is None:
                raise ValueError(
                    f"evidence_availability_earliest/latest are both required when precision = "
                    f"{self.evidence_availability_precision.value}"
                )

        # UNKNOWN legitimately may have no defensible bound at all on
        # either side — one must never be invented (§81.12).
        if self.evidence_availability_earliest is not None and self.evidence_availability_latest is not None:
            if self.evidence_availability_earliest > self.evidence_availability_latest:
                raise ValueError(
                    f"evidence_availability_earliest ({self.evidence_availability_earliest}) must not be after "
                    f"evidence_availability_latest ({self.evidence_availability_latest})"
                )

        if self.analysis_completed_at < self.research_opened_at:
            raise ValueError(
                f"analysis_completed_at ({self.analysis_completed_at}) must not precede research_opened_at "
                f"({self.research_opened_at})"
            )
        # A defensible evidence_availability_latest, when it exists, gates
        # analysis completion — an analysis cannot be complete before the
        # evidence it depends on was knowable. Evidence may legitimately
        # predate research_opened_at; no such symmetric requirement exists.
        if self.evidence_availability_latest is not None and self.analysis_completed_at < self.evidence_availability_latest:
            raise ValueError(
                f"analysis_completed_at ({self.analysis_completed_at}) must not precede "
                f"evidence_availability_latest ({self.evidence_availability_latest})"
            )
        if self.usable_at < self.analysis_completed_at:
            raise ValueError(
                f"usable_at ({self.usable_at}) must not precede analysis_completed_at ({self.analysis_completed_at})"
            )


class ResearchTimingRecordRepository(ABC):
    @abstractmethod
    def add(self, record: ResearchTimingRecord) -> None: ...

    @abstractmethod
    def get(self, research_timing_id: str) -> Optional[ResearchTimingRecord]: ...


class InMemoryResearchTimingRecordRepository(ResearchTimingRecordRepository):
    """Keyed by permanent `research_timing_id` — records are permanent,
    matching every other fact repository in this codebase; a correction
    is a new record, never a mutation."""

    def __init__(self) -> None:
        self._by_id: dict[str, ResearchTimingRecord] = {}

    def add(self, record: ResearchTimingRecord) -> None:
        if record.research_timing_id in self._by_id:
            raise ValueError(f"research_timing_id {record.research_timing_id!r} already exists; timing records are permanent")
        self._by_id[record.research_timing_id] = record

    def get(self, research_timing_id: str) -> Optional[ResearchTimingRecord]:
        return self._by_id.get(research_timing_id)
