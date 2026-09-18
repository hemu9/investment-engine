"""The Causal Analyst's typed output contract, per docs/ENGINE_SPEC.md
§26 (causal reasoning), §27 (CausalEdge schema), and §33.2. See
causal_analyst.py for the role itself (the LLM/deterministic pipeline
that produces these objects); this module is the schema only.

Reuses existing vocabulary rather than duplicating it:
  - `Direction` (INCREASE/DECREASE/UNCHANGED) — already defined for Phase
    2's `ChangeCandidate.direction`; a causal edge's direction is the same
    kind of fact (does the from_node's change move the to_node up or
    down), so it is imported, not redefined.
  - `EconomicInterpretabilityStatus` — Phase 3's `EventRepricing` already
    carries this; a causal edge that cites a repricing result copies it
    verbatim from the real object (see `RepricingEvidenceRef`), never
    re-derives or re-asserts it.

`relationship` and `horizon` remain free text: ENGINE_SPEC.md defines no
canonical vocabulary for either (unlike §18's `change_family` list),
matching the same "do not invent a closed enum without a spec basis"
precedent `ResearchClaim.claim_type` already established.

The critical epistemic rule this schema enforces STRUCTURALLY, not by
prompt wording: a `CausalEdge` may only claim `CLEAN_SUPPORTIVE_EVIDENCE`
from a repricing result when that result's OWN, already-computed
`economic_interpretability` is actually `CLEAN`. A `CONTAMINATED` or
`UNKNOWN` repricing result can only ever be attached as `CONTEXTUAL_ONLY`
— `RepricingEvidenceRef.__post_init__` refuses to construct any other
combination, so this cannot be bypassed by an LLM asserting otherwise (the
deterministic validator in causal_analyst.py additionally never trusts an
LLM-supplied `economic_interpretability`/`overlapping_event_reference_ids`
value at all — it always copies these from the real `EventRepricing`
object).
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.change_discovery.change_candidate import ChangeCandidate, ChangeCandidateRepository
from investment_engine.change_discovery.enums import Direction
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.repricing.enums import EconomicInterpretabilityStatus
from investment_engine.repricing.event_repricing import EventRepricing, EventRepricingRepository
from investment_engine.research.claims import ResearchClaimRepository


def event_association_mismatch_reason(
    event_repricing: EventRepricing,
    *,
    company_id: str,
    security_id: Optional[str],
    change_candidate: Optional[ChangeCandidate],
) -> Optional[str]:
    """Round-2 correction: a CLEAN `EventRepricing` must never become
    `CLEAN_SUPPORTIVE_EVIDENCE` merely because its own
    `economic_interpretability` happens to be CLEAN — it must actually
    correspond to the event this causal analysis is about. Returns `None`
    when association is confirmed; otherwise a human-readable reason it
    is not (used both by the analyst's own validation and, as defense in
    depth, by `InMemoryCausalAnalysisRepository`).

    Deliberately conservative: without a `ChangeCandidate` to correlate
    against (`EventRepricing.event_reference_id`/`event_time`), there is
    no independent "event identity" to confirm correspondence against —
    company/security matching alone is not treated as sufficient, since
    a company can have several distinct events. In that case association
    is reported as NOT established, not as confirmed by default.
    """
    if event_repricing.company_id != company_id:
        return (
            f"EventRepricing.company_id {event_repricing.company_id!r} does not match the analysis's "
            f"company_id {company_id!r}"
        )
    if (
        security_id is not None
        and event_repricing.security_id is not None
        and event_repricing.security_id != security_id
    ):
        return (
            f"EventRepricing.security_id {event_repricing.security_id!r} does not match the analysis's "
            f"security_id {security_id!r}"
        )
    if change_candidate is None:
        return "no ChangeCandidate was supplied to corroborate which specific event this repricing is about"
    if event_repricing.event_reference_id != change_candidate.candidate_id:
        return (
            f"EventRepricing.event_reference_id {event_repricing.event_reference_id!r} does not match "
            f"ChangeCandidate.candidate_id {change_candidate.candidate_id!r}"
        )
    if event_repricing.event_time != change_candidate.event_time:
        return (
            f"EventRepricing.event_time {event_repricing.event_time} does not match "
            f"ChangeCandidate.event_time {change_candidate.event_time}"
        )
    return None


class RepricingEvidenceRole(Enum):
    """How one `CausalEdge` is allowed to use a cited `EventRepricing`.

    CLEAN_SUPPORTIVE_EVIDENCE  The repricing may be treated as supportive
                                market-response evidence for this edge.
                                Only constructible when the underlying
                                EventRepricing.economic_interpretability
                                is actually CLEAN — never a claim this
                                schema lets an LLM assert on its own.
    CONTEXTUAL_ONLY             The repricing is preserved as context
                                (a price move happened; here is what is
                                and is not known about its cleanliness)
                                but explicitly does NOT support a causal
                                claim about this specific event. This is
                                the only role available for a
                                CONTAMINATED or UNKNOWN result — and
                                "UNKNOWN" here is a genuine epistemic
                                state, not a synonym for CONTAMINATED or
                                for CLEAN: the absence of known
                                contamination is not evidence of
                                cleanliness (docs/ENGINE_SPEC.md §3.3).
    """

    CLEAN_SUPPORTIVE_EVIDENCE = "CLEAN_SUPPORTIVE_EVIDENCE"
    CONTEXTUAL_ONLY = "CONTEXTUAL_ONLY"


@dataclass(frozen=True)
class RepricingEvidenceRef:
    """A `CausalEdge`'s reference to one `EventRepricing`. Every field
    here except `role` is copied VERBATIM from the real, already-computed
    `EventRepricing` object by the deterministic validator that
    constructs this — never accepted from an LLM's own assertion. This is
    what makes the CLEAN/CONTAMINATED/UNKNOWN distinction structural: the
    object simply cannot be built in an inconsistent state.
    """

    event_repricing_id: str
    economic_interpretability: EconomicInterpretabilityStatus
    overlapping_event_reference_ids: Optional[tuple[str, ...]]
    role: RepricingEvidenceRole

    def __post_init__(self) -> None:
        if not isinstance(self.economic_interpretability, EconomicInterpretabilityStatus):
            raise ValueError(
                f"economic_interpretability must be an EconomicInterpretabilityStatus member, got "
                f"{self.economic_interpretability!r}"
            )
        if not isinstance(self.role, RepricingEvidenceRole):
            raise ValueError(f"role must be a RepricingEvidenceRole member, got {self.role!r}")
        if (
            self.role is RepricingEvidenceRole.CLEAN_SUPPORTIVE_EVIDENCE
            and self.economic_interpretability is not EconomicInterpretabilityStatus.CLEAN
        ):
            raise ValueError(
                "RepricingEvidenceRole.CLEAN_SUPPORTIVE_EVIDENCE requires the underlying "
                f"EventRepricing.economic_interpretability to be CLEAN; got "
                f"{self.economic_interpretability.value} — use CONTEXTUAL_ONLY instead"
            )
        if self.overlapping_event_reference_ids is not None:
            object.__setattr__(self, "overlapping_event_reference_ids", tuple(self.overlapping_event_reference_ids))


@dataclass(frozen=True)
class CausalEdge:
    """One link in the §26 chain (OBSERVED CHANGE -> CAUSE -> PERSISTENCE
    -> OPERATING DRIVER -> FINANCIAL TRANSMISSION -> FUTURE STATE ->
    EXPECTATIONS GAP -> VALUATION). A `PossibleCause`'s `edges` tuple may
    stop at any point in that chain — a missing downstream link is
    represented by simply not having an edge for it, never by a
    placeholder edge with fabricated content.

    Round-2 correction: §26 states every causal link has evidence,
    counterevidence, confidence AND a falsifier — this is now enforced on
    EVERY edge (not only a preferred cause's edges), structurally, here.
    `evidence_ids` must be non-empty (an edge with zero supporting
    evidence is an unsupported hypothesis, not a validated link — see
    causal_analyst.py's "no valid edges survive" handling, which routes
    such a hypothesis into `CausalAnalysis.unknowns` instead of storing
    it). `confidence`/`falsification_condition` are no longer `Optional`
    — a `CausalEdge` simply cannot be constructed without them.
    `contradictory_evidence_ids` may legitimately be an empty tuple (no
    counterevidence was found) — that is distinct from the counterevidence
    question never having been asked at all, which is rejected before
    construction ever reaches this class (see
    causal_analyst.py's `_COUNTEREVIDENCE_NOT_SUPPLIED` sentinel) and
    therefore never appears here as an ambiguous `()`.
    """

    edge_id: str
    run_id: str
    methodology_version: str

    from_node: str
    to_node: str
    relationship: str
    direction: Optional[Direction]

    evidence_ids: tuple[str, ...]
    contradictory_evidence_ids: tuple[str, ...]

    confidence: float
    falsification_condition: str
    horizon: Optional[str] = None

    repricing_evidence: Optional[RepricingEvidenceRef] = None

    def __post_init__(self) -> None:
        for field_name in ("from_node", "to_node", "relationship"):
            value = getattr(self, field_name)
            if not value or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if self.direction is not None and not isinstance(self.direction, Direction):
            raise ValueError(f"direction must be None or a Direction member, got {self.direction!r}")
        if (
            not isinstance(self.confidence, (int, float))
            or isinstance(self.confidence, bool)
            or not math.isfinite(self.confidence)
            or not (0.0 <= self.confidence <= 1.0)
        ):
            raise ValueError(f"confidence must be a finite number in [0, 1], got {self.confidence!r}")
        if not self.falsification_condition or not self.falsification_condition.strip():
            raise ValueError("falsification_condition must be a non-empty string — every causal link needs a falsifier (§26)")
        object.__setattr__(self, "evidence_ids", tuple(self.evidence_ids))
        if not self.evidence_ids:
            raise ValueError(
                "evidence_ids must be non-empty — an edge with no supporting evidence is an unsupported "
                "hypothesis, not a validated causal link (§26)"
            )
        object.__setattr__(self, "contradictory_evidence_ids", tuple(self.contradictory_evidence_ids))


class ObservedChangeProvenance(Enum):
    """Round-2 correction: an LLM-described observed change and a
    Phase-2-established one are epistemically different things and must
    never be silently collapsed into one untyped string."""

    PHASE_2_CHANGE_CANDIDATE = "PHASE_2_CHANGE_CANDIDATE"
    LLM_DESCRIBED = "LLM_DESCRIBED"


@dataclass(frozen=True)
class ObservedChange:
    """What the Causal Analyst treats as "the observed change" for this
    analysis. When a `ChangeCandidate` is supplied, this is built
    DETERMINISTICALLY from it (see causal_analyst.py) — an LLM's own
    "observed_change" text is never used as the authoritative description
    in that case, and cannot replace or contradict what Phase 2 actually
    detected. When no `ChangeCandidate` is supplied, the LLM's own
    description is used, but `provenance` records that plainly so a
    reader never mistakes it for a Phase-2-verified fact.
    """

    description: str
    provenance: ObservedChangeProvenance
    change_candidate_id: Optional[str] = None
    change_family: Optional[str] = None
    metric_id: Optional[str] = None
    direction: Optional[Direction] = None
    magnitude: Optional[float] = None

    def __post_init__(self) -> None:
        if not self.description or not self.description.strip():
            raise ValueError("description must be a non-empty string")
        if not isinstance(self.provenance, ObservedChangeProvenance):
            raise ValueError(f"provenance must be an ObservedChangeProvenance member, got {self.provenance!r}")
        if self.provenance is ObservedChangeProvenance.PHASE_2_CHANGE_CANDIDATE and self.change_candidate_id is None:
            raise ValueError("PHASE_2_CHANGE_CANDIDATE provenance requires a change_candidate_id")
        if self.provenance is ObservedChangeProvenance.LLM_DESCRIBED and self.change_candidate_id is not None:
            raise ValueError("LLM_DESCRIBED provenance must not carry a change_candidate_id")
        if self.direction is not None and not isinstance(self.direction, Direction):
            raise ValueError(f"direction must be None or a Direction member, got {self.direction!r}")


@dataclass(frozen=True)
class PossibleCause:
    """One candidate explanation for the observed change, per §33.2's
    `possible_causes`. Never collapsed away merely because it isn't
    preferred — `CausalAnalysis.preferred_cause_id` selects at most one of
    these; the rest remain fully visible."""

    cause_id: str
    description: str
    edges: tuple[CausalEdge, ...]

    def __post_init__(self) -> None:
        if not self.description or not self.description.strip():
            raise ValueError("description must be a non-empty string")
        if not self.edges:
            raise ValueError("a PossibleCause must carry at least one CausalEdge")
        object.__setattr__(self, "edges", tuple(self.edges))

    @property
    def evidence_for(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(eid for edge in self.edges for eid in edge.evidence_ids))

    @property
    def evidence_against(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(eid for edge in self.edges for eid in edge.contradictory_evidence_ids))

    @property
    def falsification_conditions(self) -> tuple[str, ...]:
        return tuple(edge.falsification_condition for edge in self.edges if edge.falsification_condition)


@dataclass(frozen=True)
class CausalAnalysis:
    """The Causal Analyst's complete output for one observed change,
    per §33.2. Always fully populated whether or not a preferred
    explanation could be defended — `preferred_cause_id=None` ("UNKNOWN /
    unresolved") is a legitimate, auditable result, not an error path."""

    analysis_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]
    change_candidate_id: Optional[str]
    event_repricing_id: Optional[str]

    observed_change: ObservedChange
    possible_causes: tuple[PossibleCause, ...]
    preferred_cause_id: Optional[str]
    preferred_explanation_rationale: Optional[str]

    persistence: Optional[str]
    financial_consequences: Optional[str]
    unknowns: tuple[str, ...]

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
        if not isinstance(self.observed_change, ObservedChange):
            raise ValueError(f"observed_change must be an ObservedChange, got {type(self.observed_change).__name__}")
        if self.observed_change.provenance is ObservedChangeProvenance.PHASE_2_CHANGE_CANDIDATE:
            if self.observed_change.change_candidate_id != self.change_candidate_id:
                raise ValueError(
                    "observed_change.change_candidate_id must match this analysis's own change_candidate_id"
                )

        object.__setattr__(self, "possible_causes", tuple(self.possible_causes))
        object.__setattr__(self, "unknowns", tuple(self.unknowns))

        cause_ids = [c.cause_id for c in self.possible_causes]
        if len(set(cause_ids)) != len(cause_ids):
            raise ValueError(f"possible_causes must have unique cause_id values, got {cause_ids}")

        if self.preferred_cause_id is None:
            if self.preferred_explanation_rationale is not None:
                raise ValueError("preferred_explanation_rationale must be None unless preferred_cause_id is set")
            return

        preferred = next((c for c in self.possible_causes if c.cause_id == self.preferred_cause_id), None)
        if preferred is None:
            raise ValueError(
                f"preferred_cause_id {self.preferred_cause_id!r} does not reference any entry in possible_causes"
            )
        if not self.preferred_explanation_rationale or not self.preferred_explanation_rationale.strip():
            raise ValueError("a preferred_cause_id requires a non-empty preferred_explanation_rationale")
        # Round-2 correction: confidence/falsification_condition/non-empty
        # evidence_ids are now required on EVERY CausalEdge (see
        # CausalEdge.__post_init__), not only a preferred cause's — so a
        # preferred cause's edges satisfy this by construction. Preserved
        # here only as a documented, defense-in-depth restatement of "a
        # preferred cause must survive all normal edge validation."
        assert all(edge.confidence is not None and edge.falsification_condition for edge in preferred.edges)

    @property
    def evidence_for(self) -> tuple[str, ...]:
        preferred = self._preferred()
        return preferred.evidence_for if preferred is not None else ()

    @property
    def evidence_against(self) -> tuple[str, ...]:
        preferred = self._preferred()
        return preferred.evidence_against if preferred is not None else ()

    @property
    def falsifiers(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(fc for cause in self.possible_causes for fc in cause.falsification_conditions))

    def _preferred(self) -> Optional[PossibleCause]:
        if self.preferred_cause_id is None:
            return None
        return next(c for c in self.possible_causes if c.cause_id == self.preferred_cause_id)


class CausalAnalysisRepository(ABC):
    @abstractmethod
    def add(self, analysis: CausalAnalysis) -> None: ...

    @abstractmethod
    def get(self, analysis_id: str) -> Optional[CausalAnalysis]: ...

    @abstractmethod
    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[CausalAnalysis, ...]: ...


class InMemoryCausalAnalysisRepository(CausalAnalysisRepository):
    """Keyed by `analysis_id`: a permanent identity, no revision concept
    in this slice (mirrors `ResearchClaimRepository`'s own precedent —
    thesis-versioning is explicitly out of scope here). Validates every
    `evidence_ids`/`contradictory_evidence_ids` reference against a real
    `ResearchClaimRepository`, and every `event_repricing_id`/
    `repricing_evidence` reference against a real
    `EventRepricingRepository` — this is the actual enforcement boundary;
    `CausalAnalyst` (causal_analyst.py) is simply the normal path that
    always satisfies it.
    """

    def __init__(
        self,
        claims: ResearchClaimRepository,
        event_repricings: EventRepricingRepository,
        change_candidates: ChangeCandidateRepository,
    ) -> None:
        self._claims = claims
        self._event_repricings = event_repricings
        self._change_candidates = change_candidates
        self._by_id: dict[str, CausalAnalysis] = {}

    def add(self, analysis: CausalAnalysis) -> None:
        if analysis.analysis_id in self._by_id:
            raise ValueError(f"analysis_id {analysis.analysis_id!r} already exists; analyses are permanent")
        self._validate(analysis)
        self._by_id[analysis.analysis_id] = analysis

    def _validate(self, analysis: CausalAnalysis) -> None:
        if analysis.change_candidate_id is not None:
            candidate = self._change_candidates.get(analysis.change_candidate_id)
            if candidate is None:
                raise ValueError(
                    f"CausalAnalysis {analysis.analysis_id!r} references change_candidate_id "
                    f"{analysis.change_candidate_id!r}, which does not exist"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=analysis.as_of_time,
                dependent_recorded_at=analysis.recorded_at,
                dependency_publicly_available_at=candidate.evaluation_as_of,
                dependency_recorded_at=candidate.evaluation_as_of,
                dependent_label=f"CausalAnalysis {analysis.analysis_id!r}",
                dependency_label=f"its cited change_candidate {analysis.change_candidate_id!r}",
            )
        for cause in analysis.possible_causes:
            for edge in cause.edges:
                for claim_id in (*edge.evidence_ids, *edge.contradictory_evidence_ids):
                    claim = self._claims.get(claim_id)
                    if claim is None:
                        raise ValueError(
                            f"CausalAnalysis {analysis.analysis_id!r} references claim_id {claim_id!r}, "
                            "which does not exist"
                        )
                    require_dependent_not_before_dependency(
                        dependent_publicly_available_at=analysis.as_of_time,
                        dependent_recorded_at=analysis.recorded_at,
                        dependency_publicly_available_at=claim.publicly_available_at,
                        dependency_recorded_at=claim.recorded_at,
                        dependent_label=f"CausalAnalysis {analysis.analysis_id!r}",
                        dependency_label=f"its cited claim {claim_id!r}",
                    )
                if edge.repricing_evidence is not None:
                    self._validate_repricing_reference(analysis, edge.repricing_evidence)

    def _validate_repricing_reference(self, analysis: CausalAnalysis, ref: RepricingEvidenceRef) -> None:
        event_repricing = self._event_repricings.get(ref.event_repricing_id)
        if event_repricing is None:
            raise ValueError(
                f"CausalAnalysis {analysis.analysis_id!r} references event_repricing_id "
                f"{ref.event_repricing_id!r}, which does not exist"
            )
        if event_repricing.economic_interpretability != ref.economic_interpretability:
            raise ValueError(
                f"CausalAnalysis {analysis.analysis_id!r}'s repricing_evidence claims "
                f"economic_interpretability={ref.economic_interpretability.value}, which does not match the "
                f"real EventRepricing {ref.event_repricing_id!r}'s actual "
                f"{event_repricing.economic_interpretability.value}"
            )
        if ref.role is RepricingEvidenceRole.CLEAN_SUPPORTIVE_EVIDENCE:
            change_candidate = (
                self._change_candidates.get(analysis.change_candidate_id)
                if analysis.change_candidate_id is not None
                else None
            )
            mismatch = event_association_mismatch_reason(
                event_repricing, company_id=analysis.company_id, security_id=analysis.security_id,
                change_candidate=change_candidate,
            )
            if mismatch is not None:
                raise ValueError(
                    f"CausalAnalysis {analysis.analysis_id!r}'s repricing_evidence claims "
                    f"CLEAN_SUPPORTIVE_EVIDENCE from {ref.event_repricing_id!r}, but event association with the "
                    f"analysis target is not confirmed: {mismatch}"
                )
        require_dependent_not_before_dependency(
            dependent_publicly_available_at=analysis.as_of_time,
            dependent_recorded_at=analysis.recorded_at,
            dependency_publicly_available_at=event_repricing.evaluation_as_of,
            dependency_recorded_at=event_repricing.evaluation_as_of,
            dependent_label=f"CausalAnalysis {analysis.analysis_id!r}",
            dependency_label=f"its cited repricing {ref.event_repricing_id!r}",
        )

    def get(self, analysis_id: str) -> Optional[CausalAnalysis]:
        return self._by_id.get(analysis_id)

    def research_as_of(self, company_id: str, as_of: dt.datetime) -> tuple[CausalAnalysis, ...]:
        return tuple(
            a for a in self._by_id.values() if a.company_id == company_id and a.as_of_time <= as_of
        )
