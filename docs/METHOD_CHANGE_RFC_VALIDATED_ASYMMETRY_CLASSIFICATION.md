# METHOD CHANGE RFC — Validated-Asymmetry Classification Decision Procedure

**Status:** DRAFT — NOT APPROVED. Does not modify `docs/ENGINE_SPEC.md`.
**Methodology version:** proposes an addition under `methodology_v2.2` (§35.3), pending approval.
**Scope:** the deterministic decision procedure that maps survival, external-validation, mispricing, payoff-asymmetry and confirmability states onto exactly one of §35.3's five `ValidatedAsymmetryClass` outcomes. Does not propose any new evidence-collection mechanism, scoring formula for any individual dimension beyond what is stated here, or any change to §35.1/§35.2's own qualitative requirements.

This RFC exists because `docs/ENGINE_SPEC.md` §35.3 states the five output classes, their qualitative definitions, and several hard prohibitions ("do not mechanically multiply... unless RFC-supported calibration," "large theoretical upside... must not promote," "cannot substitute for the underlying fact," "poor investment if... already priced in") — but **no decision procedure exists anywhere in the canonical spec** mapping concrete input states onto one of the five classes. Per §77, "validated-asymmetry methodology" may not be autonomously defined by Claude Code; this is a first definition of the missing decision procedure, submitted for review before any classifier code is written (`docs/PHASE_8_UNDERWRITING_FORECASTS_CORE_CHECKPOINT.md` §5.1 tracks this as the sole remaining blocker on the Phase 8 deterministic core).

## Problem

`InMemoryValidatedAsymmetryAssessmentRepository` (not yet built) would need a `classification` field, but nothing today can independently re-derive that field from its five input dimensions the way every other derived field in this codebase is independently re-derived at storage time (`delay_status`, `SIMPLE_RANDOM_HASH_V1` recomputation, etc.). Without a decision procedure, a classifier constructor would have to accept `classification` as an arbitrary caller-supplied enum value with no way to check it — exactly the "constructor that permits callers to arbitrarily assign one of the five classification outputs" the Phase 8 kickoff explicitly forbade.

## Evidence / rationale

The five classes' own definitions (§35.3, quoted in `docs/ENGINE_SPEC.md`) already imply a partial ordering and several hard gates:

- `BROKEN_OR_UNDERMINED`: "survival, accounting, governance or thesis-integrity problems overwhelm the apparent upside" — implies survival/reality failure dominates every other input.
- `VALIDATED_ASYMMETRY`: requires survival "acceptable," "independent evidence materially supports the thesis," upside "meaningfully asymmetric," AND "price/expectations still appear to understate the evidence" — four independently necessary conditions, all stated conjunctively in the spec's own prose.
- `EMERGING_VALIDATION`: validation "appearing but... incomplete, economically small, concentrated in one validator, or too early" — a strictly weaker validation state than `VALIDATED_ASYMMETRY`'s, with no stated requirement about mispricing.
- `UNVALIDATED_OPTIONALITY`: "large theoretical upside exists, but independent real-world validation is insufficient."
- `LOTTERY_NARRATIVE`: "driven mainly by TAM, story... without adequate evidence that the probability distribution has improved" — the weakest validation state, effectively none.

This RFC's proposed procedure is a direct, literal formalization of these five definitions into a total function, not a new economic theory.

## Proposed change

### Exact classifier input state

Five discretized dimensions. Each reuses an existing canonical enum/value object wherever one exists (per the Phase 8 kickoff's explicit instruction) and is derived from an existing, already-approved Phase 5/6/8 record — no new evidence-collection mechanism is proposed.

| Dimension | Values | Derived from |
|---|---|---|
| `SurvivalState` | `PASS, WATCH, FAIL, UNKNOWN` | The existing `SurvivalStatus` enum (§35.1, `research/survival.py`) on the referenced `SurvivalAssessment`, reused verbatim. |
| `ValidationState` | `NONE, WEAK, MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE, UNKNOWN` | Derived from the referenced `ExternalValidationAssessment`'s `ValidatorRelationship`s (§35.2, `research/validation.py`) — see "External-validation state derivation" below. `UNKNOWN` = the component was never assessed at all (mirrors `ResearchSynthesis.ComponentStatus.NOT_ASSESSED`); this is distinct from `NONE` (assessed, zero qualifying relationships found). |
| `MispricingState` | `APPEARS_MISPRICED, APPEARS_PRICED_IN, UNDERIDENTIFIED, NOT_ASSESSED` | Derived from the referenced `ExpectationsInterpretation` (§33.3, `research/expectations.py`) — see "Mispricing state derivation" below. |
| `PayoffState` | `FAVORABLE_ASYMMETRY, SYMMETRIC_OR_UNFAVORABLE` | An explicit, separately-asserted qualitative read of the referenced `ScenarioSet` (§36, this Phase 8 slice) — **derivation left open, see "Open sub-question 1" below.** Never a numeric expected-value formula (this RFC explicitly declines to compute one — see "Alternative explanations / risks"). |
| `ConfirmabilityState` | `CONFIRMABLE, NOT_CONFIRMABLE` | Structural, deterministic: `CONFIRMABLE` iff at least one `Forecast` or `ExpectedEvent` (§37-38, this Phase 8 slice) references the same `scenario_set_id` with a stated `resolution_rule`/definite timing. No new object is created to represent "confirmability" — it is owned jointly by `ScenarioSet`'s own linked `Forecast`/`ExpectedEvent` records, exactly the objects this Phase 8 slice already built. See "Confirmability ownership" below. |

**A classification attempt is well-formed only if a `SurvivalAssessment` with `SurvivalState != UNKNOWN` AND a `ScenarioSet` are both referenced.** These two are the minimum floor: every one of the five output classes presupposes the candidate has already been assessed for survival at all, and presupposes some payoff/optionality profile exists to classify in the first place.

### The five canonical output classes

Reused verbatim from `docs/ENGINE_SPEC.md` §35.3, unchanged: `VALIDATED_ASYMMETRY`, `EMERGING_VALIDATION`, `UNVALIDATED_OPTIONALITY`, `LOTTERY_NARRATIVE`, `BROKEN_OR_UNDERMINED`. This RFC adds no sixth class.

### Whether classification may be produced when required evidence is incomplete

**No, for the two floor requirements above.** If `SurvivalState = UNKNOWN` or no `ScenarioSet` is referenced, the classifier **refuses to construct any `ValidatedAsymmetryAssessment` record at all** — this is a construction-time refusal (`ValueError`, matching every other "not yet constructible" precedent in this codebase, e.g. a `ScenarioSet` cannot be built before its required `causal_analysis_id` exists), never a stored record with a placeholder/`UNKNOWN`-flavored classification value.

For every other dimension, `UNKNOWN`/`NOT_ASSESSED`/`UNDERIDENTIFIED` are legitimate, informative input values that a classification **can** be produced from — they simply route through the decision procedure like any other value (see the decision list below). An absent `ExternalValidationAssessment`, for instance, is not a blocker; it is `ValidationState = UNKNOWN`, which the decision list below routes to `UNVALIDATED_OPTIONALITY` alongside `WEAK` — a real, informative conclusion ("insufficient validation," which is true whether validation was attempted and found weak, or never attempted at all).

### Distinction between "not validated" and "cannot currently be determined"

This is the central epistemic distinction this RFC enforces structurally, not just by convention:

- **"Not validated"** is a real, confidently stored classification: `UNVALIDATED_OPTIONALITY`, `LOTTERY_NARRATIVE`, and `BROKEN_OR_UNDERMINED` are all first-class, storable conclusions that the thesis is NOT (yet, or ever) a `VALIDATED_ASYMMETRY`. A stored `ValidatedAsymmetryAssessment` with one of these classes IS a decision procedure's confident output given the evidence actually available.
- **"Cannot currently be determined"** is the **absence of any `ValidatedAsymmetryAssessment` record** for that candidate — never a stored value, never a sixth enum member, never a class silently standing in for "unknown." The refusal gate above is the sole mechanism for this: if the floor inputs do not exist, no assessment is constructed, full stop.

### Whether any input combinations are invalid rather than classifiable

Yes, two, both handled as construction-time refusals (no record produced), distinct in kind from each other:

1. **Missing-input refusal** (an epistemic floor, not a taxonomy judgment): `SurvivalState = UNKNOWN` or no `ScenarioSet` referenced.
2. **Taxonomy-inapplicable refusal**: `PayoffState = SYMMETRIC_OR_UNFAVORABLE`. All five classes' own definitions presuppose the candidate presents *some* asymmetric-optionality profile (`VALIDATED_ASYMMETRY`/`EMERGING_VALIDATION`/`UNVALIDATED_OPTIONALITY`/`LOTTERY_NARRATIVE` all explicitly require "upside"/"optionality," and `BROKEN_OR_UNDERMINED` is reserved for survival/governance failure, not payoff shape) — this five-state taxonomy is defined for candidates already routed here as asymmetric-optionality candidates by upstream research triage; a symmetric-or-unfavorable payoff profile reaching the classifier anyway indicates a routing problem upstream, not a fact this taxonomy has a slot for. **Exception:** `SurvivalState = FAIL` still classifies as `BROKEN_OR_UNDERMINED` regardless of `PayoffState`, since survival/governance failure overwhelms the payoff question entirely (§35.3's own framing) — see Rule R1 below, checked before the payoff-shape refusal.

### Precedence / order of gates — the decision procedure

Evaluated as an ordered decision list; the first matching rule determines the outcome (equivalent to a decision table — see "Proof of totality" below for why exactly one rule always fires over the well-formed input domain).

```
ENTRY GATES (construction-time refusal; no ValidatedAsymmetryAssessment is produced):
  G1: SurvivalState == UNKNOWN, or no SurvivalAssessment referenced       -> REFUSE
  G2: no ScenarioSet referenced                                          -> REFUSE

CLASSIFICATION RULES (evaluated in this exact order):
  R1: SurvivalState == FAIL                                              -> BROKEN_OR_UNDERMINED
  R2: PayoffState == SYMMETRIC_OR_UNFAVORABLE                            -> REFUSE (taxonomy inapplicable)
  R3: SurvivalState == PASS
      AND ValidationState == MEANINGFUL_MULTI_SOURCE
      AND MispricingState == APPEARS_MISPRICED
      AND ConfirmabilityState == CONFIRMABLE                             -> VALIDATED_ASYMMETRY
  R4: ValidationState in {MEANINGFUL_MULTI_SOURCE, MEANINGFUL_SINGLE_SOURCE}
      (R3 did not fire)                                                  -> EMERGING_VALIDATION
  R5: ValidationState in {WEAK, UNKNOWN}                                 -> UNVALIDATED_OPTIONALITY
  R6: ValidationState == NONE                                            -> LOTTERY_NARRATIVE
```

Plain-language reading of each rule's effect:

- **R1 (survival gate, absolute):** a failed survival/reality gate overwhelms every other input — matches §35.1's "strong upside never overrides a failed survival/reality gate," generalized to the full classification, and directly implements `BROKEN_OR_UNDERMINED`'s own definition.
- **R2 (payoff floor):** without a favorable asymmetric payoff read, none of the four optionality-shaped classes apply and this taxonomy has nothing to say (see "Whether any input combinations are invalid" above).
- **R3 (the only path to the top bucket, fully conjunctive):** `VALIDATED_ASYMMETRY` requires ALL of: survival exactly `PASS` (not merely `WATCH`); validation from multiple independent sources (not one); mispricing that genuinely still appears to understate the evidence (not priced-in, not underidentified, not unassessed); AND a stated way to confirm/resolve the thesis. Dropping any single one of these four conditions is sufficient to prevent `VALIDATED_ASYMMETRY` — this directly implements §35.3's own four-part conjunctive definition and is deliberately narrow, not calibrated toward producing more `VALIDATED_ASYMMETRY` outcomes.
- **R4:** meaningful validation exists (single- or multi-source) but `R3`'s full conjunction did not hold — most commonly because survival is only `WATCH`, because mispricing is not confirmed (`APPEARS_PRICED_IN`/`UNDERIDENTIFIED`/`NOT_ASSESSED`), or because the thesis is not currently confirmable. This is exactly `EMERGING_VALIDATION`'s own definition: real but not-yet-decisive validation, `EMERGING_VALIDATION` remains "researchable" precisely because one of survival/mispricing/confirmability has not yet caught up with real validation evidence (§35.3: "remains researchable so the engine can identify opportunities before validation becomes fully obvious").
- **R5/R6:** among candidates that already cleared the payoff floor (R2) and are not failed on survival (R1), the remaining distinction is purely how much independent validation exists: `WEAK`/`UNKNOWN` (attempted or unassessed, insufficient) is `UNVALIDATED_OPTIONALITY`; `NONE` (no independent validation evidence exists at all) is `LOTTERY_NARRATIVE`. This distinction — attempted-but-insufficient vs. no-attempt-at-all — is itself a proposed calibration choice; see "Open sub-question 3."

### Survival-gate effects

Exactly two: (1) `FAIL` routes directly to `BROKEN_OR_UNDERMINED` regardless of every other input (R1); (2) anything other than exactly `PASS` (i.e., `WATCH`) makes `VALIDATED_ASYMMETRY` structurally unreachable via R3's conjunction, without otherwise changing which of R4/R5/R6 applies.

### External-validation effects

Drives the entire choice among `VALIDATED_ASYMMETRY`/`EMERGING_VALIDATION`/`UNVALIDATED_OPTIONALITY`/`LOTTERY_NARRATIVE` once R1/R2 have not fired — see R3-R6. **External-validation state derivation** (proposed, not yet approved as its own sub-rule — see "Open sub-question 2"): a `ValidatorRelationship` "qualifies" toward validation strength only if `current_status == ACTIVE` and `economic_exposure in {MEDIUM, HIGH}` (§35.2's own framing question — "what do they stand to lose if they are wrong" — is answered by `economic_exposure`, not by identity/prestige fields). Among qualifying relationships, count the number of **distinct, non-`None`** `validator_independence_group` values (a `None` independence group is never counted as establishing independence, matching §9.1/§35.2's de-duplication requirement — "one validator in several roles != several independent validators"): zero qualifying relationships → `NONE`; qualifying relationships all sharing one group (or `None` group) → `MEANINGFUL_SINGLE_SOURCE`; two or more distinct non-`None` groups → `MEANINGFUL_MULTI_SOURCE`; any non-qualifying relationship evidence exists (e.g., only reputational/passive signals, or `economic_exposure` `LOW`/`UNKNOWN`) but zero qualifying ones → `WEAK`; the `ExternalValidationAssessment` component itself was never assessed at all (no record referenced) → `UNKNOWN`.

### Mispricing states

Reuses the existing `ExpectationsInterpretation`'s own fields (`research/expectations.py`) directly — no new schema:

- `APPEARS_MISPRICED`: `treated_as_meaningful_market_expectation` is `True` AND `potential_mismatch_note` is populated (the existing object's own invariant already requires this combination to be internally consistent).
- `APPEARS_PRICED_IN`: `treated_as_meaningful_market_expectation` is `True` AND `potential_mismatch_note` is `None`.
- `UNDERIDENTIFIED`: `treated_as_meaningful_market_expectation` is `False` because `identifiability_status`/`model_applicability` do not clear the existing meaningfulness bar (covers `UNDERIDENTIFIED`, `MODEL_INAPPLICABLE`, and a non-meaningful `PARTIALLY_IDENTIFIED` reading alike — this RFC does not further subdivide that existing property).
- `NOT_ASSESSED`: no `ExpectationsInterpretation` referenced at all.

### Treatment of mispricing = UNDERIDENTIFIED

**`VALIDATED_ASYMMETRY` is structurally unreachable whenever `MispricingState != APPEARS_MISPRICED`** — this includes `UNDERIDENTIFIED` and `NOT_ASSESSED` exactly the same as `APPEARS_PRICED_IN`. This directly answers the open question the Phase 8 design note (§10.1.2) explicitly declined to decide unilaterally: `VALIDATED_ASYMMETRY`'s own definition requires "price/expectations still appear to understate the evidence" — a claim that cannot be honestly made when the mispricing question itself is `UNDERIDENTIFIED`/unassessed, any more than when it is affirmatively `APPEARS_PRICED_IN`. Such a candidate instead falls to R4 (`EMERGING_VALIDATION`) if validation is otherwise meaningful, or R5/R6 otherwise.

### Payoff/asymmetry state

Owned by the `ScenarioSet` (§36, already built this Phase 8 slice) but **this RFC deliberately does not propose a formula deriving `PayoffState` from `ScenarioBranch` ranges** — see "Open sub-question 1." Whatever future mechanism supplies this value, it is a required, binary, structural input to the decision procedure above (`FAVORABLE_ASYMMETRY` vs `SYMMETRIC_OR_UNFAVORABLE`), never a numeric expected-value scalar (this RFC does not compute one, consistent with §36's "use ranges rather than false precision" and the Phase 8 design note's own flagged tension about probability-weighted EV reintroducing false precision).

### Confirmability state: what it means and which object owns it

"Confirmable" means: the thesis has at least one already-stored, falsifiable, dated commitment that could resolve it — structurally, at least one `Forecast` or `ExpectedEvent` (§37-38, already built this Phase 8 slice) references the same `scenario_set_id`. No new "Confirmability" or "Catalyst" object is proposed; ownership is exactly the existing `Forecast`/`ExpectedEvent` records this Phase 8 slice already implemented, linked by the existing `scenario_set_id` field both already carry. This is a purely structural (count > 0) check, not a semantic judgment about whether the *specific* forecast/event is a *good* catalyst — that qualitative judgment, if ever needed, remains out of scope for this RFC.

### Examples covering boundary cases

| # | SurvivalState | ValidationState | MispricingState | PayoffState | ConfirmabilityState | Result | Rule |
|---|---|---|---|---|---|---|---|
| 1 | `FAIL` | `MEANINGFUL_MULTI_SOURCE` | `APPEARS_MISPRICED` | `FAVORABLE_ASYMMETRY` | `CONFIRMABLE` | `BROKEN_OR_UNDERMINED` | R1 — survival failure overrides even a maximally strong profile everywhere else. |
| 2 | `PASS` | `MEANINGFUL_MULTI_SOURCE` | `APPEARS_MISPRICED` | `FAVORABLE_ASYMMETRY` | `CONFIRMABLE` | `VALIDATED_ASYMMETRY` | R3 — every one of the four conjuncts holds. |
| 3 | `WATCH` | `MEANINGFUL_MULTI_SOURCE` | `APPEARS_MISPRICED` | `FAVORABLE_ASYMMETRY` | `CONFIRMABLE` | `EMERGING_VALIDATION` | R4 — otherwise-maximal profile, but survival is only `WATCH`, so R3 fails on its first conjunct alone. |
| 4 | `PASS` | `MEANINGFUL_MULTI_SOURCE` | `UNDERIDENTIFIED` | `FAVORABLE_ASYMMETRY` | `CONFIRMABLE` | `EMERGING_VALIDATION` | R4 — the specific case this RFC's kickoff asked to resolve explicitly: `UNDERIDENTIFIED` mispricing blocks `VALIDATED_ASYMMETRY` even with otherwise-maximal validation/survival/confirmability. |
| 5 | `PASS` | `MEANINGFUL_MULTI_SOURCE` | `APPEARS_PRICED_IN` | `FAVORABLE_ASYMMETRY` | `CONFIRMABLE` | `EMERGING_VALIDATION` | R4 — directly implements §35.3's "strong validation does not imply a good investment if the evidence is already priced in": real validation is preserved as a fact, but the top bucket is withheld. |
| 6 | `PASS` | `MEANINGFUL_MULTI_SOURCE` | `APPEARS_MISPRICED` | `FAVORABLE_ASYMMETRY` | `NOT_CONFIRMABLE` | `EMERGING_VALIDATION` | R4 — an otherwise-maximal profile with no stated way to resolve the thesis stays in the research queue rather than the highest-confidence bucket. |
| 7 | `PASS` | `MEANINGFUL_SINGLE_SOURCE` | `APPEARS_MISPRICED` | `FAVORABLE_ASYMMETRY` | `CONFIRMABLE` | `EMERGING_VALIDATION` | R4 — single-source validation is explicitly named in §35.3's own `EMERGING_VALIDATION` definition ("concentrated in one validator"). |
| 8 | `PASS` | `WEAK` | `APPEARS_MISPRICED` | `FAVORABLE_ASYMMETRY` | `CONFIRMABLE` | `UNVALIDATED_OPTIONALITY` | R5 — "large theoretical upside exists, but independent real-world validation is insufficient," verbatim. |
| 9 | `PASS` | `UNKNOWN` | `NOT_ASSESSED` | `FAVORABLE_ASYMMETRY` | `NOT_CONFIRMABLE` | `UNVALIDATED_OPTIONALITY` | R5 — an unassessed validation component is treated the same as an assessed-and-weak one: both mean "insufficient," never silently upgraded for having simply never been checked. |
| 10 | `PASS` | `NONE` | `APPEARS_MISPRICED` | `FAVORABLE_ASYMMETRY` | `CONFIRMABLE` | `LOTTERY_NARRATIVE` | R6 — real mispricing and confirmability cannot rescue a candidate with zero independent validation; asymmetric upside plus zero corroboration is the textbook `LOTTERY_NARRATIVE`. |
| 11 | `PASS` | `MEANINGFUL_MULTI_SOURCE` | `APPEARS_MISPRICED` | `SYMMETRIC_OR_UNFAVORABLE` | `CONFIRMABLE` | *(refused — no record)* | R2 — the taxonomy does not apply to a fairly-priced, well-validated, non-asymmetric business; this is not `LOTTERY_NARRATIVE`, `UNVALIDATED_OPTIONALITY`, or any other class — it is simply out of scope for this classifier. |
| 12 | `UNKNOWN` | `MEANINGFUL_MULTI_SOURCE` | `APPEARS_MISPRICED` | `FAVORABLE_ASYMMETRY` | `CONFIRMABLE` | *(refused — no record)* | G1 — survival was never actually assessed; "cannot currently be determined" is the absence of a record, never a stored guess. |

### Proof/check that every valid combination maps to exactly one outcome

**Claim:** for every well-formed input tuple (one that passes G1/G2), exactly one of R1-R6 fires.

**Proof sketch (by case split on the tuple, matching how an implementation would exhaustively test this):**

1. `SurvivalState` has exactly 3 remaining values after G1 excludes `UNKNOWN`: `{PASS, WATCH, FAIL}`. If `SurvivalState = FAIL`, R1 fires and no later rule is reached (R1 is checked first) — 1 outcome.
2. If `SurvivalState != FAIL` (i.e., `PASS` or `WATCH`), R1 does not fire; the tuple proceeds to R2. `PayoffState` has exactly 2 values (`FAVORABLE_ASYMMETRY`, `SYMMETRIC_OR_UNFAVORABLE`) after G2 guarantees a `ScenarioSet` exists to have a `PayoffState` at all. If `PayoffState = SYMMETRIC_OR_UNFAVORABLE`, R2 fires (refusal) — 1 outcome (no record).
3. If `PayoffState = FAVORABLE_ASYMMETRY` (and `SurvivalState in {PASS, WATCH}`), the tuple proceeds to R3. `ValidationState` has exactly 5 values: `{NONE, WEAK, MEANINGFUL_SINGLE_SOURCE, MEANINGFUL_MULTI_SOURCE, UNKNOWN}`. R3's conjunction can only hold when `ValidationState = MEANINGFUL_MULTI_SOURCE` (its other three conjuncts — `SurvivalState=PASS`, `MispricingState=APPEARS_MISPRICED`, `ConfirmabilityState=CONFIRMABLE` — further narrow within that one `ValidationState` value, but never widen it to another value). Two sub-cases:
   - a. `ValidationState = MEANINGFUL_MULTI_SOURCE` AND the other three conjuncts all hold → R3 fires — 1 outcome.
   - b. `ValidationState = MEANINGFUL_MULTI_SOURCE` but at least one other conjunct fails, OR `ValidationState = MEANINGFUL_SINGLE_SOURCE` → R3 does not fire (by the conjunction's own definition in case a, or trivially since R3 requires exactly `MEANINGFUL_MULTI_SOURCE` in case b); R4's condition (`ValidationState` in the two-element set) holds in both, so R4 fires — 1 outcome.
   - c. `ValidationState in {WEAK, UNKNOWN}` → R3 and R4 cannot fire (both require `ValidationState` in a set excluding these two values); R5 fires — 1 outcome.
   - d. `ValidationState = NONE` → R3, R4, R5 cannot fire (none of their `ValidationState` conditions include `NONE`); R6 fires — 1 outcome.

Since `{MEANINGFUL_MULTI_SOURCE, MEANINGFUL_SINGLE_SOURCE}`, `{WEAK, UNKNOWN}`, and `{NONE}` exactly partition `ValidationState`'s 5 possible values (no overlap, no omission — directly checkable against the enum's own closed definition), exactly one of R3/R4, R5, or R6 fires in step 3. Combined with steps 1-2, exactly one of {R1, R2 (refusal), R3, R4, R5, R6} fires for every well-formed input tuple. **QED.** An implementation should still add an exhaustive unit test enumerating all `3 (Survival, excl. FAIL handled separately) x 2 (Payoff) x 5 (Validation) x 4 (Mispricing) x 2 (Confirmability)` well-formed combinations (240, plus the 3-way `FAIL` case and the `UNKNOWN`/no-`ScenarioSet` refusal cases) and asserting each maps to exactly one of the six outcomes above — this proof is the specification that test would encode, not a substitute for writing it.

### Implications for the later Phase 9 Thesis/underwriting layer

`docs/ENGINE_SPEC.md` §39 already names `validated_asymmetry_class` as one of the `Thesis` object's fields, referencing this classification by value/id — no change to §39's field list is implied by this RFC. Once approved and implemented, a `ValidatedAsymmetryAssessment` becomes one more Phase 8 record a future Phase 9 `Thesis` assembly references by id (matching how it will reference `ScenarioSet`/`Forecast`/`ExpectedEvent` ids) — this RFC does not change the Phase 8/Phase 9 boundary already fixed by the approved Phase 8 design (`Thesis` assembly remains Phase 9 work). The refusal semantics above (no record when input is missing) mean a future `Thesis` object must itself decide how to represent "no `ValidatedAsymmetryAssessment` exists yet" for its own `validated_asymmetry_class` field (most likely: the field remains unset/`Optional` on an in-progress thesis, never defaulted to any of the five classes) — this is noted here as a dependency for that later design, not resolved by this RFC.

## Alternative explanations / risks

- **A numeric, probability-weighted expected-value formula was considered and rejected** for `PayoffState` (and for a possible sixth "how validated" score) because it would reintroduce exactly the false-precision risk §36 explicitly warns against ("use ranges rather than false precision") and would constitute an unapproved scoring formula in its own right (§77's "validated-asymmetry methodology," and implicitly "research ranking philosophy"). Leaving `PayoffState`'s derivation open (rather than inventing a threshold now) is deliberate under-specification, not an oversight — see "Open sub-question 1."
- **Collapsing `WEAK`/`UNKNOWN`/`NONE` validation into one bucket was considered and rejected** (would erase the real distinction between "validation attempted and found insufficient" and "no validation evidence exists at all," which matters for research prioritization — a `WEAK` candidate may have a specific, addressable evidence gap; a `NONE` candidate does not).
- **Risk: the qualifying-relationship threshold (`ACTIVE` + `economic_exposure >= MEDIUM`) could be too strict or too loose** — this is exactly the kind of calibration question §11 of the Phase 5 External Validation/Survival checkpoints already flagged as open, and this RFC inherits rather than resolves it (see "Open sub-question 2").
- **Risk: institutions/validators can be wrong together** (already flagged in the original V2.1 RFC, `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md`) — the independence-group de-duplication (requiring 2+ *distinct* groups for `MEANINGFUL_MULTI_SOURCE`) mitigates but does not eliminate this; a future review may want a stronger requirement (e.g., independence across *validator type*, not just `validator_independence_group`).
- **This RFC does not, and should not, optimize for producing more `VALIDATED_ASYMMETRY` outcomes.** R3's four-way conjunction is deliberately narrow; every ambiguous or partially-qualifying case (R4) resolves to a lower-confidence bucket, never the top one, matching the explicit kickoff instruction.

### Open sub-questions (not resolved by this RFC; flagged for reviewer decision)

1. **`PayoffState` derivation.** How does a `FAVORABLE_ASYMMETRY`/`SYMMETRIC_OR_UNFAVORABLE` read get produced from a `ScenarioSet`'s branch ranges? Options include: (a) an explicit, separately-asserted analyst/LLM judgment field (schema-constrained, like every other qualitative role in this codebase), never derived from the ranges by formula; (b) a structural, non-numeric heuristic (e.g., "does the bull branch's `valuation_range` lower bound exceed the base branch's upper bound by more than the base-to-bear gap" — still a threshold, still needs a number); (c) leave payoff-asymmetry judgment entirely to the human decision layer (§40-41) and never automate this dimension, in which case R2/R3's `PayoffState` conjunct would need to come from a required human input rather than a Phase 5-8 component. This RFC recommends (a) as the least assumption-laden option consistent with every other qualitative Phase 5 role, but does not decide it.
2. **The qualifying-relationship threshold for `ValidationState`.** Is `economic_exposure in {MEDIUM, HIGH}` + `current_status == ACTIVE` the right floor, or should `diligence_depth`/`domain_relevance` also gate qualification? Should a `TERMINATED` relationship with strong historical economic exposure count for anything (e.g., as `WEAK` rather than not counting at all)?
3. **The `WEAK`/`UNKNOWN` -> `UNVALIDATED_OPTIONALITY` vs. `NONE` -> `LOTTERY_NARRATIVE` split (R5 vs. R6).** Reasonable reviewers could instead route `UNKNOWN` (never assessed) toward "cannot currently be determined" (no record) rather than a stored `UNVALIDATED_OPTIONALITY` — this RFC chose the stored-classification reading because §35.3 does not carve out an "unassessed" exception for `UNVALIDATED_OPTIONALITY`'s own definition, but flags this explicitly as a debatable call.
4. **Near-term vs. long-horizon confirmability** (§81.13) is deliberately **not** used to distinguish outcomes in this RFC's decision procedure (both fold into a single `CONFIRMABLE` value) — per `target_architecture.md`'s explicit "these are separate dimensions... do not become new investment scores automatically." A future review may want horizon-length to matter for classification, not just for evaluation context; this RFC does not propose that.

## Historical cases affected

None yet — no `ValidatedAsymmetryAssessment` has ever been produced by this codebase (the classifier does not exist). §81.17's required adversarial test family "prestigious validator with poor economics" and "unnamed counterparty with real contractual economics" become directly testable against this decision procedure once implemented (a prestigious-but-`LOW`-economic-exposure relationship does not qualify toward `ValidationState`; an unnamed counterparty with `HIGH` economic exposure and source-grounded contractual evidence does, per §9.1's own "unnamed counterparty may receive economic-validation credit... but no prestige/identity credit").

## Expected benefit

A deterministic, auditable, provably-total classification procedure replaces what would otherwise be an unconstrained, arbitrary-assignment constructor — directly satisfying the Phase 8 kickoff's requirement and closing the last blocking gap identified in the Phase 8 design note (§10.1) and checkpoint (§5.1). Every classification becomes independently re-derivable and re-verifiable at repository-storage time, matching the defense-in-depth pattern already established for every other derived field in this codebase (`delay_status`, `SIMPLE_RANDOM_HASH_V1` recomputation).

## Potential failure mode

- The R3 conjunction, or the R5/R6 split, may prove miscalibrated once real cases are run through it (too strict, admitting almost nothing to `VALIDATED_ASYMMETRY`; or too generous in some dimension) — per the Validation requirement below, this must be evaluated out-of-sample before being trusted for research prioritization, not assumed correct because it is internally consistent.
- The three open sub-questions above, if resolved incorrectly, could systematically misclassify a whole category of candidate (e.g., an overly strict `PayoffState` derivation could make `VALIDATED_ASYMMETRY` unreachable in practice).

## Simple baseline comparison

The simplest possible alternative — a single weighted/multiplied composite score across the five dimensions — is exactly what §35.3 explicitly forbids without RFC-supported calibration evidence ("do not mechanically multiply these into one score"). This RFC's decision-list/gate structure is the simpler-than-a-learned-model, more-interpretable-than-a-composite-score baseline itself; there is no simpler *structured* alternative to compare against other than "no classifier at all" (the current state) or "an arbitrary caller-supplied enum" (explicitly forbidden by the Phase 8 kickoff).

## Validation results

No empirical or out-of-sample validation results exist as of this RFC, matching the same three-stage distinction the V2.2 RFC (`docs/METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`) already established for this codebase:

1. **Design approval (this RFC, now)** — a governance judgment about what decision procedure should be built, not an empirical result.
2. **Implementation verification (once built)** — golden/regression tests proving the implemented classifier actually satisfies this decision procedure exactly (the exhaustive enumeration described under "Proof of totality" above), not that the procedure itself is a good investment rule.
3. **Empirical / out-of-sample validation (Phase 11)** — per §81.15, whether this classification actually improves calibration, decision quality, or opportunity capture versus a simpler baseline (or versus no classifier at all) can only be measured once real decisions and outcomes accumulate. This RFC's decision procedure must be revisited, simplified, or discarded per §11's own instruction ("components that fail to improve precision, calibration, drawdown avoidance, or opportunity capture should be simplified or removed") if Phase 11 evaluation does not support it.

## Hidden-test result

Not yet run. Any hidden set exposed while evaluating this classifier must be recorded and retired per `docs/ENGINE_SPEC.md` §81.7.

## Decision

**PENDING — not yet approved.** This RFC is submitted alongside the Phase 8 deterministic-core implementation (`phase8/underwriting-forecasts-core`) for review. No `ValidatedAsymmetryAssessment` schema, repository, or classifier function has been implemented; `docs/ENGINE_SPEC.md` §35.3 remains unchanged. Implementation of the classifier itself should not proceed until this RFC (or a revised version resolving the open sub-questions above) is approved.
