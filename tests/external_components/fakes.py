"""Synthetic fakes for testing the Phase 0.5 framework's own behavior.

None of these represent a real external library, data provider, or
investment methodology — they exist only to exercise the mechanism (per
instruction: do not fabricate realistic candidate implementations).
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from investment_engine.external_components.contracts import (
    ComponentRequest,
    ContractPayload,
    ContractSchema,
    ExternalComponentAdapter,
)

# A minimal synthetic schema — not a real investment-domain contract, just
# enough shape to prove the allowlist mechanism works.
DEMO_SCHEMA = ContractSchema(
    schema_id="demo", schema_version="1", allowed_fields=frozenset({"value", "flag"})
)

_UNSET = object()  # distinguishes "native not supplied" from "native=None"


def _default_translate(native_output: Any) -> Optional[ContractPayload]:
    """Naive passthrough translate: builds a ContractPayload directly from
    whatever native_output is, against DEMO_SCHEMA. Deliberately naive —
    tests rely on this to demonstrate that the *schema allowlist*, not a
    careful adapter author, is what actually blocks disallowed fields.
    Returns None (an explicit MISSING) when native_output is None."""
    if native_output is None:
        return None
    return ContractPayload(schema=DEMO_SCHEMA, fields=dict(native_output))


class FakeAdapter(ExternalComponentAdapter):
    """A minimal adapter whose fetch/translate behavior is fully controlled
    by the test."""

    def __init__(
        self,
        name: str,
        version: str = "0.0.0-fake",
        *,
        native: Any = _UNSET,
        native_fn: Optional[Callable[[ComponentRequest], Any]] = None,
        translate_fn: Optional[Callable[[Any], Optional[ContractPayload]]] = None,
        raise_on_fetch: Optional[BaseException] = None,
    ) -> None:
        self._name = name
        self._version = version
        self._native = {} if native is _UNSET else native
        self._native_fn = native_fn
        self._translate_fn = translate_fn or _default_translate
        self._raise_on_fetch = raise_on_fetch

    @property
    def component_name(self) -> str:
        return self._name

    @property
    def component_version(self) -> str:
        return self._version

    def fetch_native(self, request: ComponentRequest) -> Any:
        if self._raise_on_fetch is not None:
            raise self._raise_on_fetch
        if self._native_fn is not None:
            return self._native_fn(request)
        return self._native

    def translate(self, native_output: Any) -> Optional[ContractPayload]:
        return self._translate_fn(native_output)


class RawUnwrappedClient:
    """Deliberately does NOT subclass ExternalComponentAdapter — represents
    a raw external library client used incorrectly, i.e. without going
    through our adapter contract."""

    def fetch_native(self, request: ComponentRequest) -> Any:
        return {"echo": request.payload}

    def translate(self, native_output: Any) -> ContractPayload:
        return ContractPayload(schema=DEMO_SCHEMA, fields={})
