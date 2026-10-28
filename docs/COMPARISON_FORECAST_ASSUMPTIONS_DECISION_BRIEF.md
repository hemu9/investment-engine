# Comparison Forecast Assumptions: Decision Brief (AC-15 and Contextual Historical Evidence)

**Status: PROPOSED — UNAPPROVED.** 2026-10-28 UTC, drafted against `master` at `cc1faaaf584370b41a993b451c9005c0b7bfe355`. Documentation only.
- **What was commissioned:** drafting these proposals only. No policy is approved.
- **Not done:** no authority document is edited, and there is no collection, issuer classification, model call, record, schema, implementation or study execution.
- **Gates: all unchanged.**

**Not reopened.** AC-14 ([accounting-scope brief §5 Part 1, §6](COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-26-utc-bounded)) is approved and incorporated, and nothing here reopens it.

**The two questions it left open:**
- **AC-15 (§2):** when may a declared projection assume that a historical feature will be absent?
- **Use (iii) (§3):** when may history inform a projected component without itself meeting the conditions for converting historical data to M5?

The two can be approved or rejected independently.

## 1. Authority map

"Acct" is [`METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md`](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md).

| Provision | What it settles | Source |
|---|---|---|
| **AC-14** | IS-1 to IS-8 govern the branch's projected conversion under C4, and every actual conversion of filing data to M5. A historical measure may not stand in for M5 without the C4 conversion. A historical §6.3 feature used in no conversion establishes neither `FAIL` nor `PASS`. Claims at E are unconditional. AC-15 and use (iii) are undecided | [Brief §6](COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-26-utc-bounded); [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc), "Accounting basis" |
| **C4, and IS-1 to IS-8** | The branch's M5 is computed from its own projected components under IS-1 to IS-8. IS-3 requires taxable income "positive in every year" | [Acct §4](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#4-initial-scope-conditions), [§5](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#5-proposed-contract) |
| **§6.3** | The listed features make a conversion undefined | [Acct §6.3](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#63-conditional-reconciliation-is-1-to-is-8) |
| **§5.1 and §5.2** | A condition without an establishing record is `UNKNOWN`. Assumptions are separate from accounting checks: "Stating one is checkable. Its correctness is not an accounting check, and none is ever stored as a fact" | [Acct §5.1](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#51-outcomes), [§5.2](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#52-accounting-basis-checks-versus-return-model-assumptions) |
| **R-6** | "one constant FCFF margin m, on approved measure M5, in every forecast year". A path is never transformed to fit, and a varying path is `NOT_COMPARABLE` | [Acct §21.1](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#211-approved-scope-r-6-alternative-1-the-constant-parameter-form) |
| **Claims at E** | IS-5's second clause, IS-11, C5 and C6; §7.1's out-of-scope claims (leases, NOL tax assets, preferred stock and others) | [Acct §4, §5](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#4-initial-scope-conditions) |
| **Time** | The comparison is "ex-post … conditional on information available by T". Inputs are read under `RESEARCH_AS_OF(T)`. Evidence published after E but public by T is eligible | [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc), "Interpretation" and "Point in time" (NC-1; IS-15) |

**Three things kept apart throughout:**
1. **Accounting consistency:** do the declared projections satisfy C4 and IS-1 to IS-8 in every forecast year?
2. **Permission:** may a given assumption, or a given use of history, be relied on at all? This is what AC-15 and use (iii) decide.
3. **Confidence that the forecast will occur.** It is never assessed by these rules, never stored as a fact (§5.2), and never part of O-1.

**What applies whatever is decided** (common provisions, already implied by approved text):
- **What a labelled assumption cannot do:** cure an internally inconsistent projected conversion, waive or remove a claim existing at E, or bypass R-6.
- **Every forecast year is checked.** A feature projected to end in a later year leaves its effects in the earlier years. Those years are checked as projected (IS-1 to IS-8 "in every year"), and a margin that changes when the feature ends is a varying path under R-6.
- **Evidence is kept.** Identified evidence and disagreement are retained, and silence is never evidence of absence.
- **Times stay distinct:** the economic date of a fact, E, the forecast periods, and publication by T.
- **No hidden standards.** No threshold, lookback or evidence standard is set implicitly.

## 2. AC-15: assuming a historical feature will be absent

### 2.1 Options

**What all three options share:**
- the projection must be declared, with no silent assumption;
- the common provisions above apply;
- a claim existing at E stays under the claims rules in every option.

| | **B1: restriction** | **B2: labelled permission** | **B3: distinguish by case (new)** |
|---|---|---|---|
| **Rule** | A declared projection that assumes away a feature "established in eligible historical evidence" leaves the affected condition `UNKNOWN`, until a further owner decision | Such a projection is admissible as a labelled assumption. The condition is then assessed on the projection | **Case (a)**, a feature evidenced as ended before E: projecting its absence is consistent with the evidence, and is admissible as labelled. **Case (b)**, a feature present at E projected absent: `UNKNOWN` unless an approved support standard is met (S-2). **Unknown persistence or conflicting evidence:** `UNKNOWN`, with the evidence retained |
| **Effect** | Blocks every case in which history shows the feature, including features that have ended | Admits every case, including a feature present at E | Admits only what the evidence supports |
| **Evidence needed** | A definition of "established" (S-1), and an evidence standard | Only the declaration and its label; the history is recorded but does not limit permission | S-1, to say what shows that a feature ended before E; S-2, if case (b) is ever to be admitted |
| **Risk** | Excludes cases that history no longer supports | A branch can assume away a feature that exists at E; only the label discloses it | Needs owner standards before case (b) can pass |

**Recommendation (unapproved):** B3.
- **It is not an expansion of AC-14.** It applies only to what a declared projection may assume.
- **It treats B1's key term as an explicit choice:** what counts as "established" is a decision for the owner (S-1), never an implicit default.
- **It does not presume persistence.** An old observation does not prove that a feature persists, and silence does not prove that it is absent. Unknown persistence stays `UNKNOWN`.

### 2.2 The new owner choices behind B3

None is chosen here.
- **S-1, ended-feature evidence.** What eligible evidence, public by T, shows that a feature ended at an economic date at or before E? This brief proposes no lookback and no standard. It only requires that the evidence is cited, and that its economic date and its publication bound are recorded separately.
- **S-2, projected cessation (optional).** For a feature present at E, what support, if any, would let a projection assume it absent from the first forecast year? Two points apply:
  - A projection that keeps the feature for some years already fails those years as projected, whatever S-2 says.
  - A changing margin can fail R-6.

  Leaving S-2 undecided keeps case (b) `UNKNOWN`.

## 3. Contextual historical evidence (use (iii))

**Three uses, kept separate:**
- **Actual conversion** of historical cash-flow data to M5: settled, under C4 and §6.3.
- **Substitution** of another measure for M5: settled, and prohibited.
- **Context:** history informing a judgment about a declared projected component, such as the tax rate, capex intensity or revenue growth. This is the open question.

**Proposed boundary, U-1 (anti-relabelling).** A use of historical information is **substitution, whatever its label,** if both of these hold:
- the projected m, or any year's projected M5, equals a historical cash-flow measure, or is mechanically derived from one;
- the C4 conversion was not performed.

"Mechanically derived" means obtained from historical cash-flow figures by a stated formula. It does not mean informed by them through a recorded judgment. Calling such a use "context" does not change it.

**What makes a use contextual.** A use is contextual only where all of these hold:
- the history informs a projected **component** that C4 uses, not m or M5 directly;
- the record states the historical information: its source, period, economic date and publication bound;
- the record states separately the judgment that links that information to the projection.

Evidence about the past and the judgment about the future are therefore recorded as distinct items.

**Admissibility of contextual use, U-2 (choose one):**
- **X1: permitted as labelled context.** It establishes no condition. If the cited data contain a §6.3 feature relevant to that component, the record discloses it. That disclosure does not by itself make the projection `FAIL`; the projection is checked as declared.
- **X2: component-level conditions.** History may calibrate a component only if the cited data meet the IS conditions relevant to that component. Otherwise the support for that component is unavailable, and the component is still checked as declared.
- **X3: no historical cash-flow figures as context.** Only non-cash-flow history may be used as context.

**Recommendation (unapproved):** U-1 together with X1.
- **U-1** closes the relabelling route without treating every citation as a conversion.
- **X1** keeps the record transparent without adding a new evidence standard.
- **X2 is the stricter option** if the owner wants calibration data held to the conversion conditions.

## 4. Hypothetical decision table

Each row shows the effect on the affected requirement only. Every other condition, R-1, R-6 and every prerequisite still apply, and no row implies that a comparison passes.

| # | Hypothetical | Affected requirement | B1 | B2 | B3 | Depends on |
|---|---|---|---|---|---|---|
| 1 | An interest-limitation feature evidenced as ended before E (disclosure published after E, public by T); the projection declares it absent | IS-3 | `UNKNOWN` (if "established" covers ended features) | Admissible as labelled; IS-3 assessed on the projection | Admissible as labelled | S-1 |
| 2 | Deferred taxes present at E; the projection keeps them in years 1–2 and ends them in year 3 | IS-3 (years 1–2); R-6, if m changes | IS-3 `FAIL` for years 1–2 under every option; a changing m is `NOT_COMPARABLE` under R-6 | Same | Same | Settled (IS-3, R-6) |
| 3 | Deferred taxes present at E; the projection assumes them absent from year 1 | IS-3 | `UNKNOWN` | Admissible as labelled | `UNKNOWN` unless S-2 is approved and met | AC-15; S-2 |
| 4 | Last evidence of the feature is old, with nothing later | IS-3 (or whichever condition it affects) | `UNKNOWN` | Admissible as labelled; the gap is retained | `UNKNOWN` (unknown persistence) | AC-15 |
| 5 | Filings disagree on whether the feature continues | The affected condition | `UNKNOWN`; conflict retained | Admissible as labelled; conflict retained | `UNKNOWN`; conflict retained | AC-15 |
| 6 | A lease liability or NOL tax asset exists at E; the projection assumes leases or NOLs away | IS-5's second clause; §7.1; C5 and C6 | Claims rules govern; the assumption cannot remove the claim | Same | Same | Settled |
| 7 | A historical effective tax rate informs the projected τ, with the judgment recorded | IS-2 and IS-3, on the projection | — | — | — | U-2: admissible (X1); admissible only if the cited data meet the relevant conditions (X2); not admissible (X3) |
| 8 | A historical OCF − capex margin is labelled "context" and set as m | C4 | — | — | — | Substitution under U-1: C4 is not met, whatever the label |
| 9 | A historical capex/revenue ratio from data containing capitalized interest informs projected capex | IS-4, on the projection | — | — | — | U-2: X1 discloses it; X2 makes that support unavailable; X3 excludes it. Projected capex is checked as declared in every option |

## 5. Proposed wording

Each item can be approved or rejected independently, and none is approved.

**Common provisions (proposed CP-1; a clarification):**

> For implied-vs-underwritten comparisons, no labelled assumption or contextual use of history cures an inconsistent projected conversion, waives or removes a claim existing at E, or bypasses R-6. IS-1 to IS-8 apply to the projection in every forecast year. Identified evidence and disagreement are retained, and silence is not evidence of absence. The economic date, E, the forecast periods and publication by T are recorded separately.

**AC-15. Choose one:**
- **B1:** "A declared projection that assumes absent a feature established in eligible historical evidence leaves the affected condition `UNKNOWN` until a further owner decision approves such projections."
- **B2:** "A declared projection may assume a historical feature absent as a labelled assumption; the affected condition is assessed on the projection."
- **B3 (recommended):**

  > A declared projection may assume a feature absent as a labelled assumption only where eligible evidence public by T shows that the feature ended at an economic date at or before E, under standard S-1.
  > Where the feature is present at E, the affected condition is `UNKNOWN` unless an approved standard S-2 is met.
  > Where persistence is unknown, or the evidence conflicts, the condition is `UNKNOWN`, with the evidence retained.

  B3 is approvable only together with a decision on S-1, or with S-1 explicitly left open, in which case every case (a) remains `UNKNOWN`.

**U-1 (recommended; boundary):**

> A historical cash-flow measure that is adopted as, or mechanically derived into, the projected m or any year's projected M5 without the C4 conversion is substitution, whatever its label.

**U-2. Choose X1 (recommended), X2 or X3,** as stated in §3.

## 6. What each decision resolves, and what remains blocked

| Decision | Resolves | Leaves open |
|---|---|---|
| CP-1 | States the common safeguards | — |
| AC-15 (B1, B2 or B3) | When a declared projection may assume a feature absent | S-1, and S-2 if B3 is chosen; what counts as "established" if B1 is chosen |
| U-1 | The relabelling route | U-2 |
| U-2 | Whether history may support a projected component | X2's component conditions, if X2 is chosen |

**Still blocked after every decision here:**
- **No underwriting branch:** P2 is gated, so R-1, R-6, IS-7, IS-8 and IS-16 are unmet.
- **Records not authorized:** the P-8 records for IS-10, IS-11 and IS-12C.
- **Review needed:** debt-like claim classification.
- **Open criteria:** QD-6 wherever needed, and borderline IS-14.
- **No price path:** no admissible price source or path.
- **The study and the build:**
  - the feasibility protocol's execution choices: reviewers, sources and budgets;
  - schemas, implementation and activation.
- **Incorporation:** each approved item here would need its own separately authorized incorporation.

No comparison passes, no forecast is certified, and every gate stays as it is.
