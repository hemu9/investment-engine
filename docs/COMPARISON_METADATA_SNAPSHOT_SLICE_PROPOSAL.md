# Comparison Metadata and Snapshot Slice: Execution Proposal

**Status: PROPOSED — EXECUTION UNAPPROVED.** 2026-10-28 UTC, drafted against `master` at `c06c1c01f35514490213a3886122c6e86dd48db1` (tree `e0e4493`). Documentation only.
- **Not done:** nothing was collected, no script was written, and no check was run. No issuer is measured or classified.
- **Unchanged:** no authority document, the protocol or any frozen artifact is edited.
- **Gates: all unchanged.**

**Purpose.** The smallest SEC-only slice of the [comparison feasibility protocol](COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md): for each of the 13 frozen census issuers, it selects the revenue reference date E under SN-C, and inventories the issuer's filings, at T = `2026-10-01T00:00:00Z`.
- **Phases:** it corresponds to M1a → M2 → M1b (protocol [§5.1](COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md#51-proposed-execution-sequence-not-an-authorization-to-run-it)), under its own preregistration, and **stops before M3a**.
- **Census:** the order is unchanged: AAPL, AMGN, DOW, HD, HON, JNJ, JPM, MCD, MRK, SMG, TRV, UNH, WMT.
- **Disclosed exposure:** these cases are DEVELOPMENT-exposed, and the Q2 study's share-count observations at this T are already known (protocol §2.1–§2.2).

## 1. What this slice is, and what it defers

**This slice is not phase P, and does not complete it.** The protocol does not provide for running a subset of its phases under a partial preregistration. This proposal asks for that separately (§8, D1).

| Phase P requirement (protocol §5.1) | In this slice | Why |
|---|---|---|
| Hash-pin the protocol, scripts, T and cases | **Kept,** for the slice's scripts and inputs | Needed for reproducibility |
| Named sources | **Kept, for SEC only:** `data.sec.gov` submissions and companyconcept | Calendar and price sources are not used before M3a |
| Named reviewers | **Deferred** | The slice involves no semantic review |
| Budgets | **Slice budgets only** (§5); the study budgets of protocol §6.2 are not adopted | The slice needs its own limits |
| Owner choices on accounting and IS-14 classification | **Deferred,** and not needed | No condition is assessed |

## 2. Three steps, and their actual dependencies

| Step | Needs | Gives |
|---|---|---|
| **Select E** (SN-C, select) | Annual `REVENUE` observations, each with a publication bound ≤ T | E, or a `GAP` with its reason |
| **Validate the snapshot** (SN-C, validate) | E; the revenue observations at E; **`NET_DEBT` at E** ([share-denominator RFC §3.0](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#30-ordering-and-the-comparison-snapshot): "No `NET_DEBT` at E" is a refusal) | Each refusal assessed, or not assessed |
| **Assess N2 at E** (IS-9) | E; the debt and cash concept records; the N2 producer and consumer | IS-9's observation |

**Inconsistencies in the existing phase descriptions, exposed and not resolved:**
1. **Validation versus N2.** Protocol M2 lists "SN-C selection and validation", but full validation needs `NET_DEBT` at E, which comes from the N2 machinery that M3a lists ("N2 at E"). The two overlap.
2. **Availability versus metadata order.** If E is older than the step-1 window ([T − 730 days, T]), the metadata giving publication bounds for E's filings arrives only in M1b, which runs after M2. The order is then circular, except where the bound comes from the concept response itself (§3.2).

**Proposed for the slice** (owner choice D2):
- **V-a (recommended):** select E, and run the revenue-side refusals (identity, value, identity conflict, unsuitable base). The `NET_DEBT`-at-E refusal is recorded as `NOT_ASSESSED_PREREQUISITE`, and the snapshot is reported as **not validated**.
- **V-b:** also fetch the 8 debt and cash concepts and evaluate `NET_DEBT` at E. That brings N2 work forward from M3a.

**SN-C is preserved.**
- E is the latest annual revenue period end visible at T, chosen **before** any validation.
- A refusal keeps E, and never moves to an older year.
- The census E is recorded beside the selected E for disclosure only, and is never substituted.

## 3. Reuse, missing capabilities, coverage and timing

### 3.1 What exists

| Item | What it offers | Its limits |
|---|---|---|
| `market_data.REVENUE_CONCEPTS` | The pinned revenue family: `us-gaap:Revenues`, `us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax` | Pinned at the preregistered commit |
| `market_data.fetch_xbrl_concept` | Companyconcept retrieval; a 404 is returned as "no such concept" | No pacing, budget or ledger |
| `period_identity.classify_elapsed_days`, via `_classify_duration_kind` | The annual classification, rule version 2: 363–366 and 370 elapsed days | A 370-day base is refused only at validation (UNSUITABLE_BASIS) |
| `market_data.metric_observations_from_xbrl_facts` | Observation production | Requires `filing_accepted_at` for **every** accession it ingests, so reusing it means fetching acceptance headers (`fetch_filing_accepted_at`) |
| `reverse_dcf.py` snapshot anchor | — | **Standalone S0b-2 rule** (revenue and diluted shares). **Not** SN-C; must not be used as the selector |
| The synthetic workflow `diagnostics/comparison_feasibility_pilot/workflow_r3.py` | The phase order, metadata algorithm, limits and ledger patterns | **E is a fixture input.** It is not a selector and is not certified |
| The s0b3 retrieval (`diagnostics/s0b3_restatement_incidence/fetch_manifest.json`) | Full companyconcept responses for all 13 issuers and all 11 concepts, retrieved 2026-10-11 UTC: 95 bodies (HTTP 200) under `data/` and 48 recorded 404s | Retrieved after T. The **2025 cutoff** (`PERIOD_END_LAST`) applies to its extract `in_scope_facts.csv`, not to the raw responses |
| The Q2 retrieval (`diagnostics/q2_share_count_study/retrieval_manifest.json`) | 13 submissions records and 1 archive page | Retrieved after T |
| s0b3 retrieval constants | 5 requests/second; 3 attempts; backoff 2 s and 4 s; 30 s timeout | — |

**Missing capabilities** (preparation work, D9):
- an SN-C selector and its revenue-side validator, as a study script (D4);
- the metadata algorithm of protocol §6.1, on real responses;
- a ledger with budgets, thresholds and resumption;
- the per-case report.

### 3.2 Revenue coverage and publication bounds

**Coverage.**
- **The definition:** revenue coverage is complete **relative to the engine's metric definition** when both pinned revenue concepts are requested and answered for the census CIK. A recorded 404 counts as an answer (protocol §6.1).
- **The extract cannot be used for selection.** Its `PERIOD_END_LAST` of 2025-12-31 truncates any later annual period.
- **The s0b3 raw responses** can be reused only after hash verification against their manifest (D5). Otherwise both concepts are fetched fresh.
- **What a reused response shows:** only the API's state on 2026-10-11. A fact removed from the API before then is not seen. That is a stated limitation, not a finding.

**Publication bounds,** under `RESEARCH_AS_OF(T)`. Retrieval time and hashes never establish availability (protocol §2.3). Choose one source (D3):
- **A1 (recommended):** the filing-date bound (23:59:59 at UTC−05:00 on `filingDate`) from the enumerated submissions metadata for the fact's accession. It is cross-checked against the fact's own `filed` field, and disagreement is `CONFLICT`. Where the accession is not in the enumerated metadata, the bound comes from `filed` alone, labelled as not cross-checked.
- **A2:** the engine's acceptance timestamp (`fetch_filing_accepted_at`). It needs one request per accession used.
- **A3:** the later of A1 and A2.

**Rules, whatever the source:**
- a fact with no defensible bound is ineligible (`GAP: NO_AVAILABILITY_BOUND`);
- facts with a bound after T are invisible at T, but kept in the raw record;
- conflicting values for the same period are retained and never resolved (validation: `VALUE_CONFLICT`).

### 3.3 Metadata

- **The algorithm:** protocol §6.1 applies as accepted.
  - The recent block is an unconditional input.
  - Descriptors are ordered as specified.
  - An unusable name is reported by its position, never invented.
  - The 6-page step-2 cap applies.
- **What is preserved:** every failure reason (`UNAVAILABLE`, `UNPARSEABLE`, `DESCRIPTOR_UNUSABLE`, `CAP`, `LIMIT`), and every competing primary-document binding.
- **What is reported separately:**
  - **Notion (a):** whether the metadata enumeration is complete.
  - **The U_s list:** the filings that the planned document retrieval would cover. It is listed only; nothing is retrieved in this slice.
  - **K(E, T):** always `GAP: K_COVERAGE_UNESTABLISHED`. **No share-candidate coverage is established.**

## 4. Storage, logs and the report

- **Raw files:** under `data/comparison_metadata_snapshot/raw/<run_id>/` (git-ignored). Files are named `<sha256-prefix>_<name>` and never overwritten.
- **Committed:** under `diagnostics/comparison_metadata_snapshot/`:
  - `preregistration.json`;
  - `manifest.json` (every item, with URL, status, bytes, sha256, and retrieval time labelled as retrieval time only);
  - `ledger.jsonl` (append-only; every attempt, including retries and `LIMIT` stops);
  - `report.md`.

  No canonical store, production record or schema is created.
- **The per-case report,** in census order:
  - the census E (disclosure only) beside the selected E, or the `GAP` or `CONFLICT` reason;
  - the status of each revenue concept;
  - the outcome of each validation refusal (`NOT_ASSESSED_PREREQUISITE` where applicable);
  - notion (a), with every reason and page;
  - the number of U_s filings listed;
  - K(E, T): unestablished;
  - unfinished work, and the limit that left it unfinished.

  It makes **no** issuer-eligibility judgment, comparison result or absence claim.

## 5. Proposed budgets (D6)

All limits count retries.

| Item, per case | Distinct items | Worst-case attempts (× 3) |
|---|---|---|
| Submissions recent block | 1 | 3 |
| Step-1 archive pages (protocol §6.1 sets **no cap**; one census case had 42 pages overlapping the s0b3 window, 2021 to T) | ≤ 20 (proposed) | 60 |
| Revenue concepts (0 if the s0b3 responses are reused) | 2 | 6 |
| Debt and cash concepts (V-b only) | 8 | 24 |
| Step-2 pages (protocol cap) | ≤ 6 | 18 |
| Acceptance headers (A2 or A3 only) | ≤ 5 (proposed) | 15 |

- **Per case:** at most 35 requests (V-a with A1) or 50 (V-b with A3).
- **Aggregate:** at most 400 (V-a) or 600 (V-b).
- **How the limits relate to the counts:** they cover every distinct item (29 per case and 377 in total under V-a with A1; 42 and 546 under V-b with A3), but not the worst case with every retry. Reaching a limit is recorded as `LIMIT`, and the step-1 cap can leave a case's pages unretrieved (`LIMIT`, with the pages named).
- **Hard checks:** request counts and the step-2 cap are checked before each request. An exceeded limit is recorded as `LIMIT` with its pages, and is never an exclusion.
- **Bytes:** sizes recorded in the manifests are up to about 4.7 MB for a submissions record, 0.4 MB for an archive page and 0.05 MB for a concept.
  - **Per case:** a 15 MB stop threshold.
  - **Aggregate:** a 200 MB stop threshold.
- **Elapsed time:** a 2-hour stop threshold.
- **Overshoot:** byte and time thresholds are stop thresholds, so the in-flight request may overshoot, by up to one response. Cost is $0.
- **Pacing:** at most 5 requests per second, with backoff on 429 and 5xx responses as in s0b3.

**Restart rules:**
- each run has a run id;
- a resumed run under the same authorization attempts only items never attempted;
- an item whose attempts are exhausted is never retried;
- work stopped by a limit resumes only under a new authorization;
- reused raw files are re-verified by hash at every start.

## 6. Acceptance checks required before collection

None of these is implemented or run in this task.
1. **Pins:** the scripts, the pinned concept lists, and any reused artifact are hash-checked; any mismatch is refused.
2. **Offline dry run:** a dry run with simulated transport and the network blocked, covering every phase and stop.
3. **SN-C selection:**
   - the latest visible annual period is selected, and later invisible facts are ignored;
   - quarterly, TTM and `OTHER` facts are ignored, and both concepts are considered;
   - a 370-day period counts for selection but is refused at validation;
   - a conflict keeps E;
   - there is no fallback, and the census date is never used.
4. **Bounds:** for the chosen source (A1, A2 or A3): a missing bound makes a fact ineligible, disagreements are recorded as `CONFLICT`, and retrieval time is never used.
5. **Metadata:** the regression cases of the Revision 3 diagnostic are reproduced against the real-response parser.
6. **Limits:** per-case and aggregate limits, pacing, retries counted, threshold overshoot recorded.
7. **Restart:** resuming never re-attempts an exhausted item and never overwrites a raw file.
8. **Report:** it never states eligibility, `PASS` or absence, and always shows K(E, T) as unestablished and the validation status. Its output is deterministic.
9. **No writes:** there is no write to canonical or production stores.

## 7. What the slice cannot establish

- any condition status;
- comparison eligibility;
- the classification of any issuer;
- share-candidate coverage;
- calendar or price facts;
- completeness beyond the enumerated submissions records and the API's state when retrieved.

## 8. Owner decisions needed

**Authorizing preparation** (scripts and acceptance checks, synthetic only, no network):
- **D1:** run this slice under its own preregistration, with the phase-P deferrals in §1.
- **D2:** V-a or V-b.
- **D3:** A1, A2 or A3.
- **D4:** the selector implementation:
  - a study script reusing `classify_elapsed_days` (recommended);
  - or the engine's ingestion function, which requires acceptance headers for every accession it ingests.
- **D5:** reuse the hash-verified s0b3 companyconcept responses and Q2 submissions records, or retrieve fresh.
- **D6:** the budgets, the step-1 page cap and the thresholds in §5.
- **D7:** a declared SEC User-Agent contact. Production's `SEC_USER_AGENT` is a placeholder, and this proposal supplies none.
- **D8:** the storage paths and report format in §4.
- **D9:** authorize preparation.

**Authorizing collection, as a separate step:**
- **D10:** authorize SEC collection for this slice, after the D9 acceptance checks pass and are reviewed.
