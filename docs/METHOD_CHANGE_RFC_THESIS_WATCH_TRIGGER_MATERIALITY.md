# METHOD CHANGE RFC — Thesis Watch Trigger/Materiality Gate (V1)

**Status:** DRAFT — NOT APPROVED. Does not modify `docs/ENGINE_SPEC.md`, `docs/target_architecture.md`, `docs/data_model.md`, or `docs/IMPLEMENTATION_PLAN.md`. No production code or schema is written by this RFC.
**Proposed methodology version:** an addition under the currently-active `methodology_v2.4` (§46, §82) — this RFC does not itself propose a new top-level `methodology_vX.Y`; it proposes new investment-relevant decision logic within the active version, exactly the kind of change §64-65 already requires an RFC for.
**Scope:** the smallest deterministic rule that decides whether an already-qualified, company-level signal (a promoted `ChangeCandidate`, or a newly-resolved `ExpectedEvent`) is relevant enough to one specific, already-open `ThesisVersion` to warrant re-evaluation. Does not implement Thesis Watch. Does not decide what a triggered re-evaluation concludes. Does not touch Discovery, Change Discovery's own materiality gate, the Expectation Calendar's own resolution model, Decision Discipline, Attention, or Opportunity Cost.

**What approval of this RFC would mean, and would not mean.** If approved, this RFC establishes the trigger/materiality methodology described below as binding investment logic — the rule a future Thesis Watch implementation must follow, not a discussion draft. It would **not** mean: Thesis Watch is implemented (a separate, later slice); any schema described here (`ThesisWatchEvaluation`, illustrative only) is created; `AnalysisTask`/`CognitionAssignment`/any deferred `methodology_v2.4` primitive is authorized; Opportunity Cost, Portfolio Risk's DERIVED half, or Cross-Company Causal Graph are unblocked; or that expectations-movement, price, valuation-multiple, or any other trigger family beyond the two named in scope is authorized — see §12.

---

## 1. Documents and code inspected

`docs/ENGINE_SPEC.md` §46 (Thesis Watch, full text — the 16-item monitored-variable list and trigger-flow diagram, no field-level schema), §38 (Expectation Calendar), §18/§20-21 (Change Discovery/Materiality Gate), §39-41 (Thesis Object, Decision Discipline); `docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` (the prior design review that first identified Thesis Watch's trigger gate as its one genuine blocker); `docs/NEXT_COMPONENT_AFTER_V2_4_CANONICALIZATION.md` (this RFC's own immediate mandate). Source code read in full: `src/investment_engine/change_discovery/change_candidate.py`, `change_discovery/materiality.py`, `change_discovery/enums.py`; `src/investment_engine/forecasts/calendar.py`; `src/investment_engine/thesis/thesis_version.py`; `src/investment_engine/research/causal.py` (`CausalAnalysis`, `CausalEdge`, `ObservedChange`/`ObservedChangeProvenance`) — not merely their docs.

---

## 2. Problem

`ENGINE_SPEC.md` §46 names a trigger flow and a 16-category monitored-variable list but gives no deterministic rule for the one genuinely hard step in it: deciding *when* a signal that has already cleared its own upstream gate (Change Discovery's Materiality Gate, or the Expectation Calendar's resolution model) is relevant enough to a *specific, already-open thesis* to warrant re-evaluation. Without this rule, a second `ThesisVersion` can only ever be produced by a human manually re-running the Phase 5-9 pipeline by hand — there is no automated path from "something changed" to "this thesis needs a fresh look," even though every other step in that pipeline is already built and shipped.

## 3. Existing behavior (evidence)

- **Change Discovery already performs company-level materiality, fully deterministically.** `ChangeCandidate` (`change_discovery/change_candidate.py`) carries `company_id`, `security_id`, `metric_id`, `change_family: ChangeFamily` (a closed, 29-member enum — `DEMAND`, `ORDERS`, `BACKLOG`, `GUIDANCE`, `MARGIN`, `REGULATORY`, `FINANCING`, `MANAGEMENT`, `COMPETITIVE_POSITION`, `QUALIFICATION`, etc. — mapping almost 1:1 onto §46's own monitored-variable list), and `status: CandidateStatus` (`PROMOTED`/`REJECTED`/`PENDING`). Only `PROMOTED` represents an actual, cleared, positive materiality determination (`materiality.py`'s own `MaterialityRuleFn` convention). `ChangeCandidate` is immutable and permanent once recorded (`InMemoryChangeCandidateRepository.add()` rejects any re-add of an existing `candidate_id`).
- **The Expectation Calendar already provides a deterministic, closed-vocabulary resolution model, and — critically — already links back to a specific thesis's own scenario set.** `ExpectedEvent` (`forecasts/calendar.py`) carries `resolution_status: EventResolutionStatus` (`OCCURRED`/`DELAYED`/`FAILED_TO_OCCUR`/`UNKNOWN`, §38's own exhaustive vocabulary) and, crucially, `scenario_set_id: Optional[str]` — "linked only when a caller actually derives this milestone from a scenario's `conditions_required`" (the module's own docstring). A resolved `ExpectedEvent` is never mutated in place; a new resolution is always a new, independent, permanent record — the module's own docstring names this exact monitoring/transition step as "Thesis Watch (§46) territory."
- **`ThesisVersion` already carries the exact reference this RFC needs.** `scenario_set_id: str` is required, non-Optional — the same `ScenarioSet` an `ExpectedEvent` may (optionally) reference. `ThesisVersion` also carries `invalidation_conditions: tuple[str, ...]` (required, non-empty free text — "what would prove this thesis wrong") and, transitively via `scenario_set_id → ScenarioSet.causal_analysis_id`, a `CausalAnalysis` whose own `change_candidate_id: Optional[str]` and `observed_change.metric_id: Optional[str]` name the *original* `ChangeCandidate`/metric that grounded this thesis's causal story (`ObservedChangeProvenance.PHASE_2_CHANGE_CANDIDATE`), when the causal analysis was actually built from one.
- **`CausalEdge`'s own `falsification_condition: str` is free text, not typed against `ChangeFamily`/`metric_id`.** Every edge in a `CausalAnalysis` carries one, but there is no structured bridge from "this edge's falsifier" to any closed vocabulary — confirmed by direct inspection, not assumed.
- **Decision Discipline already consumes exactly "previous/new `ThesisVersion`"** and is fully agnostic to how the second version was produced (`docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md` §1.2) — it needs no changes to consume Thesis Watch's eventual output.

## 4. Proposed methodology

Thesis Watch's V1 trigger gate decides, for one already-qualified signal and one already-open `ThesisVersion`, exactly one of three outcomes (§7), using **only already-existing, already-typed fields** — no new schema, no semantic/keyword matching, no LLM confidence score:

1. **Upstream materiality is never re-decided.** A signal must have already cleared its own upstream gate before Thesis Watch considers it at all: a `ChangeCandidate` must have `status = PROMOTED`; an `ExpectedEvent` must carry a newly-recorded, resolved `resolution_status ∈ {OCCURRED, DELAYED, FAILED_TO_OCCUR}` (not `UNKNOWN`, which is simply "not yet resolved," not a signal at all). `REJECTED`/`PENDING` candidates and still-`UNKNOWN` events never reach this gate.
2. **Thesis relevance is established by typed-reference overlap, not by re-reading company-level materiality and not by matching free text.** See §6 for the exact predicate per signal type.
3. **The gate itself is a pure function of already-frozen data** — the `ThesisVersion`, its transitively-referenced `CausalAnalysis`/`ScenarioSet`, and the one signal being evaluated. No LLM call, no learned model, no confidence score anywhere in the gate itself. (A future, separate methodology decision could add an LLM-assisted step *upstream*, e.g., to help populate a richer typed link between a thesis and the metrics it depends on — but that step, if ever proposed, must remain architecturally separate from this deterministic gate, exactly as §26's Causal Analyst is already separate from the deterministic Materiality Gate it feeds.)

## 5. Trigger inputs (V1 — deliberately narrow)

Exactly two signal types, per the checkpoint's own scoping — no others:

- **A promoted `ChangeCandidate`** (`status = PROMOTED`) whose `company_id` matches the thesis's own `company_id`.
- **A newly-recorded, resolved `ExpectedEvent`** whose `resolution_status ∈ {OCCURRED, DELAYED, FAILED_TO_OCCUR}` and whose `scenario_set_id` is not `None`.

**Explicitly excluded from V1** (§12): expectations-movement/consensus-drift, price movement, valuation-multiple movement, analyst-estimate movement, narrative/news-sentiment change, portfolio weight, opportunity-cost changes. Each would require its own materiality concept this RFC does not attempt to invent, and none is needed to deliver real value from the two signal types above.

## 6. Relevance semantics (the exact deterministic predicate)

### 6.1 `ChangeCandidate`-driven evaluation

Resolve the thesis's own **grounding reference**: `thesis.scenario_set_id → ScenarioSet.causal_analysis_id → CausalAnalysis.change_candidate_id` and, when present, that referenced `ChangeCandidate`'s own `metric_id`/`change_family` (equivalently reachable via `CausalAnalysis.observed_change.metric_id`, when `observed_change.provenance = PHASE_2_CHANGE_CANDIDATE`).

```text
IF the grounding reference cannot be resolved
   (CausalAnalysis.change_candidate_id is None, i.e. observed_change.provenance
    is LLM_DESCRIBED, not PHASE_2_CHANGE_CANDIDATE)
   OR the new candidate's own metric_id is unset:
       -> UNKNOWN_RELEVANCE   (the rule has no well-defined answer; not enough
                                typed linkage exists to decide either way)

ELSE IF new_candidate.metric_id == grounding.metric_id
      OR new_candidate.change_family == grounding.change_family:
       -> TRIGGER_REEVALUATION

ELSE:
       -> NO_TRIGGER           (no established relevance under this rule --
                                see the "meaning of NO_TRIGGER" note below)
```

**What `NO_TRIGGER` means here, precisely, and does not mean:** it means "no relevance was established under this rule's one typed link" — it does **not** mean "this candidate is provably irrelevant to the thesis." A thesis's `invalidation_conditions`/per-edge `falsification_condition` free text might still, in principle, reference this area of change — but no typed structure exists today to confirm that deterministically, and building a keyword/semantic bridge to check would be inventing exactly the methodology this RFC is scoped to avoid. This is an accepted, explicit limitation of V1, not a silent one (§12/§13).

### 6.2 `ExpectedEvent`-driven evaluation

Only evaluated when `event.scenario_set_id == thesis.scenario_set_id` (an event not derived from this thesis's own scenario conditions is simply not dispatched to it at all — not a `NO_TRIGGER` verdict, just out of scope for this pair).

```text
resolution_status = OCCURRED         -> NO_TRIGGER
    (the milestone the thesis was waiting for resolved as expected;
     confirmatory, not new information -- ExpectedEvent's schema does not
     currently distinguish "occurred as expected" from "occurred but
     materially better/worse than expected," so this rule cannot claim
     more precision than the data supports)

resolution_status = DELAYED          -> TRIGGER_REEVALUATION
    (timing is one of ThesisVersion's own explicitly tracked dimensions --
     expected_catalyst_window / expected_fundamental_realization_period --
     so a delay in a milestone the thesis itself derived is directly
     informative)

resolution_status = FAILED_TO_OCCUR  -> TRIGGER_REEVALUATION
```

No `UNKNOWN_RELEVANCE` case arises on this path once the dispatch filter (`scenario_set_id` match, resolved, non-`UNKNOWN` status) is satisfied — the typed link (`scenario_set_id` identity) is exact, not approximate, unlike the `ChangeCandidate` path's metric/family overlap test.

## 7. Output states

Exactly three — no larger taxonomy:

```text
TRIGGER_REEVALUATION   relevance established; the thesis should be re-evaluated
NO_TRIGGER              no relevance established under this rule (§6's precise
                        meaning applies -- not a claim of proven irrelevance)
UNKNOWN_RELEVANCE       the rule cannot be evaluated at all given the typed
                        linkage actually available (missing grounding
                        reference, missing metric_id) -- reserved for genuine
                        rule-inapplicability, never used merely because the
                        answer would otherwise be NO_TRIGGER
```

## 8. UNKNOWN handling

`UNKNOWN_RELEVANCE` is never silently coerced into `TRIGGER_REEVALUATION` or `NO_TRIGGER` by any downstream process. It is retained as a first-class, permanently recorded evaluation outcome (§11), queryable on demand by a human (e.g., "all `UNKNOWN_RELEVANCE` evaluations for company X" or "for thesis Y") — mirroring exactly how `PENDING` `ChangeCandidate`s and `NEEDS_RESEARCH`/`INSUFFICIENT_EVIDENCE` `MaterialityStatus` values already sit, queryable, for a human or a future process to act on, with **no queue, routing, or notification subsystem** required or proposed here.

## 9. Point-in-time / immutability rules

- The gate is a pure function of already-frozen inputs: the `ThesisVersion` (immutable once created, per §39/§75), its transitively-referenced `ScenarioSet`/`CausalAnalysis` (immutable), and the one signal (`ChangeCandidate`/`ExpectedEvent`, both immutable, append-only, never mutated after creation).
- A trigger evaluation's own `recorded_at` (the moment the evaluation itself ran) must be `>=` both the referenced `ThesisVersion.recorded_at` and the signal's own `recorded_at` — the same `require_dependent_not_before_dependency`-style check already used throughout this codebase for evidence-chain dependencies. This guarantees an evaluation can never claim to have used information that did not yet exist at evaluation time.
- **Later evidence cannot retroactively change a historical evaluation's own result**, because the evaluation record itself, once created, is never rewritten (§9 below applies the same append-only discipline as every other Phase 1-9 record) — a later-arriving, better-informed signal produces its own new, independent evaluation, exactly as a later-arriving `ExpectedEvent` resolution is its own new, independent record, never a correction to an old one.
- Thesis Watch never mutates a `ThesisVersion`. `TRIGGER_REEVALUATION` never edits the reviewed version; it only signals that a *separate* re-evaluation process (out of scope here, §12) may produce a genuinely new one.

## 10. Idempotency / duplicate-trigger semantics

The natural, permanent composite identity `(thesis_version_id, signal_type, signal_id)` — where `signal_id` is a `candidate_id` or `expected_event_id`, both already permanent and immutable — is sufficient to prevent duplicate triggering: **the same signal is evaluated against the same frozen `ThesisVersion` at most once.** This requires no new identity concept and no workflow engine; it is the identical "permanent composite key, duplicate rejected" pattern already used everywhere in this codebase (e.g., `Position`'s `(company_id, security_id)`-within-snapshot uniqueness, `MethodologyVersion`'s own identity uniqueness). Because a `ThesisVersion` is immutable and a signal is immutable, this key can never legitimately need a second evaluation for the same pair — a genuinely new question only ever arises for a *new* `ThesisVersion` (produced after a real `TRIGGER_REEVALUATION`) or a *new* signal, both of which naturally carry new ids.

## 11. Downstream consequences

- **`TRIGGER_REEVALUATION`:** the existing `ThesisVersion` remains untouched. Thesis Watch does not edit it and does not itself decide what a re-evaluation concludes (unchanged / strengthened / weakened / forecast changed / timing changed / invalidation condition satisfied / superseded — all remain entirely the separate re-evaluation process's and, ultimately, the human's own determination via Decision Discipline). A new `ThesisVersion`, if one is produced, references the prior one via the existing `previous_thesis_version_id` chain exactly as `ThesisVersion` already supports today, with no change to that mechanism.
- **`NO_TRIGGER`:** no new `ThesisVersion` is fabricated merely to record "nothing changed." The evaluation record itself (§8, illustrative schema below) is the durable, auditable trace that this signal was considered and did not, under this rule, establish relevance.
- **`UNKNOWN_RELEVANCE`:** retained exactly as `NO_TRIGGER` is (an evaluation record), distinguished only by its `result` value, for later human review with no additional infrastructure.
- **Illustrative future schema (not created by this RFC — a later, separate design slice's job, per the checkpoint's own instruction not to modify schemas here):**

```text
ThesisWatchEvaluation (conceptual, for a future implementation slice):
    evaluation_id           permanent identity
    thesis_version_id       the ThesisVersion evaluated against
    signal_type             CHANGE_CANDIDATE | EXPECTED_EVENT
    signal_id               candidate_id or expected_event_id
    result                  TRIGGER_REEVALUATION | NO_TRIGGER | UNKNOWN_RELEVANCE
    rationale               which typed link matched / did not match / was
                            absent -- deterministically generated text,
                            never LLM-authored
    recorded_at             this engine's own system time of evaluation
    -- uniqueness: (thesis_version_id, signal_type, signal_id)
```

## 12. Explicit non-goals

Not authorized or attempted by this RFC:

```text
AnalysisTask
CognitionAssignment
learned relevance routing / a learned relevance model
a generic attention queue
a generic event bus
graph infrastructure
portfolio logic
Opportunity Cost
a Thesis Watch scoring system (numeric or otherwise)
an LLM-generated trigger confidence score
automatic trade decisions or any autonomous action
expectations-movement, price, valuation-multiple, analyst-estimate,
  narrative/news, portfolio-weight, or opportunity-cost trigger families
implementation of Thesis Watch itself (schema, repository, or the
  re-evaluation process that would actually run on a TRIGGER_REEVALUATION)
```

Each excluded trigger family (expectations movement, etc.) may become a future, separate trigger family through its own future methodology decision once the concept it would need (e.g., a materiality threshold for consensus movement) actually exists — not assumed here.

## 13. Alternatives considered

- **(A) Explicit reference/link intersection only** (trigger only when a new signal's own id is *literally already cited* somewhere on the thesis, e.g., a second `ChangeCandidate` with the exact same `candidate_id`) — rejected: this can essentially never fire, since a new signal is by definition a new, distinct record: there is no "same id" case to intersect against. Too narrow to be useful at all.
- **(B) A new, explicit typed relationship table** (e.g., a `ThesisTrackedMetric`/`ThesisWatchedChangeFamily` link created and populated when a thesis is built, listing every metric/change-family the thesis actually depends on, not just the one grounding change) — rejected for V1: it would be a genuinely more complete signal, but it requires new schema and a new population mechanism (who decides the full watched set, and when), which is exactly the kind of new infrastructure this checkpoint's own instructions ask to avoid absent a demonstrated need. Recorded here as the natural richer alternative once V1's `UNKNOWN_RELEVANCE` volume demonstrates it is needed.
- **(C) — SELECTED. A deterministic predicate using already-existing structured fields** (`metric_id`/`change_family` overlap with the thesis's own causal grounding; `scenario_set_id` identity for `ExpectedEvent`s) — zero new schema, deterministic, testable today, auditable, and directly grounded in fields that already exist and are already populated by shipped Phase 2/8/9 code.
- **(D) A hybrid (C now, richer typed/semantic linkage later)** — effectively adopted as the intended evolution path: `UNKNOWN_RELEVANCE` is deliberately the seam where a future, separately-approved richer relevance model (Option B, or a bounded, upstream semantic-matching role kept architecturally distinct from this deterministic gate, per §4 point 3) would plug in — not solved now, but not designed against either.
- **Simple baseline comparison:** the baseline this RFC is compared against is "no automation at all" — a human manually re-runs Phase 5-9 whenever they happen to notice something changed. The proposed rule is strictly additive to that baseline (it never removes the human's ability to manually trigger a re-evaluation at any time) and only adds a deterministic, auditable *signal* that something may deserve attention.

## 14. Tests / acceptance criteria (for the future implementation slice)

This RFC does not implement tests, but the methodology above is written so the following are directly testable once implemented, without further methodology invention:

- A material (`PROMOTED`) `ChangeCandidate` whose `metric_id`/`change_family` does not match the thesis's grounding reference → `NO_TRIGGER`.
- A material `ChangeCandidate` whose `metric_id` or `change_family` matches the thesis's grounding reference → `TRIGGER_REEVALUATION`.
- A resolved `ExpectedEvent` (`FAILED_TO_OCCUR` or `DELAYED`) linked via `scenario_set_id` to the thesis → `TRIGGER_REEVALUATION`.
- A resolved `ExpectedEvent` (`OCCURRED`) linked via `scenario_set_id`, with the schema's current inability to distinguish "as expected" from "materially different" → explicitly `NO_TRIGGER` (§6.2), not left ambiguous.
- A failed-to-occur expected milestone → `TRIGGER_REEVALUATION` (handled explicitly, §6.2).
- A `ChangeCandidate`/`CausalAnalysis` pair with no resolvable grounding reference, or a candidate with no `metric_id` → `UNKNOWN_RELEVANCE`.
- The same signal evaluated against two different theses (different `scenario_set_id`/grounding `metric_id`) may `TRIGGER_REEVALUATION` for one and `NO_TRIGGER` for the other — a direct consequence of per-`(thesis_version_id, signal)` evaluation.
- The same signal cannot repeatedly trigger the same frozen `ThesisVersion` — enforced by the `(thesis_version_id, signal_type, signal_id)` idempotency key (§10).
- Later information cannot retroactively alter a historical evaluation's own result — enforced by append-only evaluation records and the PIT ordering check (§9).
- A trigger never directly changes a `ThesisVersion` or produces any portfolio/trade action — structurally true, since the gate has no write access to `ThesisVersion` and no path to any decision or execution logic at all (§11).

## 15. Migration / backward compatibility

None required. No existing record type is touched, migrated, or required to change shape. This RFC, if approved, authorizes future *additive* schema only (§11's illustrative `ThesisWatchEvaluation`, to be actually designed and built in a later, separate slice) — nothing here retroactively affects any `ChangeCandidate`, `ExpectedEvent`, or `ThesisVersion` already shipped.

## 16. Decision requiring user approval

**Not yet decided.** This RFC is drafted for review and is not self-approving (`CLAUDE.md`: approval is human-only). The specific questions requiring an explicit decision:

1. Is the §6 relevance predicate (metric_id/change_family overlap for `ChangeCandidate`; `scenario_set_id` identity + resolution-status mapping for `ExpectedEvent`) accepted as V1's trigger rule, including its explicit limitation (§6.1's `NO_TRIGGER` meaning "no established relevance," not "proven irrelevance")?
2. Is `OCCURRED` → `NO_TRIGGER` (§6.2) the correct disposition given `ExpectedEvent`'s current schema cannot distinguish "as expected" from "materially different," or should this instead resolve to `UNKNOWN_RELEVANCE` pending a future schema enrichment?
3. Is the three-state output vocabulary (`TRIGGER_REEVALUATION`/`NO_TRIGGER`/`UNKNOWN_RELEVANCE`) accepted as sufficient, or is a fourth state needed?
4. Is the explicit V1 scope boundary (§5/§12 — only `ChangeCandidate` and `ExpectedEvent` signals; expectations-movement and all other trigger families excluded) accepted?

**Validation results (per the three-stage discipline this repository's governance history already applies):** (1) design approval — this RFC proposes the trigger methodology; not yet approved. (2) implementation verification — belongs to the future Thesis Watch implementation slice, which must supply its own golden/regression tests proving the gate's construction matches this RFC's rules exactly; none exists yet. (3) empirical validation — whether this rule actually identifies the theses that deserved re-evaluation, versus over- or under-triggering, can only be assessed once real, accumulated cases exist; not assessable today.

**Hidden-test result:** not applicable — no hidden evaluation set exists for a methodology-only RFC with no implementation yet.

**Historical cases affected:** none. No thesis has ever been re-evaluated under this or any other trigger rule (greenfield repository, `docs/current_system_audit.md`).
