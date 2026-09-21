# Decision Discipline / Human Decision Checkpoint (§40-41)

**Status: implemented, all 3 proposed slices complete.** Branch `next-component/design`, base commit `cc9865a` (master, Phase 9/Thesis Object merged), design commit `3fb936f` (`docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md`). Full suite: **1222/1222 passing** (1162 pre-existing + 60 new, all under `tests/decision/`). `docs/ENGINE_SPEC.md` was not touched at any point.

## 0. Numbering (unresolved, documented, not silently reconciled)

No canonical `ENGINE_SPEC.md` roadmap phase number is assigned to this component. `ENGINE_SPEC.md`'s own canonical "Phase 9" text (line 3128) bundles "decision reason" together with Counterfactual Ledger/Opportunity Cost under one phase, and does not number Decision Discipline separately anywhere in its Phase 0-15 list. `docs/IMPLEMENTATION_PLAN.md`'s own architecture diagram, by contrast, lists "Human Decision (§40-41)" as its own component, structurally prior to Decision Journal/Counterfactuals. This conflict is stated in `docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` §0 and is carried forward here unresolved — this checkpoint does not assign or rename a phase number to close the gap.

## 1. Naming — `HumanDecision` vs. `decisions`/`human_decisions` (documented, not reconciled)

`docs/data_model.md` itself is internally inconsistent: it names the same persistent-state table `decisions` in one place (line 206, matching `ENGINE_SPEC.md` §67's own table list verbatim) and `human_decisions` in another (line 253). This implementation names the class `HumanDecision` and the module `investment_engine.decision.human_decision`, matching `docs/IMPLEMENTATION_PLAN.md`'s own component-table entry ("Human Decision | §40-41") and emphasizing the JUDGMENT-category, human-owned nature of the record. `docs/ENGINE_SPEC.md` and `docs/data_model.md` were **not** modified to reconcile this naming — per the user's explicit instruction, the implementation/module naming was chosen to best fit the existing repository architecture, and the inconsistency is recorded here rather than silently resolved.

## 2. Four open items — resolved per explicit user decision, not invented

1. **`expected_value_old`/`expected_value_new`/`portfolio_impact`**: present in the schema (§40's own field list) but enforced to be exactly `None` at construction time — a real runtime invariant, not merely an undocumented gap. No expected-value formula or Portfolio component exists anywhere in this codebase; inventing either was explicitly out of scope.
2. **`decision_rule_invoked`**: kept open/free-text. `ENGINE_SPEC.md` defines no exhaustive taxonomy for it, so only structural validation applies (non-blank when supplied).
3. **Root decisions**: `previous_decision_id` and `previous_thesis_version_id` are both independently `Optional`. A decision with a current `ThesisVersion` and no predecessor of either kind is fully legitimate and requires no fabricated comparison/delta information. Deterministic thesis-version comparison (Slice 2) applies only when a predecessor is cited.
4. **`decisions`/`human_decisions` naming**: resolved per §1 above.

## 3. Slice 1 — Schema + repository

**Commit `1fe98bf`.** New package `investment_engine.decision` (`human_decision.py`, `__init__.py`).

```
DecisionAction (Enum):                # §41's closed, verbatim 8-value taxonomy
    BUY, ADD, HOLD, TRIM, EXIT, WATCH, AVOID, NO_ACTION

HumanDecision (frozen dataclass):
    decision_id: str                              # permanent identity
    previous_decision_id: Optional[str]           # decision-to-decision chain

    run_id, methodology_version

    company_id: str
    security_id: Optional[str]

    current_thesis_version_id: str                # required
    previous_thesis_version_id: Optional[str]     # need NOT be the immediate
                                                    # predecessor -- only same
                                                    # thesis_id + PIT-precede

    decision_action: DecisionAction               # JUDGMENT, human-supplied
    decision_reason: str                          # JUDGMENT, required non-blank
                                                    # (a "no material change" reason
                                                    # is explicitly legitimate, per
                                                    # §40's own worked example)
    decision_rule_invoked: Optional[str]          # free text, non-blank when present

    expected_value_old: Optional[float]           # MUST be None (enforced)
    expected_value_new: Optional[float]           # MUST be None (enforced)
    portfolio_impact: Optional[str]               # MUST be None (enforced)

    as_of_time, detected_at, ingested_at, recorded_at
```

`InMemoryHumanDecisionRepository` takes one collaborator (`thesis_versions: ThesisVersionRepository`). `add()` re-validates every local invariant, then independently:

- verifies `current_thesis_version_id` exists, matches company/security, and point-in-time precedes this decision;
- when `previous_thesis_version_id` is cited: verifies it exists, shares the **same** `thesis_id` as the current thesis version's own `thesis_id` (not necessarily the immediate predecessor in the `ThesisVersion` chain), matches company/security, and point-in-time precedes this decision;
- when `previous_decision_id` is cited: verifies it resolves to a real, already-stored `HumanDecision` (in the repository's own store) that matches company/security and point-in-time precedes this decision.

Cycles in the `previous_decision_id` chain cannot be created through normal repository `add()` operations under append-only usage, for the same reason established for `ThesisVersion`'s own chain (`docs/PHASE_9_THESIS_OBJECT_SLICE_2_CHECKPOINT.md` §3): `add()` requires a predecessor to already exist and offers no update/replace operation.

39 tests, `tests/decision/test_human_decision.py`: `DecisionAction` (1), construction invariants including the three enforced-`None` fields and the "no material change" legitimate case (17), repository happy-path including an ancestor-not-immediate-predecessor comparison (6), referential integrity (10), tampering (4).

## 4. Slice 2 — Deterministic comparison assembly

**Commit `078b43d`.** New module `investment_engine.decision.thesis_comparison`.

```
ThesisVersionComparison (frozen dataclass):
    current_thesis_version_id: str
    previous_thesis_version_id: Optional[str]
    has_predecessor: bool

    current_validated_asymmetry_outcome: ValidatedAsymmetryOutcome
    previous_validated_asymmetry_outcome: Optional[ValidatedAsymmetryOutcome]
    validated_asymmetry_outcome_changed: Optional[bool]

    current_mispricing_state: MispricingState
    previous_mispricing_state: Optional[MispricingState]
    mispricing_state_changed: Optional[bool]

    current_survival_state: SurvivalStatus
    previous_survival_state: Optional[SurvivalStatus]
    survival_state_changed: Optional[bool]

    current_payoff_state: Optional[PayoffState]
    previous_payoff_state: Optional[PayoffState]   # may be None even when
                                                     # has_predecessor is True
    payoff_state_changed: Optional[bool]

    current_invalidation_conditions: tuple[str, ...]
    previous_invalidation_conditions: Optional[tuple[str, ...]]
    invalidation_conditions_added: Optional[tuple[str, ...]]      # sorted set diff
    invalidation_conditions_removed: Optional[tuple[str, ...]]    # sorted set diff
```

`assemble_thesis_version_comparison(decision, *, thesis_versions, validated_asymmetry_assessments)` is a pure, deterministic function: it resolves both `ThesisVersion` references (independently re-verifying existence, not assuming `decision` was already checked by a repository) and each one's own `validated_asymmetry_assessment_id`, then diffs the resulting real, stored state. No LLM is involved anywhere in this module — every compared value is already a stored fact one or two reference-hops away.

For a root decision (`previous_thesis_version_id is None`), the function returns the explicit no-predecessor state (`has_predecessor=False`, every `previous_*`/`*_changed` field `None`) rather than synthesizing or guessing a prior thesis. `ThesisVersionComparison.__post_init__` enforces this as a construction-time invariant: every `previous_*`/`*_changed` field must be `None` iff `has_predecessor` is `False`, with one deliberate exception — `previous_payoff_state` may legitimately be `None` even when `has_predecessor` is `True`, since a stored `ValidatedAsymmetryAssessment` may itself have `payoff_state=None` (a `PAYOFF_INDETERMINATE_OR_MISSING` refusal is a valid stored outcome).

10 tests, `tests/decision/test_thesis_comparison.py`: root-decision no-predecessor state, a real classification change (refused/`SURVIVAL_UNKNOWN` → `VALIDATED_ASYMMETRY`) with a genuine invalidation-condition addition, an unchanged/reaffirmed thesis reporting no deltas, missing current/previous `ThesisVersion` references raising, and `ThesisVersionComparison`'s own construction invariants.

## 5. Slice 3 — Golden cases

**Commit (this checkpoint's own commit — see below).** New file `tests/decision/test_decision_golden_cases.py`, mirroring `tests/thesis/test_thesis_golden_cases.py`'s relationship to Phase 9 Slices 1-2: Slices 1/2 already gave exhaustive unit-level invariant coverage on the smallest object graph that could exercise each one; this file proves the same invariants hold against the full, real, richly-classified Phase 8/9 object graph (`_build_full_validated_asymmetry_case`/`_make_assessment`, reused directly, never reimplemented) and composes a few representative end-to-end decision narratives:

| Golden case | Test class |
|---|---|
| Initial/root decision (BUY on a real `VALIDATED_ASYMMETRY` thesis) | `InitialDecisionGoldenCaseTests` |
| Changed thesis version (a decision chain tracking a real refused → `VALIDATED_ASYMMETRY` strengthening) | `ThesisChangeGoldenCaseTests` |
| Unchanged/reaffirmed thesis (§40's own "no material change" worked example) | `ReaffirmedThesisGoldenCaseTests` |
| Invalid version-chain references (unrelated `thesis_id`; missing predecessor) against a real current thesis | `InvalidVersionChainGoldenCaseTests` |
| PIT violation against a real referenced thesis | `PitViolationGoldenCaseTests` |
| Tampering after construction (`portfolio_impact`) against a real graph | `TamperingGoldenCaseTests` |
| Unavailable expected value / unavailable portfolio impact, reconfirmed on a fully composed real decision | `UnavailableExpectedValueAndPortfolioImpactGoldenCaseTests` |
| Free-text decision rule, preserved verbatim and structurally validated | `FreeTextDecisionRuleGoldenCaseTests` |
| Cross-company/security mismatches against a real thesis | `CrossCompanySecurityMismatchGoldenCaseTests` |

11 tests total.

## 6. Results

```
tests.decision.test_human_decision:        Ran 39 tests — OK
tests.decision.test_thesis_comparison:     Ran 10 tests — OK
tests.decision.test_decision_golden_cases: Ran 11 tests — OK
full suite:                                Ran 1222 tests — OK
```

## 7. Explicitly not in this component

- Decision Journal / Counterfactual Ledger / Opportunity Cost (§42-43).
- Portfolio Risk (§44-45).
- Thesis Watch (§46).
- Any expected-value methodology or formula.
- Any position-sizing or automated-recommendation behavior.
- Any modification to `docs/ENGINE_SPEC.md`.
- Any modification to an existing shipped file outside `src/investment_engine/decision/`/`tests/decision/` (this component is additive-only).

## 8. Handoff to Decision Journal / Counterfactuals (§42-43)

Per `docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` §1.1, Decision Journal/Counterfactuals' own canonical text requires a real decision to already exist ("old thesis vs new thesis / decision reason / counterfactual alternatives / opportunity cost") — `HumanDecision` is that real decision, now shipped. Concretely available to a future Decision Journal/Counterfactuals component:

- `HumanDecision` itself, queryable via `InMemoryHumanDecisionRepository.get()`/`for_company()`, with its own `decision_reason`/`decision_rule_invoked`/`decision_action` already the JUDGMENT half of "decision reason" that `ENGINE_SPEC.md`'s canonical Phase 9 text asks for.
- `ThesisVersionComparison`/`assemble_thesis_version_comparison`, which already supplies the deterministic "old thesis vs new thesis" diff half of that same text — a Decision Journal/Counterfactuals component does not need to re-derive this from the version chain.
- The `previous_decision_id` chain, which already gives a full decision history per company/security to build a journal over.

Not yet available, and out of scope for this component: any Counterfactual Ledger schema, any opportunity-cost calculation, any expected-value methodology (`expected_value_old`/`expected_value_new` remain enforced `None` here — a Decision Journal/Counterfactuals component is the first place those could legitimately become populated, and doing so is itself a future methodology decision, not a mechanical unlocking of this component's own invariant). `docs/data_model.md`'s `decision_counterfactuals` table (confirmed separate, `DERIVED`-only, dependent on `decisions`) remains fully unimplemented.
