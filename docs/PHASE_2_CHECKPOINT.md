# Phase 2 Checkpoint Report — Deterministic Change Discovery

**Status: ready for final review.** Round 1 shipped 169/169 green tests; round 2 fixed three defects an independent review found; round 3 fixed three more; round 4 (this update) closes the three remaining open methodology items from round 3's checkpoint. Every methodology/design question this phase surfaced across all four rounds is now either fixed in code or explicitly, deliberately deferred with a documented rationale (see section 4) — none is left silently unresolved. This is not a self-declared "Phase 2 is done"; it is the state the user asked to review before deciding whether to begin Phase 3.

## 1. Implementation completed

New package `src/investment_engine/change_discovery/`, built entirely on top of the frozen Phase 1 foundation (no Phase 1 file touched):

- **`enums.py`** — `ChangeFamily` (30-member, §18), `ComparabilityStatus`, `MaterialityStatus`, `Direction`, `PersistenceHypothesis`, `NoveltyStatus`, `EvidenceQuality`, `CandidateStatus` (`PROMOTED`/`REJECTED`/`PENDING`), `RepricingStatus` (always `NOT_YET_ASSESSED` in Phase 2).
- **`materiality.py`** — `SOURCE_TYPE_EVIDENCE_TIER` (coarse 3-tier collapse of §9's evidence hierarchy), `evidence_quality_for_source_type()`, `weakest_evidence_quality()`, `MaterialityInputs` (magnitude/direction/persistence/novelty/evidence_quality kept separate, never collapsed), `MaterialityRuleFn` — the "framework measures, caller supplies the threshold" pattern carried forward from Phase 0.5/1.
- **`change_candidate.py`** — `ChangeCandidate` (frozen dataclass, full §20 field set plus `evaluation_as_of` and `excluded_prior_periods`), `ExcludedPriorPeriod`, `ChangeCandidateRepository`/`InMemoryChangeCandidateRepository` (point-in-time-aware `for_company_as_of()`).
- **`rejection_memory.py`** — `RejectionRecord` (§63: company, candidate, reason, evidence, date, what_would_reopen_it, plus `evaluation_as_of`), `RejectionMemoryRepository`/`InMemoryRejectionMemoryRepository` (`has_prior_rejection()` is point-in-time-aware).
- **`errors.py`** — `MaterialityRuleContractError`, raised when a caller-supplied `MaterialityRuleFn` returns anything other than a `MaterialityStatus` member.
- **`discovery_engine.py`** — `ChangeDiscoveryEngine.evaluate()`: single (company, security, metric) evaluation. Pipeline: data-health gate → FACT-only history retrieval via `research_as_of` → current-period conflict check → current-period internal definition-consistency check → comparable-baseline scan that stops at (and names) the first unusable prior period rather than skipping past it → magnitude/direction/persistence/point-in-time-aware, settled-outcomes-only novelty computation *(round 4)* → evidence-quality resolution → caller-supplied materiality rule (return value validated) → promote/reject/pend + rejection-memory write (only for genuine negatives — `PENDING` candidates remain fully queryable and are never recorded as rejected, *documented as a closed decision, round 4*). `AmbiguousRevisionError` is never caught — it propagates.
- **`__init__.py`** — public API surface.

### Round 2 corrections

1. **Unresolved outcomes were being recorded as rejections** → fixed via `CandidateStatus.PENDING`; only `NOT_MATERIAL` writes a `RejectionRecord`.
2. **Evidence identity depended on insertion order, and corroborating evidence was silently dropped** → fixed via `_sorted_by_observation_id()` (a deterministic, non-quality-based tie-break) and `_source_ids()` (every corroborating source, sorted, never truncated).
3. **A materiality rule's return value was never validated** → fixed via `MaterialityRuleContractError`, raised before anything is stored.

### Round 3 corrections

1. **Novelty (and rejection-memory) leaked future evaluation history** → fixed via `ChangeCandidate.evaluation_as_of` / `RejectionRecord.evaluation_as_of`, `ChangeCandidateRepository.for_company_as_of()`, and a required `as_of` parameter on `has_prior_rejection()` — all filtered strictly by `evaluation_as_of < as_of`.
2. **Observation-ID ordering could select the operative metric definition** → fixed via `_group_definition()`, which requires every member of a corroborating group to agree on the resolved definition before the group is trusted at all; also fixed a latent bug where two periods that both lacked a registered definition were wrongly treated as "mismatched" instead of "unknown" (definition comparison is now three-way: `MATCH`/`MISMATCH`/`UNKNOWN`).
3. **A conflicting/unusable prior period was silently skipped in favor of an older one** → fixed via `ExcludedPriorPeriod` + `ChangeCandidate.excluded_prior_periods`; the baseline scan now stops at (and names) the first unusable period instead of skipping past it, and blocks the whole comparison (`PENDING`) if that happens before any usable period is found.

### Round 4 decisions (this update)

Round 3's checkpoint left three items explicitly open. All three are now closed:

1. **(Was open item 7) `PENDING` was counted the same as `PROMOTED`/`REJECTED` for novelty.** `_compute_novelty()` treated *any* prior candidate for the same company/metric/family as `RECURRING`, including one that was never actually assessed (`PENDING`). A run of inconclusive evaluations could accumulate into a false "we've already looked at this."
   - **Decision and fix:** `PENDING` is not a settled outcome and must not count toward recurrence. `_compute_novelty()` now filters `for_company_as_of()` results to `status is not CandidateStatus.PENDING` before checking for a prior match; the `has_prior_rejection()` check is unaffected (rejection memory already only ever contains genuine `REJECTED` negatives). `PROMOTED` and `REJECTED` continue to make a later evaluation `RECURRING`, unchanged from round 3. Documented in `discovery_engine.py`'s module docstring as a closed methodology decision, not an open question.
2. **(Was open item 8) No re-evaluation/orchestration mechanism exists for `PENDING` candidates.** Building one (deciding *when* and *whether* to automatically retry a blocked evaluation) is genuinely out of Phase 2's scope — it is a research-prioritization concern.
   - **Decision (no code built, by design):** explicitly deferred to a future research-queue/prioritization phase (docs/ENGINE_SPEC.md §30-31, Phase 7), documented in `discovery_engine.py`'s module docstring. What Phase 2 guarantees today, verified by test, is that the future phase will have what it needs with no additional plumbing: every `PENDING` candidate is stored identically to a `PROMOTED`/`REJECTED` one and is queryable via `get()` / `for_company()` / `for_company_as_of()`, and is never written to rejection memory (so nothing about it discourages a future retry).
3. **(Was open item 9) Does `ComparabilityStatus` + `ExcludedPriorPeriod.reason` sufficiently distinguish `DEFINITION_UNKNOWN` from `DEFINITION_MISMATCH`?** Re-examined directly (see `test_definition_reason_sufficiency.py`'s module docstring for the full analysis).
   - **Decision: yes, already sufficient — no new field added.** `_definition_compatibility()`'s three-way result already maps to two *different* top-level values (`DEFINITION_UNKNOWN → ComparabilityStatus.UNKNOWN`; `DEFINITION_MISMATCH → ComparabilityStatus.NOT_COMPARABLE`), mirroring §3.3's own distinction between a legitimate "we don't know" and a legitimate "we know, and it differs." `ExcludedPriorPeriod.reason` additionally preserves the exact cause plus the observation IDs involved — finer detail than the top-level enum needs to carry, following the same "coarse status + fine-grained finding list" pattern Phase 1 used for `DataHealthRun.status` vs. `DataHealthFinding.condition`. The round-3 checkpoint's framing of this as unresolved overstated the gap: the *only* real collapse is `DEFINITION_UNKNOWN` and `INCONSISTENT_DEFINITION_WITHIN_PERIOD` both mapping to `ComparabilityStatus.UNKNOWN` — a different pair than the one asked about here, and a reasonable one to leave collapsed (both are legitimately "we don't know," for different structural reasons; see Known Limitations).

## 2. Tests and results

36 tests in `tests/change_discovery/` (13 round 1, 8 round 2, 10 round 3, 5 new for round 4), plus the full pre-existing suite, all green:

```
Ran 192 tests in 0.049s — OK
```

(156 pre-existing Phase 0.5 + Phase 1 tests untouched and passing, + 36 Phase 2 tests.)

No existing test's expectations changed this round — round 4 is additive only (a novelty-computation behavior change plus new tests confirming it; no prior test asserted the old, now-corrected behavior).

New test files (round 4): `test_pending_novelty_and_queryability.py`, `test_definition_reason_sufficiency.py`.

## 3. Acceptance-test mapping

| Required scenario | Test |
|---|---|
| True material change | `test_material_change.TrueMaterialChangeTests` |
| No change (genuine negative → REJECTED) | `test_material_change.NoChangeTests` |
| Insufficient history (→ PENDING) | `test_insufficient_and_health.InsufficientHistoryTests` |
| Definition change → `NOT_COMPARABLE` (→ PENDING) | `test_comparability.DefinitionChangeComparabilityTests` |
| Missing data → explicit unhealthy/unknown (→ PENDING) | `test_insufficient_and_health.DataHealthGateTests` |
| Future info excluded from baseline | `test_baseline_point_in_time_isolation.FutureInformationExclusionTests` |
| Insertion-order independence (values) | `test_material_change.InsertionOrderIndependenceTests` |
| Insertion-order independence (evidence identity, source lists, comparability, materiality) | `test_corroborating_evidence_determinism.InsertionOrderIndependenceOfEvidenceIdentityTests` |
| Corroborating evidence fully preserved, not just the first source | `test_corroborating_evidence_determinism.CorroboratingEvidencePreservationTests` |
| Preserved negative evidence | `test_material_change.NoChangeTests`, `test_pending_outcomes.OnlyGenuineNegativeDeterminationsAreRejectedTests` |
| Rejection-memory behavior (only genuine negatives) | `test_rejection_memory.RejectionMemoryTests`, `test_pending_outcomes.OnlyGenuineNegativeDeterminationsAreRejectedTests` |
| Unresolved outcomes are PENDING, never a fabricated rejection | `test_pending_outcomes.NoMaterialityRuleSuppliedTests` |
| Materiality-rule contract validation | `test_materiality_rule_contract.MaterialityRuleReturnValueValidationTests` |
| Novelty/rejection-memory are point-in-time correct; later evaluations cannot change an earlier result | `test_novelty_point_in_time.NoveltyDoesNotLeakFromLaterEvaluationsTests`, `test_novelty_point_in_time.RejectionMemoryDoesNotLeakFromLaterEvaluationsTests` |
| Semantic (metric-definition) compatibility validated across every contributing claim, not selected by ID; renamed IDs / reversed insertion order do not change the outcome | `test_definition_consistency_across_claims.CurrentPeriodStraddlingADefinitionChangeTests`, `test_definition_consistency_across_claims.BaselinePeriodStraddlingADefinitionChangeTests` |
| Conflicting prior periods surfaced explicitly (observation IDs + reason); no silent substitution of an older baseline | `test_excluded_prior_periods.NearestPeriodConflictBlocksTheWholeComparisonTests`, `test_excluded_prior_periods.ADeeperConflictDoesNotBlockAValidNearComparisonTests` |
| Repeated PENDING evaluations stay NOVEL; a later PROMOTED/REJECTED still makes a subsequent evaluation RECURRING *(round 4)* | `test_pending_novelty_and_queryability.RepeatedPendingEvaluationsStayNovelTests`, `test_pending_novelty_and_queryability.LaterEvidenceSettlingAnEvaluationTests` |
| PENDING candidates remain queryable and never enter rejection memory *(round 4)* | `test_pending_novelty_and_queryability.PendingCandidatesRemainQueryableAndNeverRejectedTests` |
| `DEFINITION_UNKNOWN` vs. `DEFINITION_MISMATCH` sufficiency *(round 4)* | `test_definition_reason_sufficiency.DefinitionUnknownVsMismatchAreDistinguishableTests` |
| *(bonus)* Conflicting evidence | `test_comparability.ConflictingEvidenceTests` |
| *(bonus)* `AmbiguousRevisionError` propagation | `test_ambiguous_revision_propagation` |

## 4. Design/methodology decisions

All decisions this phase has surfaced are now closed — either fixed in code, or explicitly and deliberately deferred with a documented rationale. None was silently resolved.

**Closed this round:**
1. ~~`PENDING` counted toward novelty/recurrence~~ — resolved: only `PROMOTED`/`REJECTED` count (round 4, fix 1 above).
2. ~~No re-evaluation mechanism for `PENDING` candidates~~ — resolved as a deliberate deferral to the research-queue/prioritization phase, with queryability guaranteed and tested (round 4, fix 2 above).
3. ~~`DEFINITION_UNKNOWN` vs. `DEFINITION_MISMATCH` distinguishability~~ — resolved: reviewed and confirmed already sufficient via existing `ComparabilityStatus` + `ExcludedPriorPeriod.reason`; no new field added (round 4, fix 3 above).

**Closed in earlier rounds:**
4. ~~`NEEDS_RESEARCH` collapsed into `CandidateStatus.REJECTED`~~ — resolved round 2 via `CandidateStatus.PENDING`.
5. ~~Conflicting prior periods silently skipped, substituting an older baseline~~ — resolved round 3 via `excluded_prior_periods` + stop-at-first-exclusion scanning.

**Still deliberately deferred (documented scope boundaries, not defects):**
6. **Definition-comparability check** compares only `(name, unit, description)`. There is no explicit "definition version" field in Phase 1's `MetricDefinition`, so this is a content-equality proxy, not a first-class methodology-version check.
7. **FACT-only baselining.** `DERIVED` observations are excluded from Change Discovery entirely — a deliberate simplification, not a resolved position on whether derived metrics should ever feed change detection.
8. **Numeric-only metric signals.** Non-numeric `reported_value`s produce `NOT_COMPARABLE`; there is no defined magnitude/direction semantics for categorical or textual signals.
9. **`FINANCIAL_TRANSMISSION`** (one of §21's five materiality dimensions) is not assessed anywhere in this phase — it requires valuation/reverse-expectations modeling, explicitly out of scope.
10. **The baseline scan stops at the *first* exclusion only.** If there were multiple independent problems further back in a company's history, only the one that actually stopped the scan is ever inspected or reported. Widening this to a full multi-gap history report was judged out of scope for the smallest-coherent-fix bar this phase operates under.

## 5. Known limitations

- Single (company, security, metric) evaluation only — no batch/multi-company scanner (deliberately deferred; `evaluate()` is the smallest coherent unit).
- `change_family` is caller-supplied, never inferred from `metric_id`.
- `EvidenceQuality` mapping is a coarse 3-tier collapse of §9's 8-tier hierarchy.
- `repricing_status` is always `NOT_YET_ASSESSED` — repricing (§22) is untouched, reserved for Phase 3.
- The deterministic representative for `current_state`/`prior_state` among corroborating (agreeing, definition-consistent) observations is chosen by `observation_id` ordering — a structural tie-break, not a source-quality judgment — but it is still an arbitrary choice among otherwise-equal claims for the one schema field that must hold a single `MetricObservation`. `historical_baselines` and the source-id fields carry the full corroborating set, so no evidence is lost.
- The baseline scan's "stop at the first exclusion" rule is deliberately conservative: it can leave `persistence_hypothesis` at `UNKNOWN` in cases where a methodologically bolder engine might have found a valid 2nd data point further back. This phase does not attempt that judgment call (see design-decision item 10 above).
- Novelty and rejection-memory point-in-time correctness is enforced with a **strict** `evaluation_as_of < as_of` comparison. Two evaluations sharing the exact same `as_of` are not ordered relative to each other; whichever is computed first in wall-clock time will not see the other. Judged an acceptable, documented edge case, since the reported defect was specifically about *chronologically distinct* `as_of` values leaking across run order.
- `ComparabilityStatus.UNKNOWN` is shared by two structurally different causes — `DEFINITION_UNKNOWN` (no definition registered on one or both sides) and `INCONSISTENT_DEFINITION_WITHIN_PERIOD` (a period's own corroborating claims disagree on the definition) — distinguishable only via `excluded_prior_periods.reason`, not at the top level. This is a narrower, deliberately-accepted collapse than the one originally flagged (which conflated `DEFINITION_UNKNOWN` with `DEFINITION_MISMATCH` — those are NOT collapsed; see design-decision item 3).

## 6. Deviations from ENGINE_SPEC.md

None identified — no requirement was reinterpreted, simplified, or dropped without being flagged in section 4 above.

## Recommendation for next phase

Phase 1 (156 tests) remains untouched and frozen; all Phase 2 changes across all four rounds are additive/corrective only, scoped to `src/investment_engine/change_discovery/` and its tests. Every methodology/design question raised across rounds 2-4 is now closed (fixed or deliberately, visibly deferred) — there are no remaining silent gaps known to this implementation. The items in section 4's "still deliberately deferred" list (6-10) and section 5's limitations are genuine scope boundaries the user should explicitly accept (or push back on) before Phase 3 (Repricing, §22) begins, since Phase 3 will likely build directly on `ChangeCandidate` and may inherit these boundaries.

**Not beginning Phase 3** — stopping here for review, per instructions.
