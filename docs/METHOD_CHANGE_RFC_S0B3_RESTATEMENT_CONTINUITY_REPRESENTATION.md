# METHOD CHANGE RFC — S0b-3 Restatement Continuity: Evidence and Representation

**Status:** PROPOSED (2026-10-08). Awaiting an owner decision. No production code, schema or methodology changes until one is made.

It does not modify `docs/ENGINE_SPEC.md`, `docs/data_model.md` or `docs/IMPLEMENTATION_PLAN.md`.

**Governing decision:** U8 (quality-first allocation RFC, Revision 3):

> Restatement-continuity filing families are initially 10-K, 10-K/A, 10-Q and 10-Q/A. Filing type alone never establishes supersession. Continuity requires:
> - the same issuer and legal entity;
> - the same normalized concept, period, unit, reporting dimensions and accounting basis;
> - the same source claim identity;
> - **plus** defensible evidence of amendment, restatement or later comparative revision.
>
> Conflicting claims are preserved when their relationship cannot be established. Latest-filed-wins is never a universal rule.

## Decision requested (summary)

U8's evidence rules can be implemented. **Applying** continuity cannot be implemented with the existing primitives without changing a frozen Phase 1 point-in-time rule.

The only continuity primitive is a shared `claim_id`. Under `OPERATIONAL_REPLAY_AS_OF`, a shared `claim_id` makes queries raise `AmbiguousRevisionError` whenever the original and the amendment were recorded in the same run. That happens on every first-time backfill of an amended company (§5).

The owner is asked to choose a representation (§6) and to confirm the evidence rule (§4).

Recommendation (§7):
- **Continuity for amendments only, using Option A:** when versions of one lineage tie on `recorded_at`, break the tie by public availability. The tie-break applies to every entity type.
- **Option D for later comparative revisions:** keep them as preserved conflicts. The available data cannot establish that the accounting basis is the same, which U8 requires.

## 1. Documents and code inspected

- `src/investment_engine/point_in_time/metrics.py`: `MetricObservation.claim_id`; repository keyed by `(metric_id, company_id, effective_at, category, claim_id)`.
- `src/investment_engine/point_in_time/temporal.py`: `resolve_current_per_key`; `_pick_unambiguous_winner` (Phase 1 review round 3, point 3: ties raise).
- `src/investment_engine/point_in_time/market_data.py`: the XBRL producer. Every fact gets an independent default `claim_id`, and `form`, `fy`, `fp` and `filed` are never read.
- `src/investment_engine/expectations/reverse_dcf.py:616` and `src/investment_engine/change_discovery/discovery_engine.py:358`: both read metrics through `research_as_of` only.
- `docs/EXPECTATIONS_INPUT_COHERENCE_REVIEW.md` (unmerged commit `7c013c0`): the re-inspection of Live Experiment #001's 10 conflicts.

## 2. Existing behaviour and the correction of the record

**Today**, a later filing that presents an already-reported period becomes a separate, independent claim. Examples:
- a 10-K's comparative columns;
- a 10-Q's comparative year-end balance sheet;
- a 10-K/A.

With an equal value, it is a second, agreeing claim from the same origin. With a different value, the period becomes `CONFLICTING_EVIDENCE` in the reverse DCF (`VALUE_CONFLICT` in Change Discovery) from the later filing's acceptance onward.

That already satisfies U8's default ("conflicting claims are preserved"). What is missing is continuity where the evidence suffices.

**Correction.** `docs/QUALITY_FIRST_ALLOCATION_AUDIT_AND_PLAN.md` §3.4 (Revision 3) attributes the live experiment's 10 `CONFLICTING_EVIDENCE` refusals to "independent restated diluted-share (or revenue) claims with no claim continuity". The coherence review found **0 of 10** were same-entity restatements:
- **9** were the quarter vs year-to-date diluted-share period collision, fixed by S0b-1 (PR #15).
- **1** (SAFX) was a different entity's facts filed under the registrant's CIK through an S-4. That is a correctly detected conflict that continuity must never resolve.

**The real incidence of restatement conflicts in this engine's inputs is unmeasured.**

**Where a restatement can still reach a decision-relevant output:**
- **Reverse DCF anchor (latest fiscal year):**
  - through a 10-K/A amending that year;
  - or through `NET_DEBT` at the fiscal year-end date. Each following 10-Q re-presents the year-end balance sheet as its comparative column, which is a separate accession and therefore a separate `NET_DEBT` claim. A reclassification or recast in that column creates a conflict at the anchor date.
- **Change Discovery** prior-period comparisons, when a later 10-K or 10-Q comparative differs.

## 3. Evidence the data source provides

The SEC companyconcept API gives each fact:
- `accn`, `form`, `fy`, `fp`, `filed`, `frame`;
- `start` / `end`, `val` and the unit.

It returns **non-dimensional facts only**.

It does **not** provide:
- `RestatementAxis` / `ScenarioPreviouslyReportedMember` facts (dimensional);
- `dei:DocumentFinStmtErrorCorrectionFlag`, `dei:AmendmentFlag` or `AmendmentDescription` (non-numeric);
- the restatement footnote;
- calculation relationships.

## 4. Proposed evidence rule (implements U8; confirmation requested)

Two facts are candidates for one claim only if they share all of the following.

**Identity:**
- the same CIK;
- the same taxonomy and concept (never two concepts of one family, per S0b-4);
- the same `start` and `end`;
- the same unit;
- both non-dimensional (true by construction for this API).

**Eligible source:**
- both come from a 10-K, 10-K/A, 10-Q or 10-Q/A;
- a fact with any other form, or with no `form`, never participates (SAFX).

Then:

| Case | Evidence available | Proposed treatment |
|---|---|---|
| Same value presented again in a later filing | Identity only | Optionally one lineage, as the same origin repeated. It is not a revision, and never independent corroboration. |
| **Amendment**: a 10-K/A or 10-Q/A with the same report focus (`fy`, `fp`) as the original, filed later | Amendment form **plus** report-focus identity **plus** fact identity. The filing type alone is not relied on. | **Continuity.** The amended value supersedes the original from the amendment's acceptance time (`RESEARCH_AS_OF`). |
| **Later comparative revision**: a later periodic report presenting the period with a different value | The revision is evidenced, but its cause is not. An error correction keeps the accounting basis. A recast does not (discontinued operations, retrospective accounting change, segment change, common-control combination). | **Preserved conflict** (U8 requires the same accounting basis, which this API cannot establish). Changes only if the owner approves an additional evidence source, e.g., the filing's dei error-correction flag or `RestatementAxis` facts from the full XBRL instance. |
| An amendment whose report focus differs, two amendments, or a missing `fy` / `fp` / `form` | Insufficient | Preserved conflict |

## 5. The blocking conflict: representation

With a shared `claim_id`, the original and an amendment form one lineage. Demonstrated on the current code, with both versions recorded in one run:

```
RESEARCH_AS_OF 2025-03           -> [100.0]   (original, before the amendment was public)
RESEARCH_AS_OF 2025-07           -> [90.0]    (amendment)
OPERATIONAL_REPLAY_AS_OF (later) -> AmbiguousRevisionError: 2 versions ... tied for the latest timestamp
```

**The cause.** `OPERATIONAL_REPLAY_AS_OF` ranks the versions within a lineage by `recorded_at`. The frozen Phase 1 rule treats a tie as ambiguous rather than choosing by insertion order. A backfill records the whole history at once, so every amended company ties.

**A related consequence (not a defect).** If an amendment is recorded in an earlier run than its original (for example, the original's acceptance timestamp was unavailable the first time), operational replay ranks the later-recorded original as current. That is faithful to operational semantics: the system's own supersession is ordered by `recorded_at`. Re-ordering possessed versions by public availability would blend the two semantics, which `CLAUDE.md` forbids, so it is not proposed.

**Impact today.** None: production code reads metrics only through `RESEARCH_AS_OF`.

**Impact later.** S7's reproduction of historical engine decisions depends on `OPERATIONAL_REPLAY_AS_OF`. A lineage that raises there is a defect, not an acceptable cost.

## 6. Options

| Option | Change | Authorization needed | Assessment |
|---|---|---|---|
| **A.** Tie-break by public availability | Under `OPERATIONAL_REPLAY_AS_OF`, versions are still ranked by `recorded_at`. **Only when versions of one lineage tie exactly on `recorded_at`** is the tie broken by `publicly_available_at`, the lineage's own order. Raise only if that also ties. | Architectural invariant: it **reverses an explicit, tested Phase 1 decision** (review round 3, point 3). That decision's "reported scenario" is exactly this tie: batch-recorded versions with differing publication dates, in `tests/point_in_time/test_equal_timestamp_ambiguity.py`. The resolution rule is shared by documents, claims, prices and metrics. | Smallest change. Fixes the backfill defect in §5. Ordering by `recorded_at` is otherwise unchanged, so the two semantics stay distinct. Phase 1 raised on this tie because no version order was known; a validated amendment lineage supplies one. |
| **B.** A, scoped to metric observations | The same tie-break, applied only in the metric repository | Same as A | Narrower reach, but creates a second resolution rule, which `temporal.py` explicitly forbids. Not recommended. |
| **C.** Explicit supersession record | A new persisted link: superseded id, superseding id, evidence, rule version. Consumed at query time. | New persisted schema (D17 staged approval) | Most explicit and auditable. Largest change, and every reader must consume it. |
| **D.** No continuity | Keep every claim independent, as today. Add a deterministic diagnostic that classifies multi-filing groups per §4. | None | Fully U8-compliant. Amendment conflicts stay `CONFLICTING_EVIDENCE`. |

## 7. Recommendation

- **Continuity for amendments only** (the one evidence class this data source supports), **represented with Option A.** Option A's tie-break is global: it also changes batch-tie behaviour for documents, claims and prices, so it should be approved knowingly.
- **D for later comparative revisions**, until an evidence source for accounting basis is approved.
- **Before any of it,** measure incidence on a sample of the evaluation universe's filings (amendment and comparative-revision groups per metric), so the S0 gate rests on observed frequency rather than the misattributed live-experiment figures.

## 8. Point-in-time rules (any option)

- **`RESEARCH_AS_OF(T)`:** an amendment is invisible before its own acceptance timestamp; the original is current until then. Never a guessed time.
- **`OPERATIONAL_REPLAY_AS_OF(T)`:** only versions with `recorded_at ≤ T` are candidates.
- No existing observation is mutated, and supersession never deletes. Every version remains retrievable through `get()`.

## 9. Acceptance tests for the future implementation slice

- **The SAFX shape:** an S-4 fact never joins a lineage.
- **Two concepts of one family** (S0b-4) never join.
- **Amendment with the same report focus:** `RESEARCH_AS_OF` returns the original before the amendment's acceptance and the amendment after.
- **The same amendment under `OPERATIONAL_REPLAY_AS_OF`,** recorded in one run with its original: never raises with Option A, and resolves to the amendment. Recorded in separate runs, the latest-recorded version wins, as today.
- **Existing temporal tests:** every one passes unchanged except the Phase 1 tests asserting that a batch `recorded_at` tie with differing publication dates raises under `OPERATIONAL_REPLAY_AS_OF` (`test_equal_timestamp_ambiguity.py`). Those change by design, and only if Option A is approved. Fully tied versions still raise.
- **A later comparative with a different value** stays `CONFLICTING_EVIDENCE`.
- **An amendment whose report focus differs, or that lacks `form`, `fy` or `fp`,** stays a conflict.
- **Latest-filed-wins is never applied:** a later 10-Q comparative never supersedes an earlier 10-K.

## 10. Decision requiring owner approval

1. The representation: A, B, C or D (§6).
2. The amendment evidence rule in §4 (an amendment form plus report-focus identity plus fact identity, filed later).
3. That later comparative revisions remain preserved conflicts unless an additional evidence source is approved.
4. Whether S0b-3 must pass before the S0 gate, given the corrected incidence record in §2.
