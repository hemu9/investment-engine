# Comparison Accounting Scope: Decision Brief

**Current status (2026-10-26 UTC): PART 1, AC-14, APPROVED by the owner, bounded, for implied-vs-underwritten comparisons only (§6).**
- **Not approved here:** AC-15, B1 and B2.
- **Undecided here:** use (iii).
- **Later bounded decision (2026-10-28 UTC):** AC-15 (B3 with S-1a, not this brief's B1 or B2), use (iii) (U-1 and X1) and CP-1 were decided in the [forecast-assumptions brief §8](COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md#8-owner-decision-2026-10-28-utc-bounded). AC-14 and the decision record below are unchanged, and the two lines above describe their own date.
- **Authorizes nothing further:** no incorporation into authority documents, and no implementation.
- **Incorporation status (2026-10-27 UTC, at the owner's request; no new decision):** AC-14 is incorporated into [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc), the accounting RFC (§4 and C4 notes) and feasibility protocol §3.1 ([`IMPLEMENTATION_PLAN.md` §10.17](IMPLEMENTATION_PLAN.md#1017-comparison-accounting-scope-ac-14-owner-approval-2026-10-26-bounded-incorporated-2026-10-27-utc)). The approved wording and the decision record below are unchanged. §6's statement that incorporation is unauthorized describes its own date.

**Status at proposal (Revision 2, preserved as history):** DECISION BRIEF — NO DECISION MADE. Revision 2, 2026-10-26 UTC. Revision 1 was `2681241`. Drafted against `master` at `289a3756170a6e458b0b6c9f7fd3f69047420cc1`.
- **Documentation only:** no authority document is edited, and the protocol and every frozen artifact are untouched.
- **Nothing is executed:** no study phase, collection, issuer classification, model call or record.
- **Every recommendation is unapproved.**
- **Gates: all unchanged.**

**The question.** Under the approved comparison contract, does a historical feature listed in [accounting RFC §6.3](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#63-conditional-reconciliation-is-1-to-is-8) exclude an R-6 comparison that performs no conversion of filing cash-flow data? [Feasibility protocol §3.1](COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md#31-is-1-to-is-6-what-the-provisions-establish-and-the-one-remaining-question) left this open.

**Sources.** "Acct" is [`METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md`](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md).
- **Approved on 2026-10-22:**
  - [Acct §20.1](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#201-approved-as-bounded-methodology): AC-1 to AC-6 and AC-8 to AC-13;
  - [Acct §21](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#21-owner-decision-on-r-6-2026-10-22): R-6 Alternative 1.
- **Undecided:** **AC-7** and R-2 to R-5 ([Acct §20.3](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#203-undecided)).
- **Combined in:** [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc).

**Revision 2 changes:**
1. Historical conversion, substitution and assumption support are separated (§1–§2).
2. B1 is presented as a substantive restriction, with its temporal and relevance questions exposed (§3).
3. Evidence retention is distinguished from whether an item affects a condition (§3).
4. The decision table is corrected, and the wording is split into two independently reviewable parts (§4–§5).
5. AC-7 is listed correctly as undecided.

## 1. What is already settled

| Layer | Approved text | Settled consequence |
|---|---|---|
| **The market side** | The reverse DCF uses `F_t = R_0 (1+g)^t · m`, the enterprise terminal, `NET_DEBT` and S (Acct §1.1; C2). Under R-6 it uses the branch's values for the two fixed parameters (Acct §21.1) | The comparison's own evaluation reads R₀, `NET_DEBT`, `S_E^v` and the price. It converts no filing cash-flow measure |
| **The branch's projected M5** | C4: "The underwriting branch's M5 is computed from its own projected M1, Acq, `SBC_c`, I_p, I_r and τ, under IS-1 to IS-8 (§6.3)". R-6 requires "one constant FCFF margin m, on approved measure M5" (Acct §21.1) | **It applies whether or not any historical data is used.** A directly entered m without its declared C4 components does not meet C4. Its undeclared conditions are `UNKNOWN` (Acct §5.1: "A condition that was not assessed, or has no establishing record, is `UNKNOWN`") |
| **Actual conversion of filing data to M5** | C4: the same equation, "with `SBC_x` standing in for `SBC_c` as a labelled proxy, is the only permitted conversion of filing data". §6.3: for the listed features, "the conversion is not defined for these, and the basis is unresolved" | A conversion of filing data uses C4 only. A listed feature present in the converted data makes that conversion undefined |
| **Substituting a historical measure for M5** | C4 makes its equation "the only permitted conversion of filing data". C1 requires the same declared cash-flow measure on both sides | Treating a historical measure (for example, OCF − capex, or M1) as if it were M5, without the C4 conversion, is not permitted. It cannot be used to bypass C4 |
| **Issuer attributes and claims at E** | IS-1: "US GAAP filer". IS-5, second clause: "No debt-like claim exists outside `NET_DEBT`'s debt representation". §7.1: leases, preferred stock, non-controlling interests, pensions, NOL tax assets, equity-method investees and convertibles are "outside the initial scope (IS-5, IS-11)". Also IS-9 to IS-11, IS-12C, IS-13C, IS-14, IS-15, C5 and C6 | **These are unconditional.** Whether a particular item is debt-like is a classification that needs review, and this brief does not decide it. A claim existing at E cannot be removed by a forecast assumption |

**Where the approved wording points both ways.**
- **Toward the branch's conversion:** C4 places IS-1 to IS-8 inside it, and IS-3's "positive in every year" fits forecast years.
- **Toward historical evidence:**
  - Acct §4 says that "no input the engine ingests can establish IS-1 to IS-8 … for any issuer", and that a comparison "needs … authorized data acquisition, for the flow items";
  - §25.1 lists "the flow items for IS-1 to IS-8 and IS-16" under **Evidence**;
  - §6.3 begins "Under IS-1 to IS-6, reported OCF − capex decomposes as".

## 2. The unresolved boundary

There are three distinct uses of historical information:

| Use | Example | Status |
|---|---|---|
| **(i) Converting historical cash-flow data to M5** | A historical FCFF margin computed from OCF, capex, Acq, interest, taxes and `SBC_x` | **Settled:** C4 and §6.3 govern it, and a listed feature in those data makes it undefined |
| **(ii) Treating a historical measure as M5 without conversion** | A historical OCF − capex margin entered as the branch's m | **Settled:** not permitted (C4, C1) |
| **(iii) Citing historical information to inform a declared projected component or assumption** | A historical effective tax rate cited as context for the branch's projected τ, with no historical M5 computed | **Unresolved.** The contract does not say whether such support must meet C4's conditions, or whether a listed feature in the cited history affects the projection's admissibility |

**What the question is.** Whether, where only (iii), or no historical information, is used, a historical §6.3 feature fails IS-1 to IS-6. The branch's projected M5 remains under C4 in every case.

**Any rule restricting (iii) would be a separate methodology choice.** Examples are requiring calibration evidence to satisfy C4's conditions, or excluding certain contextual evidence. This brief labels such a rule as such, and does not assume one.

## 3. Options and consequences

The decision has two parts that can be reviewed independently:
- **the core scope choice** (A, B or C below);
- **if B is chosen,** an optional further policy on projections that assume a feature away (B1 or B2).

### 3.1 The core scope choice

| | **A. Issuer-wide exclusions** | **B. Conversion-scoped** | **C. Leave unresolved** |
|---|---|---|---|
| **Rule** | A §6.3 feature established in historical filings fails the corresponding IS-1 to IS-6 condition, whether or not any conversion is used | IS-1 to IS-8 govern the branch's projected conversion (C4) and any actual conversion of filing data. Substitution (ii) stays prohibited. Issuer attributes and claims (§1) stay unconditional. A historical feature used in no conversion does not by itself fail IS-1 to IS-6 | No rule |
| **Evidence it would need** | Historical evidence of each feature over a **period no text defines** (a new criterion) | The branch's declared projected components and treatments; historical evidence for any conversion used and for claims at E | None decided |
| **Wording** | **Changes** it: IS-1 to IS-6 become historical issuer tests with a new period criterion | **Clarifies** C4's placement. The passages describing IS-1 to IS-8 as historical "flow items" would need amendment (§5) | None |

**What none of the options changes:**
- already-identified evidence and disagreement are retained, whatever the choice;
- the choice decides only whether an item affects a particular condition;
- it creates no new collection obligation and no suppression rule.

**For the feasibility study:**
- under A, §6.3 features become exclusion candidates, subject to the protocol's §4.2 review, once a period is decided;
- under B, they are retained as observations, and affect a condition only where §1's settled requirements or the B1/B2 policy make them relevant;
- under C, the §3.1 rows stay `CRITERION_OPEN`.

**Recommendation (unapproved):** B. It follows C4's placement of IS-1 to IS-8, and keeps the issuer and claim requirements unconditional.

### 3.2 The further policy if B is chosen: B1 or B2

Under B, both options already require the branch to declare its projected treatment of every C4 component. Neither allows silent assumptions. They differ in what a declared projection may assume:
- **B2:** a declared projection that a historical feature will be absent is admissible, as a labelled assumption.
- **B1, a proposed substantive restriction rather than a clarification:** where a declared projection assumes away a feature established in eligible historical evidence, the affected condition stays `UNKNOWN` until a further owner decision approves such projections.

**What B1 cannot apply to:** a claim existing at E. It cannot disappear through a forecast assumption; IS-5's second clause, IS-11, C5 and C6 govern it unconditionally.

**B1 would need further decisions that this brief does not make.** It invents no lookback, no evidence standard and no persistence rule. The questions, by case:

| Case | B1's open question |
|---|---|
| A feature established in an older period, and evidenced as ended before E | Does an ended feature count as "established"? This needs a temporal boundary |
| A feature established at E, which the projection assumes will end later | Is a projected change admissible, and with what support? |
| A feature whose persistence is unknown | Is unknown persistence treated as present, or as undetermined? This needs an evidence standard |
| A claim existing at E | **Not a B1 question:** the claim requirements govern unconditionally |

**Recommendation (unapproved):** decide B first. Decide B1 or B2 separately, only after the questions above are answered. Until then, a projection that assumes away a historical feature stays an open question for that condition, not a pass.

## 4. Hypothetical decision table

**What the table shows:** hypothetical operational effects on the named requirement only. Research observations are retained regardless, and no row implies that any comparison passes.

| Hypothetical | Affected requirement and effect | Decision it depends on |
|---|---|---|
| **1.** A historical effective tax rate is cited as context for the projected τ; no historical M5 is computed | IS-2 and IS-3 are assessed on the branch's declared projection; whether the cited history meets C4 is not determined | **Unresolved:** use (iii) (§2) |
| **2.** A historical OCF − capex margin is entered as m, substituting for M5 | The substitution does not meet C4. The conversion conditions that the missing projected components leave unestablished are `UNKNOWN`; facts and failures established independently are kept as they are *(corrected at the decision, §6)* | **Settled** (C4, C1) |
| **3.** Historical data containing a listed feature (say, capitalized interest) is actually converted to M5 | That conversion is undefined; IS-4 `FAIL` for it | **Settled** (C4, §6.3) |
| **4.** A listed feature was established in an older period and is evidenced as ended before E; no conversion is used | Under A: depends on the undecided period. Under B: no effect on IS-1 to IS-6 from this fact alone | **Core choice;** under B1, also the temporal question |
| **5.** A feature present at E (say, lease items in OCF); the branch projects its end | IS-5's first clause, for the projection. The lease claim at E remains under IS-5's second clause, C5 and C6 | **Core choice and B1/B2,** with the projected-change question |
| **6.** Evidence for an unconditional claim requirement (IS-5's second clause) is missing, or conflicts | IS-5's second clause is `UNKNOWN`, with any conflict retained. This is **not** `CRITERION_OPEN`, whatever the scope choice | **Settled** (Acct §5.1); independent of this question |

## 5. The smallest owner decisions

Two parts, each separately approvable. Neither is approved.

**Part 1 (core scope; proposed AC-14):**

> **AC-14.** For implied-vs-underwritten comparisons:
> (1) IS-1 to IS-8 govern the underwriting branch's projected conversion to M5 under C4, and every actual conversion of filing data to M5. A feature listed in §6.3 that is present in data being converted makes that conversion undefined. A historical measure may not stand in for M5 without that conversion.
> (2) A historical feature listed in §6.3, used in no conversion, does not by itself make IS-1 to IS-6 `FAIL`.
> (3) The branch declares its projected treatment of every component C4 uses.
> (4) Whether historical information cited only to inform a declared projected component must itself meet C4's conditions is not decided by AC-14.
> (5) Unchanged and unconditional: IS-1's requirement that the issuer is a US GAAP filer; IS-5's requirement that no debt-like claim exists outside `NET_DEBT`'s debt representation; IS-9 to IS-11, IS-12C, IS-13C, IS-14 and IS-15; and C5 and C6. A claim existing at E is never removed by a forecast assumption.

**Part 2 (optional; proposed AC-15, a substantive restriction): choose B1 or B2.**
- **B1 needs its own definitions first:**
  - when a historical feature counts as established, including its relation to E;
  - the evidence standard for persistence;
  - whether, and how, a projected change of a feature present at E may be supported.
- **Until Part 2 is decided,** a declared projection that assumes away an established historical feature is an open question for the affected condition.

**Passages a later, separately authorized edit would amend (none is edited here):**
- **Acct §4:** IS-1 to IS-8, and "What current automated inputs can establish".
- **Acct §5:** C4, with a cross-reference.
- **`ENGINE_SPEC.md` §25.1:** the "Accounting basis" row, and the Evidence prerequisite naming "the flow items for IS-1 to IS-8 and IS-16".
- **Feasibility protocol §3.1,** and its matching §7.1 decision-table row.
- **`IMPLEMENTATION_PLAN.md` §10.14 and §10.16:** their descriptive "flow conditions" lists, if clarification is wanted.

**Still blocked after Part 1, and Part 2 if decided:**
- **No underwriting branch:** P2 is gated, so R-1, R-6, IS-7, IS-8 and IS-16 are unmet.
- **Records not authorized:** the P-8 records for IS-10, IS-11 and IS-12C.
- **Review needed:** debt-like claim classification.
- **Open criteria:**
  - the admissibility of use (iii);
  - QD-6, wherever needed;
  - borderline IS-14.
- **No price path:** no admissible price source or path.
- **The study and the build:**
  - the feasibility protocol's execution choices: reviewers, sources and budgets;
  - schemas, implementation and activation.

No comparison passes, and every gate stays as it is.

## 6. Owner decision (2026-10-26 UTC, bounded)

**Recorded** against reviewed head `9e7a3c4d7b7807b83c3ccb1c04e0b5146f6bc3e0`. §0 to §5 are preserved as proposed, apart from the hypothetical row 2 correction, which is marked in place.

**Approved:** Part 1, **AC-14**, exactly as drafted in §5, for implied-versus-underwritten comparisons only.

**Limits recorded with the approval:**
- **No FAIL, but no PASS either.** Historical presence of a §6.3 feature, used in no conversion, does not by itself establish `FAIL`. It does not establish `PASS`.
- **C4 still governs the branch.** The branch's projected M5 still requires C4 and its applicable conditions.
- **Historical conversions are unchanged.** Actual historical conversions remain subject to C4 and §6.3, and substituting another measure for M5 remains prohibited.
- **Issuer and claim requirements are unchanged.** They stay unconditional, and a forecast assumption cannot remove a claim existing at E.
- **Use (iii) is undecided.** Contextual historical evidence remains unresolved.
- **AC-15, B1 and B2 are not approved.** No lookback, persistence presumption or evidence standard is selected, and nothing permits assuming away an established feature.
- **Unresolved means unresolved.** Where those choices are needed to assess a condition, the condition stays unresolved and is never treated as satisfied.
- **Evidence is kept.** Already-identified evidence and disagreement remain retained.

**Three layers, kept distinct:**
- **Approved design:** AC-14.
- **Unresolved policy:** AC-15 (B1 or B2), and use (iii).
- **Absent implementation:** everything else. No code, schema or record exists.

**Not authorized:**
- incorporation into `ENGINE_SPEC.md`, the accounting RFC, the feasibility protocol or other authority documents (the §5 passage list remains future work);
- study execution, collection or model calls;
- records, schemas or implementation;
- activation, or any gate change.

**Not commissioned:** any work on AC-15 or use (iii).

**Still blocked:** everything listed at the end of §5. Every gate is unchanged.
