"""Rejection memory, per docs/ENGINE_SPEC.md §63:

"Every rejected idea stores: company, candidate, reason, evidence, date,
what_would_reopen_it. Prevents repeated wasted research."
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.change_discovery.enums import ChangeFamily
from investment_engine.point_in_time.temporal import require_timezone_aware


@dataclass(frozen=True)
class RejectionRecord:
    rejection_id: str
    company_id: str
    candidate_id: str
    metric_id: str
    change_family: Optional[ChangeFamily]
    reason: str
    evidence_summary: str
    recorded_at: dt.datetime
    what_would_reopen_it: str
    # The RESEARCH_AS_OF cutoff the rejected evaluation itself used —
    # distinct from `recorded_at` (when this record was written) so that
    # "has this been looked at before" can be answered point-in-time
    # correctly: a rejection produced from a later research perspective
    # must never leak backward into an earlier evaluation merely because it
    # happened to be *computed* first (independent review, round 3).
    evaluation_as_of: dt.datetime

    def __post_init__(self) -> None:
        require_timezone_aware("recorded_at", self.recorded_at)
        require_timezone_aware("evaluation_as_of", self.evaluation_as_of)
        if not self.reason:
            raise ValueError("a RejectionRecord must carry a non-empty reason")


class RejectionMemoryRepository(ABC):
    @abstractmethod
    def add(self, record: RejectionRecord) -> None: ...

    @abstractmethod
    def for_company(self, company_id: str) -> tuple[RejectionRecord, ...]: ...

    @abstractmethod
    def has_prior_rejection(
        self,
        company_id: str,
        metric_id: str,
        as_of: dt.datetime,
        change_family: Optional[ChangeFamily] = None,
    ) -> bool:
        """Point-in-time-aware: True only if a rejection exists whose OWN
        `evaluation_as_of` is strictly earlier than `as_of`. A caller-facing
        check for "have we already looked at and rejected this
        company/metric before, from a research perspective at or before
        this one" — the mechanism §63 exists to support ("prevents repeated
        wasted research"). Phase 2 does not itself skip re-evaluation based
        on this; a future research-prioritization phase (§30-31, Phase 7)
        decides what to do with the answer.

        `as_of` is required (not optional) precisely because leaving it out
        is what let a chronologically later rejection leak backward into an
        earlier evaluation's novelty determination (independent review,
        round 3) — there is no meaningful "point-in-time-unaware" answer to
        this question."""


class InMemoryRejectionMemoryRepository(RejectionMemoryRepository):
    def __init__(self) -> None:
        self._records: list[RejectionRecord] = []

    def add(self, record: RejectionRecord) -> None:
        self._records.append(record)

    def for_company(self, company_id: str) -> tuple[RejectionRecord, ...]:
        return tuple(r for r in self._records if r.company_id == company_id)

    def has_prior_rejection(
        self,
        company_id: str,
        metric_id: str,
        as_of: dt.datetime,
        change_family: Optional[ChangeFamily] = None,
    ) -> bool:
        return any(
            r.company_id == company_id
            and r.metric_id == metric_id
            and r.evaluation_as_of < as_of
            and (change_family is None or r.change_family == change_family)
            for r in self._records
        )
