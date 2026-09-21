# Decision Discipline / Human Decision Checkpoint (§40-41)

**Status: implemented, all 3 proposed slices complete, plus a pre-merge correction (§9).** Branch `next-component/design`, base commit `cc9865a` (master, Phase 9/Thesis Object merged), design commit `3fb936f` (`docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md`). Full suite: **1242/1242 passing** (1162 pre-existing + 80 new, all under `tests/decision/`). `docs/ENGINE_SPEC.md` was not touched at any point.

**Pre-merge review finding (see §9):** a review before merging this branch found that the originally-shipped Slices 1-2 omitted two things the design document itself had already called for — §9.3/§81.3's decision-execution-context fields, and §40's `OLD/NEW PROBABILITIES`/`OLD/NEW IMPLIED EXPECTATIONS` on `ThesisVersionComparison`. Both are now implemented; §3-4 below describe the corrected, final schema (not the original, incomplete one), and §9 documents exactly what changed and why.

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

**Commit `1fe98bf`; `execution_context` added in the §9 pre-merge correction.** New package `investment_engine.decision` (`human_decision.py`, `__init__.py`).

```
DecisionAction (Enum):                # §41's closed, verbatim 8-value taxonomy
    BUY, ADD, HOLD, TRIM, EXIT, WATCH, AVOID, NO_ACTION

DecisionExecutionContext (frozen dataclass):   # §9.3/§81.3 -- added in §9
    decision_timestamp: dt.datetime               # REQUIRED, tz-aware
    market_session_state: Optional[str]           # free text, no producer yet
    earliest_executable_timestamp: Optional[dt.datetime]
    evaluation_entry_price: Optional[float]       # finite, positive, when present
    execution_price_method: Optional[str]         # free text, no taxonomy defined
    reference_execution_price: Optional[float]    # finite, positive, when present
    spread_slippage_assumption: Optional[str]     # free text, no methodology invented
    liquidity_state: Optional[str]                # free text, no producer yet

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

    execution_context: DecisionExecutionContext   # REQUIRED container; only its own
                                                    # decision_timestamp is required --
                                                    # added in §9, see there for why

    as_of_time, detected_at, ingested_at, recorded_at
```

`InMemoryHumanDecisionRepository` takes one collaborator (`thesis_versions: ThesisVersionRepository`). `add()` re-validates every local invariant (including `execution_context`'s own nested invariants, catching a tampered nested `DecisionExecutionContext` exactly as `HorizonSpec`'s own nested-tampering precedent established), then independently:

- verifies `current_thesis_version_id` exists, matches company/security, and point-in-time precedes this decision;
- when `previous_thesis_version_id` is cited: verifies it exists, shares the **same** `thesis_id` as the current thesis version's own `thesis_id` (not necessarily the immediate predecessor in the `ThesisVersion` chain), matches company/security, and point-in-time precedes this decision;
- when `previous_decision_id` is cited: verifies it resolves to a real, already-stored `HumanDecision` (in the repository's own store) that matches company/security and point-in-time precedes this decision.

Cycles in the `previous_decision_id` chain cannot be created through normal repository `add()` operations under append-only usage, for the same reason established for `ThesisVersion`'s own chain (`docs/PHASE_9_THESIS_OBJECT_SLICE_2_CHECKPOINT.md` §3): `add()` requires a predecessor to already exist and offers no update/replace operation.

51 tests, `tests/decision/test_human_decision.py`: `DecisionAction` (1), `DecisionExecutionContext` construction invariants (10, added in §9), `HumanDecision` construction invariants including the three enforced-`None` fields, the "no material change" legitimate case, and the new `execution_context` type check (19), repository happy-path including an ancestor-not-immediate-predecessor comparison (5), referential integrity (11), tampering including the new nested `execution_context` case (5).

## 4. Slice 2 — Deterministic comparison assembly

**Commit `078b43d`; `ScenarioProbabilities`/`ImpliedExpectationsSnapshot` and the two `scenario_sets`/`expectations_interpretations` collaborators added in the §9 pre-merge correction.** New module `investment_engine.decision.thesis_comparison`.

```
ScenarioProbabilities (frozen dataclass):      # §40's OLD/NEW PROBABILITIES -- added in §9
    bull_probability: float                       # copied verbatim from
    base_probability: float                       # ScenarioSet.branches;
    bear_probability: float                       # only finiteness re-checked here

ImpliedExpectationsSnapshot (frozen dataclass):  # §40's OLD/NEW IMPLIED EXPECTATIONS -- added in §9
    interpretation_id: str                          # kept for audit traceability only --
    identifiability_status: Optional[IdentifiabilityStatus]   # excluded from the
    model_applicability: Optional[ModelApplicabilityStatus]   # "changed" comparison
    consensus_status: ValuationConsensusStatus                # (see below)
    treated_as_meaningful_market_expectation: bool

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

    current_scenario_probabilities: ScenarioProbabilities         # added in §9
    previous_scenario_probabilities: Optional[ScenarioProbabilities]
    scenario_probabilities_changed: Optional[bool]

    current_implied_expectations: Optional[ImpliedExpectationsSnapshot]  # added in §9;
    previous_implied_expectations: Optional[ImpliedExpectationsSnapshot] # independently
    implied_expectations_changed: Optional[bool]                        # Optional, like
                                                                          # previous_payoff_state

    current_invalidation_conditions: tuple[str, ...]
    previous_invalidation_conditions: Optional[tuple[str, ...]]
    invalidation_conditions_added: Optional[tuple[str, ...]]      # sorted set diff
    invalidation_conditions_removed: Optional[tuple[str, ...]]    # sorted set diff
```

`assemble_thesis_version_comparison(decision, *, thesis_versions, validated_asymmetry_assessments, scenario_sets, expectations_interpretations)` is a pure, deterministic function: it resolves both `ThesisVersion` references (independently re-verifying existence, not assuming `decision` was already checked by a repository), each one's own `validated_asymmetry_assessment_id`, and each one's own `scenario_set_id` (and, transitively, that `ScenarioSet`'s own `expectations_interpretation_id`, when cited), then diffs the resulting real, stored state. No LLM is involved anywhere in this module — every compared value is already a stored fact one or two reference-hops away.

`ImpliedExpectationsSnapshot` deliberately excludes `ExpectationsInterpretation.interpretation_text`/`potential_mismatch_note` (genuinely LLM-authored narrative fields on that record) and surfaces only the fields that record's own module docstring confirms are copied-and-verified facts. Its own `interpretation_id` is kept on the snapshot for audit traceability but is **excluded** from `implied_expectations_changed`'s own comparison: two different `ExpectationsInterpretation` records (e.g. Phase 4 re-run between thesis versions) that reach the identical identifiability/applicability/consensus/meaningfulness verdict are reported as **unchanged**, not changed, since a new record id alone is not a decision-relevant fact.

For a root decision (`previous_thesis_version_id is None`), the function returns the explicit no-predecessor state (`has_predecessor=False`, every `previous_*`/`*_changed` field `None`) rather than synthesizing or guessing a prior thesis. `ThesisVersionComparison.__post_init__` enforces this as a construction-time invariant: every `previous_*`/`*_changed` field must be `None` iff `has_predecessor` is `False`, with two deliberate exceptions — `previous_payoff_state` and `previous_implied_expectations`/`current_implied_expectations` may legitimately be `None` independent of `has_predecessor`, since a stored `ValidatedAsymmetryAssessment` may itself have `payoff_state=None` (a `PAYOFF_INDETERMINATE_OR_MISSING` refusal is a valid stored outcome) and a `ScenarioSet` may legitimately have no `expectations_interpretation_id` on file at all.

18 tests, `tests/decision/test_thesis_comparison.py`: root-decision no-predecessor state (now also asserting probabilities/implied-expectations absence), a real classification change (refused/`SURVIVAL_UNKNOWN` → `VALIDATED_ASYMMETRY`) with a genuine invalidation-condition addition, an unchanged/reaffirmed thesis reporting no deltas, missing current/previous `ThesisVersion` references raising, changed/unchanged scenario probabilities isolated from any classification change (2, added in §9), implied expectations present-on-both-sides-with-the-same-verdict/absent-on-one-side/absent-on-both-sides/tampered-reference (4, added in §9), and `ThesisVersionComparison`'s own construction invariants including the two new fields (7).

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
tests.decision.test_human_decision:        Ran 51 tests — OK
tests.decision.test_thesis_comparison:     Ran 18 tests — OK
tests.decision.test_decision_golden_cases: Ran 11 tests — OK
full suite:                                Ran 1242 tests — OK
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

## 9. Pre-merge correction — two gaps closed before merging `next-component/design`

A pre-merge review of the branch (Slices 1-3 already committed as `1fe98bf`/`078b43d`/`5371822`) checked the shipped code directly against `docs/ENGINE_SPEC.md` §40 and `docs/data_model.md` §9.3, and against this design's own §2/§7 item 5, and found two genuine gaps between what was specified and what had actually been built. Neither was a new requirement — both were already named in `docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` before Slice 1 began; the implementation simply had not delivered on them.

### 9.1 Decision execution context (§9.3/§81.3) — was entirely missing from `HumanDecision`

`docs/data_model.md` §9.3 requires decision records to preserve `decision_timestamp`, `market_session_state`, `earliest_executable_timestamp`, `evaluation_entry_price`, `execution_price_method`, `reference_execution_price`, `spread_slippage_assumption`, and `liquidity_state`. The design document's own §7 item 5 had already flagged this and proposed populating only `decision_timestamp` while leaving the rest `Optional`/absent — but Slice 1 as shipped implemented none of the eight fields.

**Fix:** added `DecisionExecutionContext` (§3 above) as a new required field on `HumanDecision`. `decision_timestamp` is required and validated tz-aware; it is a distinct field from `as_of_time`/`recorded_at` (per §81.3's own text, which lists `analysis_started_at`/`decision_timestamp`/`earliest_executable_timestamp` as three independently meaningful instants) and is never silently assumed from either, per explicit instruction. Every other field remains `Optional`, defaulting to `None`, because no real producer exists anywhere in this codebase for market-session detection, execution-price methodology, or liquidity assessment — no such methodology was invented to populate them. Structured as its own frozen dataclass (not inlined onto `HumanDecision`) because §9.3 requires the identical field group on both `decisions` and a future `decision_counterfactuals` record, so the shape is ready to be reused rather than redefined there.

This was a breaking schema change to already-shipped Slice 1/2/3 code: every existing test construction of `HumanDecision` (directly or via the `tests/decision/fixtures.py` builder) required an `execution_context` argument. The fixture builder now defaults it to a minimal `DecisionExecutionContext(decision_timestamp=<the decision's own as_of>, everything else None)` when the caller does not supply one, so only the raw, non-fixture `HumanDecision(...)` constructions in the tampering tests needed updating explicitly.

12 new tests in `tests/decision/test_human_decision.py`: `DecisionExecutionContext`'s own construction invariants (10: minimal/fully-populated acceptance, naive-timestamp rejection for both timestamp fields, blank-string rejection for all four free-text fields, non-positive/non-numeric price rejection), a `HumanDecision`-level type check (`execution_context` must be a `DecisionExecutionContext`), and a nested-tampering test mirroring `HorizonSpec`'s own precedent (a `DecisionExecutionContext` held inside an already-constructed `HumanDecision`, mutated via `object.__setattr__`, is still caught at `add()` time).

### 9.2 `OLD/NEW PROBABILITIES`/`OLD/NEW IMPLIED EXPECTATIONS` (§40) — named in §2 as consumed, but never actually surfaced by `ThesisVersionComparison`

The design document's §2 already identified `ScenarioSet` (for probabilities) and `ExpectationsInterpretation` (for implied expectations, via `ScenarioSet.expectations_interpretation_id`) as objects this component consumes. Slice 2 as shipped read only the `ValidatedAsymmetryAssessment` half of each `ThesisVersion` (classification, mispricing, survival, payoff) and never resolved either `ScenarioSet` or its own expectations reference — two of §40's eight named comparison fields were silently absent from `ThesisVersionComparison`.

**Fix:** `assemble_thesis_version_comparison` now additionally takes `scenario_sets: ScenarioSetRepository` and `expectations_interpretations: ExpectationsInterpretationRepository`, resolves each `ThesisVersion`'s own `scenario_set_id`, and produces `ScenarioProbabilities` (§4 above; copied verbatim from `ScenarioSet.branch(label).probability` for BULL/BASE/BEAR — no inference) and `ImpliedExpectationsSnapshot` (§4 above; `None` when the `ScenarioSet` has no `expectations_interpretation_id` on file, never fabricated). No LLM is used anywhere in this resolution.

6 new tests in `tests/decision/test_thesis_comparison.py`: changed probabilities isolated from any classification change, unchanged probabilities, implied expectations present on both sides with the same verdict (two distinct `ExpectationsInterpretation` records reaching an identical verdict via one real, once-solved `ExpectationsGap`, since `solve_gap`'s own fixture document ids cannot be ingested twice into one bundle), implied expectations absent on the previous side only, a tampered `expectations_interpretation_id` reference raising (the real `ScenarioSetRepository` already refuses a dangling reference at construction time, so this exercises the same post-construction-tampering defense-in-depth every other test in this codebase already relies on), and the two new fields' own `has_predecessor`-tied construction invariants.

### 9.3 What did not change

No change to `docs/ENGINE_SPEC.md`. No expected-value methodology, execution-price methodology, or market-session-detection logic invented — every genuinely unavailable §9.3 field remains an honest `None`. No Portfolio Risk, Decision Journal, Counterfactual Ledger, or Thesis Watch work. No refactor of Phase 1-9 code outside `src/investment_engine/decision/`/`tests/decision/`. Slice 1/2/3's own already-correct behavior (root-decision handling, referential/PIT invariants, the `decisions`/`human_decisions` naming resolution) is unchanged.

### 9.4 Full suite after correction

`1242/1242` passing (1162 pre-existing + 80 in `tests/decision/`: 51 + 18 + 11).
