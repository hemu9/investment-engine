"""Q2 Stage 2 pilot: conservative cost accounting and the preflight gate (arithmetic only; no API calls).

The gate applies to a preflight token-count estimate of the complete request. It is not a cap on billed input:
token counts are estimates, the API may add system prompts (structured outputs, thinking), and billing follows
the returned usage. max_tokens is the only hard cap enforced by the API, and it caps output only.
The approved amount is a stop threshold for this ledger, not a guaranteed ceiling on the invoice.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

M = Decimal(1_000_000)


class Ledger:
    def __init__(self, *, approved_usd: Decimal, max_invocations: int, input_gate_tokens: int, margin: Decimal,
                 allowance_tokens: int, max_tokens: int, input_usd_per_mtok: Decimal, output_usd_per_mtok: Decimal,
                 multiplier: Decimal = Decimal(1)) -> None:
        self.approved, self.max_invocations, self.gate = approved_usd, max_invocations, input_gate_tokens
        self.margin, self.allowance, self.max_tokens = margin, allowance_tokens, max_tokens
        self.p_in, self.p_out, self.mult = input_usd_per_mtok, output_usd_per_mtok, multiplier
        self.entries: list[dict] = []
        self.stopped: Optional[str] = None

    def input_upper(self, counted_input: int) -> Decimal:
        return Decimal(counted_input) * (1 + self.margin) + self.allowance

    def upper_estimate(self, counted_input: int) -> Decimal:
        """Counted input plus margin plus allowance at the input price, plus the full output cap."""
        return ((self.input_upper(counted_input) * self.p_in + Decimal(self.max_tokens) * self.p_out) / M) * self.mult

    def charged(self) -> Decimal:
        return sum((e["charge_usd"] for e in self.entries), Decimal(0))

    def preflight(self, counted_input: Optional[int]) -> tuple[bool, str]:
        if self.stopped:
            return False, f"STOPPED: {self.stopped}"
        if len(self.entries) >= self.max_invocations:
            return False, "INVOCATION_LIMIT"
        if counted_input is None:
            return False, "NO_PREFLIGHT_COUNT"
        if counted_input > self.gate:
            return False, "INPUT_GATE_EXCEEDED"
        if self.charged() + self.upper_estimate(counted_input) > self.approved:
            return False, "BUDGET_THRESHOLD"
        return True, "OK"

    @staticmethod
    def billed_input(usage: dict) -> Decimal:
        """Cache writes count twice and cache reads once (no caching is requested; this only errs high)."""
        return (Decimal(usage.get("input_tokens") or 0) + 2 * Decimal(usage.get("cache_creation_input_tokens") or 0)
                + Decimal(usage.get("cache_read_input_tokens") or 0))

    def usage_cost(self, usage: dict) -> Decimal:
        out = Decimal(usage.get("output_tokens") or 0)
        return ((self.billed_input(usage) * self.p_in + out * self.p_out) / M) * self.mult

    def record(self, label: str, counted_input: int, usage: Optional[dict]) -> dict:
        """Every attempted call is charged. Missing usage is charged at the upper estimate, never zero. Reported
        input above the input upper estimate (the margin assumption failed) stops further calls."""
        upper = self.upper_estimate(counted_input)
        if usage is None or usage.get("input_tokens") is None or usage.get("output_tokens") is None:
            e = {"label": label, "basis": "MISSING_USAGE_UPPER_ESTIMATE", "charge_usd": upper}
        else:
            e = {"label": label, "basis": "REPORTED_USAGE", "charge_usd": self.usage_cost(usage),
                 "upper_estimate_usd": upper, "counted_input": counted_input,
                 "billed_input": self.billed_input(usage)}
            if e["billed_input"] > self.input_upper(counted_input) or e["charge_usd"] > upper:
                e["estimate_exceeded"] = True
                self.stopped = f"usage of {label} exceeded its upper estimate"
        self.entries.append(e)
        return e


def planning_bound(*, calls: int, input_gate_tokens: int, margin: Decimal, allowance_tokens: int, max_tokens: int,
                   input_usd_per_mtok: Decimal, output_usd_per_mtok: Decimal, multiplier: Decimal = Decimal(1)) -> dict:
    """The largest amount the ledger would record if every call were admitted at the gate and either used its full
    output cap or returned no usage. Not a ceiling on billing."""
    led = Ledger(approved_usd=Decimal("Infinity"), max_invocations=calls, input_gate_tokens=input_gate_tokens,
                 margin=margin, allowance_tokens=allowance_tokens, max_tokens=max_tokens,
                 input_usd_per_mtok=input_usd_per_mtok, output_usd_per_mtok=output_usd_per_mtok, multiplier=multiplier)
    per_call = led.upper_estimate(input_gate_tokens)
    return {"per_call_usd": per_call, "total_usd": per_call * calls}
