"""The External Validation Analyst, per docs/ENGINE_SPEC.md §9.1, §35.2,
§81.5, §81.10.

Enforces the same stage separation as every prior Phase 5 role:

    TYPED INPUTS (ResearchClaims, pre-vetted disclosed identities)
    -> LLM VALIDATION INTERPRETATION  (self._semantic_fn — opaque, untrusted)
    -> STRICT SCHEMA VALIDATION       (this module — deterministic, no LLM)
    -> TYPED VALIDATOR RELATIONSHIPS  (ValidatorRelationship, validation.py)

Identity resolution is explicitly NOT something the LLM does. The
semantic function may only select a `validator_id` from the caller-
supplied `disclosed_validator_identities` mapping (pre-vetted from actual
source disclosure by whatever process established it — never by this
module) or omit it (UNDISCLOSED). An id outside that set is an invented
identity — rejected outright, never stored — which is what makes "the
system must not infer a famous counterparty identity merely from deal
size, industry clues or management hints" (§9.1) a schema guarantee
rather than a prompt instruction.

Round-2 correction: validator INDEPENDENCE grouping is subject to the
exact same discipline. The raw schema has no `validator_independence_group`
field at all — an LLM emitting one is simply an unrecognized field,
rejected outright. The only way a relationship's independence group can be
set to anything other than its default (derived from a vetted
`validator_id`, or left `None`/UNKNOWN) is `validator_group_key`: the
semantic function may SELECT a key from the caller-supplied
`disclosed_validator_group_keys` mapping (pre-vetted, exactly like
disclosed identities), which resolves deterministically to the actual
group value. A key outside that mapping is rejected
(`INFERRED_VALIDATOR_GROUP`), never silently accepted as a fresh group.
This closes the exact failure the review found: two UNDISCLOSED
relationships can no longer "prove" their own independence (or their own
correlation) merely because the LLM assigned them different (or matching)
made-up group strings.

No aggregation: §35.2's eight component assessments
(VALIDATOR_CREDIBILITY / DOMAIN_RELEVANCE / DILIGENCE_DEPTH /
ECONOMIC_EXPOSURE / REPUTATIONAL_EXPOSURE / RECENCY / INDEPENDENCE /
EVIDENCE_DIRECTNESS) are never combined into a single score anywhere in
this module. "INDEPENDENCE" itself is deliberately split into the two
separate, non-conflatable questions `assess_validator_independence`
(here) and `assess_source_independence` (composed from Phase 1's
`evidence_lineage`) answer — see validation.py's module docstring.
"""

from __future__ import annotations

import datetime as dt
import re
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional, Protocol, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.point_in_time.evidence_lineage import ClaimDirectness
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research.claims import ResearchClaim
from investment_engine.research.errors import ValidationAssessmentValidationError
from investment_engine.research.validation import (
    AssessmentLevel,
    ExternalValidationAssessment,
    ExternalValidationAssessmentRepository,
    RelationshipCurrentStatus,
    ValidatorIdentityStatus,
    ValidatorRelationship,
    ValidatorRelationshipRepository,
)

_TOP_LEVEL_ALLOWED_KEYS = frozenset({"relationships", "unknowns"})
# Note: "validator_independence_group" is deliberately NOT in this set —
# see the module docstring's round-2 correction. Only "validator_group_key"
# (a SELECTION from a pre-vetted mapping, never a raw group value) is
# accepted.
_RELATIONSHIP_ALLOWED_KEYS = frozenset(
    {"validator_id", "validator_type", "validator_credibility", "domain_relevance", "relationship_type",
     "relationship_start", "relationship_end", "current_status", "diligence_depth", "economic_exposure",
     "reputational_exposure", "recency", "evidence_directness", "source_ids", "economic_validation_evidence",
     "validator_group_key", "confidence", "validator_incentives_or_conflicts", "termination_rights",
     "pricing_and_margin_economics", "capex_or_working_capital_burden", "customer_concentration",
     "counterparty_credit_quality", "exclusivity", "exit_or_reversal_evidence"}
)
_ASSESSMENT_LEVEL_VALUES = {member.value for member in AssessmentLevel}
_CURRENT_STATUS_VALUES = {member.value for member in RelationshipCurrentStatus}
_CLAIM_DIRECTNESS_VALUES = {member.value for member in ClaimDirectness}
_OPTIONAL_TEXT_FIELDS = (
    "validator_incentives_or_conflicts", "termination_rights", "pricing_and_margin_economics",
    "capex_or_working_capital_burden", "customer_concentration", "counterparty_credit_quality", "exclusivity",
    "exit_or_reversal_evidence",
)
# Defense-in-depth against a compromised/hostile-instruction-following
# semantic_fn: no field in the accepted schema is shaped like an
# investment conclusion, but a free-text field could still try to smuggle
# one. Mirrors evidence_extractor.py's/_causal_analyst.py's denylists.
# Matched on WORD boundaries (see _contains_disallowed_term) — a plain
# substring check would false-positive on ordinary words like
# "shareholder"/"stakeholder" (contain "hold") or "seller"/"cross-sell"
# (contain "sell").
_DISALLOWED_FREE_TEXT_TERMS = frozenset(
    {"buy", "sell", "hold", "undervalued", "overvalued", "recommendation", "conviction", "attractive",
     "investment signal", "price target"}
)
_DISALLOWED_FREE_TEXT_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(term) for term in _DISALLOWED_FREE_TEXT_TERMS) + r")\b", re.IGNORECASE
)


class ValidationSemanticFn(Protocol):
    """A caller-injected, opaque LLM-calling function. Its return value is
    completely untrusted."""

    def __call__(self, inputs: "ValidationAnalysisInputs") -> Any: ...


@dataclass(frozen=True)
class ValidationAnalysisInputs:
    """The complete, explicit, already-point-in-time-valid input set
    passed to the semantic function. `disclosed_validator_identities`
    maps a caller-chosen `validator_id` to a human-readable label — it is
    the ONLY source of truth for identity; the semantic function may
    select from it but never invent an entry. `disclosed_validator_group_keys`
    is the analogous mechanism for validator INDEPENDENCE: it maps a
    caller-chosen key to the actual (also caller-vetted) group value that
    key resolves to — e.g. the caller has independently established that
    two differently-labeled validators, or two otherwise-undisclosed
    counterparties, are the same underlying entity, and offers the
    semantic function a key to select if it judges the merge relevant to
    a given relationship. The semantic function may select a key; it may
    never supply a group value directly."""

    claims: tuple[ResearchClaim, ...]
    disclosed_validator_identities: Mapping[str, str]
    disclosed_validator_group_keys: Mapping[str, str]


class ValidationRejectionReason(Enum):
    UNKNOWN_FIELD = "UNKNOWN_FIELD"
    INVALID_FIELD_TYPE = "INVALID_FIELD_TYPE"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    INFERRED_VALIDATOR_IDENTITY = "INFERRED_VALIDATOR_IDENTITY"
    INFERRED_VALIDATOR_GROUP = "INFERRED_VALIDATOR_GROUP"
    NO_SOURCE_EVIDENCE = "NO_SOURCE_EVIDENCE"
    INVENTED_SOURCE_ID = "INVENTED_SOURCE_ID"
    HIGH_EXPOSURE_WITHOUT_EVIDENCE = "HIGH_EXPOSURE_WITHOUT_EVIDENCE"
    DISALLOWED_FREE_TEXT = "DISALLOWED_FREE_TEXT"
    CONFIDENCE_OUT_OF_RANGE = "CONFIDENCE_OUT_OF_RANGE"
    INVALID_DATE = "INVALID_DATE"


@dataclass(frozen=True)
class RejectedRelationship:
    index: int
    reason: ValidationRejectionReason
    detail: str


@dataclass(frozen=True)
class ValidationAssessmentResult:
    """Everything one assessment call produced, successes and rejections
    alike (CLAUDE.md: preserve negative evidence). `assessment` is the
    persisted, run-level `ExternalValidationAssessment` envelope (stored
    even when `relationships` is empty) — see that class's docstring for
    why it exists."""

    assessment: ExternalValidationAssessment
    relationships: tuple[ValidatorRelationship, ...]
    rejected_relationships: tuple[RejectedRelationship, ...]
    unknowns: tuple[str, ...]

    model_name: str
    model_version: str
    prompt_version: str
    input_hash: str
    latency_ms: float
    run_id: str
    methodology_version: str


def _contains_disallowed_term(*texts: Optional[str]) -> bool:
    for text in texts:
        if text and _DISALLOWED_FREE_TEXT_PATTERN.search(text):
            return True
    return False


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
        raise ValidationAssessmentValidationError(
            f"validation interpretation output must be a mapping, got {type(raw_output).__name__}"
        )
    unknown = set(raw_output.keys()) - _TOP_LEVEL_ALLOWED_KEYS
    if unknown:
        raise ValidationAssessmentValidationError(
            f"validation interpretation output has unrecognized top-level field(s) {sorted(unknown)}; only "
            f"{sorted(_TOP_LEVEL_ALLOWED_KEYS)} are permitted — there is no field for an investment-attractiveness "
            "conclusion"
        )
    relationships = raw_output.get("relationships", [])
    if not isinstance(relationships, list):
        raise ValidationAssessmentValidationError(f"'relationships' must be a list, got {type(relationships).__name__}")
    unknowns = raw_output.get("unknowns", [])
    if not isinstance(unknowns, list) or not all(isinstance(u, str) and u for u in unknowns):
        raise ValidationAssessmentValidationError("'unknowns' must be a list of non-empty strings")
    return {"relationships": relationships, "unknowns": tuple(unknowns)}


# Exactly YYYY-MM-DD. `date.fromisoformat` alone accepts different forms on different Python versions: from 3.11 it
# also takes week dates ("2026-W01-1"), ordinal dates ("2026-001") and the basic format ("20260101"). The same model
# output must pass or fail this gate identically on every supported interpreter.
_CALENDAR_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def _parse_date(value: Any) -> "tuple[bool, Optional[dt.date]]":
    if value is None:
        return True, None
    if not isinstance(value, str) or _CALENDAR_DATE.fullmatch(value) is None:
        return False, None
    try:
        return True, dt.date.fromisoformat(value)
    except ValueError:
        return False, None


def _validate_relationship(
    raw: Any, *, index: int, claims_by_id: Mapping[str, ResearchClaim],
    disclosed_validator_identities: Mapping[str, str],
    disclosed_validator_group_keys: Mapping[str, str],
) -> "RejectedRelationship | dict[str, Any]":
    def reject(reason: ValidationRejectionReason, detail: str) -> RejectedRelationship:
        return RejectedRelationship(index=index, reason=reason, detail=detail)

    if not isinstance(raw, Mapping):
        return reject(ValidationRejectionReason.INVALID_FIELD_TYPE, f"relationship must be a mapping, got {type(raw).__name__}")
    unknown = set(raw.keys()) - _RELATIONSHIP_ALLOWED_KEYS
    if unknown:
        return reject(ValidationRejectionReason.UNKNOWN_FIELD, f"unrecognized field(s) {sorted(unknown)}")

    relationship_type = raw.get("relationship_type")
    if not isinstance(relationship_type, str) or not relationship_type.strip():
        return reject(ValidationRejectionReason.MISSING_REQUIRED_FIELD, "'relationship_type' is missing, empty, or not a string")

    # Identity: the semantic function may only SELECT a pre-vetted id.
    validator_id = raw.get("validator_id")
    if validator_id is not None:
        if not isinstance(validator_id, str) or validator_id not in disclosed_validator_identities:
            return reject(
                ValidationRejectionReason.INFERRED_VALIDATOR_IDENTITY,
                f"validator_id {validator_id!r} was not among the caller-supplied disclosed_validator_identities "
                "— an identity may never be inferred by the semantic function",
            )

    validator_type = raw.get("validator_type")
    if validator_type is not None and not isinstance(validator_type, str):
        return reject(ValidationRejectionReason.INVALID_FIELD_TYPE, "'validator_type' must be a string or null")

    level_fields: dict[str, AssessmentLevel] = {}
    for name in ("validator_credibility", "domain_relevance", "diligence_depth", "economic_exposure", "reputational_exposure", "recency"):
        raw_value = raw.get(name, AssessmentLevel.UNKNOWN.value)
        if raw_value not in _ASSESSMENT_LEVEL_VALUES:
            return reject(ValidationRejectionReason.INVALID_FIELD_TYPE, f"{name!r} must be one of {sorted(_ASSESSMENT_LEVEL_VALUES)}, got {raw_value!r}")
        level_fields[name] = AssessmentLevel(raw_value)

    is_valid_start, relationship_start = _parse_date(raw.get("relationship_start"))
    if not is_valid_start:
        return reject(ValidationRejectionReason.INVALID_DATE, "'relationship_start' must be a YYYY-MM-DD date string or null")
    is_valid_end, relationship_end = _parse_date(raw.get("relationship_end"))
    if not is_valid_end:
        return reject(ValidationRejectionReason.INVALID_DATE, "'relationship_end' must be a YYYY-MM-DD date string or null")

    raw_status = raw.get("current_status", RelationshipCurrentStatus.UNKNOWN.value)
    if raw_status not in _CURRENT_STATUS_VALUES:
        return reject(ValidationRejectionReason.INVALID_FIELD_TYPE, f"'current_status' must be one of {sorted(_CURRENT_STATUS_VALUES)}, got {raw_status!r}")
    current_status = RelationshipCurrentStatus(raw_status)

    raw_directness = raw.get("evidence_directness", ClaimDirectness.UNKNOWN.value)
    if raw_directness not in _CLAIM_DIRECTNESS_VALUES:
        return reject(ValidationRejectionReason.INVALID_FIELD_TYPE, f"'evidence_directness' must be one of {sorted(_CLAIM_DIRECTNESS_VALUES)}, got {raw_directness!r}")
    evidence_directness = ClaimDirectness(raw_directness)

    source_ids = raw.get("source_ids", [])
    if not isinstance(source_ids, list) or not all(isinstance(s, str) for s in source_ids):
        return reject(ValidationRejectionReason.INVALID_FIELD_TYPE, "'source_ids' must be a list of strings")
    if not source_ids:
        return reject(ValidationRejectionReason.NO_SOURCE_EVIDENCE, "a validator relationship must cite at least one source_id (§9.1)")
    for source_id in source_ids:
        if source_id not in claims_by_id:
            return reject(ValidationRejectionReason.INVENTED_SOURCE_ID, f"source_id {source_id!r} was not among the explicitly supplied input claims")

    economic_validation_evidence = raw.get("economic_validation_evidence")
    if economic_validation_evidence is not None and not isinstance(economic_validation_evidence, str):
        return reject(ValidationRejectionReason.INVALID_FIELD_TYPE, "'economic_validation_evidence' must be a string or null")
    if level_fields["economic_exposure"] is AssessmentLevel.HIGH and (
        not economic_validation_evidence or not economic_validation_evidence.strip()
    ):
        return reject(
            ValidationRejectionReason.HIGH_EXPOSURE_WITHOUT_EVIDENCE,
            "economic_exposure=HIGH requires non-empty economic_validation_evidence — a high rating can never "
            "rest on unstated reasoning",
        )

    # Validator independence: the LLM may only SELECT a pre-vetted key; the
    # actual group value it resolves to is looked up here, never taken
    # from raw output directly (round-2 correction — see module docstring).
    validator_group_key = raw.get("validator_group_key")
    validator_independence_group: Optional[str] = None
    if validator_group_key is not None:
        if not isinstance(validator_group_key, str) or validator_group_key not in disclosed_validator_group_keys:
            return reject(
                ValidationRejectionReason.INFERRED_VALIDATOR_GROUP,
                f"validator_group_key {validator_group_key!r} was not among the caller-supplied "
                "disclosed_validator_group_keys — validator independence/correlation may never be asserted "
                "by the semantic function itself",
            )
        validator_independence_group = disclosed_validator_group_keys[validator_group_key]

    is_valid_confidence, confidence = _validate_confidence(raw.get("confidence"))
    if not is_valid_confidence:
        return reject(ValidationRejectionReason.CONFIDENCE_OUT_OF_RANGE, f"confidence must be null or a number in [0, 1], got {raw.get('confidence')!r}")

    optional_text: dict[str, Optional[str]] = {}
    for name in _OPTIONAL_TEXT_FIELDS:
        value = raw.get(name)
        if value is not None and not isinstance(value, str):
            return reject(ValidationRejectionReason.INVALID_FIELD_TYPE, f"{name!r} must be a string or null")
        optional_text[name] = value

    if _contains_disallowed_term(
        validator_type, relationship_type, economic_validation_evidence, *optional_text.values(),
    ):
        return reject(
            ValidationRejectionReason.DISALLOWED_FREE_TEXT,
            "free-text field contains a disallowed investment-conclusion-shaped term",
        )

    return {
        "validator_id": validator_id,
        "validator_type": validator_type,
        "relationship_type": relationship_type.strip(),
        "relationship_start": relationship_start,
        "relationship_end": relationship_end,
        "current_status": current_status,
        "evidence_directness": evidence_directness,
        "source_ids": tuple(source_ids),
        "economic_validation_evidence": economic_validation_evidence,
        "validator_independence_group": validator_independence_group,
        "confidence": confidence,
        **level_fields,
        **optional_text,
    }


class ExternalValidationAnalyst:
    """Assesses validator relationships from an explicit, caller-curated
    set of `ResearchClaim`s and pre-vetted disclosed identities. Never
    fetches documents, never browses, never recomputes the Evidence
    Extractor — those are separate, upstream concerns."""

    def __init__(
        self, *, relationships: ValidatorRelationshipRepository, assessments: ExternalValidationAssessmentRepository,
        semantic_fn: ValidationSemanticFn,
    ) -> None:
        self._relationships = relationships
        self._assessments = assessments
        self._semantic_fn = semantic_fn

    def assess(
        self,
        *,
        company_id: str,
        security_id: Optional[str],
        claims: Sequence[ResearchClaim],
        disclosed_validator_identities: Optional[Mapping[str, str]] = None,
        disclosed_validator_group_keys: Optional[Mapping[str, str]] = None,
        as_of: dt.datetime,
        detected_at: dt.datetime,
        run_id: str,
        methodology_version: str,
        model_name: str,
        model_version: str,
        prompt_version: str,
    ) -> ValidationAssessmentResult:
        require_timezone_aware("as_of", as_of)
        require_timezone_aware("detected_at", detected_at)
        disclosed_validator_identities = dict(disclosed_validator_identities or {})
        disclosed_validator_group_keys = dict(disclosed_validator_group_keys or {})

        for claim in claims:
            if claim.publicly_available_at > as_of:
                raise ValidationAssessmentValidationError(
                    f"ResearchClaim {claim.claim_id!r} is not publicly available until "
                    f"{claim.publicly_available_at}, which is after as_of={as_of}"
                )

        claims_by_id = {c.claim_id: c for c in claims}
        input_hash = canonical_hash(
            {
                "claim_ids": sorted(claims_by_id),
                "disclosed_validator_identities": sorted(disclosed_validator_identities),
                "disclosed_validator_group_keys": sorted(disclosed_validator_group_keys),
            }
        )

        inputs = ValidationAnalysisInputs(
            claims=tuple(claims), disclosed_validator_identities=disclosed_validator_identities,
            disclosed_validator_group_keys=disclosed_validator_group_keys,
        )
        started = time.perf_counter()
        raw_output = self._semantic_fn(inputs)
        latency_ms = (time.perf_counter() - started) * 1000.0

        parsed = _validate_top_level(raw_output)

        relationships: list[ValidatorRelationship] = []
        rejected: list[RejectedRelationship] = []
        for index, raw_relationship in enumerate(parsed["relationships"]):
            outcome = _validate_relationship(
                raw_relationship, index=index, claims_by_id=claims_by_id,
                disclosed_validator_identities=disclosed_validator_identities,
                disclosed_validator_group_keys=disclosed_validator_group_keys,
            )
            if isinstance(outcome, RejectedRelationship):
                rejected.append(outcome)
                continue

            cited_claims = [claims_by_id[source_id] for source_id in outcome["source_ids"]]
            publicly_available_at = max(claim.publicly_available_at for claim in cited_claims)
            validator_id = outcome["validator_id"]
            validator_identity_status = (
                ValidatorIdentityStatus.NAMED if validator_id is not None else ValidatorIdentityStatus.UNDISCLOSED
            )

            relationship = ValidatorRelationship(
                relationship_id=f"{run_id}-validator-{index + 1}",
                run_id=run_id,
                methodology_version=methodology_version,
                company_id=company_id,
                security_id=security_id,
                validator_identity_status=validator_identity_status,
                validator_id=validator_id,
                validator_type=outcome["validator_type"],
                validator_credibility=outcome["validator_credibility"],
                domain_relevance=outcome["domain_relevance"],
                relationship_type=outcome["relationship_type"],
                relationship_start=outcome["relationship_start"],
                relationship_end=outcome["relationship_end"],
                current_status=outcome["current_status"],
                diligence_depth=outcome["diligence_depth"],
                economic_exposure=outcome["economic_exposure"],
                reputational_exposure=outcome["reputational_exposure"],
                recency=outcome["recency"],
                evidence_directness=outcome["evidence_directness"],
                source_ids=outcome["source_ids"],
                economic_validation_evidence=outcome["economic_validation_evidence"],
                validator_independence_group=outcome["validator_independence_group"],
                confidence=outcome["confidence"],
                publicly_available_at=publicly_available_at,
                ingested_at=detected_at,
                recorded_at=detected_at,
                validator_incentives_or_conflicts=outcome["validator_incentives_or_conflicts"],
                termination_rights=outcome["termination_rights"],
                pricing_and_margin_economics=outcome["pricing_and_margin_economics"],
                capex_or_working_capital_burden=outcome["capex_or_working_capital_burden"],
                customer_concentration=outcome["customer_concentration"],
                counterparty_credit_quality=outcome["counterparty_credit_quality"],
                exclusivity=outcome["exclusivity"],
                exit_or_reversal_evidence=outcome["exit_or_reversal_evidence"],
                model_name=model_name,
                model_version=model_version,
                prompt_version=prompt_version,
                input_hash=input_hash,
                latency_ms=latency_ms,
            )
            self._relationships.add(relationship)
            relationships.append(relationship)

        # Round-2 correction (integration): persist a run-level envelope
        # even when zero relationships survive validation, so a later
        # query can distinguish "this run happened and found nothing" from
        # "this role was never run" — see ExternalValidationAssessment's
        # docstring.
        assessment = ExternalValidationAssessment(
            assessment_id=f"{run_id}-validation",
            run_id=run_id,
            methodology_version=methodology_version,
            company_id=company_id,
            security_id=security_id,
            relationship_ids=tuple(r.relationship_id for r in relationships),
            unknowns=parsed["unknowns"],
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

        return ValidationAssessmentResult(
            assessment=assessment,
            relationships=tuple(relationships),
            rejected_relationships=tuple(rejected),
            unknowns=parsed["unknowns"],
            model_name=model_name,
            model_version=model_version,
            prompt_version=prompt_version,
            input_hash=input_hash,
            latency_ms=latency_ms,
            run_id=run_id,
            methodology_version=methodology_version,
        )
