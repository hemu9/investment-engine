"""The canonical state of the primary study's acquisition (-004 A4, A5).

`canonical_study` derives the study's acquisition state from two sources
only: the frozen record, and the canonical acquisition streams of the
frozen records repository. The frozen record gives the companies (the
frozen VALIDATION draw), the reporting window, the calendar and the
acquisition plans. From the streams it derives:

- every company's slots, each re-derived under its frozen plan;
- the recorded unavailabilities;
- the evaluable slots: those with a selected body and no unavailability;
- completeness, and the study close.

**Final, not partial.** A company's slot state counts only once its latest
submissions view is settled past the window end, and every settled
candidate filing is interpreted. The frozen slot rule is then re-applied at
that final view, and must give exactly the recorded slots. A slot that was
never recorded can therefore not pass as a PARTIAL company, and no slot can
be added or dropped by choice. Every record read must be published under the
binding. A failure is refused, never skipped."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Mapping, Sequence

from investment_engine.evaluation.corpus_v2.acquisition import collector
from investment_engine.evaluation.corpus_v2.acquisition.captures import acquisition_stream
from investment_engine.evaluation.corpus_v2.availability import (
    CompanyCompleteness,
    SlotRecord,
    SlotStatus,
    SlotUnavailability,
    UnavailabilityReason,
    build_slot_records,
    company_completeness,
)
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_binding, require_primary_store
from investment_engine.evaluation.corpus_v2.nyse_calendar import nyse_trading_calendar
from investment_engine.evaluation.corpus_v2.primary_records import PrimaryRecordError
from investment_engine.evaluation.corpus_v2.records import RecordStore, StoredRecord
from investment_engine.repricing.trading_calendar import TradingCalendar

__all__ = ["OUTCOME_HORIZON_SESSIONS", "study_close_at", "CanonicalStudy", "canonical_study"]

OUTCOME_HORIZON_SESSIONS = 5


def study_close_at(
    *, calendar: TradingCalendar, selected_company_ids: Sequence[str], slot_records: Sequence[SlotRecord],
    unavailabilities: Sequence[SlotUnavailability], window_end: dt.datetime,
) -> dt.datetime:
    """The frozen study close: 5 NYSE sessions after the last slot's
    announcement once every company is COMPLETE, otherwise 5 sessions after
    the window end."""
    completeness = [company_completeness(c, slot_records, unavailabilities) for c in selected_company_ids]
    if completeness and all(v is CompanyCompleteness.COMPLETE for v in completeness):
        anchor = max(r.announcement_latest for r in slot_records if r.company_id in set(selected_company_ids))
    else:
        anchor = window_end
    session = calendar.first_session_at_or_after(anchor)
    horizon = calendar.session_offset(session, OUTCOME_HORIZON_SESSIONS) if session is not None else None
    if horizon is None:
        raise ValueError("the frozen calendar does not cover the study close")
    return calendar.session_close_at(horizon)


_ISSUED = object()


@dataclass(frozen=True)
class CanonicalStudy:
    """Issued only by `canonical_study`."""

    binding: PreregistrationBinding
    company_ids: tuple[str, ...]
    window_start: dt.datetime
    window_end: dt.datetime
    slots: tuple[SlotRecord, ...]
    slot_record_hashes: Mapping[tuple[str, int], str]
    unavailabilities: tuple[SlotUnavailability, ...]
    unavailability_record_hashes: tuple[str, ...]
    evaluable: tuple[tuple[str, int], ...]
    completeness: Mapping[str, CompanyCompleteness]
    closes_at: dt.datetime
    issued_by: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.issued_by is not _ISSUED:
            raise ValueError("a canonical study is issued only by canonical_study, from the canonical records")
        require_binding("CanonicalStudy", self.binding)


def _slot_key(slot: SlotRecord) -> tuple:
    return (slot.slot_number, slot.announcement_id, slot.status, slot.t_eval, slot.body_representation_id,
            slot.announcement_earliest, slot.announcement_latest)


def _final_company_state(
    binding: PreregistrationBinding, store: RecordStore, company_id: str,
) -> tuple[list[tuple[StoredRecord, SlotRecord]], list[tuple[StoredRecord, SlotUnavailability]]]:
    plan = collector.frozen_acquisition_plan(binding, company_id)
    records = store.records(acquisition_stream(binding, company_id))
    for record in records:
        if record.payload.get("binding") != binding.as_list() or not store.is_published(record):
            raise PrimaryRecordError(f"acquisition record {record.record_hash} of {company_id} is not a published record of this binding")
    views = [r for r in records if r.kind == "SUBMISSIONS_VIEW"]
    if not views:
        raise PrimaryRecordError(f"no submissions view of {company_id} was captured")
    final = views[-1]
    cutoff = dt.datetime.fromisoformat(final.payload["retrieved_at"]) - plan.settle_delay
    if cutoff < plan.window_end:
        raise PrimaryRecordError(
            f"the acquisition of {company_id} is not final: its latest submissions view is not settled past the window end; "
            "capture its metadata and record its slots after the window closes"
        )
    interpreted = collector._interpreted(records)
    pending = [a for a, filed in final.payload["candidates"] if a not in interpreted and dt.date.fromisoformat(filed) <= cutoff.date()]
    if pending:
        raise PrimaryRecordError(f"settled candidate filings of {company_id} are not interpreted: {pending}")
    announcements = [collector.announcement_from_payload(r.payload["announcement"]) for r in records if r.kind == "ANNOUNCEMENT"]
    settled = [a for a in announcements if (envelope := a.envelope()).latest is not None and envelope.latest <= cutoff]
    recorded = collector.load_slots(store, company_id, binding)
    expected = {
        s.slot_number: s for s in build_slot_records(
            binding, settled, issuer_cik=plan.issuer_cik, window_start=plan.window_start, window_end=plan.window_end,
            recorded_at=final.recorded_at, documents_per_company=plan.documents_per_company,
        )
    }
    if set(recorded) != set(expected) or any(_slot_key(recorded[n][1]) != _slot_key(expected[n]) for n in recorded):
        raise PrimaryRecordError(
            f"the recorded slots of {company_id} ({sorted(recorded)}) are not the frozen rule's slots at its final submissions "
            f"view ({sorted(expected)})"
        )
    by_hash = {r.record_hash: r for r in records}
    for slot_record, slot in recorded.values():
        collector._verify_slot_under_plan(binding=binding, store=store, by_hash=by_hash, records=records, slot_record=slot_record,
                                          slot=slot, plan=plan)
    slot_hashes = {n: record.record_hash for n, (record, _) in recorded.items()}
    unavailable: list[tuple[StoredRecord, SlotUnavailability]] = []
    for record in (r for r in records if r.kind == "UNAVAILABILITY"):
        number = record.payload["slot_number"]
        if slot_hashes.get(number) != record.payload["slot_record_hash"] or any(u.slot_number == number for _, u in unavailable):
            raise PrimaryRecordError(f"unavailability record {record.record_hash} of {company_id} names no single recorded slot")
        unavailable.append((record, SlotUnavailability(
            binding, company_id, number, UnavailabilityReason(record.payload["reason"]), record.payload["evidence"],
            dt.datetime.fromisoformat(record.payload["recorded_at"]),
        )))
    return [recorded[n] for n in sorted(recorded)], unavailable


def canonical_study(binding: PreregistrationBinding, store: RecordStore) -> CanonicalStudy:
    """The primary study's acquisition state, from the frozen record and the
    canonical acquisition streams only."""
    require_binding("canonical_study", binding)
    if not binding.is_primary:
        raise ValueError("canonical_study serves the primary study only")
    require_primary_store("canonical_study", binding, store)
    from investment_engine.evaluation.corpus_v2 import preregistration_004

    frame = preregistration_004.study_frame()
    slots: list[SlotRecord] = []
    slot_hashes: dict[tuple[str, int], str] = {}
    unavailabilities: list[SlotUnavailability] = []
    unavailability_hashes: list[str] = []
    for company_id in frame.company_ids:
        recorded, unavailable = _final_company_state(binding, store, company_id)
        for record, slot in recorded:
            slots.append(slot)
            slot_hashes[(company_id, slot.slot_number)] = record.record_hash
        for record, unavailability in unavailable:
            unavailabilities.append(unavailability)
            unavailability_hashes.append(record.record_hash)
    unavailable_keys = {(u.company_id, u.slot_number) for u in unavailabilities}
    evaluable = tuple(
        (s.company_id, s.slot_number) for s in slots
        if s.status is SlotStatus.BODY_SELECTED and (s.company_id, s.slot_number) not in unavailable_keys
    )
    calendar = nyse_trading_calendar()
    return CanonicalStudy(
        binding=binding, company_ids=frame.company_ids, window_start=frame.window_start, window_end=frame.window_end,
        slots=tuple(slots), slot_record_hashes=dict(slot_hashes), unavailabilities=tuple(unavailabilities),
        unavailability_record_hashes=tuple(sorted(unavailability_hashes)), evaluable=evaluable,
        completeness={c: company_completeness(c, slots, unavailabilities) for c in frame.company_ids},
        closes_at=study_close_at(calendar=calendar, selected_company_ids=frame.company_ids, slot_records=slots,
                                 unavailabilities=unavailabilities, window_end=frame.window_end),
        issued_by=_ISSUED,
    )
