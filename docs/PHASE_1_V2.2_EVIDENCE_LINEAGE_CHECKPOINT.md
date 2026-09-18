# Phase 1 V2.2 Retrofit Checkpoint — Evidence Lineage / Dependence (§81.5)

**Status: complete, ready for review.** This is Increment 1 of the pre-Phase-5 V2.2 foundational-gap work (`methodology_v2.2`, approved 2026-09-17). It implements the smallest coherent evidence-lineage/dependence foundation identified as a Phase 5 blocker in the adoption-gap audit: without it, Phase 5's External Validation Analyst would have to invent its own ad-hoc validator-independence heuristic, which V2.2 explicitly says is insufficient ("document count is not an independence count," §81.5). Full suite: **314/314 passing** (299 frozen Phase 0.5/1/2/3/4 + 15 new). No Phase 0.5/1/2/3/4 file was modified except `src/investment_engine/point_in_time/__init__.py` (export list only) and `src/investment_engine/point_in_time/errors.py` (one new exception class, additive). `docs/ENGINE_SPEC.md` and every V2.2 governance document are untouched by this increment, per instruction.

## 1. Design decisions

### 1.1 Smallest coherent slice

One new entity, `EvidenceLineageRecord`, annotates a single `SourceDocument` version (`document_version_id` — reusing Phase 1's existing document identity, not a new evidence anchor) with whatever lineage is actually known about it. No new document/observation type, no changes to `MetricObservation`, `PriceObservation`, or any existing entity. The module answers exactly one question — "what independence-group key, if any, does this document belong to, as of when" — and does nothing else.

**Explicitly not built:** any score, ranking, or "how validated" classification. `IndependenceAssessment` (the module's one aggregate output) is a structural partition (which documents are known to share a family, which are unknown) — a later research role (External Validation Analyst, Phase 5) turns that into an investment-relevant judgment, not this module.

### 1.2 The six requested concepts, mapped to fields

| Requested concept | Representation |
|---|---|
| Primary/originating evidence | `is_primary_observation: Optional[bool]` (`True` only when positively established) |
| Derivative reporting | `is_derivative_reporting: Optional[bool]` (same convention) |
| Evidence derived from other evidence | `origin_source_id: Optional[str]` (ultimate root, if known) + `derived_from_source_ids: tuple[str, ...]` (immediate parents, descriptive/audit only — see §4 limitation 2) |
| Independent evidence families | `resolve_independence_group()` / `assess_independence()` — documents resolving to the same group key are one family |
| Correlated/dependent evidence | Same group key |
| Unknown dependence | `resolve_independence_group()` returns `None` |

`claim_directness: ClaimDirectness` (`DIRECT`/`RELAYED`/`UNKNOWN`) is a separate axis, kept distinct per the task's field list — directness (firsthand vs. relayed) and independence (same-family vs. distinct) are orthogonal; a directly-reported claim can still be non-independent of another (e.g. the same counterparty disclosing the same fact twice), and this module does not conflate them.

### 1.3 Independence-group resolution — the one piece of real logic

`resolve_independence_group()` is the module's only nontrivial function. It never infers a relationship from surface signals (different `document_version_id`, different publisher, similar text) — it only ever reads facts the caller already asserted:

1. No lineage record at all → `None` (UNKNOWN).
2. An explicit `evidence_independence_group` on the record → returned directly (an explicit assertion always wins, e.g. an analyst-established relationship that doesn't fit a simple origin chain).
3. An `origin_source_id` → resolved **transitively**. If the origin itself resolves to a group, that group wins (so a derivative-of-a-derivative still lands on the ultimate root, not an intermediate id); if the origin has no lineage record of its own at all, the origin's own `document_version_id` becomes the family's group key — an un-annotated origin is still a valid, stable family root, since its identity is real and never fabricated. Cycles raise `EvidenceLineageCycleError` rather than looping or picking an arbitrary stopping point.
4. `is_primary_observation is True` with neither of the above → the document is its own singleton family (its own `document_version_id`).
5. Otherwise → `None` (UNKNOWN). A lineage record existing at all does not, by itself, establish independence — only a positive assertion (steps 2-4) does.

`assess_independence()` partitions a set of document ids using the above and — critically — keeps the UNKNOWN bucket **un-split**: N unknown documents are reported as one `unknown_document_ids` tuple of length N, never as N separate one-item "families." This is the direct implementation of "unknown dependence is not silently promoted to independence."

### 1.4 Point-in-time semantics

`EvidenceLineageRecord` carries the same `publicly_available_at`/`ingested_at`/`recorded_at`/supersession fields as every other Phase 1 entity, is stored append-only keyed by `document_version_id`, and is resolved through the existing `RESEARCH_AS_OF`/`OPERATIONAL_REPLAY_AS_OF` machinery (`AppendOnlyStore.as_of_matching`, unmodified) — a lineage assertion can be corrected or established later without ever appearing retroactively knowable at an earlier `as_of`. Provenance is validated exactly like `SourceChunk`: `document_version_id`, `origin_source_id`, and every id in `derived_from_source_ids` must reference an already-ingested `SourceDocument` version, and a lineage record cannot predate the document version it describes (`require_dependent_not_before_dependency`, reused unmodified).

### 1.5 Data-contract implications

`docs/data_model.md` §9.4 ("evidence_lineage_edges") anticipated this as a "FACT / DERIVED relationship" table; this implementation matches that shape (one row per document version, referencing other document versions by id) rather than a separate edge-list table, since a document has at most one current lineage assertion at a time under this slice — a genuine many-parent DAG (a single document derived from several distinct origins with different independence implications) is out of scope; see §4.

## 2. Files

- `src/investment_engine/point_in_time/evidence_lineage.py` *(new)* — `ClaimDirectness`, `EvidenceLineageRecord`, `EvidenceLineageRepository`/`InMemoryEvidenceLineageRepository`, `resolve_independence_group`, `IndependenceAssessment`/`assess_independence`.
- `src/investment_engine/point_in_time/errors.py` — added `EvidenceLineageCycleError` (additive; no existing exception changed).
- `src/investment_engine/point_in_time/__init__.py` — exports the above (additive).
- `tests/point_in_time/test_evidence_lineage.py` *(new)* — 15 tests.

## 3. Tests and results

```
Ran 314 tests in 0.255s — OK
```

(299 pre-existing Phase 0.5/1/2/3/4 tests untouched and passing, + 15 new.)

| Area | Covered by |
|---|---|
| Ten derivative reports of one press release collapse to one family | `test_ten_derivative_reports_of_one_press_release_are_one_family` |
| Transitive origin chains resolve to the ultimate root; an un-annotated origin still anchors its family; explicit override wins over an origin chain | `DerivativeFamilyTests` |
| Genuinely independent primary observations remain separate | `test_genuinely_independent_primary_observations_remain_separate` |
| No record at all, or a record asserting neither primary nor origin, is UNKNOWN — never independent | `UnknownDependenceTests` |
| A mix of known-dependent and totally-unassessed documents reports the correct family count AND the correct (un-split) unknown count | `test_unknown_dependence_is_not_silently_promoted_to_independence` |
| A lineage cycle is rejected explicitly, never silently broken | `test_cycle_is_rejected_not_silently_broken` |
| Point-in-time correctness: a dependence established later does not leak into an earlier `as_of` | `test_lineage_established_later_does_not_leak_into_an_earlier_as_of` |
| Insertion-order independence (origin-then-derivative vs. derivative-then-origin) | `test_insertion_order_does_not_change_the_result` |
| Provenance validation (unknown referenced document, self-origin) | `ProvenanceAndValidationTests` |
| No investment-score field exists on the record (structural scope guard) | `test_no_investment_score_field_exists_on_the_record` |

## 4. Unresolved design/methodology decisions (documented, not silently resolved)

1. **A document has at most one current lineage assertion, not a DAG of independent edges.** `derived_from_source_ids` is stored for audit/descriptive purposes but does **not** participate in independence-group resolution — only `origin_source_id` does. A document synthesizing multiple, independently-relevant origins (e.g. a research report combining two unrelated companies' filings) cannot currently express "independent with respect to origin A but dependent with respect to origin B." Flagged as a real limitation of this smallest-coherent slice, not resolved here.
2. **No automatic lineage detection.** This module never inspects document text, publisher metadata, or timestamps to *infer* `origin_source_id`/`is_primary_observation`/etc. — every field must be positively asserted by an upstream process (a future Evidence Extractor enhancement, or a human/editorial step). Building that detection process is explicitly out of scope here (and would itself need to satisfy "do not infer independence merely because sources have different document IDs or publishers").
3. **`IndependenceAssessment` returns raw structural partitions, not a count normalized against any methodology threshold.** How many independent families are "enough" for a given validated-asymmetry classification remains a Phase 5 (External Validation Analyst) and v2.1 methodology question, untouched here.

## 5. Known limitations

- No batch/bulk lineage-assertion API — one `add()` per record, matching every prior phase's minimality precedent.
- `ClaimDirectness` is a flat three-value enum; it does not yet distinguish degrees of relay (e.g. a paraphrase vs. a verbatim reprint) — not requested, not built.
- No UI/reporting surface for a lineage graph — this is a data/query layer only.

## 6. Deviations from ENGINE_SPEC.md / the approval task

None identified. `docs/ENGINE_SPEC.md` §81.5 does not specify a concrete schema, only the required distinctions (listed in §1.2 above), all of which are represented.

## Recommendation for next increment

Increment 2 (Phase 3 economic interpretability) does not depend on this module. Increment 3 (Phase 4 identifiability/applicability) does not depend on this module either — they are independent retrofits and can be reviewed separately, as instructed.
