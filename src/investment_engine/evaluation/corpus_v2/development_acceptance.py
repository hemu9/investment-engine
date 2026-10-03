"""The RFC-required DEVELOPMENT live acceptance test for the frozen Corpus V2
-003 extractor, run only on the already-exposed Corpus V1 releases
(`data/corpus_v1/`), never on any Corpus V2 company's document.

The pass criteria below were written before any live call and are frozen
with the preregistration:

- A1: every DEVELOPMENT release yields a successful, structurally valid
  extraction within the frozen retry rule (no EXTRACTION_FAILED).
- A2: each known answer (the curated, quote-verified DEVELOPMENT facts the
  document-derived bridge was built on) is reported and passes every
  deterministic check with the expected value kind, unit, basis, period and
  value.
- A3: replaying MCD Q4 FY2025 -> Q1 FY2026 through the real Corpus V2 case
  runner yields a COMPARABLE COMPARABLE_SALES comparison of 5.7 -> 3.8, with
  no §21 materiality claim. (These Corpus V1 copies carry role-less legacy
  source types, so the screen must report EVIDENCE_NOT_HIGH; the HIGH path
  is covered by the offline tests.)
- A4: running the whole test again makes zero provider calls (the
  no-duplicate-call invariant, live).

Every attempt is recorded, immutably, in the gitignored extraction store;
the committed summary carries identities, hashes, dispositions and usage.

Run: `.venv/bin/python -m investment_engine.evaluation.corpus_v2.development_acceptance`
(with `PYTHONPATH=src` and `ANTHROPIC_API_KEY` in the environment)."""

from __future__ import annotations

import datetime as dt
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding
from investment_engine.evaluation.corpus_v2.cases import CaseDocument, run_corpus_v2_case_engine
from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_003,
    ExtractionStatus,
    FileExtractionStore,
    ItemDisposition,
    content_sha256,
    extract_document,
    validate_extraction,
)
from investment_engine.evaluation.corpus_v2.screening import screen_candidate
from investment_engine.evaluation.historical_case import CaseEvidenceProvenance, EvaluationPartition

__all__ = ["KNOWN_ANSWERS", "DEVELOPMENT_ONLY_BINDING", "run_development_acceptance", "main"]

_REPO_ROOT = Path(__file__).resolve().parents[4]
CORPUS_V1_MANIFEST = _REPO_ROOT / "data" / "corpus_v1" / "manifest.json"
CORPUS_V1_TEXT_ROOT = _REPO_ROOT / "data" / "corpus_v1" / "final_text"
EXTRACTION_STORE_ROOT = _REPO_ROOT / "data" / "corpus_v2_extractions"
SUMMARY_PATH = Path(__file__).with_name("development_acceptance_003.json")

KNOWN_ANSWERS: tuple[tuple[str, str, str, str, str, str, float], ...] = (
    # (document, metric_type, value_kind, unit, basis, period_scope, value)
    ("HON-Q4FY2025-EARNINGS_RELEASE", "ORDERS", "RATE_OF_CHANGE", "PERCENT", "YOY_ORGANIC", "QUARTER", 23.0),
    ("MCD-Q4FY2025-EARNINGS_RELEASE", "COMPARABLE_SALES", "RATE_OF_CHANGE", "PERCENT", "YOY", "QUARTER", 5.7),
    ("MCD-Q1FY2026-EARNINGS_RELEASE", "COMPARABLE_SALES", "RATE_OF_CHANGE", "PERCENT", "YOY", "QUARTER", 3.8),
    ("DOW-Q4FY2025-EARNINGS_RELEASE", "PRICING", "RATE_OF_CHANGE", "PERCENT", "YOY", "QUARTER", -8.0),
    ("DOW-Q4FY2025-EARNINGS_RELEASE", "PRICING", "RATE_OF_CHANGE", "PERCENT", "SEQUENTIAL", "QUARTER", -3.0),
)
_PASSED_CHECKS = (ItemDisposition.MATERIALIZED, ItemDisposition.NOT_SELECTED, ItemDisposition.CLAIM_ONLY)

DEVELOPMENT_ONLY_BINDING = PreregistrationBinding("DEVELOPMENT-ACCEPTANCE-NOT-A-PREREGISTRATION", "0" * 40, "0" * 64)
"""A visibly non-frozen binding for DEVELOPMENT screen records only. It is
never issued by `binding_for`, so no primary artifact can carry it."""


def _documents(only: tuple[str, ...] = ()) -> list[dict]:
    manifest = json.loads(CORPUS_V1_MANIFEST.read_text())["documents"]
    rows = []
    for entry in manifest:
        if only and entry["document_version_id"] not in only:
            continue
        text = (CORPUS_V1_TEXT_ROOT / entry["document_path"]).read_text(encoding="utf-8")
        rows.append({**entry, "text": text})
    return rows


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def run_development_acceptance(*, provider, store, only: tuple[str, ...] = (), workers: int = 4) -> dict:
    documents = _documents(only)

    def extract(row):
        return row, extract_document(
            document_text=row["text"], prompt=EXTRACTION_PROMPT_003, config=EXTRACTOR_CONFIG_003, provider=provider,
            store=store, clock=_utc_now,
        )

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(extract, documents))

    per_document, validated_by_id = [], {}
    for row, outcome in results:
        entry = {
            "document_version_id": row["document_version_id"], "content_sha256": content_sha256(row["text"]),
            "extraction_identity": outcome.identity, "status": outcome.status.value,
            "provider_calls_this_run": outcome.provider_calls_made,
            "reused_recorded_success": outcome.reused_recorded_success,
            "attempts_recorded": len(store.attempts(outcome.identity)),
        }
        if outcome.status is ExtractionStatus.SUCCEEDED:
            attempt = outcome.succeeded_attempt
            validated = validate_extraction(attempt.parsed_output, row["text"], identity=outcome.identity)
            validated_by_id[row["document_version_id"]] = validated
            entry.update(
                usage=dict(attempt.usage), cost_estimate_usd=attempt.cost_estimate_usd, served_model=attempt.served_model,
                request_id=attempt.request_id,
                items=[
                    {
                        "metric_type": item.metric_type, "disposition": item.disposition.value, "reason": item.reason.value,
                        "form": list(item.form) if item.form else None, "value": item.value, "quote": item.item.get("quote"),
                    }
                    for item in validated.items
                ],
                materialized=[dict(d) for d in validated.developments],
            )
        per_document.append(entry)

    a1 = all(e["status"] == ExtractionStatus.SUCCEEDED.value for e in per_document)

    known = []
    for doc_id, metric, kind, unit, basis, period, value in KNOWN_ANSWERS:
        validated = validated_by_id.get(doc_id)
        found = validated is not None and any(
            item.disposition in _PASSED_CHECKS and item.metric_type == metric
            and item.form == (kind, unit, basis, period) and item.value is not None and abs(item.value - value) < 1e-9
            for item in validated.items
        )
        if only and doc_id not in only:
            continue
        known.append({"document": doc_id, "metric_type": metric, "form": [kind, unit, basis, period], "value": value, "passed": found})
    a2 = all(k["passed"] for k in known)

    a3 = None
    if {"MCD-Q4FY2025-EARNINGS_RELEASE", "MCD-Q1FY2026-EARNINGS_RELEASE"} <= set(validated_by_id):
        rows = {r["document_version_id"]: r for r in documents}

        def case_document(doc_id):
            row = rows[doc_id]
            return CaseDocument(
                document_version_id=doc_id, company_id="MCD", source_type=row["source_type"],
                source_locator=row["source_locator"], text=row["text"],
                available_at=dt.datetime.fromisoformat(row["publicly_available_at"]),
            )

        baseline, target = case_document("MCD-Q4FY2025-EARNINGS_RELEASE"), case_document("MCD-Q1FY2026-EARNINGS_RELEASE")
        run = run_corpus_v2_case_engine(
            case_id="DEV-ACCEPTANCE-MCD-Q1FY2026", company_id="MCD", target=target, baselines=(baseline,),
            t_eval=target.available_at,
            validated_by_content_hash={baseline.content_hash: validated_by_id[baseline.document_version_id],
                                       target.content_hash: validated_by_id[target.document_version_id]},
            processed_at=_utc_now(), extraction_model_version=EXTRACTOR_CONFIG_003.model_id,
            extraction_prompt_version=f"{EXTRACTION_PROMPT_003.prompt_id}@{EXTRACTION_PROMPT_003.prompt_sha256}",
            partition=EvaluationPartition.DEVELOPMENT, evidence_provenance=CaseEvidenceProvenance.GENUINE_HISTORICAL,
        )
        candidates = [run.change_candidates.get(o.candidate_id) for o in run.run_result.run_result.change_discovery_outcomes]
        comps = [c for c in candidates if c.metric_id == "COMPARABLE_SALES"]
        summary = []
        for c in candidates:
            screening = screen_candidate(DEVELOPMENT_ONLY_BINDING, "DEV", c)
            summary.append({
                "metric_id": c.metric_id, "status": c.status.value, "materiality_status": c.materiality_status.value,
                "comparability_status": c.comparability_status.value,
                "prior": c.prior_state.reported_value if c.prior_state else None,
                "current": c.current_state.reported_value if c.current_state else None,
                "evidence_quality": c.evidence_quality.value, "screen": screening.disposition.value,
                "screen_reason": screening.reason.value,
            })
        passed = any(
            c.comparability_status.value == "COMPARABLE" and c.prior_state is not None
            and abs(c.prior_state.reported_value - 5.7) < 1e-9 and abs(c.current_state.reported_value - 3.8) < 1e-9
            and c.materiality_status.value == "NEEDS_RESEARCH" and c.status.value == "PENDING"
            for c in comps
        ) and all(s["screen_reason"] == "EVIDENCE_NOT_HIGH" for s in summary if s["metric_id"] == "COMPARABLE_SALES")
        a3 = {"passed": passed, "candidates": summary}

    calls = sum(e["provider_calls_this_run"] for e in per_document)
    return {
        "prompt_id": EXTRACTION_PROMPT_003.prompt_id, "prompt_sha256": EXTRACTION_PROMPT_003.prompt_sha256,
        "model_id": EXTRACTOR_CONFIG_003.model_id, "parameters": EXTRACTOR_CONFIG_003.output_affecting_parameters(),
        "documents_run": len(per_document), "provider_calls_this_run": calls,
        "criteria": {"A1_all_extractions_succeeded": a1, "A2_known_answers": a2, "A3_mcd_replay": a3 and a3["passed"]},
        "known_answers": known, "mcd_replay": a3, "documents": per_document,
        "total_cost_estimate_usd": round(sum(e.get("cost_estimate_usd") or 0 for e in per_document if e["provider_calls_this_run"]), 4),
    }


def main(argv: list[str]) -> int:
    from investment_engine.evaluation.corpus_v2.provider import AnthropicMessagesProvider

    only = tuple(a for a in argv if not a.startswith("--"))
    store = FileExtractionStore(EXTRACTION_STORE_ROOT)
    provider = AnthropicMessagesProvider()
    first = run_development_acceptance(provider=provider, store=store, only=only)
    second = run_development_acceptance(provider=provider, store=store, only=only)
    first["criteria"]["A4_rerun_made_zero_provider_calls"] = second["provider_calls_this_run"] == 0
    first["rerun_provider_calls"] = second["provider_calls_this_run"]
    first["completed_at"] = _utc_now().isoformat()
    if "--write-summary" in argv:
        SUMMARY_PATH.write_text(json.dumps(first, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: first[k] for k in ("prompt_id", "documents_run", "provider_calls_this_run", "rerun_provider_calls", "criteria", "known_answers", "total_cost_estimate_usd")}, indent=1))
    return 0 if all(v for v in first["criteria"].values() if v is not None) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
