# Comparison Accounting Scope: Decision Brief

**Status: DECISION BRIEF — NO DECISION MADE.** 2026-10-26 UTC, drafted against `master` at `289a3756170a6e458b0b6c9f7fd3f69047420cc1`. Documentation only.
- **No authority document is edited.** The protocol and every frozen artifact are untouched.
- **Nothing is executed:** no study phase, collection, issuer classification, model call or record.
- **The recommendation (§3) and the proposed wording (§5) are unapproved.**
- **Gates: all unchanged.**

**The question.** Under the approved comparison contract, does a historical feature listed in [accounting RFC §6.3](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#63-conditional-reconciliation-is-1-to-is-8) exclude an R-6 comparison that performs no conversion of filing cash-flow data? [Feasibility protocol §3.1](COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md#31-is-1-to-is-6-what-the-provisions-establish-and-the-one-remaining-question) left this open (`CRITERION_OPEN`).

**Sources.** "Acct" is [`METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md`](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md). The approved decisions are [Acct §20](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#20-owner-decision-2026-10-22) (AC-1 to AC-13) and [Acct §21](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md#21-owner-decision-on-r-6-2026-10-22) (R-6 Alternative 1), both dated 2026-10-22. They are combined in [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc).

## 1. What is already settled

**Approved rules,** quoted from Acct §4 and §5 as approved by AC-1 and AC-2 (Acct §20.1):

| Layer | Approved text | Settled consequence |
|---|---|---|
| **The market side** | The reverse DCF uses `F_t = R_0 (1+g)^t · m`, the enterprise terminal, `NET_DEBT` and S (Acct §1.1; C2). Under R-6 it uses the branch's values for the two fixed parameters (Acct §21.1) | The comparison's own evaluation reads R₀ (revenue), `NET_DEBT`, `S_E^v` and the price, and **no cash-flow measure from filings** |
| **The branch's projected conversion** | C4: "The underwriting branch's M5 is computed from its own projected M1, Acq, `SBC_c`, I_p, I_r and τ, under IS-1 to IS-8 (§6.3)". IS-7 and IS-8 concern the branch's forecasts | **It applies whether or not any historical data is converted.** R-6 requires "one constant FCFF margin m, on approved measure M5". A margin on M5 must be computed under C4, so a directly entered m without its declared components does not meet C4. Its undeclared conditions are `UNKNOWN` (Acct §5.1: "A condition that was not assessed, or has no establishing record, is `UNKNOWN`") |
| **Conversions of filing data** | C4: the same equation, "with `SBC_x` standing in for `SBC_c` as a labelled proxy, is the only permitted conversion of filing data". §6.3: for the listed features, "the conversion is not defined … and the basis is unresolved" | **Wherever filing data is converted, a listed feature present in that data makes the conversion undefined.** The listed features are NOLs and deferred taxes; interest-limitation rules; multiple tax jurisdictions; IFRS classification; capitalized or PIK interest; leases, factoring and supplier finance; divestitures and other investing flows; and SBC tax deductions measured at vesting or exercise |
| **Issuer attributes and claims at E** | IS-1: "US GAAP filer". IS-5, second clause: "No debt-like claim exists outside `NET_DEBT`'s debt representation". §7.1: leases, preferred stock, non-controlling interests, pensions, NOL tax assets, equity-method investees and convertibles are "outside the initial scope (IS-5, IS-11)". Also IS-9 to IS-11, IS-12C, IS-13C, IS-14, IS-15, C5 and C6 | **These are unconditional.** They hold whether or not any cash-flow conversion is used. Whether a particular item is debt-like is a classification that needs review; this brief does not decide it |

**What is not settled.** The approved wording points both ways:
- **Toward the branch's conversion:** C4 places IS-1 to IS-8 inside it ("under IS-1 to IS-8"), and IS-3 says "positive in every year", which fits forecast years.
- **Toward historical evidence:**
  - Acct §4 says "no input the engine ingests can establish IS-1 to IS-8 … for any issuer", and that a comparison "needs … authorized data acquisition, for the flow items".
  - §25.1's prerequisites list "the flow items for IS-1 to IS-8 and IS-16" under **Evidence**.
  - §6.3 begins "Under IS-1 to IS-6, reported OCF − capex decomposes as …".

No approved text says whether a historical feature in the §6.3 list, not used in any conversion, fails IS-1 to IS-6.

## 2. The precise unresolved boundary

**What "no conversion of filing data" would mean.** No historical cash-flow figure is transformed toward M5 for use in the comparison, whether as an input or as declared support for a branch parameter. The historical cash-flow figures include OCF, capex, Acq, interest, taxes and `SBC_x`.
- **Not a conversion:** R₀, `NET_DEBT`, `S_E^v` and the price are read under their own rules.
- **Still a conversion:** historical figures used to **calibrate or support** an assumption. Examples are a historical OCF − capex margin cited as the basis for m, or a historical tax rate cited as the basis for τ. C4 governs these, so a listed feature in those data makes that support undefined.

**Three things must not bypass C4 or another condition:**
- **A directly entered margin.** The branch must still declare the projected components C4 uses (M1, Acq, `SBC_c`, I_p, I_r, τ), and IS-1 to IS-8 still apply to them.
- **An assumed absence of a feature.** If the branch projects "no leases in OCF" or "no deferred taxes" for an issuer whose eligible historical evidence establishes them, that is a projection choice, not a fact. It must be declared, never inferred from silence, and its admissibility is the sub-question in §3, Option B.
- **The claims side.** A listed feature that is also a claim at E (leases, NOL tax assets, preferred stock, non-controlling interests and the like; Acct §7.1) is governed unconditionally by IS-5's second clause, IS-11, C5 and C6. Resolving the flow question does not resolve these.

## 3. Options and consequences

| | **A. Issuer-wide exclusions** | **B. Conversion-scoped, with unconditional issuer and claim requirements** | **C. Leave unresolved** |
|---|---|---|---|
| **Rule** | A §6.3 feature established in the issuer's historical filings makes the corresponding IS-1 to IS-6 condition `FAIL`, whether or not any conversion is used | IS-1 to IS-8 govern the conversions actually used: always the branch's projection (C4), and any filing-data conversion, including calibration support. The issuer attributes and claims of §1 apply unconditionally. A historical feature used in no conversion does not by itself fail IS-1 to IS-6 | No rule. The features stay `CRITERION_OPEN` |
| **Evidence required** | Historical evidence for every listed feature, plus a **lookback period**, which no text defines and so would need deciding | The branch's declared projected components and treatments; historical evidence only for conversions actually used, for claims at E, and for the Option B sub-question | Unchanged; nothing can be classified |
| **The feasibility study** | §6.3 features become exclusion candidates (with the protocol's §4.2 review) once the lookback is fixed | The features are recorded only where a conversion or claim uses them. The flow conditions remain `ASSUMPTION_ABSENT` while no branch exists | The §3.1 rows stay `CRITERION_OPEN` |
| **Wording** | **Changes** it. IS-1 to IS-6 would become issuer-wide historical tests, adding a lookback criterion and departing from C4's placement | **Clarifies** C4 and IS-1 to IS-8. It requires amending the descriptive passages that present IS-1 to IS-8 as historical "flow items" (§5) | None |
| **Risks** | It excludes on features that no comparison input uses; the lookback choice is new methodology | A projection could assume away a real feature; that is what the sub-question addresses | The study and any later implementation stay blocked on this point |

**The sub-question within Option B: assumed absence of an established feature.**
- **B1 (conservative):** a branch projection that assumes away a feature established in eligible historical evidence leaves the affected condition `UNKNOWN`, until a later owner decision approves such an assumption.
- **B2:** it is permitted as a declared, labelled assumption.

**Recommendation (unapproved):** Option B with B1.
- **Why B:** it follows C4's own placement of IS-1 to IS-8. It keeps the claim and issuer requirements unconditional. It does not exclude on data that no input uses.
- **Why B1:** it prevents a projection from silently assuming away a feature the issuer has.

No coverage estimate is made.

## 4. Hypothetical decision table

Each row shows only the condition, or open question, that this issue affects. Resolving it never makes a comparison valid: every other condition, R-1, R-6 and every prerequisite still apply.

| Hypothetical | A | B (with B1) | C |
|---|---|---|---|
| **1.** A listed feature (say, deferred taxes) is established historically. No historical conversion is used; the branch declares a tax case satisfying IS-2 and IS-3 | IS-3 `FAIL` | IS-3 is assessed on the branch's declared projection. If that projection assumes deferred taxes away, IS-3 is `UNKNOWN` (B1) | IS-3 `CRITERION_OPEN` |
| **2.** The same feature is in historical data actually converted, for example a historical margin cited as support for m | IS-3 `FAIL` for that conversion; the support is undefined (§6.3) | Same | Same: settled by C4 and §6.3 |
| **3.** The branch's projected conversion is incompatible, for example capitalized interest, or lease items in projected OCF | IS-4 or IS-5 (first clause) `FAIL` | Same | Same: settled by C4 |
| **4.** A debt-like claim outside `NET_DEBT`'s representation is established at E | IS-5 (second clause) `FAIL` | Same | Same: an unconditional claim requirement. Whether the item is debt-like needs review |
| **5.** Evidence is missing, or conflicts | The affected condition is `UNKNOWN`; a conflict is kept as recorded disagreement, never resolved into `PASS` | `UNKNOWN` only where the evidence is needed: a conversion used, a claim at E, or B1 | `CRITERION_OPEN` |

## 5. The smallest owner decision

**Proposed wording (unapproved), as AC-14 for implied-vs-underwritten comparisons only:**

> **AC-14.** (1) IS-1 to IS-8 govern every conversion to M5 that the comparison or its underwriting branch uses: always the branch's projected conversion under C4, and any conversion of filing data, including historical figures used to calibrate or support a branch assumption. A feature listed in §6.3 that is present in data being converted makes that conversion undefined.
> (2) Where no filing data is converted, a historical feature listed in §6.3 does not by itself make IS-1 to IS-6 `FAIL`. The branch declares its projected treatment of every component C4 uses. A projection that assumes away a feature established in eligible historical evidence leaves the affected condition `UNKNOWN`, unless a later owner decision approves that assumption.
> (3) Unchanged and unconditional: IS-1's requirement that the issuer is a US GAAP filer; IS-5's requirement that no debt-like claim exists outside `NET_DEBT`'s debt representation; IS-9 to IS-11, IS-12C, IS-13C, IS-14 and IS-15; and C5 and C6.

**Passages that would later need amendment.** None is edited here, and each needs its own authorization:
- **Acct §4:** a dated note at IS-1 to IS-8, and at "What current automated inputs can establish", which ties evidence for IS-1 to IS-8 to data acquisition for "flow items".
- **Acct §5, C4:** a cross-reference to AC-14.
- **`ENGINE_SPEC.md` §25.1:** the "Accounting basis" row, and the **Evidence** prerequisite naming "the flow items for IS-1 to IS-8 and IS-16".
- **Feasibility protocol §3.1:** the `CRITERION_OPEN` treatment of §6.3 features, and the matching §7.1 decision-table row.
- **`IMPLEMENTATION_PLAN.md` §10.14 and §10.16:** their descriptive "flow conditions IS-1 to IS-8 and IS-16" lists, if clarification is wanted.

**Still blocked after this decision.** Every comparison remains blocked by:
- **No underwriting branch:** P2 is gated, so R-1, R-6, IS-7, IS-8 and IS-16 are unmet.
- **Records not authorized:** the P-8 records for IS-10, IS-11 and IS-12C.
- **Review needed:** debt-like claim classification under IS-5.
- **Open criteria:**
  - QD-6, wherever needed;
  - what counts as "eligible historical evidence" of a feature for B1, including its period;
  - borderline IS-14.
- **No price path:** no admissible price source or path.
- **The study and the build:**
  - the feasibility protocol's unassigned execution choices: reviewers, sources and budgets;
  - schemas, implementation and activation.

Those remain separate pending tasks. No comparison passes, and every gate stays as it is.
