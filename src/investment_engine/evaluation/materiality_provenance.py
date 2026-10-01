"""Which caller-supplied §21 materiality rule governed an evaluation run
(independent audit M3).

Change Discovery never decides MATERIAL itself (`change_discovery.materiality`):
with no rule supplied it reports `NEEDS_RESEARCH` -- the production default.
No canonical production materiality rule exists; choosing one is a
methodology decision (docs/ENGINE_SPEC.md §82, "METHODOLOGY EVOLUTION":
a Method Change RFC or owner decision), never made here. An evaluation
replay may still supply a rule -- the DEVELOPMENT corpus uses a 10%
relative-magnitude test convention -- and everything that run reports
depends on it: which candidates are MATERIAL, hence PROMOTED, hence
Benchmark A/B rows and the downstream brief.

So `run_historical_case()` accepts a rule only as an
`IdentifiedMaterialityRule`: the callable it executes, bound to a
`MaterialityRuleDescriptor` -- a stable `rule_id` plus the rule's stated
semantics -- that every evaluation artifact built from that run carries on
its own face. The descriptor is plain data: the callable itself is never
stored on, or serialized into, any artifact. Its identity is the caller's
explicit statement, not a verification of the callable's behavior. `None`
on an artifact means no rule was supplied (Change Discovery's own default,
under which nothing is MATERIAL) -- never "the canonical rule"."""

from __future__ import annotations

from dataclasses import dataclass

from investment_engine.change_discovery import MaterialityRuleFn

__all__ = ["MaterialityRuleDescriptor", "IdentifiedMaterialityRule"]


@dataclass(frozen=True)
class MaterialityRuleDescriptor:
    """`rule_id` names exactly one rule (the `success_rule_id` discipline of
    docs/ENGINE_SPEC.md §81.8): the same id must never be stated with
    different `semantics`. `semantics` says, in plain language, what the
    rule decides and from which `MaterialityInputs`."""

    rule_id: str
    semantics: str

    def __post_init__(self) -> None:
        for name in ("rule_id", "semantics"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class IdentifiedMaterialityRule:
    """A `MaterialityRuleFn` bound to the descriptor its evaluation
    artifacts will carry -- the only form in which `run_historical_case()`
    accepts a rule."""

    descriptor: MaterialityRuleDescriptor
    rule: MaterialityRuleFn

    def __post_init__(self) -> None:
        if not isinstance(self.descriptor, MaterialityRuleDescriptor):
            raise ValueError(f"descriptor must be a MaterialityRuleDescriptor, got {self.descriptor!r}")
        if not callable(self.rule):
            raise ValueError(f"rule must be a callable MaterialityRuleFn, got {self.rule!r}")
