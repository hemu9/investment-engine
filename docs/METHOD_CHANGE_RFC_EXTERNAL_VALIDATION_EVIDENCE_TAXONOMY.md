# METHOD CHANGE RFC — External Validation Evidence Taxonomy (§35.2 gap) — Revision 2

**Status:** DRAFT — NOT APPROVED. Does not modify `docs/ENGINE_SPEC.md`.
**Methodology version:** proposes an addition under `methodology_v2.2` (§9.1, §35.2), pending approval.
**Scope:** the smallest canonical representation that lets the engine distinguish *what kind* of external evidence exists and *what that evidence actually validates* — a small, additive extension to `ValidatorRelationship` (`src/investment_engine/research/validation.py`), plus the deterministic aggregation from `ValidatorRelationship` records into the `ValidationState` values `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` needs. Does not change §35.1/§35.3, does not touch survival, mispricing, scenario, or forecast schemas, and does not modify the existing `AssessmentLevel`/independence machinery — it composes with what already exists rather than replacing it. No production code is written by this RFC.

**Revision history:** Revision 1 proposed a single flat `RelationshipCategory` enum that conflated "what kind of relationship is this" with "is this party conflicted," and left the aggregation into Phase 8's `ValidationState` unspecified. This revision separates those two questions, verifies exactly what Phase 5 already computes deterministically (`assess_validator_independence`, `ExternalValidationAssessment`'s NOT_ASSESSED/ASSESSED-zero distinction) so the new taxonomy composes with it rather than duplicating it, and specifies the full aggregation rule end to end.

---

## Problem

Unchanged from Revision 1 in substance: `ValidatorRelationship.relationship_type` (`validation.py:141`) is free text with no controlled vocabulary, so nothing can deterministically distinguish an independent customer's non-cancellable contract from an investor's continued capital participation, even though §35.2's own prose already draws exactly this distinction ("passive ownership << active specialist ownership"; "pilot < deployment < signed contract < non-cancellable commitment"; "one validator in several roles != several independent validators"). Attempting to close this gap inside the Phase 8 classifier (as an earlier draft of the classification RFC did, gating on `economic_exposure`/`domain_relevance`/`current_status` alone) would let investor-only backing reach the same validation strength as genuine independent commercial proof. This is a §35.2 methodology gap and must be resolved here, not inside §35.3's classifier.

## Evidence / rationale — what Phase 5 already represents today

Read directly from `research/validation.py`, so this RFC builds on what exists rather than guessing:

- **Per-relationship, already built:** `validator_identity_status` (NAMED/UNDISCLOSED), `validator_credibility`/`domain_relevance`/`diligence_depth`/`economic_exposure`/`reputational_exposure`/`recency` (each `AssessmentLevel`: LOW/MEDIUM/HIGH/UNKNOWN), `relationship_type` (free text, required non-empty), `current_status` (ACTIVE/TERMINATED/LAPSED/UNKNOWN), `evidence_directness` (`ClaimDirectness`: DIRECT/RELAYED/UNKNOWN, reused from Phase 1), `source_ids` (required non-empty — a relationship can never be evidence-free), `economic_validation_evidence` (required non-empty whenever `economic_exposure = HIGH`), `validator_independence_group` (`Optional[str]`, never LLM-authored — only ever resolved from a vetted `validator_id` or a caller-vetted override), and eight `Optional` §81.10 economics fields including `validator_incentives_or_conflicts`.
- **Two independence questions, already separately solved, neither of which this RFC touches:**
  1. **Source/document independence** — `assess_source_independence()`, pure composition over Phase 1's `evidence_lineage.assess_independence`. Answers "are the underlying *documents* genuinely independent, or derivative reporting of the same source."
  2. **Validator independence** — `assess_validator_independence()`, already a real, deterministic aggregation function: given a sequence of `ValidatorRelationship`s, it returns `ValidatorIndependenceAssessment{known_family_groups: Mapping[group_key, relationship_ids], unknown_relationship_ids}`, grounded in `resolve_validator_independence_group` (same known `validator_id` ⇒ trivially the same entity; an explicit vetted `validator_independence_group` overrides; otherwise genuinely `UNKNOWN`, never assumed either way). **This RFC reuses this function directly — it does not reimplement or duplicate validator-independence logic.**
- **Run-level, already built:** `ExternalValidationAssessment.relationship_ids` — empty tuple (assessed, found nothing) vs. no record at all (never assessed) already cleanly distinguishes `ASSESSED_NO_FINDINGS` from `NOT_ASSESSED` (`validation.py:405-415`). **This RFC reuses this distinction directly.**
- **What is missing:** any structured answer to "what *kind* of relationship is this, and how far along its own natural commitment ladder is it" — the one axis this RFC adds.

Given this inventory, the smallest necessary addition is exactly two new closed enums plus the aggregation rule composing them with what's already built — nothing else needs to change.

## Proposed change

### A. `RelationshipCategory` — what kind of evidence this is (closed enum, 5 members)

Revision 1's single enum conflated "kind of relationship" with "is this party conflicted" (its 6th member, `AFFILIATED_OR_ECONOMICALLY_CONFLICTED`, forced an exclusive choice between, e.g., "customer" and "conflicted" for a customer who is also a board member). **This revision removes that conflation**: conflict/independence is already handled by the existing `validator_independence_group` field plus the existing, `Optional` `validator_incentives_or_conflicts` free-text field (§81.10) — both of which compose with *any* category below, rather than being a category of their own. See §C.

```
CUSTOMER_OR_COMMERCIAL          -- a customer, buyer, licensee, or other commercial counterparty
                                    paying for or using the product/service
STRATEGIC_OR_TECHNICAL_PARTNER  -- a partner validating the product/technology specifically
                                    (co-development, technical integration, licensing-in of
                                    technology), distinct from a pure commercial buyer
FINANCING_OR_INVESTOR           -- equity or debt capital participation of any kind (VC, PE,
                                    strategic corporate investor, lender)
REGULATORY_OR_CERTIFICATION     -- a regulator, standards body, or independent certifying authority
UNCATEGORIZED                   -- not yet categorized; never silently defaulted to any of the above
```

No sixth "affiliated/conflicted" member. No category collapses independence into itself.

### B. `CommitmentStrength` — how far along its own ladder a *CUSTOMER_OR_COMMERCIAL or STRATEGIC_OR_TECHNICAL_PARTNER* relationship is (closed, ordinal enum)

```
EXPRESSED_INTEREST_OR_PASSIVE   -- expressed interest, an NDA, or a passive/no-binding-commitment
                                    relationship
PILOT_OR_TRIAL                  -- a pilot, trial, or proof-of-concept engagement
DEPLOYMENT                      -- live, operational deployment/usage without a long-term binding
                                    contract
SIGNED_CONTRACT                 -- a signed, binding commercial agreement, cancellable on ordinary
                                    terms
NON_CANCELLABLE_COMMITMENT      -- a binding, non-cancellable (or effectively so, e.g. a heavy
                                    termination penalty) commitment
NOT_APPLICABLE                  -- the relationship's own category does not admit a commitment-
                                    strength reading (FINANCING_OR_INVESTOR, REGULATORY_OR_
                                    CERTIFICATION, UNCATEGORIZED) -- never coerced onto the ladder
UNKNOWN                         -- the category DOES admit a reading, but it has not been
                                    established -- never defaulted
```

Directly transcribes §35.2's own ladder (`EXPRESSED_INTEREST_OR_PASSIVE < PILOT_OR_TRIAL < DEPLOYMENT < SIGNED_CONTRACT < NON_CANCELLABLE_COMMITMENT`). **Invariant:** `commitment_strength = NOT_APPLICABLE` if and only if `relationship_category ∈ {FINANCING_OR_INVESTOR, REGULATORY_OR_CERTIFICATION, UNCATEGORIZED}`; for `relationship_category ∈ {CUSTOMER_OR_COMMERCIAL, STRATEGIC_OR_TECHNICAL_PARTNER}`, `commitment_strength` must be one of the five ladder values or `UNKNOWN`, never `NOT_APPLICABLE` (the ladder always *applies* to these two categories even when its position hasn't been established yet — `UNKNOWN`, not `NOT_APPLICABLE`, is the honest gap-state there). This is the one structural invariant tying the two enums together; it is checkable and should be enforced at construction time whenever this is implemented.

### C. Independence / conflict handling (no new field — composition, not a category)

Two existing mechanisms, unchanged, now explicitly specified as **orthogonal to `RelationshipCategory`**, composing with any of its five values:

1. **Validator independence** (already built): `validator_independence_group`, aggregated via the already-existing `assess_validator_independence()`. A `CUSTOMER_OR_COMMERCIAL` relationship and a `FINANCING_OR_INVESTOR` relationship can share the same independence group (the same underlying counterparty is both a customer and an investor) — the taxonomy records this as **two relationships, two categories, one independence group**, never forcing a single relationship into a single "which one is it really" category.
2. **Conflict-of-interest evidence** (already built, `Optional`): `validator_incentives_or_conflicts` (§81.10, free text). A category-level, categorical rule (§F below) rather than a new field: `FINANCING_OR_INVESTOR` is **structurally presumed non-independent of the company's own success** regardless of `economic_exposure` or whether `validator_incentives_or_conflicts` happens to be populated — this is not a graded judgment call, it follows directly from what capital participation *is*. For the other categories, a populated `validator_incentives_or_conflicts` is a signal that should be reviewed but does not by itself recategorize the relationship — record it, don't force a category change from it.

### D. Domain relevance, direct vs. relayed vs. unknown evidence — no new field, existing fields now load-bearing

- **`domain_relevance`** (existing `AssessmentLevel`): unchanged field, now load-bearing in the qualification rule (§F) — a real, current commitment from a party in an unrelated domain is not dropped or hidden, but it does not count toward validation *strength* for the thesis at hand.
- **`evidence_directness`** (existing `ClaimDirectness`: DIRECT/RELAYED/UNKNOWN): Revision 1 proposed excluding only `RELAYED`, which the adversarial review correctly flagged as letting `UNKNOWN` directness silently qualify. **Corrected here: qualification requires `evidence_directness = DIRECT` exactly** — `UNKNOWN` is treated the same as `RELAYED` for qualification purposes (neither is affirmative evidence of firsthand reporting), consistent with the invariant that `UNKNOWN` must never be read as satisfying a positive-evidence requirement.

### E. Terminated / lapsed relationships

`current_status ∈ {TERMINATED, LAPSED}` relationships are preserved (never deleted — relationships are permanent, append-only records) but **categorically excluded from contributing to current validation strength** (§F requires `current_status = ACTIVE`). This is not a judgment call, it is denotative: a terminated relationship does not *currently* validate anything, whatever it may have validated in the past. Their existence remains visible and auditable (queryable via the normal repository), and a transition from a previously-qualifying `ACTIVE` relationship to a later `TERMINATED`/`LAPSED` one (necessarily a new, later `relationship_id`, since relationships are immutable) is a natural candidate for a future "validation reversal" signal — **this RFC does not build that signal**; it is noted as a real, deferred consideration (candidate territory for a future Thesis Watch, §46, refinement) rather than solved here, to keep this RFC's scope to the representational gap it was drafted for.

### F. Which evidence categories can support which kind of validation claim

| Category | Supports "independent commercial/product validation"? | Supports "independent technical validation"? | Supports "regulatory/compliance validation"? | Supports "the company can currently fund itself"? |
|---|---|---|---|---|
| `CUSTOMER_OR_COMMERCIAL` | **Yes** (its core purpose) | No | No | No |
| `STRATEGIC_OR_TECHNICAL_PARTNER` | Only if the partnership itself has commercial terms (e.g. revenue share) — otherwise no | **Yes** (its core purpose) | No | No |
| `FINANCING_OR_INVESTOR` | **No, categorically** — see §C.2 | No | No | Contributes financing-fact evidence only, and belongs to `SurvivalAssessment`'s `NEAR_TERM_FINANCING_NEED`/`DILUTION_OVERHANG` dimensions (§35.1), not to §35.2 validation strength at all |
| `REGULATORY_OR_CERTIFICATION` | No | No | **Yes** (its core purpose) | No |
| `UNCATEGORIZED` | No | No | No | No |

`FINANCING_OR_INVESTOR` never supporting independent validation is the single most load-bearing rule in this RFC — it is the direct, structural fix for the exact failure mode the adversarial review identified (investor-only backing reaching the same `ValidationState` as genuine commercial proof).

### G. The qualifying-relationship rule (categorical facts only, one flagged graded-field floor)

A `ValidatorRelationship` **qualifies** toward Phase 8's `ValidationState` if and only if **all** of the following hold. The first four conditions are categorical/threshold-free facts (no graded cutoff invented); the fifth is the one remaining graded-field floor, flagged explicitly as a normative choice rather than hidden as an implementation detail:

1. `current_status = ACTIVE` (categorical; §E).
2. `relationship_category ∈ {CUSTOMER_OR_COMMERCIAL, STRATEGIC_OR_TECHNICAL_PARTNER, REGULATORY_OR_CERTIFICATION}` (categorical exclusion of `FINANCING_OR_INVESTOR`/`UNCATEGORIZED`; §F).
3. `evidence_directness = DIRECT` exactly (categorical; §D).
4. If `relationship_category ∈ {CUSTOMER_OR_COMMERCIAL, STRATEGIC_OR_TECHNICAL_PARTNER}`: `commitment_strength ∈ {DEPLOYMENT, SIGNED_CONTRACT, NON_CANCELLABLE_COMMITMENT}` — strictly beyond "expressed interest" or "pilot," a floor drawn directly from §35.2's own ladder wording, not an invented number. If `relationship_category = REGULATORY_OR_CERTIFICATION`: this condition does not apply (`commitment_strength` is `NOT_APPLICABLE` by the §B invariant) — the certification's own existence and `current_status = ACTIVE` (not revoked) are what matter.
5. **(flagged normative floor, not threshold-free)** `domain_relevance ∈ {MEDIUM, HIGH}` — excludes a real, current, qualifying-by-category commitment from a party in an unrelated domain. This is a graded-field cutoff over an existing 4-value `AssessmentLevel`, not a newly invented numeric threshold, but it is still a normative choice and is listed in "Remaining normative decisions" below for explicit reviewer sign-off.

A relationship that fails any of these is **not** thereby "negative evidence" — it simply does not qualify as *current, categorical, independent* validation strength. It remains fully visible and stored.

## Proposed deterministic aggregation into Phase 8's `ValidationState`

Given a company/security and an `as_of` time, resolve the applicable `ExternalValidationAssessment` (if any) and its referenced `ValidatorRelationship`s, then:

```
1. No ExternalValidationAssessment exists                          -> NOT_ASSESSED
2. ExternalValidationAssessment.relationship_ids == ()              -> ASSESSED_ZERO_RELATIONSHIPS
3. relationship_ids non-empty:
     qualifying := [r for r in resolved_relationships if qualifies(r)]   # §G
     IF qualifying == []                                            -> WEAK
     ELSE:
         independence := assess_validator_independence(qualifying)   # reused, unmodified
         IF len(independence.known_family_groups) >= 2               -> MEANINGFUL_MULTI_SOURCE
         ELSE                                                        -> MEANINGFUL_SINGLE_SOURCE
```

Notes on this rule:

- **`unknown_relationship_ids` from `assess_validator_independence` never count toward `MEANINGFUL_MULTI_SOURCE`** — only `len(known_family_groups)` does. A qualifying relationship with an unresolved independence group can support `MEANINGFUL_SINGLE_SOURCE` (it is still real, qualifying evidence) but can never, by itself or combined with other unknowns, prove *multiple independent* sources — proving independence requires the same conservative, already-built machinery every other consumer of `ValidatorIndependenceAssessment` relies on; this RFC does not weaken it.
- **This rule performs no new independence computation** — it filters by the new categorical facts (§G) and then delegates entirely to the existing `assess_validator_independence()` for the counting step. The only new logic is the `qualifies()` filter itself.
- **`WEAK` is reached only when relationships exist but none qualify** — i.e., "assessed, and what was found does not clear the categorical bar" (e.g., all relationships are `FINANCING_OR_INVESTOR`, or all are `RELAYED`/`UNKNOWN` directness, or all are `TERMINATED`). This is genuine, checked negative evidence, distinct from `NOT_ASSESSED` and from `ASSESSED_ZERO_RELATIONSHIPS`.

## For every proposed enum/state: exact semantics, evidence required, downstream claims, `UNKNOWN` meaning, invalid combinations

### `RelationshipCategory`

| | |
|---|---|
| **Exact semantics** | Which real-world kind of counterparty relationship this is, independent of how strong or independent the evidence is. |
| **Evidence required** | The relationship's own `relationship_type` free text plus `source_ids` (already required non-empty) — the category is a structured classification of the same underlying evidence already cited, not a new evidence requirement. |
| **What it permits downstream** | Determines which validation *claims* a relationship can ever support (§F) and gates `commitment_strength`'s applicability (§B). Nothing about strength or independence is claimed by the category alone. |
| **What `UNCATEGORIZED` means** | The relationship exists and cites real evidence, but has not yet been classified into one of the four substantive categories. Never treated as any of the four; never contributes to `qualifies()` (§G.2 excludes it explicitly). |
| **Invalid/impossible combinations** | None at the enum level — every relationship must have exactly one category (no `Optional`, mirroring `current_status`/`evidence_directness`'s own non-`Optional`, closed-enum-with-`UNKNOWN`-member pattern already used throughout `ValidatorRelationship`). |

### `CommitmentStrength`

| | |
|---|---|
| **Exact semantics** | Where a `CUSTOMER_OR_COMMERCIAL`/`STRATEGIC_OR_TECHNICAL_PARTNER` relationship sits on §35.2's own commitment ladder. |
| **Evidence required** | The same source-grounded evidence already required for the relationship (`source_ids`); a `NON_CANCELLABLE_COMMITMENT`/`SIGNED_CONTRACT` reading should, as a matter of implementation discipline (mirroring the existing `economic_exposure = HIGH` ⇒ `economic_validation_evidence` required rule), eventually require the same kind of "show your work" citation — not decided as a hard invariant by this RFC, flagged as a natural follow-on. |
| **What it permits downstream** | Gates qualification (§G.4) — only `DEPLOYMENT` or higher qualifies. |
| **What `UNKNOWN` means** | The category admits a ladder position (it's a customer or partner relationship) but the position has not been established. Never defaults to any ladder rung; never qualifies (§G.4 requires an affirmative ladder value at or above `DEPLOYMENT`). |
| **Invalid/impossible combinations** | `commitment_strength ∈ {ladder values, UNKNOWN}` requires `relationship_category ∈ {CUSTOMER_OR_COMMERCIAL, STRATEGIC_OR_TECHNICAL_PARTNER}`; `commitment_strength = NOT_APPLICABLE` requires `relationship_category ∈ {FINANCING_OR_INVESTOR, REGULATORY_OR_CERTIFICATION, UNCATEGORIZED}`. A `FINANCING_OR_INVESTOR` relationship with a ladder value other than `NOT_APPLICABLE`, or a `CUSTOMER_OR_COMMERCIAL` relationship with `commitment_strength = NOT_APPLICABLE`, is invalid and should be rejected at construction time. |

### Aggregated `ValidationState` (Phase 8-facing)

| Value | Exact semantics | Evidence required | Downstream claim permitted | Relation to `UNKNOWN` | Invalid combinations |
|---|---|---|---|---|---|
| `NOT_ASSESSED` | The External Validation component was never run for this company/security as of the query time. | No `ExternalValidationAssessment` record. | None — Phase 8's classifier must refuse to classify anything whose definition references validation (all but `BROKEN_OR_UNDERMINED`). | This *is* the `UNKNOWN`-at-the-component-level state; it must never be treated as equivalent to `WEAK`. | Cannot co-occur with a referenced `ExternalValidationAssessment` id by definition. |
| `ASSESSED_ZERO_RELATIONSHIPS` | The component ran and found zero relationships worth recording at all. | `ExternalValidationAssessment.relationship_ids == ()`. | Supports `LOTTERY_NARRATIVE`'s claim ("without adequate evidence... validation has improved") — a genuine, checked absence. | N/A — this is itself a form of established negative fact, not an unknown. | Cannot co-occur with a non-empty `relationship_ids`. |
| `WEAK` | The component found relationships, but none clears the categorical qualification bar (§G). | ≥1 `ValidatorRelationship` resolved, `qualifying = []`. | Supports `UNVALIDATED_OPTIONALITY`'s claim ("validation is insufficient") — checked, not merely absent. | Distinct from `NOT_ASSESSED`: relationships exist and were reviewed, they just don't qualify. | Cannot co-occur with `relationship_ids == ()` (that's `ASSESSED_ZERO_RELATIONSHIPS`) or with any qualifying relationship present. |
| `MEANINGFUL_SINGLE_SOURCE` | At least one qualifying relationship exists, but qualifying relationships span at most one known independence group. | ≥1 qualifying relationship; `len(known_family_groups) ≤ 1` among qualifying relationships (unknown-independence qualifiers never promote this to multi-source). | Supports `EMERGING_VALIDATION`'s claim ("concentrated in one validator"). | N/A. | Cannot co-occur with `qualifying = []`. |
| `MEANINGFUL_MULTI_SOURCE` | Qualifying relationships span ≥2 distinct, *known* independence groups. | ≥2 qualifying relationships in different known `known_family_groups`. | Necessary (not sufficient — see the classification RFC's §2 table) for `VALIDATED_ASYMMETRY`'s claim ("independent evidence materially supports the thesis"). | N/A. | Cannot co-occur with `len(known_family_groups) < 2`; two qualifying relationships that share a known independence group (the same underlying counterparty in two roles) never count as two sources — directly implements §35.2's own "one validator in several roles != several independent validators." |

## What this RFC explicitly does NOT do (scope discipline)

- No scoring formula anywhere combining category, commitment strength, and the existing `AssessmentLevel` fields into a number — every rule above is a set-membership/categorical check.
- No sub-categorization of `FINANCING_OR_INVESTOR` by round/type — a real, plausible future refinement, not necessary for the binary "is this independent commercial/technical/regulatory evidence or not" distinction the classifier needs today.
- No change to `SurvivalAssessment`, `ScenarioSet`, `Forecast`, `ExpectedEvent`, or any Phase 6-8 object.
- No change to `ExternalValidationAssessment`'s existing `NOT_ASSESSED`/`ASSESSED_NO_FINDINGS` distinction, `assess_validator_independence`, `assess_source_independence`, or `resolve_validator_independence_group` — all reused exactly as built.
- No "validation reversal" signal from `TERMINATED`/`LAPSED` transitions (§E) — noted as future, out-of-scope territory.

## Alternative explanations / risks

- **A rigid category taxonomy may not fit a relationship that is simultaneously a customer and an investor.** Resolved by recording it as **two relationships** (one `CUSTOMER_OR_COMMERCIAL`, one `FINANCING_OR_INVESTOR`) sharing the same `validator_independence_group` — the existing independence machinery already supports this without any new mechanism; a single relationship is never forced to pick one category over the other.
- **Category assignment still requires human/LLM judgment**, which is imperfect — consistent with every other Phase 5 qualitative field (`economic_exposure`, `domain_relevance`, etc.); not a new kind of risk.
- **The `domain_relevance ≥ MEDIUM` floor (§G.5) is a graded judgment, not a purely categorical fact** — flagged explicitly rather than hidden; a reviewer may prefer a different floor or none at all (see "Remaining normative decisions").
- **`FINANCING_OR_INVESTOR`'s categorical exclusion from validation strength could be seen as too absolute** — e.g., a strategic corporate investor that is *also* a customer under a separate, genuinely commercial contract is still fully creditable, but only via its separate `CUSTOMER_OR_COMMERCIAL` relationship record, never via the investment itself. This is intentional, not an oversight, and directly implements the original V2.1 RFC's own risk callout.
- **Risk of a "categorization laundering" failure mode**: an LLM extraction role could be tempted to mis-categorize a financing relationship as `STRATEGIC_OR_TECHNICAL_PARTNER` to make it count. Mitigation: this is a data-quality/extraction-fidelity risk inherent to any schema-constrained LLM role in this codebase (§16, hostile-input security) and is not unique to this RFC; it argues for eventual adversarial test coverage (a "strategic investor relabeled as technical partner" golden case), not a design change here.

### Remaining normative decisions (flagged for reviewer sign-off, not resolved by this RFC)

1. **The `domain_relevance ≥ MEDIUM` qualification floor (§G.5).** The one graded (non-categorical) threshold in this RFC. A reviewer could reasonably drop it (let category + commitment strength + directness + status do all the work) or raise/lower it.
2. **Whether `commitment_strength = SIGNED_CONTRACT`/`NON_CANCELLABLE_COMMITMENT` should require its own "show your work" evidence field**, mirroring `economic_exposure = HIGH` ⇒ `economic_validation_evidence`, rather than relying solely on the pre-existing `source_ids`.
3. **Whether `STRATEGIC_OR_TECHNICAL_PARTNER` relationships with genuine revenue-share/commercial terms should additionally require a `CUSTOMER_OR_COMMERCIAL`-shaped side-record**, or whether a single relationship should be allowed to satisfy both the "technical validation" and "commercial validation" claims in §F when it genuinely has both characters.
4. **Whether a `TERMINATED`/`LAPSED` transition should eventually feed a validation-reversal signal (§E)**, and if so, where it belongs (Thesis Watch, §46, vs. a Phase 8/11 outcome-evaluation concern).

## Historical cases affected

None yet — no `ValidatorRelationship` has ever carried either new field.

## Expected benefit

Fully unblocks the deterministic aggregation `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` needs for its `ValidationState` dimension, using only categorical facts plus one flagged, narrow graded floor — no scoring formula, no reinvention of the already-correct independence machinery, and a structural (not merely calibrated) exclusion of investor/financing-only "validation" from ever being read as independent evidence.

## Potential failure mode

- If `qualifies()` (§G) is implemented too permissively (e.g., accepting `commitment_strength = PILOT_OR_TRIAL`), the same investor-conflation-adjacent risk could re-emerge in a different form (over-crediting early-stage commercial interest as if it were proven demand). The `DEPLOYMENT`-or-higher floor is chosen specifically to avoid this, at the cost of being conservative about genuinely promising pilots — an accepted trade-off given the kickoff's stated priority.

## Simple baseline comparison

Unchanged from Revision 1: pattern-matching on free-text `relationship_type` was considered and rejected as unstable and unauditable; a closed enum plus the already-existing independence machinery is the simpler, more robust baseline.

## Validation results

None yet — same three-stage distinction as every other RFC in this codebase.

## Hidden-test result

Not yet run.

## Decision

**PENDING — not yet approved.** This revision specifies both the taxonomy and its full deterministic aggregation into Phase 8's `ValidationState`, closing the gap `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` §9 flagged as blocking. No `research/validation.py` code has been changed by this RFC — implementation (two new closed enums, one new invariant, one new pure aggregation function reusing `assess_validator_independence`) remains a separate, future slice pending approval of both this RFC and the classification RFC.

## Implementation note (non-binding, for whichever slice eventually implements this)

Two additive, non-`Optional` closed-enum fields on `ValidatorRelationship` (`relationship_category: RelationshipCategory`, `commitment_strength: CommitmentStrength`), each defaulting new construction to `UNCATEGORIZED`/`NOT_APPLICABLE` respectively (never inferred for pre-existing test fixtures), plus the `commitment_strength`/`relationship_category` cross-invariant (§B) enforced in `__post_init__` alongside the existing invariants. One new pure function, e.g. `resolve_validation_state(assessment, relationships) -> ValidationState`, implementing the aggregation in "Proposed deterministic aggregation" above, living in `research/validation.py` or a Phase 8-side adapter module — placement not decided here. This is a schema-additive, backward-compatible change (no existing field removed/renamed) but is still production code requiring its own implementation slice, migration note for existing fixtures, tests, and checkpoint entry — explicitly out of scope for this documentation-only task.
