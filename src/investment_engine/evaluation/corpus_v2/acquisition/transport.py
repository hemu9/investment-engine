"""Acquisition transport: moves bytes over HTTP and nothing else (-004 F1).

This module is a separately identified component (`runtime.py`,
`TRANSPORT_COMPONENT_ID`). It is excluded from the processing manifest, and
its own manifest hash is recorded on every capture. It cannot alter
interpretation: the capture layer hashes and stores every byte it returns,
and the frozen interpretation code parses only those stored bytes. A
transport fix after the freeze therefore never changes how a stored capture
is read, and every capture names the transport version that fetched it.

SEC's fair-access policy requires a descriptive User-Agent and at most ten
requests per second. This transport sends the repository's existing SEC
User-Agent and waits at least 0.15 s between requests."""

from __future__ import annotations

import datetime as dt
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable, Optional, Protocol

__all__ = [
    "SEC_USER_AGENT", "PRICE_USER_AGENT", "KEPT_HEADERS", "TransportResponse", "TransportError", "Transport", "HttpTransport",
]

SEC_USER_AGENT = "investment-engine-research contact@example.com"
PRICE_USER_AGENT = "Mozilla/5.0"
"""The existing price source's convention (`market_data.fetch_historical_daily_bars`)."""
KEPT_HEADERS = ("content-type", "content-length", "last-modified", "etag", "date")


@dataclass(frozen=True)
class TransportResponse:
    url: str
    status: int
    headers: tuple[tuple[str, str], ...]
    body: bytes
    retrieved_at: dt.datetime

    def header(self, name: str) -> Optional[str]:
        return next((value for key, value in self.headers if key == name.lower()), None)


class TransportError(RuntimeError):
    """No HTTP response at all (DNS, connection, TLS or timeout failure)."""


class Transport(Protocol):
    def get(self, url: str) -> TransportResponse: ...


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class HttpTransport:
    def __init__(
        self, *, user_agent: str = SEC_USER_AGENT, min_interval_seconds: float = 0.15, timeout_seconds: float = 30.0,
        clock: Callable[[], dt.datetime] = _utc_now,
    ) -> None:
        self._user_agent = user_agent
        self._min_interval = min_interval_seconds
        self._timeout = timeout_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._last_request = 0.0

    def get(self, url: str) -> TransportResponse:
        with self._lock:
            wait = self._min_interval - (time.monotonic() - self._last_request)
            if wait > 0:
                time.sleep(wait)
            self._last_request = time.monotonic()
        request = urllib.request.Request(url, headers={"User-Agent": self._user_agent, "Accept-Encoding": "identity"})
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                status, headers, body = response.status, response.headers, response.read()
        except urllib.error.HTTPError as exc:
            status, headers, body = exc.code, exc.headers, exc.read()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise TransportError(f"{type(exc).__name__}: {exc}") from exc
        kept = tuple((name, headers.get(name)) for name in KEPT_HEADERS if headers is not None and headers.get(name) is not None)
        return TransportResponse(url=url, status=status, headers=kept, body=body, retrieved_at=self._clock())
