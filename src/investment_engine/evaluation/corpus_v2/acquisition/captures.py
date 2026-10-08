"""Immutable raw captures (-004 F1, F11).

`capture` fetches one URL through the transport and stores the exact response
body once, as a content-addressed blob. It then appends a CAPTURE record
naming:

- the URL, the purpose and the HTTP status;
- the content type and retrieval time;
- the body's sha256 and length;
- the transport component's id and manifest hash.

**Namespaces.** Every acquisition and price record lives in its binding's
own namespace (`acquisition/<preregistration id>/...`,
`prices/<preregistration id>/...`) and records that binding. Only this
package can write those namespaces, and only under a binding this process
may use: a primary binding must have been verified by `binding_for`.

**Primary captures (F11).** Under a primary binding there are three more
requirements:

- the store must be a clone of the frozen records repository and branch
  (`binding.require_primary_store`);
- no transport may be supplied: `capture` itself uses the frozen
  `HttpTransport` for the capture kind (`frozen_transport`), with its frozen
  user agent, rate limit and clock, so no caller-configured instance can
  record a capture;
- the transport module's manifest hash, computed from disk at capture time,
  must equal the binding's frozen transport identity.

A changed transport can still produce non-primary captures, but never a
primary one."""

from __future__ import annotations

import datetime as dt
import threading
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional

from investment_engine.evaluation.corpus_v2.acquisition.transport import PRICE_USER_AGENT, SEC_USER_AGENT, HttpTransport
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_binding, require_primary_store
from investment_engine.evaluation.corpus_v2.records import RecordStore, StoredRecord, protect_stream_prefix
from investment_engine.evaluation.corpus_v2.runtime import TRANSPORT_COMPONENT_ID, transport_manifest

__all__ = [
    "CaptureKind",
    "RawCapture",
    "TransportSource",
    "frozen_transport",
    "acquisition_stream",
    "binding_namespaces",
    "capture",
    "capture_bytes",
    "load_capture",
]

_CAPABILITY = object()
protect_stream_prefix("acquisition/", _CAPABILITY)
protect_stream_prefix("prices/", _CAPABILITY)


class CaptureKind(Enum):
    EDGAR_SUBMISSIONS = "EDGAR_SUBMISSIONS"
    EDGAR_SUBMISSIONS_PAGE = "EDGAR_SUBMISSIONS_PAGE"
    EDGAR_FILING_INDEX = "EDGAR_FILING_INDEX"
    EDGAR_PRIMARY_DOCUMENT = "EDGAR_PRIMARY_DOCUMENT"
    EDGAR_EXHIBIT_BODY = "EDGAR_EXHIBIT_BODY"
    PRICE_SERIES = "PRICE_SERIES"
    SPLIT_HISTORY = "SPLIT_HISTORY"


@dataclass(frozen=True)
class RawCapture:
    kind: CaptureKind
    url: str
    purpose: str
    retrieved_at: dt.datetime
    http_status: int
    content_type: Optional[str]
    body_sha256: str
    body_length: int
    transport_component_id: str
    transport_manifest_sha256: str

    def to_payload(self) -> dict:
        return {
            "kind": self.kind.value, "url": self.url, "purpose": self.purpose, "retrieved_at": self.retrieved_at.isoformat(),
            "http_status": self.http_status, "content_type": self.content_type, "body_sha256": self.body_sha256,
            "body_length": self.body_length, "transport_component_id": self.transport_component_id,
            "transport_manifest_sha256": self.transport_manifest_sha256,
        }

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> "RawCapture":
        return cls(
            kind=CaptureKind(payload["kind"]), url=payload["url"], purpose=payload["purpose"],
            retrieved_at=dt.datetime.fromisoformat(payload["retrieved_at"]), http_status=payload["http_status"],
            content_type=payload["content_type"], body_sha256=payload["body_sha256"], body_length=payload["body_length"],
            transport_component_id=payload["transport_component_id"],
            transport_manifest_sha256=payload["transport_manifest_sha256"],
        )


class TransportSource(Enum):
    SEC = "SEC"
    PRICES = "PRICES"


_FROZEN_TRANSPORTS: dict[TransportSource, HttpTransport] = {}
_FROZEN_TRANSPORTS_LOCK = threading.Lock()


def frozen_transport(source: TransportSource) -> HttpTransport:
    """The only transport primary captures use: one shared instance per
    source with the frozen defaults, so the frozen rate limit holds across
    every primary capture in this process."""
    with _FROZEN_TRANSPORTS_LOCK:
        if source not in _FROZEN_TRANSPORTS:
            _FROZEN_TRANSPORTS[source] = HttpTransport(
                user_agent=SEC_USER_AGENT if source is TransportSource.SEC else PRICE_USER_AGENT,
            )
        return _FROZEN_TRANSPORTS[source]


def _frozen_source(kind: CaptureKind) -> TransportSource:
    return TransportSource.PRICES if kind in (CaptureKind.PRICE_SERIES, CaptureKind.SPLIT_HISTORY) else TransportSource.SEC


def acquisition_stream(binding: PreregistrationBinding, company_id: str) -> str:
    return f"acquisition/{binding.preregistration_id}/{company_id}"


def binding_namespaces(binding: PreregistrationBinding) -> tuple[str, str]:
    return f"acquisition/{binding.preregistration_id}/", f"prices/{binding.preregistration_id}/"


def _append(store: RecordStore, binding: PreregistrationBinding, stream: str, kind: str, payload: Mapping[str, Any]) -> StoredRecord:
    """For the acquisition and price modules only: requires a usable binding
    and its own namespace, and records the binding on the payload."""
    require_binding("acquisition record", binding)
    if not stream.startswith(binding_namespaces(binding)):
        raise ValueError(f"stream {stream!r} is outside the namespaces of {binding.preregistration_id}")
    return store.append(stream, kind, {**payload, "binding": binding.as_list()}, capability=_CAPABILITY)


def capture(
    *, binding: PreregistrationBinding, store: RecordStore, stream: str, transport, kind: CaptureKind, url: str, purpose: str,
) -> tuple[StoredRecord, RawCapture, bytes]:
    """Under a primary binding `transport` must be `None`: the frozen
    transport for `kind` is used. Otherwise the caller's transport is used."""
    require_binding("capture", binding)
    if binding.is_primary:
        require_primary_store("capture", binding, store)
        if transport is not None:
            raise ValueError("a primary capture uses only the frozen HttpTransport, built here; no transport may be supplied")
        identity = transport_manifest().sha256
        if identity != binding.transport_identity:
            raise ValueError(
                f"the acquisition transport ({identity}) differs from the frozen transport identity "
                f"({binding.transport_identity}); it can never produce a primary capture"
            )
        transport = frozen_transport(_frozen_source(kind))
        component = TRANSPORT_COMPONENT_ID
    else:
        if transport is None:
            raise ValueError("a non-primary capture needs an explicit transport")
        identity = getattr(transport, "manifest_sha256", None) or transport_manifest().sha256
        component = getattr(transport, "component_id", TRANSPORT_COMPONENT_ID)
    response = transport.get(url)
    body_sha256 = store.put_blob(response.body)
    raw = RawCapture(
        kind=kind, url=url, purpose=purpose, retrieved_at=response.retrieved_at, http_status=response.status,
        content_type=response.header("content-type"), body_sha256=body_sha256, body_length=len(response.body),
        transport_component_id=component, transport_manifest_sha256=identity,
    )
    return _append(store, binding, stream, "CAPTURE", raw.to_payload()), raw, response.body


def load_capture(record: StoredRecord) -> RawCapture:
    if record.kind != "CAPTURE":
        raise ValueError(f"record {record.record_hash} is not a capture")
    return RawCapture.from_payload(record.payload)


def capture_bytes(store: RecordStore, record: StoredRecord) -> bytes:
    """The exact captured bytes, re-verified against the recorded sha256."""
    raw = load_capture(record)
    data = store.get_blob(raw.body_sha256)
    if len(data) != raw.body_length:
        raise ValueError(f"capture {record.record_hash} has the wrong length")
    return data
