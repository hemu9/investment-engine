"""AlternativeHypothesis: a plausible way the market's inferred consensus
(per `research.expectations.ExpectationsInterpretation`) could be wrong,
per the Expectations Map kickoff instruction.

Deliberately broader in scope than `research.adversarial.AdversarialChallenge`
(§33.4's own docstring: "this role does NOT write a generic bear case...
it attacks SPECIFIC reasoning links"). `AdversarialChallenge` always
targets one `target_causal_analysis_id`/`target_edge_id` pair; an
`AlternativeHypothesis` is company-level and does not require an existing
`CausalAnalysis` edge to attach to at all -- a genuinely NEW gap in the
existing Phase 5 pipeline, not a duplicate of it. Where a hypothesis DOES
arise from a specific causal reasoning link, `AdversarialChallenge`
remains the right tool; the two are complementary, not competing (an
`AlternativeHypothesis` may optionally reference a supporting
`AdversarialChallenge` — see `supporting_adversarial_challenge_ids`).

Same established conventions as every other Phase 5 object:
  - references prior-role context (ResearchClaim, ExpectationsInterpretation,
    AdversarialChallenge) BY ID ONLY, never duplicating their fields;
  - `change_candidate_id`-style correlation (`source_change_candidate_id`)
    is an OPAQUE, caller-supplied, unvalidated string, exactly matching
    `ResearchClaim.change_candidate_id`'s own established precedent
    (research/claims.py) -- this module stays decoupled from
    `change_discovery`;
  - evidence-backed vs. hypothetical is enforced structurally
    (`status` transitions require real evidence, never prose alone);
  - never a single synthetic score -- `valuation_consequence_if_true` is
    free text precisely so "currently unquantifiable" remains a legitimate,
    honest answer rather than a forced number (kickoff: "avoid false
    precision").
"""

from __future__ import annotations

import datetime as dt
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research.adversarial import AdversarialChallengeRepository, context_association_mismatch_reason
from investment_engine.research.claims import ResearchClaimRepository
from investment_engine.research.expectations import ExpectationsInterpretationRepository

__all__ = [
    "AlternativeHypothesisStatus",
    "AlternativeHypothesis",
    "AlternativeHypothesisRepository",
    "InMemoryAlternativeHypothesisRepository",
]


class AlternativeHypothesisStatus(Enum):
    """A hypothesis's own lifecycle, tracked structurally rather than left
    implicit in prose. `OPEN` is the only status a hypothesis may be
    created with (enforced in `__post_init__`) -- a hypothesis earns its
    way to SUPPORTED/WEAKENED/CONFIRMED/FALSIFIED only via a NEW,
    superseding `AlternativeHypothesis` record carrying more evidence
    (matching this codebase's "decide-once, never-mutate" convention:
    there is no in-place status field anywhere in this system)."""

    OPEN = "OPEN"
    SUPPORTED = "SUPPORTED"
    WEAKENED = "WEAKENED"
    CONFIRMED = "CONFIRMED"
    FALSIFIED = "FALSIFIED"


@dataclass(frozen=True)
class AlternativeHypothesis:
    """One plausible alternative to the market's inferred consensus view,
    always fully populated (an unresolved OPEN hypothesis with thin
    evidence is a legitimate, auditable result, not a draft state).

    `statement` is the hypothesis itself (the alternative interpretation).
    `mechanism` is HOW it would operate economically. `challenged_consensus_assumption`
    names, specifically, what the inferred market view (see
    `expectations_interpretation_id`) assumes that this hypothesis
    disputes -- mirrors `AdversarialChallenge.challenged_assumption`'s own
    "make the assumption explicit, never implicit" discipline, one level
    up (company-level instead of edge-level).

    `required_assumptions`: what must ALSO be true for this hypothesis to
    matter economically (the kickoff's explicit adversarial requirement
    #3) -- a hypothesis can be directionally correct and still not matter
    if its own preconditions do not hold.

    `expected_observable_consequences` / `falsifiers` are deliberately
    separate: the former is what SHOULD start changing if the hypothesis
    is true (confirming, not yet confirmed); the latter is what would
    substantially WEAKEN or REJECT it. Both are free text, plural, and
    optional-but-encouraged -- never invented from nothing (an OPEN
    hypothesis may have zero of either if that thinking has not been done
    yet; that gap belongs in the record, not hidden by a fabricated
    placeholder).

    `reflected_in_price` is explicitly `Optional[bool]`: `None` means
    "not yet assessed," never a silent `False`. This is the kickoff's
    adversarial requirement #5 ("is the thesis already reflected in
    price") made a real, inspectable field instead of left to prose.
    """

    hypothesis_id: str
    run_id: str
    methodology_version: str

    company_id: str
    security_id: Optional[str]

    statement: str
    mechanism: str
    challenged_consensus_assumption: str

    # References only, never recomputed/duplicated -- every one of these
    # is independently verified against the real object it names by
    # `InMemoryAlternativeHypothesisRepository` at storage time.
    expectations_interpretation_id: Optional[str]
    supporting_evidence_claim_ids: tuple[str, ...]
    contradicting_evidence_claim_ids: tuple[str, ...]
    supporting_adversarial_challenge_ids: tuple[str, ...]

    # Opaque, unvalidated correlation string, exactly matching
    # ResearchClaim.change_candidate_id's own precedent -- this module
    # never imports change_discovery.
    source_change_candidate_id: Optional[str]

    required_assumptions: tuple[str, ...]
    expected_observable_consequences: tuple[str, ...]
    falsifiers: tuple[str, ...]
    catalysts_and_timing: Optional[str]

    # Free text, deliberately never a synthetic score -- "currently
    # unquantifiable" is a legitimate value, not a gap to be papered over.
    valuation_consequence_if_true: str
    reflected_in_price: Optional[bool]

    status: AlternativeHypothesisStatus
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

        for field_name, value in (
            ("statement", self.statement),
            ("mechanism", self.mechanism),
            ("challenged_consensus_assumption", self.challenged_consensus_assumption),
            ("valuation_consequence_if_true", self.valuation_consequence_if_true),
        ):
            if not value or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")

        if not isinstance(self.status, AlternativeHypothesisStatus):
            raise ValueError(f"status must be an AlternativeHypothesisStatus member, got {self.status!r}")

        object.__setattr__(self, "supporting_evidence_claim_ids", tuple(self.supporting_evidence_claim_ids))
        object.__setattr__(self, "contradicting_evidence_claim_ids", tuple(self.contradicting_evidence_claim_ids))
        object.__setattr__(self, "supporting_adversarial_challenge_ids", tuple(self.supporting_adversarial_challenge_ids))
        object.__setattr__(self, "required_assumptions", tuple(self.required_assumptions))
        object.__setattr__(self, "expected_observable_consequences", tuple(self.expected_observable_consequences))
        object.__setattr__(self, "falsifiers", tuple(self.falsifiers))

        if self.reflected_in_price is not None and not isinstance(self.reflected_in_price, bool):
            raise ValueError(f"reflected_in_price must be None or a bool, got {self.reflected_in_price!r}")

        if self.confidence is not None:
            if (
                not isinstance(self.confidence, (int, float))
                or isinstance(self.confidence, bool)
                or not math.isfinite(self.confidence)
                or not (0.0 <= self.confidence <= 1.0)
            ):
                raise ValueError(f"confidence must be None or a finite number in [0, 1], got {self.confidence!r}")

        # Structural evidence-backing, never rhetoric alone: a hypothesis
        # cannot be created already CONFIRMED/FALSIFIED/SUPPORTED/WEAKENED
        # -- see the class docstring's "decide-once, never-mutate" note.
        # A superseding record earns a stronger status only by carrying
        # the evidence that justifies it.
        if self.status is not AlternativeHypothesisStatus.OPEN:
            raise ValueError(
                "a new AlternativeHypothesis must always be created with status OPEN -- status changes are "
                "recorded as new, superseding hypothesis records (this system's established 'decide-once, "
                "never-mutate' convention), never as an in-place transition on creation"
            )

    def with_status(
        self,
        *,
        hypothesis_id: str,
        status: AlternativeHypothesisStatus,
        as_of_time: dt.datetime,
        detected_at: dt.datetime,
        ingested_at: dt.datetime,
        recorded_at: dt.datetime,
        additional_supporting_evidence_claim_ids: tuple[str, ...] = (),
        additional_contradicting_evidence_claim_ids: tuple[str, ...] = (),
        confidence: Optional[float] = None,
    ) -> "AlternativeHypothesis":
        """Builds a NEW, independent record superseding this one with an
        updated status -- never mutates `self`. A CONFIRMED/SUPPORTED
        status requires at least one real supporting claim (this
        hypothesis's own or newly supplied); FALSIFIED/WEAKENED requires
        at least one real contradicting claim or an explicit falsifier
        already on record -- enforced here so an unevidenced status
        upgrade can never even be constructed, not merely rejected later
        at repository storage time."""
        if status is AlternativeHypothesisStatus.OPEN:
            raise ValueError("with_status() only ever moves a hypothesis OFF of OPEN; use the constructor for OPEN")
        merged_supporting = tuple(dict.fromkeys((*self.supporting_evidence_claim_ids, *additional_supporting_evidence_claim_ids)))
        merged_contradicting = tuple(
            dict.fromkeys((*self.contradicting_evidence_claim_ids, *additional_contradicting_evidence_claim_ids))
        )
        if status in (AlternativeHypothesisStatus.SUPPORTED, AlternativeHypothesisStatus.CONFIRMED) and not merged_supporting:
            raise ValueError(f"status {status.value} requires at least one supporting evidence claim")
        if status in (AlternativeHypothesisStatus.WEAKENED, AlternativeHypothesisStatus.FALSIFIED):
            if not merged_contradicting and not self.falsifiers:
                raise ValueError(
                    f"status {status.value} requires at least one contradicting evidence claim or a "
                    "pre-existing falsifier already on record -- a hypothesis cannot be weakened/falsified "
                    "by nothing"
                )
        return AlternativeHypothesis(
            hypothesis_id=hypothesis_id, run_id=self.run_id, methodology_version=self.methodology_version,
            company_id=self.company_id, security_id=self.security_id,
            statement=self.statement, mechanism=self.mechanism,
            challenged_consensus_assumption=self.challenged_consensus_assumption,
            expectations_interpretation_id=self.expectations_interpretation_id,
            supporting_evidence_claim_ids=merged_supporting,
            contradicting_evidence_claim_ids=merged_contradicting,
            supporting_adversarial_challenge_ids=self.supporting_adversarial_challenge_ids,
            source_change_candidate_id=self.source_change_candidate_id,
            required_assumptions=self.required_assumptions,
            expected_observable_consequences=self.expected_observable_consequences,
            falsifiers=self.falsifiers, catalysts_and_timing=self.catalysts_and_timing,
            valuation_consequence_if_true=self.valuation_consequence_if_true,
            reflected_in_price=self.reflected_in_price,
            status=AlternativeHypothesisStatus.OPEN,  # bypass __post_init__'s OPEN-only rule below
            confidence=confidence if confidence is not None else self.confidence,
            as_of_time=as_of_time, detected_at=detected_at, ingested_at=ingested_at, recorded_at=recorded_at,
            model_name=self.model_name, model_version=self.model_version, prompt_version=self.prompt_version,
            input_hash=self.input_hash, latency_ms=self.latency_ms, token_usage=self.token_usage, cost=self.cost,
        )._replace_status(status)

    def _replace_status(self, status: AlternativeHypothesisStatus) -> "AlternativeHypothesis":
        object.__setattr__(self, "status", status)
        return self


class AlternativeHypothesisRepository(ABC):
    @abstractmethod
    def add(self, hypothesis: AlternativeHypothesis) -> None: ...

    @abstractmethod
    def get(self, hypothesis_id: str) -> Optional[AlternativeHypothesis]: ...

    @abstractmethod
    def for_company(self, company_id: str) -> tuple[AlternativeHypothesis, ...]: ...


class InMemoryAlternativeHypothesisRepository(AlternativeHypothesisRepository):
    """Validates every reference against the real objects it names, and
    every temporal reference against the real PIT rule (a hypothesis
    cannot cite evidence not yet public as of its own `as_of_time`) --
    exactly the same enforcement boundary every other Phase 5 repository
    already establishes."""

    def __init__(
        self,
        claims: ResearchClaimRepository,
        expectations_interpretations: Optional[ExpectationsInterpretationRepository] = None,
        adversarial_challenges: Optional[AdversarialChallengeRepository] = None,
    ) -> None:
        self._claims = claims
        self._interpretations = expectations_interpretations
        self._challenges = adversarial_challenges
        self._by_id: dict[str, AlternativeHypothesis] = {}

    def add(self, hypothesis: AlternativeHypothesis) -> None:
        if hypothesis.hypothesis_id in self._by_id:
            raise ValueError(f"hypothesis_id {hypothesis.hypothesis_id!r} already exists; hypotheses are permanent")
        self._validate(hypothesis)
        self._by_id[hypothesis.hypothesis_id] = hypothesis

    def _validate(self, hypothesis: AlternativeHypothesis) -> None:
        for claim_id in (*hypothesis.supporting_evidence_claim_ids, *hypothesis.contradicting_evidence_claim_ids):
            claim = self._claims.get(claim_id)
            if claim is None:
                raise ValueError(
                    f"AlternativeHypothesis {hypothesis.hypothesis_id!r} references claim_id {claim_id!r}, "
                    "which does not exist"
                )
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=hypothesis.as_of_time,
                dependent_recorded_at=hypothesis.recorded_at,
                dependency_publicly_available_at=claim.publicly_available_at,
                dependency_recorded_at=claim.recorded_at,
                dependent_label=f"AlternativeHypothesis {hypothesis.hypothesis_id!r}",
                dependency_label=f"its cited claim {claim_id!r}",
            )

        if hypothesis.expectations_interpretation_id is not None:
            if self._interpretations is None:
                raise ValueError(
                    f"AlternativeHypothesis {hypothesis.hypothesis_id!r} references an "
                    "expectations_interpretation_id but no ExpectationsInterpretationRepository was supplied "
                    "to validate it against"
                )
            interpretation = self._interpretations.get(hypothesis.expectations_interpretation_id)
            if interpretation is None:
                raise ValueError(
                    f"AlternativeHypothesis {hypothesis.hypothesis_id!r} references "
                    f"expectations_interpretation_id {hypothesis.expectations_interpretation_id!r}, which does "
                    "not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=interpretation.company_id, context_security_id=interpretation.security_id,
                target_company_id=hypothesis.company_id, target_security_id=hypothesis.security_id,
                context_label=f"ExpectationsInterpretation {interpretation.interpretation_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"AlternativeHypothesis {hypothesis.hypothesis_id!r}: {mismatch}")
            require_dependent_not_before_dependency(
                dependent_publicly_available_at=hypothesis.as_of_time,
                dependent_recorded_at=hypothesis.recorded_at,
                dependency_publicly_available_at=interpretation.as_of_time,
                dependency_recorded_at=interpretation.recorded_at,
                dependent_label=f"AlternativeHypothesis {hypothesis.hypothesis_id!r}",
                dependency_label=f"its cited ExpectationsInterpretation {interpretation.interpretation_id!r}",
            )

        if hypothesis.supporting_adversarial_challenge_ids and self._challenges is None:
            raise ValueError(
                f"AlternativeHypothesis {hypothesis.hypothesis_id!r} references "
                "supporting_adversarial_challenge_ids but no AdversarialChallengeRepository was supplied to "
                "validate them against"
            )
        for challenge_id in hypothesis.supporting_adversarial_challenge_ids:
            challenge = self._challenges.get(challenge_id)
            if challenge is None:
                raise ValueError(
                    f"AlternativeHypothesis {hypothesis.hypothesis_id!r} references "
                    f"supporting_adversarial_challenge_id {challenge_id!r}, which does not exist"
                )
            mismatch = context_association_mismatch_reason(
                context_company_id=challenge.company_id, context_security_id=challenge.security_id,
                target_company_id=hypothesis.company_id, target_security_id=hypothesis.security_id,
                context_label=f"AdversarialChallenge {challenge.challenge_id!r}",
            )
            if mismatch is not None:
                raise ValueError(f"AlternativeHypothesis {hypothesis.hypothesis_id!r}: {mismatch}")

    def get(self, hypothesis_id: str) -> Optional[AlternativeHypothesis]:
        return self._by_id.get(hypothesis_id)

    def for_company(self, company_id: str) -> tuple[AlternativeHypothesis, ...]:
        return tuple(h for h in self._by_id.values() if h.company_id == company_id)
