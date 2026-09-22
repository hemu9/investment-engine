# Counterfactual Ledger Checkpoint (§42)

**Status: Slice 1 MERGED to master.** Corrected once pre-acceptance (cardinality, below), then implemented on branch `counterfactual-ledger/slice-1` (base `8b4e962`, Decision Discipline / Human Decision merged, 1253/1253 passing) and merged into `master` via merge commit `093da0f`. Final full suite on merged master: **1279/1279 passing** (1253 pre-existing + 26 in `tests/counterfactuals/`). `docs/ENGINE_SPEC.md` remains byte-identical to `8b4e962` — confirmed before the merge and again on merged master.

**Cardinality correction (before acceptance):** the first cut of this slice bundled every counterfactual path for one decision into a single `DecisionCounterfactual` row (`counterfactual_paths: tuple[str, ...]`, at most one record per `decision_id`). A review found this unsupported: `ENGINE_SPEC.md` §42 says a decision produces multiple counterfactual paths but never says they must be bundled into one row, and §81.3 requires every evaluated counterfactual to have its own frozen, realistically executable entry convention — different alternatives (hold vs. buy benchmark vs. buy next-best opportunity) may need different `DecisionExecutionContext`s, which one shared context per decision could not represent, and a future 30/90/180 evaluation needs a stable identity per path, not per set. `DecisionCounterfactual` now represents ONE atomic path (`counterfactual_path: str`); many records may reference the same `decision_id`; `for_decision()` returns all of them. §4-5 below describe the corrected, final schema, not the original one.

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
    counterfactual_id: str                        # permanent identity --
                                                     # one per ATOMIC alternative
                                                     # path, not one per decision
    decision_id: str                               # references the real,
                                                     # already-stored HumanDecision
                                                     # (the ACTUAL path); MANY
                                                     # DecisionCounterfactuals may
                                                     # share the same decision_id

    run_id, methodology_version

    company_id: str
    security_id: Optional[str]

    counterfactual_path: str                       # free text, non-blank;
                                                     # §42's own two worked
                                                     # examples give DIFFERENT
                                                     # context-specific lists,
                                                     # not one shared closed
                                                     # taxonomy -- no closed
                                                     # counterfactual-action
                                                     # enum invented

    execution_context: DecisionExecutionContext     # reused verbatim from
                                                     # investment_engine.decision
                                                     # .human_decision, per
                                                     # §9.3's own requirement;
                                                     # each atomic path owns
                                                     # its OWN context, never a
                                                     # context shared across paths

    as_of_time, detected_at, ingested_at, recorded_at
```

No expected-value, opportunity-cost, position/quantity, or outcome-tracking field exists on this record (§2/§3 above).

`docs/data_model.md`'s own naming for this table (`decision_counterfactuals`) is unambiguous this time — no naming inconsistency to document, unlike `decisions`/`human_decisions`.

## 5. Repository (`InMemoryDecisionCounterfactualRepository`)

Takes one collaborator (`human_decisions: HumanDecisionRepository`), mirroring `InMemoryHumanDecisionRepository`'s own collaborator-repository pattern. Keyed by permanent `counterfactual_id` **alone** — `decision_id` is never a uniqueness key; any number of `DecisionCounterfactual` records may reference the same decision. `add()` independently re-validates every local invariant (including the nested `execution_context`'s own invariants via the now-public `validate_decision_execution_context`, reused rather than re-derived — catching a tampered nested `DecisionExecutionContext` exactly as `InMemoryHumanDecisionRepository` already does), then independently re-verifies:

- the referenced `decision_id` exists in the real `HumanDecisionRepository`;
- `company_id` matches exactly, `security_id` matches when both sides are present (Optional-tolerant, mirroring every `_require_matching_entity`-style check elsewhere in this codebase);
- the counterfactual does not point-in-time-precede the real decision it is about (`as_of_time`/`recorded_at` vs. the decision's own);
- **`execution_context.decision_timestamp` equals the referenced `HumanDecision.execution_context.decision_timestamp` exactly.** A counterfactual represents an alternative to what could have been done AT the moment the real decision was made, so that one instant is anchored to the real decision's own. No other `execution_context` field is compared — `market_session_state`/`earliest_executable_timestamp`/prices/`liquidity_state` are free to differ per path (e.g. "buy benchmark" may eventually need a different executable time or price than "hold"), and none is fabricated when unavailable; every counterfactual's own `execution_context` remains honestly `None` on those fields exactly as `HumanDecision.execution_context` already is.

`for_decision(decision_id)` returns a `tuple[DecisionCounterfactual, ...]` of every atomic path recorded for that decision (empty tuple if none), not a single record.

Append-only: no update/replace operation exists, matching every other Phase 1-9 record and `HumanDecision`'s own precedent.

## 6. Cross-module reuse (Decision Discipline touched, narrowly and justifiably)

`DecisionExecutionContext.__post_init__`'s own local validator was previously module-private (`_validate_execution_context_invariants` in `investment_engine/decision/human_decision.py`). Since §9.3 explicitly requires the identical field group — and therefore the identical validation — on both `decisions` and `decision_counterfactuals`, and that class's own docstring already anticipated exactly this reuse, the validator was renamed to a public function, `validate_decision_execution_context`, added to `investment_engine.decision`'s own `__all__`, with its two existing call sites (in `human_decision.py`) updated to the new name. No behavior changed; this is a rename only, not a redesign, and was necessary to avoid re-deriving the identical invariant a second time in a new module.

## 7. Tests added

26 tests, `tests/counterfactuals/test_ledger.py` (plus `tests/counterfactuals/fixtures.py`, `tests/counterfactuals/__init__.py`):

| Category | Count |
|---|---|
| Construction invariants (blank ids, blank `counterfactual_path`, free-text path accepted, `execution_context` type check, naive datetimes) | 9 |
| Repository happy-path (persist/retrieve, **multiple counterfactual paths for one decision accepted**, `for_decision` returns all of them, **different paths carrying different `execution_context`s**, `for_decision` on an unknown decision returns an empty tuple, `for_company`, duplicate `counterfactual_id` rejected) | 6 |
| Repository referential integrity (missing decision, company/security mismatch, PIT violation, **`decision_timestamp` mismatch rejected**, **`decision_timestamp` match accepted**) | 6 |
| Repository tampering (`decision_id`, `company_id`, `counterfactual_path` blanked, nested `execution_context` naive-datetime, **nested `execution_context.decision_timestamp` tampered to a different valid instant**) | 5 |

The test that asserted a second counterfactual for the same decision must fail was **removed** — that behavior was the bug being corrected, not a property to preserve.

## 8. Results

```
tests.counterfactuals.test_ledger: Ran 26 tests — OK
full suite:                        Ran 1279 tests — OK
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

- **Slice 2 (outcome tracking) cannot begin** until an explicit methodology decision defines what "tracked at 30/90/180d" measures (raw return, total return, benchmark-relative, net of which cost convention), and until the required attainable-return/execution conventions exist — an RFC-level decision per `CLAUDE.md`'s own change-control process, not something this component should decide unilaterally.
- **Opportunity Cost (§43)** remains blocked on Portfolio/Position (§44-45) and an opportunity-set-ranking mechanism (§61, §30-31) — neither exists.
- **Portfolio Risk (§44-45)** and **Thesis Watch (§46)** remain fully unimplemented, unrelated to this slice.

## 11. Evaluation-integrity note for a future outcome evaluator (preserved, not acted on in this slice)

A future outcome evaluator must not silently treat a counterfactual path created with hindsight as though it were contemporaneously frozen at the original decision. `decision_timestamp` (on `execution_context`, anchored to the referenced `HumanDecision`'s own value — §5), `as_of_time`, and `recorded_at` all remain available on every `DecisionCounterfactual` for that later validation — a future evaluator can compare, for instance, how long after `as_of_time`/`recorded_at` a given path was actually recorded, or whether it was added long after the fact. No new timing threshold, staleness window, or equality rule is invented in this slice to decide what counts as "recorded late enough to be suspect" — that determination belongs to whatever component eventually performs outcome evaluation, not to the ledger itself.
