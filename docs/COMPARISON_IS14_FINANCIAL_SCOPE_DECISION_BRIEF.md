# Comparison Financial Scope (IS-14): Decision Brief

**Status: PROPOSED — UNAPPROVED.** 2026-10-28 UTC, drafted against `master` at `074536a6e67f39019b01ea317bb42e0bbac96621`. Documentation only.
- **No real issuer is classified,** and every case below is invented.
- **Not done:** no authority document, protocol or plan is edited, and there is no collection, model call, record, schema, diagnostic, implementation or execution.
- **Unchanged:** AC-14, CP-1, B3 with S-1a, U-1, X1, the claims rules and every other approved decision. **Gates: all unchanged.**

**The question.** What does IS-14 require when the issuer is not plainly a bank, insurer or broker, but has financing, insurance or other potentially financial operations?

"Acct" is [`METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md`](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md).

## 1. The existing boundary

| Provision | Text | Status |
|---|---|---|
| **IS-14** ([Acct §4](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#4-initial-scope-conditions)) | "The issuer is non-financial. For banks, insurers and brokers, debt and cash are operating items." | Approved (AC-2, Acct §20.1) |
| **Governs the comparison** ([`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc), "Scope conditions") | "IS-1 to IS-11, IS-12C, IS-13C and IS-14 to IS-16 govern the comparison … Each is `PASS`, `FAIL` or `UNKNOWN`, and only `PASS` satisfies it" | Approved |
| **Status rule** ([Acct §5.1](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#51-outcomes)) | "A condition that was not assessed, or has no establishing record, is `UNKNOWN`" | Approved |
| **Feasibility protocol** ([§3](COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md#3-what-each-governing-condition-requires)) | IS-14: "Borderline classification stays an open owner interpretation"; §3.1 gives "an issuer with insurance operations that is not plainly an insurer" as `CRITERION_OPEN` | Research protocol: PROPOSED — EXECUTION UNAPPROVED |

**What is approved:**
- **The exclusion of the issuer that is a bank, an insurer or a broker.**
- **The conditions on `PASS`:** it requires an establishing record, and anything less is `UNKNOWN`.

**What is unresolved:**
- what "non-financial" requires of an issuer that is none of those three outright, but has financial operations;
- the unit and the time of assessment (§2).

The repository defines neither "bank", "insurer" nor "broker". Neither their regulatory status nor their function is defined.

**The stated rationale.** IS-14's second sentence explains the exclusion: for these businesses, debt and cash are operating items. That conflicts with the enterprise bridge C6, which subtracts debt and adds eligible cash as financing items. **The rationale is not itself an approved test.** Asking whether an issuer's debt or cash is "operating" would be a new criterion (Option O3, §3).

**Related but separate:**
- **P2's applicability.** The quality-first RFC's P2 template treats "financials, insurers and REITs" as `MODEL_INAPPLICABLE` ([P2](METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md#p2-long-term-shareholder-return-underwriting--forwardreturnunderwriting-s2), "Applicability"; v2.5 inactive).
- **Identifiability.** The comparison's identifiability state passes through unchanged (§25.1, "Outcomes").
- **No link between them.** No approved text links IS-14 to `MODEL_INAPPLICABLE` or adds REITs to IS-14. This brief proposes no such link.
- **Earlier record.** An S0 investigation recorded "whether net debt and the reverse DCF apply to banks and insurers at all" as a model-applicability question ([`S0_DATA_BLOCKER_INVESTIGATION.md` §8](S0_DATA_BLOCKER_INVESTIGATION.md#8-decisions-needed-none-is-taken-here), item 5), and decided nothing.

## 2. The unit and time of assessment

**The unit.** There are four candidates: the priced issuer, its consolidated group, its subsidiaries and its segments.
- **What the contract establishes:**
  - the comparison binds to the issuer's CIK (IS-13Ca);
  - its revenue, `NET_DEBT` and share inputs are the filer's non-dimensional, consolidated figures.

  Assessing IS-14 on the consolidated group as filed is therefore **consistent with** the comparison's inputs.
- **What it does not establish:**
  - that IS-14 applies at the consolidated level;
  - whether a consolidated financial subsidiary or segment makes the issuer "financial".

  Both are choices (§5, C-1 and C-3).

**The time.**
- **What the contract establishes:** inputs are read under `RESEARCH_AS_OF(T)`, and the snapshot is E (§25.1, "Point in time"; SN-C).
- **What it does not establish:** a date for IS-14.
- **Two things kept apart:**
  - the **economic state** the condition describes (proposed: at E);
  - the **evidence** used, which must be public by T, and may be published after E.
- **Not established either:** whether a composition change after E, or one the branch projects, affects IS-14. That is also a choice (C-2).

## 3. Alternatives for mixed and borderline cases

| | **O1. Keep it open** | **O2. Conservative exclusion** | **O3. Mechanism-based boundary** |
|---|---|---|---|
| **Rule** | IS-14 is `PASS` only where eligible evidence establishes that the consolidated group has no bank, insurance or brokerage operation. An issuer that is plainly one of the three is `FAIL`. A mixed or borderline group is `UNKNOWN` (unresolved criterion), recorded as such | `FAIL` wherever eligible evidence establishes that the consolidated group includes a bank, insurance or brokerage operation, of any size | `FAIL` wherever eligible evidence establishes that debt or cash that `NET_DEBT` treats as financing funds, or is held for, a financial operation of the group |
| **Clarification or new methodology** | **Mostly clarification.** It applies §5.1's `UNKNOWN` rule. Only the unit (C-1) is new | **New methodology:** a scope rule beyond "the issuer is non-financial" | **New methodology:** it turns the rationale into a test |
| **Evidence needed** | Evidence establishing the group's businesses; a definition of the three categories (D-1) | D-1; evidence identifying the operation | D-1, plus evidence tracing specific debt or cash to the operation (D-2) |
| **Coverage cost** | Mixed groups stay blocked (not estimated) | Every group with any such operation is excluded (not estimated) | Depends on tracing evidence, which is often unavailable (not estimated) |
| **Unresolved dependencies** | D-1 | D-1 | D-1 and D-2 |

**No option uses** a percentage, materiality threshold, predominance test, lookback or automatic exemption, and none is proposed. A boundary based on size or predominance cannot be specified without one, so it is not offered.

**Screening flags are not evidence.** A sector code, a company label or a subsidiary name is a screening flag only. It can prompt review, but it never establishes `PASS` or `FAIL` under any option.

**D-1, a definitional dependency.** No committed material defines a bank, insurer or broker operation: not by regulatory status (for example, a licensed or supervised entity), and not by function.
- **What a defensible O2 or O3 would need,** and what even O1's `FAIL` and `PASS` would rely on: such a definition from an authoritative source.
- **This brief neither fetches one nor assumes one.** Until D-1 is decided, "plainly" means only that the issuer's own eligible disclosure describes its consolidated business as banking, insurance or brokerage, with no unresolved contrary evidence.

## 4. Hypothetical decision table

Every case is invented, and each row shows only IS-14's consequence. No case establishes a valid comparison.

| # | Hypothetical | O1 | O2 | O3 | Kind of finding |
|---|---|---|---|---|---|
| 1 | The issuer's eligible filings describe its consolidated business as deposit-taking and lending | `FAIL` | `FAIL` | `FAIL` | An established exclusion (needs the protocol's §4.2 review if studied) |
| 2 | A manufacturer whose consolidated captive finance subsidiary funds customer purchases | `UNKNOWN` | `FAIL`, if D-1 classes the subsidiary as such an operation; otherwise `UNKNOWN` | `FAIL`, if evidence traces `NET_DEBT` debt to the finance book; otherwise `UNKNOWN` | An unresolved criterion (O1); otherwise depends on D-1 and D-2 |
| 3 | A diversified group with a consolidated insurance operation | `UNKNOWN` | `FAIL` (an insurance operation, under D-1) | `FAIL`, if insurance cash or float sits inside `NET_DEBT`'s cash; otherwise `UNKNOWN` | Same as row 2 |
| 4 | A non-financial operating company holding marketable securities, with no established financial operating business | Holdings alone establish no `FAIL`. `PASS` only if the group's businesses are established as non-financial | Same | Same | The holdings are governed elsewhere: cash eligibility (IS-10), investing flows (IS-6), and claims (§7.1, C5) |
| 5a | The group's businesses are not evidenced | `UNKNOWN` | `UNKNOWN` | `UNKNOWN` | Missing evidence, never `PASS` |
| 5b | The filings disagree on whether a segment conducts insurance | `UNKNOWN`; conflict retained | `UNKNOWN`; conflict retained | `UNKNOWN`; conflict retained | Conflicting evidence |
| 6 | An insurance subsidiary is sold; the sale closes after E, and is disclosed by T | Under C-2 (state at E): present at E, so treated as row 3. Without C-2: an unresolved criterion | Same | Same | Timing (C-2) |

## 5. The smallest bounded owner decision

Three independent choices are proposed. None is approved.

**C-1 (unit, evidence and recording; recommended):**

> For implied-vs-underwritten comparisons, IS-14 is assessed for the issuer whose security is priced, on its consolidated group as presented in its eligible filings.
> IS-14 is `FAIL` where eligible evidence establishes that the issuer is a bank, an insurer or a broker. It is `PASS` only where eligible evidence establishes that the consolidated group conducts none of those operations.
> Otherwise it is `UNKNOWN`, and its reason is recorded as one of: missing evidence, conflicting evidence (retained), or an unresolved criterion for a mixed or borderline group. No universal industry taxonomy is required.
> A sector code, company label or subsidiary name is a screening flag, never evidence establishing IS-14.
> IS-14's statement that debt and cash are operating items for banks, insurers and brokers explains the exclusion; it is not a separate test.

**C-2 (time; recommended):**

> IS-14 describes the issuer's economic state at E, established from evidence public by T under `RESEARCH_AS_OF(T)`. A change in business composition after E, or one projected by the branch, does not change IS-14 for that comparison.

**C-3 (mixed and borderline groups): choose O1 (recommended now), O2 or O3.**
- **O1** adds nothing to C-1: mixed and borderline cases remain recorded as unresolved.
- **O2 and O3** should be chosen only after D-1, and for O3 also D-2, are supplied from an authoritative source. This brief does not fetch them.

**What C-1, C-2 and O1 would resolve:**
- the unit and time of assessment;
- the role of evidence and of screening flags;
- how unresolved cases are recorded: as unresolved, without a universal taxonomy.

**Still unresolved:**
- D-1, the definition of a bank, insurer or broker operation; even `FAIL` and `PASS` under C-1 rely on its plain-disclosure reading until it is supplied;
- the classification of mixed groups (O2 or O3);
- whether a segment-level description is enough to establish `PASS`, which is part of D-1's evidence standard.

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
