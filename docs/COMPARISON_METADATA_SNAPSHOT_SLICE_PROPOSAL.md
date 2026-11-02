# Comparison Metadata and Snapshot Slice: Execution Proposal

**Status: PROPOSED — EXECUTION UNAPPROVED.** Revision 3, 2026-10-31 UTC. Revision 1 was `a18a032` (2026-10-28, drafted against `master` at `c06c1c01f35514490213a3886122c6e86dd48db1`, tree `e0e4493`), and Revision 2 `3a4063e`.
- **Decisions recorded (§9, 2026-10-31 UTC):** D1–D6, D8 and D9, all bounded. **D7 and D10 remain pending.**
- **Harness dispositions recorded (§9.1, 2026-11-01 UTC):** bounded conventions for the offline harness only.
- **Authorized:** synthetic offline preparation only (D9).
  - **Added 2026-11-01:** the next offline component: durable research storage and recovery tests, built on `harness_r3.py`. Invented responses and temporary test directories only; the actual run-artifact paths are not populated. See `diagnostics/comparison_metadata_snapshot/PREPARATION_REPORT.md`.
  - **Added 2026-11-01:** research-only manifest, facts and report writers (§4), built on `harness_r3.py` and `storage_r2.py`. Invented responses and temporary test roots only; no artifact is created at the real run locations.
  - **Added 2026-11-01:** the consolidated pre-collection checkpoint. It comprises:
    - writer review and repairs;
    - an SEC transport tested with mocked I/O only, with live execution unavailable in code pending D7 and D10;
    - preregistration tooling and a candidate preregistration, which authorizes no run and is not an execution freeze;
    - a hash-and-size verification of the intended s0b3 reuse inputs. No body was parsed. This updates the "hashes have not been verified" remark in §2 for hashes and sizes only;
    - synthetic end-to-end integration and an operator runbook.

    See `diagnostics/comparison_metadata_snapshot/READINESS_REPORT.md`.
- **Not authorized:**
  - collection of any kind;
  - analysis of real issuer facts, including reused responses;
  - credentials or a User-Agent contact;
  - acceptance-header acquisition, or any engine-ingestion adaptation.
- **Unchanged:** no authority document, the protocol or any frozen artifact is edited. **Gates: all unchanged.**

**Purpose.** The smallest SEC-only slice of the [comparison feasibility protocol](COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md): for each of the 13 frozen census issuers, it selects the revenue reference date E under SN-C, and inventories the issuer's filings, at T = `2026-10-01T00:00:00Z`.
- **Phases:** it corresponds to M1a → M2 → M1b (protocol [§5.1](COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md#51-proposed-execution-sequence-not-an-authorization-to-run-it)), under its own preregistration, and **stops before M3a**.
- **Census:** the order is unchanged: AAPL, AMGN, DOW, HD, HON, JNJ, JPM, MCD, MRK, SMG, TRV, UNH, WMT.
- **Disclosed exposure:** these cases are DEVELOPMENT-exposed, and the Q2 study's share-count observations at this T are already known (protocol §2.1–§2.2).
- **Outside the slice:** operational `PASS`/`FAIL`, issuer classification and comparison eligibility.

## 0. Revision changes

**Revision 3** (owner decisions and corrections, 2026-10-31):

| # | Owner correction | Change |
|---|---|---|
| — | Decisions D1–D6, D8, D9 | Recorded in §9. The design below is limited to the selected configuration: V-a, A1 upper bound only, VR-0, R1, no headers |
| — | L(D) not adopted | No earliest-publication bound exists in this configuration. U(D) > T leaves availability unresolved; no row is established as published after T (§3.3) |
| 1 | Consistent row classification | Duration status is decided first. A missing or unparseable duration leaves membership uncertain; a known non-annual duration never blocks, whatever its other defects. Every reason is retained (§3.3) |
| 2 | Final-selection cases | `NO_VISIBLE_ANNUAL_REVENUE` preserved. A late conflict at E leaves E where another accession still supports it. Absent W handled explicitly. The three passes become two, because no headers are used (§3.4) |
| 3 | Fail-closed restart accounting | Unknown bytes or unknown elapsed time stop new requests under the existing authorization; resumption needs an explicit disposition (§5.5) |
| 4 | Reuse of recorded 404s | The originating manifest and each exact entry are frozen and verified. An entry recording no body needs no body file; a recorded body needs its hash (§5.4) |

**Revision 2** (`3a4063e`, 2026-10-29) separated an established E from a provisional candidate, resolved the M2/M1b dependency, stated the validation capability, and completed budgets, reuse and restart. It also considered L(D), A2/A3, VR-E and headers, which §9 does not select.

## 1. What this slice is, and what it defers

**This slice is not phase P, and does not complete it.** D1 approves running it under its own preregistration, limited to this design. **Full phase P remains incomplete.**

| Phase P requirement (protocol §5.1) | In this slice | Why |
|---|---|---|
| Hash-pin the protocol, scripts, T and cases | **Kept,** for the slice's scripts and inputs | Needed for reproducibility |
| Named sources | **Kept, for SEC only:** `data.sec.gov` submissions and companyconcept. No acceptance headers | Calendar and price sources are not used before M3a |
| Named reviewers | **Deferred** | The slice involves no semantic review |
| Budgets | **Slice budgets only** (§5); the study budgets of protocol §6.2 are not adopted | The slice needs its own limits |
| Owner choices on accounting and IS-14 classification | **Deferred,** and not needed | No condition is assessed |

**Deviations from the protocol's algorithm, preregistered for the slice** (D1):
- a cap of 20 distinct step-1 pages, where protocol §6.1 sets none (§5.1);
- selection in two passes around M1b, with the final selection after M1b (§3.4);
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

**How the slice handles them** (the protocol text is unchanged):
- **Inconsistency 1, by V-a** (D2): select E only. Under VR-0 (D4) every revenue-side refusal is `NOT_ASSESSED: CAPABILITY_ABSENT`, and the `NET_DEBT`-at-E refusal is `NOT_ASSESSED_PREREQUISITE`. The snapshot is reported as **not validated** in every case.
- **Inconsistency 2, by the two-pass algorithm of §3.4:** a provisional selection before M1b and a final selection after it, with no loop and no older replacement.

**SN-C is preserved.**
- E is the latest annual revenue period end visible at T, chosen **before** any validation.
- A refusal keeps E, and never moves to an older year.
- The census E is recorded beside the selected E for disclosure only, and is never substituted.

## 3. Reuse, coverage, selection and validation

### 3.1 What exists

| Item | What it offers | Its limits |
|---|---|---|
| `market_data.REVENUE_CONCEPTS` | The pinned revenue family: `us-gaap:Revenues`, `us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax` | Pinned at the preregistered commit |
| `market_data.fetch_xbrl_concept` (`src/investment_engine/point_in_time/market_data.py:330`) | Companyconcept retrieval; a 404 is returned as "no such concept" | No pacing, budget or ledger; other HTTP failures raise. **Not used by the harness** |
| `market_data.decode_sec_json` (`:318`) | Decodes a response keeping each number's exact text (`JsonNumberToken`) and marking `NaN`/`Infinity` | — |
| `period_identity.fact_value_token` (`src/investment_engine/point_in_time/period_identity.py:294`) | The value rule: a number, or a refusal (`STRING_VALUE`, `NON_NUMERIC_VALUE`, `NON_FINITE_VALUE`) | — |
| `period_identity.classify_elapsed_days` (`:332`) | A **duration category** under rule version 2 (`ANNUAL` for 363–366 and 370 elapsed days) | Establishes neither a verified period identity nor any refusal (§3.5) |
| `market_data.metric_observations_from_xbrl_facts` (`market_data.py:469`) | Observation, chunk and period-identity production | **Not used** (VR-0). Its contract is stated in §3.5 |
| `reverse_dcf._resolve_latest_metric_fact` (`src/investment_engine/expectations/reverse_dcf.py:835`) and the S0b-2 snapshot anchor | — | **Not usable as the selector:** the anchor is the standalone S0b-2 rule, not SN-C. "Latest" is taken over produced observations only, so a fact the producer skipped would move it backwards |
| The synthetic workflow `diagnostics/comparison_feasibility_pilot/workflow_r3.py` | The pure metadata helpers (`parse_recent`, `parse_page`, `classify_descriptors`, `page_order`, `parse_date`, `overlaps`) | **E is a fixture input.** It is not a selector and is not certified |
| The s0b3 retrieval (`diagnostics/s0b3_restatement_incidence/fetch_manifest.json`) | Retrieved 2026-10-11 UTC, each entry with URL, status, sha256 and local path: 13 submissions records, 45 archive pages, and 143 companyconcept entries. Of these, the 26 revenue entries are 20 bodies (HTTP 200) and 6 recorded 404s, covering both concepts for all 13 issuers | Retrieved after T. **Their hashes have not been verified.** The **2025 cutoff** (`PERIOD_END_LAST`) applies to its extract `in_scope_facts.csv`, not to the raw responses |
| The Q2 retrieval (`diagnostics/q2_share_count_study/retrieval_manifest.json`) | 13 submissions records and 1 archive page, retrieved 2026-10-23 | **Not used:** a different vintage from s0b3 |
| s0b3 retrieval constants | 5 requests/second; 3 attempts; backoff 2 s and 4 s; 30 s timeout | — |

**Missing capabilities, built in synthetic preparation** (D9) under `diagnostics/comparison_metadata_snapshot/`:
- the SN-C selector of §3.3 and the two-pass reconciliation of §3.4, as study logic over raw facts;
- the metadata algorithm of protocol §6.1, with the slice's step-1 cap;
- a ledger with budgets, caps, thresholds, carry-forward and fail-closed resumption (§5);
- reuse verification (§5.4);
- the per-case report (§4).

### 3.2 Coverage and its limits

- **Coverage relative to the definition:** revenue coverage is complete **relative to the engine's metric definition** when both pinned revenue concepts are answered for the census CIK. A recorded 404 counts as an answer (protocol §6.1).
- **The extract cannot be used for selection.** Its `PERIOD_END_LAST` of 2025-12-31 truncates any later annual period.
- **Every response shows only the API's state when it was retrieved,** fresh or reused alike. Complete retrieval of both concepts is not evidence of a complete historical API state at T: a fact visible at T and removed or replaced before retrieval is not seen. That is a stated limitation of every selection, not a finding.
- **Cross-checks reach only retrieved metadata.** A filing date is cross-checked against the pages actually retrieved, which are listed; it is never described as consistent with the whole submissions record.
- **`FILED_ONLY` support** (§3.3) is subject to both limitations, and is labelled wherever it supports E.

### 3.3 Selection: candidate, established or unresolved

**Units of evidence.** Every fact in every `units` array of each revenue response is retained as one row:
- concept, unit key, array position, and the response's sha256;
- the raw value text (`JsonNumberToken.text`) or its refusal;
- `start`, `end`, `accn`, `form`, `filed`, `fy`, `fp` and `frame`, as reported.

No row is dropped, merged or rewritten. Selection reads these rows directly, never the producer's output.

**Availability, per accession: A1, upper bound only** (D3; `RESEARCH_AS_OF(T)`). Retrieval time and hashes never establish availability (protocol §2.3).
- **The evidence** for one accession is every filing date reported for it: each of its rows' `filed`, and `filingDate` from each retrieved metadata listing. A missing or unparseable value is recorded as a defect, and is not a date.
- **No date** gives `NO_AVAILABILITY_BOUND`.
- **More than one distinct date** gives `AVAILABILITY_CONFLICT`. That covers rows of one accession reporting different `filed` values, listings with different dates, and a `filed` that differs from a listing. Conflicting dates remain conflicts.
- **Exactly one date D,** with U(D) = 23:59:59 at UTC−05:00 on D, the existing filing-date upper bound:
  - **U(D) ≤ T gives `VISIBLE`.** The basis is labelled `CROSS_CHECKED` where a retrieved listing gives the date, `FILED_ONLY` where only `filed` does, and `LISTING_ONLY` where only a listing does.
  - **U(D) > T gives `AVAILABILITY_UNRESOLVED`.** It does not establish publication after T, because no earliest bound is approved (L(D) is not adopted).
- **At this T:** D ≤ 2026-09-29 is visible; D ≥ 2026-09-30 is unresolved.
- **A row without an accession** is assessed on its own `filed` only, and can never support E.
- **`FILED_ONLY` may support selection** (D3), labelled and subject to §3.2. That holds even when the submissions record is unusable, under the conditions in §9.1.

**Row classification: duration first, then every other defect as a retained reason.**

*Duration status,* from `start` and `end` only:
- **`KNOWN_ANNUAL`:** both are present and parse, `start` ≤ `end`, and `classify_elapsed_days` (rule version 2) gives `ANNUAL`.
- **`KNOWN_NON_ANNUAL`:** both are present and parse, `start` ≤ `end`, and the classifier gives any other category.
- **`DURATION_UNKNOWN`:** `start` or `end` is missing or does not parse, or `start` is after `end`. **Membership in the annual definition is uncertain.** A missing `start` does not establish a non-annual duration.

*Other reasons,* each recorded whenever it applies and never altering the duration status:
- `VALUE_MISSING`, or `VALUE_REFUSED` with the refusal from `fact_value_token`;
- `ACCESSION_MISSING`;
- the availability state.

**Primary class, one per row:**

| Primary class | Test | Effect on selection |
|---|---|---|
| **`OUTSIDE_DEFINITION`** | `KNOWN_NON_ANNUAL`, whatever its other reasons | Retained with every reason; **never a candidate and never blocks.** The definition is not broadened |
| **`CANDIDATE_SUPPORT`** | `KNOWN_ANNUAL`; a numeric value; an accession; `VISIBLE` | **A candidate.** Whether its identity or value would fail validation does not affect selection (SN-C) |
| **`POTENTIAL_BLOCKER`** | Every other row: `KNOWN_ANNUAL` with any defect or unresolved availability, or `DURATION_UNKNOWN` | **Blocks** any candidate older than its `end`. If `end` does not parse, it is `UNPLACEABLE` and blocks every candidate |

**How the owner's six input cases map** (Revision 2, point 1):

| Input case | Under this configuration |
|---|---|
| A fact established as published after T | **Not establishable:** no earliest bound is approved, so U(D) > T is `AVAILABILITY_UNRESOLVED`. No row is labelled `PUBLISHED_AFTER_T` |
| A fact whose availability is unknown or conflicting | `POTENTIAL_BLOCKER` if potentially annual; `OUTSIDE_DEFINITION` if known non-annual, with the availability reason kept |
| An unavailable or malformed concept response | **`CONCEPT_INCOMPLETE`:** `UNAVAILABLE`, `UNPARSEABLE`, `LIMIT`, `REUSE_REFUSED`, `STOPPED` or `NOT_ATTEMPTED`. No E can be established for the case |
| A recorded no-such-concept response | **`NO_SUCH_CONCEPT`:** an answer; the concept contributes no rows |
| A fact outside the approved annual definition | `OUTSIDE_DEFINITION`, only when the duration is known |
| An annual observation whose identity or value fails validation | `CANDIDATE_SUPPORT` if visible. A value refused by `fact_value_token` cannot be an observation, so that row is a `POTENTIAL_BLOCKER` |

**The selection rule** (one pass; deterministic; no fallback):
- Let C be the latest `end` among `CANDIDATE_SUPPORT` rows.
- **`E_SELECTED` = C** only if:
  - both concepts are answered (`NO_SUCH_CONCEPT` counts as answered);
  - C exists;
  - no blocker has an `end` later than C, and none is `UNPLACEABLE`.

  Blockers *at* C do not prevent selection. They are retained and reported at E.
- **`GAP: NO_VISIBLE_ANNUAL_REVENUE`** only if both concepts are answered, C does not exist, and there is no blocker at all. This is a bounded outcome, relative to the responses as retrieved.
- **Otherwise `GAP: SELECTION_UNRESOLVED`.** C, where it exists, is reported only as a `PROVISIONAL_CANDIDATE`, together with every reason: each incomplete concept with its status, and each blocker later than C or unplaceable.

**An older date is never reported as E because a newer input is incomplete.** A failed concept, or a newer potentially annual row that is unresolved, refused or malformed, leaves the selection unresolved.

### 3.4 The M2/M1b dependency: two passes, provisional and final

No acceptance headers are used (D3, D4), so Revision 2's header and final-pass steps fall away.

**Fixed sequence per case** (each phase still finishes for all cases before the next, in census order):

| Step | Phase | Requests | Output |
|---|---|---|---|
| 1 | **M1a:** the recent block, then step-1 pages (capped, §5.1) | Pages | Metadata set M₁ |
| 2 | **M2, pass 1:** both revenue concepts, then §3.3 on M₁ | Concepts | `E_SELECTED`, `NO_VISIBLE_ANNUAL_REVENUE` or `SELECTION_UNRESOLVED`: **provisional only** |
| 3 | **Window anchor W:** pass 1's E if selected, else its provisional candidate, else **absent** | — | W or absent |
| 4 | **M1b:** if W exists, Q(W) as protocol §6.1 defines Q(E), at most 6 step-2 pages | Pages | Metadata set M₂ ⊇ M₁ |
| 5 | **M2, pass 2 (final):** §3.3 again on M₂. No new requests | — | **The final selection** |

**Final rule:** the final selection is pass 2's result under the selection rule of §3.3. Both passes' results are retained.
- **`E_SELECTED` (E_f):** established. It is labelled `CONFIRMED` if pass 1 selected the same date, and `LATE_RESOLUTION` if pass 1 was unresolved.
  - **Defensive check:** if W exists and E_f < W, the outcome is `GAP: SELECTION_UNRESOLVED (ORDER_CHECK_FAILED)`. This is unreachable by construction.
- **`GAP: NO_VISIBLE_ANNUAL_REVENUE`:** preserved as computed. It is never converted into `SELECTION_UNRESOLVED`.
- **`GAP: SELECTION_UNRESOLVED`:** the reason is `LATE_EVIDENCE_CHANGE` if pass 1 selected a date, and `REMAINED_UNRESOLVED` otherwise.

**What late evidence can and cannot do.** A step-2 listing only adds a date to an accession.
- **It can create a conflict.** If the date disagrees with `filed` or another listing, every row of that accession becomes `AVAILABILITY_CONFLICT`. That happens in either direction across the cutoff.
  - **If another accession still supports the same date C**, the selection rule still establishes E = C. The conflicting rows are retained as blockers at E, and validation stays unassessed.
  - **If no other accession supports C**, those rows block at C, and the selection becomes unresolved.
- **It can resolve a `NO_AVAILABILITY_BOUND`.** The rows then become visible, unresolved or conflicting. Only this can move a selection later, and only from a pass-1 result that was unresolved.
- **A potentially newer unresolved row still blocks an older date,** in either pass.
- **It cannot silently make a supporting row invisible.** A new date either matches, which changes nothing, or conflicts, which blocks at the row's own level. An older date can therefore never be selected after invalidation.

**Q(E), U_s and completeness.**
- **E_f ≥ W** gives Q(E_f) ⊆ Q(W): every descriptor overlapping [E_f, T] overlaps [W, T], and unknown-range and unusable descriptors are handled identically. Notion (a) for E_f is evaluated over the pages actually attempted, with `CAP` and `LIMIT` kept. Pages retrieved for Q(W) beyond Q(E_f) are reported as retrieved but not required.
- **When the final selection is unresolved and W exists:**
  - the page set formed is reported as Q(W) for a **provisional anchor W**, and its completeness is labelled for the window [W, T] only, never as notion (a) for E;
  - U_s is `NOT_ASSESSED_PREREQUISITE: SELECTION_UNRESOLVED`, so no filing is listed as a U_s member.
- **When W is absent** (pass 1 gave `NO_VISIBLE_ANNUAL_REVENUE`, or was unresolved with no candidate):
  - step 2 is not run, and Q(W) is not formed;
  - no window is invented, and no metadata completeness is claimed: notion (a) is `NOT_ASSESSED_PREREQUISITE: NO_WINDOW`;
  - pass 2 runs on M₁ unchanged, so it reproduces pass 1;
  - U_s is not formed.
- **K(E, T)** is always `GAP: K_COVERAGE_UNESTABLISHED`.

**What further work is permitted:** none beyond this table. There is one step 2, for Q(W) only. There is no second step 2, no further metadata round and no concept re-fetch. An unresolved selection is final for the slice; resolving it needs a new authorization.

**An E older than the step-1 window.** In pass 1, its rows' availability usually rests on `filed` alone, because the older pages listing them are not yet retrieved. Step 2 then retrieves Q(E), which includes those pages within the 6-page cap, and pass 2 cross-checks them. A row still dated only by `filed` remains `FILED_ONLY`.

### 3.5 Revenue-side validation: VR-0

**All four revenue refusals are `NOT_ASSESSED: CAPABILITY_ABSENT`** (D4). The raw rows at E are listed descriptively (values, units, spans, accessions), with no refusal outcome inferred from them. The `NET_DEBT`-at-E refusal is `NOT_ASSESSED_PREREQUISITE`. The snapshot is **not validated** in every case.

**Why the capability is absent.** `classify_elapsed_days` gives a duration category only. The engine's refusals need more:

| Refusal | Engine test | Evidence needed |
|---|---|---|
| `VALUE_CONFLICT` | `_values_conflict` over the group's `reported_value`s (`reverse_dcf.py:684`); takes precedence | Produced FACT observations at E, visible at T |
| `MISSING_PERIOD_IDENTITY` | `assess_group_period_identity` (`period_identity.py:1049`) returns `PERIOD_IDENTITY_MISSING` or `MIXED_PERIOD_IDENTITY_GOVERNANCE` | Source documents, chunks, and verified period-identity records (`validate_fact_duration_record`, `:539`) |
| `REPORTED_IDENTITY_CONFLICT` | `INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD`: equal values, but the start, end, kind or unit differ | The same verified records |
| `UNSUITABLE_BASIS` | Only for a `CONSISTENT` group: `annual_base_policy` (`:1123`) refuses `ELAPSED_370` | The verified record's length class |

**Those records come only from `metric_observations_from_xbrl_facts`.** The function itself makes no network calls, but it requires a supplied `filing_accepted_at` mapping: each accession mapped to "a real, verified filing-acceptance instant". Meeting that would need header acquisition. Feeding it conservative bounds instead would be an adaptation outside its contract. **Neither is authorized** (D4).

**Kept regardless:** each row's source unit, raw numeric text and accession. A 370-day base counts for selection. Because selection comes from §3.3 and never from a producer, a dropped observation cannot move E.

### 3.6 Metadata

- **The algorithm:** protocol §6.1 applies as accepted, except for the step-1 cap (§5.1).
  - The recent block is an unconditional input.
  - Descriptors are ordered as specified.
  - An unusable name is reported by its position, never invented.
  - The 6-page step-2 cap applies.
- **What is preserved:**
  - every failure reason (`UNAVAILABLE`, `UNPARSEABLE`, `DESCRIPTOR_UNUSABLE`, `CAP`, `LIMIT`, `REUSE_REFUSED`, `STOPPED`);
  - every competing primary-document binding;
  - every disagreeing listing, as `CONFLICT`.
- **Other timestamp fields** in the metadata are recorded but not used as bounds.
- **What is reported separately:**
  - **Notion (a),** for the window actually formed, or `NOT_ASSESSED_PREREQUISITE: NO_WINDOW` (§3.4).
  - **The U_s list,** only for an established E. It lists the filings that the planned document retrieval would cover; nothing is retrieved in this slice.
  - **K(E, T):** always `GAP: K_COVERAGE_UNESTABLISHED`. **No share-candidate coverage is established.**

## 4. Storage, logs and the report (D8)

- **Raw files:** under `data/comparison_metadata_snapshot/raw/<run_id>/` (git-ignored). Files are named `<sha256-prefix>_<name>` and never overwritten. A body is written under a temporary name and promoted only when complete; an interrupted partial body is kept under `partial/`, hash-recorded and never used.
- **Committed run artifacts,** under `diagnostics/comparison_metadata_snapshot/` (none exists until collection is authorized):
  - `preregistration.json`;
  - `manifest.json`: every item, with URL, status, bytes, sha256, origin (fresh, or reused with its source manifest entry), and retrieval time labelled as retrieval time only;
  - `ledger.jsonl`: append-only; session start and stop, the start and end of every attempt, including retries, interruptions, `CAP`, `LIMIT` and `STOPPED`;
  - `facts.jsonl`: every retained revenue row, with its primary class and every reason (§3.3);
  - `report.md`.

  The preparation harness, fixtures and checks share that directory, under names distinct from these. No canonical store, production record or schema is created.
- **The per-case report,** in census order:
  - the census E (disclosure only) beside the final selection:
    - `E_SELECTED`, labelled `CONFIRMED` or `LATE_RESOLUTION`, and `FILED_ONLY` where applicable;
    - or `GAP: SELECTION_UNRESOLVED`, with its provisional candidate and every reason;
    - or `GAP: NO_VISIBLE_ANNUAL_REVENUE`;
  - both passes' results, and W or its absence;
  - the status of each revenue concept, with its origin and vintage;
  - each primary class's count, with every blocker named;
  - the validation outcomes: `NOT_ASSESSED`, with their reasons, and "not validated";
  - notion (a), with its window (or `NO_WINDOW`), every reason and page, and the pages left at `CAP` or `LIMIT`;
  - the number of U_s filings listed, or why none were;
  - K(E, T): unestablished;
  - the unfinished work, the limit or stop that left it unfinished, and the carried-forward totals, including any that are unknown.

  It makes **no** issuer-eligibility judgment, classification, comparison result, `PASS`/`FAIL` or absence claim.

## 5. Budgets, reuse and restart (D5, D6)

These configure a possible later collection authorization (D10). **They authorize no request now.**

### 5.1 Distinct-item caps

These bound the plan: which items may be attempted at all.

| Item, per case | Cap | Compared with the protocol |
|---|---|---|
| Submissions recent block | 1 | Same |
| **Step-1 archive pages** | **≤ 20 distinct pages** | Protocol §6.1 step 1 has **no cap**. One census case had 42 pages in the s0b3 window (2021 to T) |
| Revenue concepts | 2 | Same |
| Step-2 pages | ≤ 6 | Same (protocol cap) |
| Acceptance headers | **0** | Not authorized (D4) |

**The step-1 cap.** Step-1 pages are attempted in protocol order: valid ranges overlapping [T − 730 days, T], then unknown ranges. The first 20 are attempted; every later page in that order is recorded `CAP` by name.
- Because unknown-range pages come last, the cap can leave them unattempted, although the protocol requires them in step 1.
- A capped page that is in Q(W) is eligible in step 2, within its own cap of 6, in protocol order.
- A capped page still unattempted when step 2 ends makes notion (a) `INCOMPLETE (CAP)`, where the uncapped protocol might not have. The report names it.

### 5.2 Request limits and thresholds

These bound the load: every attempt counts, retries included.

| Distinct items in the capped plan | Per-case request limit | Aggregate request limit | Worst case with every retry |
|---|---|---|---|
| 29 per case; 377 in total | 35 | 400 | 87 per case |

- The protocol's §6.2 proposal for SEC was ≤ 45 per case and ≤ 500 in total; this configuration stays within it.
- **"Every distinct item" means the capped plan only.** The limits cover one attempt at each item of the capped plan, not the pages beyond the caps, and not every retry.
- **A request limit reached** records the remaining items as `LIMIT`. A distinct cap reached records them as `CAP`. The two are never merged, and neither is an exclusion.
- **Order matters:** retries in M1a consume the same per-case limit as M2's concepts. A case whose pages exhausted its limit has its concepts `LIMIT`, so its selection is unresolved.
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

### 5.3 Acceptance headers

None. D4 selects VR-0, and D3 selects A1. No header acquisition is authorized.

### 5.4 Reuse: R1 (D5)

**What is reused:** the s0b3 vintage. For each case, that is the submissions record, the archive pages and both revenue concept responses, from `diagnostics/s0b3_restatement_incidence/fetch_manifest.json`.
- A page that the reused record names, but that the s0b3 set lacks, would be fetched fresh and labelled as a different vintage.
- The Q2 records are not used.

**What is frozen** (in the preregistration, a pre-D10 artifact):
- the sha256 of the originating manifest file;
- each reused item's exact manifest entry: URL, kind, HTTP status, `retrieved_at`, note, sha256, local path and bytes.

**Verification at every start:**
1. **The manifest's hash** must equal the frozen hash. Otherwise every reused item is `REUSE_REFUSED: MANIFEST_HASH_MISMATCH`.
2. **The entry:** exactly one manifest entry must equal the frozen entry in every field. An absent, duplicated or differing entry is `REUSE_REFUSED: ENTRY_MISMATCH`.
3. **The body:**
   - **An entry recording a body** (a non-null sha256 or local path) needs both. The file must exist, and its sha256 must match. Otherwise the item is `REUSE_REFUSED`: `BODY_RECORD_INCOMPLETE`, `MISSING_FILE` or `HASH_MISMATCH`.
   - **An entry recording no body** (null sha256 and null local path) is accepted without any body file, provided its status is not 200. A recorded companyconcept 404 is therefore reused as `NO_SUCH_CONCEPT`, and a recorded 404 of another kind as `UNAVAILABLE`.
   - **An HTTP 200 entry with no recorded body** is `REUSE_REFUSED: BODY_RECORD_INCOMPLETE`.
4. **A reused body that verifies but does not parse** is `UNPARSEABLE`, exactly as a fresh one.

**No substitution.** A refused reused item is **never replaced by a fresh response** within the authorization. Its dependent steps are `NOT_ASSESSED_PREREQUISITE`. Fetching it fresh needs a new authorization, and both would then be recorded.

### 5.5 Carry-forward, interruption and restart: fail closed

**What the ledger records, in this order:**
- a `session_start` entry, with its run id and authorization id;
- for each attempt, an `attempt_start` entry, written and flushed **before** the request is sent;
- an `attempt_end` entry with outcome, bytes and sha256, written after the body is stored;
- a `session_stop` entry, written only on a clean stop with no attempt in flight.

**Known totals always carry forward** and never reset. At every start, they are recomputed from the ledger:
- attempts per item, and requests per case and in total, counted from `attempt_start` entries, so an interrupted attempt counts;
- distinct pages attempted per step;
- the final state of each item;
- fresh bytes from `attempt_end` entries;
- elapsed time from each session's start and stop.

**What is unknown, and is never approximated:**
- **Bytes** of an attempt with no `attempt_end` are `UNKNOWN`, and so is any total that includes them. An unknown total is not treated as a lower bound for authorizing another request.
- **Elapsed time** of a session with no `session_stop` is `UNKNOWN`, and so is the cumulative total. No rule such as "last entry plus 30 seconds" is used, because none has been shown to bound it.

**Fail closed.** If any total that a limit or threshold checks is `UNKNOWN`, **no new request is made under the existing authorization.**
- The run records `STOPPED: ACCOUNTING_UNKNOWN`, naming each unknown, and leaves every remaining item `STOPPED`.
- The uncertainty is preserved in the report.
- Resumption needs an explicit accounting and budget disposition by the owner, recorded in the ledger. The harness does not implement any disposition; it only refuses.

**After a clean stop** (every total known), a resumed run under the same authorization may continue:
- an item with attempts left receives only its **remaining** attempts (3 minus those already started), after the next backoff interval;
- an item with a final state (`PARSED`, `NO_SUCH_CONCEPT`, `UNAVAILABLE`, `UNPARSEABLE`, `REUSE_REFUSED`), or with 3 started attempts, is never re-attempted;
- caps, limits and thresholds apply to the carried totals, so work stopped by one stays stopped until a new authorization names new limits.

**Never overwritten:** any raw file. **Every limit, stop and failure reason is preserved,** and none is collapsed into another.

## 6. Acceptance checks required before collection

They run offline, with the network blocked and synthetic inputs only. The preparation harness that implements them, and its recorded output, are added under `diagnostics/comparison_metadata_snapshot/` after this revision.

1. **Pins:** the harness records the sha256 of every helper source it imports; the pinned concept list equals the engine's.
2. **Availability:** filing dates of 2026-09-29 and 2026-09-30 give visible and unresolved. A later date is never labelled published after T. Conflicts stay conflicts.
3. **Row classes:**
   - a missing or unparseable duration is `DURATION_UNKNOWN` and blocks;
   - a known non-annual duration never blocks, even with a refused value, a missing accession or a conflict, and keeps every reason;
   - a refused annual value blocks.
4. **Selection boundaries:**
   - a newer row of unresolved availability blocks an older date;
   - a failed second concept prevents selection;
   - two recorded 404s give `NO_VISIBLE_ANNUAL_REVENUE`;
   - a blocker at C does not prevent E = C;
   - a 370-day period counts for selection.
5. **Two passes:**
   - a late conflict at E, with and without another supporting accession;
   - a late resolution moving E later;
   - an E older than the step-1 window;
   - absent W, with no step-2 request, no Q(W) and no completeness claim;
   - `NO_VISIBLE_ANNUAL_REVENUE` preserved through the final pass.
6. **Metadata and caps:**
   - the step-1 cap names its `CAP` pages;
   - step 2 retrieves capped pages in Q(W), up to 6;
   - notion (a) keeps `CAP`.
7. **Retries and responses:** retries only after 429, 5xx, timeouts and connection failures, with backoff 2 s and 4 s and at most 3 attempts. A malformed 200 is not retried. Pacing is checked.
8. **Limits:** per-case and aggregate request limits, and byte and elapsed thresholds; `LIMIT` is distinct from `CAP`.
9. **Restart:**
   - an interrupted attempt counts;
   - unknown bytes or elapsed time stop new requests;
   - after a clean stop, an item with one failed attempt receives exactly two more;
   - exhausted and final items are never re-attempted;
   - totals and caps never reset.
10. **Reuse:**
    - manifest-only reuse of two recorded 404s with no body files;
    - a verified body consumes no request;
    - a hash mismatch, a missing file, a differing entry and a changed manifest are each refused;
    - none is replaced by a fresh response.
11. **Negative controls:** a selector that drops a newer blocker, and an accounting that resets totals, are each caught by the checks.
12. **Report:** it never states eligibility, classification, `PASS`/`FAIL` or absence, and always shows K(E, T) as unestablished and the snapshot as not validated.
13. **No network and no writes** outside the diagnostic directory.

## 7. What the slice cannot establish

- any condition status, operational `PASS` or `FAIL`;
- comparison eligibility;
- the classification of any issuer;
- a validated snapshot: under VR-0 no refusal is assessed, and `NET_DEBT` at E is not assessed;
- publication after T for any row, since no earliest bound is approved;
- share-candidate coverage;
- calendar or price facts;
- the API's historical state at T, for fresh and reused responses alike;
- completeness beyond the retrieved submissions pages, and the window actually formed.

## 8. Owner decisions

| Decision | State |
|---|---|
| D1 preregistered slice, phase-P deferrals | **Approved,** bounded (§9) |
| D2 V-a | **Approved** |
| D3 A1, upper bound only; `FILED_ONLY` may support selection; L(D) not adopted | **Approved** |
| D4 VR-0 | **Approved** |
| D5 R1 | **Approved** |
| D6 caps, limits, thresholds, pacing and retries | **Approved as configuration only;** no request authorized |
| D8 storage and reporting | **Approved** |
| D9 offline preparation | **Approved,** synthetic only |
| D7 SEC User-Agent contact | **Pending** |
| D10 collection | **Pending** |

## 9. Decision record (owner, 2026-10-31 UTC)

Recorded against reviewed head `3a4063e22d278d185eae79e00ab90a5107debda2`. **The authorization covers synthetic preparation only.** It does not authorize collection, or analysis of real issuer facts, including reused responses.

- **D1:** approve the separately preregistered slice and its stated phase-P deferrals, limited to the corrected design. Full phase P remains incomplete.
- **D2:** V-a.
- **D3:** A1, using the existing filing-date upper bound U(D).
  - A `FILED_ONLY` row may support the study's selection, explicitly labelled and subject to the stated coverage limitations.
  - **L(D) is not adopted.** Choosing a wide interval does not establish an earliest publication time. Under this configuration, U(D) ≤ T supports visibility, and U(D) > T does not establish publication after T: such availability stays unresolved. Conflicting dates remain conflicts.
- **D4:** VR-0. All four revenue-validation checks remain `NOT_ASSESSED: CAPABILITY_ABSENT`. No acceptance-header acquisition or engine-ingestion adaptation is authorized.
- **D5:** R1, frozen s0b3 reuse as proposed, with no substitution after a reuse failure.
- **D6:** approve this configuration:
  - 20 step-1 pages, 6 step-2 pages, two revenue concepts and no headers;
  - 35 requests per case and 400 in aggregate;
  - 15 MB per case, 200 MB in aggregate, and two hours of cumulative elapsed time;
  - the stated pacing and retry limits.

  These configure a possible later collection authorization. They do not authorize requests now.
- **D8:** the proposed research-only storage and reporting.
- **D9:** offline preparation, after these decisions and corrections are recorded.
- **D7 and D10 remain pending.** No credential, contact, collection or real-data analysis is authorized.

**Required corrections, made in Revision 3:**
1. **Consistent row classification** that retains every defect (§3.3).
2. **The final-selection cases:** `NO_VISIBLE_ANNUAL_REVENUE`, late conflicts with and without another supporting accession, and absent W (§3.4).
3. **Fail-closed restart accounting** (§5.5).
4. **Reuse of recorded 404s** (§5.4).

### 9.1 Harness dispositions (owner, 2026-11-01 UTC)

Recorded against harness revision 2 (`e13a2b3`). They are **bounded conventions for the offline harness**, with three limits:
- the recorded revision-2 checks are accepted as demonstrations on their tested inputs, not as general workflow correctness or readiness for collection;
- nothing here certifies real response shapes, SEC accession validity, historical coverage or durable storage;
- D7 and D10 remain pending.

- **Fixed allocation between steps (R2-1), accepted.** A page allocated to step 1 is never reassigned to step 2 to evade a limit. **This is a fixed allocation rule, not the literal meaning of "not yet attempted"** in protocol §6.1. Step-2 candidates are the Q(W) pages outside the step-1 plan.
- **R2-2 to R2-6 and R2-8 to R2-10, accepted** as the documented conventions for this bounded harness:
  - R2-2: the supported CIK representations;
  - R2-3: archive pages bound through an identity-checked record;
  - R2-4: the usable-accession convention;
  - R2-5: a malformed listing date neither confirms nor contradicts;
  - R2-6: unidentifiable listings affect U_s determination only;
  - R2-8: the frozen plan;
  - R2-9: re-parsing prior-session bodies;
  - R2-10: waiting counts toward elapsed time.
- **R2-7 (U_s membership by listing agreement), accepted only with an availability correction.** Agreement among listings must not turn an unresolved predicate into a determined result. A listing whose filing-date upper bound U(D) exceeds T leaves U_s membership **unresolved**, with its availability reason, because no earliest-publication bound is approved. Only a definitively failed form or filing-date test establishes non-membership. Metadata enumeration may still be complete while U_s determination is incomplete.
- **`FILED_ONLY` support with an unusable submissions record, permitted for this slice**, provided that:
  - the concept response independently passes its identity checks (CIK and tag);
  - every other selection requirement holds.

  The report must show the unusable metadata and the missing listing cross-check explicitly. Such a selection establishes **only the slice's bounded selection**: it establishes neither metadata completeness nor a validated snapshot.
- **Request spacing across clean restarts.** The latest previous dispatch time is carried across sessions under the same authorization. The approved spacing applies across different URLs as well as retries, and limits are rechecked after any resulting wait. This is synthetic clock testing in the harness, not authorization of a real transport.
