"""Data-health framework, per docs/ENGINE_SPEC.md §15.

No numeric thresholds are invented here (none are given by the spec).
Findings are supplied by the caller — this module provides the taxonomy,
the worst-of-findings aggregation rule, and the enforcement guard for
INVALID; it does not decide what conditions warrant DEGRADED vs. INVALID
for any specific data source. That is exactly the kind of methodology
decision docs/CLAUDE.md and docs/open_source_policy.md reserve for later,
explicit decision-making — not something to fix silently while building
the plumbing.
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class DataHealthStatus(Enum):
    GOOD = "GOOD"
    DEGRADED = "DEGRADED"
    INVALID = "INVALID"


class DataHealthCondition(Enum):
    """The condition categories docs/ENGINE_SPEC.md §15 names explicitly."""

    STALE_SOURCE = "STALE_SOURCE"
    MISSING_EXPECTED_DATA = "MISSING_EXPECTED_DATA"
    INGESTION_FAILURE = "INGESTION_FAILURE"
    SCHEMA_DRIFT = "SCHEMA_DRIFT"
    PROVIDER_DISAGREEMENT = "PROVIDER_DISAGREEMENT"
    INCOMPLETE_PRICE_DATA = "INCOMPLETE_PRICE_DATA"
    INCOMPLETE_UNIVERSE_DATA = "INCOMPLETE_UNIVERSE_DATA"


class DataHealthInvalidError(Exception):
    """Raised when code attempts normal-confidence operation despite an
    INVALID data-health status. Per docs/ENGINE_SPEC.md §15: 'If
    DATA_HEALTH = INVALID, normal-confidence investment output must stop.'
    No component downstream of a DataHealthRun may silently proceed as if
    data were healthy."""


@dataclass(frozen=True)
class DataHealthFinding:
    """One caller-identified issue. `severity` is the *caller's* judgment
    about what this specific finding implies (DEGRADED or INVALID) — this
    module does not compute severity from a threshold, since none is
    specified."""

    condition: DataHealthCondition
    detail: str
    severity: DataHealthStatus

    def __post_init__(self) -> None:
        if self.severity is DataHealthStatus.GOOD:
            raise ValueError(
                "a finding represents an issue; GOOD is the absence of findings, not a finding's "
                "own severity"
            )


@dataclass(frozen=True)
class DataHealthRun:
    """The result of one data-health check, per docs/ENGINE_SPEC.md §15's
    `data_health_runs` table. Has no research-facing point-in-time fields
    (per docs/data_model.md §6) — it describes this engine's own
    operational state, not a fact an investor could have known."""

    run_id: str
    findings: tuple[DataHealthFinding, ...]
    recorded_at: dt.datetime

    @property
    def status(self) -> DataHealthStatus:
        if any(f.severity is DataHealthStatus.INVALID for f in self.findings):
            return DataHealthStatus.INVALID
        if any(f.severity is DataHealthStatus.DEGRADED for f in self.findings):
            return DataHealthStatus.DEGRADED
        return DataHealthStatus.GOOD

    def raise_if_invalid(self) -> None:
        if self.status is DataHealthStatus.INVALID:
            invalid_conditions = [f.condition.value for f in self.findings if f.severity is DataHealthStatus.INVALID]
            raise DataHealthInvalidError(
                f"data health run {self.run_id!r} is INVALID ({invalid_conditions}); "
                "normal-confidence output must stop (docs/ENGINE_SPEC.md §15)"
            )


class DataHealthRunRepository(ABC):
    @abstractmethod
    def add(self, run: DataHealthRun) -> None: ...

    @abstractmethod
    def latest_as_of(self, as_of: dt.datetime) -> Optional[DataHealthRun]:
        """Operational-only: the most recent run this engine had actually
        performed by `as_of`. There is no research/public-availability
        notion of a data-health run."""


class InMemoryDataHealthRunRepository(DataHealthRunRepository):
    def __init__(self) -> None:
        self._runs: list[DataHealthRun] = []

    def add(self, run: DataHealthRun) -> None:
        self._runs.append(run)

    def latest_as_of(self, as_of: dt.datetime) -> Optional[DataHealthRun]:
        visible = [r for r in self._runs if r.recorded_at <= as_of]
        if not visible:
            return None
        return max(visible, key=lambda r: r.recorded_at)
