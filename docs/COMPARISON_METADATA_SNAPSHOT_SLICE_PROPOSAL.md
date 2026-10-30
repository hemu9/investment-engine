# Comparison Metadata and Snapshot Slice: Execution Proposal

**Status: PROPOSED — EXECUTION UNAPPROVED.** Revision 2, 2026-10-29 UTC; first drafted 2026-10-28 against `master` at `c06c1c01f35514490213a3886122c6e86dd48db1` (tree `e0e4493`). Documentation only.
- **Not done:** nothing was collected, no script was written, and no check was run. No issuer is measured or classified.
- **Unchanged:** no authority document, the protocol or any frozen artifact is edited.
- **Gates: all unchanged.** Nothing here authorizes scripts, collection or execution.

**Purpose.** The smallest SEC-only slice of the [comparison feasibility protocol](COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md): for each of the 13 frozen census issuers, it selects the revenue reference date E under SN-C, and inventories the issuer's filings, at T = `2026-10-01T00:00:00Z`.
- **Phases:** it corresponds to M1a → M2 → M1b (protocol [§5.1](COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md#51-proposed-execution-sequence-not-an-authorization-to-run-it)), under its own preregistration, and **stops before M3a**.
- **Census:** the order is unchanged: AAPL, AMGN, DOW, HD, HON, JNJ, JPM, MCD, MRK, SMG, TRV, UNH, WMT.
- **Disclosed exposure:** these cases are DEVELOPMENT-exposed, and the Q2 study's share-count observations at this T are already known (protocol §2.1–§2.2).
- **Outside the slice:** operational `PASS`/`FAIL`, issuer classification and comparison eligibility.

## 0. Revision 2 changes

| # | Owner point (2026-10-29) | Change |
|---|---|---|
| — | Owner direction: V-a | V-a is the proposed configuration; V-b is no longer proposed (§2). Still a direction, not a preparation approval (D2) |
| 1 | A candidate date is not an established selection | Six input classes kept distinct; an established E, a provisional candidate and an unresolved selection are separate outcomes; incomplete inputs never produce an older "latest" date (§3.3) |
| 2 | The M2/M1b dependency | A fixed three-pass algorithm with provisional and final outputs, explicit conflict rules, and stated effects on Q(E), U_s and completeness (§3.4) |
| 3 | The actual revenue-validation capability | The exact functions and evidence named; two validation routes; the ingestion claim qualified; unassessed rather than approximated (§3.5) |
| 4 | Budgets, reuse and restart | The step-1 cap set against the protocol; request limits separated from distinct-item caps; header selection; carry-forward accounting; reuse failures (§5) |

## 1. What this slice is, and what it defers

**This slice is not phase P, and does not complete it.** The protocol does not provide for running a subset of its phases under a partial preregistration. This proposal asks for that separately (§8, D1).

| Phase P requirement (protocol §5.1) | In this slice | Why |
|---|---|---|
| Hash-pin the protocol, scripts, T and cases | **Kept,** for the slice's scripts and inputs | Needed for reproducibility |
| Named sources | **Kept, for SEC only:** `data.sec.gov` submissions and companyconcept; `www.sec.gov/Archives` acceptance headers only if D3 or D4 needs them | Calendar and price sources are not used before M3a |
| Named reviewers | **Deferred** | The slice involves no semantic review |
| Budgets | **Slice budgets only** (§5); the study budgets of protocol §6.2 are not adopted | The slice needs its own limits |
| Owner choices on accounting and IS-14 classification | **Deferred,** and not needed | No condition is assessed |

**Deviations from the protocol's algorithm that the slice would preregister** (D1):
- a cap of 20 distinct step-1 pages, where protocol §6.1 sets none (§5.1);
- selection in two passes around M1b, with the final selection and validation after M1b (§3.4);
- the slice-report labels defined in §3.3 and §3.4, each reported under the protocol's `GAP` vocabulary.

## 2. Three steps, and their actual dependencies

| Step | Needs | Gives |
|---|---|---|
| **Select E** (SN-C, select) | Annual `REVENUE` observations, each with a publication bound ≤ T | E, a provisional candidate, or a `GAP` with its reason (§3.3) |
| **Validate the snapshot** (SN-C, validate) | E; the revenue observations at E; **`NET_DEBT` at E** ([share-denominator RFC §3.0](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#30-ordering-and-the-comparison-snapshot): "No `NET_DEBT` at E" is a refusal) | Each refusal assessed, or not assessed |
| **Assess N2 at E** (IS-9) | E; the debt and cash concept records; the N2 producer and consumer | IS-9's observation |

**Inconsistencies in the existing phase descriptions, exposed and not resolved in the protocol:**
1. **Validation versus N2.** Protocol M2 lists "SN-C selection and validation", but full validation needs `NET_DEBT` at E, which comes from the N2 machinery that M3a lists ("N2 at E"). The two overlap.
2. **Availability versus metadata order.** If E is older than the step-1 window ([T − 730 days, T]), the metadata giving publication bounds for E's filings arrives only in M1b, which runs after M2.

**How the slice proposes to handle them** (the protocol text is unchanged):
- **Inconsistency 1, by V-a** (owner direction, 2026-10-29; D2): select E and run only the revenue-side checks that the chosen validation route supports (§3.5). The `NET_DEBT`-at-E refusal is `NOT_ASSESSED_PREREQUISITE`, and the snapshot is reported as **not fully validated** in every case, whatever the revenue-side outcome. V-b, which would bring the debt and cash concepts forward from M3a, is not proposed.
- **Inconsistency 2, by the three-pass algorithm of §3.4:** a provisional selection before M1b, and a final selection after it, with no loop and no older replacement.

**SN-C is preserved.**
- E is the latest annual revenue period end visible at T, chosen **before** any validation.
- A refusal keeps E, and never moves to an older year.
- The census E is recorded beside the selected E for disclosure only, and is never substituted.

## 3. Reuse, coverage, selection and validation

### 3.1 What exists

| Item | What it offers | Its limits |
|---|---|---|
| `market_data.REVENUE_CONCEPTS` | The pinned revenue family: `us-gaap:Revenues`, `us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax` | Pinned at the preregistered commit |
| `market_data.fetch_xbrl_concept` (`src/investment_engine/point_in_time/market_data.py:330`) | Companyconcept retrieval; a 404 is returned as "no such concept" | No pacing, budget or ledger; other HTTP failures raise |
| `market_data.decode_sec_json` (`:318`) | Decodes a response keeping each number's exact text (`JsonNumberToken`) and marking `NaN`/`Infinity` | — |
| `period_identity.fact_value_token` (`src/investment_engine/point_in_time/period_identity.py:294`) | The value rule: a number, or a refusal (`STRING_VALUE`, `NON_NUMERIC_VALUE`, `NON_FINITE_VALUE`) | — |
| `period_identity.classify_elapsed_days` (`:332`) and `annual_length_class` (`:341`) | A **duration category** under rule version 2 (`ANNUAL` for 363–366 and 370 elapsed days) and its length class | Establishes neither a verified period identity nor any refusal (§3.5) |
| `market_data.metric_observations_from_xbrl_facts` (`market_data.py:469`) | Observation, chunk and period-identity production | §3.5 states its contract exactly |
| `period_identity.assess_group_period_identity` (`:1049`), `annual_base_policy` (`:1123`) | The engine's group identity statuses and base policy | Need produced observations, documents, chunks and verified records (§3.5) |
| `reverse_dcf._resolve_group` (`src/investment_engine/expectations/reverse_dcf.py:892`), `_apply_period_identity` (`:1927`) | The engine's value-conflict test and the order of its identity refusals | **Private.** Reached publicly only through a full reverse-DCF evaluation, which needs shares, net debt and price |
| `reverse_dcf._resolve_latest_metric_fact` (`:835`) and the S0b-2 snapshot anchor | — | **Not usable as the selector:** the anchor is the standalone S0b-2 rule, not SN-C, and "latest" is taken over produced observations only, so a fact the producer skipped would move it backwards |
| The synthetic workflow `diagnostics/comparison_feasibility_pilot/workflow_r3.py` | The phase order, metadata algorithm, limits and ledger patterns | **E is a fixture input.** It is not a selector and is not certified |
| The s0b3 retrieval (`diagnostics/s0b3_restatement_incidence/fetch_manifest.json`) | Retrieved 2026-10-11 UTC, each entry with URL, status, sha256 and local path: 13 submissions records, 45 archive pages, and 143 companyconcept entries. Of these, the 26 revenue entries are 20 bodies (HTTP 200) and 6 recorded 404s, covering both concepts for all 13 issuers | Retrieved after T. Local files are present; **their hashes were not verified in this task.** The **2025 cutoff** (`PERIOD_END_LAST`) applies to its extract `in_scope_facts.csv`, not to the raw responses |
| The Q2 retrieval (`diagnostics/q2_share_count_study/retrieval_manifest.json`) | 13 submissions records and 1 archive page, retrieved 2026-10-23 | Retrieved after T; a different vintage from s0b3 |
| s0b3 retrieval constants | 5 requests/second; 3 attempts; backoff 2 s and 4 s; 30 s timeout | — |

**Missing capabilities** (preparation work, D9):
- the SN-C selector of §3.3 and the three-pass reconciliation of §3.4, as study logic over raw facts;
- the revenue-side validation of §3.5, under the chosen route;
- the metadata algorithm of protocol §6.1 on real responses, with the slice's step-1 cap;
- a ledger with budgets, caps, thresholds, carry-forward and resumption (§5);
- the per-case report (§4).

### 3.2 Coverage and its limits

- **Coverage relative to the definition:** revenue coverage is complete **relative to the engine's metric definition** when both pinned revenue concepts are answered for the census CIK. A recorded 404 counts as an answer (protocol §6.1).
- **The extract cannot be used for selection.** Its `PERIOD_END_LAST` of 2025-12-31 truncates any later annual period.
- **Every response shows only the API's state when it was retrieved,** fresh or reused alike. Complete retrieval of both concepts is not evidence of a complete historical API state at T: a fact visible at T and removed or replaced before retrieval is not seen. That is a stated limitation of every selection, not a finding.
- **Cross-checks reach only retrieved metadata.** A filing date is cross-checked against the pages actually retrieved, which are listed; it is never described as consistent with the whole submissions record.

### 3.3 Selection: candidate, established or unresolved

**Units of evidence.** Every fact in every `units` array of each revenue response is retained as one row:
- concept, unit key, array position, and the response's sha256;
- the raw value text (`JsonNumberToken.text`) or its refusal;
- `start`, `end`, `accn`, `form`, `filed`, `fy`, `fp` and `frame`, as reported.

No row is dropped, merged or rewritten. Selection reads these rows directly, never the producer's output.

**Availability, per accession** (`RESEARCH_AS_OF(T)`; retrieval time and hashes never establish it, protocol §2.3). The evidence for one accession is every filing date reported for it: each fact's `filed`, and `filingDate` from each retrieved metadata listing; and, where D3 or D4 has fetched one, the acceptance header.
- **A filing date D** gives the interval [L(D), U(D)]:
  - U(D) is 23:59:59 at UTC−05:00 on D, the existing latest-plausible convention;
  - L(D) is 00:00:00 at UTC+14 on the day before D. **This is a proposed assumption** (D3): acceptance is taken to be no earlier than the start, anywhere in the world, of the day before the filing date. It is chosen wide so as to rely on no rule about how filing dates are assigned.
  - At this T: D ≤ 2026-09-29 is visible; D ≥ 2026-10-03 is established after T; 2026-09-30 to 2026-10-02 are unresolved.
- **An acceptance header** gives an Eastern wall-clock time. Its interval runs from that time read at UTC−04:00 to that time read at UTC−05:00. `fetch_filing_accepted_at` returns the UTC−05:00 reading, which is used only as the upper end.
- **More than one distinct filing date** for one accession is `AVAILABILITY_CONFLICT` for every fact of that accession. That covers facts of one accession reporting different `filed` values, metadata pages listing it with different dates, and a `filed` value that differs from a listing.
- **A header interval that does not overlap the date interval** is also `AVAILABILITY_CONFLICT`.
- **No date evidence at all** (a missing or unparseable `filed`, and no listing) is `NO_AVAILABILITY_BOUND`.

**Which evidence gives the interval** (D3). In every option, every other source is a cross-check, and intervals that do not overlap are `AVAILABILITY_CONFLICT`.
- **A1:** the filing date. A header fetched for VR-E is a cross-check only.
- **A2:** the header. An accession without one has `NO_AVAILABILITY_BOUND`.
- **A3:** both are required. The interval runs from the later of the two lower ends to the later of the two upper ends.

**The six input classes, kept distinct.** Classes (3) and (4) describe a concept response; the others describe a row. Each row receives exactly one state, tested in this order: (1), `MALFORMED_FACT`, (5), `VALUE_REFUSED`, (2), (6).

| Class | Test | Effect on selection |
|---|---|---|
| **(1) `PUBLISHED_AFTER_T`** | Its accession's whole interval lies after T (L > T) | Retained; never a candidate; **never blocks** |
| **(2) `AVAILABILITY_UNRESOLVED`** | Its accession's interval straddles T, or `AVAILABILITY_CONFLICT`, or `NO_AVAILABILITY_BOUND` (subtype kept) | **Blocks** any candidate older than its period end |
| **(3) `CONCEPT_INCOMPLETE`** *(a concept, not a row)* | The concept's response is `UNAVAILABLE`, `UNPARSEABLE`, `LIMIT`, `REUSE_REFUSED` or not attempted | **No E can be established** for the case; the other concept may give only a provisional candidate |
| **(4) `NO_SUCH_CONCEPT`** *(a concept, not a row)* | A recorded 404 | An answer: the concept contributes no rows, and coverage stays complete |
| **(5) `OUTSIDE_DEFINITION`** | `start` and `end` parse, and the elapsed days classify as anything but `ANNUAL` under rule version 2; or there is no `start` | Retained; **never a candidate and never blocks.** The definition is not broadened |
| **(6) `ANNUAL_VALIDATION_ITEM`** | `ANNUAL`, a numeric value, visible (U ≤ T) | **A candidate.** Whether its identity or value later fails validation does not affect selection (SN-C) |

Two further row states block, because the row may belong to the definition and cannot be dismissed:
- **`MALFORMED_FACT`:** `end`, `start`, `accn` or `val` is missing, or a date does not parse. It blocks at its `end` where that parses, and otherwise blocks every candidate (`UNPLACEABLE`).
- **`VALUE_REFUSED`:** `ANNUAL`, but `fact_value_token` refuses the value. The producer writes no observation for it, and SN-C does not say whether it counts. It blocks at its `end`.

Because class (1) is tested first, a row whose accession is established after T is retained and never blocks, whatever else is wrong with it. Because (5) precedes (2), a non-annual row never blocks, even when its accession's availability is unresolved; the accession's conflict is still recorded.

**The selection rule** (one pass; deterministic; no fallback):
- Let C be the latest period end with at least one class (6) row.
- **`E_SELECTED` = C** only if:
  - both concepts are answered (class 4 counts as answered);
  - C exists;
  - no blocking row has a period end later than C, and no row is `UNPLACEABLE`.

  Blocking rows *at* C do not prevent selection. They are retained and reported with validation (§3.5).
- **`GAP: NO_VISIBLE_ANNUAL_REVENUE`** only if both concepts are answered, there is no class (6) row, and nothing blocks.
- **Otherwise `GAP: SELECTION_UNRESOLVED`.** C, where it exists, is reported only as a `PROVISIONAL_CANDIDATE`, together with every reason: each incomplete concept with its status, and each blocking row above C with its class.

**An older date is never reported as E because a newer input is incomplete.** A failed concept, a newer row of unknown availability, a refused value or a malformed row each leaves the selection unresolved.

### 3.4 The M2/M1b dependency: three passes, provisional and final

**Fixed sequence per case** (each phase still finishes for all cases before the next, in census order):

| Step | Phase | Requests | Output |
|---|---|---|---|
| 1 | **M1a:** the recent block, then step-1 pages (capped, §5.1) | Pages | Metadata set M₁ |
| 2 | **M2, pass 1:** both revenue concepts; under A2/A3, the selection headers (§5.3); then §3.3 on M₁ | Concepts; headers | `E_SELECTED`, `PROVISIONAL_CANDIDATE` or none: **provisional only** |
| 3 | **Window anchor W:** pass 1's E if selected, else its provisional candidate, else none | — | W |
| 4 | **M1b:** Q(W) as protocol §6.1 defines Q(E), at most 6 step-2 pages. With no W, step 2 is `NOT_ASSESSED_PREREQUISITE` | Pages | Metadata set M₂ ⊇ M₁ |
| 5 | **M2, pass 2:** §3.3 again on M₂. No new requests | — | Provisional result |
| 6 | **Validation headers** (route VR-E only, §3.5): if pass 2 selected an E, for accessions with class (6) rows at it, within the shared header cap | Headers | Added evidence |
| 7 | **Final pass:** §3.3 again on all evidence. No new requests | — | **The final selection** |
| 8 | **Validation** at the final E (§3.5) | — | Revenue-side outcomes |

**Final rule:**
- **Established** if the final pass selects E_f, pass 2 selected the same E_f, and E_f ≥ W.
- **Otherwise `GAP: SELECTION_UNRESOLVED`,** with the reason:
  - `LATE_EVIDENCE_CHANGE`, where pass 1 or pass 2 selected a date the final pass does not reproduce;
  - `REMAINED_UNRESOLVED`, otherwise.

  Every pass's result is retained, and the latest pass's candidate is reported only as provisional.

**What late evidence can and cannot do.** A step-2 listing or a header only adds a date to an accession.
- **It can invalidate.** If the new date disagrees with `filed` or another listing, every row of that accession becomes `AVAILABILITY_UNRESOLVED` (conflict). That happens in either direction across the cutoff: a `filed` before T contradicted by a listing after T, or the reverse. If those rows supported E, E becomes a blocker at its own level, and the selection is unresolved.
- **It can resolve a `NO_AVAILABILITY_BOUND`.** The rows then become visible, after-T or straddling. Only this can move a selection to a later date, from a pass-1 result that was unresolved.
- **It cannot silently make a supporting row invisible.** A new date either matches, which changes nothing, or conflicts, which blocks. Selection of an older date after invalidation is therefore impossible by construction, and the final rule refuses it anyway.

**Q(E), U_s and completeness.**
- **E_f ≥ W** gives Q(E_f) ⊆ Q(W): every descriptor overlapping [E_f, T] overlaps [W, T], and unknown-range and unusable descriptors are handled identically. Notion (a) for E_f is then evaluated over the pages actually attempted, with `CAP` and `LIMIT` kept. Pages retrieved for Q(W) beyond Q(E_f) are reported as retrieved but not required.
- **When the final selection is unresolved:**
  - the page set formed is reported as Q(W) for a **provisional anchor W**, and its completeness is labelled for the window [W, T] only, never as notion (a) for E;
  - U_s is `NOT_ASSESSED_PREREQUISITE: SELECTION_UNRESOLVED`. The protocol defines U_s only for an established E, so no filing is listed as a U_s member;
  - validation is `NOT_ASSESSED_PREREQUISITE`.
- **K(E, T)** is always `GAP: K_COVERAGE_UNESTABLISHED`.

**What further work is permitted:** none beyond this table. There is one step 2, for Q(W) only, and no second step 2 or concept re-fetch. Headers come only within the shared cap of §5.3. An unresolved selection is final for the slice; resolving it needs a new authorization.

**An E older than the step-1 window.** In pass 1, its rows' availability usually rests on `filed` alone, because the older pages listing them are not yet retrieved. Step 2 then retrieves Q(E), which includes those pages within the 6-page cap, and the final pass cross-checks them. Under A1, a row whose only date is `filed`, with no listing in the retrieved pages, is visible but labelled `FILED_ONLY`. D3 asks whether such a row may support an established E. If it may not, the row is class (2) (`AVAILABILITY_UNRESOLVED: FILED_ONLY`) and blocks.

### 3.5 Revenue-side validation: what the slice can actually support

**What `classify_elapsed_days` does not do.** It gives a duration category. It does not establish a verified period identity (`ReportedPeriodIdentity`, validated by `validate_fact_duration_record`, `period_identity.py:539`) or implement any refusal.

**What the engine's revenue refusals require**, in its order (`_apply_period_identity` after `_resolve_group`):

| Refusal | Engine test | Evidence needed |
|---|---|---|
| `VALUE_CONFLICT` | `_values_conflict` over the group's `reported_value`s (`reverse_dcf.py:684`); takes precedence | Produced FACT observations at E, visible at T |
| `MISSING_PERIOD_IDENTITY` | `assess_group_period_identity` returns `PERIOD_IDENTITY_MISSING` or `MIXED_PERIOD_IDENTITY_GOVERNANCE` | Source documents (for `requires_period_identity`), chunks, and verified period-identity records |
| `REPORTED_IDENTITY_CONFLICT` | `INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD`: equal values, but the start, end, kind or unit differ | The same verified records |
| `UNSUITABLE_BASIS` | Only for a `CONSISTENT` group: `annual_base_policy` refuses `ELAPSED_370` | The verified record's length class |

**The producer's contract, stated exactly.** `metric_observations_from_xbrl_facts` performs **no network calls**. It requires the caller to supply `filing_accepted_at`: each accession mapped to "a real, verified filing-acceptance instant". A fact whose accession is absent from that mapping is skipped and recorded, and that instant becomes `publicly_available_at`. Three separate things follow:
- **The requirement:** a supplied acceptance mapping, under the documented contract.
- **Satisfying it** means **new header acquisition**: one `fetch_filing_accepted_at` request per accession supplied, which is a new request type for the slice.
- **A research-only adaptation,** supplying conservative date bounds in place of acceptance instants, would fall outside that contract. Its output would not be the engine's validation. **It is not proposed.**

**Two routes** (D4):
- **VR-E (recommended): engine functions with headers for E's accessions only.**
  - Fetch headers only for accessions with class (6) rows at E, within the shared cap (§5.3).
  - Run `metric_observations_from_xbrl_facts` once per case, into **fresh in-memory repositories**: no canonical or production store.
  - Collect the produced `REVENUE` observations with period end E, visible at T.
  - Apply the four tests in the engine's order. This uses the private `_values_conflict` order and `_apply_period_identity` logic, either called directly at the pinned commit or recomposed as study logic. Either way, an equivalence check against the engine on synthetic fixtures is required (§6, check 12).
- **VR-0: no engine validation.** All four refusals are `NOT_ASSESSED: CAPABILITY_ABSENT`. The raw rows at E are listed descriptively (values, units, spans, accessions), with no refusal outcome inferred from them.

**Under VR-E, when the producer drops something:**
- **Group incompleteness blocks.** If any class (6) row at E has no produced observation in the group, because the producer skipped it (a missing header, a header returning none, a refused value, a failed check), validation is `NOT_ASSESSED: PRODUCER_GROUP_INCOMPLETE`. Each skip is listed verbatim; the result is never a pass on the remainder.
- **Blocking rows at E** (`VALUE_REFUSED`, `MALFORMED_FACT`, `AVAILABILITY_UNRESOLVED`) make the affected tests `NOT_ASSESSED`, with the rows named.
- **E never moves.** Selection comes from §3.3, never from the producer, so a dropped observation cannot move E backwards.
- **Mixed governance cannot arise** from the slice's fresh store, which holds only SEC XBRL observations. If it occurs, it is reported as a defect, not as a pass.
- **Any other reason the functions return** (for example `NON_NUMERIC`) is recorded verbatim and not interpreted. SN-C's table does not list it.

**Kept in every route:** each row's source unit, raw numeric text and accession. Equal values with differing identities, and differing values, remain distinct outcomes. A 370-day base counts for selection and is refused only at validation.

**Status reported in every case:** the snapshot is **not fully validated**, because `NET_DEBT` at E is `NOT_ASSESSED_PREREQUISITE` under V-a.

### 3.6 Metadata

- **The algorithm:** protocol §6.1 applies as accepted, except for the step-1 cap (§5.1).
  - The recent block is an unconditional input.
  - Descriptors are ordered as specified.
  - An unusable name is reported by its position, never invented.
  - The 6-page step-2 cap applies.
- **What is preserved:**
  - every failure reason (`UNAVAILABLE`, `UNPARSEABLE`, `DESCRIPTOR_UNUSABLE`, `CAP`, `LIMIT`, `REUSE_REFUSED`);
  - every competing primary-document binding;
  - every disagreeing listing, as `CONFLICT`.
- **Other timestamp fields** in the metadata are recorded but not used as bounds.
- **What is reported separately:**
  - **Notion (a),** for the window actually formed (§3.4).
  - **The U_s list,** only for an established E. It lists the filings that the planned document retrieval would cover; nothing is retrieved in this slice.
  - **K(E, T):** always `GAP: K_COVERAGE_UNESTABLISHED`. **No share-candidate coverage is established.**

## 4. Storage, logs and the report

- **Raw files:** under `data/comparison_metadata_snapshot/raw/<run_id>/` (git-ignored). Files are named `<sha256-prefix>_<name>` and never overwritten. A body is written under a temporary name and promoted only when complete; an interrupted partial body is kept under `partial/`, hash-recorded and never used.
- **Committed:** under `diagnostics/comparison_metadata_snapshot/`:
  - `preregistration.json`;
  - `manifest.json`: every item, with URL, status, bytes, sha256, origin (fresh, or reused with its source manifest entry), and retrieval time labelled as retrieval time only;
  - `ledger.jsonl`: append-only, with an entry when each attempt starts and another when it ends, including retries, interruptions, `CAP` and `LIMIT`;
  - `facts.jsonl`: every retained revenue row and its class (§3.3);
  - `report.md`.

  No canonical store, production record or schema is created.
- **The per-case report,** in census order:
  - the census E (disclosure only) beside the final selection: `E_SELECTED`, `GAP: SELECTION_UNRESOLVED` with its provisional candidate and every reason, or `GAP: NO_VISIBLE_ANNUAL_REVENUE`;
  - each pass's result and W;
  - the status of each revenue concept, and its origin and vintage;
  - each row class's count, with every blocking row named;
  - each validation outcome, or `NOT_ASSESSED` with its reason, and "not fully validated";
  - notion (a), with its window, every reason and page, and the pages left at `CAP` or `LIMIT`;
  - the number of U_s filings listed, or why none were;
  - K(E, T): unestablished;
  - the unfinished work, the limit that left it unfinished, and the carried-forward totals.

  It makes **no** issuer-eligibility judgment, classification, comparison result, `PASS`/`FAIL` or absence claim.

## 5. Proposed budgets, reuse and restart (D5, D6)

### 5.1 Distinct-item caps

These bound the plan: which items may be attempted at all.

| Item, per case | Cap | Compared with the protocol |
|---|---|---|
| Submissions recent block | 1 | Same |
| **Step-1 archive pages** | **≤ 20 distinct pages** | Protocol §6.1 step 1 has **no cap**. One census case had 42 pages in the s0b3 window (2021 to T) |
| Revenue concepts | 2 | Same |
| Step-2 pages | ≤ 6 | Same (protocol cap) |
| Acceptance headers, one cap shared by the A2/A3 selection and VR-E validation | ≤ 5 | Not in the protocol |

**The step-1 cap.** Step-1 pages are attempted in protocol order: valid ranges overlapping [T − 730 days, T], then unknown ranges. The first 20 are attempted; every later page in that order is recorded `CAP` by name.
- Because unknown-range pages come last, the cap can leave them unattempted, although the protocol requires them in step 1.
- A capped page that is in Q(W) is eligible in step 2, within its own cap of 6, in protocol order.
- A capped page still unattempted when step 2 ends makes notion (a) `INCOMPLETE (CAP)`, where the uncapped protocol might not have. The report names it.

### 5.2 Request limits

These bound the load: every attempt counts, retries included.

| Configuration | Distinct items in the capped plan | Per-case request limit | Aggregate request limit | Worst case with every retry |
|---|---|---|---|---|
| A1 with VR-0 | 29 per case; 377 total | 35 | 400 | 87 per case |
| Any header use (A2, A3 or VR-E) | 34 per case; 442 total | 40 | 480 | 102 per case |

- The protocol's §6.2 proposal for SEC was ≤ 45 per case and ≤ 500 in total; both configurations stay within it.
- **"Every distinct item" means the capped plan only.** The limits cover one attempt at each item of the capped plan, not the pages beyond the caps, and not every retry.
- **A request limit reached** records the remaining items as `LIMIT`. A distinct cap reached records them as `CAP`. The two are never merged, and neither is an exclusion.
- **Order matters:** retries in M1a consume the same per-case limit as M2's concepts. A case whose pages exhausted its limit has its concepts `LIMIT`, so its selection is unresolved (§3.3, class 3).
- **Verified reuse makes no request,** so it consumes no request limit and no byte threshold. **It does consume distinct-page caps,** because the caps define the plan's coverage, which must not depend on whether a page was reused.

**Thresholds,** on fresh bytes and cumulative time:
- 15 MB per case and 200 MB in total. For scale, sizes recorded in the existing manifests are up to about 4.7 MB for a submissions record, 0.4 MB for an archive page and 0.05 MB for a concept;
- 2 hours of cumulative elapsed time across all sessions;
- these are stop thresholds, so the in-flight request may overshoot, by up to one response;
- pacing: at most 5 requests per second;
- cost: $0.

**Retries:** at most 3 attempts per item, with backoff of 2 s and 4 s, only after HTTP 429, HTTP 5xx, a timeout or a connection failure.
- Any other HTTP status is final: `UNAVAILABLE`, except a companyconcept 404, which is `NO_SUCH_CONCEPT`.
- **A malformed response** (HTTP 200, but not valid JSON or not the expected shape, including a mismatched CIK or tag) is hash-recorded as `UNPARSEABLE` and **not retried**. Retrying would choose among responses.
- A header that `fetch_filing_accepted_at` cannot find is `HEADER_NOT_FOUND`, not retried.

### 5.3 Acceptance headers, if used

**Which accessions** (one ordered list per case; the shared cap is 5):
- **A2 or A3 (selection):** walk the period ends with class (6) or blocking rows in descending order, and within each the accessions in ascending order. Fetch headers until the walk can stop: a period end has a visible class (6) row, and every newer period end is established after T.
- **VR-E (validation, step 6 of §3.4):** the accessions with class (6) rows at pass 2's E that have no header yet, in ascending order.

**When five are not enough:**
- for selection, the result is `GAP: SELECTION_UNRESOLVED (HEADER_CAP)`, naming the accessions without headers;
- for validation, it is `NOT_ASSESSED: HEADER_CAP`.

No other route to a bound is attempted.

### 5.4 Reuse (D5)

- **R1 (recommended): reuse the s0b3 vintage.** That is, the submissions record, the archive pages and both revenue concept responses for each case, from `diagnostics/s0b3_restatement_incidence/fetch_manifest.json`.
  - Each file is verified against its sha256 at every start.
  - A page that the reused record names, but that the s0b3 set lacks, is fetched fresh and labelled as a different vintage.
  - The Q2 records are not used, because they are a different vintage.
- **R0:** fetch everything fresh.

**Rules for reused inputs:**
- **A missing file or hash mismatch** is `REUSE_REFUSED` (`MISSING_FILE` or `HASH_MISMATCH`). The item's dependent steps are `NOT_ASSESSED_PREREQUISITE`.
- **No silent substitution.** A frozen reused input is **never replaced by a fresh response** within the authorization. Fetching it fresh needs a new authorization, and both are then recorded.
- **A reused body that verifies but does not parse** is `UNPARSEABLE`, exactly as a fresh one, and is not replaced.

### 5.5 Carry-forward, interruption and restart

**The ledger is the only source of totals.** Each session has a run id and records its start. At every start, everything is recomputed from the ledger and nothing resets:
- attempts per item, counted when each attempt starts;
- requests per case and in total;
- fresh bytes;
- cumulative elapsed time;
- distinct pages attempted per step, and headers attempted.

**An interrupted attempt** (a start entry with no end entry):
- It counts as one attempt, outcome `INTERRUPTED`.
- Its bytes are `UNKNOWN`. Byte totals are then labelled as lower bounds, and the thresholds are checked against them.
- Elapsed time for an interrupted session runs from its start to its last ledger entry, plus 30 s (one timeout) for each unfinished attempt.

**An item interrupted after one unsuccessful attempt,** with retries left: a resumed run under the same authorization may continue it, but only with its **remaining** attempts (3 minus those already started), after the next backoff interval. An item with 3 started attempts is exhausted (`UNAVAILABLE`) and is never retried.

**When a resumed run may proceed:**
- **Same authorization:** only after an interruption, never after a limit, a cap or a threshold.
- **Stopped by a limit, cap or threshold:** the work resumes only under a new authorization that names the new limits. Totals carry forward from the ledger.
- **Never re-attempted:** an item with a final state (`PARSED`, `NO_SUCH_CONCEPT`, `UNAVAILABLE`, `UNPARSEABLE`, `HEADER_NOT_FOUND`, `REUSE_REFUSED`).
- **Never overwritten:** any raw file.

**Every limit and failure reason is preserved** in the ledger and the report. None is collapsed into another.

## 6. Acceptance checks required before collection

None of these is implemented or run in this task. All run offline, with simulated transport and the network blocked.

1. **Pins:** the scripts, the pinned concept lists, the preregistration and any reused artifact are hash-checked, and any mismatch is refused.
2. **Dry run:** every phase, pass, stop and final state is exercised.
3. **Row classes:** each of the six classes, `MALFORMED_FACT` and `VALUE_REFUSED` is produced from a fixture, retained, and has exactly its stated effect. Class (1) takes precedence.
4. **A newer fact with unknown availability:** an annual row filed 2026-09-30, above a visible older annual period, gives `GAP: SELECTION_UNRESOLVED` with the older period only as `PROVISIONAL_CANDIDATE`.
5. **A failed second revenue concept:** with one concept answered and the other `UNAVAILABLE` (and separately `UNPARSEABLE`), no E is established and the answered concept gives only a provisional candidate. With the other concept a recorded 404, E is established.
6. **An E older than the step-1 window:** pass 1 rests on `filed` alone; step 2 retrieves the older pages of Q(E); the final pass cross-checks. Agreement establishes E, and disagreement leaves it unresolved (`LATE_EVIDENCE_CHANGE`).
7. **Late metadata disagreement across the cutoff,** in both directions:
   - `filed` before T, contradicted by a step-2 listing after T;
   - `filed` after T, contradicted by a listing before T.

   Each gives `AVAILABILITY_CONFLICT` for the accession, and an unresolved selection where that matters. No older date is selected.
8. **Late resolution:** a `NO_AVAILABILITY_BOUND` row resolved in step 2 moves the selection later (E_f ≥ W). Notion (a) is evaluated for Q(E_f) from the pages attempted, and the defensive E_f < W rule refuses.
9. **Unresolved outputs:** with an unresolved final selection, notion (a) is labelled for [W, T] only; U_s is `NOT_ASSESSED_PREREQUISITE`; validation is not run; K(E, T) is unestablished.
10. **Availability arithmetic:** at T, filing dates of 2026-09-29, 2026-09-30, 2026-10-02 and 2026-10-03 give visible, unresolved, unresolved and after-T. Header intervals use both Eastern offsets. Retrieval time is never used.
11. **Metadata:** the regression cases of the Revision 3 diagnostic are reproduced against the real-response parser. The step-1 cap names its `CAP` pages, and step 2 retrieves capped pages in Q(W).
12. **Validation (VR-E):**
    - the result is equivalent to the engine's order on synthetic fixtures for: missing identity, mixed governance, equal values with differing identities, differing values, and a 370-day base;
    - an incomplete producer group gives `NOT_ASSESSED: PRODUCER_GROUP_INCOMPLETE`, never a pass, and never moves E;
    - units, raw value text and accessions are preserved.

    Under VR-0: all four refusals are `NOT_ASSESSED: CAPABILITY_ABSENT`.
13. **Limits and caps:** request limits and distinct caps are distinguished (`LIMIT` versus `CAP`); reuse consumes caps but no requests; the header cap is shared and its exhaustion handled as in §5.3; pacing; and threshold overshoot is recorded.
14. **Restart:**
    - totals carry forward across interruption;
    - an interrupted attempt counts;
    - an item with one failed attempt resumes with exactly two;
    - an exhausted or final item is never re-attempted;
    - a limit stop does not resume under the same authorization;
    - no raw file is overwritten.
15. **Reuse failures:** a hash mismatch, a missing file and a malformed reused body each give the stated state, and are never replaced by a fresh response.
16. **Report:** it never states eligibility, classification, `PASS`/`FAIL` or absence. It always shows K(E, T) as unestablished and the snapshot as not fully validated. Its output is deterministic.
17. **No writes:** there is no write to canonical or production stores.

## 7. What the slice cannot establish

- any condition status, operational `PASS` or `FAIL`;
- comparison eligibility;
- the classification of any issuer;
- a fully validated snapshot (`NET_DEBT` at E is not assessed);
- share-candidate coverage;
- calendar or price facts;
- the API's historical state at T, for fresh and reused responses alike;
- completeness beyond the retrieved submissions pages, and the window actually formed.

## 8. Owner decisions needed

**Authorizing preparation** (scripts and the acceptance checks of §6, synthetic only, no network):
- **D1:** run this slice under its own preregistration, with the phase-P deferrals and the three protocol deviations in §1.
- **D2:** confirm V-a (owner direction, 2026-10-29). V-b is not proposed.
- **D3:** the availability source and its conventions:
  - A1, filing dates only (recommended); A2, acceptance headers; or A3, both;
  - adopt the proposed lower bound L(D), 00:00 at UTC+14 on the day before the filing date (§3.3);
  - whether a `FILED_ONLY` row may support an established E (recommended: yes, labelled).
- **D4:** the validation route:
  - VR-E, engine functions with ≤ 5 headers for E's accessions (recommended);
  - or VR-0, all four refusals unassessed.
- **D5:** reuse: R1, the hash-verified s0b3 vintage (recommended), or R0, fresh.
- **D6:** the caps, request limits, thresholds, retry rules and restart rules in §5.
- **D8:** the storage paths and report format in §4.
- **D9:** authorize preparation.

**Authorizing collection, as a separate step:**
- **D7:** a declared SEC User-Agent contact. Production's `SEC_USER_AGENT` is a placeholder, and this proposal supplies none.
- **D10:** authorize SEC collection for this slice, after the D9 acceptance checks pass and are reviewed.
