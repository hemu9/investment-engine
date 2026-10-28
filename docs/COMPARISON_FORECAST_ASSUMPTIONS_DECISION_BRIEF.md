# Comparison Forecast Assumptions: Decision Brief (AC-15 and Contextual Historical Evidence)

**Current status (2026-10-28 UTC): owner decision recorded (§8), bounded, for implied-vs-underwritten comparisons only.**
- **Approved design:** CP-1; AC-15 option B3 with S-1a; U-1; U-2 option X1.
- **Unresolved policy:**
  - B1, B2, X2 and X3 are not selected, so M-1 and K1 are not adopted, and K2 is unapproved;
  - S-2;
  - direct adoption of a valid historical M5 as the margin;
  - context for g, g_T and r.
- **Absent implementation:** no record, schema, code or execution. Every gate is unchanged.
- **Incorporation status (2026-10-28 UTC, at the owner's request; no new decision):** incorporated into [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc), the accounting RFC (dated notes) and feasibility protocol §3.1 ([`IMPLEMENTATION_PLAN.md` §10.18](IMPLEMENTATION_PLAN.md#1018-comparison-forecast-assumptions-cp-1-ac-15-b3-with-s-1a-u-1-u-2-x1-owner-approval-2026-10-28-bounded-incorporated-2026-10-28-utc)). §8 and its approved rule text are unchanged, and §8's "Not authorized: incorporation" describes its own date.

**Status at proposal (preserved as history): PROPOSED — UNAPPROVED.** Revision 3, 2026-10-28 UTC. Revision 1 was `725d7c3` and Revision 2 `f647fae`. Drafted against `master` at `cc1faaaf584370b41a993b451c9005c0b7bfe355`.
- **Documentation only, drafting only:** no policy is approved.
- **Not done:** no authority document is edited, and there is no collection, issuer classification, model call, record, schema, implementation or study execution.
- **Gates: all unchanged.**

**Not reopened.** AC-14 ([accounting-scope brief §5 Part 1, §6](COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-26-utc-bounded)) is not reopened.

**The two questions it left open:**
- **AC-15 (§2):** when may a declared projection assume that a historical feature will be absent?
- **Use (iii) (§3):** when may history inform a projected component without itself meeting the conditions for a historical conversion to M5?

The two are selected separately, and neither overrides the other (§4).

**Revision 2 changes:**
- U-1 now depends on the actual use of information, with paired cases (§3).
- The scope of U-2 is corrected (§3.3).
- How the two questions combine is specified (§4).
- Rows 7 and 9 of the table are corrected (§5).
- A bounded S-1 option is proposed (§2.2).
- B1's effect is restated (§2.1).

**Revision 3 changes:**
- S-1a now requires evidence of the feature's absence, with its meaning, scope and date supported; a reported zero is not enough (§2.2).
- An unresolved permission question never overwrites an independently established `FAIL` (CP-1, K1, §4, §5).
- Source claims are separated from established historical measurements (§3.2, U-e; X1).

## 1. Authority map and common provisions

"Acct" is [`METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md`](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md).

| Provision | What it settles | Source |
|---|---|---|
| **AC-14** | IS-1 to IS-8 govern the branch's projected conversion under C4, and every actual conversion of filing data to M5. A historical measure may not stand in for M5 without the C4 conversion. A historical §6.3 feature used in no conversion establishes neither `FAIL` nor `PASS`. Claims at E are unconditional. AC-15 and use (iii) are undecided | [Brief §6](COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-26-utc-bounded); [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc), "Accounting basis" |
| **C4, and IS-1 to IS-8** | The branch's M5 is computed from its projected M1, Acq, `SBC_c`, I_p, I_r and τ under IS-1 to IS-8. IS-3 requires taxable income "positive in every year" | [Acct §4](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#4-initial-scope-conditions), [§5](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#5-proposed-contract) |
| **§6.3** | The listed features make a conversion undefined | [Acct §6.3](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#63-conditional-reconciliation-is-1-to-is-8) |
| **§5.1 and §5.2** | A condition without an establishing record is `UNKNOWN`. For assumptions: "Stating one is checkable. Its correctness is not an accounting check, and none is ever stored as a fact" | [Acct §5.1](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#51-outcomes), [§5.2](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#52-accounting-basis-checks-versus-return-model-assumptions) |
| **R-6** | "one constant FCFF margin m, on approved measure M5, in every forecast year". Nothing is transformed to fit | [Acct §21.1](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#211-approved-scope-r-6-alternative-1-the-constant-parameter-form) |
| **Claims at E** | IS-5's second clause, IS-11, C5 and C6; §7.1's out-of-scope claims | [Acct §4, §5](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#4-initial-scope-conditions) |
| **Time** | "ex-post … conditional on information available by T", under `RESEARCH_AS_OF(T)`. Evidence published after E but public by T is eligible | [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc), "Interpretation" and "Point in time" |

**Three things kept apart throughout:**
1. **Accounting consistency:** do the declared projections satisfy C4 and IS-1 to IS-8 in every forecast year?
2. **Permission:** may this assumption, or this support, be relied on? AC-15 and U-2 decide this.
3. **Confidence that the forecast will occur.** It is never assessed, and never stored as a fact (§5.2).

**Common provisions (proposed CP-1):**
- **What a labelled assumption cannot do:** cure an inconsistent projected conversion, remove a claim existing at E, or bypass R-6.
- **Every forecast year is checked.** A feature absent in year 1 but returning later fails the later years as projected. R-6's constant margin is a separate check.
- **Evidence is kept.** Identified evidence and disagreement are retained, and silence is not evidence of absence.
- **Times stay distinct:** the economic date, E, the forecast periods and publication by T.
- **No hidden standards:** no threshold, lookback or standard is set implicitly.
- **Established failures stand.** Accounting-consistency findings and permission findings are recorded separately, with every applicable reason.
  - Where a condition has an independently established failure (for example, a projected incompatible feature in year 4), it is `FAIL`.
  - An unresolved permission question on the same condition is kept as an additional reason, and never turns that `FAIL` into `UNKNOWN`.
  - No new status is introduced, and the approved outcomes are unchanged: O-2 already names every unmet condition with its reasons.

## 2. AC-15: assuming a historical feature will be absent

### 2.1 Options

**What all three options share:**
- the projection is declared, never silent;
- CP-1 applies;
- a claim existing at E stays under the claims rules.

| | **B1: restriction** | **B2: labelled permission** | **B3: distinguish by case (new)** |
|---|---|---|---|
| **Rule** | A declared projection assuming absent a feature "established in eligible historical evidence" leaves the affected condition `UNKNOWN`, until a further owner decision | Such a projection is admissible as a labelled assumption, and the condition is assessed on the projection | **Case (a)**, a feature shown absent at E under S-1: projecting its absence is admissible as labelled. **Case (b)**, a feature present at E: `UNKNOWN`, unless an approved S-2 is met. **Unknown persistence or conflicting evidence:** `UNKNOWN`, with the evidence retained. In every case, an independently established `FAIL` stands (CP-1) |
| **Actual effect** | **It depends on the undefined word "established."** If "established" covers any past observation, B1 also blocks features that have ended. If it covers only features evidenced at E, B1 matches B3 for case (b), but how it treats unknown persistence is undefined | Admits every declared case, including a feature present at E; only the label discloses it | Admits only what S-1 evidence supports |
| **Depends on** | A definition of "established" | Nothing further | S-1; S-2 optional |

**Recommendation (unapproved):** B3 together with S-1a (§2.2), with S-2 deferred.

### 2.2 A bounded S-1 option (S-1a, unapproved)

**What the evidence must establish.** A projection may treat a feature as case (a) only if eligible evidence establishes **all** of the following:
1. **The specific item:** the particular item of a §6.3 feature type. For example, a named financing arrangement, a specific tax carryforward or a specific jurisdiction. Evidence about one item says nothing about other items of the same type.
2. **That it was absent at E:** the feature itself had ceased, and was absent at E.
   - **What the evidence must support:** the meaning (what ceased), the scope (which item) and the date (a state covering E). Examples are a disclosed termination of the item effective at or before E, or a statement that the item no longer exists as of E.
   - **A reported amount of zero is not enough by itself.** A zero can reflect rounding, netting, or an arrangement that remains in force with nothing outstanding.
   - **No tolerance applies,** and absence is never inferred from silence.
   - **Evidence that does not cover E** establishes only an earlier end. The state at E is then unknown, which is the unknown-persistence case.
3. **Eligible sources:** the evidence comes from sources admissible under the existing source boundaries, read under `RESEARCH_AS_OF(T)`, with a publication bound ≤ T. Publication after E is eligible if it is by T.
4. **No unresolved contrary evidence:** no already-identified eligible evidence for the same item and date contradicts the cessation. If any does, the case is `CONFLICT`, with all of it retained, and is not established.

**A hypothetical contrast.** Neither case classifies a real arrangement or claim.
- **Not met:** an E-dated source reports zero drawn under a financing arrangement, and states that the arrangement remains in force. S-1a is not met, because absence of the arrangement is not established. Whether an in-force arrangement with nothing outstanding is itself the §6.3 feature is not decided here; either way, under B3 the condition is `UNKNOWN`.
- **Met:** eligible evidence, public by T, states that the item was terminated with effect before E, and covers E. No contrary evidence has been identified. S-1a is met, and the absence projected for every forecast year remains a labelled assumption.

**What S-1a does not establish:**
- **The future.** It shows only the state at E. The projection that the feature stays absent through every forecast year remains a labelled assumption under B3, never a fact. If the projection reintroduces the feature, the per-year checks apply (CP-1).
- **Completeness.** It says nothing about features not evidenced either way. Silence proves no absence.
- **A lookback or a recurrence risk.** It sets no lookback: no period is required beyond the evidence establishing the state at E. It does not assess the risk that the feature recurs.

**The explicit alternative: leave S-1 open.** Every case (a) then remains `UNKNOWN`.

**S-2 stays deferred.** It covers when a feature present at E may be projected absent from year 1.
- **Without it:** case (b) is `UNKNOWN`.
- **With it:** CP-1 would still require absence in every forecast year, and R-6 would still apply.

## 3. Contextual historical evidence (use (iii))

### 3.1 Three distinct operations

| Operation | What it is | What it requires |
|---|---|---|
| **H. Historical C4 conversion** | Historical filing figures (M1, Acq, `SBC_x`, I_p, I_r and τ) converted to a historical M5 by C4's equation | The historical data must meet IS-1 to IS-8 for those periods; a §6.3 feature present makes it undefined (AC-14) |
| **P. The branch's projected C4 calculation** | The branch's projected M5 computed from its declared projected components | Always required (AC-14). It checks only the projection's consistency. **It does not show that any historical measure cited in the record was validly converted** |
| **S. Setting a projected component from history** | A projected component chosen with historical information, possibly by formula. For example, projected capex = a historical capex-to-revenue ratio × projected revenue | **It is not a historical conversion to M5.** The resulting component then goes into P. Whether such support may be relied on is U-2 |

### 3.2 U-1: the substitution boundary, by use (revised; unapproved)

> **U-1.** Substitution occurs where the projected m, or any year's projected M5, is **set by reference to** a historical cash-flow measure that is not the output of a valid historical C4 conversion (H), rather than computed by P from declared components. Setting it by reference includes direct adoption, and components chosen to reproduce such a target.
> Whether a use is substitution depends on the recorded provenance of the value, not on numerical equality. Where that provenance is not recorded, the classification is unresolved and does not establish permission.

**Paired hypothetical cases:**

| # | Case | Classification under U-1 | What it requires |
|---|---|---|---|
| U-a | Components set by recorded judgment. The resulting m happens to equal a historical OCF − capex margin | **Not substitution.** P applies | Provenance showing the components did not target that margin |
| U-b | m set directly to a historical OCF − capex margin | **Substitution.** C4 is not met | Provenance |
| U-c | Projected capex set by a formula from a historical ratio; other components declared; P performed | **Not a historical conversion.** S, then P. The support is a U-2 question | Provenance of the formula's inputs |
| U-d | A historical OCF − capex target margin, with components back-solved to reproduce it; P performed | **Substitution in substance.** Performing P does not cure it, because the governing input is a non-C4 historical measure | Provenance showing the target, and a judgment that the components were chosen to reproduce it |
| U-e1 | A source asserts "historical FCFF margin 12%"; the record retains the claim, attributed, with its basis unresolved | **Retention only.** It is not an established historical M5: neither P nor permission to cite context validates it | Attribution: source, date and publication bound |
| U-e2 | The underlying reported measure (say, the source's OCF − capex) is used on its actual basis, labelled as such | Informing a component: a U-2 question. **Setting m or M5: substitution** (U-1) | Provenance of its basis |
| U-e3 | The asserted 12% is relied on as an established historical M5 | **Not permitted without performing H** with its conditions (AC-14). Using it to set m without H is substitution | Evidence that H was performed |

**Limits of U-1:**
- **It depends on recorded provenance,** and in U-d on a reviewer's judgment.
- **It does not detect intent.**
- **It does not close every relabelling route:** an undeclared target cannot be seen.
- **Missing provenance is not a pass.** Where provenance is missing, the classification stays unresolved; it is not treated as context.
- **A further case is left open.** If m is set to the output of a *valid* H, this is not substitution under AC-14. Whether a projection may adopt a historical M5 as m is outside U-2's scope (§3.3), and is left open.

### 3.3 The scope of U-2, corrected

Revision 1 mentioned revenue growth as context, but its definition covered only the components that C4 uses. **The intended scope of U-2 is C4's components only:** M1 and its parts (such as capex), Acq, `SBC_c`, I_p, I_r and τ.

**Outside U-2,** and not decided here:
- **Return-model parameters:** revenue growth g, terminal growth g_T and the discount rate r. These are R-1 and R-6 parameters, whose values are judgments (§5.2).
- **Setting m directly** from a valid historical M5 (§3.2).

Extending U-2 to cover them would be a separate choice.

### 3.4 U-2: admissibility of S-type support (choose one)

- **X1:** permitted as labelled context. It establishes no condition. A relevant §6.3 feature in the cited data is disclosed, and the projection is checked as declared.
  - **Attributed source claims under X1:** X1 proposes that an attributed source claim whose basis is unresolved (U-e1) may inform judgment about a C4 component. Four conditions apply:
    - it is disclosed as a source claim with its basis unresolved;
    - it is attributed with its source, economic date and publication bound;
    - the record states that its measurement and any conversion are **not** established;
    - it is never used to set m or M5 (U-1), and never recorded as an established historical M5.
  - **Neither a ban nor a promotion:** X1 does not ban source claims, and it does not promote them into facts.
- **X2:** history may support a component only if the cited data meet the IS conditions relevant to that component.
  - X2 needs a **component-to-condition mapping (M-1)**, which is not defined here. An example question is whether capex calibration depends on IS-4.
  - Until M-1 is decided, X2's effect on any component is unresolved.
- **X3:** no historical **cash-flow** figures may be used as S-type support. Non-cash-flow history remains usable, for example income-statement amounts.

**When an existing branch relies on support inadmissible under X2 or X3, the proposed consequence is K1:**
- **Accounting consistency** of the declared projection is still assessed and recorded.
- **Permission** to rely on that support is not established. Each condition depending on the supported component is therefore `UNKNOWN`, with the reason "support inadmissible".
  - **Unless already established as a failure:** where the condition already has an independently established `FAIL`, it stays `FAIL`, and "support inadmissible" is kept as an additional reason (CP-1).
- **The provenance is retained.** The value is **not** relabelled as an unsupported assumption, and the branch is **not** rewritten to obtain permission.

Any policy allowing such a component to stand as an unsupported labelled assumption would be a separate, explicit choice (K2). It is not proposed.

**Recommendation (unapproved):** U-1 together with X1.
- **U-1** prevents relabelling where the provenance is recorded.
- **X1** keeps the record transparent without setting a new standard.
- **X2 is the stricter alternative,** and needs M-1.

## 4. How AC-15 and U-2 combine

They are selected separately, and each limits only its own question. Neither makes the other's decision.
- **A permitted context does not make a projected absence admissible.** Under X1, a historical tax rate may inform τ. If the projection also assumes deferred taxes, present at E, to be absent, B3 still leaves IS-3 `UNKNOWN` (case (b)). Both the context and the uncertainty are recorded.
- **An admissible absence does not make inadmissible support admissible.** Under B2, a projected absence may be admitted. If that projection's τ rests on support inadmissible under X3, K1 still applies to the conditions depending on τ.
- **A permission question never overwrites an established failure.** Suppose the projection reintroduces an incompatible feature in year 4, and the component's support is also inadmissible, or its permission unresolved.
  - The condition is `FAIL` for year 4.
  - The permission reason is retained alongside, as an additional reason.
  - Both findings are recorded (CP-1; table row 11).

## 5. Hypothetical decision table

Each row shows the effect on the affected requirement only. Every other condition, R-1, R-6 and every prerequisite still apply, and no row implies that a comparison passes.

| # | Hypothetical | Affected requirement | Effect | Depends on |
|---|---|---|---|---|
| 1 | Eligible evidence (published after E, public by T) establishes the item's termination effective before E, covering E, with no contrary evidence; the projection declares it absent in every year | The condition the item affects | B1: depends on "established". B2: admissible as labelled. B3: admissible as labelled under S-1a; `UNKNOWN` if S-1 is left open | AC-15; S-1 |
| 1b | An E-dated source reports zero drawn, and states that the arrangement remains in force; the projection declares the item absent | Same | B3: S-1a is not met, so `UNKNOWN`. B2: admissible as labelled | AC-15; S-1 |
| 2 | An item evidenced as ended two years before E, with no evidence covering E | Same | B3 with S-1a: unknown persistence, so `UNKNOWN`. B2: admissible as labelled | AC-15; S-1 |
| 3 | Deferred taxes present at E; the projection keeps them in years 1–2 and ends them in year 3 | IS-3 (years 1–2); R-6 | IS-3 `FAIL` for years 1–2 under every option. A changing m is `NOT_COMPARABLE` under R-6 | Settled |
| 4 | Deferred taxes present at E; the projection assumes them absent in every year | IS-3 | B1 or B3: `UNKNOWN` (S-2 deferred). B2: admissible as labelled | AC-15 |
| 5 | The projection is absent in year 1, but an incompatible feature returns in year 4 | The affected condition (year 4) | `FAIL` for year 4 under every option; year 1 does not cure it | Settled (CP-1) |
| 6 | Filings disagree about an item's state at E | The affected condition | `CONFLICT` retained; B3: `UNKNOWN`. B2: admissible as labelled, with the conflict disclosed | AC-15 |
| 7a | A historical effective tax rate from income-statement amounts (tax expense ÷ pre-tax income) informs τ | IS-2 and IS-3, on the projection | X1 or X3: admissible as context. X2: depends on M-1 | U-2 |
| 7b | A historical cash tax rate (cash taxes paid ÷ pre-tax income) informs τ | IS-2 and IS-3, on the projection | X1: admissible. X3: inadmissible, so K1 applies to τ. X2: depends on M-1 | U-2 |
| 8 | A lease liability or NOL tax asset exists at E; the projection assumes it away | IS-5's second clause; §7.1; C5 and C6 | Claims rules govern; the assumption cannot remove the claim | Settled |
| 9 | A historical capex-to-revenue ratio from data that include capitalized interest informs projected capex | IS-4, on the projection; the support | X1: admissible, with disclosure. X2: inadmissible only if M-1 assigns IS-4 to capex support; otherwise admissible. X3: inadmissible (capex is a cash-flow figure), so K1 applies. Projected capex is checked as declared in every option | U-2; M-1 |
| 10 | Context permitted under X1 for τ, while the projection assumes present-at-E deferred taxes absent | IS-3 | B3: `UNKNOWN`; the context is retained | AC-15 and U-2 separately (§4) |
| 11 | The projection reintroduces an incompatible feature in year 4, and that component's support is inadmissible under X3 (or its permission is unresolved) | The affected condition | `FAIL` (year 4). "Support inadmissible" or the unresolved permission is retained as an additional reason, never replacing `FAIL` | Settled (CP-1); U-2 |

The U-1 paired cases are in §3.2.

## 6. Proposed wording

Each item can be approved independently. None is approved.

- **CP-1:** §1, "Common provisions", as stated there.
- **AC-15, choose one:**
  - **B1:** "A declared projection that assumes absent a feature established in eligible historical evidence leaves the affected condition `UNKNOWN` until a further owner decision approves such projections." **Approvable only with a definition of "established."**
  - **B2:** "A declared projection may assume a historical feature absent as a labelled assumption; the affected condition is assessed on the projection."
  - **B3 (recommended):** "A declared projection may assume an item absent, as a labelled assumption, only where evidence meeting S-1 shows it absent at E. Where the item is present at E, the affected condition is `UNKNOWN` unless an approved S-2 is met. Where its state at E is unknown, or the evidence conflicts, the condition is `UNKNOWN`, with the evidence retained. An independently established `FAIL` is never replaced."
- **S-1, choose S-1a (§2.2, items 1 to 4, with its stated limits; a reported zero alone never suffices) or leave it open,** in which case every case (a) is `UNKNOWN`.
- **U-1:** §3.2, as quoted.
- **U-2, choose X1 (recommended; including its source-claim conditions), X2 (with M-1) or X3;** and **K1**, including its rule that an established `FAIL` is retained, as the consequence under X2 or X3.

## 7. The smallest decisions, and the recommendation

| Decision | Can be approved alone? | Resolves | Leaves unresolved |
|---|---|---|---|
| CP-1 | Yes | The common safeguards | — |
| AC-15 (B3) together with S-1a | B3 needs S-1 decided or left open | Case (a); unknown and conflicting states as `UNKNOWN` | S-2 (case (b)) |
| U-1 | Yes | Substitution, by recorded use | Undeclared provenance (unresolved by design); whether m may be set from a valid historical M5 |
| U-2 (X1) | Yes | Whether S-type support may be relied on | Return-model parameters (outside scope); M-1, if X2 is chosen |

**Recommendation (unapproved):** CP-1, B3 together with S-1a, U-1 and X1.

**Even then, these would remain unresolved:**
- S-2;
- setting m from a valid historical M5;
- context for g, g_T or r;
- every case in which provenance is missing.

**Blocked regardless:**
- no underwriting branch, so R-1, R-6, IS-7, IS-8 and IS-16 are unmet;
- the P-8 records;
- debt-like claim classification;
- QD-6, and borderline IS-14;
- the price path;
- the feasibility study's execution choices;
- schemas and implementation;
- separately authorized incorporation of whatever is approved.

No comparison passes, no forecast is certified, and every gate stays as it is.

## 8. Owner decision (2026-10-28 UTC, bounded)

**Recorded** against reviewed head `7f87ee4848c19f79d0800e69030f0b54ae380944`. §0 to §7 are preserved as proposed.

**Approved, for implied-versus-underwritten comparisons only:**
1. **CP-1, as written.** Accounting-consistency and permission findings are kept separately, every reason is retained, and an independently established `FAIL` is preserved.
2. **AC-15 option B3, together with S-1a,** including its requirements on the item-specific meaning, scope and date, eligible sources, and contrary evidence.
3. **U-1,** including the H/P/S distinction and its recorded-provenance limitations.
4. **U-2 option X1,** including the explicit conditions for an attributed source claim whose measurement basis is unresolved.

**Limits recorded with the approval:**
- **What S-1a establishes:** only the specific item's absence at E.
  - A zero alone, silence, or evidence about another item cannot establish it.
  - It establishes neither completeness nor future absence.
  - It is not a general QD-6 absence standard.
- **Future absence** remains a labelled assumption.
- **S-2 remains deferred.** Present-at-E, unknown and conflicting cases keep their stated restrictions.
- **X1 permits contextual support for C4 components only.** It does not:
  - establish the cited measurement;
  - validate a historical conversion;
  - permit substitution for M5;
  - override AC-15.
- **U-1 is not an intent detector,** and not a complete defence against undisclosed back-solving. Missing provenance stays unresolved.
- **Every other rule still applies:** C4, the check of every forecast year, R-6, the unconditional issuer and claim requirements, and every other comparison condition.
- **Nothing real is validated:** no real issuer, forecast or comparison.

**Not selected or approved:** B1, B2, X2 and X3. Selecting X1 does not adopt M-1 or K1, and K2 remains unapproved.

**Outside this decision, with no work commissioned:**
- S-2;
- direct adoption of a valid historical M5 as the projected margin;
- contextual use for g, g_T or r.

**Not authorized:**
- incorporation into authority documents;
- merging;
- collection, model calls or research records;
- schemas or implementation;
- study execution, or any gate change.
