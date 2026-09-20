"""The Inside/Outside View Comparator, per docs/ENGINE_SPEC.md §29, §33.7,
§81.18.

Two structurally distinct paths, matching §29's explicit split:

    OUTSIDE VIEW STATUS = INSUFFICIENT_REFERENCE_CLASS
        -> DETERMINISTIC PASS-THROUGH, no model call at all.

    OUTSIDE VIEW STATUS = SELECTED
        -> RESOLVE the exact ReferenceClassSpecification (never selected,
           substituted, invented, or altered -- there is no parameter
           through which a caller or a model could supply one)
        -> LLM SEMANTIC COMPARISON (self._semantic_fn -- opaque, untrusted)
        -> STRICT DETERMINISTIC VALIDATION (this module -- deterministic,
           no LLM)
        -> TYPED InsideOutsideComparison (comparison.py)

This is the one narrow semantic-comparison role §29 permits: classifying
whether a company-specific causal thesis agrees or disagrees with
historical base-rate statistics is a semantic judgment, not an arithmetic
one (a `ResearchSynthesis` produces no probability or score to average or
threshold against, by design), so no deterministic numeric rule could
decide `AGREEMENT` vs. `DISAGREEMENT` without inventing an arbitrary
comparison methodology. This role never recomputes, re-derives, or
restates either source record's own reasoning or statistics; it only
classifies the relationship between them.

A disagreement's inside-view reference must be a `SynthesisFinding.
finding_id`, or a causal-edge id already carried by the synthesis's own
findings/disagreements (`supporting_causal_edge_ids`/`causal_edge_id`) --
resolvable with no `CausalAnalysisRepository` dependency, since the
synthesis carries these inline; the bare `synthesis_id` is never
sufficiently specific. Its outside-view reference identifies a real
`CandidateClassResult.class_id` and a real, named statistic actually
defined for that candidate -- never the statistic's numeric value, which
stays solely on the immutable `ReferenceClassSelectionResult`. An
intentionally unscoped result (one omitting `company_id`/`security_id`)
is never a silent wildcard: it is comparable only via an explicit
`context_research_synthesis_id` binding on the resolved specification.
"""

from __future__ import annotations

import datetime as dt
import re
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional, Protocol

from investment_engine._immutable import canonical_hash
from investment_engine.inside_outside_view.comparison import (
    ComparisonDisagreement,
    ComparisonState,
    InsideOutsideComparison,
    InsideOutsideComparisonRepository,
    OutsideStatistic,
)
from investment_engine.inside_outside_view.errors import InsideOutsideComparisonValidationError
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.reference_class import (
    CandidateClassResult,
    ReferenceClassSelectionResult,
    ReferenceClassSelectionResultRepository,
    ReferenceClassSpecification,
    ReferenceClassSpecificationRepository,
    SelectionStatus,
)
from investment_engine.research import ResearchSynthesis, ResearchSynthesisRepository

_TOP_LEVEL_ALLOWED_KEYS = frozenset({"comparison_state", "rationale", "disagreements", "unresolved_questions", "cited_source_ids"})
_DISAGREEMENT_ALLOWED_KEYS = frozenset({"description", "inside_reference_id", "outside_candidate_class_id", "outside_statistic"})
_MODEL_ALLOWED_COMPARISON_STATES = frozenset({"AGREEMENT", "DISAGREEMENT"})
_MODEL_ALLOWED_OUTSIDE_STATISTICS = frozenset(s.value for s in OutsideStatistic)
_OUTSIDE_STATISTIC_ACCESSORS = {
    OutsideStatistic.SAMPLE_SIZE: lambda c: c.sample_size,
    OutsideStatistic.SUCCESS_RATE: lambda c: c.success_rate,
    OutsideStatistic.MEDIAN_OUTCOME: lambda c: c.median_outcome,
    OutsideStatistic.DISPERSION: lambda c: c.dispersion,
}

# §29/§81.18: no BUY/SELL/HOLD, sizing, expected-value estimate,
# Validated-Asymmetry classification, or scenario probability may appear
# anywhere in this role's output -- the same word-boundary denylist
# discipline every Phase 5 role already applies to its own free text.
_DISALLOWED_FREE_TEXT_TERMS = frozenset(
    {"buy", "sell", "hold", "undervalued", "overvalued", "recommendation", "conviction", "attractive",
     "investment signal", "price target", "position sizing", "position size", "expected return",
     "portfolio weight", "research score", "validation score", "thesis score", "buy probability",
     "conviction score", "validated asymmetry", "scenario probability"}
)
_DISALLOWED_FREE_TEXT_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(term) for term in _DISALLOWED_FREE_TEXT_TERMS) + r")\b", re.IGNORECASE
)


class InsideOutsideComparisonSemanticFn(Protocol):
    """A caller-injected, opaque LLM-calling function. Its return value is
    completely untrusted. Only ever invoked on the `SELECTED` path — never
    for `INSUFFICIENT_REFERENCE_CLASS`."""

    def __call__(self, inputs: "InsideOutsideComparisonInputs") -> Any: ...


@dataclass(frozen=True)
class InsideOutsideComparisonInputs:
    """The complete, explicit, already-point-in-time-and-association-valid
    input set passed to the semantic function: the real `ResearchSynthesis`
    (inside view), the real `ReferenceClassSelectionResult` (outside view),
    and the real `ReferenceClassSpecification` resolved deterministically
    through the result's own `reference_class_query_id` — supplied SOLELY
    so the model can interpret the outside view's meaning
    (`reference_question`/`outcome_definition`/`success_definition`/
    `outcome_resolution_rule`), never to let it select a different
    specification (there is no field here through which one could be
    substituted) or recompute the result's own statistics."""

    research_synthesis: ResearchSynthesis
    reference_class_selection_result: ReferenceClassSelectionResult
    reference_class_specification: ReferenceClassSpecification


class ComparisonRejectionReason(Enum):
    UNKNOWN_FIELD = "UNKNOWN_FIELD"
    INVALID_FIELD_TYPE = "INVALID_FIELD_TYPE"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    INVENTED_SOURCE_ID = "INVENTED_SOURCE_ID"
    INVALID_STATISTIC = "INVALID_STATISTIC"
    STATISTIC_UNAVAILABLE = "STATISTIC_UNAVAILABLE"
    DISALLOWED_FREE_TEXT = "DISALLOWED_FREE_TEXT"


@dataclass(frozen=True)
class RejectedItem:
    index: int
    kind: str  # "disagreement" | "cited_source_id"
    reason: ComparisonRejectionReason
    detail: str


@dataclass(frozen=True)
class InsideOutsideComparisonResult:
    comparison: InsideOutsideComparison
    rejected_items: tuple[RejectedItem, ...]

    model_name: Optional[str]
    model_version: Optional[str]
    prompt_version: Optional[str]
    input_hash: Optional[str]
    latency_ms: Optional[float]


def _contains_disallowed_term(*texts: Optional[str]) -> bool:
    for text in texts:
        if text and _DISALLOWED_FREE_TEXT_PATTERN.search(text):
            return True
    return False


def _validate_top_level(raw_output: Any) -> dict[str, Any]:
    if not isinstance(raw_output, Mapping):
        raise InsideOutsideComparisonValidationError(f"comparison output must be a mapping, got {type(raw_output).__name__}")
    unknown = set(raw_output.keys()) - _TOP_LEVEL_ALLOWED_KEYS
    if unknown:
        raise InsideOutsideComparisonValidationError(
            f"comparison output has unrecognized top-level field(s) {sorted(unknown)}; only "
            f"{sorted(_TOP_LEVEL_ALLOWED_KEYS)} are permitted — this role classifies a relationship, it does "
            "not select a specification, recompute a statistic, or produce a recommendation/score/sizing field"
        )

    raw_state = raw_output.get("comparison_state")
    if raw_state not in _MODEL_ALLOWED_COMPARISON_STATES:
        raise InsideOutsideComparisonValidationError(
            f"'comparison_state' must be one of {sorted(_MODEL_ALLOWED_COMPARISON_STATES)}, got {raw_state!r} — "
            "INSUFFICIENT_REFERENCE_CLASS is a deterministic pass-through this role never produces itself"
        )

    rationale = raw_output.get("rationale")
    if not isinstance(rationale, str) or not rationale.strip():
        raise InsideOutsideComparisonValidationError("'rationale' must be a non-empty string")

    disagreements_raw = raw_output.get("disagreements")
    if not isinstance(disagreements_raw, list):
        raise InsideOutsideComparisonValidationError(f"'disagreements' must be a list, got {type(disagreements_raw).__name__}")

    unresolved_questions = raw_output.get("unresolved_questions", [])
    if not isinstance(unresolved_questions, list) or not all(isinstance(q, str) and q for q in unresolved_questions):
        raise InsideOutsideComparisonValidationError("'unresolved_questions' must be a list of non-empty strings")

    cited_source_ids_raw = raw_output.get("cited_source_ids", [])
    if not isinstance(cited_source_ids_raw, list) or not all(isinstance(s, str) for s in cited_source_ids_raw):
        raise InsideOutsideComparisonValidationError("'cited_source_ids' must be a list of strings")

    if _contains_disallowed_term(rationale, *unresolved_questions):
        raise InsideOutsideComparisonValidationError(
            "output contains a disallowed investment-conclusion/hidden-decision-shaped term — this role "
            "classifies a relationship between two already-computed views, it does not trade, score, or size"
        )

    if raw_state == "AGREEMENT" and disagreements_raw:
        raise InsideOutsideComparisonValidationError(
            "comparison_state='AGREEMENT' but 'disagreements' is non-empty — AGREEMENT and a recorded "
            "disagreement are mutually exclusive"
        )
    if raw_state == "DISAGREEMENT" and not disagreements_raw:
        raise InsideOutsideComparisonValidationError(
            "comparison_state='DISAGREEMENT' but 'disagreements' is empty — a disagreement must cite at least "
            "one concrete inside-view/outside-view pairing, never an unsubstantiated claim"
        )

    return {
        "comparison_state": raw_state, "rationale": rationale, "disagreements_raw": disagreements_raw,
        "unresolved_questions": tuple(unresolved_questions), "cited_source_ids_raw": tuple(cited_source_ids_raw),
    }


def _validate_disagreement(
    raw: Any, *, index: int, valid_disagreement_inside_ids: set,
    candidate_results_by_id: Mapping[str, CandidateClassResult],
) -> tuple[Optional[dict], list[RejectedItem]]:
    rejections: list[RejectedItem] = []

    def reject(reason: ComparisonRejectionReason, detail: str) -> tuple[None, list[RejectedItem]]:
        rejections.append(RejectedItem(index=index, kind="disagreement", reason=reason, detail=detail))
        return None, rejections

    if not isinstance(raw, Mapping):
        return reject(ComparisonRejectionReason.INVALID_FIELD_TYPE, f"disagreement must be a mapping, got {type(raw).__name__}")
    unknown = set(raw.keys()) - _DISAGREEMENT_ALLOWED_KEYS
    if unknown:
        return reject(ComparisonRejectionReason.UNKNOWN_FIELD, f"unrecognized field(s) {sorted(unknown)}")

    description = raw.get("description")
    if not isinstance(description, str) or not description.strip():
        return reject(ComparisonRejectionReason.MISSING_REQUIRED_FIELD, "'description' must be a non-empty string")
    if _contains_disallowed_term(description):
        return reject(ComparisonRejectionReason.DISALLOWED_FREE_TEXT, "contains a disallowed investment-conclusion-shaped term")

    # §29/§81.18: a real SynthesisFinding.finding_id or an already-carried
    # causal-edge id -- never the bare synthesis_id, which is not
    # sufficiently specific to ground a disagreement.
    inside_reference_id = raw.get("inside_reference_id")
    if not isinstance(inside_reference_id, str) or inside_reference_id not in valid_disagreement_inside_ids:
        return reject(ComparisonRejectionReason.INVENTED_SOURCE_ID, f"inside_reference_id {inside_reference_id!r} is not a SynthesisFinding.finding_id or a causal-edge id already carried by the supplied ResearchSynthesis")

    # §29/§81.18: a real CandidateClassResult.class_id and a real, named
    # statistic actually defined on that specific candidate -- never the
    # statistic's numeric value, which is never accepted from raw output
    # at all (there is no field for it in the allowlist).
    outside_candidate_class_id = raw.get("outside_candidate_class_id")
    candidate_result = candidate_results_by_id.get(outside_candidate_class_id) if isinstance(outside_candidate_class_id, str) else None
    if candidate_result is None:
        return reject(ComparisonRejectionReason.INVENTED_SOURCE_ID, f"outside_candidate_class_id {outside_candidate_class_id!r} is not part of the supplied ReferenceClassSelectionResult's candidate_results")

    raw_statistic = raw.get("outside_statistic")
    if raw_statistic not in _MODEL_ALLOWED_OUTSIDE_STATISTICS:
        return reject(ComparisonRejectionReason.INVALID_STATISTIC, f"outside_statistic must be one of {sorted(_MODEL_ALLOWED_OUTSIDE_STATISTICS)}, got {raw_statistic!r}")
    outside_statistic = OutsideStatistic(raw_statistic)
    if _OUTSIDE_STATISTIC_ACCESSORS[outside_statistic](candidate_result) is None:
        return reject(ComparisonRejectionReason.STATISTIC_UNAVAILABLE, f"outside_statistic {raw_statistic!r} is not defined (None) for candidate class {outside_candidate_class_id!r}")

    return {
        "description": description, "inside_reference_id": inside_reference_id,
        "outside_candidate_class_id": outside_candidate_class_id, "outside_statistic": outside_statistic,
    }, rejections


class InsideOutsideViewComparator:
    """Classifies the relationship (§29) between an existing
    `ResearchSynthesis` and an existing `ReferenceClassSelectionResult`.
    Never produces either one; never recomputes their statistics or
    reasoning; never queries a repository for candidates itself — both
    ids are supplied explicitly by the caller."""

    def __init__(
        self, *, comparisons: InsideOutsideComparisonRepository, syntheses: ResearchSynthesisRepository,
        specifications: ReferenceClassSpecificationRepository, results: ReferenceClassSelectionResultRepository,
        semantic_fn: InsideOutsideComparisonSemanticFn,
    ) -> None:
        self._comparisons = comparisons
        self._syntheses = syntheses
        self._specifications = specifications
        self._results = results
        self._semantic_fn = semantic_fn

    def compare(
        self, *, research_synthesis_id: str, reference_class_selection_result_id: str,
        as_of: dt.datetime, detected_at: dt.datetime, run_id: str, methodology_version: str,
        model_name: str, model_version: str, prompt_version: str,
    ) -> InsideOutsideComparisonResult:
        require_timezone_aware("as_of", as_of)
        require_timezone_aware("detected_at", detected_at)

        synthesis = self._syntheses.get(research_synthesis_id)
        if synthesis is None:
            raise InsideOutsideComparisonValidationError(
                f"research_synthesis_id {research_synthesis_id!r} does not reference an existing ResearchSynthesis"
            )
        result = self._results.get(reference_class_selection_result_id)
        if result is None:
            raise InsideOutsideComparisonValidationError(
                f"reference_class_selection_result_id {reference_class_selection_result_id!r} does not reference "
                "an existing ReferenceClassSelectionResult"
            )
        # §81.18: the comparator must deterministically resolve the exact
        # ReferenceClassSpecification through the result's own
        # reference_class_query_id -- there is no parameter here through
        # which a caller (or a model) could select, substitute, invent, or
        # alter which specification applies.
        specification = self._specifications.get(result.reference_class_query_id)
        if specification is None:
            raise InsideOutsideComparisonValidationError(
                f"ReferenceClassSelectionResult {result.selection_result_id!r} references reference_class_query_id "
                f"{result.reference_class_query_id!r}, which does not reference an existing ReferenceClassSpecification"
            )

        # §81.18: entity/security correspondence -- an explicit
        # cross-company or cross-security pairing is invalid and must be
        # rejected outright, never semantically interpreted, regardless of
        # any context_research_synthesis_id binding.
        if result.company_id is not None and result.company_id != synthesis.company_id:
            raise InsideOutsideComparisonValidationError(
                f"ReferenceClassSelectionResult {result.selection_result_id!r}'s company_id {result.company_id!r} "
                f"does not match ResearchSynthesis {synthesis.synthesis_id!r}'s company_id {synthesis.company_id!r} "
                "-- a cross-company comparison is invalid"
            )
        if result.security_id is not None and synthesis.security_id is not None and result.security_id != synthesis.security_id:
            raise InsideOutsideComparisonValidationError(
                f"ReferenceClassSelectionResult {result.selection_result_id!r}'s security_id {result.security_id!r} "
                f"does not match ResearchSynthesis {synthesis.synthesis_id!r}'s security_id {synthesis.security_id!r} "
                "-- a cross-security comparison is invalid"
            )
        # §81.18: a `None` company_id or security_id on the reference-class
        # side is never a silent wildcard -- an intentionally unscoped
        # result is comparable only via an explicit context_research_
        # synthesis_id binding to this exact synthesis_id.
        if result.company_id is None or result.security_id is None:
            if specification.context_research_synthesis_id != synthesis.synthesis_id:
                raise InsideOutsideComparisonValidationError(
                    f"ReferenceClassSelectionResult {result.selection_result_id!r} omits company_id and/or "
                    f"security_id (an intentionally unscoped reference class); its specification "
                    f"{specification.reference_class_query_id!r}'s context_research_synthesis_id "
                    f"({specification.context_research_synthesis_id!r}) must be explicitly set to the exact "
                    f"synthesis_id being compared ({synthesis.synthesis_id!r}) for an unscoped result to be "
                    "comparable at all"
                )

        # §81.18: point-in-time integrity -- none of the three referenced
        # records may contain information later than the comparison's own
        # as_of, including the resolved specification.
        if synthesis.as_of_time > as_of:
            raise InsideOutsideComparisonValidationError(
                f"ResearchSynthesis {synthesis.synthesis_id!r} is not valid until {synthesis.as_of_time}, which "
                f"is after as_of={as_of}"
            )
        if result.as_of_time > as_of:
            raise InsideOutsideComparisonValidationError(
                f"ReferenceClassSelectionResult {result.selection_result_id!r} is not valid until "
                f"{result.as_of_time}, which is after as_of={as_of}"
            )
        if specification.as_of_time > as_of:
            raise InsideOutsideComparisonValidationError(
                f"ReferenceClassSpecification {specification.reference_class_query_id!r} is not valid until "
                f"{specification.as_of_time}, which is after as_of={as_of}"
            )

        company_id = synthesis.company_id
        security_id = synthesis.security_id

        if result.status is SelectionStatus.INSUFFICIENT_REFERENCE_CLASS:
            # §29/§81.18: deterministic pass-through -- no model call, no
            # disagreements, no grounding, no model metadata.
            comparison = InsideOutsideComparison(
                comparison_id=f"{run_id}-comparison", run_id=run_id, methodology_version=methodology_version,
                company_id=company_id, security_id=security_id,
                research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id,
                comparison_state=ComparisonState.INSUFFICIENT_REFERENCE_CLASS,
                rationale=(
                    f"Deterministic pass-through: ReferenceClassSelectionResult {result.selection_result_id!r} "
                    "reported INSUFFICIENT_REFERENCE_CLASS (no preregistered candidate had any eligible, "
                    "outcome-resolved historical case) -- there is no outside-view statistic to compare the "
                    "inside view against, so no semantic comparison was performed."
                ),
                disagreements=(), unresolved_questions=(), grounded_source_ids=(),
                as_of_time=as_of, detected_at=detected_at, ingested_at=detected_at, recorded_at=detected_at,
            )
            self._comparisons.add(comparison)
            return InsideOutsideComparisonResult(
                comparison=comparison, rejected_items=(),
                model_name=None, model_version=None, prompt_version=None, input_hash=None, latency_ms=None,
            )

        # SELECTED path: the one narrow semantic-comparison role §29
        # permits. Canonicalize the actual inputs AND the hash from the
        # same sorted-by-stable-id sequences (the lesson the Adversarial
        # Analyst's own round-2 correction established).
        sorted_candidate_class_ids = tuple(sorted(c.class_id for c in result.candidate_results))
        sorted_finding_ids = tuple(sorted(f.finding_id for f in synthesis.findings))
        sorted_synthesis_disagreement_ids = tuple(sorted(d.disagreement_id for d in synthesis.disagreements))

        input_hash = canonical_hash({
            "research_synthesis_id": synthesis.synthesis_id,
            "reference_class_selection_result_id": result.selection_result_id,
            "reference_class_query_id": specification.reference_class_query_id,
            "success_rule_id": specification.success_rule_id,
            "finding_ids": list(sorted_finding_ids),
            "synthesis_disagreement_ids": list(sorted_synthesis_disagreement_ids),
            "candidate_class_ids": list(sorted_candidate_class_ids),
        })

        inputs = InsideOutsideComparisonInputs(
            research_synthesis=synthesis, reference_class_selection_result=result, reference_class_specification=specification,
        )
        started = time.perf_counter()
        raw_output = self._semantic_fn(inputs)
        latency_ms = (time.perf_counter() - started) * 1000.0

        parsed = _validate_top_level(raw_output)

        # §29/§81.18: a disagreement's inside-view reference must be a
        # SynthesisFinding.finding_id or a causal-edge id already carried
        # by the synthesis's own findings/disagreements -- never the bare
        # synthesis_id, which is not sufficiently specific.
        valid_disagreement_inside_ids = (
            set(sorted_finding_ids)
            | {edge_id for f in synthesis.findings for edge_id in f.supporting_causal_edge_ids}
            | {d.causal_edge_id for d in synthesis.disagreements}
        )
        candidate_results_by_id = {c.class_id: c for c in result.candidate_results}

        disagreements: list[ComparisonDisagreement] = []
        rejected: list[RejectedItem] = []
        for index, raw_disagreement in enumerate(parsed["disagreements_raw"]):
            outcome, item_rejections = _validate_disagreement(
                raw_disagreement, index=index, valid_disagreement_inside_ids=valid_disagreement_inside_ids,
                candidate_results_by_id=candidate_results_by_id,
            )
            rejected.extend(item_rejections)
            if outcome is None:
                continue
            disagreements.append(ComparisonDisagreement(
                disagreement_id=f"{run_id}-disagreement-{index + 1}",
                description=outcome["description"], inside_reference_id=outcome["inside_reference_id"],
                outside_candidate_class_id=outcome["outside_candidate_class_id"], outside_statistic=outcome["outside_statistic"],
            ))

        # `cited_source_ids` is the general, free-form grounding mechanism
        # (used chiefly by AGREEMENT, which has no structured disagreement
        # pairing) -- its valid universe is broader than a disagreement's
        # own strict inside/outside pairing.
        cited_source_ids: list[str] = []
        valid_grounded_ids = (
            {synthesis.synthesis_id} | set(sorted_finding_ids) | set(sorted_synthesis_disagreement_ids)
            | valid_disagreement_inside_ids | {result.selection_result_id} | set(sorted_candidate_class_ids)
            | {specification.reference_class_query_id, specification.success_rule_id}
        )
        for index, source_id in enumerate(parsed["cited_source_ids_raw"]):
            if source_id not in valid_grounded_ids:
                rejected.append(RejectedItem(
                    index=index, kind="cited_source_id", reason=ComparisonRejectionReason.INVENTED_SOURCE_ID,
                    detail=f"{source_id!r} is not part of the supplied ResearchSynthesis, ReferenceClassSelectionResult, or its specification",
                ))
                continue
            cited_source_ids.append(source_id)

        # A DISAGREEMENT claim backed by zero surviving (real) disagreements
        # after itemized validation is exactly as unsubstantiated as one
        # that started empty -- never turn an uncertain inference into a
        # stored fact (CLAUDE.md).
        if parsed["comparison_state"] == "DISAGREEMENT" and not disagreements:
            raise InsideOutsideComparisonValidationError(
                "comparison_state='DISAGREEMENT' but every supplied disagreement was rejected (invented "
                "reference id, unavailable statistic, malformed shape, or disallowed text) -- no substantiated "
                "disagreement remains"
            )

        # Statistic names are not ids drawn from a referenced record (the
        # same four names exist on every CandidateClassResult) -- only the
        # class_id half of a disagreement's outside reference is a
        # groundable id; the statistic's numeric value is never copied in.
        grounded_source_ids = tuple(sorted(
            set(cited_source_ids) | {d.inside_reference_id for d in disagreements} | {d.outside_candidate_class_id for d in disagreements}
        ))

        comparison_state = ComparisonState.AGREEMENT if parsed["comparison_state"] == "AGREEMENT" else ComparisonState.DISAGREEMENT

        comparison = InsideOutsideComparison(
            comparison_id=f"{run_id}-comparison", run_id=run_id, methodology_version=methodology_version,
            company_id=company_id, security_id=security_id,
            research_synthesis_id=synthesis.synthesis_id, reference_class_selection_result_id=result.selection_result_id,
            comparison_state=comparison_state, rationale=parsed["rationale"],
            disagreements=tuple(disagreements), unresolved_questions=parsed["unresolved_questions"],
            grounded_source_ids=grounded_source_ids,
            as_of_time=as_of, detected_at=detected_at, ingested_at=detected_at, recorded_at=detected_at,
            model_name=model_name, model_version=model_version, prompt_version=prompt_version,
            input_hash=input_hash, latency_ms=latency_ms,
        )
        self._comparisons.add(comparison)

        return InsideOutsideComparisonResult(
            comparison=comparison, rejected_items=tuple(rejected),
            model_name=model_name, model_version=model_version, prompt_version=prompt_version,
            input_hash=input_hash, latency_ms=latency_ms,
        )
