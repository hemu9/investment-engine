"""Shared synthetic fixtures for the Corpus V2 -003 tests. Every document,
announcement and price here is invented; no Corpus V2 company's real
document, release, price or outcome is used anywhere in these tests."""

from __future__ import annotations

import datetime as dt
import json

from investment_engine.evaluation.corpus_v2.availability import (
    Announcement,
    AnnouncementRepresentation,
    AvailabilityEvidence,
    AvailabilityEvidenceKind,
    RepresentationKind,
)
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding
from investment_engine.evaluation.corpus_v2.extraction import (
    EXTRACTION_PROMPT_003,
    EXTRACTOR_CONFIG_004,
    ProviderOutcome,
    ProviderResult,
    extract_document,
)
from investment_engine.evaluation.corpus_v2.runtime import RuntimeAttestation

BINDING = PreregistrationBinding("CORPUS-V2-PREREGISTRATION-TEST", "a" * 40, "b" * 64, "e" * 64, "9" * 64)
OTHER_BINDING = PreregistrationBinding("CORPUS-V2-PREREGISTRATION-OTHER", "c" * 40, "d" * 64, "f" * 64, "8" * 64)
TEST_RUNTIME = RuntimeAttestation(
    processing_manifest_sha256="e" * 64, transport_manifest_sha256="0" * 64, git_head_commit=None, git_processing_tree=None,
    dirty_paths=(), python_version="3", platform="test", anthropic_sdk_version=None,
    attested_at=dt.datetime(2026, 10, 3, tzinfo=dt.timezone.utc),
)
"""An unverified runtime: acceptable only under non-primary bindings."""

ITEM_2_02 = AvailabilityEvidenceKind.ITEM_2_02_ANNOUNCEMENT_STATEMENT
EDGAR = AvailabilityEvidenceKind.EDGAR_ACCEPTANCE
CHANNEL = AvailabilityEvidenceKind.ISSUER_CHANNEL_PUBLICATION


def utc(year, month, day, hour=0, minute=0, second=0) -> dt.datetime:
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


def exhibit(rep_id="EX", number="EX-99.1", amendment=False) -> AnnouncementRepresentation:
    return AnnouncementRepresentation(
        representation_id=rep_id, kind=RepresentationKind.SEC_ITEM_2_02_EXHIBIT,
        source_locator=f"https://www.sec.gov/Archives/edgar/data/0/{rep_id}.htm", exhibit_number=number,
        is_amendment_or_reissue=amendment,
    )


def ir_release(rep_id="IR", amendment=False) -> AnnouncementRepresentation:
    return AnnouncementRepresentation(
        representation_id=rep_id, kind=RepresentationKind.ISSUER_IR_RELEASE,
        source_locator=f"https://investors.example.com/{rep_id}", is_amendment_or_reissue=amendment,
    )


def evidence(evidence_id, kind, *, instant=None, date=None, zone=None, rep=None) -> AvailabilityEvidence:
    return AvailabilityEvidence(
        evidence_id=evidence_id, kind=kind, source_locator=f"metadata:{evidence_id}", instant=instant, date=date,
        stated_zone=zone, representation_id=rep,
    )


ISSUER_CIK = 1000001


def announcement(
    announcement_id, *, statement=None, statement_date=None, acceptance=None, ir_at=None, ir_date=None, company="ACME",
    accession=None, representations=None, filer_cik=ISSUER_CIK,
) -> Announcement:
    """A results announcement with an EX-99.1 copy ("EX") and, when `ir_at`
    or `ir_date` is given, an IR copy ("IR")."""
    reps = list(representations) if representations is not None else [exhibit()]
    items = []
    if statement is not None or statement_date is not None:
        items.append(evidence("S", ITEM_2_02, instant=statement, date=statement_date))
    if acceptance is not None:
        items.append(evidence("A", EDGAR, instant=acceptance, rep="EX"))
    if ir_at is not None or ir_date is not None:
        if representations is None:
            reps.append(ir_release())
        items.append(evidence("P", CHANNEL, instant=ir_at, date=ir_date, rep="IR"))
    return Announcement(
        announcement_id=announcement_id, company_id=company, edgar_accession=accession or f"0000000000-26-{announcement_id}",
        filer_cik=filer_cik, representations=tuple(reps), evidence=tuple(items),
    )


class ScriptedProvider:
    """Returns one scripted response; counts calls. Never contacts a model."""

    provider_id = "scripted-test-provider"

    def __init__(self, items, *, result=None):
        self._items = items
        self._result = result
        self.calls = 0

    def call(self, request):
        self.calls += 1
        if self._result is not None:
            return self._result
        return ProviderResult(outcome=ProviderOutcome.RESPONSE, raw_response={
            "id": "msg_test", "model": EXTRACTOR_CONFIG_004.model_id, "stop_reason": "end_turn",
            "content": [{"type": "text", "text": json.dumps({"developments": self._items})}],
            "usage": {"input_tokens": 100, "output_tokens": 10},
        })


def record_extraction(store, text, items, *, result=None, config=EXTRACTOR_CONFIG_004):
    """Runs the real frozen extractor against a scripted provider, recording
    the terminal outcome in `store` exactly as a live run would."""
    clock = iter(utc(2026, 10, 3, 0, 0, s) for s in range(60))
    return extract_document(
        document_text=text, prompt=EXTRACTION_PROMPT_003, config=config, provider=ScriptedProvider(items, result=result),
        store=store, clock=lambda: next(clock), sleep=lambda seconds: None,
    )


def comparable_sales_item(value, quote):
    numeral = f"{abs(value):g}"
    return {
        "metric_type": "COMPARABLE_SALES", "value_kind": "RATE_OF_CHANGE", "unit": "PERCENT", "comparison_basis": "YOY",
        "period_scope": "QUARTER", "scope": "CONSOLIDATED", "stated_numeral": numeral, "scale": "NONE", "value": value,
        "direction": "INCREASE" if value > 0 else "DECREASE" if value < 0 else "UNCHANGED", "quote": quote,
    }
