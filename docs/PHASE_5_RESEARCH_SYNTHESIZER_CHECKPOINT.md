# Phase 5 Checkpoint Report — Structured Research: Research Synthesizer (FINAL)

**Status: ready for review. Phase 5 structured research is complete.** Builds on `docs/PHASE_5_EVIDENCE_EXTRACTOR_CHECKPOINT.md` (role 1), `docs/PHASE_5_CAUSAL_ANALYST_CHECKPOINT.md` (role 2, round-2 corrected), `docs/PHASE_5_EXPECTATIONS_ANALYST_CHECKPOINT.md` (role 3, round-2 corrected), `docs/PHASE_5_EXTERNAL_VALIDATION_ANALYST_CHECKPOINT.md` (role 4, round-3 corrected), `docs/PHASE_5_SURVIVAL_REALITY_ASSESSOR_CHECKPOINT.md` (role 5, round-2 corrected), and `docs/PHASE_5_ADVERSARIAL_ANALYST_CHECKPOINT.md` (role 6, round-2 corrected). This pass first applied two final Phase 5 integration corrections (§0 below — already committed as `03fd751`), then added role 7, the Research Synthesizer (`docs/ENGINE_SPEC.md` §33.5) — the last Phase 5 role. Full suite: **572/572 passing** (537 pre-existing + 35 new in `test_research_synthesizer.py`). No Phase 0.5-4 file, and no file from the Evidence Extractor/Causal Analyst/Expectations Analyst slices, was modified. `docs/ENGINE_SPEC.md` and every governance document are untouched. `methodology_v2.2` unchanged.

## 0. Final Phase-5 integration corrections (already committed)

Committed as `03fd751` before this slice began: (1) `AdversarialAnalyst.challenge()` now canonicalizes `claims`/`validator_relationships` by stable id BEFORE both hashing and building `AdversarialAnalysisInputs`, closing a gap where the hash was already order-independent but the actual semantic inputs were not; (2) `ExternalValidationAnalyst.assess()` and `AdversarialAnalyst.challenge()` now always construct and persist a run-level envelope (`ExternalValidationAssessment`/`AdversarialAssessment`) — including when zero child records survive validation — closing the representational gap where "ran and found nothing" was indistinguishable from "never run." The Research Synthesizer (this slice) directly depends on both corrections: it consumes the persisted envelopes to compute `ComponentStatus`, and applies the same claim/relationship/challenge canonicalization pattern from its own first line of code. See `docs/PHASE_5_EXTERNAL_VALIDATION_ANALYST_CHECKPOINT.md` §14 and `docs/PHASE_5_ADVERSARIAL_ANALYST_CHECKPOINT.md` §13 for full detail. Full suite was 537/537 after that correction, confirmed again at the start of this slice.

## 1. Research Synthesizer architecture — input/output boundary

`ResearchSynthesizer.synthesize()` takes one real, already-stored `CausalAnalysis` (the primary, required input) plus entirely optional explicit context: `claims`, `expectations_interpretation`, `external_validation_assessment` (+ the `validator_relationships` it references), `survival_assessment`, `adversarial_assessment` (+ the `adversarial_challenges` it references). It returns a `ResearchSynthesisResult` wrapping one stored `ResearchSynthesis`. Per §33.5 ("Combines validated structured outputs. Does not trade."), this role is explicitly NOT "one more analyst that redoes all the reasoning" and NOT "should I buy the stock" — it assembles; it never overwrites. It never queries a repository itself, never browses, and never reruns any prior analyst — every component is exactly what the caller explicitly supplied.

## 2. Synthesis schema (`src/investment_engine/research/synthesis.py`)

- **`ComponentStatus`** — `NOT_ASSESSED` / `ASSESSED` / `ASSESSED_NO_FINDINGS`. `ASSESSED_NO_FINDINGS` only ever applies to the two zero-to-many roles (External Validation, Adversarial); the other three (Causal — always `ASSESSED`, mandatory input; Expectations; Survival) are single-object components, so they are only ever `NOT_ASSESSED` or `ASSESSED`.
- **`SynthesisFinding`** — `finding_text` plus four separate reference-id tuples (`supporting_claim_ids`, `supporting_causal_edge_ids`, `supporting_validator_relationship_ids`, `supporting_challenge_ids`). `__post_init__` raises unless at least one of the four is non-empty — a finding citing nothing cannot be constructed at all (§4).
- **`SynthesisDisagreement`** — `description`, `causal_edge_id`, `challenge_id`. Deliberately has NO "winner"/"resolution"/"resolved_in_favor_of" field — its mere existence means disputed, unresolved; there is nothing else it could mean, since the schema has no mechanism to resolve one (§6).
- **`ResearchSynthesis`** — five component-id references (`causal_analysis_id` required; the other four optional), five parallel `ComponentStatus` fields, `findings`, `disagreements`, `contradicting_evidence_claim_ids`, `unknowns`, `resolution_conditions`, an optional `synthesis_narrative`, plus the usual point-in-time and §34 model/run metadata. There is deliberately no field anywhere named `survival_status`, `identifiability_status`, `validator_credibility`, `mispricing`, `undervalued`/`overvalued`, or any other prior-role scalar — every prior conclusion is reached by following the relevant id reference to its real, immutable source object (§4, verified directly by field introspection in several tests, e.g. `test_no_prestige_based_upgrade`, `test_potential_mismatch_does_not_become_automatic_mispricing`).
- **`InMemoryResearchSynthesisRepository`** — re-validates every component reference (existence, company/security association, point-in-time consistency) and every finding/disagreement's structural grounding against the real, already-stored objects. Notably does NOT require a `ValidatorRelationshipRepository` or `AdversarialChallengeRepository` directly: a cited `supporting_validator_relationship_id`/`supporting_challenge_id`/`challenge_id` is checked for membership in the real, already-validated `ExternalValidationAssessment.relationship_ids`/`AdversarialAssessment.challenge_ids` instead — those envelopes are themselves the enforcement boundary for "does this id actually belong to this run," so re-deriving it from a second repository would be redundant.

## 3. Grounding model — how synthesized findings map back to validated components

Every `SynthesisFinding` must cite at least one already-existing reference from the union of: supplied claims, causal edges from the supplied `CausalAnalysis`, validator relationships from the supplied `ExternalValidationAssessment`, and adversarial challenges from the supplied `AdversarialAssessment`. `research_synthesizer.py`'s `_validate_finding` filters each of the four reference lists against the real, explicitly-supplied ids (itemized, non-fatal — an individual invented id is simply dropped, `test_invented_causal_edge_or_validator_relationship_reference_is_dropped`); if ALL FOUR lists end up empty after filtering, the entire finding is dropped (`UNGROUNDED_FINDING`, `test_free_text_finding_without_grounding_is_rejected`) rather than stored with an empty grounding trail. This is the direct, structural implementation of "the LLM must not invent a new factual finding with no source component" (§33.5 kickoff) — an ungrounded assertion simply cannot become a `SynthesisFinding` object at all, since `SynthesisFinding.__post_init__` itself refuses to construct one.

## 4. Disagreement preservation — how causal claims and adversarial attacks remain simultaneously visible

A `SynthesisDisagreement` references a real `causal_edge_id` (validated against the supplied `CausalAnalysis`'s own edges) and a real `challenge_id` (validated against the supplied `AdversarialAssessment`'s `challenge_ids`) — both required, both itemized-rejected (the whole disagreement dropped) if invented. `test_causal_claim_and_adversarial_challenge_both_survive` constructs a synthesis with BOTH a `SynthesisFinding` restating the Causal Analyst's preferred explanation AND a `SynthesisDisagreement` connecting that same edge to a genuine adversarial challenge — both are stored side by side, with no code path that "nets them together" into one conclusion. `test_synthesizer_cannot_mutate_original_causal_edge` confirms the underlying `CausalAnalysis`/`CausalEdge` are bit-for-bit, reference-identical before and after synthesis (frozen dataclasses make this structurally impossible, not merely a convention — the exact same guarantee the Adversarial Analyst itself already established one level down). `test_challenge_counterevidence_remains_visible` confirms an `AdversarialChallenge`'s own `contradictory_to_challenge_claim_ids` (evidence favorable to the original thesis) is untouched and independently visible on the real, stored challenge object — the Synthesizer never reads or copies it, so there is nothing for it to accidentally drop. `test_no_forced_winner_between_thesis_and_challenge` confirms `SynthesisDisagreement` has no `winner`/`resolution`/`resolved_in_favor_of` field via direct schema introspection.

## 5. Component completion state

Computed purely from what the caller supplied, per component, never from the semantic function's narrative or from re-running/re-interpreting a component: `causal_status` is always `ASSESSED` (a mandatory input); `expectations_status`/`survival_component_status` are `ASSESSED` iff the corresponding object was supplied, else `NOT_ASSESSED`; `external_validation_status`/`adversarial_status` are `NOT_ASSESSED` if no envelope was supplied, `ASSESSED_NO_FINDINGS` if the envelope's `relationship_count`/`challenge_count` is zero, and `ASSESSED` otherwise. `test_missing_optional_components_are_not_assessed`, `test_completed_zero_result_external_validation_is_assessed_no_findings`, and `test_completed_zero_result_adversarial_is_assessed_no_findings` prove all three states are reachable and distinct; `test_zero_relationships_after_assessment_differs_from_not_assessed` and `test_zero_challenges_after_completed_analysis_differs_from_role_not_run` prove the two `NOT_ASSESSED`-vs-`ASSESSED_NO_FINDINGS` pairs are genuinely distinguishable in the same test, not merely theoretically.

## 6. Expectations handling

`expectations_interpretation_id` is a pure reference — no `identifiability_status`/`model_applicability`/`consensus_status`/implied numeric value is copied onto `ResearchSynthesis` at all. `test_partially_identified_remains_conditional`, `test_underidentified_remains_underidentified`, and `test_model_inapplicable_cannot_become_a_clean_expectation` each solve a genuine Phase 4 `ExpectationsGap` (via the real, frozen `ReverseDCFEngine`, never a hand-built stand-in) into each of the three states and confirm the referenced `ExpectationsInterpretation`'s own already-verified status fields are exactly what Phase 4 established — the Synthesizer neither reads nor could alter them, since it stores only the id. `test_potential_mismatch_does_not_become_automatic_mispricing` confirms there is no `mispricing`/`undervalued`/`overvalued` field anywhere on the schema.

## 7. External Validation handling

`external_validation_assessment_id`/`validator_relationships` are references only — no `validator_credibility`, `domain_relevance`, `economic_exposure`, or any other §35.2 component assessment is copied onto `ResearchSynthesis` (`test_no_prestige_based_upgrade`). `test_strong_reality_validation_and_poor_economics_coexist` stores two independent findings — one citing a validated relationship as demand evidence, one citing separate claims about weak contract economics — in the same synthesis, neither overwriting the other. `test_source_and_validator_independence_remain_separate` confirms neither independence axis (Phase 1 source lineage, or `validation.py`'s own validator independence) is duplicated here at all; both remain exclusively owned by their existing, already-corrected mechanisms. `test_zero_relationships_after_assessment_differs_from_not_assessed` is the concrete zero-vs-absent proof (§9).

## 8. Survival handling

`survival_assessment_id` is a pure reference — `SurvivalStatus` itself is never copied onto `ResearchSynthesis`. `test_fail_remains_fail_and_blocker_remains_visible` stores a `FAIL` `SurvivalAssessment`, synthesizes successfully, and confirms the REAL, referenced object still reads `FAIL` with `blocks_validated_asymmetry_classification is True` — nothing about running the synthesis touches it. `test_unknown_remains_unknown` proves the same for `UNKNOWN`. `test_strong_upside_or_validation_cannot_overwrite_fail` combines a `FAIL` survival assessment with a fully-supported, positive external-validation finding in the SAME synthesis and confirms the referenced survival assessment still reads `FAIL` — there is no code path in this module that aggregates component "sentiment" into an upgraded status, because there is no status computation here at all; `blocks_validated_asymmetry_classification` remains available for a FUTURE Validated-Asymmetry Classification role to consume, but this module does not perform that classification itself.

## 9. Adversarial handling

`adversarial_assessment_id`/`adversarial_challenges` are references only — `ChallengeEvidenceStatus` is never copied onto `ResearchSynthesis`; a reader follows `supporting_challenge_ids`/`disagreement.challenge_id` to the real, already-labeled `AdversarialChallenge` object. `test_evidence_backed_stays_distinct_from_unverified_hypothesis` stores two challenges (one of each status) and confirms the referenced objects still carry their own distinct, unaltered status after synthesis — the Synthesizer has no field that could conflate them. `test_challenge_counterevidence_remains_visible` (§4) additionally confirms `contradictory_to_challenge_claim_ids` survives untouched. `test_zero_challenges_after_completed_analysis_differs_from_role_not_run` is the concrete zero-vs-absent proof.

## 10. LLM boundary

```
EXPLICIT VALIDATED COMPONENT OUTPUTS (CausalAnalysis, ResearchClaims?,
    ExpectationsInterpretation?, ExternalValidationAssessment+ValidatorRelationships?,
    SurvivalAssessment?, AdversarialAssessment+AdversarialChallenges?)
  -> LLM SYNTHESIS                self._semantic_fn(ResearchSynthesisInputs) — opaque,
                                     untrusted; receives all five ComponentStatus values
                                     as already-established context
  -> STRICT DETERMINISTIC VALIDATION  _validate_top_level (hard-fail: shape, unrecognized
                                        top-level field, disallowed free text in narrative-
                                        level fields) + per-finding/per-disagreement
                                        itemized validation (invented reference filtering,
                                        UNGROUNDED_FINDING drop, disallowed free text drops
                                        the whole item)
  -> TYPED RESEARCH SYNTHESIS      ResearchSynthesis, stored via ResearchSynthesisRepository
                                     (re-validates every component reference and every
                                     finding/disagreement's grounding as defense-in-depth)
```

The LLM may: summarize; identify cross-component agreements/disagreements (as `SynthesisFinding`/`SynthesisDisagreement` proposals, each requiring real grounding); group unknowns; propose resolution conditions; write a concise `synthesis_narrative`. Deterministic code decides: whether the shape is even well-formed (hard fail otherwise, `ResearchSynthesisValidationError`); whether every cited reference actually exists among the supplied components (itemized, non-fatal for individual references; `UNGROUNDED_FINDING`/dropped-whole-item when nothing survives); entity/security correspondence and point-in-time validity for every supplied component (eager, hard-fail, before the semantic call is even made); and whether free text anywhere smuggles a recommendation, position-sizing, price-target, overall-conviction/research/validation/thesis-score, Validated-Asymmetry-class, or scenario-probability concept (word-boundary matched denylist — hard fail at the top level for `synthesis_narrative`/`unknowns`/`resolution_conditions`; itemized whole-item drop for an individual finding/disagreement's text). Component ids (`causal_analysis_id`, `expectations_interpretation_id`, `external_validation_assessment_id`, `survival_assessment_id`, `adversarial_assessment_id`) and all five `ComponentStatus` values are NEVER read from raw semantic-function output at all — the allowlist has no field for any of them, so there is no code path by which the model could attach, detach, or substitute which components this synthesis is actually about.

## 11. Point-in-time and entity association

Every supplied component is checked, eagerly, before the semantic call: its own `as_of_time`/`publicly_available_at` must not postdate the synthesis's `as_of` (`test_future_component_is_rejected`, `test_later_component_does_not_leak_backward`); its `company_id` must match the target `CausalAnalysis`'s exactly, and `security_id` must match only when both sides actually know it (`test_wrong_company_context_is_rejected`, `test_wrong_security_context_is_rejected_where_known`, via the same shared `context_association_mismatch_reason` helper the Adversarial Analyst already established). A supplied `ValidatorRelationship`/`AdversarialChallenge` must additionally be a member of the assessment envelope's own id list, or the call is rejected outright as a caller-contract violation (a caller cannot smuggle in an object the referenced assessment does not actually claim) — and an `AdversarialAssessment` targeting a DIFFERENT `CausalAnalysis` than the one supplied is likewise rejected.

## 12. Input-hash behavior

`input_hash` and the actual `ResearchSynthesisInputs` handed to the semantic function are built from the identical canonicalized (stable-id-sorted) sequence for `claims`, `validator_relationships`, and `adversarial_challenges` — applying the Adversarial Analyst's own round-2 lesson (§0) from this module's very first version, rather than needing a later correction. `test_reversed_ordering_produces_same_actual_semantic_input_ordering` captures what the semantic function actually receives across two differently-ordered calls; `test_same_logical_inputs_produce_the_same_hash` confirms the hash itself is order-independent; `test_material_component_change_produces_a_different_hash` confirms adding a genuinely new component (a `SurvivalAssessment`) changes the hash.

## 13. Files changed

- `src/investment_engine/research/synthesis.py` — new (schema: `ComponentStatus`, `SynthesisFinding`, `SynthesisDisagreement`, `ResearchSynthesis`, repository).
- `src/investment_engine/research/research_synthesizer.py` — new (role: `ResearchSynthesizer`, `ResearchSynthesisInputs`, `SynthesisRejectionReason`, `ResearchSynthesisResult`).
- `src/investment_engine/research/errors.py` — added `ResearchSynthesisValidationError` (additive).
- `src/investment_engine/research/__init__.py` — new exports (additive).
- `tests/research/adversarial_fixtures.py` — added `InMemoryExternalValidationAssessmentRepository` wiring and `make_external_validation_assessment` (additive; no existing fixture behavior changed).
- `tests/research/synthesis_fixtures.py`, `tests/research/test_research_synthesizer.py` — new, 35 tests.
- No Phase 0.5-4 file, and no file from the Evidence Extractor/Causal Analyst/Expectations Analyst slices, was modified.

## 14. Tests and results

35 tests in `test_research_synthesizer.py`, full suite green:

```
Ran 572 tests in 0.573s — OK
```

(537 pre-existing tests untouched and passing, + 35 in this file.)

| Category | Count | Covered by |
|---|---|---|
| Component assembly | 4 | `ComponentAssemblyTests` |
| Association / PIT | 4 | `AssociationAndPitTests` |
| Grounding | 4 | `GroundingTests` |
| Disagreement preservation | 4 | `DisagreementPreservationTests` |
| Expectations | 4 | `ExpectationsHandlingTests` |
| Validation | 4 | `ValidationHandlingTests` |
| Survival | 3 | `SurvivalHandlingTests` |
| Adversarial | 2 | `AdversarialHandlingTests` |
| No hidden decision layer | 3 | `NoHiddenDecisionLayerTests` |
| Determinism | 3 | `DeterminismTests` |

No existing test anywhere in the suite was weakened.

## 15. Unresolved methodology decisions

1. **No cross-run aggregation across multiple `ResearchSynthesis` records for the same company** is defined — each synthesis is an independent, permanent snapshot at its own `as_of`; whether/how a later synthesis should reference an earlier one (e.g., "this disagreement was first noted on date X") is left open for a future review.
2. **`SynthesisFinding`/`SynthesisDisagreement` have no confidence field**, matching §35's explicit "do not invent an overall confidence score" instruction and this slice's broader "component-level confidences remain component-level" design — a reader wanting confidence follows the finding's own reference(s) to the real component object(s). Whether a future methodology addition should let a finding carry its own (non-aggregated) confidence is left open.
3. **No deduplication of near-identical findings or disagreements** across multiple `.synthesize()` calls, or within one call — two structurally-distinct-but-substantively-similar findings can both be stored. Matches the Adversarial Analyst's own precedent (§11 of its checkpoint) of leaving this to a later review.
4. **The `ValidatorRelationshipRepository`/`AdversarialChallengeRepository`-avoidance design choice in `InMemoryResearchSynthesisRepository`** (validating membership against the parent envelope's own id list rather than an independent repository) assumes the envelope's own repository-level validation (already established in the External Validation/Adversarial slices) is sufficient defense-in-depth for those specific objects. A future review could add the two extra repository dependencies if a scenario is found where this assumption doesn't hold.

## 16. Intentionally unbuilt

Confirmed **not built** in this pass, and not built anywhere in Phase 5: Validated-Asymmetry Classification (§35.3), Phase 6 reference classes/scenarios, scenario probabilities, portfolio sizing, and trading decisions. Nothing in `synthesis.py`/`research_synthesizer.py` reads or writes any Validated-Asymmetry or Phase-6 scenario concept; `SurvivalAssessment.blocks_validated_asymmetry_classification` is exposed for a FUTURE role to consume, and this module explicitly does not perform that classification itself. Portfolio sizing and trading decisions remain entirely human-owned — there is no field, method, or code path in any Phase 5 module (across all seven roles) that could produce one.

## Scope confirmation

- `methodology_v2.2` remains active (unedited across all of Phase 5).
- No autonomous trading or sizing — nothing in this module, or any Phase 5 module, can produce a trade action or a position size; no schema anywhere has a field for one.
- No multi-agent framework — one plain method (`ResearchSynthesizer.synthesize()`), zero agent loop/memory/tool-use, matching every one of the seven Phase 5 roles.
- No overall conviction score — no field, computed property, or code path anywhere aggregates component-level confidences, validator credibility, survival status, or adversarial evidence status into a single number; `test_no_prestige_based_upgrade` and the broader field-introspection tests confirm no such field exists on `ResearchSynthesis`.
- No automatic BUY/SELL/HOLD — the schema has no recommendation/trade field, and free text is screened (word-boundary matched) against a denylist of investment-conclusion/hidden-decision-shaped terms; `test_recommendation_shaped_narrative_is_rejected` and `test_position_sizing_or_price_target_narrative_is_rejected` confirm this directly.
- No automatic mispricing conclusion — `test_potential_mismatch_does_not_become_automatic_mispricing` confirms there is no `mispricing`/`undervalued`/`overvalued` field anywhere on the schema; an Expectations Analyst `potential_mismatch_note` remains exactly what it always was, a flag for further research, never upgraded here.
- No resolution of disagreements without an explicit methodology rule — `SynthesisDisagreement` has no "winner"/"resolution" field at all (`test_no_forced_winner_between_thesis_and_challenge`); a disagreement's mere existence is the only state this schema can represent for it.

## Phase 5 completion summary

All seven Phase 5 structured-research roles are now built and tested: Evidence Extractor, Causal Analyst (round-2 corrected), Expectations Analyst (round-2 corrected), External Validation Analyst (round-3 corrected), Survival / Reality Assessor (round-2 corrected), Adversarial Analyst (round-2 corrected), and Research Synthesizer (this checkpoint). Full suite: 572/572 passing. `methodology_v2.2` has been read, never modified, throughout every slice and every correction. Phase 5 is ready for independent review before Phase 6 (Validated-Asymmetry Classification, reference classes, scenarios) begins.

**Not continuing automatically** — stopping here for review, per instructions. Phase 6 has not been started.
