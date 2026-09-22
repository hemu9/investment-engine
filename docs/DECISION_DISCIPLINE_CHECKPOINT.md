# Decision Discipline / Human Decision Checkpoint (§40-41)

**Status: MERGED to master.** Implemented in 3 slices plus two pre-merge corrections (§9, §10) and one pre-merge integrity fix (§12) on branch `next-component/design`, then merged into `master` via merge commit `6b80f41` (base `cc9865a`, master/Phase 9 Thesis Object merged, 1162/1162 passing; design commit `3fb936f`, `docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md`). Final full suite on merged master: **1253/1253 passing** (1162 pre-existing + 87 in `tests/decision/` + 4 in `tests/research/test_expectations_analyst.py`). `docs/ENGINE_SPEC.md` remains byte-identical to `cc9865a` — confirmed both immediately before the merge and again on merged master.

**Pre-merge review findings:** two separate pre-merge reviews of this branch each found gaps between what the design document/canonical docs already called for and what had actually been built. §9 covers the first (decision-execution-context fields; `OLD/NEW PROBABILITIES`/`OLD/NEW IMPLIED EXPECTATIONS` metadata-only). §10 covers the second (§40 `NEW INFORMATION`/Definition of Done item 19; `OLD/NEW IMPLIED EXPECTATIONS` missing the actual reverse-implied scalars). §11 gives the final, complete §40 field-by-field coverage table. A third review (§12) found that §10's own regression test relied on a genuine upstream integrity hole in `InMemoryExpectationsInterpretationRepository` (unrelated to Decision Discipline's own code) rather than a legitimate object graph; that hole is now closed at its correct boundary, and the test rewritten. §3-4 below describe the fully corrected, final Decision Discipline schema, not any intermediate version.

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

**Commit `078b43d`; extended by both pre-merge corrections (§9: `ScenarioProbabilities`/metadata-only `ImpliedExpectationsSnapshot`/`scenario_sets`+`expectations_interpretations` collaborators; §10: the actual implied-expectation scalars on `ImpliedExpectationsSnapshot`, `NewInformationSnapshot`/`NewInformationDelta`/`expectations_gaps`+`research_syntheses` collaborators).** New module `investment_engine.decision.thesis_comparison`.

```
ScenarioProbabilities (frozen dataclass):      # §40's OLD/NEW PROBABILITIES -- added in §9
    bull_probability: float                       # copied verbatim from
    base_probability: float                       # ScenarioSet.branches;
    bear_probability: float                       # only finiteness re-checked here

ImpliedExpectationsSnapshot (frozen dataclass):  # §40's OLD/NEW IMPLIED EXPECTATIONS
    interpretation_id: str                          # -- added in §9; gap scalars added in §10
    identifiability_status: Optional[IdentifiabilityStatus]   # kept for audit traceability,
    model_applicability: Optional[ModelApplicabilityStatus]   # excluded from the "changed"
    consensus_status: ValuationConsensusStatus                # comparison (see below)
    treated_as_meaningful_market_expectation: bool
    expectations_gap_id: str                        # §10 -- the actual reverse-implied
    target_variable: TargetVariable                 # expectation, from the real
    gap_status: GapStatus                            # ExpectationsGap the interpretation
    solved_variable: Optional[TargetVariable]        # itself references
    implied_revenue_growth: Optional[float]
    implied_margin: Optional[float]
    implied_terminal_growth: Optional[float]
    other_implied_variables: Mapping[str, float]
    consensus_forecast: Optional[float]
    internal_base_case: Optional[float]
    implied_vs_consensus: Optional[float]
    implied_vs_internal: Optional[float]

SynthesisFindingSnapshot (frozen dataclass):     # §10 -- one SynthesisFinding, never its
    finding_id: str                                 # own finding_text (LLM narrative);
    supporting_claim_ids: tuple[str, ...]            # finding_id excluded from equality
    supporting_causal_edge_ids: tuple[str, ...]      # (ResearchSynthesizer mints a fresh
    supporting_validator_relationship_ids: tuple[str, ...]  # one every run)
    supporting_challenge_ids: tuple[str, ...]

SynthesisDisagreementSnapshot (frozen dataclass): # §10 -- one SynthesisDisagreement's two
    disagreement_id: str                              # edges, never its own description
    causal_edge_id: str
    challenge_id: str

SynthesisEvidenceSnapshot (frozen dataclass):    # §10 -- a ResearchSynthesis's own
    research_synthesis_id: str                       # structured evidence; excluded from
    findings: tuple[SynthesisFindingSnapshot, ...]   # equality (same reason as above)
    contradicting_evidence_claim_ids: tuple[str, ...]
    disagreements: tuple[SynthesisDisagreementSnapshot, ...]
    unknowns: tuple[str, ...]
    resolution_conditions: tuple[str, ...]

NewInformationSnapshot (frozen dataclass):       # §40's NEW INFORMATION / DoD item 19 -- §10
    change_candidate_id: Optional[str]
    synthesis_evidence: Optional[SynthesisEvidenceSnapshot]  # None iff no ResearchSynthesis

NewInformationDelta (frozen dataclass):          # §10 -- pure set/content-key differences,
    change_candidate_id_changed: bool               # never a judgment about importance
    new_findings: tuple[SynthesisFindingSnapshot, ...]
    removed_findings: tuple[SynthesisFindingSnapshot, ...]
    new_contradicting_evidence_claim_ids: tuple[str, ...]
    removed_contradicting_evidence_claim_ids: tuple[str, ...]
    new_disagreements: tuple[SynthesisDisagreementSnapshot, ...]
    removed_disagreements: tuple[SynthesisDisagreementSnapshot, ...]
    new_unknowns: tuple[str, ...]
    resolved_unknowns: tuple[str, ...]
    new_resolution_conditions: tuple[str, ...]
    removed_resolution_conditions: tuple[str, ...]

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

    current_implied_expectations: Optional[ImpliedExpectationsSnapshot]  # added in §9,
    previous_implied_expectations: Optional[ImpliedExpectationsSnapshot] # extended in §10;
    implied_expectations_changed: Optional[bool]                        # independently
                                                                          # Optional, like
                                                                          # previous_payoff_state

    current_new_information: NewInformationSnapshot              # added in §10
    previous_new_information: Optional[NewInformationSnapshot]
    new_information_delta: Optional[NewInformationDelta]

    current_invalidation_conditions: tuple[str, ...]
    previous_invalidation_conditions: Optional[tuple[str, ...]]
    invalidation_conditions_added: Optional[tuple[str, ...]]      # sorted set diff
    invalidation_conditions_removed: Optional[tuple[str, ...]]    # sorted set diff
```

`assemble_thesis_version_comparison(decision, *, thesis_versions, validated_asymmetry_assessments, scenario_sets, expectations_interpretations, expectations_gaps, research_syntheses)` is a pure, deterministic function: it resolves both `ThesisVersion` references (independently re-verifying existence, not assuming `decision` was already checked by a repository), each one's own `validated_asymmetry_assessment_id`, `scenario_set_id` (and, transitively, that `ScenarioSet`'s own `expectations_interpretation_id` and that interpretation's own `expectations_gap_id`, when cited), and `research_synthesis_id` (when cited), then diffs the resulting real, stored state. No LLM is involved anywhere in this module — every compared value is already a stored fact one or more reference-hops away.

`ImpliedExpectationsSnapshot` deliberately excludes `ExpectationsInterpretation.interpretation_text`/`potential_mismatch_note` (genuinely LLM-authored narrative) and surfaces only fields that are copied-and-verified facts or the real `ExpectationsGap`'s own structured scalars. Its own `interpretation_id`/`expectations_gap_id` are kept for audit traceability but **excluded** from `implied_expectations_changed`'s own comparison — but the actual implied scalars (`implied_revenue_growth` etc.) ARE included, so two records with the identical classification but a genuinely different solved value are correctly reported as changed (§10's own regression test). `SynthesisFindingSnapshot`/`SynthesisDisagreementSnapshot` similarly exclude their own `finding_id`/`disagreement_id`/`research_synthesis_id` from `NewInformationDelta`'s comparison, comparing instead by each item's own supporting-reference content — necessary because `ResearchSynthesizer` mints fresh ids every synthesis run even when the same grounded evidence is cited again.

For a root decision (`previous_thesis_version_id is None`), the function returns the explicit no-predecessor state (`has_predecessor=False`, every `previous_*`/`*_changed`/`*_delta` field `None`) rather than synthesizing or guessing a prior thesis. `ThesisVersionComparison.__post_init__` enforces this as a construction-time invariant: every `previous_*`/`*_changed`/`*_delta` field must be `None` iff `has_predecessor` is `False`, with three deliberate exceptions — `previous_payoff_state` (a stored `ValidatedAsymmetryAssessment` may itself have `payoff_state=None`), and `previous_implied_expectations`/`current_implied_expectations` and the `synthesis_evidence` nested inside `current_new_information`/`previous_new_information` (a `ScenarioSet`/`ThesisVersion` may legitimately have no `expectations_interpretation_id`/`research_synthesis_id` on file at all, independent of whether a predecessor exists).

25 tests, `tests/decision/test_thesis_comparison.py`: root-decision no-predecessor state (also asserting probabilities/implied-expectations/new-information absence), a real classification change with a genuine invalidation-condition addition, an unchanged/reaffirmed thesis reporting no deltas, missing current/previous `ThesisVersion` references raising, changed/unchanged scenario probabilities isolated from any classification change (2, §9), implied expectations present-on-both-sides-with-the-same-verdict/absent-on-one-side/absent-on-both-sides/tampered-reference (4, §9) plus the same-classification-different-scalar regression (1, §10), new-grounded-evidence-and-contradicting-evidence-surfaced/unchanged-evidence-despite-new-synthesis-id/synthesis-absent-on-current-side/synthesis-absent-on-both-sides (4, §10), and `ThesisVersionComparison`'s own construction invariants including all new fields (9).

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
tests.decision.test_thesis_comparison:     Ran 25 tests — OK
tests.decision.test_decision_golden_cases: Ran 11 tests — OK
full suite (after §12's integrity fix):    Ran 1253 tests — OK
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

## 9. First pre-merge correction — two gaps closed before merging `next-component/design`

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

## 10. Second pre-merge correction — NEW INFORMATION and the actual implied-expectation scalars

A second pre-merge review, against `ENGINE_SPEC.md` §40, Definition of Done item 19, and the Phase 4/5 schemas directly, found two further gaps in the §9-corrected `ThesisVersionComparison`.

### 10.1 §40 `NEW INFORMATION` / DoD item 19 — was entirely missing

DoD item 19 requires: "Decisions explicitly identify what new evidence caused the change." Nothing in the §9-corrected schema surfaced a `ThesisVersion`'s own `change_candidate_id`/`research_synthesis_id`, or that `ResearchSynthesis`'s own `findings`/`contradicting_evidence_claim_ids`/`disagreements`/`unknowns`/`resolution_conditions`.

**Fix:** added `SynthesisFindingSnapshot`, `SynthesisDisagreementSnapshot`, `SynthesisEvidenceSnapshot`, `NewInformationSnapshot`, and `NewInformationDelta` (§4 above), and a new `research_syntheses: ResearchSynthesisRepository` collaborator on `assemble_thesis_version_comparison`. Every field is a direct reference or an already-atomic string already stored on `ResearchSynthesis`/`ThesisVersion` today — no new evidence ontology was invented. `finding_text`/`description`/`synthesis_narrative` (LLM-authored narrative) are never surfaced.

The one non-obvious design decision: `NewInformationDelta.new_findings`/`removed_findings` (and disagreements) are computed by each item's own supporting-reference **content**, not by `finding_id`/`disagreement_id`/`research_synthesis_id`. `ResearchSynthesizer` mints a fresh `finding_id` (`f"{run_id}-finding-{n}"`) and a fresh `synthesis_id` (`f"{run_id}-synthesis"`) on every synthesis run, even when the caller re-cites the identical grounding evidence — an id-based diff would falsely report unchanged evidence as new every time a new (but content-identical) synthesis is stored. `_finding_content_key`/`_disagreement_content_key` compare the underlying `supporting_claim_ids`/`supporting_causal_edge_ids`/`supporting_validator_relationship_ids`/`supporting_challenge_ids`/`causal_edge_id`/`challenge_id` instead, verified directly by a dedicated regression test (§10.3).

A missing `ResearchSynthesis` on either side of the comparison (`ThesisVersion.research_synthesis_id is None`) is treated as an empty evidence set for the delta — an honest reflection of "no evidence recorded there," never an inferred value, per explicit instruction.

### 10.2 `OLD/NEW IMPLIED EXPECTATIONS` — was classification metadata only, never the actual implied expectation

The §9-corrected `ImpliedExpectationsSnapshot` carried only `ExpectationsInterpretation`'s own copied-and-verified classification fields (`identifiability_status`/`model_applicability`/`consensus_status`/`treated_as_meaningful_market_expectation`) — never the actual reverse-implied-expectation scalar §40 asks for, which lives one hop further, on the real `ExpectationsGap` the interpretation references via `expectations_gap_id`.

**Fix:** added a new `expectations_gaps: ExpectationsGapRepository` collaborator; `_implied_expectations` now also resolves `interpretation.expectations_gap_id` to the real `ExpectationsGap` and copies `target_variable`/`gap_status`/`solved_variable`/`implied_revenue_growth`/`implied_margin`/`implied_terminal_growth`/`other_implied_variables`/`consensus_forecast`/`internal_base_case`/`implied_vs_consensus`/`implied_vs_internal` onto `ImpliedExpectationsSnapshot` verbatim (§4 above). The consensus/internal-base-case fields are always `None` today (`ValuationConsensusStatus` currently has only one member, `NOT_YET_ASSESSED`, per that enum's own documented reason — no consensus-data subsystem exists yet), included anyway for schema completeness and future-readiness, not fabricated.

`_implied_expectations_substance` (the function backing `implied_expectations_changed`) was extended to include the new scalar fields, so two records with the identical classification but a genuinely different solved value are correctly reported as **changed** — the exact case the §9-only version would have missed, proven by a dedicated regression test (§10.3).

### 10.3 Tests added

7 new tests in `tests/decision/test_thesis_comparison.py`:

- `test_same_classification_different_implied_scalar_is_reported_as_changed` — two real, independently-solved `ExpectationsGap`s (a second real reverse-DCF solve against a fresh company/security to avoid the fixed observation-id collisions `solve_gap` would otherwise hit) reaching the identical identifiability/applicability/consensus verdict but a different `implied_revenue_growth`; asserts `implied_expectations_changed=True`.
- `test_new_grounded_finding_and_contradicting_evidence_are_surfaced` — a real `ResearchSynthesis` pair (same `ScenarioSet`/`ValidatedAsymmetryAssessment` on both sides, isolating the evidence delta) where the new synthesis adds one grounded finding and one contradicting claim; asserts both are surfaced and nothing else is reported changed.
- `test_unchanged_evidence_is_not_falsely_reported_changed_despite_a_new_synthesis_id` — two real syntheses (different `run_id`s, hence different `synthesis_id`/`finding_id`s) citing the identical underlying claim; asserts `new_findings`/`removed_findings` are both empty.
- `test_synthesis_absent_on_current_side_only_is_handled_honestly` / `test_synthesis_absent_on_both_sides_is_handled_honestly` — a `ResearchSynthesis` disappearing (or never existing) on one or both sides is reported as an honest empty delta, not an error or a fabricated value.
- Two `ThesisVersionComparison` construction-invariant tests for `previous_new_information`/`new_information_delta` populated while `has_predecessor` is `False`.

`RootDecisionComparisonTests.test_root_decision_has_no_predecessor_state` was extended (not duplicated) to also assert `previous_new_information`/`new_information_delta` are `None` and `current_new_information` is present with both its own fields `None`, for the same root decision already covered by that test.

### 10.4 What did not change

No change to `docs/ENGINE_SPEC.md`. No expected-value methodology (`expected_value_old`/`expected_value_new` remain enforced `None`). No Portfolio Risk, Opportunity Cost, Counterfactual Ledger, or Thesis Watch work. No new LLM role — `ResearchSynthesizer`/the reverse-DCF engine are pre-existing, already-real Phase 4/5 machinery, invoked here only to build real test fixtures, never called from `investment_engine.decision` production code. No refactor of Phase 1-9 code outside `src/investment_engine/decision/`/`tests/decision/`.

### 10.5 Full suite after this correction

`1249/1249` passing (1242 pre-`§10` + 7 new, all in `tests/decision/test_thesis_comparison.py`).

## 11. Final §40 field-by-field coverage

| §40 item | Status | Where |
|---|---|---|
| `PREVIOUS DECISION` | Implemented | `HumanDecision.previous_decision_id` (Slice 1) |
| `PREVIOUS THESIS` | Implemented | `HumanDecision.previous_thesis_version_id` + every `previous_*` field on `ThesisVersionComparison` (Slice 1/2) |
| `NEW INFORMATION` | Implemented (§10) | `NewInformationSnapshot`/`NewInformationDelta` |
| `WHICH VARIABLES CHANGED?` | Implemented, as composition | The union of `validated_asymmetry_outcome_changed`/`mispricing_state_changed`/`survival_state_changed`/`payoff_state_changed`/`scenario_probabilities_changed`/`implied_expectations_changed`/`new_information_delta` already answers this; no separate summary field was added, since ENGINE_SPEC.md names no closed taxonomy of "variables" beyond what these dimensions already cover, and a redundant list would either duplicate or under-specify them |
| `OLD/NEW PROBABILITIES` | Implemented (§9) | `ScenarioProbabilities` |
| `OLD/NEW EXPECTED VALUE` | **Explicitly unavailable (`None`), by design** | `HumanDecision.expected_value_old/new` enforced `None`; no expected-value formula exists anywhere in this codebase and none is invented (§35's own explicit prohibition) |
| `OLD/NEW IMPLIED EXPECTATIONS` | Implemented (§9 metadata; §10 actual scalars) | `ImpliedExpectationsSnapshot` |
| `PORTFOLIO IMPACT` | **Explicitly unavailable (`None`), by design** | `HumanDecision.portfolio_impact` enforced `None`; Portfolio Risk (§44-45) does not exist |
| `WHAT DECISION RULE IS BEING INVOKED?` | Implemented | `HumanDecision.decision_rule_invoked` (open/free-text, per user decision #2) |

All nine §40 items now have an explicit, honest disposition: six concretely implemented, two explicitly and by-design unavailable (never silently omitted), one implemented as a composition of the others rather than a redundant new field.

### 11.1 `docs/target_architecture.md` §4's own extended 8-item list — beyond §40's literal text

`target_architecture.md` §4 ("Decision-support framework, explicit per user correction") elaborates the Decision-Support Framework's output into 8 items, going beyond §40's own literal 9 fields. Cross-checked here to distinguish what is now satisfiable from what is legitimately downstream, per explicit instruction not to expand into those downstream components:

1. Thesis change (causal-chain variables) — **implemented**, via the classification/mispricing/survival/payoff/probability `*_changed` fields (the closest deterministic proxy available; no separate causal-edge-level diff exists or was built).
2. Evidence change (new facts, contradicting evidence) — **implemented in §10** (`NewInformationDelta`).
3. Valuation/implied-expectations change (old vs. new implied expectations, old vs. new EV) — **implemented** for implied expectations (§9/§10); EV remains the explicit, by-design `None` above.
4. Catalyst/expectation-calendar change (occurred/delayed/failed-to-occur milestones, §38) — **not implemented; not attempted here.** A real, already-shipped `ExpectationCalendar`/`ExpectedEvent` component exists (`forecasts/calendar.py`) and could feed a future slice, but building that diff was not asked for in this correction and is not built here — noted as available raw material, not a gap silently left in scope.
5. Downside/falsification evidence (falsifiers from the causal chain/forecasts) — **not implemented; not attempted here**, same disposition as item 4.
6. Opportunity cost (current position vs. best available alternative) — **legitimately downstream** (Counterfactual Ledger/Opportunity Cost, §42-43). Not built, per explicit instruction.
7. Portfolio/shared-driver risk (§44) and regime/crash warning — **legitimately downstream** (Portfolio Risk, §44-45). Not built; matches `PORTFOLIO IMPACT`'s own `None` disposition above.
8. Relevant uncertainty/missing information (Research Synthesizer's preserved unknowns) — **implemented in §10**, as a side effect of `SynthesisEvidenceSnapshot.unknowns`/`resolution_conditions`.

Items 4 and 5 are the only genuinely open items from `target_architecture.md`'s own broader vision that are neither implemented nor legitimately downstream/out-of-scope by design — they are simply not part of what this correction was asked to build, and are flagged here as candidate future-slice material rather than silently left unaddressed.

## 12. Pre-merge integrity fix — upstream `ExpectationsInterpretation`-vs-`ExpectationsGap` entity check was missing

§10's own regression test (`test_same_classification_different_implied_scalar_is_reported_as_changed`) originally relied on a real bug, not a legitimate object graph: `InMemoryExpectationsInterpretationRepository.add()` (`src/investment_engine/research/expectations.py`, **not** part of Decision Discipline) already verified `expectations_gap_id` exists and re-verified the three copied status fields (`identifiability_status`/`model_applicability`/`consensus_status`) against the real `ExpectationsGap`, but never verified that the interpretation's own `company_id`/`security_id` actually matched that gap's `company_id`/`security_id`. The test exploited this by constructing an `ExpectationsInterpretation` tagged `COMPANY-1`/`SEC-1` that cited a real `ExpectationsGap` actually solved for `COMPANY-2`/`SEC-2`, purely so it could be referenced by a `COMPANY-1` `ScenarioSet`.

**Fix, at the correct upstream boundary** (`InMemoryExpectationsInterpretationRepository._validate`, immediately after resolving the cited gap): added the same Optional-tolerant entity-matching rule already used one hop further out in the same method for `CausalAnalysis`-vs-`gap` (`ExpectationsGap.security_id` is itself always non-`Optional`, but the check stays two-sided for consistency with every other `_require_matching_entity`-style check in this codebase) — an unrelated-company interpretation is now rejected at `add()` time; an unrelated-but-compatible-security one is rejected the same way.

**Decision-layer defense-in-depth** (`assemble_thesis_version_comparison`'s `_implied_expectations`, `src/investment_engine/decision/thesis_comparison.py`): added a new `_require_entity_match` helper and two calls — `interpretation` vs. its resolved `gap`, and `scenario_set` vs. that same `gap` — mirroring the identical discipline already applied everywhere else in this module (every reference is re-verified against the real object it points to on every read, never merely trusted because an upstream repository already checked it once at storage time, since that would not catch tampering applied to an already-stored object afterward). This is additive: for any already-legitimate object graph it is a no-op; it only rejects graphs that could previously slip through via post-storage tampering (or, before this fix, via the now-closed upstream hole).

**Regression test rewritten**, not merely patched: `test_same_classification_different_implied_scalar_is_reported_as_changed` now solves two REAL `ExpectationsGap`s for the SAME `COMPANY-1`/`SEC-1` via the real, unmodified `ReverseDCFEngine` — the second using `ReverseDCFAssumptions.revenue_override` (an existing, real, explicit-assumption field the engine already supports, never an invented one) to force a different current-revenue input without re-ingesting a second `REVENUE` metric observation for `COMPANY-1` (which would trigger the engine's own genuine `CONFLICTING_EVIDENCE` detection — confirmed empirically, not assumed). No fake gap, no cross-company workaround, no hand-built stand-in.

4 new tests, `tests/research/test_expectations_analyst.py` (`InterpretationGapEntityMismatchTests`, mirroring the existing `CausalContextCompanySecurityMismatchTests` precedent in the same file): company mismatch rejected; incompatible security mismatch rejected; matching company/security accepted; and a nested-tampering case (a legitimately-matching interpretation, mutated via `object.__setattr__` before `add()`, still caught at storage time).

**What did not change:** no methodology change, no `docs/ENGINE_SPEC.md` change, no catalyst/calendar or falsifier/downside extension, no Portfolio Risk/Counterfactuals/Opportunity Cost/Thesis Watch work, no unrelated refactor. The fix and its tests touch only `src/investment_engine/research/expectations.py`, `src/investment_engine/decision/thesis_comparison.py`, `tests/research/test_expectations_analyst.py`, and `tests/decision/test_thesis_comparison.py`.

**Full suite after this fix:** `1253/1253` passing (1249 pre-`§12` + 4 new in `tests/research/test_expectations_analyst.py`; the `§10` regression test itself was rewritten, not added, so `tests/decision/test_thesis_comparison.py` stays at 25).
