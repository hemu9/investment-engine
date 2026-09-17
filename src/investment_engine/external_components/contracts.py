"""OUR CONTRACT / PROVIDER ADAPTER boundary.

Implements the ExternalComponentAdapter described in docs/open_source_policy.md
§1 and docs/target_architecture.md: the only sanctioned entry point through
which any external library, data provider, or model output may enter this
system. Concretely, per docs/ENGINE_SPEC.md §11:

    OUR METHODOLOGY -> OUR CONTRACT -> OUR ACCEPTANCE TESTS
                     -> PROVIDER ADAPTER -> EXTERNAL COMPONENT

Never the reverse. Phase 0.5 builds only this mechanism — no real external
library is wired in here.

Corrected per Phase 0.5 review point 2: an adapter's raw/native output from
the external component is UNTRUSTED and must never reach a caller outside
the adapter boundary unchanged. The adapter must explicitly translate that
native output into a ContractPayload — a value that conforms to an
allowlisted schema WE define (ContractSchema). Any field not explicitly
declared in the schema is rejected, regardless of its name — this is the
*primary* boundary. The reserved-methodology-key scan
(assert_no_methodology_leakage) is retained only as defense-in-depth for
cases where a schema itself carelessly allows a container field that could
smuggle a reserved key nested inside it; it is not relied on as the main
mechanism.

Corrected per Phase 0.5 review point 4: a provider call can end in one of
three genuinely different states, which must not be conflated:
  - an exception (an ERROR — handled by callers via try/except, not
    represented here);
  - translate() returns None, meaning the adapter has explicitly determined
    there is no observation for this request (ResponseStatus.MISSING);
  - translate() returns a ContractPayload (ResponseStatus.OK).
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Any, Mapping, Optional

from investment_engine.external_components._immutable import deep_freeze, iter_keys
from investment_engine.external_components.errors import (
    ContractViolationError,
    MethodologyLeakageError,
)

# Field names a ContractPayload must never carry, checked recursively as
# defense-in-depth (docs/open_source_policy.md §1's "external code may not
# silently define" list). This is a starter denylist, not exhaustive or
# spec-enumerated — see the Phase 0.5 completion report's ambiguities. It is
# explicitly NOT the primary boundary; the schema allowlist in
# ContractPayload.__post_init__ is.
RESERVED_METHODOLOGY_KEYS: frozenset[str] = frozenset(
    {
        "materiality",
        "materiality_status",
        "ranking",
        "rank",
        "investment_attractiveness",
        "thesis_validity",
        "decision",
        "recommendation",
        "buy_sell_signal",
        "conviction",
        "score",
        "investment_signal",
    }
)


@dataclass(frozen=True)
class ComponentRequest:
    """An opaque, domain-agnostic request passed to an external component.

    `operation` is descriptive only (e.g. "parse_document"); Phase 0.5 does
    not define any real operations, since no external component is
    integrated yet.
    """

    operation: str
    payload: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ContractSchema:
    """OUR side's declaration of what fields a ContractPayload built
    against it may contain. Only fields listed in `allowed_fields` can ever
    appear — anything else is rejected at construction time, regardless of
    what it's named. This is the allowlist that makes "renaming a field to
    dodge a denylist" ineffective: an unrecognized name is rejected exactly
    as readily as a recognized-but-forbidden one.
    """

    schema_id: str
    schema_version: str
    allowed_fields: frozenset[str]


@dataclass(frozen=True)
class ContractPayload:
    """OUR side's explicitly validated representation of a component's
    output. An adapter's translate() must build one of these field-by-field
    from provider-native output — never by passing the native structure
    through unchanged — and only fields declared in `schema.allowed_fields`
    may be present.
    """

    schema: ContractSchema
    fields: Mapping[str, Any]

    def __post_init__(self) -> None:
        unknown = set(self.fields.keys()) - self.schema.allowed_fields
        if unknown:
            raise ContractViolationError(
                f"payload fields {sorted(unknown)} are not declared in schema "
                f"{self.schema.schema_id!r} v{self.schema.schema_version!r}; only "
                f"explicitly whitelisted fields {sorted(self.schema.allowed_fields)} may "
                "appear in a ContractPayload — an adapter must translate provider output "
                "field-by-field into declared fields, never pass it through "
                "(docs/open_source_policy.md §1)"
            )
        object.__setattr__(self, "fields", deep_freeze(self.fields))


class ResponseStatus(Enum):
    """OK: the provider answered and produced an observation.
    MISSING: the provider call succeeded but the adapter explicitly
    determined there is no observation for this request — distinct from an
    exception, which is an ERROR handled by the caller, not represented as
    a ResponseStatus at all.
    """

    OK = "OK"
    MISSING = "MISSING"


@dataclass(frozen=True)
class ComponentResponse:
    """The only representation of a component's output that ever crosses
    the adapter boundary. `payload` is None if and only if status is
    MISSING."""

    status: ResponseStatus
    payload: Optional[ContractPayload]
    adapter_metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.status is ResponseStatus.OK and self.payload is None:
            raise ContractViolationError("a ResponseStatus.OK response must carry a payload")
        if self.status is ResponseStatus.MISSING and self.payload is not None:
            raise ContractViolationError("a ResponseStatus.MISSING response must not carry a payload")
        object.__setattr__(self, "adapter_metadata", MappingProxyType(dict(self.adapter_metadata)))


class ExternalComponentAdapter(ABC):
    """Base class every provider adapter must subclass.

    A plain object that merely happens to expose matching methods is not an
    adapter — it must explicitly subclass this class. That is what makes
    `isinstance(x, ExternalComponentAdapter)` a reliable gate in
    invoke_via_contract, rather than a duck-typed convention any raw
    external client could accidentally satisfy.

    fetch_native and translate are deliberately separate methods: the
    split makes the "untrusted provider side" vs. "our validated contract
    side" of the boundary a real code seam, not just a convention within a
    single invoke() method.
    """

    @property
    @abstractmethod
    def component_name(self) -> str:
        """A short, stable name identifying the wrapped external component."""

    @property
    @abstractmethod
    def component_version(self) -> str:
        """The version of the wrapped external component, for reproducibility."""

    @abstractmethod
    def fetch_native(self, request: ComponentRequest) -> Any:
        """Call the wrapped external component and return its native,
        untrusted output verbatim (any shape). This value must never be
        returned to callers outside the adapter boundary — see translate()."""

    @abstractmethod
    def translate(self, native_output: Any) -> Optional[ContractPayload]:
        """Translate `native_output` into a ContractPayload conforming to
        one of OUR schemas, or return None if there is explicitly no
        observation for this request (ResponseStatus.MISSING).

        This is where the adapter author decides which provider fields, if
        any, become part of our trusted contract — never a passthrough of
        the native structure. Returning the native output directly (when it
        isn't already a valid ContractPayload) is rejected by
        invoke_via_contract.
        """


def assert_no_methodology_leakage(payload: ContractPayload) -> None:
    """Raise MethodologyLeakageError if any key anywhere within
    payload.fields (including nested) is a reserved methodology key.

    This is defense-in-depth only. The primary boundary is the schema
    allowlist enforced in ContractPayload.__post_init__: a schema that
    never declares a reserved-sounding field name doesn't need this check
    at all. This check exists for the case where a schema permits a generic
    container field (e.g. "metadata") that could carry a reserved key
    nested inside it.
    """
    leaked = RESERVED_METHODOLOGY_KEYS.intersection(iter_keys(payload.fields))
    if leaked:
        raise MethodologyLeakageError(
            f"payload carries reserved methodology key(s) {sorted(leaked)} (possibly nested); "
            "external components may not define materiality, ranking, or investment "
            "decisions (docs/open_source_policy.md §1)"
        )


def invoke_via_contract(
    adapter: ExternalComponentAdapter, request: ComponentRequest
) -> tuple[ComponentResponse, float]:
    """The single sanctioned way to call an external component in this
    system. Returns (response, latency_ms).

    Raises ContractViolationError if `adapter` is not a genuine
    ExternalComponentAdapter subclass instance, or if translate() returns
    anything other than a ContractPayload or None. Raises
    MethodologyLeakageError as a defense-in-depth check on top of the
    schema allowlist. Both checks happen here, once, so every caller
    (AcceptanceSuite, ShadowComparator, and any future workflow code) gets
    the same enforcement rather than relying on each caller to remember to
    check.
    """
    if not isinstance(adapter, ExternalComponentAdapter):
        raise ContractViolationError(
            f"{adapter!r} is not an ExternalComponentAdapter; external components "
            "may only be accessed by subclassing ExternalComponentAdapter "
            "(docs/open_source_policy.md §1)"
        )
    started = time.perf_counter()
    native_output = adapter.fetch_native(request)
    payload = adapter.translate(native_output)
    latency_ms = (time.perf_counter() - started) * 1000.0

    if payload is None:
        return ComponentResponse(status=ResponseStatus.MISSING, payload=None), latency_ms

    if not isinstance(payload, ContractPayload):
        raise ContractViolationError(
            f"{adapter.component_name!r}.translate() returned {type(payload)!r}, not a "
            "ContractPayload (or None for an explicit MISSING observation); provider-native "
            "output must never reach callers outside the adapter boundary unchanged "
            "(docs/open_source_policy.md §1)"
        )
    assert_no_methodology_leakage(payload)
    return ComponentResponse(status=ResponseStatus.OK, payload=payload), latency_ms
