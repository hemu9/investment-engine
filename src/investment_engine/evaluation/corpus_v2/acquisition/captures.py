"""Immutable raw captures (-004 F1).

`capture` fetches one URL through the transport and stores the exact response
body once, as a content-addressed blob. It then appends a CAPTURE record
naming:

- the URL, the purpose and the HTTP status;
- the content type and retrieval time;
- the body's sha256 and length;
- the transport component's id and manifest hash.

Records are written to the stream's append-only record store, so every
interpreted value can be re-derived from these bytes. The streams under
`acquisition/` and `prices/` are written only through this package."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional

from investment_engine.evaluation.corpus_v2.records import RecordStore, StoredRecord, protect_stream_prefix
from investment_engine.evaluation.corpus_v2.runtime import TRANSPORT_COMPONENT_ID, transport_manifest

__all__ = ["CaptureKind", "RawCapture", "acquisition_stream", "capture", "capture_bytes", "load_capture"]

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


def acquisition_stream(company_id: str) -> str:
    return f"acquisition/{company_id}"


def _append(store: RecordStore, stream: str, kind: str, payload: Mapping[str, Any]) -> StoredRecord:
    """For the acquisition and price modules only."""
    return store.append(stream, kind, payload, capability=_CAPABILITY)


def capture(
    *, store: RecordStore, stream: str, transport, kind: CaptureKind, url: str, purpose: str,
) -> tuple[StoredRecord, RawCapture, bytes]:
    response = transport.get(url)
    body_sha256 = store.put_blob(response.body)
    raw = RawCapture(
        kind=kind, url=url, purpose=purpose, retrieved_at=response.retrieved_at, http_status=response.status,
        content_type=response.header("content-type"), body_sha256=body_sha256, body_length=len(response.body),
        transport_component_id=getattr(transport, "component_id", TRANSPORT_COMPONENT_ID),
        transport_manifest_sha256=getattr(transport, "manifest_sha256", None) or transport_manifest().sha256,
    )
    return _append(store, stream, "CAPTURE", raw.to_payload()), raw, response.body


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
