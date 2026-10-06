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

**Streams and transport.** Every stream is the binding's own
(`acquisition/<preregistration id>/<company>`), and every record carries the
binding. Under a primary binding, the transport is never supplied by a
caller: `capture` uses the frozen `HttpTransport` itself (F11).

**Frozen plans (F9).** Under a primary binding, every step runs only under
the company's frozen acquisition plan (`frozen_acquisition_plan`, from the
frozen -004 preregistration): the frozen issuer CIK, reporting window,
lookback, settle delay, slot count and baseline count. A caller's plan that
differs in any field is refused before anything is fetched or recorded.

**Documents (F9).** `acquired_case_documents` is the only source of a primary
case's documents. It returns an issued `AcquiredCase` only after
re-verifying, for the target and every baseline, the whole published chain:
the SLOT or BASELINE_SELECTION authorization, the ANNOUNCEMENT (re-derived
from its own captures), the BODY_CAPTURE, the raw CAPTURE and its blob, the
exact body hash, the capture's frozen transport identity, the
capture-after-authorization order, and the text re-derived from those bytes
under the frozen converter. Under a primary binding, it also re-derives,
under the frozen plan:

- every announcement, with the frozen issuer CIK (company identity);
- the slot, from the announcements and submissions view recorded before it;
- the baseline selection.

`case_documents` exposes the same documents for non-primary use.
`rederive_announcement` re-parses an announcement from its captures for
audit."""

from __future__ import annotations

import datetime as dt
import hashlib
from dataclasses import dataclass, field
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
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_binding, require_primary_store
from investment_engine.evaluation.corpus_v2.cases import CaseDocument
from investment_engine.evaluation.corpus_v2.records import RecordStore, StoredRecord
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research_timing.timing import EvidenceAvailabilityPrecision

__all__ = [
    "AcquiredDocument",
    "AcquiredCase",
    "acquired_case_documents",
    "AcquisitionChainError",
    "AcquisitionPlan",
    "AcquisitionIncomplete",
    "frozen_acquisition_plan",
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
    return binding.as_list()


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


def _records(store: RecordStore, binding: PreregistrationBinding, company_id: str) -> tuple[StoredRecord, ...]:
    return store.records(acquisition_stream(binding, company_id))


def load_announcements(store: RecordStore, company_id: str, binding: PreregistrationBinding) -> dict[str, tuple[StoredRecord, Announcement]]:
    return {
        r.payload["accession"]: (r, announcement_from_payload(r.payload["announcement"]))
        for r in _records(store, binding, company_id) if r.kind == "ANNOUNCEMENT"
    }


def load_slots(store: RecordStore, company_id: str, binding: PreregistrationBinding) -> dict[int, tuple[StoredRecord, SlotRecord]]:
    return {
        r.payload["slot"]["slot_number"]: (r, slot_from_payload(r.payload["slot"], binding))
        for r in _records(store, binding, company_id) if r.kind == "SLOT"
    }


def frozen_acquisition_plan(binding: PreregistrationBinding, company_id: str) -> AcquisitionPlan:
    """The frozen acquisition plan of `company_id` under a primary binding."""
    from investment_engine.evaluation.corpus_v2 import preregistration_004

    if not binding.is_primary or binding.preregistration_id != preregistration_004.PREREGISTRATION_ID:
        raise ValueError(f"{binding.preregistration_id} has no frozen acquisition plans")
    plans = preregistration_004.acquisition_plans()
    if company_id not in plans:
        raise ValueError(f"{company_id!r} is not a company of the frozen {binding.preregistration_id} draw")
    return plans[company_id]


def _require_frozen_plan(binding: PreregistrationBinding, plan: AcquisitionPlan) -> None:
    """Primary acquisition runs only under the frozen plan (F9)."""
    if binding.is_primary and plan != frozen_acquisition_plan(binding, plan.company_id):
        raise ValueError(f"primary acquisition of {plan.company_id} runs only under its frozen acquisition plan")


def _resolve_transport(binding: PreregistrationBinding, transport):
    """Primary acquisition never accepts a caller's transport (F11): it
    passes none, and `capture` uses the frozen one."""
    if binding.is_primary:
        if transport is not None:
            raise ValueError("primary acquisition uses only the frozen transport; no transport may be supplied")
        return None
    if transport is None:
        raise ValueError("non-primary acquisition needs an explicit transport")
    return transport


def _interpreted(records: Sequence[StoredRecord]) -> set:
    return {r.payload["accession"] for r in records if r.kind in ("ANNOUNCEMENT", "ANNOUNCEMENT_UNINTERPRETABLE")}


def _latest_view(records: Sequence[StoredRecord]) -> Optional[StoredRecord]:
    views = [r for r in records if r.kind == "SUBMISSIONS_VIEW"]
    return views[-1] if views else None


def _require_published(store: RecordStore, record: StoredRecord) -> None:
    if store.durable and not store.is_published(record):
        raise AcquisitionIncomplete(f"record {record.record_hash} is not yet published to the durable store")


# --- Step 1: metadata ----------------------------------------------------------------


def capture_metadata(*, binding: PreregistrationBinding, plan: AcquisitionPlan, store: RecordStore, transport=None) -> StoredRecord:
    """Returns the SUBMISSIONS_VIEW record of this run."""
    require_binding("capture_metadata", binding)
    require_primary_store("capture_metadata", binding, store)
    _require_frozen_plan(binding, plan)
    transport = _resolve_transport(binding, transport)
    stream = acquisition_stream(binding, plan.company_id)
    with store.lease(stream):
        store.sync()
        interpreted = _interpreted(store.records(stream))
        main_record, main_capture, main_bytes = capture(
            binding=binding, store=store, stream=stream, transport=transport, kind=CaptureKind.EDGAR_SUBMISSIONS,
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
            record, raw, body = capture(binding=binding, store=store, stream=stream, transport=transport,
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
                binding=binding, store=store, stream=stream, transport=transport, kind=CaptureKind.EDGAR_FILING_INDEX,
                url=filing_index_url(plan.issuer_cik, row.accession), purpose=f"index:{row.accession}",
            )
            if index_raw.http_status != 200:
                continue
            try:
                index = parse_filing_index(index_bytes)
                primary = primary_document(index)
            except EdgarInterpretationError as exc:
                _append(store, binding, stream, "ANNOUNCEMENT_UNINTERPRETABLE", {
                    "accession": row.accession, "reason": str(exc), "index_capture_record_hash": index_record.record_hash,
                    "parser_id": PARSER_ID,
                })
                continue
            document_record, document_raw, document_bytes = capture(
                binding=binding, store=store, stream=stream, transport=transport, kind=CaptureKind.EDGAR_PRIMARY_DOCUMENT, url=primary.url,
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
                _append(store, binding, stream, "ANNOUNCEMENT_UNINTERPRETABLE", {
                    "accession": row.accession, "reason": str(exc), "index_capture_record_hash": index_record.record_hash,
                    "primary_document_capture_record_hash": document_record.record_hash, "parser_id": PARSER_ID,
                })
                continue
            permitted = {d.url for d in permitted_exhibit_documents(index)}
            _append(store, binding, stream, "ANNOUNCEMENT", {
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
        view = _append(store, binding, stream, "SUBMISSIONS_VIEW", {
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
    require_primary_store("record_slots", binding, store)
    _require_frozen_plan(binding, plan)
    stream = acquisition_stream(binding, plan.company_id)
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
        announcements = load_announcements(store, plan.company_id, binding)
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
            appended.append(_append(store, binding, stream, "SLOT", {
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
    require_primary_store("record_baseline_selection", binding, store)
    _require_frozen_plan(binding, plan)
    stream = acquisition_stream(binding, plan.company_id)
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
        announcements = load_announcements(store, plan.company_id, binding)
        target = announcements[slot.announcement_id][1]
        target_filed = next(dt.date.fromisoformat(f) for a, f in view.payload["candidates"] if a == slot.announcement_id)
        pending = [a for a, filed in view.payload["candidates"] if a not in interpreted and dt.date.fromisoformat(filed) <= target_filed]
        if pending:
            raise AcquisitionIncomplete(f"earlier candidate filings are not yet interpreted: {pending}")
        chosen = select_baselines(target, [a for _, a in announcements.values()], t_eval=slot.t_eval, count=plan.baseline_count)
        record = _append(store, binding, stream, "BASELINE_SELECTION", {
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


def capture_bodies(*, binding: PreregistrationBinding, plan: AcquisitionPlan, store: RecordStore, transport=None) -> tuple[StoredRecord, ...]:
    require_binding("capture_bodies", binding)
    require_primary_store("capture_bodies", binding, store)
    _require_frozen_plan(binding, plan)
    transport = _resolve_transport(binding, transport)
    stream = acquisition_stream(binding, plan.company_id)
    with store.lease(stream):
        store.sync()
        records = store.records(stream)
        announcements = load_announcements(store, plan.company_id, binding)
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
                binding=binding, store=store, stream=stream, transport=transport, kind=CaptureKind.EDGAR_EXHIBIT_BODY,
                url=representation.source_locator, purpose=f"{role.lower()}-body:{authorizing.record_hash}",
            )
            if raw.http_status != 200:
                continue
            text = html_to_text(body, raw.content_type)
            appended.append(_append(store, binding, stream, "BODY_CAPTURE", {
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
    require_binding("record_unavailability", binding)
    require_primary_store("record_unavailability", binding, store)
    stream = acquisition_stream(binding, company_id)
    unavailability = SlotUnavailability(binding, company_id, slot_number, reason, evidence, recorded_at)
    with store.lease(stream):
        store.sync()
        slot_record, _ = load_slots(store, company_id, binding)[slot_number]
        _append(store, binding, stream, "UNAVAILABILITY", {
            "slot_record_hash": slot_record.record_hash, "slot_number": slot_number, "reason": reason.value,
            "evidence": evidence, "recorded_at": recorded_at.isoformat(),
        })
        store.publish(f"Unavailability for {company_id} slot {slot_number}")
    return unavailability


# --- Engine documents (F9) and audit -----------------------------------------------

_ISSUED = object()


@dataclass(frozen=True)
class AcquiredDocument:
    """One target or baseline body, re-verified against its acquisition chain."""

    document: CaseDocument
    role: str
    company_id: str
    announcement_id: str
    representation_id: str
    authorizing_record_hash: str
    body_capture_record_hash: str
    capture_record_hash: str
    body_sha256: str
    text_sha256: str
    transport_manifest_sha256: str


@dataclass(frozen=True)
class AcquiredCase:
    """Issued only by `acquired_case_documents`."""

    binding: PreregistrationBinding
    company_id: str
    slot_number: int
    slot_record_hash: str
    baseline_selection_record_hash: str
    announcement_id: str
    t_eval: dt.datetime
    target: AcquiredDocument
    baselines: tuple[AcquiredDocument, ...]
    issued_by: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.issued_by is not _ISSUED:
            raise ValueError("an acquired case is issued only by acquired_case_documents")
        require_binding("AcquiredCase", self.binding)


class AcquisitionChainError(ValueError):
    """A document whose acquisition chain does not verify; it never enters a case."""


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise AcquisitionChainError(message)


def _verified_record(by_hash, record_hash: str, kind: str, binding: PreregistrationBinding, store: RecordStore) -> StoredRecord:
    record = by_hash.get(record_hash)
    _check(record is not None, f"record {record_hash} is not in this binding's acquisition stream")
    _check(record.kind == kind, f"record {record_hash} is a {record.kind}, not a {kind}")
    _check(record.payload.get("binding") == binding.as_list(), f"record {record_hash} was written under another binding")
    if binding.is_primary:
        _check(store.is_published(record), f"record {record_hash} is not published to the durable store")
    return record


def _acquired_document(
    *, store: RecordStore, binding: PreregistrationBinding, company_id: str, by_hash, role: str, authorizing: StoredRecord,
    announcement: Announcement, representation: AnnouncementRepresentation, expected_available_at: dt.datetime,
    bodies: Sequence[StoredRecord],
) -> AcquiredDocument:
    matches = [
        b for b in bodies
        if b.payload["selection_record_hash"] == authorizing.record_hash and b.payload["announcement_id"] == announcement.announcement_id
    ]
    _check(len(matches) == 1, f"{role.lower()} {announcement.announcement_id} has {len(matches)} body captures for its authorization")
    body = _verified_record(by_hash, matches[0].record_hash, "BODY_CAPTURE", binding, store)
    payload = body.payload
    _check(payload["role"] == role, f"body capture {body.record_hash} is not a {role} capture")
    _check(payload["representation_id"] == representation.representation_id, f"body capture {body.record_hash} is another copy")
    _check(payload["converter_id"] == CONVERTER_ID, f"body capture {body.record_hash} used another text converter")
    raw_record = _verified_record(by_hash, payload["capture_record_hash"], "CAPTURE", binding, store)
    raw = load_capture(raw_record)
    _check(raw.kind is CaptureKind.EDGAR_EXHIBIT_BODY and raw.http_status == 200, f"capture {raw_record.record_hash} is not a body")
    _check(raw.url == representation.source_locator, f"capture {raw_record.record_hash} fetched another URL")
    _check(raw.body_sha256 == payload["body_sha256"], f"capture {raw_record.record_hash} does not hold the recorded body")
    _check(authorizing.sequence < raw_record.sequence < body.sequence, "the body was not captured after its authorization")
    _check(raw.retrieved_at >= authorizing.recorded_at, "the body was retrieved before its authorization was recorded")
    if binding.is_primary:
        _check(store.is_blob_published(raw.body_sha256), f"the body blob {raw.body_sha256} is not published")
        _check(raw.transport_manifest_sha256 == binding.transport_identity,
               f"capture {raw_record.record_hash} was not made by the frozen transport")
    data = store.get_blob(raw.body_sha256)
    _check(len(data) == raw.body_length, f"capture {raw_record.record_hash} has the wrong length")
    text = html_to_text(data, raw.content_type)
    text_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()
    _check(text_sha256 == payload["text_sha256"], f"body capture {body.record_hash} no longer converts to its recorded text")
    available_at = representation_latest(announcement, representation)
    _check(available_at == expected_available_at, f"{role.lower()} {announcement.announcement_id} availability does not match")
    _check(dt.datetime.fromisoformat(payload["available_at"]) == available_at, "the recorded availability does not match")
    document = CaseDocument(
        document_version_id=representation.representation_id, company_id=company_id, source_type=representation.source_type,
        source_locator=representation.source_locator, text=text, available_at=available_at, capture_record_hash=body.record_hash,
    )
    return AcquiredDocument(
        document=document, role=role, company_id=company_id, announcement_id=announcement.announcement_id,
        representation_id=representation.representation_id, authorizing_record_hash=authorizing.record_hash,
        body_capture_record_hash=body.record_hash, capture_record_hash=raw_record.record_hash, body_sha256=raw.body_sha256,
        text_sha256=text_sha256, transport_manifest_sha256=raw.transport_manifest_sha256,
    )


def _verified_announcement(store, binding, company_id, by_hash, record_hash, plan: Optional[AcquisitionPlan]) -> Announcement:
    """`plan` is the frozen plan under a primary binding: the announcement
    must then re-derive with the frozen issuer CIK (company identity)."""
    record = _verified_record(by_hash, record_hash, "ANNOUNCEMENT", binding, store)
    announcement = announcement_from_payload(record.payload["announcement"])
    _check(announcement.company_id == company_id, f"announcement {announcement.announcement_id} belongs to another company")
    if plan is not None:
        _check(announcement.filer_cik == plan.issuer_cik,
               f"announcement {announcement.announcement_id} was not filed by {company_id}'s frozen CIK {plan.issuer_cik}")
    for key in ("index_capture_record_hash", "primary_document_capture_record_hash"):
        evidence = _verified_record(by_hash, record.payload[key], "CAPTURE", binding, store)
        if binding.is_primary:
            raw = load_capture(evidence)
            _check(store.is_blob_published(raw.body_sha256), f"evidence blob {raw.body_sha256} is not published")
            _check(raw.transport_manifest_sha256 == binding.transport_identity,
                   f"capture {evidence.record_hash} was not made by the frozen transport")
    try:
        rederived = rederive_announcement(
            store=store, binding=binding, company_id=company_id,
            issuer_cik=plan.issuer_cik if plan is not None else announcement.filer_cik, announcement_record=record,
        )
    except EdgarInterpretationError as exc:
        raise AcquisitionChainError(f"announcement {announcement.announcement_id} does not re-derive from its captures: {exc}") from exc
    _check(rederived == announcement, f"announcement {announcement.announcement_id} does not re-derive from its captures")
    return announcement


def _verify_slot_under_plan(
    *, binding: PreregistrationBinding, store: RecordStore, by_hash, records: Sequence[StoredRecord], slot_record: StoredRecord,
    slot: SlotRecord, plan: AcquisitionPlan,
) -> None:
    """Re-derives the slot under the frozen plan from exactly what
    `record_slots` saw: the latest submissions view and the announcements
    recorded before the slot."""
    view = _verified_record(by_hash, slot_record.payload["submissions_view_record_hash"], "SUBMISSIONS_VIEW", binding, store)
    before = [r for r in records if r.sequence < slot_record.sequence]
    _check(_latest_view(before) == view, "the slot does not name the latest submissions view recorded before it")
    cutoff = dt.datetime.fromisoformat(view.payload["retrieved_at"]) - plan.settle_delay
    interpreted = _interpreted(before)
    _check(
        not [a for a, filed in view.payload["candidates"] if a not in interpreted and dt.date.fromisoformat(filed) <= cutoff.date()],
        "the slot was recorded while a settled candidate filing was uninterpreted",
    )
    settled = [
        a for a in (announcement_from_payload(r.payload["announcement"]) for r in before if r.kind == "ANNOUNCEMENT")
        if (envelope := a.envelope()).latest is not None and envelope.latest <= cutoff
    ]
    try:
        rederived = build_slot_records(
            binding, settled, issuer_cik=plan.issuer_cik, window_start=plan.window_start, window_end=plan.window_end,
            recorded_at=slot.recorded_at, documents_per_company=plan.documents_per_company,
        )
    except ValueError as exc:
        raise AcquisitionChainError(f"slot {slot.slot_number} of {plan.company_id} does not re-derive under the frozen plan: {exc}") from exc
    _check(
        [s for s in rederived if s.slot_number == slot.slot_number] == [slot],
        f"slot {slot.slot_number} of {plan.company_id} is not the frozen acquisition plan's slot",
    )


def acquired_case_documents(
    *, binding: PreregistrationBinding, store: RecordStore, company_id: str, slot_number: int,
) -> AcquiredCase:
    """The slot's target and its selected baselines, each re-verified against
    its published acquisition chain (F9). Raises `AcquisitionChainError` for
    any document that does not verify, and `AcquisitionIncomplete` while a
    body is still missing."""
    require_binding("acquired_case_documents", binding)
    plan = None
    require_primary_store("acquired_case_documents", binding, store)
    if binding.is_primary:
        try:
            plan = frozen_acquisition_plan(binding, company_id)
        except ValueError as exc:
            raise AcquisitionChainError(str(exc)) from exc
    records = _records(store, binding, company_id)
    by_hash = {r.record_hash: r for r in records}
    slots = load_slots(store, company_id, binding)
    _check(slot_number in slots, f"slot {slot_number} of {company_id} is not recorded")
    slot_record, slot = slots[slot_number]
    slot_record = _verified_record(by_hash, slot_record.record_hash, "SLOT", binding, store)
    _check(slot.status is SlotStatus.BODY_SELECTED, f"slot {slot_number} of {company_id} has no knowable body")
    announcement = _verified_announcement(store, binding, company_id, by_hash, slot_record.payload["announcement_record_hash"], plan)
    if plan is not None:
        _verify_slot_under_plan(binding=binding, store=store, by_hash=by_hash, records=records, slot_record=slot_record, slot=slot,
                                plan=plan)
    _check(announcement.announcement_id == slot.announcement_id, "the slot names another announcement")
    selections = [r for r in records if r.kind == "BASELINE_SELECTION" and r.payload["slot_record_hash"] == slot_record.record_hash]
    if not selections:
        raise AcquisitionIncomplete(f"no baseline selection is recorded for slot {slot_number} of {company_id}")
    _check(len(selections) == 1, f"slot {slot_number} of {company_id} has {len(selections)} baseline selections")
    selection = _verified_record(by_hash, selections[0].record_hash, "BASELINE_SELECTION", binding, store)
    _check(dt.datetime.fromisoformat(selection.payload["t_eval"]) == slot.t_eval, "the baseline selection used another cutoff")
    bodies = [r for r in records if r.kind == "BODY_CAPTURE"]
    if not any(b.payload["selection_record_hash"] == slot_record.record_hash for b in bodies):
        raise AcquisitionIncomplete(f"the body of slot {slot_number} of {company_id} has not been captured")
    body_rep = _representation(announcement, slot.body_representation_id)
    target = _acquired_document(
        store=store, binding=binding, company_id=company_id, by_hash=by_hash, role="TARGET", authorizing=slot_record,
        announcement=announcement, representation=body_rep, expected_available_at=slot.t_eval, bodies=bodies,
    )
    known = [
        announcement_from_payload(r.payload["announcement"]) for r in records
        if r.kind == "ANNOUNCEMENT" and r.sequence < selection.sequence
    ]
    count = {} if plan is None else {"count": plan.baseline_count}
    expected = [(a.announcement_id, rep.representation_id) for a, rep in select_baselines(announcement, known, t_eval=slot.t_eval, **count)]
    recorded = [(b["announcement_id"], b["representation_id"]) for b in selection.payload["baselines"]]
    _check(expected == recorded, "the recorded baseline selection is not the frozen rule's selection")
    baselines = []
    for entry in selection.payload["baselines"]:
        if not any(b.payload["selection_record_hash"] == selection.record_hash and b.payload["announcement_id"] == entry["announcement_id"]
                   for b in bodies):
            raise AcquisitionIncomplete(f"baseline {entry['announcement_id']} has not been captured")
        baseline = _verified_announcement(store, binding, company_id, by_hash, entry["announcement_record_hash"], plan)
        representation = _representation(baseline, entry["representation_id"])
        baselines.append(_acquired_document(
            store=store, binding=binding, company_id=company_id, by_hash=by_hash, role="BASELINE", authorizing=selection,
            announcement=baseline, representation=representation,
            expected_available_at=representation_latest(baseline, representation), bodies=bodies,
        ))
    return AcquiredCase(
        binding=binding, company_id=company_id, slot_number=slot_number, slot_record_hash=slot_record.record_hash,
        baseline_selection_record_hash=selection.record_hash, announcement_id=slot.announcement_id, t_eval=slot.t_eval,
        target=target, baselines=tuple(baselines), issued_by=_ISSUED,
    )


def case_documents(
    *, binding: PreregistrationBinding, store: RecordStore, company_id: str, slot_number: int,
) -> tuple[CaseDocument, tuple[CaseDocument, ...]]:
    """The verified documents of a slot, for non-primary use (DEVELOPMENT and
    tests). A primary case never takes documents from a caller; it reads its
    `AcquiredCase` itself (`primary_case.run_primary_case`)."""
    acquired = acquired_case_documents(binding=binding, store=store, company_id=company_id, slot_number=slot_number)
    return acquired.target.document, tuple(b.document for b in acquired.baselines)


def rederive_announcement(
    *, store: RecordStore, binding: PreregistrationBinding, company_id: str, issuer_cik: int, announcement_record: StoredRecord,
) -> Announcement:
    """Re-parses an announcement from its own captured bytes; equal to the
    recorded one unless the record or a capture was tampered with."""
    by_hash = {r.record_hash: r for r in _records(store, binding, company_id)}
    index_record = by_hash[announcement_record.payload["index_capture_record_hash"]]
    document_record = by_hash[announcement_record.payload["primary_document_capture_record_hash"]]
    index = parse_filing_index(capture_bytes(store, index_record))
    statement = item_2_02_statement(html_to_text(capture_bytes(store, document_record), load_capture(document_record).content_type))
    return build_announcement(
        company_id=company_id, issuer_cik=issuer_cik, index=index, statement=statement,
        index_capture_hash=index_record.record_hash, primary_document_capture_hash=document_record.record_hash,
    )
