"""The Survival / Reality Assessor's typed output contract, per
docs/ENGINE_SPEC.md §35.1. See survival_analyst.py for the role itself;
this module is the schema plus the deterministic arithmetic that role
must use rather than trusting an LLM with it.

The central question (§35.1): can the company plausibly survive long
enough for the thesis to resolve? This is a gate on REALITY, not a
valuation or a recommendation:

  - `SurvivalStatus.FAIL` prevents a later VALIDATED_ASYMMETRY
    classification (see `SurvivalAssessment.blocks_validated_asymmetry_classification`
    below) — but it does not instruct a human to sell, and nothing in
    this module or survival_analyst.py emits a trade/recommendation
    field at all.
  - `SurvivalStatus.UNKNOWN` stays UNKNOWN — there is no default
    "assume PASS when unsure" anywhere in this module.
  - Strong upside or strong external validation (a `ValidatorRelationship`
    from the previous Phase 5 slice) never overrides a genuine survival
    FAIL: nothing in this module aggregates or upgrades `survival_status`
    based on referenced validator relationships. The semantic function
    decides the status from the evidence; deterministic code only ever
    *validates* that decision's shape, never revises it upward or
    downward.
  - An established, profitable company may PASS without any
    venture-style validation evidence at all — `SurvivalAssessment`
    imposes no requirement that `referenced_validator_relationship_ids`
    be non-empty.

Preserve dimension-level evidence, never an opaque aggregate score:
`SurvivalAssessment.dimensions` must cover every `SurvivalDimension`
exactly once (§35.1's eleven named dimensions), each with its own
`ConcernLevel`, rationale, and evidence/counterevidence — there is no
single numeric "survival score" field anywhere on this object.

Deterministic vs. semantic split: `cash_runway_months`, `is_self_funding`,
`near_term_debt_maturities`, and `runway_vs_catalyst_status` are computed
here, by plain arithmetic, from an explicit `SurvivalFinancialFacts`
input — never authored by an LLM. survival_analyst.py's raw-output
allowlist has no field for any of them; there is no code path by which
semantic-function output can alter a number this module already computed
deterministically. When the required facts are missing, the deterministic
functions return `None`/`UNKNOWN` rather than fabricating an estimate.
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import (
    require_dependent_not_before_dependency,
    require_timezone_aware,
)
from investment_engine.research.claims import ResearchClaimRepository
from investment_engine.research.validation import ValidatorRelationshipRepository


class SurvivalStatus(Enum):
    """The one required top-level output (§35.1). Never derived by a
    formula/weighted score anywhere in this codebase — it is exactly what
    the semantic function concluded, subject only to the shape checks in
    survival_analyst.py (a recognized member, present, with a rationale
    unless UNKNOWN)."""

    PASS = "PASS"
    WATCH = "WATCH"
    FAIL = "FAIL"
    UNKNOWN = "UNKNOWN"


class SurvivalDimension(Enum):
    """§35.1's eleven required minimum dimensions. Preserved separately —
    never collapsed into one opaque score. Every `SurvivalAssessment` must
    carry exactly one `DimensionAssessment` per member of this enum."""

    CASH_RUNWAY = "CASH_RUNWAY"
    FREE_CASH_FLOW_OR_BURN = "FREE_CASH_FLOW_OR_BURN"
    NEAR_TERM_FINANCING_NEED = "NEAR_TERM_FINANCING_NEED"
    DEBT_MATURITIES = "DEBT_MATURITIES"
    INTEREST_BURDEN = "INTEREST_BURDEN"
    DILUTION_OVERHANG = "DILUTION_OVERHANG"
    GOING_CONCERN_FLAGS = "GOING_CONCERN_FLAGS"
    ACCOUNTING_OR_RESTATEMENT_FLAGS = "ACCOUNTING_OR_RESTATEMENT_FLAGS"
    RELATED_PARTY_OR_GOVERNANCE_FLAGS = "RELATED_PARTY_OR_GOVERNANCE_FLAGS"
    ABILITY_TO_FUND_REQUIRED_CAPEX = "ABILITY_TO_FUND_REQUIRED_CAPEX"
    ABILITY_TO_REACH_NEXT_MAJOR_CATALYST = "ABILITY_TO_REACH_NEXT_MAJOR_CATALYST"


class ConcernLevel(Enum):
    """A deliberately coarse per-dimension qualitative level, mirroring
    `validation.py`'s `AssessmentLevel` shape but kept as its own type: a
    survival dimension is being rated for how much of a *concern* it is
    (HIGH = high risk), which is a different semantic axis than
    `AssessmentLevel`'s "how credible/how deep" — reusing that type would
    conflate "highly credible" with "highly concerning". `UNKNOWN` is the
    honest default; never silently defaulted to LOW."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    UNKNOWN = "UNKNOWN"


class RunwayVsCatalystStatus(Enum):
    """A purely deterministic comparison of two independently-tracked
    facts (`cash_runway_months` vs. a caller-supplied
    `catalyst_horizon_months`) — never itself an LLM output. `UNKNOWN`
    whenever either side of the comparison is unavailable; the comparison
    is never fabricated from one missing side."""

    SUFFICIENT = "SUFFICIENT"
    INSUFFICIENT = "INSUFFICIENT"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class DebtMaturity:
    """One typed debt-maturity fact — preserved as a fact, not folded into
    free text, per the kickoff's "if explicit debt-maturity dates and
    balances exist, preserve them as typed facts" instruction."""

    amount: float
    due_date: dt.date
    description: Optional[str] = None

    def __post_init__(self) -> None:
        if not isinstance(self.amount, (int, float)) or isinstance(self.amount, bool) or not math.isfinite(self.amount) or self.amount <= 0:
            raise ValueError(f"amount must be a finite positive number, got {self.amount!r}")
        if not isinstance(self.due_date, dt.date):
            raise ValueError(f"due_date must be a date, got {self.due_date!r}")


@dataclass(frozen=True)
class SurvivalFinancialFacts:
    """The explicit, caller-supplied typed financial facts this role uses
    for deterministic arithmetic. Every field is optional and independent
    — a caller with only some of these facts supplies only those, and the
    deterministic functions below honestly return `None`/`UNKNOWN` for
    whatever cannot be computed, rather than inventing an estimate for a
    missing one. This is deliberately NOT a full financial model (per the
    kickoff's explicit "do not build a full financial model merely to
    satisfy this slice") — just enough typed structure for cash-runway and
    near-term-maturity arithmetic to be genuine arithmetic rather than LLM
    guesswork.
    """

    facts_as_of: dt.date
    cash_and_equivalents: Optional[float] = None
    monthly_free_cash_flow: Optional[float] = None
    debt_maturities: tuple[DebtMaturity, ...] = ()
    catalyst_horizon_months: Optional[float] = None

    def __post_init__(self) -> None:
        if not isinstance(self.facts_as_of, dt.date):
            raise ValueError(f"facts_as_of must be a date, got {self.facts_as_of!r}")
        if self.cash_and_equivalents is not None:
            if not isinstance(self.cash_and_equivalents, (int, float)) or isinstance(self.cash_and_equivalents, bool) or not math.isfinite(self.cash_and_equivalents) or self.cash_and_equivalents < 0:
                raise ValueError(f"cash_and_equivalents must be None or a finite non-negative number, got {self.cash_and_equivalents!r}")
        if self.monthly_free_cash_flow is not None:
            if not isinstance(self.monthly_free_cash_flow, (int, float)) or isinstance(self.monthly_free_cash_flow, bool) or not math.isfinite(self.monthly_free_cash_flow):
                raise ValueError(f"monthly_free_cash_flow must be None or a finite number, got {self.monthly_free_cash_flow!r}")
        if self.catalyst_horizon_months is not None:
            if not isinstance(self.catalyst_horizon_months, (int, float)) or isinstance(self.catalyst_horizon_months, bool) or not math.isfinite(self.catalyst_horizon_months) or self.catalyst_horizon_months <= 0:
                raise ValueError(f"catalyst_horizon_months must be None or a finite positive number, got {self.catalyst_horizon_months!r}")
        object.__setattr__(self, "debt_maturities", tuple(self.debt_maturities))


def compute_cash_runway_months(facts: Optional[SurvivalFinancialFacts]) -> Optional[float]:
    """Deterministic arithmetic, never LLM arithmetic (kickoff's explicit
    instruction). `None` — not a fabricated number — whenever the two
    required facts (cash, burn) are not both known, or whenever monthly
    free cash flow is non-negative (the company is not burning cash, so a
    "runway" in the burn-down sense does not apply; see
    `is_self_funding`)."""
    if facts is None or facts.cash_and_equivalents is None or facts.monthly_free_cash_flow is None:
        return None
    if facts.monthly_free_cash_flow >= 0:
        return None
    return facts.cash_and_equivalents / abs(facts.monthly_free_cash_flow)


def is_self_funding(facts: Optional[SurvivalFinancialFacts]) -> Optional[bool]:
    """`None` (UNKNOWN) when free cash flow is not known — never
    defaulted to `False` merely because the number is absent."""
    if facts is None or facts.monthly_free_cash_flow is None:
        return None
    return facts.monthly_free_cash_flow >= 0


def compute_near_term_debt_maturities(
    facts: Optional[SurvivalFinancialFacts], *, as_of: dt.date, horizon_days: int = 365,
) -> tuple[DebtMaturity, ...]:
    """Deterministic filter over typed facts — never an LLM's summary of
    which maturities are "near-term". `horizon_days` is an explicit,
    fixed, caller-visible parameter (not a hidden methodology weight)."""
    if facts is None:
        return ()
    cutoff = as_of + dt.timedelta(days=horizon_days)
    return tuple(maturity for maturity in facts.debt_maturities if as_of <= maturity.due_date <= cutoff)


def compute_runway_vs_catalyst(
    cash_runway_months: Optional[float], catalyst_horizon_months: Optional[float],
) -> RunwayVsCatalystStatus:
    """`UNKNOWN` whenever either side is unavailable — the comparison the
    kickoff calls out ("if catalyst timing itself is not established, do
    not manufacture it... represent inability to assess the comparison
    honestly") is never silently resolved from one known side alone."""
    if cash_runway_months is None or catalyst_horizon_months is None:
        return RunwayVsCatalystStatus.UNKNOWN
    return (
        RunwayVsCatalystStatus.SUFFICIENT
        if cash_runway_months >= catalyst_horizon_months
        else RunwayVsCatalystStatus.INSUFFICIENT
    )


@dataclass(frozen=True)
class DimensionAssessment:
    """One §35.1 dimension's semantic assessment. `rationale` is required
    non-empty whenever `concern_level` is `HIGH` — the same "show your
    work" rule `validation.py`'s `ValidatorRelationship` established for a
    HIGH `economic_exposure` rating, applied here to a HIGH concern
    rating: a high-concern conclusion can never rest on unstated
    reasoning."""

    dimension: SurvivalDimension
    concern_level: ConcernLevel
    rationale: Optional[str]
    supporting_evidence_claim_ids: tuple[str, ...]
    counterevidence_claim_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.dimension, SurvivalDimension):
            raise ValueError(f"dimension must be a SurvivalDimension member, got {self.dimension!r}")
        if not isinstance(self.concern_level, ConcernLevel):
            raise ValueError(f"concern_level must be a ConcernLevel member, got {self.concern_level!r}")
        object.__setattr__(self, "supporting_evidence_claim_ids", tuple(self.supporting_evidence_claim_ids))
        object.__setattr__(self, "counterevidence_claim_ids", tuple(self.counterevidence_claim_ids))
        if self.concern_level is ConcernLevel.HIGH and (not self.rationale or not self.rationale.strip()):
            raise ValueError(
                f"rationale must be a non-empty string when concern_level is HIGH for dimension "
                f"{self.dimension.value} — a high-concern conclusion can never rest on unstated reasoning"
            )


@dataclass(frozen=True)
class SurvivalAssessment:
    """One §35.1 point-in-time survival/reality assessment. Always fully
    populated across every dimension — there is no "skip a dimension
    because it wasn't relevant" escape hatch; a genuinely inapplicable or
    unassessed dimension is represented as `ConcernLevel.UNKNOWN` with an
    empty evidence trail, never omitted, so the assessment's completeness
    is always structurally verifiable.
    """

    assessment_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    survival_status: SurvivalStatus
    status_rationale: Optional[str]

    dimensions: tuple[DimensionAssessment, ...]

    # Deterministic-only fields (see module docstring) — never populated
    # from raw semantic-function output.
    financial_facts: Optional[SurvivalFinancialFacts]
    cash_runway_months: Optional[float]
    is_self_funding: Optional[bool]
    near_term_debt_maturities: tuple[DebtMaturity, ...]
    runway_vs_catalyst_status: RunwayVsCatalystStatus

    # External Validation context: relationships the semantic function
    # found relevant among those explicitly supplied. Referencing one
    # never implies, by itself, any particular survival_status — §35.1:
    # strong validation must never override a genuine FAIL, and nothing
    # here aggregates these into the status.
    referenced_validator_relationship_ids: tuple[str, ...]

    unknowns: tuple[str, ...]
    falsifier: Optional[str]
    confidence: Optional[float]

    as_of_time: dt.datetime
    detected_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

    model_name: Optional[str] = None
    model_version: Optional[str] = None
    prompt_version: Optional[str] = None
    input_hash: Optional[str] = None
    latency_ms: Optional[float] = None
    token_usage: Optional[int] = None
    cost: Optional[float] = None

    def __post_init__(self) -> None:
        require_timezone_aware("as_of_time", self.as_of_time)
        require_timezone_aware("detected_at", self.detected_at)
        require_timezone_aware("ingested_at", self.ingested_at)
        require_timezone_aware("recorded_at", self.recorded_at)
        if not isinstance(self.survival_status, SurvivalStatus):
            raise ValueError(f"survival_status must be a SurvivalStatus member, got {self.survival_status!r}")
        if self.survival_status is not SurvivalStatus.UNKNOWN and (not self.status_rationale or not self.status_rationale.strip()):
            raise ValueError(
                "status_rationale must be a non-empty string whenever survival_status is not UNKNOWN — a "
                "PASS/WATCH/FAIL conclusion can never rest on unstated reasoning"
            )
        object.__setattr__(self, "dimensions", tuple(self.dimensions))
        seen = [d.dimension for d in self.dimensions]
        if len(seen) != len(SurvivalDimension) or set(seen) != set(SurvivalDimension):
            raise ValueError(
                "dimensions must cover every SurvivalDimension exactly once — got "
                f"{sorted(d.value for d in seen)}, expected {sorted(d.value for d in SurvivalDimension)}"
            )
        if not isinstance(self.runway_vs_catalyst_status, RunwayVsCatalystStatus):
            raise ValueError(f"runway_vs_catalyst_status must be a RunwayVsCatalystStatus member, got {self.runway_vs_catalyst_status!r}")
        object.__setattr__(self, "near_term_debt_maturities", tuple(self.near_term_debt_maturities))
        object.__setattr__(self, "referenced_validator_relationship_ids", tuple(self.referenced_validator_relationship_ids))
        object.__setattr__(self, "unknowns", tuple(self.unknowns))
        if self.confidence is not None:
            if (
                not isinstance(self.confidence, (int, float))
                or isinstance(self.confidence, bool)
                or not math.isfinite(self.confidence)
                or not (0.0 <= self.confidence <= 1.0)
            ):
                raise ValueError(f"confidence must be None or a finite number in [0, 1], got {self.confidence!r}")

    def dimension(self, dimension: SurvivalDimension) -> DimensionAssessment:
        """Convenience lookup — completeness is already guaranteed by
        `__post_init__`, so this never raises for a real `SurvivalDimension`
        member."""
        for entry in self.dimensions:
            if entry.dimension is dimension:
                return entry
        raise KeyError(dimension)  # pragma: no cover — unreachable given __post_init__'s completeness check

    @property
    def blocks_validated_asymmetry_classification(self) -> bool:
        """§35.1: "FAIL prevents later VALIDATED_ASYMMETRY classification."
        A structural fact this object exposes for a future Research
        Synthesizer to consume — this module performs no classification
        itself."""
        return self.survival_status is SurvivalStatus.FAIL


class SurvivalAssessmentRepository(ABC):
    @abstractmethod
    def add(self, assessment: SurvivalAssessment) -> None: ...

    @abstractmethod
    def get(self, assessment_id: str) -> Optional[SurvivalAssessment]: ...

    @abstractmethod
    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[SurvivalAssessment, ...]: ...


class InMemorySurvivalAssessmentRepository(SurvivalAssessmentRepository):
    """Keyed by `assessment_id`: a permanent identity, no revision concept
    — a later assessment (whatever its `survival_status`) is always a NEW
    record, exactly like `CausalAnalysis`/`ExpectationsInterpretation`
    (a derived analysis object is never restated in place; a correction is
    a new record with its own later `as_of_time`). This is what makes "a
    stored FAIL cannot be overwritten" and "later financing/bankruptcy/
    restatement does not retroactively change an earlier assessment"
    automatic: nothing ever mutates an existing record, and
    `research_as_of` filters directly on each record's own `as_of_time`,
    never exposing one whose `as_of_time` is after the query's `as_of`."""

    def __init__(self, claims: ResearchClaimRepository, validator_relationships: ValidatorRelationshipRepository) -> None:
        self._claims = claims
        self._validator_relationships = validator_relationships
        self._by_id: dict[str, SurvivalAssessment] = {}

    def add(self, assessment: SurvivalAssessment) -> None:
        if assessment.assessment_id in self._by_id:
            raise ValueError(f"assessment_id {assessment.assessment_id!r} already exists; assessments are permanent")

        claim_ids = {
            claim_id
            for dimension in assessment.dimensions
            for claim_id in (*dimension.supporting_evidence_claim_ids, *dimension.counterevidence_claim_ids)
        }
        for claim_id in claim_ids:
            claim = self._claims.get(claim_id)
            if claim is None:
                raise ValueError(f"SurvivalAssessment {assessment.assessment_id!r} references claim_id {claim_id!r}, which does not exist")
            if claim.company_id is not None and claim.company_id != assessment.company_id:
                raise ValueError(
                    f"SurvivalAssessment {assessment.assessment_id!r} (company {assessment.company_id!r}) references "
                    f"claim {claim_id!r} belonging to company {claim.company_id!r} — a claim from an unrelated "
                    "company can never become survival/reality evidence"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=assessment.as_of_time,
                dependent_recorded_at=assessment.recorded_at,
                dependency_publicly_available_at=claim.publicly_available_at,
                dependency_recorded_at=claim.recorded_at,
                dependent_label=f"SurvivalAssessment {assessment.assessment_id!r}",
                dependency_label=f"its cited claim {claim_id!r}",
            )

        for relationship_id in assessment.referenced_validator_relationship_ids:
            relationship = self._validator_relationships.get(relationship_id)
            if relationship is None:
                raise ValueError(
                    f"SurvivalAssessment {assessment.assessment_id!r} references validator relationship "
                    f"{relationship_id!r}, which does not exist"
                )
            if relationship.company_id != assessment.company_id:
                raise ValueError(
                    f"SurvivalAssessment {assessment.assessment_id!r} (company {assessment.company_id!r}) references "
                    f"validator relationship {relationship_id!r} belonging to company {relationship.company_id!r} — "
                    "a relationship from an unrelated company can never become survival/reality context"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=assessment.as_of_time,
                dependent_recorded_at=assessment.recorded_at,
                dependency_publicly_available_at=relationship.publicly_available_at,
                dependency_recorded_at=relationship.recorded_at,
                dependent_label=f"SurvivalAssessment {assessment.assessment_id!r}",
                dependency_label=f"its referenced validator relationship {relationship_id!r}",
            )

        self._by_id[assessment.assessment_id] = assessment

    def get(self, assessment_id: str) -> Optional[SurvivalAssessment]:
        return self._by_id.get(assessment_id)

    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[SurvivalAssessment, ...]:
        return tuple(
            a for a in self._by_id.values() if a.company_id == company_id and a.as_of_time <= as_of
        )
