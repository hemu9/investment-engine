"""`run_historical_case()`: replays ONE `HistoricalEvaluationCase` through
the real, unmodified `assemble_daily_engine_inputs` -> `run_daily_engine`
pipeline, with `as_of=case.evaluation_date` -- see `historical_case.py`'s
own module docstring for why this alone is already point-in-time-correct
and why no separate "construct state as of T" mechanism is built here."""

from __future__ import annotations

import datetime as dt
from typing import Mapping, Optional, Sequence

from investment_engine.change_discovery import ChangeFamily
from investment_engine.evaluation.historical_case import HistoricalCaseRunResult, HistoricalEvaluationCase
from investment_engine.orchestration.daily_engine import ChangeDiscoveryRequest, ExpectedEventResolutionRequest, run_daily_engine
from investment_engine.orchestration.daily_input_acquisition import (
    QuantitativeDevelopmentSemanticFn,
    UnstructuredEvidenceOutcomeStatus,
    XbrlFetcher,
    assemble_daily_engine_inputs,
)
from investment_engine.point_in_time.documents import SourceDocument
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.research.evidence_extractor import RawExtractionFn

__all__ = ["run_historical_case"]


def run_historical_case(
    case: HistoricalEvaluationCase,
    *,
    repos,
    recorded_at: dt.datetime,
    new_documents: Sequence[SourceDocument] = (),
    document_company_ids: Optional[Mapping[str, str]] = None,
    document_security_ids: Optional[Mapping[str, Optional[str]]] = None,
    extraction_fn: Optional[RawExtractionFn] = None,
    company_ciks: Optional[Mapping[str, int]] = None,
    metric_id_to_change_family: Optional[Mapping[str, ChangeFamily]] = None,
    fetcher: Optional[XbrlFetcher] = None,
    quantitative_development_extraction_fn: Optional[QuantitativeDevelopmentSemanticFn] = None,
    additional_change_discovery_requests: Sequence[ChangeDiscoveryRequest] = (),
    expected_event_resolution_requests: Sequence[ExpectedEventResolutionRequest] = (),
    materiality_rule=None,
    max_baseline_periods: int = 8,
    mode: AsOfMode = AsOfMode.RESEARCH,
) -> HistoricalCaseRunResult:
    """Runs the real production pipeline as of `case.evaluation_date`,
    scoped to `case.company_id`, and freezes the result. `new_documents`/
    `extraction_fn`/`company_ciks`/`metric_id_to_change_family` are the
    SAME caller-supplied inputs `assemble_daily_engine_inputs` already
    takes -- this function invents no second acquisition path. Baseline
    is read directly off the SAME call's own raw extraction output
    (`input_bundle.new_research_claims`, before any Change Discovery/
    Thesis Watch gate), never a second, separately-run extraction.
    `additional_change_discovery_requests` covers the one legitimate gap
    in composing these two real functions for evaluation purposes: a
    caller who seeded a `MetricObservation` pair DIRECTLY (bypassing
    XBRL acquisition, e.g. to demonstrate pipeline mechanics on a
    concept `market_data.py` does not support) must also supply the
    corresponding `ChangeDiscoveryRequest` explicitly, since
    `change_discovery_requests_from_new_observations` only ever sees
    observations that came through `acquire_structured_metrics` itself.

    `mode` defaults to `AsOfMode.RESEARCH` (NOT `run_daily_engine`'s own
    production default, `OPERATIONAL_REPLAY`) -- deliberately, and for a
    reason specific to evaluation: `RESEARCH` gates purely on each
    object's own real `publicly_available_at`, matching "what could a
    diligent researcher have known by T" (this module's own central
    question), whereas `OPERATIONAL_REPLAY` additionally gates on this
    ENGINE's own `recorded_at` (simulating THIS system's ingestion lag).
    A historical corpus ingested once, up front (this module's own
    design, module docstring), necessarily gives every real document one
    shared, later `recorded_at` -- appropriate for `RESEARCH` (evaluating
    against real-world knowability), wrong for `OPERATIONAL_REPLAY`
    (which would then wrongly treat every fact as unknown until the
    corpus-load date, regardless of case). A caller reconstructing a
    genuine day-by-day ingestion timeline may still pass
    `OPERATIONAL_REPLAY` explicitly."""
    bundle = assemble_daily_engine_inputs(
        repos=repos, run_id=case.case_id, methodology_version=case.methodology_version,
        as_of=case.evaluation_date, ingested_at=case.evaluation_date, recorded_at=recorded_at,
        company_ids=(case.company_id,), company_ciks=company_ciks, metric_id_to_change_family=metric_id_to_change_family,
        fetcher=fetcher, new_documents=new_documents, document_company_ids=document_company_ids,
        document_security_ids=document_security_ids, extraction_fn=extraction_fn,
        quantitative_development_extraction_fn=quantitative_development_extraction_fn,
    )

    run_result = run_daily_engine(
        repos=repos, run_id=case.case_id, methodology_version=case.methodology_version,
        as_of=case.evaluation_date, recorded_at=recorded_at, mode=mode, company_id=case.company_id,
        new_research_claims=bundle.new_research_claims,
        change_discovery_requests=bundle.change_discovery_requests + tuple(additional_change_discovery_requests),
        expected_event_resolution_requests=tuple(expected_event_resolution_requests),
        materiality_rule=materiality_rule, max_baseline_periods=max_baseline_periods,
    )

    baseline_claim_texts = tuple(sorted(claim.claim_text for claim in bundle.new_research_claims))

    return HistoricalCaseRunResult(
        case=case, run_result=run_result, input_bundle=bundle,
        baseline_claim_texts=baseline_claim_texts, recorded_at=recorded_at,
    )
