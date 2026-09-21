# METHOD CHANGE RFC — External Validation Evidence Taxonomy (§35.2 gap)

**Status:** DRAFT — NOT APPROVED. Does not modify `docs/ENGINE_SPEC.md`.
**Methodology version:** proposes an addition under `methodology_v2.2` (§9.1, §35.2), pending approval.
**Scope:** a small, additive extension to `ValidatorRelationship` (`src/investment_engine/research/validation.py`) closing a representational gap identified while drafting `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md`. Does not change §35.1/§35.3, does not change the existing `AssessmentLevel` components, does not touch survival, mispricing, scenario, or forecast schemas. No production code is written by this RFC — it is a design proposal only.

## Problem

`docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` needs to distinguish "meaningful" external validation from "weak" validation to drive its `ValidationState` dimension. Doing so requires answering a question Phase 5 does not currently represent as structured data: **what *kind* of relationship is this, and does that kind constitute independent evidence the thesis is real, or does it constitute the company's own stakeholders continuing to believe in themselves?**

`ENGINE_SPEC.md` §35.2 already states this qualitatively, in its own prose, as an ordinal ladder and a set of category distinctions:

> "passive ownership << active specialist ownership; historical backing << meaningful current exposure; pilot < deployment < signed contract < non-cancellable commitment; one validator in several roles != several independent validators; prestige without underlying evidence = weak/unknown validation."

But `ValidatorRelationship.relationship_type` (`validation.py:141`) is a **free-text string with no controlled vocabulary**. Nothing in Phase 5's schema can distinguish, in a checkable way:

- an independent customer's non-cancellable production contract, from
- a strategic/technical partner's pilot, from
- an investor's continued capital participation, from
- a regulatory/certification body's approval, from
- an affiliated or economically conflicted party's endorsement.

Attempting to invent this distinction inside the Phase 8 classifier (as an earlier draft of the classification RFC did, gating on `economic_exposure`/`current_status`/`domain_relevance` alone) would let a company backed only by its own investors — with no independent commercial or technical proof — reach the same `ValidationState` as one with a genuinely independent, non-cancellable customer contract, provided both happen to carry the same `economic_exposure`/`domain_relevance` ratings. §35.2 explicitly warns against exactly this ("prestigious investors may select better companies rather than causally improve outcomes," from the original V2.1 RFC's own risk list). This is a §35.2 methodology gap, not a §35.3 one, and per §77 must not be resolved unilaterally inside the classifier.

## Evidence / rationale

Every field this RFC proposes is a direct, literal transcription of something §35.2's own prose already asserts conceptually but does not yet make checkable:

| §35.2 prose | Current Phase 5 representation | Gap |
|---|---|---|
| "pilot < deployment < signed contract < non-cancellable commitment" | None — `relationship_type` free text | No ordinal commitment ladder exists |
| "passive ownership << active specialist ownership" | None | No category distinguishing ownership types |
| "historical backing << meaningful current exposure" | `recency: AssessmentLevel` exists but is not tied to a category | Recency alone doesn't distinguish *what kind* of exposure is current |
| implicit: customer/commercial vs. investor/financing vs. regulatory vs. affiliated | None | No category field at all |
| "one validator in several roles != several independent validators" | `validator_independence_group` (already built, works correctly) | No gap here — cited for completeness |

## Proposed change

Two small, additive, closed enums on `ValidatorRelationship`, plus one derived, read-only property. No existing field is removed or renamed; every existing test and consumer of `ValidatorRelationship` continues to work unchanged (both new fields would need sensible defaults or a migration note if implemented — see "Implementation note" below).

### `RelationshipCategory` (closed enum, 6 members)

```
INDEPENDENT_CUSTOMER_OR_COMMERCIAL     -- a customer, buyer, or commercial counterparty with no
                                          ownership/financing stake in the company
STRATEGIC_OR_TECHNICAL_PARTNER         -- a partner validating the product/technology specifically
                                          (co-development, licensing, technical integration),
                                          distinct from a pure commercial buyer
FINANCING_OR_INVESTOR                  -- equity/debt capital participation of any kind (VC, PE,
                                          strategic investor, lender) -- inherently NOT independent
                                          of the company's own success
REGULATORY_OR_THIRD_PARTY_CERTIFICATION -- a regulator, standards body, or independent certifying
                                          authority
AFFILIATED_OR_ECONOMICALLY_CONFLICTED  -- board members, related parties, or any counterparty whose
                                          own interests are already aligned with the company's, per
                                          §81.10's "validator incentives/conflicts" requirement
UNCATEGORIZED                          -- explicit "not yet categorized" state; never silently
                                          defaulted to any of the above
```

### `CommitmentStrength` (closed, ordinal enum, applicable primarily to commercial/partner relationships)

```
EXPRESSED_INTEREST_OR_PASSIVE   -- e.g. passive ownership, an NDA, expressed interest with no
                                   binding commitment
PILOT_OR_TRIAL                  -- a pilot, trial, or proof-of-concept engagement
DEPLOYMENT                      -- live, operational deployment/usage without a long-term binding
                                   contract
SIGNED_CONTRACT                 -- a signed, binding commercial agreement, cancellable on
                                   ordinary terms
NON_CANCELLABLE_COMMITMENT       -- a binding, non-cancellable (or effectively so, e.g. heavy
                                   termination penalty) commitment
NOT_APPLICABLE                  -- the relationship category does not admit a commitment-strength
                                   reading at all (e.g. REGULATORY_OR_THIRD_PARTY_CERTIFICATION,
                                   AFFILIATED_OR_ECONOMICALLY_CONFLICTED) -- never coerced into one
                                   of the above
UNKNOWN                         -- genuinely not established; never defaulted
```

Directly transcribes §35.2's own ladder (`EXPRESSED_INTEREST_OR_PASSIVE < PILOT_OR_TRIAL < DEPLOYMENT < SIGNED_CONTRACT < NON_CANCELLABLE_COMMITMENT`), with `NOT_APPLICABLE`/`UNKNOWN` as legitimate, non-defaulted terminal states (§3.3) rather than forcing every relationship onto a ladder that doesn't apply to it.

### What each category actually validates (required documentation, per the kickoff's "what each category actually validates" instruction — not a scoring rule, a semantic clarification)

- **`INDEPENDENT_CUSTOMER_OR_COMMERCIAL`** validates: the product/service is real, someone unrelated to the company is willing to pay for or use it. Does **not** validate the company's own financial health, survival, or that the arrangement is economically favorable to the company (§81.10's own explicit warning: a large customer contract can validate product reality while creating poor margins).
- **`STRATEGIC_OR_TECHNICAL_PARTNER`** validates: sophisticated technical/domain due diligence occurred and a knowledgeable counterparty chose to integrate/co-develop. Does **not** validate commercial demand or pricing power.
- **`FINANCING_OR_INVESTOR`** validates: a capital provider was willing to fund the company at some point, and (if `current_status=ACTIVE` and exposure is real) continues to be. Does **not** constitute independent evidence the underlying business thesis is correct — the investor's interest is already aligned with a favorable outcome, which is precisely why §35.2 and the original V2.1 RFC single this category out as a known confound ("prestigious investors may select better companies rather than causally improve outcomes"). This category should **never**, by itself, drive a `ValidationState` above the "weak/insufficient" tier no matter how large `economic_exposure` is — economic exposure measures how much the validator has at stake, not whether their continued backing is independent evidence of anything beyond their own prior decision to invest.
- **`REGULATORY_OR_THIRD_PARTY_CERTIFICATION`** validates: an independent, typically non-economically-interested authority reached a specific, usually narrow, factual conclusion (e.g., a product meets a stated standard). Does **not** validate commercial viability.
- **`AFFILIATED_OR_ECONOMICALLY_CONFLICTED`** validates: nothing, independently — the term exists precisely to *record* a relationship that must be visible (§81.10) while structurally excluding it from ever counting as independent evidence.
- **`UNCATEGORIZED`** validates: nothing yet — an honest "not yet classified" state, never silently treated as any of the above.

### Independence / conflict, domain relevance, evidence directness

No change proposed — these already exist and already work as intended (`validator_independence_group`, `domain_relevance`, `evidence_directness`). This RFC only adds the missing *category*/*commitment-strength* axes; it does not duplicate or replace any existing `AssessmentLevel` component.

## What this RFC explicitly does NOT do (scope discipline, "without overengineering")

- Does not propose a scoring formula combining category + commitment strength + the existing `AssessmentLevel` fields into a single number. That remains §35.2/§35.3's own explicit prohibition, and combining these into a `ValidationState` for the classifier is the Phase 8 classification RFC's job, not this one.
- Does not propose sub-categorizing `FINANCING_OR_INVESTOR` by round/type (seed vs. growth vs. strategic corporate investor) — a real distinction, but one that can wait; the binary "is this financing-type evidence or not" is the load-bearing distinction the classifier needs today.
- Does not touch `SurvivalAssessment`, `ScenarioSet`, `Forecast`, `ExpectedEvent`, or any Phase 6-8 object.
- Does not change how `ExternalValidationAssessment`'s existing `NOT_ASSESSED`/`ASSESSED_NO_FINDINGS` distinction works.

## Alternative explanations / risks

- **Risk: a rigid category taxonomy may not fit every real relationship** (e.g., a customer that is also a minority investor). Mitigation: `validator_independence_group` already exists to flag shared/correlated relationships; a single relationship can be recorded honestly in its dominant category, with the conflicted dimension separately visible via `AFFILIATED_OR_ECONOMICALLY_CONFLICTED` as an *additional* relationship record referencing the same underlying counterparty and independence group, rather than forcing one relationship into two categories at once. This composition question is left to implementation, not decided here.
- **Risk: this still requires human/LLM judgment to assign a category**, which is itself imperfect. This is not a regression — every other Phase 5 component (`economic_exposure`, `domain_relevance`, etc.) is already a schema-constrained judgment call, not an automatically-derived fact; adding one more judgment field is consistent with the existing extraction/interpretation boundary, not a new kind of risk.
- **Risk: `NOT_APPLICABLE`/`UNKNOWN` on `CommitmentStrength` could become an easy escape hatch to avoid a hard categorization.** Mitigation: this is an accepted, deliberate cost — a wrongly-forced commitment-strength value would be worse (per §3.3, an honest `UNKNOWN` is always preferable to a fabricated non-`UNKNOWN` value).

## Historical cases affected

None yet — no `ValidatorRelationship` has ever carried either new field (the fields don't exist). Retrofitting existing test fixtures/relationships would require a migration decision (see "Implementation note").

## Expected benefit

Closes the exact gap the adversarial review of the Phase 8 classification RFC identified: makes it possible to exclude investor/financing-only "validation" from counting as independent evidence without inventing that rule inside the classifier, and gives the classifier a threshold-free, categorical basis (rather than a graded `economic_exposure`/`domain_relevance` cutoff this RFC's sibling document explicitly declined to invent) for distinguishing genuinely independent commercial/technical/regulatory validation from self-referential capital participation.

## Potential failure mode

- If category assignment is done carelessly (e.g., an LLM extraction role defaults everything ambiguous to `INDEPENDENT_CUSTOMER_OR_COMMERCIAL` rather than `UNCATEGORIZED`), this taxonomy could create false confidence rather than remove it. Any implementation must treat `UNCATEGORIZED`/`UNKNOWN` as the required default absent clear evidence, matching every other Phase 5 field's discipline.

## Simple baseline comparison

The simplest alternative — leaving `relationship_type` as free text and pattern-matching on it inside Phase 8 — was considered and rejected: string matching against uncontrolled free text is not a stable, auditable data contract, and would silently misclassify any relationship whose author phrased `relationship_type` differently than expected. A closed enum is the simpler, more robust baseline, not a more complex one.

## Validation results

None yet — same three-stage distinction as every other RFC in this codebase (design approval now; implementation verification once built; empirical validation no earlier than Phase 11).

## Hidden-test result

Not yet run.

## Decision

**PENDING — not yet approved.** Submitted alongside the revised `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md`, which depends on this RFC (or an equivalent resolution) before its `ValidationState` dimension can support anything beyond the two threshold-free values (`NOT_ASSESSED`, `ASSESSED_ZERO_RELATIONSHIPS`) already derivable from existing Phase 5 data. No `research/validation.py` code has been changed by this RFC.

## Implementation note (non-binding, for whichever slice eventually implements this)

Two additive, `Optional`-safe fields on `ValidatorRelationship`: `relationship_category: RelationshipCategory` and `commitment_strength: CommitmentStrength`, both required (not `Optional`) once added, defaulting new construction to `UNCATEGORIZED`/`UNKNOWN` respectively rather than inferring a value for pre-existing test fixtures. This is a schema-additive change (existing `research/validation.py` `__post_init__` invariants are unaffected) but is still a production-code change requiring its own implementation slice, tests, and checkpoint entry — explicitly out of scope for the current documentation-only task.
