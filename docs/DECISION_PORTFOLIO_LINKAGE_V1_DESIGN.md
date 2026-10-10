# Decision ↔ Portfolio-State Linkage V1 — Design

**Status:** Design only. No production code, no methodology change. Per `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 10, this is Gap 2 — the third and final `MUST_BUILD_BEFORE_V1` item. Gap 3 (Outcome/Postmortem) and Gap 1 (Discovery→Research bridge) are already designed and implemented (`investment_engine.outcomes`, `investment_engine.research.discovery_bridge`).

**Implementation status (reconciled 2026-10-08, S0a):** implemented as `HumanDecision.portfolio_context: Optional[PortfolioContext]` in `src/investment_engine/decision/human_decision.py` (commit `e55c47c`), merged to `master` in `20c5a7f` (2026-09-25). Recorded as Gap 2, closed, in `docs/OPERATIONAL_V1_FREEZE.md`. The status sentence above is preserved unchanged as this document's state when it was written.

---

## 0. Inspection of existing implementation (what this design must not duplicate)

Direct `Read` of the following grounds every conclusion below:

- **`decision/human_decision.py`**: `HumanDecision` is real, immutable, and already carries `decision_id`, `previous_decision_id`, `run_id`, `methodology_version`, `company_id`, `security_id: Optional[str]`, `current_thesis_version_id`/`previous_thesis_version_id`, `decision_action: DecisionAction` (closed 8-value enum: BUY/ADD/HOLD/TRIM/EXIT/WATCH/AVOID/NO_ACTION), `decision_reason` (required), `decision_rule_invoked`, `expected_value_old/new`/`portfolio_impact` (all three **hard-enforced `None`** at construction — no formula exists, never fabricated), a nested `execution_context: DecisionExecutionContext` (only `decision_timestamp` required; everything else honestly `Optional`), and the four-field FACT timing envelope. **`HumanDecision` references no `PortfolioSnapshot`/`Position` of any kind — confirmed by direct field-by-field read, not inference.** `portfolio_impact` is the one schema field whose *name* suggests a portfolio link, but it is a free-text narrative summary field (§40's own "PORTFOLIO IMPACT" text field), not an id reference, and it is forced `None` regardless.
- **Direct, load-bearing precedent for extending `HumanDecision` after the fact**: `DecisionExecutionContext` itself was "added in this pre-merge correction" (the module's own docstring, verbatim) — a nested, frozen value-object field group bolted onto an already-shipped `HumanDecision`, with only its one genuinely-knowable field (`decision_timestamp`) required and every other field honestly `Optional`/`None` until a real producer exists. This is the exact shape this design reuses for the portfolio link (§5), not a new pattern invented here.
- **`portfolio/snapshot.py`**: `PortfolioSnapshot` (FACT-tier, `portfolio_snapshot_id`/`run_id`/`methodology_version`/`snapshot_date`/`publicly_available_at`/`ingested_at`/`recorded_at`) and `Position` (`position_id`/`portfolio_snapshot_id`/`company_id`/`security_id`/`quantity` [required, strictly positive]/`portfolio_weight` [`Optional`, caller-asserted, never computed]/`ingested_at`/`recorded_at` — **no `publicly_available_at` of its own**, reached only via `portfolio_snapshot_id`) are both real, shipped, and already independently addressable (`PortfolioSnapshotRepository.get()`/`all_snapshots()`, `PositionRepository.get()`/`for_snapshot()`). **`PortfolioSnapshot`/`Position` reference no `HumanDecision` of any kind either — confirmed by direct read.** No `risk_state`/`driver_clusters`/loss-estimate field exists anywhere (the DERIVED half, correctly and separately deferred — untouched by this design). **No cash/capital representation exists anywhere on either type** — `Position.quantity` is strictly positive (a security actually held); there is no "CASH" pseudo-security convention, no `available_capital` field, nothing. This is a genuine, disclosed V1 limitation this design does not invent a fix for (§7).
- **`counterfactuals/ledger.py`**: `DecisionCounterfactual` is the direct precedent for "many free-text alternative paths reference one `decision_id`" — but that cardinality (many rows per decision) is deliberately **not** reused here: a decision has exactly one real intended portfolio action, not several alternatives (alternatives are exactly what `DecisionCounterfactual` already exists to record). Its own docstring's reasoning for why `counterfactual_path` is free text, never a numeric quantity field ("Portfolio/Position (§44) does not exist yet, and inventing one here... would be exactly the position-sizing methodology invention this slice must not perform") **no longer fully applies**: `Position.quantity` now exists, real and shipped, with an already-established "caller-asserted, honest, never-computed" convention this design reuses directly (§5) rather than continuing to avoid a quantity field that is now legitimate to use.
- **`investment_engine.outcomes`** (`decision_outcome.py`, `postmortem.py`, this session's own prior work): `DecisionOutcome`/`PostmortemAssessment` reference `decision_id` only, **by explicit design** (`docs/OUTCOME_POSTMORTEM_V1_DESIGN.md` §10/§11: "Not solved here, and not pretended to be solved... this is additive by construction: a future fix that adds... a reference to `HumanDecision` itself would be automatically, transitively visible to every `DecisionOutcome` that already references that `decision_id`, requiring zero change to this design"). **This prediction is confirmed correct by this design**: adding a portfolio link to `HumanDecision` requires zero change to `investment_engine.outcomes` (§9).
- **`point_in_time/temporal.py`**: `require_dependent_not_before_dependency`, `require_timezone_aware` — reused verbatim below; no new PIT primitive is invented.
- **`docs/ENGINE_SPEC.md` §82.1 (six-domain classification)**: `decision`, `counterfactuals`, and `portfolio` are named together as the **same** Decision & Portfolio domain. §82.4's binding rule restricts upstream domains (research/underwriting/forecasts/thesis/etc.) from importing `decision`/`counterfactuals`/`portfolio` — it says nothing about `decision` importing `portfolio`, which is a same-domain, one-directional dependency (`portfolio/snapshot.py` imports nothing from `decision`, confirmed by direct read — no cycle is created).
- **`docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 2I**: "This is a genuine missing bridge — the human judgment itself (`decision_reason`) is already well-defined; what's missing is purely a structural link," and Part 4/6: Gap 2 is "lowest complexity of the three (typed references/a query function — no optimizer, no risk model)."

---

## 1. Q1 — What artifact is currently missing?

**A reference, not a computation.** `HumanDecision` and `PortfolioSnapshot`/`Position` are two fully real, independently shipped record families that simply never point at each other. No id field on either side names the other. This is confirmed by exhaustive field-by-field inspection, not by absence-of-a-test or inference. The missing artifact is exactly what the task frames it as: a way to record, at decision time, "this is the portfolio state I observed when I made this decision, and here — in an honest, non-fabricated form — is what I intend to do about it."

---

## 2. Q9 — Is a new immutable record genuinely required?

**No.** The minimum representation (§3) is an additive extension of the already-shipped `HumanDecision` schema — one new nested, frozen value object plus one new `Optional` field — not a new top-level persisted record with its own repository. This mirrors `DecisionExecutionContext`'s own precedent exactly (§0): that field group, too, was added to `HumanDecision` after the fact, with only the one genuinely-knowable field required and everything else honestly `Optional`.

Applying the task's own bar ("a new persisted record only if it has an immediate writer, reader, and audit purpose"): a *nested* value object embedded inside an already-persisted, already-append-only `HumanDecision` needs no separate writer/reader/repository of its own — `HumanDecisionRepository.add()`/`.get()` already are that writer/reader. Inventing a second, parallel top-level record (e.g. a `DecisionPortfolioLink` type with its own id and repository) would duplicate exactly what `HumanDecision` itself already is: one immutable record of one decision, made once. This directly satisfies "prefer reuse over new schemas" (implicit in every prior design this session) and the explicit "no new persisted record unless genuinely justified" constraint.

---

## 3. Q2/Q3/Q4 — Minimum representation, intended-vs-executed, execution stays external

```python
@dataclass(frozen=True)
class PortfolioContext:
    """The contemporaneous portfolio state a HumanDecision was made
    against, and the human's own stated intention -- never an assertion
    that anything was executed. Added to HumanDecision as
    portfolio_context: Optional[PortfolioContext] = None, mirroring
    DecisionExecutionContext's own precedent for a nested value-object
    field group bolted onto this record after the fact."""

    portfolio_snapshot_id: str
    existing_position_id: Optional[str]
    intended_change_description: str
    intended_target_quantity: Optional[float]
```

**Field-by-field justification** (every field must earn its place):

- `portfolio_snapshot_id: str` (required within the object) — the contemporaneous `PortfolioSnapshot` this decision was reasoned against. This is the one, load-bearing reference the whole gap exists to add.
- `existing_position_id: Optional[str]` — the specific `Position` row this decision concerns, when the security is already held in that exact snapshot. Honestly `None` when not held (an initiate/`BUY` decision) or when the decision is company-level only (`HumanDecision.security_id is None` — `Position.security_id` is a required field, so no position can ever be looked up by company alone; see §6).
- `intended_change_description: str` (required, non-blank) — free text, e.g. "trim to approximately 50 shares," "initiate a starter position, roughly 2% of the portfolio," "no change, monitoring only." This directly reuses `DecisionCounterfactual.counterfactual_path`'s own already-established "open concept, free text, never a closed enum" precedent for exactly this kind of human-supplied label — §42's worked examples ("hold, exit fully, trim 25%, benchmark alternative") are the same shape of statement, one level up (the actual decision, not an alternative to it).
- `intended_target_quantity: Optional[float]` — a specific share/unit count the human has in mind, when they have one. Legitimate to add now (unlike when `DecisionCounterfactual`'s own docstring rejected a numeric field for this exact reason) because `Position.quantity` now exists, real and shipped, with an already-established "caller-asserted, honestly absent when not specified, never computed" convention (§0) — this field reuses that convention directly rather than inventing a new one. **Deliberately not** three parallel fields (quantity/capital/weight): `Position.portfolio_weight`'s own docstring already rejected inventing a weight/capital convention ("would require choosing a 'total portfolio value' convention... nowhere specified"); one honest numeric field (units, the one universally unambiguous quantity) plus free text for every other framing (dollar, percentage, narrative) avoids that invention entirely.

**No `EXECUTED_ACTION` field, status, or enum value exists anywhere.** Q3's answer: yes, V1 distinguishes intention from execution — but not by adding a second, parallel "executed" concept to check off. It does so by naming every new field `intended_*` and by construction: `PortfolioContext` describes what the human meant to do, at the moment they decided it, and nothing here, ever, asserts that it happened. Q4's answer: yes, execution remains entirely external, exactly as `docs/ENGINE_SPEC.md`'s own Mission statement and the Operational V1 review's Part 7 step 8 already establish ("execution happens outside the engine — unchanged; the engine never places trades"). Whether an intended action became real is discoverable later, honestly, by comparing this decision's `portfolio_context` against a **later, independently-recorded** `PortfolioSnapshot`/`Position` — never by this record asserting it (§9).

---

## 4. Q5 — HOLD/NO_ACTION/WATCH without inventing a trade

Already fully representable by the schema in §3 with no special-casing: `intended_change_description="No change; monitoring for a second catalyst."`, `intended_target_quantity=None`. Nothing forces a quantity to be set, and nothing infers one. `existing_position_id` may be set (watching an existing holding) or `None` (watching something not yet held) — both are legitimate. No `decision_action`-conditional requirement is hard-enforced anywhere in this design (§6) — a `HOLD`/`WATCH`/`NO_ACTION`/`AVOID` decision with no quantity and no existing position is not a degraded or incomplete record; it is exactly what those decisions honestly are.

---

## 5. Proposed schema/API

All changes confined to `decision/human_decision.py` (the one file this gap touches):

```python
# New nested value object (§3), validated the same way DecisionExecutionContext
# is: a module-level validate_*() function shared by __post_init__ and the
# repository's add(), so a tampered instance is still caught at storage time.

@dataclass(frozen=True)
class PortfolioContext:
    portfolio_snapshot_id: str
    existing_position_id: Optional[str]
    intended_change_description: str
    intended_target_quantity: Optional[float]

    def __post_init__(self) -> None:
        validate_portfolio_context(self)


def validate_portfolio_context(context: PortfolioContext) -> None:
    if not context.portfolio_snapshot_id or not context.portfolio_snapshot_id.strip():
        raise ValueError("portfolio_snapshot_id must be a non-empty string")
    if context.existing_position_id is not None and not context.existing_position_id.strip():
        raise ValueError("existing_position_id must be a non-empty string when present")
    if not context.intended_change_description or not context.intended_change_description.strip():
        raise ValueError("intended_change_description must be a non-empty string")
    if context.intended_target_quantity is not None:
        # mirrors Position.quantity's own finite-positive check exactly
        if not isinstance(context.intended_target_quantity, (int, float)) or isinstance(context.intended_target_quantity, bool) \
           or not math.isfinite(context.intended_target_quantity) or context.intended_target_quantity < 0:
            raise ValueError("intended_target_quantity must be None or a finite non-negative number")


# HumanDecision gains ONE new field, defaulted for backward compatibility
# with every existing call site (mirrors how EvidenceExtractor.extract()'s
# new open_world_discovery_lead_id parameter was added in the prior slice):

@dataclass(frozen=True)
class HumanDecision:
    ...  # every existing field, unchanged
    portfolio_context: Optional[PortfolioContext] = None
```

`InMemoryHumanDecisionRepository` gains two new, **optional**, defaulted collaborator dependencies — preserving every existing test/call site that constructs it with only `thesis_versions`:

```python
def __init__(
    self, *, thesis_versions: ThesisVersionRepository,
    portfolio_snapshots: Optional[PortfolioSnapshotRepository] = None,
    positions: Optional[PositionRepository] = None,
) -> None: ...
```

`add()` gains, only when `decision.portfolio_context is not None`:

- If `portfolio_snapshots`/`positions` were not supplied to this repository instance, raise immediately (a decision that names a portfolio link cannot be validated by a repository not configured to check it — never silently skip a check the caller clearly asked for).
- Resolve `portfolio_snapshots.get(portfolio_context.portfolio_snapshot_id)`; raise if it does not exist.
- `require_dependent_not_before_dependency` (reused verbatim) between the decision and the snapshot — the decision cannot be knowable to research, or recorded by this engine, before the snapshot it cites was.
- If `existing_position_id` is present: resolve `positions.get(existing_position_id)`; raise if it does not exist, if `position.portfolio_snapshot_id != portfolio_context.portfolio_snapshot_id` (the position must belong to the *exact* snapshot named — not merely "some snapshot"), or if `position.company_id != decision.company_id` / `position.security_id != decision.security_id`.

No change to `PortfolioSnapshot`/`Position` themselves — neither gains a field, a new check, or a reference back to `HumanDecision`. The reference is one-directional (decision → portfolio state), matching how `HumanDecision.current_thesis_version_id` already references `ThesisVersion` one-directionally without `ThesisVersion` referencing decisions back.

---

## 6. Q6 — Held / not held / cash / multiple positions / company-only decisions

| Situation | Representation |
|---|---|
| Security already held | `existing_position_id` set; repository verifies it belongs to the named snapshot and matches `company_id`/`security_id` |
| Not held | `existing_position_id=None` — legitimate, no position needs to exist (e.g. `BUY`/initiate) |
| Cash available | **Not representable in V1 — a disclosed, honest limitation, not silently glossed over.** No cash/capital field exists anywhere on `PortfolioSnapshot`/`Position` (§0); inventing one now (a "CASH" pseudo-security? a separate `available_capital` field, and under what accounting convention — settled cash? margin-adjusted?) would be exactly the capital/sizing methodology invention `Position.portfolio_weight`'s own docstring already refused to perform, and this design does not perform it either. A human's own knowledge of available cash remains outside the engine, exactly like execution itself. |
| Multiple positions exist | `PositionRepository.for_snapshot(portfolio_snapshot_id)` already returns every position in a snapshot (unchanged); a decision names **at most one** `existing_position_id` — the one relevant to its own `company_id`/`security_id` — never an aggregate view. No new query is added. |
| Decision references a company but not a security (`security_id is None`) | `existing_position_id` must remain `None` — `Position.security_id` is a required field, so no position can ever be resolved by company alone. `portfolio_snapshot_id` may still be set (the decision can still cite the general contemporaneous state) even when no specific row within it applies. This is enforced as a referential consequence (a `security_id`-less decision citing a real `existing_position_id` would fail the `security_id` match check above, since `decision.security_id` is `None` and `position.security_id` cannot be), not by a separate, hand-written special case. |

No `decision_action`-conditional hard requirement (e.g. "`EXIT` must set `existing_position_id`") is enforced anywhere — a documented convention a caller should follow, not a schema invariant this design imposes, matching the reasoning in §4 for why no such rule is hard-coded.

---

## 7. Q7 — Which snapshot, and PIT rules against contamination

**The caller (a human or a short script) explicitly chooses which `portfolio_snapshot_id` to cite — no automatic "resolve the current snapshot" query is added.** This matches every other "explicit, caller-curated input, no batch/auto-resolution" precedent in this codebase (`CausalAnalyst`'s own "no fetch everything" philosophy; `ThesisVersionRepository.for_thesis()`'s own "a sort, not a current-version resolver, nothing here decides which one is authoritative" precedent; `MethodologyVersionRepository`'s own explicit refusal to build an `active()` query before a real caller needs one).

**PIT rule, precisely:** `require_dependent_not_before_dependency` between the decision (`as_of_time`/`recorded_at`) and the cited `PortfolioSnapshot` (`publicly_available_at`/`recorded_at`) — reused verbatim, no new primitive. This guarantees a decision can never cite a snapshot recorded *after* the decision itself, closing exactly the contamination path the task names ("a later snapshot cannot contaminate the historical decision"). It does **not** force the *most recent eligible* snapshot to be chosen — mirroring `HumanDecision.previous_thesis_version_id`'s own already-documented precedent ("need not be the immediate predecessor... only that it... point-in-time precedes"). A caller citing a stale-but-PIT-valid snapshot is a caller-honesty question this design does not attempt to solve by force, exactly as every other "not-necessarily-the-latest" reference in this codebase already accepts.

---

## 8. Q8 — Interaction with `DecisionOutcome`

**No change to `investment_engine.outcomes` is needed, and this is not a coincidence — it was predicted by that design's own §10/§11.** `DecisionOutcome.decision_id` already reaches `HumanDecision`, which now (transitively) carries `portfolio_context`. A human authoring a `PostmortemAssessment` can already read `decision.portfolio_context.intended_change_description`/`intended_target_quantity` alongside a **later**, independently-recorded real `PortfolioSnapshot`/`Position` and judge, in the existing `outcome_quality`/`process_quality` fields, whether the intended action happened and whether it was a good idea — precisely the kind of judgment those fields already exist to hold. No new field, no new comparison logic, no automatic "did the position match the intention" check is added — that would be exactly the automatic-inference-from-outcome-to-judgment CLAUDE.md and the outcomes design's own category separation already forbid.

---

## 9. Two worked examples

### Example 1 — Existing position → `HumanDecision` → linked snapshot → intended trim

1. `PortfolioSnapshot` PS-1 (`snapshot_date=2026-01-01`), `Position` P-1 (`company_id="ACME"`, `security_id="ACME"`, `quantity=100`, `portfolio_snapshot_id="PS-1"`) — both already real, already recorded.
2. A human authors `HumanDecision` D-1: `decision_action=TRIM`, `decision_reason="Thesis partially invalidated by new evidence; reducing exposure while continuing to monitor."`, `portfolio_context=PortfolioContext(portfolio_snapshot_id="PS-1", existing_position_id="P-1", intended_change_description="Trim to approximately 50 shares.", intended_target_quantity=50.0)`.
3. `InMemoryHumanDecisionRepository.add()` resolves PS-1 (real, PIT-valid) and P-1 (real, belongs to PS-1, `company_id`/`security_id` match D-1's own) before accepting D-1.
4. Execution happens externally, unchanged by this engine.
5. Weeks later, a new `PortfolioSnapshot` PS-2/`Position` P-2 (`quantity=50` or otherwise — the engine never asserts which) is independently recorded. A human, reviewing D-1 alongside PS-2, later authors a `PostmortemAssessment` judging whether the intended trim happened and whether it was reasonable — using fields that already exist, on both sides, with nothing new added for this comparison.

### Example 2 — No existing position → `HumanDecision` → snapshot with no cash representation → intended initiate / no-action

1. `PortfolioSnapshot` PS-1 holds positions for other companies only; no `Position` exists for `company_id="BETA"`.
2. A human authors `HumanDecision` D-2: `decision_action=BUY`, `decision_reason="Initiating a position based on new causal evidence."`, `portfolio_context=PortfolioContext(portfolio_snapshot_id="PS-1", existing_position_id=None, intended_change_description="Initiate a starter position, roughly 2% of the portfolio.", intended_target_quantity=None)` — no specific share count is asserted, honestly, since the human has not yet decided one.
3. Repository validation requires only that PS-1 exists and is PIT-valid; `existing_position_id=None` requires no position lookup at all.
4. **Cash is not, and cannot be, checked** — no field represents it (§6); a human's own judgment of available capital happens entirely outside this record, exactly like execution.
5. Alternative sub-case, same snapshot: `HumanDecision` D-3, `decision_action=WATCH`, `portfolio_context=PortfolioContext(portfolio_snapshot_id="PS-1", existing_position_id=None, intended_change_description="Watching for a second catalyst before initiating.", intended_target_quantity=None)` — no trade of any kind is implied, and none is inferred.

---

## 10. Q10 — Smallest implementation slice

**One slice**, entirely within `decision/human_decision.py`:

1. Add `PortfolioContext` (+ `validate_portfolio_context`) to the module.
2. Add `portfolio_context: Optional[PortfolioContext] = None` to `HumanDecision`.
3. Add the two new, optional, defaulted collaborator parameters to `InMemoryHumanDecisionRepository.__init__`, plus the referential/PIT checks in `add()` described in §5.
4. Focused tests: valid trim-with-existing-position, valid initiate-with-no-position, missing snapshot rejected, snapshot-from-the-future rejected (PIT), existing-position-from-a-different-snapshot rejected, existing-position-company/security-mismatch rejected, repository-without-portfolio-collaborators-but-decision-carries-portfolio_context rejected, `portfolio_context=None` (fully backward-compatible — every existing `HumanDecision`/`DecisionCounterfactual`/`DecisionOutcome` test continues to pass unmodified).

No second slice: there is no evaluator/semantic-fn logic here (unlike, e.g., `ThesisWatchEvaluation`'s genuine Slice A/B split) — this is schema + one repository's referential checks, the same size and shape as every other "Slice 1" component already shipped in this codebase.

---

## 11. Whether Operational V1 would be complete after implementation

**Yes.** With this design implemented, all three `MUST_BUILD_BEFORE_V1` items named in `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 4/Part 6 would be closed:

- Gap 3 (Outcome/Postmortem) — designed and implemented (`investment_engine.outcomes`).
- Gap 1 (Discovery → Research bridge) — designed and implemented (`investment_engine.research.discovery_bridge`).
- Gap 2 (this document, Decision ↔ Portfolio-state linkage) — designed here; implementation is the one remaining step, scoped to §10's single slice.

Every other item Part 5 of that review already classified as `CAN_BE_EXPLICIT_HUMAN_STEP` or `POST_V1_ENHANCEMENT` remains exactly so — this design neither closes nor reopens any of them (Portfolio Risk's DERIVED half, Opportunity Cost, cash/capital representation (§6), and counterfactual outcome methodology all remain untouched and out of scope, as the task's own constraints require).

---

## 12. Architecture test

**`NO_ARCHITECTURE_CHANGE_REQUIRED`.**

`decision` importing `portfolio` is a same-domain dependency (§82.1: `decision`/`counterfactuals`/`portfolio` are named together as one domain), one-directional (`portfolio/snapshot.py` imports nothing from `decision`, confirmed by direct read — no cycle), and not restricted by §82.4's own binding rule (which governs upstream domains importing *into* Decision & Portfolio, not movement within it). No existing schema is modified in a breaking way: `PortfolioSnapshot`/`Position` gain no new field at all; `HumanDecision` gains one new, defaulted, backward-compatible field. No mutable status field is introduced (`PortfolioContext` is `frozen=True`, set once at construction, exactly like `DecisionExecutionContext`). No optimizer, autonomous sizing, execution/trading integration, Opportunity Cost system, or Portfolio Risk DERIVED methodology is introduced or required by anything in this design. No contradiction with `methodology_v2.4` was found during this inspection.

---

## 13. Confirmation

No production code was written or modified. No canonical document (`ENGINE_SPEC.md`, `IMPLEMENTATION_PLAN.md`, `data_model.md`) was edited. `PortfolioSnapshot`/`Position`/`DecisionCounterfactual`/`investment_engine.outcomes` were inspected but not changed. No portfolio optimizer, autonomous sizing, execution/trading integration, Opportunity Cost system, or Portfolio Risk DERIVED methodology was proposed. Human capital-allocation judgment is preserved throughout — every new field is either a caller-supplied reference, a required free-text rationale, or an honestly-`Optional` number, never a computed or inferred one. This document is the entire output of this task.
