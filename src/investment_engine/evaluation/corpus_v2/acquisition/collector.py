"""The ordered, append-only acquisition steps for one company (-004 F1).

Each step works under the company stream's lease, syncs the durable store
first, and publishes what it appends:

1. `capture_metadata`. Capture the submissions index (and every older page
   reaching the lookback), then, for each original Item 2.02 8-K not yet
   interpreted, its filing index page and its own primary 8-K document.
   Record an ANNOUNCEMENT (or ANNOUNCEMENT_UNINTERPRETABLE) record from those
   captures alone, then a SUBMISSIONS_VIEW naming every candidate seen.
   A non-200 capture is kept as a capture and retried on a later run.
2. `record_slots`. Apply the frozen first-two rule
   (`availability.build_slot_records`) to the settled announcements only.
   An announcement is settled when its latest availability is at least the
   settle delay before the latest submissions capture. Slots are refused
   while any settled candidate filing is still uninterpreted. A slot is
   never reassigned or refilled.
3. `record_baseline_selection`. Apply the frozen baseline rule
   (`availability.select_baselines`) for a slot.
4. `capture_bodies`. Only now fetch the chosen bodies: each slot's chosen
   copy, and each selected baseline's chosen copy. Every body capture names
   the selection record that authorized it. Under a durable store, that
   record must already be published.

Selection never reads a body, and nothing here reads a price or an outcome.
`case_documents` turns the recorded body captures into the engine's
documents. `rederive_announcement` re-parses an announcement from its
captures for audit."""

from __future__ import annotations

import datetime as dt
import hashlib
from dataclasses import dataclass
from typing import Any, Mapping, Optional, Sequence

from investment_engine.evaluation.corpus_v2.acquisition.captures import (
    CaptureKind,
    _append,
    acquisition_stream,
    capture,
    capture_bytes,
    load_capture,
)
from investment_engine.evaluation.corpus_v2.acquisition.edgar import (
    PARSER_ID,
    EdgarInterpretationError,
    build_announcement,
    candidate_filings,
    filing_index_url,
    item_2_02_statement,
    older_page_urls,
    parse_filing_index,
    parse_submissions,
    parse_submissions_page,
    permitted_exhibit_documents,
    primary_document,
    submissions_url,
)
from investment_engine.evaluation.corpus_v2.acquisition.text import CONVERTER_ID, html_to_text
from investment_engine.evaluation.corpus_v2.availability import (
    Announcement,
    AnnouncementRepresentation,
    AvailabilityEvidence,
    AvailabilityEvidenceKind,
    RepresentationKind,
    SlotRecord,
    SlotStatus,
    SlotUnavailability,
    UnavailabilityReason,
    build_slot_records,
    representation_latest,
    select_baselines,
)
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_binding
from investment_engine.evaluation.corpus_v2.cases import CaseDocument
from investment_engine.evaluation.corpus_v2.records import RecordStore, StoredRecord
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research_timing.timing import EvidenceAvailabilityPrecision

__all__ = [
    "AcquisitionPlan",
    "AcquisitionIncomplete",
    "SlotConflictError",
    "announcement_to_payload",
    "announcement_from_payload",
    "slot_to_payload",
    "slot_from_payload",
    "capture_metadata",
    "record_slots",
    "record_baseline_selection",
    "capture_bodies",
    "record_unavailability",
    "load_announcements",
    "load_slots",
    "case_documents",
    "rederive_announcement",
]


class AcquisitionIncomplete(RuntimeError):
    """A step cannot run yet (a transient capture failure is still pending)."""


class SlotConflictError(RuntimeError):
    pass


@dataclass(frozen=True)
class AcquisitionPlan:
    company_id: str
    issuer_cik: int
    window_start: dt.datetime
    window_end: dt.datetime
    lookback_days: int = 400
    settle_delay: dt.timedelta = dt.timedelta(days=2)
    documents_per_company: int = 2
    baseline_count: int = 4

    def __post_init__(self) -> None:
        require_timezone_aware("window_start", self.window_start)
        require_timezone_aware("window_end", self.window_end)
        if self.window_start >= self.window_end:
            raise ValueError("window_start must precede window_end")

    @property
    def earliest_filing_date(self) -> dt.date:
        return (self.window_start - dt.timedelta(days=self.lookback_days)).date()

    @property
    def latest_filing_date(self) -> dt.date:
        # An after-hours acceptance is filed on a later business day.
        return (self.window_end + dt.timedelta(days=4)).date()


# --- Serialization ----------------------------------------------------------------


def _iso(value: Optional[dt.datetime | dt.date]) -> Optional[str]:
    return value.isoformat() if value is not None else None


def announcement_to_payload(announcement: Announcement) -> dict:
    return {
        "announcement_id": announcement.announcement_id, "company_id": announcement.company_id,
        "edgar_accession": announcement.edgar_accession, "filer_cik": announcement.filer_cik,
        "representations": [
            {"representation_id": r.representation_id, "kind": r.kind.value, "source_locator": r.source_locator,
             "exhibit_number": r.exhibit_number, "is_amendment_or_reissue": r.is_amendment_or_reissue}
            for r in announcement.representations
        ],
        "evidence": [
            {"evidence_id": e.evidence_id, "kind": e.kind.value, "source_locator": e.source_locator, "instant": _iso(e.instant),
             "date": _iso(e.date), "stated_zone": e.stated_zone, "lower_bound_zone": e.lower_bound_zone,
             "representation_id": e.representation_id}
            for e in announcement.evidence
        ],
    }


def announcement_from_payload(payload: Mapping[str, Any]) -> Announcement:
    return Announcement(
        announcement_id=payload["announcement_id"], company_id=payload["company_id"],
        edgar_accession=payload["edgar_accession"], filer_cik=payload["filer_cik"],
        representations=tuple(
            AnnouncementRepresentation(
                representation_id=r["representation_id"], kind=RepresentationKind(r["kind"]), source_locator=r["source_locator"],
                exhibit_number=r["exhibit_number"], is_amendment_or_reissue=r["is_amendment_or_reissue"],
            )
            for r in payload["representations"]
        ),
        evidence=tuple(
            AvailabilityEvidence(
                evidence_id=e["evidence_id"], kind=AvailabilityEvidenceKind(e["kind"]), source_locator=e["source_locator"],
                instant=dt.datetime.fromisoformat(e["instant"]) if e["instant"] else None,
                date=dt.date.fromisoformat(e["date"]) if e["date"] else None, stated_zone=e["stated_zone"],
                lower_bound_zone=e.get("lower_bound_zone"), representation_id=e["representation_id"],
            )
            for e in payload["evidence"]
        ),
    )


def _binding_payload(binding: PreregistrationBinding) -> list:
    return [binding.preregistration_id, binding.commit_sha, binding.content_hash, binding.processing_identity]


def slot_to_payload(slot: SlotRecord) -> dict:
    return {
        "binding": _binding_payload(slot.binding), "company_id": slot.company_id, "slot_number": slot.slot_number,
        "announcement_id": slot.announcement_id, "edgar_accession": slot.edgar_accession,
        "announcement_earliest": _iso(slot.announcement_earliest), "announcement_latest": _iso(slot.announcement_latest),
        "announcement_precision": slot.announcement_precision.value, "status": slot.status.value, "t_eval": _iso(slot.t_eval),
        "body_representation_id": slot.body_representation_id, "body_source_type": slot.body_source_type,
        "representation_latest": [[rep, _iso(latest)] for rep, latest in slot.representation_latest],
        "recorded_at": _iso(slot.recorded_at),
    }


def slot_from_payload(payload: Mapping[str, Any], binding: PreregistrationBinding) -> SlotRecord:
    if payload["binding"] != _binding_payload(binding):
        raise ValueError("the slot record was made under a different preregistration binding")
    return SlotRecord(
        binding=binding, company_id=payload["company_id"], slot_number=payload["slot_number"],
        announcement_id=payload["announcement_id"], edgar_accession=payload["edgar_accession"],
        announcement_earliest=dt.datetime.fromisoformat(payload["announcement_earliest"]),
        announcement_latest=dt.datetime.fromisoformat(payload["announcement_latest"]),
        announcement_precision=EvidenceAvailabilityPrecision(payload["announcement_precision"]),
        status=SlotStatus(payload["status"]),
        t_eval=dt.datetime.fromisoformat(payload["t_eval"]) if payload["t_eval"] else None,
        body_representation_id=payload["body_representation_id"], body_source_type=payload["body_source_type"],
        representation_latest=tuple(
            (rep, dt.datetime.fromisoformat(latest) if latest else None) for rep, latest in payload["representation_latest"]
        ),
        recorded_at=dt.datetime.fromisoformat(payload["recorded_at"]),
    )


# --- Reading the company stream -----------------------------------------------------


def _records(store: RecordStore, plan_or_company) -> tuple[StoredRecord, ...]:
    company = plan_or_company.company_id if isinstance(plan_or_company, AcquisitionPlan) else plan_or_company
    return store.records(acquisition_stream(company))


def load_announcements(store: RecordStore, company_id: str) -> dict[str, tuple[StoredRecord, Announcement]]:
    return {
        r.payload["accession"]: (r, announcement_from_payload(r.payload["announcement"]))
        for r in _records(store, company_id) if r.kind == "ANNOUNCEMENT"
    }


def load_slots(store: RecordStore, company_id: str, binding: PreregistrationBinding) -> dict[int, tuple[StoredRecord, SlotRecord]]:
    return {
        r.payload["slot"]["slot_number"]: (r, slot_from_payload(r.payload["slot"], binding))
        for r in _records(store, company_id) if r.kind == "SLOT"
    }


def _interpreted(records: Sequence[StoredRecord]) -> set:
    return {r.payload["accession"] for r in records if r.kind in ("ANNOUNCEMENT", "ANNOUNCEMENT_UNINTERPRETABLE")}


def _latest_view(records: Sequence[StoredRecord]) -> Optional[StoredRecord]:
    views = [r for r in records if r.kind == "SUBMISSIONS_VIEW"]
    return views[-1] if views else None


def _require_published(store: RecordStore, record: StoredRecord) -> None:
    if store.durable and not store.is_published(record):
        raise AcquisitionIncomplete(f"record {record.record_hash} is not yet published to the durable store")


# --- Step 1: metadata ----------------------------------------------------------------


def capture_metadata(*, binding: PreregistrationBinding, plan: AcquisitionPlan, store: RecordStore, transport) -> StoredRecord:
    """Returns the SUBMISSIONS_VIEW record of this run."""
    require_binding("capture_metadata", binding)
    stream = acquisition_stream(plan.company_id)
    with store.lease(stream):
        store.sync()
        interpreted = _interpreted(store.records(stream))
        main_record, main_capture, main_bytes = capture(
            store=store, stream=stream, transport=transport, kind=CaptureKind.EDGAR_SUBMISSIONS,
            url=submissions_url(plan.issuer_cik), purpose="submissions",
        )
        if main_capture.http_status != 200:
            store.publish(f"Submissions capture for {plan.company_id} returned {main_capture.http_status}")
            raise AcquisitionIncomplete(f"the submissions index returned HTTP {main_capture.http_status}")
        page = parse_submissions(main_bytes)
        if page.cik != plan.issuer_cik:
            raise EdgarInterpretationError(f"the submissions index is for CIK {page.cik}, not {plan.issuer_cik}")
        rows = list(page.rows)
        page_records = []
        for url in older_page_urls(page, plan.earliest_filing_date):
            record, raw, body = capture(store=store, stream=stream, transport=transport,
                                        kind=CaptureKind.EDGAR_SUBMISSIONS_PAGE, url=url, purpose="submissions-page")
            if raw.http_status != 200:
                store.publish(f"Submissions page capture for {plan.company_id} returned {raw.http_status}")
                raise AcquisitionIncomplete(f"a submissions page returned HTTP {raw.http_status}")
            rows.extend(parse_submissions_page(body))
            page_records.append(record)
        candidates = candidate_filings(rows, earliest=plan.earliest_filing_date, latest=plan.latest_filing_date)
        for row in candidates:
            if row.accession in interpreted:
                continue
            index_record, index_raw, index_bytes = capture(
                store=store, stream=stream, transport=transport, kind=CaptureKind.EDGAR_FILING_INDEX,
                url=filing_index_url(plan.issuer_cik, row.accession), purpose=f"index:{row.accession}",
            )
            if index_raw.http_status != 200:
                continue
            try:
                index = parse_filing_index(index_bytes)
                primary = primary_document(index)
            except EdgarInterpretationError as exc:
                _append(store, stream, "ANNOUNCEMENT_UNINTERPRETABLE", {
                    "accession": row.accession, "reason": str(exc), "index_capture_record_hash": index_record.record_hash,
                    "parser_id": PARSER_ID,
                })
                continue
            document_record, document_raw, document_bytes = capture(
                store=store, stream=stream, transport=transport, kind=CaptureKind.EDGAR_PRIMARY_DOCUMENT, url=primary.url,
                purpose=f"primary-document:{row.accession}",
            )
            if document_raw.http_status != 200:
                continue
            statement = item_2_02_statement(html_to_text(document_bytes, document_raw.content_type))
            try:
                announcement = build_announcement(
                    company_id=plan.company_id, issuer_cik=plan.issuer_cik, index=index, statement=statement,
                    index_capture_hash=index_record.record_hash, primary_document_capture_hash=document_record.record_hash,
                )
            except EdgarInterpretationError as exc:
                _append(store, stream, "ANNOUNCEMENT_UNINTERPRETABLE", {
                    "accession": row.accession, "reason": str(exc), "index_capture_record_hash": index_record.record_hash,
                    "primary_document_capture_record_hash": document_record.record_hash, "parser_id": PARSER_ID,
                })
                continue
            permitted = {d.url for d in permitted_exhibit_documents(index)}
            _append(store, stream, "ANNOUNCEMENT", {
                "accession": row.accession, "announcement": announcement_to_payload(announcement),
                "index_capture_record_hash": index_record.record_hash,
                "primary_document_capture_record_hash": document_record.record_hash,
                "item_2_02_statement": (
                    {"date": statement.date.isoformat(), "matched_text": statement.matched_text} if statement else None
                ),
                "unread_documents": [
                    {"sequence": d.sequence, "doc_type": d.doc_type, "filename": d.filename}
                    for d in index.documents if d.url not in permitted and d.url != primary.url
                ],
                "parser_id": PARSER_ID, "converter_id": CONVERTER_ID,
            })
        view = _append(store, stream, "SUBMISSIONS_VIEW", {
            "submissions_capture_record_hash": main_record.record_hash,
            "page_capture_record_hashes": [r.record_hash for r in page_records],
            "retrieved_at": main_capture.retrieved_at.isoformat(),
            "candidates": [[row.accession, row.filing_date.isoformat()] for row in candidates],
        })
        store.publish(f"Acquisition metadata for {plan.company_id}")
        return view


# --- Step 2: slots ------------------------------------------------------------------


def record_slots(
    *, binding: PreregistrationBinding, plan: AcquisitionPlan, store: RecordStore, recorded_at: dt.datetime,
) -> tuple[StoredRecord, ...]:
    require_binding("record_slots", binding)
    stream = acquisition_stream(plan.company_id)
    with store.lease(stream):
        store.sync()
        records = store.records(stream)
        view = _latest_view(records)
        if view is None:
            raise AcquisitionIncomplete("no submissions view has been captured")
        cutoff = dt.datetime.fromisoformat(view.payload["retrieved_at"]) - plan.settle_delay
        interpreted = _interpreted(records)
        pending = [a for a, filed in view.payload["candidates"] if a not in interpreted and dt.date.fromisoformat(filed) <= cutoff.date()]
        if pending:
            raise AcquisitionIncomplete(f"settled candidate filings are not yet interpreted: {pending}")
        announcements = load_announcements(store, plan.company_id)
        settled = [
            a for _, a in announcements.values()
            if (envelope := a.envelope()).latest is not None and envelope.latest <= cutoff
        ]
        existing = load_slots(store, plan.company_id, binding)
        appended = []
        for slot in build_slot_records(
            binding, settled, issuer_cik=plan.issuer_cik, window_start=plan.window_start, window_end=plan.window_end,
            recorded_at=recorded_at, documents_per_company=plan.documents_per_company,
        ):
            if slot.slot_number in existing:
                if existing[slot.slot_number][1].announcement_id != slot.announcement_id:
                    raise SlotConflictError(f"slot {slot.slot_number} of {plan.company_id} is already assigned")
                continue
            appended.append(_append(store, stream, "SLOT", {
                "slot": slot_to_payload(slot), "announcement_record_hash": announcements[slot.announcement_id][0].record_hash,
                "submissions_view_record_hash": view.record_hash,
            }))
        store.publish(f"Slots for {plan.company_id}")
        return tuple(appended)


# --- Step 3: baselines -------------------------------------------------------------


def record_baseline_selection(
    *, binding: PreregistrationBinding, plan: AcquisitionPlan, store: RecordStore, slot_number: int,
) -> StoredRecord:
    require_binding("record_baseline_selection", binding)
    stream = acquisition_stream(plan.company_id)
    with store.lease(stream):
        store.sync()
        records = store.records(stream)
        slot_record, slot = load_slots(store, plan.company_id, binding)[slot_number]
        if slot.status is not SlotStatus.BODY_SELECTED:
            raise ValueError(f"slot {slot_number} of {plan.company_id} has no knowable body")
        existing = [r for r in records if r.kind == "BASELINE_SELECTION" and r.payload["slot_record_hash"] == slot_record.record_hash]
        if existing:
            return existing[0]
        view = _latest_view(records)
        interpreted = _interpreted(records)
        announcements = load_announcements(store, plan.company_id)
        target = announcements[slot.announcement_id][1]
        target_filed = next(dt.date.fromisoformat(f) for a, f in view.payload["candidates"] if a == slot.announcement_id)
        pending = [a for a, filed in view.payload["candidates"] if a not in interpreted and dt.date.fromisoformat(filed) <= target_filed]
        if pending:
            raise AcquisitionIncomplete(f"earlier candidate filings are not yet interpreted: {pending}")
        chosen = select_baselines(target, [a for _, a in announcements.values()], t_eval=slot.t_eval, count=plan.baseline_count)
        record = _append(store, stream, "BASELINE_SELECTION", {
            "slot_record_hash": slot_record.record_hash, "t_eval": slot.t_eval.isoformat(),
            "baselines": [
                {"announcement_id": a.announcement_id, "announcement_record_hash": announcements[a.announcement_id][0].record_hash,
                 "representation_id": rep.representation_id, "available_at": representation_latest(a, rep).isoformat()}
                for a, rep in chosen
            ],
        })
        store.publish(f"Baseline selection for {plan.company_id} slot {slot_number}")
        return record


# --- Step 4: bodies --------------------------------------------------------------------


def _representation(announcement: Announcement, representation_id: str) -> AnnouncementRepresentation:
    return next(r for r in announcement.representations if r.representation_id == representation_id)


def capture_bodies(*, binding: PreregistrationBinding, plan: AcquisitionPlan, store: RecordStore, transport) -> tuple[StoredRecord, ...]:
    require_binding("capture_bodies", binding)
    stream = acquisition_stream(plan.company_id)
    with store.lease(stream):
        store.sync()
        records = store.records(stream)
        announcements = load_announcements(store, plan.company_id)
        done = {(r.payload["selection_record_hash"], r.payload["announcement_id"]) for r in records if r.kind == "BODY_CAPTURE"}
        wanted = []
        for slot_record, slot in load_slots(store, plan.company_id, binding).values():
            if slot.status is SlotStatus.BODY_SELECTED:
                wanted.append(("TARGET", slot_record, slot.announcement_id, slot.body_representation_id, slot.t_eval))
        for selection in (r for r in records if r.kind == "BASELINE_SELECTION"):
            for baseline in selection.payload["baselines"]:
                wanted.append(("BASELINE", selection, baseline["announcement_id"], baseline["representation_id"],
                               dt.datetime.fromisoformat(baseline["available_at"])))
        appended = []
        for role, authorizing, announcement_id, representation_id, available_at in wanted:
            if (authorizing.record_hash, announcement_id) in done:
                continue
            _require_published(store, authorizing)
            representation = _representation(announcements[announcement_id][1], representation_id)
            capture_record, raw, body = capture(
                store=store, stream=stream, transport=transport, kind=CaptureKind.EDGAR_EXHIBIT_BODY,
                url=representation.source_locator, purpose=f"{role.lower()}-body:{authorizing.record_hash}",
            )
            if raw.http_status != 200:
                continue
            text = html_to_text(body, raw.content_type)
            appended.append(_append(store, stream, "BODY_CAPTURE", {
                "role": role, "selection_record_hash": authorizing.record_hash, "announcement_id": announcement_id,
                "representation_id": representation_id, "source_type": representation.source_type,
                "source_locator": representation.source_locator, "available_at": available_at.isoformat(),
                "capture_record_hash": capture_record.record_hash, "body_sha256": raw.body_sha256,
                "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "converter_id": CONVERTER_ID,
            }))
        store.publish(f"Bodies for {plan.company_id}")
        return tuple(appended)


def record_unavailability(
    *, binding: PreregistrationBinding, store: RecordStore, company_id: str, slot_number: int, reason: UnavailabilityReason,
    evidence: str, recorded_at: dt.datetime,
) -> SlotUnavailability:
    """A data-quality fact with its evidence, recorded when it occurs. The slot
    is never refilled."""
    stream = acquisition_stream(company_id)
    unavailability = SlotUnavailability(binding, company_id, slot_number, reason, evidence, recorded_at)
    with store.lease(stream):
        store.sync()
        slot_record, _ = load_slots(store, company_id, binding)[slot_number]
        _append(store, stream, "UNAVAILABILITY", {
            "slot_record_hash": slot_record.record_hash, "slot_number": slot_number, "reason": reason.value,
            "evidence": evidence, "recorded_at": recorded_at.isoformat(),
        })
        store.publish(f"Unavailability for {company_id} slot {slot_number}")
    return unavailability


# --- Engine documents and audit -----------------------------------------------------------


def _document(store: RecordStore, records_by_hash: Mapping[str, StoredRecord], body_record: StoredRecord) -> CaseDocument:
    payload = body_record.payload
    capture_record = records_by_hash[payload["capture_record_hash"]]
    raw = load_capture(capture_record)
    text = html_to_text(capture_bytes(store, capture_record), raw.content_type)
    if hashlib.sha256(text.encode("utf-8")).hexdigest() != payload["text_sha256"]:
        raise ValueError(f"body capture {body_record.record_hash} no longer converts to its recorded text")
    return CaseDocument(
        document_version_id=payload["representation_id"], company_id=body_record.stream.split("/", 1)[1],
        source_type=payload["source_type"], source_locator=payload["source_locator"], text=text,
        available_at=dt.datetime.fromisoformat(payload["available_at"]), capture_record_hash=body_record.record_hash,
    )


def case_documents(
    *, binding: PreregistrationBinding, store: RecordStore, company_id: str, slot_number: int,
) -> tuple[CaseDocument, tuple[CaseDocument, ...]]:
    """The slot's target document and its selected baselines, rebuilt from the
    recorded body captures (and their exact bytes)."""
    records = store.records(acquisition_stream(company_id))
    by_hash = {r.record_hash: r for r in records}
    slot_record, slot = load_slots(store, company_id, binding)[slot_number]
    bodies = [r for r in records if r.kind == "BODY_CAPTURE"]
    target_body = next((r for r in bodies if r.payload["selection_record_hash"] == slot_record.record_hash), None)
    if target_body is None:
        raise AcquisitionIncomplete(f"the body of slot {slot_number} of {company_id} has not been captured")
    selection = next((r for r in records if r.kind == "BASELINE_SELECTION" and r.payload["slot_record_hash"] == slot_record.record_hash), None)
    if selection is None:
        raise AcquisitionIncomplete(f"no baseline selection is recorded for slot {slot_number} of {company_id}")
    baselines = []
    for baseline in selection.payload["baselines"]:
        body = next((r for r in bodies if r.payload["selection_record_hash"] == selection.record_hash
                     and r.payload["announcement_id"] == baseline["announcement_id"]), None)
        if body is None:
            raise AcquisitionIncomplete(f"baseline {baseline['announcement_id']} has not been captured")
        baselines.append(_document(store, by_hash, body))
    return _document(store, by_hash, target_body), tuple(baselines)


def rederive_announcement(*, store: RecordStore, company_id: str, issuer_cik: int, announcement_record: StoredRecord) -> Announcement:
    """Re-parses an announcement from its own captured bytes; equal to the
    recorded one unless the record or a capture was tampered with."""
    by_hash = {r.record_hash: r for r in store.records(acquisition_stream(company_id))}
    index_record = by_hash[announcement_record.payload["index_capture_record_hash"]]
    document_record = by_hash[announcement_record.payload["primary_document_capture_record_hash"]]
    index = parse_filing_index(capture_bytes(store, index_record))
    statement = item_2_02_statement(html_to_text(capture_bytes(store, document_record), load_capture(document_record).content_type))
    return build_announcement(
        company_id=company_id, issuer_cik=issuer_cik, index=index, statement=statement,
        index_capture_hash=index_record.record_hash, primary_document_capture_hash=document_record.record_hash,
    )
