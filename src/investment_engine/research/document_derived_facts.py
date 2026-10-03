"""The document-evidence -> Change Discovery bridge, per the "smallest
trustworthy bridge" task. Turns a validated, provenance-preserving,
ALLOWLISTED numeric development extracted from a document into a real
`MetricObservation` that `change_discovery.discovery_engine.
ChangeDiscoveryEngine.evaluate()` reads UNCHANGED -- never a new Thesis
Watch signal family, never a new ChangeFamily, never an alternate
daily-engine path.

**Premise tested before coding (see this session's own historical-
evaluation-driven audit).** Standard XBRL expansion does NOT fix the
observed misses: HON's real orders/backlog growth and MCD's real
comparable-sales deceleration both live in EX-99.1 press-release
exhibits, which are not themselves XBRL-tagged documents (XBRL tagging
attaches to the primary financial-statement exhibits of a 10-Q/10-K, not
the press-release exhibit); and DOW's seasonality/Sadara-accounting
explanation is pure narrative attribution that XBRL can never represent
regardless of concept coverage. Classified per the task's own five-way
scheme: HON orders/backlog and MCD comparable sales are
TEXT_ONLY_STRUCTURABLE (clear value/direction, an already-approved
ChangeFamily exists); WMT's buyback authorization is also
TEXT_ONLY_STRUCTURABLE (a discrete new-event fact, no comparison
baseline); DOW's seasonality/Sadara explanation is TEXT_ONLY_UNSTRUCTURED
(an attribution claim, never itself a structured fact).

**Methodology question resolved by explicit user confirmation, not
silently.** `discovery_engine.py`'s own `evaluate()` reads ONLY
`MetricObservation`s with `category is MetricValueCategory.FACT`;
`MetricValueCategory.INFERENCE` exists but is commented "reserved for a
future LLM analyst role; unused in Phase 1" -- no existing code path
consumes it. Storing an extracted number as `FACT` therefore reuses the
SAME epistemic tier a directly-parsed XBRL number gets. This is not a
new invention: `research.claims.ResearchClaim.category=FACT` is ALREADY
the approved, already-shipped convention for "a claim quoted/stated
directly from a document via LLM extraction, structurally validated,
never the extractor's own speculation" (`evidence_extractor.py`'s own
comment: "a fact drawn from [the document]... not a fabrication, since
it is genuinely what was read"). This module extends that SAME FACT
tier from the `ResearchClaim` register into the sibling `MetricObservation`
register both already share via `MetricValueCategory` -- confirmed with
the user as the correct reading rather than assumed, per the choice: "Yes,
FACT -- reuse ResearchClaim's existing precedent."

**Reuses, never re-implements:**
  - `research.evidence_extractor`'s own stage-separation discipline
    (TYPED INPUT -> opaque untrusted semantic_fn -> STRICT DETERMINISTIC
    VALIDATION -> TYPED OUTPUT), mirrored exactly for a fourth, narrow
    LLM-assisted role (alongside `causal_analyst.py`/`evidence_extractor.py`/
    `open_world_discovery.state_inception`'s own three existing roles --
    each already has its OWN dedicated `semantic_fn`/question; this is
    not a departure from that convention, it follows it).
  - `research.claims.ResearchClaim`/`EvidenceReference` unchanged -- every
    accepted development is grounded by a REAL `ResearchClaim` this
    module constructs directly (not via `EvidenceExtractor`, to avoid a
    second untrusted round-trip over the identical raw content; the
    SAME PIT check, SAME provenance fields, SAME `category` vocabulary).
  - `point_in_time.metrics.MetricObservation`/`MetricObservationRepository`
    unchanged -- `materialize_metric_observation()` constructs a REAL
    observation using the SAME schema `metric_observations_from_xbrl_facts`
    already populates, into the SAME repository, with the SAME
    idempotent-replay guard (`get()` before `add()`).
  - `orchestration.daily_input_acquisition.StructuredMetricAcquisitionOutcome`/
    `change_discovery_requests_from_new_observations` unchanged -- this
    module's own acquisition wrapper (`daily_input_acquisition.
    acquire_document_derived_change_evidence`) returns the SAME outcome
    type, so the SAME, already-existing request-construction function
    handles both XBRL- and document-derived observations identically,
    with zero new code path into `run_daily_engine`.

**Allowlisted metric types, never LLM-invented.** `_ALLOWED_METRIC_TYPES`
maps a small, closed set of semantic development types to an
ALREADY-APPROVED `(metric_id, ChangeFamily)` pair -- an LLM may only
select from these names; any other proposed `metric_type` is rejected
(`DevelopmentRejectionReason.UNSUPPORTED_METRIC_TYPE`) and the
underlying `ResearchClaim` alone is preserved, never forced into a
`MetricObservation`. `CUSTOMER_CONCENTRATION` is deliberately NOT
included: no existing `ChangeFamily` value is specific enough to it
(`REVENUE_MIX`/`CUSTOMER_CHURN` are adjacent but not equivalent) and
adding one is out of this slice's scope -- a real, concrete example of
"if no approved family exists, preserve the ResearchClaim but mark it
unsupported," not merely a hypothetical.

**Fail-closed, verified quotation, never inference-by-omission.** A
development is accepted only when EVERY required dimension is present
and unambiguous: an allowlisted `metric_type`, a numeric `value`, a real
`Direction` member, a non-blank `unit`, and a `quote` that is a VERBATIM
substring of the real document's own raw text (checked deterministically
here, not trusted from the LLM) -- exactly `EvidenceExtractor`'s own
"never trust an LLM-supplied value directly" discipline, applied to
evidence-span verification instead of chunk-id verification. Any missing
or unverifiable dimension rejects the WHOLE development item (never a
partial `MetricObservation`); the grounding `ResearchClaim` is still
persisted (evidence is never discarded, CLAUDE.md's "preserve negative
evidence"), it simply never reaches Change Discovery.

**Issuer-specific metric identity, represented honestly.**
`is_issuer_specific_definition=True` (required for `metric_type=
"COMPARABLE_SALES"`, since same-store/comparable sales has no
standardized cross-company XBRL concept or GAAP definition) is a plain,
visible field -- not a comparability restriction this module enforces
elsewhere, since `MetricObservationRepository`'s own existing identity
(`metric_id`, `company_id`, ...) already scopes every comparison to one
company; the field exists purely for honest disclosure of what kind of
number this is, never silently treated as cross-company comparable.

**Observed change vs. attributed explanation, kept structurally
separate (the DOW case).** `attribution_claim_ids` on
`DocumentDerivedMetricFact` references OTHER, separately-persisted
`ResearchClaim`s (e.g. "management attributes the decline to normal
seasonality") -- these are NEVER read into `value`/`direction`/`unit`,
and `materialize_metric_observation()` never inspects them at all. A
caller (e.g. `daily_input_acquisition`) may surface them alongside the
resulting `ChangeCandidate`/brief item, but the numeric fact and its
explanation remain two independent, separately-falsifiable records --
management's stated reason is never treated as established causal
truth."""

from __future__ import annotations

import datetime as dt
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional, Protocol, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.change_discovery.comparison_semantics import (
    ComparisonSemanticsLookup,
    ObservationComparisonSemantics,
    PeriodScope,
    ValueKind,
)
from investment_engine.change_discovery.enums import ChangeFamily, Direction
from investment_engine.point_in_time.documents import RawDocumentContent, SourceDocument
from investment_engine.point_in_time.errors import ProvenanceError, TemporalIntegrityError
from investment_engine.point_in_time.metrics import MetricObservation, MetricObservationRepository, MetricValueCategory
from investment_engine.point_in_time.temporal import require_dependent_not_before_dependency, require_timezone_aware
from investment_engine.research.claims import EvidenceReference, ResearchClaim, ResearchClaimRepository

__all__ = [
    "QuantitativeDevelopmentSemanticFn",
    "DevelopmentRejectionReason",
    "RejectedDevelopmentItem",
    "DocumentDerivedMetricFact",
    "DevelopmentExtractionResult",
    "extract_document_derived_facts",
    "materialize_metric_observation",
    "observation_id_for_fact",
    "ALLOWED_METRIC_TYPES",
    "DocumentDerivedMetricFactRepository",
    "InMemoryDocumentDerivedMetricFactRepository",
]

# The one, closed allowlist -- see module docstring. Never extended by an
# LLM's own proposal; extending it is a deliberate, reviewed code change.
ALLOWED_METRIC_TYPES: Mapping[str, tuple[str, ChangeFamily]] = {
    "ORDERS": ("ORDERS", ChangeFamily.ORDERS),
    "BACKLOG": ("BACKLOG", ChangeFamily.BACKLOG),
    "COMPARABLE_SALES": ("COMPARABLE_SALES", ChangeFamily.DEMAND),
    "GUIDANCE": ("GUIDANCE", ChangeFamily.GUIDANCE),
    "CAPACITY": ("CAPACITY", ChangeFamily.CAPACITY),
    "PRICING": ("PRICING", ChangeFamily.PRICING),
    "CAPITAL_ALLOCATION_ACTION": ("CAPITAL_ALLOCATION_ACTION", ChangeFamily.CAPITAL_ALLOCATION),
}
_ISSUER_SPECIFIC_METRIC_TYPES = frozenset({"COMPARABLE_SALES"})


class QuantitativeDevelopmentSemanticFn(Protocol):
    """A caller-injected, opaque LLM-calling function -- its return value
    is completely untrusted, identically to `RawExtractionFn`/
    `StateInceptionSemanticFn`. This codebase never wires a real one."""

    def __call__(self, raw_content: RawDocumentContent) -> Any: ...


class DevelopmentRejectionReason(Enum):
    """Fixed, closed vocabulary -- mirrors `ExtractionRejectionReason`'s
    own shape for a different validation surface."""

    UNSUPPORTED_METRIC_TYPE = "UNSUPPORTED_METRIC_TYPE"
    MISSING_OR_INVALID_VALUE = "MISSING_OR_INVALID_VALUE"
    MISSING_OR_INVALID_DIRECTION = "MISSING_OR_INVALID_DIRECTION"
    MISSING_UNIT = "MISSING_UNIT"
    QUOTE_NOT_VERIFIED = "QUOTE_NOT_VERIFIED"
    INVALID_FIELD_TYPE = "INVALID_FIELD_TYPE"
    CONFIDENCE_OUT_OF_RANGE = "CONFIDENCE_OUT_OF_RANGE"
    INVALID_SEMANTIC_FIELD = "INVALID_SEMANTIC_FIELD"
    """`value_kind`/`period_scope` not in their closed vocabularies, or only one of the two stated."""
    DIRECTION_NOT_APPLICABLE = "DIRECTION_NOT_APPLICABLE"
    """A FLOW_AMOUNT/STOCK_LEVEL value states no change, so it must carry no direction."""


@dataclass(frozen=True)
class RejectedDevelopmentItem:
    index: int
    reason: DevelopmentRejectionReason
    detail: str


@dataclass(frozen=True)
class DocumentDerivedMetricFact:
    """One accepted, fully-verified, allowlisted numeric development.
    `grounding_claim_id` is a REAL, already-persisted `ResearchClaim`
    (constructed by this module alongside this fact, never a dangling
    reference). `prior_value`/`period_label` are `None` when the
    development is a discrete new-event fact (e.g. a buyback
    authorization) rather than a period-over-period comparison --
    missing fields stay missing, never fabricated (module docstring)."""

    fact_id: str
    company_id: str
    security_id: Optional[str]

    metric_type: str
    metric_id: str
    change_family: ChangeFamily

    value: float
    unit: str
    direction: Optional[Direction]
    comparison_basis: Optional[str]
    prior_value: Optional[float]
    period_label: Optional[str]
    is_issuer_specific_definition: bool

    grounding_claim_id: str
    attribution_claim_ids: tuple
    evidence_quote: str
    source_document_version_id: str

    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    confidence: Optional[float]

    run_id: str
    methodology_version: str
    model_name: str
    model_version: str
    prompt_version: str
    input_hash: str

    value_kind: Optional[ValueKind] = None
    """Closed fiscal-period semantics (Corpus V2 -003): stated together with
    `period_scope`, or neither (every pre--003 fact). Compared by
    `comparison_semantics_compatibility`, never interpreted from text."""
    period_scope: Optional[PeriodScope] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "attribution_claim_ids", tuple(self.attribution_claim_ids))
        if self.metric_type not in ALLOWED_METRIC_TYPES:
            raise ValueError(f"metric_type {self.metric_type!r} is not in the allowlist {sorted(ALLOWED_METRIC_TYPES)}")
        if self.value_kind is not None and not isinstance(self.value_kind, ValueKind):
            raise ValueError(f"value_kind must be a ValueKind member or None, got {self.value_kind!r}")
        if self.period_scope is not None and not isinstance(self.period_scope, PeriodScope):
            raise ValueError(f"period_scope must be a PeriodScope member or None, got {self.period_scope!r}")
        if (self.value_kind is None) != (self.period_scope is None):
            raise ValueError("value_kind and period_scope must be stated together, or not at all")
        if self.value_kind in (ValueKind.FLOW_AMOUNT, ValueKind.STOCK_LEVEL):
            if self.direction is not None:
                raise ValueError(f"a {self.value_kind.value} value states no change, so direction must be None")
        elif not isinstance(self.direction, Direction):
            raise ValueError(f"direction must be a Direction member, got {self.direction!r}")
        if not self.unit or not self.unit.strip():
            raise ValueError("unit must be a non-empty string")
        if not self.evidence_quote or not self.evidence_quote.strip():
            raise ValueError("evidence_quote must be a non-empty string")
        require_timezone_aware("publicly_available_at", self.publicly_available_at)
        require_timezone_aware("ingested_at", self.ingested_at)
        require_timezone_aware("recorded_at", self.recorded_at)


@dataclass(frozen=True)
class DevelopmentExtractionResult:
    facts: tuple
    rejected_items: tuple
    model_name: str
    model_version: str
    prompt_version: str
    run_id: str
    methodology_version: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "facts", tuple(self.facts))
        object.__setattr__(self, "rejected_items", tuple(self.rejected_items))


def _validate_confidence(value: Any) -> tuple[bool, Optional[float]]:
    if value is None:
        return True, None
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False, None
    value = float(value)
    return (0.0 <= value <= 1.0), (value if 0.0 <= value <= 1.0 else None)


def _reject(index: int, reason: DevelopmentRejectionReason, detail: str) -> RejectedDevelopmentItem:
    return RejectedDevelopmentItem(index=index, reason=reason, detail=detail)


def extract_document_derived_facts(
    document: SourceDocument,
    *,
    claims: ResearchClaimRepository,
    semantic_fn: QuantitativeDevelopmentSemanticFn,
    as_of: dt.datetime,
    extracted_at: dt.datetime,
    company_id: str,
    security_id: Optional[str],
    run_id: str,
    methodology_version: str,
    model_name: str,
    model_version: str,
    prompt_version: str,
) -> DevelopmentExtractionResult:
    """TYPED INPUT (one already point-in-time-visible `SourceDocument`)
    -> LLM EXTRACTION (`semantic_fn`, opaque, untrusted) -> STRICT
    DETERMINISTIC VALIDATION (this function) -> TYPED OUTPUT
    (`DocumentDerivedMetricFact`, zero or more). Every accepted
    development also produces a real, persisted grounding `ResearchClaim`
    (`category=FACT`) -- evidence is never discarded even when a
    development is rejected for Change Discovery purposes; only the
    numeric-fact promotion is refused."""
    require_timezone_aware("as_of", as_of)
    require_timezone_aware("extracted_at", extracted_at)
    if document.publicly_available_at > as_of:
        raise ProvenanceError(
            f"document {document.document_version_id!r} is not publicly available until "
            f"{document.publicly_available_at}, which is after as_of={as_of}; refusing to extract from a source "
            "that would not yet have been knowable to research at this cutoff"
        )

    # Keyed on the document's CONTENT, not only its id, so corrected or
    # amended content can never share an extraction identity (Corpus V2 -003).
    input_hash = canonical_hash({
        "document_version_id": document.document_version_id, "document_content_hash": document.content_hash,
        "model_name": model_name, "model_version": model_version, "prompt_version": prompt_version,
        "methodology_version": methodology_version,
    })
    started = time.perf_counter()
    raw_output = semantic_fn(document.raw_content)
    latency_ms = (time.perf_counter() - started) * 1000.0

    if not isinstance(raw_output, Mapping) or not isinstance(raw_output.get("developments"), list):
        raise ValueError(
            f"extract_document_derived_facts: semantic_fn must return a mapping with a 'developments' list; got {raw_output!r}"
        )

    document_text = document.raw_content.text
    facts: list[DocumentDerivedMetricFact] = []
    rejected: list[RejectedDevelopmentItem] = []
    seq = 0

    for index, raw_item in enumerate(raw_output["developments"]):
        seq += 1
        if not isinstance(raw_item, Mapping):
            rejected.append(_reject(index, DevelopmentRejectionReason.INVALID_FIELD_TYPE, f"item must be a mapping, got {type(raw_item).__name__}"))
            continue

        metric_type = raw_item.get("metric_type")
        if not isinstance(metric_type, str) or metric_type not in ALLOWED_METRIC_TYPES:
            rejected.append(_reject(
                index, DevelopmentRejectionReason.UNSUPPORTED_METRIC_TYPE,
                f"metric_type {metric_type!r} is not in the allowlist {sorted(ALLOWED_METRIC_TYPES)}",
            ))
            continue

        value = raw_item.get("value")
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            rejected.append(_reject(index, DevelopmentRejectionReason.MISSING_OR_INVALID_VALUE, f"value must be numeric, got {value!r}"))
            continue

        raw_value_kind, raw_period_scope = raw_item.get("value_kind"), raw_item.get("period_scope")
        try:
            value_kind = ValueKind(raw_value_kind) if raw_value_kind is not None else None
            period_scope = PeriodScope(raw_period_scope) if raw_period_scope is not None else None
        except ValueError:
            value_kind = period_scope = None
            raw_value_kind = raw_period_scope = "INVALID"
        if (raw_value_kind is not None or raw_period_scope is not None) and (value_kind is None or period_scope is None):
            rejected.append(_reject(
                index, DevelopmentRejectionReason.INVALID_SEMANTIC_FIELD,
                f"value_kind/period_scope must both be stated from {[k.value for k in ValueKind]} / "
                f"{[p.value for p in PeriodScope]}, or both omitted; got {raw_item.get('value_kind')!r} / "
                f"{raw_item.get('period_scope')!r}",
            ))
            continue

        raw_direction = raw_item.get("direction")
        if value_kind in (ValueKind.FLOW_AMOUNT, ValueKind.STOCK_LEVEL):
            if raw_direction is not None:
                rejected.append(_reject(
                    index, DevelopmentRejectionReason.DIRECTION_NOT_APPLICABLE,
                    f"a {value_kind.value} value states no change, so it must carry no direction; got {raw_direction!r}",
                ))
                continue
            direction = None
        else:
            try:
                direction = Direction(raw_direction) if isinstance(raw_direction, str) else None
            except ValueError:
                direction = None
            if direction is None:
                rejected.append(_reject(index, DevelopmentRejectionReason.MISSING_OR_INVALID_DIRECTION, f"direction must be one of {[d.value for d in Direction]}, got {raw_direction!r}"))
                continue

        unit = raw_item.get("unit")
        if not isinstance(unit, str) or not unit.strip():
            rejected.append(_reject(index, DevelopmentRejectionReason.MISSING_UNIT, "unit is missing, empty, or not a string"))
            continue

        quote = raw_item.get("quote")
        if not isinstance(quote, str) or not quote.strip() or quote not in document_text:
            rejected.append(_reject(
                index, DevelopmentRejectionReason.QUOTE_NOT_VERIFIED,
                "quote is missing, empty, or is not a verbatim substring of the real document text -- never trusted from the LLM alone",
            ))
            continue

        is_valid_confidence, confidence = _validate_confidence(raw_item.get("confidence"))
        if not is_valid_confidence:
            rejected.append(_reject(index, DevelopmentRejectionReason.CONFIDENCE_OUT_OF_RANGE, f"confidence must be null or in [0, 1], got {raw_item.get('confidence')!r}"))
            continue

        prior_value = raw_item.get("prior_value")
        if prior_value is not None and (not isinstance(prior_value, (int, float)) or isinstance(prior_value, bool)):
            rejected.append(_reject(index, DevelopmentRejectionReason.INVALID_FIELD_TYPE, "prior_value must be numeric or absent"))
            continue

        comparison_basis = raw_item.get("comparison_basis")
        if comparison_basis is not None and not isinstance(comparison_basis, str):
            rejected.append(_reject(index, DevelopmentRejectionReason.INVALID_FIELD_TYPE, "comparison_basis must be a string or absent"))
            continue
        period_label = raw_item.get("period_label")
        if period_label is not None and not isinstance(period_label, str):
            rejected.append(_reject(index, DevelopmentRejectionReason.INVALID_FIELD_TYPE, "period_label must be a string or absent"))
            continue

        raw_attribution_quotes = raw_item.get("attribution_quotes", [])
        if not isinstance(raw_attribution_quotes, list):
            rejected.append(_reject(index, DevelopmentRejectionReason.INVALID_FIELD_TYPE, "attribution_quotes must be a list"))
            continue
        verified_attribution_quotes = [q for q in raw_attribution_quotes if isinstance(q, str) and q.strip() and q in document_text]

        metric_id, change_family = ALLOWED_METRIC_TYPES[metric_type]

        claim = ResearchClaim(
            claim_id=f"{run_id}-devclaim-{seq}", run_id=run_id, methodology_version=methodology_version,
            category=MetricValueCategory.FACT, company_id=company_id, security_id=security_id,
            change_candidate_id=None, claim_type=metric_type, claim_text=quote,
            supporting_evidence=(EvidenceReference(source_id=document.document_version_id),), counterevidence=(),
            publicly_available_at=document.publicly_available_at, ingested_at=extracted_at, recorded_at=extracted_at,
            confidence=confidence, falsifier=None, contradicting_claim_ids=(),
            model_name=model_name, model_version=model_version, prompt_version=prompt_version,
            input_hash=input_hash, latency_ms=latency_ms,
        )
        try:
            claims.add(claim)
        except (ProvenanceError, TemporalIntegrityError, ValueError) as exc:
            rejected.append(_reject(index, DevelopmentRejectionReason.INVALID_FIELD_TYPE, f"grounding ResearchClaim rejected: {exc}"))
            continue

        attribution_claim_ids: list[str] = []
        for attr_index, attr_quote in enumerate(verified_attribution_quotes):
            attr_claim = ResearchClaim(
                claim_id=f"{run_id}-devclaim-{seq}-attr-{attr_index}", run_id=run_id, methodology_version=methodology_version,
                category=MetricValueCategory.FACT, company_id=company_id, security_id=security_id,
                change_candidate_id=None, claim_type=f"{metric_type}_ATTRIBUTION", claim_text=attr_quote,
                supporting_evidence=(EvidenceReference(source_id=document.document_version_id),), counterevidence=(),
                publicly_available_at=document.publicly_available_at, ingested_at=extracted_at, recorded_at=extracted_at,
                confidence=None, falsifier=None, contradicting_claim_ids=(),
                model_name=model_name, model_version=model_version, prompt_version=prompt_version,
                input_hash=input_hash, latency_ms=latency_ms,
            )
            claims.add(attr_claim)
            attribution_claim_ids.append(attr_claim.claim_id)

        facts.append(DocumentDerivedMetricFact(
            fact_id=f"{run_id}-devfact-{seq}", company_id=company_id, security_id=security_id,
            metric_type=metric_type, metric_id=metric_id, change_family=change_family,
            value=float(value), unit=unit, direction=direction, comparison_basis=comparison_basis,
            prior_value=float(prior_value) if prior_value is not None else None, period_label=period_label,
            is_issuer_specific_definition=metric_type in _ISSUER_SPECIFIC_METRIC_TYPES,
            grounding_claim_id=claim.claim_id, attribution_claim_ids=tuple(attribution_claim_ids),
            evidence_quote=quote, source_document_version_id=document.document_version_id,
            publicly_available_at=document.publicly_available_at, ingested_at=extracted_at, recorded_at=extracted_at,
            confidence=confidence, run_id=run_id, methodology_version=methodology_version,
            model_name=model_name, model_version=model_version, prompt_version=prompt_version, input_hash=input_hash,
            value_kind=value_kind, period_scope=period_scope,
        ))

    return DevelopmentExtractionResult(
        facts=tuple(facts), rejected_items=tuple(rejected), model_name=model_name, model_version=model_version,
        prompt_version=prompt_version, run_id=run_id, methodology_version=methodology_version,
    )


def observation_id_for_fact(fact_id: str) -> str:
    """The one, fixed, deterministic naming rule both `materialize_metric_observation`
    and `DocumentDerivedMetricFactRepository.for_observation_id` share --
    defined once so the two never drift apart."""
    return f"DOC-{fact_id}"


def materialize_metric_observation(
    fact: DocumentDerivedMetricFact, *, metric_observations: MetricObservationRepository,
    document_derived_facts: "DocumentDerivedMetricFactRepository",
) -> Optional[MetricObservation]:
    """Constructs and persists a real `MetricObservation` (`category=
    FACT`, module docstring) from an already-verified
    `DocumentDerivedMetricFact` -- idempotent (a safe no-op replay,
    exactly `metric_observations_from_xbrl_facts`'s own precedent).
    Never decides materiality/promotion itself -- `ChangeDiscoveryEngine.
    evaluate()` still makes that determination independently once this
    observation exists.

    **Correction (audit M3): the fact is persisted WITH its observation.**
    `MetricObservation` carries only the number; the fact's own `unit` and
    `comparison_basis` are what Change Discovery must compare
    (`comparison_semantics_lookup()`). An observation materialized without
    its fact made those semantics unreachable, so the engine could compare
    a year-over-year figure against a sequential one as if both were plain
    floats. `document_derived_facts` is therefore required: no
    document-derived observation can exist without its typed fact."""
    observation_id = observation_id_for_fact(fact.fact_id)
    if metric_observations.get(observation_id) is not None:
        return None
    observation = MetricObservation(
        observation_id=observation_id, metric_id=fact.metric_id, company_id=fact.company_id,
        category=MetricValueCategory.FACT, reported_value=fact.value,
        effective_at=fact.publicly_available_at, publicly_available_at=fact.publicly_available_at,
        ingested_at=fact.ingested_at, recorded_at=fact.recorded_at, source_id=fact.source_document_version_id,
    )
    metric_observations.add(observation)
    document_derived_facts.add(fact)
    return observation


def comparison_semantics_lookup(document_derived_facts: "DocumentDerivedMetricFactRepository") -> ComparisonSemanticsLookup:
    """The `ComparisonSemanticsLookup` Change Discovery uses (audit M3): a
    document-derived observation's semantics are exactly its fact's own
    typed `unit`/`comparison_basis`; any observation with no fact is
    definition-governed (`None`)."""

    def lookup(observation: MetricObservation) -> Optional[ObservationComparisonSemantics]:
        fact = document_derived_facts.for_observation_id(observation.observation_id)
        if fact is None:
            return None
        return ObservationComparisonSemantics(
            unit=fact.unit, comparison_basis=fact.comparison_basis,
            value_kind=fact.value_kind, period_scope=fact.period_scope,
        )

    return lookup


class DocumentDerivedMetricFactRepository(ABC):
    """The exact point of loss this task's own audit found: `materialize_metric_observation()`
    copies only `reported_value` into the real `MetricObservation` --
    `attribution_claim_ids`/`grounding_claim_id`/`evidence_quote` were
    previously discarded the instant that call returned, since
    `DocumentDerivedMetricFact` was never persisted anywhere past
    acquisition time. This repository closes that gap -- a small,
    permanent, JUDGMENT-adjacent evidence-linkage record, never a Thesis
    Watch signal, never a ChangeCandidate field, never mutated once
    written."""

    @abstractmethod
    def add(self, fact: DocumentDerivedMetricFact) -> None: ...

    @abstractmethod
    def get(self, fact_id: str) -> Optional[DocumentDerivedMetricFact]: ...

    @abstractmethod
    def for_observation_id(self, observation_id: str) -> Optional[DocumentDerivedMetricFact]:
        """The one query the Attention layer actually needs: given the
        `MetricObservation.observation_id` a real, already-persisted
        `ChangeCandidate.current_state` carries, find the fact (if any)
        that produced it."""


class InMemoryDocumentDerivedMetricFactRepository(DocumentDerivedMetricFactRepository):
    def __init__(self) -> None:
        self._by_fact_id: dict[str, DocumentDerivedMetricFact] = {}

    def add(self, fact: DocumentDerivedMetricFact) -> None:
        if fact.fact_id in self._by_fact_id:
            raise ValueError(f"fact_id {fact.fact_id!r} already exists; facts are permanent")
        self._by_fact_id[fact.fact_id] = fact

    def get(self, fact_id: str) -> Optional[DocumentDerivedMetricFact]:
        return self._by_fact_id.get(fact_id)

    def for_observation_id(self, observation_id: str) -> Optional[DocumentDerivedMetricFact]:
        for fact in self._by_fact_id.values():
            if observation_id_for_fact(fact.fact_id) == observation_id:
                return fact
        return None
