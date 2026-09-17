"""Tests for investment_engine.external_components.contracts.

Covers Phase 0.5 required behavior #1 (adapter contract) and the
strengthened contract-boundary invariants from the Phase 0.5 review
(point 2): provider-native output must never reach callers unchanged, and
nested or renamed provider fields cannot bypass the intended boundary.
"""

from __future__ import annotations

import unittest

from investment_engine.external_components.contracts import (
    ComponentRequest,
    ContractPayload,
    ContractSchema,
    ExternalComponentAdapter,
    ResponseStatus,
    invoke_via_contract,
)
from investment_engine.external_components.errors import (
    ContractViolationError,
    MethodologyLeakageError,
)
from tests.external_components.fakes import DEMO_SCHEMA, FakeAdapter, RawUnwrappedClient


class InvokeViaContractTests(unittest.TestCase):
    def test_conforming_adapter_can_be_invoked(self) -> None:
        adapter = FakeAdapter("demo", native={"value": 42})
        response, latency_ms = invoke_via_contract(adapter, ComponentRequest("noop"))
        self.assertEqual(response.status, ResponseStatus.OK)
        self.assertEqual(response.payload.fields, {"value": 42})  # type: ignore[union-attr]
        self.assertGreaterEqual(latency_ms, 0.0)

    def test_raw_client_not_subclassing_adapter_is_rejected(self) -> None:
        with self.assertRaises(ContractViolationError):
            invoke_via_contract(RawUnwrappedClient(), ComponentRequest("noop"))  # type: ignore[arg-type]

    def test_bare_abc_cannot_be_instantiated_without_implementing_the_contract(self) -> None:
        class BareAdapter(ExternalComponentAdapter):
            pass

        with self.assertRaises(TypeError):
            BareAdapter()  # type: ignore[abstract]

    def test_translate_returning_native_output_directly_is_rejected(self) -> None:
        # A lazy/malicious adapter that just hands back the native output
        # instead of an explicit ContractPayload must be rejected — raw
        # provider output must never become the trusted downstream
        # interface.
        adapter = FakeAdapter("bad", native={"value": 1}, translate_fn=lambda native: native)
        with self.assertRaises(ContractViolationError):
            invoke_via_contract(adapter, ComponentRequest("noop"))

    def test_translate_returning_none_is_an_explicit_missing_response(self) -> None:
        adapter = FakeAdapter("demo", native=None)  # default translate_fn -> None for None native
        response, _ = invoke_via_contract(adapter, ComponentRequest("noop"))
        self.assertEqual(response.status, ResponseStatus.MISSING)
        self.assertIsNone(response.payload)

    def test_extra_or_renamed_provider_fields_cannot_bypass_the_allowlist(self) -> None:
        # Naive passthrough translate; native output carries a reserved key
        # alongside a legitimate one. It is rejected purely because
        # "materiality" was never declared allowed by DEMO_SCHEMA — renaming
        # it to some other unrecognized name would fail identically, since
        # the allowlist doesn't pattern-match forbidden names at all, it
        # simply refuses anything not pre-approved.
        adapter = FakeAdapter("leaky", native={"value": 1, "materiality": "HIGH"})
        with self.assertRaises(ContractViolationError):
            invoke_via_contract(adapter, ComponentRequest("noop"))

        adapter_renamed = FakeAdapter("leaky-renamed", native={"value": 1, "materiality_score": "HIGH"})
        with self.assertRaises(ContractViolationError):
            invoke_via_contract(adapter_renamed, ComponentRequest("noop"))

    def test_nested_reserved_key_is_still_caught_by_defense_in_depth(self) -> None:
        # A schema that (perhaps carelessly) allows a generic nested field.
        # The allowlist alone would let this through, since "nested" itself
        # is a declared field; the recursive reserved-key scan is what
        # catches the smuggled key inside it.
        permissive_schema = ContractSchema(
            schema_id="permissive", schema_version="1", allowed_fields=frozenset({"nested"})
        )
        adapter = FakeAdapter(
            "leaky-nested",
            native={"nested": {"materiality": "HIGH"}},
            translate_fn=lambda native: ContractPayload(schema=permissive_schema, fields=native),
        )
        with self.assertRaises(MethodologyLeakageError):
            invoke_via_contract(adapter, ComponentRequest("noop"))

    def test_contract_payload_rejects_non_json_like_field_values(self) -> None:
        with self.assertRaises(TypeError):
            ContractPayload(schema=DEMO_SCHEMA, fields={"value": object()})

    def test_component_response_status_and_payload_must_be_consistent(self) -> None:
        from investment_engine.external_components.contracts import ComponentResponse

        with self.assertRaises(ContractViolationError):
            ComponentResponse(status=ResponseStatus.OK, payload=None)
        with self.assertRaises(ContractViolationError):
            ComponentResponse(
                status=ResponseStatus.MISSING,
                payload=ContractPayload(schema=DEMO_SCHEMA, fields={"value": 1}),
            )


if __name__ == "__main__":
    unittest.main()
