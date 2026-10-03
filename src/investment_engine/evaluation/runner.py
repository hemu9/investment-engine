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
from investment_engine.evaluation.materiality_provenance import IdentifiedMaterialityRule
from investment_engine.orchestration.daily_engine import (
    ChangeDiscoveryRequest,
    ExpectedEventResolutionRequest,
    RequestOutcomeStatus,
    run_daily_engine,
)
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
    materiality_rule: Optional[IdentifiedMaterialityRule] = None,
    max_baseline_periods: int = 8,
    mode: AsOfMode = AsOfMode.RESEARCH,
    ingested_at: Optional[dt.datetime] = None,
    extraction_model_name: str = "unspecified",
    extraction_model_version: str = "unspecified",
    extraction_prompt_version: str = "unspecified",
    company_securities: Optional[Mapping[str, str]] = None,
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
    `OPERATIONAL_REPLAY` explicitly.

    `materiality_rule` (audit M3): a rule is accepted only as an
    `IdentifiedMaterialityRule`, and its descriptor -- never the callable --
    is recorded on the returned `HistoricalCaseRunResult.materiality_rule`,
    so no run can execute a rule its own artifact does not name. `None`
    (no rule) is Change Discovery's own default: `NEEDS_RESEARCH`, nothing
    MATERIAL. Neither choice is, or is presented as, a canonical production
    materiality rule -- none exists (`materiality_provenance.py`).

    `ingested_at` defaults to `case.evaluation_date` (the DEVELOPMENT
    convention). A caller replaying a case after the fact (Corpus V2 -003)
    passes the real processing time instead, so no operational timestamp is
    ever backdated; under `RESEARCH` mode only public availability gates
    what the run can see. `extraction_model_*`/`extraction_prompt_version`
    pass the extractor's identity through to every document-derived fact
    (DEVELOPMENT keeps the "unspecified" defaults). `company_securities`
    states each company's security explicitly, for a thesis-free run that
    has no ThesisVersion to resolve it from (DEVELOPMENT leaves it unset). A
    Change Discovery outcome REUSED from an earlier run of the same case
    against the same repositories was decided under THAT run's rule, which
    this artifact cannot name, so it is refused rather than reported."""
    if materiality_rule is not None and not isinstance(materiality_rule, IdentifiedMaterialityRule):
        raise TypeError(
            f"materiality_rule must be an IdentifiedMaterialityRule or None, got {materiality_rule!r} -- a bare "
            "callable would leave this run's evaluation artifacts unable to state which materiality rule governed it"
        )
    bundle = assemble_daily_engine_inputs(
        repos=repos, run_id=case.case_id, methodology_version=case.methodology_version,
        as_of=case.evaluation_date, ingested_at=ingested_at if ingested_at is not None else case.evaluation_date,
        recorded_at=recorded_at,
        company_ids=(case.company_id,), company_ciks=company_ciks, metric_id_to_change_family=metric_id_to_change_family,
        fetcher=fetcher, new_documents=new_documents, document_company_ids=document_company_ids,
        document_security_ids=document_security_ids, extraction_fn=extraction_fn,
        quantitative_development_extraction_fn=quantitative_development_extraction_fn,
        model_name=extraction_model_name, model_version=extraction_model_version,
        prompt_version=extraction_prompt_version, company_securities=company_securities,
    )

    run_result = run_daily_engine(
        repos=repos, run_id=case.case_id, methodology_version=case.methodology_version,
        as_of=case.evaluation_date, recorded_at=recorded_at, mode=mode, company_id=case.company_id,
        new_research_claims=bundle.new_research_claims,
        change_discovery_requests=bundle.change_discovery_requests + tuple(additional_change_discovery_requests),
        expected_event_resolution_requests=tuple(expected_event_resolution_requests),
        materiality_rule=materiality_rule.rule if materiality_rule is not None else None,
        max_baseline_periods=max_baseline_periods,
    )

    reused_candidate_ids = sorted(
        o.candidate_id for o in run_result.change_discovery_outcomes if o.outcome is RequestOutcomeStatus.REUSED
    )
    if reused_candidate_ids:
        raise ValueError(
            f"case {case.case_id!r} reused Change Discovery candidate(s) {reused_candidate_ids} that an earlier run of "
            "the same case created against these repositories -- their materiality status was decided under that "
            "run's materiality rule, which this run's artifact cannot name; replay a case against fresh repositories"
        )

    baseline_claim_texts = tuple(sorted(claim.claim_text for claim in bundle.new_research_claims))

    return HistoricalCaseRunResult(
        case=case, run_result=run_result, input_bundle=bundle,
        baseline_claim_texts=baseline_claim_texts, recorded_at=recorded_at,
        materiality_rule=materiality_rule.descriptor if materiality_rule is not None else None,
    )
