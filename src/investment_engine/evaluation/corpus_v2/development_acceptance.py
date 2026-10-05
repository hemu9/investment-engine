"""The DEVELOPMENT acceptance of the -004 primary pipeline, run only on the ten
excluded Corpus V1 companies. It never touches any Corpus V2 company.

**Phase A: acquisition, with no model call.** Live SEC EDGAR captures for the
excluded issuers over a DEVELOPMENT window (2026-01-01 to 2026-06-01) are run
through the frozen acquisition boundary:

- metadata;
- Item 2.02 statements;
- the first-two slots;
- K=4 baselines;
- bodies.

It reports:

- every announcement and whether it re-derives from its captures;
- every slot with its availability envelope and event-session check;
- every chosen body.

**Phase B: extraction.** The frozen -004 extractor runs on every slot's target
body, and on the baselines of the bridge companies (DOW, HON, MCD). The
pass criteria, written before any live call:

- **A1.** Every target extraction reaches a SUCCEEDED terminal record.
- **A2.** Each known answer is materialized in the -004 text with the
  expected form and value:
  - HON Q4 FY2025 orders: +23 YOY_ORGANIC;
  - MCD comparable sales: 5.7 (Q4 FY2025) and 3.8 (Q1 FY2026);
  - DOW Q4 FY2025 pricing: -8 YOY and -3 SEQUENTIAL.
- **A3.** MCD's Q1 FY2026 case, built entirely from acquisition records,
  yields a COMPARABLE 5.7 -> 3.8 COMPARABLE_SALES candidate that is PENDING /
  NEEDS_RESEARCH. Read from the SEC Item 2.02 exhibit (HIGH evidence), it is
  SCREENED_IN.
- **A4.** A full rerun makes zero provider calls.

Records go to a local DEVELOPMENT store (`data/corpus_v2_004_dev`), never to
the primary durable store. The committed summary carries identities, hashes,
dispositions and usage.

Run: `.venv/bin/python -m investment_engine.evaluation.corpus_v2.development_acceptance --acquire|--extract [--write-summary]`
(with `PYTHONPATH=src`; `--extract` needs `ANTHROPIC_API_KEY`)."""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

from investment_engine.evaluation.corpus_v2.acquisition.captures import acquisition_stream
from investment_engine.evaluation.corpus_v2.acquisition.collector import (
    AcquisitionPlan,
    capture_bodies,
    capture_metadata,
    case_documents,
    load_announcements,
    load_slots,
    record_baseline_selection,
    record_slots,
    rederive_announcement,
)
from investment_engine.evaluation.corpus_v2.availability import SlotStatus
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding
from investment_engine.evaluation.corpus_v2.cases import run_corpus_v2_case_engine
from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_004,
    ExtractionAttempt,
    ExtractionStatus,
    ItemDisposition,
    derive_validated_extraction,
    extract_document,
)
from investment_engine.evaluation.corpus_v2.nyse_calendar import nyse_trading_calendar
from investment_engine.evaluation.corpus_v2.records import RecordStore
from investment_engine.evaluation.corpus_v2.runtime import attest_runtime
from investment_engine.evaluation.corpus_v2.screening import screen_candidate
from investment_engine.evaluation.historical_case import CaseEvidenceProvenance, EvaluationPartition

__all__ = [
    "DEVELOPMENT_ONLY_BINDING",
    "DEV_COMPANIES",
    "KNOWN_ANSWERS",
    "run_development_acquisition",
    "run_development_extraction",
    "main",
]

_REPO_ROOT = Path(__file__).resolve().parents[4]
DEV_STORE_ROOT = _REPO_ROOT / "data" / "corpus_v2_004_dev"
SUMMARY_PATH = Path(__file__).with_name("development_acceptance_004.json")

DEVELOPMENT_ONLY_BINDING = PreregistrationBinding(
    "DEVELOPMENT-ACCEPTANCE-NOT-A-PREREGISTRATION", "0" * 40, "0" * 64, "0" * 64, "0" * 64,
)
"""Visibly non-frozen: never issued by `binding_for`, so no primary artifact
can carry it."""

DEV_COMPANIES = {
    "AMGN": 318154, "DOW": 1751788, "HD": 354950, "HON": 773840, "JNJ": 200406, "JPM": 19617, "MCD": 63908,
    "TRV": 86312, "UNH": 731766, "WMT": 104169,
}
"""The ten excluded Corpus V1 companies (CIKs from SEC company_tickers.json)."""
CASE_COMPANIES = ("DOW", "HON", "MCD")
DEV_WINDOW_START = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
DEV_WINDOW_END = dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc)

KNOWN_ANSWERS: tuple[tuple[str, int, str, tuple[str, str, str, str], float], ...] = (
    # (company, slot, metric_type, form, value)
    ("HON", 1, "ORDERS", ("RATE_OF_CHANGE", "PERCENT", "YOY_ORGANIC", "QUARTER"), 23.0),
    ("MCD", 1, "COMPARABLE_SALES", ("RATE_OF_CHANGE", "PERCENT", "YOY", "QUARTER"), 5.7),
    ("MCD", 2, "COMPARABLE_SALES", ("RATE_OF_CHANGE", "PERCENT", "YOY", "QUARTER"), 3.8),
    ("DOW", 1, "PRICING", ("RATE_OF_CHANGE", "PERCENT", "YOY", "QUARTER"), -8.0),
    ("DOW", 1, "PRICING", ("RATE_OF_CHANGE", "PERCENT", "SEQUENTIAL", "QUARTER"), -3.0),
)
_PASSED_CHECKS = (ItemDisposition.MATERIALIZED, ItemDisposition.NOT_SELECTED, ItemDisposition.CLAIM_ONLY)


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _plan(company_id: str) -> AcquisitionPlan:
    return AcquisitionPlan(company_id=company_id, issuer_cik=DEV_COMPANIES[company_id], window_start=DEV_WINDOW_START,
                           window_end=DEV_WINDOW_END)


def _require_development_only() -> None:
    from investment_engine.evaluation.corpus_v2.preregistration_003 import VALIDATION_ISSUERS, selection_draw_003

    draw = selection_draw_003()
    forbidden = set(draw.validation_selected_company_ids) | set(draw.unallocated_reserve_company_ids)
    if forbidden & set(DEV_COMPANIES) or {cik for cik, _ in VALIDATION_ISSUERS.values()} & set(DEV_COMPANIES.values()):
        raise RuntimeError("the DEVELOPMENT companies overlap the Corpus V2 draw")


def run_development_acquisition(*, store: RecordStore, transport, clock=_utc_now) -> dict:
    _require_development_only()
    calendar = nyse_trading_calendar()
    companies = {}
    for company_id in DEV_COMPANIES:
        plan = _plan(company_id)
        capture_metadata(binding=DEVELOPMENT_ONLY_BINDING, plan=plan, store=store, transport=transport)
        record_slots(binding=DEVELOPMENT_ONLY_BINDING, plan=plan, store=store, recorded_at=clock())
        slots = load_slots(store, company_id, DEVELOPMENT_ONLY_BINDING)
        for number, (_, slot) in sorted(slots.items()):
            if slot.status is SlotStatus.BODY_SELECTED:
                record_baseline_selection(binding=DEVELOPMENT_ONLY_BINDING, plan=plan, store=store, slot_number=number)
        capture_bodies(binding=DEVELOPMENT_ONLY_BINDING, plan=plan, store=store, transport=transport)
        records = store.records(acquisition_stream(DEVELOPMENT_ONLY_BINDING, company_id))
        announcements = []
        for record, announcement in sorted(load_announcements(store, company_id, DEVELOPMENT_ONLY_BINDING).values(),
                                            key=lambda pair: pair[1].edgar_accession):
            envelope = announcement.envelope()
            announcements.append({
                "accession": announcement.edgar_accession, "earliest": envelope.earliest.isoformat() if envelope.earliest else None,
                "latest": envelope.latest.isoformat() if envelope.latest else None, "precision": envelope.precision.value,
                "item_2_02_statement": record.payload["item_2_02_statement"],
                "permitted_copies": [r.exhibit_number for r in announcement.representations],
                "unread_document_types": sorted({d["doc_type"] for d in record.payload["unread_documents"]}),
                "rederives_from_captures": rederive_announcement(
                    store=store, binding=DEVELOPMENT_ONLY_BINDING, company_id=company_id, issuer_cik=plan.issuer_cik,
                    announcement_record=record,
                ) == announcement,
            })
        uninterpretable = [
            {"accession": r.payload["accession"], "reason": r.payload["reason"]} for r in records if r.kind == "ANNOUNCEMENT_UNINTERPRETABLE"
        ]
        slot_rows = []
        for number, (record, slot) in sorted(slots.items()):
            s_e = calendar.first_session_at_or_after(slot.announcement_earliest)
            s_l = calendar.first_session_at_or_after(slot.announcement_latest)
            row = {
                "slot_number": number, "accession": slot.announcement_id, "status": slot.status.value,
                "earliest": slot.announcement_earliest.isoformat(), "latest": slot.announcement_latest.isoformat(),
                "precision": slot.announcement_precision.value, "t_eval": slot.t_eval.isoformat() if slot.t_eval else None,
                "body_representation_id": slot.body_representation_id,
                "event_session_from_earliest": s_e.isoformat() if s_e else None,
                "event_session_from_latest": s_l.isoformat() if s_l else None,
                "outcome_session_ambiguous": s_e != s_l,
            }
            if slot.status is SlotStatus.BODY_SELECTED:
                target, baselines = case_documents(binding=DEVELOPMENT_ONLY_BINDING, store=store, company_id=company_id, slot_number=number)
                row.update(target_text_sha256=target.content_hash, target_text_length=len(target.text),
                           baselines=[b.document_version_id for b in baselines])
            slot_rows.append(row)
        companies[company_id] = {
            "issuer_cik": plan.issuer_cik, "announcements": announcements, "uninterpretable": uninterpretable, "slots": slot_rows,
            "captures": sum(1 for r in records if r.kind == "CAPTURE"),
        }
    selected = [s for c in companies.values() for s in c["slots"]]
    return {
        "window": [DEV_WINDOW_START.isoformat(), DEV_WINDOW_END.isoformat()],
        "companies": companies,
        "totals": {
            "announcements": sum(len(c["announcements"]) for c in companies.values()),
            "announcements_rederived": sum(a["rederives_from_captures"] for c in companies.values() for a in c["announcements"]),
            "announcements_with_item_2_02_date": sum(bool(a["item_2_02_statement"]) for c in companies.values() for a in c["announcements"]),
            "uninterpretable": sum(len(c["uninterpretable"]) for c in companies.values()),
            "slots": len(selected),
            "slots_body_selected": sum(s["status"] == SlotStatus.BODY_SELECTED.value for s in selected),
            "slots_outcome_session_ambiguous": sum(s["outcome_session_ambiguous"] for s in selected),
        },
    }


def _documents_for(store: RecordStore, company_id: str, with_baselines: bool):
    documents = []
    for number, (_, slot) in sorted(load_slots(store, company_id, DEVELOPMENT_ONLY_BINDING).items()):
        if slot.status is not SlotStatus.BODY_SELECTED:
            continue
        target, baselines = case_documents(binding=DEVELOPMENT_ONLY_BINDING, store=store, company_id=company_id, slot_number=number)
        documents.append((number, target, baselines if with_baselines else ()))
    return documents


def run_development_extraction(
    *, acquisition_store: RecordStore, extraction_store: RecordStore, provider, clock=_utc_now, workers: int = 4,
) -> dict:
    _require_development_only()
    runtime = attest_runtime().to_json_dict()
    jobs, seen = [], set()
    for company_id in DEV_COMPANIES:
        for number, target, baselines in _documents_for(acquisition_store, company_id, company_id in CASE_COMPANIES):
            for role, document in (("TARGET", target), *(("BASELINE", b) for b in baselines)):
                if document.content_hash not in seen:
                    seen.add(document.content_hash)
                    jobs.append((company_id, number, role, document))

    def run(job):
        company_id, number, role, document = job
        outcome = extract_document(
            document_text=document.text, prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_004, provider=provider,
            store=extraction_store, clock=clock, runtime=runtime,
        )
        row = {
            "company_id": company_id, "slot_number": number, "role": role, "document_version_id": document.document_version_id,
            "content_sha256": document.content_hash, "identity": outcome.identity, "status": outcome.status.value,
            "terminal_record_hash": outcome.terminal_record.record_hash, "provider_calls_this_run": outcome.provider_calls_made,
            "terminal_reason": outcome.terminal_record.payload["reason"],
            "cost_estimate_usd_this_run": sum(a.cost_estimate_usd or 0 for a in outcome.attempts_this_run),
        }
        if outcome.succeeded_attempt is not None:
            attempt = outcome.succeeded_attempt
            row.update(usage=dict(attempt.usage), cost_estimate_usd=attempt.cost_estimate_usd, request_id=attempt.request_id,
                       stop_reason=attempt.stop_reason)
        # The identity's whole recorded attempt history (not only this run's), so a replay reports the live evidence.
        recorded = [
            ExtractionAttempt.from_json_dict(r.payload["attempt"])
            for r in extraction_store.records(outcome.terminal_record.stream) if r.kind == "ATTEMPT_FINISHED"
        ]
        row["attempts"] = [
            {"attempt_number": a.attempt_number, "status": a.status.value,
             "failure_kind": a.failure_kind.value if a.failure_kind else None, "stop_reason": a.stop_reason,
             "usage": dict(a.usage), "cost_estimate_usd": a.cost_estimate_usd, "completed_at": a.completed_at.isoformat()}
            for a in recorded
        ]
        return row

    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(run, jobs))
    calls = sum(r["provider_calls_this_run"] for r in rows)
    a1 = all(r["status"] == ExtractionStatus.SUCCEEDED.value for r in rows if r["role"] == "TARGET")

    known = []
    for company_id, number, metric, form, value in KNOWN_ANSWERS:
        documents = {n: t for n, t, _ in _documents_for(acquisition_store, company_id, False)}
        passed = False
        if number in documents:
            derived = derive_validated_extraction(
                store=extraction_store, document_version_id=documents[number].document_version_id, document_text=documents[number].text,
                binding=DEVELOPMENT_ONLY_BINDING,
            )
            passed = derived.validated is not None and any(
                item.disposition in _PASSED_CHECKS and item.metric_type == metric and item.form == form
                and item.value is not None and abs(item.value - value) < 1e-9
                for item in derived.validated.items
            )
        known.append({"company_id": company_id, "slot_number": number, "metric_type": metric, "form": list(form), "value": value,
                      "passed": passed})

    a3 = {"passed": False}
    mcd = {n: (t, b) for n, t, b in _documents_for(acquisition_store, "MCD", True)}
    if 2 in mcd:
        target, baselines = mcd[2]
        engine_run = run_corpus_v2_case_engine(
            binding=DEVELOPMENT_ONLY_BINDING, case_id="DEV-ACCEPTANCE-004-MCD-SLOT-2", company_id="MCD", target=target,
            baselines=baselines, t_eval=target.available_at, extraction_store=extraction_store, processed_at=clock(),
            partition=EvaluationPartition.DEVELOPMENT, evidence_provenance=CaseEvidenceProvenance.GENUINE_HISTORICAL,
        )
        summary = []
        if engine_run.run_result is not None:
            for outcome in engine_run.run_result.run_result.change_discovery_outcomes:
                candidate = engine_run.change_candidates.get(outcome.candidate_id)
                screening = screen_candidate(DEVELOPMENT_ONLY_BINDING, engine_run.case_id, candidate)
                summary.append({
                    "metric_id": candidate.metric_id, "status": candidate.status.value,
                    "materiality_status": candidate.materiality_status.value,
                    "comparability_status": candidate.comparability_status.value,
                    "prior": candidate.prior_state.reported_value if candidate.prior_state else None,
                    "current": candidate.current_state.reported_value if candidate.current_state else None,
                    "evidence_quality": candidate.evidence_quality.value, "screen": screening.disposition.value,
                })
        a3 = {
            "passed": any(
                c["metric_id"] == "COMPARABLE_SALES" and c["comparability_status"] == "COMPARABLE" and c["prior"] is not None
                and abs(c["prior"] - 5.7) < 1e-9 and abs(c["current"] - 3.8) < 1e-9 and c["status"] == "PENDING"
                and c["materiality_status"] == "NEEDS_RESEARCH" and c["screen"] == "SCREENED_IN"
                for c in summary
            ),
            "candidates": summary,
        }
    return {
        "prompt_id": EXTRACTION_PROMPT_003.prompt_id, "prompt_sha256": EXTRACTION_PROMPT_003.prompt_sha256,
        "model_id": EXTRACTOR_CONFIG_004.model_id, "parameters": EXTRACTOR_CONFIG_004.output_affecting_parameters(),
        "documents": rows, "provider_calls_this_run": calls,
        "criteria": {"A1_all_target_extractions_succeeded": a1, "A2_known_answers": all(k["passed"] for k in known),
                     "A3_mcd_case_from_acquisition": a3["passed"]},
        "known_answers": known, "mcd_case": a3,
        "recorded_attempts": sum(len(r["attempts"]) for r in rows),
        "recorded_cost_estimate_usd": round(sum(a["cost_estimate_usd"] or 0 for r in rows for a in r["attempts"]), 4),
        "cost_estimate_usd_this_run": round(sum(r["cost_estimate_usd_this_run"] for r in rows), 4),
    }


def main(argv: list[str]) -> int:
    acquisition_store = RecordStore(DEV_STORE_ROOT / "acquisition")
    result: dict = {}
    if SUMMARY_PATH.exists():
        result = json.loads(SUMMARY_PATH.read_text())
    if "--acquire" in argv:
        from investment_engine.evaluation.corpus_v2.acquisition.transport import HttpTransport

        result["acquisition"] = run_development_acquisition(store=acquisition_store, transport=HttpTransport())
        result["acquisition_completed_at"] = _utc_now().isoformat()
        print(json.dumps(result["acquisition"]["totals"], indent=1))
    if "--extract" in argv:
        from investment_engine.evaluation.corpus_v2.provider import AnthropicMessagesProvider

        extraction_store = RecordStore(DEV_STORE_ROOT / "extraction")
        provider = AnthropicMessagesProvider()
        first = run_development_extraction(acquisition_store=acquisition_store, extraction_store=extraction_store, provider=provider)
        second = run_development_extraction(acquisition_store=acquisition_store, extraction_store=extraction_store, provider=provider)
        first["criteria"]["A4_rerun_made_zero_provider_calls"] = second["provider_calls_this_run"] == 0
        first["rerun_provider_calls"] = second["provider_calls_this_run"]
        result["extraction"] = first
        result["extraction_completed_at"] = _utc_now().isoformat()
        print(json.dumps({k: first[k] for k in ("provider_calls_this_run", "rerun_provider_calls", "criteria", "known_answers",
                                                "recorded_attempts", "recorded_cost_estimate_usd", "cost_estimate_usd_this_run")},
                         indent=1))
    if "--write-summary" in argv:
        SUMMARY_PATH.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    criteria = result.get("extraction", {}).get("criteria", {})
    return 0 if all(criteria.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
