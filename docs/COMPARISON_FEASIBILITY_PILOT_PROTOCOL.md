# Comparison Feasibility Pilot: Protocol

**Status: PROPOSED — EXECUTION UNAPPROVED.** Drafted 2026-10-25 UTC against `master` at `2df64275f15b89bfa1c656ab94ebee470b0a4690`. This is a study design only.
- **No step below has been run.** Nothing was collected, no issuer was adjudicated, no model was called, and no script, schema, canonical record or production change was made.
- **Any execution needs a separate owner authorization.** That authorization would name the tiers it covers and their budgets (§6).
- **Nothing here changes methodology.** The governing contract is [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc) and the decision sections it cites. Where this protocol and a decision section differ, the decision section governs, and the difference is a defect to report.
- **Gates: all unchanged.** Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.

## 1. Question and non-goals

**Question.** Can the approved implied-versus-underwritten comparison contract support a real comparison for any issuer in the existing DEVELOPMENT census? For each case, which obstacles are of which kind?
- **Substantive scope exclusions:** an approved rule excludes the case on eligible evidence.
- **Missing evidence:** the evidence has not been collected, is not visible at T, or was not found.
- **Unresolved criteria:** the case needs an owner decision or interpretation.
- **Absent underwriting assumptions:** the case needs a branch input.
- **Unimplemented or unauthorized capabilities.**

**Not a goal.** The study does not aim to:
- produce a comparison;
- estimate coverage beyond these 13 cases;
- assess any investment;
- relax a rule.

Schemas, implementation and activation are known to be unauthorized. They are recorded once, as a fixed footer (§7), not rediscovered per case.

## 2. Fixed cases and timing

### 2.1 Cases

**The universe is the 13-issuer DEVELOPMENT census, unchanged:** AAPL, AMGN, DOW, HD, HON, JNJ, JPM, MCD, MRK, SMG, TRV, UNH and WMT, identified by CIK.

**Provenance:**
1. The issuer set is CORPUS-V2-PREREGISTRATION-003's DEVELOPMENT-exposed `EXCLUDED_COMPANY_IDS`. [`S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md`](S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md) §1 reused it as `SAMPLE` in `diagnostics/s0b3_restatement_incidence/measure.py`.
2. The Q2 study froze it as its Arm A census on 2026-10-23 UTC: [`diagnostics/q2_share_count_study/preregistration.json`](../diagnostics/q2_share_count_study/preregistration.json), sha256 `43369aa7…`, field `issuers`.

**Fixed, with no selection.** Cases are not selected for likely success. A case that is excluded, unresolved or lacks evidence stays in the table, and nothing replaces it. The cases are DEVELOPMENT-exposed, so this is not a blind or held-out test, and no VALIDATION or hidden-test evidence is read.

### 2.2 Research cutoff

**Proposed: T = `2026-10-01T00:00:00Z`.** The reasons:
- **It is already frozen.** It is the Q2 census's T₀ and the s0b3 extract's `CUTOFF`. That keeps case identity and the existing artifacts' visibility rules aligned, and fixes T before any comparison condition is evaluated.
- **The latest 10-Ks are in.** Every census case's latest original 10-K has an availability bound before T: the latest is HD's, bound 2026-03-18 (`corrected/arm_a_cases.csv`).
- **It is in the past.** Nothing after T can leak into a run made now. Evidence public by T but recorded later is eligible (backfill; share-denominator RFC §3.5).

**What it does not do.** The cutoff is not chosen to improve outcomes, and it is never moved after execution starts.

**Disclosed exposure.** The Q2 study's share-count observations at this cutoff are already known (share-denominator RFC §6.2).

**A different cutoff** would be a protocol amendment made before execution, never during it.

### 2.3 The snapshot and five distinct times

**The census's fiscal dates do not establish E.** The census E is a 10-K `reportDate`, selected by the study's own rule. SN-C selects E differently:
- **Select:** E is the latest period end among the annual `REVENUE` metric's observations visible under `RESEARCH_AS_OF(T)`. This counts observations whose identity is unresolved, whose values conflict or whose base is unsuitable. The selection is made before any check.
- **Validate at that E:** the approved refusals apply unchanged. If any applies, every IS-13C sub-condition is `UNKNOWN` (`SNAPSHOT_NOT_ESTABLISHED`).
- **No older-period fallback.** A refusal never moves E backwards, and diluted-share period ends take no part ([share-denominator RFC §3.0](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#30-ordering-and-the-comparison-snapshot)).

**The study records the selected E, and the census E beside it.** Any difference is recorded as an observation, and neither date is substituted for the other.

**The five times are kept distinct in every record:**

| Time | Meaning | Source in this study |
|---|---|---|
| **E** | Snapshot instant, selected by SN-C | The `REVENUE` observations visible at T |
| **b** | Each P-1 candidate's presentation basis date | That candidate's presenting filing |
| **d = E** | Price date (NC-1) | The priced security's trading record |
| **Public availability** | The conservative, latest plausible bound of each item | The filing-date bound or accession-attributed availability (N2-D); never a guessed exact instant |
| **Recorded time** | When this system recorded the item | `recorded_at`. It is used for audit only, never for eligibility. `OPERATIONAL_REPLAY_AS_OF` is not used |

**Point-in-time semantics:** `RESEARCH_AS_OF(T)` throughout (IS-15).

## 3. What each governing condition requires

**Evidence types:**
- **H:** historical evidence about the issuer or market at or before E, public by T.
- **A:** an underwriting-branch assumption.
- **C:** an unresolved owner criterion or interpretation.
- **I:** a capability that is approved but unimplemented, or unauthorized.

| Condition | What it requires | Type | Note |
|---|---|---|---|
| SN-C selection and validation | Annual `REVENUE` observations at T; identity, value and base refusals; `NET_DEBT` at E | H, I | SN-C is approved but is not the engine's implemented snapshot rule, which is the standalone S0b-2 anchor. Applying it needs a preregistered deterministic study script |
| IS-9 | `NET_DEBT` solved under N2 at E, with cash member `CASH_AND_EQUIVALENTS` | H | N2 is implemented; it must be evaluated at SN-C's E, not at a standalone anchor |
| IS-10 | Cash eligibility at E (accounting RFC §7.2) | H, I | Needs an authorized P-8 record |
| IS-11 | No share-based awards or other potentially dilutive instruments outstanding at E | H, I | Needs an authorized P-8 record. Unresolved existing awards are excluded from scope (accounting RFC §8.3) |
| IS-12C | A single class of common stock | H, I | Needs a P-8 record |
| IS-13Ca–Cc | P-1 candidates K(E, T), their entity binding, value, unit, precision and agreement; the security mapping | H, I | Deterministic from instances; the mapping needs a P-8 record |
| IS-13Cd | Scale by the approved QD-5 design, on each candidate's own inline document | H, I | Design approved and incorporated; the prototype is not certified, and there is no operational result (QD-5 RFC §17.4). Strict script boundary |
| IS-13Ce | b for every agreeing candidate; compatibility with d | H, C | Trivial when b = d = E. Otherwise it needs QD-6, which is unapproved |
| IS-13Cf | Nothing at d = E | — | `PASS` with `EMPTY_WINDOW` (NC-2). This establishes only that the window is empty |
| IS-14 | The issuer is non-financial | H, C | Banks, insurers and brokers are excluded. A borderline classification is an owner interpretation and is not decided here |
| IS-15 | Every input under `RESEARCH_AS_OF(T)` with conservative bounds | — | Applied by the study itself |
| IS-1 | US GAAP filer; interest paid and received classified in operating cash flow | H | Issuer reporting attributes |
| IS-2 to IS-6 | Tax, interest, operating-cash-flow and investing conditions | H and/or A; **C** | The records do not say whether these constrain the historical statements, the branch's projections, or both ("every year" reads as forecast years). The study records historical features as observations, never as failures of a forecast condition, and lists the reading as an owner question |
| IS-7, IS-8, IS-16 | Acquisition timing, `SBC_c`, future-grant terms | A | Forecast only. No branch exists (P2 is gated). Zero acquisitions or zero SBC are never assumed |
| R-1, R-6 | Discount rate; a constant-parameter branch | A | No branch exists, and none is invented |
| NC-1 price | An admissible unadjusted close of the priced security on E, visible at T | H, I | See §4, S7 |
| NC-3 | `SAME_INSTANT_ASSUMED`, labelled | — | Any eligible evidence of differing states at the close and at the instant is recorded |
| C5, C6, scope claims | Preferred stock, non-controlling interests and debt-like claims outside `NET_DEBT` | H, I | Observations only; adjustment lines need records |
| QD-7 | — | — | Not a prerequisite at d = E (§25.1) |

**Research observations, not operational statuses.** The study records the categories below and never writes `PASS`, `FAIL` or `UNKNOWN` as an operational condition status. An operational status requires the authorized records, schema and implementation that do not exist.

| Category | Meaning |
|---|---|
| `OBS_INCOMPATIBLE` | Eligible evidence establishes that an approved rule excludes the case. Each one is a substantive scope exclusion |
| `OBS_CONSISTENT` | The evidence seen is consistent with the condition; an operational status still needs its record and implementation |
| `OBS_GAP` | The evidence is not collected, not visible at T, or not found. **A search that finds nothing is a gap, never proof of absence** |
| `OBS_CRITERION` | The case needs an owner decision or interpretation |
| `OBS_ASSUMPTION` | The case needs a branch input |
| `OBS_CAPABILITY` | The case needs an unimplemented or unauthorized capability |

## 4. Early feasibility screen

The screen is ordered so that checks able to establish a concrete incompatibility, or a decisive gap, run before expensive work. Tier 0 (§6) runs every item for every case, so the table is complete.

| # | Check | Can establish | Cannot establish |
|---|---|---|---|
| **S1** | **Financial scope (IS-14).** Issuer classification from filing metadata and the issuer's own description | `OBS_INCOMPATIBLE` for an issuer evidenced as a bank, insurer or broker | That a borderline issuer is in or out. That is `OBS_CRITERION` |
| **S2** | **SN-C E, and whether E is a trading day.** Select E (§2.3), then check it against an exchange calendar for the priced security's exchange | A non-trading E is refused under NC-1 (`NO_ADMISSIBLE_PRICE_AT_E`): `OBS_INCOMPATIBLE`. **No adjacent trading day is substituted** | A trading-day E does not establish a price |
| **S3** | **Existing awards and instruments at E (IS-11).** Award and instrument facts at instant E in the presenting filing, plus its award notes | A disclosed positive outstanding quantity at E: `OBS_INCOMPATIBLE` | Absence. No such fact found is `OBS_GAP` |
| **S4** | **Share class and security mapping (IS-12C, IS-13Ca).** Registered classes, the class of the priced security, and the CIK-to-security mapping | Evidence of more than one class of common stock: `OBS_INCOMPATIBLE` | A single class or the mapping, without a P-8 record: at most `OBS_CONSISTENT` |
| **S5** | **Snapshot and net debt (SN-C validation, IS-9).** The SN-C refusals at E; `NET_DEBT` under N2 at E | A refusal at E or an unsolved `NET_DEBT`, each recorded with its reason | Cash eligibility (IS-10) |
| **S6** | **P-1 candidates and their own inline documents (IS-13Ca–Cd).** Every fact in K(E, T); each candidate's presenting inline document; the strict script boundary | No candidate: `OBS_GAP` or `OBS_INCOMPATIBLE`, depending on whether K's collection is complete. A document with a script: IS-13Cd undetermined, recorded as is, **with no script removal and no A-SCRIPT** | Scale verified operationally |
| **S7** | **An admissible unadjusted close on E (NC-1).** A source whose close on E is on an unadjusted basis and visible at T | Conflicting visible closes, or only split-adjusted or unknown-basis closes: `OBS_INCOMPATIBLE` under the price-basis rule | A historical bar's unadjusted basis without split-history evidence |

**Known constraints relevant to S2, S5, S6 and S7, recorded for planning.** None of these is a result.
- **S2, weekend period ends.** Four census E values fall on a weekend: AAPL 2025-09-27 (Saturday), HD 2026-02-01 (Sunday), JNJ 2025-12-28 (Sunday) and WMT 2026-01-31 (Saturday). This is calendar arithmetic on census dates. It is not SN-C's selection, which S2 must make first.
- **S5, the s0b3 extract's period window ends 2025-12-31** (`measure.py`, `PERIOD_END_LAST`). It cannot represent an annual period ending later. For a case whose latest annual period at T may end after that date (the census records this for HD and WMT), SN-C selection on that extract would be truncated and is not admissible. Such a case's E is `OBS_GAP` until the observations are collected.
- **S5, prior standalone runs.** The earlier runs on #24's DEVELOPMENT stores, at the standalone anchor, recorded `NET_DEBT` blockers and a WMT revenue cross-concept conflict (`IMPLEMENTATION_PLAN.md` §10.7). These indicate where SN-C validation may refuse. They are not SN-C results and are not reused as findings.
- **S6, the census's filing window.** In-scope filings were limited to those with a bound at or before E + 180 days. 10-Qs filed between that bound and T, which can carry instant-E facts, were not collected. K(E, T) is therefore incomplete in existing evidence.
- **S6, local inline documents.** Only MCD, WMT and JNJ have their own inline document locally, and each contains a script (QD-5 RFC §15–§17).
- **S7, the engine's price path.** The existing path tags historical bars `SPLIT_ADJUSTED_ONLY` unless split history is verified by the caller. Without that verification it bounds availability at ingestion time, which is after T (`point_in_time/market_data.py`). Whether any source supplies an admissible unadjusted close on E visible at T is therefore open.

## 5. Evidence inventory (planning only) and later requirements

### 5.1 Existing artifacts that could be reused

Each is hash-verified against its committed manifest before use.

| Artifact | Contents | Limits |
|---|---|---|
| `diagnostics/q2_share_count_study/` (`preregistration.json`; `corrected/arm_a_cases.csv`, sha256 `df84c99e…`; `retrieval_manifest.json`, `99f52644…`; `corrected/facts.csv`) | Census, cases, and 78 retrieved items: 32 XBRL instances, 32 filing indexes and 14 submissions files. For each case they include its original 10-K instance and one later 10-Q instance. Raw files are under `data/` (git-ignored), with hashes in the manifest | Filings only up to E + 180 days; instances only, except for three inline documents |
| `diagnostics/q2_share_count_study/stage2_pilot/collection_manifest.json` (`4f8d4faa…`) | Inline documents and linkbases for MCD, WMT and JNJ | None contains a P-1 candidate (share-denominator RFC §6.2) |
| `diagnostics/s0b3_restatement_incidence/` (`fetch_manifest.json`, `e176e231…`; `in_scope_facts.csv`, `394678c5…`) | Companyconcept data for revenue, debt, cash and diluted shares for all 13, retrieved 2026-10-11 UTC | Period ends 2021–2025 only; companyconcept carries no `decimals` |
| `diagnostics/qd5_scale_extraction/` | The QD-5 prototype and its recorded outputs | Not certified; its defaults differ from the approved configuration (QD-5 RFC §17.3) |

**Not used as evidence:**
- the Stage 2 model readings (P-6);
- the 153-item Stage 1 review queue and PILOT-POST-1. They stay pending and unclassified.

### 5.2 What later execution would require

Each item needs its own authorization.
- **A preregistration.** A frozen copy of this protocol, with T, the case list, the S1–S7 rules and the output formats, hash-pinned before any run, in the style of the Q2 preregistration.
- **Deterministic study scripts** (standard library or the existing engine, read-only):
  - SN-C selection and validation;
  - N2 evaluation at E;
  - K(E, T) enumeration and candidate checks;
  - the calendar check;
  - QD-5 evaluation under the approved configuration only (`P0`; no V-EX, V-PROSE or A-SCRIPT; `TR4_NUM_DOT_DECIMAL` and `XS_INTEGER`).

  Where the uncertified prototype is used, its outputs are labelled diagnostic.
- **New collection (tier 1):**
  - SEC submissions and every 10-K, 10-K/A, 10-Q and 10-Q/A visible at T with instant-E facts;
  - their primary inline documents;
  - `REVENUE` observations for periods after 2025-12-31 where needed;
  - one exchange-calendar source;
  - one price source named in advance, with any split-history evidence it provides.

  There are no fallback sources and no P-2 to P-7 paths.
- **Semantic review (tier 2):** for award notes (S3), class (S4) and debt-like or non-controlling claims. Two independent human reviewers, blinded to each other, each citing the document location. Disagreements are preserved, not resolved. **Model-assisted review is excluded** unless a separate protocol with its own budget is approved.

## 6. Execution boundaries, budgets and stopping rules

| Tier | Scope | Proposed budget | Needs |
|---|---|---|---|
| **0** | S1–S7 on the §5.1 artifacts only, every case | No network requests; at most 2 working days of review effort | Authorization of tier 0 and its scripts |
| **1** | New collection, only for cases with no `OBS_INCOMPATIBLE` after tier 0 | At most 30 SEC requests per case and 300 in total, at no more than 5 requests per second with the declared User-Agent, and at most 3 attempts per item; one price source; one calendar source | Separate authorization |
| **2** | Semantic review, only for cases still without `OBS_INCOMPATIBLE` | At most 4 reviewer-hours per case | Separate authorization |

The budgets are proposed and fixed at authorization. Exceeding one stops the tier and is reported.

**Boundaries:**
- Every candidate, competing claim and missing case is preserved.
- No fallback source, script removal, A-SCRIPT, relaxed scale rule, adjacent trading-day price, rescaling, roll-forward or assumed zero.
- Reuse of existing artifacts and new collection are reported separately.

**Stopping rules:**
- **Per case:** tier 0 is completed for every case. A case with any `OBS_INCOMPATIBLE` receives no tier 1 or tier 2 work.
- **Global:** the study stops after tier 0 if every case has an `OBS_INCOMPATIBLE`. It stops after tier 2, or at any exhausted budget, otherwise.
- **The study stops with a report, never with a rule change.** A finding that every case is excluded or unresolved is a legitimate result, and it triggers no relaxation.

## 7. Deliverables and decision

**The per-case table.** One row per case and condition, with:
- the case and its CIK;
- the SN-C E (with its source and availability bound) beside the census E;
- each candidate's b;
- whether d = E is a trading day;
- the condition;
- its evidence type (§3);
- its observation category;
- the evidence: accession, document location and sha256;
- the reasons;
- the tier.

A case summary lists its first decisive blocker and every blocker by category.

**Fixed footer, the same for every case:**
- the D17 schema, implementation, activation and P-8 records are unauthorized;
- no branch exists (R-1, R-6, IS-7, IS-8, IS-16).

**What results could justify commissioning, as separate owner decisions only:**
- **Exclusions under an approved rule** (for example IS-11 or IS-14): a proposal for the excluded treatment. One example is an existing-award claim treatment, which accounting RFC §8.3 says requires separate approval.
- **Weekend or holiday E** (NC-1): a valuation-time decision. The study recommends none.
- **IS-2 to IS-6 and borderline IS-14:** an owner interpretation.
- **Gaps only:** authorization for acquisition or for P-8 records.

**What the results cannot establish:**
- that any comparison passes, or would pass after collection;
- coverage outside these 13 DEVELOPMENT-exposed, large-cap cases;
- any investment conclusion or performance;
- that the QD-5 prototype implements the design;
- a QD-6 standard;
- the correctness of any filing.
