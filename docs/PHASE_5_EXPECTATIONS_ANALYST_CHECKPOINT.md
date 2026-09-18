# Phase 5 Checkpoint Report — Structured Research: Expectations Analyst

**Status: round 2 correction applied, ready for review.** Builds on `docs/PHASE_5_EVIDENCE_EXTRACTOR_CHECKPOINT.md` (role 1) and `docs/PHASE_5_CAUSAL_ANALYST_CHECKPOINT.md` (role 2, round-2 corrected). Round 1 added role 3, the Expectations Analyst (`docs/ENGINE_SPEC.md` §33.3), at 424/424. An independent review found two narrow contract gaps, corrected in round 2 (see §12 below). Full suite: **433/433 passing** (402 pre-Expectations-Analyst + 31 in this file, up from round 1's 22). No Phase 0.5-4 file, and no file from the Evidence Extractor/Causal Analyst slices, was modified. `docs/ENGINE_SPEC.md` and every governance document are untouched. `methodology_v2.2` unchanged.

## 1. Expectations Analyst architecture

### 1.1 Input/output boundary

`ExpectationsAnalyst.interpret()` takes **one** already-computed `ExpectationsGap` (Phase 4, positional — the whole point of this role is to interpret exactly one), an explicit `Optional[CausalAnalysis]`, and an explicit `Sequence[ResearchClaim]` — never a repository query the analyst performs itself. It returns an `ExpectationsInterpretationResult` wrapping one stored `ExpectationsInterpretation`. It never touches `ReverseDCFEngine`/`ReverseDCFAssumptions` — every test in this slice produces its `ExpectationsGap` via the real, frozen Phase 4 engine (never a hand-built stand-in), so the identifiability/applicability values under test are genuine engine output, not fixture-fabricated ones.

### 1.2 Why the output schema has almost no numeric fields

Per the kickoff's explicit instruction ("do not duplicate all Phase 4 numeric fields unnecessarily; prefer references to the immutable source object"), `ExpectationsInterpretation` has no `implied_revenue_growth`, no `market_price`, no `sensitivity_ranges` field at all. It references its source by `expectations_gap_id` only. The three fields that ARE copied onto it — `identifiability_status`, `model_applicability`, `consensus_status` — are copied verbatim from the real `ExpectationsGap`/`IdentifiabilityAssessment` and re-verified against the real object by `InMemoryExpectationsInterpretationRepository` at storage time, exactly the same "copy but verify, never trust the LLM with it" pattern `causal.py`'s `RepricingEvidenceRef` established for `EconomicInterpretabilityStatus` in the previous slice.

## 2. Identifiability handling — exactly how every Phase 4 state propagates

`identifiability_status`/`model_applicability` are read **only** from `expectations_gap.identifiability` — never from `raw_output` (the raw-output schema's allowlist has no field for either; an LLM attempt to include one is a hard, top-level validation failure, proven by `test_llm_cannot_change_identifiability_status`). A single computed property, `treated_as_meaningful_market_expectation`, is the one place these two values combine into a yes/no signal:

| `model_applicability` | `identifiability_status` | `treated_as_meaningful_market_expectation` |
|---|---|---|
| `APPLICABLE` | `IDENTIFIED` or `PARTIALLY_IDENTIFIED` | **True** |
| `APPLICABLE` | `UNDERIDENTIFIED` | False |
| `INAPPLICABLE` (→ `identifiability_status = MODEL_INAPPLICABLE`) | `MODEL_INAPPLICABLE` | False |
| `NOT_ASSESSED` | anything | False |
| — (gap never solved, `identifiability is None`) | `None` | False |

`potential_mismatch_note` — the one field through which the analyst may flag something for further research — is **structurally forbidden** when `treated_as_meaningful_market_expectation` is `False`: `ExpectationsInterpretation.__post_init__` raises if it is set anyway, and `ExpectationsAnalyst.interpret()` itself pre-checks this and downgrades (drops the note, records `MISMATCH_NOTE_NOT_MEANINGFUL`) rather than ever letting the raise surface as a hard failure — consistent with the Causal Analyst's "downgrade a request that fails a completeness bar, don't crash" convention. This is what makes "`PARTIALLY_IDENTIFIED` may be discussed as conditional, `UNDERIDENTIFIED` must preserve alternatives, `MODEL_INAPPLICABLE` cannot produce a normal interpretation, `NOT_ASSESSED` preserves the uncertainty" all structural, not prompt-level conventions — verified directly by `PartiallyIdentifiedTests`, `UnderidentifiedTests`, `ModelInapplicableTests`, `ModelApplicabilityNotAssessedTests`, `MeaningfulExpectationTests`.

## 3. Numerical integrity — how deterministic expectations remain immutable

The raw-output allowlist (`_TOP_LEVEL_ALLOWED_KEYS`) contains exactly 8 fields: `interpretation_text`, `business_evidence_claim_ids`, `evidence_against_interpretation`, `supporting_causal_edge_ids`, `unknowns`, `falsifier`, `confidence`, `potential_mismatch_note`. There is no `implied_revenue_growth`, `market_price`, `identifiability_status`, `consensus_forecast`, or `recommendation` key anywhere in it — an attempt to include any of these is an *unrecognized top-level field*, which `_validate_top_level` raises `ExpectationsInterpretationValidationError` for, exactly like a malformed-shape failure. This was verified directly for a restated numeric value (`test_llm_cannot_alter_phase_4_implied_numeric_values`), an identifiability override (`test_llm_cannot_change_identifiability_status`), a fabricated consensus field (`test_llm_cannot_fabricate_a_consensus_field`), and a recommendation (`test_recommendation_shaped_output_is_rejected`) — all four are the *same* enforcement mechanism (the allowlist), not four separate checks, which is what makes it structural rather than a list of things someone has to remember to keep checking for.

## 4. Causal-context handling — informing without becoming fact

A `CausalAnalysis`'s edges are only usable through `supporting_causal_edge_ids`, which must reference real `edge_id`s within the supplied `CausalAnalysis` (validated against `{edge.edge_id for cause in causal_analysis.possible_causes for edge in cause.edges}` — an id from a *different* analysis, or one that doesn't exist, is dropped and recorded as `INVENTED_CAUSAL_EDGE_ID`, never silently accepted). Free text in `interpretation_text` is never parsed for causal claims and never automatically credited as validated support — `test_unsupported_causal_summaries_cannot_substitute_for_validated_edges` proves that strongly-worded prose asserting a specific cause, with no edge id cited, produces `supporting_causal_edge_ids == ()`: the object's structural evidence trail reflects only what was actually validated, regardless of how the narrative reads. The same "cite the real id or it's dropped" rule applies identically to `business_evidence_claim_ids`/`evidence_against_interpretation` against the supplied `ResearchClaim`s.

## 5. Missing consensus — how honest missingness is preserved

`consensus_status` is copied from `expectations_gap.consensus_and_internal_status` and re-verified by the repository against the real gap — Phase 4 currently only ever produces `ValuationConsensusStatus.NOT_YET_ASSESSED`, and that is exactly what every interpretation in this slice carries (`test_missing_consensus_remains_missing`). There is no `implied_vs_consensus`-shaped field in the raw-output schema at all for an LLM to populate with an invented comparison — the same allowlist mechanism from §3 applies here too (`test_llm_cannot_fabricate_a_consensus_field`).

## 6. Schemas (`src/investment_engine/research/expectations.py`)

- **`ExpectationsInterpretation`** — `expectations_gap_id` (reference, not duplicate), `interpretation_text`, `identifiability_status`/`model_applicability`/`consensus_status` (copied+verified), `business_evidence_claim_ids`/`evidence_against_interpretation`/`supporting_causal_edge_ids`/`causal_analysis_id`, `unknowns`, `falsifier`, `confidence`, `potential_mismatch_note`, plus the usual point-in-time and §34 model/run metadata fields. Computed property: `treated_as_meaningful_market_expectation`.
- **`ExpectationsInterpretationRepository`/`InMemoryExpectationsInterpretationRepository`** — validates every reference (`expectations_gap_id` against a real `ExpectationsGapRepository`, re-verifying `identifiability_status`/`model_applicability`/`consensus_status` match; claim ids against a real `ResearchClaimRepository`; `causal_analysis_id`/edge ids against a real `CausalAnalysisRepository`), plus point-in-time consistency (`require_dependent_not_before_dependency` against the gap's `as_of_time`, each claim's `publicly_available_at`, and the causal analysis's `as_of_time`).

## 7. LLM boundary

```
TYPED INPUT (ExpectationsGap, CausalAnalysis?, ResearchClaims)
  -> LLM INTERPRETATION       self._semantic_fn(ExpectationsAnalysisInputs) — opaque, untrusted
  -> STRICT SCHEMA VALIDATION  _validate_top_level (deterministic, zero LLM) + itemized
                                reference filtering (_filter_ids) + confidence-range /
                                meaningfulness gating
  -> TYPED OUTPUT              ExpectationsInterpretation, stored via
                                ExpectationsInterpretationRepository
```

The LLM proposes: a qualitative `interpretation_text`, which supplied claims/edges it wants to cite as support or counter-support, `unknowns`, a `falsifier`, its own confidence in the interpretation (not to be confused with anything Phase 4 computed), and — only when meaningful — a `potential_mismatch_note`. Deterministic code decides: whether the shape is even well-formed (hard fail otherwise); whether every cited id actually exists among the supplied inputs (itemized, non-fatal); whether confidence is in range (itemized, non-fatal); and whether a mismatch note is even permitted given the real identifiability/applicability state (itemized, non-fatal). `identifiability_status`, `model_applicability`, `consensus_status`, and every Phase 4 numeric value are never read from `raw_output` at all.

## 8. Files changed

- `src/investment_engine/research/expectations.py`, `expectations_analyst.py` — new.
- `src/investment_engine/research/__init__.py` — new exports (additive).
- `src/investment_engine/research/errors.py` — added `ExpectationsInterpretationValidationError` (additive).
- `tests/research/expectations_fixtures.py`, `test_expectations_analyst.py` — round 2: extended to 31 tests (up from round 1's 22; one round-1 test updated to supply business support alongside its mismatch note).
- No Phase 0.5-4 file, and no file from the Evidence Extractor/Causal Analyst slices, was modified.

## 9. Tests and results

31 tests in `test_expectations_analyst.py` (round 2), full suite green:

```
Ran 433 tests in 0.473s — OK
```

(402 pre-existing tests untouched and passing, + 31 in this file.)

| Area | Covered by |
|---|---|
| `PARTIALLY_IDENTIFIED` stays explicitly conditional | `PartiallyIdentifiedTests` |
| `UNDERIDENTIFIED` preserves multiple alternatives, never treated as meaningful | `UnderidentifiedTests` |
| `MODEL_INAPPLICABLE` cannot produce a normal interpretation; rejects a mismatch note | `ModelInapplicableTests` |
| `NOT_ASSESSED` applicability remains not assessed, never silently assumed | `ModelApplicabilityNotAssessedTests` |
| Applicable + partially identified allows a mismatch note when business support is supplied; no spurious rejections | `MeaningfulExpectationTests` |
| Missing consensus remains missing; LLM cannot fabricate a consensus field | `MissingConsensusTests` |
| LLM cannot alter implied numeric values, change identifiability, or produce recommendation-shaped output; interpretation object structurally has no numeric duplicate fields | `NumericIntegrityTests` |
| Relevant causal context may be cited; invented causal/claim references rejected; unsupported prose cannot substitute for validated edges | `CausalContextTests` |
| Round 2: company mismatch and security mismatch between a cited `CausalAnalysis` and the `ExpectationsGap` are each rejected eagerly; matching company/security is accepted; the repository independently re-verifies the same rule when the analyst is bypassed | `CausalContextCompanySecurityMismatchTests` |
| Round 2: a meaningful scalar with no business evidence rejects a proposed mismatch note; a valid `ResearchClaim` or a valid causal edge each independently permit it; all-invented business references reject it after filtering; the invariant also holds at direct construction | `MismatchNoteRequiresBusinessSupportTests` |
| Future gap/causal-analysis/claim cannot leak backward | `PointInTimeTests` |
| Malformed output; missing interpretation_text; confidence out of range dropped, not fatal | `LLMBoundaryTests` |
| Deterministic validation/storage across independent runs | `DeterminismTests` |

No existing test anywhere in the suite was weakened — the one round-1 test affected by the tightened rule (`test_applicable_and_partially_identified_allows_a_mismatch_note`) was updated to supply a `ResearchClaim` alongside its mismatch note, matching what the corrected contract now actually requires, not loosened to bypass it.

## 10. Unresolved methodology decisions

1. **The exact wording/structure of `interpretation_text` is unconstrained** — this module validates it is non-empty text, nothing about content or structure. Whether a more structured interpretation format (e.g. separate "conditional statement" vs. "caveat" sub-fields) would be more useful is a design question, not resolved here.
2. **Whether `potential_mismatch_note` should itself carry a severity/priority signal** (vs. free text) for research-queue prioritization (§30-31's EV-of-Information) is left open — this slice treats it as a flag for a human/future role to act on, not a scored input.
3. **No confidence-calibration or aggregation rule** is defined for combining the Expectations Analyst's own `confidence` with the Causal Analyst's edge-level confidences — they remain separate, uncombined assessments, per the kickoff's "confidence must remain an assessment attached to evidence, not a substitute for it" instruction from the Causal Analyst slice, carried forward here.

## 11. Intentionally unbuilt

Confirmed **not built** in this pass: External Validation Analyst, Survival/Reality Assessor, Adversarial Analyst, Research Synthesizer, Validated-Asymmetry classification, and all of Phase 6. Nothing in `expectations.py`/`expectations_analyst.py` reads or writes any External Validation / Survival-Reality / Reference-Class concept.

## 12. Round-2 correction (this update)

An independent review accepted the round-1 architecture but found two narrow contract gaps, corrected here without otherwise redesigning the component:

**1. Causal context must belong to the analyzed company/security.** Round 1 validated that a cited `causal_analysis_id`/`supporting_causal_edge_ids` *existed* (via `CausalAnalysisRepository`) but never checked that the `CausalAnalysis` was actually *about* the same company/security as the `ExpectationsGap` being interpreted — a `CausalAnalysis` for an unrelated company could, in principle, have been cited merely because its id and edge ids were valid. Fixed by adding an explicit `company_id`/`security_id` compatibility check in two places: eagerly in `ExpectationsAnalyst.interpret()` (before the semantic call, raising `ExpectationsInterpretationValidationError` — a mismatch is a caller-contract violation, not contextual evidence, so it is not itemized/downgraded) and again in `InMemoryExpectationsInterpretationRepository._validate()` as defense-in-depth (so even a caller that bypasses the analyst and constructs `ExpectationsInterpretation` directly cannot smuggle a mismatched `CausalAnalysis` past storage). `company_id` must match exactly; `security_id` must match only when both sides actually know it (an `ExpectationsGap`/`CausalAnalysis` pair that only shares a company, with one side's security unset, is not treated as a mismatch — there is nothing to compare).

**2. A "potential expectations mismatch" requires business-side support, not just a meaningful Phase 4 scalar.** Round 1's `treated_as_meaningful_market_expectation` gate correctly required a real, interpretable Phase 4 result, but a "mismatch" is a *comparison* — valuation-implied scalar versus validated business evidence — and round 1 only ever checked one side of it. Fixed by tightening the rule in two places, consistently: `ExpectationsInterpretation.__post_init__` now also requires at least one of `business_evidence_claim_ids`/`supporting_causal_edge_ids` to be non-empty whenever `potential_mismatch_note` is set (a direct-construction invariant, not just an analyst-level convention), and `ExpectationsAnalyst.interpret()` pre-checks this using the *already-filtered* (invented-reference-free) id lists — so a mismatch note is downgraded (dropped, recorded as `MISMATCH_NOTE_WITHOUT_BUSINESS_SUPPORT`) both when no business-side reference was ever proposed and when every proposed one turned out to be invented and was filtered out. Nothing manufactures a stand-in claim or edge to keep the note alive in either case.

Neither fix touched `CausalAnalyst`, `EvidenceExtractor`, `ResearchClaim`, or any Phase 0.5-4 file. The `treated_as_meaningful_market_expectation` property and its underlying identifiability/applicability logic (round 1) are unchanged — the business-support rule composes with it (both conditions are required) rather than replacing it.

## Scope confirmation

- `methodology_v2.2` remains active (unedited by this pass).
- No autonomous trading/sizing — nothing in this module can produce a trade action; the schema has no field for one.
- No multi-agent framework — one plain method (`ExpectationsAnalyst.interpret()`), zero agent loop/memory/tool-use, matching every prior Phase 5 slice.
- No LLM-generated implied expectations — every numeric/status value the interpretation carries is copied from, and re-verified against, the real Phase 4 `ExpectationsGap`/`IdentifiabilityAssessment`.
- No automatic mispricing or investment conclusion — `potential_mismatch_note` is explicitly a flag for further research (structurally gated to require both a meaningful scalar AND validated business-side support), never a BUY/SELL/UNDERVALUED verdict; no such field exists in the schema at all.

## Recommendation for next slice

External Validation Analyst (§9.1, §35.2, §81.5, §81.10) is next per the kickoff's dependency order: the first role to consume the (already round-2-corrected) `evidence_lineage` module for validator independence, and the first to need the reality-vs-attractiveness separation described in §81.10.

**Not continuing automatically** — stopping here for review, per instructions.
