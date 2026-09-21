"""The Survival / Reality Assessor, per docs/ENGINE_SPEC.md §35.1.

Enforces the same stage separation as every prior Phase 5 role:

    TYPED INPUTS (ResearchClaims, ValidatorRelationships,
                  SurvivalFinancialFacts)
    -> deterministic arithmetic (survival.py — cash runway, self-funding,
       near-term maturities, runway-vs-catalyst; computed HERE, in Python,
       never by the LLM)
    -> LLM SURVIVAL INTERPRETATION    (self._semantic_fn — opaque, untrusted)
    -> STRICT SCHEMA VALIDATION       (this module — deterministic, no LLM)
    -> TYPED SURVIVAL ASSESSMENT      (SurvivalAssessment, survival.py)

The central question (§35.1): can the company plausibly survive long
enough for the thesis to resolve? The semantic function proposes the
overall `survival_status` and each dimension's qualitative concern level,
rationale, and evidence; it never proposes a number this module already
computed deterministically (there is no field for one in the raw-output
allowlist), and nothing here aggregates dimension-level concerns, or
referenced `ValidatorRelationship`s, into the status — the status is
exactly what the semantic function concluded, subject only to shape
validation, never upgraded or downgraded by this module based on
"how much positive evidence" exists elsewhere.
"""

from __future__ import annotations

import datetime as dt
import re
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional, Protocol, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.point_in_time.metrics import MetricObservation
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research.claims import ResearchClaim
from investment_engine.research.errors import SurvivalAssessmentValidationError
from investment_engine.research.survival import (
    ConcernLevel,
    DebtMaturity,
    DimensionAssessment,
    RunwayVsCatalystStatus,
    SurvivalAssessment,
    SurvivalAssessmentRepository,
    SurvivalDimension,
    SurvivalFinancialFacts,
    SurvivalStatus,
    compute_cash_runway_months,
    compute_near_term_debt_maturities,
    compute_runway_vs_catalyst,
    is_self_funding,
    resolve_financial_facts_publicly_available_at,
)
from investment_engine.research.validation import ValidatorRelationship

_TOP_LEVEL_ALLOWED_KEYS = frozenset(
    {"survival_status", "status_rationale", "dimensions", "referenced_validator_relationship_ids", "unknowns", "falsifier", "confidence"}
)
_DIMENSION_ALLOWED_KEYS = frozenset(
    {"dimension", "concern_level", "rationale", "supporting_evidence_claim_ids", "counterevidence_claim_ids"}
)
_STATUS_VALUES = {member.value for member in SurvivalStatus}
_CONCERN_LEVEL_VALUES = {member.value for member in ConcernLevel}
_REQUIRED_DIMENSION_VALUES = {member.value for member in SurvivalDimension}

# Defense-in-depth against a compromised/hostile-instruction-following
# semantic_fn: §35.1 is explicit that FAIL does not instruct a sale and
# that this role never produces an investment conclusion. No field in the
# accepted schema is shaped like one, but free text could still try to
# smuggle one — mirrors validation_analyst.py's denylist.
_DISALLOWED_FREE_TEXT_TERMS = frozenset(
    {"buy", "sell", "hold", "undervalued", "overvalued", "recommendation", "conviction", "attractive",
     "investment signal", "price target", "liquidate position", "should exit", "should sell"}
)
_DISALLOWED_FREE_TEXT_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(term) for term in _DISALLOWED_FREE_TEXT_TERMS) + r")\b", re.IGNORECASE
)


class SurvivalSemanticFn(Protocol):
    """A caller-injected, opaque LLM-calling function. Its return value is
    completely untrusted."""

    def __call__(self, inputs: "SurvivalAnalysisInputs") -> Any: ...


@dataclass(frozen=True)
class SurvivalAnalysisInputs:
    """The complete, explicit, already-point-in-time-valid input set
    passed to the semantic function. The four deterministic fields
    (`cash_runway_months`, `is_self_funding`, `near_term_debt_maturities`,
    `runway_vs_catalyst_status`) are computed BEFORE this object is built
    — the semantic function sees them as already-established facts to
    reason about, never as something it computes or restates itself."""

    claims: tuple[ResearchClaim, ...]
    validator_relationships: tuple[ValidatorRelationship, ...]
    financial_facts: Optional[SurvivalFinancialFacts]
    financial_facts_publicly_available_at: Optional[dt.datetime]
    cash_runway_months: Optional[float]
    is_self_funding: Optional[bool]
    near_term_debt_maturities: tuple
    runway_vs_catalyst_status: RunwayVsCatalystStatus


class SurvivalRejectionReason(Enum):
    INVENTED_CLAIM_ID = "INVENTED_CLAIM_ID"
    INVENTED_VALIDATOR_RELATIONSHIP_ID = "INVENTED_VALIDATOR_RELATIONSHIP_ID"
    INVALID_CONCERN_LEVEL = "INVALID_CONCERN_LEVEL"
    INVALID_FIELD_TYPE = "INVALID_FIELD_TYPE"
    HIGH_CONCERN_WITHOUT_RATIONALE = "HIGH_CONCERN_WITHOUT_RATIONALE"
    CONFIDENCE_OUT_OF_RANGE = "CONFIDENCE_OUT_OF_RANGE"


@dataclass(frozen=True)
class RejectedReference:
    field: str
    value: str
    reason: SurvivalRejectionReason
    detail: str


@dataclass(frozen=True)
class SurvivalAssessmentResult:
    assessment: SurvivalAssessment
    rejected_references: tuple[RejectedReference, ...]

    model_name: str
    model_version: str
    prompt_version: str
    input_hash: str
    latency_ms: float


def _contains_disallowed_term(*texts: Optional[str]) -> bool:
    for text in texts:
        if text and _DISALLOWED_FREE_TEXT_PATTERN.search(text):
            return True
    return False


def _canonical_debt_maturity(maturity: DebtMaturity) -> dict[str, Any]:
    return {"amount": maturity.amount, "due_date": maturity.due_date.isoformat(), "description": maturity.description}


def _canonical_financial_facts(facts: Optional[SurvivalFinancialFacts]) -> Optional[dict[str, Any]]:
    """Round-2 correction: a lossless, order-independent, JSON-like
    normalization of EVERY materially relevant field the semantic function
    actually receives — raw cash/burn (not just the derived runway ratio),
    the full debt-maturity schedule (sorted, so caller ordering is
    irrelevant), and the catalyst horizon. Two `SurvivalFinancialFacts`
    that differ in any of these must never normalize to the same value —
    see `test_different_debt_maturity_schedule_changes_input_hash` and
    `test_different_cash_and_burn_with_same_runway_ratio_changes_input_hash`."""
    if facts is None:
        return None
    return {
        "facts_as_of": facts.facts_as_of.isoformat(),
        "cash_and_equivalents": facts.cash_and_equivalents,
        "monthly_free_cash_flow": facts.monthly_free_cash_flow,
        "catalyst_horizon_months": facts.catalyst_horizon_months,
        "catalyst_subject_kind": facts.catalyst_subject_kind,
        "catalyst_subject_id": facts.catalyst_subject_id,
        "debt_maturities": sorted(
            (_canonical_debt_maturity(m) for m in facts.debt_maturities),
            key=lambda d: (d["due_date"], d["amount"], d["description"] or ""),
        ),
        "source_observation_ids": sorted(facts.source_observation_ids),
    }


def _validate_confidence(value: Any) -> tuple[bool, Optional[float]]:
    if value is None:
        return True, None
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False, None
    value = float(value)
    if not (0.0 <= value <= 1.0):
        return False, None
    return True, value


def _validate_top_level(raw_output: Any) -> dict[str, Any]:
    if not isinstance(raw_output, Mapping):
        raise SurvivalAssessmentValidationError(f"survival interpretation output must be a mapping, got {type(raw_output).__name__}")
    unknown = set(raw_output.keys()) - _TOP_LEVEL_ALLOWED_KEYS
    if unknown:
        raise SurvivalAssessmentValidationError(
            f"survival interpretation output has unrecognized top-level field(s) {sorted(unknown)}; only "
            f"{sorted(_TOP_LEVEL_ALLOWED_KEYS)} are permitted — deterministic fields (cash runway, self-funding, "
            "near-term maturities, runway-vs-catalyst) are computed by this system, never authored by the model, "
            "and there is no recommendation/trade field"
        )

    raw_status = raw_output.get("survival_status")
    if raw_status not in _STATUS_VALUES:
        raise SurvivalAssessmentValidationError(
            f"'survival_status' is required and must be one of {sorted(_STATUS_VALUES)}, got {raw_status!r}"
        )
    survival_status = SurvivalStatus(raw_status)

    status_rationale = raw_output.get("status_rationale")
    if status_rationale is not None and not isinstance(status_rationale, str):
        raise SurvivalAssessmentValidationError("'status_rationale' must be a string or null")
    if survival_status is not SurvivalStatus.UNKNOWN and (not status_rationale or not status_rationale.strip()):
        raise SurvivalAssessmentValidationError(
            "'status_rationale' must be a non-empty string whenever survival_status is not UNKNOWN"
        )

    dimensions_raw = raw_output.get("dimensions")
    if not isinstance(dimensions_raw, list):
        raise SurvivalAssessmentValidationError(f"'dimensions' must be a list, got {type(dimensions_raw).__name__}")

    referenced_ids_raw = raw_output.get("referenced_validator_relationship_ids", [])
    if not isinstance(referenced_ids_raw, list) or not all(isinstance(r, str) for r in referenced_ids_raw):
        raise SurvivalAssessmentValidationError("'referenced_validator_relationship_ids' must be a list of strings")

    unknowns = raw_output.get("unknowns", [])
    if not isinstance(unknowns, list) or not all(isinstance(u, str) and u for u in unknowns):
        raise SurvivalAssessmentValidationError("'unknowns' must be a list of non-empty strings")

    falsifier = raw_output.get("falsifier")
    if falsifier is not None and not isinstance(falsifier, str):
        raise SurvivalAssessmentValidationError("'falsifier' must be a string or null")

    if _contains_disallowed_term(status_rationale, falsifier):
        raise SurvivalAssessmentValidationError(
            "output contains a disallowed investment-conclusion-shaped term — this role assesses reality, not "
            "attractiveness, and never instructs a trade action even on FAIL"
        )

    return {
        "survival_status": survival_status,
        "status_rationale": status_rationale,
        "dimensions_raw": dimensions_raw,
        "referenced_validator_relationship_ids_raw": tuple(referenced_ids_raw),
        "unknowns": tuple(unknowns),
        "falsifier": falsifier,
    }


def _validate_dimension_shape(entries_raw: list) -> dict[str, Any]:
    """Structural completeness check: exactly one entry per
    `SurvivalDimension`, no duplicates, no unrecognized dimension names.
    This is enforced as a hard failure (never itemized/dropped) because
    §35.1 requires the full eleven-dimension picture every time — silently
    dropping a malformed dimension would leave an assessment that looks
    complete but is missing coverage, which is worse than refusing to
    build it at all."""
    if len(entries_raw) != len(SurvivalDimension):
        raise SurvivalAssessmentValidationError(
            f"'dimensions' must contain exactly {len(SurvivalDimension)} entries (one per SurvivalDimension), got {len(entries_raw)}"
        )
    by_dimension: dict[str, Mapping[str, Any]] = {}
    for entry in entries_raw:
        if not isinstance(entry, Mapping):
            raise SurvivalAssessmentValidationError(f"each 'dimensions' entry must be a mapping, got {type(entry).__name__}")
        unknown = set(entry.keys()) - _DIMENSION_ALLOWED_KEYS
        if unknown:
            raise SurvivalAssessmentValidationError(f"dimension entry has unrecognized field(s) {sorted(unknown)}")
        raw_dimension = entry.get("dimension")
        if raw_dimension not in _REQUIRED_DIMENSION_VALUES:
            raise SurvivalAssessmentValidationError(f"dimension entry has invalid/missing 'dimension' value {raw_dimension!r}")
        if raw_dimension in by_dimension:
            raise SurvivalAssessmentValidationError(f"dimension {raw_dimension!r} appears more than once in 'dimensions'")
        by_dimension[raw_dimension] = entry
    missing = _REQUIRED_DIMENSION_VALUES - set(by_dimension)
    if missing:
        raise SurvivalAssessmentValidationError(f"'dimensions' is missing required dimension(s) {sorted(missing)}")
    return by_dimension


def _parse_dimension(
    dimension: SurvivalDimension, entry: Mapping[str, Any], *, claims_by_id: Mapping[str, ResearchClaim],
) -> tuple[DimensionAssessment, list[RejectedReference]]:
    rejected: list[RejectedReference] = []

    raw_concern = entry.get("concern_level", ConcernLevel.UNKNOWN.value)
    if raw_concern not in _CONCERN_LEVEL_VALUES:
        rejected.append(RejectedReference(
            field=f"{dimension.value}.concern_level", value=repr(raw_concern),
            reason=SurvivalRejectionReason.INVALID_CONCERN_LEVEL,
            detail=f"must be one of {sorted(_CONCERN_LEVEL_VALUES)}",
        ))
        concern_level = ConcernLevel.UNKNOWN
    else:
        concern_level = ConcernLevel(raw_concern)

    rationale = entry.get("rationale")
    if rationale is not None and not isinstance(rationale, str):
        rejected.append(RejectedReference(
            field=f"{dimension.value}.rationale", value=repr(rationale),
            reason=SurvivalRejectionReason.INVALID_FIELD_TYPE, detail="must be a string or null",
        ))
        rationale = None
    if rationale is not None and _contains_disallowed_term(rationale):
        rejected.append(RejectedReference(
            field=f"{dimension.value}.rationale", value=rationale,
            reason=SurvivalRejectionReason.INVALID_FIELD_TYPE,
            detail="dropped — contains a disallowed investment-conclusion-shaped term",
        ))
        rationale = None

    if concern_level is ConcernLevel.HIGH and (not rationale or not rationale.strip()):
        rejected.append(RejectedReference(
            field=f"{dimension.value}.concern_level", value=ConcernLevel.HIGH.value,
            reason=SurvivalRejectionReason.HIGH_CONCERN_WITHOUT_RATIONALE,
            detail="downgraded to UNKNOWN — a HIGH concern rating requires a non-empty rationale",
        ))
        concern_level = ConcernLevel.UNKNOWN

    supporting_ids: list[str] = []
    for claim_id in entry.get("supporting_evidence_claim_ids", []) or []:
        if not isinstance(claim_id, str) or claim_id not in claims_by_id:
            rejected.append(RejectedReference(
                field=f"{dimension.value}.supporting_evidence_claim_ids", value=str(claim_id),
                reason=SurvivalRejectionReason.INVENTED_CLAIM_ID,
                detail="not among the explicitly supplied input claims",
            ))
            continue
        supporting_ids.append(claim_id)

    counter_ids: list[str] = []
    for claim_id in entry.get("counterevidence_claim_ids", []) or []:
        if not isinstance(claim_id, str) or claim_id not in claims_by_id:
            rejected.append(RejectedReference(
                field=f"{dimension.value}.counterevidence_claim_ids", value=str(claim_id),
                reason=SurvivalRejectionReason.INVENTED_CLAIM_ID,
                detail="not among the explicitly supplied input claims",
            ))
            continue
        counter_ids.append(claim_id)

    assessment = DimensionAssessment(
        dimension=dimension, concern_level=concern_level, rationale=rationale,
        supporting_evidence_claim_ids=tuple(supporting_ids), counterevidence_claim_ids=tuple(counter_ids),
    )
    return assessment, rejected


class SurvivalRealityAssessor:
    """Assesses whether a company can plausibly survive long enough for a
    thesis to resolve, from an explicit, caller-curated set of
    `ResearchClaim`s, `ValidatorRelationship`s, and optional
    `SurvivalFinancialFacts`. Never fetches documents, never browses,
    never recomputes the Evidence Extractor or unrelated Phase 2-4
    outputs — those are separate, upstream concerns."""

    def __init__(self, *, assessments: SurvivalAssessmentRepository, semantic_fn: SurvivalSemanticFn) -> None:
        self._assessments = assessments
        self._semantic_fn = semantic_fn

    def assess(
        self,
        *,
        company_id: str,
        security_id: Optional[str],
        claims: Sequence[ResearchClaim] = (),
        validator_relationships: Sequence[ValidatorRelationship] = (),
        financial_facts: Optional[SurvivalFinancialFacts] = None,
        financial_observations: Sequence[MetricObservation] = (),
        as_of: dt.datetime,
        detected_at: dt.datetime,
        run_id: str,
        methodology_version: str,
        model_name: str,
        model_version: str,
        prompt_version: str,
    ) -> SurvivalAssessmentResult:
        require_timezone_aware("as_of", as_of)
        require_timezone_aware("detected_at", detected_at)

        for claim in claims:
            if claim.publicly_available_at > as_of:
                raise SurvivalAssessmentValidationError(
                    f"ResearchClaim {claim.claim_id!r} is not publicly available until "
                    f"{claim.publicly_available_at}, which is after as_of={as_of}"
                )
            if claim.company_id is not None and claim.company_id != company_id:
                raise SurvivalAssessmentValidationError(
                    f"ResearchClaim {claim.claim_id!r} belongs to company {claim.company_id!r}, not the "
                    f"assessed company {company_id!r} — a claim from an unrelated company can never become "
                    "survival/reality evidence"
                )

        for relationship in validator_relationships:
            if relationship.publicly_available_at > as_of:
                raise SurvivalAssessmentValidationError(
                    f"ValidatorRelationship {relationship.relationship_id!r} is not publicly available until "
                    f"{relationship.publicly_available_at}, which is after as_of={as_of}"
                )
            if relationship.company_id != company_id:
                raise SurvivalAssessmentValidationError(
                    f"ValidatorRelationship {relationship.relationship_id!r} belongs to company "
                    f"{relationship.company_id!r}, not the assessed company {company_id!r}"
                )

        # Round-2 correction: financial facts are gated on their own
        # source MetricObservations' publicly_available_at, never on the
        # economic facts_as_of measurement date (see survival.py's module
        # docstring) — a Dec-31 balance is not knowable simply because
        # Dec 31 has passed; it is knowable once its disclosing filing
        # actually became public.
        observations_by_id = {o.observation_id: o for o in financial_observations}
        for observation in financial_observations:
            if observation.publicly_available_at > as_of:
                raise SurvivalAssessmentValidationError(
                    f"MetricObservation {observation.observation_id!r} is not publicly available until "
                    f"{observation.publicly_available_at}, which is after as_of={as_of}"
                )
            if observation.company_id != company_id:
                raise SurvivalAssessmentValidationError(
                    f"MetricObservation {observation.observation_id!r} belongs to company "
                    f"{observation.company_id!r}, not the assessed company {company_id!r} — financial facts "
                    "from an unrelated company can never back this assessment"
                )

        if financial_facts is not None:
            missing = [oid for oid in financial_facts.source_observation_ids if oid not in observations_by_id]
            if missing:
                raise SurvivalAssessmentValidationError(
                    f"SurvivalFinancialFacts reference source_observation_ids {missing}, which were not among "
                    "the explicitly supplied financial_observations"
                )

        financial_facts_publicly_available_at = resolve_financial_facts_publicly_available_at(financial_facts, observations_by_id)

        claims_by_id = {c.claim_id: c for c in claims}
        relationships_by_id = {r.relationship_id: r for r in validator_relationships}

        # Deterministic arithmetic — computed here, in Python, before the
        # semantic call is even made. Never revisited or overridden by
        # raw_output afterward.
        cash_runway_months = compute_cash_runway_months(financial_facts)
        self_funding = is_self_funding(financial_facts)
        near_term_maturities = compute_near_term_debt_maturities(financial_facts, as_of=as_of.date()) if financial_facts else ()
        catalyst_horizon = financial_facts.catalyst_horizon_months if financial_facts else None
        runway_vs_catalyst = compute_runway_vs_catalyst(cash_runway_months, catalyst_horizon)

        # Round-2 correction: the hash must represent the COMPLETE
        # canonical input to the semantic step — previously it only
        # covered the derived cash_runway_months/is_self_funding/
        # runway_vs_catalyst_status, so two genuinely different raw
        # cash/burn/debt-maturity/provenance inputs that happened to
        # produce the same derived ratio silently shared one hash.
        input_hash = canonical_hash({
            "claim_ids": sorted(claims_by_id),
            "validator_relationship_ids": sorted(relationships_by_id),
            "financial_facts": _canonical_financial_facts(financial_facts),
            "financial_facts_publicly_available_at": (
                financial_facts_publicly_available_at.isoformat() if financial_facts_publicly_available_at else None
            ),
        })

        inputs = SurvivalAnalysisInputs(
            claims=tuple(claims), validator_relationships=tuple(validator_relationships),
            financial_facts=financial_facts, financial_facts_publicly_available_at=financial_facts_publicly_available_at,
            cash_runway_months=cash_runway_months,
            is_self_funding=self_funding, near_term_debt_maturities=near_term_maturities,
            runway_vs_catalyst_status=runway_vs_catalyst,
        )
        started = time.perf_counter()
        raw_output = self._semantic_fn(inputs)
        latency_ms = (time.perf_counter() - started) * 1000.0

        parsed = _validate_top_level(raw_output)
        by_dimension_raw = _validate_dimension_shape(parsed["dimensions_raw"])

        rejected: list[RejectedReference] = []
        dimensions: list[DimensionAssessment] = []
        for dimension in SurvivalDimension:
            entry, entry_rejections = _parse_dimension(dimension, by_dimension_raw[dimension.value], claims_by_id=claims_by_id)
            dimensions.append(entry)
            rejected.extend(entry_rejections)

        referenced_relationship_ids: list[str] = []
        for relationship_id in parsed["referenced_validator_relationship_ids_raw"]:
            if relationship_id not in relationships_by_id:
                rejected.append(RejectedReference(
                    field="referenced_validator_relationship_ids", value=relationship_id,
                    reason=SurvivalRejectionReason.INVENTED_VALIDATOR_RELATIONSHIP_ID,
                    detail="not among the explicitly supplied validator relationships",
                ))
                continue
            referenced_relationship_ids.append(relationship_id)

        is_valid_confidence, confidence = _validate_confidence(raw_output.get("confidence"))
        if not is_valid_confidence:
            rejected.append(RejectedReference(
                field="confidence", value=repr(raw_output.get("confidence")),
                reason=SurvivalRejectionReason.CONFIDENCE_OUT_OF_RANGE, detail="must be null or a number in [0, 1]",
            ))
            confidence = None

        assessment = SurvivalAssessment(
            assessment_id=f"{run_id}-survival",
            run_id=run_id,
            methodology_version=methodology_version,
            company_id=company_id,
            security_id=security_id,
            survival_status=parsed["survival_status"],
            status_rationale=parsed["status_rationale"],
            dimensions=tuple(dimensions),
            financial_facts=financial_facts,
            financial_facts_publicly_available_at=financial_facts_publicly_available_at,
            cash_runway_months=cash_runway_months,
            is_self_funding=self_funding,
            near_term_debt_maturities=near_term_maturities,
            runway_vs_catalyst_status=runway_vs_catalyst,
            referenced_validator_relationship_ids=tuple(referenced_relationship_ids),
            unknowns=parsed["unknowns"],
            falsifier=parsed["falsifier"],
            confidence=confidence,
            as_of_time=as_of,
            detected_at=detected_at,
            ingested_at=detected_at,
            recorded_at=detected_at,
            model_name=model_name,
            model_version=model_version,
            prompt_version=prompt_version,
            input_hash=input_hash,
            latency_ms=latency_ms,
        )
        self._assessments.add(assessment)

        return SurvivalAssessmentResult(
            assessment=assessment, rejected_references=tuple(rejected),
            model_name=model_name, model_version=model_version, prompt_version=prompt_version,
            input_hash=input_hash, latency_ms=latency_ms,
        )
