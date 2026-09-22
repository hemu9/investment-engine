"""The Expectations Analyst's typed output contract, per
docs/ENGINE_SPEC.md §33.3. See expectations_analyst.py for the role
itself; this module is the schema only.

The whole point of this contract is that it can carry NO field an LLM
could use to restate, override, or invent a Phase 4 number. There is no
`implied_revenue_growth`, no `market_price`, no `sensitivity_ranges` field
here at all — `ExpectationsInterpretation` only ever REFERENCES its source
`ExpectationsGap` by id (per the kickoff instruction: "prefer references
to the immutable source object where possible; do not duplicate all
Phase 4 numeric fields unnecessarily"). The three fields that ARE copied
onto this object (`identifiability_status`, `model_applicability`,
`consensus_status`) are copied verbatim from the real, already-computed
`ExpectationsGap`/`IdentifiabilityAssessment` and re-verified by
`InMemoryExpectationsInterpretationRepository` against the real object at
storage time — exactly the same "copy but verify, never trust the LLM
with it" pattern `causal.py`'s `RepricingEvidenceRef` already established
for `EconomicInterpretabilityStatus`.

`treated_as_meaningful_market_expectation` is a computed property, not an
LLM-authored field: `True` only when `model_applicability is APPLICABLE`
and `identifiability_status` is `IDENTIFIED` or `PARTIALLY_IDENTIFIED`.
`MODEL_INAPPLICABLE`, `UNDERIDENTIFIED`, `NOT_ASSESSED` applicability, and
"nothing to assess at all" (`identifiability_status is None`, i.e. the
`ExpectationsGap` never solved) are all `False` — this is what makes
"do not silently assume applicability" and "MODEL_INAPPLICABLE must not
produce a normal market-expectation interpretation" structural rather
than a matter of prompt discipline.
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from investment_engine.expectations.expectations_gap import ExpectationsGapRepository
from investment_engine.expectations.identifiability import IdentifiabilityStatus, ModelApplicabilityStatus
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.repricing.enums import ValuationConsensusStatus
from investment_engine.research.causal import CausalAnalysisRepository
from investment_engine.research.claims import ResearchClaimRepository

_MEANINGFUL_IDENTIFIABILITY = frozenset({IdentifiabilityStatus.IDENTIFIED, IdentifiabilityStatus.PARTIALLY_IDENTIFIED})


@dataclass(frozen=True)
class ExpectationsInterpretation:
    """One Expectations Analyst interpretation of one `ExpectationsGap`.
    References its source by id rather than duplicating Phase 4's numeric
    fields (see module docstring). Always fully populated whether or not
    the underlying scalar turned out to be economically meaningful —
    `treated_as_meaningful_market_expectation is False` is a legitimate,
    auditable result, not an error path.
    """

    interpretation_id: str
    run_id: str
    methodology_version: str

    expectations_gap_id: str
    company_id: str
    security_id: Optional[str]

    interpretation_text: str

    # Copied verbatim from the real ExpectationsGap/IdentifiabilityAssessment
    # and re-verified against it at storage time — never LLM-authored.
    identifiability_status: Optional[IdentifiabilityStatus]
    model_applicability: Optional[ModelApplicabilityStatus]
    consensus_status: ValuationConsensusStatus

    business_evidence_claim_ids: tuple[str, ...]
    evidence_against_interpretation: tuple[str, ...]
    supporting_causal_edge_ids: tuple[str, ...]
    causal_analysis_id: Optional[str]

    unknowns: tuple[str, ...]
    falsifier: Optional[str]
    confidence: Optional[float]

    # A flag for further research, never a conclusion — see
    # __post_init__'s invariant tying this to
    # treated_as_meaningful_market_expectation.
    potential_mismatch_note: Optional[str]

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
        if not self.interpretation_text or not self.interpretation_text.strip():
            raise ValueError("interpretation_text must be a non-empty string")
        if self.identifiability_status is not None and not isinstance(self.identifiability_status, IdentifiabilityStatus):
            raise ValueError(f"identifiability_status must be None or an IdentifiabilityStatus member, got {self.identifiability_status!r}")
        if self.model_applicability is not None and not isinstance(self.model_applicability, ModelApplicabilityStatus):
            raise ValueError(f"model_applicability must be None or a ModelApplicabilityStatus member, got {self.model_applicability!r}")
        if not isinstance(self.consensus_status, ValuationConsensusStatus):
            raise ValueError(f"consensus_status must be a ValuationConsensusStatus member, got {self.consensus_status!r}")
        if self.confidence is not None:
            if (
                not isinstance(self.confidence, (int, float))
                or isinstance(self.confidence, bool)
                or not math.isfinite(self.confidence)
                or not (0.0 <= self.confidence <= 1.0)
            ):
                raise ValueError(f"confidence must be None or a finite number in [0, 1], got {self.confidence!r}")
        if self.supporting_causal_edge_ids and self.causal_analysis_id is None:
            raise ValueError("supporting_causal_edge_ids requires a causal_analysis_id to resolve them against")

        object.__setattr__(self, "business_evidence_claim_ids", tuple(self.business_evidence_claim_ids))
        object.__setattr__(self, "evidence_against_interpretation", tuple(self.evidence_against_interpretation))
        object.__setattr__(self, "supporting_causal_edge_ids", tuple(self.supporting_causal_edge_ids))
        object.__setattr__(self, "unknowns", tuple(self.unknowns))

        if self.potential_mismatch_note is not None:
            if not self.potential_mismatch_note.strip():
                raise ValueError("potential_mismatch_note must be a non-empty string when present")
            if not self.treated_as_meaningful_market_expectation:
                raise ValueError(
                    "potential_mismatch_note may only be set when the underlying scalar is treated as a "
                    "meaningful market expectation (identifiability IDENTIFIED/PARTIALLY_IDENTIFIED and "
                    "model_applicability APPLICABLE) — flagging a 'mismatch' against a scalar that is not "
                    "even meaningful would misrepresent what Phase 4 actually established"
                )
            # Round-2 correction: a "mismatch" is a comparison between the
            # valuation-implied scalar AND validated business-side
            # evidence — it takes two sides. A meaningful Phase 4 scalar
            # alone is only half of that; without at least one surviving
            # business_evidence_claim_id or supporting_causal_edge_id,
            # there is nothing validated on the business side to be
            # "mismatched" against.
            if not self.business_evidence_claim_ids and not self.supporting_causal_edge_ids:
                raise ValueError(
                    "potential_mismatch_note may only be set when at least one validated business-side "
                    "reference survives (business_evidence_claim_ids or supporting_causal_edge_ids) — a "
                    "mismatch compares the valuation-implied scalar against business evidence, not against "
                    "nothing"
                )

    @property
    def treated_as_meaningful_market_expectation(self) -> bool:
        return (
            self.model_applicability is ModelApplicabilityStatus.APPLICABLE
            and self.identifiability_status in _MEANINGFUL_IDENTIFIABILITY
        )


class ExpectationsInterpretationRepository(ABC):
    @abstractmethod
    def add(self, interpretation: ExpectationsInterpretation) -> None: ...

    @abstractmethod
    def get(self, interpretation_id: str) -> Optional[ExpectationsInterpretation]: ...

    @abstractmethod
    def for_security(self, security_id: str) -> tuple[ExpectationsInterpretation, ...]: ...


class InMemoryExpectationsInterpretationRepository(ExpectationsInterpretationRepository):
    """Validates every reference against the real objects it claims to
    describe — this is the actual enforcement boundary; `ExpectationsAnalyst`
    (expectations_analyst.py) is simply the path that always satisfies it.
    """

    def __init__(
        self,
        expectations_gaps: ExpectationsGapRepository,
        claims: ResearchClaimRepository,
        causal_analyses: CausalAnalysisRepository,
    ) -> None:
        self._gaps = expectations_gaps
        self._claims = claims
        self._causal_analyses = causal_analyses
        self._by_id: dict[str, ExpectationsInterpretation] = {}

    def add(self, interpretation: ExpectationsInterpretation) -> None:
        if interpretation.interpretation_id in self._by_id:
            raise ValueError(
                f"interpretation_id {interpretation.interpretation_id!r} already exists; interpretations are permanent"
            )
        self._validate(interpretation)
        self._by_id[interpretation.interpretation_id] = interpretation

    def _validate(self, interpretation: ExpectationsInterpretation) -> None:
        gap = self._gaps.get(interpretation.expectations_gap_id)
        if gap is None:
            raise ValueError(
                f"ExpectationsInterpretation {interpretation.interpretation_id!r} references "
                f"expectations_gap_id {interpretation.expectations_gap_id!r}, which does not exist"
            )
        # An ExpectationsGap from an unrelated company/security must never
        # be treated as this interpretation's own source merely because
        # the id exists — mirrors the identical CausalAnalysis-vs-gap
        # check below, one hop closer to the actual reference.
        if interpretation.company_id != gap.company_id:
            raise ValueError(
                f"ExpectationsInterpretation {interpretation.interpretation_id!r} has company_id "
                f"{interpretation.company_id!r}, which does not match its cited ExpectationsGap "
                f"{gap.expectations_gap_id!r}'s company_id {gap.company_id!r}"
            )
        if (
            interpretation.security_id is not None
            and gap.security_id is not None
            and interpretation.security_id != gap.security_id
        ):
            raise ValueError(
                f"ExpectationsInterpretation {interpretation.interpretation_id!r} has security_id "
                f"{interpretation.security_id!r}, which does not match its cited ExpectationsGap "
                f"{gap.expectations_gap_id!r}'s security_id {gap.security_id!r}"
            )
        real_identifiability_status = gap.identifiability.status if gap.identifiability is not None else None
        if interpretation.identifiability_status != real_identifiability_status:
            raise ValueError(
                f"ExpectationsInterpretation {interpretation.interpretation_id!r} claims "
                f"identifiability_status={interpretation.identifiability_status}, which does not match the real "
                f"ExpectationsGap {gap.expectations_gap_id!r}'s actual {real_identifiability_status}"
            )
        real_model_applicability = gap.identifiability.model_applicability if gap.identifiability is not None else None
        if interpretation.model_applicability != real_model_applicability:
            raise ValueError(
                f"ExpectationsInterpretation {interpretation.interpretation_id!r} claims "
                f"model_applicability={interpretation.model_applicability}, which does not match the real "
                f"ExpectationsGap {gap.expectations_gap_id!r}'s actual {real_model_applicability}"
            )
        if interpretation.consensus_status != gap.consensus_and_internal_status:
            raise ValueError(
                f"ExpectationsInterpretation {interpretation.interpretation_id!r} claims "
                f"consensus_status={interpretation.consensus_status}, which does not match the real "
                f"ExpectationsGap {gap.expectations_gap_id!r}'s actual {gap.consensus_and_internal_status}"
            )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=interpretation.as_of_time,
            dependent_recorded_at=interpretation.recorded_at,
            dependency_publicly_available_at=gap.as_of_time,
            dependency_recorded_at=gap.as_of_time,
            dependent_label=f"ExpectationsInterpretation {interpretation.interpretation_id!r}",
            dependency_label=f"its cited ExpectationsGap {gap.expectations_gap_id!r}",
        )

        for claim_id in (*interpretation.business_evidence_claim_ids, *interpretation.evidence_against_interpretation):
            claim = self._claims.get(claim_id)
            if claim is None:
                raise ValueError(
                    f"ExpectationsInterpretation {interpretation.interpretation_id!r} references claim_id "
                    f"{claim_id!r}, which does not exist"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=interpretation.as_of_time,
                dependent_recorded_at=interpretation.recorded_at,
                dependency_publicly_available_at=claim.publicly_available_at,
                dependency_recorded_at=claim.recorded_at,
                dependent_label=f"ExpectationsInterpretation {interpretation.interpretation_id!r}",
                dependency_label=f"its cited claim {claim_id!r}",
            )

        if interpretation.causal_analysis_id is not None:
            causal_analysis = self._causal_analyses.get(interpretation.causal_analysis_id)
            if causal_analysis is None:
                raise ValueError(
                    f"ExpectationsInterpretation {interpretation.interpretation_id!r} references "
                    f"causal_analysis_id {interpretation.causal_analysis_id!r}, which does not exist"
                )
            # Round-2 correction: a CausalAnalysis from an unrelated
            # company/security must never be treated as this
            # interpretation's context merely because the id exists — it
            # must actually be ABOUT the same company/security as the
            # ExpectationsGap being interpreted.
            if causal_analysis.company_id != gap.company_id:
                raise ValueError(
                    f"ExpectationsInterpretation {interpretation.interpretation_id!r} cites CausalAnalysis "
                    f"{causal_analysis.analysis_id!r} whose company_id {causal_analysis.company_id!r} does not "
                    f"match the ExpectationsGap's company_id {gap.company_id!r}"
                )
            if (
                causal_analysis.security_id is not None
                and gap.security_id is not None
                and causal_analysis.security_id != gap.security_id
            ):
                raise ValueError(
                    f"ExpectationsInterpretation {interpretation.interpretation_id!r} cites CausalAnalysis "
                    f"{causal_analysis.analysis_id!r} whose security_id {causal_analysis.security_id!r} does not "
                    f"match the ExpectationsGap's security_id {gap.security_id!r}"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=interpretation.as_of_time,
                dependent_recorded_at=interpretation.recorded_at,
                dependency_publicly_available_at=causal_analysis.as_of_time,
                dependency_recorded_at=causal_analysis.recorded_at,
                dependent_label=f"ExpectationsInterpretation {interpretation.interpretation_id!r}",
                dependency_label=f"its cited CausalAnalysis {causal_analysis.analysis_id!r}",
            )
            real_edge_ids = {edge.edge_id for cause in causal_analysis.possible_causes for edge in cause.edges}
            missing = set(interpretation.supporting_causal_edge_ids) - real_edge_ids
            if missing:
                raise ValueError(
                    f"ExpectationsInterpretation {interpretation.interpretation_id!r} references causal edge "
                    f"id(s) {sorted(missing)}, which do not exist in CausalAnalysis "
                    f"{interpretation.causal_analysis_id!r}"
                )

    def get(self, interpretation_id: str) -> Optional[ExpectationsInterpretation]:
        return self._by_id.get(interpretation_id)

    def for_security(self, security_id: str) -> tuple[ExpectationsInterpretation, ...]:
        return tuple(i for i in self._by_id.values() if i.security_id == security_id)
