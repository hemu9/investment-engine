# Counterfactual Ledger Checkpoint (§42)

**Status: Slice 1 implemented (schema + repository only).** Branch `master`, base commit `8b4e962` (Decision Discipline / Human Decision merged, 1253/1253 passing). Full suite after this slice: **1276/1276 passing** (1253 pre-existing + 23 new, all under `tests/counterfactuals/`). `docs/ENGINE_SPEC.md` was not touched.

## 0. Numbering (unresolved, documented, not silently reconciled)

Same conflict already recorded in `docs/DECISION_DISCIPLINE_CHECKPOINT.md` §0: `ENGINE_SPEC.md`'s own canonical Phase 9 text bundles Decision Discipline's "decision reason" together with Counterfactual Ledger (§42) and Opportunity Cost (§43) into one roadmap bullet, with no separate phase number for either. This checkpoint does not assign or rename a phase number.

## 1. Which component, and why

**Recommended and implemented: Counterfactual Ledger (§42), Slice 1 only.** Not Opportunity Cost (§43) — see §2 below for why it must wait, and not both together, per explicit instruction.

**Why Counterfactual Ledger's required inputs already exist:**

- §42's own text: "Every capital decision produces counterfactual paths." The ACTUAL decision is `HumanDecision` (Decision Discipline, merged). No new upstream producer is needed — a `DecisionCounterfactual` references a real, already-stored `HumanDecision` by id.
- `docs/data_model.md` §9.3 requires the identical decision-and-execution-context field group on **both** `decisions` and `decision_counterfactuals`. `DecisionExecutionContext` (Decision Discipline's own first pre-merge correction) already exists and is reused verbatim here — its own docstring explicitly anticipated this exact reuse when it was added.
- `docs/IMPLEMENTATION_PLAN.md`'s own phase-local sequencing table names Counterfactual Ledger's prerequisite directly: "Executable-time conventions, attainable-return assumptions and opportunity-set snapshots ... Counterfactuals need a frozen decision context." The "frozen decision context" half (executable-time conventions) is exactly `DecisionExecutionContext`, already delivered. Only "attainable-return assumptions and opportunity-set snapshots" remain undelivered — and Slice 1 does not need them, because it records the counterfactual paths themselves, not their eventual outcomes (§3 below).
- §42's own worked examples ("hold, exit fully, trim 25%, benchmark alternative" for a trim; "hold cash, buy benchmark, buy next-best opportunity" for a buy) require no position, quantity, or execution-price representation to record as free-text alternatives — confirmed by direct inspection of §42's own text, which never states a numeric field for any of them (verified per the explicit pre-implementation check this task required).

## 2. Opportunity Cost (§43) — confirmed blocked, not started

§43's own text: "Capital allocation decisions should eventually compare: CURRENT POSITION vs BEST AVAILABLE ALTERNATIVE ... Portfolio capital is scarce." This requires two things that do not exist anywhere in this codebase:

1. A **portfolio/position representation** (§44-45, `portfolio_snapshots`/`positions` in `docs/data_model.md`'s own table) — "CURRENT POSITION" is meaningless without it.
2. A **contemporaneous opportunity-set ranking** (§61 Research Priority Scoring; §30-31 EV-of-Information; `docs/IMPLEMENTATION_PLAN.md`'s own "attainable-return assumptions and opportunity-set snapshots," explicitly named as still-undelivered Phase 9 design work) — "BEST AVAILABLE ALTERNATIVE" is meaningless without knowing what else was available at decision time.

Building either now would require inventing portfolio-risk and opportunity-set-ranking methodology, both explicitly forbidden by this task's own scope and by `docs/IMPLEMENTATION_PLAN.md`'s own "Deferred methodology decisions" list. **Opportunity Cost is not started.**

## 3. The genuine methodology ambiguity that blocks going further than Slice 1

§42's own text also says: "Track: 30d / 90d / 180d." `docs/data_model.md`'s own table row for `decision_counterfactuals` confirms this: "*(recorded_at, tracked at 30/90/180d)*."

This is a real, unresolved ambiguity, not a missing producer that can be honestly represented as `None` the way `HumanDecision.expected_value_old` was: **no canonical document states what "tracked" actually measures.** Candidates that would all be defensible readings, and are not distinguished anywhere: a raw price return; a total return (dividends/splits included); a benchmark-relative (excess) return; a return net of an execution-price/slippage convention. `docs/IMPLEMENTATION_PLAN.md`'s own "Deferred methodology decisions" list names "exact execution/trading-cost assumptions" as explicitly open and states plainly that it "must not be filled in by convention." Typing a field `Optional[float] = None` here would still silently pick a *shape* (a single scalar return) the canonical documents never committed to — that is fabricating methodology, not deferring it honestly.

**Disposition:** no outcome/tracking field of any kind is added to `DecisionCounterfactual` in this slice. Recording the counterfactual paths themselves at decision time is fully specified and requires no such invention; evaluating them at 30/90/180d is a separate, genuinely blocked concern, deferred pending an explicit methodology decision (RFC-level, per `CLAUDE.md`'s own change-control process) about what "tracked" means. This is the "genuine methodology ambiguity" this task asked to be reported rather than designed around.

## 4. Schema implemented (`investment_engine.counterfactuals.ledger`)

Package `investment_engine.counterfactuals`, not nested inside `investment_engine.decision` — `ENGINE_SPEC.md` §68's own suggested repository structure lists `decisions/` and `counterfactuals/` as two separate top-level packages under `src/investment_engine/`, directly followed here (the one place in this codebase's naming history where canonical guidance is unambiguous, unlike the `decisions`/`human_decisions`/`HumanDecision` naming question Decision Discipline had to resolve itself).

```
DecisionCounterfactual (frozen dataclass):
    counterfactual_id: str                        # permanent identity
    decision_id: str                               # references the real,
                                                     # already-stored HumanDecision
                                                     # (the ACTUAL path)

    run_id, methodology_version

    company_id: str
    security_id: Optional[str]

    counterfactual_paths: tuple[str, ...]           # free text, non-empty;
                                                     # §42's own two worked
                                                     # examples give DIFFERENT
                                                     # context-specific lists,
                                                     # not one shared closed
                                                     # taxonomy

    execution_context: DecisionExecutionContext     # reused verbatim from
                                                     # investment_engine.decision
                                                     # .human_decision, per
                                                     # §9.3's own requirement

    as_of_time, detected_at, ingested_at, recorded_at
```

No expected-value, opportunity-cost, position/quantity, or outcome-tracking field exists on this record (§2/§3 above).

`docs/data_model.md`'s own naming for this table (`decision_counterfactuals`) is unambiguous this time — no naming inconsistency to document, unlike `decisions`/`human_decisions`.

## 5. Repository (`InMemoryDecisionCounterfactualRepository`)

Takes one collaborator (`human_decisions: HumanDecisionRepository`), mirroring `InMemoryHumanDecisionRepository`'s own collaborator-repository pattern. `add()` independently re-validates every local invariant (including the nested `execution_context`'s own invariants via the now-public `validate_decision_execution_context`, reused rather than re-derived — catching a tampered nested `DecisionExecutionContext` exactly as `InMemoryHumanDecisionRepository` already does), then independently re-verifies:

- the referenced `decision_id` exists in the real `HumanDecisionRepository`;
- `company_id` matches exactly, `security_id` matches when both sides are present (Optional-tolerant, mirroring every `_require_matching_entity`-style check elsewhere in this codebase);
- the counterfactual does not point-in-time-precede the real decision it is about.

**Design choice, disclosed rather than hidden:** at most one `DecisionCounterfactual` is stored per `decision_id`. §42 frames "COUNTERFACTUALS:" as one set produced alongside one ACTUAL decision, so a second ledger entry for the same decision would be an ambiguous "which one is current" state; `add()` rejects it explicitly rather than silently allowing duplicates. Every counterfactual path considered for one decision lives in that one record's own `counterfactual_paths` tuple — mirroring how `ThesisVersion.invalidation_conditions`/`ResearchSynthesis.unknowns` are already represented as a tuple within one parent record rather than as independently-evolving rows.

Append-only: no update/replace operation exists, matching every other Phase 1-9 record and `HumanDecision`'s own precedent.

## 6. Cross-module reuse (Decision Discipline touched, narrowly and justifiably)

`DecisionExecutionContext.__post_init__`'s own local validator was previously module-private (`_validate_execution_context_invariants` in `investment_engine/decision/human_decision.py`). Since §9.3 explicitly requires the identical field group — and therefore the identical validation — on both `decisions` and `decision_counterfactuals`, and that class's own docstring already anticipated exactly this reuse, the validator was renamed to a public function, `validate_decision_execution_context`, added to `investment_engine.decision`'s own `__all__`, with its two existing call sites (in `human_decision.py`) updated to the new name. No behavior changed; this is a rename only, not a redesign, and was necessary to avoid re-deriving the identical invariant a second time in a new module.

## 7. Tests added

23 tests, `tests/counterfactuals/test_ledger.py` (plus `tests/counterfactuals/fixtures.py`, `tests/counterfactuals/__init__.py`):

| Category | Count |
|---|---|
| Construction invariants (blank ids, empty/blank `counterfactual_paths`, a single-path case explicitly accepted, `execution_context` type check, naive datetimes) | 10 |
| Repository happy-path (persist/retrieve, `for_decision`, `for_company`, duplicate `counterfactual_id`, duplicate `decision_id`) | 5 |
| Repository referential integrity (missing decision, company/security mismatch, PIT violation) | 4 |
| Repository tampering (`decision_id`, `company_id`, `counterfactual_paths` emptied, nested `execution_context`) | 4 |

## 8. Results

```
tests.counterfactuals.test_ledger: Ran 23 tests — OK
full suite:                        Ran 1276 tests — OK
```

## 9. Explicitly not in this component

- Any 30/90/180-day outcome-tracking field or computation (§3 above — a genuine, reported methodology ambiguity, not a scheduling deferral).
- Opportunity Cost (§43 — §2 above).
- Portfolio Risk (§44-45).
- Thesis Watch (§46).
- Any expected-value, opportunity-cost, execution-price, or position-sizing methodology.
- Any modification to `docs/ENGINE_SPEC.md`.
- Any modification to an existing shipped file outside the narrow, justified `validate_decision_execution_context` rename (§6) — otherwise additive-only (`src/investment_engine/counterfactuals/`, `tests/counterfactuals/`).

## 10. Handoff / remaining blockers

- **Slice 2 (outcome tracking) cannot begin** until an explicit methodology decision defines what "tracked at 30/90/180d" measures (raw return, total return, benchmark-relative, net of which cost convention) — an RFC-level decision per `CLAUDE.md`'s own change-control process, not something this component should decide unilaterally.
- **Opportunity Cost (§43)** remains blocked on Portfolio/Position (§44-45) and an opportunity-set-ranking mechanism (§61, §30-31) — neither exists.
- **Portfolio Risk (§44-45)** and **Thesis Watch (§46)** remain fully unimplemented, unrelated to this slice.
