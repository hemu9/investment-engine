# METHOD CHANGE RFC — Validated-Asymmetry Classification Decision Procedure (Revision 6)

**Status:** DRAFT — NOT APPROVED. Does not modify `docs/ENGINE_SPEC.md`. This RFC approves only the design of the full classifier; §5 (`PayoffAssessment`) and §6 (`ConfirmabilityState`) have separately been implemented as production code on the strength of their own, narrower design sections (see Revision 6 note below) — the classifier's decision procedure itself (§4) remains unapproved and unbuilt.
**Methodology version:** proposes an addition under `methodology_v2.2` (§35.3), pending approval.
**Revision history:** Revision 1 (initial draft) was reviewed adversarially, finding real defects (UNKNOWN treated as negative evidence; an ungrounded binary `PayoffState`; a `ConfirmabilityState` boolean with no temporal semantics; an ad-hoc external-validation threshold; an unverified `materiality_threshold` shortcut; `ScenarioCompletenessAssessment` ignored; no survival/confirmation horizon check; an undisclosed rule-ordering dependency). Revision 2 restructured the decision procedure around per-class evidentiary sufficiency ("epistemic gates outward"). Revision 3 designed the survival/confirmation horizon-alignment mechanism (`CatalystAlignmentState`). Revision 4 resolved that mechanism's calendar-arithmetic and allowed-reference-kind semantics. Between Revision 4 and Revision 5, both the external-validation taxonomy (`docs/METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md`) and `CatalystAlignmentState` were **implemented as production code** (`research/validation.py`'s `RelationshipCategory`/`CommitmentStrength`/`ValidationDimension`/`resolve_validation_profile`; `forecasts/catalyst_alignment.py`'s `resolve_catalyst_alignment`) — §9 and §8 were updated accordingly, from "design, pending implementation" to "implemented." Revision 5 resolved the one remaining open design question in the classifier's own decision procedure: the external-validation taxonomy produces FOUR separate, dimension-specific `ValidationState` values (`COMMERCIAL_DEMAND`, `TECHNICAL_PRODUCT`, `REGULATORY_CERTIFICATION`, `FINANCING_CAPITAL`) — §3.5 (new in Revision 5) resolved which dimension(s) a given thesis's classification depends on via an explicit, caller-asserted, auditable `RequiredValidationDimensions` input — never a hardcoded default, never inferred from whichever evidence happens to exist, and never requiring the Phase 9 `Thesis` object. **Revision 6 (this revision)**: `PayoffAssessment` (§5) and `ConfirmabilityState`'s resolution function (§6) — the RFC's own last two implementation blockers, named in Revision 5's Decision section — are now **implemented as production code** (`underwriting/payoff.py`'s `PayoffState`/`PayoffAssessment`/`InMemoryPayoffAssessmentRepository`; `forecasts/confirmability.py`'s `ConfirmabilityState`/`resolve_confirmability`). §5, §6, §3's input-model table and the Decision section are updated accordingly. This revision also (a) corrects §4/§11's refusal-condition wording, which imprecisely described the multi-dimension mixed-evidence refusal case as spanning "three bands" when `ASSESSED_ZERO_RELATIONSHIPS` and `WEAK` were already, correctly, one combined band for `UNVALIDATED_OPTIONALITY` — refusal in fact triggers only when required dimensions mix that weak/zero band with the meaningful band — and (b) documents, without resolving or implementing, two newly identified classifier-design gaps: `OmittedRiskReview` has no structured way to express "applicable and since resolved" versus "applicable and still outstanding" (§14), and `resolve_catalyst_alignment` does not distinguish a self-funding company's structurally-inapplicable cash-runway race from a genuinely unknown one (§15). Neither gap is fixed by this revision; both require their own approval before any code changes.

**Scope:** the deterministic decision procedure that maps survival, external-validation, mispricing, payoff-asymmetry, confirmability, and catalyst-alignment evidence onto exactly one of §35.3's five `ValidatedAsymmetryClass` outcomes, or onto an explicit refusal to classify at all. Still does not compute expected value, still does not change §35.1/§35.2's own qualitative requirements, and still does not implement the classifier itself (`ValidatedAsymmetryAssessment` schema/repository/decision function) — that remains deliberately unbuilt pending approval of this design.

---

## Problem

Unchanged in substance from Revision 1: §35.3 states five output classes and several hard prohibitions but no decision procedure, and a naively "total" decision procedure risks manufacturing classifications the evidence doesn't support. This revision's specific addition: with `ValidationState` now genuinely dimension-specific (four independent values per company/security, not one flat value), the classifier needs a principled way to know which dimension(s) matter for a *specific* thesis's claim — without hardcoding one dimension as universal, without inferring relevance from whichever evidence happens to exist (both explicitly forbidden), and without requiring the Phase 9 `Thesis` object to exist first.

## Evidence / rationale

Re-reading `docs/ENGINE_SPEC.md` §35–39 directly for any existing structured field that could supply "which validation dimension does this thesis depend on":

- **§39 (`Thesis` object's field list)** has no such field. It names `validation_evidence`/`validation_components`/`validator_independence`/`validated_asymmetry_class` (carrying through whatever Phase 5/8 already produced) but nothing that names *which* dimension is the thesis's own load-bearing claim.
- **`CausalAnalysis` (§26-27, §33.2)** — the object that *does* represent the thesis's actual causal chain (`possible_causes`, `CausalEdge.from_node`/`to_node`/`relationship`) — has no structured, closed-vocabulary field naming which validation dimension the chain depends on; `from_node`/`to_node`/`relationship` are free strings, not keyed to `ValidationDimension`. Inferring "this causal chain is about commercial demand" from free text would be exactly the kind of unfounded heuristic this task explicitly forbids.
- **`ScenarioBranch.conditions_required`** (free text, e.g. "New enterprise logos close ahead of schedule") is suggestive but, again, free text — parsing it to infer a `ValidationDimension` would be an invented heuristic, not a derivation.
- **Conclusion: relevance is not already derivable from any existing Phase 5-8 object.** This is a genuine, confirmed gap, not an oversight to patch by inference.

Given the gap is confirmed, the two remaining named alternatives (accept an explicit caller-asserted input vs. defer to Phase 9) are evaluated in §3.5.

---

## Proposed change

### 1. The epistemic-gates-outward principle (governs everything below) — unchanged

For every classification attempt, first determine which of the five classes' **own asserted facts** are actually established by the evidence on hand — not which rule fires first in a list. A class may be emitted only when *every* fact its own definition asserts is established. If no class's full set of asserted facts is established, **no record is constructed** — never a forced weakest-class default, never a sixth "UNKNOWN" class. A class-specific evidentiary bar, not a single global gate: `BROKEN_OR_UNDERMINED` needs only survival; `VALIDATED_ASYMMETRY` needs everything.

### 2. Semantic assertions made by each of the five canonical classes — finalized

| Class | Facts it asserts (§35.3's own words) | Required evidence (finalized) |
|---|---|---|
| `BROKEN_OR_UNDERMINED` | "Survival, accounting, governance or thesis-integrity problems overwhelm the apparent upside." | `SurvivalState = FAIL`. **Nothing else** — no `ScenarioSet`, `PayoffAssessment`, `ValidationState` (any dimension), `MispricingState`, `ConfirmabilityState`, or `CatalystAlignmentState` is required or referenced. |
| `EMERGING_VALIDATION` | "Credible validation is appearing but remains incomplete... concentrated in one validator, or too early." | `SurvivalState` known, `≠ FAIL`. `PayoffAssessment.state = FAVORABLE_ASYMMETRY` (grounded, §5). A well-formed `RequiredValidationDimensions` (§3.5) whose **every** member's `ValidationState ∈ {MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE}` — but the full `VALIDATED_ASYMMETRY` conjunction (below) does not also hold. Makes **no claim** about mispricing or confirmability/catalyst-alignment — none of those are required. |
| `UNVALIDATED_OPTIONALITY` | "Large theoretical upside exists, but independent real-world validation is insufficient." | `SurvivalState` known, `≠ FAIL`. `PayoffAssessment.state = FAVORABLE_ASYMMETRY`. Every member of `RequiredValidationDimensions` has `ValidationState ∈ {WEAK, ASSESSED_ZERO_RELATIONSHIPS}`, and **not every member is exactly `ASSESSED_ZERO_RELATIONSHIPS`** (that stronger, more specific claim belongs to `LOTTERY_NARRATIVE`, checked first — §4). No mispricing/confirmability/catalyst claim. |
| `LOTTERY_NARRATIVE` | "Driven mainly by TAM, story... without adequate evidence that the probability distribution has improved." | `SurvivalState` known, `≠ FAIL`. `PayoffAssessment.state = FAVORABLE_ASYMMETRY`. **Every** member of `RequiredValidationDimensions` has `ValidationState = ASSESSED_ZERO_RELATIONSHIPS` exactly — the one validation-strength fact that was always threshold-free, now checked per required dimension. No mispricing/confirmability/catalyst claim. |
| `VALIDATED_ASYMMETRY` | "Survival acceptable; independent evidence materially supports the thesis; upside remains meaningfully asymmetric; price/expectations still appear to understate the evidence." | `SurvivalState = PASS` exactly. `PayoffAssessment.state = FAVORABLE_ASYMMETRY` **and** no unresolved applicable omitted risk on its `ScenarioCompletenessAssessment` (§7 ceiling gate). **Every** member of `RequiredValidationDimensions` has `ValidationState = MEANINGFUL_MULTI_SOURCE` exactly. `MispricingState = APPEARS_MISPRICED` exactly. `ConfirmabilityState = CONFIRMATION_PATH_RECORDED` (§6). `CatalystAlignmentState = GROUNDED_CONSISTENT` exactly (§8). |

Every rule in §4's decision procedure is a direct transcription of one row above.

### 3. Classifier input model — finalized

| Input | Values | Status |
|---|---|---|
| `SurvivalState` | `PASS, WATCH, FAIL, UNKNOWN` | Read directly from `SurvivalAssessment.survival_status` — implemented (Phase 5). |
| `ValidationState` (per dimension) | `NOT_ASSESSED, ASSESSED_ZERO_RELATIONSHIPS, WEAK, MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE` | **Implemented** — `research.validation.resolve_validation_profile()` computes all four dimensions' values from real `ValidatorRelationship`/`ExternalValidationAssessment` data, reusing the unmodified `assess_validator_independence()`. |
| `RequiredValidationDimensions` | non-empty subset of `{COMMERCIAL_DEMAND, TECHNICAL_PRODUCT, REGULATORY_CERTIFICATION}` (never `FINANCING_CAPITAL`) + a non-empty `rationale: str` | **New this revision, design only, not implemented.** See §3.5. |
| `MispricingState` | `APPEARS_MISPRICED, APPEARS_PRICED_IN, UNDERIDENTIFIED, NOT_ASSESSED` | Derived from `ExpectationsInterpretation.treated_as_meaningful_market_expectation`/`potential_mismatch_note` — a trivial mapping, not yet written as a standalone function, but requires no new design (§10). |
| `PayoffAssessment` | `{state ∈ {FAVORABLE_ASYMMETRY, SYMMETRIC_OR_UNFAVORABLE, INDETERMINATE_INSUFFICIENT_EVIDENCE}, scenario_set_id, compared_branch_valuation_ranges, scenario_completeness_assessment_id, rationale}` | **Implemented** (Revision 6) — `underwriting.payoff.PayoffAssessment`/`InMemoryPayoffAssessmentRepository`, per §5. |
| `ConfirmabilityState` | `NO_CONFIRMATION_PATH_RECORDED, CONFIRMATION_PATH_RECORDED` | **Implemented** (Revision 6) — `forecasts.confirmability.resolve_confirmability()`: does *any* `Forecast`/`ExpectedEvent` reference the `ScenarioSet`'s own `scenario_set_id`, per §6. |
| `CatalystAlignmentState` | `NOT_ESTABLISHED, REFERENCE_UNRESOLVED, GROUNDED_CONSISTENT, GROUNDED_INCONSISTENT, GROUNDED_INDETERMINATE` | **Implemented** — `forecasts.catalyst_alignment.resolve_catalyst_alignment()`. |

### 3.5. Resolution of validation-dimension relevance (new, this revision, final)

**Three alternatives were evaluated**, per the kickoff's explicit framing:

1. **Derive relevance from an existing Phase 8 object.** Rejected — confirmed above (Evidence/rationale) that no existing object (`CausalAnalysis`, `ScenarioSet`/`ScenarioBranch`) carries a structured, closed-vocabulary field naming a `ValidationDimension`. The only way to "derive" it today would be parsing free text (`conditions_required`, `CausalEdge.relationship`) — an invented heuristic, not a derivation, and explicitly forbidden.
2. **Defer to the Phase 9 `Thesis` object.** Rejected as the *default* answer, though it would work: §39 does not reserve a field for this any more explicitly than it reserves one for anything else the classifier needs, and every other genuinely-judgment-requiring input in this RFC (`PayoffAssessment.rationale`, `ScenarioCompletenessAssessment`'s reviews) has already been solved as an explicit, auditable, Phase-8-scoped input rather than by waiting for `Thesis`. There is no principled reason this one input must be different, and deferring it would make the *entire* classifier a Phase 9 dependency for no textual reason.
3. **Accept an explicit, auditable, caller-asserted requirement, scoped to Phase 8, no `Thesis` object needed.** **Adopted.** This is the same pattern already used throughout this RFC: when something requires genuine analyst/model judgment that cannot be derived deterministically, it becomes an explicit, typed, cited input — never inferred, never a hidden default, never smuggled in as a numeric score.

**Proposed minimal contract** (specification only; no code written by this RFC):

```
RequiredValidationDimensions (a field pair on the future ValidatedAsymmetryAssessment,
not a new persisted domain object):
  required_validation_dimensions: frozenset[ValidationDimension]
  validation_dimension_rationale: str

Invariants:
  - required_validation_dimensions is non-empty.
  - required_validation_dimensions ⊆ {COMMERCIAL_DEMAND, TECHNICAL_PRODUCT, REGULATORY_CERTIFICATION}
    -- FINANCING_CAPITAL can never be a required dimension: per the taxonomy RFC's own
    core finding, financing/investor evidence structurally cannot satisfy an
    "independent validation" claim, so requiring it would make every non-BROKEN
    class permanently unreachable for that thesis -- a malformed classification
    attempt, refused outright (§4), not silently corrected by dropping the
    offending dimension.
  - validation_dimension_rationale is non-empty -- "show your work," mirroring
    PayoffAssessment.rationale: whoever asserts "this thesis's claim depends on
    COMMERCIAL_DEMAND (and not, say, REGULATORY_CERTIFICATION)" must state why,
    auditably, not merely assert a bare enum value.
```

**How multiple required dimensions combine — conjunctive (AND), never a weighted or numeric combination.** If a thesis genuinely depends on more than one dimension (e.g. a regulated medical device company needs both `REGULATORY_CERTIFICATION` and `COMMERCIAL_DEMAND`), every required dimension must independently clear whatever bar a given class needs (§2/§4) — partial credit across dimensions is never averaged or summed into one score. A thesis with `MEANINGFUL_MULTI_SOURCE` commercial evidence but only `WEAK` regulatory evidence, when both are required, satisfies **none** of `LOTTERY_NARRATIVE`/`UNVALIDATED_OPTIONALITY`/`EMERGING_VALIDATION`/`VALIDATED_ASYMMETRY`'s bars — this is a genuinely mixed, honestly unclassifiable case, and the classifier **refuses** rather than picking whichever class happens to fit best (§4, §12 example 14).

**Who asserts `required_validation_dimensions`, and when?** Not decided by this RFC (flagged in "Remaining normative decisions," §13) — most plausibly a human analyst or whichever process initiates a classification attempt, grounded in the company's own `CausalAnalysis`/causal thesis, exactly the same way a human already supplies `PayoffAssessment`'s judgment. This RFC specifies the *contract* (non-empty, excludes `FINANCING_CAPITAL`, requires a rationale), not the *process* that produces it.

### 4. Classification-construction gates — finalized decision procedure

```
1. Attempt BROKEN_OR_UNDERMINED's proof (needs only SurvivalState).
   - SurvivalState = FAIL                                      -> BROKEN_OR_UNDERMINED. STOP.
   - SurvivalState = UNKNOWN                                    -> REFUSE. STOP.
   - SurvivalState ∈ {PASS, WATCH}                              -> continue.

2. Attempt to establish PayoffAssessment (needs ScenarioSet + valuation_range on
   all three branches + a ScenarioCompletenessAssessment on file, §5/§7).
   - No ScenarioSet, or PayoffAssessment.state = INDETERMINATE  -> REFUSE. STOP.
   - PayoffAssessment.state = SYMMETRIC_OR_UNFAVORABLE          -> REFUSE. STOP. (taxonomy inapplicable)
   - PayoffAssessment.state = FAVORABLE_ASYMMETRY               -> continue.
   [An unresolved, applicable OmittedRiskReview on the ScenarioCompletenessAssessment
   does not block this step -- it only caps step 5's top bucket, same treatment as
   SurvivalState = WATCH.]

3. Validate RequiredValidationDimensions is well-formed (§3.5).
   - Missing, empty, or contains FINANCING_CAPITAL              -> REFUSE. STOP. (malformed
                                                                     classification attempt)
   - A valid non-empty subset of {COMMERCIAL_DEMAND,
     TECHNICAL_PRODUCT, REGULATORY_CERTIFICATION}                -> continue.

4. Resolve ValidationState for every required dimension (resolve_validation_profile).
   - Any required dimension = NOT_ASSESSED                      -> REFUSE. STOP.
   - EVERY required dimension = ASSESSED_ZERO_RELATIONSHIPS      -> LOTTERY_NARRATIVE. STOP.
   - EVERY required dimension ∈ {WEAK, ASSESSED_ZERO_RELATIONSHIPS}
     (and not all exactly ASSESSED_ZERO_RELATIONSHIPS, per above) -> UNVALIDATED_OPTIONALITY. STOP.
   - EVERY required dimension ∈ {MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE}:
       IF SurvivalState = PASS
          AND EVERY required dimension = MEANINGFUL_MULTI_SOURCE
          AND no unresolved applicable OmittedRiskReview (step 2's ceiling gate)
          AND MispricingState = APPEARS_MISPRICED
          AND ConfirmabilityState = CONFIRMATION_PATH_RECORDED
          AND CatalystAlignmentState = GROUNDED_CONSISTENT
       THEN VALIDATED_ASYMMETRY. STOP.
       ELSE EMERGING_VALIDATION. STOP.
   - Otherwise (required dimensions mix the weak/zero group
     {ASSESSED_ZERO_RELATIONSHIPS, WEAK} -- itself a single valid band,
     satisfying UNVALIDATED_OPTIONALITY or LOTTERY_NARRATIVE above --
     with the meaningful group {MEANINGFUL_SINGLE_SOURCE,
     MEANINGFUL_MULTI_SOURCE}: e.g. one required dimension is WEAK and
     another is MEANINGFUL_MULTI_SOURCE)                          -> REFUSE. STOP.
     (a genuinely mixed evidentiary picture that no single class's definition
     honestly describes -- see §3.5's own worked example. Note this is NOT
     triggered merely by required dimensions disagreeing WITHIN the weak/zero
     group, e.g. one ASSESSED_ZERO_RELATIONSHIPS and another WEAK -- that
     case is UNVALIDATED_OPTIONALITY, above, not a refusal.)
```

Because every step either **STOPs with a class**, **STOPs with REFUSE**, or **continues** (narrowing the remaining space disjointly), this is a decision tree, not an independently-matchable rule list — totality and mutual exclusivity hold by construction. §11 gives the exhaustive restatement; §12 gives worked examples including the new multi-dimension cases.

### 5. `PayoffAssessment` model — design unchanged from Revision 2/3; IMPLEMENTED in Revision 6

- **Reference point:** the base-case branch. **Probabilities are not sufficient** (payoff asymmetry is about outcome *shape*, not likelihood). **Magnitude is required on all three branches**, and must be `valuation_range` (economic value) — never `revenue_range`/other operating metrics. **No numeric asymmetry threshold** — a qualitative, cited judgment. **Requires**: all three branches' `valuation_range` populated; at least one `ScenarioCompletenessAssessment` on file; a citation of which branches were compared, plus a non-empty rationale. `state = INDETERMINATE_INSUFFICIENT_EVIDENCE` whenever either precondition fails — never defaulted to unfavorable.

**Implemented** (Revision 6): `underwriting/payoff.py` — `PayoffState`, `BranchValuationCitation`, `PayoffAssessment`, `InMemoryPayoffAssessmentRepository`. The repository, not caller discipline, enforces the evidentiary floor: constructing a `FAVORABLE_ASYMMETRY`/`SYMMETRIC_OR_UNFAVORABLE` record whose referenced `ScenarioSet` lacks a `valuation_range` on any branch, or that cites no (or a mismatched) `ScenarioCompletenessAssessment`, is rejected outright (`ValueError`) at `add()` time — never silently downgraded to `INDETERMINATE`. Branch citations are resolved and cross-checked by `ScenarioLabel` (the one identifier `ScenarioSet` structurally guarantees unique — exactly one branch per label), never trusted via a bare `scenario_branch_id` string alone, which is not guaranteed unique across, or even within, a scenario set; a citation whose `scenario_branch_id`/`valuation_range` does not exactly match the real branch at that label in the real, resolved `ScenarioSet` is rejected, closing the "ambiguous/borrowed citation" gap identified during this slice's design review.

### 6. `ConfirmabilityState` model — design unchanged from Revision 2; IMPLEMENTED in Revision 6

`ConfirmabilityState ∈ {NO_CONFIRMATION_PATH_RECORDED, CONFIRMATION_PATH_RECORDED}` — does *any* `Forecast`/`ExpectedEvent` reference the same `scenario_set_id`. Proves only *asserted* relevance (a real object was named, by id), never *verified* semantic relevance — the same epistemic standard every other reference-by-id in this codebase carries. No within/beyond-horizon split (no canonical thesis-level horizon exists to compare against; §81.13 defers that to Phase 9) and no arbitrary date threshold. Distinct from, and in addition to, `CatalystAlignmentState` (§8), which checks a different, more specific fact (does *survival's own* catalyst reference align with a *specific* `ExpectedEvent`'s date).

**Implemented** (Revision 6): `forecasts/confirmability.py` — `ConfirmabilityState`, `ConfirmabilityResolution`, `resolve_confirmability()`. Reads exclusively through each repository's own new public `for_scenario_set()` method (added to both `ForecastRepository` and `ExpectationCalendarRepository` for this purpose) — never repository internals. Respects the calling assessment's own historical cutoff via a required `as_of` parameter: a candidate `Forecast`/`ExpectedEvent` qualifies only when its own `as_of_time <= as_of`, so a record from after the cutoff cannot supply confirmability to an earlier point-in-time judgment, matching the anti-look-ahead discipline every other Phase 8 point-in-time check already applies. Every contributing record's id is preserved on the result for audit (`ConfirmabilityResolution.contributing_forecast_ids`/`contributing_expected_event_ids`).

### 7. `ScenarioCompletenessAssessment` treatment — unchanged from Revision 2

An epistemic gate on `PayoffAssessment`, not a positive score. No completeness review on file ⇒ `PayoffAssessment` cannot exceed `INDETERMINATE`. An unresolved, applicable `OmittedRiskReview` caps `VALIDATED_ASYMMETRY` (step 5's ceiling) without blocking the three lower classes.

### 8. Survival / confirmation horizon-alignment (`CatalystAlignmentState`) — IMPLEMENTED

Design finalized in Revisions 3-4 (opaque `catalyst_subject_kind`/`catalyst_subject_id` on `SurvivalFinancialFacts`, `"ExpectedEvent"`-only allowlist, floor/ceiling whole-calendar-month bracket, `GROUNDED_INDETERMINATE` for the genuinely unresolvable rounding band). **Now implemented**: `research/survival.py` (the two new fields + pairing invariants + repository defense-in-depth), `research/survival_analyst.py` (`_canonical_financial_facts` hash-completeness), `forecasts/catalyst_alignment.py` (`CatalystAlignmentState`, `resolve_catalyst_alignment`, `_add_calendar_months`). 35 tests added and passing; full suite 944/944 at implementation time. `VALIDATED_ASYMMETRY`'s conjunction requires `CatalystAlignmentState = GROUNDED_CONSISTENT` exactly.

### 9. External-validation dimension aggregation — IMPLEMENTED

The gap Revision 2-4 tracked as "blocked pending the Phase 5 taxonomy RFC" is resolved and implemented: `RelationshipCategory` (5 members), `CommitmentStrength` (§35.2's ladder), `additional_relationship_categories` (one relationship, multiple roles, no duplicate records), `ValidationDimension` (`COMMERCIAL_DEMAND`/`TECHNICAL_PRODUCT`/`REGULATORY_CERTIFICATION`/`FINANCING_CAPITAL`), `supported_dimensions()`, dimension-aware `qualifies()`, and `resolve_validation_profile()` (computing all five `ValidationState` values *per dimension*, reusing the unmodified `assess_validator_independence()`) all exist in `research/validation.py`. `FINANCING_CAPITAL` is structurally incapable of exceeding `WEAK` (its relationships never pass `qualifies()`), which is why §3.5 excludes it from `RequiredValidationDimensions` categorically rather than merely by convention.

**What changed from "blocked" to "implemented," precisely:** Revision 4's per-class table read `ValidationState` as one flat value per company/security, restricted to `{NOT_ASSESSED, ASSESSED_ZERO_RELATIONSHIPS, ASSESSED_NONEMPTY_UNDETERMINED_STRENGTH}`. It is now four independent values (one per dimension), each spanning the full five-value range including `WEAK`/`MEANINGFUL_SINGLE_SOURCE`/`MEANINGFUL_MULTI_SOURCE`. This is what makes §3.5's dimension-relevance question load-bearing now, where it was moot in Revision 4 (there was only one dimension to be "relevant").

### 10. Reverse-DCF sensitivity / `materiality_threshold` — unchanged from Revision 2

`materiality_threshold is not None` is confirmed **not** a reliable indicator that sensitivity analysis was performed (verified against `assess_identifiability`'s actual logic). The shortcut remains withdrawn; `MispricingState = APPEARS_MISPRICED` derivation stays `treated_as_meaningful_market_expectation is True` and `potential_mismatch_note` populated, with the caveat documented, not resolved. `UNDERIDENTIFIED`/`APPEARS_PRICED_IN`/`NOT_ASSESSED` all block `VALIDATED_ASYMMETRY` identically; the other three classes make no mispricing claim at all.

### 11. Final decision table

Every row below is reached by exactly one path through §4's tree.

| Step | Condition | Outcome |
|---|---|---|
| 1 | `SurvivalState = UNKNOWN` | REFUSE |
| 1 | `SurvivalState = FAIL` | `BROKEN_OR_UNDERMINED` |
| 2 | `SurvivalState ∈ {PASS,WATCH}`; no `ScenarioSet`, or `PayoffAssessment = INDETERMINATE` | REFUSE |
| 2 | ...and `PayoffAssessment = SYMMETRIC_OR_UNFAVORABLE` | REFUSE |
| 3 | ...and `PayoffAssessment = FAVORABLE_ASYMMETRY`; `RequiredValidationDimensions` missing/empty/contains `FINANCING_CAPITAL` | REFUSE |
| 4 | ...and `RequiredValidationDimensions` well-formed; any required dimension `= NOT_ASSESSED` | REFUSE |
| 4 | ...and every required dimension `= ASSESSED_ZERO_RELATIONSHIPS` | `LOTTERY_NARRATIVE` |
| 4 | ...and every required dimension `∈ {WEAK, ASSESSED_ZERO_RELATIONSHIPS}`, not all zero | `UNVALIDATED_OPTIONALITY` |
| 4 | ...and every required dimension `∈ {MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE}`; full `VALIDATED_ASYMMETRY` conjunction (survival exactly `PASS`, every required dimension exactly `MEANINGFUL_MULTI_SOURCE`, completeness ceiling clear, `MispricingState = APPEARS_MISPRICED`, `ConfirmabilityState = CONFIRMATION_PATH_RECORDED`, `CatalystAlignmentState = GROUNDED_CONSISTENT`) | `VALIDATED_ASYMMETRY` |
| 4 | ...and every required dimension `∈ {MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE}`; conjunction above not fully met | `EMERGING_VALIDATION` |
| 4 | ...and required dimensions mix the weak/zero group `{ASSESSED_ZERO_RELATIONSHIPS, WEAK}` with the meaningful group `{MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE}` | REFUSE |

### 12. Boundary-case examples

| # | Setup | Result | Why |
|---|---|---|---|
| 1 | `SurvivalState = UNKNOWN` | REFUSE | Blocks entirely — survival itself unassessed |
| 2 | `SurvivalState = FAIL`, nothing else supplied | `BROKEN_OR_UNDERMINED` | Needs nothing else |
| 3 | Favorable payoff, completeness clean, `RequiredValidationDimensions = {COMMERCIAL_DEMAND}`, `commercial_demand = ASSESSED_ZERO_RELATIONSHIPS`, `APPEARS_MISPRICED`, confirmable | `LOTTERY_NARRATIVE` | Single required dimension, exactly zero |
| 4 | Same, but `RequiredValidationDimensions = {COMMERCIAL_DEMAND, REGULATORY_CERTIFICATION}`, both `ASSESSED_ZERO_RELATIONSHIPS` | `LOTTERY_NARRATIVE` | Every required dimension exactly zero, even with two dimensions required |
| 5 | Same two-dimension requirement; `commercial_demand = ASSESSED_ZERO_RELATIONSHIPS`, `regulatory_certification = WEAK` | `UNVALIDATED_OPTIONALITY` | Not *every* required dimension is exactly zero (one is `WEAK`), so `LOTTERY_NARRATIVE`'s stricter claim fails; both are in `{WEAK, ZERO}`, so `UNVALIDATED_OPTIONALITY`'s claim holds |
| 6 | Same two-dimension requirement; `commercial_demand = MEANINGFUL_MULTI_SOURCE`, `regulatory_certification = MEANINGFUL_SINGLE_SOURCE`; survival `PASS`; mispricing/confirmability/catalyst all satisfied | `EMERGING_VALIDATION` | Both required dimensions are meaningful, but not *every* one is exactly `MEANINGFUL_MULTI_SOURCE` (regulatory is only single-source) — `VALIDATED_ASYMMETRY`'s exact bar fails |
| 7 | Same, but `regulatory_certification` also reaches `MEANINGFUL_MULTI_SOURCE` | `VALIDATED_ASYMMETRY` | Every fact the class asserts is now established, for every required dimension |
| 8 | `RequiredValidationDimensions = {COMMERCIAL_DEMAND, FINANCING_CAPITAL}` | REFUSE | Malformed attempt — `FINANCING_CAPITAL` can never be a required dimension (§3.5) |
| 9 | `RequiredValidationDimensions` empty | REFUSE | Malformed attempt |
| 10 | Two required dimensions; one `NOT_ASSESSED`, the other `MEANINGFUL_MULTI_SOURCE` | REFUSE | A single unassessed required dimension blocks everything, regardless of how strong another required dimension is |
| 11 | Two required dimensions; one `ASSESSED_ZERO_RELATIONSHIPS`, the other `MEANINGFUL_MULTI_SOURCE` | REFUSE | Spans two of the three bands (`{ZERO}` and `{MEANINGFUL_*}`) — genuinely mixed, no class's definition honestly fits, refused rather than forced into either |
| 12 | Favorable payoff; single required dimension `= MEANINGFUL_MULTI_SOURCE`; survival `WATCH` (not `PASS`) | `EMERGING_VALIDATION` | `WATCH` alone caps below `VALIDATED_ASYMMETRY`; the rest of the bar is otherwise met |
| 13 | Single required dimension `= MEANINGFUL_MULTI_SOURCE`; survival `PASS`; `MispricingState = UNDERIDENTIFIED` | `EMERGING_VALIDATION` | `UNDERIDENTIFIED` mispricing blocks `VALIDATED_ASYMMETRY`, exactly as established in earlier revisions — real validation preserved as fact, top bucket withheld |
| 14 | Only two of three branches have `valuation_range` | REFUSE | `PayoffAssessment = INDETERMINATE` — never defaulted to unfavorable |

## Alternative explanations / risks

- **Retained:** no numeric expected-value formula anywhere; no weighted composite score for combining multiple required validation dimensions — always a strict conjunction (AND), never averaged.
- **New risk: requiring `RequiredValidationDimensions` to be explicitly supplied means the classifier cannot run at all without it** — this is deliberate; the alternative (a hardcoded default, or an inferred one from whichever evidence exists) is exactly what this revision was tasked with avoiding.
- **New risk: a caller could assert an implausible `required_validation_dimensions` set** (e.g., claiming `TECHNICAL_PRODUCT` matters for a thesis that is purely commercial) to make classification easier or harder. Mitigation: the required, non-empty `validation_dimension_rationale` makes this auditable — a reviewer can check whether the stated rationale actually matches the underlying `CausalAnalysis`, even though the classifier itself does not verify this semantic match (the same accepted limitation `ConfirmabilityState`/`CatalystAlignmentState` already carry for their own references).
- **New risk: a genuinely mixed multi-dimension case (§4's final REFUSE branch) will look, operationally, like "the classifier doesn't work"** for a plausible fraction of multi-dimension theses. This is an accepted, deliberate cost of refusing to average across dimensions.

## Historical cases affected

None yet — no `ValidatedAsymmetryAssessment` has ever been produced.

## Expected benefit

Closes the last open design gap before the classifier can be implemented: dimension-specific validation strength no longer has an undefined "which one counts" question, resolved without a numeric score, without hardcoding one dimension, without inferring relevance from available evidence, and without requiring Phase 9.

## Potential failure mode

- The genuinely-mixed-evidence REFUSE branch (§4's last rule) may prove too conservative in practice once real theses are run through it — per the standing Validation-results discipline, this is an empirical question for Phase 11, not resolved here.
- If whoever supplies `required_validation_dimensions` does so carelessly or inconsistently across similar theses, comparability across classifications degrades — a process/governance risk, not a defect in the decision procedure itself.

## Simple baseline comparison

Unchanged: a weighted/multiplied composite (including one that blends multiple validation dimensions into a single score) is exactly what §35.3 forbids without RFC-supported calibration; the conjunctive, per-dimension gate structure is the simplest structured alternative that preserves the dimension distinctions the taxonomy RFC was written to establish.

## Validation results

Unchanged three-stage distinction (design approval now; implementation verification once built; empirical validation no earlier than Phase 11). No empirical results exist.

## Hidden-test result

Not yet run.

### 13. Remaining normative decisions (flagged for reviewer sign-off, not resolved by this RFC)

1. **Who asserts `RequiredValidationDimensions`, and at what point in the workflow** (§3.5) — a human analyst, a schema-constrained LLM role, or some other process. Not decided; this RFC specifies the contract, not the producer.
2. Whether `ScenarioCompletenessAssessment`'s gating role should extend beyond `VALIDATED_ASYMMETRY` to the other three classes (carried over from Revision 2, still open).
3. Whether `CatalystAlignmentState = GROUNDED_INCONSISTENT` should have a consequence beyond blocking `VALIDATED_ASYMMETRY` (carried over from Revision 3, still open).
4. Whether the genuinely-mixed multi-dimension REFUSE case (§4's final branch) should eventually have its own named, auditable state (distinct from the other REFUSE reasons) once real classification volume exists to judge how often it occurs — not adopted now, to avoid inventing a state for a frequency this RFC cannot estimate.
5. Whether `required_validation_dimensions` should ever be allowed to change between classification attempts for the *same* underlying thesis over time, and if so, what that implies for comparability — not addressed; each classification attempt is independent, per this codebase's general immutable-record convention.

### 14. Documented gap: `OmittedRiskReview` has no coverage/resolution field (not resolved, not implemented)

§7's ceiling gate reads: "An unresolved, applicable `OmittedRiskReview` caps `VALIDATED_ASYMMETRY`." As implemented (`underwriting/completeness.py`), `OmittedRiskReview` carries exactly `risk_category: str`, `applicable: bool`, `rationale: str` — there is no field distinguishing "applicable and since mitigated/resolved" from "applicable and still outstanding." As literally worded, §7's gate is therefore **not mechanically evaluable today**: a future classifier reading `applicable=True` cannot tell whether that risk remains a live concern or was already addressed.

This is a genuine methodology gap, not merely a naming issue, and this RFC does **not** resolve it — adding a new field to an already-implemented, already-tested Phase 5-adjacent Phase 8 record is its own methodology change requiring its own review, not a side effect of this revision's validation-dimension work. It is documented here so the classifier's design is not silently built on an unstated assumption.

**Proposed smallest auditable contract** (for a future RFC/slice, not adopted here):

```
OmittedRiskResolutionStatus (new closed enum):
    RESOLVED
    UNRESOLVED

OmittedRiskReview gains one new field:
    resolution_status: Optional[OmittedRiskResolutionStatus]

Invariant: resolution_status is required (non-None) when applicable is True,
and must be None when applicable is False -- there is nothing to resolve for
a risk that was judged not applicable in the first place; that is a distinct
epistemic state from either RESOLVED or UNRESOLVED, not a degenerate case of
either.
```

Under this contract, §7's gate becomes exactly: "any review in `reviews` with `applicable=True and resolution_status=UNRESOLVED`" caps `VALIDATED_ASYMMETRY`. This is the smallest change that makes the existing §7 wording mechanically true; it does not attempt to define what "resolved" means economically (that remains analyst/reviewer judgment, exactly as `applicable`/`rationale` already are).

### 15. Documented gap: self-funding companies and `CatalystAlignmentState` (not resolved, not implemented)

`resolve_catalyst_alignment()` (`forecasts/catalyst_alignment.py`) returns `NOT_ESTABLISHED` whenever `survival_assessment.cash_runway_months is None` — a single insufficient-evidence state, regardless of *why* the runway figure is absent. Two structurally different situations currently collapse into that one value:

1. **Genuinely unknown runway** — the underlying cash/burn facts were never established (`compute_cash_runway_months` had insufficient inputs).
2. **Self-funding** — `survival_assessment.is_self_funding is True`: the company's monthly free cash flow is non-negative, so there is no cash-burn clock to race against the catalyst date in the first place. This is a *known, established* fact, not an absence of evidence, yet it currently produces the identical `NOT_ESTABLISHED` output as case 1.

Neither of the two obvious "fixes" is acceptable without further review: fabricating an "infinite runway" (e.g. auto-resolving to `GROUNDED_CONSISTENT`) would manufacture certainty this mechanism was never designed to assert (self-funding as of `facts_as_of` is itself a point-in-time fact, not a forward guarantee — the same caveat `cash_runway_months` itself already carries), and silently waiving the alignment requirement for self-funding companies inside the classifier would be exactly the kind of undisclosed rule change §77 exists to prevent.

This RFC does **not** resolve this gap and does **not** change `resolve_catalyst_alignment()`'s implemented, tested, five-value contract. It is documented so a future classifier RFC addresses it explicitly rather than inheriting an unstated assumption. **Narrow recommendation for that future RFC to evaluate** (not adopted here): treat `CatalystAlignmentState = GROUNDED_CONSISTENT` in the classifier's own VALIDATED_ASYMMETRY conjunct as satisfied by `(CatalystAlignmentState = GROUNDED_CONSISTENT) OR (CatalystAlignmentState = NOT_ESTABLISHED AND survival_assessment.is_self_funding is True)` — an explicit, auditable disjunction living in the *classifier's* decision procedure (never inside `resolve_catalyst_alignment()` itself, which should keep answering only its own narrow question), that asserts nothing about future burn behavior and leaves the genuinely-unknown case (`is_self_funding` is `None` or `False` with no computable runway) blocking exactly as it does today.

## Decision

**PENDING — not yet approved.** This revision finalizes the classifier's design across all five classes, all inputs, and the full decision procedure. **No Phase 9 dependency remains anywhere in this design** — §3.5's resolution is fully Phase-8-scoped.

`PayoffAssessment` (§5) and `ConfirmabilityState`'s resolution function (§6) — the two implementation blockers named in Revision 5 — are now **implemented as production code** (Revision 6): `underwriting/payoff.py` and `forecasts/confirmability.py`, both with comprehensive tests, both merged onto `phase8/underwriting-forecasts-core` alongside this revision. Combined with the already-implemented `CatalystAlignmentState` (§8) and external-validation dimension aggregation (§9), and `MispricingState`/`SurvivalState` requiring no new implementation beyond simple, direct field reads, **every one of the classifier's five input dimensions now exists as real, tested code.**

**No implementation blocker remains for any of the five §35.3 classes.** What remains before the classifier itself (`ValidatedAsymmetryAssessment` schema, repository, and the §4 decision function) can be built is exclusively this RFC's own **approval** — the decision procedure in §4/§11 has not been approved, only designed — plus resolution of the two newly documented, narrower gaps in §14 (`OmittedRiskReview` resolution tracking) and §15 (self-funding vs. genuinely-unknown runway), neither of which blocks any of the five classes outright but both of which affect the honesty of, respectively, the `VALIDATED_ASYMMETRY` ceiling gate and the `CatalystAlignmentState` conjunct for self-funding companies specifically. Implementation of the classifier itself should not proceed until this RFC is approved.
