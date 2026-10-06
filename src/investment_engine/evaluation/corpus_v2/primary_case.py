"""The only runner of primary -004 cases (F8/F9).

`run_primary_case` takes no document, no text, no extraction and no
processing time. It:

1. requires a primary binding verified in this process;
2. reads the slot's issued `AcquiredCase`, re-verifying the target and every
   baseline against their published acquisition chain;
3. derives every extraction from the binding's primary namespace;
4. replays the engine at the slot's own cutoff, with the actual processing
   time (the real UTC clock) as ingestion and recording time.

Both stores must be clones of the frozen records repository and branch
(`binding.require_primary_store`). Arbitrary caller text, a hand-built
document, a fake provider's extraction, or records from another remote
therefore cannot enter a primary case. `cases.record_case_run` then records
the run only under its acquired case's slot and announcement."""

from __future__ import annotations

import datetime as dt

from investment_engine.evaluation.corpus_v2 import cases
from investment_engine.evaluation.corpus_v2.acquisition.collector import acquired_case_documents
from investment_engine.evaluation.corpus_v2.binding import (
    PreregistrationBinding,
    require_binding,
    require_primary_store,
    verified_runtime,
)
from investment_engine.evaluation.corpus_v2.records import RecordStore
from investment_engine.evaluation.historical_case import CaseEvidenceProvenance, EvaluationPartition

__all__ = ["primary_case_id", "run_primary_case"]


def primary_case_id(binding: PreregistrationBinding, company_id: str, slot_number: int) -> str:
    return f"{binding.preregistration_id}/{company_id}/slot-{slot_number}"


def run_primary_case(
    *, binding: PreregistrationBinding, company_id: str, slot_number: int, acquisition_store: RecordStore,
    extraction_store: RecordStore,
) -> cases.CorpusV2CaseEngineRun:
    require_binding("run_primary_case", binding)
    if not binding.is_primary:
        raise ValueError("run_primary_case runs only primary cases; use run_corpus_v2_case_engine otherwise")
    verified_runtime(binding)
    require_primary_store("run_primary_case (acquisition store)", binding, acquisition_store)
    require_primary_store("run_primary_case (extraction store)", binding, extraction_store)
    acquired = acquired_case_documents(binding=binding, store=acquisition_store, company_id=company_id, slot_number=slot_number)
    return cases._run_engine(
        binding=binding, case_id=primary_case_id(binding, company_id, slot_number), company_id=company_id,
        target=acquired.target.document, baselines=tuple(b.document for b in acquired.baselines), t_eval=acquired.t_eval,
        extraction_store=extraction_store, processed_at=dt.datetime.now(dt.timezone.utc), partition=EvaluationPartition.VALIDATION,
        evidence_provenance=CaseEvidenceProvenance.GENUINE_HISTORICAL, acquired=acquired,
    )
