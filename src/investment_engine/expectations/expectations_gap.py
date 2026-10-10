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
from enum import Enum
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


class InterimFreshnessOutcome(Enum):
    """S0b-7 repair: why `latest_unused_interim_period_end` is what it is."""

    ESTABLISHED = "ESTABLISHED"
    NO_QUALIFYING_EVIDENCE = "NO_QUALIFYING_EVIDENCE"
    NOT_EVALUATED = "NOT_EVALUATED"
    UNUSABLE_PERIOD_DATE = "UNUSABLE_PERIOD_DATE"
    REVISION_AMBIGUITY = "REVISION_AMBIGUITY"


@dataclass(frozen=True)
class InterimFreshnessProvenance:
    """S0b-7 repair (owner authorization 2026-10-09): the evidence anchor for
    one recorded `latest_unused_interim_period_end` disclosure.

    It records what the evaluation actually saw, not a complete replay of
    the repository. It is kept apart from valuation `evidence`,
    `assumptions` and solver diagnostics. `supporting_observation_ids` are
    every eligible observation visible at the selected period, whatever
    their values. Agreement between them is never established, and they
    are never counted as independent corroboration. `error_context` is the
    resolver's message, kept verbatim as text and never parsed."""

    outcome: InterimFreshnessOutcome
    reason: str
    derivation_rule: str
    derivation_rule_version: str
    supporting_observation_ids: tuple[str, ...] = ()
    affected_metric_ids: tuple[str, ...] = ()
    error_context: Optional[str] = None

    def __post_init__(self) -> None:
        if not isinstance(self.outcome, InterimFreshnessOutcome):
            raise ValueError(f"outcome must be an InterimFreshnessOutcome member, got {self.outcome!r}")
        for name in ("reason", "derivation_rule", "derivation_rule_version"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} must be a non-empty string")
        object.__setattr__(self, "supporting_observation_ids", tuple(self.supporting_observation_ids))
        object.__setattr__(self, "affected_metric_ids", tuple(self.affected_metric_ids))
        established = self.outcome is InterimFreshnessOutcome.ESTABLISHED
        if established != bool(self.supporting_observation_ids):
            raise ValueError("supporting_observation_ids are required for ESTABLISHED and forbidden otherwise")
        if len(set(self.supporting_observation_ids)) != len(self.supporting_observation_ids):
            raise ValueError("supporting_observation_ids must not repeat")
        needs_metric = self.outcome in (
            InterimFreshnessOutcome.UNUSABLE_PERIOD_DATE, InterimFreshnessOutcome.REVISION_AMBIGUITY,
        )
        if needs_metric != bool(self.affected_metric_ids):
            raise ValueError("affected_metric_ids are required for UNUSABLE_PERIOD_DATE / REVISION_AMBIGUITY only")
        if self.error_context is not None and self.outcome is not InterimFreshnessOutcome.REVISION_AMBIGUITY:
            raise ValueError("error_context is recorded only for REVISION_AMBIGUITY")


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

    # Generic valuation-date diagnostic metadata: how close the resolved
    # accounting period and market-price observation are to each other,
    # as an explicit, always-inspectable fact rather than something only
    # recoverable by parsing `evidence` observation-id strings. Deliberately
    # does not change `gap_status` or introduce a freshness cutoff/eligibility
    # rule -- GapStatus remains a pure computability signal; freshness is an
    # orthogonal diagnostic dimension a human, or a later, deliberately
    # designed eligibility rule, judges separately. Optional and defaulted
    # so no existing producer of ExpectationsGap is required to populate
    # them; the __post_init__ check below only enforces internal
    # consistency when a value is present.
    fundamentals_effective_at: Optional[dt.datetime] = None
    market_price_effective_at: Optional[dt.datetime] = None
    valuation_date_gap_days: Optional[int] = None

    # S0b-7 freshness disclosure (owner authorization, 2026-10-09: this one
    # optional field). The latest accounting period-end, strictly later than
    # `fundamentals_effective_at`, for which a reported quarter-only interim
    # figure was public under RESEARCH_AS_OF(`as_of_time`) -- a newer
    # reported period this evaluation's snapshot does not use. Metadata
    # only: never a valuation input, threshold or refusal. `None` means "not
    # established", never "no newer filing exists". See reverse_dcf.py's
    # `_latest_unused_interim_period_end` for the exact derivation, and
    # `interim_freshness_provenance` below for why and from which observations.
    latest_unused_interim_period_end: Optional[dt.datetime] = None

    # S0b-7 repair: the evidence anchor for the disclosure above. `None` means
    # provenance was not captured (a record made before this repair), never
    # back-filled from a fresh query.
    interim_freshness_provenance: Optional[InterimFreshnessProvenance] = None

    @property
    def market_price_age_days(self) -> Optional[int]:
        """S0b-7: the market price's age at the evaluation time, derived on
        demand from existing metadata and never persisted.

        Whole UTC calendar days from `market_price_effective_at` -- the
        price's trading date, stored as 00:00 UTC by the existing
        convention -- to `as_of_time`; a trading date on the evaluation's own
        UTC date has age 0. No market-close timestamp is assumed. Distinct
        from `valuation_date_gap_days`, which measures price date (or as-of
        time) against the fundamentals' period-end. `None` when no price
        date was recorded (a price override, a blocked evaluation or no
        resolved price) or when the recorded price date is later than
        `as_of_time`, which cannot establish an age."""
        if self.market_price_effective_at is None or self.market_price_effective_at > self.as_of_time:
            return None
        return (self.as_of_time - self.market_price_effective_at).days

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
        if self.latest_unused_interim_period_end is not None:
            require_timezone_aware("latest_unused_interim_period_end", self.latest_unused_interim_period_end)
            if self.fundamentals_effective_at is None:
                raise ValueError(
                    "latest_unused_interim_period_end must be None when fundamentals_effective_at is None -- "
                    "an unused interim period can only be later than an established snapshot period-end"
                )
            if self.latest_unused_interim_period_end <= self.fundamentals_effective_at:
                raise ValueError(
                    "latest_unused_interim_period_end must be strictly later than fundamentals_effective_at -- "
                    "a same-period or older interim period is not a newer unused period"
                )
            if self.latest_unused_interim_period_end > self.as_of_time:
                raise ValueError(
                    "latest_unused_interim_period_end must not be later than as_of_time -- a period that had "
                    "not ended by the evaluation time cannot have been reported by it"
                )
        provenance = self.interim_freshness_provenance
        if provenance is not None:
            if not isinstance(provenance, InterimFreshnessProvenance):
                raise ValueError(f"interim_freshness_provenance must be an InterimFreshnessProvenance, got {provenance!r}")
            established = provenance.outcome is InterimFreshnessOutcome.ESTABLISHED
            if established != (self.latest_unused_interim_period_end is not None):
                raise ValueError(
                    "latest_unused_interim_period_end must be set exactly when interim_freshness_provenance is "
                    "ESTABLISHED"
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
