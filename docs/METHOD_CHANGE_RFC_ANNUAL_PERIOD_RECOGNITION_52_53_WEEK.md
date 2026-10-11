# METHOD CHANGE RFC — Annual-Period Recognition in 52/53-Week Fiscal Calendars

**Status:** PROPOSED (2026-10-10). This is a design and evidence proposal only. Implementation requires owner approval of the proposed rule. No production code, existing test, `ENGINE_SPEC.md`, historical checkpoint, persisted schema or frozen evaluation artifact changes in this PR.

**Scope.** This RFC covers the classification of annual duration facts in production's SEC XBRL ingestion (`point_in_time/market_data.py`, `_classify_duration_kind`). It is a proposed **classification change**: today's behaviour is an approved, tested contract, not an implementation bug. Q1 stays closed (Option D). Q2–Q6 and the remaining Q7 items stay pending, #20 stays draft, TTM valuation stays disabled, and S0c, S0d and S1–S8 stay gated. Approving this RFC would not pass the S0 gate.

## Decision requested (summary)

| # | Decision | Recommendation |
|---|---|---|
| D1 | The annual-recognition rule | Add exactly two elapsed spans to the annual class: **363 days (52 weeks)** and **370 days (53 weeks)**. Keep 364–366 unchanged. |
| D2 | 53-week comparability | Recognize 53-week years under the existing annual ids, with no annualization or rescaling. Do **not** assert 52/53-week comparability; any annual-over-annual comparison stays undefined until a period-length provenance decision is made (§9). |
| D3 | TTM construction across a 53-week year | Decline a TTM whose derived span would be 371 days, recording a reason. TTM valuation stays refused regardless. |
| D4 | Date-chain safeguard | Not now; optional (§11, alternative F). |
| D5 | The existing 366-day acceptance | Leave unchanged (out of scope). |
| D6 | Existing tests that pin 363-day spans as non-annual | Approve their revision together with D1 (§12). |

## 1. Reading and inspection

- **Documents:**
  - `docs/ENGINE_SPEC.md` in full, especially §3.1–§3.3, §19, §24–25, §65, §77 and §81.4;
  - `docs/IMPLEMENTATION_PLAN.md` §10;
  - `docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md` §4 and §8;
  - `docs/S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md` §11.7 and §13.
- **Code:**
  - `market_data.py`: `_classify_duration_kind`, the windows `_QUARTER_DAYS`, `_YTD_HALF_DAYS`, `_YTD_THREE_QUARTER_DAYS` and `_ANNUAL_DAYS`, revenue and diluted-share routing, TTM construction, and `NET_DEBT` derivation;
  - `reverse_dcf.py`: the S0b-2 snapshot anchor and the S0b-7 freshness disclosure;
  - `change_discovery/discovery_engine.py`: prior-period selection.
- **Tests:** `test_market_data.py::test_unclassifiable_real_duration_is_skipped_never_guessed` and `test_market_data_share_semantics.py::InheritedPeriodWindowLimitationTests`.
- **Current status (§10).** The S0b normalization slices are merged. The S0b-3 measurement records "the 52/53-week annual window" as an unresolved, unauthorized data blocker, and the S0 gate is not passed.

## 2. Problem: the current contract, stated precisely

`_classify_duration_kind(start, end)` computes **elapsed days** = `end − start`, the count of days between the dates, which is one less than the inclusive count. It classifies:

| Kind | Elapsed days accepted |
|---|---|
| QUARTER | 89–92 |
| YTD_HALF | 180–183 |
| YTD_THREE_QUARTER | 271–275 |
| ANNUAL | **364–366** |
| OTHER | everything else, skipped with a recorded reason, never guessed |

The window comes from `LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md` §4 ("`end − start` ≈ 364–366 days"). It applies to revenue and, since S0b-1, to diluted shares.

A **52-week fiscal year spans 363 elapsed days** (364 inclusive), and a **53-week year spans 370** (371 inclusive). Both are therefore deliberately classified OTHER. Two existing tests pin this. The share-semantics test says: "Widening the windows for 52/53-week calendars would be a separate data-normalization decision, not made here." This RFC is that decision. It does not reclassify the existing behaviour as a bug.

**Consequence.** A filer on a 52/53-week calendar never has an annual `REVENUE` or `DILUTED_SHARES_OUTSTANDING` observation. In the S0b-3 measurement, AAPL, HD and JNJ therefore had no snapshot anchor on any of 19 quarterly dates (57 issuer-dates), and every evaluation stopped at "revenue MISSING".

## 3. Evidence

Sources:
- the S0b-3 measurement's raw SEC companyconcept and submissions responses, with every file's SHA-256 re-verified against the #24 manifest before use;
- six narrowly targeted 10-K primary documents, retrieved for this RFC, from which only the cover page and the fiscal-calendar sentences were extracted.

All of it is DEVELOPMENT evidence only. No VALIDATION or reserve evidence was fetched or read. The new analysis is labelled a follow-up and lives in `diagnostics/annual_period_52_53_week/`; the #24 outputs are unchanged.

**Point-in-time semantics.** Everything is read through RESEARCH_AS_OF, with #24's conservative availability bound (23:59:59, UTC−05:00, on the EDGAR filing date). OPERATIONAL_REPLAY_AS_OF is not used.

### 3.1 Representative fiscal years (own-period 10-Ks)

| Issuer | Accession | Filed (bound) | API acceptance (UTC) | Start → end | Elapsed / inclusive | Weeks |
|---|---|---|---|---|---|---|
| AAPL | `0000320193-23-000106` | 2023-11-03 (23:59:59 −05:00) | 2023-11-03T02:08:27Z | 2022-09-25 → 2023-09-30 | 370 / 371 | 53 |
| AAPL | `0000320193-24-000123` | 2024-11-01 | 2024-11-01T14:01:36Z | 2023-10-01 → 2024-09-28 | 363 / 364 | 52 |
| HD | `0000354950-25-000085` | 2025-03-21 | 2025-03-20T22:36:42Z | 2024-01-29 → 2025-02-02 | 370 / 371 | 53 |
| HD | `0000354950-24-000062` | 2024-03-13 | 2024-03-13T20:31:59Z | 2023-01-30 → 2024-01-28 | 363 / 364 | 52 |
| JNJ | `0000200406-21-000008` | 2021-02-22 | 2021-02-22T21:36:14Z | 2019-12-30 → 2021-01-03 | 370 / 371 | 53 |
| JNJ | `0000200406-25-000038` | 2025-02-13 | 2025-02-13T21:07:39Z | 2024-01-01 → 2024-12-29 | 363 / 364 | 52 |

In each filing, the revenue fact (`RevenueFromContractWithCustomerExcludingAssessedTax`) and the diluted-share fact for the fiscal year have identical start and end dates; values are in `evidence.json`. Every own-period 10-K's report date equals the fact's end date.

### 3.2 Filing text

Short extracts from the primary documents' visible text; offsets and hashes are in `evidence.json` and `text_manifest.json`.

- **AAPL** (`0000320193-23-000106`): "The Company's fiscal year is the 52- or 53-week period that ends on the last Saturday of September. An additional week is included in the first fiscal quarter every five or six years … which occurred in the first quarter of 2023. The Company's fiscal year 2023 spanned 53 weeks, whereas fiscal years 2022 and 2021 spanned 52 weeks each."
- **HD** (`0000354950-25-000085`): "fiscal 2024 Fiscal year ended February 2, 2025 (includes 53 weeks)". Also: "The 53rd week in fiscal 2024 added approximately $2.5 billion of net sales", which is about 1.6% of $159.5 billion.
- **JNJ** (`0000200406-21-000008`, repeated in `0000200406-25-000038`): "The Company follows the concept of a fiscal year, which ends on the Sunday nearest to the end of the month of December. Normally each fiscal year consists of 52 weeks, but every five or six years the fiscal year consists of 53 weeks … as was the case in fiscal year 2020".

### 3.3 Span census and chains (follow-up, all 13 DEVELOPMENT issuers)

Annual-like durations (350–380 elapsed days) of the measured revenue and diluted-share concepts:

| Issuers | Elapsed days observed |
|---|---|
| AMGN, DOW, HON, JPM, MCD, MRK, TRV, UNH, WMT | 364 and 365 only |
| SMG | 364 and 365, plus **two 363-day facts** |
| AAPL | 363 (68 facts) and 370 (16) |
| HD | 363 (65) and 370 (16) |
| JNJ | 363 (63) and 370 (12) |

No 366-day annual span and no span from 367 to 369 occurs.

AAPL's, HD's and JNJ's annual periods form unbroken chains, each starting the day after the previous one ends, back to 2006–2007. That is 19 periods each, with 0 breaks.

**The SMG case.** SMG's two 363-day facts are one fiscal year reported with a different start date. SMG's 2011 and 2012 10-Ks report FY2011 as 2010-10-01 → 2011-09-30 (364 days; diluted shares 66.2M). Its 2013 10-K reports 2010-10-02 → 2011-09-30 (363 days), with the same diluted value and a revenue figure. This is the only chain break in the sample. It shows that a 363-day span does not by itself identify a 52-week fiscal year.

### 3.4 Interim periods

AAPL's 14-week first quarter in 53-week years (97 days) and its YTD equivalents (188 and 279 days) are classified OTHER, as is HD's 97-day period. This RFC leaves them unchanged.

## 4. What dates establish, what needs filing evidence, and what stays unknown

| Question | Dates alone | Filing evidence | Remains unknown under the proposed rule |
|---|---|---|---|
| Exact period identity | **Yes:** start and end as reported | — | — |
| Length | **Yes:** 363 elapsed days is exactly 52 whole weeks; 370 is exactly 53 | — | — |
| That the period is the filer's fiscal year | **No** (see SMG) | Cover page and fiscal-calendar note (§3.2) | Per fact, from dates alone |
| That the filer uses a 52/53-week calendar | No; a consistent chain only suggests it | Fiscal-calendar note | Without text |
| Where the extra week falls | No | Text (AAPL: first quarter; HD and JNJ: noted per year) | Without text |
| Whether a 52-week span is a transition period or a mis-dated tag | No | Text, and the 10-KT form for the whole report (not the fact) | Yes |
| The size of the 53rd week's effect | No | Text, sometimes (HD: about $2.5B) | Usually |

**Not substitutes for fact-period identity:** the filing form (10-K vs 10-KT), the fiscal-focus fields (`fy`, `fp`) and SEC `frame` labels. The proposed rule uses none of them. It reads only the fact's own `start` and `end`, exactly as today.

## 5. Proposed change (D1)

> **Annual-recognition rule (proposed).** A duration fact is `ANNUAL` if and only if its elapsed days (`end − start`) are in **{363, 364, 365, 366, 370}**. That is today's 364–366, plus exactly 363 (52 weeks) and exactly 370 (53 weeks). The quarter and YTD windows are unchanged, and every other span stays `OTHER`, skipped with a recorded reason.

The rule is stateless and date-only. It is applied per fact, identically to revenue and diluted shares, and depends on no other fact, so it adds no point-in-time dependency.

| Period | Elapsed / inclusive | Today | Proposed |
|---|---|---|---|
| Calendar year, non-leap (Jan 1 – Dec 31) | 364 / 365 | ANNUAL | ANNUAL |
| Calendar year, leap | 365 / 366 | ANNUAL | ANNUAL |
| Calendar-month fiscal year (e.g. Feb 1 – Jan 31), with or without a leap day | 364 or 365 | ANNUAL | ANNUAL |
| 52-week fiscal year | 363 / 364 | OTHER | **ANNUAL** |
| 53-week fiscal year | 370 / 371 | OTHER | **ANNUAL** |
| 366 elapsed (367 inclusive; no regular fiscal year has this) | 366 | ANNUAL | ANNUAL (unchanged; D5) |
| 367–369 elapsed, 362 or fewer (≥ 300), 371 or more | — | OTHER | OTHER |
| Transition periods and stubs | any | OTHER unless 364–366 | OTHER unless in the set. A transition period of exactly 52 or 53 weeks would be recognized; dates cannot tell (§4). |
| 13-week quarter, 26-week and 39-week YTD | 90, 181, 272 | QUARTER, YTD | unchanged |
| 14-week quarter, 27-week and 40-week YTD | 97, 188, 279 | OTHER | unchanged |

**Why exactly these two values, rather than a range.** Every observed 52/53-week year spans exactly 363 or 370 days. A whole-week calendar cannot produce 367–369, so a range would admit only irregular periods.

## 6. Revenue and diluted shares: values and meanings preserved

- **Shared routing.** Both families use the same classifier, as S0b-1 established. An annual fact routes to `REVENUE` or `DILUTED_SHARES_OUTSTANDING` exactly as today: the same ids, observation-id format, FACT category and availability.
- **Revenue keeps its reported value.** It means revenue for the filer's reported fiscal year, which may be 52 or 53 weeks. It is not annualized and no 52-week-equivalent is produced.
- **Diluted shares keep their reported weighted average.** An average is length-neutral, so a 53-week year needs no adjustment. No share count is rescaled.
- **Corporate actions are untouched.** Retroactively split-adjusted comparatives stay as reported and keep conflicting with the originals (§8).

## 7. Effects on the engine (follow-up counterfactual)

The comparison is the proposed rule against the current one, on the same evidence: 13 issuers × 19 dates, with production code unchanged and the classifier replaced only inside the diagnostic process.

| Effect | Current rule (R0) | Proposed rule (R1) |
|---|---|---|
| Issuer-dates with a snapshot anchor | 190 | 247 (AAPL, HD and JNJ on all 19 dates) |
| Evaluation status counts | 198 INSUFFICIENT / 27 NOT_BLOCKED / 22 CONFLICTING | **Unchanged** |
| AAPL, HD, JNJ at T | revenue MISSING | revenue and diluted shares resolve. `NET_DEBT` is MISSING for AAPL (long-term debt components only) and HD (`LongTermDebt` only), and INCOHERENT_SNAPSHOT for JNJ (its FY2025 10-K's two representations disagree, $47.938B vs $49.933B, and its 10-Qs are incomplete). |
| Engine-visible annual conflicts at T | 48 | 54. The 6 new ones are listed in §8; none falls at an anchor on any grid date. |
| TTM constructions | 330 | 392 (+16 AAPL, +26 HD, +20 JNJ). Of the 62 new ones, 9 span 371 days (HD 6, JNJ 3) and 53 span 364. Other issuers are unchanged (365/366-day TTMs). |
| S0b-7 freshness outcomes | 22 ESTABLISHED / 5 NO_QUALIFYING / 220 NOT_EVALUATED | Unchanged (all three issuers remain blocked) |
| Quarter and YTD classification | — | Identical under every rule tested |

**Recognizing annual periods does not make these valuations usable.** It moves the first blocking input from revenue to `NET_DEBT`. Those gaps are separate S0b-5 representation-coverage questions, outside this RFC.

- **Snapshot anchors.** The anchor rule is unchanged: the later of the latest annual revenue and diluted-share period-ends. With 53-week years recognized, no newer annual period is ever skipped, so no older snapshot is substituted. That preserves S0b-2's "no fallback to an older complete period".
- **Conflict visibility.** Newly recognized facts take part in the existing independent-claims machinery. Agreement corroborates, disagreement is CONFLICTING_EVIDENCE, and nothing is chosen.
- **TTM construction.** It now accepts 52/53-week fiscal-year inputs. A 53-week year whose extra week lies in the retained portion yields a 371-day TTM (HD and JNJ shapes); D3 proposes refusing those. Where the extra week falls in Q1 (AAPL), the 14-week prior quarter is OTHER, so no TTM is built, as today. **TTM valuation stays refused by the existing guard either way.**
- **Freshness disclosure.** The definition is unchanged: it counts only quarter-only interim figures after the anchor. Once a 52/53-week filer's evaluation becomes unblocked, it is computed against the new anchor. 14-week quarters stay uncounted, an existing limitation.

## 8. Conflicts that become visible

These are engine-visible annual groups with differing values at T, under R1 only. The interpretations are unverified hypotheses (§13 of the S0b-3 report).

- **AAPL diluted shares:** FY2012 and FY2013, where the later values are about ×7, and FY2018 and FY2019, about ×4. These are consistent with retroactive split adjustment.
- **JNJ revenue:** FY2021 and FY2022, where the later values are about −16%. These are consistent with a discontinued-operations recast.

All six stay preserved conflicts. None reached an anchor in the grid, because each later value appears only in a filing whose own anchor is a newer year.

## 9. Annual comparability (D2)

A 53-week year carries about one more week of flow than a 52-week year (1/52 ≈ 1.9%). HD quantifies its 53rd week at about $2.5B (≈1.6%). Weighted-average shares are unaffected.

Without annualization, which is unapproved, there are three honest choices:

| Option | What it does | Cost |
|---|---|---|
| (a) Recognize and do not assert comparability. **Recommended for this slice.** | The 53-week value is stored as reported under the annual ids. No annual-over-annual comparison is claimed to be like-for-like. | Records carry no structured flag. The reverse DCF uses a 53-week base about 1–2% above a 52-week run-rate. A consumer comparing annual `REVENUE` across years (for example Change Discovery, if a caller maps `REVENUE`) would compare 53 against 52 weeks without knowing it. |
| (b) Structured period-length provenance | Adds the period start, or the length, to the observation or the snapshot, so a consumer can mark `NOT_COMPARABLE` (§19) | A **new persisted schema** element. Needs explicit owner authorization; D13 grants none. |
| (c) Separate ids for 53-week years | Routes 370-day facts to their own metric ids, which no default consumer reads | The reverse DCF would anchor on an older 52-week year while a newer annual exists: hidden staleness, against S0b-2. Change Discovery's prior period could silently become two years old. Not recommended. |

**Recommendation.** Adopt (a) now, because the reverse DCF reads one base period and TTM valuation is disabled. Require (b), or an explicit owner decision, before any annual-over-annual consumer or TTM valuation is enabled for 52/53-week filers.

## 10. Schema and provenance

- **What the rule needs:** no schema change. There is no new field, table, record type, metric id or observation-id format.
- **Provenance gap (existing, not new):** FACT observations record neither their period start nor which classification rule admitted them. Reproducibility relies on the code version, the run and the source fact, exactly as for today's 364–366 rule.
- **Optional addition:** structured period-length provenance (D2 option b) would be a schema change needing separate authorization.
- **History:** historical records are never rewritten. Re-ingestion under the new rule adds observations only for facts that were previously skipped (new ids). Existing observations, recorded skip messages and stored `ExpectationsGap`s stay as they are.

## 11. Alternatives considered

| | Alternative | Assessment |
|---|---|---|
| G | Status quo | Every 52/53-week filer stays permanently without an annual snapshot. Honest, but a known coverage gap. |
| **A** | **Add exactly {363, 370}** (proposed) | Smallest change, date-only and stateless. Covers every observed 52/53-week year. Admits the SMG mis-dated span; that value agrees with the 364-day version. |
| B | Add 363 only | Leaves 53-week years OTHER. The reverse DCF would then silently anchor on the prior 52-week year for about one year in every five or six: hidden staleness. Rejected. |
| C | Separate ids for 53-week years | See §9(c). Rejected. |
| D | Range 363–370 | Identical on this sample, but would admit irregular 367–369-day periods that no whole-week calendar produces. Rejected as broader than supported. |
| E | Evidence-gated: accept 363/370 only for filers with documented 52/53-week calendars | Needs a per-filer evidence record (new provenance, likely schema) and text parsing. Heavier, and still per filer rather than per fact. |
| F | A with a date-chain safeguard (accept 363/370 only if the span starts the day after another annual period visible at the filing's availability) | Rejects the SMG-shaped mis-dating, still date-only. But it makes classification stateful and point-in-time-dependent, for one benign case in 13 issuers. Optional (D4). |
| — | Annualize or rescale | Unapproved methodology. Excluded. |

## 12. Historical cases affected

- **AAPL, HD and JNJ:** all their annual revenue and diluted-share facts become annual observations. SMG's 2013-10-K FY2011 facts do too.
- **Other issuers:** no fact changes class for the other nine.
- **Existing tests that encode the current contract** need revising with the rule (D6):
  - `test_unclassifiable_real_duration_is_skipped_never_guessed`: AAPL's 363-day revenue becomes annual, while its 97-day quarter must still be skipped;
  - `test_a_real_52_week_fiscal_year_diluted_share_fact_is_skipped_like_revenue`.
- **Not affected:** the S0b-3 measurement record, #24's outputs and the frozen evaluation artifacts.

## 13. Expected benefit, failure modes, baseline, validation

- **Benefit.** Every 52/53-week fiscal year becomes an annual observation, so these filers' snapshots are anchored at their real latest year rather than missing.
- **Failure modes:**
  - a 52/53-week transition period or a mis-dated tag is accepted as annual (§4; SMG);
  - 53-week comparability is masked if a consumer compares annual figures (§9);
  - 371-day TTMs unless D3 is adopted;
  - the change may be mistaken for usability progress, when §7 shows it is not.
- **Simple baseline.** The status quo (G) is the baseline. The proposal adds no new component, only two accepted values.
- **Validation (follow-up, DEVELOPMENT only).**
  - **Census:** 363/370 spans occur only in issuers whose filings describe 52/53-week calendars, plus the one SMG mis-dating.
  - **Counterfactual:** quarter and YTD classification are identical; evaluation status counts are unchanged; the effects are listed in §7.
- **Hidden-test result.** None. No hidden, VALIDATION or reserve data was accessed.

## 14. Acceptance cases for a future implementation slice

1. **52-week year** (AAPL FY2024, 2023-10-01 → 2024-09-28, 363 days): revenue and diluted shares route to `REVENUE` and `DILUTED_SHARES_OUTSTANDING`, with values exactly as reported.
2. **53-week year** (HD FY2024, 2024-01-29 → 2025-02-02, 370 days): routes to the annual ids, with no annualized or rescaled value anywhere.
3. **Calendar years unchanged:** 364 and 365 days (non-leap, leap and calendar-month fiscal years) stay annual, and 366 is unchanged.
4. **Rejected spans:** 362, 367, 368, 369, 371 and 340 days stay OTHER, with a recorded skip reason and no guessed bucket.
5. **Quarter and YTD unchanged:** 90 days is QUARTER; 181 is YTD_HALF; 272 is YTD_THREE_QUARTER; 97, 188 and 279 stay OTHER.
6. **Instants unaffected:** debt and cash facts classify exactly as today.
7. **Missing net debt:** a 52/53-week filer with recognized annual revenue and shares but no complete debt representation is still INSUFFICIENT_EVIDENCE, with `NET_DEBT` MISSING or INCOHERENT_SNAPSHOT. Recognition never yields a usable valuation by itself.
8. **Preserved conflicts:** two filings with different values for one 52-week annual period, such as split-adjusted shares, give CONFLICTING_EVIDENCE at the anchor, with both observation ids kept as evidence and no value chosen.
9. **Period-identity variants:** a 363-day and a 364-day fact with the same end date (the SMG shape) become two claims at one `effective_at`. Equal values corroborate, differing values conflict, and neither is discarded.
10. **Immutability:** re-ingestion under the new rule only adds observations for previously skipped facts. No existing observation id is altered or removed, and a previously stored `ExpectationsGap` is unchanged.
11. **TTM valuation still refused:** an evaluation with `revenue_metric_id="REVENUE_TTM"` returns INSUFFICIENT_EVIDENCE through the existing guard, even with 52-week annual inputs present.
12. **TTM construction:**
    - a 52-week year yields a 364-day TTM;
    - with D3, a 53-week year whose retained portion includes the extra week yields no TTM, with a recorded reason;
    - an AAPL-shaped 14-week prior quarter yields no TTM, as today.
13. **Point-in-time:** a 52/53-week annual fact is invisible before its filing's availability bound, and its classification does not depend on the query time.
14. **Freshness unchanged in definition:** only quarter-only interim figures count, so a 97-day quarter is not counted.
15. **No forbidden substitutes:** classification is unchanged if `form`, `fy`, `fp` or `frame` is altered or absent.

## 15. Decisions required before implementation

D1–D6 as summarized at the top. Approving D1 authorizes only the classification change and the test revisions in D6.
- D2 option (b), and any per-filer evidence record (alternative E), would each need a separate schema authorization.
- Fixing `NET_DEBT` coverage, 14-week quarters, cross-concept revenue conflicts and TTM valuation is not proposed here; each stays a separate decision.

## 16. Decision

Pending owner review.
