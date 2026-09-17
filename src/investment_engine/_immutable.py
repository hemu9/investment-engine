"""Shared helpers for freezing caller-supplied configuration data and
computing stable fingerprints over it.

Used by both acceptance.py (Criterion.parameters) and contracts.py
(ContractPayload.fields) so that neither can be mutated by a caller after
construction, and so both can produce a stable content fingerprint.

Deliberately restricted to JSON-like primitives (str, int, float, bool,
None, and nested dict/list of these) — this is not a general-purpose deep
freeze utility, just enough to close the specific mutation hole described
in the Phase 0.5 review, without building a plugin/serialization framework.
"""

from __future__ import annotations

import hashlib
import json
from types import MappingProxyType
from typing import Any, Iterator, Mapping


def deep_freeze(value: Any) -> Any:
    """Recursively convert dict -> MappingProxyType and list/tuple -> tuple,
    building entirely new containers (never referencing the caller's
    original ones), so later mutation of the caller's input cannot affect
    the frozen result. Raises TypeError for anything not JSON-like."""
    if isinstance(value, Mapping):
        return MappingProxyType({k: deep_freeze(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(deep_freeze(v) for v in value)
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    raise TypeError(
        f"expected a JSON-like value (str/int/float/bool/None/dict/list), got {type(value).__name__}"
    )


def to_plain(value: Any) -> Any:
    """Inverse of deep_freeze, for JSON serialization / equality against
    plain Python structures."""
    if isinstance(value, Mapping):
        return {k: to_plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_plain(v) for v in value]
    return value


def iter_keys(value: Any) -> Iterator[str]:
    """Yield every mapping key found anywhere in value, recursively."""
    if isinstance(value, Mapping):
        for k, v in value.items():
            yield k
            yield from iter_keys(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from iter_keys(v)


def canonical_hash(value: Any) -> str:
    """A stable SHA-256 fingerprint over a JSON-like structure, independent
    of dict key order."""
    canonical = json.dumps(to_plain(value), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
