"""Corpus V2 -003 outcome measurement (the Corpus V2 Benchmark B): repricing
vectors for SCREENED_IN raw changes, measured strictly after the label lock.

The engine ran at `T_eval`, before any post-release price existed for it.
Returns are outcome measurements, computed later and kept apart:

- Only after the label lock, and only from prices acquired after it.
- Event session: `s_e` and `s_l` are the first NYSE sessions whose close is
  at or after the announcement's `earliest` and `latest` availability. If
  they differ, the session is ambiguous and the row is kept with no vector.
  Otherwise the anchor instant is `latest` and the event session is `s_l`.
- `outcome_as_of` is the close of session S+5; every return uses only
  prices public by then. Event-day, +1 and +5 session returns and market
  excess against SPY, exactly as `RepricingEngine` defines them; no sector
  benchmark (never fabricated) and no classification rule.
- The candidate must have been read from the slot's own chosen body."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from investment_engine.change_discovery import ChangeCandidate
from investment_engine.evaluation.corpus_v2.availability import SlotRecord, SlotStatus
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_binding
from investment_engine.evaluation.corpus_v2.cases import CorpusV2CaseRun
from investment_engine.evaluation.corpus_v2.labels import LabelLock
from investment_engine.evaluation.corpus_v2.screening import RawChangeScreening, ScreenDisposition
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.repricing.event_repricing import EventRepricing
from investment_engine.repricing.repricing_engine import RepricingEngine
from investment_engine.repricing.trading_calendar import TradingCalendar

__all__ = [
    "MARKET_BENCHMARK_SECURITY_ID",
    "OUTCOME_HORIZON_SESSIONS",
    "PriceAcquisitionRecord",
    "OutcomeStatus",
    "CorpusV2OutcomeMeasurement",
    "measure_outcome",
]

MARKET_BENCHMARK_SECURITY_ID = "SPY"
OUTCOME_HORIZON_SESSIONS = 5


@dataclass(frozen=True)
class PriceAcquisitionRecord:
    binding: PreregistrationBinding
    acquired_at: dt.datetime
    source: str
    security_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        require_binding("PriceAcquisitionRecord", self.binding)
        require_timezone_aware("acquired_at", self.acquired_at)
        object.__setattr__(self, "security_ids", tuple(self.security_ids))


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
    market_benchmark_security_id: str = MARKET_BENCHMARK_SECURITY_ID

    def __post_init__(self) -> None:
        require_binding("CorpusV2OutcomeMeasurement", self.binding)
        if (self.status is OutcomeStatus.MEASURED) != (self.event_repricing is not None):
            raise ValueError("a repricing vector exists exactly when the outcome was MEASURED")


def measure_outcome(
    *, binding: PreregistrationBinding, slot: SlotRecord, case_run: CorpusV2CaseRun, candidate: ChangeCandidate,
    screening: RawChangeScreening, repricing_engine: RepricingEngine, calendar: TradingCalendar,
    label_lock: LabelLock, price_acquisition: PriceAcquisitionRecord,
) -> CorpusV2OutcomeMeasurement:
    for name, artifact in (("slot", slot), ("case_run", case_run), ("screening", screening),
                           ("label_lock", label_lock), ("price_acquisition", price_acquisition)):
        if artifact.binding != binding:
            raise ValueError(f"{name} was produced under a different preregistration binding")
    if not price_acquisition.acquired_at > label_lock.locked_at:
        raise ValueError("outcomes may only use prices acquired after the label lock")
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

    anchor = slot.announcement_latest
    base = dict(
        binding=binding, case_id=case_run.case_id, candidate_id=candidate.candidate_id, security_id=case_run.company_id,
        anchor_instant=anchor, label_set_hash=label_lock.label_set_hash,
    )
    session_from_earliest = calendar.first_session_at_or_after(slot.announcement_earliest)
    session_from_latest = calendar.first_session_at_or_after(anchor)
    if session_from_earliest is None or session_from_latest is None:
        return CorpusV2OutcomeMeasurement(status=OutcomeStatus.NO_SESSION, event_session=None, outcome_as_of=None, event_repricing=None, **base)
    if session_from_earliest != session_from_latest:
        return CorpusV2OutcomeMeasurement(
            status=OutcomeStatus.EVENT_SESSION_AMBIGUOUS, event_session=None, outcome_as_of=None, event_repricing=None, **base,
        )
    horizon = calendar.session_offset(session_from_latest, OUTCOME_HORIZON_SESSIONS)
    if horizon is None:
        return CorpusV2OutcomeMeasurement(
            status=OutcomeStatus.NO_SESSION, event_session=session_from_latest, outcome_as_of=None, event_repricing=None, **base,
        )
    outcome_as_of = calendar.session_close_at(horizon)
    repricing = repricing_engine.evaluate_event_repricing(
        company_id=case_run.company_id, security_id=case_run.company_id, event_time=anchor, as_of=outcome_as_of,
        detected_at=outcome_as_of, event_reference_id=candidate.candidate_id,
    )
    return CorpusV2OutcomeMeasurement(
        status=OutcomeStatus.MEASURED, event_session=session_from_latest, outcome_as_of=outcome_as_of,
        event_repricing=repricing, **base,
    )
