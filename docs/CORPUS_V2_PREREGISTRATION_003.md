# Corpus V2 Preregistration -003

**Id:** `CORPUS-V2-PREREGISTRATION-003` · **Supersedes:** `CORPUS-V2-PREREGISTRATION-002` · **Draw:** `CORPUS-V2-DRAW-003` · **Methodology:** `methodology_v2.4`

**Status:** frozen by commit `S`, recorded in the freeze ledger (`src/investment_engine/evaluation/corpus_v2/freeze_ledger.json`). It governs only once merged to `master` with the same content hash `H`. No target-period document, price or outcome has been collected.

**Window:** `T₃` = `preregistered_at` = `reporting_window_start` = **2026-10-03T12:00:00Z**; `reporting_window_end` = **2027-06-30T12:00:00Z**.

**Approval.** The owner approved this design on 2026-10-02 after three methodology/RFC rounds, together with the persisted-schema changes listed in §9. Owner decisions:

- extraction model `claude-opus-5-5`;
- primary labeller `hemu9` (§6).

The machine-checkable record is `src/investment_engine/evaluation/corpus_v2/preregistration_003.py`. `frozen_protocol_003()` renders every rule below as data, and `content_hash_003()` is `H`. If this text and the code disagree, the code at `S` is what was frozen; report the disagreement rather than resolving it.

## 1. What -003 changes, and what it keeps

**Unchanged from -002:**

- the universe, the DJIA-30 as of 2023-12-31;
- the 17 exclusions and their rationale;
- `SIMPLE_RANDOM_HASH_V1` with seed `CORPUS_V2_PREREGISTRATION_001`;
- sizes 10/8 and `documents_per_company = 2`;
- the primary source hierarchy.

The draw reproduces the -002 companies exactly:

- **VALIDATION:** IBM, BA, MSFT, CSCO, MMM, GS, DIS, PG, AXP, V.
- **Reserve:** CVX, CRM, CAT, NKE, INTC, KO, WBA, VZ.

**Changed:**

- **Window:** `preregistered_at` = `reporting_window_start` = `T₃` (a declared upper bound on the freeze instant), and `reporting_window_end` = `T₃` + 270 days.
- **Qualification:** `document_type` now states the metadata-only Q1–Q4 qualification.
- **Missing documents:** `missing_document_replacement_rule` now states the full 0/1/2/>2 rule.
- **Protocol:** -002 left the case-construction protocol open, and -003 freezes all of it (§§2–8).

**Why the window end moved.** -002's fixed 149 days were sized for an Oct 3 start. 270 days covers two further release cycles from any start date. Under the first-two rule, the cap only rescues late companies; it never delays one that already has two releases.

**Issuer CIKs,** frozen from SEC `company_tickers.json` (local copy sha256 `357320d3…86af`):

| Ticker | CIK |
|---|---|
| AXP | 4962 |
| BA | 12927 |
| CSCO | 858877 |
| DIS | 1744489 |
| GS | 886982 |
| IBM | 51143 |
| MMM | 66740 |
| MSFT | 789019 |
| PG | 80424 |
| V | 1403161 |

## 2. Screening: no materiality rule, plus an evaluation-only raw-change screen

The engine runs with no materiality rule, which is the production default. Every comparable change is stored truthfully as `NEEDS_RESEARCH` / `PENDING`:

- nothing is MATERIAL, PROMOTED or REJECTED;
- nothing is written to rejection memory;
- nothing reaches Thesis Watch.

`RawChangeScreening` (`CORPUS_V2_RAW_CHANGE_SCREEN_V1`) is an evaluation-only record type, never written onto a candidate. It applies the first matching row:

| Condition | Disposition |
|---|---|
| `comparability_status != COMPARABLE` | SCREENING_UNKNOWN (NOT_COMPARABLE) |
| `evidence_quality != HIGH` | SCREENING_UNKNOWN (EVIDENCE_NOT_HIGH) |
| `direction == UNCHANGED` | SCREENED_OUT |
| `direction in {INCREASE, DECREASE}` | SCREENED_IN |

The screen refuses any candidate that carries a materiality determination, and any run that had a materiality rule.

- **Corpus V2 Benchmark A** is the SCREENED_IN set.
- **Corpus V2 Benchmark B** is the outcome measurement in §7.

SCREENED_IN does not mean "material", and SCREENED_OUT is not a §63 rejection. The DEVELOPMENT, promotion-based Benchmark A is unchanged and DEVELOPMENT-only.

**Source types** keep their precise provenance labels. Evidence quality is derived from them through an explicit table:

| Source type | Evidence quality |
|---|---|
| `SEC_8K_ITEM_2_02_EXHIBIT` | HIGH (§9 tier 2) |
| `IR_EARNINGS_RELEASE` | HIGH (§9 tier 2) |
| `SEC_XBRL_FILING` | HIGH (§9 tier 1) |
| `SEC_EXHIBIT`, `IR_RELEASE` | UNKNOWN; role-less, never upgraded |

## 3. Availability, eligibility and which copy is read

**Admissible evidence.** All of it is metadata, captured before any target body is opened.

| Evidence | Bound it gives |
|---|---|
| Item 2.02 announcement statement | Lower bound for the announcement only; never evidence about any copy |
| EDGAR acceptance | Exact. Upper bound for the announcement; the SEC exhibit copy's own availability |
| Issuer-channel publication (IR, issuer newswire) | Upper bound for the announcement and for that copy; never a lower bound |

**Never evidence:** the cover-page "date of earliest event reported", the EDGAR filing date, the period of report, the fiscal period end, and retrieval or file times.

**Envelope.** `earliest = max(lower bounds)` and `latest = min(upper bounds)`. If `earliest > latest`, the evidence conflicts. Date-only evidence becomes `[00:00 at UTC+14, 24:00 at UTC−12)`, unless the source states its zone.

**Eligibility.** The whole envelope must lie in `[window_start, window_end)`:

| Precision | Result |
|---|---|
| EXACT | `start ≤ t < end` |
| BOUNDED or DATE_ONLY | `start ≤ earliest` and `latest < end` |
| Straddling either bound | STRADDLES_WINDOW_START or STRADDLES_WINDOW_END; never guessed in |
| UNKNOWN or conflicting | Never eligible |

**Permitted copies,** in precedence order:

1. EX-99.1, otherwise the lowest-numbered EX-99.x;
2. the issuer's IR release of the same announcement.

Amendments, corrections and re-issues are recorded but never read. Newswire copies are evidence only.

**Copy availability `l_r`:**

- SEC exhibit: its own EDGAR acceptance only.
- IR copy: its own channel upper bound only.

**Cutoff `T_eval`** is the minimum `l_r` across the permitted copies (lag 0).

**Body** is the highest-precedence permitted copy with `l_r ≤ T_eval`. A preferred copy that became public later is never used for that case.

**Regression rule:** an Item 2.02 announcement timestamp can never by itself make the SEC exhibit available before EDGAR acceptance. Tested in `tests/evaluation/corpus_v2/test_availability.py`.

## 4. Slots, baselines and partial documents

**Slots:**

- The slots are the first two eligible announcements, ordered by (`latest`, `earliest`, EDGAR accession).
- Later eligible announcements are QUALIFYING_NOT_SELECTED and are never targets.
- Each slot is recorded append-only from metadata, before its body is opened, and is never reassigned or refilled.

**When a slot is UNAVAILABLE.** Only for one of these reasons, recorded with evidence when it occurs:

- NO_KNOWABLE_PERMITTED_REPRESENTATION;
- TEXT_UNOBTAINABLE;
- TEXT_CORRUPT;
- VERSION_UNRESOLVABLE.

**Completeness.** With `k` available slots at window end:

| `k` | Status |
|---|---|
| 2 | COMPLETE |
| 1 | PARTIAL; the document is evaluated like any other |
| 0 | NO_EVALUABLE_DOCUMENT; the company stays in the denominator |

There is no replacement, no widening of the window and no refill. Failures are outcomes, never exclusions.

**Units.** The document case is the unit of evaluation. The company is the unit of sampling and clustering.

**Baselines (K = 4).** The company's other qualifying announcements, with the target rule applied without the window, so UNKNOWN or conflicting envelopes never qualify:

- each must satisfy `latest(b) < earliest(target)`;
- the 4 most recent are taken, ordered by `latest`;
- each is read through its highest-precedence permitted copy with `l_r ≤` the target's `T_eval`;
- they are never chosen by content.

## 5. Engine run and extraction

**Engine run.** One fresh repository bundle per target, holding only the target body and its baseline bodies. The run is `run_historical_case` with these settings:

| Setting | Value |
|---|---|
| Point-in-time semantics | `RESEARCH_AS_OF(T_eval)` |
| `materiality_rule` | `None` |
| `max_baseline_periods` | 8 |
| Theses, decisions, expected events | none |
| Partition | VALIDATION |
| Evidence provenance | GENUINE_HISTORICAL |
| Thesis provenance | NOT_APPLICABLE |
| `company_id` / `security_id` | both the ticker |
| `evaluation_date` | `T_eval` |
| `ingested_at` / `recorded_at` | actual processing time, never backdated |

**MetricDefinitions.** ORDERS, BACKLOG, COMPARABLE_SALES and PRICING, with `unit=None`. Each value's semantics travel on its typed document-derived fact.

**Extraction calls.**

- **One call per document.** One frozen request goes to `claude-opus-5-5` with:
  - `max_tokens` 16000;
  - effort `high` and adaptive thinking;
  - structural JSON-schema output;
  - no sampling parameters, tools or fallbacks.
- **Retries.** Up to 3 attempts per run, only for:
  - a transport failure (connection, timeout, 429/5xx);
  - non-JSON output (including a refusal or truncation);
  - a structural schema violation.

  Nothing about the extracted values ever causes a retry. A run that never succeeds leaves the document EXTRACTION_FAILED, which is an outcome.
- **No duplicate calls** (content-addressed). The identity is the canonical hash of:
  - the document content sha256;
  - the prompt id and sha256;
  - the response-schema sha256;
  - the model id;
  - every output-affecting parameter.

  A recorded success is reused, so no call is made. A failure is never a cache hit. Changed content, prompt, model or parameters produce a new identity. Records are immutable and append-only. They hold the raw provider response, the parsed output, provenance, usage and cost.

**Deterministic validation** (`CORPUS-V2-EXTRACTION-VALIDATOR-003`). Checks run in this order:

1. allowlist;
2. closed vocabularies;
3. allowed combinations;
4. CONSOLIDATED scope;
5. verbatim quote;
6. numeral as a token;
7. a scale derived from the alias immediately after the numeral;
8. unit cue;
9. `|value| = numeral × scale`;
10. direction: RATE_OF_CHANGE needs a sign-consistent direction; FLOW_AMOUNT and STOCK_LEVEL must have none.

**Closed vocabularies:**

| Field | Values |
|---|---|
| `value_kind` | RATE_OF_CHANGE, FLOW_AMOUNT, STOCK_LEVEL |
| `unit` | PERCENT, PERCENTAGE_POINTS, USD, COUNT |
| `comparison_basis` | YOY, YOY_ORGANIC, YOY_CONSTANT_CURRENCY, SEQUENTIAL, NONE |
| `period_scope` | QUARTER, FULL_YEAR, YEAR_TO_DATE, POINT_IN_TIME |

**Metric types.**

- Materialized: ORDERS, BACKLOG, COMPARABLE_SALES, PRICING.
- Kept as claims only: GUIDANCE, CAPACITY, CAPITAL_ALLOCATION_ACTION.

**Canonical forms.** For each metric, the first form present in the document wins. Only QUARTER and POINT_IN_TIME forms are materialized; conflicting values at the winning form materialize nothing.

| Metric | Forms, in precedence order |
|---|---|
| COMPARABLE_SALES | (RATE, PERCENT, YOY, QUARTER) › (RATE, PERCENT, YOY_CONSTANT_CURRENCY, QUARTER) |
| ORDERS | (RATE, PERCENT, YOY, QUARTER) › (RATE, PERCENT, YOY_ORGANIC, QUARTER) › (FLOW, USD, NONE, QUARTER) › (FLOW, COUNT, NONE, QUARTER) |
| BACKLOG | (STOCK, USD, NONE, POINT_IN_TIME) › (RATE, PERCENT, YOY, POINT_IN_TIME) |
| PRICING | (RATE, PERCENT, YOY, QUARTER) › (RATE, PERCENT, SEQUENTIAL, QUARTER) |

**Comparability.**

- When both sides state all four fields (unit, basis, value_kind, period_scope), the pair is comparable only if all four are equal.
- Legacy facts (neither new field on either side) keep the unit/basis rule.
- Any other mix is UNKNOWN.

**If the model becomes unavailable mid-study,** the remaining documents are EXTRACTION_FAILED. No other model is ever substituted.

## 6. Labels

**Labellers.**

- One primary human labeller (`HUMAN_JUDGMENT`), named in the frozen record: **`hemu9`** (the repository owner, designated 2026-10-03 under the blinding commitment).
- An optional second labeller works blind to the first. Labels are reported per labeller and never averaged.

**Reference step,** per target and done first. The labeller sees only the target and its baselines. They list the developments they judge RELEVANT_INTERESTING: a type from the allowlist or OUT_OF_SCOPE, a direction, free text and a confidence.

**Candidate step** (§48 schema).

- **Shown:** the metric, the current and prior values with their quotes and documents, comparability and direction.
- **Hidden:** the screen disposition, Benchmark B, prices, returns, news, later documents and the other labeller.
- **Labels:**
  - relevance;
  - action;
  - `extraction_correct`;
  - `comparison_valid`;
  - closed reason codes;
  - free text and a confidence.

**Blinding.**

- Every record attests that the labeller has seen no post-release price, return or news.
- Exposed records are kept, counted and excluded from primary results.
- Revisions are append-only supersessions.
- Primary results use the last attested label in each chain.

**Lock.** One global label lock at study close hashes the full label set. No price is acquired before the lock.

## 7. Timing and outcomes (Corpus V2 Benchmark B)

**Timing.** The engine runs at `T_eval`. Outcomes are measured later, kept separate, and never feed the engine, the screen or any label.

**Calendar.** NYSE (America/New_York), with 16:00 regular and 13:00 early closes. Holidays and early closes for 2026–2028 are captured from nyse.com (HTML sha256 `79602f7b…9bad`).

**Event session.**

- `s_e` and `s_l` are the first sessions whose close is at or after `earliest` and `latest`.
- If they differ, the row is EVENT_SESSION_AMBIGUOUS and has no vector.
- Otherwise S = `s_l`, and the anchor is `latest`.

**Measurement.**

- **When:** `outcome_as_of` is the close of S+5. Prices are used only if public by then, and acquired once, after the label lock.
- **What:** the event-day, +1 and +5 session returns, plus market excess against SPY, exactly as `RepricingEngine` defines them.
- **Not computed:** no sector benchmark (never fabricated), no classification rule, and no horizon beyond +5.
- **Body check:** the candidate must have been read from the slot's own chosen body.

## 8. Analysis plan (frozen)

**Primary results,** each as n/d:

- **In-scope recall:** attested reference developments of a materialized type, matched by a SCREENED_IN candidate of the same slot and metric type.
- **All-scope recall:** the same numerator over all attested reference developments.
- **Screen precision:** SCREENED_IN candidates labelled RELEVANT_INTERESTING, over SCREENED_IN candidates with an effective label.
- **Extraction accuracy:** TRUE over TRUE+FALSE.
- **Benchmark B:** repricing vectors by label class, descriptive only (counts and medians).
- **Completeness counts.**

**Reporting.** Every figure is reported overall and per company, with a COMPLETE-companies-only sensitivity alongside.

**Not allowed:** composite scores, significance tests, edge claims, pooling with DEVELOPMENT, and post-hoc horizons or metrics.

**Study close.** Five sessions after the last slot's announcement once every company is COMPLETE; otherwise five sessions after the window end. Then, in order:

1. the label lock;
2. price acquisition;
3. outcomes;
4. the analysis, run once.

## 9. Code and schema frozen at S

These changes are owner-approved:

- `HistoricalEvaluationCase.thesis_provenance` (tri-state) replaces `is_real_historical_thesis`. The DEVELOPMENT migration is a relabelling only.
- `DocumentDerivedMetricFact` and `ObservationComparisonSemantics` gain optional `value_kind` and `period_scope`. `direction` is now optional, absent only for flows and levels. The extraction `input_hash` now includes the document content hash.
- The tier map gains three precise source types.
- `run_historical_case` gains `ingested_at`, the extraction model/prompt version parameters and `company_securities`.
- The `evaluation/corpus_v2/` package. Every primary artifact carries a `PreregistrationBinding` (id, `S`, `H`), and only `binding_for` issues one.

## 10. Freeze, validity, governance and amendments

- **Valid:** the earliest GitHub server-side record of `S` (PR `created_at` or a push or branch-create event) is at or before `T₃`. Git dates are never evidence. The evidence is copied into the append-only freeze ledger.
- **Ledger is not hashed:** the ledger is evidence about the frozen artifact, not part of `H`, because recording `S` and `H` inside the hashed content would be self-referential. A ledger-only change appends the FREEZE entry (`S`, `H`, server timestamps) and the GOVERNANCE entry (the master merge commit and `H` verified on master), and touches nothing `H` covers.
- **Governing:** only once merged to `master` with the same `H`, recorded as a GOVERNANCE ledger entry. `binding_for` refuses until then.
- **Later code:** any later change to code that touches targets yields post-freeze results only.
- **Amendments:** any change needs a new, never-reused id, a supersedes link, a reason and an exposure attestation. Its window starts at or after its own freeze. Nothing is grandfathered, and a company exposed before the amendment loses VALIDATION status.
- **History:** -001 (INVALID: its first server record was after its declared instant, and its window preceded its freeze) and -002 (VALID, never merged) are preserved at their SHAs and in the ledger.

## 11. Exposure attestation

Before this freeze, no process fetched, read or inspected any of the following for any of the 18 eligible companies:

- any target-period document body or results release;
- any price, return or outcome;
- any pre-window release.

**What was inspected:**

- the 18 company identities;
- the VALIDATION issuers' CIK/ticker/title rows in SEC `company_tickers.json`;
- NYSE's holiday page;
- DEVELOPMENT (Corpus V1) documents of excluded companies only.

The extraction prompt was written and tested only on those DEVELOPMENT documents.

**Disclosure:** the designing model holds general public background knowledge of these companies from before June 2026, which is before any target period. Metric scope follows a cohort-independent rule.
