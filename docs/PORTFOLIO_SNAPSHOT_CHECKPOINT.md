# Portfolio Snapshot Checkpoint (§44, FACT half only)

**Status: Slice 1 implemented (schema + repositories only), corrected once pre-acceptance.** Branch `portfolio-snapshot/slice-1`, base commit `5c7f0ad` (Counterfactual Ledger Slice 1 merged, 1279/1279 passing). Full suite after the correction: **1313/1313 passing** (1279 pre-existing + 34 in `tests/portfolio/`). `docs/ENGINE_SPEC.md` was not touched at any point.

**Identity correction (before acceptance):** the first cut of this slice made `Position` an anonymous value object nested inside `PortfolioSnapshot` (`PortfolioSnapshot.positions: tuple[Position, ...]`), identified only by `(company_id, security_id)` within its own parent. A review found this insufficient: §44 says the portfolio causal model operates PER POSITION, and `docs/data_model.md` names `portfolio_snapshots`, `positions`, and `causal_driver_exposures` as three separate persistent-state records — without a stable, permanent id for each position, a later `causal_driver_exposures` row, per-position `risk_state`, an Opportunity Cost comparison, or an audit record has no single immutable thing to reference. `Position` is now its own independently-identified, snapshot-scoped record (`position_id`, `portfolio_snapshot_id` reference), addressable via a new `PositionRepository`. `position_id` explicitly does NOT imply continuity across snapshots — a position in a later snapshot is a new, independent fact and may receive an entirely new id; cross-snapshot continuity remains unrepresented, exactly as before. §4-6 below describe the corrected, final schema and repositories, not the original nested-value design.

## 0. Numbering (unresolved, documented, not silently reconciled)

Same conflict pattern already recorded in `docs/DECISION_DISCIPLINE_CHECKPOINT.md` §0 and `docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md` §0: `ENGINE_SPEC.md`'s own canonical Phase 10 is Portfolio Risk (per `docs/IMPLEMENTATION_PLAN.md`'s sequencing table), a single undifferentiated phase covering everything in §44-45. This checkpoint does not assign or rename that number, and implements only a narrow structural slice of it.

## 1. Which component, and why (comparison against Thesis Watch, §46)

**Recommended and implemented: Portfolio Snapshot (§44's FACT half only) — `PortfolioSnapshot`/`Position`.** Not Thesis Watch (§46) — see §1.2 below. Not the risk half of §44 (`driver_clusters`, `normal_loss_estimate`, `bear_loss_estimate`, `correlation_context`, `risk_state`) — see §2 below. Not Opportunity Cost (§43) or counterfactual outcome tracking — both remain blocked exactly as recorded in `docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md` §2-3, unaffected by this slice.

### 1.1 Why Portfolio Snapshot's prerequisites already exist

- §44's own field list opens with `position`/`portfolio_weight`. `docs/data_model.md`'s own persistent-state table tags `portfolio_snapshots`/`positions` as **FACT** — not DERIVED, not INFERENCE, not JUDGMENT — with PIT anchor "effective_at (snapshot date), publicly_available_at," the identical convention already established for `PriceObservation` (Phase 3, shipped). No upstream producer is missing: a `PortfolioSnapshot` requires no reference to `ThesisVersion`, `HumanDecision`, `DecisionCounterfactual`, or any other Phase 1-9 object at all — it is the first genuinely upstream-independent record in this codebase's decision-support tier.
- `docs/data_model.md` §9.8 confirms directly: "`positions`/`portfolio_weight` exist in schema (§44) despite the system explicitly not doing capital allocation" (per `docs/IMPLEMENTATION_PLAN.md`'s own ambiguity #14 list) — recording holdings is explicitly within scope even though the system never allocates capital itself.
- No `Company`/`Security` master-registry repository exists anywhere in this codebase to validate `company_id`/`security_id` against — confirmed by direct inspection. This is not a gap specific to Portfolio Snapshot: every other Phase 1-9 record already treats `company_id`/`security_id` as plain, unvalidated-against-a-registry string identifiers, and this slice follows the identical, already-established convention.

### 1.2 Thesis Watch (§46) — genuine trigger/materiality methodology blocks it, confirmed again

§46's own trigger flow (`EVENT → WHICH THESIS VARIABLE CHANGED? → NEW EVIDENCE → UPDATED CAUSAL MODEL → UPDATED IMPLIED EXPECTATIONS → NEW SCENARIOS → NEW THESIS VERSION → HUMAN DECISION`) reuses only already-shipped machinery for every step **except the first**: deciding *when* a change to one of the 16 monitored variable categories (guidance, orders, backlog, ...) is significant enough to reopen research. `ENGINE_SPEC.md` gives no field-level schema, threshold, or rule for this at all — the same finding `docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` §1.3 already reached when Thesis Watch was compared against Decision Discipline.

The only Thesis-Watch content that could be built without touching that blocker is a passive "what variables am I watching for this thesis" bookkeeping list — a list of category labels with no detection logic behind it at all. This was considered and rejected as this task's Slice 1: it provides materially less standalone value than `PortfolioSnapshot`/`Position` (a real, directly useful FACT record any future component can reference) and does not meaningfully de-risk or shrink the genuinely blocked trigger-methodology work — building it now would be schema for its own sake, not a step toward an eventually-buildable capability. Thesis Watch remains **fully deferred, not started**, and its trigger/materiality methodology remains the exact blocker to report rather than design around.

## 2. The risk-methodology half of §44 — confirmed blocked, not started

§44's own field list, in full:

```text
position
portfolio_weight

driver_clusters
shared_assumptions

normal_loss_estimate
bear_loss_estimate

liquidity
correlation_context

risk_state
```

with `risk_state ∈ {NORMAL, WATCH, BREAK, UNKNOWN}`.

Only `position`/`portfolio_weight` are implemented (§4 below). Every other field requires a real, unspecified methodology decision:

- **`driver_clusters`/`shared_assumptions`** — what makes two positions' causal assumptions "shared"? No clustering rule, similarity metric, or minimum-evidence threshold exists anywhere in `ENGINE_SPEC.md`. (§44-45's `causal_driver_exposures`, `docs/data_model.md`'s own DERIVED table for this, remains fully unimplemented too.)
- **`normal_loss_estimate`/`bear_loss_estimate`** — no loss-estimation formula exists; this is exactly the kind of "portfolio-risk formula" this task's own scope forbids inventing.
- **`correlation_context`** — no correlation methodology (window, universe, statistic) is specified.
- **`risk_state`** — no transition rule between `NORMAL`/`WATCH`/`BREAK`/`UNKNOWN` is specified anywhere.

`docs/IMPLEMENTATION_PLAN.md`'s own "Deferred methodology decisions" list names "portfolio-risk thresholds" as explicitly open and states plainly that such items "must not be filled in by convention." Building any of the above now would be exactly that. **None of it is attempted in this slice, and none of it is stubbed as `Optional` placeholders either** — see §4 for why even an `Optional` field would be premature here (unlike, e.g., `HumanDecision.expected_value_old`, none of these fields has a settled shape to leave honestly empty).

## 3. Cross-check against `docs/target_architecture.md`'s own component table

`| Portfolio Causal Model | §44 | positions, driver clusters | risk_state per position (shared-driver risk only) | Det, LLM-assisted clustering |` (from `docs/IMPLEMENTATION_PLAN.md`'s own table, referenced by `target_architecture.md`) confirms the same FACT/DERIVED split independently: "positions" is a named INPUT to the component, not itself the risk output. This slice builds exactly that input, nothing else.

## 4. Schema implemented (`investment_engine.portfolio.snapshot`)

Package `investment_engine.portfolio`, per `ENGINE_SPEC.md` §68's own suggested repository structure, which lists `portfolio/` as its own top-level package under `src/investment_engine/` — directly followed here, the same discipline already applied to `investment_engine.counterfactuals`.

```
PortfolioSnapshot (frozen dataclass):
    portfolio_snapshot_id: str      # permanent identity; owns the
                                      # snapshot-level PIT envelope
    run_id, methodology_version

    snapshot_date: dt.date           # the effective/"as of" date,
                                       # mirroring PriceObservation's
                                       # own trading_date convention
    publicly_available_at: dt.datetime
    ingested_at: dt.datetime
    recorded_at: dt.datetime

Position (frozen dataclass, independently identified -- see §5):
    position_id: str                # permanent identity -- one per
                                      # atomic, snapshot-scoped holding
                                      # fact, NOT one per economic
                                      # holding across time
    portfolio_snapshot_id: str      # references the real, already-
                                      # stored owning PortfolioSnapshot

    company_id: str
    security_id: str
    quantity: float                 # strictly positive; a security not
                                      # held is simply absent, never a
                                      # zero/negative row (no short
                                      # representation -- data_model.md §9.8)
    portfolio_weight: Optional[float]  # directly caller-asserted FACT,
                                         # never computed by this module;
                                         # finite, non-negative only --
                                         # no upper bound at 1.0 asserted
                                         # (leverage/normalization
                                         # convention is unspecified)
```

`Position` carries no PIT envelope of its own -- see §5 for why. No `driver_clusters`, `shared_assumptions`, `normal_loss_estimate`, `bear_loss_estimate`, `liquidity`, `correlation_context`, or `risk_state` field exists anywhere in this schema (§2 above).

**`quantity`/`portfolio_weight` field-shape note:** unlike `HumanDecision.expected_value_old`/`portfolio_impact` (which have a well-specified scalar *shape* the canonical text names explicitly, so an honest `None` was correct), `driver_clusters`/`normal_loss_estimate`/`risk_state`/etc. do not have a settled shape at all — a `dict`? a `float`? an enum with what members and what transition rule? Adding any of them as `Optional` placeholders now would still be asserting an unconfirmed shape, exactly as `docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md` §3 already reasoned for 30/90/180 outcome tracking. None are added.

## 5. `Position` identity model — corrected, disclosed design

`Position` is now its own independently-identified, top-level record: an atomic, persisted, snapshot-scoped holding fact, referencing its owning `PortfolioSnapshot` by id. `(company_id, security_id)` is deliberately never used as identity — the same security legitimately recurs across many snapshots, and a tuple of business keys is not a permanent id a later `causal_driver_exposures`, per-position `risk_state`, Opportunity Cost, or audit record could stably reference.

`position_id` carries **no cross-snapshot continuity meaning**: a `Position` in a later snapshot representing what might be "the same" economic holding is a new, independent, snapshot-scoped fact and may receive an entirely new `position_id`. This is deferred for exactly the same reason `docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md` deferred cross-time outcome tracking: no canonical document specifies a continuity or comparison convention, and inventing one now would be premature. A future slice that needs continuity can add it without changing this slice's own identity model, the same handoff shape already used for the Counterfactual Ledger's own `counterfactual_id`.

`Position` carries no PIT envelope of its own, per explicit instruction to prefer references over duplicated parent state: `docs/data_model.md`'s own PIT-anchor description covers `portfolio_snapshots`/`positions` together as **one shared envelope** ("effective_at (snapshot date), publicly_available_at"), and every position within one snapshot genuinely shares that exact point-in-time moment. A `Position`'s timing is read via its `portfolio_snapshot_id` reference to the real, already-stored `PortfolioSnapshot`, not duplicated onto the child record — no canonical requirement names a `Position`-level PIT field distinct from its snapshot's own.

## 6. Repositories

**`InMemoryPortfolioSnapshotRepository`** (unchanged in shape from the original slice): takes **no collaborator repository** — the first repository in this codebase with none, because `PortfolioSnapshot` references no upstream record at all (§1.1). `add()` re-validates every local invariant, rejects a duplicate `portfolio_snapshot_id`. `all_snapshots()` returns every stored snapshot sorted by `snapshot_date` — mirroring `ThesisVersionRepository.for_thesis()`'s own precedent exactly: a sort, never a "current"/"latest as of" resolution. No "current position" or latest-snapshot resolver is provided anywhere in this component, per explicit instruction.

**`InMemoryPositionRepository`** (new, added in this correction): keyed by permanent `position_id`. Takes one collaborator (`portfolio_snapshots: PortfolioSnapshotRepository`) to independently re-verify the referenced `portfolio_snapshot_id` exists. `add()` re-validates every local invariant, then independently re-verifies:

- the referenced `portfolio_snapshot_id` exists in the real `PortfolioSnapshotRepository`;
- within that SAME snapshot, no other already-stored `Position` shares this one's `(company_id, security_id)` pair — the same security may recur freely across DIFFERENT snapshots, since `position_id` carries no cross-snapshot meaning at all.

`get(position_id)` and `for_snapshot(portfolio_snapshot_id)` provide deterministic retrieval; `for_snapshot()` returns every `Position` recorded against one snapshot (empty tuple if none — an all-cash portfolio remains a legitimate state), mirroring `all_snapshots()`'s own "return everything, let the caller decide" discipline.

Both repositories re-validate on every `add()`, so a `PortfolioSnapshot` or `Position` tampered via `object.__setattr__` after construction — including a `Position`'s own `portfolio_snapshot_id` retargeted to a missing snapshot — is still caught at storage time. Both are append-only: no update/replace operation exists, matching every other Phase 1-9 record.

## 7. Tests added

34 tests, `tests/portfolio/test_snapshot.py` (plus `tests/portfolio/__init__.py`):

| Category | Count |
|---|---|
| `Position` construction invariants (blank ids including the new `position_id`/`portfolio_snapshot_id`, zero/negative/non-finite `quantity`, directly-asserted `portfolio_weight` accepted, negative/non-finite `portfolio_weight` rejected, no upper bound enforced) | 11 |
| `PortfolioSnapshot` construction invariants (valid minimal, blank id, naive datetimes, `ingested_at > recorded_at` rejected) | 5 |
| `PortfolioSnapshotRepository` behavior (persist/retrieve, unknown id returns `None`, duplicate id rejected, `all_snapshots()` empty/sorted, tampered id rejected) | 6 |
| `PositionRepository` happy-path (persist/retrieve by `position_id`, **multiple positions in one snapshot**, `for_snapshot()` returns all of them, empty-snapshot case, **the same company/security across two different snapshots is allowed**, duplicate `position_id` rejected, duplicate company/security within one snapshot rejected) | 7 |
| `Position` referential integrity (missing `portfolio_snapshot_id` rejected) | 1 |
| `Position` repository tampering (`portfolio_snapshot_id` retargeted to a missing snapshot, `quantity` tampered negative, `company_id` tampered blank) | 3 |

## 8. Results

```
tests.portfolio.test_snapshot: Ran 34 tests — OK
full suite:                    Ran 1313 tests — OK
```

## 9. Explicitly not in this component

- `driver_clusters`, `shared_assumptions`, `normal_loss_estimate`, `bear_loss_estimate`, `correlation_context`, `risk_state` (§2 above — the entire risk-methodology half of §44).
- `causal_driver_exposures` (§44-45).
- Cross-Company Causal Graph (§45).
- Thesis Watch (§46 — §1.2 above).
- Opportunity Cost (§43) and counterfactual 30/90/180 outcome tracking — both remain exactly as blocked as recorded in `docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md` §2-3; this slice does not touch either.
- Cross-snapshot position continuity/comparison (§5 above).
- Any expected-value, execution-price, or position-sizing methodology.
- Any modification to `docs/ENGINE_SPEC.md`.
- Any modification to an existing shipped file — this slice is purely additive (`src/investment_engine/portfolio/`, `tests/portfolio/`).

## 10. Handoff / remaining blockers

- **Portfolio risk (§44's DERIVED half) cannot begin** until an explicit methodology decision (RFC-level, per `CLAUDE.md`'s own change-control process) defines driver-cluster identification, loss-estimate formulas, correlation methodology, and `risk_state` transition rules.
- **Thesis Watch (§46) cannot begin** until an explicit methodology decision defines the trigger/materiality gate for the 16 monitored variable categories.
- **Opportunity Cost (§43)** remains blocked on this very component's own risk-methodology half (for "current position" risk context) plus a contemporaneous opportunity-set-ranking mechanism (§61, §30-31) — neither exists.
- **Counterfactual 30/90/180 outcome tracking** remains blocked exactly as recorded in `docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md` §3, unaffected by this slice.
- Cross-snapshot position continuity (§5) is available as future raw material once a real consumer needs it; not built here.
