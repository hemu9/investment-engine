"""Price acquisition for Corpus V2 outcomes, tied to the prices actually used
(-004 F6).

A `PriceAcquisitionBundle` is built from captured price-series responses
(raw captures, each stamped by the transport with its retrieval time). The
builder:

1. refuses any capture retrieved at or before the label lock;
2. derives every `PriceObservation` from the captured bytes with the existing
   rule (`point_in_time.market_data.price_observations_from_historical_bars`),
   with `ingested_at` = the capture's retrieval time;
3. refuses any observation not ingested and recorded after the lock;
4. builds the `RepricingEngine` over a sealed repository that serves exactly
   those observations and nothing else;
5. records the exact observation ids and hashes, the capture records and the
   lock in one bundle hash.

`outcomes.measure_outcome` accepts only such a bundle, never a caller-supplied
engine, so prices preloaded before the lock cannot be laundered through a
later-dated acquisition record.

**Primary prices (-004 F10/F11 and the price boundary P1-P5).** Under a
primary binding nothing about the prices is the caller's choice:

- **P1, securities and tickers.** The securities are exactly the frozen
  VALIDATION companies plus `SPY`, each under its frozen ticker
  (`PrimaryPricePlan`, from the frozen preregistration). No ticker is ever
  supplied.
- **P2, once.** Each security has exactly one PRICE_SERIES attempt and then
  exactly one SPLIT_HISTORY attempt per label lock. The attempt is recorded
  and published before its request. A failed or interrupted attempt is kept
  as a failure, never re-sampled. A primary binding has one label lock,
  recorded and published before any price request, so no second lock can
  open a second price stream.
- **P3, no pairing.** `primary_price_bundle` takes no captures. It derives
  every capture from the binding's published price stream, refuses any
  record outside the frozen plan, requires every member's attempts, and
  records each member's failure explicitly.
- **P4, window.** One request window for every security, derived from the
  frozen reporting window and the frozen NYSE calendar
  (`derive_price_window`).
- **P5, split history.** Whether a bar may be backdated to its session close
  is derived from the provider's own split events, captured after the
  label lock (`split_history_status`), never supplied. Unusable, mismatched
  or absent evidence fails closed.

Every primary capture is post-lock, made by the frozen transport (which
`capture` uses itself), recorded in the durable store, and published with
its blob before use. `bundle_from_captures`, which takes caller-chosen
captures and split decisions, serves non-primary work only."""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional, Sequence
from zoneinfo import ZoneInfo

from investment_engine._immutable import canonical_hash
from investment_engine.evaluation.corpus_v2.acquisition.captures import (
    CaptureKind,
    RawCapture,
    _append,
    capture,
    capture_bytes,
    load_capture,
)
from investment_engine.evaluation.corpus_v2.acquisition.transport import TransportError
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_binding, require_primary_store
from investment_engine.evaluation.corpus_v2.labels import LabelLock
from investment_engine.evaluation.corpus_v2.records import ConcurrentWriterError, RecordStore, StoredRecord
from investment_engine.evaluation.corpus_v2.runtime import transport_manifest
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.point_in_time.market_data import price_observations_from_historical_bars
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.point_in_time.universe import InMemoryUniverseSnapshotRepository
from investment_engine.repricing import (
    InMemoryEventRepricingRepository,
    InMemoryLongTermReratingRepository,
    InMemoryPriceObservationRepository,
    PriceObservation,
    PriceObservationRepository,
    RepricingEngine,
)
from investment_engine.repricing.trading_calendar import TradingCalendar

__all__ = [
    "MARKET_BENCHMARK_SECURITY_ID",
    "PRICE_SOURCE",
    "PRIMARY_METHODOLOGY_VERSION",
    "SPLIT_HISTORY_PERIOD2",
    "price_series_url",
    "split_history_url",
    "PriceWindow",
    "derive_price_window",
    "PrimaryPricePlan",
    "frozen_price_plan",
    "label_lock_hash",
    "price_stream",
    "price_lock_stream",
    "record_primary_label_lock",
    "capture_price_series",
    "capture_split_history",
    "acquire_primary_prices",
    "declare_price_attempt_interrupted",
    "split_history_status",
    "PriceAcquisitionRecord",
    "PriceObservationRef",
    "PriceSecurityStatus",
    "PriceAcquisitionBundle",
    "bundle_from_captures",
    "primary_price_bundle",
]

MARKET_BENCHMARK_SECURITY_ID = "SPY"
PRICE_SOURCE = "yahoo-finance-chart-v8-daily-close"
PRIMARY_METHODOLOGY_VERSION = "methodology_v2.4"
SPLIT_HISTORY_PERIOD2 = 9_999_999_999
"""The split-history request's open end: the provider answers through its
latest session."""

_MARKET_TIMEZONE = ZoneInfo("America/New_York")
_PRIMARY_KINDS = (CaptureKind.PRICE_SERIES, CaptureKind.SPLIT_HISTORY)
_PURPOSE = {CaptureKind.PRICE_SERIES: "price-series", CaptureKind.SPLIT_HISTORY: "split-history"}
_STARTED = "PRICE_ATTEMPT_STARTED"
_FAILED = "PRICE_ATTEMPT_FAILED"
_LOCK = "LABEL_LOCK"


def price_series_url(ticker: str, *, period1: int, period2: int) -> str:
    """The existing price source (`market_data.fetch_historical_daily_bars`)."""
    return f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?period1={period1}&period2={period2}&interval=1d"


def split_history_url(ticker: str, *, period1: int) -> str:
    """The same provider's split events from `period1` through its latest
    session. The provider lists every split in the requested range under
    `events.splits` and omits the key when there is none. This was checked on
    2026-10-05 against WMT, an excluded DEVELOPMENT company: the request
    reports its 3:1 split of 2024-02-26, and a range without a split has no
    `splits`."""
    return (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?period1={period1}&period2={SPLIT_HISTORY_PERIOD2}"
        "&interval=1d&events=split"
    )


# --- The frozen primary price plan (P1, P4) ----------------------------------------------


@dataclass(frozen=True)
class PriceWindow:
    first_session: dt.date
    last_session: dt.date
    period1: int
    period2: int


def _market_midnight(day: dt.date) -> int:
    return int(dt.datetime.combine(day, dt.time(0), tzinfo=_MARKET_TIMEZONE).timestamp())


def derive_price_window(
    *, window_start: dt.datetime, window_end: dt.datetime, calendar: TradingCalendar, horizon_sessions: int,
) -> PriceWindow:
    """The one request window for every primary security (P4).

    An eligible announcement's whole envelope lies in
    `[window_start, window_end)`, so its event session S (the first session
    closing at or after its `latest`) lies between the first sessions closing
    at or after `window_start` and at or after `window_end`. An outcome reads
    the session before S through S+`horizon_sessions`. The window therefore
    runs from the session before the earliest possible S through
    S+`horizon_sessions` of the latest possible S. `period1` is 00:00
    America/New_York on its first session, and `period2` is 00:00
    America/New_York on the day after its last."""
    require_timezone_aware("window_start", window_start)
    require_timezone_aware("window_end", window_end)
    earliest_event = calendar.first_session_at_or_after(window_start)
    latest_event = calendar.first_session_at_or_after(window_end)
    if earliest_event is None or latest_event is None:
        raise ValueError("the frozen calendar does not cover the reporting window")
    first = calendar.session_before(earliest_event)
    last = calendar.session_offset(latest_event, horizon_sessions)
    if first is None or last is None:
        raise ValueError("the frozen calendar does not cover the price window")
    return PriceWindow(first, last, _market_midnight(first), _market_midnight(last + dt.timedelta(days=1)))


@dataclass(frozen=True)
class PrimaryPricePlan:
    """The frozen primary price acquisition: the securities, in their frozen
    order, each with its frozen ticker, and the one request window."""

    securities: tuple[str, ...]
    tickers: tuple[tuple[str, str], ...]
    window: PriceWindow

    def __post_init__(self) -> None:
        if len(set(self.securities)) != len(self.securities) or [s for s, _ in self.tickers] != list(self.securities):
            raise ValueError("a price plan names each security once, in order, each with its frozen ticker")

    def ticker(self, security_id: str) -> str:
        tickers = dict(self.tickers)
        if security_id not in tickers:
            raise ValueError(f"{security_id!r} is not a security of the frozen primary price plan")
        return tickers[security_id]

    def url(self, security_id: str, kind: CaptureKind) -> str:
        ticker = self.ticker(security_id)
        if kind is CaptureKind.PRICE_SERIES:
            return price_series_url(ticker, period1=self.window.period1, period2=self.window.period2)
        if kind is CaptureKind.SPLIT_HISTORY:
            return split_history_url(ticker, period1=self.window.period1)
        raise ValueError(f"{kind} is not a primary price capture")

    def to_json_dict(self) -> dict:
        return {
            "securities": list(self.securities), "tickers": dict(self.tickers),
            "first_session": self.window.first_session.isoformat(), "last_session": self.window.last_session.isoformat(),
            "period1": self.window.period1, "period2": self.window.period2,
            "price_series_url_template": price_series_url("{ticker}", period1=self.window.period1, period2=self.window.period2),
            "split_history_url_template": split_history_url("{ticker}", period1=self.window.period1),
        }


def frozen_price_plan(binding: PreregistrationBinding) -> PrimaryPricePlan:
    """The frozen price plan of a primary binding, from the frozen preregistration."""
    from investment_engine.evaluation.corpus_v2 import preregistration_004

    if not binding.is_primary or binding.preregistration_id != preregistration_004.PREREGISTRATION_ID:
        raise ValueError(f"{binding.preregistration_id} has no frozen price plan")
    return preregistration_004.price_plan()


# --- Streams and the one label lock (P2) ---------------------------------------------------


def label_lock_hash(lock: LabelLock) -> str:
    return canonical_hash({
        "binding": lock.binding.as_list(), "locked_at": lock.locked_at.isoformat(), "label_set_hash": lock.label_set_hash,
        "record_count": lock.record_count,
    })


def price_stream(binding: PreregistrationBinding, label_lock: LabelLock) -> str:
    return f"prices/{binding.preregistration_id}/{label_lock_hash(label_lock)[:32]}"


def price_lock_stream(binding: PreregistrationBinding) -> str:
    """The binding's one recorded label lock."""
    return f"prices/{binding.preregistration_id}/label-lock"


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _require_primary_store(binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore, what: str) -> None:
    require_binding(what, binding)
    if not binding.is_primary:
        raise ValueError(f"{what} serves primary results only")
    if label_lock.binding != binding:
        raise ValueError("the label lock belongs to another preregistration binding")
    require_primary_store(what, binding, store)


def record_primary_label_lock(*, binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore) -> StoredRecord:
    """Records the one label lock of a primary binding, published, before any
    price is requested. Recording the same lock again returns the existing
    record. Any other lock is refused: there is one global label lock, so
    prices are never acquired a second time under a second lock."""
    _require_primary_store(binding, label_lock, store, "record_primary_label_lock")
    stream = price_lock_stream(binding)
    with store.lease(stream):
        store.sync()
        existing = store.records(stream)
        if existing:
            if existing[0].payload.get("label_lock_hash") != label_lock_hash(label_lock):
                raise ValueError(
                    f"another label lock is already recorded for {binding.preregistration_id}; there is one global label lock"
                )
            record = existing[0]
        else:
            if not _utc_now() > label_lock.locked_at:
                raise ValueError("a label lock cannot be recorded before its own lock time")
            record = _append(store, binding, stream, _LOCK, {
                "label_lock_hash": label_lock_hash(label_lock), "locked_at": label_lock.locked_at.isoformat(),
                "label_set_hash": label_lock.label_set_hash, "record_count": label_lock.record_count,
            })
            store.publish(f"Label lock for {binding.preregistration_id}")
    if not store.is_published(record):
        raise ValueError("the label lock was not durably published")
    return record


def _published_lock_record(binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore) -> StoredRecord:
    records = store.records(price_lock_stream(binding))
    if not records:
        raise ValueError("the label lock is not recorded; call record_primary_label_lock before any price request")
    lock_record = records[0]
    if len(records) != 1 or lock_record.kind != _LOCK or lock_record.payload.get("binding") != binding.as_list():
        raise ValueError("the label-lock stream must hold exactly the one recorded label lock")
    if lock_record.payload.get("label_lock_hash") != label_lock_hash(label_lock):
        raise ValueError("primary prices are acquired and used only under the one recorded label lock")
    if not store.is_published(lock_record):
        raise ValueError("the recorded label lock is not durably published")
    return lock_record


# --- Primary attempts (P2) ------------------------------------------------------------------


def _attempt_key(record: StoredRecord) -> Optional[tuple[str, CaptureKind]]:
    """The (security, kind) an attempt record belongs to, as it records it."""
    if record.kind in (_STARTED, _FAILED):
        try:
            return record.payload.get("security_id"), CaptureKind(record.payload.get("kind"))
        except ValueError:
            return None
    if record.kind == "CAPTURE":
        raw = load_capture(record)
        prefix, _, security_id = raw.purpose.partition(":")
        kind = next((k for k, p in _PURPOSE.items() if p == prefix), None)
        return (security_id, kind) if kind is raw.kind else None
    return None


def _attempt_state(records: Sequence[StoredRecord]) -> dict[tuple[str, CaptureKind], list]:
    """(security, kind) -> [started record, outcome record or None], in stream order."""
    state: dict[tuple[str, CaptureKind], list] = {}
    for record in records:
        key = _attempt_key(record)
        if key is None:
            continue
        if record.kind == _STARTED:
            state.setdefault(key, [record, None])
        elif key in state and state[key][1] is None:
            state[key][1] = record
    return state


def _primary_attempt(
    *, binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore, security_id: str, kind: CaptureKind,
) -> StoredRecord:
    _require_primary_store(binding, label_lock, store, f"a primary {kind.value} capture")
    plan = frozen_price_plan(binding)
    url = plan.url(security_id, kind)
    if transport_manifest().sha256 != binding.transport_identity:
        raise ValueError("the acquisition transport differs from the frozen transport identity; it can never produce a primary capture")
    stream = price_stream(binding, label_lock)
    with store.lease(stream):
        store.sync()
        _published_lock_record(binding, label_lock, store)
        state = _attempt_state(store.records(stream))
        if (security_id, kind) in state:
            started, outcome = state[(security_id, kind)]
            if outcome is not None:
                raise ValueError(
                    f"the {kind.value} of {security_id} was already attempted under this label lock; it is captured once and "
                    "never re-sampled"
                )
            if not started.writer.startswith(f"{store.host_id}/"):
                raise ConcurrentWriterError(
                    f"the {kind.value} of {security_id} was started by another host ({started.writer}) and never closed; "
                    "resolve it with declare_price_attempt_interrupted"
                )
            failed = _append(store, binding, stream, _FAILED, {
                "security_id": security_id, "kind": kind.value, "url": url, "started_record_hash": started.record_hash,
                "reason": "INTERRUPTED: started by a process of this store that did not finish", "declared_by": store.writer,
            })
            store.publish(f"Interrupted {kind.value} for {security_id}")
            return failed
        if kind is CaptureKind.SPLIT_HISTORY:
            price = state.get((security_id, CaptureKind.PRICE_SERIES))
            if price is None or price[1] is None:
                raise ValueError("a security's split-history evidence is captured only after its price series")
        if not _utc_now() > label_lock.locked_at:
            raise ValueError("prices may only be acquired after the label lock")
        started = _append(store, binding, stream, _STARTED, {"security_id": security_id, "kind": kind.value, "url": url})
        store.publish(f"Start {kind.value} for {security_id}")
        raw: Optional[RawCapture] = None
        try:
            record, raw, _ = capture(
                binding=binding, store=store, stream=stream, transport=None, kind=kind, url=url,
                purpose=f"{_PURPOSE[kind]}:{security_id}",
            )
        except TransportError as exc:
            record = _append(store, binding, stream, _FAILED, {
                "security_id": security_id, "kind": kind.value, "url": url, "started_record_hash": started.record_hash,
                "reason": f"TRANSPORT_ERROR: {exc}", "declared_by": store.writer,
            })
        store.publish(f"{kind.value} for {security_id}")
    if not store.is_published(record) or (raw is not None and not store.is_blob_published(raw.body_sha256)):
        raise ValueError(f"the {kind.value} of {security_id} was not durably published")
    return record


def capture_price_series(
    *, binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore, security_id: str,
    ticker: Optional[str] = None, period1: Optional[int] = None, period2: Optional[int] = None, transport=None,
) -> StoredRecord:
    """Captures one raw price-series response, after the lock, into the lock's
    own price stream.

    Under a primary binding the caller names only the security. The ticker,
    the request window and the transport are frozen. The one attempt is
    recorded and published before its request. A second attempt is refused,
    and a failure is kept (P1, P2, P4, F10, F11). The returned record is the
    CAPTURE, or the recorded failure. Non-primary work supplies all four."""
    require_binding("capture_price_series", binding)
    if label_lock.binding != binding:
        raise ValueError("the label lock belongs to another preregistration binding")
    if binding.is_primary:
        supplied = [n for n, v in (("ticker", ticker), ("period1", period1), ("period2", period2), ("transport", transport))
                    if v is not None]
        if supplied:
            raise ValueError(
                f"a primary price capture takes no {', '.join(supplied)}: the ticker, request window and transport are frozen"
            )
        return _primary_attempt(binding=binding, label_lock=label_lock, store=store, security_id=security_id,
                                kind=CaptureKind.PRICE_SERIES)
    if transport is None or ticker is None or period1 is None or period2 is None:
        raise ValueError("a non-primary price capture needs an explicit transport, ticker and request window")
    stream = price_stream(binding, label_lock)
    with store.lease(stream):
        store.sync()
        record, _, _ = capture(
            binding=binding, store=store, stream=stream, transport=transport, kind=CaptureKind.PRICE_SERIES,
            url=price_series_url(ticker, period1=period1, period2=period2), purpose=f"price-series:{security_id}",
        )
        store.publish(f"Price series for {security_id}")
    return record


def capture_split_history(*, binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore, security_id: str) -> StoredRecord:
    """The security's one split-history evidence capture (P5), after its price
    series. Primary results only: non-primary bundles record their split
    decision explicitly."""
    require_binding("capture_split_history", binding)
    if not binding.is_primary:
        raise ValueError("split-history evidence is captured only for primary results")
    return _primary_attempt(binding=binding, label_lock=label_lock, store=store, security_id=security_id,
                            kind=CaptureKind.SPLIT_HISTORY)


def acquire_primary_prices(*, binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore) -> tuple[StoredRecord, ...]:
    """The whole frozen primary price acquisition. It records the label lock,
    then makes, in the frozen order, each security's price series and then its
    split-history evidence. Anything already attempted is skipped, never
    re-sampled. Returns this run's records."""
    require_binding("acquire_primary_prices", binding)
    require_primary_store("acquire_primary_prices", binding, store)
    record_primary_label_lock(binding=binding, label_lock=label_lock, store=store)
    plan = frozen_price_plan(binding)
    made = []
    stream = price_stream(binding, label_lock)
    for security_id in plan.securities:
        for kind in _PRIMARY_KINDS:
            with store.lease(stream):
                store.sync()
                started, outcome = _attempt_state(store.records(stream)).get((security_id, kind), (None, None))
            if started is None or outcome is None:  # never attempted, or left open: _primary_attempt resolves it
                made.append(_primary_attempt(binding=binding, label_lock=label_lock, store=store, security_id=security_id,
                                             kind=kind))
    return tuple(made)


def declare_price_attempt_interrupted(
    *, binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore, security_id: str, kind: CaptureKind,
    operator: str, evidence: str,
) -> StoredRecord:
    """The attested resolution of an attempt another host started and never
    closed. The attempt stays a failure and nothing is re-requested."""
    _require_primary_store(binding, label_lock, store, "declare_price_attempt_interrupted")
    if not operator.strip() or not evidence.strip():
        raise ValueError("an interruption must name its operator and evidence")
    url = frozen_price_plan(binding).url(security_id, kind)
    stream = price_stream(binding, label_lock)
    with store.lease(stream):
        store.sync()
        started, outcome = _attempt_state(store.records(stream)).get((security_id, kind), (None, None))
        if started is None or outcome is not None:
            raise ValueError(f"the {kind.value} of {security_id} has no open attempt")
        failed = _append(store, binding, stream, _FAILED, {
            "security_id": security_id, "kind": kind.value, "url": url, "started_record_hash": started.record_hash,
            "reason": f"INTERRUPTED: declared by {operator}: {evidence}", "declared_by": store.writer,
        })
        store.publish(f"Interrupted {kind.value} for {security_id}")
    return failed


# --- Split history from the provider's own evidence (P5) -------------------------------------


def _chart_series(body: bytes, ticker: str) -> tuple[Optional[dict], str]:
    """The single chart result for `ticker`, or why there is none."""
    try:
        chart = json.loads(body.decode("utf-8"))["chart"]
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        return None, "MALFORMED"
    results = chart.get("result") if isinstance(chart, dict) else None
    if not isinstance(chart, dict) or chart.get("error") is not None or not isinstance(results, list) or len(results) != 1:
        return None, "MALFORMED"
    series = results[0]
    if not isinstance(series, dict) or not isinstance(series.get("meta"), dict):
        return None, "MALFORMED"
    if series["meta"].get("symbol") != ticker:
        return None, f"SYMBOL_MISMATCH: {series['meta'].get('symbol')!r}"
    timestamps = series.get("timestamp")
    if not isinstance(timestamps, list) or not timestamps or not all(isinstance(t, int) for t in timestamps):
        return None, "NO_BARS"
    return series, "OK"


def split_history_status(
    *, ticker: str, price: RawCapture, price_body: bytes, evidence: RawCapture, evidence_body: bytes, calendar: TradingCalendar,
) -> tuple[bool, str]:
    """Whether the security had zero stock splits over the exact interval
    `price_observations_from_historical_bars` requires: from before its
    earliest bar through `ingested_at` (the price capture's retrieval). It is
    True only if all of these hold:

    - the evidence is a successful split-history capture retrieved at or
      after the price capture;
    - it is one well-formed chart result for the same ticker;
    - its bars start no later than the price series' first bar, and reach
      the last session that closed before the price capture;
    - it lists no split (`events.splits` absent or empty).

    Anything else fails closed. Returns (verified, reason)."""
    if evidence.kind is not CaptureKind.SPLIT_HISTORY or evidence.http_status != 200:
        return False, f"SPLIT_EVIDENCE_HTTP_{evidence.http_status}"
    if evidence.retrieved_at < price.retrieved_at:
        return False, "SPLIT_EVIDENCE_PREDATES_THE_PRICE_CAPTURE"
    price_series, price_reason = _chart_series(price_body, ticker)
    if price_series is None:
        return False, f"PRICE_SERIES_{price_reason}"
    series, reason = _chart_series(evidence_body, ticker)
    if series is None:
        return False, f"SPLIT_EVIDENCE_{reason}"
    events = series.get("events")
    splits = events.get("splits") if isinstance(events, dict) else None
    if (events is not None and not isinstance(events, dict)) or (splits is not None and not isinstance(splits, dict)):
        return False, "SPLIT_EVIDENCE_MALFORMED"
    if splits:
        return False, f"SPLIT_IN_INTERVAL: {len(splits)} split event(s) at {', '.join(sorted(str(t) for t in splits))}"
    if min(series["timestamp"]) > min(price_series["timestamp"]):
        return False, "SPLIT_EVIDENCE_STARTS_AFTER_THE_FIRST_BAR"
    next_session = calendar.first_session_at_or_after(price.retrieved_at)
    last_closed = calendar.session_before(next_session) if next_session is not None else None
    if last_closed is None:
        return False, "SPLIT_EVIDENCE_COVERAGE_UNVERIFIABLE"
    if dt.datetime.fromtimestamp(max(series["timestamp"]), tz=dt.timezone.utc).date() < last_closed:
        return False, "SPLIT_EVIDENCE_DOES_NOT_REACH_THE_PRICE_CAPTURE"
    return True, "ZERO_SPLITS_VERIFIED"


# --- The bundle -------------------------------------------------------------------------------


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


def _observation_hash(observation: PriceObservation) -> str:
    return canonical_hash({
        "observation_id": observation.observation_id, "security_id": observation.security_id,
        "trading_date": observation.trading_date.isoformat(), "close_price": observation.close_price,
        "adjustment_basis": observation.adjustment_basis.value,
        "publicly_available_at": observation.publicly_available_at.isoformat(),
        "ingested_at": observation.ingested_at.isoformat(), "recorded_at": observation.recorded_at.isoformat(),
        "claim_id": observation.claim_id, "source_id": observation.source_id,
    })


@dataclass(frozen=True)
class PriceObservationRef:
    observation_id: str
    security_id: str
    ingested_at: dt.datetime
    recorded_at: dt.datetime
    observation_hash: str
    capture_record_hash: str


@dataclass(frozen=True)
class PriceSecurityStatus:
    """One frozen security's acquisition, as a primary bundle records it,
    failures included."""

    security_id: str
    ticker: str
    price_series_record_hash: str
    split_history_record_hash: str
    price_series_status: str
    split_history_verified: bool
    split_history_reason: str
    observation_count: int

    def to_json_dict(self) -> dict:
        return {
            "security_id": self.security_id, "ticker": self.ticker, "price_series_record_hash": self.price_series_record_hash,
            "split_history_record_hash": self.split_history_record_hash, "price_series_status": self.price_series_status,
            "split_history_verified": self.split_history_verified, "split_history_reason": self.split_history_reason,
            "observation_count": self.observation_count,
        }


class _SealedPrices(PriceObservationRepository):
    """Serves exactly the bundle's observations; refuses additions."""

    def __init__(self, inner: InMemoryPriceObservationRepository, observations: Sequence[PriceObservation]) -> None:
        self._inner = inner
        self._ids = frozenset(o.observation_id for o in observations)
        self._hashes = {o.observation_id: _observation_hash(o) for o in observations}

    def add(self, observation: PriceObservation) -> None:
        raise ValueError("a price acquisition bundle is sealed; no observation can be added after acquisition")

    def get(self, observation_id: str) -> Optional[PriceObservation]:
        return self._inner.get(observation_id) if observation_id in self._ids else None

    def research_as_of(self, security_id: str, as_of: dt.datetime) -> tuple[PriceObservation, ...]:
        return tuple(o for o in self._inner.research_as_of(security_id, as_of) if o.observation_id in self._ids)

    def operational_replay_as_of(self, security_id: str, as_of: dt.datetime) -> tuple[PriceObservation, ...]:
        return tuple(o for o in self._inner.operational_replay_as_of(security_id, as_of) if o.observation_id in self._ids)

    def verify_sealed(self) -> None:
        held = set(self._inner._by_id)  # noqa: SLF001 -- the inner repository is private to this bundle
        if held != set(self._ids):
            raise ValueError("the bundle's price repository no longer holds exactly the acquired observations")
        for observation_id, expected in self._hashes.items():
            if _observation_hash(self._inner.get(observation_id)) != expected:
                raise ValueError(f"price observation {observation_id} no longer matches its acquired hash")


_ISSUED = object()


@dataclass(frozen=True)
class PriceAcquisitionBundle:
    binding: PreregistrationBinding
    label_lock_hash: str
    label_locked_at: dt.datetime
    acquisition: PriceAcquisitionRecord
    observations: tuple[PriceObservationRef, ...]
    capture_record_hashes: tuple[str, ...]
    split_history_verified: tuple[tuple[str, bool], ...]
    bundle_hash: str
    security_statuses: tuple[PriceSecurityStatus, ...] = ()
    """Primary bundles only: every frozen security's acquisition, failures included."""
    label_lock_record_hash: Optional[str] = None
    calendar: Optional[TradingCalendar] = field(repr=False, compare=False, default=None)
    """The trading calendar the bundle's observations and engine use (the frozen NYSE calendar for a primary bundle)."""
    _prices: _SealedPrices = field(repr=False, compare=False, default=None)
    _engine: RepricingEngine = field(repr=False, compare=False, default=None)
    issued_by: object = field(repr=False, compare=False, default=None)

    def __post_init__(self) -> None:
        if self.issued_by is not _ISSUED:
            raise ValueError("a price acquisition bundle is issued only by bundle_from_captures or primary_price_bundle")
        require_binding("PriceAcquisitionBundle", self.binding)
        if self.acquisition.binding != self.binding:
            raise ValueError("the acquisition record belongs to another preregistration binding")
        for ref in self.observations:
            if not (ref.ingested_at > self.label_locked_at and ref.recorded_at >= ref.ingested_at):
                raise ValueError(
                    f"price observation {ref.observation_id} was ingested at {ref.ingested_at.isoformat()}, not after the "
                    f"label lock at {self.label_locked_at.isoformat()}"
                )
        if self.acquisition.acquired_at <= self.label_locked_at:
            raise ValueError("prices may only be acquired after the label lock")
        if self.binding.is_primary and not (self.security_statuses and self.label_lock_record_hash and self.calendar is not None):
            raise ValueError("a primary price bundle records every frozen security, its label lock record and its calendar")

    @property
    def repricing_engine(self) -> RepricingEngine:
        self._prices.verify_sealed()
        return self._engine

    def visible_observation_ids(self, security_id: str, as_of: dt.datetime) -> tuple[str, ...]:
        return tuple(sorted(o.observation_id for o in self._prices.research_as_of(security_id, as_of)))


def _engine_over(sealed: _SealedPrices, calendar: TradingCalendar, methodology_version: str, label_lock: LabelLock) -> RepricingEngine:
    return RepricingEngine(
        prices=sealed, universe=InMemoryUniverseSnapshotRepository(), data_health=InMemoryDataHealthRunRepository(),
        event_repricings=InMemoryEventRepricingRepository(), long_term_ratings=InMemoryLongTermReratingRepository(),
        trading_calendar=calendar, long_term_horizon_tolerance_sessions=5,
        market_benchmark_security_id=MARKET_BENCHMARK_SECURITY_ID, sector_benchmark_security_ids={},
        methodology_version=methodology_version, run_id=f"corpus-v2-prices-{label_lock.label_set_hash[:16]}",
        classification_rule=None,
    )


def bundle_from_captures(
    *, binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore,
    captures: Sequence[tuple[str, StoredRecord]], split_history_verified: Mapping[str, bool], calendar: TradingCalendar,
    methodology_version: str = PRIMARY_METHODOLOGY_VERSION,
) -> PriceAcquisitionBundle:
    """A bundle from caller-chosen (security id, PRICE_SERIES capture) pairs
    and caller-supplied split decisions: non-primary work only. A primary
    bundle is built only by `primary_price_bundle`."""
    require_binding("bundle_from_captures", binding)
    if binding.is_primary:
        raise ValueError("a primary price bundle is built only by primary_price_bundle, from the binding's published price stream")
    if label_lock.binding != binding:
        raise ValueError("the label lock belongs to another preregistration binding")
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    inner = InMemoryPriceObservationRepository(documents, chunks)
    refs: list[PriceObservationRef] = []
    observations: list[PriceObservation] = []
    retrieved = []
    for security_id, record in captures:
        raw = load_capture(record)
        if raw.kind is not CaptureKind.PRICE_SERIES or raw.http_status != 200:
            raise ValueError(f"capture {record.record_hash} is not a successful price-series capture")
        if record.stream != price_stream(binding, label_lock) or record.payload.get("binding") != binding.as_list():
            raise ValueError(f"capture {record.record_hash} was not made for this binding and label lock")
        if store.find(record.stream, record.record_hash) != record:
            raise ValueError(f"capture {record.record_hash} is not in the record store")
        if not raw.retrieved_at > label_lock.locked_at:
            raise ValueError(
                f"the {security_id} price series was retrieved at {raw.retrieved_at.isoformat()}, not after the label lock "
                f"at {label_lock.locked_at.isoformat()}; preloaded prices are never used"
            )
        if security_id not in split_history_verified:
            raise ValueError(f"no split-history decision was recorded for {security_id}")
        response = json.loads(capture_bytes(store, record).decode("utf-8"))
        produced = price_observations_from_historical_bars(
            response, security_id=security_id, documents=documents, prices=inner, trading_calendar=calendar,
            ingested_at=raw.retrieved_at, recorded_at=raw.retrieved_at, source_locator=f"{raw.url}#capture={record.record_hash}",
            split_history_verified=split_history_verified[security_id],
        )
        for observation in produced:
            observations.append(observation)
            refs.append(PriceObservationRef(
                observation_id=observation.observation_id, security_id=security_id, ingested_at=observation.ingested_at,
                recorded_at=observation.recorded_at, observation_hash=_observation_hash(observation),
                capture_record_hash=record.record_hash,
            ))
        retrieved.append(raw.retrieved_at)
    if not retrieved:
        raise ValueError("a price bundle needs at least one capture")
    sealed = _SealedPrices(inner, observations)
    lock_hash = label_lock_hash(label_lock)
    split = tuple(sorted(split_history_verified.items()))
    capture_hashes = tuple(record.record_hash for _, record in captures)
    bundle_hash = canonical_hash({
        "binding": binding.as_list(),
        "label_lock_hash": lock_hash, "captures": list(capture_hashes), "split_history_verified": [list(s) for s in split],
        "observations": [[r.observation_id, r.observation_hash] for r in refs],
    })
    return PriceAcquisitionBundle(
        binding=binding, label_lock_hash=lock_hash, label_locked_at=label_lock.locked_at,
        acquisition=PriceAcquisitionRecord(binding, min(retrieved), PRICE_SOURCE, tuple(s for s, _ in captures)),
        observations=tuple(refs), capture_record_hashes=capture_hashes, split_history_verified=split, bundle_hash=bundle_hash,
        calendar=calendar, _prices=sealed, _engine=_engine_over(sealed, calendar, methodology_version, label_lock),
        issued_by=_ISSUED,
    )


def _verified_attempts(
    *, records: Sequence[StoredRecord], plan: PrimaryPricePlan, binding: PreregistrationBinding, store: RecordStore,
    label_lock: LabelLock, lock_record: StoredRecord,
) -> dict[tuple[str, CaptureKind], tuple[StoredRecord, Optional[StoredRecord]]]:
    """Every record of the lock's price stream, re-verified against the frozen
    plan. A record outside the plan, a second attempt, or an unpublished or
    unordered record refuses the whole stream: nothing is ever chosen."""
    attempts: dict[tuple[str, CaptureKind], list] = {}
    for record in records:
        if record.payload.get("binding") != binding.as_list():
            raise ValueError(f"price record {record.record_hash} was written under another binding")
        if not store.is_published(record):
            raise ValueError(f"price record {record.record_hash} is not durably published")
        key = _attempt_key(record)
        if key is None or key[0] not in plan.securities or key[1] not in _PRIMARY_KINDS:
            raise ValueError(f"price record {record.record_hash} ({record.kind}) is outside the frozen price plan")
        security_id, kind = key
        url = plan.url(security_id, kind)
        if record.kind == _STARTED:
            if key in attempts:
                raise ValueError(f"the {kind.value} of {security_id} was attempted more than once; nothing is chosen")
            if record.payload.get("url") != url:
                raise ValueError(f"the {kind.value} attempt of {security_id} requested another URL than the frozen one")
            if kind is CaptureKind.SPLIT_HISTORY:
                price = attempts.get((security_id, CaptureKind.PRICE_SERIES))
                if price is None or price[1] is None:
                    raise ValueError(f"the split-history evidence of {security_id} was requested before its price series")
            attempts[key] = [record, None]
            continue
        if key not in attempts or attempts[key][1] is not None:
            raise ValueError(f"price record {record.record_hash} closes no open {kind.value} attempt of {security_id}")
        if record.kind == _FAILED:
            if record.payload.get("started_record_hash") != attempts[key][0].record_hash or record.payload.get("url") != url:
                raise ValueError(f"price record {record.record_hash} does not close its own attempt")
        else:
            raw = load_capture(record)
            if raw.url != url:
                raise ValueError(f"capture {record.record_hash} fetched another URL than the frozen one")
            if raw.transport_manifest_sha256 != binding.transport_identity:
                raise ValueError(f"capture {record.record_hash} was not made by the frozen transport")
            if not store.is_blob_published(raw.body_sha256):
                raise ValueError(f"the bytes of capture {record.record_hash} are not durably published")
            if not (raw.retrieved_at > label_lock.locked_at and raw.retrieved_at > lock_record.recorded_at):
                raise ValueError(f"capture {record.record_hash} was not retrieved after the recorded label lock")
        attempts[key][1] = record
    return {key: (started, outcome) for key, (started, outcome) in attempts.items()}


def primary_price_bundle(*, binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore) -> PriceAcquisitionBundle:
    """The only builder of a primary price bundle (P3, P5). It takes no
    captures, no split decisions, no calendar and no methodology version.
    Instead it:

    - reads the binding's published price stream under the one recorded
      label lock, and re-verifies every record against the frozen plan;
    - requires both attempts of every frozen security, each closed by a
      capture or a recorded failure;
    - derives each security's split history from its own captured
      evidence;
    - records every member's status, failures included;
    - prices only what the frozen NYSE calendar and the frozen methodology
      allow."""
    _require_primary_store(binding, label_lock, store, "primary_price_bundle")
    from investment_engine.evaluation.corpus_v2.nyse_calendar import nyse_trading_calendar

    plan = frozen_price_plan(binding)
    calendar = nyse_trading_calendar()
    stream = price_stream(binding, label_lock)
    with store.lease(stream):
        store.sync()
        lock_record = _published_lock_record(binding, label_lock, store)
        records = store.records(stream)
    attempts = _verified_attempts(records=records, plan=plan, binding=binding, store=store, label_lock=label_lock,
                                  lock_record=lock_record)
    missing = [f"{s} {k.value}" for s in plan.securities for k in _PRIMARY_KINDS if (s, k) not in attempts]
    if missing:
        raise ValueError(f"the frozen price acquisition is incomplete ({', '.join(missing)}); run acquire_primary_prices")
    unresolved = [f"{s} {k.value}" for (s, k), (_, outcome) in attempts.items() if outcome is None]
    if unresolved:
        raise ValueError(f"price attempts are still open ({', '.join(unresolved)}); resolve them before building the bundle")

    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    inner = InMemoryPriceObservationRepository(documents, chunks)
    refs: list[PriceObservationRef] = []
    observations: list[PriceObservation] = []
    statuses: list[PriceSecurityStatus] = []
    moments = []
    for security_id in plan.securities:
        ticker = plan.ticker(security_id)
        price_record = attempts[(security_id, CaptureKind.PRICE_SERIES)][1]
        split_record = attempts[(security_id, CaptureKind.SPLIT_HISTORY)][1]
        moments.extend(load_capture(r).retrieved_at if r.kind == "CAPTURE" else r.recorded_at for r in (price_record, split_record))
        produced: tuple[PriceObservation, ...] = ()
        if price_record.kind == _FAILED:
            price_status, verified, split_reason = f"FAILED: {price_record.payload['reason']}", False, "NO_PRICE_SERIES"
        else:
            price = load_capture(price_record)
            price_body = capture_bytes(store, price_record)
            series, reason = _chart_series(price_body, ticker) if price.http_status == 200 else (None, f"HTTP_{price.http_status}")
            if series is None:
                price_status, verified, split_reason = f"FAILED: {reason}", False, "NO_PRICE_SERIES"
            else:
                price_status = "CAPTURED"
                if split_record.kind == _FAILED:
                    verified, split_reason = False, f"SPLIT_EVIDENCE_FAILED: {split_record.payload['reason']}"
                else:
                    verified, split_reason = split_history_status(
                        ticker=ticker, price=price, price_body=price_body, evidence=load_capture(split_record),
                        evidence_body=capture_bytes(store, split_record), calendar=calendar,
                    )
                produced = price_observations_from_historical_bars(
                    json.loads(price_body.decode("utf-8")), security_id=security_id, documents=documents, prices=inner,
                    trading_calendar=calendar, ingested_at=price.retrieved_at, recorded_at=price.retrieved_at,
                    source_locator=f"{price.url}#capture={price_record.record_hash}", split_history_verified=verified,
                )
        for observation in produced:
            observations.append(observation)
            refs.append(PriceObservationRef(
                observation_id=observation.observation_id, security_id=security_id, ingested_at=observation.ingested_at,
                recorded_at=observation.recorded_at, observation_hash=_observation_hash(observation),
                capture_record_hash=price_record.record_hash,
            ))
        statuses.append(PriceSecurityStatus(
            security_id=security_id, ticker=ticker, price_series_record_hash=price_record.record_hash,
            split_history_record_hash=split_record.record_hash, price_series_status=price_status,
            split_history_verified=verified, split_history_reason=split_reason, observation_count=len(produced),
        ))
    sealed = _SealedPrices(inner, observations)
    lock_hash = label_lock_hash(label_lock)
    split = tuple((s.security_id, s.split_history_verified) for s in statuses)
    capture_hashes = tuple(h for s in statuses for h in (s.price_series_record_hash, s.split_history_record_hash))
    bundle_hash = canonical_hash({
        "binding": binding.as_list(), "label_lock_hash": lock_hash, "label_lock_record_hash": lock_record.record_hash,
        "price_plan": plan.to_json_dict(), "methodology_version": PRIMARY_METHODOLOGY_VERSION,
        "securities": [s.to_json_dict() for s in statuses],
        "observations": [[r.observation_id, r.observation_hash] for r in refs],
    })
    return PriceAcquisitionBundle(
        binding=binding, label_lock_hash=lock_hash, label_locked_at=label_lock.locked_at,
        acquisition=PriceAcquisitionRecord(binding, min(moments), PRICE_SOURCE, plan.securities),
        observations=tuple(refs), capture_record_hashes=capture_hashes, split_history_verified=split, bundle_hash=bundle_hash,
        security_statuses=tuple(statuses), label_lock_record_hash=lock_record.record_hash, calendar=calendar,
        _prices=sealed, _engine=_engine_over(sealed, calendar, PRIMARY_METHODOLOGY_VERSION, label_lock), issued_by=_ISSUED,
    )
