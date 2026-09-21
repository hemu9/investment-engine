# METHOD CHANGE RFC — Validated-Asymmetry Classification Decision Procedure (Revision 7, approved — classifier implemented)

**Status:** APPROVED for implementation as of this revision. The deterministic classifier described here (`classify_validated_asymmetry`, `ValidatedAsymmetryAssessment`, `InMemoryValidatedAsymmetryAssessmentRepository`) is now implemented as production code, per the decisions closing this RFC. Does not modify `docs/ENGINE_SPEC.md`. Does not build the Phase 9 `Thesis` object or any dimension-selection logic — see §3.5.
**Methodology version:** an addition under `methodology_v2.2` (§35.3).
**Revision history:** Revisions 1–4 designed the decision procedure's structure (epistemic-gates-outward, per-class evidentiary bars) and the survival/confirmation horizon-alignment mechanism (`CatalystAlignmentState`). Revision 5 resolved validation-dimension relevance (`RequiredValidationDimensions`, §3.5) without requiring Phase 9. Revision 6 implemented `PayoffAssessment` (§5) and `ConfirmabilityState`'s resolution function (§6), corrected §4/§11's refusal-condition wording, and documented (without resolving) two gaps: `OmittedRiskReview`'s missing resolution-tracking field (§14) and the self-funding/`CatalystAlignmentState` conflation (§15). **Revision 7 (this revision, final) closes both gaps and implements the classifier itself:**

1. `required_validation_dimensions` remains an explicit, caller-supplied classifier input (§3.5, unchanged in substance) — confirmed once more that Phase 8 does not and should not derive it. Its eventual canonical producer is Phase 9's `Thesis` object; until Phase 9 exists, this is an **integration dependency** (who calls the classifier with what input), never an **implementation blocker** (whether the classifier itself can be built and tested) — the distinction this revision draws precisely, so the two are never again conflated.
2. The claim that BASE is the canonical payoff reference point is withdrawn from `PayoffAssessment` (§5) with no replacement reference-point methodology introduced — ENGINE_SPEC.md never established this, and the enforced requirement (grounding in all three branches' real `valuation_range`s) is unaffected.
3. `OmittedRiskReview` gains a real, implemented `resolution_status: OmittedRiskResolutionStatus` field (`NOT_ASSESSED`/`RESOLVED`/`UNRESOLVED`) and a reusable `has_unresolved_applicable_omitted_risk()` gate (§14) — only affirmative `RESOLVED` lifts the `VALIDATED_ASYMMETRY` ceiling cap.
4. `resolve_confirmability`'s point-in-time semantics were audited and found insufficient — filtering on `as_of_time` alone let a backfilled record (an earlier `as_of_time`, but a later `recorded_at`) retroactively confirm a historical classification the engine could not actually have known about at that time. Fixed to require both dimensions (§6).
5. The classifier (`classify_validated_asymmetry`/`ValidatedAsymmetryAssessment`) is implemented, combining every already-implemented Phase 8 input (`PayoffAssessment`, `ScenarioCompletenessAssessment`'s omitted-risk gate, dimension-specific `ValidationState`, `MispricingState`, `ConfirmabilityState`, `CatalystAlignmentState`/self-funding) into the five §35.3 classes plus an explicit, named refusal outcome, exactly as designed across Revisions 1–6, without deviation.

**Scope:** the deterministic decision procedure that maps survival, external-validation, mispricing, payoff-asymmetry, confirmability, and catalyst-alignment evidence onto exactly one of §35.3's five `ValidatedAsymmetryClass` outcomes, or onto an explicit refusal to classify at all. Does not compute expected value. Does not change §35.1/§35.2's own qualitative requirements. Does not determine which validation dimension(s) a thesis depends on (§3.5) and does not build the Phase 9 `Thesis` object.

---

## Problem

§35.3 states five output classes and several hard prohibitions but no decision procedure; a naively "total" decision procedure risks manufacturing classifications the evidence doesn't support. This revision's remaining work, beyond Revision 6, was to (a) close the two documented gaps rather than leave the classifier resting on an unstated assumption, (b) verify a real point-in-time correctness question rather than assume the existing `resolve_confirmability` implementation was already sound, and (c) actually build the classifier now that every input it needs is implemented.

## Evidence / rationale

Re-confirmed against `docs/ENGINE_SPEC.md` §35–39: no section assigns Phase 8 the job of deciding which validation dimension a specific thesis's claim depends on, and no section designates BASE as a payoff reference point. Both remain, respectively, an explicit caller input and a withdrawn, unreplaced claim.

The confirmability PIT question was verified directly against `Forecast`/`ExpectedEvent`'s own schemas (`forecasts/ledger.py`, `forecasts/calendar.py`): both carry the full four-field timing envelope (`as_of_time`, `detected_at`, `ingested_at`, `recorded_at`), the same envelope every other Phase 1–8 entity carries. `as_of_time` answers "what point in time does this record purport to describe" (mirrors `publicly_available_at`'s role elsewhere); `recorded_at` answers "when did this engine actually store this record." A record can legitimately have an early `as_of_time` and a late `recorded_at` (a backfill); filtering on `as_of_time` alone therefore cannot prevent a record backfilled AFTER a historical cutoff from supplying confirmability to a classification made AS OF that earlier cutoff — the engine did not actually possess the record at that time. Both dimensions are therefore required.

---

## Proposed change

### 1. The epistemic-gates-outward principle (governs everything below) — unchanged

For every classification attempt, first determine which of the five classes' **own asserted facts** are actually established by the evidence on hand — not which rule fires first in a list. A class may be emitted only when *every* fact its own definition asserts is established. If no class's full set of asserted facts is established, **no record is constructed** — never a forced weakest-class default, never a sixth "UNKNOWN" class. A class-specific evidentiary bar, not a single global gate: `BROKEN_OR_UNDERMINED` needs only survival; `VALIDATED_ASYMMETRY` needs everything.

### 2. Semantic assertions made by each of the five canonical classes — final

| Class | Facts it asserts (§35.3's own words) | Required evidence (final) |
|---|---|---|
| `BROKEN_OR_UNDERMINED` | "Survival, accounting, governance or thesis-integrity problems overwhelm the apparent upside." | `SurvivalState = FAIL`. **Nothing else** — no `ScenarioSet`, `PayoffAssessment`, `ValidationState` (any dimension), `MispricingState`, `ConfirmabilityState`, or `CatalystAlignmentState` is required or referenced. |
| `EMERGING_VALIDATION` | "Credible validation is appearing but remains incomplete... concentrated in one validator, or too early." | `SurvivalState` known, `≠ FAIL`. `PayoffAssessment.state = FAVORABLE_ASYMMETRY` (grounded, §5). A well-formed `RequiredValidationDimensions` (§3.5) whose **every** member's `ValidationState ∈ {MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE}` — but the full `VALIDATED_ASYMMETRY` conjunction (below) does not also hold. Makes **no claim** about mispricing or confirmability/catalyst-alignment. |
| `UNVALIDATED_OPTIONALITY` | "Large theoretical upside exists, but independent real-world validation is insufficient." | `SurvivalState` known, `≠ FAIL`. `PayoffAssessment.state = FAVORABLE_ASYMMETRY`. Every member of `RequiredValidationDimensions` has `ValidationState ∈ {WEAK, ASSESSED_ZERO_RELATIONSHIPS}`, and **not every member is exactly `ASSESSED_ZERO_RELATIONSHIPS`** (that stronger, more specific claim belongs to `LOTTERY_NARRATIVE`, checked first). No mispricing/confirmability/catalyst claim. |
| `LOTTERY_NARRATIVE` | "Driven mainly by TAM, story... without adequate evidence that the probability distribution has improved." | `SurvivalState` known, `≠ FAIL`. `PayoffAssessment.state = FAVORABLE_ASYMMETRY`. **Every** member of `RequiredValidationDimensions` has `ValidationState = ASSESSED_ZERO_RELATIONSHIPS` exactly. No mispricing/confirmability/catalyst claim. |
| `VALIDATED_ASYMMETRY` | "Survival acceptable; independent evidence materially supports the thesis; upside remains meaningfully asymmetric; price/expectations still appear to understate the evidence." | `SurvivalState = PASS` exactly. `PayoffAssessment.state = FAVORABLE_ASYMMETRY` **and** no unresolved applicable omitted risk (§7/§14 gate). **Every** member of `RequiredValidationDimensions` has `ValidationState = MEANINGFUL_MULTI_SOURCE` exactly. `MispricingState = APPEARS_MISPRICED` exactly. `ConfirmabilityState = CONFIRMATION_PATH_RECORDED`. `CatalystAlignmentState = GROUNDED_CONSISTENT`, **or** `NOT_ESTABLISHED` when `is_self_funding is True` (§15's self-funding subcondition) — never a substitute for `SurvivalState`, which remains independently mandatory. |

Every rule in §4's decision procedure, and every branch of `classify_validated_asymmetry`, is a direct transcription of one row above.

### 3. Classifier input model — final, all fields implemented

| Input | Values | Status |
|---|---|---|
| `SurvivalState` | `PASS, WATCH, FAIL, UNKNOWN` | Read directly from `SurvivalAssessment.survival_status`. |
| `is_self_funding` | `Optional[bool]` | Read directly from `SurvivalAssessment.is_self_funding`. Used only in the §15 self-funding subcondition — never a substitute for `SurvivalState`. |
| `ValidationState` (per dimension) | `NOT_ASSESSED, ASSESSED_ZERO_RELATIONSHIPS, WEAK, MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE` | `research.validation.resolve_validation_profile()`. |
| `RequiredValidationDimensions` | non-empty subset of `{COMMERCIAL_DEMAND, TECHNICAL_PRODUCT, REGULATORY_CERTIFICATION}` (never `FINANCING_CAPITAL`) + a non-empty `rationale: str` | **Always caller-supplied** (§3.5). `classify_validated_asymmetry` accepts it as a plain argument; `ValidatedAsymmetryAssessment` stores it verbatim. Malformed (empty, or containing `FINANCING_CAPITAL`) is a REFUSAL (`MALFORMED_REQUIRED_VALIDATION_DIMENSIONS`), not an exception — an attempted classification with malformed input is itself meaningful audit history. |
| `MispricingState` | `APPEARS_MISPRICED, APPEARS_PRICED_IN, UNDERIDENTIFIED, NOT_ASSESSED` | `forecasts.mispricing.resolve_mispricing_state()`. |
| `PayoffAssessment` | `{state, scenario_set_id, compared_branch_valuation_ranges, scenario_completeness_assessment_id, rationale}` | `underwriting.payoff.PayoffAssessment`/`InMemoryPayoffAssessmentRepository`. |
| `omitted_risk_cap_applies` | `bool` | `underwriting.completeness.has_unresolved_applicable_omitted_risk()`, evaluated over the `ScenarioCompletenessAssessment` cited by `PayoffAssessment`. |
| `ConfirmabilityState` | `NO_CONFIRMATION_PATH_RECORDED, CONFIRMATION_PATH_RECORDED` | `forecasts.confirmability.resolve_confirmability()` — PIT rule per §6. |
| `CatalystAlignmentState` | `NOT_ESTABLISHED, REFERENCE_UNRESOLVED, GROUNDED_CONSISTENT, GROUNDED_INCONSISTENT, GROUNDED_INDETERMINATE` | `forecasts.catalyst_alignment.resolve_catalyst_alignment()`. |

Every input above is now implemented as real, tested code. `classify_validated_asymmetry()` (`forecasts/validated_asymmetry.py`) is a pure function over exactly these values (plus `omitted_risk_cap_applies`); `ValidatedAsymmetryAssessment` is the persisted record referencing every upstream object by id and storing the full resolved-state snapshot.

### 3.5. Validation-dimension relevance — resolution unchanged; producer identified as an integration dependency, not a blocker

Confirmed again (§ Evidence/rationale) that neither `CausalAnalysis` nor `ScenarioSet`/`ScenarioBranch` carries a structured field naming a `ValidationDimension` — not derivable within Phase 8. The resolution from Revision 5 stands unchanged: an explicit, caller-asserted `required_validation_dimensions: frozenset[ValidationDimension]` (excluding `FINANCING_CAPITAL`) + `validation_dimension_rationale: str`, accepted directly by the classifier, never inferred, never defaulted, never requiring the Phase 9 `Thesis` object to exist.

**This revision draws one further, previously-blurred distinction explicitly.** Two different questions were at risk of being conflated:

1. **Can the deterministic classifier be implemented and tested without Phase 9?** Yes — unconditionally. `classify_validated_asymmetry` accepts `required_validation_dimensions` as a plain argument; nothing about building, testing, or running it requires any Phase 9 object to exist. This revision proves it: the classifier is implemented, and every one of its branches (including multi-dimension cases) is exercised by a decision table of real function calls supplying the dimensions directly.
2. **Who, in real end-to-end use, decides what value to pass?** Unresolved by design, and out of Phase 8's scope: Phase 9's `Thesis` object is expected to be the canonical producer once it exists, most plausibly alongside its own `causal_chain`. Until then, a human analyst or an equivalent upstream process must supply it directly, exactly as they must today for `PayoffAssessment.rationale` or `ScenarioCompletenessAssessment`'s reviews.

Question 1 is an **implementation** question, fully resolved and closed by this revision. Question 2 is an **integration** question — which system, human or Phase 9, calls the classifier with what value — and remains open, but it was never a reason to delay building or testing the classifier itself; treating it as one in earlier framing was the error this revision corrects. A future caller lacking a real producer must not silently default or infer a value — the classifier's `MALFORMED_REQUIRED_VALIDATION_DIMENSIONS` refusal (empty set) is the honest response to "no value was actually supplied," never a placeholder value invented to keep the pipeline moving.

**Combination rule, unchanged:** conjunctive (AND) across every required dimension, never a weighted or numeric combination; a genuinely mixed evidentiary picture (some required dimensions in the weak/zero band, others in the meaningful band) refuses (`MIXED_VALIDATION_BAND`) rather than forcing a class — see §4/§11/§12.

### 4. Classification-construction gates — implemented decision procedure

Implemented verbatim in `classify_validated_asymmetry()` (`forecasts/validated_asymmetry.py`):

```
1. Attempt BROKEN_OR_UNDERMINED's proof (needs only SurvivalState).
   - SurvivalState = FAIL                                      -> BROKEN_OR_UNDERMINED. STOP.
   - SurvivalState = UNKNOWN                                    -> REFUSE (SURVIVAL_UNKNOWN). STOP.
   - SurvivalState ∈ {PASS, WATCH}                              -> continue.

2. Attempt to establish PayoffAssessment (needs ScenarioSet + valuation_range on
   all three branches + a ScenarioCompletenessAssessment on file, §5/§7).
   - No PayoffAssessment, or PayoffAssessment.state = INDETERMINATE
                                                                 -> REFUSE (PAYOFF_INDETERMINATE_OR_MISSING). STOP.
   - PayoffAssessment.state = SYMMETRIC_OR_UNFAVORABLE          -> REFUSE (PAYOFF_UNFAVORABLE). STOP.
   - PayoffAssessment.state = FAVORABLE_ASYMMETRY               -> continue.
   [An unresolved, applicable OmittedRiskReview on the ScenarioCompletenessAssessment
   (§14: applicable=True and resolution_status != RESOLVED) does not block this step --
   it only caps step 4's top bucket, same treatment as SurvivalState = WATCH.]

3. Validate RequiredValidationDimensions is well-formed (§3.5).
   - Missing, empty, or contains FINANCING_CAPITAL              -> REFUSE
                                                                    (MALFORMED_REQUIRED_VALIDATION_DIMENSIONS). STOP.
   - A valid non-empty subset of {COMMERCIAL_DEMAND,
     TECHNICAL_PRODUCT, REGULATORY_CERTIFICATION}                -> continue.

4. Resolve ValidationState for every required dimension (resolve_validation_profile).
   - Any required dimension = NOT_ASSESSED                      -> REFUSE
                                                                    (REQUIRED_DIMENSION_NOT_ASSESSED). STOP.
   - EVERY required dimension = ASSESSED_ZERO_RELATIONSHIPS      -> LOTTERY_NARRATIVE. STOP.
   - EVERY required dimension ∈ {WEAK, ASSESSED_ZERO_RELATIONSHIPS}
     (and not all exactly ASSESSED_ZERO_RELATIONSHIPS, per above) -> UNVALIDATED_OPTIONALITY. STOP.
   - EVERY required dimension ∈ {MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE}:
       catalyst_ok := CatalystAlignmentState = GROUNDED_CONSISTENT
                       OR (CatalystAlignmentState = NOT_ESTABLISHED AND is_self_funding is True)   [§15]
       IF SurvivalState = PASS
          AND EVERY required dimension = MEANINGFUL_MULTI_SOURCE
          AND no unresolved applicable OmittedRiskReview (§14 gate)
          AND MispricingState = APPEARS_MISPRICED
          AND ConfirmabilityState = CONFIRMATION_PATH_RECORDED
          AND catalyst_ok
       THEN VALIDATED_ASYMMETRY. STOP.
       ELSE EMERGING_VALIDATION. STOP.
   - Otherwise (required dimensions mix the weak/zero group
     {ASSESSED_ZERO_RELATIONSHIPS, WEAK} -- itself a single valid band,
     satisfying UNVALIDATED_OPTIONALITY or LOTTERY_NARRATIVE above --
     with the meaningful group {MEANINGFUL_SINGLE_SOURCE,
     MEANINGFUL_MULTI_SOURCE})                                   -> REFUSE
                                                                      (MIXED_VALIDATION_BAND). STOP.
     (Note this is NOT triggered merely by required dimensions disagreeing
     WITHIN the weak/zero group, e.g. one ASSESSED_ZERO_RELATIONSHIPS and
     another WEAK -- that case is UNVALIDATED_OPTIONALITY, above.)
```

`ClassificationRefusalReason` is a closed enum naming every one of the five refusal exits above — a refusal is always an explicit, named `ValidatedAsymmetryOutcome`, never a bare `None`. Because every step either STOPs with a class, STOPs with a named refusal, or continues (narrowing the remaining space disjointly), this is total and mutually exclusive by construction; §11 gives the exhaustive table restatement, §12 the worked examples.

### 5. `PayoffAssessment` model — implemented; BASE-as-reference claim withdrawn

- **No canonical reference point.** ENGINE_SPEC.md §35/§36 establishes none, and this RFC's earlier assertion that "BASE is the fixed reference point" is withdrawn (audit finding). No replacement reference-point methodology is introduced. `underwriting/payoff.py`'s docstring and code never special-case any one `ScenarioLabel` — the enforced requirement is symmetric across all three branches.
- **Probabilities are not sufficient** (payoff asymmetry is about outcome *shape*, not likelihood). **Magnitude is required on all three branches**, and must be `valuation_range` (economic value) — never `revenue_range`/other operating metrics. **No numeric asymmetry threshold** — a qualitative, cited judgment, exercised through `rationale`.
- **Requires** (enforced by `InMemoryPayoffAssessmentRepository.add()`, not caller discipline): all three branches' `valuation_range` populated in the real, referenced `ScenarioSet`; a cited `scenario_completeness_assessment_id` that resolves to a real `ScenarioCompletenessAssessment` whose own `scenario_set_id` matches. Missing either is REJECTED outright (`ValueError`) for a determinate `state` — never silently downgraded to `INDETERMINATE`. `state = INDETERMINATE_INSUFFICIENT_EVIDENCE` remains always legitimate to assert, even when prerequisites are met (a reviewer may always honestly decline to judge).
- **Branch citations are resolved and cross-checked by `ScenarioLabel`** (the one identifier `ScenarioSet` structurally guarantees unique), never trusted via a bare `scenario_branch_id` string, which is not guaranteed unique across, or even within, a scenario set.

Implemented: `underwriting/payoff.py` — `PayoffState`, `BranchValuationCitation`, `PayoffAssessment`, `InMemoryPayoffAssessmentRepository`.

### 6. `ConfirmabilityState` model — implemented; PIT semantics corrected

`ConfirmabilityState ∈ {NO_CONFIRMATION_PATH_RECORDED, CONFIRMATION_PATH_RECORDED}` — does *any* `Forecast`/`ExpectedEvent` reference the same `scenario_set_id`. Proves only *asserted* relevance (a real object was named, by id), never *verified* semantic relevance, successful resolution, or survival through the catalyst. No thesis-level horizon, no arbitrary date threshold. Distinct from, and in addition to, `CatalystAlignmentState` (§8), which checks a different, more specific fact.

**PIT rule, corrected this revision.** `Forecast`/`ExpectedEvent` both carry the full four-field timing envelope (`as_of_time`, `detected_at`, `ingested_at`, `recorded_at`). A candidate record qualifies for a classification made as of a cutoff `as_of` only when **both**:

```
record.as_of_time <= as_of      (what point in time the record purports to describe)
record.recorded_at <= as_of     (when this engine actually stored the record)
```

Filtering on `as_of_time` alone (the earlier implementation) was audited and found insufficient: a record can legitimately be backfilled (an early `as_of_time`, a late `recorded_at`), and such a record would otherwise retroactively confirm a classification made as of a cutoff the engine could not actually have known about at that time — a genuine look-ahead leak, not a theoretical one. Both dimensions are now enforced; regression tests cover the exact backfill scenario (an early `as_of_time`, a `recorded_at` after the cutoff) for both `Forecast` and `ExpectedEvent`.

Implemented: `forecasts/confirmability.py` — `ConfirmabilityState`, `ConfirmabilityResolution`, `resolve_confirmability()`. Reads exclusively through each repository's own public `for_scenario_set()` method (added to both `ForecastRepository` and `ExpectationCalendarRepository`).

### 7. `ScenarioCompletenessAssessment` treatment — unchanged, now mechanically evaluable (§14)

An epistemic gate on `PayoffAssessment`, not a positive score. No completeness review on file ⇒ `PayoffAssessment` cannot exceed `INDETERMINATE` (enforced structurally: a determinate `PayoffAssessment` cannot exist without one, §5). An unresolved, applicable `OmittedRiskReview` caps `VALIDATED_ASYMMETRY` without blocking the three lower classes — now precisely defined and mechanically testable via `has_unresolved_applicable_omitted_risk()` (§14).

### 8. Survival / confirmation horizon-alignment (`CatalystAlignmentState`) — implemented; self-funding subcondition added (§15)

Design and implementation unchanged from Revision 4/6 (`forecasts/catalyst_alignment.py`). This revision adds one narrow, additive rule at the **classifier** level (never inside `resolve_catalyst_alignment()` itself, which continues to answer only its own narrow question): `is_self_funding is True` may satisfy the `VALIDATED_ASYMMETRY` catalyst-alignment conjunct **only** when `CatalystAlignmentState = NOT_ESTABLISHED` — never as a substitute for an established `GROUNDED_INCONSISTENT`/`GROUNDED_INDETERMINATE`/`REFERENCE_UNRESOLVED` reading, and never as a substitute for `SurvivalState`, which remains an independent, mandatory conjunct checked separately. See §15 for the full rationale and the test coverage proving both boundaries (self-funding never rescues an established negative reading; self-funding never removes the separate survival requirement).

### 9. External-validation dimension aggregation — implemented

Unchanged from Revision 5/6. `RelationshipCategory`, `CommitmentStrength`, `ValidationDimension`, `supported_dimensions()`, `qualifies()`, `resolve_validation_profile()` all exist in `research/validation.py`, producing four independent per-dimension `ValidationState` values. `FINANCING_CAPITAL` is structurally incapable of exceeding `WEAK`, which is why §3.5 excludes it from `RequiredValidationDimensions` categorically.

### 10. Reverse-DCF sensitivity / `materiality_threshold` — unchanged

`materiality_threshold is not None` is confirmed **not** a reliable indicator that sensitivity analysis was performed. `MispricingState` is now implemented as a real function (`forecasts/mispricing.py`): `NOT_ASSESSED` when no `ExpectationsInterpretation` exists or none of the meaningful/underidentified conditions hold; `UNDERIDENTIFIED` read directly off `IdentifiabilityStatus.UNDERIDENTIFIED` (checked before the meaningful-expectation test, since that test is already `False` for this case but the more specific fact must not be lost); `APPEARS_MISPRICED`/`APPEARS_PRICED_IN` split on `potential_mismatch_note is not None` once `treated_as_meaningful_market_expectation` holds.

### 11. Final decision table

Every row below is reached by exactly one path through §4's implemented decision procedure.

| Step | Condition | Outcome |
|---|---|---|
| 1 | `SurvivalState = UNKNOWN` | REFUSE (`SURVIVAL_UNKNOWN`) |
| 1 | `SurvivalState = FAIL` | `BROKEN_OR_UNDERMINED` |
| 2 | `SurvivalState ∈ {PASS,WATCH}`; no `PayoffAssessment`, or `PayoffAssessment = INDETERMINATE` | REFUSE (`PAYOFF_INDETERMINATE_OR_MISSING`) |
| 2 | ...and `PayoffAssessment = SYMMETRIC_OR_UNFAVORABLE` | REFUSE (`PAYOFF_UNFAVORABLE`) |
| 3 | ...and `PayoffAssessment = FAVORABLE_ASYMMETRY`; `RequiredValidationDimensions` missing/empty/contains `FINANCING_CAPITAL` | REFUSE (`MALFORMED_REQUIRED_VALIDATION_DIMENSIONS`) |
| 4 | ...and `RequiredValidationDimensions` well-formed; any required dimension `= NOT_ASSESSED` | REFUSE (`REQUIRED_DIMENSION_NOT_ASSESSED`) |
| 4 | ...and every required dimension `= ASSESSED_ZERO_RELATIONSHIPS` | `LOTTERY_NARRATIVE` |
| 4 | ...and every required dimension `∈ {WEAK, ASSESSED_ZERO_RELATIONSHIPS}`, not all zero | `UNVALIDATED_OPTIONALITY` |
| 4 | ...and every required dimension `∈ {MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE}`; full `VALIDATED_ASYMMETRY` conjunction (survival exactly `PASS`, every required dimension exactly `MEANINGFUL_MULTI_SOURCE`, completeness ceiling clear, `MispricingState = APPEARS_MISPRICED`, `ConfirmabilityState = CONFIRMATION_PATH_RECORDED`, `CatalystAlignmentState = GROUNDED_CONSISTENT` or (`NOT_ESTABLISHED` and self-funding)) | `VALIDATED_ASYMMETRY` |
| 4 | ...and every required dimension `∈ {MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE}`; conjunction above not fully met | `EMERGING_VALIDATION` |
| 4 | ...and required dimensions mix the weak/zero group `{ASSESSED_ZERO_RELATIONSHIPS, WEAK}` with the meaningful group `{MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE}` | REFUSE (`MIXED_VALIDATION_BAND`) |

### 12. Boundary-case examples

| # | Setup | Result | Why |
|---|---|---|---|
| 1 | `SurvivalState = UNKNOWN` | REFUSE | Blocks entirely — survival itself unassessed |
| 2 | `SurvivalState = FAIL`, nothing else supplied | `BROKEN_OR_UNDERMINED` | Needs nothing else |
| 3 | Favorable payoff, completeness clean, single required dimension `= ASSESSED_ZERO_RELATIONSHIPS`, mispriced, confirmable | `LOTTERY_NARRATIVE` | Exactly zero |
| 4 | Same, two required dimensions, both `ASSESSED_ZERO_RELATIONSHIPS` | `LOTTERY_NARRATIVE` | Every required dimension exactly zero, even with two dimensions required |
| 5 | Two required dimensions; one `ASSESSED_ZERO_RELATIONSHIPS`, one `WEAK` | `UNVALIDATED_OPTIONALITY` | Not every dimension is exactly zero, but both are in the weak/zero band |
| 6 | Two required dimensions; one `MEANINGFUL_MULTI_SOURCE`, one `MEANINGFUL_SINGLE_SOURCE`; all other conjuncts satisfied | `EMERGING_VALIDATION` | Not every dimension is exactly `MEANINGFUL_MULTI_SOURCE` |
| 7 | Same, but the single-source dimension also reaches `MEANINGFUL_MULTI_SOURCE` | `VALIDATED_ASYMMETRY` | Every fact the class asserts is now established |
| 8 | `RequiredValidationDimensions = {COMMERCIAL_DEMAND, FINANCING_CAPITAL}` | REFUSE | Malformed — `FINANCING_CAPITAL` can never be required |
| 9 | `RequiredValidationDimensions` empty | REFUSE | Malformed |
| 10 | Two required dimensions; one `NOT_ASSESSED`, the other `MEANINGFUL_MULTI_SOURCE` | REFUSE | A single unassessed required dimension blocks everything |
| 11 | Two required dimensions; one `ASSESSED_ZERO_RELATIONSHIPS`, the other `MEANINGFUL_MULTI_SOURCE` | REFUSE | Spans the weak/zero and meaningful bands — genuinely mixed |
| 12 | Single required dimension `= MEANINGFUL_MULTI_SOURCE`; survival `WATCH` | `EMERGING_VALIDATION` | `WATCH` caps below `VALIDATED_ASYMMETRY` |
| 13 | Single required dimension `= MEANINGFUL_MULTI_SOURCE`; survival `PASS`; `MispricingState = UNDERIDENTIFIED` | `EMERGING_VALIDATION` | Blocks `VALIDATED_ASYMMETRY`; real validation preserved as fact |
| 14 | Full bar otherwise met; `CatalystAlignmentState = NOT_ESTABLISHED`, `is_self_funding = True` | `VALIDATED_ASYMMETRY` | The self-funding subcondition (§15) substitutes for the missing cash-runway race |
| 15 | Same, but `CatalystAlignmentState = GROUNDED_INCONSISTENT`, `is_self_funding = True` | `EMERGING_VALIDATION` | Self-funding never rescues an ESTABLISHED inconsistent reading — the subcondition applies only to `NOT_ESTABLISHED` |
| 16 | Same, but `SurvivalState = WATCH`, `CatalystAlignmentState = NOT_ESTABLISHED`, `is_self_funding = True` | `EMERGING_VALIDATION` | Self-funding never substitutes for `SurvivalState`, checked independently |
| 17 | Only two of three branches have `valuation_range` | REFUSE (at `PayoffAssessment` construction) | `PayoffAssessment` cannot be built as determinate — never defaulted to unfavorable |

## Alternative explanations / risks

- No numeric expected-value formula anywhere; no weighted composite score for combining multiple required validation dimensions — always a strict conjunction (AND), never averaged.
- Requiring `RequiredValidationDimensions` to be explicitly supplied means the classifier cannot run at all without it — deliberate; the alternative (a hardcoded default or an inferred value) is exactly what this RFC was tasked with avoiding.
- A caller could assert an implausible `required_validation_dimensions` set. Mitigation: the required, non-empty `validation_dimension_rationale` makes this auditable, even though the classifier does not verify the semantic match itself (the same accepted limitation `ConfirmabilityState`/`CatalystAlignmentState` carry for their own references).
- The genuinely-mixed multi-dimension REFUSE branch may prove too conservative once real theses are run through it — an empirical question for Phase 11, not resolved here.
- The self-funding subcondition (§15) is narrow by design; a company's cash-flow sign at `facts_as_of` is a point-in-time fact, not a forward guarantee, and this RFC does not extend the substitution any further than `CatalystAlignmentState = NOT_ESTABLISHED`.

## Historical cases affected

None yet — no `ValidatedAsymmetryAssessment` has been produced outside of tests.

## Expected benefit

Closes every previously-identified design gap (validation-dimension relevance, `PayoffAssessment`/`ConfirmabilityState` implementation, `OmittedRiskReview` resolution tracking, self-funding/`CatalystAlignmentState` conflation, confirmability PIT correctness) and delivers a fully implemented, fully tested deterministic classifier for all five §35.3 classes.

## Potential failure mode

- The genuinely-mixed multi-dimension REFUSE branch, and the malformed-input REFUSE branch, may prove too conservative or too permissive in practice once real theses are run through the classifier — an empirical Phase 11 question.
- If whoever supplies `required_validation_dimensions` in real use does so carelessly or inconsistently across similar theses, comparability across classifications degrades — a process/governance risk, not a defect in the decision procedure.

## Simple baseline comparison

Unchanged: a weighted/multiplied composite is exactly what §35.3 forbids without RFC-supported calibration; the conjunctive, per-dimension gate structure is the simplest structured alternative that preserves the dimension distinctions the taxonomy RFC was written to establish.

## Validation results

Design/implementation verified (this revision); empirical validation no earlier than Phase 11. No empirical results exist.

## Hidden-test result

Not yet run.

### 13. Remaining normative decisions (flagged for reviewer sign-off, not resolved by this RFC)

1. **Who asserts `RequiredValidationDimensions`, and at what point in the workflow** (§3.5) — a human analyst, a schema-constrained LLM role, or Phase 9's `Thesis` once it exists. Not decided; this RFC specifies the contract, not the producer, and confirms this is an integration question, not an implementation blocker.
2. Whether `ScenarioCompletenessAssessment`'s gating role should extend beyond `VALIDATED_ASYMMETRY` to the other three classes.
3. Whether `CatalystAlignmentState = GROUNDED_INCONSISTENT` should have a consequence beyond blocking `VALIDATED_ASYMMETRY`.
4. Whether the genuinely-mixed multi-dimension REFUSE case should eventually have its own named, auditable state, distinct from the other REFUSE reasons, once real classification volume exists to judge how often it occurs — not adopted now.
5. Whether `required_validation_dimensions` should ever be allowed to change between classification attempts for the same underlying thesis over time — not addressed; each classification attempt is independent.
6. Whether the self-funding subcondition (§15) should ever extend to a `GROUNDED_INDETERMINATE` reading (e.g. a self-funding company whose grounded event date falls in the unresolvable rounding band) — deliberately not extended in this revision; the subcondition applies only where the mechanism could not be established at all (`NOT_ESTABLISHED`), never where it WAS established but landed in an ambiguous band.

### 14. `OmittedRiskReview` resolution semantics — implemented

`OmittedRiskResolutionStatus` is a closed, three-value enum: `NOT_ASSESSED`, `RESOLVED`, `UNRESOLVED`. `OmittedRiskReview.resolution_status: Optional[OmittedRiskResolutionStatus]` is required (non-`None`, one of the three) exactly when `applicable=True`, and must be `None` when `applicable=False` (nothing to resolve for a risk judged not applicable).

**Why three values, not two.** An earlier draft of this section proposed only `{RESOLVED, UNRESOLVED}`. Audited and rejected: a two-value closed enum, required whenever `applicable=True`, would force every applicable risk into "confirmed resolved" or "confirmed still outstanding," with no way to express "applicable, and whether it was since mitigated has not been checked" — precisely the UNKNOWN-vs-negative-evidence conflation this methodology has repeatedly guarded against elsewhere (`ValidationState`, `PayoffState`). `NOT_ASSESSED` is a distinct, honest third state, never collapsed into `UNRESOLVED` structurally, even though both currently cap `VALIDATED_ASYMMETRY` identically.

`has_unresolved_applicable_omitted_risk(assessment) -> bool` (`underwriting/completeness.py`) is the exact, reusable mechanical test the §7 ceiling gate needs: `True` iff any review has `applicable=True` and `resolution_status is not RESOLVED` (i.e. `UNRESOLVED` or `NOT_ASSESSED`) — only an affirmative `RESOLVED` lifts the cap; absence of a confirmed resolution is never treated as if it were resolved.

Implemented in `underwriting/completeness.py`; existing call sites across the codebase updated to supply `resolution_status` wherever `applicable=True`.

### 15. Self-funding companies and `CatalystAlignmentState` — implemented

`resolve_catalyst_alignment()` (`forecasts/catalyst_alignment.py`) is **unchanged** — it still returns `NOT_ESTABLISHED` whenever `cash_runway_months is None`, regardless of why, and this revision does not touch its five-value contract. What changed is the **classifier's own treatment** of that specific state:

```
catalyst_ok := CatalystAlignmentState = GROUNDED_CONSISTENT
               OR (CatalystAlignmentState = NOT_ESTABLISHED AND is_self_funding is True)
```

This lives entirely inside `classify_validated_asymmetry` (§4), never inside `resolve_catalyst_alignment()` itself, which keeps answering only its own narrow question ("does the computed runway reach the grounded event"). The substitution is deliberately narrow:

- It applies **only** to `NOT_ESTABLISHED` — never to `GROUNDED_INCONSISTENT`, `GROUNDED_INDETERMINATE`, or `REFERENCE_UNRESOLVED`, all of which represent either an established negative reading or an established reference problem that self-funding says nothing about.
- It requires `is_self_funding is True` **exactly** — not merely `cash_runway_months is None`, which could also mean genuinely unknown. `is_self_funding is None` (unknown) or `is_self_funding is False` (burning cash, but runway uncomputable for some other reason) both leave `NOT_ESTABLISHED` blocking, exactly as before.
- It never substitutes for `SurvivalState`, which remains an independent, separately-checked conjunct. `is_self_funding=True` establishes only that, as of `facts_as_of`, monthly free cash flow is non-negative — it says nothing about debt maturities, dilution overhang, going-concern flags, or any other §35.1 dimension, all of which continue to govern `SurvivalState` on their own terms. A company can be self-funding and still fail survival for unrelated reasons; `VALIDATED_ASYMMETRY` still requires `SurvivalState = PASS` exactly, checked wholly independently of this subcondition.
- It asserts nothing about the future: self-funding at `facts_as_of` is a point-in-time fact, not a forward guarantee, exactly like `cash_runway_months` itself.

Implemented in `forecasts/validated_asymmetry.py`; tested for both boundaries (self-funding rescuing only `NOT_ESTABLISHED`, never an established negative reading; self-funding never removing the separate `SurvivalState = PASS` requirement).

## Decision

**APPROVED.** Every input the classifier needs is implemented, tested, and integrated: `SurvivalState`/`is_self_funding` (Phase 5, unmodified), dimension-specific `ValidationState` (Phase 5, Revision 5/6), `MispricingState` (this revision), `PayoffAssessment` (Revision 6, BASE-reference claim withdrawn this revision), `omitted_risk_cap_applies` via `has_unresolved_applicable_omitted_risk` (this revision), `ConfirmabilityState` (Revision 6, PIT-corrected this revision), and `CatalystAlignmentState` plus its self-funding subcondition (Revision 4/6, subcondition this revision).

**No Phase 9 dependency blocks the classifier's implementation.** `required_validation_dimensions` remains, and will likely always remain outside Phase 8, a caller-supplied input (§3.5) — this is an integration dependency for real end-to-end use, not an implementation blocker, and this revision proves the distinction by shipping a fully tested classifier that accepts it directly.

`classify_validated_asymmetry()` and `ValidatedAsymmetryAssessment`/`InMemoryValidatedAsymmetryAssessmentRepository` (`forecasts/validated_asymmetry.py`) are implemented, covering all five §35.3 classes and every named refusal reason, with an exhaustive decision-table test suite over the pure function and golden-case/referential-integrity/tampering tests over the persisted repository. Phase 8's Validated-Asymmetry classifier is complete as designed across Revisions 1–7.
