# Phase 5 Checkpoint Report — Structured Research: External Validation Analyst

**Status: round 3 (integration) correction applied, ready for review.** Builds on `docs/PHASE_5_EVIDENCE_EXTRACTOR_CHECKPOINT.md` (role 1), `docs/PHASE_5_CAUSAL_ANALYST_CHECKPOINT.md` (role 2, round-2 corrected), and `docs/PHASE_5_EXPECTATIONS_ANALYST_CHECKPOINT.md` (role 3, round-2 corrected). This pass first applied two narrow Expectations Analyst corrections (§0 below — carried over from the prior checkpoint's own round-2 section, already committed as `d6522b0`; no further change needed to `expectations.py`/`expectations_analyst.py` in this pass), then added role 4, the External Validation Analyst (`docs/ENGINE_SPEC.md` §9.1, §35.2, §81.5, §81.10), at 456/456 (round 1). An independent review then found two structural External Validation contract gaps, corrected in round 2 (see §13 below), at 460/460. A later, integration-focused review (during the Research Synthesizer kickoff) found one further gap specific to this role — zero-relationship runs were not durably distinguishable from "never run" — corrected in round 3 (§14 below). Full suite: **537/537 passing** (508 pre-existing + 29 in `test_validation_analyst.py`, up from round 2's 27). No Phase 0.5-4 file, and no file from the Evidence Extractor/Causal Analyst/Expectations Analyst slices, was modified. `docs/ENGINE_SPEC.md` and every governance document are untouched. `methodology_v2.2` unchanged.

## 0. Expectations Analyst corrections (carried forward, already committed)

Per the previous session's independent review, two contract gaps were fixed in `d6522b0` before this slice began: (1) a cited `CausalAnalysis`'s `company_id`/`security_id` is now validated against the `ExpectationsGap` both eagerly in `ExpectationsAnalyst.interpret()` and again at repository storage; (2) `potential_mismatch_note` now additionally requires at least one surviving business-side reference (`business_evidence_claim_ids` or `supporting_causal_edge_ids`), both as a direct-construction invariant and as an analyst-level downgrade (`MISMATCH_NOTE_WITHOUT_BUSINESS_SUPPORT`). See `docs/PHASE_5_EXPECTATIONS_ANALYST_CHECKPOINT.md` §12 for full detail. This pass verified both remain in place and green, and did not touch either file further.

## 1. External Validation Analyst architecture

### 1.1 Purpose and boundary

`ExternalValidationAnalyst.assess()` answers "what sophisticated third party has independently evaluated this company, what did they actually commit, and what do they stand to lose if wrong" — it produces `ValidatorRelationship` records, never a verdict on whether the stock is cheap, whether the company will survive, whether the relationship is economically attractive, or whether to buy. It takes **explicit, caller-selected** inputs only: a `Sequence[ResearchClaim]` and an optional `disclosed_validator_identities` mapping. It never queries a repository for "every claim about this company," never re-runs the Evidence Extractor, and never performs web browsing or document retrieval — ingestion and interpretation remain separate systems, matching the kickoff's explicit "the external system that gathers documents is separate from the analyst that interprets already-ingested evidence."

### 1.2 Why identity resolution has no LLM code path

`ValidatorRelationship.validator_id`, when known, comes from exactly one place: the caller-supplied, pre-vetted `disclosed_validator_identities: Mapping[str, str]` passed into `assess()`. The semantic function's raw output may propose a `validator_id`, but `_validate_relationship` rejects any value not already a key in that mapping with `INFERRED_VALIDATOR_IDENTITY` — there is no code path, prompt-trust boundary, or fallback by which free-text LLM output becomes a stored identity. This is what makes "the system must not infer a famous counterparty identity merely from deal size, industry clues, or management hints" (§9.1) a schema guarantee rather than an instruction the model could ignore — proven directly by `test_llm_supplying_an_id_outside_disclosed_identities_is_rejected_as_inferred`.

## 2. Validator relationship schema (`src/investment_engine/research/validation.py`)

- **`ValidatorIdentityStatus`** — `NAMED` / `UNDISCLOSED`, a first-class field, never a null the caller forgot to fill in.
- **`AssessmentLevel`** — `LOW` / `MEDIUM` / `HIGH` / `UNKNOWN`, a new, deliberately local enum for §35.2's six qualitative components (`domain_relevance`, `diligence_depth`, `economic_exposure`, `reputational_exposure`, `recency`, plus reuse of Phase 1's `ClaimDirectness` for `evidence_directness`) — not a reuse of Phase 2's identically-shaped `EvidenceQuality`, to avoid conflating change-discovery evidence quality with validator-relationship assessment.
- **`RelationshipCurrentStatus`** — `ACTIVE` / `TERMINATED` / `LAPSED` / `UNKNOWN`, representing negative/reversal evidence as a first-class state.
- **`ValidatorRelationship`** — the full §9.1 contract: identity (`validator_identity_status`, `validator_id`, `validator_type`), relationship shape (`relationship_type`, `relationship_start`/`end`, `current_status`), all seven independently-visible §35.2 qualitative assessments (`validator_credibility` — round 2 addition — plus `domain_relevance`, `diligence_depth`, `economic_exposure`, `reputational_exposure`, `recency`) plus `evidence_directness`, `source_ids` (required non-empty — a relationship is never asserted without at least one `ResearchClaim` reference), `economic_validation_evidence` (required non-empty whenever `economic_exposure is HIGH`, enforced in `__post_init__` — a high rating can never rest on unstated reasoning), `validator_independence_group` (see §4 — round 2: origin now restricted to deterministic/pre-vetted information only), `confidence`, point-in-time fields, and the §81.10 economics/incentives fields (all optional, defaulted `None`), plus the usual §34 model/run metadata.
- **`ValidatorRelationshipRepository`/`InMemoryValidatorRelationshipRepository`** — keyed by permanent `relationship_id`; validates every `source_id` against a real `ResearchClaimRepository` and enforces `require_dependent_not_before_dependency` against each cited claim. A later identity disclosure or status change is always a **new** relationship record, never a mutation of an old one (proven by `test_identity_disclosed_later_is_a_new_relationship_never_a_retroactive_edit`).

## 3. Source independence vs. validator independence — kept structurally separate

Two completely different questions, answered by two independent mechanisms that never reference each other's data:

| | Question | Mechanism | Keyed by |
|---|---|---|---|
| **Source independence** | Are these genuinely independent *documents*, or derivative reporting of the same underlying disclosure? | `assess_source_independence` — pure composition over Phase 1's (round-2 corrected) `evidence_lineage.assess_independence`; never re-derives its logic | `document_version_id` |
| **Validator independence** | Are these genuinely different *third parties*, or one counterparty in several roles? | `assess_validator_independence`/`resolve_validator_independence_group` — a new, small, local mechanism that never touches `source_ids` or lineage | `validator_id` (or an explicit override group) |

`ValidatorRelationship.source_ids` are `ResearchClaim` ids (matching every other Phase 5 role's evidence-reference convention), not document ids directly; `assess_source_independence` resolves each cited claim to its underlying `supporting_evidence` document ids before delegating to Phase 1's lineage module, so ten wire reports of one press release, cited by ten different relationships, still resolve to one evidence family (`test_derivative_reports_of_one_press_release_resolve_to_one_family`) — while two relationships whose validator identities are genuinely distinct remain two separate validator families regardless of how their evidence resolves (`test_two_distinct_named_validators_are_separate_families`). Neither dimension is ever inferred from the other: a relationship can have known-independent sources but unknown validator independence, or vice versa.

`resolve_validator_independence_group` treats two relationships sharing the same known `validator_id` as trivially the same entity (a structural fact — "one counterparty as customer + investor + board observer is not three independent validators," `test_same_named_validator_across_two_relationships_is_one_family`), honors an explicit `validator_independence_group` override when two differently-labeled validators are later established, via caller-vetted evidence, as the same underlying counterparty (`test_caller_pre_vetted_common_underlying_entity_merges_two_distinct_labels` — round 2), and — critically — never splits `UNDISCLOSED` relationships into synthetic independent families merely because they look different: absent an explicit, pre-vetted group, an undisclosed relationship's independence is `UNKNOWN`, full stop (`test_undisclosed_validators_are_never_assumed_independent`). **Round 2 correction:** see §13 — the *origin* of that override value is now restricted to deterministic/pre-vetted information; it can no longer be raw LLM free text.

## 4. Prestige handling — underlying evidence, not a name

There is no `validator_prestige` field anywhere in the schema, and no code path lets a well-known `validator_id` upgrade any of the seven qualitative components (including `validator_credibility` itself — round 2 addition): `test_named_prestigious_validator_with_unassessed_components_is_stored_as_weak_not_upgraded` constructs a relationship with `validator_id="FAMOUS-FUND"` and no other assessed fields, and confirms `validator_credibility`/`domain_relevance`/`diligence_depth`/`economic_exposure` all remain `UNKNOWN` — exactly the honest default, never silently promoted because the name is recognizable (also `test_named_famous_validator_without_credibility_evidence_is_unknown`, round 2). Source-grounded evidence may still support an assessed `validator_credibility` level when the semantic function actually proposes one against real evidence (`test_source_grounded_evidence_can_support_an_assessed_credibility_level`, round 2) — the field is never forced to `UNKNOWN` unconditionally, only defaulted to it. The one place a rating is disallowed without justification is enforced at the dataclass level: `economic_exposure is HIGH` requires non-empty `economic_validation_evidence`, so a HIGH rating can never rest on an unstated "everyone knows this counterparty is credible" (`test_high_economic_exposure_without_justification_is_rejected`).

## 5. Unnamed-counterparty handling

An `UNDISCLOSED` validator (`validator_id=None`, `validator_identity_status=UNDISCLOSED`) can still carry a `HIGH` `economic_exposure` rating when the underlying contractual terms are source-grounded (`test_undisclosed_validator_can_still_carry_strong_economic_validation_evidence` — a disclosed non-cancellable take-or-pay commitment, with no named counterparty at all). `ValidatorRelationship.__post_init__` raises if `validator_id` is set while `validator_identity_status` is `UNDISCLOSED` — there is no way to attach a name and still claim "undisclosed." An `UNDISCLOSED` relationship's `identity_known` property is always `False` (`test_undisclosed_validator_has_no_validator_id_stored`), so no identity/prestige credit is structurally possible regardless of deal size, industry, or management commentary. When an identity is disclosed later, that is captured as an entirely new `ValidatorRelationship` record with its own `relationship_id` and its own (later) `publicly_available_at` — the original `UNDISCLOSED` record is never mutated or retroactively upgraded (`test_identity_disclosed_later_is_a_new_relationship_never_a_retroactive_edit`).

## 6. Economics/incentives (§81.10) — kept separate from reality-validation

`ValidatorRelationship` carries eight optional, independently-populated §81.10 fields (`validator_incentives_or_conflicts`, `termination_rights`, `pricing_and_margin_economics`, `capex_or_working_capital_burden`, `customer_concentration`, `counterparty_credit_quality`, `exclusivity`, `exit_or_reversal_evidence`) alongside the reality-validation assessments, with no aggregation between the two groups: a relationship can simultaneously carry `economic_exposure=HIGH` (strong reality validation — a signed take-or-pay contract) and free text describing thin margins, heavy capex, and customer concentration, and neither conclusion overwrites the other (`test_strong_validation_evidence_coexists_with_poor_relationship_economics`). All eight fields default to `None` and impose no requirement on relationships that have no economics evidence at all (`test_economics_fields_are_optional_and_default_to_none`). `dataclasses.fields(ValidatorRelationship)` was directly checked to confirm no `validation_score`/`attractiveness`/`recommendation`-shaped field exists anywhere on the object (`test_no_aggregate_validation_score_field_exists`) — §35.2's eight component assessments are never collapsed into one score, structurally.

## 7. Evidence lineage integration

`assess_source_independence(lineage, claims, relationships, as_of)` is the only place this module touches Phase 1's `evidence_lineage`, and it does so read-only, never asserting new lineage facts itself. A relationship citing claims whose underlying documents have no lineage record at all resolves to `UNKNOWN` source independence (`test_no_lineage_assertion_resolves_to_unknown_source_independence`) — never silently treated as its own independent family, matching Phase 1's own round-2-corrected conservatism.

## 8. LLM boundary

```
TYPED INPUT (ResearchClaims, disclosed_validator_identities, disclosed_validator_group_keys)
  -> LLM VALIDATION INTERPRETATION   self._semantic_fn(ValidationAnalysisInputs) — opaque, untrusted
  -> STRICT SCHEMA VALIDATION        _validate_top_level (deterministic, zero LLM) + per-relationship
                                       _validate_relationship (identity-selection-only, group-key-
                                       selection-only [round 2], source_id existence, AssessmentLevel/
                                       status parsing, HIGH-exposure-requires-evidence, disallowed-
                                       free-text denylist, confidence range)
  -> TYPED OUTPUT                    ValidatorRelationship, stored via
                                       ValidatorRelationshipRepository (re-validates source_ids and
                                       point-in-time consistency as defense-in-depth)
```

The LLM proposes: a relationship's qualitative characterization (type, the seven §35.2 assessment levels, current status, dates), which pre-vetted identity (if any) it applies to, which pre-vetted group key (if any, round 2) it applies to, which supplied claims support it, free-text economics/incentive notes, and its own confidence. Deterministic code decides: whether the shape is even well-formed (hard fail otherwise, `ValidationAssessmentValidationError`); whether every cited `source_id` actually exists among the supplied claims (itemized, `INVENTED_SOURCE_ID`); whether the proposed `validator_id` was actually pre-vetted (itemized, `INFERRED_VALIDATOR_IDENTITY`); whether the proposed `validator_group_key` was actually pre-vetted (itemized, `INFERRED_VALIDATOR_GROUP` — round 2); whether a `HIGH` economic-exposure rating carries required justification (itemized, `HIGH_EXPOSURE_WITHOUT_EVIDENCE`); whether confidence is in range (itemized, `CONFIDENCE_OUT_OF_RANGE`); and whether free text smuggles an investment-conclusion-shaped term (itemized, `DISALLOWED_FREE_TEXT`). Every claim's point-in-time validity relative to `as_of` is checked eagerly, before the semantic call is even made, and raises rather than being downgraded (a caller-contract violation, matching the Causal/Expectations Analysts' precedent for pre-call input validation). There is no field anywhere in the accepted schema shaped like a recommendation, a trade, or an aggregate score. `validator_independence_group` itself is not, and never was, in the accepted raw schema at all — round 2 removed the one field name (`validator_independence_group`) that had accidentally been accepted directly.

## 9. Files changed

- `src/investment_engine/research/validation.py` — new; round 2: added `validator_credibility` field, updated docstrings for the independence-trust-boundary correction.
- `src/investment_engine/research/validation_analyst.py` — new; round 2: replaced the raw `validator_independence_group` field with `validator_group_key` (selection-only) + `disclosed_validator_group_keys` resolution, added `validator_credibility` to the assessed-level fields, added `INFERRED_VALIDATOR_GROUP` rejection reason.
- `src/investment_engine/research/errors.py` — added `ValidationAssessmentValidationError` (additive, round 1).
- `src/investment_engine/research/__init__.py` — new exports (additive, round 1).
- `tests/research/validation_fixtures.py`, `tests/research/test_validation_analyst.py` — round 1: 23 tests; round 2: extended to 27 (4 new: 2 credibility, 2 independence-trust-boundary; `ValidatorIndependenceTests` rewritten to use the pre-vetted group-key mechanism throughout); round 3: extended to 29 (2 new: `PersistedAssessmentEnvelopeTests`).
- No Phase 0.5-4 file, and no file from the Evidence Extractor/Causal Analyst/Expectations Analyst slices, was modified.

## 10. Tests and results

29 tests in `test_validation_analyst.py` (round 3), full suite green:

```
Ran 537 tests in 0.335s — OK
```

(508 pre-existing tests untouched and passing, + 29 in this file, up from round 2's 27.)

| Category | Count | Covered by |
|---|---|---|
| Prestige vs. evidence | 4 | `PrestigeVsEvidenceTests` |
| Source dependence | 3 | `SourceDependenceTests` |
| Validator independence | 6 | `ValidatorIndependenceTests` |
| Unnamed counterparties | 4 | `UnnamedCounterpartyTests` |
| Economics separation | 3 | `EconomicsSeparationTests` |
| Evidence integrity | 5 | `EvidenceIntegrityTests` |
| Determinism | 2 | `DeterminismTests` |
| Persisted assessment envelope (round 3) | 2 | `PersistedAssessmentEnvelopeTests` |

No existing test anywhere in the suite was weakened. The one round-1 test that directly exercised the removed trust path (`test_explicit_independence_group_overrides_default_id_based_grouping`) was replaced by `test_caller_pre_vetted_common_underlying_entity_merges_two_distinct_labels`, which proves the same outcome (two distinct named validators merged into one family) through the corrected, pre-vetted mechanism rather than raw LLM free text.

## 11. Unresolved methodology decisions

1. **No deterministic aggregation or ranking of validator relationships is defined.** §35.2 explicitly withholds this in this slice; a future Research Synthesizer role may combine relationships across validators, but nothing here proposes what that combination rule should be.
2. **`relationship_type` is free text**, matching `claims.py`'s `claim_type` precedent — `ENGINE_SPEC.md` defines no canonical closed vocabulary for relationship types (customer, investor, board observer, licensor, etc.), so inventing one here would be an uncontrolled methodology decision.
3. **`validator_independence_group`'s override value is caller-pre-vetted, but the vetting process itself is external to this module** (round 2) — same as `disclosed_validator_identities`, `disclosed_validator_group_keys` is trusted input; an incorrect pre-vetted mapping (over- or under-grouping asserted upstream) is possible if the underlying research is wrong. This mirrors Phase 1's `evidence_independence_group` precedent exactly and is treated the same way: an explicit, vetted assertion, auditable but not infallible, always preferred over defaulting to an inferred grouping — but, unlike round 1, never an LLM-authored one.
4. **No cross-relationship consistency check** (e.g., a `TERMINATED` relationship whose `relationship_end` predates a `source_id`'s `publicly_available_at`) is enforced beyond the existing point-in-time discipline — left for a future review if it proves necessary.

## 12. Intentionally unbuilt

Confirmed **not built** in this pass: Survival/Reality Assessor, Adversarial Analyst, Research Synthesizer, Validated-Asymmetry classification, and all of Phase 6. Nothing in `validation.py`/`validation_analyst.py` reads or writes any Survival/Reality, Adversarial, or Reference-Class concept, and no aggregation across validator relationships or roles is performed anywhere in this slice.

## 13. Round-2 correction (this update)

An independent review accepted the round-1 architecture but found two structural contract gaps, corrected here without otherwise redesigning the component:

**1. Missing `VALIDATOR_CREDIBILITY` component.** §35.2 names eight separate component assessments; round 1's schema only carried seven (it omitted `VALIDATOR_CREDIBILITY` itself, conflating it implicitly with the other qualitative fields). Fixed by adding `validator_credibility: AssessmentLevel` to `ValidatorRelationship` as its own independently-visible field, validated exactly like the other five coarse levels (`UNKNOWN` default, never inferred from `validator_id`/fame — `test_named_famous_validator_without_credibility_evidence_is_unknown`), while still permitting a genuinely source-grounded assessment when the semantic function actually proposes one (`test_source_grounded_evidence_can_support_an_assessed_credibility_level`). No aggregate score was introduced alongside it — `test_no_aggregate_validation_score_field_exists` (round 1) continues to pass unchanged.

**2. Validator independence was LLM-authored free text.** Round 1's raw schema accepted `validator_independence_group` directly from semantic-function output — a plain string the LLM could set to anything. This meant an LLM could manufacture *either* false independence (assign two `UNDISCLOSED` relationships different made-up strings, so `assess_validator_independence` would count them as two confirmed-independent validators with zero actual evidence of distinctness) *or* false correlation (assign two genuinely distinct named validators the same made-up string, merging them incorrectly). Fixed by removing `validator_independence_group` from the accepted raw schema entirely and replacing it with `validator_group_key`: the semantic function may only *select* a key already present in a new caller-supplied, pre-vetted `disclosed_validator_group_keys: Mapping[str, str]` mapping (passed into `ExternalValidationAnalyst.assess()` and threaded through `ValidationAnalysisInputs`, mirroring `disclosed_validator_identities` exactly); the actual group value stored on `ValidatorRelationship.validator_independence_group` is looked up from that mapping, never taken from raw LLM text. A `validator_group_key` outside the mapping is rejected outright (`INFERRED_VALIDATOR_GROUP`), matching `INFERRED_VALIDATOR_IDENTITY`'s existing precedent. The default behavior (no key selected) is unchanged: a `NAMED` validator's group defaults to its own vetted `validator_id`; an `UNDISCLOSED` validator's group remains `None` (`UNKNOWN`) unless a pre-vetted key explicitly establishes otherwise. Source/document independence (`assess_source_independence`, Phase 1's `evidence_lineage`) was not touched at all — the two independence axes remain structurally separate, and this correction affected only the validator axis's trust boundary, not its logic or its separation from the source axis.

Neither fix touched `EvidenceExtractor`, `CausalAnalyst`, `ExpectationsAnalyst`, `ResearchClaim`, `evidence_lineage.py`, or any Phase 0.5-4 file. `assess_validator_independence`/`resolve_validator_independence_group`'s own logic (round 1) is unchanged — only where `validator_independence_group`'s *value* is permitted to come from changed.

## 14. Round-3 correction (integration, this update)

An independent review, conducted specifically ahead of the Research Synthesizer kickoff, accepted the round-2 architecture but found one integration/audit gap: **a validation run producing zero `ValidatorRelationship`s left no durable trace of having run at all.** `ExternalValidationAnalyst.assess()` returns a transient `ValidationAssessmentResult`; only the individual `ValidatorRelationship`s it produces were ever persisted. Once that transient result is discarded, "the role ran and found nothing" and "the role was never run" both resolve to the same observable state — zero stored relationships — which the Research Synthesizer (and any later historical evaluation) needs to be able to tell apart.

Fixed by adding `ExternalValidationAssessment` — a small, permanent, run-level envelope referencing `relationship_ids` (possibly empty) and the run's `unknowns`, plus the usual point-in-time and §34 model/run metadata. `ExternalValidationAnalyst.assess()` now always constructs and stores one, via a new `InMemoryExternalValidationAssessmentRepository` (new constructor dependency), regardless of how many relationships survived validation; `ValidationAssessmentResult` now carries the stored `assessment` directly. The envelope deliberately duplicates nothing from `ValidatorRelationship` itself (no `economic_exposure`, `validator_id`, etc. — verified by direct field introspection in `test_non_empty_run_envelope_references_relationship_ids_without_duplicating_fields`) and does not preserve rejected/malformed LLM items (those already have their own itemized audit trail in `ValidationAssessmentResult.rejected_relationships` at call time). `test_zero_relationship_run_persists_an_assessed_no_findings_envelope` proves a zero-relationship run is now durably queryable and distinguishable from "never run."

This correction touched only `validation.py`/`validation_analyst.py`/fixtures/tests — no other Phase 5 role's file was modified.

## Scope confirmation

- `methodology_v2.2` remains active (unedited by this pass).
- No autonomous trading/sizing — nothing in this module can produce a trade action; the schema has no field for one.
- No multi-agent framework — one plain method (`ExternalValidationAnalyst.assess()`), zero agent loop/memory/tool-use, matching every prior Phase 5 slice.
- No prestige score — no field, computed property, or code path anywhere converts a validator's name or fame into a numeric or qualitative credibility boost; every component assessment (including `validator_credibility` itself) is populated only from what the semantic function explicitly asserted and what deterministic validation allowed to survive.
- No automatic investment-attractiveness conclusion — the schema has no recommendation/score/attractiveness field, and free text is screened against a denylist of investment-conclusion-shaped terms.
- Unnamed counterparties never receive inferred identity or prestige credit — `validator_id` can only ever be `None` or a key from the caller-supplied `disclosed_validator_identities` mapping; there is no code path from free-text LLM output to a stored identity.
- Validator independence can never be manufactured by the LLM — `validator_independence_group`'s value can only ever be `None`, a vetted `validator_id`, or a value resolved from the caller-supplied `disclosed_validator_group_keys` mapping; there is no code path from free-text LLM output to a stored group.
- (Round 3) A zero-relationship completed run is durably distinguishable from the role never having run — `ExternalValidationAssessment` persists this state; the Research Synthesizer relies on this to represent `NOT_ASSESSED` vs. `ASSESSED_NO_FINDINGS` correctly.

## Recommendation for next slice

(Superseded — recorded when this was role 4 of 6.) See `docs/PHASE_5_SURVIVAL_REALITY_ASSESSOR_CHECKPOINT.md` (role 5), `docs/PHASE_5_ADVERSARIAL_ANALYST_CHECKPOINT.md` (role 6), and `docs/PHASE_5_RESEARCH_SYNTHESIZER_CHECKPOINT.md` (role 7, final) for the slices built after this correction.
