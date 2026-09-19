# Phase 5 Checkpoint Report — Structured Research: Survival / Reality Assessor

**Status: ready for review.** Builds on `docs/PHASE_5_EVIDENCE_EXTRACTOR_CHECKPOINT.md` (role 1), `docs/PHASE_5_CAUSAL_ANALYST_CHECKPOINT.md` (role 2, round-2 corrected), `docs/PHASE_5_EXPECTATIONS_ANALYST_CHECKPOINT.md` (role 3, round-2 corrected), and `docs/PHASE_5_EXTERNAL_VALIDATION_ANALYST_CHECKPOINT.md` (role 4, round-2 corrected). This pass first applied the External Validation round-2 corrections (§0 below — already committed as `b3fd489`), then added role 5, the Survival / Reality Assessor (`docs/ENGINE_SPEC.md` §35.1). Full suite: **492/492 passing** (460 pre-existing + 32 new in `test_survival_analyst.py`). No Phase 0.5-4 file, and no file from the Evidence Extractor/Causal Analyst/Expectations Analyst slices, was modified. `docs/ENGINE_SPEC.md` and every governance document are untouched. `methodology_v2.2` unchanged.

## 0. External Validation corrections (already committed)

Committed as `b3fd489` before this slice began: (1) added the missing `VALIDATOR_CREDIBILITY` component to `ValidatorRelationship`, defaulting to `UNKNOWN` and never inferred from fame/identity; (2) closed the validator-independence LLM trust path — `validator_independence_group` was removed from the raw semantic-function schema and replaced with `validator_group_key`, a selection-only field resolved against a caller-supplied, pre-vetted `disclosed_validator_group_keys` mapping (mirroring `disclosed_validator_identities`). See `docs/PHASE_5_EXTERNAL_VALIDATION_ANALYST_CHECKPOINT.md` §13 for full detail. Full suite was 460/460 after that correction, confirmed again at the start of this slice.

## 1. Survival architecture — input/output boundary

`SurvivalRealityAssessor.assess()` takes explicit, caller-selected inputs — `claims: Sequence[ResearchClaim]`, `validator_relationships: Sequence[ValidatorRelationship]`, and an optional `financial_facts: SurvivalFinancialFacts` — and returns a `SurvivalAssessmentResult` wrapping one stored `SurvivalAssessment`. It never queries a repository itself, never re-runs the Evidence Extractor or External Validation Analyst, and never recomputes unrelated Phase 2-4 outputs. The one required top-level output is `survival_status: PASS | WATCH | FAIL | UNKNOWN` (`SurvivalStatus`), always accompanied by a non-empty `status_rationale` unless the status is itself `UNKNOWN`. Nothing in this module or `survival.py` emits a trade, recommendation, or position-sizing field — there is no field for one anywhere in the schema, and free text is screened against a denylist for investment-conclusion-shaped language (`_contains_disallowed_term`, word-boundary matched — see §9).

## 2. Survival schema (`src/investment_engine/research/survival.py`)

- **`SurvivalDimension`** — the eleven §35.1 dimensions (`CASH_RUNWAY`, `FREE_CASH_FLOW_OR_BURN`, `NEAR_TERM_FINANCING_NEED`, `DEBT_MATURITIES`, `INTEREST_BURDEN`, `DILUTION_OVERHANG`, `GOING_CONCERN_FLAGS`, `ACCOUNTING_OR_RESTATEMENT_FLAGS`, `RELATED_PARTY_OR_GOVERNANCE_FLAGS`, `ABILITY_TO_FUND_REQUIRED_CAPEX`, `ABILITY_TO_REACH_NEXT_MAJOR_CATALYST`). `SurvivalAssessment.__post_init__` raises unless its `dimensions` tuple covers every member exactly once — no dimension may be silently skipped, and none may be duplicated.
- **`ConcernLevel`** — `LOW`/`MEDIUM`/`HIGH`/`UNKNOWN`, a new, deliberately local type (not a reuse of `validation.py`'s `AssessmentLevel`, which measures credibility/depth — a different semantic axis than "how much of a concern").
- **`DimensionAssessment`** — one dimension's qualitative assessment: `concern_level`, `rationale`, `supporting_evidence_claim_ids`, `counterevidence_claim_ids`. `rationale` is required non-empty whenever `concern_level is HIGH` (the same "show your work" rule `ValidatorRelationship` established for `economic_exposure=HIGH`), enforced at the dataclass level.
- **`SurvivalFinancialFacts`** / **`DebtMaturity`** — the explicit, caller-supplied typed facts the deterministic functions below use: `cash_and_equivalents`, `monthly_free_cash_flow`, `debt_maturities` (typed, not folded into free text), `catalyst_horizon_months`, `facts_as_of`. Deliberately not a full financial model — every field is independently optional.
- **`SurvivalAssessment`** — the top-level record: `survival_status`, `status_rationale`, the 11 `dimensions`, the four deterministic-only fields (§3), `referenced_validator_relationship_ids`, `unknowns`, `falsifier`, `confidence`, point-in-time fields (`as_of_time`/`detected_at`/`ingested_at`/`recorded_at`, matching `CausalAnalysis`/`ExpectationsInterpretation`'s derived-analysis-object convention), and the usual §34 model/run metadata. Exposes `dimension(SurvivalDimension) -> DimensionAssessment` for convenient lookup and `blocks_validated_asymmetry_classification` (see §9).
- **`SurvivalAssessmentRepository`/`InMemorySurvivalAssessmentRepository`** — keyed by permanent `assessment_id` (no revision, matching `CausalAnalysis`/`ExpectationsInterpretation`'s direct-filter `research_as_of`, not `AppendOnlyStore` — a survival assessment is a derived analysis object, never itself a multi-version fact). Validates every dimension-level claim reference and every `referenced_validator_relationship_ids` entry against real repositories, checks point-in-time consistency, and rejects a claim or relationship belonging to an unrelated `company_id`.

There is no numeric survival score anywhere in this schema — `dataclasses.fields(SurvivalAssessment)`/`DimensionAssessment` contain no such field, verified directly by `RealityFlagsTests.test_concern_does_not_become_an_unsupported_fraud_allegation`'s field-introspection check (adapted from the same technique `EconomicsSeparationTests.test_no_aggregate_validation_score_field_exists` used for `ValidatorRelationship`).

## 3. Deterministic calculations — which values are computed, not LLM-authored

Four fields on `SurvivalAssessment` are computed by plain Python arithmetic in `survival.py`, from `SurvivalFinancialFacts`, and are never present in the raw semantic-function output schema at all (there is no allowlist entry for any of them — see §9):

| Field | Function | Behavior when inputs are missing |
|---|---|---|
| `cash_runway_months` | `compute_cash_runway_months` | `None` unless both `cash_and_equivalents` and a negative `monthly_free_cash_flow` are known |
| `is_self_funding` | `is_self_funding` | `None` unless `monthly_free_cash_flow` is known |
| `near_term_debt_maturities` | `compute_near_term_debt_maturities` | `()` when facts are absent; a pure filter over typed `DebtMaturity` facts within a fixed, explicit `horizon_days` window |
| `runway_vs_catalyst_status` | `compute_runway_vs_catalyst` | `UNKNOWN` unless both `cash_runway_months` and `catalyst_horizon_months` are known |

`test_deterministic_runway_arithmetic_cannot_be_changed_by_llm_output` and `test_invented_numeric_runway_is_a_hard_failure` prove the semantic function cannot smuggle a `cash_runway_months` value into the output at all — the attempt is a hard structural failure (unrecognized top-level field), not a value that gets silently overwritten or ignored. `test_missing_cash_or_burn_is_unknown_not_fabricated` and `test_missing_maturity_information_stays_unknown` prove missing inputs produce honest `None`/`()`/`UNKNOWN`, never an invented estimate. `test_catalyst_timing_unknown_remains_unknown` and `test_runway_shorter_than_known_catalyst_horizon_is_insufficient` prove the runway-vs-catalyst comparison is never resolved from one known side alone.

## 4. Financing / dilution discipline

§35.1's three distinct financing questions are represented as independently-assessable dimensions, never conflated:

- **`NEAR_TERM_FINANCING_NEED`** — whether the company needs to raise capital soon at all.
- **`DILUTION_OVERHANG`** — separately, whether financing that IS accessible would be severely dilutive (`test_financing_technically_available_but_highly_dilutive_is_preserved_separately` stores `NEAR_TERM_FINANCING_NEED=MEDIUM` alongside `DILUTION_OVERHANG=HIGH` in the same assessment — accessibility and burden are not the same axis).
- Investor/validator prestige referenced via `referenced_validator_relationship_ids` never by itself improves `NEAR_TERM_FINANCING_NEED` — `test_investor_prestige_alone_does_not_imply_future_funding` references a `ValidatorRelationship` for a "well-known fund" with `economic_exposure=UNKNOWN` and confirms the dimension remains `HIGH` concern; nothing in this module aggregates referenced relationships into a dimension's concern level.
- Explicit, source-grounded committed financing (a real `ResearchClaim` cited in `supporting_evidence_claim_ids`) may legitimately lower a dimension's concern level — `test_explicit_committed_financing_may_count_when_source_grounded` — because it is traceable evidence, not an inference from reputation.

## 5. Validation separation — strong validation can coexist with survival risk

`referenced_validator_relationship_ids` is a plain reference list; nothing in `survival.py`/`survival_analyst.py` reads a referenced relationship's `economic_exposure`/other assessments and feeds them into `survival_status` or any dimension's `concern_level`. Two tests prove both directions of this explicitly:

- `test_strong_customer_validation_plus_capex_burden_can_worsen_survival` — a `HIGH`-economic-exposure validator relationship (a large customer contract) is referenced, yet `ABILITY_TO_FUND_REQUIRED_CAPEX` is independently rated `HIGH` concern because fulfilling that same contract requires capex the company cannot currently fund. Both facts survive in the same assessment.
- `test_strong_external_validation_cannot_override_a_genuine_survival_fail` — the same kind of strong validator relationship is referenced, but the semantic function still concludes `FAIL` (going concern + no financing path), and the stored `survival_status` is `FAIL`. There is no code path by which a referenced relationship's strength could have upgraded it.
- `test_weak_validation_does_not_automatically_imply_survival_failure` — the converse: a thin, `UNKNOWN`-exposure relationship is referenced alongside an otherwise healthy company, and the stored status is `PASS`. Weak validation is not itself evidence of failure.

`SurvivalAssessment.blocks_validated_asymmetry_classification` exposes `survival_status is FAIL` as a structural fact for a future Research Synthesizer to consume (§35.1: "FAIL prevents later VALIDATED_ASYMMETRY classification") — this module performs no classification itself, and nothing here instructs a sale even on `FAIL` (`test_recommendation_shaped_output_is_rejected` proves the denylist catches an attempted "BUY" in `status_rationale` even on an otherwise well-formed FAIL/PASS output).

## 6. Accounting / governance — concern without accusation

`GOING_CONCERN_FLAGS`, `ACCOUNTING_OR_RESTATEMENT_FLAGS`, and `RELATED_PARTY_OR_GOVERNANCE_FLAGS` are three separate dimensions (never merged into one "red flags" bucket), each carrying only `concern_level` + `rationale` + evidence/counterevidence — there is no `fraud_confirmed`/`misconduct` field anywhere in `DimensionAssessment`, verified directly by field introspection in `test_concern_does_not_become_an_unsupported_fraud_allegation`, which also stores a rationale that explicitly frames the concern as a disclosed risk factor, "not... misconduct" — the schema neither requires nor permits an accusatory conclusion; it only ever stores a concern level and the reasoning behind it.

## 7. Point-in-time behavior

Three eager checks in `SurvivalRealityAssessor.assess()`, all raising `SurvivalAssessmentValidationError` before any semantic call is made:

1. Every `claim.publicly_available_at` must be `<= as_of` (`test_later_restatement_claim_does_not_leak_backward`).
2. Every `validator_relationship.publicly_available_at` must be `<= as_of` (`test_later_customer_identity_does_not_leak_backward`).
3. `financial_facts.facts_as_of` must be `<= as_of.date()` (`test_later_financing_facts_do_not_leak_backward`).

Combined with `SurvivalAssessment`'s permanent, non-revisable identity (`InMemorySurvivalAssessmentRepository` refuses to `add()` a duplicate `assessment_id`, and `research_as_of` filters directly on each record's own `as_of_time`), a later, better-informed assessment is always a structurally separate record — it can never retroactively alter an earlier one's stored `survival_status`, dimensions, or deterministic values. `test_deterministic_calculation_and_storage` confirms a stored record is retrievable unchanged by its own `assessment_id`.

## 8. LLM boundary

```
TYPED INPUT (ResearchClaims, ValidatorRelationships, SurvivalFinancialFacts)
  -> DETERMINISTIC ARITHMETIC     compute_cash_runway_months / is_self_funding /
                                    compute_near_term_debt_maturities / compute_runway_vs_catalyst
                                    (survival.py — plain Python, before the semantic call)
  -> LLM SURVIVAL INTERPRETATION  self._semantic_fn(SurvivalAnalysisInputs) — opaque, untrusted;
                                    receives the four deterministic values as already-established
                                    context, never asked to compute or restate them
  -> STRICT SCHEMA VALIDATION     _validate_top_level (hard-fail: shape, survival_status,
                                    dimension completeness, disallowed free text) + per-dimension
                                    _parse_dimension (itemized: invalid concern_level coerced to
                                    UNKNOWN, invented claim ids dropped, HIGH-without-rationale
                                    downgraded to UNKNOWN) + confidence range (itemized)
  -> TYPED OUTPUT                 SurvivalAssessment, stored via SurvivalAssessmentRepository
                                    (re-validates claim/relationship references, company match,
                                    and point-in-time consistency as defense-in-depth)
```

Hard failures (`SurvivalAssessmentValidationError`, nothing safe to construct): output not a mapping; an unrecognized top-level field (including any of the four deterministic fields, or a recommendation-shaped one); missing/invalid `survival_status`; a non-UNKNOWN status with no `status_rationale`; a `dimensions` list that does not cover all eleven `SurvivalDimension` members exactly once; disallowed investment-conclusion-shaped text anywhere in `status_rationale`, `falsifier`, or any dimension's `rationale`. Itemized, non-fatal downgrades (`SurvivalRejectionReason`, recorded in `rejected_references`, never silently dropped): an invented claim id referenced by a dimension (`INVENTED_CLAIM_ID`); an invented `referenced_validator_relationship_ids` entry (`INVENTED_VALIDATOR_RELATIONSHIP_ID`); an unrecognized `concern_level` string, coerced to `UNKNOWN` (`INVALID_CONCERN_LEVEL`); a `HIGH` concern with no rationale, downgraded to `UNKNOWN` rather than raising inside the dataclass constructor (`HIGH_CONCERN_WITHOUT_RATIONALE`); an out-of-range `confidence`, dropped to `None` (`CONFIDENCE_OUT_OF_RANGE`).

The disallowed-free-text check is matched on **word boundaries** (`re.compile(r"\b(...)\b", re.IGNORECASE)`), not a plain substring test — a plain `"hold" in text.lower()` check would false-positive on ordinary words like "shareholder"/"stakeholder" or "seller"/"cross-sell". This was caught by this slice's own `test_financing_technically_available_but_highly_dilutive_is_preserved_separately` (a legitimate rationale containing "existing holders" was being incorrectly dropped as disallowed) and fixed in both `survival_analyst.py` and, as the same latent defect existed there too, `validation_analyst.py` (previously shipped in the External Validation Analyst slice, `3dc0a15`/`b3fd489`) — see §11.

## 9. Files changed

- `src/investment_engine/research/survival.py` — new (schema: enums, `DebtMaturity`, `SurvivalFinancialFacts`, deterministic functions, `DimensionAssessment`, `SurvivalAssessment`, repository).
- `src/investment_engine/research/survival_analyst.py` — new (role: `SurvivalRealityAssessor`, `SurvivalAnalysisInputs`, `SurvivalRejectionReason`, `SurvivalAssessmentResult`).
- `src/investment_engine/research/errors.py` — added `SurvivalAssessmentValidationError` (additive).
- `src/investment_engine/research/__init__.py` — new exports (additive).
- `src/investment_engine/research/validation_analyst.py` — bugfix only (word-boundary denylist matching; no schema/behavior change to the External Validation contract itself — all 27 of its tests pass unchanged).
- `tests/research/survival_fixtures.py`, `tests/research/test_survival_analyst.py` — new, 32 tests.
- No Phase 0.5-4 file, and no file from the Evidence Extractor/Causal Analyst/Expectations Analyst slices, was modified.

## 10. Tests and results

32 tests in `test_survival_analyst.py`, full suite green:

```
Ran 492 tests in 0.312s — OK
```

(460 pre-existing tests untouched and passing, + 32 in this file.)

| Category | Count | Covered by |
|---|---|---|
| Healthy company | 1 | `HealthyCompanyTests` |
| Runway / burn | 4 | `RunwayBurnTests` |
| Financing | 4 | `FinancingTests` |
| Debt | 3 | `DebtTests` |
| Reality flags | 4 | `RealityFlagsTests` |
| Capex / catalyst | 4 | `CapexCatalystTests` |
| External-validation separation | 2 | `ExternalValidationSeparationTests` |
| Point in time | 3 | `PointInTimeTests` |
| LLM boundary | 5 | `LLMBoundaryTests` |
| Determinism | 2 | `DeterminismTests` |

No existing test anywhere in the suite was weakened.

## 11. Unresolved methodology decisions

1. **`horizon_days=365` for "near-term" debt maturities is a fixed, explicit default parameter**, not a value derived from §35.1 — the spec names the dimension but not a numeric threshold. Chosen as a defensible, visible default rather than left unimplemented; a future review may want it caller-configurable per run rather than hardcoded.
2. **No aggregation rule between the eleven dimensions and the overall `survival_status`** is defined or enforced — per the kickoff's explicit instruction not to invent a weighted score/formula, the semantic function's `survival_status` is accepted as its own independent conclusion, structurally validated but never derived from, or cross-checked against, the dimension-level concern levels. Whether some minimum internal consistency check (e.g., "no HIGH-concern GOING_CONCERN_FLAGS dimension with an overall PASS") should exist is left open.
3. **`referenced_validator_relationship_ids` has no required minimum or dimension-level mapping** — a relationship can be referenced without any dimension citing the same evidence, since the reference list and the dimension-level `supporting_evidence_claim_ids` operate over different id spaces (relationship ids vs. claim ids). Whether a future review wants relationships traceable to a specific dimension is left open.
4. **`SurvivalFinancialFacts` is deliberately minimal** (cash, one FCF figure, debt maturities, one catalyst horizon) — per the kickoff's explicit "do not build a full financial model" instruction. A more complete model (working capital, multiple financing facilities, covenant details) was not attempted and would be a distinct future decision, not an oversight.

## 12. Intentionally unbuilt

Confirmed **not built** in this pass: Adversarial Analyst, Research Synthesizer, Validated-Asymmetry classification, and all of Phase 6. Nothing in `survival.py`/`survival_analyst.py` reads or writes any Adversarial or Reference-Class concept, and no classification or aggregation across roles is performed anywhere in this slice — `blocks_validated_asymmetry_classification` is a read-only structural fact this object exposes, not a classification this module performs.

## Scope confirmation

- `methodology_v2.2` remains active (unedited by this pass).
- No autonomous trading or sizing — nothing in this module can produce a trade action; the schema has no field for one.
- No multi-agent framework — one plain method (`SurvivalRealityAssessor.assess()`), zero agent loop/memory/tool-use, matching every prior Phase 5 slice.
- No prestige-based survival assumption — a referenced `ValidatorRelationship`'s identity/prestige never by itself improves any dimension's concern level or the overall `survival_status`; `test_investor_prestige_alone_does_not_imply_future_funding` and `test_weak_validation_does_not_automatically_imply_survival_failure` prove both directions.
- No automatic BUY/SELL/HOLD output — the schema has no recommendation/trade field, and free text is screened (word-boundary matched) against a denylist of investment-conclusion-shaped terms; `FAIL` does not instruct a sale.
- No validation evidence can override a failed survival/reality gate — `test_strong_external_validation_cannot_override_a_genuine_survival_fail` proves a referenced, strongly-validated relationship does not change a semantic-function-concluded `FAIL`, and no code path in this module aggregates referenced relationships into `survival_status`.

## Recommendation for next slice

Adversarial Analyst is next per the kickoff's dependency order: the first role to actively construct counter-arguments against the accumulated thesis (Causal, Expectations, External Validation, and now Survival/Reality), drawing on all four prior roles' preserved negative evidence and unknowns without yet forming a final synthesis.

**Not continuing automatically** — stopping here for review, per instructions.
