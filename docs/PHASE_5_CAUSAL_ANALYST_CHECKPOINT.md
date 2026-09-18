# Phase 5 Checkpoint Report — Structured Research: Causal Analyst

**Status: second coherent slice complete, ready for review.** Builds on `docs/PHASE_5_EVIDENCE_EXTRACTOR_CHECKPOINT.md` (role 1 of 7). This slice adds role 2, the Causal Analyst (`docs/ENGINE_SPEC.md` §26, §27, §33.2). Full suite: **387/387 passing** (363 frozen + 24 new). No file outside the new `causal.py`/`causal_analyst.py` (and their tests/checkpoint) was touched. `docs/ENGINE_SPEC.md` and every governance document are untouched. `methodology_v2.2` unchanged.

## 1. Causal Analyst architecture

### 1.1 Input/output boundary

`CausalAnalyst.analyze()` takes an explicit, caller-curated bundle — `company_id`/`security_id`, **one** `Optional[ChangeCandidate]`, an explicit `Sequence[ResearchClaim]`, **one** `Optional[EventRepricing]`, plus the usual `as_of`/`run_id`/`methodology_version`/model metadata — and returns a `CausalAnalysisResult` wrapping one stored `CausalAnalysis`. It never queries "every claim about this company" or re-derives a `ChangeCandidate`/`EventRepricing`/evidence-lineage fact itself: those are Phase 2/3/1 outputs, consumed as given (per the explicit "do not recompute" instruction). This is why the input is a plain `Sequence`, not a repository query the analyst performs on its own — the caller's selection is itself part of what makes a `CausalAnalysis` reviewable.

### 1.2 Why this input shape

Reused, not duplicated: `ChangeCandidate` (Phase 2), `EventRepricing`/`EconomicInterpretabilityStatus` (Phase 3), `ResearchClaim` (this phase's own shared contract), `Direction` (Phase 2's enum, reused for `CausalEdge.direction` — a causal edge's direction is the same kind of fact ChangeCandidate's own `direction` field already represents). No new "node" or generic-graph framework was introduced — `CausalEdge` is exactly the closed, typed shape §27 specifies, nothing more.

## 2. Schemas (`src/investment_engine/research/causal.py`)

- **`CausalEdge`** — §27 literally: `from_node`/`to_node`/`relationship` (free text — no ENGINE_SPEC-defined vocabulary, matching `ResearchClaim.claim_type`'s precedent), `direction` (`Optional[Direction]`), `evidence_ids`/`contradictory_evidence_ids` (tuples of `ResearchClaim.claim_id`), `confidence` (`Optional[float]`, range-validated), `horizon` (free text), `falsification_condition`, plus `edge_id`/`run_id`/`methodology_version` for provenance/versioning (the only fields added beyond §27's literal list, per the instruction to add only what's needed for provenance/auditability/versioning).
- **`RepricingEvidenceRole`** (new enum: `CLEAN_SUPPORTIVE_EVIDENCE` / `CONTEXTUAL_ONLY`) and **`RepricingEvidenceRef`** — the structural mechanism for §4's epistemic rule; see §3 below.
- **`PossibleCause`** — `cause_id`, `description`, and `edges: tuple[CausalEdge, ...]` (1+, required) representing however much of the §26 chain that candidate explanation can actually support. Missing downstream links are represented by the chain simply having fewer edges — never a placeholder edge with invented content. `evidence_for`/`evidence_against`/`falsification_conditions` are computed properties (rollups over the cause's own edges), not separately stored, so they cannot drift from the edges that back them.
- **`CausalAnalysis`** — the top-level record: §33.2's `observed_change`, `possible_causes`, `preferred_cause_id`+`preferred_explanation_rationale` (together = "preferred_explanation"), `persistence`, `financial_consequences`, `unknowns`, plus `evidence_for`/`evidence_against`/`falsifiers` as computed properties rolling up the preferred cause (or all causes, for `falsifiers`). A hard invariant in `__post_init__`: **a `preferred_cause_id` may only be set when the referenced cause's every edge carries both `confidence` and `falsification_condition`** — "do not force a preferred explanation when the evidence does not support one" is enforced at the type level, not left to prompt discipline.
- **`CausalAnalysisRepository`/`InMemoryCausalAnalysisRepository`** — keyed by `analysis_id`, permanent (no revision/versioning in this slice — mirrors `ResearchClaimRepository`'s own precedent; full thesis-versioning explicitly deferred). Validates every cited `claim_id` against a real `ResearchClaimRepository`, every `change_candidate_id` against a real `ChangeCandidateRepository`, and every `event_repricing_id`/`repricing_evidence` against a real `EventRepricingRepository` — including re-checking that a stored edge's claimed `economic_interpretability` still matches the real object's actual value. This is the actual enforcement boundary; `CausalAnalyst` is simply the path that always satisfies it.

## 3. Repricing handling — the structural mechanism

`RepricingEvidenceRef.__post_init__` refuses to construct `role=CLEAN_SUPPORTIVE_EVIDENCE` unless `economic_interpretability is CLEAN`. Every field on `RepricingEvidenceRef` **except `role`** is copied verbatim from the real `EventRepricing` object by `causal_analyst.py`'s `_validate_repricing_evidence` — an LLM's raw output may only propose `{"role": "..."}`; `economic_interpretability` and `overlapping_event_reference_ids` are never read from LLM output at all. Concretely:

- **CLEAN** → an edge may request `CLEAN_SUPPORTIVE_EVIDENCE`; it is honored (confidence remains a plain, separately-asserted number — clean repricing is never mechanically converted into a confidence value or into "proof").
- **CONTAMINATED** → a request for `CLEAN_SUPPORTIVE_EVIDENCE` is **rejected outright** (`CausalRejectionReason.REPRICING_ROLE_MISMATCH`), never silently downgraded to `CONTEXTUAL_ONLY` (downgrading would quietly rewrite what the LLM asserted; rejecting forces the discrepancy to be visible in `rejected_items`). `CONTEXTUAL_ONLY` is honored, and `overlapping_event_reference_ids` is copied through so the overlap remains visible on the stored edge.
- **UNKNOWN** → identical treatment to CONTAMINATED for this purpose: a `CLEAN_SUPPORTIVE_EVIDENCE` request is rejected. The absence of known contamination is not evidence of cleanliness — `RepricingEvidenceRole`'s docstring states this explicitly, and the code enforces it by giving `UNKNOWN` no path to `CLEAN_SUPPORTIVE_EVIDENCE` at all, same as `CONTAMINATED`.

This is verified both through the analyst pipeline (`RepricingEpistemicsTests`) and via direct construction of `RepricingEvidenceRef` bypassing the analyst entirely (`test_structural_enforcement_survives_direct_construction_too`) — the invariant cannot be bypassed by constructing the object a different way.

## 4. Alternative explanations without forced consensus

`possible_causes` preserves every cause that survives validation, regardless of preference. `preferred_cause_id` is `Optional` and defaults to `None` ("UNKNOWN/unresolved" — a fully valid, non-error result, tested directly in `test_no_defensible_preferred_explanation_is_a_valid_result`). Choosing to prefer a cause requires, structurally: the cause to exist among `possible_causes`, a non-empty `preferred_explanation_rationale`, and every edge in that cause's chain to carry both `confidence` and `falsification_condition`. If an LLM requests a preferred cause that fails any of these, `CausalAnalyst.analyze()` **downgrades** the request (`preferred_cause_id`/`preferred_explanation_rationale` both reset to `None`, recorded in `CausalAnalysisResult.preferred_cause_downgrade_reason`) rather than either rejecting the whole analysis or silently accepting an unsupported preference — the cause itself is kept, just not elevated.

## 5. Evidence / counterevidence auditability

Every `evidence_ids`/`contradictory_evidence_ids` entry must be a `claim_id` present in the **explicitly supplied** `claims` argument — not "any claim that exists anywhere," and not inferable from context. An id that doesn't match is `CausalRejectionReason.INVENTED_EVIDENCE_ID`, and the whole edge (not just that one id) is dropped, since an edge built partly on a fabricated reference is not trustworthy as a unit. `contradictory_evidence_ids` go through the identical check — counterevidence can never be silently dropped for being "inconvenient," but it also can't be fabricated. Independence between two cited claims (e.g. two reports of the same underlying disclosure) is deliberately **not** something this schema asserts on its own — `test_derivative_evidence_cannot_silently_become_multiple_independent_confirmations` proves that citing two claims here doesn't imply independence, and that a consumer checking via `evidence_lineage.assess_independence` on the underlying source ids still correctly resolves them to one family.

## 6. LLM boundary

```
TYPED INPUTS (ChangeCandidate?, ResearchClaims, EventRepricing?)
  -> LLM CAUSAL INTERPRETATION   self._semantic_fn(CausalAnalysisInputs) — opaque, untrusted
  -> STRICT SCHEMA VALIDATION    _validate_top_level / _validate_cause / _validate_edge /
                                  _validate_repricing_evidence — deterministic, zero LLM
  -> TYPED CAUSAL OUTPUT         CausalAnalysis, stored via CausalAnalysisRepository
```

The LLM proposes: `observed_change`, candidate causes and their edges (`from_node`/`to_node`/`relationship`/`direction`/evidence id lists/`confidence`/`horizon`/`falsification_condition`), which cause (if any) it prefers and why, `persistence`/`financial_consequences` summaries, `unknowns`, and — per edge — which `RepricingEvidenceRole` it wants. Deterministic code decides: whether every referenced id actually exists among the supplied claims (never trusting an LLM-invented id); whether a requested repricing role is honest given the real `EventRepricing`; whether `direction`/`confidence` values are within the closed/valid range; whether a requested preferred cause actually meets the evidence-completeness bar; and whether the top-level shape is even well-formed enough to process at all (`CausalAnalysisValidationError` otherwise). A malformed or dishonest **item** (edge or cause) is rejected individually and recorded in `rejected_items`; the rest of the batch is unaffected.

## 7. Files changed

- `src/investment_engine/research/causal.py`, `causal_analyst.py` — new.
- `src/investment_engine/research/__init__.py` — new exports (additive).
- `src/investment_engine/research/errors.py` — added `CausalAnalysisValidationError` (additive).
- `tests/research/causal_fixtures.py`, `test_causal_analyst.py` — new (24 tests).
- No Phase 0.5-4 file, and no file from the Evidence Extractor slice, was modified.

## 8. Tests and results

24 new tests, full suite green:

```
Ran 387 tests in 0.288s — OK
```

(363 pre-existing tests untouched and passing, + 24 new.)

| Area | Covered by |
|---|---|
| Supported cause, multiple causes preserved, no-defensible-preference is valid, preferred explanation requires evidence/counterevidence/confidence/falsifier | `BasicCausalStructureTests` |
| CLEAN referenceable-but-not-proof; CONTAMINATED cannot be CLEAN_SUPPORTIVE; CONTAMINATED as CONTEXTUAL_ONLY with overlap preserved; UNKNOWN cannot be treated as CLEAN; structural enforcement survives direct construction | `RepricingEpistemicsTests` |
| Evidence ids must exist; counterevidence retained; invented ids rejected; derivative evidence does not silently become independent confirmation (lineage composition) | `EvidenceDisciplineTests` |
| Future claim/candidate/repricing cannot enter an earlier analysis | `PointInTimeTests` |
| Malformed output; unsupported edge; invented claim id; missing falsifier downgrades (not crashes) a preferred-explanation request; confidence out of range; hostile instruction-like text stays inert | `LLMBoundaryTests` |
| Deterministic validation across independent runs; claim insertion order does not change the deterministic input hash | `DeterminismAndInvariantTests` |

No existing test anywhere in the suite was weakened.

## 9. Unresolved methodology decisions

1. **`relationship`/`horizon` remain free text** — no canonical vocabulary exists in `ENGINE_SPEC.md` for either; inventing one would be an uncontrolled methodology decision.
2. **Whether an edge citing repricing evidence should ever be REQUIRED (vs. optional) for an edge whose `to_node` is a market/price concept** was considered and left undecided — this slice makes `repricing_evidence` opt-in per edge, not structurally mandatory, since forcing it would itself be a methodology position about when market reaction is relevant.
3. **The completeness bar for "preferred explanation"** (every edge needs confidence + falsifier) is an implementation choice satisfying the kickoff's literal requirements, not an RFC-blessed methodology threshold — a future methodology decision could tighten or loosen it.

## 10. Intentionally unbuilt

Confirmed **not built** in this pass: Expectations Analyst, External Validation Analyst, Survival/Reality Assessor, Adversarial Analyst, Research Synthesizer. Nothing in `causal.py`/`causal_analyst.py` reads `ExpectationsGap`/`IdentifiabilityAssessment` — that remains the next slice's explicit responsibility, per the kickoff's own dependency ordering.

## Recommendation for next slice

Expectations Analyst (§33.3) is next: the first role to read Phase 4's `ExpectationsGap`/`IdentifiabilityAssessment`, and the natural consumer of a `CausalAnalysis`'s `financial_consequences`/`persistence` fields when interpreting whether a reverse-DCF's implied expectation is already reflected in the causal narrative.

**Not continuing automatically** — stopping here for review, per instructions.
