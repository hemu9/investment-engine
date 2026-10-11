# METHOD CHANGE RFC — Annual-Period Recognition in 52/53-Week Fiscal Calendars

**Status:** PROPOSED, Revision 3 (2026-10-10). This is a design and evidence proposal only. **D1–D10 are unapproved.** Implementation requires owner approval of the joint contract (§6), including a **schema authorization** for D3 and approval of the new persisted source data in D2. No production code, existing test, `ENGINE_SPEC.md`, historical checkpoint, persisted schema or frozen evaluation artifact changes in this PR.

**Revision history.**
- **Revision 1** (`1dc33e4`) and **Revision 2** (`5a4ed8a`) are preserved in git history.
- **Evidence is appended, never rewritten:**
  - v1 `evidence.json`: census, representative years, filing text, counterfactual;
  - v2 `followup_v2.json`: the Change Discovery reproduction (−1.8868%), the SMG-shaped agreement case, the weighted-average example, and the nine oversized TTMs;
  - v3 `followup_v3.json`: current-behaviour reproductions of source binding, unit flattening, TTM provenance and revenue/share period mismatch.
- **Revision 3 resolves five contract gaps:**
  - missing identity and lookup bypass;
  - source verification and backfill;
  - TTM validation;
  - revenue/share coherence;
  - neutral length classes and the comparison matrix.

  §16 lists every correction.

**Scope.** This RFC covers the classification of annual duration facts in production's SEC XBRL ingestion, and the source-binding, provenance and consumer contract that recognizing them requires. It is a proposed **classification change**: today's 364–366-day window is an approved, tested contract, not a bug. Q1 stays closed. Q2–Q6 and the remaining Q7 items stay pending, #20 stays draft, TTM valuation stays disabled, and S0c, S0d and S1–S8 stay gated. Approval would not pass the S0 gate.

**Labels.**
- **Enforced today** marks current production behaviour; the diagnostics reproduce it.
- **Today's consumers under D1** marks a reproduction of the existing consumers running with the candidate classifier (diagnostic only).
- **Proposed** marks an outcome of this contract. Nothing proposed is implemented.

## Decision table (Revision 3)

One recommended contract: **D1–D8 together**, staged as D8 specifies. If D3's schema authorization or D2's source-data approval is withheld, the recommendation is the **status quo**. No recognition variant without verified period identity is safe (§5).

| # | Decision | Recommendation | Approval needed |
|---|---|---|---|
| D1 | Annual-span set: ANNUAL if and only if `end − start` ∈ {363, 364, 365, 366, 370} | Candidate; only with D2–D8 | — |
| D2 | **Source binding:** for each covered XBRL fact, persist one content-addressed `SourceChunk` holding the canonical fact text, and set the observation's existing `source_chunk_id`/`source_content_hash` (§6.2) | Adopt | **New persisted data in existing types** (no new type) |
| D3 | **`ReportedPeriodIdentity`:** a typed, append-only record in two variants (FACT duration, DERIVED TTM), with exact coverage and separate structural, source and TTM validation (§6.3) | Adopt | **Schema authorization: a new record type and repository** |
| D4 | **Engine-enforced consumer rules:** a governed-observation predicate on typed fields. Change Discovery and the reverse DCF enforce identity themselves, so no lookup or constructor default can bypass them. Revenue/share coherence; overrides (§6.4). | Adopt | Code-contract and methodology approval (this RFC) |
| D5 | **Neutral annual length classes, comparison matrix and base policy** (§6.5) | Adopt; matrix pending approval | Methodology approval |
| D6 | **TTM construction guard:** build only if derived elapsed days ∈ {363, 364, 365, 366}; TTM records validated against typed inputs (§6.3.3, §6.6) | Adopt | — |
| D7 | **Write boundary, verified attach and legacy policy** (§6.7) | Adopt | — |
| D8 | **Sequencing:** stage 1 = D2, D3, D4, D7 with today's classifier; stage 2 = D1, D5, D6. D1 never earlier. | Adopt | — |
| D9 | Revise the two existing tests that pin 363 days as OTHER; add the §12 acceptance tests | Approve with D1 | — |
| D10 | Keep accepting 366 days as ANNUAL for recognition; drop Revision 1's date-chain safeguard | Adopt | — |

## 1. Reading and inspection

- **Documents:**
  - `docs/ENGINE_SPEC.md` in full, especially §3.1–§3.4, §19, §24–25, §65, §77, §81.4 and §81.5;
  - `docs/IMPLEMENTATION_PLAN.md` §10;
  - `docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md` §4–§5 and §8;
  - `docs/S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md` §11.7 and §13.
- **Code:**
  - `point_in_time/market_data.py`: classification, routing, unit flattening in `_facts_for`, the per-accession placeholder `SourceDocument`, inconsistent-duplicate handling, TTM construction and `NET_DEBT`;
  - `point_in_time/documents.py`: `SourceDocument`, `SourceChunk` and `RawDocumentContent`;
  - `point_in_time/metrics.py`: `MetricObservation`, `DerivationInfo`, and `_validate_provenance` (chunk link and hash checks);
  - `expectations/reverse_dcf.py`: `_resolve_group`, the S0b-2 anchor, the overrides, and `_ResolutionReason` (including `UNSUITABLE_BASIS` and `INCOHERENT_SNAPSHOT`);
  - `change_discovery/discovery_engine.py` and `comparison_semantics.py`;
  - `research/document_derived_facts.py`;
  - `orchestration/daily_engine.py`.

## 2. Problem: the current contract, as enforced today

`_classify_duration_kind(start, end)` uses elapsed days (`end − start`):

| Kind | Elapsed days |
|---|---|
| QUARTER | 89–92 |
| YTD_HALF | 180–183 |
| YTD_THREE_QUARTER | 271–275 |
| ANNUAL | **364–366** |
| OTHER | everything else, skipped with a reason |

52-week years (363 elapsed) and 53-week years (370) are deliberately OTHER, and two tests pin this. 52/53-week filers have no annual observations and no snapshot anchor: AAPL, HD and JNJ on all 57 issuer-dates in the S0b-3 measurement.

## 3. Evidence

All evidence is DEVELOPMENT only, read through RESEARCH_AS_OF with #24's conservative availability bound. No VALIDATION or reserve evidence was accessed.

### 3.1 Representative fiscal years (v1)

| Issuer | Accession | Filed (bound) | API acceptance (UTC) | Start → end | Elapsed / inclusive |
|---|---|---|---|---|---|
| AAPL | `0000320193-23-000106` | 2023-11-03 | 2023-11-03T02:08:27Z | 2022-09-25 → 2023-09-30 | 370 / 371 |
| AAPL | `0000320193-24-000123` | 2024-11-01 | 2024-11-01T14:01:36Z | 2023-10-01 → 2024-09-28 | 363 / 364 |
| HD | `0000354950-25-000085` | 2025-03-21 | 2025-03-20T22:36:42Z | 2024-01-29 → 2025-02-02 | 370 / 371 |
| HD | `0000354950-24-000062` | 2024-03-13 | 2024-03-13T20:31:59Z | 2023-01-30 → 2024-01-28 | 363 / 364 |
| JNJ | `0000200406-21-000008` | 2021-02-22 | 2021-02-22T21:36:14Z | 2019-12-30 → 2021-01-03 | 370 / 371 |
| JNJ | `0000200406-25-000038` | 2025-02-13 | 2025-02-13T21:07:39Z | 2024-01-01 → 2024-12-29 | 363 / 364 |

Bounds are 23:59:59 at −05:00 on the filing date.

### 3.2 Filing text (v1)

- **AAPL:** "fiscal year is the 52- or 53-week period that ends on the last Saturday of September … fiscal year 2023 spanned 53 weeks".
- **HD:** "fiscal 2024 Fiscal year ended February 2, 2025 (includes 53 weeks)"; "The 53rd week in fiscal 2024 added approximately $2.5 billion of net sales".
- **JNJ:** "Normally each fiscal year consists of 52 weeks, but every five or six years the fiscal year consists of 53 weeks … as was the case in fiscal year 2020".

### 3.3 Census (v1)

- **AAPL, HD and JNJ:** only 363- and 370-day spans, in unbroken chains.
- **SMG:** one FY2011 reported as 2010-10-01 → 2011-09-30 (364 days) in its 2011/2012 10-Ks, and as 2010-10-02 → 2011-09-30 (363 days) in its 2013 10-K, with equal diluted values.
- **The others:** 364 and 365 days only.

### 3.4 Reproductions (v2, v3)

| Case | Label | Result |
|---|---|---|
| A1 | Enforced today | 53-week 530 and 52-week 520 are both skipped; Change Discovery returns INSUFFICIENT_EVIDENCE |
| A2 | Today's consumers under D1 | Change Discovery returns **COMPARABLE, −1.8868%** (constant revenue per week) under `definition_governed_only` and under production's `comparison_semantics_lookup` |
| A3 / A4 | Simulation | Typed period semantics through the existing mechanism give NOT_COMPARABLE, and a one-sided absence gives UNKNOWN |
| A5 | Today's consumers, 363 only | A silent two-year comparison, COMPARABLE +4.0% |
| A6 | Enforced today | Calendar years: COMPARABLE |
| B | Today's consumers under D1 | The SMG shape (same end, starts one day apart, equal values) resolves as one agreeing group |
| D | Today's producer under D1 | 9 TTMs derive 370 elapsed / 371 inclusive days |
| E | Enforced today | The XBRL `SourceDocument` holds only a placeholder (`"SEC XBRL-tagged filing, accession …, CIK …"`). The observation has `source_chunk_id = None`. No start, concept or unit is stored anywhere. |
| F | Enforced today | **Unit arrays are flattened.** USD and EUR facts for one concept and period get the same observation id. A differing EUR value is skipped as an "inconsistent duplicate", marked unusable only for derivations, while the reverse DCF resolves the stored value. An equal value collapses silently. Which unit is stored depends on array order. |
| G | Today's producer under D1 | A TTM's `DerivationInfo` holds `input_observation_ids`, `methodology_version` and `formula` only, with **no typed roles**. Its derived span 2024-12-29 → 2025-12-27 (363 elapsed) **classifies as ANNUAL**. |
| H | Today's consumers under D1 | 363-day revenue (start 2025-01-02) and 364-day shares (start 2025-01-01), both ending 2025-12-31, **both resolve at one anchor**; starts are never compared. |

## 4. What dates establish, what needs filing evidence, and what stays unknown

| Question | Dates alone | Filing evidence | Remains unknown |
|---|---|---|---|
| Exact period identity | **Yes** | — | — |
| Elapsed length, and whether it is a whole number of weeks | **Yes** | — | — |
| That the period is the filer's fiscal year, or the calendar it follows | No | Cover page, fiscal-calendar note | Per fact |
| Where an extra week falls and how large it is | No | Text, sometimes | Usually |
| A transition period or mis-dated tag of a supported length | No | Text, and the 10-KT form for the report (not the fact) | Yes |
| That equal values describe the same period, or are independent | No | — | Yes (§7) |

The proposed **length classes are classifications of elapsed days only** (§6.5). They are not fiscal-calendar facts. The filing form, `fy`, `fp` and `frame` never substitute for fact-period identity.

## 5. Which uses can proceed together

| Use | Enforced today | Without verified period identity (D1 alone) | Proposed joint contract |
|---|---|---|---|
| Recognition | 364–366 only | **Unsafe:** A2, B, H | Safe in stage 2, after stage 1 |
| Reverse-DCF consumption | Calendar bases | B and H are accepted silently, and a 53-week base would be consumed | Governed inputs need verified identity. Within-group and cross-input identities must match. A 53-week base is refused. |
| Annual comparison | 364/365/366 mutually comparable | **Unsafe:** A2, and A5 when recognizing 363 only | Engine-enforced matrix (§6.5). Missing identity is UNKNOWN for both sides. |
| TTM construction | Calendar-length FY inputs | 371-day TTMs (D) | Guarded (D6); records validated against typed inputs |
| TTM valuation | Refused | Refused | **Refused, unconditionally and unchanged** |

**Blocked under every option:**
- TTM valuation;
- reverse-DCF use of a 53-week base;
- cross-class annual comparisons;
- consumption of any governed observation without verified identity;
- annualization and share rescaling.

## 6. Proposed joint contract

### 6.1 D1: recognition rule (stage 2)

> A duration fact is `ANNUAL` if and only if its elapsed days ∈ **{363, 364, 365, 366, 370}**. Quarter and YTD windows are unchanged. Every other span stays `OTHER`, skipped with a reason.

| Elapsed days | Enforced today | Proposed |
|---|---|---|
| 363 | OTHER | ANNUAL, class `ELAPSED_363` |
| 364, 365 | ANNUAL | ANNUAL, class `ELAPSED_364_365` |
| 366 | ANNUAL | ANNUAL, class `ELAPSED_366` (D10) |
| 370 | OTHER | ANNUAL, class `ELAPSED_370` |
| 362 or fewer, 367–369, 371 or more | OTHER | OTHER |
| 90, 181, 272 (13 / 26 / 39 weeks) | QUARTER / YTD | unchanged |
| 97, 188, 279 (14 / 27 / 40 weeks) | OTHER | unchanged |

### 6.2 D2: source binding (new persisted data in existing types)

**Problem (E, F).** The stored source is a per-accession placeholder, `MetricObservation` has no start, concept or unit, and units are flattened. Nothing persisted today can verify a period identity.

**Proposed binding.** For every covered FACT (§6.3.1), the producer persists one `SourceChunk`, an existing type:

```text
chunk_id               "XBRL-FACT-" + sha256(canonical_fact_text)      (content-addressed)
document_version_id    the observation's own source document (the filing's SEC_XBRL_FILING version)
locator                informational only, never parsed:
                       "SEC companyconcept {taxonomy}:{concept} units[{unit}]"
raw_text               canonical_fact_text (below); content_hash per the existing SourceChunk rule
publicly_available_at  = the filing's availability bound (the observation's own)
ingested_at, recorded_at
```

**`canonical_fact_text`** is UTF-8 JSON with sorted keys and separators `(",", ":")`, containing exactly:
- `taxonomy`, `concept`, `unit` (the units-array key the fact was read from);
- `start` (null for instants), `end`;
- `val` (the original JSON number token, as a string);
- `accn`, `form`, `filed`, `fy`, `fp`, `frame` (null if absent).

The observation sets its existing `source_chunk_id` and `source_content_hash` to this chunk. `MetricObservationRepository.add()` already verifies that the chunk exists, belongs to the observation's `source_id` and matches the hash.

**What this is not.** It is not a new record type. It is new persisted data and a producer change, and it needs approval. The chunk records the fact **as retrieved in that run**: a content-addressed source version for observations created from it. It is never presented as an earlier retrieval's version.

**Residual (stated, not hidden).** The filing `SourceDocument` has no typed accession field. The chunk-to-document link is verified, but that the document belongs to the chunk's `accn` rests on the producer's construction. Adding a typed accession to the document would be a further schema proposal and is not made here.

### 6.3 D3: `ReportedPeriodIdentity` (schema authorization required)

#### 6.3.1 Exact coverage

| Covered | Not covered |
|---|---|
| FACT observations from the XBRL producer with `metric_id` ∈ {`REVENUE`, `REVENUE_QUARTERLY`, `REVENUE_YTD_HALF`, `REVENUE_YTD_THREE_QUARTER`, `DILUTED_SHARES_OUTSTANDING`, `DILUTED_SHARES_OUTSTANDING_QUARTERLY`} | **Instants** (debt and cash components): `effective_at` fully identifies an instant's date, so no record is written, and a record submitted for one is rejected |
| DERIVED `REVENUE_TTM` | `NET_DEBT` (DERIVED from instants) |
| | Observations from any other producer (document-derived facts, fixtures) |

#### 6.3.2 Schema

```text
ReportedPeriodIdentity                    append-only, immutable, at most one per observation_id
  period_identity_id                      "PERIOD-" + observation_id (permanent)
  observation_id                          exact get() must resolve
  variant                                 closed: FACT_DURATION | DERIVED_TTM
  period_kind                             FACT_DURATION: QUARTER | YTD_HALF | YTD_THREE_QUARTER | ANNUAL
                                          DERIVED_TTM: TTM
  period_start, period_end                dates
  elapsed_days                            period_end - period_start
  annual_length_class                     closed: ELAPSED_363 | ELAPSED_364_365 | ELAPSED_366 | ELAPSED_370;
                                          required if and only if period_kind in {ANNUAL, TTM}; a classification
                                          of elapsed days, not a fiscal-calendar fact
  classification_rule_id/version          e.g. "S0B_PERIOD_CLASSIFICATION" / "2"
  -- FACT_DURATION only --
  source_chunk_id, source_content_hash    must equal the observation's own
  source_taxonomy, source_concept, source_unit, source_accession
  -- DERIVED_TTM only --
  ttm_fiscal_year_observation_id          typed roles (DerivationInfo carries no roles)
  ttm_prior_comparable_observation_id
  ttm_current_observation_id
  publicly_available_at                   = the observation's own                -> RESEARCH_AS_OF
  ingested_at, recorded_at                >= the observation's (and chunk's/inputs') -> OPERATIONAL_REPLAY_AS_OF
```

**Repository:**
- `add(record)` runs the full validation below and writes nothing on any failure.
- `get(observation_id, as_of, mode)` returns the record only if `timestamp_for_mode(record, mode) ≤ as_of`.

#### 6.3.3 Validation

| | **FACT_DURATION: structural** (no source access) | **FACT_DURATION: source verification** | **DERIVED_TTM** (typed inputs only; formula text is never read) |
|---|---|---|---|
| 1 | The observation exists, is FACT, and its metric is covered | `source_chunk_id`/`source_content_hash` are non-null and equal the observation's | The observation exists, is DERIVED, has `metric_id = REVENUE_TTM`, and has a derivation |
| 2 | `period_end` = the `effective_at` date; `period_start` < `period_end` | The chunk exists, its `document_version_id` = the observation's `source_id`, and that document's `source_type` = `SEC_XBRL_FILING` | The three role ids are distinct, and their set equals `derivation.input_observation_ids` (exactly three) |
| 3 | `elapsed_days` = `period_end − period_start` | The canonical fact parsed from the chunk's **raw_text** (the bound source, not an identifier) has `start`, `end`, `taxonomy`, `concept`, `unit` and `accn` equal to the record's fields | Each role input has a FACT_DURATION record that passed full source verification, visible at the TTM's `publicly_available_at` (research), with `recorded_at` ≤ the TTM's `recorded_at` (operational) |
| 4 | `period_kind` = the classifier's result for (start, end) under the named rule version, and ≠ OTHER | `float(val)` = the observation's `reported_value` | Roles: the fiscal year is ANNUAL. The prior and current inputs have the same kind ∈ {QUARTER, YTD_HALF, YTD_THREE_QUARTER}. |
| 5 | Routing is consistent: `REVENUE`/`DILUTED_SHARES_OUTSTANDING` ↔ ANNUAL; `*_QUARTERLY` ↔ QUARTER; `REVENUE_YTD_*` ↔ its YTD kind | The metric family is consistent with the concept (revenue concepts ↔ revenue metrics; the diluted concept ↔ diluted metrics) | Chain closure: prior start = fiscal-year start, and current start = fiscal-year end + 1 day |
| 6 | `annual_length_class` is consistent with `elapsed_days` (ANNUAL only) | — | Derived dates: `period_start` = prior end + 1 day; `period_end` = current end = the `effective_at` date; `elapsed_days` = end − start ∈ {363, 364, 365, 366} (D6); the class follows from elapsed days. The classifier is **not** applied: a 363–366-day TTM would classify ANNUAL (G), so its kind comes from the variant. |
| 7 | Timestamps are aware; `publicly_available_at` = the observation's; `recorded_at` ≥ the observation's and the chunk's | — | All three inputs have the same concept and unit |
| 8 | — | — | Arithmetic: `reported_value` = fiscal year − prior + current (production's float arithmetic) |
| 9 | — | — | Visibility: the TTM's `publicly_available_at` = the maximum of the inputs' |

Any failure means **no record is written**, and the reason is recorded. Re-adding identical content is an idempotent no-op. Different content for an existing `observation_id` is rejected and never overwrites.

**Current limitation.** The producer's in-run "inconsistent duplicate" marking is not persisted, so TTM validation cannot independently confirm that an input was not so marked. Under D2 an inconsistent duplicate has a different chunk and fails source check 1 against the stored observation, so it cannot be attached (§6.7).

### 6.4 D4: engine-enforced consumer rules (no bypass)

**Governed predicate.** It uses typed fields only and lives in `point_in_time`:

```text
requires_period_identity(observation, documents) =
    (observation.category is FACT and observation.metric_id ∈ covered FACT metrics
     and documents.get_version(observation.source_id).source_type == "SEC_XBRL_FILING")
 or (observation.category is DERIVED and observation.metric_id == "REVENUE_TTM")
```

Unrelated definition-governed observations (other source types, other producers, test fixtures) are **not governed**, and their behaviour is unchanged.

**Enforcement lives in the engines, not in the lookup.**
- `ChangeDiscoveryEngine` and `ReverseDCFEngine` each gain an optional `period_identities` repository.
- For a governed observation, the engine resolves identity itself, at the evaluation's own `as_of` and mode.
- If the repository is absent (`None`), or no visible verified record exists, **the identity is missing**. A constructor default therefore cannot bypass enforcement.
- The caller's `ComparisonSemanticsLookup` (including `definition_governed_only`, or any lookup returning `None`) is consulted **only for non-governed observations**. A lookup that returns semantics for a governed observation does not override the engine; a mismatch with the engine-resolved identity is UNKNOWN.
- Updating orchestration's lookup is therefore neither necessary nor sufficient: enforcement holds for every caller that can construct either engine.

**Change Discovery (governed observations):**
- **Current period:** every member needs a visible verified identity. A missing identity (one member or all) gives UNKNOWN (`PERIOD_IDENTITY_MISSING`): there is **no MATCH exception for two missing records**. Members must have identical `period_start`, `period_end`, `period_kind` and `source_unit`; differences give NOT_COMPARABLE (`INCONSISTENT_PERIOD_IDENTITY_WITHIN_PERIOD`). Agreeing values do not waive this. A group mixing governed and non-governed members gives UNKNOWN.
- **Prior periods:** the same checks apply. The scan stops at the first unusable prior period, as today, so a 53-week year is never skipped over (A5). Across periods, kinds and units must be equal, and ANNUAL periods follow the §6.5 matrix.

**Reverse DCF** (revenue and diluted shares, when repository-resolved):
- **Missing identity** for any candidate: INSUFFICIENT_EVIDENCE, new reason `MISSING_PERIOD_IDENTITY`.
- **Differing identities within a group** (including the SMG shape with equal values): CONFLICTING_EVIDENCE, new reason `PERIOD_IDENTITY_CONFLICT`, with all candidate ids kept.
- **Cross-input coherence.** If both groups are individually consistent but revenue's (start, end) ≠ shares' (start, end) with the same end (case H: 363-day revenue, 364-day shares), the result is INSUFFICIENT_EVIDENCE through the existing `INCOHERENT_SNAPSHOT`, with a period-start note. Both groups' ids are kept as evidence. No older anchor is chosen and no representative is preferred.
- **Base policy** (§6.5): an `ELAPSED_370` revenue anchor gives `UNSUITABLE_BASIS`, and so INSUFFICIENT_EVIDENCE. `ELAPSED_363` and `ELAPSED_364_365` are consumable; `ELAPSED_366` is consumable pending D5.
- **Overrides.** An overridden input is an assumption and carries no period identity. The cross-input check applies only among repository-resolved governed inputs. With one duration input overridden, the other input's own group checks (missing, conflict, base) still apply in full, and the override neither satisfies nor waives them. No identity is recorded or implied for an override. `NET_DEBT` is not governed and stays resolved at the anchor's end date, as today.

### 6.5 D5: neutral length classes, comparison matrix and base policy (pending approval)

The classes classify elapsed days only: `ELAPSED_363` (exactly 52 whole weeks), `ELAPSED_364_365`, `ELAPSED_366` and `ELAPSED_370` (exactly 53 whole weeks). They assert no fiscal calendar.

**Proposed annual comparison matrix** (Change Discovery, across periods):

| current \ prior | 363 | 364/365 | 366 | 370 |
|---|---|---|---|---|
| **363** | COMPARABLE | NOT_COMPARABLE | NOT_COMPARABLE | NOT_COMPARABLE |
| **364/365** | NOT_COMPARABLE | COMPARABLE (as today) | NOT_COMPARABLE (**change**: today MATCH) | NOT_COMPARABLE |
| **366** | NOT_COMPARABLE | NOT_COMPARABLE (**change**) | NOT_COMPARABLE | NOT_COMPARABLE |
| **370** | NOT_COMPARABLE | NOT_COMPARABLE | NOT_COMPARABLE | COMPARABLE |

**Rationale.**
- 364 vs 365 keeps today's accepted one-day calendar and leap variation.
- 366 days is recognized but corresponds to no regular year, so it is compared with nothing; no case is observed.
- 363 vs 364/365 occurs only at a fiscal-calendar change, where comparability is not established.
- 370 is compared only with 370.

**Alternative for 366:** keep today's MATCH with 364/365.

**Base policy (reverse DCF):** 363 and 364/365 are consumable; 370 is refused; 366 is consumable as today, with refusal as the alternative.

### 6.6 D6: TTM construction guard (separate from the TTM-valuation refusal)

```text
derived_start   = prior_comparable_end + 1 day
derived_end     = current_end
derived_elapsed = derived_end - derived_start          (inclusive = derived_elapsed + 1)
build if and only if derived_elapsed ∈ {363, 364, 365, 366}; otherwise no TTM, recording
"derived TTM spans N elapsed days (N+1 inclusive)"
```

**Boundaries:** 362 refuse; 363–366 build; 367–369 refuse; 370 refuse; 371 or more refuse. Existing TTM checks all remain. The nine oversized TTMs (v2 part D) all derive 370 elapsed / 371 inclusive days, for example HD 2024-04-29 → 2025-05-04; D6 refuses all nine.

A built TTM gets a DERIVED_TTM record (§6.3.3). **TTM valuation stays refused** by the existing guard, which runs before any input is resolved, independent of D6.

### 6.7 D7: write boundary, verified attach and legacy policy

**Write sequence per covered fact:**
1. The producer constructs the document (existing, per accession), the fact chunk, the observation and the record in memory.
2. It runs the **same pure validators** that the repositories' `add()` will run: structural checks, source verification against the in-memory chunk, and TTM validation against the in-memory input records.
3. Any failure: **nothing for that fact is written**, and the reason is recorded.
4. Otherwise it writes in this order: document (idempotent), chunk, observation (`add()` verifies the chunk link and hash), record.

**What "both written or neither" means.** There is no cross-repository transaction. A crash or failure between the observation write and the record write leaves an observation without a record. Every governed consumer refuses such an observation (§6.4). The guarantee is therefore: **no governed observation is ever consumed without a verified record**. That is a consumption guarantee, not storage atomicity. Repair is only through verified attach.

**Verified attach** (re-ingestion of an existing observation) is permitted only if:
- the existing observation already references a fact chunk (`source_chunk_id` and `source_content_hash`); and
- the record passes full source verification **against that stored chunk**.

A newly retrieved fact is never used to identify an existing observation. If the new retrieval's canonical fact differs from the stored chunk, the attach is **refused** (recorded), and the observation stays without a record.

**Legacy observations.** Every observation ingested before D2 has `source_chunk_id = None` and only the placeholder document. Its start, concept and unit **cannot be verified** from stored records. Therefore:
- it is **never attached**; it stays without identity, and governed consumers refuse it;
- re-ingestion into the **same** store cannot replace it: the observation ids are identical, and a parallel claim would leave the legacy member in the group, so the group is refused;
- **migration** means ingesting under the bound producer into a **new repository instance**, explicitly bound to that retrieval. The legacy store is preserved and never mutated;
- not every legacy observation is recoverable: periods SEC no longer serves, or now serves differently, have no verifiable original version.

**Stage-1 cost.** Once D4 is in force, existing stores' governed XBRL observations, including calendar filers', are refused until a bound store exists. This is the fail-closed price of not inferring identity from code age.

### 6.8 D8: sequencing

- **Stage 1:** D2, D3, D4 and D7, with **today's classifier**. No new periods are recognized. Records exist only for 364–366-day annuals, quarters and YTDs, and calendar-length TTMs. The matrix's only stage-1 effect is on 366 days, of which there are no observed cases.
- **Stage 2:** D1, D5 and D6.
- D1 must never be in force without stage 1.

## 7. Agreement is not corroboration; identities stay visible

- **What equal values establish.** Equal values only establish the absence of a value conflict. They do not establish identical periods or independent corroboration. Today's engines check values but not periods (B, H). Under D4, differing identities are CONFLICTING_EVIDENCE (reverse DCF) or NOT_COMPARABLE (Change Discovery) even when values agree. Every observation, record and chunk stays retrievable.
- **Common origin.** An original filing and a later comparative column share one origin, the issuer (§81.5). Agreement between them is never independent corroboration. `source_accession` and the chunk keep the origin visible, and no consumer may count agreeing members as independent support. §81.5's lineage graph is not proposed here.

## 8. Values and meanings preserved

- **Revenue:** the reported value for the reported fiscal year. It is never annualized.
- **Diluted shares:** the reported **weighted average** over the reported period. It is never rescaled, and never treated as an instantaneous count.
- **Weighted averages are not length-neutral.** With 100 shares outstanding in weeks 1–52 and 80 in week 53, the 53-week average is 99.6226, while the year-end count is 80. With 120 in week 53, the average is 100.3774. Only a constant count gives equal averages.

## 9. Run-rate effect

One week's share of annual revenue depends on seasonality, growth and operations, so no universal adjustment follows from a 53rd week. HD's statement that its 53rd week added about $2.5B (≈1.6% of $159.5B) is an **issuer-specific example**. Hence the NOT_COMPARABLE and refusal rules, instead of an adjustment.

## 10. Effects measured so far

These are from the v1 counterfactual: D1 with today's consumers, 13 issuers × 19 dates.

| Effect | Enforced today | Today's consumers under D1 |
|---|---|---|
| Anchors | 190 | 247 |
| Evaluation statuses | 198 INSUFFICIENT / 27 NOT_BLOCKED / 22 CONFLICTING | Unchanged |
| AAPL, HD, JNJ | revenue MISSING | `NET_DEBT` blocks (MISSING or INCOHERENT_SNAPSHOT) |
| TTMs | 330 | 392 (9 at 370 elapsed) |

**Recognition does not make these valuations usable.** The joint contract's effects (§6) are proposed outcomes and are not measured. Stage 1 would add refusals of legacy observations (§6.7).

## 11. Alternatives

| Alternative | Assessment |
|---|---|
| **Joint contract D1–D8, staged** (recommended) | Verified identity, enforcement that cannot be bypassed, explicit legacy refusal. Needs D2 approval and D3 schema authorization. |
| Status quo | Safe. Recommended if D2 or D3 is not approved. |
| D1 without verified identity | **Unsafe:** A2, B, H. |
| Recognize 363 only, or separate ids for 53-week years | **Unsafe:** A5, and stale anchors. |
| Identity record without source binding | Structural checks only: the start, concept and unit could not be verified (E, F). Rejected. |
| Enforcement only via orchestration's lookup | Bypassable by any caller passing `definition_governed_only`. Rejected. |
| Period fields on `MetricObservation` | A schema change to the core entity behind every store and consumer. Heavier. |
| Infer legacy identity from code version, observation ids or a fresh retrieval | Prohibited: identity is never inferred. |
| Annualize or rescale | Unapproved. Excluded. |

## 12. Proposed acceptance cases (all are proposed outcomes)

### Recognition and records

1. **52-week year** (AAPL FY2024, 2023-10-01 → 2024-09-28): ANNUAL, with a FACT_DURATION record of 363 elapsed days, class `ELAPSED_363`, and a verified chunk.
2. **53-week year** (HD FY2024, 2024-01-29 → 2025-02-02): ANNUAL, `ELAPSED_370`.
3. **Calendar years:** 364 and 365 days are `ELAPSED_364_365`; 366 days is ANNUAL `ELAPSED_366`.
4. **Rejected spans:** 362, 367–369, 371 and 340 days are OTHER, with no observation, chunk or record.
5. **Quarter and YTD unchanged:** 90, 181 and 272 days classify as today; 97, 188 and 279 stay OTHER.
6. **Instants:** no record is written, and one submitted is rejected. `NET_DEBT` is unchanged.
7. **Coverage:** a record for an uncovered observation (another producer's, or a fixture's) is rejected.

### Source verification

8. **Correct binding:** the canonical fact chunk exists, its hash equals the observation's `source_content_hash`, and the record verifies.
9. **Incorrect source metadata:** each of these is rejected, and no record is written:
   - a record whose start, end, concept, unit or accession differs from the chunk's canonical fact;
   - a record whose `source_content_hash` differs from the observation's;
   - a chunk that belongs to another document;
   - a canonical `val` that does not equal `reported_value`.
10. **Structural failures:** each of these is rejected: `period_end` ≠ `effective_at`; an elapsed mismatch; a kind not equal to the classifier's result; inconsistent routing; an inconsistent class; `recorded_at` before the observation's.

### Write boundary and legacy

11. **Pre-write validation:** a fact whose record would fail validation writes nothing, neither chunk, observation nor record.
12. **Interrupted write:** an observation present without its record is refused by both engines (`PERIOD_IDENTITY_MISSING` / `MISSING_PERIOD_IDENTITY`).
13. **Unverifiable backfill:**
    - a legacy observation (`source_chunk_id = None`) cannot be attached and stays missing;
    - a fresh retrieval whose canonical fact differs from a stored chunk is refused;
    - an identical fresh retrieval of a chunk-bound observation attaches.

### Missing records and lookup bypass

14. **Both records missing (Change Discovery):** two governed periods without records give UNKNOWN (`PERIOD_IDENTITY_MISSING`), never MATCH.
15. **Both records missing (reverse DCF):** governed revenue and shares without records give INSUFFICIENT_EVIDENCE (`MISSING_PERIOD_IDENTITY`).
16. **Lookup bypass:** with `definition_governed_only`, with a lookup returning `None` for everything, and with `period_identities=None`, governed observations are still enforced (UNKNOWN / INSUFFICIENT_EVIDENCE). A lookup supplying semantics for a governed observation cannot produce COMPARABLE without a matching verified record.
17. **Unrelated observations:** non-governed definition-governed observations (other source types) behave exactly as today, including MATCH for both `None`.

### Comparisons

18. **The reported defect (A2):** 53-week 530 vs 52-week 520 gives NOT_COMPARABLE, with magnitude `None`.
19. **Matrix:** 363 vs 363 and 370 vs 370 COMPARABLE; 364 vs 365 COMPARABLE; 363 vs 364 NOT_COMPARABLE; 366 vs 365 NOT_COMPARABLE (as proposed, pending D5).
20. **No silent gap (A5):** the nearest prior period is the 53-week year, giving NOT_COMPARABLE, never a comparison with the older year.
21. **Period variants (SMG shape, equal values):** both records are stored. The reverse DCF returns CONFLICTING_EVIDENCE (`PERIOD_IDENTITY_CONFLICT`) with both ids; Change Discovery returns NOT_COMPARABLE. There is no corroboration claim, and both accessions stay visible.
22. **Units:**
    - two governed observations at one period whose verified `source_unit` differs (for example, two revenue-family concepts tagged in different units) give NOT_COMPARABLE in Change Discovery and CONFLICTING_EVIDENCE in the reverse DCF;
    - in the case-F shape (two unit arrays producing one observation id), the second fact's chunk differs from the stored one, so it is never attached, and the refusal is recorded.

### Reverse DCF

23. **Revenue/shares mismatch (H):** 363-day revenue and 364-day shares with the same end give INSUFFICIENT_EVIDENCE (`INCOHERENT_SNAPSHOT`, period start), with both groups' ids. No older anchor is used and no representative is chosen.
24. **Override interaction:** with shares overridden, a revenue group with a conflicting identity is still CONFLICTING_EVIDENCE, and a revenue group without a record is still INSUFFICIENT_EVIDENCE. The override creates no identity.
25. **53-week anchor:** INSUFFICIENT_EVIDENCE (`UNSUITABLE_BASIS`). A 52-week anchor is consumable.
26. **Missing net debt:** a 52/53-week filer with verified annual inputs but no complete debt representation is still INSUFFICIENT_EVIDENCE. Recognition never makes a valuation usable by itself.

### TTM

27. **Valid TTM record** (G shape): roles = the fiscal year (2024-09-29 → 2025-09-27), prior Q1 (2024-09-29 → 2024-12-28) and current Q1 (2025-09-28 → 2025-12-27). Derived dates 2024-12-29 → 2025-12-27, 363 elapsed days, kind TTM, class `ELAPSED_363`. The record verifies, and the classifier's ANNUAL label is irrelevant.
28. **Invalid TTM records:** each of these is rejected:
    - a role set ≠ the derivation inputs;
    - duplicate roles;
    - a fiscal-year input that is not ANNUAL;
    - prior and current inputs of different kinds;
    - a prior start ≠ the fiscal-year start;
    - a current start ≠ the fiscal-year end + 1 day;
    - a derived start ≠ the prior end + 1 day;
    - derived elapsed of 370 days;
    - mixed units or concepts;
    - an arithmetic mismatch;
    - an input record missing, unverified, or not visible at the TTM's timestamps;
    - `publicly_available_at` ≠ the maximum of the inputs'.
29. **Construction guard:** HD-shaped inputs (derived 2024-04-29 → 2025-05-04, 370 elapsed / 371 inclusive) build no TTM, with the reason recorded. 363–366 days build; 362 and 367–369 do not.
30. **TTM valuation:** `revenue_metric_id = "REVENUE_TTM"` gives INSUFFICIENT_EVIDENCE through the existing guard, unchanged.

### Cross-cutting

31. **Point-in-time:** records follow their observation's public availability under research reads and their own `recorded_at` under operational replay. Classification does not depend on the query time.
32. **No forbidden substitutes:** results are unchanged if `form`, `fy`, `fp` or `frame` is altered. No production consumer parses observation ids, formula text or chunk locators; source verification reads the chunk's canonical raw text only.
33. **Immutability:** no observation, chunk, record, `ExpectationsGap` or `ChangeCandidate` is ever rewritten, and the legacy store is preserved.
34. **Values:** stored values are exactly as reported; nothing is annualized and no weighted average is rescaled.

## 13. Historical cases affected

- **Stage 1:**
  - every existing store's governed XBRL observations become refused until a bound store exists;
  - non-governed observations are unaffected;
  - observations created after stage 1 carry chunks and records.
- **Stage 2:** AAPL's, HD's and JNJ's annual facts, and SMG's FY2011 363-day fact, become ANNUAL.
- **Tests to revise (D9):** `test_unclassifiable_real_duration_is_skipped_never_guessed` and `InheritedPeriodWindowLimitationTests`. Producer and consumer tests that exercise XBRL-sourced observations through the engines will need bound fixtures.
- **Not affected:** the S0b-3 record, #24's outputs and frozen evaluation artifacts.

## 14. Remaining uncertainties

- **Currency and unit policy.** F shows that a non-USD array can become the stored governed observation today, depending on array order. D2 and D4 make the unit visible and enforce unit equality within groups and across periods. Whether the reverse DCF should require a particular unit (for example the price's currency) is **not proposed**; it is a separate decision.
- **Accession binding.** The document carries no typed accession (§6.2 residual).
- **Inconsistent-duplicate marking** is not persisted (§6.3.3 limitation).
- **Migration cost** of stage 1 for existing stores, and the recoverability of legacy periods.
- **The 366-day policy** (D5) and the matrix in general are pending approval.
- **The evidence is narrow:** 13 large DEVELOPMENT issuers. Transition periods of exactly 52 or 53 weeks are not distinguishable by dates.

## 15. Benefit, failure modes, baseline, validation

- **Benefit.** 52/53-week years become annual observations with **verified** period identity, and every incomparable or incoherent use is refused rather than masked.
- **Failure modes:**
  - stage-1 refusals of legacy data;
  - a recognized transition or mis-dated period (its identity is recorded and conflicts become visible);
  - D1 shipped early (forbidden by D8);
  - mistaking recognition for usability (§10).
- **Baseline:** the status quo.
- **Validation:** the v1–v3 diagnostics, all DEVELOPMENT and reproducible byte for byte. A3/A4 are simulations, not implementations.
- **Hidden-test result:** none.

## 16. Corrections in Revision 3

| Revision 2 statement | Correction |
|---|---|
| §6.3 / case 11: "two legacy definition-governed observations (both `None`) stay MATCH" | Removed. For governed observations, missing identity on either or both sides is UNKNOWN (cases 14 and 15). Code age does not establish identity. |
| Enforcement through the composed lookup | The lookup is bypassable. Enforcement moves into both engines, keyed on a typed governed predicate, with `period_identities=None` meaning missing (case 16). |
| Validation of `source_accession` and other fields "against the observation" | Today's records cannot verify start, concept or unit (E, F). D2 adds source binding, and validation is split into structural and source verification (§6.3.3, cases 8–10). |
| Backfill "writes the record now" | Replaced by verified attach (chunk-bound observations only). Legacy observations are never attached, and not every legacy observation is recoverable (§6.7, case 13). |
| `period_kind` must equal the classifier's result, for every record | That holds only for FACT durations. DERIVED TTM records are validated against typed roles, chain closure, derived dates, arithmetic and visibility (§6.3.3; cases 27–28). |
| "Every metric observation receives a record" | Exact coverage is stated; instants and `NET_DEBT` are excluded (§6.3.1). |
| Identity checks within each metric group only | Cross-input revenue/share coherence is added, with override rules (§6.4; cases 23–24). |
| `CALENDAR_MONTH_YEAR`, `WEEKS_52`, `WEEKS_53` | Replaced by neutral elapsed-day classes. A complete matrix is given, with the 366-day treatment pending (§6.5). |
| "Both written or neither" | The concrete validation and write sequence are given, and the guarantee is stated as consumption-level, not storage atomicity (§6.7). |

## 17. Decision

Pending owner review. D1–D10 are unapproved.
