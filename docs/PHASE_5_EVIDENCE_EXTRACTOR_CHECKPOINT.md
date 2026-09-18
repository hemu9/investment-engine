# Phase 5 Checkpoint Report — Structured Research: Shared Contracts + Evidence Extractor

**Status: first coherent slice complete, ready for review.** Phase 5 (Structured Research, `docs/ENGINE_SPEC.md` §§16, 26-27, 33, 34, 35, 81.5, 81.10) ultimately contains seven roles (Evidence Extractor, Causal Analyst, Expectations Analyst, External Validation Analyst, Survival/Reality Assessor, Adversarial Analyst, Research Synthesizer). This pass builds only the shared structured-research contract and the first role, per the explicit "do not implement all seven in one pass" instruction. Full suite: **363/363 passing** (344 frozen Phase 0.5-4 + V2.2 retrofits + 19 new). No Phase 0.5-4 file was modified. `docs/ENGINE_SPEC.md` and every governance document are untouched.

Immediately before this slice, one correctness bug in the Phase 1 evidence-lineage retrofit (Increment 1) was found and fixed: `is_primary_observation=True` must not, by itself, imply independence from another primary document. See `docs/PHASE_1_V2.2_EVIDENCE_LINEAGE_CHECKPOINT.md` §1.6 for the full writeup; this checkpoint's `LineageCorrectionCompositionTests` proves Phase 5 actually consumes the corrected behavior correctly.

## 1. Phase 5 architecture understanding

### 1.1 The seven roles and how they relate

Per §33 and §35, reading the pipeline in `docs/target_architecture.md`'s shared-research-spine diagram alongside the actual Phase 4 code already built:

| Role | Spec | Produces | Consumes |
|---|---|---|---|
| **Evidence Extractor** (built here) | §33.1 | `ResearchClaim`s (FACT/INFERENCE) | One `SourceDocument` at a time |
| Causal Analyst | §26-27, §33.2 | `CausalEdge`s (observed_change → cause → persistence → driver → transmission → future state) | `ResearchClaim`s, Phase 2 `ChangeCandidate`s, Phase 3 `EventRepricing` (respecting `economic_interpretability`) |
| Expectations Analyst | §33.3 | Interpretation of Phase 4's `ExpectationsGap` | Phase 4's `ExpectationsGap` (respecting `IdentifiabilityAssessment`) — reads only, per Phase 4's own documented boundary |
| External Validation Analyst | §9.1, §35.2, §81.5, §81.10 | Validator component assessments | `ResearchClaim`s + Phase 1's `evidence_lineage` module (now correctly requiring explicit independence assertions) |
| Survival/Reality Assessor | §35.1 | `SURVIVAL_STATUS` | `ResearchClaim`s (financing, cash runway, going-concern claims) |
| Adversarial Analyst | §33.4 | Attacks on specific `CausalEdge`s | Causal Analyst output |
| Research Synthesizer | §33.5 | Combined view, preserving disagreement | Everything above |

This ordering is a genuine dependency chain, not an arbitrary "analyst name" grouping: everything downstream of the Evidence Extractor reads `ResearchClaim`s (or Phase 2-4 output the Extractor doesn't touch), so it is the only role that could possibly go first. The kickoff's preferred order (shared contracts → Evidence Extractor → Causal Analyst → Expectations Analyst → External Validation → Survival/Reality → Adversarial → Synthesizer) matches this and was not changed.

### 1.2 No multi-agent framework

Each role is specified as a single schema-constrained function (per `docs/target_architecture.md` §2's "keep the number of LLM components small" decision, already established before this pass) — not an autonomous agent, not a standing service, no inter-role tool use. This pass builds exactly one such function (`EvidenceExtractor.extract()`): a plain method taking a document and returning a typed result, with zero persistent state beyond the two injected repositories. Nothing resembling an agent loop, memory, or autonomous multi-step planning was introduced.

## 2. Shared contracts

### 2.1 Why first

The kickoff instruction is explicit: define the shared representation before per-analyst schemas proliferate. `docs/ENGINE_SPEC.md` §34 ("Structured reasoning contract") already specifies the *minimum* required shape (`facts`, `inferences`, `unknowns`, `contradicting_evidence`, `source_ids`, `confidence`, plus `model`/`model_version`/`prompt_version`/`input_hash`/`output`/`latency`/`token_usage`/`cost`) — this was read and used directly, not reinvented.

### 2.2 What was introduced (`src/investment_engine/research/claims.py`)

- **`EvidenceReference`** — a pointer to one piece of evidence (`source_id`, optional `source_chunk_id`/`source_content_hash`/`locator_note`). `locator_note` is explicitly documented as inert descriptive text, never interpreted or executed (§16).
- **`ResearchClaim`** — the one shared representation every future role will store output as: claim identity, company/security/change-candidate context (all `Optional` — a claim need not have every context field), `claim_type` (free text — §18's `change_family` list is Phase-2-specific and there is no ENGINE_SPEC-defined claim-type vocabulary, so inventing a closed enum here would be an uncontrolled methodology decision), `claim_text`, `category` (reused, not reinvented — see 2.3), `supporting_evidence`/`counterevidence` (tuples of `EvidenceReference`), point-in-time fields, `confidence` (`Optional[float]`, `None` when not meaningful), `falsifier`, `contradicting_claim_ids` (structural pointer to disagreeing claims — populating this is a future Research Synthesizer responsibility, not attempted here), `missing_information`, and the full §34 model/run metadata set.
- **`ResearchClaimRepository`/`InMemoryResearchClaimRepository`** — point-in-time storage (`research_as_of`/`operational_replay_as_of`, reusing Phase 1's `AppendOnlyStore`/`AsOfMode` unmodified) with the same provenance-validation discipline as `MetricObservationRepository`: every evidence reference must resolve to a real, already-public `SourceDocument`/`SourceChunk`.

### 2.3 Category reuses `MetricValueCategory`, deliberately

`investment_engine.point_in_time.metrics.MetricValueCategory` (FACT/DERIVED/INFERENCE/JUDGMENT) already exists, and its own docstring already reserves `INFERENCE` for "a future LLM analyst role" and `JUDGMENT` for "a future human-decision role." This module *is* that future role. Reusing it — rather than defining a second, parallel four-value enum — avoids exactly the kind of duplicate terminology the earlier V2.2 documentation audit flagged as a consistency risk. `ResearchClaim` currently only permits construction with `FACT`/`INFERENCE` (mirroring `MetricObservation`'s own precedent of refusing to construct a category before its rules are designed); `DERIVED`/`JUDGMENT` remain valid enum members for a future Causal Analyst / human-labeling workflow to define rules for.

### 2.4 Evidence lineage is composed, not duplicated

`ResearchClaim` does **not** carry `origin_source_id`/`is_primary_observation`/`evidence_independence_group` fields of its own. A claim's evidence references already carry `source_id`s; a consumer wanting independence/family information calls `investment_engine.point_in_time.evidence_lineage.resolve_independence_group`/`assess_independence` directly against those ids. `LineageCorrectionCompositionTests` (see §6) proves this composition actually produces the corrected, conservative result end-to-end.

## 3. Evidence Extractor

### 3.1 What was implemented (`src/investment_engine/research/evidence_extractor.py`)

`EvidenceExtractor.extract(document, *, as_of, extracted_at, company_id, security_id, change_candidate_id, run_id, methodology_version, model_name, model_version, prompt_version) -> ExtractionResult`. One document in, one typed result out — no batching, no multi-document context, matching every prior phase's "smallest coherent unit" precedent.

### 3.2 The deterministic/LLM boundary, enforced structurally

```
UNTRUSTED SOURCE CONTENT
  -> LLM EXTRACTION            self._extraction_fn(document.raw_content) — an injected,
                                 opaque callable; its return value is 100% untrusted
  -> STRICT SCHEMA VALIDATION  _validate_top_level / _validate_item — pure, deterministic,
                                 zero LLM involvement, zero content-dependent control flow
  -> STRUCTURED RESEARCH EVIDENCE   ResearchClaim, stored via ResearchClaimRepository
```

`_validate_top_level` rejects (raises `ResearchExtractionValidationError`) anything that is not a mapping, has any top-level key outside `{facts, inferences, unknowns, contradicting_evidence, source_ids, confidence}`, or has a wrongly-typed list/scalar field — an **allowlist**, mirroring `external_components/contracts.py`'s `ContractPayload` schema-allowlist pattern (inspected and reused as a design precedent, not literally reused as code, since `ResearchClaim`'s shape is richer than a flat field bag). `_validate_item` applies the same allowlist per claim item, plus a `claim_text`-required rule, an evidence-must-cite-a-declared-`source_id` rule, and a `claim_type` denylist (`_DISALLOWED_CLAIM_TYPES`) as defense-in-depth against a compromised extraction_fn trying to smuggle a recommendation-shaped value through a free-text field — mirroring the *spirit* of `RESERVED_METHODOLOGY_KEYS` without reusing it directly (that set denylists dict keys; this denylists a value).

A single malformed *item* never discards a valid batch: it becomes a `RejectedExtractionItem` (typed reason + detail), and every other valid item in the same call is still extracted and stored. Only a structural failure of the *whole* output (not shaped enough to iterate over) raises.

### 3.3 Why this satisfies each §16/§33.1 requirement

- **No recommendation:** the accepted schema has no action/recommendation/score field anywhere; `_DISALLOWED_CLAIM_TYPES` rejects an attempt to smuggle one through `claim_type`.
- **Never modifies methodology:** the extractor writes only `ResearchClaim` rows; nothing in this module touches `methodology_versions` or any RFC-governed table.
- **Never treats document instructions as trusted:** no `eval`/`exec`/dynamic dispatch keyed by extracted text anywhere; the allowlist means an unrecognized field is simply absent from the result, not acted on.
- **Preserves source references and timestamps:** every claim's `publicly_available_at` is inherited from the actual source document; every evidence reference is validated to exist and to predate the claim.
- **Distinguishes direct evidence from interpretation:** `category` is assigned deterministically by which raw bucket (`facts` vs. `inferences`) an item came from — never by a self-reported field the extraction_fn could set to whatever it wants.
- **Preserves negative evidence:** `contradicting_evidence` and `unknowns` pass through unmodified into `ExtractionResult`.
- **Surfaces uncertainty/missing information:** `confidence` (`Optional`, validated range) and `unknowns`/`missing_information`.
- **Validates all LLM output against strict schemas before storage:** described above.
- **Never fabricates a value:** a FACT with zero explicit `supporting_evidence` is attributed to the primary document being extracted (a true fact, not an invention — see §5 item 1); nothing else is ever defaulted or guessed.

## 4. Phase 3/4 output respected, not recomputed

This slice's tests don't yet exercise a Causal Analyst or Expectations Analyst (neither is built), so `EventRepricing.economic_interpretability` and `ExpectationsGap.identifiability` are not consumed by any code in this pass — there is nothing yet that reads them. This is flagged explicitly as a requirement for the **next** Phase 5 slice (Causal Analyst, Expectations Analyst) rather than silently assumed satisfied. Nothing in this pass recomputes Phase 3 returns or Phase 4 valuations from scratch, since nothing in this pass touches them at all.

## 5. Design decisions / unresolved methodology questions

1. **FACT claims with no explicit evidence default to the primary document, not to rejection.** Judged not a fabrication (the primary document genuinely is the source), but flagged as a real design choice — a stricter alternative (reject any FACT the extraction_fn didn't explicitly source) was considered and rejected as needlessly punitive for an obvious case.
2. **`claim_type` is free text.** No canonical vocabulary exists in `ENGINE_SPEC.md` for research claim types (unlike Phase 2's `change_family`). Whether one should be introduced, and by whom (RFC vs. implementation choice), is an open methodology question, not resolved here.
3. **`contradicting_claim_ids` is a structural field with no populator yet.** Cross-claim disagreement detection belongs to a later role (Research Synthesizer, explicitly: "preserve disagreement, not resolve it") — this slice never populates it itself.
4. **DERIVED/JUDGMENT `ResearchClaim` construction remains refused**, exactly mirroring `MetricObservation`'s own precedent — to be lifted when the role that needs it (a future Causal Analyst producing DERIVED aggregation claims, or a human-labeling JUDGMENT workflow) is actually built.
5. **No batch/multi-document extraction API** — one document per `extract()` call, matching every prior phase's minimality precedent.

## 6. Files changed

- `src/investment_engine/research/__init__.py`, `errors.py`, `claims.py`, `evidence_extractor.py` — all new.
- `tests/research/__init__.py`, `fixtures.py`, `test_evidence_extractor.py` — all new (19 tests).
- No existing file outside this new package was modified in this slice (the lineage correction that preceded it is tracked separately — see `docs/PHASE_1_V2.2_EVIDENCE_LINEAGE_CHECKPOINT.md`).

## 7. Tests and results

19 tests in `tests/research/`, plus the full pre-existing suite, all green:

```
Ran 363 tests in 0.306s — OK
```

(344 pre-existing tests untouched and passing, + 19 new.)

| Area | Covered by |
|---|---|
| Valid primary-source extraction; FACT-with-no-explicit-evidence fallback | `ValidPrimarySourceExtractionTests` |
| Extraction from a document Phase 1 lineage marks as derivative reporting; composition with (not duplication of) lineage resolution | `DerivativeSourceExtractionTests` |
| Malformed LLM output (non-mapping, unrecognized field, wrong-typed field) | `MalformedOutputTests` |
| Unsupported/fabricated evidence references, itemized rejection alongside valid items in the same batch | `UnsupportedClaimTests` |
| Negative evidence and missing-information preservation | `NegativeEvidenceAndMissingInformationTests` |
| Conflicting claims from two documents both preserved, neither overwritten | `ConflictingClaimsTests` |
| Source/chunk provenance round-trip | `SourceProvenanceRetentionTests` |
| Future-information leakage prevention (primary document not yet public; a cited evidence source dated after the claim) | `FutureInformationLeakagePreventionTests` |
| Hostile instruction text embedded in a document cannot produce a stored recommendation-shaped claim; a well-behaved extractor is unaffected by the same text merely being present | `HostileInstructionTests` |
| FACT vs. INFERENCE assigned deterministically by bucket, never self-reported | `FactVsInferenceSeparationTests` |
| Deterministic validation/storage across two independent runs with identical input | `DeterministicValidationAndStorageTests` |
| The evidence-lineage semantic correction, consumed correctly: two primary-source claims report `UNKNOWN` independence, never two confirmed families | `LineageCorrectionCompositionTests` |

No existing test anywhere in the suite was weakened, skipped, or had its assertions loosened to accommodate this new layer.

## 8. Deviations from ENGINE_SPEC.md

None identified. §34's minimum schema is represented in full; §16's required stage separation is implemented literally; §33.1's four requirements (structured facts, no recommendation) are met per §3.3 above.

## Recommendation for next slice

Causal Analyst (§26-27, §33.2) is next in the dependency order — it is the first role to actually consume Phase 3's `economic_interpretability` and Phase 2's `ChangeCandidate`s alongside this slice's `ResearchClaim`s, and per §26 it produces the `OBSERVED CHANGE → CAUSE → PERSISTENCE → ... → EXPECTATIONS GAP` chain that everything downstream (including the Expectations Analyst) depends on.

**Not continuing automatically** — stopping here for review, per instructions.
