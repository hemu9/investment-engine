"""Synthetic fixtures for Phase 6 (Reference-Class Preregistration and
Selection Integrity) tests.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Mapping, Optional

from investment_engine.reference_class import (
    CaseOutcome,
    HistoricalCase,
    InMemoryCaseOutcomeRepository,
    InMemoryHistoricalCaseRepository,
    InMemoryReferenceClassSelectionResultRepository,
    InMemoryReferenceClassSpecificationRepository,
    MatchingCriterion,
    MatchOperator,
    ReferenceClassCandidateDefinition,
    ReferenceClassSelector,
    ReferenceClassSpecification,
)

__all__ = [
    "utc", "new_reference_class_bundle", "make_specification", "make_candidate", "add_case", "add_outcome",
]


def utc(year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


def new_reference_class_bundle():
    specifications = InMemoryReferenceClassSpecificationRepository()
    cases = InMemoryHistoricalCaseRepository()
    outcomes = InMemoryCaseOutcomeRepository(cases)
    results = InMemoryReferenceClassSelectionResultRepository(specifications)
    selector = ReferenceClassSelector(specifications=specifications, cases=cases, outcomes=outcomes, results=results)
    return {
        "specifications": specifications, "cases": cases, "outcomes": outcomes,
        "results": results, "selector": selector,
    }


def make_candidate(
    class_id: str, *, hierarchy_position: int, criteria: tuple[MatchingCriterion, ...] = (),
    definition: str = "A preregistered candidate reference class.", rationale: str = "Preregistered before any case was examined.",
) -> ReferenceClassCandidateDefinition:
    return ReferenceClassCandidateDefinition(
        class_id=class_id, definition=definition, matching_criteria=criteria,
        hierarchy_position=hierarchy_position, rationale=rationale,
    )


def make_specification(
    bundle, reference_class_query_id: str, *, candidate_classes: tuple[ReferenceClassCandidateDefinition, ...],
    candidate_case_universe: tuple[str, ...],
    company_id: Optional[str] = "COMPANY-1", security_id: Optional[str] = "SEC-1",
    success_definition: str = "Revenue conversion exceeds 20% within 12 months of the event.",
    success_rule_id: str = "fixture-success-rule-v1",
    inclusion_rules: tuple[MatchingCriterion, ...] = (),
    exclusion_rules: tuple[MatchingCriterion, ...] = (),
    required_matching_input_features: tuple[str, ...] = (),
    materiality_threshold: Optional[float] = None,
    preregistered_at: dt.datetime, as_of_time: Optional[dt.datetime] = None,
    **overrides,
) -> ReferenceClassSpecification:
    as_of_time = as_of_time or preregistered_at
    defaults = dict(
        reference_class_query_id=reference_class_query_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id=company_id, security_id=security_id, context_research_synthesis_id=None,
        reference_question="What usually happens to companies after a first hyperscaler win?",
        event_family="FIRST_HYPERSCALER_WIN",
        matching_methodology="Deterministic rule-based matching over preregistered features (§81.8: exact method unresolved beyond this).",
        matching_rule_version="v1",
        candidate_classes=candidate_classes,
        candidate_case_universe=candidate_case_universe,
        inclusion_criteria=("Event is a first disclosed hyperscaler production win.",),
        exclusion_criteria=("Event is a pilot or letter of intent only.",),
        inclusion_rules=inclusion_rules, exclusion_rules=exclusion_rules,
        required_matching_input_features=required_matching_input_features,
        time_window_start=None, time_window_end=None,
        outcome_definition="Revenue attributable to the hyperscaler relationship 12 months after the event.",
        success_definition=success_definition,
        success_rule_id=success_rule_id,
        outcome_horizon_description="12 months from event_time.",
        outcome_resolution_rule="Outcome resolves when the 12-month revenue figure is disclosed.",
        minimum_data_requirements=None, known_limitations=("Small universe of comparable events.",),
        anticipated_biases=("Survivorship: failed candidates may be under-covered by public sources.",),
        materiality_threshold=materiality_threshold,
        preregistered_at=preregistered_at, as_of_time=as_of_time, detected_at=as_of_time, ingested_at=as_of_time, recorded_at=as_of_time,
    )
    defaults.update(overrides)
    specification = ReferenceClassSpecification(**defaults)
    bundle["specifications"].add(specification)
    return specification


def add_case(
    bundle, case_id: str, *, event_time: dt.datetime, matching_inputs: Mapping[str, Any],
    matching_input_publicly_available_at: Optional[dt.datetime] = None, recorded_at: Optional[dt.datetime] = None,
) -> HistoricalCase:
    matching_input_publicly_available_at = matching_input_publicly_available_at or event_time
    recorded_at = recorded_at or matching_input_publicly_available_at
    case = HistoricalCase(
        case_id=case_id, event_time=event_time, matching_inputs=matching_inputs,
        matching_input_publicly_available_at=matching_input_publicly_available_at, recorded_at=recorded_at,
    )
    bundle["cases"].add(case)
    return case


def add_outcome(
    bundle, case_id: str, *, is_success: bool, outcome_metric_value: Optional[float] = None,
    outcome_resolved_at: dt.datetime, success_rule_id: str = "fixture-success-rule-v1", recorded_at: Optional[dt.datetime] = None,
) -> CaseOutcome:
    outcome = CaseOutcome(
        case_id=case_id, success_rule_id=success_rule_id, is_success=is_success, outcome_metric_value=outcome_metric_value,
        outcome_resolved_at=outcome_resolved_at, recorded_at=recorded_at or outcome_resolved_at,
    )
    bundle["outcomes"].add(outcome)
    return outcome
