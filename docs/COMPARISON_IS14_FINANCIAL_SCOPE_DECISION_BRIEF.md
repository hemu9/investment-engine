# Comparison Financial Scope (IS-14): Decision Brief

**Status: PROPOSED — UNAPPROVED.** Revision 2, 2026-10-28 UTC. Revision 1 was `27b6461`. Drafted against `master` at `074536a6e67f39019b01ea317bb42e0bbac96621`. Documentation only.
- **No real issuer is classified,** and every case is invented.
- **Not done:** no authority document, protocol or plan is edited, and there is no external research, collection, model call, record, schema, diagnostic, implementation or execution.
- **Unchanged:** AC-14, CP-1, B3 with S-1a, U-1, X1, the claims rules and every other approval. **Gates: all unchanged.**

**The question.** What does IS-14 require when the issuer is not plainly a bank, insurer or broker, but has financing, insurance or other potentially financial operations?

"Acct" is [`METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md`](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md).

**Revision 2 changes:**
- The unit, the date and the recording of results are separated from any classification standard (§3).
- The implicit "own description establishes it" rule becomes an explicit option, with its limits.
- Options O2 and O3 supplement the existing exclusion.
- The table is corrected, and every applicable reason is retained.

## 1. The existing boundary

| Provision | Text | Status |
|---|---|---|
| **IS-14** ([Acct §4](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#4-initial-scope-conditions)) | "The issuer is non-financial. For banks, insurers and brokers, debt and cash are operating items." | Approved (Acct §20.1) |
| **Governs the comparison** ([`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc)) | "IS-1 to IS-11, IS-12C, IS-13C and IS-14 to IS-16 govern the comparison … Each is `PASS`, `FAIL` or `UNKNOWN`, and only `PASS` satisfies it" | Approved |
| **Status rule** ([Acct §5.1](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#51-outcomes)) | "A condition that was not assessed, or has no establishing record, is `UNKNOWN`" | Approved |
| **Feasibility protocol** ([§3](COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md#3-what-each-governing-condition-requires)) | "Borderline classification stays an open owner interpretation"; §3.1 gives "an issuer with insurance operations that is not plainly an insurer" | Research protocol: PROPOSED — EXECUTION UNAPPROVED |

**What is approved:**
- IS-14 itself;
- the requirement that `PASS` needs an establishing record.

**What is not defined:**
- **What "non-financial" means.** The second sentence names banks, insurers and brokers as businesses for which debt and cash are operating items. It does not say they exhaust "financial".
- **The classification standard.** Nothing says what evidence establishes that an issuer is, or is not, financial.
- **The unit and the date** of the assessment.
- **Who classifies.** No reviewer is named in the contract. The protocol's reviewers (§5.2) belong to an unapproved study.

**The rationale is not a test.** The second sentence explains the exclusion: debt and cash function as operating items, while bridge C6 treats them as financing. Turning that into a test would be new methodology (O3).

**Related but separate:**
- **P2's applicability.** P2's template treats "financials, insurers and REITs" as `MODEL_INAPPLICABLE` ([quality-first RFC P2](METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md#p2-long-term-shareholder-return-underwriting--forwardreturnunderwriting-s2), "Applicability"; v2.5 inactive).
- **No link between them.** No approved text links that rule to IS-14, and none is proposed.
- **Earlier record.** The S0 investigation recorded "whether net debt and the reverse DCF apply to banks and insurers at all" as an open question ([§8](S0_DATA_BLOCKER_INVESTIGATION.md#8-decisions-needed-none-is-taken-here), item 5).

## 2. The unit and time of assessment

**The unit.** The candidates are the priced issuer, its consolidated group, its subsidiaries and its segments.
- **Consistent with the comparison's inputs:** consolidated assessment. Those inputs are bound to the issuer's CIK (IS-13Ca), and are the filer's non-dimensional, consolidated figures.
- **Not established:** that IS-14 applies at that level.

**The time.** Inputs are read under `RESEARCH_AS_OF(T)`, at snapshot E. IS-14 has no stated date. The economic state described is kept separate from the evidence used, which must be public by T, and may be published after E.

## 3. Separable choices

| Choice | Content | Clarification or new | Depends on |
|---|---|---|---|
| **C-U: unit** | IS-14 is assessed for the priced issuer, on its consolidated group as presented in its eligible filings | A new choice (it fixes an unstated scope) | — |
| **C-D: date** | IS-14 describes the economic state at E, established from evidence public by T | A new choice | — |
| **C-R: recording** | IS-14 records every applicable reason. Missing evidence, conflicting evidence and an unresolved criterion can coexist. A disagreement blocks the particular finding it bears on; it is kept, and it never erases an independently established result. A classification left unresolved stays `UNKNOWN` with its reasons, with no new status and no aggregation rule | **Clarification** of §5.1, and consistent with CP-1's retention principle | — |
| **C-S: classification standard** | What evidence establishes `FAIL` (the issuer is a bank, insurer or broker) or `PASS` (non-financial) | Unresolved; see below | D-1; who classifies |
| **C-M: mixed and borderline groups** | O1, O2 or O3 (below) | O1 adds nothing; O2 and O3 are new | C-S and D-1 for O2; also D-2 for O3 |

**C-S options** (independently reviewable):
- **S-open (recommended now):** leave the standard unresolved. **Consequence:** until it is decided, no real issuer has an approved route to IS-14 `PASS` or `FAIL`. Every case stays `UNKNOWN`, with its reasons. The existing exclusion is unchanged, but nothing yet defines what establishes it.
- **S-1, a proposed evidence standard (unapproved):** classification rests on the issuer's own eligible disclosure that **substantively describes** the consolidated group's activities, never on a bare label. **Limits:**
  - it is self-description;
  - it still needs D-1 to say which activities count;
  - it does not decide the treatment of segments;
  - silence is never absence.

**Codes, labels and names** (a sector code, a company label, a subsidiary name) are retained, with their provenance, as observations. **They do not alone establish classification.** A substantive description is more than a bare label, but whether it is enough is C-S's question; this brief does not declare it sufficient.

**Who classifies** is a separate question, and it is not decided here.

**D-1, the definitions.** What counts as a bank, insurer or broker operation, and whether "financial" includes other businesses.
- **No committed material defines either.**
- **An authoritative external definition would not settle it.** Finding one would still need an explicit owner decision on its relevance to this model.
- **No source is fetched,** and none is assumed.

**C-M options for mixed and borderline groups.** O2 and O3 **supplement** the existing exclusion. An issuer established, under C-S and D-1, to be a bank, insurer or broker is `FAIL` whatever O2 or O3 would add, and no tracing is needed for it.

| | **O1: keep unresolved** | **O2: conservative exclusion** | **O3: mechanism-based** |
|---|---|---|---|
| **Rule** | A mixed or borderline group stays `UNKNOWN`, with the unresolved-criterion reason. **No new `PASS` route is added** | Additionally, `FAIL` where the consolidated group is established (C-S, D-1) to include a bank, insurance or brokerage operation, of any size | Additionally, `FAIL` where a specific debt or cash component included in `NET_DEBT` is established (D-2) to fund, or be held by, a financial operation (D-1) of the group |
| **Evidence** | — | C-S applied to the operation | C-S, plus D-2: disclosure tying that component to that operation |
| **Coverage cost** | Not estimated | Not estimated | Not estimated |

**What none of the options does:**
- **No new pass route.** Failing to establish an operation, or a trace, never establishes absence or `PASS`.
- **No thresholds.** No option uses a percentage, materiality threshold, predominance test, lookback or exemption.

**Optional, separate choice C-A (a `PASS` absence criterion; not recommended now):** `PASS` where evidence establishes that the consolidated group conducts no financial operation.
- **It is substantive.** It would need D-1 to cover every meaning of "financial", and C-S evidence describing every business of the group, including how segments are covered.
- **Silence is never absence.**

## 4. Hypothetical decision table

Every case is invented. Outcomes under unapproved choices are **proposed illustrations, not established findings.** Each row shows only IS-14's consequence, and none establishes a valid comparison.

| # | Hypothetical | Under the current record (S-open) | If C-S (S-1) and D-1 are adopted |
|---|---|---|---|
| 1 | The filings describe the consolidated activities as accepting deposits and making loans | `UNKNOWN`: classification standard unresolved | `FAIL` (existing exclusion), only if D-1 classes those activities as banking |
| 2 | A manufacturer whose consolidated finance subsidiary lends to customers. Hypothetically, `NET_DEBT`'s debt includes notes issued by that subsidiary | `UNKNOWN`: unresolved criterion | O1: `UNKNOWN`. O2: `FAIL` only if D-1 classes customer lending as a covered operation. O3: `FAIL` only if, additionally, D-2 evidence (a disclosure attributing those notes to the subsidiary's receivables) is established. Otherwise `UNKNOWN`, never `PASS` |
| 3 | A diversified group with a consolidated insurance subsidiary. Hypothetically, `NET_DEBT`'s cash member includes cash held by that subsidiary | `UNKNOWN`: unresolved criterion | O1: `UNKNOWN`. O2: `FAIL` if D-1 and S-1 establish an insurance operation. O3: `FAIL` only if D-2 evidence (a disclosure of the cash balance held by that subsidiary at E) is established. Otherwise `UNKNOWN` |
| 4 | An operating company holding marketable securities | Holdings alone establish **neither** financial **nor** non-financial status. The other conditions govern the holdings: IS-6, IS-10, §7.1 and C5 | Same; the classification of the operating business decides |
| 5 | One segment's activities are not evidenced, and the filings disagree about another | `UNKNOWN`, with **both** reasons retained (missing evidence; conflict) | Same, plus any criterion reason |
| 6 | An issuer established as a bank, with a disclosed disagreement about an unrelated subsidiary | `UNKNOWN`: standard unresolved; the conflict is retained | `FAIL` stands. The conflict is retained, but does not bear on that finding |
| 7 | An insurance subsidiary is sold; the sale closes after E, and is disclosed by T | `UNKNOWN`; the date is unresolved | Under C-D: present at E, so as in row 3 |

## 5. The smallest owner choices, and the recommendation

Each choice is independent. None is approved.

- **C-U (recommended):**
  > For implied-vs-underwritten comparisons, IS-14 is assessed for the issuer whose security is priced, on its consolidated group as presented in its eligible filings.
- **C-D (recommended):**
  > IS-14 describes the issuer's economic state at E, established from evidence public by T under `RESEARCH_AS_OF(T)`. A change in business composition after E, or one projected by the branch, does not change IS-14 for that comparison. It waives none of the requirements governing the forecast, the claims or the comparison.
- **C-R (recommended):**
  > IS-14 records every applicable reason: missing evidence, conflicting evidence and unresolved criteria may coexist. A disagreement blocks the finding it bears on, and is retained; it never erases an independently established result. A classification left unresolved remains `UNKNOWN` with its reasons. Codes, labels and names are retained with their provenance, but do not alone establish classification. No universal industry taxonomy is required.
- **C-M: O1 (recommended now):**
  > A mixed or borderline group remains `UNKNOWN` with an unresolved-criterion reason.
- **Left open, and visible:**
  - **C-S:** S-open, or S-1 with its limits;
  - **D-1;**
  - **who classifies;**
  - **C-A;**
  - **O2 and O3,** with D-2 for O3.

**Recommendation (unapproved):** C-U, C-D, C-R and O1.
- **What it would resolve:** the unit, the date and the recording rules.
- **What it would not provide:** any usable classification test. Until C-S and D-1 are decided, no real issuer can reach IS-14 `PASS` or `FAIL`.

**Still blocked:**
- no underwriting branch, so R-1, R-6, IS-7, IS-8 and IS-16 are unmet;
- the P-8 records;
- debt-like claim classification;
- QD-6 wherever needed, and S-2;
- the price path;
- the feasibility protocol's execution choices;
- schemas and implementation;
- separately authorized incorporation of any approved choice.

No issuer is classified, no comparison passes, and every gate stays as it is.
