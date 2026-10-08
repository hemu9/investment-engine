"""Shared mechanics of the canonical primary records (-004 A1-A6).

The study's single source of truth is the frozen records repository:

    canonical acquisition -> canonical extraction -> persisted CASE_RUN
    -> persisted labels and LABEL_LOCK -> canonical prices
    -> persisted OUTCOME -> deterministic primary analysis
    -> persisted PRIMARY_RESULTS

Each persisted kind lives in its own namespace and is written only by the
module that owns it, through that module's capability:

- `cases/` by `primary_case`;
- `labels/` by `labels`;
- `outcomes/` by `outcomes`;
- `results/` by `analysis`.

This module only holds what those owners share:

- a plain-JSON form for payloads;
- an append that adds the binding and keeps each record in its binding's
  namespace;
- a reader that refuses any record that was not published to the canonical
  repository under the same binding;
- the check that a persisted runtime is the verified frozen one."""

from __future__ import annotations

import dataclasses
import datetime as dt
from enum import Enum
from typing import Any, Mapping

from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding
from investment_engine.evaluation.corpus_v2.records import RecordStore, StoredRecord

__all__ = [
    "to_plain",
    "append_primary_record",
    "read_primary_stream",
    "require_verified_runtime_record",
    "PrimaryRecordError",
]


class PrimaryRecordError(ValueError):
    """A canonical primary record history that is missing, duplicated,
    foreign, unpublished, inconsistent or otherwise not the frozen one."""


def to_plain(value: Any) -> Any:
    """A JSON-ready form: dataclasses as field mappings, enums as values, and
    datetimes and dates in ISO form. Mappings keep their keys (as strings) and
    sequences their order."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: to_plain(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, PreregistrationBinding):
        return value.as_list()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (dt.datetime, dt.date)):
        return value.isoformat()
    if isinstance(value, Mapping):
        return {str(to_plain(k)): to_plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [to_plain(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted(to_plain(v) for v in value)
    return value


def _in_namespace(binding: PreregistrationBinding, stream: str, namespace: str) -> bool:
    root = f"{namespace}/{binding.preregistration_id}"
    return stream == root or stream.startswith(root + "/")


def append_primary_record(
    store: RecordStore, binding: PreregistrationBinding, stream: str, kind: str, payload: Mapping[str, Any], *,
    namespace: str, capability: object,
) -> StoredRecord:
    """For the owning modules only: appends to the binding's own namespace
    and records the binding on the payload."""
    if not binding.is_primary:
        raise PrimaryRecordError(f"{namespace}/ records exist only for a primary preregistration")
    if not _in_namespace(binding, stream, namespace):
        raise PrimaryRecordError(f"stream {stream!r} is outside {namespace}/{binding.preregistration_id}")
    return store.append(stream, kind, {**payload, "binding": binding.as_list()}, capability=capability)


def read_primary_stream(store: RecordStore, binding: PreregistrationBinding, stream: str, *, namespace: str) -> tuple[StoredRecord, ...]:
    """The stream's hash-chained records, each verified to carry the binding
    and to be published to the canonical repository."""
    if not _in_namespace(binding, stream, namespace):
        raise PrimaryRecordError(f"stream {stream!r} is outside {namespace}/{binding.preregistration_id}")
    records = store.records(stream)
    for record in records:
        if record.payload.get("binding") != binding.as_list():
            raise PrimaryRecordError(f"record {record.record_hash} in {stream} was written under another binding")
        if not store.is_published(record):
            raise PrimaryRecordError(f"record {record.record_hash} in {stream} is not published to the canonical repository")
    return records


def require_verified_runtime_record(binding: PreregistrationBinding, runtime: Mapping[str, Any], where: str) -> None:
    """A persisted runtime attestation must have been verified against both
    frozen identities, from a clean tree."""
    if not (
        runtime.get("verified_against") == binding.processing_identity == runtime.get("processing_manifest_sha256")
        and runtime.get("verified_transport_against") == binding.transport_identity == runtime.get("transport_manifest_sha256")
        and runtime.get("dirty_paths") == []
    ):
        raise PrimaryRecordError(f"{where} was not produced by the verified frozen runtime")
