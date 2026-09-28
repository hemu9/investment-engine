"""ExpectationsGap, per docs/ENGINE_SPEC.md §§24-25.

Carries its own company_id/security_id directly (no shared `Event`
entity — same decoupled-identity pattern Phase 2/3 already established).
`as_of_time` is the single RESEARCH_AS_OF cutoff for the whole evaluation
(spec's own field name; there is no separate "evaluation_as_of" needed
here since, unlike Phase 2's rejection memory, nothing in Phase 4 queries
"prior ExpectationsGaps" point-in-time-sensitively).

Bridges §24's "Store: implied_expectation, model, assumptions,
sensitivity, uncertainty" onto §25's literal Python schema: `model_name`
and `assumptions` are additive fields §25 does not literally list but §24
explicitly requires for reproducibility (CLAUDE.md: "traceable to source
data, timestamp, transformation, analysis, assumptions").
"""

from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Mapping, Optional

from investment_engine.expectations.enums import GapStatus, TargetVariable
from investment_engine.point_in_time.data_health import DataHealthStatus
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.repricing.enums import ValuationConsensusStatus

if TYPE_CHECKING:
    # identifiability.py imports SensitivityPoint FROM this module, so this
    # side stays a type-checking-only import to avoid a circular import at
    # runtime (from __future__ import annotations, above, keeps every
    # annotation in this file a lazily-evaluated string).
    from investment_engine.expectations.identifiability import IdentifiabilityAssessment

_SOLVABLE_FIELDS = {
    TargetVariable.REVENUE_GROWTH: "implied_revenue_growth",
    TargetVariable.FCF_MARGIN: "implied_margin",
    TargetVariable.TERMINAL_GROWTH: "implied_terminal_growth",
}


@dataclass(frozen=True)
class SolverDiagnostics:
    """The `uncertainty` §25 asks for: a typed, quantitative account of
    HOW the numeric solve behaved — distinct from `gap_status`, which is
    the coarse, categorical outcome."""

    converged: bool
    iterations_used: int
    final_residual: Optional[float]
    bracket_lower: Optional[float]
    bracket_upper: Optional[float]
    notes: str


@dataclass(frozen=True)
class SensitivityPoint:
    """One entry in `sensitivity_ranges`: the result of re-solving with a
    single named assumption perturbed to a specific alternate value,
    everything else held at the base assumptions. The engine never invents
    which assumptions to perturb or by how much — see
    ReverseDCFAssumptions.sensitivity_perturbations."""

    perturbed_assumption: str
    perturbed_value: float
    resulting_status: GapStatus
    resulting_solved_value: Optional[float]

    def __post_init__(self) -> None:
        if self.resulting_status is not GapStatus.SOLVED and self.resulting_solved_value is not None:
            raise ValueError("resulting_solved_value may only be set when resulting_status is SOLVED")


@dataclass(frozen=True)
class ExpectationsGap:
    """The complete record of one deterministic reverse-DCF evaluation.
    Always fully populated, whether or not a solution was found — an
    unsolved gap (INSUFFICIENT_EVIDENCE, NO_SOLUTION_IN_BOUNDS, ...) is a
    legitimate, auditable answer, not an error path, and carries exactly
    the same evidentiary detail as a SOLVED one (CLAUDE.md: "Preserve
    negative evidence")."""

    expectations_gap_id: str
    run_id: str
    methodology_version: str
    model_name: str

    company_id: str
    security_id: str

    as_of_time: dt.datetime
    detected_at: dt.datetime

    market_price: Optional[float]
    market_price_source_id: Optional[str]

    target_variable: TargetVariable
    solved_variable: Optional[TargetVariable]

    implied_revenue_growth: Optional[float]
    implied_margin: Optional[float]
    implied_terminal_growth: Optional[float]
    other_implied_variables: Mapping[str, float]

    consensus_forecast: Optional[float]
    internal_base_case: Optional[float]
    implied_vs_consensus: Optional[float]
    implied_vs_internal: Optional[float]
    consensus_and_internal_status: ValuationConsensusStatus

    sensitivity_ranges: tuple[SensitivityPoint, ...]

    evidence: tuple[str, ...]
    assumptions: Mapping[str, Any]
    uncertainty: SolverDiagnostics

    gap_status: GapStatus
    data_health_status: Optional[DataHealthStatus]

    # V2.2 §81.6/§81.16 retrofit (round 3): whether a SOLVED scalar may be
    # treated as pinning down an economic market expectation, and whether
    # the underlying valuation model was even asserted appropriate for
    # this company/security. `None` only when there is genuinely nothing
    # to assess (no scalar solved and the model was not asserted
    # inapplicable) — see identifiability.py's assess_identifiability.
    # Defaulted so pre-retrofit direct constructions (this module's own
    # round-1/2 tests) keep working unmodified.
    identifiability: Optional[IdentifiabilityAssessment] = None

    # Valuation-date freshness metadata (docs/VALUATION_DATE_FRESHNESS_AUDIT.md):
    # accounting-period coherence (revenue/net_debt/diluted_shares sharing one
    # effective_at) and PIT safety (research_as_of) were already structurally
    # enforced before this field existed -- neither says anything about how
    # CLOSE that shared accounting period is to this evaluation's own
    # as_of/market-price date. A snapshot from years ago is exactly as
    # eligible to reach SOLVED as one from last week; these three fields make
    # that gap an explicit, always-inspectable part of the result instead of
    # something only recoverable by manually parsing `evidence` observation-id
    # strings. They deliberately do NOT change `gap_status` or introduce a
    # freshness cutoff -- GapStatus remains a pure computability signal
    # (was a coherent, PIT-safe snapshot found and solved), and freshness is
    # an orthogonal diagnostic dimension a human, or a later, deliberately
    # designed eligibility rule, judges separately. All three are None
    # exactly when there is no single resolved accounting-period snapshot to
    # anchor a date to (every fundamental overridden, or the evaluation was
    # blocked before a snapshot/price could be resolved at all).
    fundamentals_effective_at: Optional[dt.datetime] = None
    market_price_effective_at: Optional[dt.datetime] = None
    valuation_date_gap_days: Optional[int] = None

    def __post_init__(self) -> None:
        require_timezone_aware("as_of_time", self.as_of_time)
        require_timezone_aware("detected_at", self.detected_at)

        if not isinstance(self.gap_status, GapStatus):
            raise ValueError(f"gap_status must be a GapStatus member, got {self.gap_status!r}")

        if self.gap_status is GapStatus.SOLVED:
            if self.solved_variable is not self.target_variable:
                raise ValueError("solved_variable must equal target_variable when gap_status is SOLVED")
            solved_field = _SOLVABLE_FIELDS[self.target_variable]
            if getattr(self, solved_field) is None:
                raise ValueError(f"{solved_field} must be populated when gap_status is SOLVED")
            if self.identifiability is None:
                raise ValueError(
                    "identifiability must be populated when gap_status is SOLVED — a solved scalar must "
                    "never be presented without an explicit identifiability assessment"
                )
        else:
            if self.identifiability is not None:
                from investment_engine.expectations.identifiability import IdentifiabilityStatus

                if self.identifiability.status is not IdentifiabilityStatus.MODEL_INAPPLICABLE:
                    raise ValueError(
                        "identifiability may only be populated on a non-SOLVED gap when it reports "
                        "MODEL_INAPPLICABLE — every other identifiability status requires an actual solve"
                    )
            if self.solved_variable is not None:
                raise ValueError("solved_variable must be None unless gap_status is SOLVED")
            for field_name in _SOLVABLE_FIELDS.values():
                if getattr(self, field_name) is not None:
                    raise ValueError(
                        f"{field_name} must be None when gap_status is not SOLVED — nothing was actually solved"
                    )

        if not isinstance(self.consensus_and_internal_status, ValuationConsensusStatus):
            raise ValueError(
                f"consensus_and_internal_status must be a ValuationConsensusStatus member, got "
                f"{self.consensus_and_internal_status!r}"
            )
        if self.consensus_and_internal_status is ValuationConsensusStatus.NOT_YET_ASSESSED and any(
            value is not None
            for value in (
                self.consensus_forecast,
                self.internal_base_case,
                self.implied_vs_consensus,
                self.implied_vs_internal,
            )
        ):
            raise ValueError(
                "consensus/internal-base-case fields must be None while consensus_and_internal_status is "
                "NOT_YET_ASSESSED — Phase 4 has no consensus data source or forecast ledger to populate them"
            )

        if self.fundamentals_effective_at is not None:
            require_timezone_aware("fundamentals_effective_at", self.fundamentals_effective_at)
        if self.market_price_effective_at is not None:
            require_timezone_aware("market_price_effective_at", self.market_price_effective_at)
        if self.valuation_date_gap_days is not None and self.fundamentals_effective_at is None:
            raise ValueError(
                "valuation_date_gap_days must be None when fundamentals_effective_at is None -- there is no "
                "resolved accounting-period date to measure a gap against"
            )


class ExpectationsGapRepository(ABC):
    @abstractmethod
    def add(self, gap: ExpectationsGap) -> None: ...

    @abstractmethod
    def get(self, expectations_gap_id: str) -> Optional[ExpectationsGap]: ...

    @abstractmethod
    def for_security(self, security_id: str) -> tuple[ExpectationsGap, ...]: ...


class InMemoryExpectationsGapRepository(ExpectationsGapRepository):
    def __init__(self) -> None:
        self._by_id: dict[str, ExpectationsGap] = {}

    def add(self, gap: ExpectationsGap) -> None:
        if gap.expectations_gap_id in self._by_id:
            raise ValueError(
                f"expectations_gap_id {gap.expectations_gap_id!r} already exists; records are immutable "
                "once recorded"
            )
        self._by_id[gap.expectations_gap_id] = gap

    def get(self, expectations_gap_id: str) -> Optional[ExpectationsGap]:
        return self._by_id.get(expectations_gap_id)

    def for_security(self, security_id: str) -> tuple[ExpectationsGap, ...]:
        return tuple(g for g in self._by_id.values() if g.security_id == security_id)
