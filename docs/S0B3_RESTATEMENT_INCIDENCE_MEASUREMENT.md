# S0b-3 Restatement-Incidence Measurement — Preregistration and Results

**Status:** read-only diagnostic. §1–§10 are the preregistration, committed and pushed **before any filing evidence was fetched**. Results are appended in §11 after execution. §12's conclusions are corrected by §13, and the owner's Q1 resolution is recorded in §14. Nothing here changes production code, a persisted schema, trusted observations, valuation behaviour or a frozen evaluation artifact.

**Authorization.** On 2026-10-10 the owner authorized the read-only incidence measurement described in `docs/S0_DECISION_REQUEST.md` §1.3, as a diagnostic only. Q1 stays pending: this does not adopt Option D, authorize Option C, or change either temporal resolver. #18 and #20 stay draft, TTM valuation stays disabled, and S0c, S0d and S1–S8 stay gated.

**Question.** In a bounded DEVELOPMENT sample, how often does one reported quantity carry different values across filings? Here "one quantity" means the same filer, concept, unit and exact period. For each difference, what is its observable provenance, and does it reach the engine's latest annual snapshot or the comparative balance-sheet inputs used for `NET_DEBT`? Different values are *potential conflicts*; none is treated as a confirmed restatement.

## 1. Sample

- **Universe.** This is the approved DEVELOPMENT-exposed issuer set frozen in CORPUS-V2-PREREGISTRATION-003 `EXCLUDED_COMPANY_IDS` (`src/investment_engine/evaluation/corpus_v2/preregistration_003.py`; reused unchanged by -004 in PR #12). It contains:
  - the 10 Corpus V1 companies;
  - AAPL and MRK;
  - SMG, a DEVELOPMENT case company outside the DJIA-30.

  Case aliases map to issuers: DOW-PRICING-BRIDGE→DOW, HON-BRIDGE→HON, MCD-BRIDGE→MCD, MERCK→MRK.
- **Rule.** A census of all 13 distinct issuers, with no subsampling. It was fixed before any filing evidence was seen. No issuer is added, dropped or replaced afterwards, whatever its data shows.
- **Issuers.** CIKs come from the repository's frozen local copy of SEC `company_tickers.json` (sha256 `357320d31017d07c21dbbe75c163b7da5d9026c1c307f41352a0b092093e86af`); only identifier rows were read.

| Ticker | CIK | Ticker | CIK | Ticker | CIK |
|---|---|---|---|---|---|
| AAPL | 320193 | HON | 773840 | SMG | 825542 |
| AMGN | 318154 | JNJ | 200406 | TRV | 86312 |
| DOW | 1751788 | JPM | 19617 | UNH | 731766 |
| HD | 354950 | MCD | 63908 | WMT | 104169 |
| | | MRK | 310158 | | |

- **Partition verification** (performed at preregistration, from identifiers only). The frozen draw `selection_draw_003()` gives:
  - VALIDATION: AXP, BA, CSCO, DIS, GS, IBM, MMM, MSFT, PG, V;
  - reserve: CAT, CRM, CVX, INTC, KO, NKE, VZ, WBA.

  Three checks all pass:
  - no sample ticker is in either list;
  - no sample CIK equals a VALIDATION CIK;
  - no ticker listed on a sample CIK is a VALIDATION or reserve ticker.

  No VALIDATION or reserve filing, price or outcome is fetched or read.

## 2. Sources, retrieval and point-in-time semantics

| Read | Source | Point-in-time semantics |
|---|---|---|
| Concept facts | `https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/{concept}.json`, using production's URL pattern and `SEC_USER_AGENT` | Retrieved at time R; used only through RESEARCH_AS_OF(T), defined below |
| Filing metadata | `https://data.sec.gov/submissions/CIK{cik:010d}.json`, plus each listed older page overlapping [2021-01-01, T]. Per accession: form, filingDate, reportDate, acceptanceDateTime | Same |
| Engine replication | Production in-memory repositories, queried with `research_as_of` | RESEARCH_AS_OF(T_k) |
| Partition records, ticker map | Frozen repository records | Not point-in-time evidence; identity recorded by commit and sha256 |

No other source is used: no filing documents, XBRL instances, exhibits, prices or outcomes. OPERATIONAL_REPLAY_AS_OF is used nowhere, because no read depends on when this engine recorded anything.

- **Conservative availability bound.** Each accession is treated as public at 23:59:59, UTC−05:00, on its EDGAR filing date. When the submissions `filingDate` and the fact's `filed` differ, the later one is used. This bound is at or after the acceptance instant under every plausible reading of SEC's acceptance stamp: fixed EST (`docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md` §9), EDT or UTC. EDGAR disseminates a filing no later than its filing date. An accession with no filing date is *availability unknown*: it is excluded and counted.
- **Visibility.** A fact instance is visible at T if and only if its accession's bound is at or before T.
- **Retrieval policy.**
  - Requests are sequential, at most 5 per second, with a 30 s timeout.
  - Network errors, HTTP 429 and 5xx get up to 3 attempts (2 s, then 4 s backoff).
  - HTTP 404 on a concept means the filer did not report it.
  - Any other failure is FETCH_FAILED: recorded and excluded from denominators.
- **Limitation.** Facts SEC removed or changed between T and R cannot be observed.

## 3. Window and cutoff

- **Cutoff:** T = 2026-10-01T00:00:00Z.
- **In-scope groups:** period end in [2021-01-01, 2025-12-31]. Every report of such a period is a filing within [2021-01-01, T], which is the filing window. Counts are also given by period-end year, because later periods have had less time to be re-reported (right-censoring).
- **Snapshot grid:** T_k = 00:00:00Z on the first day after each calendar quarter-end, from 2022-04-01 to 2026-10-01. That is 19 dates; the last is T.

## 4. Concepts

These are exactly production's lists at `master` `94e5839` (`point_in_time/market_data.py`):
- **Revenue:** us-gaap `Revenues` and `RevenueFromContractWithCustomerExcludingAssessedTax`.
- **Diluted shares:** `WeightedAverageNumberOfDilutedSharesOutstanding`. Basic and cover-page share concepts are not measured, and are never merged with diluted shares.
- **Debt components:** `LongTermDebtNoncurrent`, `LongTermDebt`, `DebtCurrent`, `ShortTermBorrowings`, `LongTermDebtCurrent`, `DebtLongtermAndShorttermCombinedAmount`.
- **Cash (the `NET_DEBT` cash inputs):** `CashAndCashEquivalentsAtCarryingValue` and `CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations`.

Units are taken as reported, and each unit is kept separate.

## 5. Groups

- **Group:** (CIK, concept, unit, start, end), with no start for instants. Period identity is exact: two durations with the same end but different starts are different groups.
- **Period class.** Durations are classified by production's `_classify_duration_kind`:
  - QUARTER: 89–92 days;
  - YTD_HALF: 180–183 days;
  - YTD_THREE_QUARTER: 271–275 days;
  - ANNUAL: 364–366 days;
  - OTHER: everything else, such as 53-week years, 14-week quarters and stubs.

  Instants are INSTANT. Classes are reported separately and never merged. A revenue or share instant, or a debt or cash duration, is counted as the wrong kind for its family and reported, not grouped with the rest.
- **Fact instance:** one API entry (accession, value, form, filed, fy, fp, frame). `fy`, `fp` and `frame` are recorded but never used. Exact duplicate entries are collapsed and counted.

## 6. Counts and denominators

For each family (revenue, diluted shares, debt, cash) and period class, by issuer and by period-end year, counting in-scope groups visible at T:
- **G_all:** groups with at least one visible instance;
- **G_multi:** groups reported by at least two distinct accessions;
- **G_conflict:** groups with at least two distinct values (exact inequality). These are the potential conflicts.
- **G_substantive:** conflict groups with at least one difference not classed as rounding/precision uncertainty.

Every ratio is shown with its denominators (G_conflict / G_multi and G_conflict / G_all). One accession reporting two values for one group is also counted separately, as SAME_FILING_INCONSISTENT.

## 7. Classification of each difference

Order a group's visible instances by availability bound. A *difference event* is an instance whose value was not reported at any earlier bound. If the earliest bound already carries two or more values, that counts as one event. The ordering is descriptive only: it never selects a value and never implies supersession.

Each event gets the first class that matches:
1. **ROUNDING_PRECISION_UNCERTAINTY.** Its value v and some other value w — reported at an earlier bound, or by the same accession — satisfy |v − w| ≤ (u(v) + u(w)) / 2. Here u(x) is the largest 10^k (k = 0…6) that divides x exactly; u(0) = 1, and non-integers compare exactly. The API carries no `decimals`, so this is apparent precision: an uncertainty, not a finding.
2. **UNRESOLVED (SAME_FILING_INCONSISTENT).** Its own accession reports another value for the group.
3. **UNRESOLVED (SIMULTANEOUS).** The earliest bound carries two or more values from different accessions.
4. **NON_PERIODIC_SOURCE.** Its form, or every earlier instance's form, is outside U8's initial families {10-K, 10-K/A, 10-Q, 10-Q/A}, for example 8-K, S-4 or 10-KT. The actual forms are listed.
5. **AMENDMENT.** Its form is 10-K/A or 10-Q/A.
6. **LATER_COMPARATIVE.** Its form is 10-K or 10-Q, and the group's period end precedes that filing's `reportDate`, so it is a prior-period column.
7. **UNRESOLVED, with a reason.** For example REPORT_DATE_UNKNOWN; CURRENT_PERIOD_REPORTED_AGAIN; or FORM_MISMATCH between the fact and the submissions record.

Each group is reported under every class it contains, and as single-class or mixed.

## 8. U8 requirements, assessed per conflict group

Each requirement is recorded separately, using only this measurement's sources, and nothing unknown is resolved:

| U8 requirement | What can be assessed here |
|---|---|
| Same issuer and legal entity | Same filer CIK only. Legal entity is UNKNOWN: no per-fact entity identity. |
| Normalized concept | Same element name. Definition stability across taxonomy years is NOT CHECKED. |
| Period | ESTABLISHED: exact start and end. |
| Unit | Same unit key. Precision is UNKNOWN: no `decimals`. |
| Reporting dimensions | Non-dimensional by the API's documented scope; not verified per fact. |
| Accounting basis | UNKNOWN. |
| Source claim identity | UNKNOWN. `fy`/`fp` identify a report, not a claim, and are not used. |
| Defensible evidence of amendment, restatement or comparative revision | NOT ESTABLISHED. Only the observable signal is recorded: an /A form, or a later comparative position. Neither names the amended filing or shows a restatement. |

Supersession is never inferred from filing order, CIK, fiscal-focus fields or amendment form.

## 9. Snapshot impact

- **Engine replication** (each issuer, each T_k):
  - **Ingestion.** All fetched facts from accessions visible at T are ingested, unchanged, by production's `metric_observations_from_xbrl_facts`, into fresh in-memory production repositories. `filing_accepted_at` is set to the availability bound.
  - **Snapshot rule.** The engine's own functions then reproduce `ReverseDCFEngine`'s S0b-2 snapshot rule at T_k, using the default metric ids:
    - anchor: the later of the latest annual `REVENUE` and `DILUTED_SHARES_OUTSTANDING` period-ends;
    - revenue and diluted shares at their own latest period;
    - `NET_DEBT` (FACT or DERIVED) at the anchor.
  - **Status.** Each input is recorded as resolved, VALUE_CONFLICT, MISSING or INCOHERENT_SNAPSHOT.
  - **Attribution.** A VALUE_CONFLICT is attributed as CROSS_FILING (candidates from different accessions disagree), CROSS_CONCEPT (different revenue concepts disagree within one accession), or both. A `NET_DEBT` conflict lists the components that differ between accessions.
  - **Fidelity check.** `ReverseDCFEngine.evaluate` runs on the same repositories with a fixed price override. Only its `gap_status` and blocking input are recorded, never an implied value.
  - Nothing is persisted.
- **Raw groups at T.** For each issuer's anchor E at T: the in-scope groups at E (annual revenue per concept, annual diluted shares, and debt and cash instants), with their conflict status and classes. Debt and cash instant groups at E that are reported by a 10-Q whose `reportDate` is after E are the comparative balance-sheet inputs used for `NET_DEBT`.
- **Cross-concept conflicts** have a different cause from cross-filing differences. They are reported separately and are not counted as potential restatements.

## 10. Missing evidence, ambiguity, reproducibility and deviations

- **Missing evidence.** Each of these is counted and listed by issuer and concept:
  - not reported (404 or no facts);
  - FETCH_FAILED;
  - malformed entries;
  - wrong-kind facts;
  - availability unknown;
  - report date unknown.

  Nothing is imputed. A missing tag is never read as zero or as agreement.
- **Ambiguity.** Ambiguous cases stay UNRESOLVED with a reason code; none is forced into a class. Every UNRESOLVED event is listed. Examples per class: all events if there are 10 or fewer, otherwise the first 10 by (ticker, concept, period end, accession).
- **Reproducibility:**
  - a committed retrieval manifest: URL, retrieval time, HTTP status, bytes and SHA-256 of each raw response;
  - raw responses kept locally under the git-ignored `data/`. They are public SEC data and are not committed.
  - a committed canonical extract of every in-scope visible fact instance, with its SHA-256. If it exceeds 5 MB, only the hash and the conflict rows are committed.
  - the diagnostic script, committed under `diagnostics/s0b3_restatement_incidence/` before it is run on real data, with its SHA-256;
  - the code commit and the Python version.
- **Preregistered sensitivities** (the only two):
  - accessions whose production acceptance stamp (−05:00) and the conservative bound fall on different sides of T or a T_k;
  - counts with and without ROUNDING events.
- **Deviations.** Any deviation from this text found during execution is reported as a numbered deviation with its reason. Preregistered figures are never silently recomputed under other rules.
- **Scope of conclusions.** Conclusions are confined to these 13 issuers and this window.

## 11. Results (appended after execution, 2026-10-10)

### 11.1 Execution record

- **Commits.** The preregistration is `56e1d07`, pushed before any filing evidence was fetched. The script was committed before execution as `99c4c04` (sha256 `66bec5b7…7efcfcb4`). The executed script, after the deviations in §11.2, has sha256 `64290124e4e5ab70d6dbfe3547150ac1b695550fd7460164ee4f434b9a952599` and is committed with these results. Production code is `master` `94e5839`, unchanged. Python is 3.14.5.
- **Retrieval.** R ran from 2026-10-11T01:43:28Z to 01:45:11Z, using `SEC_USER_AGENT`. It made 201 requests:
  - 95 concept responses;
  - 48 concepts not reported (HTTP 404);
  - 13 submissions files and 45 older pages;
  - no fetch failures.

  Raw responses stay local and git-ignored, under `data/s0b3_restatement_incidence/raw/20261011T014328Z/` (23 MB). Every file's SHA-256 is in `diagnostics/s0b3_restatement_incidence/fetch_manifest.json` and is re-verified before analysis.
- **Outputs.** `results.json` (sha256 `60c54c63310214caae72beca2c8c0d9b044917c7dcad96db894326299285f5a3`) and the canonical extract `in_scope_facts.csv` (3,231 rows, 608,682 bytes, sha256 `394678c567626c86340c2b3dac93dd5de732dd965f131e5481a49b08af28b322`). A rerun reproduced both byte for byte.

### 11.2 Deviations

1. **The proxy for sensitivity (i) was corrected after execution.**
   - **Error:** the script read the submissions API's `acceptanceDateTime` digits at −05:00, assuming they equal the filing header's Eastern digits.
   - **What the data show:** the API value is a true UTC instant. For example, WMT `0000104169-26-000154` has filing date 2026-08-28 and acceptance `2026-08-29T00:11:28Z`; read as Eastern digits, it would fall after its own filing date.
   - **Correction:** production's stamp is now taken as the API instant (for a fixed-EST header) or the instant plus 1 hour (for a header that follows daylight-saving time).
   - **Result:** no preregistered figure depends on this. No measured accession's latest plausible production stamp falls after its availability bound, and none straddles T or any T_k.
   - **Wider check:** across all 129,458 submissions records, 672 acceptance instants fall after the end of their filing date. They are Form 4s, SEC no-action letters, Form 3s and similar; none carries a measured fact.
2. **Post-hoc supplementary output** (explanatory only), added after execution:
   - production's own `NET_DEBT` skip reasons at each anchor at T;
   - the annual-like spans of issuers without an anchor;
   - on the grid, anchor-period groups whose values differ at T_k.

   It is labelled post hoc in `results.json`, and no preregistered figure changed.
3. **An addition decided before execution but absent from §9's text.** WMT's anchor at T (2026-01-31) lies outside the in-scope period-end window, so §9's raw-group view is empty for it by definition. Its groups at the anchor are reported separately (`out_of_window_anchor_groups_at_cutoff`); this code was in the script committed before execution.

**Implementation readings**, none of which arose:
- a fact form that disagrees with the submissions form is treated as unknown (rule 7, FORM_MISMATCH) before rules 4–6 are tried;
- a first-step event spanning different accessions is SIMULTANEOUS even when within rounding, which is the literal reading of rule 1;
- the fidelity check records NOT_BLOCKED rather than a solver status.

### 11.3 Coverage and missing evidence

- **Issuers and families.** All 13 issuers were retrieved. In-scope groups exist for 13 issuers in revenue, diluted shares and debt, and for 11 in cash (TRV reports no unrestricted cash concept; JPM reports none in the window).
- **Concepts.** In-scope issuers per concept: `Revenues` 8; `RevenueFromContract…` 7; diluted shares 13; `LongTermDebtNoncurrent` 8; `LongTermDebt` 9; `DebtCurrent` 5; `ShortTermBorrowings` 7; `LongTermDebtCurrent` 8; the combined total 5; cash 11; cash including discontinued operations 0.
- **Nothing failed or was imputed:**
  - no fetch failures, malformed entries, wrong-kind facts, exact duplicates or form mismatches;
  - no accession has unknown availability;
  - every accession's filing dates agree across the two sources;
  - every in-scope visible instance has a report date.

  360 of the 870 fact-bearing accessions were filed between 2009 and 2020 (latest 2020-11-02), outside the fetched submissions pages; none carries an in-scope fact.
- **Instances.** 11,626 fact instances were retrieved. All were public by T, and 3,231 are in scope.

### 11.4 Counts and denominators (in-scope groups visible at T)

| Family | G_all | G_multi | G_conflict | G_substantive | Conflict / multi |
|---|---|---|---|---|---|
| Revenue | 404 | 358 | 31 | 24 | 8.7% |
| Diluted shares | 392 | 355 | 16 | 16 | 4.5% |
| Debt | 578 | 237 | 13 | 10 | 5.5% |
| Cash | 222 | 100 | 7 | 6 | 7.0% |
| **All** | **1,596** | **1,050** | **67** | **56** | **6.4%** (substantive 5.3%) |

Measured against G_all instead, conflicts are 4.2% and substantive conflicts 3.5%.

| Family / class | G_all | G_multi | G_conflict | G_substantive |
|---|---|---|---|---|
| Revenue: quarter / YTD half / YTD three-quarter / annual / other | 190 / 63 / 63 / 55 / 33 | 170 / 60 / 52 / 46 / 30 | 17 / 3 / 2 / 4 / 5 | 14 / 2 / 1 / 2 / 5 |
| Diluted shares: same order | 188 / 62 / 63 / 50 / 29 | 175 / 61 / 52 / 41 / 26 | 6 / 3 / 2 / 4 / 1 | 6 / 3 / 2 / 4 / 1 |
| Debt: instant | 578 | 237 | 13 | 10 |
| Cash: instant | 222 | 100 | 7 | 6 |

- **By issuer** (substantive / G_multi):
  - HON 15/71;
  - JNJ 13/87;
  - SMG 9/118;
  - MCD 7/73, plus 11 rounding;
  - WMT 7/170;
  - AAPL 4/76;
  - MRK 1/78;
  - none for AMGN, DOW, HD, JPM, TRV or UNH.
- **By period-end year** (substantive / G_multi): 2021 2/223; 2022 8/231; 2023 21/234; 2024 10/227; 2025 15/135. The 2025 periods are right-censored.

### 11.5 Classification

There are 67 difference events, exactly one per conflict group, so every group is single-class.

| Class | Events | Detail |
|---|---|---|
| LATER_COMPARATIVE | 56 | 34 from a 10-Q, 22 from a 10-K. By family: revenue 24, diluted shares 16, debt 10, cash 6. |
| ROUNDING_PRECISION_UNCERTAINTY | 11 | All MCD: values reported to $0.1M in one filing and to $1M in a later one. |
| AMENDMENT | 0 | No 10-K/A or 10-Q/A carries an in-scope fact for these concepts. |
| NON_PERIODIC_SOURCE | 0 | One 8-K (HON `0000773840-24-000054`, filed 2024-04-25) carries 12 in-scope facts. Each equals the earlier periodic value, so none originates a difference. In one group (HON contract revenue, FY2023), a later 10-K recast differs from both, and that difference is classified LATER_COMPARATIVE. |
| UNRESOLVED | 0 | SAME_FILING_INCONSISTENT: 0. |

**Classified examples.** Values come from the committed extract. The last column interprets the value pattern; it is **not** established by this measurement's sources, which include no filing text.

| Issuer, concept, period | First value (form, filed) | Later value (form, report date) | Change | Pattern (interpretation, unverified) |
|---|---|---|---|---|
| HON contract revenue, FY2024 | 38,498M (10-K, 2025-02-14) | 34,717M (10-K, 2025-12-31) | −9.8% | Prior years recast in a later 10-K; consistent with a retrospective presentation change such as discontinued operations. HON's nine recast revenue periods (2023–2025) change by −9.1% to −10.5%. |
| JNJ contract revenue, Q1 2023 | 24,746M (10-Q, 2023-04-28) | 20,894M (10-K, 2023-12-31) | −15.6% | Same pattern; JNJ's nine recast revenue periods (2021–2023) change by −15.3% to −16.0%. |
| MRK `Revenues`, Q1 2021 | 12,080M (10-Q, 2021-05-05) | 10,627M (10-Q, 2022-03-31) | −12.0% | Same pattern. |
| WMT diluted shares, fiscal year to 2022-01-31 | 2,805M (10-K, 2022-03-18) | 8,415M (10-K, 2024-01-31) | exactly ×3 | A retroactive share-count adjustment, such as a 3-for-1 split. 7 WMT groups. |
| HON diluted shares, Q2 2025 | 640.9M (10-Q, 2025-07-24) | 320.5M (10-Q, 2026-06-30) | ≈×0.5 | A retroactive share-count adjustment. |
| MCD diluted shares, FY2021 | 751,800,000 (10-K, 2022-02-24) | 751.8 (10-K, 2023-12-31) | ×10⁻⁶ | A scale inconsistency in the later filing's tagging. 7 MCD groups. |
| JNJ cash, 2023-01-01 | 14,127M (10-K, 2023-02-16) | 12,889M (10-Q, 2023-10-01) | −8.8% | A balance-sheet comparative recast. |
| HON `LongTermDebt`, 2024-12-31 | 27,265M (10-K, 2025-02-14) | 26,826M (10-Q, 2025-03-31) | −1.6% | The later value equals the 10-K's combined long- and short-term total for the same date. This suggests one element name carrying two definitions. |
| AAPL `LongTermDebt`, 2024-09-28 | 96,662M (10-K, 2024-11-01) | 96,700M (10-Q, 2024-12-28) | +0.04% | Plausibly precision: the later value has $0.1B apparent precision, beyond the preregistered 10⁶ cap. |
| MCD `Revenues`, FY2023 | 25,493.7M (10-K, 2024-02-22) | 25,494M (10-K, 2024-12-31) | +0.001% | Classified ROUNDING. |

The full per-event list is in `results.json` (`examples`, `conflict_group_detail`). The four AAPL `LongTermDebt` events are post-hoc sensitive to the precision cap: under an uncapped apparent-precision rule they would be ROUNDING. The figures above use the preregistered rule.

**SEC `frame` (recorded, never used).** In 53 of the 67 conflict groups, SEC's frame tag sits on a later, differing value; 2 sit on the first value and 12 groups are untagged. SEC's frames convention is "last filed", so it would adopt, for example, MCD's 751.8 and WMT's split-adjusted counts.

### 11.6 U8 requirements (all 67 conflict groups)

| Requirement | Result |
|---|---|
| Same issuer and legal entity | Same filer CIK in all 67. Legal entity UNKNOWN in all 67. |
| Normalized concept | Same element name in all 67. Definition stability NOT CHECKED; the HON `LongTermDebt` example suggests it cannot be assumed. |
| Period | ESTABLISHED in all 67. |
| Unit | Same unit key in all 67. Precision UNKNOWN. |
| Reporting dimensions | Non-dimensional by the source's scope; not verified per fact. |
| Accounting basis | UNKNOWN in all 67. |
| Source claim identity | UNKNOWN in all 67. |
| Evidence of amendment, restatement or revision | NOT ESTABLISHED in all 67. The observable signals are 56 later-comparative positions and 0 amendment forms. |

U8 continuity is established for **0 of 67** groups, so under U8 every one stays a preserved conflict.

### 11.7 Snapshot impact

**At T (13 issuers).**
- **Anchors:**
  - 2025-12-31 for AMGN, DOW, HON, JPM, MCD, MRK, TRV and UNH;
  - 2025-09-30 for SMG;
  - 2026-01-31 for WMT;
  - none for AAPL, HD or JNJ.
- **Raw groups at the anchors.** Of the 47 in-scope groups at the 9 anchors inside the window, 2 carry differing values, and both are substantive LATER_COMPARATIVE:
  - HON `LongTermDebt` at 2025-12-31: 29,046M in the 10-K against 28,687M in the Q1 and Q2 2026 10-Qs;
  - SMG cash at 2025-09-30: 36.6M in the 10-K against 32.8M in three FY2026 10-Qs.

  These are the only 2 that differ among the 22 debt and cash anchor groups also reported in a later 10-Q's comparative balance sheet. WMT's 9 anchor groups, reported separately because they are outside the window, show none.
- **Engine.**
  - HON and UNH resolve every input (NOT_BLOCKED).
  - WMT is CONFLICTING_EVIDENCE on revenue. The conflict is cross-concept: `Revenues` and `RevenueFromContract…` differ within one filing.
  - The other 10 issuers are INSUFFICIENT_EVIDENCE.

  Neither anchor difference reaches the engine. HON's `NET_DEBT` at the anchor comes only from the 10-K's combined-total representation, because its 10-Qs report no complete representation. SMG has no complete representation in any filing.

**On the grid** (13 × 19 = 247 issuer-dates; fidelity 247/247).
- **Statuses:** NOT_BLOCKED 27 (UNH 12, MCD 8, HON 7); CONFLICTING_EVIDENCE 22; INSUFFICIENT_EVIDENCE 198.
- **Conflicts:**
  - 19 are WMT revenue, cross-concept, on every date.
  - 3 are UNH `NET_DEBT` at 2021-12-31, as of 2022-07-01, 2022-10-01 and 2023-01-01. These are cross-filing but not a same-concept difference. The FY2021 10-K reports only a combined total (44,632M); the 2022 10-Qs report current plus noncurrent debt (3,620M + 42,383M = 46,003M). No per-concept group differs, so the preregistered classes do not apply, and continuity of one claim would not remove this conflict.
- **No issuer-date is blocked by a same-concept cross-filing difference.**
- **Insufficiency, by first blocking input:**
  - **Revenue MISSING: 57.** AAPL, HD and JNJ have no annual anchor. Their 52-week years span 363 days and their 53-week years 370 days, outside production's 364–366-day annual window, a limitation already noted for TTM.
  - **`NET_DEBT` MISSING: 84** (DOW 15, HON 12, JPM 19, SMG 19, TRV 19). **`NET_DEBT` INCOHERENT_SNAPSHOT: 53** (AMGN 19, MCD 11, MRK 19, UNH 4). In each case there is no complete debt representation at the anchor. Production's own skip reasons at T:
    - AMGN, MCD, SMG and JPM lack a member;
    - MRK's combined total and its current-plus-noncurrent sum disagree within each filing (49,300M against 49,339M at 2025-12-31);
    - TRV reports no unrestricted cash;
    - DOW reports only `LongTermDebt` (latest 2024-12-31) and `ShortTermBorrowings` (latest 2023-12-31). That is never a complete representation, and there is no debt concept at all at most of its cash dates, including the anchor.
  - **Revenue INCOHERENT_SNAPSHOT: 4** (DOW).
- **Post-hoc latent view.** Of 190 issuer-dates with an anchor, 8 have a substantive difference in an anchor-period group: HON `LongTermDebt` on 5 and SMG cash on 3. None produced an engine conflict: HON was NOT_BLOCKED through the 10-K representation, and SMG was already INSUFFICIENT.

### 11.8 Limitations

- **Sample.** 13 large DEVELOPMENT-exposed issuers (12 DJIA-30 members and SMG), taken as a census rather than at random, with period ends in 2021–2025. They do not represent smaller filers or frequent restaters, and the absence of amendments here does not show that amendments are rare elsewhere.
- **Source.** Only non-dimensional companyconcept facts and submissions metadata were used. There are no `decimals`, no filing text, and no dei amendment or error-correction flags. As a result, error corrections cannot be told apart from presentation recasts, reclassifications, share adjustments or tagging errors, and the explanations in §11.5 are interpretations.
- **Concepts.** Only production's lists were measured. Filers' other tags, such as JPM's revenue lines or DOW's debt, are outside the measurement.
- **Right-censoring.** Periods ending in 2025 have had at most three later reports.
- **Engine-level power.** 198 of the 247 issuer-dates were already insufficient for unrelated reasons. How often recasts would block the snapshot once those causes are addressed is therefore only partly measured (see the post-hoc latent view).
- **Retrieval timing.** Retrieval reflects SEC's state at R. Facts SEC removed or altered between T and R cannot be seen.
- **Precision rule.** Apparent precision is capped at 10⁶, and the AAPL `LongTermDebt` events are sensitive to that cap.
- **Scope.** Conclusions are confined to these 13 issuers and this window.

## 12. What this means for Q1 (recommendation; the decision is the owner's)

*Corrected by §13 (2026-10-10). The text below is preserved as written.*

**Recommendation:** close S0b-3 under **Option D**, with conflicts preserved and no code. Leave Option C unbuilt. Q1 stays pending until the owner decides.

**Why, within the sampled evidence:**
- **The case Option C exists for did not occur.** That case is an amendment restating the same claim; no amendment form carries an in-scope fact.
- **No observed difference meets U8.** Every substantive difference is a later comparative in an original 10-K or 10-Q, and U8 continuity is established for none (0/67).
- **The observed patterns are ones where superseding the original would mislead.** They are a recast scope, retroactive share adjustments, a scale error and an element carrying two definitions. Treating the later value as superseding the original would change the quantity's meaning or adopt an erroneous value. SEC's own "last filed" frames would already pick MCD's 751.8.
- **Same-concept differences blocked no snapshot (0/247).** The only cross-filing blocks were a representation difference that claim continuity would not remove.

**Remaining uncertainties:**
- **Sample breadth.** A wider sample, including smaller filers and known restaters, could find amendments with restated financial statements. The evidence needed to establish U8 (filing text, dei flags, legal-entity source) is still the open question in `docs/S0_DECISION_REQUEST.md` §1.5.
- **Latent conflicts.** Once the unrelated blockers are addressed, recasts in 10-Q comparatives could start reaching anchors (latent 8/190). Those blockers are the 52/53-week annual window, `NET_DEBT` representation coverage and cross-concept revenue disagreement. Under Option D such cases become CONFLICTING_EVIDENCE refusals, not wrong values.
- **Multi-period uses.** Growth and TTM history will meet recast comparatives; TTM construction already refuses when figures disagree.

**Observations outside Q1, surfaced and not resolved:**
- the 52/53-week annual window;
- `NET_DEBT` representation coverage, within-filing representation disagreement (MRK), and representation differences across filings (UNH, FY2021);
- WMT's cross-concept revenue conflict;
- MCD's scale-inconsistent comparatives.

## 13. Correction to the conclusions (owner review, 2026-10-10)

These corrections supersede the corresponding statements in §12. The verified counts are unchanged: 1,596 in-scope groups, 1,050 reported across multiple filings, and 67 with differing values. The measurement was not resampled or recomputed. The preregistration, original outputs, hashes and disclosed deviations stand as recorded.

- **No U8 relationship established ≠ no genuine revision.** The restricted sources (companyconcept facts and submissions metadata) established no U8 relationship for any of the 67 groups. That does not establish that no genuine revisions occurred; it establishes only that these sources cannot show one.
- **The explanations are hypotheses.** The recast, split and tagging-error readings in §11.5 remain hypotheses until checked against filing text. They are not findings.
- **Option C's possible reach.** Option C could potentially address established comparative revisions as well as amendments. The absence of amendment-form facts alone does not establish that Option C would be unnecessary. §12's statement that "the case Option C exists for did not occur" overstates this.
- **Snapshot refusals in context.** Zero observed same-concept snapshot refusals must be read alongside two other figures. First, 198 of the 247 issuer-dates were already insufficient for unrelated reasons. Second, the post-hoc latent view found substantive anchor-period differences in 8 of the 190 anchored evaluations. Engine-level exposure was therefore only partly measurable.

## 14. Q1 resolution (owner, 2026-10-10)

For the current S0 scope, the owner adopted **Option D**:
- conflicting claims are preserved;
- no production change is made;
- automated restatement continuity is deferred.

The S0b-3 work item is closed with this explicit disposition. Continuity is **not** implemented, and U8 is **not** fully satisfied. U8's continuity rule remains approved but unapplied, because no relationship meeting U8 has been established.

**Reopening condition:** a concrete continuity need, supported by adequate U8 evidence and a reviewed representation proposal. Any new schema or temporal invariant still requires separate authorization, and Option C remains unapproved.

**Related PRs:**
- PR #18 (the S0b-3 representation RFC) is closed unmerged as superseded by this resolution; its history is preserved.
- The owner authorized merging this corrected diagnostic record and the Q1 disposition only.

**Still pending:**
- Q2–Q6 and the remaining Q7 items;
- PR #20, which stays draft.

**Still unchanged:**
- TTM valuation stays disabled;
- S0c, S0d and S1–S8 stay gated;
- the measurement's other data blockers remain unresolved (§11.7, §12): the 52/53-week annual window, `NET_DEBT` representation coverage and disagreement, and cross-concept revenue conflicts;
- the S0 gate is not passed.
