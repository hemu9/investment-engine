"""Synthetic fixtures for Phase 3 (Repricing) tests.

Builds on tests/point_in_time/fixtures.py for the document/evidence-chain
side, exactly as tests/change_discovery/fixtures.py does.
"""

from __future__ import annotations

import datetime as dt
from typing import Mapping, Optional

from tests.point_in_time.fixtures import make_document, utc

from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.point_in_time.universe import InMemoryUniverseSnapshotRepository, UniverseSnapshot
from investment_engine.repricing import (
    ExplicitTradingCalendar,
    InMemoryEventRepricingRepository,
    InMemoryLongTermReratingRepository,
    InMemoryPriceObservationRepository,
    PriceAdjustmentBasis,
    PriceObservation,
    RepricingEngine,
    TradingCalendar,
)

__all__ = [
    "utc",
    "make_document",
    "new_engine_bundle",
    "add_price",
    "add_universe_snapshot",
    "weekday_test_calendar",
]

# A wide, EXPLICIT calendar (every weekday from 2015 through 2035) used as
# the test-fixture default. It is built independently of any test's price
# data — never inferred from "whichever dates happen to have a price" —
# which is exactly the property the engine itself requires (round-6
# review, issue 1). Individual tests that need to exercise a genuine
# calendar gap (a session with no price at all) pass their own narrower
# ExplicitTradingCalendar instead.
_WEEKDAY_CALENDAR_CLOSE_TIME = dt.time(21, 0)


def weekday_test_calendar(
    start: dt.date = dt.date(2015, 1, 1), end: dt.date = dt.date(2035, 12, 31)
) -> ExplicitTradingCalendar:
    sessions = []
    current = start
    one_day = dt.timedelta(days=1)
    while current <= end:
        if current.weekday() < 5:  # Monday-Friday
            sessions.append(current)
        current += one_day
    # A SYNTHETIC test market that closes at 21:00 UTC every session -- stated as an
    # explicit fixed-offset zone (audit M2: the calendar no longer assumes UTC).
    return ExplicitTradingCalendar(sessions, _WEEKDAY_CALENDAR_CLOSE_TIME, market_timezone=dt.timezone.utc)


def new_engine_bundle(
    *,
    market_benchmark_security_id: str = "BENCH-MARKET",
    sector_benchmark_security_ids: Optional[Mapping[str, str]] = None,
    methodology_version: str = "phase3-methodology-v0",
    run_id: str = "run-0001",
    classification_rule=None,
    trading_calendar: Optional[TradingCalendar] = None,
    long_term_horizon_tolerance_sessions: int = 5,
):
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    prices = InMemoryPriceObservationRepository(documents, chunks)
    universe = InMemoryUniverseSnapshotRepository()
    data_health = InMemoryDataHealthRunRepository()
    event_repricings = InMemoryEventRepricingRepository()
    long_term_ratings = InMemoryLongTermReratingRepository()
    engine = RepricingEngine(
        prices=prices,
        universe=universe,
        data_health=data_health,
        event_repricings=event_repricings,
        long_term_ratings=long_term_ratings,
        trading_calendar=trading_calendar or weekday_test_calendar(),
        long_term_horizon_tolerance_sessions=long_term_horizon_tolerance_sessions,
        market_benchmark_security_id=market_benchmark_security_id,
        sector_benchmark_security_ids=dict(sector_benchmark_security_ids or {}),
        methodology_version=methodology_version,
        run_id=run_id,
        classification_rule=classification_rule,
    )
    return {
        "documents": documents,
        "chunks": chunks,
        "prices": prices,
        "universe": universe,
        "data_health": data_health,
        "event_repricings": event_repricings,
        "long_term_ratings": long_term_ratings,
        "engine": engine,
    }


def add_price(
    bundle,
    observation_id: str,
    security_id: str,
    trading_date: dt.date,
    close_price: float,
    *,
    publicly_available_at: dt.datetime,
    adjustment_basis: PriceAdjustmentBasis = PriceAdjustmentBasis.SPLIT_AND_DIVIDEND_ADJUSTED,
    claim_id: Optional[str] = None,
    ingested_at: Optional[dt.datetime] = None,
    recorded_at: Optional[dt.datetime] = None,
    source_type: str = "PROVIDER_FEED",
) -> PriceObservation:
    ingested_at = ingested_at or publicly_available_at
    recorded_at = recorded_at or ingested_at
    doc_id = f"DOC-{observation_id}"
    bundle["documents"].add(
        make_document(
            doc_id,
            f"price feed record {observation_id}",
            publicly_available_at=publicly_available_at,
            ingested_at=ingested_at,
            recorded_at=recorded_at,
            source_type=source_type,
        )
    )
    observation = PriceObservation(
        observation_id=observation_id,
        security_id=security_id,
        trading_date=trading_date,
        close_price=close_price,
        adjustment_basis=adjustment_basis,
        publicly_available_at=publicly_available_at,
        ingested_at=ingested_at,
        recorded_at=recorded_at,
        claim_id=claim_id,
        source_id=doc_id,
    )
    bundle["prices"].add(observation)
    return observation


def add_universe_snapshot(
    bundle,
    security_id: str,
    company_id: str,
    *,
    sector: Optional[str],
    snapshot_date: dt.date,
    publicly_available_at: dt.datetime,
    ticker: str = "TICK",
    ingested_at: Optional[dt.datetime] = None,
    recorded_at: Optional[dt.datetime] = None,
) -> UniverseSnapshot:
    ingested_at = ingested_at or publicly_available_at
    recorded_at = recorded_at or ingested_at
    snapshot = UniverseSnapshot(
        security_id=security_id,
        company_id=company_id,
        ticker=ticker,
        company_name="Test Co",
        cik=None,
        exchange="TEST",
        security_type="COMMON",
        market_cap=None,
        liquidity=None,
        country="US",
        sector=sector,
        industry=None,
        is_active=True,
        snapshot_date=snapshot_date,
        source_published_at=None,
        publicly_available_at=publicly_available_at,
        ingested_at=ingested_at,
        recorded_at=recorded_at,
    )
    bundle["universe"].add(snapshot)
    return snapshot
