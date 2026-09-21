# METHOD CHANGE RFC — External Validation Evidence Taxonomy (§35.2 gap) — Revision 3

**Status:** DRAFT — NOT APPROVED. Does not modify `docs/ENGINE_SPEC.md`.
**Methodology version:** proposes an addition under `methodology_v2.2` (§9.1, §35.2), pending approval.
**Scope:** the smallest canonical representation that lets the engine distinguish *what kind* of external evidence exists, *what claim each piece of evidence actually validates*, and the deterministic aggregation from `ValidatorRelationship` records into the per-claim states `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` needs. Does not change §35.1/§35.3, does not touch survival, mispricing, scenario, or forecast schemas. No production code is written by this RFC.

**Revision history:**
- Revision 1: a single flat `RelationshipCategory` enum conflating relationship kind with conflict status; no aggregation specified.
- Revision 2: split category from independence/conflict, verified and reused the existing `assess_validator_independence()`/`ExternalValidationAssessment` machinery, specified a single flat `ValidationState` aggregation.
- **Revision 3 (this revision):** the taxonomy itself (§A/§B) is **approved structurally**, subject to the decisions below, now locked in rather than left open:
  1. `domain_relevance` must be explicitly `MEDIUM` or `HIGH` to support qualifying positive evidence; `LOW`/`UNKNOWN` are **non-qualifying, not negative** — confirmed as the qualification floor (§G.5 renumbered §H.5), not merely a flagged option.
  2. Any relationship used as qualifying evidence must have grounded evidence/provenance sufficient to support its own category **and** commitment-strength assertion, not merely evidence that the relationship exists at all — now a **required invariant** (§H.6, new).
  3. `TERMINATED`/`LAPSED` relationships do not count as current positive validation and are **not automatically negative/reversal evidence** — confirmed, and the "future reversal signal" idea from Revision 2 is now explicitly out of scope, not merely deferred.
  4. **Duplicate relationship records must not be created merely because one validator plays multiple roles** — this **replaces** Revision 2's "record it as two relationships sharing one independence group" resolution for the multi-role case (§C.1 of Revision 2), which is withdrawn.
  
  The one remaining issue before approval — that `RelationshipCategory` describes *what kind of relationship exists*, not *what proposition the evidence validates*, risking heterogeneous evidence (e.g., a regulatory certification plus a technical partnership) being collapsed into one generic "strong validation" reading — is resolved in §I/§J below by introducing `ValidationDimension`, a **derived, computed classification with no new stored field**, and restating the aggregation (§K) to run once per dimension instead of once globally.

---

## Problem

Two problems, the second new to this revision:

1. (Unchanged) `ValidatorRelationship.relationship_type` is free text with no controlled vocabulary, so nothing can deterministically distinguish independent commercial/technical/regulatory evidence from investor/financing participation.
2. (New, this revision's focus) Even with `RelationshipCategory` in place, collapsing all qualifying relationships into one flat `ValidationState` — as Revision 2 did — would let a regulatory certification and a technical partnership jointly read as "meaningful multi-source validation," when in fact **neither says anything about commercial demand**, and combining them says nothing new about commercial demand either. §35.3's classes are framed around whether "independent evidence materially supports *the thesis*" — a thesis usually has a specific commercial claim at its center, and evidence that validates a *different* proposition (the product works technically; the product is certified) must not be silently read as if it validated *that* claim.

## Evidence / rationale — what Phase 5 already represents today (unchanged from Revision 2)

- **Per-relationship:** `validator_identity_status`, `validator_credibility`/`domain_relevance`/`diligence_depth`/`economic_exposure`/`reputational_exposure`/`recency` (`AssessmentLevel`), `relationship_type` (free text), `current_status`, `evidence_directness` (`ClaimDirectness`), `source_ids` (required non-empty), `economic_validation_evidence` (required when `economic_exposure = HIGH`), `validator_independence_group`, and the §81.10 economics fields including `validator_incentives_or_conflicts`.
- **Two independence questions, already solved, untouched by this RFC:** source/document independence (`assess_source_independence`) and validator independence (`assess_validator_independence`, returning `known_family_groups`/`unknown_relationship_ids`).
- **Run-level:** `ExternalValidationAssessment.relationship_ids` empty-vs-absent already distinguishes `ASSESSED_NO_FINDINGS` from `NOT_ASSESSED`.
- **What is missing, and now scoped precisely:** (a) a structured category/commitment-strength axis (§A/§B, unchanged from Revision 2), (b) a way for **one** relationship to honestly carry **more than one** role without a duplicate record (§C, revised this revision), and (c) a way to keep each role's evidentiary contribution attached to *the specific claim it actually supports*, rather than folding everything into one undifferentiated strength reading (§I/§J, new this revision).

## Proposed change

### A. `RelationshipCategory` — what kind of evidence this is (closed enum, 5 members) — **approved, unchanged from Revision 2**

```
CUSTOMER_OR_COMMERCIAL          -- a customer, buyer, licensee, or other commercial counterparty
                                    paying for or using the product/service
STRATEGIC_OR_TECHNICAL_PARTNER  -- a partner validating the product/technology specifically
                                    (co-development, technical integration, licensing-in of
                                    technology), distinct from a pure commercial buyer
FINANCING_OR_INVESTOR           -- equity or debt capital participation of any kind
REGULATORY_OR_CERTIFICATION     -- a regulator, standards body, or independent certifying authority
UNCATEGORIZED                   -- not yet categorized; never silently defaulted to any of the above
```

### B. `CommitmentStrength` — §35.2's ladder — **approved, unchanged from Revision 2**

```
EXPRESSED_INTEREST_OR_PASSIVE
PILOT_OR_TRIAL
DEPLOYMENT
SIGNED_CONTRACT
NON_CANCELLABLE_COMMITMENT
NOT_APPLICABLE   -- the applicable category set (see §C) admits no ladder reading at all
UNKNOWN          -- a ladder reading applies but has not been established
```

### C. Multiple roles, one relationship record — **revised this revision, replacing Revision 2's "two relationships, shared independence group" resolution**

Per the explicit decision that duplicate relationship records must not be created merely because one validator plays multiple roles, `relationship_category` remains the relationship's **primary** classification, and one new field is added:

```
additional_relationship_categories: tuple[RelationshipCategory, ...]   -- default empty tuple
```

**Invariants:**
- Non-`Optional`, defaults to `()`.
- Must not contain `relationship_category` itself (no duplicate listing of the primary category).
- Must not contain `UNCATEGORIZED` (a relationship that is genuinely categorized in its primary slot has nothing "additionally uncategorized" to say).
- No duplicate entries within the tuple itself.

A single relationship representing one counterparty who is simultaneously a customer and an investor is recorded as `relationship_category = CUSTOMER_OR_COMMERCIAL, additional_relationship_categories = (FINANCING_OR_INVESTOR,)` — **one record, one `relationship_id`, one independence group**, never two. This is the direct, minimal fix: no new independence mechanism, no restructuring of `relationship_category` into a set — one small, additive, empty-by-default field covering the multi-role case, leaving the overwhelmingly common single-role case (the default `()`) completely unaffected.

`commitment_strength`'s existing invariant (§B) is restated in terms of the **combined category set** `{relationship_category} ∪ set(additional_relationship_categories)`: `commitment_strength ≠ NOT_APPLICABLE` if and only if that combined set intersects `{CUSTOMER_OR_COMMERCIAL, STRATEGIC_OR_TECHNICAL_PARTNER}`. One relationship still carries exactly one `commitment_strength` value even when it plays two roles — if both a commercial and a technical-partner role are present in the combined set, the single `commitment_strength` value is read as describing the commercial/technical commitment ladder generally; distinguishing "contract strength as a customer" from "contract strength as a technical partner" within one relationship is not attempted (an accepted, narrow simplification — see "Remaining normative decisions").

### D. Independence / conflict handling — **approved, unchanged from Revision 2, restated for the combined category set**

`validator_independence_group` and `assess_validator_independence()` are untouched. Two relationships sharing a known independence group are the same underlying counterparty regardless of how many categories either one carries in `relationship_category`/`additional_relationship_categories` — §35.2's "one validator in several roles != several independent validators" is now satisfied *within* a single relationship record by construction (§C), and *across* relationship records exactly as before (shared `validator_independence_group`).

`validator_incentives_or_conflicts` (§81.10, existing, `Optional`, free text) remains a visible signal for any category combination; it does not itself change `relationship_category`/`additional_relationship_categories`. `FINANCING_OR_INVESTOR`'s categorical exclusion from independent-validation claims (§F) does not depend on `validator_incentives_or_conflicts` being populated — it follows from the category itself.

### E. Domain relevance, direct vs. relayed vs. unknown evidence — **approved, unchanged from Revision 2**

`domain_relevance ∈ {MEDIUM, HIGH}` required to qualify (locked in this revision, see header); `LOW`/`UNKNOWN` are non-qualifying, explicitly **not** negative evidence — a relationship that fails only this test is simply insufficiently on-domain to count toward strength, never treated as evidence *against* anything. `evidence_directness = DIRECT` exactly required to qualify (unchanged; `UNKNOWN` does not qualify, matching the same non-qualifying/non-negative treatment).

### F. Terminated / lapsed relationships — **approved, unchanged from Revision 2, scope narrowed per this revision's decision**

`current_status ∈ {TERMINATED, LAPSED}` relationships never count toward current qualifying strength, and — per this revision's explicit decision — are **not automatically read as negative/reversal evidence** either; a terminated relationship is simply excluded from the current picture, full stop. Revision 2's "candidate future reversal signal" framing is withdrawn as a stated direction for this RFC; if a future phase wants to build a validation-reversal signal, that is a new, separate methodology question, not a continuation of this one.

### G. Grounded evidence/provenance requirement — **new, required invariant this revision**

A qualifying relationship's `relationship_category`/`additional_relationship_categories` and `commitment_strength` assertions must be traceable to specific content within its own `source_ids` — not merely "some evidence exists for this relationship somewhere," but evidence that specifically supports *this* classification and *this* ladder position. This is not a new field: it is a requirement on how `source_ids` (already required non-empty) must actually be used, mirroring the existing `economic_exposure = HIGH ⇒ economic_validation_evidence required` discipline already in `ValidatorRelationship.__post_init__`, generalized as a documented expectation on every category/commitment-strength assertion rather than a new stored field. (Whether this should eventually become a hard, checkable per-assertion evidence-citation field, the way `economic_validation_evidence` is for `economic_exposure = HIGH`, is listed under "Remaining normative decisions" — this revision states the requirement without inventing new schema to enforce it mechanically.)

### H. The qualifying-relationship rule (restated, now over the combined category set)

A `ValidatorRelationship` **qualifies** (toward any dimension — see §I/§J) iff all of:

1. `current_status = ACTIVE` (§F).
2. `{relationship_category} ∪ set(additional_relationship_categories)` contains at least one of `{CUSTOMER_OR_COMMERCIAL, STRATEGIC_OR_TECHNICAL_PARTNER, REGULATORY_OR_CERTIFICATION}` — i.e., is not exclusively `{FINANCING_OR_INVESTOR}`/`{UNCATEGORIZED}`.
3. `evidence_directness = DIRECT` exactly (§E).
4. If the combined category set intersects `{CUSTOMER_OR_COMMERCIAL, STRATEGIC_OR_TECHNICAL_PARTNER}`: `commitment_strength ∈ {DEPLOYMENT, SIGNED_CONTRACT, NON_CANCELLABLE_COMMITMENT}`. If the combined set's only qualifying-eligible member is `REGULATORY_OR_CERTIFICATION` (i.e., no commercial-ladder category is present at all): this condition does not apply.
5. `domain_relevance ∈ {MEDIUM, HIGH}` (§E; locked, not merely flagged, this revision).
6. Grounded per §G.

Note: `qualifies()` is a property of the *relationship as a whole*, independent of dimension — a relationship either meets this evidentiary bar or it doesn't. **Which dimension(s) it then counts toward is a separate question, §I/§J.**

### I. `ValidationDimension` — what proposition a piece of evidence actually validates (new, this revision)

**Not a new stored field.** A closed enum, and a pure, deterministic function of a relationship's *already-approved* `relationship_category`/`additional_relationship_categories`/`commitment_strength` — the smallest possible representation, chosen explicitly over the two heavier alternatives the kickoff asked to be weighed:

- *A separate validation-dimension/claim field* — rejected: it would duplicate information `relationship_category` already determines, creating a second place the same fact could drift out of sync.
- *Category-aware aggregation states* (a parallel `ValidationState`-like enum per category) — rejected: unnecessarily multiplies enums when a single small mapping function suffices.
- **Adopted: a derived classification plus a per-dimension application of the already-existing aggregation rule** (§K).

```
ValidationDimension:
  COMMERCIAL_DEMAND        -- is there independent proof someone will pay for/use the product?
  TECHNICAL_PRODUCT        -- is there independent proof the product/technology itself works?
  REGULATORY_CERTIFICATION -- has an independent regulator/certifier reached a specific conclusion?
  FINANCING_CAPITAL        -- has capital been willing to fund the company? (tracked for visibility
                              and cross-reference only -- see the explicit cap below; never usable
                              to satisfy an "independent validation" claim under §35.3)
```

**Derivation** (`supported_dimensions(relationship) -> frozenset[ValidationDimension]`, applied to the *combined* category set `{relationship_category} ∪ set(additional_relationship_categories)`):

```
if CUSTOMER_OR_COMMERCIAL in categories:            dims |= {COMMERCIAL_DEMAND}
if STRATEGIC_OR_TECHNICAL_PARTNER in categories:     dims |= {TECHNICAL_PRODUCT}
    if commitment_strength in {SIGNED_CONTRACT, NON_CANCELLABLE_COMMITMENT}:
                                                      dims |= {COMMERCIAL_DEMAND}
if REGULATORY_OR_CERTIFICATION in categories:        dims |= {REGULATORY_CERTIFICATION}
if FINANCING_OR_INVESTOR in categories:               dims |= {FINANCING_CAPITAL}
# UNCATEGORIZED contributes nothing
```

This is total and requires no new field: `categories` is always the (already-approved, now two-part) category representation, and `commitment_strength` is the already-approved ladder field. The one substantive rule embedded here — a `STRATEGIC_OR_TECHNICAL_PARTNER` relationship *also* supports `COMMERCIAL_DEMAND` once its own commitment reaches `SIGNED_CONTRACT`/`NON_CANCELLABLE_COMMITMENT` — directly answers "one relationship may support more than one validation dimension" using a field that already exists for an unrelated purpose (the qualification ladder), rather than inventing a new one. `FINANCING_OR_INVESTOR` maps **only** to `FINANCING_CAPITAL`, in every position (primary or additional) and regardless of what else co-occurs with it — this is what makes "financing/investor evidence must not silently become commercial validation" a structural fact rather than a rule the aggregation step has to remember to apply.

### J. Which evidence categories support which dimension (restatement of Revision 2's §F table, now dimension-keyed)

| Category (primary or additional) | Dimension(s) it contributes to | Never contributes to |
|---|---|---|
| `CUSTOMER_OR_COMMERCIAL` | `COMMERCIAL_DEMAND` | `TECHNICAL_PRODUCT`, `REGULATORY_CERTIFICATION`, `FINANCING_CAPITAL` |
| `STRATEGIC_OR_TECHNICAL_PARTNER` | `TECHNICAL_PRODUCT`; also `COMMERCIAL_DEMAND` iff `commitment_strength ∈ {SIGNED_CONTRACT, NON_CANCELLABLE_COMMITMENT}` | `REGULATORY_CERTIFICATION`, `FINANCING_CAPITAL` |
| `FINANCING_OR_INVESTOR` | `FINANCING_CAPITAL` **only, always** | `COMMERCIAL_DEMAND`, `TECHNICAL_PRODUCT`, `REGULATORY_CERTIFICATION` — no exception |
| `REGULATORY_OR_CERTIFICATION` | `REGULATORY_CERTIFICATION` | `COMMERCIAL_DEMAND`, `TECHNICAL_PRODUCT`, `FINANCING_CAPITAL` |
| `UNCATEGORIZED` | none | everything |

## Proposed deterministic aggregation — now per dimension (revised, replacing Revision 2's single flat rule)

Reuses the **exact same five-value `ValidationState` enum** already specified in Revision 2 (`NOT_ASSESSED`, `ASSESSED_ZERO_RELATIONSHIPS`, `WEAK`, `MEANINGFUL_SINGLE_SOURCE`, `MEANINGFUL_MULTI_SOURCE`) — no new state names — computed once **per `ValidationDimension`** instead of once globally:

```
per_dimension_state(dimension, assessment, relationships) -> ValidationState:
    if assessment is None:
        return NOT_ASSESSED
    candidates := [r for r in relationships if dimension in supported_dimensions(r)]
    if candidates == []:
        return ASSESSED_ZERO_RELATIONSHIPS   # the component ran; nothing it found even
                                              # speaks to this dimension
    qualifying := [r for r in candidates if qualifies(r)]   # §H
    if qualifying == []:
        return WEAK                          # something addresses this dimension; none of it
                                              # clears the evidentiary bar
    independence := assess_validator_independence(qualifying)   # reused, unmodified
    if len(independence.known_family_groups) >= 2:
        return MEANINGFUL_MULTI_SOURCE
    else:
        return MEANINGFUL_SINGLE_SOURCE
```

The output for one company/security/as-of is a small, fully-visible profile, not a single collapsed value:

```
ExternalValidationProfile:
  commercial_demand: ValidationState
  technical_product: ValidationState
  regulatory_certification: ValidationState
  financing_capital: ValidationState              # tracked; see cap below
  contributing_relationship_ids: Mapping[ValidationDimension, tuple[str, ...]]  # traceability
```

**Explicit cap, restated as an aggregation-level rule, not merely a category-level one:** `financing_capital`'s `ValidationState` — even `MEANINGFUL_MULTI_SOURCE`, if several independent financing sources exist — must **never** be read by §35.3's classifier as satisfying any "independent evidence materially supports the thesis" claim. It exists for visibility and for cross-reference with `SurvivalAssessment`'s own financing dimensions (§35.1), never for §35.2/§35.3 validation-strength purposes. This is the aggregation-level enforcement of "financing/investor evidence must not silently become commercial validation," on top of the category-level enforcement in §I/§J.

**No cross-dimension promotion.** Two single-source dimensions (e.g., `commercial_demand = MEANINGFUL_SINGLE_SOURCE` and `regulatory_certification = MEANINGFUL_SINGLE_SOURCE`) are never combined into a `MEANINGFUL_MULTI_SOURCE` reading for either one, or for some third, undifferentiated "overall" state — each dimension's multi-source count is computed strictly from *qualifying relationships supporting that same dimension*. This is the direct fix for "regulatory certification + a technical partner must not automatically imply independently validated commercial demand": `commercial_demand` simply never sees the regulatory or technical-only relationships as candidates at all (§I's `supported_dimensions` excludes them), so it cannot be inflated by them.

**Which dimension(s) the Phase 8 classifier should actually read** (e.g., whether `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md`'s `ValidationState` input means `commercial_demand` specifically, or some combination) is **not decided by this RFC** — it is flagged as a required follow-on revision to that RFC, listed under "Remaining normative decisions."

## Examples

| # | Relationships (category[, additional]; commitment_strength; independence group) | `commercial_demand` | `technical_product` | `regulatory_certification` | `financing_capital` |
|---|---|---|---|---|---|
| 1. Customer + customer | R1: `CUSTOMER_OR_COMMERCIAL`; `SIGNED_CONTRACT`; group A. R2: `CUSTOMER_OR_COMMERCIAL`; `NON_CANCELLABLE_COMMITMENT`; group B (different counterparty). | `MEANINGFUL_MULTI_SOURCE` (2 qualifying, 2 known groups) | `ASSESSED_ZERO_RELATIONSHIPS` | `ASSESSED_ZERO_RELATIONSHIPS` | `ASSESSED_ZERO_RELATIONSHIPS` |
| 2. Customer + regulator | R1: `CUSTOMER_OR_COMMERCIAL`; `SIGNED_CONTRACT`; group A. R2: `REGULATORY_OR_CERTIFICATION`; `NOT_APPLICABLE`; group C. | `MEANINGFUL_SINGLE_SOURCE` (only R1 qualifies for this dimension) | `ASSESSED_ZERO_RELATIONSHIPS` | `MEANINGFUL_SINGLE_SOURCE` (only R2) | `ASSESSED_ZERO_RELATIONSHIPS` |
| 3. Technical partner + regulator | R1: `STRATEGIC_OR_TECHNICAL_PARTNER`; `PILOT_OR_TRIAL` (below qualifying floor); group D. R2: `REGULATORY_OR_CERTIFICATION`; `NOT_APPLICABLE`; group C. | `ASSESSED_ZERO_RELATIONSHIPS` — **not inferred from R1 or R2**; nothing here even addresses commercial demand | `WEAK` (R1 is a candidate but does not qualify — `PILOT_OR_TRIAL` is below the `DEPLOYMENT` floor) | `MEANINGFUL_SINGLE_SOURCE` (R2) | `ASSESSED_ZERO_RELATIONSHIPS` |
| 4. Investor + customer, same or different counterparty | (a) *different* counterparties, two records: R1 `FINANCING_OR_INVESTOR`; group E. R2 `CUSTOMER_OR_COMMERCIAL`; `SIGNED_CONTRACT`; group A. | `MEANINGFUL_SINGLE_SOURCE` (R2 only — R1 never contributes) | `ASSESSED_ZERO_RELATIONSHIPS` | `ASSESSED_ZERO_RELATIONSHIPS` | `MEANINGFUL_SINGLE_SOURCE` (R1) |
| 4b. Investor + customer, **same counterparty, one record** (§C) | R1: `relationship_category=CUSTOMER_OR_COMMERCIAL`, `additional_relationship_categories=(FINANCING_OR_INVESTOR,)`; `SIGNED_CONTRACT`; group A. | `MEANINGFUL_SINGLE_SOURCE` (R1 — its commercial role) | `ASSESSED_ZERO_RELATIONSHIPS` | `ASSESSED_ZERO_RELATIONSHIPS` | `MEANINGFUL_SINGLE_SOURCE` (R1 — its financing role, same relationship, capped from ever validating the thesis regardless) |
| 5. One relationship, two dimensions, plus a second source (illustrates "no double-counting") | R1: `STRATEGIC_OR_TECHNICAL_PARTNER`; `NON_CANCELLABLE_COMMITMENT`; group F (→ `TECHNICAL_PRODUCT` and, via the commitment-strength rule, `COMMERCIAL_DEMAND`). R2: `CUSTOMER_OR_COMMERCIAL`; `SIGNED_CONTRACT`; group G (different counterparty). | `MEANINGFUL_MULTI_SOURCE` (R1 and R2 both qualify for this dimension, 2 distinct known groups — R1 is not double-counted, it simply is one of the two) | `MEANINGFUL_SINGLE_SOURCE` (only R1 supports this dimension) | `ASSESSED_ZERO_RELATIONSHIPS` | `ASSESSED_ZERO_RELATIONSHIPS` |

Example 3 is the case the kickoff named explicitly: a technical partner and a regulator never combine, and never leak into, an inferred `commercial_demand` reading — it stays honestly `ASSESSED_ZERO_RELATIONSHIPS` (assessed at the component level; nothing found that even speaks to commercial demand). Example 4b is the direct demonstration of the "no duplicate records" decision: one relationship, two categories, two dimension contributions, each capped/read according to its own dimension's rules — the financing role never leaks into `commercial_demand` even though it lives on the very same relationship record as the qualifying customer role.

## What this RFC explicitly does NOT do (scope discipline)

- No numeric score anywhere, at the relationship, category, dimension, or aggregate level.
- No sub-categorization of `FINANCING_OR_INVESTOR` by round/type.
- No change to `SurvivalAssessment`, `ScenarioSet`, `Forecast`, `ExpectedEvent`, or any Phase 6-8 object.
- No change to `assess_validator_independence`, `assess_source_independence`, `resolve_validator_independence_group`, or `ExternalValidationAssessment`'s `NOT_ASSESSED`/zero-findings distinction.
- No cross-dimension combination rule of any kind — each dimension's state is computed in total isolation from the others' qualifying sets (though a single relationship may appear in more than one dimension's candidate set, per §I).
- No decision about which dimension(s) the Phase 8 classifier reads — flagged, not resolved, here.
- No mechanical, schema-enforced version of the §G grounding requirement — stated as a documented expectation, not a new hard-checked field, in this revision.

## Alternative explanations / risks

- **A single relationship carrying two categories could still be gamed** (e.g., an extraction role tempted to add `additional_relationship_categories=(CUSTOMER_OR_COMMERCIAL,)` to a financing relationship that has no real commercial substance). Mitigation: §G's grounding requirement applies to *every* category in the combined set, not just the primary one — an additional category with no source-grounded support for it specifically should be rejected the same way a primary one would be.
- **The `STRATEGIC_OR_TECHNICAL_PARTNER` → `COMMERCIAL_DEMAND` promotion rule (§I) reuses `commitment_strength` for a second purpose** (qualification floor *and* dimension-promotion trigger) — this is a deliberate reuse to avoid a new field, but a reviewer could reasonably want a distinct, explicit signal for "this partnership has real commercial terms" rather than overloading the ladder position. Flagged below.
- **`ASSESSED_ZERO_RELATIONSHIPS` at the per-dimension level is a slightly different fact than at the component level** (component-level = zero relationships recorded at all; dimension-level = the component found some relationships, just none addressing this specific dimension) — same enum value, two related-but-distinct underlying facts. This is treated as an acceptable reuse (both are honestly "assessed, found nothing relevant here") rather than as license to invent a sixth value; flagged for reviewer comfort, not proposed to change.
- **Retained from Revision 2:** no scoring formula; `FINANCING_OR_INVESTOR`'s categorical exclusion is intentional, not an oversight; category-assignment and "categorization laundering" risks are inherent to any schema-constrained LLM role, not unique to this RFC.

### Remaining normative decisions (flagged for reviewer sign-off, not resolved by this RFC)

1. **Which `ValidationDimension`(s) the Phase 8 classifier's own `ValidationState` input should read** — most naturally `commercial_demand` alone (since §35.3's classes are framed around the thesis's core commercial claim), but this requires its own revision to `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md`, not decided here.
2. **Whether `commitment_strength` reaching `SIGNED_CONTRACT`/`NON_CANCELLABLE_COMMITMENT` should require its own explicit evidence citation**, mirroring `economic_validation_evidence`, rather than the documented-but-unenforced expectation in §G.
3. **Whether reusing `commitment_strength` as both the qualification floor and the `STRATEGIC_OR_TECHNICAL_PARTNER → COMMERCIAL_DEMAND` promotion trigger (§I) is the right mechanism**, or whether a distinct, explicit "has real commercial terms" signal should exist instead.
4. **The `domain_relevance ≥ MEDIUM` floor's exact cutoff** — locked in as `{MEDIUM, HIGH}` this revision per the kickoff's explicit decision, but the underlying question of whether `MEDIUM` itself is calibrated correctly remains open for future review.

## Historical cases affected

None yet.

## Expected benefit

Prevents the specific failure mode this revision was tasked with closing: heterogeneous evidence (regulatory, technical, commercial, financing) can no longer be silently folded into one undifferentiated "strong validation" reading. Each dimension's strength is independently visible, independently traceable to its own contributing relationships, and immune to inflation from evidence that speaks to a different claim — while still allowing one relationship to honestly support more than one claim, and one counterparty to honestly play more than one role, without duplicate records or double-counted independence.

## Potential failure mode

- A profile with four dimensions is more to consume correctly than a single flat state — a future classifier implementation that carelessly takes "the best state across all dimensions including `financing_capital`" would silently reintroduce the exact bug this RFC exists to prevent. This is called out explicitly (§ aggregation, "explicit cap") precisely because it is the most likely implementation mistake.
- Retained from Revision 2: an over-permissive `qualifies()` floor could still over-credit weak commercial signals; the `DEPLOYMENT`-or-higher floor remains the mitigation.

## Simple baseline comparison

Unchanged: a single flat state (Revision 2) is simpler but was shown, by the kickoff's own example, to lose exactly the distinction that matters; a per-relationship free-text description with no dimension mapping (never proposed) would be simpler still but unauditable. The per-dimension profile is the smallest representation that preserves the required distinctions without inventing a score.

## Validation results

None yet — same three-stage distinction as every other RFC in this codebase.

## Hidden-test result

Not yet run.

## Decision

**PENDING — not yet approved**, but structurally complete. The base taxonomy (§A/§B) is approved per the kickoff's explicit decisions; this revision resolves the one remaining issue (dimension-blindness) with the smallest available mechanism (a derived enum plus a per-dimension application of the already-approved aggregation rule, plus one small additive field for the no-duplicate-records requirement) rather than a new score or a heavier schema change. No `research/validation.py` code has been changed. Recommend approval of this RFC as the taxonomy's final design; the one necessary follow-on (a matching revision to `docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md` specifying which dimension(s) it consumes) is separate work, tracked as "Remaining normative decision #1," not a blocker on approving *this* RFC's own content.

## Implementation note (non-binding, for whichever slice eventually implements this)

Two additive, non-`Optional` fields on `ValidatorRelationship`: `relationship_category: RelationshipCategory` (default `UNCATEGORIZED`) and `additional_relationship_categories: tuple[RelationshipCategory, ...]` (default `()`), plus `commitment_strength: CommitmentStrength` (default `NOT_APPLICABLE`), with the §B/§C cross-invariants enforced in `__post_init__`. Two new pure functions: `supported_dimensions(relationship) -> frozenset[ValidationDimension]` (§I) and `resolve_validation_profile(assessment, relationships) -> ExternalValidationProfile` (§ aggregation), both composing with the existing `assess_validator_independence` unmodified. Backward-compatible, schema-additive; still production code requiring its own implementation slice, fixture migration, tests, and checkpoint entry, explicitly out of scope for this documentation-only task.
