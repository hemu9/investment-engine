"""Corpus V2 outcome measurement (the Corpus V2 Benchmark B): repricing
vectors for SCREENED_IN raw changes, measured strictly after the label lock.

The engine ran at `T_eval`, before any post-release price existed for it.
Returns are outcome measurements, computed later and kept apart:

- **Prices.** Only through a `prices.PriceAcquisitionBundle` (-004 F6): every
  observation was derived from a capture retrieved after the label lock, and
  the repricing engine is the bundle's own sealed engine. A caller-supplied
  engine or price record is never accepted.
- **Calendar.** A primary outcome uses the bundle's own frozen NYSE calendar
  (-004 P4). Any other calendar is refused.
- **Event session.** `s_e` and `s_l` are the first NYSE sessions whose close
  is at or after the announcement's `earliest` and `latest` availability. If
  they differ, the session is ambiguous and the row is kept with no vector.
  Otherwise the anchor instant is `latest` and the event session is `s_l`.
- **Horizon.** `outcome_as_of` is the close of session S+5, and every return
  uses only prices public by then.
- **Returns.** Event-day, +1 and +5 session returns, and market excess
  against SPY, exactly as `RepricingEngine` defines them. There is no sector
  benchmark (never fabricated) and no classification rule.
- **Provenance.** The candidate must have been read from the slot's own
  chosen body. Each measurement records the bundle hash, the price
  observations visible to it, and the runtime that produced it.

**Primary outcomes are canonical records (-004 A3).** `measure_outcome` takes
its slot, case run, candidate and screening from its caller, so it serves
non-primary work only. A primary outcome is measured only by
`measure_primary_outcomes`, which takes a company and slot and nothing else.
It:

1. reads the persisted CASE_RUN;
2. follows its exact `slot_record_hash` into the canonical acquisition stream,
   and re-derives the SLOT, checking its company, slot and announcement;
3. takes each SCREENED_IN candidate and its screening from that CASE_RUN;
4. takes the label lock from the canonical label stream, and the bundle from
   the canonical price stream;
5. appends one OUTCOME record per candidate to
   `outcomes/<preregistration id>/<company>/slot-<n>`, and publishes it.

A measured candidate is replayed, never measured again.
`verify_primary_outcome` recomputes a persisted OUTCOME from the same
canonical inputs, so a fabricated or modified one is detected."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping, Optional

from investment_engine._immutable import canonical_hash
from investment_engine.change_discovery import ChangeCandidate
from investment_engine.evaluation.corpus_v2.acquisition.captures import acquisition_stream
from investment_engine.evaluation.corpus_v2.acquisition.collector import slot_from_payload
from investment_engine.evaluation.corpus_v2.availability import SlotRecord, SlotStatus
from investment_engine.evaluation.corpus_v2.binding import (
    PreregistrationBinding,
    require_binding,
    require_primary_store,
    require_runtime,
    verified_runtime,
)
from investment_engine.evaluation.corpus_v2.cases import CorpusV2CaseRun
from investment_engine.evaluation.corpus_v2.labels import LabelLock, canonical_label_lock
from investment_engine.evaluation.corpus_v2.prices import (
    MARKET_BENCHMARK_SECURITY_ID,
    PriceAcquisitionBundle,
    PriceAcquisitionRecord,
    label_lock_hash,
    primary_price_bundle,
)
from investment_engine.evaluation.corpus_v2.primary_case import (
    PrimaryCaseRun,
    case_slot,
    read_primary_case_run,
)
from investment_engine.evaluation.corpus_v2.primary_records import (
    PrimaryRecordError,
    append_primary_record,
    read_primary_stream,
    require_verified_runtime_record,
    to_plain,
)
from investment_engine.evaluation.corpus_v2.primary_study import OUTCOME_HORIZON_SESSIONS
from investment_engine.evaluation.corpus_v2.records import RecordStore, StoredRecord, protect_stream_prefix
from investment_engine.evaluation.corpus_v2.runtime import RuntimeAttestation
from investment_engine.evaluation.corpus_v2.screening import RawChangeScreening, ScreenDisposition
from investment_engine.repricing.event_repricing import EventRepricing
from investment_engine.repricing.trading_calendar import TradingCalendar

__all__ = [
    "MARKET_BENCHMARK_SECURITY_ID",
    "OUTCOME_HORIZON_SESSIONS",
    "PriceAcquisitionRecord",
    "OutcomeStatus",
    "CorpusV2OutcomeMeasurement",
    "measure_outcome",
    "outcome_stream",
    "primary_outcome_streams",
    "PrimaryOutcome",
    "measure_primary_outcomes",
    "read_primary_outcomes",
    "verify_primary_outcome",
]


class OutcomeStatus(Enum):
    MEASURED = "MEASURED"
    EVENT_SESSION_AMBIGUOUS = "EVENT_SESSION_AMBIGUOUS"
    NO_SESSION = "NO_SESSION"


@dataclass(frozen=True)
class CorpusV2OutcomeMeasurement:
    binding: PreregistrationBinding
    case_id: str
    candidate_id: str
    security_id: str
    status: OutcomeStatus
    anchor_instant: dt.datetime
    event_session: Optional[dt.date]
    outcome_as_of: Optional[dt.datetime]
    event_repricing: Optional[EventRepricing]
    label_set_hash: str
    price_bundle_hash: str
    visible_price_observation_ids: tuple[str, ...]
    runtime: RuntimeAttestation
    market_benchmark_security_id: str = MARKET_BENCHMARK_SECURITY_ID

    def __post_init__(self) -> None:
        if isinstance(self.binding, PreregistrationBinding) and self.binding.is_primary:
            raise ValueError("a primary outcome exists only as its canonical OUTCOME record (outcomes.PrimaryOutcome)")
        require_runtime("CorpusV2OutcomeMeasurement", self.binding, self.runtime)
        if (self.status is OutcomeStatus.MEASURED) != (self.event_repricing is not None):
            raise ValueError("a repricing vector exists exactly when the outcome was MEASURED")


def measure_outcome(
    *, binding: PreregistrationBinding, slot: SlotRecord, case_run: CorpusV2CaseRun, candidate: ChangeCandidate,
    screening: RawChangeScreening, label_lock: LabelLock, prices: PriceAcquisitionBundle, runtime: RuntimeAttestation,
    calendar: Optional[TradingCalendar] = None,
) -> CorpusV2OutcomeMeasurement:
    """`calendar` is required for non-primary work. A primary outcome uses the
    bundle's own frozen calendar and refuses any other."""
    if not isinstance(prices, PriceAcquisitionBundle):
        raise ValueError("outcomes are measured only from a price acquisition bundle")
    if binding.is_primary:
        if calendar is not None and calendar is not prices.calendar:
            raise ValueError("a primary outcome uses the frozen NYSE calendar of its price bundle, never a caller's calendar")
        raise ValueError(
            "a primary outcome is measured only by measure_primary_outcomes, from the canonical records, never from "
            "caller-supplied slot, case, candidate or screening objects"
        )
    if calendar is None:
        raise ValueError("a non-primary outcome needs an explicit trading calendar")
    for name, artifact in (("slot", slot), ("case_run", case_run), ("screening", screening), ("label_lock", label_lock),
                           ("prices", prices)):
        if artifact.binding != binding:
            raise ValueError(f"{name} was produced under a different preregistration binding")
    if prices.label_lock_hash != label_lock_hash(label_lock) or prices.label_locked_at != label_lock.locked_at:
        raise ValueError("the price bundle was acquired under a different label lock")
    if screening.disposition is not ScreenDisposition.SCREENED_IN:
        raise ValueError("outcomes are measured only for SCREENED_IN raw changes")
    if (screening.case_id, screening.candidate_id) != (case_run.case_id, candidate.candidate_id):
        raise ValueError("the screening does not belong to this case and candidate")
    if slot.status is not SlotStatus.BODY_SELECTED or (slot.company_id, slot.slot_number, slot.announcement_id) != (
        case_run.company_id, case_run.slot_number, case_run.announcement_id,
    ):
        raise ValueError("the case run does not belong to this slot")
    if candidate.current_state is None or candidate.current_state.source_id != case_run.target_document_version_id:
        raise ValueError("the candidate was not read from the slot's own chosen body")

    status, event_session, outcome_as_of, repricing, visible = _measure(
        slot=slot, calendar=calendar, prices=prices, security_id=case_run.company_id, event_reference_id=candidate.candidate_id,
    )
    return CorpusV2OutcomeMeasurement(
        binding=binding, case_id=case_run.case_id, candidate_id=candidate.candidate_id, security_id=case_run.company_id,
        status=status, anchor_instant=slot.announcement_latest, event_session=event_session, outcome_as_of=outcome_as_of,
        event_repricing=repricing, label_set_hash=label_lock.label_set_hash, price_bundle_hash=prices.bundle_hash,
        visible_price_observation_ids=visible, runtime=runtime,
    )


def _measure(
    *, slot: SlotRecord, calendar: TradingCalendar, prices: PriceAcquisitionBundle, security_id: str, event_reference_id: str,
) -> tuple[OutcomeStatus, Optional[dt.date], Optional[dt.datetime], Optional[EventRepricing], tuple[str, ...]]:
    """The frozen Benchmark B measurement of one SCREENED_IN candidate."""
    anchor = slot.announcement_latest
    session_from_earliest = calendar.first_session_at_or_after(slot.announcement_earliest)
    session_from_latest = calendar.first_session_at_or_after(anchor)
    if session_from_earliest is None or session_from_latest is None:
        return OutcomeStatus.NO_SESSION, None, None, None, ()
    if session_from_earliest != session_from_latest:
        return OutcomeStatus.EVENT_SESSION_AMBIGUOUS, None, None, None, ()
    horizon = calendar.session_offset(session_from_latest, OUTCOME_HORIZON_SESSIONS)
    if horizon is None:
        return OutcomeStatus.NO_SESSION, session_from_latest, None, None, ()
    outcome_as_of = calendar.session_close_at(horizon)
    repricing = prices.repricing_engine.evaluate_event_repricing(
        company_id=security_id, security_id=security_id, event_time=anchor, as_of=outcome_as_of, detected_at=outcome_as_of,
        event_reference_id=event_reference_id,
    )
    visible = tuple(sorted(
        prices.visible_observation_ids(security_id, outcome_as_of)
        + prices.visible_observation_ids(MARKET_BENCHMARK_SECURITY_ID, outcome_as_of)
    ))
    return OutcomeStatus.MEASURED, session_from_latest, outcome_as_of, repricing, visible


# --- Canonical primary outcomes (-004 A3) -----------------------------------------------------------

_NAMESPACE = "outcomes"
_CAPABILITY = object()
protect_stream_prefix(f"{_NAMESPACE}/", _CAPABILITY)
_OUTCOME = "OUTCOME"


def outcome_stream(binding: PreregistrationBinding, company_id: str, slot_number: int) -> str:
    return f"{_NAMESPACE}/{binding.preregistration_id}/{company_id}/slot-{slot_number}"


def primary_outcome_streams(binding: PreregistrationBinding, store: RecordStore) -> tuple[str, ...]:
    return store.streams(f"{_NAMESPACE}/{binding.preregistration_id}/")


_ISSUED = object()


@dataclass(frozen=True)
class PrimaryOutcome:
    """A persisted, structurally verified OUTCOME record. Issued only by this module."""

    binding: PreregistrationBinding
    record_hash: str
    case_id: str
    candidate_id: str
    case_run_record_hash: str
    slot_record_hash: str
    label_lock_record_hash: str
    price_bundle_hash: str
    status: OutcomeStatus
    measurement: Mapping[str, Any] = field(repr=False)
    issued_by: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.issued_by is not _ISSUED:
            raise ValueError("a primary outcome is issued only by outcomes, from its canonical OUTCOME record")
        require_binding("PrimaryOutcome", self.binding)

    @property
    def event_repricing(self) -> Optional[Mapping[str, Any]]:
        return self.measurement["event_repricing"]


def _canonical_slot(binding: PreregistrationBinding, store: RecordStore, case: PrimaryCaseRun) -> SlotRecord:
    """The SLOT record the CASE_RUN names, re-derived from the canonical
    acquisition stream. It never comes from a caller."""
    record = store.find(acquisition_stream(binding, case.company_id), case.slot_record_hash)
    if record is None or record.kind != "SLOT" or record.payload.get("binding") != binding.as_list() or not store.is_published(record):
        raise PrimaryRecordError(f"{case.case_id} names no published SLOT record {case.slot_record_hash}")
    slot = slot_from_payload(record.payload["slot"], binding)
    if slot.status is not SlotStatus.BODY_SELECTED or (slot.company_id, slot.slot_number, slot.announcement_id) != (
        case.company_id, case.slot_number, case.announcement_id,
    ):
        raise PrimaryRecordError(f"the SLOT record {case.slot_record_hash} is not {case.case_id}'s slot")
    return slot


def _measurement(
    *, case: PrimaryCaseRun, slot: SlotRecord, candidate_id: str, label_lock: LabelLock, lock_record: StoredRecord,
    prices: PriceAcquisitionBundle,
) -> dict:
    """The deterministic, persisted content of one primary OUTCOME."""
    screening = case.screening(candidate_id)
    if screening.disposition is not ScreenDisposition.SCREENED_IN:
        raise PrimaryRecordError(f"{candidate_id} is not SCREENED_IN; only SCREENED_IN raw changes have an outcome")
    candidate = case.candidate(candidate_id)
    if candidate["current"] is None or candidate["current"]["source_id"] != case.target_document_version_id:
        raise PrimaryRecordError(f"{candidate_id} was not read from {case.case_id}'s own chosen body")
    if prices.label_lock_hash != label_lock_hash(label_lock) or prices.label_lock_record_hash != lock_record.record_hash:
        raise PrimaryRecordError("the price bundle was acquired under another label lock")
    status, event_session, outcome_as_of, repricing, visible = _measure(
        slot=slot, calendar=prices.calendar, prices=prices, security_id=case.company_id, event_reference_id=candidate_id,
    )
    hashes = {r.observation_id: r.observation_hash for r in prices.observations}
    screening_plain = {
        "case_id": screening.case_id, "candidate_id": screening.candidate_id, "metric_id": screening.metric_id,
        "disposition": screening.disposition.value, "reason": screening.reason.value,
        "comparability_status": screening.comparability_status.value, "screen_id": screening.screen_id,
    }
    return {
        "case_id": case.case_id, "candidate_id": candidate_id, "company_id": case.company_id, "slot_number": case.slot_number,
        "case_run_record_hash": case.record_hash, "slot_record_hash": case.slot_record_hash,
        "screening": screening_plain, "screening_sha256": canonical_hash(screening_plain),
        "label_lock_record_hash": lock_record.record_hash, "label_set_hash": label_lock.label_set_hash,
        "price_bundle_hash": prices.bundle_hash, "status": status.value,
        "anchor_instant": slot.announcement_latest.isoformat(),
        "event_session": event_session.isoformat() if event_session is not None else None,
        "outcome_as_of": outcome_as_of.isoformat() if outcome_as_of is not None else None,
        "event_repricing": to_plain(repricing) if repricing is not None else None,
        "visible_price_observations": [[i, hashes[i]] for i in visible],
    }


def _verified_outcomes(
    binding: PreregistrationBinding, case: PrimaryCaseRun, records: tuple[StoredRecord, ...],
) -> dict[str, PrimaryOutcome]:
    required = set(case.benchmark_a.screened_in_candidate_ids)
    outcomes: dict[str, PrimaryOutcome] = {}
    for record in records:
        payload = record.payload
        candidate_id = payload.get("candidate_id")
        if record.kind != _OUTCOME or candidate_id in outcomes:
            raise PrimaryRecordError(f"outcome record {record.record_hash} is a duplicate or not an OUTCOME")
        if candidate_id not in required:
            raise PrimaryRecordError(f"outcome record {record.record_hash} names {candidate_id!r}, not a SCREENED_IN candidate of {case.case_id}")
        if (payload.get("case_id"), payload.get("case_run_record_hash"), payload.get("slot_record_hash")) != (
            case.case_id, case.record_hash, case.slot_record_hash,
        ):
            raise PrimaryRecordError(f"outcome record {record.record_hash} does not belong to {case.case_id}'s canonical CASE_RUN and SLOT")
        require_verified_runtime_record(binding, payload.get("runtime") or {}, f"outcome record {record.record_hash}")
        outcomes[candidate_id] = PrimaryOutcome(
            binding=binding, record_hash=record.record_hash, case_id=case.case_id, candidate_id=candidate_id,
            case_run_record_hash=case.record_hash, slot_record_hash=case.slot_record_hash,
            label_lock_record_hash=payload["label_lock_record_hash"], price_bundle_hash=payload["price_bundle_hash"],
            status=OutcomeStatus(payload["status"]), measurement={k: v for k, v in payload.items() if k not in ("binding", "runtime")},
            issued_by=_ISSUED,
        )
    return outcomes


def _require_case(binding: PreregistrationBinding, store: RecordStore, company_id: str, slot_number: int) -> PrimaryCaseRun:
    case = read_primary_case_run(binding=binding, store=store, company_id=company_id, slot_number=slot_number)
    if case is None:
        raise PrimaryRecordError(f"{company_id} slot {slot_number} has no canonical CASE_RUN")
    return case


def read_primary_outcomes(
    *, binding: PreregistrationBinding, store: RecordStore, company_id: str, slot_number: int,
) -> dict[str, PrimaryOutcome]:
    """The case's persisted OUTCOME records, by candidate, structurally verified."""
    require_binding("read_primary_outcomes", binding)
    require_primary_store("read_primary_outcomes", binding, store)
    case = _require_case(binding, store, company_id, slot_number)
    records = read_primary_stream(store, binding, outcome_stream(binding, company_id, slot_number), namespace=_NAMESPACE)
    return _verified_outcomes(binding, case, records)


def verify_primary_outcome(
    *, binding: PreregistrationBinding, store: RecordStore, outcome: PrimaryOutcome, prices: PriceAcquisitionBundle,
) -> None:
    """Recomputes a persisted OUTCOME from the canonical records and refuses
    any difference (a fabricated or modified outcome)."""
    company_id, slot_number = case_slot(binding, outcome.case_id)
    case = _require_case(binding, store, company_id, slot_number)
    label_lock, lock_record = canonical_label_lock(binding, store)
    expected = _measurement(case=case, slot=_canonical_slot(binding, store, case), candidate_id=outcome.candidate_id,
                            label_lock=label_lock, lock_record=lock_record, prices=prices)
    if to_plain(expected) != outcome.measurement:
        raise PrimaryRecordError(f"OUTCOME {outcome.record_hash} is not the measurement the canonical records give")


def measure_primary_outcomes(
    *, binding: PreregistrationBinding, store: RecordStore, company_id: str, slot_number: int,
) -> dict[str, PrimaryOutcome]:
    """One canonical OUTCOME for each SCREENED_IN candidate of the slot's
    canonical case. Candidates already measured are replayed."""
    require_binding("measure_primary_outcomes", binding)
    if not binding.is_primary:
        raise ValueError("measure_primary_outcomes serves primary results only; use measure_outcome otherwise")
    runtime = verified_runtime(binding)
    require_primary_store("measure_primary_outcomes", binding, store)
    store.sync()
    case = _require_case(binding, store, company_id, slot_number)
    slot = _canonical_slot(binding, store, case)
    label_lock, lock_record = canonical_label_lock(binding, store)
    prices = primary_price_bundle(binding=binding, store=store)
    stream = outcome_stream(binding, company_id, slot_number)
    with store.lease(stream):
        store.sync()
        existing = _verified_outcomes(binding, case, read_primary_stream(store, binding, stream, namespace=_NAMESPACE))
        appended = False
        for candidate_id in case.benchmark_a.screened_in_candidate_ids:
            if candidate_id in existing:
                continue
            payload = _measurement(case=case, slot=slot, candidate_id=candidate_id, label_lock=label_lock,
                                   lock_record=lock_record, prices=prices)
            append_primary_record(store, binding, stream, _OUTCOME, {**payload, "runtime": runtime.to_json_dict()},
                                  namespace=_NAMESPACE, capability=_CAPABILITY)
            appended = True
        if appended:
            store.publish(f"Primary outcomes for {case.case_id}")
    return read_primary_outcomes(binding=binding, store=store, company_id=company_id, slot_number=slot_number)
