# Comparison Feasibility Pilot: Protocol

**Status: PROPOSED — EXECUTION UNAPPROVED.** Revision 2, 2026-10-25 UTC. Revision 1 was `2853e48`; this revision supersedes it and is still a study design only (§0 lists the changes).
- **No step below has been run.** Nothing was collected, no issuer was adjudicated, no model was called, and no script, schema, canonical record or production change was made.
- **Any execution needs a separate owner authorization.** That authorization would name the stages it covers, the sources, the reviewers and the budgets (§6).
- **Nothing here changes methodology.** The governing contract is [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc) and the decision sections it cites. Where this protocol and a decision section differ, the decision section governs, and the difference is a defect to report.
- **Gates: all unchanged.** Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.

## 0. Revision 2 changes

| # | Revision 1 issue | Revision 2 |
|---|---|---|
| 1 | Exclusion, missing evidence and disagreement were merged. An unusable price counted as an exclusion | A finer observation vocabulary (§4.1). Only an adequately established exclusion stops a case (§4.3). Gaps, conflicts, provisional readings and exhausted budgets never do |
| 2 | Semantic checks sat in the first tier, but review came only in the last tier, which excluded cases never reached. Checks that depend on E could run before E existed | Mechanical inventory is separated from semantic findings (§5). A semantic exclusion needs the required review first. E-dependent and identity-dependent checks wait for their prerequisites, and `NOT_ASSESSED_PREREQUISITE` is distinct from an adverse finding |
| 3 | Collection presupposed knowing each filing's contents. Budgets were partial | The filing universe is enumerated from metadata first, collection completeness is defined, and limits are proposed across all sources (§6) |
| 4 | The price-path account was inaccurate | Corrected from the producers' code. Price basis, public availability and revision history are kept separate (§4.4) |
| 5 | "Nothing after T can leak" | Replaced by explicit availability filtering, and separate economic, publication, presentation and retrieval times (§2.3) |
| 6 | IS-2 to IS-6 were described as unspecified | What accounting C4 and accounting §6.3 establish is stated, and only the remaining question is isolated (§3.1) |

## 1. Question and non-goals

**Question.** Can the approved implied-versus-underwritten comparison contract support a real comparison for any issuer in the existing DEVELOPMENT census? For each case, which obstacles are of which kind?
- **Established scope exclusions:** an approved rule excludes the case on eligible evidence.
- **Missing or incomplete evidence.**
- **Conflicting evidence.**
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

**The universe is the 13-issuer DEVELOPMENT census, unchanged:** AAPL, AMGN, DOW, HD, HON, JNJ, JPM, MCD, MRK, SMG, TRV, UNH and WMT, each identified by its census CIK.

**Provenance:**
1. The issuer set is CORPUS-V2-PREREGISTRATION-003's DEVELOPMENT-exposed `EXCLUDED_COMPANY_IDS`. [`S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md`](S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md) §1 reused it as `SAMPLE` in `diagnostics/s0b3_restatement_incidence/measure.py`.
2. The Q2 study froze it as its Arm A census on 2026-10-23 UTC: [`diagnostics/q2_share_count_study/preregistration.json`](../diagnostics/q2_share_count_study/preregistration.json), sha256 `43369aa7…`, field `issuers`.

**Fixed, with no selection.** Cases are not selected for likely success. A case that is excluded, unresolved or lacks evidence stays in the table, and nothing replaces it. The cases are DEVELOPMENT-exposed, so this is not a blind or held-out test, and no VALIDATION or hidden-test evidence is read.

### 2.2 Research cutoff

**Proposed: T = `2026-10-01T00:00:00Z`.** The reasons:
- **It is already frozen.** It is the Q2 census's T₀ and the s0b3 extract's `CUTOFF`. That keeps case identity aligned with existing artifacts, and fixes T before any comparison condition is evaluated.
- **The latest 10-Ks are in.** Every census case's latest original 10-K has a filing-date bound before T: the latest is HD's, 2026-03-18 (`corrected/arm_a_cases.csv`).

**What it does not do.** The cutoff is not chosen to improve outcomes, and it is never moved after execution starts.

**Disclosed exposure.** The Q2 study's share-count observations at this cutoff are already known (share-denominator RFC §6.2).

**A different cutoff** would be a protocol amendment made before execution, never during it.

### 2.3 Time rules

**A past cutoff prevents nothing by itself.** A source retrieved today returns what is known today: later filings, revised series and amended values. **Every input is therefore filtered by a defensible public-availability bound ≤ T, under `RESEARCH_AS_OF(T)`.**
- **What the bound is:** for an SEC filing, the conservative bound used by the Q2 study (23:59:59 at UTC−05:00 on the EDGAR `filingDate`), or a later bound wherever the record allows one. The latest plausible bound is always used, never a guessed exact instant.
- **No bound, no eligibility.** An item with no defensible bound is ineligible and is recorded as a gap. It is never assumed to be available.

**Eligible historical evidence includes:**
- **disclosures made after E but public by T,** such as the 10-K for the year ending E, and later 10-Qs presenting E comparatives;
- **evidence of basis-changing events between E and a candidate's presentation basis date b** (for IS-13Ce), provided that evidence is itself public by T.

**Five kinds of time are kept separate in every record. None is substituted for another:**

| Kind | Examples | Role |
|---|---|---|
| **Economic date** | E; a period end; an event's effective date; the trading date d = E | What the evidence is about |
| **Publication bound** | The filing-date bound; accession-attributed availability (N2-D) | Eligibility under `RESEARCH_AS_OF(T)` |
| **Presentation basis** | b for each P-1 candidate | IS-13Ce |
| **Retrieval time** | When this study fetched the artifact | Provenance only |
| **Recording time** | `recorded_at` | Audit only. `OPERATIONAL_REPLAY_AS_OF` is not used |

**A hash establishes artifact identity, not historical availability.** A matching sha256 shows the bytes are those retrieved, not that they were public at a given time or that they equal what was originally filed (QD-5 RFC, R5-2). Availability comes only from the publication bound.

**The snapshot E.** SN-C selects E differently from the census, so the census's fiscal dates are not E.
- **Select:** E is the latest period end among the annual `REVENUE` metric's observations visible at T. This counts observations whose identity is unresolved, whose values conflict or whose base is unsuitable. The selection is made before any check.
- **Validate at that E:** the approved refusals apply unchanged.
- **No older-period fallback** ([share-denominator RFC §3.0](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#30-ordering-and-the-comparison-snapshot)).
- **The census E is never substituted.** It is recorded beside the selected E for comparison only.

## 3. What each governing condition requires

**Evidence types:**
- **H:** historical evidence about the issuer or market, public by T.
- **A:** an underwriting-branch assumption.
- **C:** an unresolved owner criterion or interpretation.
- **I:** a capability that is approved but unimplemented, or unauthorized.

| Condition | What it requires | Type | Note |
|---|---|---|---|
| SN-C selection and validation | Annual `REVENUE` observations visible at T; the identity, value and base refusals; `NET_DEBT` at E | H, I | SN-C is approved but is not the engine's implemented snapshot rule (that is the standalone S0b-2 anchor). Applying it needs a preregistered deterministic script |
| IS-9 | `NET_DEBT` solved under N2 at E, with cash member `CASH_AND_EQUIVALENTS` | H | N2 is implemented; it must be evaluated at SN-C's E |
| IS-10 | Cash eligibility at E (accounting RFC §7.2) | H, I | Needs an authorized P-8 record |
| IS-11 | No awards or other potentially dilutive instruments outstanding at E | H, I | Needs a P-8 record. Unresolved existing awards are excluded from scope (accounting RFC §8.3) |
| IS-12C | A single class of common stock | H, I | Needs a P-8 record |
| IS-13Ca–Cc | K(E, T); entity binding, value, unit, precision and agreement; the security mapping | H, I | Mechanical from instances; the mapping needs a P-8 record |
| IS-13Cd | Scale under the approved QD-5 design, on each candidate's own inline document | H, I | The prototype is not certified, and there is no operational result (QD-5 RFC §17.4). Strict script boundary |
| IS-13Ce | b for every agreeing candidate; compatibility with d | H, C | Trivial when b = d = E. Otherwise it needs QD-6, which is unapproved |
| IS-13Cf | Nothing at d = E | — | `PASS` with `EMPTY_WINDOW` (NC-2), which establishes only that the window is empty |
| IS-14 | The issuer is non-financial (banks, insurers and brokers are excluded) | H, C | Borderline classification stays an open owner interpretation |
| IS-15 | Every input under `RESEARCH_AS_OF(T)` | — | §2.3 |
| IS-1 to IS-6 | §3.1 | H, A; C (narrow) | §3.1 |
| IS-7, IS-8, IS-16 | Acquisition timing, `SBC_c`, future-grant terms | A | Forecast only. No branch exists (P2 is gated). Zero acquisitions or zero SBC are never assumed |
| R-1, R-6 | Discount rate; a constant-parameter branch | A | No branch exists, and none is invented |
| NC-1 price | An admissible unadjusted close of the priced security on E, visible at T | H, I | §4.4 |
| NC-3 | `SAME_INSTANT_ASSUMED`, labelled | — | Any eligible evidence of differing states at the close and the measurement instant is recorded |
| C5, C6, scope claims | Preferred stock, non-controlling interests and debt-like claims outside `NET_DEBT` | H, I | Observations only; adjustment lines need records |
| QD-7 | — | — | Not a prerequisite at d = E (§25.1) |

### 3.1 IS-1 to IS-6: what the provisions establish, and the one remaining question

**What accounting C4 and accounting §6.3 already establish** ([accounting RFC §5](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#5-proposed-contract) and [§6.3](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#63-conditional-reconciliation-is-1-to-is-8)):
- **The branch's projected conversion.** The underwriting branch's M5 is computed from its own projected M1, Acq, `SBC_c`, I_p, I_r and τ under IS-1 to IS-8. Each condition therefore constrains the branch's projections: those conditions are type A, and with no branch they are not assessable.
- **The only permitted conversion of filing data.** It is the same equation, with historical `SBC_x` standing in for `SBC_c` as a labelled proxy, again under IS-1 to IS-8. Accounting §6.3 lists features for which "the conversion is not defined": NOLs and deferred taxes; interest-limitation rules; multiple tax jurisdictions; IFRS classification; capitalized or PIK interest; leases, factoring and supplier finance; divestitures and other investing flows; and SBC tax deductions measured at vesting or exercise. Where a comparison converts filing data, a historical feature in that list makes the conversion undefined.
- **Historical attributes stated in the conditions themselves.** IS-1's "US GAAP filer", and IS-5's second clause ("No debt-like claim exists outside `NET_DEBT`'s debt representation"), concern the issuer and its claims at E. They are type H. Whether a particular item is debt-like is a classification that needs review, and this protocol does not decide it.

**The remaining question, isolated and not decided.** An R-6 comparison evaluates the reverse DCF with the branch's fixed parameters, R₀, `NET_DEBT`, `S_E^v` and the price. If such a comparison uses no conversion of filing data, does a historical feature in accounting §6.3's list still exclude it?
- **The records do not answer it, and this protocol does not answer it.**
- **What the study does:** it records such features as type-H observations under `CRITERION_OPEN`, never as an exclusion, and classifies no issuer on them.

**Borderline IS-14** (for example, an issuer with insurance operations that is not plainly an insurer) also stays `CRITERION_OPEN`.

## 4. Observations, stopping and price evidence

### 4.1 Observation vocabulary

These are research observations. **None is an operational `PASS`, `FAIL` or `UNKNOWN`**, which would need authorized records, a schema and an implementation.

| Category | Meaning | Can stop a case? |
|---|---|---|
| `EXCLUSION_ESTABLISHED` | Established under §4.2: an approved rule excludes the case on eligible evidence | **Yes** |
| `EXCLUSION_PROVISIONAL` | A mechanical flag or one reading points to an exclusion, but §4.2 is not yet met | No |
| `CONFLICT` | Eligible evidence disagrees. Every side is retained and none is chosen | No |
| `CONSISTENT_PENDING_RECORD` | The evidence seen is consistent with the condition; an operational status needs its record and implementation | No |
| `GAP` | Evidence is missing or unusable. Its reason is recorded with one subtype: `NOT_COLLECTED`, `ENUMERATION_INCOMPLETE`, `DOCUMENT_UNAVAILABLE`, `NOT_FOUND` (a search found nothing, which is never proof of absence), `UNUSABLE_RETRIEVED` (for example, an unknown or adjusted price basis), `NO_AVAILABILITY_BOUND`, `NET_DEBT_UNRESOLVED` or `BUDGET_EXHAUSTED` | No |
| `RULE_BLOCKED` | An approved rule makes this artifact unusable as evidence, for example a script under the strict QD-5 boundary. Another admissible artifact could still be sought; the blocked one is never altered | No |
| `CRITERION_OPEN` | The case needs an owner decision or interpretation | No |
| `ASSUMPTION_ABSENT` | The case needs a branch input | No |
| `CAPABILITY_ABSENT` | The case needs an unimplemented or unauthorized capability | No |
| `NOT_ASSESSED_PREREQUISITE` | Not assessed because a prerequisite, such as E or security identity, is not established. **It is not an adverse finding** | No |
| `NOT_ASSESSED_STOPPED` | Not assessed because the case was stopped under §4.3 | — |

**A complete table is not a complete assessment.** Every case has a row for every condition, but the report counts rows by category. A row is substantively assessed only if its category is `EXCLUSION_ESTABLISHED`, `CONFLICT`, `CONSISTENT_PENDING_RECORD`, `RULE_BLOCKED`, `CRITERION_OPEN`, `ASSUMPTION_ABSENT` or `CAPABILITY_ABSENT`.

### 4.2 When an exclusion is established

All of the following must hold:
1. **A named rule:** an approved rule, cited by section, excludes the case on the fact found.
2. **Eligible evidence:** the evidence is identified (accession, document location, sha256) and has a publication bound ≤ T.
3. **Prerequisites met:** they were established before the check (§5). For example, E and the priced security's identity.
4. **Mechanical findings** (for example, a non-trading E against a named calendar source) are reproduced by the preregistered script from identified inputs. One assigned reviewer confirms each input's identity and bound.
5. **Semantic findings** (for example, an outstanding award class, a second share class, or a financial classification) are reached separately by both named reviewers (§5.2). A disagreement, or a reading only one reviewer reaches, is `CONFLICT` or `EXCLUSION_PROVISIONAL`, and is not established.
6. **Not an open question:** the finding does not depend on a `CRITERION_OPEN` question (§3.1, borderline IS-14).

### 4.3 Stopping rules

- **Per case:** only `EXCLUSION_ESTABLISHED` stops further work on a case. Its remaining rows become `NOT_ASSESSED_STOPPED`. Every other category leaves the case open.
- **Budget exhaustion** leaves the affected work unfinished (`GAP: BUDGET_EXHAUSTED`). It never excludes a case.
- **Global:** the study stops when every case is either stopped or has no remaining authorized work. It also stops when a stage's budget is exhausted, or after the semantic stage completes.
- **The study stops with a report, never with a rule change.** A finding that every case is excluded or unresolved is legitimate, and triggers no relaxation.

### 4.4 Price evidence: basis, availability and revisions

These three properties are recorded separately for every retrieved close:

| Property | Question | Engine requirement |
|---|---|---|
| **Basis** | Unadjusted, split-adjusted, split-and-dividend-adjusted, or unknown? | The reverse DCF accepts `UNADJUSTED` only (`reverse_dcf.py`, `_SUITABLE_PRICE_BASES`) |
| **Public availability** | When was this value, at this level, public? | ≤ T under `RESEARCH_AS_OF(T)` |
| **Revision history** | Has the provider changed this value for this date? | Each revision is its own claim; none overwrites another |

**What the existing producers in `point_in_time/market_data.py` do:**
- **`price_observations_from_historical_bars()`** tags every bar `SPLIT_ADJUSTED_ONLY`, **unconditionally**.
  - Its `split_history_verified` argument affects only `publicly_available_at`. For a fresh bar, `True` gives the session close and `False` gives `ingested_at`.
  - A revision of an already-recorded value always gets `publicly_available_at = ingested_at`, whatever the flag.
  - **Setting the flag never changes the basis label,** so it never makes an existing record admissibly unadjusted.
- **`price_observation_from_recent_quote()`** tags only the most recent bar `UNADJUSTED`, with `publicly_available_at` equal to the fetch time. It cannot supply a close on a past E that is visible at a past T.

**Consequence: `CAPABILITY_ABSENT`, not an exclusion.** No existing producer yields an `UNADJUSTED` close on E with availability ≤ T, so the price row is `CAPABILITY_ABSENT` unless an approved source and ingestion path exist.
- **Scope of the split-history requirement:** it belongs to that producer. It is not generalized to other sources, which may document their basis differently.
- **Any new source or ingestion path remains unapproved.** Naming one is an execution decision (§6.3).

**Price findings, by kind:**
- **An unusable retrieved price** (unknown or adjusted basis, no bound, or not yet revision-checked) is `GAP: UNUSABLE_RETRIEVED`. It does not establish that no admissible price exists.
- **Conflicting visible unadjusted closes** are `CONFLICT`, with both retained. NC-1 refuses a comparison in that state, but the observation stays a conflict.
- **Only a non-trading E,** established under §4.2, makes the price row `EXCLUSION_ESTABLISHED`. NC-1 refuses it with no adjacent-day substitute (valuation-time RFC §3.4).

## 5. Stages and dependencies

### 5.1 Order

| Stage | Work | Prerequisites | Output |
|---|---|---|---|
| **P** | Preregistration: hash-pin this protocol, the scripts, T, the cases, named sources, named reviewers and budgets | Owner authorization | No evidence work |
| **M1** | **Identity and filing universe** (mechanical): census CIK; candidate priced securities from submissions metadata (the mapping itself needs a P-8 record); enumeration (§6.1) | P | The universe, its completeness status, and identity flags |
| **M2** | **E** (mechanical): SN-C selection and validation from `REVENUE` observations visible at T | M1 | E, or `GAP`/`CONFLICT` with reasons |
| **M3** | **E-dependent mechanical checks:** calendar status of E; K(E, T) and candidate checks; N2 at E; inventory of award and instrument facts at E; class flags; SIC and financial-scope flags; the strict script boundary on each candidate's own inline document; QD-5 evaluation under the approved configuration | M2. Calendar and price also need a candidate priced security | Observations and flags; no semantic finding |
| **M4** | **Price retrieval,** only if an approved source exists | M2, M1 security; an approved source | §4.4 properties |
| **S** | **Semantic review** of every flag that could support an exclusion or needs interpretation: award notes, class, financial scope, debt-like and non-controlling claims, and the security mapping | M3 flags; reviewers named in P | Findings under §4.2 |

**Ordering rules:**
- A check whose prerequisite is missing is `NOT_ASSESSED_PREREQUISITE`, never a finding.
- **Mechanical flags never stop a case.** A semantic exclusion stops a case only after stage S establishes it.
- A case is never denied stage S because of a provisional flag.
- **Within M3, cheaper checks run first.** M3 runs the calendar, SIC and award-fact inventory before inline-document collection. A cheap check can only stop a case once its finding is established (§4.2). For a semantic finding that means after stage S, so a case may proceed to S before remaining M3 collection.

### 5.2 Reviewers

**Two named people** are assigned separately in stage P. Each works blinded to the other's readings and cites document locations.
- **No independence claim.** They are not described as independent, and shared training or sources are disclosed.
- **Disagreement** is preserved as `CONFLICT`, never adjudicated into a finding.
- **Model-assisted review is excluded** unless a separate protocol with its own budget is approved.
- **Not used:** the Stage 2 model readings (P-6), and the pending Q2 queues (the 153 Stage 1 items and PILOT-POST-1). These stay unclassified.

## 6. Collection, completeness and budgets (proposals, not authorizations)

### 6.1 Enumerating the filing universe before reading content

**For each case, from metadata only:**
1. **Submissions metadata:** retrieve the census CIK's EDGAR submissions record, and every additional page listed in its `filings.files` whose filing-date range overlaps the window W = [T − 730 days, T].
2. **The filing universe:** U(case) is every filing with form 10-K, 10-K/A, 10-Q or 10-Q/A, a publication bound ≤ T, and a `reportDate` in W. This includes amendments, and later 10-Qs carrying E comparatives. 8-Ks are listed, not collected, because they are not P-1 sources.
   - **After M2 selects E,** the script checks that W contains [E, T]. If it does not, W is extended within budget. Otherwise the affected rows are `GAP: ENUMERATION_INCOMPLETE`.
   - **The window is fixed in advance.** It does not depend on E, so enumeration does not presuppose E or any filing's contents.
3. **For each filing in U:** its index, its XBRL instance (by the Q2 study's instance-selection rule) and its primary inline document.
4. **For SN-C:** the engine's `REVENUE_CONCEPTS` companyconcept records for the CIK, at the pinned commit. For N2 at E, the engine's debt and cash concepts.

**Reuse before collection.** Any §6.4 artifact whose identity matches an enumerated item is reused and recorded as reuse. Reuse is reported separately from new collection.

**Completeness, within the declared universe only.**
- **Complete** means every submissions page overlapping the window, and every listed document for every filing in U, was retrieved and hash-recorded.
- **Incomplete** means a missing page, an unavailable document (`GAP: DOCUMENT_UNAVAILABLE`) or an exhausted budget. The affected conditions are `GAP: ENUMERATION_INCOMPLETE`, and no absence of candidates is ever inferred from them.

### 6.2 Proposed limits

**Retries count against every limit.** Exceeding a limit stops that source's work and is reported.

| Source | Requests | Bytes | Elapsed | Cost |
|---|---|---|---|---|
| **SEC EDGAR** (`data.sec.gov` submissions and companyconcept; `www.sec.gov/Archives` indexes, instances and inline documents), with the declared User-Agent, at no more than 5 requests per second and at most 3 attempts per item | ≤ 45 per case; ≤ 500 total | ≤ 2.0 GB total | ≤ 4 h wall-clock | $0 |
| **Exchange calendar**, one named source per listing exchange | ≤ 10 total | ≤ 10 MB | ≤ 15 min | $0 |
| **Price**, one named source, only if approved | ≤ 3 per case; ≤ 39 total | ≤ 50 MB | ≤ 30 min | $0 unless a paid source and its cap are separately approved |
| **Total** | ≤ 549 | ≤ 2.06 GB | ≤ 4 h 45 min | $0 |

**Human time:** at most 3 hours per case per reviewer, and at most 24 hours per reviewer, so at most 48 combined reviewer-hours. The preregistration effort in stage P is outside these limits and is reported separately.

### 6.3 Sources

**Named now:** SEC EDGAR, through the endpoints listed above.

**To be named in stage P, before any execution:**
- the exchange-calendar source for each listing exchange;
- any price source.

**No fallback:**
- a source that fails is not replaced;
- no P-2 to P-7 path is used;
- no script is removed, and A-SCRIPT is not used;
- no relaxed scale rule;
- no adjacent trading-day price;
- no rescaling, no roll-forward, and no assumed zero.

### 6.4 Existing artifacts (planning inventory)

Each is hash-verified against its manifest before reuse, and none establishes availability by its hash (§2.3).

| Artifact | Contents | Limits |
|---|---|---|
| `diagnostics/q2_share_count_study/` (`preregistration.json`; `corrected/arm_a_cases.csv`, sha256 `df84c99e…`; `retrieval_manifest.json`, `99f52644…`; `corrected/facts.csv`) | Census, cases, and 78 retrieved items: 32 XBRL instances, 32 filing indexes and 14 submissions files. For each case they include its original 10-K instance and one later 10-Q instance. Raw files are under `data/` (git-ignored), with hashes in the manifest | Filings only up to E + 180 days, so 10-Qs filed after that and before T, which may carry E comparatives, are absent. Instances only, apart from three inline documents |
| `diagnostics/q2_share_count_study/stage2_pilot/collection_manifest.json` (`4f8d4faa…`) | Inline documents and linkbases for MCD, WMT and JNJ | Each contains a script, so it is `RULE_BLOCKED` under the strict QD-5 boundary. None contains a P-1 candidate (share-denominator RFC §6.2) |
| `diagnostics/s0b3_restatement_incidence/` (`fetch_manifest.json`, `e176e231…`; `in_scope_facts.csv`, `394678c5…`) | Companyconcept data for revenue, debt, cash and diluted shares for all 13, retrieved 2026-10-11 UTC | Period ends 2021–2025 only (`PERIOD_END_LAST`). It is usable for SN-C only where M1 shows that no annual period ending later can be visible at T and that its concept list equals the pinned `REVENUE_CONCEPTS`; otherwise E is `GAP`. The census records later fiscal years for HD and WMT |
| `diagnostics/qd5_scale_extraction/` | The QD-5 prototype and its outputs | Not certified; its defaults differ from the approved configuration (QD-5 RFC §17.3) |

**Further planning notes (not results):**
- **Calendar.** Four census dates fall on a weekend (AAPL, HD, JNJ, WMT). That bears on M3 only if SN-C selects those dates.
- **Prior standalone runs.** Earlier runs on #24's DEVELOPMENT stores, at the standalone anchor, recorded `NET_DEBT` blockers and a WMT revenue conflict (`IMPLEMENTATION_PLAN.md` §10.7). They are not SN-C results.

## 7. Decision table, deliverables and decision

### 7.1 Proposed decision table

| Situation | Observation | May later work proceed? |
|---|---|---|
| **E missing:** no visible annual `REVENUE` observation, or revenue enumeration incomplete | `GAP` (`NOT_COLLECTED` or `ENUMERATION_INCOMPLETE`) for SN-C; every E-dependent row is `NOT_ASSESSED_PREREQUISITE` | Collecting the revenue observations may proceed. E-dependent checks wait. The census E is never substituted |
| **E selected, but SN-C validation refuses** (for example, a value conflict) | `CONFLICT` or `GAP`, with the refusal named. IS-13C rows are `NOT_ASSESSED_PREREQUISITE` (`SNAPSHOT_NOT_ESTABLISHED`) | Yes, for checks that do not need a validated snapshot. E never moves backwards |
| **Unknown price basis** | `GAP: UNUSABLE_RETRIEVED` | Yes. The price row stays open, with no fallback source |
| **Conflicting award evidence** | `CONFLICT`, with every side retained | Yes. Not an exclusion |
| **A mechanical award flag, or one reviewer's reading** | `EXCLUSION_PROVISIONAL` | Yes, to stage S |
| **An exclusion confirmed through the required review** (§4.2) | `EXCLUSION_ESTABLISHED`; the remaining rows are `NOT_ASSESSED_STOPPED` | No, for that case |
| **Incomplete filing enumeration** | `GAP: ENUMERATION_INCOMPLETE` for K-dependent rows | Yes, within budget. No absence of candidates is inferred |
| **A candidate's inline document with a script** | `RULE_BLOCKED` for IS-13Cd on that candidate | Other conditions proceed. No script removal and no A-SCRIPT |
| **Budget exhaustion** | `GAP: BUDGET_EXHAUSTED`; the work is unfinished | Only under a new authorization. Never an exclusion |
| **A historical feature in accounting §6.3's list, or a borderline IS-14 classification** | `CRITERION_OPEN` | Yes |

### 7.2 Deliverables

**The per-case table.** One row per case and condition, with:
- the case and its CIK;
- the selected E (with its source and bound) beside the census E;
- each candidate's b;
- the calendar status of E;
- the condition;
- its evidence type (§3);
- its category (§4.1) and subtype;
- the evidence: accession, location, sha256 and publication bound;
- the reasons;
- the stage.

**Each case summary** gives:
- any established exclusion, with its rule and review record;
- every other blocker by category;
- counts of substantively assessed rows and of `NOT_ASSESSED_*` rows.

**Each run summary** gives:
- reuse and new collection, reported separately;
- resources used against each limit;
- completeness per case.

**Fixed footer, the same for every case:**
- the D17 schema, implementation, activation and P-8 records are unauthorized;
- no branch exists (R-1, R-6, IS-7, IS-8, IS-16);
- no existing price producer supplies an admissible close (§4.4).

### 7.3 What results could justify commissioning, as separate owner decisions only

- **Established exclusions under an approved rule** (for example IS-11 or IS-14): a proposal for the excluded treatment. One example is an existing-award claim treatment, which accounting RFC §8.3 says requires separate approval.
- **A non-trading E** (NC-1): a valuation-time decision. The study recommends none.
- **`CRITERION_OPEN` items:** the §3.1 question and borderline IS-14 are owner interpretations.
- **Gaps and `CAPABILITY_ABSENT`:** an authorization for acquisition, a price source and ingestion path, or P-8 records.

### 7.4 What the results cannot establish

- that any comparison passes, or would pass after collection;
- coverage outside these 13 DEVELOPMENT-exposed, large-cap cases;
- any investment conclusion or performance;
- that the QD-5 prototype implements the design;
- a QD-6 standard;
- the correctness of any filing.
