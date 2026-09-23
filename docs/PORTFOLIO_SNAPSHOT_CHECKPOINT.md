# Portfolio Snapshot Checkpoint (§44, FACT half only)

**Status: Slice 1 implemented (schema + repositories only), corrected twice pre-acceptance.** Branch `portfolio-snapshot/slice-1`, base commit `5c7f0ad` (Counterfactual Ledger Slice 1 merged, 1279/1279 passing). Full suite after the identity correction: 1313/1313 passing (1279 pre-existing + 34 in `tests/portfolio/`). Full suite after this second, system-time correction: **1323/1323 passing** (1279 pre-existing + 44 in `tests/portfolio/`). `docs/ENGINE_SPEC.md` was not touched at any point.

**Identity correction (before acceptance):** the first cut of this slice made `Position` an anonymous value object nested inside `PortfolioSnapshot` (`PortfolioSnapshot.positions: tuple[Position, ...]`), identified only by `(company_id, security_id)` within its own parent. A review found this insufficient: §44 says the portfolio causal model operates PER POSITION, and `docs/data_model.md` names `portfolio_snapshots`, `positions`, and `causal_driver_exposures` as three separate persistent-state records — without a stable, permanent id for each position, a later `causal_driver_exposures` row, per-position `risk_state`, an Opportunity Cost comparison, or an audit record has no single immutable thing to reference. `Position` is now its own independently-identified, snapshot-scoped record (`position_id`, `portfolio_snapshot_id` reference), addressable via a new `PositionRepository`. `position_id` explicitly does NOT imply continuity across snapshots — a position in a later snapshot is a new, independent fact and may receive an entirely new id; cross-snapshot continuity remains unrepresented, exactly as before.

**System-time correction (before acceptance, after the identity correction):** having gained independent identity, `Position` still carried no timing fields of its own — the identity correction's own reasoning ("`docs/data_model.md`'s PIT-anchor description covers `portfolio_snapshots`/`positions` together as one shared envelope") was pushed one step too far. `docs/data_model.md` §2.1's own `OPERATIONAL_REPLAY_AS_OF(T)` is defined using each record's OWN `recorded_at` — without one on `Position` itself, a `Position` backfilled later into an old `PortfolioSnapshot` would be indistinguishable from a `Position` this engine actually possessed when that snapshot was originally recorded, contaminating historical operational replay. `Position` now carries its own `ingested_at`/`recorded_at` system-time envelope; `snapshot_date`/`publicly_available_at` (the world-time, "what was true and publicly known" half) remain on `PortfolioSnapshot` alone, reached only via `portfolio_snapshot_id`, never duplicated onto `Position`. §4-6 below describe the corrected, final schema and repositories, reflecting both corrections, not either prior design.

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

    ingested_at: dt.datetime        # this record's OWN system-time
    recorded_at: dt.datetime          # envelope -- when THIS ENGINE
                                       # actually received/persisted
                                       # THIS position; no
                                       # publicly_available_at of its
                                       # own -- see §5
```

`Position` carries its own system-time (`ingested_at`/`recorded_at`) envelope but no world-time (`publicly_available_at`) field of its own -- see §5 for why. No `driver_clusters`, `shared_assumptions`, `normal_loss_estimate`, `bear_loss_estimate`, `liquidity`, `correlation_context`, or `risk_state` field exists anywhere in this schema (§2 above).

**`quantity`/`portfolio_weight` field-shape note:** unlike `HumanDecision.expected_value_old`/`portfolio_impact` (which have a well-specified scalar *shape* the canonical text names explicitly, so an honest `None` was correct), `driver_clusters`/`normal_loss_estimate`/`risk_state`/etc. do not have a settled shape at all — a `dict`? a `float`? an enum with what members and what transition rule? Adding any of them as `Optional` placeholders now would still be asserting an unconfirmed shape, exactly as `docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md` §3 already reasoned for 30/90/180 outcome tracking. None are added.

## 5. `Position` identity model — corrected, disclosed design

`Position` is now its own independently-identified, top-level record: an atomic, persisted, snapshot-scoped holding fact, referencing its owning `PortfolioSnapshot` by id. `(company_id, security_id)` is deliberately never used as identity — the same security legitimately recurs across many snapshots, and a tuple of business keys is not a permanent id a later `causal_driver_exposures`, per-position `risk_state`, Opportunity Cost, or audit record could stably reference.

`position_id` carries **no cross-snapshot continuity meaning**: a `Position` in a later snapshot representing what might be "the same" economic holding is a new, independent, snapshot-scoped fact and may receive an entirely new `position_id`. This is deferred for exactly the same reason `docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md` deferred cross-time outcome tracking: no canonical document specifies a continuity or comparison convention, and inventing one now would be premature. A future slice that needs continuity can add it without changing this slice's own identity model, the same handoff shape already used for the Counterfactual Ledger's own `counterfactual_id`.

**PIT ownership split, corrected:** the world-time half of the envelope (`snapshot_date`/`publicly_available_at` — WHAT WAS TRUE, AND PUBLICLY KNOWN, AS OF WHEN) stays on `PortfolioSnapshot` alone, per "prefer references over duplicated parent state": every `Position` within one snapshot genuinely shares that exact same world-time moment, so it is read via `portfolio_snapshot_id`, never duplicated onto the child record. But the system-time half (`ingested_at`/`recorded_at` — WHEN THIS ENGINE ACTUALLY RECEIVED/PERSISTED this specific record) is **not** shared in the same way: this engine can genuinely persist one `Position` belonging to an old `PortfolioSnapshot` at a much later real-world moment than it persisted the snapshot itself (a backfill), and `docs/data_model.md` §2.1's own `OPERATIONAL_REPLAY_AS_OF(T)` is defined using each record's OWN `recorded_at`. Without a `Position`-level `recorded_at`, a backfilled `Position` is indistinguishable from one this engine actually possessed contemporaneously with its snapshot — silently contaminating historical operational replay. `Position` therefore carries its own `ingested_at`/`recorded_at`, matching the same FACT/system-time split `PriceObservation` already draws between its own `trading_date` and `ingested_at`/`recorded_at`. No `publicly_available_at` field was added to `Position` — duplicating that would still violate "prefer references over duplicated parent state," since the world-time half genuinely is shared and read via the parent.

`InMemoryPositionRepository.add()` enforces one cross-record dependency-ordering invariant against the resolved owning snapshot: **`position.recorded_at >= snapshot.recorded_at`** — a system-time-only comparison (never `publicly_available_at`, since `Position` has none of its own). This engine cannot have recorded a `Position` before it recorded the `PortfolioSnapshot` that `Position` references. No stronger equality rule is enforced: a later, legitimately backfilled `Position` keeps its own later `recorded_at`, and that visible gap is exactly what makes operational replay auditable — retaining it, not narrowing it, was the explicit instruction.

## 6. Repositories

**`InMemoryPortfolioSnapshotRepository`** (unchanged in shape from the original slice): takes **no collaborator repository** — the first repository in this codebase with none, because `PortfolioSnapshot` references no upstream record at all (§1.1). `add()` re-validates every local invariant, rejects a duplicate `portfolio_snapshot_id`. `all_snapshots()` returns every stored snapshot sorted by `snapshot_date` — mirroring `ThesisVersionRepository.for_thesis()`'s own precedent exactly: a sort, never a "current"/"latest as of" resolution. No "current position" or latest-snapshot resolver is provided anywhere in this component, per explicit instruction.

**`InMemoryPositionRepository`** (added in the identity correction; extended in the system-time correction): keyed by permanent `position_id`. Takes one collaborator (`portfolio_snapshots: PortfolioSnapshotRepository`) to independently re-verify the referenced `portfolio_snapshot_id` exists. `add()` re-validates every local invariant, then independently re-verifies:

- the referenced `portfolio_snapshot_id` exists in the real `PortfolioSnapshotRepository`;
- `position.recorded_at >= snapshot.recorded_at` — the system-time-only dependency-ordering check described in §5 above;
- within that SAME snapshot, no other already-stored `Position` shares this one's `(company_id, security_id)` pair — the same security may recur freely across DIFFERENT snapshots, since `position_id` carries no cross-snapshot meaning at all.

`get(position_id)` and `for_snapshot(portfolio_snapshot_id)` provide deterministic retrieval; `for_snapshot()` returns every `Position` recorded against one snapshot (empty tuple if none — an all-cash portfolio remains a legitimate state), mirroring `all_snapshots()`'s own "return everything, let the caller decide" discipline.

Both repositories re-validate on every `add()`, so a `PortfolioSnapshot` or `Position` tampered via `object.__setattr__` after construction — including a `Position`'s own `portfolio_snapshot_id` retargeted to a missing snapshot — is still caught at storage time. Both are append-only: no update/replace operation exists, matching every other Phase 1-9 record.

## 7. Tests added

44 tests, `tests/portfolio/test_snapshot.py` (plus `tests/portfolio/__init__.py`) — 34 from the identity correction plus 10 added in this system-time correction:

| Category | Count |
|---|---|
| `Position` construction invariants (blank ids including `position_id`/`portfolio_snapshot_id`, zero/negative/non-finite `quantity`, directly-asserted `portfolio_weight` accepted, negative/non-finite `portfolio_weight` rejected, no upper bound enforced, naive `ingested_at`/`recorded_at` rejected, `recorded_at < ingested_at` rejected, `recorded_at == ingested_at` and `recorded_at > ingested_at` accepted) | 16 |
| `PortfolioSnapshot` construction invariants (valid minimal, blank id, naive datetimes, `ingested_at > recorded_at` rejected) | 5 |
| `PortfolioSnapshotRepository` behavior (persist/retrieve, unknown id returns `None`, duplicate id rejected, `all_snapshots()` empty/sorted, tampered id rejected) | 6 |
| `PositionRepository` happy-path (persist/retrieve by `position_id`, **multiple positions in one snapshot**, `for_snapshot()` returns all of them, empty-snapshot case, **the same company/security across two different snapshots is allowed**, duplicate `position_id` rejected, duplicate company/security within one snapshot rejected) | 7 |
| `Position` referential integrity (missing `portfolio_snapshot_id` rejected) | 1 |
| `Position` system-time integrity against its snapshot (`recorded_at == snapshot.recorded_at` accepted, **later-backfilled `Position` with a later `recorded_at`/`ingested_at` referencing an older snapshot accepted and retains its own later timestamps**, `recorded_at < snapshot.recorded_at` rejected) | 3 |
| `Position` repository tampering (`portfolio_snapshot_id` retargeted to a missing snapshot, `quantity` tampered negative, `company_id` tampered blank, `recorded_at` tampered before `ingested_at`, `recorded_at`/`ingested_at` tampered together to before `snapshot.recorded_at`) | 5 |

## 8. Results

```
tests.portfolio.test_snapshot: Ran 44 tests — OK
full suite:                    Ran 1323 tests — OK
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
- **A future "portfolio as known by the engine at system time T" reconstruction is not yet built** — see §11 below for the investigation that confirmed no leakage risk exists today, and the exact invariant any such future query must satisfy.

## 11. System-time leakage investigation (no read path exists yet — no bug found)

**Question investigated:** now that `Position` carries its own `ingested_at`/`recorded_at` and a later-backfilled `Position` is deliberately permitted to keep a later `recorded_at` than its owning `PortfolioSnapshot` (§5 above), can any existing or future read path accidentally include a backfilled `Position` when reconstructing "what did this engine know at system time T"?

**Finding: no leakage bug exists, because no such reconstruction read path exists yet in this codebase.** `PortfolioSnapshotRepository` exposes only `add()`, `get(portfolio_snapshot_id)`, and `all_snapshots()` (a full, unfiltered, date-sorted list — see §6). `PositionRepository` exposes only `add()`, `get(position_id)`, and `for_snapshot(portfolio_snapshot_id)` (every stored `Position` for that snapshot, unfiltered by `recorded_at` — see §6). None of these methods accepts an `as_of`/`T` parameter, and nothing anywhere else in `src/` imports `investment_engine.portfolio` at all (confirmed by inspection) — there is currently no caller of any kind, let alone one that claims to reconstruct system-time-as-known-at-T. A method that does not exist cannot leak.

**The established convention this future work must follow, confirmed by inspection of a real, already-shipped precedent:** `investment_engine.point_in_time.temporal` already provides the general point-in-time query engine referenced throughout `docs/data_model.md` §2.1 — `AsOfMode.OPERATIONAL_REPLAY`, `timestamp_for_mode()`, and `resolve_current_per_key()`, which selects, from a full candidate set, the version with the latest qualifying `recorded_at <= as_of` per key. `investment_engine.repricing.prices.InMemoryPriceObservationRepository` already uses exactly this engine to implement its own `research_as_of(security_id, as_of)` / `operational_replay_as_of(security_id, as_of)` methods. This is the established, already-proven pattern for exactly this kind of query in this codebase — not something to invent from scratch.

**The required invariant for that future work, stated explicitly so it is not rediscovered or re-derived incorrectly later:**

```text
PORTFOLIO_OPERATIONAL_REPLAY_AS_OF(T):

    snapshot ∈ result.snapshots  iff  snapshot.recorded_at <= T
    position ∈ result.positions  iff  position.recorded_at <= T
                                       AND position.portfolio_snapshot_id
                                           references a snapshot satisfying
                                           the line above

Each side is evaluated independently on its OWN recorded_at. A Position's
qualification is never inferred from its owning PortfolioSnapshot's
recorded_at (or vice versa) -- only the existing
`position.recorded_at >= snapshot.recorded_at` storage-time invariant
(§5/§6) relates them, and that is a write-time ordering constraint, not a
substitute for filtering each side independently at read time. A
Position backfilled at T1 into a snapshot recorded at T0 < T1 must be
excluded from any reconstruction for T0 <= T < T1 and included for T >= T1
-- exactly the example given in this task's own instructions.
```

**Why no code or test was added for this:** per the task's own explicit decision rule, a narrowly-scoped regression/contract test is added only where an existing interface naturally hosts it. No such interface exists — `PriceObservation`'s own `test_point_in_time_leakage.py`-style tests (see `tests/repricing/test_point_in_time_leakage.py`, `tests/expectations/test_point_in_time_leakage.py`) are written against that domain's own real `research_as_of()`/`operational_replay_as_of()` methods; writing an equivalent test against a method that does not exist for `PortfolioSnapshot`/`Position` would mean inventing the query method itself, which is exactly the "do not expand Slice 1 unnecessarily" / "do not invent a large query framework" boundary this investigation was scoped not to cross. This section, plus the invariant above, is the deliverable in place of that test: the next slice that adds a portfolio-side `operational_replay_as_of()` must implement it against this invariant and add the corresponding leakage regression test at that time, following the `PriceObservation` precedent directly.

No contradiction between `ENGINE_SPEC.md`/`docs/data_model.md` and the current implementation was found; neither was modified by this investigation.
