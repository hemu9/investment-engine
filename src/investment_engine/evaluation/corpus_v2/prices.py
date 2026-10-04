"""Price acquisition for Corpus V2 outcomes, tied to the prices actually used
(-004 F6).

A `PriceAcquisitionBundle` is built only by `bundle_from_captures`. That
function takes the label lock and the captured price-series responses (raw
captures, each stamped by the transport with its retrieval time), and:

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
later-dated acquisition record."""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.evaluation.corpus_v2.acquisition.captures import CaptureKind, capture, capture_bytes, load_capture
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_binding
from investment_engine.evaluation.corpus_v2.labels import LabelLock
from investment_engine.evaluation.corpus_v2.records import RecordStore, StoredRecord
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
    "price_series_url",
    "label_lock_hash",
    "PriceAcquisitionRecord",
    "PriceObservationRef",
    "PriceAcquisitionBundle",
    "price_stream",
    "capture_price_series",
    "bundle_from_captures",
]

MARKET_BENCHMARK_SECURITY_ID = "SPY"
PRICE_SOURCE = "yahoo-finance-chart-v8-daily-close"


def price_series_url(ticker: str, *, period1: int, period2: int) -> str:
    """The existing price source (`market_data.fetch_historical_daily_bars`)."""
    return f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?period1={period1}&period2={period2}&interval=1d"


def label_lock_hash(lock: LabelLock) -> str:
    return canonical_hash({
        "binding": [lock.binding.preregistration_id, lock.binding.commit_sha, lock.binding.content_hash,
                    lock.binding.processing_identity],
        "locked_at": lock.locked_at.isoformat(), "label_set_hash": lock.label_set_hash, "record_count": lock.record_count,
    })


def price_stream(label_lock: LabelLock) -> str:
    return f"prices/{label_lock_hash(label_lock)[:32]}"


def capture_price_series(
    *, binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore, transport, security_id: str, ticker: str,
    period1: int, period2: int,
) -> StoredRecord:
    """Captures one raw price-series response, after the lock, into the lock's
    own price stream (published before use when the store is durable)."""
    require_binding("capture_price_series", binding)
    if label_lock.binding != binding:
        raise ValueError("the label lock belongs to another preregistration binding")
    stream = price_stream(label_lock)
    with store.lease(stream):
        store.sync()
        record, _, _ = capture(
            store=store, stream=stream, transport=transport, kind=CaptureKind.PRICE_SERIES,
            url=price_series_url(ticker, period1=period1, period2=period2), purpose=f"price-series:{security_id}",
        )
        store.publish(f"Price series for {security_id}")
    return record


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
    _prices: _SealedPrices = field(repr=False, compare=False, default=None)
    _engine: RepricingEngine = field(repr=False, compare=False, default=None)
    issued_by: object = field(repr=False, compare=False, default=None)

    def __post_init__(self) -> None:
        if self.issued_by is not _ISSUED:
            raise ValueError("a price acquisition bundle is issued only by bundle_from_captures")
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

    @property
    def repricing_engine(self) -> RepricingEngine:
        self._prices.verify_sealed()
        return self._engine

    def visible_observation_ids(self, security_id: str, as_of: dt.datetime) -> tuple[str, ...]:
        return tuple(sorted(o.observation_id for o in self._prices.research_as_of(security_id, as_of)))


def bundle_from_captures(
    *, binding: PreregistrationBinding, label_lock: LabelLock, store: RecordStore,
    captures: Sequence[tuple[str, StoredRecord]], split_history_verified: Mapping[str, bool], calendar: TradingCalendar,
    methodology_version: str = "methodology_v2.4",
) -> PriceAcquisitionBundle:
    """`captures`: (security id, PRICE_SERIES capture record) pairs, read back
    from the record store with their exact bytes."""
    require_binding("bundle_from_captures", binding)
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
    engine = RepricingEngine(
        prices=sealed, universe=InMemoryUniverseSnapshotRepository(), data_health=InMemoryDataHealthRunRepository(),
        event_repricings=InMemoryEventRepricingRepository(), long_term_ratings=InMemoryLongTermReratingRepository(),
        trading_calendar=calendar, long_term_horizon_tolerance_sessions=5,
        market_benchmark_security_id=MARKET_BENCHMARK_SECURITY_ID, sector_benchmark_security_ids={},
        methodology_version=methodology_version, run_id=f"corpus-v2-prices-{label_lock.label_set_hash[:16]}",
        classification_rule=None,
    )
    lock_hash = label_lock_hash(label_lock)
    split = tuple(sorted(split_history_verified.items()))
    capture_hashes = tuple(record.record_hash for _, record in captures)
    bundle_hash = canonical_hash({
        "binding": [binding.preregistration_id, binding.commit_sha, binding.content_hash, binding.processing_identity],
        "label_lock_hash": lock_hash, "captures": list(capture_hashes), "split_history_verified": [list(s) for s in split],
        "observations": [[r.observation_id, r.observation_hash] for r in refs],
    })
    return PriceAcquisitionBundle(
        binding=binding, label_lock_hash=lock_hash, label_locked_at=label_lock.locked_at,
        acquisition=PriceAcquisitionRecord(binding, min(retrieved), PRICE_SOURCE, tuple(s for s, _ in captures)),
        observations=tuple(refs), capture_record_hashes=capture_hashes, split_history_verified=split, bundle_hash=bundle_hash,
        _prices=sealed, _engine=engine, issued_by=_ISSUED,
    )
