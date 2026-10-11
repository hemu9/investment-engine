# S0b-3 Restatement-Incidence Measurement — Preregistration and Results

**Status:** read-only diagnostic. §1–§10 are the preregistration, committed and pushed **before any filing evidence was fetched**. Results are appended in §11 after execution. Nothing here changes production code, a persisted schema, trusted observations, valuation behaviour or a frozen evaluation artifact.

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
