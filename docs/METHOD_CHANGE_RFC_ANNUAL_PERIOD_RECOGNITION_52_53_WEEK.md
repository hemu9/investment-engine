# METHOD CHANGE RFC — Annual-Period Recognition in 52/53-Week Fiscal Calendars

**Status:** PROPOSED, Revision 2 (2026-10-10). This is a design and evidence proposal only, and no decision is approved. Implementation requires owner approval of the joint contract in §6, including a separate **schema authorization** for D2. No production code, existing test, `ENGINE_SPEC.md`, historical checkpoint, persisted schema or frozen evaluation artifact changes in this PR.

**Revision history.**
- **Revision 1:** commit `1dc33e4`, preserved in git history; its evidence is preserved in `diagnostics/annual_period_52_53_week/evidence.json`.
- **Revision 2** responds to owner review. It:
  - makes 53-week comparability enforceable against existing consumers;
  - corrects the weighted-average and corroboration claims;
  - defines the TTM construction guard precisely;
  - qualifies the run-rate claim.

  New evidence is appended in `followup_v2.py` / `followup_v2.json`. §15 lists every correction to Revision 1.

**Scope.** This RFC covers the classification of annual duration facts in production's SEC XBRL ingestion, and the provenance and consumer contract that recognizing them requires. It is a proposed **classification change**: today's 364–366-day window is an approved, tested contract, not a bug. Q1 stays closed (Option D). Q2–Q6 and the remaining Q7 items stay pending, #20 stays draft, TTM valuation stays disabled, and S0c, S0d and S1–S8 stay gated. Approval would not pass the S0 gate.

## Decision table (Revision 2)

The recommended implementation is **one joint contract: D1–D6 together**. None of D1, D4 or D5 is safe alone (§5).

| # | Decision | Recommendation | Schema authorization |
|---|---|---|---|
| D1 | Annual-span set: ANNUAL if and only if `end − start` ∈ {363, 364, 365, 366, 370} | Candidate. Adopt only within the joint contract. | No |
| D2 | Period-identity provenance: an append-only `ReportedPeriodIdentity` record per metric observation, with producer obligations and a legacy policy (§6.2) | Adopt | **Yes: a new persisted record type and repository** |
| D3 | Change Discovery enforcement: typed period semantics from D2, so annual length bases must match and periods within a group must be identical (§6.3) | Adopt | No new persisted schema; a code contract change that depends on D2 |
| D4 | Reverse-DCF consumption: period identity must be consistent within a group; a 53-week base is refused as UNSUITABLE_BASIS (§6.4) | Adopt | No |
| D5 | TTM construction guard: build only if the derived elapsed days ∈ {363, 364, 365, 366} (§6.5) | Adopt | No |
| D6 | Sequencing: D2 + D3 (with backfill) ship before or with D1, D4 and D5; D1 never ships alone | Adopt | — |
| D7 | Revise the two existing tests that pin 363 days as OTHER, and add the §12 acceptance tests | Approve with D1 | — |
| D8 | Leave the 366-day acceptance unchanged; drop Revision 1's date-chain safeguard (D2 makes mis-dating visible instead) | Adopt | — |

**If D2's schema authorization is withheld,** the recommendation is the **status quo**: no recognition change. §5 shows that no recognition variant without period provenance is safe.

Revision 1's numbering maps to Revision 2 as follows: old D1 → D1; old D2 → D2 + D3 + D4; old D3 → D5; old D4 is withdrawn (D8); old D5 → D8; old D6 → D7.

## 1. Reading and inspection

- **Documents:**
  - `docs/ENGINE_SPEC.md` in full, especially §3.1–§3.4, §19, §24–25, §65, §77, §81.4 and §81.5;
  - `docs/IMPLEMENTATION_PLAN.md` §10;
  - `docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md` §4–§5 and §8;
  - `docs/S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md` §11.7 and §13.
- **Code:**
  - `point_in_time/market_data.py`: classification, routing, TTM construction and `NET_DEBT`;
  - `point_in_time/metrics.py`: the `MetricObservation` fields and the `(metric_id, company_id, effective_at, category, claim_id)` lineage key;
  - `expectations/reverse_dcf.py`: `_resolve_group`, the S0b-2 anchor, `_ResolutionReason` (including the existing `UNSUITABLE_BASIS`), and the S0b-7 freshness disclosure;
  - `change_discovery/discovery_engine.py` and `comparison_semantics.py`;
  - `research/document_derived_facts.py`: the `comparison_semantics_lookup` precedent;
  - `orchestration/daily_engine.py`: the production wiring of that lookup.
- **Current status (§10).** The S0b normalization slices are merged. "The 52/53-week annual window" is an unresolved, unauthorized data blocker, and the S0 gate is not passed.

## 2. Problem: the current contract, as enforced

`_classify_duration_kind(start, end)` uses **elapsed days** = `end − start` (inclusive days − 1):

| Kind | Elapsed days accepted (enforced today) |
|---|---|
| QUARTER | 89–92 |
| YTD_HALF | 180–183 |
| YTD_THREE_QUARTER | 271–275 |
| ANNUAL | **364–366** |
| OTHER | everything else, skipped with a recorded reason |

A 52-week fiscal year spans 363 elapsed days (364 inclusive) and a 53-week year 370 (371 inclusive), so both are deliberately OTHER today. Two existing tests pin this. As a result, 52/53-week filers have no annual `REVENUE` or `DILUTED_SHARES_OUTSTANDING` observation and no snapshot anchor: AAPL, HD and JNJ on all 57 issuer-dates in the S0b-3 measurement.

## 3. Evidence

Revision 1's evidence is unchanged and preserved in `evidence.json`. All of it is DEVELOPMENT evidence; no VALIDATION or reserve evidence was accessed. Everything is read through RESEARCH_AS_OF, with #24's conservative availability bound.

### 3.1 Representative fiscal years (own-period 10-Ks)

| Issuer | Accession | Filed (bound) | API acceptance (UTC) | Start → end | Elapsed / inclusive | Weeks |
|---|---|---|---|---|---|---|
| AAPL | `0000320193-23-000106` | 2023-11-03 (23:59:59 −05:00) | 2023-11-03T02:08:27Z | 2022-09-25 → 2023-09-30 | 370 / 371 | 53 |
| AAPL | `0000320193-24-000123` | 2024-11-01 | 2024-11-01T14:01:36Z | 2023-10-01 → 2024-09-28 | 363 / 364 | 52 |
| HD | `0000354950-25-000085` | 2025-03-21 | 2025-03-20T22:36:42Z | 2024-01-29 → 2025-02-02 | 370 / 371 | 53 |
| HD | `0000354950-24-000062` | 2024-03-13 | 2024-03-13T20:31:59Z | 2023-01-30 → 2024-01-28 | 363 / 364 | 52 |
| JNJ | `0000200406-21-000008` | 2021-02-22 | 2021-02-22T21:36:14Z | 2019-12-30 → 2021-01-03 | 370 / 371 | 53 |
| JNJ | `0000200406-25-000038` | 2025-02-13 | 2025-02-13T21:07:39Z | 2024-01-01 → 2024-12-29 | 363 / 364 | 52 |

### 3.2 Filing text (extracts; offsets and hashes in `evidence.json` and `text_manifest.json`)

- **AAPL:** "The Company's fiscal year is the 52- or 53-week period that ends on the last Saturday of September. An additional week is included in the first fiscal quarter every five or six years … The Company's fiscal year 2023 spanned 53 weeks, whereas fiscal years 2022 and 2021 spanned 52 weeks each."
- **HD:** "fiscal 2024 Fiscal year ended February 2, 2025 (includes 53 weeks)"; also "The 53rd week in fiscal 2024 added approximately $2.5 billion of net sales".
- **JNJ:** "… fiscal year, which ends on the Sunday nearest to the end of the month of December. Normally each fiscal year consists of 52 weeks, but every five or six years the fiscal year consists of 53 weeks … as was the case in fiscal year 2020".

### 3.3 Census and chains (all 13 DEVELOPMENT issuers)

| Issuers | Annual-like elapsed spans |
|---|---|
| AAPL, HD, JNJ | Only 363 and 370; 19 unbroken fiscal-year chains each, back to 2006–2007 |
| SMG | 364 and 365, plus two 363-day facts |
| The other nine | Only 364 and 365 |

There are no spans of 366 or 367–369 days.

**SMG.** One fiscal year is reported with two different starts. SMG's 2011 and 2012 10-Ks report FY2011 as 2010-10-01 → 2011-09-30 (364 days; diluted shares 66.2M). Its 2013 10-K reports 2010-10-02 → 2011-09-30 (363 days) with the same diluted value.

### 3.4 New evidence (follow-up v2, appended)

These runs use production engines, unmodified, on synthetic XBRL-shaped facts (parts A and B). Where needed, the candidate rule replaces the classifier in-process only.

| Case | Setup | Result |
|---|---|---|
| A1 (enforced today) | 53-week revenue 530, then 52-week revenue 520, under today's rule | Both facts skipped as OTHER. Change Discovery returns INSUFFICIENT_EVIDENCE; **no comparison occurs today.** |
| A2 (candidate rule, existing consumers) | Same facts under D1, with consumers unchanged | Change Discovery returns **COMPARABLE, −1.8868%**, under both `definition_governed_only` and production's `comparison_semantics_lookup`, although revenue per week is constant (10). |
| A3 (simulated enforcement) | Distinct typed period semantics supplied through the existing lookup mechanism (a simulation only) | NOT_COMPARABLE (`COMPARISON_SEMANTICS_MISMATCH`), with no magnitude |
| A4 (simulated legacy prior) | The prior observation has no typed semantics, the current one does | UNKNOWN (`COMPARISON_SEMANTICS_UNKNOWN`) |
| A5 (363 only) | Years 2023 (52 weeks, 500), 2024 (53 weeks, 530) and 2025 (52 weeks, 520); 370 left OTHER | COMPARABLE **+4.0% against FY2023**, a silent two-year comparison |
| A6 (control) | Two calendar years, today | COMPARABLE, as today |
| B (SMG shape) | Same end, starts one day apart, equal diluted counts, under D1 | The reverse DCF resolves the group as RESOLVED with both ids. Period identity is not visible in any stored field. |
| D (derived TTMs) | Real DEVELOPMENT data under D1 | 9 TTMs derive 370 elapsed / 371 inclusive days (§6.5) |

**Trace (A2).**
1. **Ingestion.** `metric_observations_from_xbrl_facts` routes both facts to `REVENUE`. The stored `MetricObservation` holds `effective_at` (the end date) and no start, length or kind.
2. **Storage.** Both observations are independent lineages keyed by end date.
3. **Comparison lookup.** `ChangeDiscoveryEngine.evaluate` groups facts by `effective_at`. It resolves the registered `MetricDefinition` by metric id; both match. It then asks the `ComparisonSemanticsLookup`, which returns `None` for XBRL observations. `None` on both sides is `MATCH`.
4. **Consumer behaviour.** It computes the magnitude and stores a COMPARABLE `ChangeCandidate`.

The engine has no field from which 52 and 53 weeks could be told apart. This is a live consumer path, not a future capability: any caller that maps `REVENUE` to a change family reaches it.

## 4. What dates establish, what needs filing evidence, and what stays unknown

| Question | Dates alone | Filing evidence | Remains unknown |
|---|---|---|---|
| Exact period identity (start, end) | **Yes** | — | — |
| Length; 363 elapsed = 52 whole weeks, 370 = 53 | **Yes** | — | — |
| That the period is the filer's fiscal year | No (see SMG) | Cover page and fiscal-calendar note | Per fact |
| That the filer uses a 52/53-week calendar | No | Fiscal-calendar note | Without text |
| Where the extra week falls, and its size | No | Text, sometimes (HD: about $2.5B) | Usually |
| A transition period or mis-dated tag of exactly 52 or 53 weeks | No | Text, and the 10-KT form for the report (not the fact) | Yes |
| That equal values describe the same period, or are independent | No | — | Yes; see §7 |

The filing form, `fy`, `fp` and SEC `frame` must not substitute for fact-period identity. The rule and the provenance in §6 use only the fact's own `start` and `end`.

## 5. Which uses can proceed together

| Use | Without D2 provenance | With the joint contract |
|---|---|---|
| **Recognition** (classifying 363/370 as annual) | **Unsafe.** It feeds A2-type fake comparisons and SMG-shaped false agreement into existing consumers. | Safe. Every new observation carries its period identity. |
| **Reverse-DCF consumption** | 52-week base: identity variants pass as agreement (B). 53-week base: consumed with no record of its length. | 52-week and calendar bases consumable. A **53-week base is refused** (UNSUITABLE_BASIS). Identity variants are CONFLICTING_EVIDENCE. |
| **Annual comparison** (Change Discovery) | **Unsafe** (A2). Recognizing 363 only is also unsafe: it gives a silent two-year gap (A5). | 52 vs 52 and calendar vs calendar are comparable. **53 vs 52 is NOT_COMPARABLE.** A legacy record is UNKNOWN until backfilled. |
| **TTM construction** | 371-day TTMs would be built (D). | Guarded (D5): only 363–366 derived elapsed days. |
| **TTM valuation** | Refused by the existing guard | **Still refused**, unconditionally and unchanged |

**Must remain blocked under every option:**
- TTM valuation;
- reverse-DCF use of a 53-week base, until an owner-approved treatment exists;
- 53-vs-52-week comparisons, until an approved normalization exists;
- comparisons involving an observation without period identity;
- any annualization or share rescaling.

## 6. Proposed joint contract

### 6.1 D1: recognition rule

> A duration fact is `ANNUAL` if and only if its elapsed days (`end − start`) ∈ **{363, 364, 365, 366, 370}**. Quarter and YTD windows are unchanged. Every other span stays `OTHER`, skipped with a recorded reason.

| Period | Elapsed / inclusive | Enforced today | Proposed |
|---|---|---|---|
| Calendar year, non-leap and leap | 364/365, 365/366 | ANNUAL | ANNUAL, basis `CALENDAR_MONTH_YEAR` |
| Calendar-month fiscal year (e.g. Feb 1 – Jan 31) | 364 or 365 | ANNUAL | ANNUAL, `CALENDAR_MONTH_YEAR` |
| 52-week fiscal year | 363 / 364 | OTHER | ANNUAL, `WEEKS_52` |
| 53-week fiscal year | 370 / 371 | OTHER | ANNUAL, `WEEKS_53` |
| 366 elapsed (no regular fiscal year) | 366 / 367 | ANNUAL | ANNUAL, `CALENDAR_MONTH_YEAR` (unchanged acceptance; D8) |
| 362 or fewer, 367–369, 371 or more | — | OTHER | OTHER |
| Transition periods and stubs | any | OTHER unless 364–366 | OTHER unless in the set. One of exactly 52 or 53 weeks is recognized, and its identity is recorded (§4). |
| 13-week quarter / 26-week / 39-week YTD | 90 / 181 / 272 | QUARTER / YTD | unchanged |
| 14-week quarter / 27-week / 40-week YTD | 97 / 188 / 279 | OTHER | unchanged |

### 6.2 D2: `ReportedPeriodIdentity` (new persisted record; schema authorization required)

**Why a new record.** Existing typed mechanisms were evaluated first:
- `MetricDefinition` is resolved per metric id over time, not per period, so it cannot carry period length.
- `ObservationComparisonSemantics` is the right consumer interface, but it is computed at comparison time from a persisted source record. For document-derived facts that record is `DocumentDerivedMetricFact`, read by `comparison_semantics_lookup`. **XBRL observations have no such record**, which is why the lookup returns `None`.

The smallest coherent addition follows that precedent: a persisted companion record per observation, with `MetricObservation` unchanged.

```text
ReportedPeriodIdentity            append-only, immutable, one per observation_id
  period_identity_id              "PERIOD-" + observation_id (permanent)
  observation_id                  must resolve (exact get()) to an existing MetricObservation
  period_kind                     closed: QUARTER | YTD_HALF | YTD_THREE_QUARTER | ANNUAL | INSTANT | TTM
  period_start                    date; None if and only if period_kind = INSTANT
  period_end                      date; must equal the observation's effective_at (00:00 UTC) date
  elapsed_days                    int = period_end - period_start; None for INSTANT
  annual_length_basis             closed: CALENDAR_MONTH_YEAR | WEEKS_52 | WEEKS_53;
                                  required if and only if period_kind in {ANNUAL, TTM}:
                                  elapsed 364-366 -> CALENDAR_MONTH_YEAR; 363 -> WEEKS_52; 370 -> WEEKS_53
  classification_rule_id/version  e.g. "S0B_PERIOD_CLASSIFICATION" / "2"
  source_concept                  taxonomy:tag of the XBRL fact (FACT only; None for DERIVED)
  source_unit                     unit key of the XBRL fact (FACT only)
  source_accession                accession of the XBRL fact (FACT only)
  publicly_available_at           = the observation's own publicly_available_at   -> RESEARCH_AS_OF
  ingested_at, recorded_at        when this engine recorded the record (>= the observation's own) -> OPERATIONAL_REPLAY_AS_OF
```

**Validation at `add()`** (each failure raises; nothing is stored):
- the observation must exist;
- `period_end` must equal its `effective_at` date;
- `elapsed_days` must equal `period_end − period_start`;
- `period_kind` must equal the classifier's result for those dates under the named rule version;
- `annual_length_basis` must be consistent with `elapsed_days`;
- for FACT observations, `source_accession` must match the observation's source document;
- timestamps must be timezone-aware and not before the observation's own;
- re-adding identical content is an idempotent no-op, and different content for an existing `observation_id` is rejected, never overwritten.

**Repository.** `add`; and `for_observation(observation_id, as_of, mode)`, which honours both point-in-time modes through the existing `timestamp_for_mode` rule. A record is visible if and only if its mode timestamp is at or before `as_of`.

**Producer obligations** (`metric_observations_from_xbrl_facts`):
- for every FACT observation it creates (revenue, diluted shares, debt and cash instants) and every DERIVED `REVENUE_TTM`, write exactly one record in the same call, from the fact's own `start`/`end` (TTM: the derived dates of §6.5) — never from observation ids or formula text;
- an observation created without its record is a producer defect: both are written or neither;
- on an idempotent replay where the observation already exists without a record, write the record now (a **backfill**, with its own `ingested_at`/`recorded_at`, and `publicly_available_at` equal to the observation's); the observation itself is never altered.

**Legacy records.** Existing observations have no record until backfilled. Consumers fail closed on them, and identity is never inferred from code version, metric id, observation id or value.

Backfilled records are visible to RESEARCH_AS_OF from the observation's own public availability: the period identity was public with the fact. They are invisible to OPERATIONAL_REPLAY_AS_OF before their own `recorded_at`.

### 6.3 D3: Change Discovery enforcement

The comparison lookup becomes a composition of two sources:
- the existing document-derived lookup;
- a new XBRL period lookup that reads `ReportedPeriodIdentity` through the evaluation's own `as_of` and mode, as a closure built per run.

`ObservationComparisonSemantics` gains optional `period_start`, `period_end` and `annual_length_basis`. `comparison_semantics_compatibility` and the within-group check change as follows:
- **Within one period group:** members must have identical semantics, including `period_start` and `period_end`. A mismatch is the existing `INCONSISTENT_COMPARISON_SEMANTICS_WITHIN_PERIOD`, giving NOT_COMPARABLE.
- **Across periods:** dates are excluded from equality. Two FULL_YEAR semantics are a MATCH only if `annual_length_basis` is equal; otherwise MISMATCH.
- **Mixed or legacy:**
  - one side with period identity and the other without is UNKNOWN, the existing fail-closed rule;
  - two legacy definition-governed observations (both `None`) stay MATCH, as today. Legacy observations can only have been created under the 364–366 rule, and D6 forbids recognizing 363/370 before D2's producer obligations are in force.

The scan's existing "stop at the first unusable prior period" rule then guarantees that a 53-week year is never skipped over, which closes A5.

### 6.4 D4: reverse-DCF consumption

- **Period-identity consistency.** For revenue and diluted shares, every candidate at the resolved period must carry a period-identity record, and all must have identical `period_start`/`period_end`.
  - Differing identities: CONFLICTING_EVIDENCE, with a new typed reason `PERIOD_IDENTITY_CONFLICT`. Every candidate id is kept as evidence.
  - A missing record: INSUFFICIENT_EVIDENCE, with a new reason `MISSING_PERIOD_IDENTITY`.
- **53-week base.** When the snapshot anchor's annual revenue has `annual_length_basis = WEEKS_53`, revenue resolves to the existing `UNSUITABLE_BASIS`, giving INSUFFICIENT_EVIDENCE. Evidence is preserved, no older snapshot is substituted, and no value is adjusted.
- **What can be consumed.** 52-week and calendar bases are consumable as today.
- **Transitional cost.** Until backfill, legacy calendar observations are refused under `MISSING_PERIOD_IDENTITY`. This is the fail-closed price of not inferring identity, and backfill removes it.

### 6.5 D5: TTM construction guard (separate from the TTM-valuation refusal)

For a candidate TTM with fiscal year `[fy_start, fy_end]`, prior comparable period `[fy_start, prior_end]` and current period `[fy_end + 1, current_end]`:

```text
derived_start   = prior_end + 1 day
derived_end     = current_end
derived_elapsed = derived_end - derived_start        (derived inclusive = derived_elapsed + 1)
build the TTM if and only if derived_elapsed ∈ {363, 364, 365, 366}
otherwise: no TTM; record "derived TTM spans N elapsed days (N+1 inclusive)"
```

**Boundaries:** 362 refuse; 363 build (52 weeks); 364–365 build (calendar); 366 build (parity with D1); 367–369 refuse; 370 refuse (53 weeks); 371 or more refuse. All existing TTM checks still apply: period chain closure, agreement of every visible figure, inputs public by the filing's acceptance, and quarter/YTD classification. The TTM record's `annual_length_basis` is derived from `derived_elapsed`.

**Observed (follow-up v2, part D).** Under D1 alone, 9 TTMs derive 370 elapsed / 371 inclusive days; D5 refuses all nine.

| Issuer | Fiscal year (elapsed) | Derived start → end | Elapsed / inclusive |
|---|---|---|---|
| HD | 2018-01-29 → 2019-02-03 (370) | 2018-04-30 → 2019-05-05 | 370 / 371 |
| HD | same | 2018-07-30 → 2019-08-04 | 370 / 371 |
| HD | same | 2018-10-29 → 2019-11-03 | 370 / 371 |
| HD | 2024-01-29 → 2025-02-02 (370) | 2024-04-29 → 2025-05-04 | 370 / 371 |
| HD | same | 2024-07-29 → 2025-08-03 | 370 / 371 |
| HD | same | 2024-10-28 → 2025-11-02 | 370 / 371 |
| JNJ | 2019-12-30 → 2021-01-03 (370) | 2020-03-30 → 2021-04-04 | 370 / 371 |
| JNJ | same | 2020-06-29 → 2021-07-04 | 370 / 371 |
| JNJ | same | 2020-09-28 → 2021-10-03 | 370 / 371 |

The other 53 new TTMs (AAPL 16, HD 20, JNJ 17) derive 363 elapsed days. AAPL builds no TTM across its 53-week year, because its 14-week first quarter (97 days) is OTHER.

**TTM valuation is unaffected.** The existing guard in `ReverseDCFEngine.evaluate` refuses every `REVENUE_TTM` evaluation before any input is resolved, whatever D5 decides.

### 6.6 D6: sequencing

Implementation order, as one slice or two ordered slices:
1. D2 record, repository and producer obligations, plus backfill of existing observations;
2. D3 and D4 enforcement;
3. D1 and D5.

D1 must never be in force without 1 and 2.

## 7. Agreement is not corroboration, and period identities stay visible

- **What equal values establish.** Equal values only show **no value conflict**. They do not establish identical measurement periods, and they do not establish independent corroboration. Today's engines check value equality within a period group, and evidence quality takes the weakest member; neither counts agreeing members. But neither checks period identity: in B, the SMG-shaped pair resolves as one agreeing group.
- **The SMG shape under the joint contract.** Each observation carries its own `ReportedPeriodIdentity`, so the differing starts are visible. The reverse DCF returns CONFLICTING_EVIDENCE (`PERIOD_IDENTITY_CONFLICT`) and Change Discovery NOT_COMPARABLE, **even when the values agree**. Both observations, both records and both source accessions stay retrievable.
- **Common origin.** An issuer's original filing and a later filing's comparative column share one origin, the issuer (§81.5). Agreement between them is never independent corroboration. `source_accession` on each record keeps the origin visible. No consumer may count agreeing members as independent support. Building §81.5's lineage graph is not proposed here.

## 8. Values and meanings preserved

- **Revenue** keeps its reported value for the filer's reported fiscal year (52 or 53 weeks). It is never annualized, and no 52-week equivalent is produced.
- **Diluted shares** keep the reported **weighted average** over the reported period. They are never rescaled, and never treated as an instantaneous count.
  - **Correction to Revision 1:** a weighted average is not "length-neutral", and a 53-week year is not "unaffected". Extending the averaging window changes the average whenever the outstanding count changes.
  - **Example (follow-up v2, part C):** 100 shares outstanding in weeks 1–52 average 100 over 52 weeks. If a buyback leaves 80 outstanding in week 53, the 53-week average is **99.6226**, while the instantaneous count at year end is **80**. With issuance to 120 instead, the 53-week average is 100.3774. Only a constant count gives equal averages.
- **Split-adjusted comparatives** stay as reported, and stay in conflict with the originals.

## 9. Annual comparability and the run-rate effect

A 53-week year contains one more week of activity than a 52-week year. **One week's share of annual revenue is not uniform.** It depends on seasonality (AAPL's extra week falls in its first fiscal quarter, which includes the holiday season, while HD's falls at its fiscal year end), on growth and on changes in operations. No universal company-level adjustment follows from the extra week. HD's own statement that the 53rd week added about $2.5B of net sales (≈1.6% of $159.5B) is an **issuer-specific example**, not a general rate. This is why D3 makes 53-vs-52 comparisons NOT_COMPARABLE and D4 refuses 53-week bases, instead of applying any adjustment.

## 10. Effects on the engine (Revision 1 counterfactual, unchanged)

The counterfactual compared D1 with the current rule, on the same evidence: 13 issuers × 19 dates, with consumers unchanged.

| Effect | Current rule | D1 alone |
|---|---|---|
| Issuer-dates with an anchor | 190 | 247 |
| Evaluation statuses | 198 INSUFFICIENT / 27 NOT_BLOCKED / 22 CONFLICTING | Unchanged |
| AAPL, HD, JNJ | revenue MISSING | Revenue and diluted shares resolve. `NET_DEBT` is MISSING (AAPL, HD) or INCOHERENT_SNAPSHOT (JNJ). |
| Engine-visible annual conflicts at T | 48 | 54 (6 new, none at an anchor) |
| TTM constructions | 330 | 392 (9 at 370 elapsed days) |
| Freshness outcomes, quarter/YTD classification | — | Unchanged |

**Recognition does not make these valuations usable.** It moves the first blocking input to `NET_DEBT`. Under the joint contract, an anchor that is a 53-week year would additionally be refused (D4). The D2–D5 effects are proposed outcomes, not measured behaviour; only A1, A6 and the current-rule column are enforced today.

## 11. Alternatives

| Alternative | Assessment |
|---|---|
| **Joint contract D1–D6** (recommended) | Enforceable comparability and visible period identity. Needs one schema authorization (D2). Transitional fail-closed cost until backfill. |
| Status quo | Safe. Recommended if D2 is not authorized. |
| D1 without provenance | **Unsafe:** the A2 fake comparison and B false agreement. |
| Recognize 363 only | **Unsafe:** a silent two-year comparison (A5), and a stale reverse-DCF anchor for about one year in five or six. |
| Separate metric ids for 53-week years | Same hazards as recognizing 363 only (gap and staleness). Rejected. |
| Optional period fields on `MetricObservation` | Also a schema change, but it alters the core Phase 1 entity behind every metric consumer and store. Heavier than a companion record. |
| Encode length in `MetricDefinition` | Not possible: definitions are per metric id over time, not per period. |
| Range 363–370 | Broader than supported. Rejected. |
| Revision 1's date-chain safeguard | Superseded: D2 makes mis-dated identities visible instead of guessing. |
| Annualize or rescale | Unapproved methodology. Excluded. |

## 12. Acceptance cases (future implementation; all are proposed outcomes)

1. **52-week year** (AAPL FY2024, 2023-10-01 → 2024-09-28): ANNUAL; the record has `elapsed_days` 363 and basis `WEEKS_52`; values are exact.
2. **53-week year** (HD FY2024, 2024-01-29 → 2025-02-02): ANNUAL; record 370, `WEEKS_53`.
3. **Calendar years:** 364 and 365 elapsed days are ANNUAL `CALENDAR_MONTH_YEAR`; 366 is unchanged (ANNUAL `CALENDAR_MONTH_YEAR`).
4. **Rejected spans:** 362, 367, 368, 369, 371 and 340 are OTHER, with a recorded skip, no observation and no record.
5. **Quarter and YTD unchanged:** 90 days QUARTER; 181 YTD_HALF; 272 YTD_THREE_QUARTER; 97, 188 and 279 OTHER.
6. **Instants:** classification is unchanged; the record has kind INSTANT and no start.
7. **Producer atomicity:** every new observation has exactly one record. A replay writes a missing record for an existing observation without altering it. Different content for an existing record is rejected.
8. **Record validation:** each of these is rejected: an end date not equal to `effective_at`; an elapsed mismatch; a kind or basis inconsistent with the dates; a source accession not matching the observation; a `recorded_at` before the observation's.
9. **The reported defect (A2):** 53-week revenue 530 vs 52-week 520 gives Change Discovery NOT_COMPARABLE (`COMPARISON_SEMANTICS_MISMATCH`), with magnitude `None`.
10. **Comparable pairs:** 52 vs 52 weeks is COMPARABLE, and calendar vs calendar (364 vs 365 elapsed) is COMPARABLE.
11. **Legacy:**
    - a prior period without a record against a current period with one is UNKNOWN;
    - two legacy observations (both without records, created under 364–366) stay MATCH;
    - after backfill, the §6.3 rules apply.
12. **No silent gap (A5 shape):** with the 53-week year present, the nearest prior period is that year, giving NOT_COMPARABLE. There is never a comparison with the older 52-week year.
13. **Period-identity variants** (SMG shape; replaces Revision 1's case 9): same end, starts one day apart, equal values.
    - Both observations and both records are stored.
    - The reverse DCF returns CONFLICTING_EVIDENCE (`PERIOD_IDENTITY_CONFLICT`), with both ids kept as evidence.
    - Change Discovery returns NOT_COMPARABLE (period group inconsistent).
    - Agreement is never reported as corroboration, and both source accessions stay visible.
14. **53-week anchor:** the reverse DCF returns INSUFFICIENT_EVIDENCE (`UNSUITABLE_BASIS`) with evidence preserved, and no older snapshot is substituted. A 52-week anchor is consumable.
15. **Missing period identity:** a reverse-DCF input without a record returns INSUFFICIENT_EVIDENCE (`MISSING_PERIOD_IDENTITY`).
16. **Missing net debt:** a 52-week filer with recognized annual inputs but no complete debt representation is still INSUFFICIENT_EVIDENCE. Recognition never makes a valuation usable by itself.
17. **TTM construction guard:**
    - HD-shaped inputs deriving 2024-04-29 → 2025-05-04 (370 elapsed / 371 inclusive) build no TTM, with the reason recorded;
    - a 363-day derived TTM builds, with basis `WEEKS_52`;
    - calendar 364/365 builds;
    - 362 and 367–369 build nothing;
    - an AAPL-shaped 14-week prior quarter builds nothing.
18. **TTM valuation:** an evaluation with `revenue_metric_id = "REVENUE_TTM"` returns INSUFFICIENT_EVIDENCE through the existing guard, unchanged.
19. **Point-in-time:**
    - a record is invisible before its observation's public availability (RESEARCH_AS_OF);
    - a backfilled record is invisible to OPERATIONAL_REPLAY_AS_OF before its own `recorded_at`;
    - classification does not depend on the query time.
20. **No forbidden substitutes:**
    - classification and records are unchanged when `form`, `fy`, `fp` or `frame` is altered or absent;
    - no production consumer parses observation ids or formula text (a test inspects the consumers).
21. **Immutability:** no observation, record, `ExpectationsGap` or `ChangeCandidate` is ever rewritten, and earlier stored outcomes stay as recorded.
22. **Values:** stored values equal the reported values exactly; nothing is annualized, and no weighted average is rescaled.

## 13. Historical cases affected

- **Newly recognized:** all annual revenue and diluted-share facts of AAPL, HD and JNJ, and SMG's 2013-10-K FY2011 facts. No other issuer's facts change class.
- **Existing tests to revise (D7):** `test_unclassifiable_real_duration_is_skipped_never_guessed` (AAPL's 363-day revenue becomes annual; its 97-day quarter must still be skipped) and `InheritedPeriodWindowLimitationTests`.
- **Backfill:** all existing observations gain records; none is altered.
- **Not affected:** the S0b-3 record, #24's outputs and the frozen evaluation artifacts.

## 14. Benefit, failure modes, baseline, validation

- **Benefit.** 52/53-week fiscal years become annual observations carrying explicit period identity. Comparisons and bases that cannot be shown comparable are refused rather than masked.
- **Failure modes:**
  - a 52/53-week transition period or mis-dated tag is recognized, though its identity is recorded and conflicts become visible;
  - transitional refusals before backfill;
  - D1 shipped without D2–D4, which D6 forbids;
  - the change mistaken for usability progress (§10).
- **Simple baseline:** the status quo.
- **Validation (DEVELOPMENT only):** the census, Revision 1's counterfactual, and follow-up v2 parts A–D. Parts A3 and A4 are simulations of the enforcement path through the existing mechanism, not implementations.
- **Hidden-test result:** none. No hidden, VALIDATION or reserve data was accessed.

## 15. Corrections to Revision 1

| Revision 1 statement | Correction |
|---|---|
| D2 "recognize and do not assert comparability" | Not enforceable. Existing consumers compute COMPARABLE 53-vs-52 comparisons (A2). Replaced by D2–D4. |
| Annual comparison described as a future consumer concern | It is a live path in Change Discovery today, for any caller mapping `REVENUE` (§3.4 trace). |
| "An average is length-neutral, so a 53-week year needs no adjustment"; "weighted-average shares are unaffected" | Withdrawn. See §8 and the example. |
| "Agreement corroborates" (Revision 1 §6, §7, case 9) | Equal values establish no value conflict only, not identical periods or independent corroboration. Revised in §7 and case 13. |
| TTM lengths reported as inclusive days only (371) | Each TTM is now stated with its derived start and end and both counts (370 elapsed / 371 inclusive). The guard is defined on elapsed days (§6.5), separately from the unchanged TTM-valuation refusal. |
| "A 53-week base about 1–2% above a 52-week run-rate" | Qualified. There is no universal adjustment, and HD's ≈1.6% is issuer-specific (§9). |
| "No schema change" for the recommended path | Recognition itself needs none, but the safe contract needs D2, a new persisted record that requires schema authorization. |

## 16. Decision

Pending owner review. D1–D8 are unapproved.
