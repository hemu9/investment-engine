# Comparison Feasibility Pilot: Protocol

**Status: PROPOSED — EXECUTION UNAPPROVED.** Revision 7, 2026-10-25 UTC. Revision 1 was `2853e48`, Revision 2 `71b6be8`, Revision 3 `b44dfd9`, Revision 4 `0849f23`, Revision 5 `513603a` and Revision 6 `da257b6`. This revision supersedes them and is still a study design only (§0 lists the changes).
- **IS-14 decision incorporated (2026-10-28 UTC; documentation only).** The unit, date and recording rules, and bounded O1, are approved (§3.1). No classification standard is approved, reviewers are unassigned, and execution is unauthorized.
- **Forecast-assumption decisions incorporated (2026-10-28 UTC; documentation only).** CP-1, AC-15 B3 with S-1a, U-1 and U-2 X1 are approved (§3.1). This status, the execution prerequisites and the frozen diagnostic are unchanged.
- **AC-14 incorporated (2026-10-27 UTC; documentation only).** The core accounting-scope question of §3.1 is resolved; AC-15 and contextual historical evidence stay open. This status, the execution prerequisites and the frozen diagnostic are unchanged.
- **Offline preparation only (§8).** A bounded, owner-authorized synthetic workflow diagnostic exists. It is not execution of phase P or of any study phase, and phase P remains incomplete.
- **No step below has been run.** Nothing was collected, no issuer was adjudicated, no model was called, and no script, schema, canonical record or production change was made.
- **Any execution needs a separate owner authorization.** That authorization would name the phases it covers, the sources, the reviewers and the budgets (§6).
- **Nothing here changes methodology.** The governing contract is [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc) and the decision sections it cites. Where this protocol and a decision section differ, the decision section governs, and the difference is a defect to report.
- **Gates: all unchanged.** Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.

## 0. Revision changes

**Revision 2:**

| # | Revision 1 issue | Revision 2 |
|---|---|---|
| 1 | Exclusion, missing evidence and disagreement were merged. An unusable price counted as an exclusion | A finer observation vocabulary (§4.1). Only an adequately established exclusion stops a case (§4.3). Gaps, conflicts, provisional readings and exhausted budgets never do |
| 2 | Semantic checks sat in the first tier, but review came only in the last tier, which excluded cases never reached. Checks that depend on E could run before E existed | Mechanical inventory is separated from semantic findings (§5). A semantic exclusion needs the required review first. E-dependent and identity-dependent checks wait for their prerequisites, and `NOT_ASSESSED_PREREQUISITE` is distinct from an adverse finding |
| 3 | Collection presupposed knowing each filing's contents. Budgets were partial | The filing universe is enumerated from metadata first, collection completeness is defined, and limits are proposed across all sources (§6) |
| 4 | The price-path account was inaccurate | Corrected from the producers' code. Price basis, public availability and revision history are kept separate (§4.4) |
| 5 | "Nothing after T can leak" | Replaced by explicit availability filtering, and separate economic, publication, presentation and retrieval times (§2.3) |
| 6 | IS-2 to IS-6 were described as unspecified | What accounting C4 and accounting §6.3 establish is stated, and only the remaining question is isolated (§3.1) |

**Revision 3 (narrow):**

| # | Revision 2 issue | Revision 3 |
|---|---|---|
| 1 | A two-year `reportDate` window was presented as the P-1 universe. Metadata pages were chosen by filing date but filings by `reportDate`. "Fixed" and "extended" contradicted each other | Three separate completeness notions. The study universe is an explicitly bounded subset chosen by publication date, and never establishes K(E, T) coverage. One frozen page-retrieval algorithm with stopping conditions. Revenue coverage is kept separate from share-candidate coverage (§6.1) |
| 2 | Two reviewers' agreement could override conflicting source evidence | Unresolved eligible counterevidence about the same issuer, date and condition blocks that exclusion. Recorded findings are preserved (§4.2, §4.3) |
| 3 | Resource-stop behaviour was ambiguous, and no processing order was fixed | Each kind of limit is defined separately, with what may continue. A frozen processing order. Resource-limited coverage is reported as such (§6.3) |

**Revision 4 (mechanical):**

| # | Revision 3 issue | Revision 4 |
|---|---|---|
| 1 | M1 and M2 depended on each other. Semantic review could come before or after the remaining collection | One linear sequence (P, M1a, M2, M1b, M3a, R1, M3b, M4, R2) with fixed review checkpoints and stated complete inputs. It is used identically in §5.1 and §6.3 |
| 2 | The metadata rule could demand an unnecessary extension, and one early page did not account for the other overlapping pages | A required page set Q(E), with no disjointness assumed, a deterministic tie-break, and distinct completion and stop outcomes (§6.1) |
| 3 | Two summary rows in §7.1 contradicted §4.3 and §6.3 | Reconciled |

**Revision 5 (mechanical; owner authorization of 2026-10-25, §8):**

| # | Revision 4 issue | Revision 5 |
|---|---|---|
| 1 | The recent block was treated as if it had `filingFrom`/`filingTo` fields | The recent block is an unconditional input with no range. Archive descriptors are handled separately (§6.1) |
| 2 | Missing or malformed ranges and unusable page names had no deterministic handling | Defined handling and order; an unusable name is reported by position and never invented (§6.1) |
| 3 | Notion (a) recorded exactly one reason | Every reason and its pages are kept, including retrieved but unparseable metadata. `COMPLETE` requires accounting for every required input (§6.1) |
| 4 | Notion (b) required every U_s filing's primary document, while M3b collects only candidate filings' documents | Notion (b) now matches the sequence (§6.1). **This correction was found while building the diagnostic and is outside the four listed items. The owner may reverse it**, which would mean collecting every U_s primary document in M3b |
| 5 | When a limit takes effect, relative to a request in progress, was unstated | Each limit is checked before each request; a request in progress completes and is recorded (§6.3) |

**Revision 6 (owner disposition and four repaired defects; offline preparation, 2026-10-25, §8):**

| # | Issue | Revision 6 |
|---|---|---|
| 1 | Notion (b)'s narrowing awaited the owner's decision | **Accepted** for this bounded study: completion of the planned document retrieval only (§6.1) |
| 2 | In-flight overshoot could read as an approved rule | It stays a proposal. Byte and elapsed-time limits are labelled **stop thresholds**; request counts and known costs are checked before each request (§6.3) |
| 3 | Review findings could be recorded without their source documents (diagnostic defect R2-A) | Each review item depends on its own source documents. An item that declares none is not assessed (§5.1) |
| 4 | Counterevidence was considered only within one flag (R2-B) | It is carried across every flag and checkpoint for the same issuer, date and condition (§4.2, item 7) |
| 5 | A conflicting primary-document binding was resolved by first occurrence (R2-C) | Competing bindings are preserved, and no document is selected (§6.1) |
| 6 | A $0 budget stopped free requests, and a request whose known cost exceeded the remainder could start (R2-D) | Cost rules are stated (§6.3) |

**Revision 7 (two reproduced defects; offline preparation, 2026-10-25, §8):**

| # | Issue | Revision 7 |
|---|---|---|
| 1 | Counterevidence on an item scheduled for R2 was not counted at an R1 decision, even when its sources were already retrieved (R3-1) | One identification rule at every decision, with no look-ahead (§4.2, item 7) |
| 2 | The binding rule could be read as blocking completion even where the disputed document is not required (R3-2) | It blocks only where the accepted retrieval plan requires the document, or where that requirement is unknown (§6.1) |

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
| IS-14 | The issuer is non-financial (banks, insurers and brokers are excluded) | H, C | The unit, date and recording rules, and O1, are approved (§3.1). The classification standard and the mixed-group classification stay open |
| IS-15 | Every input under `RESEARCH_AS_OF(T)` | — | §2.3 |
| IS-1 to IS-6 | §3.1 | H, A; C (narrow) | §3.1. The core scope is resolved by AC-14, and AC-15 (B3 with S-1a) and context (X1) by the 2026-10-28 decision. S-2 and the other items in §3.1 stay open |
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

**Resolved by AC-14 (approved 2026-10-26, incorporated 2026-10-27; [brief §5–§6](COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-26-utc-bounded)).** The question below is answered for its core:
- **The answer:** a historical §6.3 feature used in no conversion does not by itself establish `FAIL`. It establishes no `PASS` either.
- **What still applies:**
  - C4 still governs the branch's projected M5;
  - actual conversions stay restricted, and substitution for M5 stays prohibited;
  - the issuer and claim requirements stay unconditional.
- **What remained open on 2026-10-27** (superseded below on 2026-10-28): AC-15 and contextual historical evidence (use (iii)).
- **What this changes, and what it does not:**
  - Identified features are still retained as observations, with any disagreement.
  - The scope answer establishes no condition and no complete evidence, and grants no permission to execute.
  - The frozen diagnostic is neither changed nor certified by this update.

**Decided on 2026-10-28 ([forecast-assumptions brief §8](COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md#8-owner-decision-2026-10-28-utc-bounded); incorporated the same day).** CP-1, AC-15 B3 with S-1a, U-1 and U-2 X1.
- **What the study does:**
  - It records any evidence about a historical item's state at E as an observation.
  - S-1a defines what such evidence would have to show to establish that specific item's absence at E: its meaning, scope and date, a state covering E, eligible sources public by T, and no unresolved contrary evidence.
  - A reported zero alone, silence, or evidence about another item does not establish it.
  - S-1a is not a general QD-6 standard, and proves neither completeness nor future absence.
- **What stays as it was:** the existing categories apply within their own definitions only. They are not an ordered classification, and not a single condition-level result.
  - `ASSUMPTION_ABSENT` records the missing branch input. With no branch, the projected-condition questions (B3, U-1, X1) are unassessed.
  - Historical observations are kept distinct from that unassessed question. An independently identified conflict (`CONFLICT`), evidence gap (`GAP`, with an applicable existing subtype) or genuinely needed unresolved choice (`CRITERION_OPEN`, for example S-2) is recorded in its own right. A missing branch never erases it.
  - **Missing provenance:** U-1's substantive consequence is already decided: the classification stays unresolved, and permission is not established. Which reporting subtype the protocol would use for it is an unresolved representation detail. None is invented, no other subtype is chosen, and no work on it is commissioned.
- **Still open:**
  - S-2, where an owner decision is needed (`CRITERION_OPEN`);
  - direct adoption of a valid historical M5 as the projected margin;
  - context for g, g_T or r.

  B1, B2, X2 and X3 are not selected.
- **What the decision does not do:** it establishes no research finding and no satisfied condition, and gives no permission to execute. The stopping rules, observation categories and frozen-diagnostic limitations are unchanged.

**The question as originally isolated** (preserved; its core is resolved as above): An R-6 comparison evaluates the reverse DCF with the branch's fixed parameters, R₀, `NET_DEBT`, `S_E^v` and the price. If such a comparison uses no conversion of filing data, does a historical feature in accounting §6.3's list still exclude it?
- **The records do not answer it, and this protocol does not answer it.**
- **What the study does:** it records such features as type-H observations under `CRITERION_OPEN`, never as an exclusion, and classifies no issuer on them.

**IS-14 (decided in part on 2026-10-28; [IS-14 brief §6](COMPARISON_IS14_FINANCIAL_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-28-utc-bounded)).**
- **Approved:**
  - **The unit:** the priced issuer's consolidated group as filed. This does not decide how a subsidiary or segment classifies the group.
  - **The date:** the state at E, from evidence public by T. Later or projected changes do not alter it, and waive nothing.
  - **Recording:** every reason and relevant disagreement is retained. Codes, labels and names are observations that do not alone establish classification.
  - **Bounded O1:** a needed mixed-group or borderline criterion keeps IS-14 `UNKNOWN`, but never overrides an independently established exclusion.
- **Still open,** and not prerequisites for every case:
  - any classification-evidence standard;
  - definitions of covered operations;
  - an absence criterion;
  - O2 and O3;
  - who classifies.
- **Recorded in their own right,** with the existing categories (`CRITERION_OPEN` for a needed open criterion, `GAP`, `CONFLICT`):
  - a needed open criterion;
  - missing evidence;
  - conflicting evidence.
- **What does not follow:** no operational result or research finding follows from this incorporation.

*(Earlier wording, preserved:)* **Borderline IS-14** (for example, an issuer with insurance operations that is not plainly an insurer) also stays `CRITERION_OPEN`.

## 4. Observations, stopping and price evidence

### 4.1 Observation vocabulary

These are research observations. **None is an operational `PASS`, `FAIL` or `UNKNOWN`**, which would need authorized records, a schema and an implementation.

| Category | Meaning | Can stop a case? |
|---|---|---|
| `EXCLUSION_ESTABLISHED` | Established under §4.2: an approved rule excludes the case on eligible evidence | **Yes** |
| `EXCLUSION_PROVISIONAL` | A mechanical flag or one reading points to an exclusion, but §4.2 is not yet met | No |
| `CONFLICT` | Eligible evidence disagrees. Every side is retained and none is chosen | No |
| `CONSISTENT_PENDING_RECORD` | The evidence seen is consistent with the condition; an operational status needs its record and implementation | No |
| `GAP` | Evidence is missing or unusable. Its reason is recorded with one subtype: `NOT_COLLECTED`, `ENUMERATION_INCOMPLETE`, `DOCUMENT_UNAVAILABLE`, `NOT_FOUND` (a search found nothing, which is never proof of absence), `UNUSABLE_RETRIEVED` (for example, an unknown or adjusted price basis), `NO_AVAILABILITY_BOUND`, `NET_DEBT_UNRESOLVED`, `K_COVERAGE_UNESTABLISHED`, `NOT_FOUND_IN_SUBSET` or `BUDGET_EXHAUSTED` | No |
| `RULE_BLOCKED` | An approved rule makes this artifact unusable as evidence, for example a script under the strict QD-5 boundary. Another admissible artifact could still be sought; the blocked one is never altered | No |
| `CRITERION_OPEN` | The case needs an owner decision or interpretation | No |
| `ASSUMPTION_ABSENT` | The case needs a branch input | No |
| `CAPABILITY_ABSENT` | The case needs an unimplemented or unauthorized capability | No |
| `NOT_ASSESSED_PREREQUISITE` | Not assessed because a prerequisite, such as E or security identity, is not established. **It is not an adverse finding** | No |
| `NOT_ASSESSED_STOPPED` | Not yet assessed when the case was stopped under §4.3. Findings recorded earlier keep their own categories | — |

**A complete table is not a complete assessment.** Every case has a row for every condition, but the report counts rows by category. A row is substantively assessed only if its category is `EXCLUSION_ESTABLISHED`, `CONFLICT`, `CONSISTENT_PENDING_RECORD`, `RULE_BLOCKED`, `CRITERION_OPEN`, `ASSUMPTION_ABSENT` or `CAPABILITY_ABSENT`.

### 4.2 When an exclusion is established

All of the following must hold:
1. **A named rule:** an approved rule, cited by section, excludes the case on the fact found.
2. **Eligible evidence:** the evidence is identified (accession, document location, sha256) and has a publication bound ≤ T.
3. **Prerequisites met:** they were established before the check (§5). For example, E and the priced security's identity.
4. **Mechanical findings** (for example, a non-trading E against a named calendar source) are reproduced by the preregistered script from identified inputs. One assigned reviewer confirms each input's identity and bound.
5. **Semantic findings** (for example, an outstanding award class, a second share class, or a financial classification) are reached separately by both named reviewers (§5.2). A disagreement, or a reading only one reviewer reaches, is `CONFLICT` or `EXCLUSION_PROVISIONAL`, and is not established.
6. **Not an open question:** the finding does not depend on a `CRITERION_OPEN` question: S-2 or the other items still open in §3.1, or an open IS-14 classification choice that the finding needs. An independently established exclusion is not overridden by an unrelated open criterion (O1).
7. **No unresolved counterevidence.** Every relevant item already identified for this finding is considered: the same issuer, date and condition, from any phase, source or reviewer note. If any eligible item contradicts the finding and is unresolved, the finding is `CONFLICT`, not `EXCLUSION_ESTABLISHED`.
   - **Reviewer agreement does not override it.** Two reviewers agreeing does not remove conflicting source evidence.
   - **Across flags and checkpoints (Revision 6).** Counterevidence identified with any flag or review item for that condition counts, whichever is reviewed first, and it persists from R1 to R2. A different condition's counterevidence does not block this one.
   - **When counterevidence is identified (Revision 7; synthetic diagnostic only).** In the synthetic diagnostic, an item's counterevidence is treated as identified once all of that item's own declared source documents have been retrieved, whichever checkpoint the item is scheduled for. It then counts at every later decision, and counterevidence whose sources are not yet retrieved is never pulled forward.
     - **What retrieval is in the diagnostic:** the fixtures already supply the counterevidence and its relevance, so retrieval is only the mechanical trigger that makes it available.
     - **What it does not show:** discovery, interpretation or relevance assessment in the real study.
     - **What the real study requires:** downloading a document does not complete that work, and this protocol defines no semantic identification method. The requirement stands to consider every already-identified, eligible, relevant item.
   - **Not a search for absence.** This does not require proving that no counterevidence exists anywhere. Only items already identified count, and each is listed with the finding.

### 4.3 Stopping rules

- **Per case:** only `EXCLUSION_ESTABLISHED` stops further work on a case. It is established at R1 or R2, or, for a mechanical exclusion, at the end of M3a (§5.1). Every other category leaves the case open.
  - **Another exclusion can still stop it.** A finding blocked by counterevidence (§4.2, item 7) does not prevent a different, separately established exclusion from stopping the case.
  - **When a case stops,** every finding, conflict and disagreement already recorded is preserved unchanged. Only work not yet assessed becomes `NOT_ASSESSED_STOPPED`.
- **Resource limits** leave the affected work unfinished (`GAP: BUDGET_EXHAUSTED`) under the rules of §6.3. They never exclude a case.
- **Global:** the study ends when every case is stopped, finished, or has no remaining work that the existing authorization permits and whose inputs are complete (§6.3).
- **The study ends with a report, never with a rule change.** A finding that every case is excluded or unresolved is legitimate, and triggers no relaxation.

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
- **Any new source or ingestion path remains unapproved.** Naming one is an execution decision (§6.4).

**Price findings, by kind:**
- **An unusable retrieved price** (unknown or adjusted basis, no bound, or not yet revision-checked) is `GAP: UNUSABLE_RETRIEVED`. It does not establish that no admissible price exists.
- **Conflicting visible unadjusted closes** are `CONFLICT`, with both retained. NC-1 refuses a comparison in that state, but the observation stays a conflict.
- **Only a non-trading E,** established under §4.2, makes the price row `EXCLUSION_ESTABLISHED`. NC-1 refuses it with no adjacent-day substitute (valuation-time RFC §3.4).

## 5. Phases and dependencies

### 5.1 Proposed execution sequence (not an authorization to run it)

Each phase runs for every case, in census order (§6.3), before the next phase starts. A case stopped under §4.3 receives no later phase.

| Phase | Work | Complete inputs required | Output |
|---|---|---|---|
| **P** | Preregistration: hash-pin this protocol, the scripts, T, the cases, named sources, named reviewers and budgets | Owner authorization | No evidence work |
| **M1a** | **Identity and initial metadata** (mechanical): census CIK; candidate priced securities from submissions metadata (the mapping itself needs a P-8 record); initial metadata retrieval (§6.1, step 1) | P | Identity flags; the initial pages |
| **M2** | **E** (mechanical): SN-C selection and validation from `REVENUE` observations visible at T (§6.1, revenue coverage) | The census CIK from M1a. M2 itself retrieves the revenue, debt and cash concept records | E, or `GAP`/`CONFLICT` with reasons |
| **M1b** | **Metadata completion for [E, T]** (§6.1, step 2) | M1a's pages and listing; E from M2 | Completeness notion (a), with its outcome |
| **M3a** | **Cheap E-dependent mechanical work:** calendar status of E; SIC flag; N2 at E. Then indexes and instances of the U_s filings; the inventory of candidate, award, instrument and class facts at E; and, for each flag, the primary document of the filing that raised it (its "flag-source document") | E; a candidate priced security (for the calendar); the debt and cash concept records (for N2); M1b's outcome (U_s is partial unless (a) is complete) | Observations and flags; no semantic finding |
| **R1** | **Review checkpoint 1:** semantic review of every M3a flag that could support an exclusion or needs interpretation: awards and instruments, class and financial scope | For each flag, its instance and its flag-source document retrieved and hash-recorded; both named reviewers | Findings under §4.2 |
| **M3b** | **Remaining collection,** for cases not stopped at R1: the primary inline documents of U_s filings holding candidates; the strict script boundary; QD-5 evaluation under the approved configuration | Notion (b) inputs for those filings; the candidate facts | Observations; notions (b) and (c) |
| **M4** | **Price retrieval,** only if an approved source exists, for cases not stopped | E; a candidate priced security; an approved source | §4.4 properties |
| **R2** | **Review checkpoint 2:** debt-like and non-controlling claims, the security mapping, M3b and M4 items needing interpretation, and any R1 flag whose inputs were incomplete at R1 | Each item's own source documents retrieved and hash-recorded. An item that declares no source document is not assessed *(Revision 6)*. Both reviewers | Findings under §4.2 |

**Ordering rules:**
- **Missing prerequisites.** A check whose required input is missing or incomplete is `NOT_ASSESSED_PREREQUISITE` (or `GAP` with its reason), never a finding. Such a flag waits for a later checkpoint whose inputs it meets, if any.
- **What can stop a case.** Mechanical flags and provisional readings never stop a case, and neither does an incomplete review. A case stops only on `EXCLUSION_ESTABLISHED` under §4.2, at R1 or R2, or on an established mechanical exclusion at the end of M3a (for example, a non-trading E).
- **Cheaper first.** The cheaper-first intent is kept by the order itself. Calendar, SIC, net-debt and instance-level checks (M3a), and their review (R1), come before the larger inline-document collection (M3b).
- **Partial listings.** Retrieving a filing listed in U_s needs only that listing. Any conclusion about K(E, T) also needs notions (a) and (b), and without them stays `GAP: ENUMERATION_INCOMPLETE`.
- **The same sequence everywhere.** §6.3's processing order and resource rules use this sequence.

### 5.2 Reviewers

**Two named people** are assigned separately in phase P. Each works blinded to the other's readings and cites document locations.
- **No independence claim.** They are not described as independent, and shared training or sources are disclosed.
- **Disagreement** is preserved as `CONFLICT`, never adjudicated into a finding.
- **Model-assisted review is excluded** unless a separate protocol with its own budget is approved.
- **Not used:** the Stage 2 model readings (P-6), and the pending Q2 queues (the 153 Stage 1 items and PILOT-POST-1). These stay unclassified.

## 6. Collection, completeness and budgets (proposals, not authorizations)

### 6.1 Enumeration, retrieval and coverage

**What the contract defines.** K(E, T) is every fact visible at T that:
- is tagged `us-gaap:CommonStockSharesOutstanding`;
- has instant E;
- has no dimension;
- appears in a 10-K, 10-K/A, 10-Q or 10-Q/A for which the issuer is a registrant.

**What the contract does not define:** no `reportDate` boundary and no filing-date boundary other than the publication bound ≤ T. A filing's `reportDate` does not establish whether it contains such a fact. Only its contents do. The contract therefore gives no basis for a narrower universe, and this study does not claim one.

**The study subset (an explicitly bounded subset, not K's universe).** For a case with an established E, the subset U_s is every filing listed in the case's enumerated metadata that meets all three tests:
- its form is 10-K, 10-K/A, 10-Q or 10-Q/A;
- its publication bound is ≤ T;
- its filing date is on or after E.

Selection uses **filing dates only**, consistently for both metadata pages and filings. `reportDate` is recorded but never used to include or exclude a filing, so a filing with an older `reportDate` inside the publication window is in U_s.

**Outside U_s, by construction:**
- filings published before E;
- filings for which the issuer is a registrant but which are not listed under the census CIK's submissions record. Whether that record lists every such filing is not established.

**Frozen metadata algorithm (M1a and M1b).** It is fixed in phase P, with no discretionary expansion and no fallback.
**Definitions (Revision 5).**
- **The recent block** is the submissions record's `filings.recent` column block. It is an **unconditional** input: always required, and with no `filingFrom`/`filingTo` fields, none of which is needed.
- **Archive descriptors** are the entries of `filings.files`, each with `name`, `filingCount`, `filingFrom` and `filingTo`. They are handled separately from the recent block.
- **Usable name:** a non-empty string of letters, digits, `.`, `_` and `-`, ending in `.json`, with no path separator.
  - A descriptor without a usable name is **unusable**. It is identified only by its position (`files[i]`), never retrieved, and no name is invented for it.
- **Valid range:** both dates are well-formed calendar dates (`YYYY-MM-DD`) and `filingFrom` ≤ `filingTo`. A missing, malformed or inverted range is **unknown**.
- **Duplicate names** denote one page, retrieved once. Differing ranges for one name are recorded as `DESCRIPTOR_CONFLICT`, and that page's range is treated as unknown.
- **No disjointness is assumed.** Ranges may overlap.

**Order.**
1. Usable descriptors with valid ranges: descending `filingTo`, then descending `filingFrom`, then ascending name (byte order).
2. Then usable descriptors with unknown ranges, by ascending name (byte order).

Unusable descriptors take no place in the retrieval order. They are reported in position order.

**Step 1 (M1a).** Retrieve the recent block. Then retrieve, in order, every usable descriptor whose range overlaps [T − 730 days, T], and every usable descriptor with an unknown range.
- The descriptors come from the parsed recent block, so no retrieval needs the document it is meant to obtain.

**Step 2 (M1b), after M2 establishes E.** Form the required set Q(E): the recent block; every usable descriptor whose range overlaps [E, T]; every usable descriptor with an unknown range; and every unusable descriptor whose range overlaps [E, T] or is unknown. Then retrieve, in order, every usable page in Q(E) not yet attempted.
- **The cap:** at most 6 distinct pages may be attempted in step 2.
- **No extension needed:** if step 1 already attempted every page in Q(E), step 2 retrieves nothing.
- **Duplicates across pages:** a filing listed on several pages is recorded once per page and de-duplicated by accession. Listings that disagree for one accession are recorded as `CONFLICT` and retained.
- **Competing primary-document bindings (Revision 6):** when listings for one accession name different `primaryDocument` values, every binding is preserved. None is chosen by page order, name order or first occurrence, and no primary document is retrieved for that accession.
  - Its index and instance, which the accession identifies, are unaffected.
  - Notion (b) is incomplete (`BINDING_CONFLICT`) wherever that document is needed.
  - **When the document is needed (Revision 7):** only where the accepted plan requires it, that is, for an accession in U_s whose retrieved instance holds a candidate or a flag.
    - Where it is not required, the conflict is still recorded but does not invalidate completion of the planned retrieval.
    - Where the instance's contents are unknown (not retrieved, or undeclared in the synthetic fixtures), the requirement is unknown and the conflict blocks. Unknown membership is never treated as empty.
  - Evaluations that need it are `NOT_ASSESSED_PREREQUISITE`, and flags on that filing stay unreviewed.

**Per-page states:** `PARSED`; `UNAVAILABLE` (after its retries); `UNPARSEABLE` (retrieved and hash-recorded, but not a well-formed column block, so its listings are unknown); `CAP`; `LIMIT`. The recent block has the same states. If the recent block is not `PARSED`, Q(E) cannot be formed.

**Outcome of notion (a).**
- **`COMPLETE`** only if the recent block and every usable page in Q(E) are `PARSED`, and Q(E) contains no unusable descriptor.
- **Otherwise `INCOMPLETE`,** with **every** reason kept and the pages it affects: `UNAVAILABLE`, `UNPARSEABLE`, `DESCRIPTOR_UNUSABLE`, `CAP` and `LIMIT`.
  - Reasons can coexist; for example, an unavailable page, an unparseable page and pages left at the cap.
  - No reason is chosen over another, and none is discarded.
  - The affected rows are `GAP: ENUMERATION_INCOMPLETE`.

**What notion (a) covers.** It concerns only the enumerated submissions record of the census CIK. Even `COMPLETE` never establishes K(E, T) coverage or the absence of admissible candidates.

**Three completeness notions, reported separately:**

| Notion | Complete when | Incomplete when | What completeness does **not** establish |
|---|---|---|---|
| **(a) Metadata enumeration** | `COMPLETE`: the recent block and every usable page in Q(E) are parsed and hash-recorded, and Q(E) has no unusable descriptor | `INCOMPLETE`, with every reason kept: `UNAVAILABLE`, `UNPARSEABLE`, `DESCRIPTOR_UNUSABLE`, `CAP`, `LIMIT` (`GAP: ENUMERATION_INCOMPLETE`) | That the record lists every filing for which the issuer is a registrant, or that K(E, T) is covered |
| **(b) Planned document retrieval within U_s** *(accepted by the owner, Revision 6)* | (a) holds; for every filing in U_s, its index and XBRL instance (by the Q2 study's instance-selection rule, the instance being named by the index) are retrieved and hash-recorded; and for every U_s filing holding a candidate or a flag, its primary document is too, with no competing binding. Completion of the planned retrieval does **not** establish complete inspection of U_s, complete candidate discovery, or K(E, T) coverage | A document is unavailable after its retries (`GAP: DOCUMENT_UNAVAILABLE`), or a limit is reached | That U_s contains all of K(E, T) |
| **(c) Coverage of K(E, T)** | **Not established by this study.** No coverage argument is proposed | Always recorded as `GAP: K_COVERAGE_UNESTABLISHED` | — |

**Consequences:**
- **Unknown is never absence (Revision 6).** Missing, unsupported or conflicting inputs are never treated as "no candidate or flag". Such rows keep the gap or conflict.
- Candidates found in U_s are recorded as members of K(E, T).
- Finding no candidate in a fully retrieved U_s is `GAP: NOT_FOUND_IN_SUBSET`. It **never** establishes that no eligible candidate exists, and never excludes the case.

**Snapshot-revenue coverage is separate from share-candidate coverage.**
- **Revenue (M2).** It uses the engine's pinned `REVENUE_CONCEPTS` companyconcept records for the CIK, filtered by each observation's publication bound ≤ T. It is complete relative to the engine's own metric definition when every listed concept is requested and answered, with a recorded "no such concept" counting as an answer. It is not evidence of any other revenue source.
- **The two do not substitute for each other.** A successful companyconcept request, or a complete submissions list, establishes neither the other notion nor share-candidate coverage. Companyconcept data carries no `decimals` and is never a P-1 source. A complete submissions list establishes only (a).
- **For N2 at E:** the engine's debt and cash concepts, under the same rules.

**Reuse before collection.** Any §6.5 artifact whose identity matches an enumerated item is reused and recorded as reuse. Reuse is reported separately from new collection.

### 6.2 Proposed limits

These are proposals, fixed only by an authorization. **Retries count against every limit.** What happens when one is reached is set out in §6.3.

| Source | Requests | Bytes | Elapsed | Cost |
|---|---|---|---|---|
| **SEC EDGAR** (`data.sec.gov` submissions and companyconcept; `www.sec.gov/Archives` indexes, instances and inline documents), with the declared User-Agent, at no more than 5 requests per second and at most 3 attempts per item | ≤ 45 per case; ≤ 500 total | ≤ 2.0 GB total | ≤ 4 h wall-clock | $0 |
| **Exchange calendar**, one named source per listing exchange | ≤ 10 total | ≤ 10 MB | ≤ 15 min | $0 |
| **Price**, one named source, only if approved | ≤ 3 per case; ≤ 39 total | ≤ 50 MB | ≤ 30 min | $0 unless a paid source and its cap are separately approved |
| **Aggregate** | ≤ 549 | ≤ 2.06 GB | ≤ 4 h 45 min | $0 |

**Human time:** at most 3 hours per case per reviewer, and at most 24 hours per reviewer, so at most 48 combined reviewer-hours. The preregistration effort in phase P is outside these limits and is reported separately.

### 6.3 Limits: what stops, what may continue, and processing order

**When a limit applies (Revision 5; still a proposal).** Each limit is checked before each request. A request that has started is completed and recorded, even if its response crosses a byte or elapsed-time limit; the next request then stops. Finishing exactly at a limit is success, because a limit stops work only when a further request is needed.

**What the limits are (Revision 6).** These are proposals, not approved live budgets.
- **Bytes and elapsed time** are **stop thresholds**. An in-flight request may overshoot them, so they are not hard ceilings.
- **Request counts and known costs** are checked before each request starts.
- **Cost:**
  - a request with a known cost of $0 may run under a $0 budget, subject to the other limits;
  - a request whose known cost exceeds the remaining authorized amount is refused before it starts;
  - every attempt, retries included, is charged;
  - a request whose cost is unknown is refused, because an unknown cost never implies permission to spend.
- **No spending or collection is authorized.**

**The governing rule:** no step ever runs on an incomplete required input. Such a step is `NOT_ASSESSED_PREREQUISITE`, or `GAP` with its reason. Work may continue only within phases the existing authorization already covers.

| Limit reached | What stops | What may continue |
|---|---|---|
| **Per-item retries** (3 attempts) | That item: `GAP: DOCUMENT_UNAVAILABLE`, which makes its completeness notion incomplete | Other items, and work for that case that does not need the item |
| **Per case** (requests at one source) | Further requests for that case at that source | That source's requests for other cases; that case's work at other sources; analysis of that case's already-complete inputs |
| **Source-wide** (any of one source's limits) | Every further request to that source | Work at other sources and on already-complete inputs. For example, the calendar check for an established E still runs after SEC is exhausted |
| **Aggregate** (any total) | All collection | Analysis of already-complete inputs, and R1 or R2 review of items whose inputs are complete, within reviewer limits |
| **Reviewer, per case** | That reviewer's work on that case. The case's unreviewed items stay `EXCLUSION_PROVISIONAL` or unreviewed | That reviewer's work on other cases; mechanical work |
| **Reviewer, total** | That reviewer's work. Because §4.2 needs both reviewers, no new semantic exclusion can be established | The other reviewer's readings, which are recorded but cannot establish a finding alone; mechanical work |

**Frozen processing order** (phase P):
- **Phase by phase, across cases,** in §5.1's sequence: P, M1a, M2, M1b, M3a, R1, M3b, M4, R2. Each phase finishes for every case before the next starts.
- **Cases** in census order: AAPL, AMGN, DOW, HD, HON, JNJ, JPM, MCD, MRK, SMG, TRV, UNH, WMT.
- **Within a case and phase, a fixed order:**
  - **M1a:** the recent block, then step-1 pages in page order (§6.1).
  - **M2:** `REVENUE_CONCEPTS` in their pinned list order, then the debt and cash concepts.
  - **M1b:** step-2 pages in page order.
  - **M3a:** in this order:
    - the calendar check;
    - the SIC flag;
    - N2 at E;
    - for U_s filings by ascending filing date and then accession, each index, then instance;
    - flag-source documents, in the same filing order.
  - **M3b:** inline documents of candidate filings, in the same filing order.
  - **M4:** price.
- **R1 and R2** take items by case order, then filing order, then fact id.

The order is reproducible, and resource-limited outcomes depend on it.

**Reporting.** For each case, the report lists:
- the phases it received;
- the phases left unfinished, and which limit left them so.

**Resource-limited coverage is a property of the run, not of the issuers.** It is never presented as an issuer finding.

### 6.4 Sources

**Named now:** SEC EDGAR, through the endpoints listed above.

**To be named in phase P, before any execution:**
- the exchange-calendar source for each listing exchange;
- any price source.

**No fallback:**
- a source that fails is not replaced;
- no P-2 to P-7 path is used;
- no script is removed, and A-SCRIPT is not used;
- no relaxed scale rule;
- no adjacent trading-day price;
- no rescaling, no roll-forward, and no assumed zero.

### 6.5 Existing artifacts (planning inventory)

Each is hash-verified against its manifest before reuse, and none establishes availability by its hash (§2.3).

| Artifact | Contents | Limits |
|---|---|---|
| `diagnostics/q2_share_count_study/` (`preregistration.json`; `corrected/arm_a_cases.csv`, sha256 `df84c99e…`; `retrieval_manifest.json`, `99f52644…`; `corrected/facts.csv`) | Census, cases, and 78 retrieved items: 32 XBRL instances, 32 filing indexes and 14 submissions files. For each case they include its original 10-K instance and one later 10-Q instance. Raw files are under `data/` (git-ignored), with hashes in the manifest | Filings only up to E + 180 days, so 10-Qs filed after that and before T, which may carry E comparatives, are absent. Instances only, apart from three inline documents |
| `diagnostics/q2_share_count_study/stage2_pilot/collection_manifest.json` (`4f8d4faa…`) | Inline documents and linkbases for MCD, WMT and JNJ | Each contains a script, so it is `RULE_BLOCKED` under the strict QD-5 boundary. None contains a P-1 candidate (share-denominator RFC §6.2) |
| `diagnostics/s0b3_restatement_incidence/` (`fetch_manifest.json`, `e176e231…`; `in_scope_facts.csv`, `394678c5…`) | Companyconcept data for revenue, debt, cash and diluted shares for all 13, retrieved 2026-10-11 UTC | Period ends 2021–2025 only (`PERIOD_END_LAST`). It is usable for SN-C only where M1a shows that no annual period ending later can be visible at T and that its concept list equals the pinned `REVENUE_CONCEPTS`; otherwise E is `GAP`. The census records later fiscal years for HD and WMT |
| `diagnostics/qd5_scale_extraction/` | The QD-5 prototype and its outputs | Not certified; its defaults differ from the approved configuration (QD-5 RFC §17.3) |

**Further planning notes (not results):**
- **Calendar.** Four census dates fall on a weekend (AAPL, HD, JNJ, WMT). That bears on M3a only if SN-C selects those dates.
- **Prior standalone runs.** Earlier runs on #24's DEVELOPMENT stores, at the standalone anchor, recorded `NET_DEBT` blockers and a WMT revenue conflict (`IMPLEMENTATION_PLAN.md` §10.7). They are not SN-C results.

## 7. Decision table, deliverables and decision

### 7.1 Proposed decision table

| Situation | Observation | May later work proceed? |
|---|---|---|
| **E missing:** no visible annual `REVENUE` observation, or revenue enumeration incomplete | `GAP` (`NOT_COLLECTED` or `ENUMERATION_INCOMPLETE`) for SN-C; every E-dependent row is `NOT_ASSESSED_PREREQUISITE` | Collecting the revenue observations may proceed. E-dependent checks wait. The census E is never substituted |
| **E selected, but SN-C validation refuses** (for example, a value conflict) | `CONFLICT` or `GAP`, with the refusal named. IS-13C rows are `NOT_ASSESSED_PREREQUISITE` (`SNAPSHOT_NOT_ESTABLISHED`) | Yes, for checks that do not need a validated snapshot. E never moves backwards |
| **Unknown price basis** | `GAP: UNUSABLE_RETRIEVED` | Yes. The price row stays open, with no fallback source |
| **Conflicting award evidence** | `CONFLICT`, with every side retained | Yes. Not an exclusion |
| **A mechanical award flag, or one reviewer's reading** | `EXCLUSION_PROVISIONAL` | Yes, to the next review checkpoint whose inputs it meets. It never stops the case |
| **An exclusion confirmed through the required review** (§4.2) | `EXCLUSION_ESTABLISHED`. Only previously unassessed work becomes `NOT_ASSESSED_STOPPED`; every previously recorded finding and disagreement stays unchanged | No further work for that case |
| **Incomplete filing enumeration** | `GAP: ENUMERATION_INCOMPLETE` for K-dependent rows, with the outcome of notion (a) | Only the frozen algorithm may continue, within its cap and the limits. No absence of candidates is inferred |
| **Initial retrieval sufficient** (step 1 already attempted every page in Q(E), and all parsed) | Notion (a) `COMPLETE`; step 2 retrieves nothing | Yes |
| **Overlapping listed pages** | Every overlapping page in Q(E) is required; filings are de-duplicated by accession; disagreeing listings are `CONFLICT` | Yes |
| **Equal page-order keys** | Ordered by the full key, ending with the page file name (§6.1) | Yes |
| **An archive descriptor with an unknown range, or an unusable name** | Unknown range: required and retrieved, ordered by name. Unusable name: required if its range overlaps or is unknown, reported by position, never retrieved; notion (a) `INCOMPLETE` (`DESCRIPTOR_UNUSABLE`) | Yes |
| **Several reasons at once** (for example, an unavailable page, an unparseable page and the cap) | Notion (a) `INCOMPLETE`, with every reason and its pages kept | Yes. No reason replaces another |
| **A required page left unfinished at the extension cap** | Notion (a) `INCOMPLETE` with reason `CAP`, naming the page; `GAP: ENUMERATION_INCOMPLETE` | Other work proceeds. Retrieving that page needs a new authorization |
| **A filing with an older `reportDate` inside the publication window** (filed in [E, T]) | Included in U_s; its contents decide whether it holds a candidate | Yes. `reportDate` never excludes |
| **Complete retrieval of U_s, with K(E, T) coverage still unestablished** | (a) and (b) complete; (c) `GAP: K_COVERAGE_UNESTABLISHED`. With no candidate found, also `GAP: NOT_FOUND_IN_SUBSET` | Yes, for other conditions. No exclusion and no "no candidate" finding |
| **Two reviewers agree on an exclusion, but relevant source evidence conflicts** | `CONFLICT`, listing the agreeing readings and the counterevidence (§4.2, item 7) | Yes. Not established; another established exclusion may still stop the case |
| **A candidate's inline document with a script** | `RULE_BLOCKED` for IS-13Cd on that candidate | Other conditions proceed. No script removal and no A-SCRIPT |
| **Budget exhaustion** | `GAP: BUDGET_EXHAUSTED` for the affected work, which is unfinished | Resuming the affected work needs a new authorization. Independent work the existing authorization covers continues under §6.3. Never an exclusion |
| **One source's budget is exhausted, while separately authorized independent work remains** | The affected rows are `GAP: BUDGET_EXHAUSTED` | Yes. Independent work continues (§6.3), for example the calendar check after SEC is exhausted. Work needing the exhausted source waits |
| **A historical feature in accounting §6.3's list** | Retained as an observation (AC-14).<br>• Used in no conversion: no `FAIL` by itself, and no `PASS`.<br>• Its effect on a projected condition is governed by B3 with S-1a. With no branch, the branch input is `ASSUMPTION_ABSENT` and the projected question is unassessed. Any independently identified `CONFLICT`, `GAP` or needed `CRITERION_OPEN` (for example S-2) is recorded alongside, never erased (§3.1).<br>• In data actually converted: that conversion is undefined | Subject to §§4.2–4.3: the feature alone does not stop the case. If an exclusion is established, stop that case; otherwise continue only within authorized phases and with complete required inputs. |
| **A borderline or mixed IS-14 classification** | `CRITERION_OPEN` where the open criterion is needed, with any `GAP` or `CONFLICT` also recorded (C-R). An independently established exclusion is not overridden (O1) | Subject to §§4.2–4.3. An open criterion alone does not stop the case. If an exclusion is established, stop that case; otherwise continue only within authorized phases and with complete required inputs. |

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
- the phase.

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
- **`CRITERION_OPEN` items:** S-2 and the other items still open in §3.1, and the open IS-14 classification choices (§3.1), are owner decisions. The core scope (AC-14), AC-15 (B3 with S-1a) and context (X1) are decided.
- **Gaps and `CAPABILITY_ABSENT`:** an authorization for acquisition, a price source and ingestion path, or P-8 records.

### 7.4 What the results cannot establish

- that any comparison passes, or would pass after collection;
- coverage outside these 13 DEVELOPMENT-exposed, large-cap cases;
- any investment conclusion or performance;
- that the QD-5 prototype implements the design;
- a QD-6 standard;
- the correctness of any filing.

## 8. Offline preparation (owner authorization, 2026-10-25 UTC)

**The authorization, as given.** A bounded offline preparation task, starting from reviewed head `0849f235c5bbe192411bed9335673daff2a9a97e`, covering **synthetic workflow testing only**.
- **It does not authorize:**
  - the real feasibility study;
  - completing phase P;
  - the proposed collection budgets;
  - the resolution of any methodology question.
- **It covers:**
  - correcting the remaining mechanical definitions (Revision 5, §0 and §6.1);
  - a small standard-library diagnostic, using synthetic metadata, simulated responses, a controllable clock and fixture-supplied review outcomes.
- **Not authorized:**
  - collection;
  - calendar or price-source selection;
  - issuer adjudication;
  - model calls;
  - dependency installation;
  - production records or canonical-store writes;
  - parser certification;
  - schema changes;
  - authority-document edits.

**This is offline preparation, not execution of phase P or of any study phase.** Phase P remains incomplete while these remain unassigned:
- the reviewers;
- the calendar and price sources;
- the budgets;
- the remaining accounting choices: S-2 and the other items still open in §3.1;
- the open IS-14 classification choices (§3.1);
- the classifiers and reviewers.

**The diagnostic:** [`diagnostics/comparison_feasibility_pilot/`](../diagnostics/comparison_feasibility_pilot/REPORT.md). It contains `workflow.py`, `fixtures.py`, the recorded `output.txt`, and a report stating what was exercised and what remains untested.
- **Not implemented:** SN-C, N2, QD-5, valuation and semantic interpretation. E, net-debt, calendar and review outcomes are fixture inputs.
- **No reviewer is substituted.** Synthetic review readings demonstrate workflow behaviour only. They are not, and do not stand in for, either human reviewer.
- **No real values.** Fixture shapes follow the structure of the retained SEC submissions records; no value was taken from them, and no issuer measurement or finding was derived.

**Second offline preparation (owner authorization, 2026-10-25 UTC, from reviewed head `513603a`).** This is again offline preparation only, and is not execution of phase P or of any study phase.
- **Disposition:**
  - notion (b)'s narrowing is accepted, as completion of the planned document retrieval only;
  - the in-flight overshoot behaviour stays a proposal;
  - the simulated byte and elapsed-time limits are labelled stop thresholds, not hard ceilings or approved budgets.
- **Repairs:** four reproduced diagnostic defects (R2-A to R2-D, §0) are repaired in an appended Revision 2 of the diagnostic. The Revision 1 scripts, fixtures and recorded output are preserved byte-for-byte.
- **Report:** the evidence and changed outcomes are in the [report addendum](../diagnostics/comparison_feasibility_pilot/REPORT.md#addendum-2026-10-25-utc-revision-2-repairs).
- **Still not authorized:**
  - transport;
  - collection;
  - source selection;
  - issuer classification;
  - model calls;
  - dependencies;
  - canonical records;
  - financial methods;
  - authority-document changes.

**Third offline preparation (owner authorization, 2026-10-25 UTC, from reviewed head `da257b6`).** This is again offline preparation only, and is not execution of phase P or of any study phase.
- **Repairs:** two defects reproduced on the pinned Revision 2 diagnostic (R3-1 and R3-2, §0) are repaired in an appended Revision 3. Every earlier script, fixture and recorded output is preserved byte-for-byte.
- **Report:** [report addendum](../diagnostics/comparison_feasibility_pilot/REPORT.md#addendum-2026-10-25-utc-revision-3-repairs).
- **Still not authorized:** everything listed above.

**Disposition (owner, 2026-10-26 UTC, at reviewed head `d0e176c`).** The bounded offline repair task is complete, and only the research record is accepted. The details, and the limits of this acceptance, are in the [report's disposition](../diagnostics/comparison_feasibility_pilot/REPORT.md#disposition-2026-10-26-utc).
