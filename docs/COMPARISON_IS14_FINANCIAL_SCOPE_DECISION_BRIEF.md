# Comparison Financial Scope (IS-14): Decision Brief

**Current status (2026-10-28 UTC): owner decision recorded (§6), bounded, for implied-vs-underwritten comparisons only.**
- **Approved design:** C-U, C-D, C-R, and C-M option O1 as bounded in §6.
- **Unresolved policy:** C-S (no classification-evidence standard: neither S-open's universal assertion nor S-1), D-1, C-A, O2, O3, D-2, and who classifies.
- **Absent implementation:** no classification, record, incorporation, schema, code or execution. Every gate is unchanged.
- **This decision supplies no new route** to establish any real issuer's classification.
- **Incorporation status (2026-10-28 UTC, at the owner's request; no new decision):** incorporated into [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc), the accounting RFC (IS-14 note) and the feasibility protocol ([`IMPLEMENTATION_PLAN.md` §10.19](IMPLEMENTATION_PLAN.md#1019-comparison-financial-scope-is-14-c-u-c-d-c-r-bounded-o1-owner-approval-2026-10-28-bounded-incorporated-2026-10-28-utc)). §6 and its approved rule text are unchanged, and §6's "Not authorized: authority incorporation" describes its own date.

**Status at proposal (preserved as history): PROPOSED — UNAPPROVED.** Revision 2, 2026-10-28 UTC. Revision 1 was `27b6461`. Drafted against `master` at `074536a6e67f39019b01ea317bb42e0bbac96621`. Documentation only.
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
- **S-open (recommended now):** leave the standard unresolved. **Consequence:** until it is decided, no real issuer has an approved route to IS-14 `PASS` or `FAIL`. Every case stays `UNKNOWN`, with its reasons. The existing exclusion is unchanged, but nothing yet defines what establishes it. *(Corrected at the decision, §6: this universal assertion is not approved. Where classification is not established, the existing `UNKNOWN` rule applies. The existing exclusion still applies wherever its premises are independently established.)*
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

*(Corrected at the decision, §6: the table now distinguishes an unestablished claim from a stipulated, established classification, and reflects the approved C-U, C-D, C-R and O1. No evidence standard is adopted.)*

| # | Hypothetical | Under the 2026-10-28 decision | If unapproved choices (C-S, D-1, O2, O3) were later adopted |
|---|---|---|---|
| 1 | A source claims the issuer is a bank, but its classification is **not established** under the governing requirements | `UNKNOWN` (existing rule: no establishing record) | Would depend on the adopted standard; this is a proposed illustration only |
| 2 | A manufacturer whose consolidated finance subsidiary lends to customers. Hypothetically, `NET_DEBT`'s debt includes notes issued by that subsidiary | `UNKNOWN`, with the unresolved mixed-group reason (O1), unless an exclusion of the issuer itself is independently established | O2: `FAIL` only if D-1 classes customer lending as covered. O3: `FAIL` only if D-2 evidence (a disclosure attributing those notes to the subsidiary's receivables) is also established. Otherwise `UNKNOWN`, never `PASS` |
| 3 | A diversified group with a consolidated insurance subsidiary. Hypothetically, `NET_DEBT`'s cash member includes cash held by that subsidiary | `UNKNOWN`, with the unresolved mixed-group reason (O1), unless an exclusion of the issuer itself is independently established | O2: `FAIL` if D-1 and a standard establish an insurance operation. O3: `FAIL` only if D-2 evidence (a disclosure of the cash held by that subsidiary at E) is established. Otherwise `UNKNOWN` |
| 4 | An operating company holding marketable securities | Holdings alone establish **neither** financial **nor** non-financial status. The other conditions govern them: IS-6, IS-10, §7.1 and C5 | Same |
| 5 | One segment's activities are not evidenced, and the filings disagree about another | `UNKNOWN`, with **both** reasons retained (missing evidence; conflict) (C-R) | Same, plus any criterion reason |
| 6 | **Stipulated:** the issuer's classification as a bank **is established** under the governing requirements (how is not specified here). A disagreement about an unrelated subsidiary is disclosed | `FAIL` (existing exclusion). The unrelated conflict is recorded separately, and does not bear on that finding (C-R) | Same |
| 7 | An insurance subsidiary is sold; the sale closes after E, and is disclosed by T | Under C-D: present at E, so as in row 3 | Same |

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
- **What it would not provide:** any usable classification test. Until C-S and D-1 are decided, no real issuer can reach IS-14 `PASS` or `FAIL`. *(Corrected at the decision, §6: not approved as stated. No new route is supplied; unestablished classifications are `UNKNOWN` under the existing rule; the existing exclusion applies where its premises are independently established.)*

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

## 6. Owner decision (2026-10-28 UTC, bounded)

**Recorded** against reviewed head `4497d904ce0e1d25b8479a2210cefa9c18cd5667`. §0 to §5 are preserved as proposed, apart from the limited corrections marked in place:
- §3's S-open consequence;
- the §4 table (rows 1 to 3 and 6, the column headings, and the outcomes in the decision column);
- §5's "What it would not provide".

**Approved, for implied-versus-underwritten comparisons only:**
- **C-U:** the assessment unit is the priced issuer's consolidated group as presented in eligible filings.
- **C-D:** the economic state assessed is at E, using evidence public by T under `RESEARCH_AS_OF(T)`, with every stated safeguard.
- **C-R:** every applicable reason and relevant disagreement is retained; independently established results are preserved; codes, labels and names do not alone establish classification.
- **C-M, option O1, bounded:** where an unresolved mixed-group or borderline criterion is needed to determine IS-14, the condition stays `UNKNOWN` with that reason. This does not override an independently established exclusion.

**Not approved:**
- S-open's universal assertion that no real issuer can reach `PASS` or `FAIL` until new definitions are adopted;
- S-1, or any other classification-evidence standard;
- D-1, C-A, O2, O3 and D-2;
- any choice of classifier, reviewer or classification process.

**The distinction recorded:**
- **No new route:** this decision supplies no new route to establish a real issuer's classification.
- **Not established means `UNKNOWN`:** where classification is not established, the existing `UNKNOWN` rule applies.
- **The exclusion still applies:** the existing exclusion applies when its premises are independently established. Leaving another criterion open does not rescind it.
- **Nothing certified:** no real classification or establishing record is accepted or certified by this decision.

**Limits:**
- **Consolidated scope** does not decide how a subsidiary or segment determines the group's classification.
- **The E-date choice** waives no forecast, claims, accounting or comparison requirement.
- **"Financial" is not exhaustive:** banks, insurers and brokers are not declared to exhaust it.
- **Nothing else is adopted:** no universal taxonomy, absence standard, materiality threshold, predominance rule or tracing test.
- **Two kinds of result stay distinct:** research-observation categories and operational statuses.
- **Everything else is unchanged:** all other approvals, unresolved choices and gates.

**Not authorized:**
- authority incorporation;
- external research or collection;
- real-issuer classification;
- model calls, records or schemas;
- diagnostics or implementation;
- execution or activation.

**Not commissioned:** no further work on the deferred choices.
