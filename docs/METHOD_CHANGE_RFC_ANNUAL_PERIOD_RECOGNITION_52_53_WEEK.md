# METHOD CHANGE RFC — Annual-Period Recognition in 52/53-Week Fiscal Calendars

**Status:** **APPROVED by the owner, 2026-10-10, at Revision 6 (`aa431bc`): the joint contract D1–D10, with the explicit decisions recorded in §17.** **Stage 1** (D2–D7, with today's 364–366-day classifier) **is authorized for implementation.** **Stage 2** (D1's annual-recognition expansion, and D9's revision of the two tests that pin 363 days as OTHER) **is approved in design only**: it is not implemented or activated under this authorization. The approval does not establish that any implementation is correct, and it does not pass the S0 gate. §1–§16 and the v1–v6 evidence are preserved exactly as approved; their "proposed" labels describe the contract as it was proposed. Implementation status is tracked in `docs/IMPLEMENTATION_PLAN.md` §10.7, not here.

**Status at proposal (Revision 6, preserved):** PROPOSED, Revision 6 (2026-10-10). This is a design and evidence proposal only, and **D1–D10 are unapproved.** Implementation requires owner approval of the joint contract (§6), including a **schema authorization** for D3 and approval of the producer and persisted-data changes in D2. No production code, existing test, `ENGINE_SPEC.md`, production schema, historical record or frozen evaluation artifact changes in this PR.

**Revision history.**
- **Owner approval (2026-10-10):** Revision 6 at `aa431bc` approved as recorded in §17. Only the Status line, this entry and §17 were changed to record it.
- **Revisions 1–5** (`1dc33e4`, `5a4ed8a`, `081b561`, `a050606`, `285c8b3`) are preserved in git history.
- **Evidence is appended, never rewritten:**
  - v1 `evidence.json`;
  - v2 `followup_v2.json`: the −1.8868% comparison and the nine oversized TTMs;
  - v3 `followup_v3.json`: source binding, unit flattening, TTM provenance, and revenue/share mismatch;
  - v4 `followup_v4.json`: first-fact bias, a 362-day TTM built today, and number-token loss;
  - v5 `followup_v5.json`: a TTM first-fact path under simulated variant ids, and number-token origin;
  - v6 `followup_v6.json`: a proposed-contract counterexample, in which Revision 5's verified-record filter lets an unresolved candidate disappear.
- **Revision 3** addressed five gaps but did **not** close the contract. Owner review found four more, which Revision 4 addresses:
  - first-fact bias among colliding variants;
  - incomplete derived-TTM validation and consumer semantics;
  - staging inconsistencies for the TTM guard and the comparison matrix;
  - an unachievable original-token promise.

  Revision 5 is a bounded correction of two further gaps:
  - variant-distinct FACT ids expose a TTM first-fact path (D6 group agreement; TTM identity and replay);
  - plain strings do not establish numeric-token origin (a numeric-token wrapper).

  Revision 6 is a narrow correction of one fail-open condition in T11: group members were only observations *with* verified records, so a visible candidate without usable identity (for example, one left by an interrupted write) could disappear from the agreement check.

  Further gaps may remain; §16 lists every correction.

**Scope.** This RFC covers the classification of annual duration facts in production's SEC XBRL ingestion, and the source-binding, provenance and consumer contract that recognizing them safely requires. It is a proposed **classification change**: today's 364–366-day window is an approved, tested contract, not a bug. Q1 stays closed. Q2–Q6 and the remaining Q7 items stay pending, #20 stays draft, TTM valuation stays disabled, and S0c, S0d and S1–S8 stay gated. Approval would not pass the S0 gate.

**Labels.**
- **Enforced today** marks current production behaviour, reproduced by the diagnostics.
- **Today's consumers under D1** marks a diagnostic reproduction with the candidate classifier.
- **Proposed** marks an outcome of this contract. Nothing proposed is implemented.

## Decision table (Revision 6)

One recommended contract: **D1–D8 together**, staged by D8 (§6.8). If D2 or D3 is not approved, the recommendation is the **status quo**.

| # | Decision | Stage | Approval needed |
|---|---|---|---|
| D1 | Annual-span set: ANNUAL if and only if `end − start` ∈ {363, 364, 365, 366, 370} | 2 | Methodology (classification) |
| D2 | **Source binding:** (a) a numeric-token wrapper through fetch and transform, with explicit value-type handling; (b) a canonical fact chunk per covered fact; (c) **variant-distinct observation identity**, so colliding variants are preserved as separate claims (§6.2) | 1 | Producer change and new persisted data (existing types) |
| D3 | **`ReportedPeriodIdentity`:** FACT_DURATION and DERIVED_TTM variants, exact coverage, structural, source and TTM validation (§6.3) | 1 | **Schema authorization: a new record type and repository** |
| D4 | **Engine-enforced consumer rules:** a governed predicate; missing identity refused on either side; no lookup or constructor bypass; variant, unit and identity conflicts visible; revenue/share coherence; overrides; TTM comparisons blocked (§6.4) | 1 | Methodology and code contract (this RFC) |
| D5 | **Neutral length classes, the annual comparison matrix and the reverse-DCF base policy** (§6.5) | 1 (entries for 363 and 370 become reachable in stage 2) | Methodology; matrix pending |
| D6 | **TTM construction guard:** derived elapsed days ∈ {363, 364, 365, 366}; **agreement of value, unit and period identity across every eligible visible candidate in all three input groups**, including stored variants, with **fail-closed candidate discovery**: a scoped member without usable identity refuses construction; TTM identity derived from the selected inputs. **A behaviour change in stage 1** (§6.6). | 1 | Methodology (changes S0b-6 construction) |
| D7 | **Write boundary, verified attach and legacy policy** (§6.7) | 1 | — |
| D8 | **Staging:** stage 1 = D2–D7 with today's classifier; stage 2 = D1 and D9. D1 never earlier. | — | — |
| D9 | Revise the two tests that pin 363 days as OTHER; add the §12 acceptance tests | 2 (stage-1 tests with stage 1) | With D1 |
| D10 | Keep 366 days ANNUAL for recognition; drop Revision 1's date-chain safeguard | — | — |

## 1. Reading and inspection

- **Documents:**
  - `docs/ENGINE_SPEC.md` in full, especially §3.1–§3.4, §19, §24–25, §65, §77, §81.4 and §81.5;
  - `docs/IMPLEMENTATION_PLAN.md` §10;
  - `docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md` §4–§5 and §8;
  - `docs/S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md` §11.7 and §13.
- **Code:**
  - `market_data.py`: `fetch_xbrl_concept` (plain `json.loads`), `_facts_for` (unit flattening), `_fact_observation_id` (no unit or value), inconsistent-duplicate handling, TTM construction and `NET_DEBT`;
  - `documents.py`;
  - `metrics.py`: `MetricObservation`, `DerivationInfo` and `_validate_provenance`;
  - `reverse_dcf.py`;
  - `change_discovery/discovery_engine.py` (FACT-only history) and `comparison_semantics.py`;
  - `research/document_derived_facts.py`;
  - `orchestration/daily_engine.py` and `daily_input_acquisition.py`, which only pass fetched responses through. Every use of a fact's `val` goes through `float()`.

## 2. Problem: the current contract, as enforced today

`_classify_duration_kind` uses elapsed days (`end − start`):

| Kind | Elapsed days |
|---|---|
| QUARTER | 89–92 |
| YTD_HALF | 180–183 |
| YTD_THREE_QUARTER | 271–275 |
| ANNUAL | **364–366** |
| OTHER | everything else |

52-week years (363 elapsed) and 53-week years (370) are deliberately OTHER, and two tests pin this. AAPL, HD and JNJ therefore had no snapshot anchor on any of the 57 issuer-dates in the S0b-3 measurement.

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

### 3.2 Filing text (v1)

- **AAPL:** "fiscal year is the 52- or 53-week period that ends on the last Saturday of September … fiscal year 2023 spanned 53 weeks".
- **HD:** "fiscal 2024 Fiscal year ended February 2, 2025 (includes 53 weeks)"; "The 53rd week … added approximately $2.5 billion of net sales".
- **JNJ:** "Normally each fiscal year consists of 52 weeks, but every five or six years … 53 weeks … as was the case in fiscal year 2020".

### 3.3 Census (v1)

- **AAPL, HD and JNJ:** only 363- and 370-day spans, in unbroken chains.
- **SMG:** FY2011 is reported as 2010-10-01 → 2011-09-30 (364 days) and later as 2010-10-02 → 2011-09-30 (363 days), with equal diluted values.
- **The other nine:** 364 and 365 days only.

### 3.4 Reproductions (v2–v4)

| Case | Label | Result |
|---|---|---|
| A1 | Enforced today | 53-week 530 and 52-week 520 are skipped; Change Discovery returns INSUFFICIENT_EVIDENCE |
| A2 | Today's consumers under D1 | **COMPARABLE, −1.8868%** under `definition_governed_only` and under production's lookup |
| A3 / A4 | Simulation | Typed period semantics give NOT_COMPARABLE; one-sided absence gives UNKNOWN |
| A5 | Today's consumers, 363 only | A silent two-year comparison, +4.0% |
| A6 | Enforced today | Calendar years: COMPARABLE |
| B | Today's consumers under D1 | The SMG shape resolves as one agreeing group |
| D | Today's producer under D1 | 9 TTMs derive 370 elapsed / 371 inclusive days |
| E | Enforced today | The XBRL source document is a placeholder naming the accession; there is no chunk, start, concept or unit |
| F | Enforced today | Unit arrays are flattened into one observation id |
| G | Today's producer under D1 | TTM derivations carry no typed roles, and a 363-day derived span classifies ANNUAL |
| H | Today's consumers under D1 | 363-day revenue and 364-day shares with the same end resolve at one anchor |
| **I** | **Enforced today** | **First-fact bias.** USD and EUR arrays for one concept, period and accession: **USD-first resolves 1.0B, EUR-first resolves 0.9B**. Equal numbers in different units collapse silently. A differing variant in a **later run** is only logged as an "inconsistent duplicate", and the first value stays consumable. |
| **J** | **Enforced today** | Your case: FY 2024-01-01 → 2024-12-31, prior quarter 2024-01-01 → 2024-04-02 (92 days, QUARTER), current quarter 2025-01-01 → 2025-03-31. **Today's producer builds a TTM over 2024-04-03 → 2025-03-31: 362 elapsed / 363 inclusive days.** |
| **K** | **Enforced today** | `fetch_xbrl_concept` uses plain `json.loads`, so `1e3`, `1000.0` and `1000.00` all become one float. Re-parsing the #24 responses with token-preserving hooks leaves all **10,983** production observations identical in id, value and availability. The sample has 11,597 integer tokens and 29 decimal-point tokens. |
| **L** | **Simulation of the proposed identity change** (not enforced today) | Today's transform, with only the FACT id changed to name unit and value. FY 1000, prior Q 250, current Q 260 and 270 (same unit and accession): **260-first builds 1010, 270-first builds 1020**, and the derived span passes the length guard. Today the collision marks the id inconsistent and **no TTM is built**. Equal numbers in different units: a TTM is built **both today and simulated** (the builder ignores units). A conflicting 270 arriving after a stored TTM: the stored TTM is unchanged, and no rebuild occurs (the builder reads only the current response, never stored observations). |
| **N** | **Proposed-contract counterexample** (simulated records; not implemented today) | FY 1000, prior 250 and current 260 have records. A same-company, same-metric, same-end current observation reporting 270, visible at the bound, has **no record**. Revision 5's rule (members = observations *with* verified records) **builds 1010**. The amended rule **refuses**, naming the 270 observation. The same holds in each of the three groups, including an equal-valued current variant without a record. After a verified repair, the conflict refuses on value. Other companies, metrics and period ends stay outside the scope, as does a member ruled out by its validated source concept. Today's producer builds 1010 in most of these cases. |
| **M** | **Enforced today**, plus a feasibility check | `parse_float=str, parse_int=str` gives `'1e3'` for both numeric `1e3` and quoted `"1e3"`. Today's producer **ingests quoted `"1e3"` as 1000.0**, ingests `True` as 1.0, and **raises `ValueError`** on `"abc"`. A numeric-token wrapper type, constructed only by the parse hooks, distinguishes numeric from quoted, wraps all 11,626 values in #24's data, and leaves all 10,983 production observations identical. (The diagnostic's stand-in subclasses `str`; the proposed type does not, and relies only on `__float__`.) |

## 4. What dates establish, what needs filing evidence, and what stays unknown

| Question | Dates alone | Filing evidence | Remains unknown |
|---|---|---|---|
| Exact period identity; elapsed length; whether it is a whole number of weeks | **Yes** | — | — |
| That the period is the fiscal year, or the calendar the filer follows | No | Cover page, fiscal-calendar note | Per fact |
| Where an extra week falls and its size | No | Text, sometimes | Usually |
| A transition period or mis-dated tag of a supported length | No | Text, and the 10-KT form for the report (not the fact) | Yes |
| That equal values describe the same period or quantity, or are independent | No | — | Yes (§7) |

Length classes classify elapsed days only. The filing form, `fy`, `fp` and `frame` never substitute for fact-period identity.

## 5. Which uses can proceed together

| Use | Enforced today | D1 without verified identity | Proposed contract |
|---|---|---|---|
| Recognition | 364–366 | **Unsafe:** A2, B, H | Stage 2, after stage 1 |
| Reverse-DCF consumption | Calendar bases. The value is **order-dependent** under colliding variants (I). | Unsafe | Governed inputs need verified identity. Variants, units and identities that differ become visible conflicts. Revenue and shares must cohere. A 53-week base is refused. |
| Annual comparison | 364/365/366 mutually comparable | **Unsafe:** A2, A5 | Engine-enforced matrix (§6.5); missing identity is UNKNOWN on either side |
| TTM construction | Builds 362-day TTMs (J); agreement checked only for the fiscal-year and prior groups | Builds 370-day TTMs (D); variant ids open a first-fact path (L) | D6 from **stage 1**: length guard, agreement across all three groups including stored variants, and input-derived TTM ids |
| TTM comparison | No path (Change Discovery is FACT-only) | No path | **Explicitly blocked** (§6.4) |
| TTM valuation | Refused | Refused | **Refused, unconditionally and unchanged** |

## 6. Proposed joint contract

### 6.1 D1: recognition rule (stage 2)

> ANNUAL if and only if elapsed days ∈ **{363, 364, 365, 366, 370}**. Quarter and YTD windows are unchanged. Every other span stays OTHER.

| Elapsed days | Enforced today | Proposed (stage 2) |
|---|---|---|
| 363 | OTHER | ANNUAL `ELAPSED_363` |
| 364, 365 | ANNUAL | ANNUAL `ELAPSED_364_365` |
| 366 | ANNUAL | ANNUAL `ELAPSED_366` |
| 370 | OTHER | ANNUAL `ELAPSED_370` |
| ≤ 362, 367–369, ≥ 371 | OTHER | OTHER |
| 90, 181, 272 | QUARTER / YTD | unchanged |
| 97, 188, 279 | OTHER | unchanged |

### 6.2 D2: source binding (stage 1; producer change and new persisted data in existing types)

**(a) Numeric-token origin (wrapper through fetch and transform).** Plain strings cannot establish origin (M). `fetch_xbrl_concept` decodes the response bytes with

```text
json.loads(raw, parse_int=JsonNumberToken, parse_float=JsonNumberToken, parse_constant=<refuse>)
```

- **The wrapper.** `JsonNumberToken` is a small immutable type, **not** a `str` subclass. It holds `text` (the exact lexical token) and implements `__float__` as `float(text)`. Only the decoder's numeric hooks construct it, so it marks an **actual JSON numeric token**. A quoted string stays a plain `str` and is never a token.
- **What it is not.** It is not a general parser framework: one type, three hooks.
- **Value handling in the transform, for covered facts:**

| `val` received | Outcome |
|---|---|
| `JsonNumberToken` with a finite `float(text)` | Accepted. Origin `RAW_JSON_TOKEN`, `val_token = text`, `reported_value = float(text)` (unchanged arithmetic) |
| `int` or `float` (not `bool`), finite (already-parsed callers, such as tests) | Accepted. Origin `PARSED_VALUE_CANONICALIZED`, with `val_token` = the canonical decimal of the parsed value. No original-token claim. |
| Any `str`, including numeric-looking or quoted numbers | **Refused**, reason `STRING_VALUE`: origin is never inferred from string type or numeric text. *Behaviour change:* today a quoted `"1e3"` is ingested as 1000.0, and `"abc"` raises. |
| `bool` | **Refused** (`NON_NUMERIC_VALUE`). *Behaviour change:* today `True` is ingested as 1.0. |
| A non-finite value (`NaN`/`Infinity` constants, or a token whose float is infinite) | **Refused** (`NON_FINITE_VALUE`) |
| `None` or missing | The existing malformed-fact skip |

- **Arithmetic and reported values** for valid values are unchanged (M: 10,983 observations identical).
- **Implementation obligations:**
  - re-verify the orchestration path;
  - check whether any existing fixture supplies string values; those would now be refused rather than coerced, a change requiring approval with D2.
- **Scope.** Instants keep today's value handling (outside coverage).

**(b) Canonical fact chunk.** For every covered FACT (§6.3.1), the producer persists one `SourceChunk` (an existing type):

```text
chunk_id               "XBRL-FACT-" + sha256(canonical_fact_text)
document_version_id    the observation's own filing document (SEC_XBRL_FILING)
locator                informational only, never parsed
raw_text               canonical_fact_text; content_hash per the existing SourceChunk rule
publicly_available_at  = the observation's (filing availability bound)
```

`canonical_fact_text` is UTF-8 JSON with sorted keys and separators `(",", ":")`. It holds exactly:
- `taxonomy`, `concept`, `unit` (the units-array key), `start` (null for instants), `end`, `accn`, `form`, `filed`, `fy`, `fp`;
- **`val_token`** and **`val_token_origin`**, exactly as assigned by (a): `RAW_JSON_TOKEN` only for a `JsonNumberToken`, otherwise `PARSED_VALUE_CANONICALIZED` (lexical distinctions lost, and no original-token claim).

`frame` is **excluded**. SEC reassigns frames to the latest-filed fact as later filings arrive (#24: the frame sat on the later value in 53 of 67 conflict groups), so including it would make a stable fact's chunk change between retrievals. `frame` is never used.

The observation sets its existing `source_chunk_id` and `source_content_hash`.

**(c) Variant-distinct observation identity (first-fact bias, I).** Today's observation id has no unit or value, so a second variant collides and only the first is consumable. For covered facts, the producer instead uses:

```text
variant_key     = sha256( canonical JSON of {taxonomy, concept, unit, start, end, accn,
                                              value: canonical decimal of val_token} )
observation_id  = "XBRL-" + cik + "-" + metric_id + "-V-" + variant_key
```

- **One claim per variant.** Each distinct variant (different unit, or a different numeric value) is its own observation, with the default `claim_id`, so it is an **independent claim**. Each gets its own chunk and identity record.
- **Order-independent, append-only.** The set of observations after ingesting the USD and EUR arrays is **identical in either array order**. A variant arriving in a **later run** is appended as a new observation with its own record and timestamps. The earlier observation, its chunk and its record are never modified, invalidated or superseded.
- **Visibility.** RESEARCH_AS_OF sees the later variant from its filing's availability, because it was public then. OPERATIONAL_REPLAY_AS_OF sees it only from its own `recorded_at`. Previously stored evaluations are never recomputed or rewritten.
- **Consumer effect (D4).** Differing numbers give the existing VALUE_CONFLICT, and so CONFLICTING_EVIDENCE. Equal numbers in different units give a reported-identity conflict (unit), and so CONFLICTING_EVIDENCE in the reverse DCF and NOT_COMPARABLE in Change Discovery. Either way, the disagreement is visible to every consumer whichever variant came first.
- **Not inferred.** No restatement continuity is inferred: variants are never linked as revisions. No currency conversion exists, and a unit mismatch is a refusal.
- **Same variant, different metadata.** If `form`, `filed`, `fy`, `fp`, the lexical `val_token` or `val_token_origin` differs, the variant key is unchanged, so the observation is the same. The new chunk is **not attached**, and the refusal is recorded. No consumer-relevant field differs.
- **Replay across origins.**
  - Replaying a raw-bound fact from an already-parsed caller gives the same observation; the parsed-origin chunk is not attached, and the refusal is recorded.
  - A parsed-first observation keeps its `PARSED_VALUE_CANONICALIZED` binding. A later raw retrieval never upgrades it; the attach is refused and recorded.

**Residuals.**
- The filing document has no typed accession field, so the chunk-to-document link is verified but document ownership of an `accn` rests on producer construction.
- Debt and cash **instants** keep today's flattening (they are outside coverage). For `NET_DEBT`, a differing duplicate already blocks that date, but equal numbers in different units still collapse. This is surfaced, not proposed (§14).

### 6.3 D3: `ReportedPeriodIdentity` (stage 1; schema authorization required)

#### 6.3.1 Exact coverage

| Covered | Not covered |
|---|---|
| FACT observations from the XBRL producer with `metric_id` ∈ {`REVENUE`, `REVENUE_QUARTERLY`, `REVENUE_YTD_HALF`, `REVENUE_YTD_THREE_QUARTER`, `DILUTED_SHARES_OUTSTANDING`, `DILUTED_SHARES_OUTSTANDING_QUARTERLY`} | Instants (debt and cash components): `effective_at` fully identifies their date, so no record is written, and one submitted is rejected |
| DERIVED `REVENUE_TTM` | `NET_DEBT` |
| | Observations from any other producer |

#### 6.3.2 Schema

```text
ReportedPeriodIdentity                    append-only, immutable, at most one per observation_id
  period_identity_id                      "PERIOD-" + observation_id
  observation_id
  variant                                 FACT_DURATION | DERIVED_TTM
  period_kind                             FACT_DURATION: QUARTER | YTD_HALF | YTD_THREE_QUARTER | ANNUAL
                                          DERIVED_TTM: TTM
  period_start, period_end, elapsed_days
  annual_length_class                     ELAPSED_363 | ELAPSED_364_365 | ELAPSED_366 | ELAPSED_370
                                          (required if and only if kind in {ANNUAL, TTM}; elapsed-day classification only)
  classification_rule_id/version
  -- FACT_DURATION --
  source_chunk_id, source_content_hash, source_taxonomy, source_concept, source_unit, source_accession
  -- DERIVED_TTM --
  ttm_fiscal_year_observation_id, ttm_prior_comparable_observation_id, ttm_current_observation_id
  publicly_available_at                   = the observation's                       -> RESEARCH_AS_OF
  ingested_at, recorded_at                >= the observation's, chunk's and inputs' -> OPERATIONAL_REPLAY_AS_OF
```

A DERIVED_TTM record **carries no unit**. Its verified unit is obtained only through its typed inputs (§6.3.3, check T10).

#### 6.3.3 Validation (each failure means no record is written, with the reason recorded)

**FACT_DURATION, structural checks** (no source access):

| # | Check |
|---|---|
| S1 | The observation exists, is FACT, and its metric is covered |
| S2 | `period_end` = the `effective_at` date; start < end |
| S3 | `elapsed_days` = end − start |
| S4 | `period_kind` = the classifier's result for (start, end) under the named rule version, and ≠ OTHER |
| S5 | Routing: `REVENUE`/`DILUTED_SHARES_OUTSTANDING` ↔ ANNUAL; `*_QUARTERLY` ↔ QUARTER; `REVENUE_YTD_*` ↔ its YTD kind |
| S6 | The class is consistent with elapsed days (ANNUAL only) |
| S7 | Timestamps: `publicly_available_at` = the observation's; `recorded_at` ≥ the observation's and the chunk's |

**FACT_DURATION, source verification:**

| # | Check |
|---|---|
| V1 | The chunk id and hash are non-null and equal the observation's |
| V2 | The chunk's document = the observation's `source_id`, and its `source_type` = `SEC_XBRL_FILING` |
| V3 | The chunk's canonical fact has `start`, `end`, `taxonomy`, `concept`, `unit` and `accn` equal to the record's |
| V4 | `float(val_token)` = `reported_value` |
| V5 | The variant key recomputed from the chunk equals the observation's variant key (the observation-id component is compared by recomputation, never parsed for meaning) |
| V6 | The metric family is consistent with the concept |

**DERIVED_TTM** (typed inputs only; formula text is never read):

| # | Check |
|---|---|
| T1 | The observation exists, is DERIVED, has `metric_id = REVENUE_TTM`, and has a derivation |
| T2 | The three role ids are distinct, and their set equals `derivation.input_observation_ids` (exactly three) |
| T3 | **Company:** every input observation's `company_id` equals the TTM's `company_id` |
| T4 | **Roles and metrics:** all inputs are FACT. The fiscal-year input has `metric_id = REVENUE` and an ANNUAL record. The prior and current inputs have the same `metric_id` ∈ {`REVENUE_QUARTERLY`, `REVENUE_YTD_HALF`, `REVENUE_YTD_THREE_QUARTER`} and records of the matching, equal kind. |
| T5 | Each input has a FACT_DURATION record that passed full source verification, visible at the TTM's `publicly_available_at` (research), with `recorded_at` ≤ the TTM's (operational) |
| T6 | Chain closure: prior start = fiscal-year start; current start = fiscal-year end + 1 day |
| T7 | Derived dates: `period_start` = prior end + 1 day; `period_end` = current end = the `effective_at` date; `elapsed_days` = end − start ∈ {363, 364, 365, 366} (D6). The class follows from elapsed days. The kind comes from the variant; the classifier is never applied (G: it would say ANNUAL). |
| T8 | Arithmetic: `reported_value` = fiscal year − prior + current |
| T9 | Visibility: `publicly_available_at` = the maximum of the inputs' |
| T10 | **Unit and concept:** all three inputs' records have equal `source_unit` and `source_concept`. **This common unit is the TTM's verified unit.** Consumers obtain it only by resolving the role ids to the input records. |
| T11 | **Input-group agreement with fail-closed discovery (D6):** for each role, scope every visible governed FACT observation by company, role metric and period end through the shared resolver (§6.6 step 1). Rejected if any scoped observation is **unresolved**, meaning no usable identity and not ruled out by validated source concept. Rejected if any member disagrees with the selected input on `reported_value`, `source_unit`, `period_start` or `period_end`. Evaluated against the repository at `add()` time under RESEARCH_AS_OF at the TTM's `publicly_available_at`. **Validating only the selected roles, or only observations that have records, does not establish group agreement.** |
| T12 | **TTM identity:** `observation_id` equals the input-derived TTM id (§6.6), recomputed from the three role ids and the rule version. It is never parsed for meaning. |

Re-adding identical content is a no-op. Different content for an existing `observation_id` is rejected and never overwrites.

### 6.4 D4: engine-enforced consumer rules (stage 1)

**Governed predicate** (typed fields only):

```text
requires_period_identity(o, documents) =
    (o.category is FACT and o.metric_id ∈ covered FACT metrics
     and documents.get_version(o.source_id).source_type == "SEC_XBRL_FILING")
 or (o.category is DERIVED and o.metric_id == "REVENUE_TTM")
```

Non-governed observations behave exactly as today.

**No bypass.**
- `ChangeDiscoveryEngine` and `ReverseDCFEngine` each take an optional `period_identities` repository, and resolve identity for governed observations themselves, at the evaluation's `as_of` and mode.
- An absent repository, or no visible verified record, means **missing**.
- The caller's lookup (including `definition_governed_only`) is consulted only for non-governed observations. A lookup returning semantics for a governed observation cannot override the engine; a mismatch is UNKNOWN.

**Change Discovery (FACT history only, as enforced today):**
- **Missing identity** on any member, or on both sides, gives UNKNOWN (`PERIOD_IDENTITY_MISSING`). There is no both-missing MATCH.
- **Within a period:** governed members must share `period_start`, `period_end`, `period_kind` and `source_unit`; a difference gives NOT_COMPARABLE. Differing values give the existing CONFLICTING_EVIDENCE. A mixed governed/non-governed group gives UNKNOWN.
- **Across periods:** kind and unit must be equal, and ANNUAL periods follow the §6.5 matrix. The scan stops at the first unusable prior period (no silent gap).

**Reverse DCF** (revenue and diluted shares, when repository-resolved):
- **Missing identity:** INSUFFICIENT_EVIDENCE (`MISSING_PERIOD_IDENTITY`).
- **Within a group:**
  - differing values: VALUE_CONFLICT (existing);
  - equal values with differing `period_start`, `period_end` or `source_unit`: CONFLICTING_EVIDENCE (`REPORTED_IDENTITY_CONFLICT`).

  All candidate ids are kept.
- **Cross-input coherence:** revenue's (start, end) must equal shares'. A mismatch with the same end (H) gives INSUFFICIENT_EVIDENCE (`INCOHERENT_SNAPSHOT`, period start), with both groups' ids. No older anchor and no favourable representative.
- **Base policy** (§6.5).
- **Overrides:** an overridden input carries no identity. The cross-input check applies only among repository-resolved governed inputs, and the other input's group checks still apply in full. `NET_DEBT` is not governed.

**TTMs:**
- Governed DERIVED_TTM observations are **not comparable under this contract**. Change Discovery already reads FACT history only, so no TTM comparison path exists today, and this RFC opens none.
- Any consumer that would compare governed TTMs must return UNKNOWN until a TTM comparison rule is separately approved. The §6.5 matrix applies to ANNUAL FACT records only.
- TTM valuation stays refused by the existing guard, unconditionally.

### 6.5 D5: neutral length classes, matrix and base policy (stage 1; pending approval)

The classes classify elapsed days only: `ELAPSED_363` (52 whole weeks), `ELAPSED_364_365`, `ELAPSED_366` and `ELAPSED_370` (53 whole weeks).

**Annual comparison matrix** (ANNUAL FACT records; Change Discovery, across periods):

| current \ prior | 363 | 364/365 | 366 | 370 |
|---|---|---|---|---|
| **363** | COMPARABLE | NOT_COMPARABLE | NOT_COMPARABLE | NOT_COMPARABLE |
| **364/365** | NOT_COMPARABLE | COMPARABLE (as today) | NOT_COMPARABLE (**change**) | NOT_COMPARABLE |
| **366** | NOT_COMPARABLE | NOT_COMPARABLE (**change**) | NOT_COMPARABLE | NOT_COMPARABLE |
| **370** | NOT_COMPARABLE | NOT_COMPARABLE | NOT_COMPARABLE | COMPARABLE |

- **Stage 1:** only 364/365 and 366 **ANNUAL** records can exist (DERIVED_TTM records may already carry class 363, but TTMs are outside the matrix), so the effective entries are 364/365 ↔ 364/365 COMPARABLE (unchanged) and every 366 comparison NOT_COMPARABLE (a change, with no observed case).
- **Stage 2:** the 363 and 370 rows become reachable.
- **Alternative for 366:** keep today's MATCH with 364/365.

**Reverse-DCF base policy:**

| Class | Stage 1 | Stage 2 |
|---|---|---|
| 364/365 | Consumable | Consumable |
| 366 | Consumable (pending; alternative: refuse) | Consumable (pending; alternative: refuse) |
| 363 | — | Consumable |
| 370 | — | Refused (`UNSUITABLE_BASIS`) |

### 6.6 D6: TTM construction guard, input-group agreement and TTM identity (stage 1; a behaviour change)

```text
derived_start   = prior_comparable_end + 1 day;   derived_end = current_end
derived_elapsed = derived_end - derived_start      (inclusive = derived_elapsed + 1)
build if and only if
    derived_elapsed ∈ {363, 364, 365, 366}
and for EACH of the three role groups (fiscal year, prior comparable, current):
    every eligible visible candidate agrees on value, unit and period identity
otherwise: no TTM, recording the reason (role, differing field, candidate ids)
```

**Candidate discovery for a role group (fail-closed).** For a candidate TTM built from a filing whose availability bound is `B`:
1. **Scope from typed fields only, through the shared resolver.** Take every observation returned by the metric repository's existing point-in-time query for the role's metric and the company: `research_as_of(metric_id, company_id, B)` for construction and validation, or `operational_replay_as_of` under that mode. Keep those that are FACT, governed (§6.4 predicate), and have `effective_at` equal to the role's period end. The scope includes variants stored by **earlier runs** and observations written earlier in the **same run**. Nothing in this step depends on identity records, and **no observation is dropped for lacking one**.
2. **Classify each scoped observation:**
   - **Member:** it has a usable identity, meaning a FACT_DURATION record that passed full verification and is visible under the same mode at the same point in time, whose concept equals the TTM's concept.
   - **Ruled out:** validated source information shows it belongs to a different concept, either its usable record or, without a record, its verified bound chunk (`source_chunk_id` and `source_content_hash`, verified by `add()`). Only concept can rule a scoped observation out: company, metric and period end were already fixed by the scope, and unit or start differences are disagreements, not non-membership.
   - **Unresolved:** neither of the above. Examples are an observation left without its record by an interrupted write, a legacy observation, a record not yet visible in this mode, and an observation without a verified chunk.
3. **Refuse construction** if the group has **any unresolved observation**, with reason `TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY`, the role, and the affected observation ids. Concept, unit and start are **never inferred** from identifiers.
4. **Otherwise apply the agreement requirement** to the members: equal `reported_value`, `source_unit`, `period_start` and `period_end`. A single disagreeing member refuses, with reason, role and ids.

**This rule applies identically:**
- to the fiscal-year, prior and current groups;
- at construction (RESEARCH_AS_OF at `B`);
- at record validation (T11, against the repository at `add()` time, under RESEARCH_AS_OF at the TTM's `publicly_available_at`);
- on replay (the replay's own repository state);
- in any future consumer re-check (its own `as_of` and mode, including OPERATIONAL_REPLAY_AS_OF).

The shared temporal resolver and both point-in-time semantics are unchanged. Selected-role validation is not a substitute for group agreement, and a verified-record filter is not a substitute for candidate discovery.

**Role selection among agreeing members** (deterministic, unchanged in spirit):
- **fiscal year:** the earliest `publicly_available_at`, ties broken by `observation_id`;
- **prior:** the current filing's own comparative if present, otherwise the earliest;
- **current:** the current filing's own fact.

**TTM identity and replay.**

```text
ttm_observation_id = "XBRL-" + cik + "-REVENUE_TTM-V-" +
                     sha256(canonical JSON {fiscal_year: <id>, prior_comparable: <id>, current: <id>,
                                            rule: "S0B_TTM_CONSTRUCTION/<version>"})
```

- **The same selected inputs** give the same id. If a TTM with that id and an identical record exists, the replay is a no-op.
- **Different selected inputs** (for example, an agreeing earlier-public fiscal-year candidate stored later) give a **different id**. The new TTM is built only if the agreement requirement holds at its own `B`. The existing TTM is **never reused for a different calculation**, and never altered or deleted. Agreeing TTMs with different inputs stay visible as separate derived claims.
- **A conflicting variant arriving after a TTM was stored:**
  - **the historical record is unchanged:** the stored TTM, its record (validated at its own `add()` time) and any evaluation that read it stay exactly as recorded;
  - **subsequent construction is not permitted:** the variant is public from its filing's bound, so RESEARCH_AS_OF at `B` sees the conflict. Any later construction for that group is refused, with the reason recorded;
  - **no guessed supersession, continuity or deletion.**
- **Consumer re-check.** Under this RFC no consumer compares or values TTMs (§6.4). Any future TTM consumer must re-evaluate T11 at its own `as_of` and mode, and must refuse if the group then disagrees. Under OPERATIONAL_REPLAY_AS_OF before the variant's `recorded_at`, the group agreed.

- **The stage-1 behaviour change:**
  - TTMs with derived elapsed days outside 363–366 (J: 362 is built today) are no longer built;
  - TTMs whose groups contain disagreeing values, units or period identities are no longer built. Today, equal numbers in different units still build a TTM (L), and different values are blocked only when their ids happened to collide.

  This changes the merged S0b-6 construction and needs approval with this RFC. In the #24 sample every current TTM derives 363–365 elapsed days, so the length rule refuses none observed. The agreement rule was not measured on that sample.
- **Stage 2.** The guard also refuses the nine 370-day TTMs that 53-week recognition would produce (v2 part D).
- **Boundaries:** 362 refuse; 363–366 build; 367–369 refuse; 370 refuse; 371 or more refuse.
- **TTM valuation** stays refused by the existing guard, independent of D6.

### 6.7 D7: write boundary, verified attach and legacy policy (stage 1)

**Write sequence per covered fact:**
1. Construct the document (existing, per accession), chunk, observation (with its variant-distinct id) and record in memory.
2. Run the **same pure validators** that the repositories' `add()` will run.
3. Any failure: nothing for that fact is written, with the reason recorded.
4. Otherwise write in this order: document (idempotent), chunk, observation, record.

There is no cross-repository transaction. An observation left without a record by an interruption is refused by every governed consumer. The guarantee is that **no governed observation is consumed without a verified record**: a consumption guarantee, not storage atomicity.

**Verified attach** is permitted only for an existing observation that already references a chunk, and only if the record verifies against **that stored chunk**. A new retrieval never identifies an existing observation. A differing new retrieval of the same variant is refused and recorded; a different variant becomes its own observation (§6.2c).

**Legacy observations** (old id format, `source_chunk_id = None`, placeholder document) cannot be verified:
- they are never attached and never inferred, and governed consumers refuse them;
- the same store cannot be repaired, because legacy members would remain in their groups;
- migration means ingesting under the bound producer into a **new repository instance**, while the legacy store is preserved;
- not every legacy period is recoverable.

### 6.8 D8: staging (one consistent table)

| Element | Enforced today | Stage 1 (today's classifier) | Stage 2 |
|---|---|---|---|
| Annual recognition | 364–366 | 364–366 (unchanged) | {363–366, 370} (D1) |
| Fetch parsing and value types | Plain `json.loads`; quoted numeric strings and `bool` coerced; non-numeric text raises (M) | `JsonNumberToken` wrapper; strings, `bool` and non-finite values refused for covered facts (D2a) | — |
| Fact chunks, variant-distinct ids | Placeholder document; colliding ids (F, I) | In force (D2b, c) | — |
| Identity records and validation | None | FACT_DURATION and DERIVED_TTM, including T3, T4, T7, T10 and fail-closed T11 (D3). DERIVED_TTM records with class `ELAPSED_363` can already exist: today's TTMs include 363-day derived spans (SMG). | **ANNUAL** FACT_DURATION records with classes `ELAPSED_363` and `ELAPSED_370` begin to occur |
| Consumer enforcement | None | In force (D4): legacy refusals, variant/unit/identity conflicts, revenue/share coherence, TTM comparisons blocked | Unchanged |
| Annual comparison matrix | 364/365/366 mutually comparable | In force (D5): 364/365 ↔ 364/365 COMPARABLE; 366 NOT_COMPARABLE | 363 and 370 entries reachable |
| Reverse-DCF base policy | Calendar bases | 364/365 and 366 consumable | Plus 363 consumable; 370 refused |
| TTM construction guard | None (362 possible, J); agreement checked only for the fiscal-year and prior groups, among response facts | **In force (D6): length guard; agreement across all three groups including stored variants; input-derived TTM ids. A behaviour change.** | Also refuses the new 370 cases |
| TTM comparison | No path | Blocked | Blocked |
| TTM valuation | Refused | Refused | Refused |

D1 must never be in force without stage 1.

## 7. Agreement is not corroboration; identities stay visible

- **What equal values establish.** Equal values only establish the absence of a value conflict. They do not establish identical periods, identical units, or independent corroboration. Under D2c and D4, colliding variants, differing units and differing period identities stay **separate, visible claims**, whatever the ingestion order or run.
- **Common origin.** An original filing and a later comparative column share one origin, the issuer (§81.5). Agreement between them is never independent corroboration, and no consumer may count agreeing members as independent support. §81.5's lineage graph is not proposed here.

## 8. Values and meanings preserved

- **Revenue:** the reported value for the reported fiscal year, never annualized.
- **Diluted shares:** the reported **weighted average**, never rescaled, and never treated as an instantaneous count.
- **Weighted averages are not length-neutral.** With 100 shares outstanding in weeks 1–52 and 80 in week 53, the 53-week average is 99.6226 and the year-end count is 80. With 120 in week 53, the average is 100.3774.
- **Reported values** are `float(val_token)`, identical to today's (K2).

## 9. Run-rate effect

One week's share of annual revenue depends on seasonality, growth and operations, so there is no universal adjustment. HD's 53rd week (about $2.5B, ≈1.6%) is an **issuer-specific example**.

## 10. Effects measured so far

These are from the v1 counterfactual: D1 with today's consumers, 13 issuers × 19 dates.

| Effect | Enforced today | Today's consumers under D1 |
|---|---|---|
| Anchors | 190 | 247 |
| Evaluation statuses | 198 / 27 / 22 | Unchanged |
| AAPL, HD, JNJ | revenue MISSING | `NET_DEBT` blocks |
| TTMs | 330 | 392 (9 at 370 elapsed) |

**Recognition does not make these valuations usable.** The contract's effects are proposed and unmeasured. Stage 1 adds legacy refusals and makes variant conflicts visible.

## 11. Alternatives

| Alternative | Assessment |
|---|---|
| **Joint contract, staged** (recommended) | Verified identity; variants preserved; enforcement that cannot be bypassed; explicit staging |
| Status quo | Safe. Recommended if D2 or D3 is not approved. |
| D1 without verified identity | **Unsafe:** A2, B, H |
| Recognize 363 only, or separate ids for 53-week years | **Unsafe:** A5 |
| Refuse or log the second colliding variant | **Insufficient:** the first remains consumable and order decides the input (I) |
| A separate "collision record" that consumers must consult | More machinery than variant-distinct ids, which reuse the existing independent-claims rules |
| Identity record without source binding | Unverifiable (E, F). Rejected. |
| Enforcement only via orchestration's lookup | Bypassable. Rejected. |
| Claiming original tokens from parsed numbers | Not achievable (K1). Rejected in favour of D2a or an explicit `PARSED_VALUE_CANONICALIZED` origin. |
| Annualize, rescale or convert currency | Unapproved. Excluded. |

## 12. Proposed acceptance cases (all are proposed outcomes)

### Recognition and records

1. **52-week year** (AAPL FY2024): ANNUAL `ELAPSED_363`, with a verified FACT_DURATION record (stage 2).
2. **53-week year** (HD FY2024): ANNUAL `ELAPSED_370` (stage 2).
3. **Calendar years:** 364/365 days are `ELAPSED_364_365`, and 366 days `ELAPSED_366`.
4. **Rejected spans:** 362, 367–369, 371 and 340 days are OTHER, with no observation, chunk or record.
5. **Quarter and YTD unchanged:** 90, 181 and 272 days classify as today; 97, 188 and 279 stay OTHER.
6. **Instants and `NET_DEBT`:** no record; one submitted is rejected.
7. **Coverage:** a record for another producer's observation is rejected.

### Source binding and tokens

8. **Correct binding:** the chunk exists, its hash matches, and the record verifies.
9. **Incorrect metadata:** each of these is rejected, with no record written:
   - start, end, concept, unit or accession differing from the chunk;
   - a hash mismatch;
   - a foreign document;
   - `float(val_token)` ≠ `reported_value`;
   - a recomputed variant key ≠ the observation's.
10. **Structural failures:** each of these is rejected: end ≠ `effective_at`; an elapsed mismatch; a kind not equal to the classifier's result; inconsistent routing or class; early `recorded_at`.
11. **Raw numeric token:** a response `{"val": 1e3}` decodes to `JsonNumberToken("1e3")`. It is stored as `val_token = "1e3"` with origin `RAW_JSON_TOKEN`, and `reported_value` is 1000.0, as today. Its variant key equals that of `1000`.
12. **Already-parsed number:** an `int` or `float` (not `bool`) records `PARSED_VALUE_CANONICALIZED`, and no original-token claim is made.
13. **Frame-only change:** a re-retrieval in which only `frame` differs yields the same chunk and observation.

### Variants and first-fact bias

14. **Differing numbers, both array orders:** USD-first and EUR-first ingestion produce the **same two observations**. The reverse DCF returns CONFLICTING_EVIDENCE (VALUE_CONFLICT) with both ids, and Change Discovery CONFLICTING_EVIDENCE, identically for both orders.
15. **Equal numbers in different units, both orders:** two observations. The reverse DCF returns CONFLICTING_EVIDENCE (`REPORTED_IDENTITY_CONFLICT`, unit), and Change Discovery NOT_COMPARABLE, for both orders.
16. **Same-unit differing values, same accession:** two observations, giving VALUE_CONFLICT.
17. **A later-run conflicting variant:** after the first observation already has a valid record, the differing variant is appended with its own chunk and record, and the first is unchanged. New evaluations return conflict. A previously stored evaluation is unchanged. OPERATIONAL_REPLAY_AS_OF before the second's `recorded_at` sees only the first.
18. **Same variant, different metadata:** the existing observation is kept, the new chunk is not attached, and the refusal is recorded.
19. **No continuity and no conversion:** variants are never linked as revisions, and nothing converts between units.

### Write boundary and legacy

20. **Pre-write validation failure:** nothing is written.
21. **Interrupted write:** an observation without its record is refused by both engines.
22. **Unverifiable backfill:** a legacy observation cannot be attached; a differing fresh retrieval of a bound variant is refused; an identical one attaches.

### Missing records and bypass

23. **Both missing (Change Discovery):** UNKNOWN (`PERIOD_IDENTITY_MISSING`), never MATCH.
24. **Both missing (reverse DCF):** INSUFFICIENT_EVIDENCE (`MISSING_PERIOD_IDENTITY`).
25. **Lookup bypass:** with `definition_governed_only`, with an all-`None` lookup, and with `period_identities=None`, enforcement still applies. A lookup cannot produce COMPARABLE for governed observations without matching verified records.
26. **Unrelated observations** behave exactly as today.

### Comparisons

27. **The reported defect (A2):** 53-week 530 vs 52-week 520 gives NOT_COMPARABLE, with magnitude `None` (stage 2).
28. **Matrix:**
    - stage 1: 364 vs 365 COMPARABLE, and 366 vs 365 NOT_COMPARABLE;
    - stage 2: 363 vs 363 and 370 vs 370 COMPARABLE, 363 vs 364 NOT_COMPARABLE.
29. **No silent gap (A5):** NOT_COMPARABLE, never a comparison with an older year.
30. **SMG shape (equal values):** CONFLICTING_EVIDENCE in the reverse DCF and NOT_COMPARABLE in Change Discovery. There is no corroboration claim.

### Reverse DCF

31. **Revenue/shares mismatch (H):** INSUFFICIENT_EVIDENCE (`INCOHERENT_SNAPSHOT`), with both groups' ids; no older anchor and no favourable representative.
32. **Override interaction:** with shares overridden, revenue's own missing, conflict and base checks still apply. The override creates no identity.
33. **53-week anchor:** INSUFFICIENT_EVIDENCE (`UNSUITABLE_BASIS`) (stage 2). A 52-week anchor is consumable.
34. **Missing net debt:** still INSUFFICIENT_EVIDENCE. Recognition never makes a valuation usable by itself.

### TTM

35. **Valid record** (G shape): roles = the fiscal year 2024-09-29 → 2025-09-27 (`REVENUE`), prior Q1 2024-09-29 → 2024-12-28 and current Q1 2025-09-28 → 2025-12-27 (`REVENUE_QUARTERLY`), all for the TTM's company. Derived 2024-12-29 → 2025-12-27, 363 elapsed days, kind TTM, verified unit = the inputs' common unit.
36. **Invalid records:** each of these is rejected:
    - an input with **another company**;
    - a fiscal-year input that is not `REVENUE`/ANNUAL;
    - a prior input with `metric_id` ≠ the current input's, or not a quarter/YTD metric;
    - a role set ≠ the derivation inputs;
    - duplicate roles;
    - a broken chain;
    - a derived start ≠ the prior end + 1 day;
    - derived elapsed of 362 or 370 days;
    - mixed units or concepts;
    - an arithmetic mismatch;
    - an input record missing, unverified or not visible;
    - `publicly_available_at` ≠ the maximum of the inputs'.
37. **Stage-1 guard (J):** FY 2024-01-01 → 2024-12-31, prior 2024-01-01 → 2024-04-02, current 2025-01-01 → 2025-03-31. The derived TTM 2024-04-03 → 2025-03-31 (362 elapsed / 363 inclusive) is **not built in stage 1**, with the reason recorded. It is built today.
38. **Guard boundaries:** derived 363–366 days build; 362, 367–369 and 370 do not. Visible input figures in mixed units build nothing.
39. **TTM comparison blocked:** any comparison consumer given governed TTMs returns UNKNOWN. Change Discovery's FACT-only history is unchanged.
40. **TTM valuation:** `revenue_metric_id = "REVENUE_TTM"` gives INSUFFICIENT_EVIDENCE through the existing guard, unchanged.

### Cross-cutting

41. **Point-in-time:** records and variants follow RESEARCH_AS_OF (observation availability) and OPERATIONAL_REPLAY_AS_OF (their own `recorded_at`).
42. **No forbidden substitutes:** `form`, `fy`, `fp` and `frame` do not affect classification. No consumer parses ids, formula text or locators; variant keys are compared by recomputation from the chunk.
43. **Immutability:** no observation, chunk, record, `ExpectationsGap` or `ChangeCandidate` is ever rewritten, and the legacy store is preserved.
44. **Values:** stored values are exactly `float(val_token)`; nothing is annualized, rescaled or converted.

### Value types and replay (Revision 5)

45. **Quoted numeric string:** a raw response `{"val": "1e3"}` decodes to a plain `str`. The covered fact is refused (`STRING_VALUE`), with no observation, chunk or record. This is not ingested as 1000.0, as it is today.
46. **Caller-supplied string:** an already-parsed caller passing `"1e3"` or `"1000"` is refused (`STRING_VALUE`). It is never treated as a raw token.
47. **Other malformed values:** `"abc"`, `True`, `NaN`, `Infinity` and a token whose float overflows are each refused with a recorded reason, never a raised exception and never coerced. `None` takes the existing malformed skip.
48. **Replay across origins:**
    - a raw replay of a raw-bound fact is a no-op;
    - a parsed-caller replay of the same fact keeps the same observation, and its chunk is not attached (refusal recorded);
    - a parsed-first observation is never upgraded by a later raw retrieval.

### TTM input groups and identity (Revision 5)

49. **Current-group disagreement, 260 first:** FY 1000, prior 250, current quarter variants 260 and 270 (same unit and accession). **No TTM** is built, with reason "current group disagrees on value" and both candidate ids.
50. **Current-group disagreement, 270 first:** the same inputs in the other order produce the **identical outcome** (no TTM, same reason). No order produces 1010 or 1020.
51. **Equal-valued variants:**
    - the same value, unit and period from two filings agree. Each filing's TTM is built with its own current input, giving different input-derived ids, both visible;
    - equal numbers in **different units** disagree on unit, so **no TTM**. Today one is built.
52. **Conflicting variant after a stored TTM:**
    - a TTM 1010 was stored from current 260;
    - a later run stores a conflicting current 270 from the same filing;
    - the stored TTM, its record and any evaluation that read it are **unchanged**;
    - a subsequent construction for that current period is **not permitted** (group disagreement under RESEARCH_AS_OF at `B`), so no 1020 TTM is ever built;
    - replaying the construction builds nothing;
    - under OPERATIONAL_REPLAY_AS_OF before 270's `recorded_at`, the group agreed.
53. **Stored variants count:** a disagreeing candidate stored by an earlier run, absent from the current response, still blocks construction.
54. **Selected inputs differ:** when an agreeing, earlier-public fiscal-year candidate becomes available, a new TTM with a new input-derived id is built. The old TTM is never reused, altered or deleted.
55. **Identical replay:** the same inputs give the same TTM id, and the replay is a no-op.
56. **T11 and T12 rejections:** a TTM record whose selected roles verify but whose group contains a disagreeing visible candidate is rejected. So is one whose `observation_id` is not the input-derived id.

### TTM candidate discovery (Revision 6; proposed outcomes)

57. **Interrupted current-variant write:** FY 1000, prior 250 and current 260 have verified records. A same-company, same-metric current-quarter observation for the same end, reporting 270 and visible at `B`, has no record (an interrupted write). Construction is **refused** (`TTM_INPUT_MEMBER_WITHOUT_USABLE_IDENTITY`, role current, with the 270 observation id), never 1010. A TTM record submitted for 1010 is rejected by T11.
58. **Missing identity in the fiscal-year group:** an additional visible FY observation without usable identity refuses, naming it. This holds **even if its value equals 1000**.
59. **Missing identity in the prior group:** the same, for the prior quarter.
60. **Missing identity in the current group, equal value:** a second visible current observation reporting 260, without usable identity, refuses. Agreement of value does not establish identity.
61. **Unusable identity:** a record not yet visible in the evaluation's mode (for example, under OPERATIONAL_REPLAY_AS_OF before the record's `recorded_at`) counts as unresolved. So does a legacy observation without a verified chunk. Each refuses in that mode.
62. **Verified repair, then value conflict:** after verified attach gives the 270 observation a record, it becomes a member. Construction is **refused on value disagreement** (role current, both ids). The repair never leads to 1010 or 1020.
63. **Outside the check:** observations for another company, another metric (for example `REVENUE_YTD_HALF`) or another period end never block, with or without records. A scoped observation without a record whose **verified chunk** shows a different concept is ruled out and does not block.
64. **Replay and history:** replaying construction applies the same discovery rule. A TTM stored before the unresolved observation appeared, and any evaluation that read it, stay unchanged. No deletion, guessed supersession or continuity.

## 13. Historical cases affected

- **Stage 1:**
  - legacy governed XBRL observations are refused until a bound store exists;
  - colliding variants become visible conflicts;
  - TTMs whose derived elapsed days fall outside 363–366 are no longer built (none observed in the #24 sample; J shows the shape);
  - 366-day comparisons become NOT_COMPARABLE (none observed);
  - the numeric-token wrapper leaves valid observations identical (K2, M);
  - quoted strings, `bool` and non-finite values are refused for covered facts;
  - TTMs with disagreeing input groups are no longer built, including equal numbers in different units;
  - TTMs whose input groups contain a visible governed observation without usable identity (for example, a legacy observation or an interrupted write) are no longer built.
- **Stage 2:** AAPL's, HD's and JNJ's annual facts, and SMG's FY2011 363-day fact, become ANNUAL.
- **Tests to revise (D9):** `test_unclassifiable_real_duration_is_skipped_never_guessed` and `InheritedPeriodWindowLimitationTests`. XBRL-sourced engine tests need bound fixtures.
- **Not affected:** the S0b-3 record, #24's outputs and frozen artifacts.

## 14. Remaining uncertainties

- **Currency and unit policy.** Units are now visible and enforced for equality. Whether the reverse DCF should require a particular unit is **not proposed**.
- **Instant flattening.** Debt and cash instants still flatten units; equal numbers in different units collapse for `NET_DEBT` inputs. This is not covered by this proposal.
- **Accession binding.** The document has no typed accession field.
- **Inconsistent-duplicate marking** is not persisted. Variant ids make same-filing duplicates visible as separate claims, but derivation-time marking is not independently checkable.
- **Stage-1 migration cost** and the recoverability of legacy periods.
- **The 366-day policy** and the matrix are pending approval.
- **Narrow evidence.** Transition periods of a supported length cannot be distinguished by dates.
- **Further review may find more gaps.** Revision 6 does not claim the contract is complete.
- **Explicitly outside the Revision 5 correction:** currency policy, instant normalization and the accession-binding limitation.

## 15. Benefit, failure modes, baseline, validation

- **Benefit.** Verified, order-independent, variant-preserving period identity. Incomparable, incoherent or unverifiable uses are refused rather than masked.
- **Failure modes:**
  - stage-1 legacy refusals;
  - an unexpected stage-1 TTM refusal;
  - recognizing a transition or mis-dated period;
  - D1 shipped early;
  - mistaking recognition for usability.
- **Baseline:** the status quo.
- **Validation:** the v1–v6 diagnostics (DEVELOPMENT, reproducible byte for byte). A3/A4, L and N are simulations.
- **Hidden-test result:** none.

## 16. Corrections

**In Revision 6:**

| Revision 5 statement | Correction |
|---|---|
| §6.6 / T11: group members are observations *with* verified FACT_DURATION records | Fail-open: an observation without usable identity disappears from the check (N). Discovery now starts from all scoped visible governed observations, and any member without usable identity that cannot be ruled out by validated source concept refuses construction, naming the ids (cases 57–64). |
| "Decision table (Revision 4)" heading | Corrected to Revision 6 |
| Stage 2: "records with classes 363 and 370 begin to occur" | Stage 2 introduces **ANNUAL** records with those classes. DERIVED_TTM records with class 363 can already exist in stage 1. |

**In Revision 5:**

| Revision 4 statement | Correction |
|---|---|
| Variant-distinct ids and D6 together prevent first-fact selection | Not for TTMs: the builder checks only the fiscal-year and prior groups, among response facts, and the unchanged TTM id keeps the first calculation (L). D6 now requires agreement across **all three** groups, including stored variants (T11). TTM ids derive from the selected inputs (T12), with explicit replay rules (§6.6). |
| D2a: `parse_float=str`, `parse_int=str` establishes the original token | Plain strings cannot distinguish numeric from quoted tokens, or from caller strings (M). Replaced by the `JsonNumberToken` wrapper, with explicit handling of strings, `bool` and non-finite values. |

**In Revision 4:**

| Revision 3 statement | Correction |
|---|---|
| Case 22: refusing to attach a different-unit fact suffices | Insufficient: the first variant stays consumable, and order decides the input (I). Replaced by variant-distinct ids (§6.2c) and cases 14–19. |
| TTM validation without company or role/metric checks | T3 and T4 added |
| D4 unit checks "for every governed observation" with `source_unit` on FACT records only | A TTM's verified unit is the common unit of its inputs, obtained through the typed roles (T10). TTM comparisons are explicitly blocked, and the matrix covers ANNUAL FACT records only. |
| D6 assigned to stage 2 while D3's T-checks enforce it | The guard takes effect in **stage 1**, a documented behaviour change (J). One staging table (§6.8). |
| §6.8: "the matrix's only stage-1 effect is 366" while D5 is in stage 2 | D5 moves to stage 1, with its stage-1 entries stated |
| D2: "the original JSON number token" | Achievable only with the token-preserving fetch (D2a); otherwise `PARSED_VALUE_CANONICALIZED`, with no original-token claim (K) |
| "Revision 3 resolves five contract gaps", and the earlier report that all gaps were resolved | Revision 3 addressed five gaps; review found four more. The contract is not claimed complete. |

**In Revision 3** (retained):
- the both-missing MATCH exception was removed;
- engine-side enforcement;
- source binding and verified attach;
- separate TTM validation;
- revenue/share coherence;
- neutral classes;
- the write boundary.

## 17. Decision

**At proposal (Revision 6, `aa431bc`; preserved):** Pending owner review. D1–D10 are unapproved.

**Owner approval (2026-10-10).** The owner approved the joint contract D1–D10 in Revision 6 at `aa431bc`, with these explicit decisions:
- **D2: approved.** The numeric-token wrapper, the covered-fact value refusals, canonical fact chunks and variant-distinct observation ids (§6.2).
- **D3: schema authorization** for exactly the proposed append-only `ReportedPeriodIdentity` type and repository, with the FACT_DURATION and DERIVED_TTM variants (§6.3).
- **D5: the proposed comparison matrix is adopted** (§6.5). Every comparison involving `ELAPSED_366` is NOT_COMPARABLE. 366-day reverse-DCF bases stay consumable, preserving their current treatment. The two alternatives listed in §6.5 (keeping today's 366 ↔ 364/365 MATCH; refusing 366-day bases) are therefore not adopted, and §6.5's and §14's "pending" notes are resolved by this decision.
- **D6: approved.** The stage-1 length guard, agreement across all three input groups, fail-closed candidate discovery and input-derived TTM ids (§6.6).
- **The remaining contract and the sequencing** are approved as written.

The owner stated that this approval does not establish that the implementation is correct, and does not pass the S0 gate.

**Implementation authorization.**
- **Stage 1 only:** D2–D7 with today's annual classifier unchanged (364–366 elapsed days), as one coherent, reviewable slice on a dedicated branch stacked on this RFC's PR (#25).
- **Stage 2:** D1's annual-recognition expansion (with D9's revision of the two tests that pin 363 days as OTHER) is approved in design, but must not be implemented or activated under this authorization.

**Not authorized:** a general provenance framework, currency conversion, instant normalization, restatement continuity, or any `ENGINE_SPEC.md` edit. Q1 stays closed; Q2–Q6 and the remaining Q7 items stay open. TTM valuation stays disabled. S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.
