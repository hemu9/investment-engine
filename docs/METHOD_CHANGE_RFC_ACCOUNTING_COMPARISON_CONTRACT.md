# METHOD CHANGE RFC — Accounting Contract for Implied-vs-Underwritten Comparisons (K10, K11; K12 dependency)

**Status:** **APPROVED IN PART, bounded, by the owner on 2026-10-22 (§20), with R-6 approved later the same day (§21)**. Reviewed heads: `ad46778bdfd540aeddbbfad077e947e0654c1c79` for §20, and `be7df8bccfadc9e06e74b12cbb72847ddc25ac26` for §21.
- **Merged as documentation, with the owner's authorization:** PR #39, head `ed2e7c6`, merged into `master` as `7a3caf8` on 2026-10-22 UTC (§22). Merging records the approvals. It does not make the accounting contract operational and does not close Q4 or Q5.
- **Approved:**
  - AC-1 to AC-6, including SBC-2;
  - AC-8;
  - AC-9;
  - AC-10, strictly within IS-18a to IS-18f;
  - AC-11 and AC-12;
  - AC-13;
  - **R-6, Alternative 1**: the constant-parameter form, with no fitting or transformation of a varying path (§21).
- **Undecided:** AC-7 and R-2 to R-5. R-6 was undecided at the first decision (§20.3) and is now approved (§21).
- **Comparisons:** an approved R-6 definition now exists, but a branch must actually satisfy it, along with IS-1 to IS-16 and R-1 (§21.3). Real comparisons remain blocked by their unmet prerequisites.
- **What the approval does not establish:** general equivalence, real-data coverage or operational readiness.
- **What it does not authorize:** D7 reconciliation, broader financing or award treatments, Q2 or U6 changes, data acquisition, schemas, implementation or activation.
- **Q4 and Q5** are resolved only to the extent of these bounded decisions.
- **Comparisons at the first decision (§20, preserved):** R-6 was undefined, so every comparison remained `NOT_COMPARABLE` until R-6 and every other prerequisite were satisfied.
- **Preserved as proposed at Revision 4:** the status at proposal, the revision history, the decision table, §1 to §19 and Appendices A and B. Their "proposed", "unapproved" and "requires approval" wording describes the contract as it was proposed.
- **Current contract (incorporated 2026-10-24 UTC, at the owner's request; no new decision):** [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc) states how §20 and §21 combine with the later, separately approved share-denominator decisions (QD-1 to QD-5, QD-8 to QD-10; [share-denominator RFC §9](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#9-owner-decision-2026-10-23-utc-bounded-documentation-only), 2026-10-23) and the narrow valuation-time contract (NC-1 to NC-4; [valuation-time RFC §10](METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md#10-owner-decision-2026-10-23-utc-bounded-documentation-only), 2026-10-23). Dated notes mark in place where those decisions change this RFC's approved text for comparisons: IS-12, IS-13, "Which outcome each condition governs" and §10.4. §20.2's statement that incorporation was unauthorized describes its own date. The text above and below is otherwise unchanged.

**Status at proposal (Revision 4, preserved):** **PROPOSED — UNAPPROVED.** Revision 4, 2026-10-22 UTC (author's clock). A documentation proposal only.
- **Revision history.**
  - **Revision 1** (`97ee785`, draft PR #39) is preserved in git.
  - **Revision 2** (`bd5b49f`) addresses four owner findings on Revision 1. Each now has a deterministic check (Appendix A12):
    1. Grants after year N were omitted from P2's terminal value (§9.6). *Interpretation corrected in Revision 3:* the adopted formula lacks an explicit SBC/yield reconciliation, and A4b shows one inconsistent calibration rather than a necessary omission (§18).
    2. Cash issuance in P2-S had no source in the unchanged cash identity (§9.7).
    3. Future grants were unrestricted (§9.8).
    4. Acquired revenue was tied to the year of acquisition spending (§6.4).

    It also qualifies the §9.4 "closed form", separates accounting-basis checks from return-model assumptions (§5.2), and lists the changed conclusions in §17. Every Revision 1 numerical example is retained unchanged.
  - **Revision 3** (`bee6847`) makes three bounded corrections. Its checks are appended in Appendix A16; A7 and A12 are unchanged.
    1. T1's derivation conditions become enforceable sub-conditions IS-18a to IS-18e. A counterexample and a control are added (§9.6, A13).
    2. The claim that the adopted terminal necessarily omits SBC is corrected. T1 is now presented as a proposed explicit convention (§9.6, A14).
    3. The comparison outcome rules are completed, including a deterministic decision table (§5.1, A15).

    AC-7, Q2 and R-6 are not resolved. Changed conclusions are listed in §18.
  - **Revision 4** makes one narrow correction: post-N buyback prices.
    - T1's derivation `y_post = k − g_T` also needs post-N buybacks to be zero or to execute at model value under the declared valuation convention. This is new sub-condition IS-18f (§9.6).
    - The counterexample and the fair-value control are in A17, and the checks are appended in A18.
    - A7, A12 and A16 are unchanged.
    - No general buyback model is introduced, and R-6 and the other price conventions are not resolved. See §19.
- **Nothing in this RFC is approved.** The owner authorized the documentation work. They did not approve the methodology, data, schema, implementation or activation it describes.
- **Nothing is changed by this document:**
  - no adopted methodology;
  - not [`ENGINE_SPEC.md`](ENGINE_SPEC.md) or [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md);
  - no approval record, production code, test, schema, `NET_DEBT` definition or stored record.

  Every "would amend" below is a proposal. The text it names stays in force until a separate owner decision.
- **Base:** master `018a971` (the merge of #38).
- **Unchanged status:**
  - outputs remain `SHADOW_ONLY`;
  - TTM valuation stays disabled ([`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) §3);
  - `methodology_v2.5` is inactive;
  - Q2–Q6 remain open;
  - the S0 gate is not passed.
- **Primary-source disclosure.** The FASB Accounting Standards Codification could not be read: `asc.fasb.org` returned HTTP 403. No statement here relies on ASC 230, 260 or 718 text, and none of this RFC's rules is presented as established by a standard. No IFRS guidance is used; the scope is US GAAP filers (IS-1).
- **Secondary references read:** A. Damodaran, *Management Options* (`pages.stern.nyu.edu/~adamodar/New_Home_Page/valquestions/mgtoption.htm`); *The Little Book of Valuation*, cash-flow chapter (`…/littlebook/cashflows.htm`); *Employee Stock Options (ESOPs) and Restricted Stock: Valuation Effects and Consequences* (2005, `…/pdfiles/papers/esops.pdf`). They are cited for valuation reasoning only, not as accounting standards.
- **Synthetic arithmetic only.** No issuer or market data was collected. No engine evaluation was run and no claim was created.

## Decision table

| # | Proposal | Type |
|---|---|---|
| AC-1 | Reverse DCF on an enterprise basis: FCFF after the economic cost of future SBC, an enterprise-level rate, `NET_DEBT` plus separately evidenced bridge lines (§5 C2, C6) | Expectations methodology (§77), requires approval |
| AC-2 | Cash-flow measures and the conditional reconciliation, with acquisition spending kept separate from ordinary reinvestment. Payment timing is kept separate from inclusion of the acquired operations (§6), under initial-scope conditions IS-1 to IS-18 (§4) | Methodology, requires approval |
| AC-3 | Claims rule: no economic entitlement or obligation counted twice, none omitted without being recorded (§7) | Methodology, requires approval |
| AC-4 | Cash eligibility is separate from N2 validation. `NET_DEBT` is used unchanged only when an authorized source-grounded record establishes eligibility (§7.2) | Methodology, requires approval. **Does not** change `NET_DEBT` or N2 |
| AC-5 | Existing awards that are not resolved are excluded from the initial comparable scope (§8) | Methodology (scope), requires approval |
| AC-6 | SBC: one economic-cost primitive `SBC_c`; alternative SBC-2 (cost in the reverse DCF, derived dilution in P2) recommended over SBC-1 (§9) | Methodology; amends adopted P2 text (§12), requires approval |
| AC-7 | P2 grant-share and buyback price assumptions (§9.4) | **Open.** No convention is recommended for approval in this revision |
| AC-8 | K5 replacement wording; growth-only is never a substitute for basis consistency (§11) | Amends adopted P2/K5 text, requires approval |
| AC-9 | Outcome rules O-1 to O-4 (§5.1). Every non-success comparison is `NOT_COMPARABLE`, recording its accounting, assumption and R-6 reasons separately; the identifiability state passes through unchanged. Alternative in §7.3 | Methodology (affects what a human sees), requires approval |
| AC-10 | P2 terminal value: T1, `(FCF_{N+1} − SBC_c,N+1) / y_post`, as a proposed explicit convention. The model projects no additional shares after N, and T1 is restricted to its derivation conditions IS-18a to IS-18f (§9.6) | Amends adopted P2 terminal text (§12), requires approval |
| AC-11 | Cash issuance excluded from this RFC's scope: `E_t = 0` (IS-17). No financing-identity amendment is proposed (§9.7) | Methodology (scope), requires approval |
| AC-12 | Future grants restricted to fully vested, unrestricted common shares issued at grant (IS-16). Any other or unknown terms fail IS-16 (§9.8) | Methodology (scope), requires approval |
| AC-13 | Return-model assumptions R-1 to R-6 are named and kept separate from accounting-basis checks (§5.2). R-2 to R-6 have no recommended value | **Open.** Naming them is proposed; choosing them is not |

## 1. Problem and current behavior

The practical question is what our financial assumptions must mean so that the underwriting case and the market-implied case can be compared without mixing accounting bases or counting a cost twice.

### 1.1 What the code does (master `018a971`)

1. **The reverse DCF** (`src/investment_engine/expectations/reverse_dcf.py:503`, `_implied_price_per_share`) computes:

   ```text
   F_t     = R_0 (1 + g)^t · m                     t = 1..N
   EV      = Σ_{t=1..N} F_t/(1 + r)^t + [F_N (1 + g_T)/(r − g_T)]/(1 + r)^N
   P       = (EV − NET_DEBT) / S
   ```

   `m` (`fixed_fcf_margin`) and `r` (`discount_rate`) are caller-supplied scalars. `ReverseDCFAssumptions` (`reverse_dcf.py:366`) defines no basis for either.
2. **The denominator** `S` is `DILUTED_SHARES_OUTSTANDING`, a fiscal-period weighted average (`market_data.py:262`). There is no SBC term and no future dilution.
3. **`NET_DEBT`** is a complete us-gaap debt representation (R1–R3, `net_debt_components.py:69`) minus cash, where cash follows a priority (`net_debt_components.py:75-76`):
   - `CashAndCashEquivalentsAtCarryingValue`;
   - then its variant including discontinued operations.

   "Restricted-cash-inclusive concepts are deliberately not used."
4. **Ingested financial concepts** (`market_data.py:247-280`): revenue, weighted-average diluted shares, debt components, and cash and equivalents. OCF, capex, acquisition spending, interest, taxes, SBC, award disclosures and period-end share counts are **not** ingested.
5. **`ExpectationsGap`** (`expectations_gap.py:130`) stores no basis fields. `internal_base_case` is always `None` (`reverse_dcf.py:2139`), so no implied-vs-underwritten comparison is computed today. P2's forward underwriting is not implemented (gated S2).

### 1.2 Existing text and its status

| Text | Where | Status |
|---|---|---|
| D3: "FCF = OCF − capex, with SBC modelled separately as a shareholder cost" | Quality-first RFC, owner decision record | Approved; v2.5 inactive |
| SBC metric definition: "through dilution (P2), or an equivalent consistent treatment, never both" | Quality-first RFC line 137 | Approved; v2.5 inactive |
| P2 cash-flow identity, terminal value on an equity basis, "Implied vs underwritten" (K5) | Quality-first RFC P2, lines 213-232 | Approved; v2.5 inactive |
| K10, K11, K12 | Quality-first RFC lines 463-465 | **Proposed**, not accepted (PR #13 merged without accepting them) |
| Q4 (K10) and Q5 (K11) recommendations | `S0_DECISION_REQUEST.md` §4, §5 | Pending; Q4 and Q5 open |
| Q2 share-proxy diagnostic rules | `S0_DECISION_REQUEST.md` §2.2 | Pending; Q2 open |
| N2 cash policy A | N2 RFC §3.13, N2-H | Approved 2026-10-13, for its stated scope only |

## 2. Constraints this RFC keeps

- **Unchanged text:** D3's definition of FCF, the RFC's SBC metric definition, P2's cash identity, D7, U6, `NET_DEBT`, and N2 cash policy A.
- **Point-in-time semantics:** `RESEARCH_AS_OF(T)` (IS-15). Uncertain availability is treated conservatively.
- **No fabricated values:** missing inputs remain missing and produce unresolved outcomes.
- **No materiality thresholds** are proposed before diagnostics exist.

## 3. Symbols

All flows are for fiscal year t and fall at year end unless stated.

```text
R_t       revenue
EBIT_pre  operating income before share-based compensation expense, excluding interest income and expense
SBC_x     recognized share-based compensation expense (a non-cash add-back in OCF)
SBC_c     economic cost of equity awards granted after the valuation date (future grants only),
          measured at grant-date fair value; a branch assumption, never cash
Reinv     ordinary reinvestment = capex − D&A + Δ(non-cash working capital); EXCLUDES acquisitions
Acq       acquisition spending: cash paid for acquired businesses, net of cash acquired
I_p       interest paid
I_r       interest received on cash counted in the bridge
τ         the single tax rate of IS-2
T         cash income taxes
NB        net borrowing = new borrowing − repayment
Div, BB   dividends; buyback cash
ΔXC       change in excess cash
S_t       shares at the end of year t, after that year's transactions
P^g_t     grant conversion price: the per-share price at which a grant's value becomes a number of shares
P^bb_t    buyback execution price
P^e_t     issue price of other share issuance for cash (unused: E_t = 0 under IS-17)
E_t       shares issued for cash; required to be 0 in this RFC (IS-17)
B_t, G_t  shares retired by buybacks; shares issued for future grants
V_t       model valuation of one share at t under a stated discount rate k (a valuation convention, not a transaction price)
W_t       model value of all shares outstanding after the year-t grant (§9.4)
k         the discount rate used only to compute V_t and W_t
TV_N      P2 terminal equity value at N for the S_N shares outstanding after the year-N grant
y_post    exit equity FCF yield, declared on FCF after the economic cost of future grants (§9.6)
```

## 4. Initial-scope conditions

Each output is in scope only if every condition that governs it holds (§5.1). Each condition is identified so that a record can name the ones that failed. These are **accounting-basis checks**; the return-model assumptions are listed separately (§5.2).

- **IS-1.** US GAAP filer. Interest paid and interest received are classified in operating cash flow.
- **IS-2.** One rate τ applies to operating taxes and to the interest tax shield, and taxes are paid in cash in the year incurred.
- **IS-3.** Taxable income equals pre-tax book income and is positive in every year. Interest is fully deductible in the same year. There are no NOLs, no interest-deduction limits and no deferred taxes.
- **IS-4.** Interest paid equals interest expense. There is no capitalized interest, PIK interest or amortization difference.
- **IS-5.** Operating cash flow contains no lease, factoring, supplier-finance or other financing-like items. No debt-like claim exists outside `NET_DEBT`'s debt representation.
- **IS-6.** Investing cash flows consist only of capex and Acq. There are no divestiture proceeds, purchases or sales of investments, or other investing items.
- **IS-7.** For each forecast acquisition, the branch states two things:
  - the closing year, from which the acquired business's revenue and operating flows are included in R and in OCF, in **every** later year;
  - the year or years and amounts in which the purchase price is paid, which enter only as `Acq_t` in those years.

  Payment timing and operating inclusion are stated separately (§6.4). A missing closing year or payment schedule fails IS-7.
- **IS-8.** Forecast `SBC_x = SBC_c` in every year, and its tax deduction is τ·SBC_c in the same year (consistent with IS-3). `SBC_c` covers future grants only.
  - *(Comparison-only clarification, AC-14, approved 2026-10-26 UTC and incorporated 2026-10-27; [accounting-scope brief §5–§6](COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-26-utc-bounded).)* For comparison outcomes only:
    - IS-1 to IS-8 govern the branch's projected conversion to M5 under C4, and every actual conversion of filing data to M5.
    - A historical §6.3 feature used in no conversion does not by itself make IS-1 to IS-6 `FAIL`. Nor does it establish `PASS`.
    - IS-1's "US GAAP filer" and IS-5's second clause remain unconditional, and no forecast removes a claim existing at E.
    - AC-15 (B1/B2) and contextual historical evidence remain undecided.
    - The wording above, and P2's per-share return and standalone valuation, are unchanged.
  - *(Comparison-only amendment, 2026-10-28: CP-1, AC-15 B3 with S-1a, U-1 and U-2 X1, approved and incorporated the same day; [forecast-assumptions brief §8](COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md#8-owner-decision-2026-10-28-utc-bounded).)* The AC-14 note's "AC-15 … remain undecided" describes its own date. For comparison outcomes only:
    - a declared projection may assume a historical feature's item absent only under B3, with S-1a evidence of that specific item's absence at E;
    - where a projection assumes absent an item whose presence at E is established, the affected condition is `UNKNOWN`, because S-2 is deferred. The item's established presence is kept as such;
    - where the item's state at E is unknown or conflicting, the affected condition is `UNKNOWN`;
    - an independently established `FAIL`, and every additional reason, are preserved;
    - S-1a is not a general requirement for every zero or absent projected quantity;
    - IS-1 to IS-8 are checked in every forecast year.
- **IS-9.** `NET_DEBT` is SOLVED under the N2 contract at the snapshot date, and the stored evidence identifies the cash member as `CASH_AND_EQUIVALENTS`. Debt is at carrying value, labelled as such.
- **IS-10.** Cash eligibility (§7.2) is established by an authorized, source-grounded record, and I_r on bridge cash is excluded from FCFF.
- **IS-11.** An authorized, source-grounded record establishes that no share-based awards and no other potentially dilutive instruments (options, warrants, convertibles, contingently issuable shares) are outstanding at the snapshot date (§8).
- **IS-12.** There is a single class of common stock, and counts are split-consistent across the averaging period and the snapshot.
  - *Amendment for comparisons (incorporated 2026-10-24 UTC; approved 2026-10-23 as AM-3 under QD-2, share-denominator RFC §9.1 and §9.4):* for comparison outcomes (O-1/O-2) only, IS-12 is read as **IS-12C**: a single class of common stock, established by an authorized, source-grounded record. The averaging-period split clause does not apply to comparisons; IS-13Ce governs split compatibility. IS-12 is unchanged for P2's per-share return.
- **IS-13.** Both sides use the same adopted U6 denominator proxy, and the share element is resolved only as §10.4 allows.
  - *Amendment for comparisons (incorporated 2026-10-24 UTC; approved 2026-10-23 as AM-1 under QD-1 and QD-2, share-denominator RFC §9.1 and §9.4):* for comparison outcomes only, IS-13 is replaced by **IS-13C** (share-denominator RFC §3.1). The share-claim measure is the verified count `S_E^v` at the snapshot date, and the weighted-average proxy is never used, labelled or not. At d = E, IS-13Cf is `PASS` with the reason `EMPTY_WINDOW` (NC-2, valuation-time RFC §10.1). IS-13 is unchanged for P2's per-share return.
- **IS-14.** The issuer is non-financial. For banks, insurers and brokers, debt and cash are operating items.
  - *(Comparison-only amendment, 2026-10-28: C-U, C-D, C-R and bounded O1, approved and incorporated the same day; [IS-14 brief §6](COMPARISON_IS14_FINANCIAL_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-28-utc-bounded).)* For comparison outcomes only:
    - IS-14 is assessed on the priced issuer's consolidated group, as presented in eligible filings, as the state at E, from evidence public by T;
    - every applicable reason and relevant disagreement is retained;
    - an unestablished classification is `UNKNOWN` under §5.1;
    - where an unresolved mixed-group or borderline criterion is needed to determine IS-14, the condition stays `UNKNOWN` with that reason; this never overrides an independently established exclusion.

    The sentence above and its original scope, standalone valuation and P2's per-share return are unchanged. No classification standard is adopted.
- **IS-15.** Every input on both sides is read under `RESEARCH_AS_OF(T)`. Every manual record cites sources publicly available by T, with conservative availability bounds.
- **IS-16.** Every future grant with `SBC_c,t > 0` meets all of the following:
  - it is fully vested at grant, unrestricted common stock;
  - it is settled by issuing new common shares at grant;
  - it has no exercise price;
  - it has no service, performance or market condition;
  - it carries no forfeiture;
  - it has no cash or choice settlement;
  - it is granted at year end, after the dividend record date (§9.8).

  Options, deferred-vesting awards, cash-settled awards, any other instrument, and undeclared terms all fail IS-16. No award-valuation model is introduced.
- **IS-17.** No shares are issued for cash in any projected year (`E_t = 0`), including from option exercise (§9.7).
- **IS-18.** P2's terminal value uses T1, and only within its derivation conditions (§9.6). Each sub-condition is named separately in a return outcome; an undeclared item fails its sub-condition.
  - **IS-18a.** The numerator is `FCF_{N+1} − SBC_c,N+1`, and `y_post` is declared on that post-SBC basis.
  - **IS-18b.** After N, the projection has no acquisition spending, net borrowing, change in excess cash or cash issuance. Distributions therefore equal FCF under M2. A branch whose post-N flows need any of these fails IS-18b; no general terminal cash-flow reconciliation is proposed.
  - **IS-18c.** One constant growth rate `g_T` of post-SBC FCF after N is declared.
  - **IS-18d.** Post-N grants are IS-16 instruments whose `SBC_c` equals the value transferred, the fair-value conversion used in the derivation. The branch declares that valuation convention: model value per share at the declared rate k (R-2). An undeclared convention is `UNKNOWN`.
  - **IS-18e.** The model projects no additional shares after N, and post-N grant costs are aggregated in the numerator. This is a modelling convention. It does not assert that the issuer stops granting awards or issuing shares.
  - **IS-18f.** Post-N buybacks are either zero, or assumed to execute at model value per share under the same declared valuation convention as IS-18d.
    - **This is a model assumption, never an observed fact.**
    - **`UNKNOWN`:** post-N buybacks are non-zero and their price convention is undeclared, or IS-18d's convention is undeclared.
    - **`FAIL`:** a different price convention is declared, for example a buyback price other than model value or a different valuation convention.

    Either way, the T1 derivation cannot be relied on, and the return is O-4 naming IS-18f (§9.6, A17). This does not invalidate an exit yield calibrated by other means (R-3); it removes this RFC's derivation as support for one.

**Which outcome each condition governs:**
- **Comparison (§5.1):** IS-1 to IS-16.
  - *Amendment (incorporated 2026-10-24 UTC; approved 2026-10-23 as AM-4 under QD-2, share-denominator RFC §9.1 and §9.4):* IS-1 to IS-11, IS-12C, IS-13C and IS-14 to IS-16, with the comparison snapshot SN-C and the ordering E ≤ d ≤ T. Under NC-1 (valuation-time RFC §10.1, approved 2026-10-23), the comparison is defined only at d = E, and d > E is refused under NC-4.
- **P2 per-share return (§5.1):** IS-1 to IS-18 together.

**What current automated inputs can establish.** This follows from the definitions in §1.1.4 and was not measured: no input the engine ingests can establish IS-1 to IS-8, IS-10 to IS-12 or IS-16 for any issuer. Under this RFC, a basis-consistent comparison therefore needs one of two things:
- authorized data acquisition, for the flow items;
- authorized, source-grounded manual records, for cash eligibility, awards and share classes.

Neither is authorized by this document.

*(Comparison-only clarification, AC-14, approved 2026-10-26 UTC and incorporated 2026-10-27; [accounting-scope brief §5–§6](COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-26-utc-bounded).)* For comparisons, the flow-item evidence above is needed only for the conversions actually used. The branch's projected components are declarations, not acquired data. Issuer attributes and claims at E still need authorized records.

*(Comparison-only amendment, 2026-10-28: CP-1, AC-15 B3 with S-1a, U-1 and U-2 X1, approved and incorporated the same day; [forecast-assumptions brief §8](COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md#8-owner-decision-2026-10-28-utc-bounded).)* Comparisons also need S-1a evidence wherever a projection assumes a historical feature absent under AC-15 B3, and recorded provenance for the projected m, M5 and supported components (U-1, X1).

## 5. Proposed contract

- **C1. Declared basis.** Both sides of a comparison declare the same:
  - cash-flow measure (§6, M5);
  - discount-rate basis;
  - tax case;
  - claims bridge;
  - SBC treatment;
  - share-claim measure.

  Where the two sides are stated on different bases, a recorded conversion is used, and every one of its conditions must be met.
- **C2. Reverse DCF.**
  - **Margin:** `m` is the FCFF margin M5/R (after acquisitions, after `SBC_c`, before financing).
  - **Rate:** `r` is an enterprise-level rate in which the interest tax shield is counted once.
  - **Revenue:** the revenue path includes an acquired business's revenue in every year from its closing year. The purchase price enters only as `Acq_t`, in the year or years it is paid (IS-7, §6.4).
  - **Denominator:** existing claims only (§8, §10). No future-grant dilution.
- **C3. Underwriting.** P2's cash identity is unchanged (§6, M2), with no cash issuance (IS-17). SBC follows §9, and the terminal value follows T1 (§9.6).
- **C4. Conversion.** The underwriting branch's M5 is computed from its own projected M1, Acq, `SBC_c`, I_p, I_r and τ, under IS-1 to IS-8 (§6.3). The same equation, with `SBC_x` standing in for `SBC_c` as a labelled proxy, is the only permitted conversion of filing data.
  - *(Comparison-only clarification, AC-14, approved 2026-10-26 UTC and incorporated 2026-10-27; [accounting-scope brief §5–§6](COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md#6-owner-decision-2026-10-26-utc-bounded).)* C4 governs the branch's projected M5 even when no filing data is converted, and a historical measure may not stand in for M5 without the C4 conversion.
  - *(Comparison-only amendment, 2026-10-28: CP-1, AC-15 B3 with S-1a, U-1 and U-2 X1, approved and incorporated the same day; [forecast-assumptions brief §8](COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md#8-owner-decision-2026-10-28-utc-bounded).)* U-1: H, P and S are distinct.
    - Under X1, a historical measure may inform a projected C4 component, including by formula; the component then goes through P.
    - Directly adopting a non-H historical margin or M5 target, or back-solving components to reproduce one, is substitution, and performing P does not cure it.
    - Numerical equality alone is not substitution; recorded provenance governs. With provenance missing, the classification stays unresolved and permission is not established.
    - Under X1, a relevant §6.3 feature in the cited data is disclosed. An attributed source claim with an unresolved basis must be disclosed as such, attributed with its source, economic date and publication bound, and recorded as an unestablished measurement. It never sets m or M5, and is never recorded as an established historical M5.
    - X1 validates no measurement or conversion, permits no substitution, and does not override AC-15.
- **C5. Claims rule.** No economic entitlement or obligation is counted twice, and none is omitted without being recorded as unresolved. A balance and the flows it generates are treated together (§7.1).
- **C6. Bridge.** Equity value = EV − `NET_DEBT` ± separately evidenced adjustment lines. An adjustment line never edits `NET_DEBT`.
- **C7. Point in time.** IS-15.
- **C8. Outcomes.** Per §5.1 (AC-9).
- **C9. Comparison variable.** Per §11.

### 5.1 Outcomes

**Condition status.** Each condition is `PASS`, `FAIL` or `UNKNOWN`. A condition that was not assessed, or has no establishing record, is `UNKNOWN`. Only `PASS` satisfies a condition.

**O-1. Comparison basis-consistent.** All of the following hold:
- every condition IS-1 to IS-16 is `PASS`;
- R-6 has an approved definition;
- R-1 and R-6 are stated.

*(Comparison-only amendment, 2026-10-28: CP-1, AC-15 B3 with S-1a, U-1 and U-2 X1, approved and incorporated the same day; [forecast-assumptions brief §8](COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md#8-owner-decision-2026-10-28-utc-bounded).)* CP-1: within these outcomes, accounting-consistency and permission findings are recorded separately with every reason, and an unresolved permission question never replaces an independently established `FAIL`. No new status is introduced.

**O-2. Comparison `NOT_COMPARABLE`.** This is the only non-success comparison outcome; no new status is introduced. It applies whenever O-1 does not. The record keeps three reason categories separate, and records every category that applies:
1. **Accounting:** each IS-1 to IS-16 condition that is `FAIL` or `UNKNOWN`, with its status. Unresolved bridge or claim elements are listed under the condition they fail.
2. **Assumption:** each required assumption that is not stated. That is R-1, and R-6 when an approved R-6 definition exists.
3. **R-6 undefined:** R-6 has no approved definition. This is a methodology gap, not a branch omission, so it is recorded separately and does not also appear as a missing assumption.

**Current state.** R-6 is undefined, so every comparison is O-2 and carries at least the R-6-undefined reason.

*Superseded on 2026-10-22 by §21.3:* an approved R-6 definition now exists. This paragraph is preserved as written at proposal.

**Identifiability pass-through.** The `ExpectationsGap`'s identifiability state, including `UNDERIDENTIFIED` and `MODEL_INAPPLICABLE`, passes through unchanged under O-1 and O-2 (§81.6; §11). The comparison outcome never overrides or converts it, and it never changes the comparison outcome.

**O-3. P2 per-share return in scope (SBC-2).** IS-1 to IS-17 and IS-18a to IS-18f are all `PASS`, and R-2 (where the convention needs it, including IS-18d and IS-18f) and R-3 to R-5 are stated.

**O-4. P2 per-share return `INSUFFICIENT_EVIDENCE`.** Any condition O-3 requires is `FAIL` or `UNKNOWN`, or any assumption it requires is unstated. The record names each one, using IS-18a to IS-18f individually for the terminal. No substitute value is used.

**Appendix A15** verifies these rules with a deterministic decision table.

**Independence of the two outputs.** The comparison and the per-share return are never combined into one figure. An O-4 per-share return leaves an O-1 comparison unaffected, because the comparison does not use R-2 to R-5.

### 5.2 Accounting-basis checks versus return-model assumptions

**Accounting-basis checks** (IS-1 to IS-18) decide whether the two sides measure the same thing without omission or double counting. Each is pass or fail on declared facts and records.

**Return-model assumptions** are required inputs whose *values* are judgments. Stating one is checkable. Its correctness is not an accounting check, and none is ever stored as a fact:
- **R-1.** The reverse DCF discount rate `r`: an enterprise-level rate, labelled and with sensitivity, as today.
- **R-2.** The valuation rate `k` used for `V_t` and `W_t`, where the price convention needs model value (§9.4).
- **R-3.** The exit yield `y_post` and how it is calibrated on the post-SBC basis (§9.6).
- **R-4.** The grant conversion price `P^g_t` (AC-7).
- **R-5.** The buyback execution price `P^bb_t` (AC-7).
- **R-6.** How an underwriting margin or growth *path* is mapped to the scalar compared with the reverse DCF's single implied value. This is unresolved: a lumpy path, for example after an acquisition (§6.4), has no defined scalar yet.

None of R-2 to R-6 has a recommended value in this revision.

## 6. Cash-flow measures and reconciliation

### 6.1 Measures, and where acquisitions sit

**M1. D3 FCF.**

```text
M1_t = OCF_t − capex_t
```

- **Before:** acquisitions, net borrowing and the SBC cost (OCF adds `SBC_x` back).
- **After:** interest and cash taxes.
- **Status:** unchanged; this RFC does not redefine D3.

**M2. P2's adopted identity (unchanged).** Acq enters once, as a use of M1.

```text
M1_t = Div_t + BB_t + (Repay_t − Borrow_t) + Acq_t + ΔXC_t
     = Div_t + BB_t − NB_t + Acq_t + ΔXC_t
```

M2 has no source term for equity proceeds. That is why IS-17 requires `E_t = 0`; equity proceeds are never placed in NB or ΔXC (§9.7).

**M3. Cash available for shareholder distributions.** After acquisitions and after net borrowing.

```text
Div_t + BB_t = M1_t + NB_t − Acq_t − ΔXC_t
```

**M4. Cash flow to equity.** After acquisitions.

```text
FCFE_t = M1_t − Acq_t + NB_t = Div_t + BB_t + ΔXC_t
```

**M5. The FCFF comparison measure.** After acquisitions and after `SBC_c`; before interest, principal and net borrowing.

```text
FCFF_t = (EBIT_pre,t − SBC_c,t)(1 − τ) − Reinv_t − Acq_t
```

### 6.2 Where Acq enters each measure

| Measure | Acq | Before or after acquisitions |
|---|---|---|
| M1 | absent (Acq is an investing flow outside OCF − capex) | before |
| M2 | once, as a use | identity |
| M3 | once, deducted | after |
| M4 | once, deducted | after |
| M5 | once, deducted | after |

`Reinv` never contains Acq. "After acquisitions" means after deducting the `Acq_t` paid in that year. The reverse DCF's implied margin is an after-acquisition margin, and its revenue path includes acquired revenue from closing (C2).

### 6.3 Conditional reconciliation (IS-1 to IS-8)

Under IS-1 to IS-6, reported OCF − capex decomposes as:

```text
M1 = (EBIT_pre − SBC_x) + SBC_x − T − I_p + I_r − Reinv
T  = τ (EBIT_pre − SBC_x − I_p + I_r)                                  [IS-2, IS-3]
```

With `SBC_x = SBC_c` (IS-8):

```text
M1 + (I_p − I_r)(1 − τ) = EBIT_pre (1 − τ) + τ·SBC_c − Reinv
M1 − Acq − SBC_c + (I_p − I_r)(1 − τ) = (EBIT_pre − SBC_c)(1 − τ) − Reinv − Acq = FCFF   (M5)
```

The conversion used by C4:

```text
FCFF_t = M1_t − Acq_t − SBC_c,t + (I_p,t − I_r,t)(1 − τ)
       = FCFE_t − NB_t − SBC_c,t + (I_p,t − I_r,t)(1 − τ)
```

**Net borrowing.** NB never enters FCFF. In P2 it appears once, inside M2.

**Interest.** Interest is inside M1 once. The conversion removes it on an after-tax basis, and the shield is counted once, in `r` (C2). The older Q4 formula `(OCF − capex) + interest paid × (1 − t)` ([`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) §4.2) is the special case with `Acq = I_r = SBC_c = 0`. It is not a general rule.

**Outside the initial scope** (the conversion is not defined for these, and the basis is unresolved):
- NOLs and deferred taxes;
- interest-limitation rules;
- multiple tax jurisdictions;
- IFRS classification;
- capitalized or PIK interest;
- leases, factoring and supplier finance;
- divestitures and other investing flows;
- SBC tax deductions measured at vesting or exercise.

### 6.4 Acquisition timing

Payment and operating inclusion are separate events (IS-7):

```text
R_t   = R_base,t  + Σ_{acquisitions closed in or before t} R_acquired,t
M1_t  = M1_base,t + Σ_{acquisitions closed in or before t} M1_acquired,t
Acq_t = purchase price paid in year t (zero in years with no payment)
FCFF_t (M5) = M1_t − Acq_t − SBC_c,t + (I_p,t − I_r,t)(1 − τ)
```

**Example (Appendix A10).** An acquisition closes at the start of year 1, and its price of 100 is paid once in year 1. The acquired operations contribute revenue of 200 and M1 of 20 in years 1 and 2.

**Correct treatment:**
- R = 1,200 in both years;
- FCFF = 20 in year 1 and 120 in year 2.

**Revision 1's wording, "acquired revenue exactly when Acq is deducted":**
- year-2 acquired revenue and flows are erased: R = 1,000 and FCFF = 100;
- or, to keep that revenue, the price must be charged again: FCFF = 20 in year 2.

**Reverse DCF.** The reverse DCF's constant margin cannot represent this path. How a lumpy path is compared with a single implied value is R-6 (unresolved).

## 7. Claims bridge

### 7.1 Treatment by valuation basis

**Cash and its income.**
- *Enterprise basis:* the balance is added through `NET_DEBT` only if it is eligible (§7.2). Its income I_r is then excluded from FCFF (the −I_r(1−τ) term). Including the income in the flow instead would require a discount rate suited to cash, not the enterprise rate; that is outside the initial scope.
- *Equity basis (P2):* I_r is inside M1. The balance acts through ΔXC in M2, and it is not added again at t = 0 unless its income is removed.

**Debt and interest.**
- *Enterprise basis:* debt is subtracted through `NET_DEBT` at carrying value (IS-9). Interest is excluded from FCFF, and the shield is in `r`.
- *Equity basis:* interest is inside M1. Principal is not subtracted at t = 0 or at the terminal date (K5, adopted). It acts only through M2.

**Existing equity awards.** One claim measure, counted once (§8). Under the initial scope there are none (IS-11).

**Leases, preferred stock, non-controlling interests, pensions, NOL tax assets, equity-method investees, convertibles.** Each needs its flow and its claim defined together. All are outside the initial scope (IS-5, IS-11).

### 7.2 Cash eligibility is separate from N2 validation

1. **What `NET_DEBT` contains.** A complete us-gaap debt representation minus the first available member of `CASH_PRIORITY`. Debt reported under other tags is invisible (`net_debt_components.py:65-68`).
2. **What N2 validated.** Representation completeness, exact comparison, unit comparability and valuation fidelity. **Cash policy A** (N2 RFC §3.13, N2-H) covers one case only: "same-concept cash in a different recorded unit, in a filing whose combined total is compared, makes the evaluation INSUFFICIENT". Neither N2 nor policy A establishes that the cash is excess, unrestricted, distributable or worth its carrying amount to shareholders. Approving N2 does not authorize any cash-eligibility policy.
3. **What the valuation bridge needs.** Cash that is non-operating, available to the equity holders being valued, and fairly valued at carrying amount. Portions that do not qualify:
   - cash required for operations;
   - legally or contractually restricted balances, including compensating balances;
   - balances whose repatriation has a cost;
   - cash of held-for-sale or discontinued operations;
   - cash attributable to non-controlling interests.
4. **What evidence establishes the difference.** Issuer disclosures at the snapshot date, under IS-15, in an authorized source-grounded record. Two things do **not** establish eligibility:
   - the concept name `CashAndCashEquivalentsAtCarryingValue`;
   - the code label `NO_UNRESTRICTED_CASH` (`net_debt_components.py:115`), which names an outcome in which no cash member is found.
5. **When `NET_DEBT` can be used unchanged.** In the initial comparison, the `NET_DEBT` value is used unchanged when IS-9 holds **and** the record establishes one of the following:
   - every non-qualifying portion in item 3 is zero; or
   - each such portion is quantified and enters as its own C6 adjustment line.

   Otherwise the cash element is unresolved, and C8 applies.

### 7.3 The unresolved-element policy is separate from the accounting rule

The accounting rule is C5. **Blocking** a comparison when an element is unresolved (AC-9) is a proposed **policy**, not an accounting requirement.

**Coverage cost.** This follows from definitions and was not measured. No automated input can establish IS-10 or IS-11, so under AC-9 every comparison is `NOT_COMPARABLE` until authorized records exist.

**The alternative, not recommended.** A labelled assumption that "all reported cash and equivalents are available at carrying value". Its bias is not neutral: overstated cash lowers the implied margin, which favours an underwritten-exceeds-implied conclusion. It would introduce a new label that changes what a human sees, so it would need its own approval.

## 8. Existing awards, future grants and remaining expense

**8.1 Three distinct economic items, each counted once:**
- **Existing awards** (granted on or before the snapshot date) are claims on today's equity. They are counted in the share-claim measure only, never as a future cost.
- **Future grants** are a cost of future service. They are counted as `SBC_c` only (§9), never in today's claims. Grants up to N enter P2-S, and grants after N enter T1's numerator (§9.6). They are limited to the IS-16 instrument (§9.8).
- **Remaining unrecognized expense on existing awards** is the accounting amortization of claims already counted in the first bullet. It is counted nowhere: neither as a cost nor as a claim.

**8.2 Using SBC_x as a proxy.** When historical `SBC_x` stands in for `SBC_c` (C4), the record states that `SBC_x` mixes amortization of past grants with current grants, and is a proxy rather than the economic transfer.

**8.3 What this RFC does not resolve.** The following depend on issuer facts and on US GAAP text that could not be read (Status):
- issued shares versus units;
- vesting, forfeiture, and service, performance or market conditions;
- cash, share or choice settlement;
- dividend rights;
- how far `DILUTED_SHARES_OUTSTANDING` already reflects each instrument.

No rule is proposed for them. **Unresolved existing awards are excluded from the initial comparable scope (IS-11).** Extending the scope requires a later, separately approved claim treatment for each award class, grounded in primary US GAAP text.

**8.4 Why the error does not cancel.** An incorrect existing-claim measure does not cancel between the two models. An understated count lowers the implied market value and therefore the implied margin, while the underwriting margin is unchanged.

## 9. SBC: alternatives and recommendation

### 9.1 The common element (AC-6)

`SBC_c` is the single primitive for future grants, and every branch states it. On both sides of the comparison, M5 deducts `SBC_c` (§6). The comparison measure is therefore the same under SBC-1 and SBC-2. The alternatives differ only in how P2's **per-share return** expresses the same cost.

### 9.2 The alternatives

- **SBC-0, P2's adopted per-branch "SBC dilution rate", read alone.**
  - It has no stated cost, so converting it into `SBC_c` for M5 needs a price path.
  - It allows a dilution rate that is inconsistent with any stated cost.
  - **Not viable** for the comparison.
- **SBC-1, cost in both models, no future-grant shares.**
  - P2's share count excludes future grants.
  - The per-share return must then charge `SBC_c` to some holder flow (dividends, buybacks or terminal value). That needs an **analytical allocation rule** that departs from P2's actual cash in M2: the hypothetical offset of §9.5 would become a model assumption.
  - It also changes what D7's `D_base` contains, so it would need an explicit D7 proposal.
- **SBC-2, cost in the reverse DCF, derived dilution in P2.**
  - The reverse DCF deducts `SBC_c` (C2).
  - P2's per-share return keeps actual cash (M2 unchanged) and derives future-grant shares from `SBC_c` (§9.3).
  - D7's text is unchanged, because `D_base`, "the dilution already embedded in the BASE projection", then includes the derived grant shares.

**Recommendation: SBC-2.** It changes the earlier working recommendation, which deducted the cost in both models without future-grant dilution (SBC-1). SBC-2 needs no counterfactual cash allocation and leaves P2's identity and D7 untouched. Its cost is the price-assumption dependency in §9.4.

**Both alternatives need an explicit terminal reconciliation.** Under SBC-1 as well as SBC-2, grants after N must be explicitly reconciled in the terminal value. T1 (§9.6, AC-10) is the proposed convention whichever alternative is chosen, so it does not change the recommendation between them.

### 9.3 Share recurrence under SBC-2 (P2-S)

**Preconditions.** P2-S applies only under IS-16 (every future grant is fully vested, unrestricted common shares issued at grant) and IS-17 (no cash issuance).

Each projected year t = 1..N, the transactions occur at year end in this order:

```text
1. dividends paid to the S_{t−1} shares of record:      d_t = Div_t / S_{t−1}
2. buyback executed:                                     B_t = BB_t / P^bb_t
3. future grants issued as new common shares:            G_t = SBC_c,t / P^g_t
   (E_t = 0 under IS-17; no shares are issued for cash)

S_t = S_{t−1} − B_t + G_t
```

The model projects no additional shares after N (IS-18e). Grants after N enter only through T1's aggregated cost in the numerator (§9.6). This is a modelling convention, not an assertion that the issuer stops granting.

The continuing holder's return is the IRR of:

```text
P_0 = Σ_{t=1..N} d_t/(1 + IRR)^t + (TV_N / S_N)/(1 + IRR)^N
TV_N = (FCF_{N+1} − SBC_c,N+1) / y_post                                   (T1, §9.6)
```

The buyback cash goes to selling holders, not to continuing holders (P2: "A continuing holder receives dividends only").

### 9.4 Price assumptions, valuation convention and the model's own value (AC-7, open)

1. **Transaction prices are separate assumptions.** `P^g_t` (grant conversion, R-4) and `P^bb_t` (buyback execution, R-5) are stated separately (`P^e_t` is unused under IS-17). Setting them equal is itself an assumption that must be recorded.
2. **The valuation convention is a different thing.** `V_t` measures the value transferred: the value received by employees is `G_t · V_t`. Measuring every transfer at `V_t` is a valuation convention, not an assumption that any transaction executes at `V_t`.
3. **Equivalence condition.** The cost treatment (deduct `SBC_c`) and derived dilution give the same per-share value only when `G_t·V_t = SBC_c,t`, that is, when `P^g_t = V_t`. Appendix A4 shows equality for one zero-growth, zero-tax, fully vested example. Appendix A5 shows divergence (15.00 against 13.75) when `P^g_t = 0.8·V_t`. **This is not a general conversion rule.**
4. **Dependency on the model's own value.** Choosing `P^g_t = V_t` requires `V_t`, which depends on the share path that the grants change. With `W_t` the model value of all shares after the year-t grant:

   ```text
   V_t = W_t / S_t ,   G_t = SBC_c,t / V_t
   ⇒ V_t = (W_t − SBC_c,t) / (S_t − G_t)
   ```

   **This rearrangement is not a closed form.** It isolates `V_t` but does not show that `W_t` is independent of the unknown share and price paths. In general, `W_t` depends on how much value each future buyback and grant transfers, and that depends on the prices at which they execute relative to model value. So `V_t` is a fixed point of the joint share and price recurrence. This RFC establishes neither existence nor uniqueness.

   **One case where `W_t` is path-independent.** This holds when:
   - (i) k is exogenous (R-2);
   - (ii) every buyback and grant executes at model value: `P^bb_t = P^g_t = V_t`;
   - (iii) IS-16, IS-17 and IS-18 hold.

   Then each transaction transfers exactly its stated value, and `W_t` follows from a backward pass that never uses the share path:

   ```text
   W_N = TV_N                                                     (T1)
   W_t = (Div_{t+1} + BB_{t+1} + W_{t+1} − SBC_c,t+1) / (1 + k)       t = N−1 .. 0
   ```

   A forward pass then gives the shares:

   ```text
   p^bb_t = (W_t − SBC_c,t + BB_t)/S_{t−1};   B_t = BB_t/p^bb_t
   V_t    = (W_t − SBC_c,t)/(S_{t−1} − B_t);   G_t = SBC_c,t/V_t
   ```

   Appendix A11 verifies this for two synthetic paths only.

   **If k is the branch's own IRR,** or any execution price differs from model value, the problem stays a fixed point.
5. **Failure.** If any of the following holds, that branch's per-share return is `INSUFFICIENT_EVIDENCE` with the reason recorded:
   - a required price assumption is not stated;
   - the chosen convention needs `V_t` and it cannot be established (k not stated, terminal value undefined, `W_t ≤ SBC_c,t`, no convergence, more than one solution).

   No substitute price is used. The firm-level comparison (C9) does not use `P^g`, `P^bb` or `V_t`, so it is unaffected. The per-share return and the comparison are never combined into one figure.
6. **No convention is recommended for approval in this revision.** P2 currently states no buyback execution price. AC-7 must be decided before S2 implementation.

### 9.5 The hypothetical offset (demonstration only)

To show equivalence in Appendix A4 only, the firm is imagined to pay `SBC_c` in cash and issue no shares:

```text
M1 − SBC_c = Div^hyp + BB^hyp + …
```

This is never a transaction, a funding assumption, a model input or a stored value.

### 9.6 Terminal value: grants after N (AC-10, IS-18)

**What the adopted text leaves unreconciled (corrected in Revision 3).**
- **The adopted formula.** P2's terminal is `terminal equity value = FCF_{N+1} / exit equity FCF yield`, divided by the shares at N. FCF is D3's OCF − capex, which adds `SBC_x` back, and no shares are projected after N.
- **What it does not state.** Nothing says whether or how the exit yield reflects grants after N. A pre-SBC yield *can* reflect them. In A4, 200 / 13.333…% = 1,500 = (200 − 50) / 10% (Appendix A14).
- **What it allows instead.** It also permits a calibration that does not reflect them.
- **The gap.** The adopted contract has no explicit reconciliation between the exit yield, future SBC and the share count. It is not that every pre-SBC exit-yield formulation must omit SBC. Revision 2's statement that grants after N are "omitted" is withdrawn as a general claim (§18).

**Reproduction of one inconsistent calibration** (Appendix A4b; N = 5; k = 10%; `S_5` = 118.47215385154682):
- A 10% yield on the pre-SBC numerator gives a terminal of 2,000 and a value of 17.620536990646794 per share. At a price of 15.00, the IRR is 14.47%.
- The value consistent with the A4 perpetuity is 15.00, at an IRR of 10%.
- This shows an inconsistent calibration in that example, not a property of the adopted formula.

**Derivation.** The holders of the `S_N` shares at N receive all distributions after N, less the value transferred to holders of grants made after N. The derivation needs two conditions:
- IS-16 grants with fair-value conversion (`P^g = V`, IS-18d), so that each grant transfers exactly `SBC_c`;
- post-N buybacks that are zero or execute at model value (IS-18f), so that buybacks transfer no value between selling and continuing holders.

Then:

```text
TV_N = Σ_{j≥1} (Div_{N+j} + BB_{N+j} − SBC_c,N+j) / (1 + k)^j
```

With distributions equal to FCF (IS-18b: no acquisition spending, net borrowing, change in excess cash or cash issuance after N) and one constant growth rate `g_T` of post-SBC FCF (IS-18c):

```text
TV_N = (FCF_{N+1} − SBC_c,N+1) / (k − g_T)
```

**Proposed T1** applies P2's exit-yield form to that same numerator:

```text
TV_N = (FCF_{N+1} − SBC_c,N+1) / y_post          the model projects no additional shares after N (IS-18e)
```

- **Counted once:** grants after N reduce the numerator only. The model adds no shares after N, so they are not also counted through dilution. This does not assert that the issuer stops granting; T1 aggregates the cost of those grants.
- **Not omitted:** they appear in the numerator.
- **Not double-counted with the derivation:** `y_post = k − g_T` reproduces the derivation exactly. A different `y_post` is a market-calibration judgment (R-3), not an accounting check.

**T1 is valid only within its derivation conditions** (IS-18a to IS-18f).

**Buyback-price counterexample** (Revision 4; Appendix A17). FCF = 200 a year, dividends = 100 and buybacks = 100. `SBC_c` = 50, converted at model value. k = 10%, g = 0, and there are no acquisitions, borrowing, cash accumulation or cash issuance. S = 100, with transactions in the order dividend → buyback → grant. Let α be the buyback price divided by the post-transaction model value per share:

```text
W = (Div + BB/α − SBC_c)/k;   V = (W − SBC_c + BB/α)/S_prev;   B = BB/(αV);   G = SBC_c/V;   S_next = S_prev − B + G
α = 1   (fair-value control):   W = 1,500 = T1 with y_post = 10%
α = 0.8 (counterexample):        W = 1,750 ≠ 1,500
```

In both cases, V × S_next = W, the grants transfer exactly 50, and the continuing holder's one-year return is 10%. With buybacks below model value, value moves from selling holders to continuing holders, so `y_post = k − g_T` no longer follows. Such a branch fails IS-18f, and its return is O-4. Buybacks are not modelled generally; only the zero and model-value cases are in scope.

**Counterexample** (Appendix A13): perpetual FCF of 200, acquisition spending of 20 a year needed to sustain those flows, `SBC_c` = 50, no net borrowing or cash accumulation, k = 10%, g = 0.
- P2's identity gives distributions of 200 − 20 = 180.
- After the grant cost, the distributable economic flow is 130, worth 1,300.
- T1 with `y_post` = k gives 1,500, overstating by 20/0.10 = 200.

The branch fails IS-18b, so its per-share return is O-4 with IS-18b named. **Control:** with zero acquisition spending, both give 1,500 and IS-18b passes. A general terminal cash-flow reconciliation (subtracting post-N Acq, adding NB, and so on) is **not proposed** in this RFC.

**T1 is a proposed explicit convention, not the only possible treatment.** Two alternatives are mathematically possible:
- **T0:** keep the pre-SBC numerator, with a pre-SBC yield explicitly reconciled to SBC, `y_pre = y_post · FCF/(FCF − SBC_c)`. In A4 that is 13.333…%, giving 1,500.
- **T2:** a per-share yield with post-N dilution.

T1 is preferred because the SBC cost is explicit and auditable in the numerator, and the yield is on the same post-SBC basis as M5. T0 hides the adjustment inside a calibrated yield, which must be re-derived whenever the ratio of SBC to FCF changes.

**T2 is not proposed.** A per-share yield that keeps the pre-SBC numerator and adds post-N dilution, `(FCF_{N+1}/S_N)/(k − g_ps)`, gives the same 15.00 in A4. But its post-N dilution rate is `SBC_c/(W − SBC_c)`, which needs model value (§9.4) in every year after N.

**What T1 amends and leaves open:**
- It amends P2's terminal formula (§12, item 6), but not D3's FCF definition: the numerator is written `FCF_{N+1} − SBC_c,N+1`.
- K5's equity basis is unchanged.
- **Unresolved (R-3):** how `y_post` is calibrated. A yield taken from comparables must be measured on the same post-SBC basis.

### 9.7 Cash issuance (AC-11, IS-17)

**The gap.** Revision 1's P2-S allowed `E_t = proceeds_t / P^e_t`, but M2 has no equity-proceeds source.

**Example (Appendix A8).** M1 = 100, equity proceeds = 50, and no distributions, acquisitions or net borrowing, so cash rises by 150. M2 then reads 100 = 150.

**Proposed handling for this bounded RFC:**
- `E_t = 0` is required (IS-17), and a branch with cash issuance fails it (O-4).
- Equity proceeds are never placed in NB or ΔXC to force the identity to balance.
- **No financing-identity amendment is proposed.**

**Explicit implications:**
- **Adopted P2's "INCONSISTENT" outcome.** Adopted P2 flags any assumption set that violates M2 as `INCONSISTENT`. A branch with cash issuance is incomplete for M2 rather than economically inconsistent. This RFC proposes O-4, outside scope, for such branches. The difference from adopted P2 is an open point for the owner.
- **D7's funding stress test.** D7 requires a test of "the shares issued at a stressed price", which implies cash issuance that adopted M2 cannot represent. This RFC does not amend D7 and does not resolve that gap. It remains pending under D7.

### 9.8 Future-grant terms (AC-12, IS-16)

**The gap.** IS-11 restricts awards outstanding at the snapshot, but Revision 1 placed no restriction on future grants. P2-S converts any `SBC_c` into full common shares, which is not a treatment of:
- options, which carry an exercise price and time value;
- deferred-vesting awards, with service, performance or market conditions and forfeiture;
- cash-settled or choice-settled awards.

**The permitted instrument** is only the case demonstrated in Appendix A4: fully vested, unrestricted common stock with no exercise price, no conditions and no forfeiture, settled by issuing new shares at grant, at year end after the dividend record date (IS-16).

**What happens otherwise:**
- Any other instrument, or any undeclared term, fails IS-16, and both the comparison (O-2) and the per-share return (O-4) are out of scope.
- **Why the comparison fails too:** `SBC_c`'s meaning as the grant-date value of the economic transfer is established here only for the permitted instrument.
- No award-valuation model is introduced. With `SBC_c,t = 0`, no terms are needed.

## 10. Shares and the Q2 attribution

**10.1 Existing text.**
- *Adopted:* U6 and P2's "Share denominator" make the weighted-average diluted count a labelled proxy: "Where the proxy is materially unsuitable … the result is insufficient evidence, never a silent number (K12)."
- *Proposed, not accepted:* K12.
- *Pending:* [`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) §2.2, with Q2 open.

**10.2 Proposed diagnostic rules (pending, S0 §2.2).**
- *Rules:* share class, splits, dates, dilution reconciliation, missing data (`UNKNOWN`) and point in time.
- *Its qualification, preserved verbatim:* "A small difference must not establish suitability. … The diagnostic can only show `UNSUITABLE` or `UNKNOWN`, unless every rule is positively satisfied. A threshold proposal comes after these rules are approved, and needs data (S0d) to test it."

**10.3 Still unresolved:**
- approval of the §2.2 rules;
- what "positively satisfied" requires for each rule;
- any threshold;
- the S0d data.

The "dates" and "dilution reconciliation" rules need a period-end basic count, which is not ingested. Nothing here approves a SUITABLE outcome or replaces U6.

**10.4 Proposed for comparisons.** The share element of a comparison is resolved only when all of the following hold:
- IS-11 and IS-12 hold;
- the Q2 rules have been approved;
- the diagnostic positively satisfies every rule.

Until then the share element is unresolved and C8 applies. U6 and its use in today's reverse DCF are unchanged.

*Amendment for comparisons (incorporated 2026-10-24 UTC; approved 2026-10-23 as AM-2 under QD-2, share-denominator RFC §9.1 and §9.4):* §10.4 is kept for P2's per-share return. For comparisons, the share element is resolved only by SN-C, IS-11, IS-12C and IS-13C (share-denominator RFC §3). See [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc).

## 11. K5 replacement text

**Proposed replacement** for the paragraph "Implied vs underwritten" in the quality-first RFC, P2 (line 232):

> **Implied vs underwritten.** An implied-vs-underwritten comparison is made on one declared accounting basis. For both the reverse DCF and the underwriting branch, the record states the cash-flow definition (including its treatment of interest, taxes, SBC and acquisitions), the discount-rate basis, the claims between enterprise and equity value (including cash, debt and existing equity awards), and the share-claim measure. Where the two sides are stated on different bases, the comparison uses a recorded conversion whose stated conditions are all met. Within a basis-consistent comparison, the compared variable may be revenue growth, FCF margin or terminal growth, and the record says which. Restricting the comparison to growth is not a substitute for basis consistency, because the implied growth is solved from the fixed margin, rate, claims and share inputs. Where basis consistency cannot be shown, the comparison is `NOT_COMPARABLE`, and the record states the unmet conditions. `UNDERIDENTIFIED` and `MODEL_INAPPLICABLE` pass through unchanged (§81.6). A low multiple is never treated as undervaluation by itself (§7).

**Consequential edits (proposed):**
1. **K5 row, resolution column:** "a basis-consistent implied comparison of growth, margin or terminal growth; growth-only is never a substitute for basis consistency".
2. **Appendix output line** (RFC line 569):

   ```text
   implied vs underwritten <variable> [basis <id> | NOT_COMPARABLE: <unmet conditions>]: implied <x> vs BASE <x> (<identifiability>)
   ```

3. **K10 proposal, item 3** ("Restrict implied-vs-underwritten comparison to revenue growth unless such a conversion record exists"): withdrawn.
4. **[`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) §4.2, item 3:** the sentence "Margins are compared only through that conversion" is withdrawn. The rest of item 3 is consistent with this RFC.

**Why.** Appendix A2 and A4 show implied growth inheriting basis errors: +6.71% and −6.77% a year, against 0% underwritten.

## 12. Adopted or proposed text this RFC would amend

These are proposals only. No file is edited.

1. **Quality-first RFC P2, per-branch assumption** "the SBC dilution rate;" → "the SBC economic-cost path `SBC_c` (future grants only), with future-grant shares derived under P2-S (SBC-2);".
2. **P2 "Treatment of each flow"** "Buybacks act **only** through the per-share count, net of SBC and other issuance. They are never also counted as a distribution." → kept, with an addition: "Grant, buyback and issuance shares are converted at separately stated price assumptions (P2-S, AC-7)."
3. **P2 per-branch assumptions:** add interest paid, interest received on bridge cash, and τ, for C4.
4. **P2 "Implied vs underwritten"**, the K5 row and the output line: §11.
5. **Proposed K10, K11 and K12 rows** (not accepted):
   - K10 item 3 is withdrawn.
   - K11's "SBC-to-revenue ratio" disclosure and its "`NOT_COMPARABLE_SBC` when SBC is material" are superseded by IS-8 and C8; no materiality test is proposed.
   - K12 is unchanged pending Q2.
6. **P2 "Terminal value on a consistent basis"** "terminal equity value = FCF_{N+1} / exit equity FCF yield" → "terminal equity value = (FCF_{N+1} − SBC_c,N+1) / y_post, where y_post is an exit equity FCF yield declared on FCF after the economic cost of future grants. The model projects no additional shares after N, and the cost of post-N grants is aggregated in the numerator. T1 applies only under IS-18a to IS-18f" (T1, AC-10).
   - **The reason is an explicit SBC/yield reconciliation.** The adopted formula does not necessarily omit SBC.
   - **This is not the only possible treatment.** T0 and T2 are also mathematically possible (§9.6).
7. **P2's "Any assumption set that violates the identity … is flagged `INCONSISTENT`"** → for a branch with cash issuance, O-4 (outside scope, failing IS-17) instead (§9.7). This needs the owner's decision.

**Not amended:**
- D3 and the FCF metric definition (T1 writes its numerator explicitly);
- the SBC metric definition (SBC-2 is "through dilution", consistently with the reverse DCF's cost);
- P2's cash identity (M2): no financing-identity amendment is proposed, and cash issuance is excluded instead (IS-17);
- K5's equity basis for the terminal value (only its numerator changes, item 6);
- D7: left pending, including the gap that its funding stress test implies cash issuance that M2 cannot represent (§9.7);
- U6;
- `NET_DEBT`;
- N2 and cash policy A;
- `ENGINE_SPEC.md`.

## 13. Alternatives

- **Equity-basis reverse DCF (levered margin, cost of equity, no debt subtraction).** Rejected for the revenue × constant-margin model: interest does not scale with revenue, so a constant levered margin hides an assumption that debt grows in proportion to revenue.
- **Growth-only comparison as an alternative to basis consistency** (adopted K5 wording). Rejected (§11). Implied growth inherits every basis error.
- **SBC-0 and SBC-1.** See §9.2.
- **Labelled cash-availability assumption.** See §7.3.
- **T0 terminal (pre-SBC numerator with an explicitly reconciled pre-SBC yield).** Mathematically possible, but not proposed: the SBC adjustment would be hidden in a calibrated yield (§9.6).
- **A general terminal cash-flow reconciliation** (post-N acquisitions, borrowing or cash accumulation). Not proposed; such branches fail IS-18b (§9.6).
- **T2 terminal (pre-SBC numerator plus post-N dilution).** Not proposed (§9.6). It needs model value in every year after N.
- **A financing-identity amendment adding equity proceeds to M2.** Not proposed in this bounded RFC. Cash issuance is excluded instead (§9.7).
- **A general future-award treatment (options, deferred vesting, cash settlement).** Not proposed. It would need an award-valuation model (§9.8).
- **Period-end basic shares plus treasury-stock dilution as a general denominator.** Not proposed. It ignores option time value, drops out-of-the-money awards and vesting, recycles exercise proceeds at the very price being solved, needs a convertible treatment coordinated with the bridge, and needs data that is not ingested.

## 14. Limitations

- **The initial scope is deliberately narrow.** By definition (§4), no comparison is basis-consistent from current automated inputs.
- **Equivalence is shown for one example only.** The SBC-2 equivalence holds only under the Appendix A4 assumptions.
- **No ASC text was read.** Award treatments are therefore excluded rather than resolved.
- **The discount rate is not resolved here.** Its choice (WACC weights, cost of debt) remains a labelled caller assumption, as today (R-1).
- **Future grants are restricted to one instrument.** Few real issuers' grants are likely to meet IS-16 (this was not measured). For any other grant type, both outputs are out of scope.
- **The two-pass derivation (§9.4) is verified only on synthetic paths** (A4, A11). Its general validity is not established, and it is not proposed as a conversion rule.
- **Path-to-scalar comparison is undefined.** Comparing an underwriting path with the reverse DCF's single implied value (R-6) has no definition, so a lumpy path such as A10 has no comparison scalar yet.

## 15. Smallest owner decisions

**Methodology** (each needs explicit approval; none is approved by this document):
1. **AC-1:** enterprise-basis reverse DCF (C2).
2. **AC-2:** measures M1–M5, the §6.3 conversion, acquisition timing (§6.4), and IS-1 to IS-18.
3. **AC-3 and AC-4:** the claims rule, and `NET_DEBT` unchanged plus evidenced adjustment lines, with cash eligibility separate from N2.
4. **AC-5:** exclusion of unresolved existing awards from the initial scope.
5. **AC-6:** the `SBC_c` primitive plus SBC-2 (recommended), and the P2 amendments in §12 items 1–3. Alternative: SBC-1, with an explicit D7 proposal.
6. **AC-8:** the K5 replacement and the consequential edits in §11.
7. **AC-9:** the outcome rules O-1 to O-4 (§5.1), with every non-success comparison `NOT_COMPARABLE` and its three reason categories kept separate (recommended), or the §7.3 alternative.
8. **AC-10:** T1 as the proposed explicit terminal convention, restricted to IS-18a to IS-18f (§12, item 6).
9. **AC-11:** exclusion of cash issuance (IS-17), and O-4 rather than adopted P2's `INCONSISTENT` for such branches (§12, item 7).
10. **AC-12:** future grants restricted to the IS-16 instrument.
11. **AC-13:** naming R-1 to R-6 as return-model assumptions, separate from the accounting checks.

**Left open:**
- AC-7 and R-2 to R-6: price conventions, the valuation rate k, `y_post` calibration, and path-to-scalar comparison (before S2). Until R-6 is defined, every comparison is O-2;
- any general terminal cash-flow reconciliation beyond IS-18b;
- D7, including its funding-stress issuance that M2 cannot represent;
- any financing-identity amendment for cash issuance;
- treatments for other future-award instruments;
- the Q2 rules, acceptance criteria and threshold;
- any U6 replacement;
- award-class treatments;
- materiality;
- scope extensions beyond IS-1 to IS-18.

**Data** (separate authorization; none given):
- automated ingestion of OCF, capex, acquisition spending, interest paid and received, income taxes paid and SBC expense;
- authorized, source-grounded manual records for cash eligibility (§7.2), awards (IS-11), share classes (IS-12) and other claims.

**Schema** (D17 approval):
- a basis declaration on `ExpectationsGap` and the underwriting records;
- bridge adjustment lines;
- a conversion record;
- per-branch `SBC_c`, interest and τ fields;
- declared future-grant terms (IS-16), acquisition closing and payment schedules (IS-7), and the `y_post` basis label (IS-18);
- a list of failed IS identifiers on `NOT_COMPARABLE` outcomes.

**Implementation:** separate slices, only after the decisions above.

**Activation:** none. TTM valuation stays disabled, v2.5 stays inactive, the S0 gate stays unpassed, and outputs stay `SHADOW_ONLY`.

## 16. Recommendation

1. Review AC-1 to AC-6 and AC-8 to AC-13 as methodology. AC-10 is recommended as an explicit convention within IS-18a to IS-18f, not as the only possible terminal treatment.
2. Keep AC-7, R-2 to R-6, D7, Q2, the financing identity, any general terminal reconciliation and award treatments open.
3. Authorize nothing in data, schema, implementation or activation until separately requested.

## 17. Revision 2: changed conclusions

1. **Terminal value** *(interpretation corrected in §18, item 2)*. Revision 1 established SBC-2's equivalence through a perpetuity (A4) and left P2's terminal value unchanged. Under the adopted terminal, finite-horizon SBC-2 gives 17.62 rather than 15.00 (IRR 14.47%, not 10%, at a price of 15.00). The claim that no terminal amendment is needed is **withdrawn**. AC-10 (T1) is now required under both SBC-1 and SBC-2. The SBC-2 recommendation stands.
2. **The §9.4 "closed form" is withdrawn.** `W_t` is path-independent only under the stated conditions (§9.4, item 4).
3. **P2-S's cash-issuance term is removed.** IS-17 requires `E_t = 0`.
4. **Future grants are now restricted** to the IS-16 instrument. Revision 1 restricted only existing awards.
5. **The acquisition wording in C2 is corrected.** Acquired operations are included from closing; the price is deducted only when paid (§6.4).
6. **The scope grows from IS-1–IS-15 to IS-1–IS-18.** O-1 to O-4 and R-1 to R-6 are added. AC-10 to AC-13 are added to the decision table, and §12 adds items 6 and 7.
7. **Unchanged:** every Revision 1 figure in A1 to A6 still reproduces (A7, A12). None of the Revision 1 numerical conclusions changes, other than item 1.

## 18. Revision 3: corrected interpretations and changed conclusions

1. **T1 is valid only within its derivation conditions.** Revision 2's IS-18 required only the formula, the numerator basis and the frozen share count. It now has five named sub-conditions, IS-18a to IS-18e. A branch with post-N acquisition spending, borrowing, cash accumulation or cash issuance fails IS-18b: A13's counterexample is 1,300, against T1's 1,500. "No shares after N" is restated as a modelling convention that does not assert that the issuer stops granting (IS-18e).
2. **"The adopted terminal omits SBC" is corrected.** A4b's 17.6205 shows an inconsistent calibration in that example: a 10% yield on the pre-SBC numerator. A pre-SBC yield of 13.333…% gives the same 1,500 as T1 (A14). The adopted contract's gap is the missing explicit SBC/yield reconciliation. T1 is a proposed explicit convention, not the only possible treatment. §17 item 1's conclusion that a terminal amendment is needed still stands, now for this reason. The SBC-2 recommendation is unchanged. A12's comment labelling that result "adopted terminal" is preserved as written and is read as "the adopted form with a 10% pre-SBC calibration".
3. **The comparison outcomes are complete.** O-2 is now the single non-success outcome for every failure. It records accounting (`FAIL` or `UNKNOWN`), missing-assumption and R-6-undefined reasons separately. Revision 2 assigned no outcome when every IS condition held but R-1 or R-6 was missing. The identifiability pass-through is stated explicitly. A15 is the decision table.
4. **Unchanged:** A1 to A6, A4b's figures, A8 to A11, and the A7 and A12 scripts. Both scripts still pass. AC-7, Q2 and R-6 remain unresolved.

## 19. Revision 4: post-N buyback prices

1. **The gap.** Revision 3's T1 derivation, and IS-18, restricted the conversion price of post-N grants (IS-18d) but not the price of post-N buybacks. §9.4's path-independence already required buybacks at model value within N. The terminal derivation used the same reasoning about aggregate distributions without stating the condition.
2. **The counterexample (A17).** Buybacks at 0.8 × model value give W = 1,750 against T1's 1,500 at `y_post` = k. The continuing holder still earns 10%. A buyback price at model value reproduces 1,500.
3. **The repair.** IS-18f requires post-N buybacks to be zero, or to execute at model value under IS-18d's declared convention. This is a model assumption, not an observed fact. An undeclared or incompatible convention gives `UNKNOWN` or `FAIL`, and the return is O-4 with IS-18f named.
4. **Not changed:** an exit yield calibrated by other means is not invalidated (R-3). No general buyback model is introduced. AC-7, R-2 to R-6 and the in-horizon buyback price (R-5) remain unresolved. A13's statement that its control passes IS-18a to IS-18e still holds; that control has no buybacks, so it also passes IS-18f.
5. **Unchanged:** A1 to A6, A4b, A8 to A11, A13 to A15, and the A7, A12 and A16 scripts. All three scripts still pass.

## Appendix A: synthetic arithmetic

None of these are engine evaluations, market evidence or recommendations.

**Two kinds of calculation:**
- **[ENGINE]** results use the master formula (§1.1.1) with a fixed `S` and N = 5. Terminal growth is stated as g_T = 0 in every run. With g = g_T = 0 the formula reduces exactly to `P = (R·m/r − ND)/S`, since `Σ_{t=1..5} F/(1+r)^t + (F/r)/(1+r)^5 = F/r`.
- **[SCHEDULE]** results are hand-built per-share flows.

In every case, flows fall at year end and t = 0 is just after the year-0 flows.

**Scripts:**
- **A7** (unchanged from Revision 1) reproduces A1–A6.
- **A12** (Revision 2) asserts the key Revision 1 figures, reproduces each Revision 1 gap, and verifies each Revision 2 correction. It prints `ALL CHECKS PASSED`.
- **A16** (Revision 3, appended) checks the T1 counterexample and control, the pre-SBC yield calibration, and the outcome decision table. It prints `ALL REVISION 3 CHECKS PASSED`.
- **A18** (Revision 4, appended) checks the post-N buyback-price counterexample and fair-value control, and IS-18f in the terminal conditions and return outcomes. It prints `ALL REVISION 4 CHECKS PASSED`.

### A1. Acquisitions

**Assumptions.**
- M1 = OCF − capex = 100 every year; Acq = 20 every year.
- The forecast revenue path depends on these acquisitions (IS-7), and revenue is held at R = 1,000.
- I_p = I_r = 0; SBC = 0; NB = 0; ΔXC = 0; τ = 0.
- No debt or cash; S = 100 constant (BB = 0); k_e = r = 10%; g = g_T = 0.

```text
M1   = 100                                           (before acquisitions; Acq absent)
M2   : 100 = Div + BB − NB + Acq + ΔXC = Div + 0 − 0 + 20 + 0   ⇒ Div = 80   (Acq once, as a use)
M3   : Div + BB = 100 + 0 − 20 − 0 = 80                                     (Acq once)
M4   : FCFE = 100 − 20 + 0 = 80 = Div + BB + ΔXC                            (Acq once)
M5   : FCFF = 100 − 20 − 0 + 0 = 80                                         (Acq once; Reinv excludes Acq)
```

**[ENGINE] results.**
- m = 0.08: (1,000·0.08/0.10 − 0)/100 = **8.00**.
- [SCHEDULE] check: a dividend of 0.80 a share at a 10% required return gives 0.80/0.10 = 8.00.
- Acq omitted (m = 0.10): 10.00.
- Acq deducted twice (m = 0.06, i.e. Acq inside Reinv *and* deducted again): 6.00.

**Zero-acquisition control.** Acq = 0, so M1 = 100, Div = 100 and FCFF = 100, and [ENGINE] m = 0.10 gives **10.00**. Omitting or double-deducting a zero has no effect: 10.00 in both cases.

### A2. Debt and interest (IS-1 to IS-6 hold; Acq = 0)

**Assumptions.**
- R = 1,000; EBIT_pre = 200; capex = D&A; ΔNWC = 0; SBC = 0.
- Debt 1,000 at carrying value equal to par, perpetual at 5%: I_p = 50, NB = 0.
- τ = 25%. No cash. S = 100. k_e = 10%; k_d = 5%. g = g_T = 0.

```text
T    = 0.25 × (200 − 50) = 37.5;   M1 = 200 − 50 − 37.5 = 112.5;   FCFE = 112.5
FCFF = 200 × 0.75 = 150 = 112.5 − 0 − 0 + (50 − 0) × 0.75
E    = 112.5/0.10 = 1,125;   V = 2,125;   WACC = (1,125×0.10 + 1,000×0.05×0.75)/2,125 = 7.0588%
```

**[ENGINE] results.**

Consistent:
- m = 0.15, r = WACC, ND = 1,000: **11.25**.
- m = 0.1125, r = 10%, ND = 0: **11.25**.

Inconsistent:
- m = 0.1125, r = WACC, ND = 1,000: (1,593.75 − 1,000)/100 = **5.94**. The debt's claim is counted twice: as interest in the flow and as principal in the bridge.
- m = 0.1125, r = 10%, ND = 1,000: **1.25**.
- m = 0.15, r = 10%, ND = 0: **15.00** (debt omitted).

**Reverse direction, at P = 11.25.**
- At r = WACC: m* = 2,125 × 0.070588/1,000 = **15.0%**. Against the 11.25% levered margin, the spurious gap is 3.75 pp.
- At r = 10%: m* = **21.25%**.
- Growth, with m = 0.1125, r = WACC, ND = 1,000 and g_T = 0:

  ```text
  2,125 = Σ_{t=1..5} 112.5(1+g)^t/1.070588^t + [112.5(1+g)^5/0.070588]/1.070588^5   ⇒   g* = 6.71%
  ```

  against 0% underwritten.

### A3. Cash and its income (bridge treatment)

**Assumptions.** As A2, plus:
- 400 of cash and equivalents earning 3% (I_r = 12), taxed at 25%;
- all M1 paid out, so the cash stays at 400;
- IS-10's facts assumed **for this synthetic case only**: all 400 is eligible and earns a fair return;
- r held at 7.0588% to isolate the bridge effect.

```text
M1 = (200 − 50 + 12) × 0.75 = 121.5;   ND = 1,000 − 400 = 600
I_r excluded (C2):     FCFF = 121.5 + (50 − 12) × 0.75 = 150   ⇒   [ENGINE] (2,125 − 600)/100 = 15.25
I_r retained (older Q4 form): 121.5 + 37.5 = 159              ⇒   [ENGINE] (2,252.5 − 600)/100 = 16.525
difference 127.5 = 9/0.070588: the cash's after-tax income capitalized on top of its balance
```

### A4. SBC under SBC-2, equivalence for this example only

**Assumptions.**
- τ = 0, so IS-8 holds trivially. No debt or cash. Acq = 0.
- R = 1,000; M1 = 200 every year, including `SBC_x` = 50 added back. g = g_T = 0; k_e = k = 10%.
- At each year end: the dividend is paid to holders of record, then fully vested, unrestricted common shares are granted, with `SBC_c` = 50 converted at `P^g_t = V_t`. There are no options, no vesting and no forfeiture. BB = 0.
- S_0 = 100, just after the year-0 grant.

**[ENGINE], cost treatment (C2):** m = 0.15, so (150/0.10)/100 = **15.00**.

**[SCHEDULE], P2-S:**

```text
W_t (all shares after the grant) = PV(200) − PV(future grants of 50) = 2,000 − 500 = 1,500   (every t)
V_t = (W_t − SBC_c)/(S_t − G_t) = 1,450/S_{t−1};    G_t = 50/V_t = S_{t−1} × 50/1,450
S_t = S_{t−1} × (1 + 50/1,450),  dilution = 3.4483% a year;   per-share growth = 1/1.034483 − 1 = −3.3333%
d_t = 200/S_{t−1} = 2.00/1.034483^(t−1);    P_0 = 2.00/(0.10 + 0.033333) = 15.00
check: V_1 = 1,450/100 = 14.50;   (2.00 + 14.50)/15.00 = 1.10
```

**Hypothetical offset (§9.5, demonstration only):** Div^hyp = 150 and S = 100, so P_0 = 1.50/0.10 = **15.00**.

**Inconsistent treatments.**
- No SBC cost and no dilution (m = 0.20): **20.00**. SBC is counted zero times.
- Cost deducted *and* the PV of future grants subtracted as a claim: (1,500 − 500)/100 = **10.00**.
- Cost deducted *and* the dilution schedule: 1.50/(0.10 + 0.033333) = **11.25**.

The last two both count SBC twice; how large the error is depends on how the second count enters.

**Reverse direction, at P = 15.00.**
- [ENGINE] m* = **15.0%**, an after-SBC margin.
- Growth, with m = 0.20 and g_T = 0:

  ```text
  1,500 = Σ_{t=1..5} 200(1+g)^t/1.10^t + [200(1+g)^5/0.10]/1.10^5   ⇒   g* = −6.77%
  ```

  against 0% underwritten.

### A4b. The same case over P2's finite horizon (Revision 2)

**Assumptions.** As A4, computed with P2-S and P2's terminal: N = 5, k = 10%, `d_t = 200/S_{t−1}`, and `S_t = S_{t−1} × (1 + 50/1,450)`.

```text
S_5 = 100 × (1 + 50/1,450)^5 = 118.47215385154682
P_0 = Σ_{t=1..5} (200/S_{t−1})/1.10^t + (TV_5/S_5)/1.10^5
```

**Adopted form with a 10% yield on the pre-SBC numerator.** `TV_5 = FCF_6/y = 200/0.10 = 2,000`:
- P_0 = **17.620536990646794**;
- at a price of 15.00, the IRR is **14.47%**.

With this calibration, grants after year 5 are not reflected. *Interpretation corrected in Revision 3:* this is an inconsistent calibration in this example, not a necessary property of the adopted formula. A pre-SBC yield of 13.333…% gives 1,500 (A14).

**T1 (derived, not hard-coded).** `TV_5 = (FCF_6 − SBC_c,6)/y_post = (200 − 50)/0.10 = 1,500`, with `y_post = k − g_T = 10%` stated:
- P_0 = **15.00**, equal to the perpetuity in A4;
- the IRR at a price of 15.00 is **10%**.

**T2 check.** `(200/S_5)/(0.10 + 0.033333) × S_5 = 1,500`. This is the same terminal, but it uses the post-N dilution rate taken from model value.

### A5. Grant conversion price below model value

**Assumptions.** As A4, except `P^g_t = 0.8·V_t`. The grant's recognized value at the conversion price is still 50, but `G_t·V_t = 50/0.8 = 62.5`.

```text
W_t = 2,000 − 62.5/0.10 = 1,375;   V_t = (1,375 − 62.5)/S_{t−1} = 1,312.5/S_{t−1}
dilution = 62.5/1,312.5 = 4.7619% a year;   P_0 = 2.00/(0.10 + (1 − 1/1.047619)) = 13.75
```

**[SCHEDULE]** gives **13.75**, against the cost treatment's **15.00** with `SBC_c` = 50. The difference is the transfer at the non-model conversion price. It is recorded, not reconciled (§9.4).

### A6. Denominator timing

**Assumptions.**
- No SBC and no awards, so basic = diluted. τ = 0. No debt.
- Operating value 1,500 (150 a year at 10%, g_T = 0).
- 105 shares at the start of the year. Cash K is held at no return until a mid-year buyback of 10 shares at `P^bb = V`. Intra-year discounting is ignored, and the year-end snapshot is ex-dividend with cash 0.

```text
P = (1,500 + 10P)/105   ⇒   P = 15.789,  K = 157.89;   after the buyback: 95 shares, cash 0
weighted average = (105 + 95)/2 = 100
```

**[ENGINE] results.**
- With S = 100: 1,500/100 = **15.00**, against 15.79 on the period-end count of 95.
- Reverse at 15.79 with S = 100: m* = **15.79%**, against 15.00%.

### A7. Reproduction script

```python
# px() reproduces reverse_dcf._implied_price_per_share (master 018a971, line 503).
def px(R, g, m, r, gT, N, nd, sh):
    pv = f = 0.0
    for t in range(1, N + 1):
        f = R * (1 + g) ** t * m
        pv += f / (1 + r) ** t
    return (pv + f * (1 + gT) / (r - gT) / (1 + r) ** N - nd) / sh

def solve(fn, lo, hi, target):
    for _ in range(300):
        mid = (lo + hi) / 2
        if (fn(mid) - target) * (fn(lo) - target) > 0: lo = mid
        else: hi = mid
    return mid

N = 5
# A1
print("A1", px(1000, 0, 0.08, 0.10, 0, N, 0, 100), px(1000, 0, 0.10, 0.10, 0, N, 0, 100), px(1000, 0, 0.06, 0.10, 0, N, 0, 100))
# A2
w = (112.5 + 37.5) / 2125
print("A2", px(1000, 0, 0.15, w, 0, N, 1000, 100), px(1000, 0, 0.1125, 0.10, 0, N, 0, 100),
      px(1000, 0, 0.1125, w, 0, N, 1000, 100), px(1000, 0, 0.1125, 0.10, 0, N, 1000, 100), px(1000, 0, 0.15, 0.10, 0, N, 0, 100))
print("A2 m*", solve(lambda m: px(1000, 0, m, w, 0, N, 1000, 100), 0, 1, 11.25), solve(lambda m: px(1000, 0, m, 0.10, 0, N, 1000, 100), 0, 1, 11.25))
print("A2 g*", solve(lambda g: px(1000, g, 0.1125, w, 0, N, 1000, 100), -0.5, 0.5, 11.25))
# A3
print("A3", px(1000, 0, 0.150, w, 0, N, 600, 100), px(1000, 0, 0.159, w, 0, N, 600, 100))
# A4
print("A4", px(1000, 0, 0.15, 0.10, 0, N, 0, 100), 2.0 / (0.10 + (1 - 1 / (1 + 50 / 1450))), (1500 - 500) / 100, 1.5 / (0.10 + (1 - 1 / (1 + 50 / 1450))))
print("A4 m*", solve(lambda m: px(1000, 0, m, 0.10, 0, N, 0, 100), 0, 1, 15.0), "g*", solve(lambda g: px(1000, g, 0.20, 0.10, 0, N, 0, 100), -0.9, 0.5, 15.0))
# A5
print("A5", 2.0 / (0.10 + (1 - 1 / (1 + 62.5 / 1312.5))))
# A6
P = 1500 / 95
print("A6", P, 10 * P, px(1000, 0, 0.15, 0.10, 0, N, 0, 100), solve(lambda m: px(1000, 0, m, 0.10, 0, N, 0, 100), 0, 1, P))
```

### A8. Cash issuance against the unchanged identity (Revision 2)

**Assumptions.** M1 = 100; equity proceeds = 50; Div = BB = Acq = NB = 0; cash rises by 150.

```text
M2: 100 = Div + BB − NB + Acq + ΔXC = 0 + 0 − 0 + 0 + 150   ⇒   100 ≠ 150   (gap: no equity-proceeds source)
```

**Revision 2.** The branch fails IS-17, so its per-share return is O-4. The proceeds are not moved into NB or ΔXC.

**Control.** No issuance and cash rising by 100: 100 = 0 + 0 − 0 + 0 + 100. The identity holds.

### A9. Future-grant terms (Revision 2)

**Revision 1 (gap).** P2-S converts any `SBC_c` into full shares. An at-the-money option grant with `SBC_c` = 50 and `P^g` = 14.50 becomes 3.448 full common shares.

**Revision 2.** Four declared-term sets fail IS-16:
- options (an exercise price);
- deferred-vesting RSUs (a four-year service condition, settlement at vesting, forfeiture on separation);
- cash-settled awards;
- a declaration with the settlement term missing.

The fully vested, unrestricted common-share grant passes. A branch with `SBC_c` = 0 needs no terms.

### A10. Acquisition timing over two years (Revision 2)

**Assumptions.**
- Base business: R = 1,000 and M1 = 100 a year.
- One acquisition closes at the start of year 1, and its price of 100 is paid once, in year 1.
- The acquired operations contribute R = 200 and M1 = 20 in years 1 and 2.
- I = SBC = NB = 0; τ = 0.

```text
correct:                  R = [1,200, 1,200]   M1 = [120, 120]   Acq = [100, 0]   FCFF = [20, 120]   Σ = 140
Revision 1 wording:       R = [1,200, 1,000]   FCFF = [20, 100]   Σ = 120   (year-2 acquired revenue and flows erased)
keep revenue by recharge: FCFF = [20, 20]                          Σ = 40    (price counted twice)
```

M2 in the correct case: year 1, 120 = Div 20 + Acq 100; year 2, 120 = Div 120.

### A11. Two-pass derivation on a path with growth and buybacks (Revision 2; synthetic only)

**Assumptions.**
- Div = [50, 60, 70, 80, 90]; BB = 30 a year; `SBC_c` = [20, 22, 24, 26, 28].
- `TV_5 = (200 − 30)/0.08`, with `y_post` = 8% stated.
- k = 10%; S_0 = 100.
- Every buyback and grant executes at model value (§9.4, item 4).

**Result.** The cost-treatment value `W_0/S_0` = 16.0180 equals the P2-S per-share value computed from actual dividends and the derived share path (16.0180). This verifies the derivation for these paths only. It is not a general conversion rule.

### A12. Revision 2 deterministic checks

```python
# Revision 2 deterministic checks. "GAP" checks reproduce a Revision 1 defect; "FIX" checks verify Revision 2.
# Synthetic only. px() reproduces reverse_dcf._implied_price_per_share (master 018a971, line 503).
def px(R, g, m, r, gT, N, nd, sh):
    pv = f = 0.0
    for t in range(1, N + 1):
        f = R * (1 + g) ** t * m
        pv += f / (1 + r) ** t
    return (pv + f * (1 + gT) / (r - gT) / (1 + r) ** N - nd) / sh

def solve(fn, lo, hi, target):
    for _ in range(300):
        mid = (lo + hi) / 2
        if (fn(mid) - target) * (fn(lo) - target) > 0: lo = mid
        else: hi = mid
    return mid

def close(a, b, tol=1e-9):
    return abs(a - b) < tol

# --- Original figures (Revision 1, unchanged) ---
w = (112.5 + 37.5) / 2125
assert close(px(1000, 0, 0.08, 0.10, 0, 5, 0, 100), 8.0)
assert close(px(1000, 0, 0.15, w, 0, 5, 1000, 100), 11.25)
assert close(solve(lambda g: px(1000, g, 0.1125, w, 0, 5, 1000, 100), -0.5, 0.5, 11.25), 0.0671022363, 1e-8)
assert close(px(1000, 0, 0.159, w, 0, 5, 600, 100), 16.525)
assert close(px(1000, 0, 0.15, 0.10, 0, 5, 0, 100), 15.0)
assert close(solve(lambda g: px(1000, g, 0.20, 0.10, 0, 5, 0, 100), -0.9, 0.5, 15.0), -0.0677430288, 1e-8)
assert close(2.0 / (0.10 + (1 - 1 / (1 + 62.5 / 1312.5))), 13.75)
assert close(solve(lambda m: px(1000, 0, m, 0.10, 0, 5, 0, 100), 0, 1, 1500 / 95), 1500 / 95 / 100)

# --- Finding 1: terminal treatment of grants after N (A4b) ---
d = 50 / 1450
S = [100.0]
for t in range(1, 6):
    S.append(S[-1] * (1 + d))
assert close(S[5], 118.47215385154682)

def p2_per_share(tv, r=0.10):
    return sum((200 / S[t - 1]) / (1 + r) ** t for t in range(1, 6)) + (tv / S[5]) / (1 + r) ** 5

FCF_next, SBC_next, y_post = 200.0, 50.0, 0.10
gap1 = p2_per_share(FCF_next / y_post)                 # adopted terminal: FCF_{N+1} / yield, shares frozen at S_N
assert close(gap1, 17.620536990646794)
tv_T1 = (FCF_next - SBC_next) / y_post                  # T1: (FCF_{N+1} - SBC_c,N+1) / y_post, derived, not hard-coded
assert close(tv_T1, 1500.0) and close(p2_per_share(tv_T1), 15.0)
tv_T2_per_share = (FCF_next / S[5]) / (0.10 + (1 - 1 / (1 + d)))  # T2: per-share yield with post-N dilution d (needs model value)
assert close(tv_T2_per_share * S[5], tv_T1)

def irr(tv, price=15.0):
    lo, hi = 0.0, 0.5
    for _ in range(200):
        m = (lo + hi) / 2
        if p2_per_share(tv, m) > price: lo = m
        else: hi = m
    return m
assert close(irr(FCF_next / y_post), 0.1446730006, 1e-8) and close(irr(tv_T1), 0.10, 1e-9)

def two_pass(div, bb, sbc, tv, k, s0):
    """Backward pass for W_t (all shares after the year-t grant), forward pass for shares; every
    buyback and grant executes at the model value (R-4, R-5 fair-value case only)."""
    n = len(div)
    W = [0.0] * (n + 1)
    W[n] = tv
    for t in range(n - 1, -1, -1):
        W[t] = (div[t] + bb[t] + W[t + 1] - sbc[t]) / (1 + k)
    s, val = s0, 0.0
    for t in range(n):
        val += (div[t] / s) / (1 + k) ** (t + 1)
        p_bb = (W[t + 1] - sbc[t] + bb[t]) / s
        s -= bb[t] / p_bb
        v = (W[t + 1] - sbc[t]) / s
        s += sbc[t] / v
    val += (tv / s) / (1 + k) ** n
    return W[0] / s0, val

cost, shares = two_pass([200] * 5, [0] * 5, [50] * 5, tv_T1, 0.10, 100.0)
assert close(cost, 15.0) and close(shares, 15.0)
cost, shares = two_pass([50, 60, 70, 80, 90], [30] * 5, [20, 22, 24, 26, 28], (200 - 30) / 0.08, 0.10, 100.0)
assert close(cost, shares)                              # A11: synthetic paths only; not a general rule

# --- Finding 2: cash issuance against the unchanged P2 identity (A8) ---
M1, proceeds, div_, bb_, nb_, acq_, dxc = 100, 50, 0, 0, 0, 0, 150
assert M1 != div_ + bb_ - nb_ + acq_ + dxc               # GAP: 100 = 150, equity proceeds have no source in M2
def is17(issuance): return all(e == 0 for e in issuance)
assert not is17([proceeds])                             # FIX: the branch fails IS-17; its per-share return is O-4
assert is17([0]) and 100 == 0 + 0 - 0 + 0 + 100         # control: no issuance, cash rises by 100, identity holds

# --- Finding 3: future-grant terms (A9) ---
PERMITTED = {"instrument": "COMMON_SHARES", "vesting": "VESTED_AT_GRANT", "restriction": "NONE",
             "settlement": "NEW_SHARES_AT_GRANT", "exercise_price": "NONE", "conditions": "NONE",
             "forfeiture": "NONE", "timing": "YEAR_END_AFTER_DIVIDEND_RECORD_DATE"}
def rev1_grant_shares(sbc_c, p_g, terms): return sbc_c / p_g          # Revision 1: no term check
def is16(sbc_c, terms): return sbc_c == 0 or terms == PERMITTED
option = dict(PERMITTED, instrument="OPTIONS", exercise_price="AT_MONEY")
rsu = dict(PERMITTED, vesting="FOUR_YEAR_SERVICE", settlement="NEW_SHARES_AT_VESTING", forfeiture="ON_SEPARATION")
cash_settled = dict(PERMITTED, settlement="CASH")
unknown = {k: v for k, v in PERMITTED.items() if k != "settlement"}
assert close(rev1_grant_shares(50, 14.5, option), 50 / 14.5)            # GAP: an option grant becomes full shares
assert is16(50, PERMITTED) and is16(0, None)
assert not any(is16(50, t) for t in (option, rsu, cash_settled, unknown))  # FIX: each fails IS-16

# --- Finding 4: acquisition timing (A10) ---
base_R, base_M1, acq_R, acq_M1, Acq = 1000, 100, 200, 20, [100, 0]
R = [base_R + acq_R, base_R + acq_R]
M1y = [base_M1 + acq_M1, base_M1 + acq_M1]
fcff = [M1y[i] - Acq[i] for i in range(2)]
assert R == [1200, 1200] and fcff == [20, 120] and sum(fcff) == 140      # FIX
rev1_R = [base_R + (acq_R if Acq[i] else 0) for i in range(2)]          # "acquired revenue exactly when Acq is deducted"
rev1_fcff = [base_M1 + (acq_M1 if Acq[i] else 0) - Acq[i] for i in range(2)]
assert rev1_R == [1200, 1000] and rev1_fcff == [20, 100]                 # GAP: year-2 acquired revenue and flows erased
recharge = [M1y[i] - Acq[0] for i in range(2)]                          # keeping revenue by charging the price again
assert recharge == [20, 20] and sum(recharge) == 40                      # GAP: purchase price counted twice
print("ALL CHECKS PASSED")
```

### A13. T1's derivation conditions: counterexample and control (Revision 3)

**Assumptions.** Perpetual FCF = 200 and `SBC_c` = 50 after N; NB = 0; ΔXC = 0; k = 10%; g = 0; IS-16 grants.

```text
counterexample, Acq = 20 a year needed to sustain FCF:
  P2 identity:        200 = Div + BB + 20            ⇒  distributions = 180
  economic terminal:  (180 − 50)/0.10 = 1,300
  T1 (y_post = k):    (200 − 50)/0.10 = 1,500         overstated by 20/0.10 = 200   ⇒  IS-18b fails (O-4, IS-18b named)
control, Acq = 0:
  economic terminal:  (200 − 50)/0.10 = 1,500 = T1                                 ⇒  IS-18a to IS-18e pass
```

### A14. A pre-SBC yield can embed SBC (Revision 3)

**Assumptions.** As A4 and A4b.

```text
y_pre = 200/1,500 = 13.333…%:   200/0.13333… = 1,500 = (200 − 50)/0.10     ⇒  P_0 = 15.00 over P2's horizon
y_pre = 10% (A4b):               200/0.10 = 2,000                          ⇒  P_0 = 17.620536990646794
```

The adopted formula therefore admits both results. What it lacks is a stated reconciliation of the yield with future SBC.

### A15. Comparison and return outcome decision table (Revision 3)

**Comparison outcomes.** Conditions IS-1 to IS-16 are all `PASS` unless shown. "Stated" lists the assumptions the branch declares.

| Case | Conditions | Stated | R-6 approved | Identifiability in | Outcome | Accounting reasons | Missing assumptions | R-6 undefined | Identifiability out |
|---|---|---|---|---|---|---|---|---|---|
| All met (hypothetical) | all `PASS` | R-1, R-6 | yes | IDENTIFIED | O-1 | — | — | no | IDENTIFIED |
| Accounting fails | IS-10 `FAIL` | R-1, R-6 | yes | IDENTIFIED | O-2 | IS-10 `FAIL` | — | no | IDENTIFIED |
| Accounting unknown | IS-11 `UNKNOWN` | R-1, R-6 | yes | IDENTIFIED | O-2 | IS-11 `UNKNOWN` | — | no | IDENTIFIED |
| Not assessed | IS-12 absent | R-1, R-6 | yes | IDENTIFIED | O-2 | IS-12 `UNKNOWN` | — | no | IDENTIFIED |
| Assumption missing | all `PASS` | R-6 | yes | IDENTIFIED | O-2 | — | R-1 | no | IDENTIFIED |
| R-6 approved, unstated | all `PASS` | R-1 | yes | IDENTIFIED | O-2 | — | R-6 | no | IDENTIFIED |
| R-6 undefined (current state) | all `PASS` | R-1 | no | IDENTIFIED | O-2 | — | — | yes | IDENTIFIED |
| Both | IS-16 `FAIL` | none | no | UNDERIDENTIFIED | O-2 | IS-16 `FAIL` | R-1 | yes | UNDERIDENTIFIED |
| Pass-through on success | all `PASS` | R-1, R-6 | yes | MODEL_INAPPLICABLE | O-1 | — | — | no | MODEL_INAPPLICABLE |

**Return outcomes.**
- IS-18b `FAIL`, with R-3 to R-5 stated: **O-4**, IS-18b named.
- All `PASS`, with R-3 to R-5 stated: **O-3**.
- All `PASS`, with R-2 needed but unstated: **O-4**, R-2 named.

### A16. Revision 3 deterministic checks

```python
# Revision 3 checks, appended. A7 and A12 are unchanged. Synthetic only.
def close(a, b, tol=1e-9):
    return abs(a - b) < tol

# --- Correction 1: T1's derivation conditions (A13) ---
k, g_T, FCF, SBC = 0.10, 0.0, 200.0, 50.0

def economic_terminal(fcf, acq, nb, dxc, sbc):
    """Post-N P2 identity gives distributions = FCF - Acq + NB - dXC; less the grant cost; zero-growth perpetuity at k."""
    return (fcf - acq + nb - dxc - sbc) / (k - g_T)

def t1(fcf, sbc, y_post):
    return (fcf - sbc) / y_post

assert FCF - 20 == 180                                             # counterexample: P2 distributions
assert close(economic_terminal(FCF, 20, 0, 0, SBC), 1300.0)        # distributable economic flow 130, worth 1,300
assert close(t1(FCF, SBC, k - g_T), 1500.0)                        # T1 overstates by 20 / 0.10 = 200
assert close(economic_terminal(FCF, 0, 0, 0, SBC), t1(FCF, SBC, k - g_T))   # zero-acquisition control: 1,500 both

def terminal_failures(decl):
    """IS-18a-IS-18e; an undeclared item fails its condition."""
    failed = []
    if decl.get("numerator") != "FCF_MINUS_SBC_C" or decl.get("y_post_basis") != "POST_SBC":
        failed.append("IS-18a")
    if any(decl.get(x) != 0 for x in ("post_N_acq", "post_N_nb", "post_N_dxc", "post_N_cash_issuance")):
        failed.append("IS-18b")
    if decl.get("g_T") is None:
        failed.append("IS-18c")
    if decl.get("post_N_grants") != "IS-16_COST_EQUALS_TRANSFER":
        failed.append("IS-18d")
    if decl.get("post_N_shares_projected") != 0:
        failed.append("IS-18e")
    return failed

valid = dict(numerator="FCF_MINUS_SBC_C", y_post_basis="POST_SBC", post_N_acq=0, post_N_nb=0, post_N_dxc=0,
             post_N_cash_issuance=0, g_T=0.0, post_N_grants="IS-16_COST_EQUALS_TRANSFER", post_N_shares_projected=0)
assert terminal_failures(valid) == []                                         # control
assert terminal_failures(dict(valid, post_N_acq=20)) == ["IS-18b"]            # counterexample is named
assert terminal_failures({x: v for x, v in valid.items() if x != "g_T"}) == ["IS-18c"]   # missing is named

# --- Correction 2: a pre-SBC yield can embed SBC (A14) ---
y_pre = FCF / 1500.0
assert close(y_pre, 0.13333333333333333, 1e-15)
assert close(FCF / y_pre, 1500.0) and close((FCF - SBC) / 0.10, 1500.0)       # two calibrations, same terminal
assert close(FCF / 0.10, 2000.0)                                              # A4b's 17.62 used 10% on the pre-SBC numerator
d = 50 / 1450
S = [100.0]
for t in range(1, 6):
    S.append(S[-1] * (1 + d))
p0 = lambda tv: sum((200 / S[t - 1]) / 1.1 ** t for t in range(1, 6)) + (tv / S[5]) / 1.1 ** 5
assert close(p0(FCF / y_pre), 15.0) and close(p0(FCF / 0.10), 17.620536990646794)

# --- Correction 3: comparison and return outcome rules (A15) ---
COMPARISON_CONDITIONS = tuple(f"IS-{i}" for i in range(1, 17))
TERMINAL_CONDITIONS = ("IS-18a", "IS-18b", "IS-18c", "IS-18d", "IS-18e")
RETURN_CONDITIONS = COMPARISON_CONDITIONS + ("IS-17",) + TERMINAL_CONDITIONS

def comparison_outcome(status, stated, r6_approved, identifiability):
    accounting = [(c, status.get(c, "UNKNOWN")) for c in COMPARISON_CONDITIONS if status.get(c, "UNKNOWN") != "PASS"]
    missing = [r for r in ("R-1", "R-6") if r not in stated and (r != "R-6" or r6_approved)]
    r6_undefined = not r6_approved
    outcome = "O-1" if not (accounting or missing or r6_undefined) else "O-2"
    return outcome, accounting, missing, r6_undefined, identifiability   # identifiability passes through unchanged

def return_outcome(status, stated, needs_r2):
    failed = [(c, status.get(c, "UNKNOWN")) for c in RETURN_CONDITIONS if status.get(c, "UNKNOWN") != "PASS"]
    missing = [r for r in (["R-2"] if needs_r2 else []) + ["R-3", "R-4", "R-5"] if r not in stated]
    return ("O-3" if not (failed or missing) else "O-4"), failed, missing

PASS = {c: "PASS" for c in RETURN_CONDITIONS}
R16 = {"R-1", "R-6"}
table = [
    # (case, status, stated, R-6 approved, identifiability) -> (outcome, accounting reasons, missing assumptions, R-6 undefined)
    ("all met; R-6 hypothetically approved", PASS, R16, True, "IDENTIFIED", ("O-1", [], [], False)),
    ("accounting condition fails", dict(PASS, **{"IS-10": "FAIL"}), R16, True, "IDENTIFIED", ("O-2", [("IS-10", "FAIL")], [], False)),
    ("accounting condition unknown", dict(PASS, **{"IS-11": "UNKNOWN"}), R16, True, "IDENTIFIED", ("O-2", [("IS-11", "UNKNOWN")], [], False)),
    ("condition never assessed", {c: s for c, s in PASS.items() if c != "IS-12"}, R16, True, "IDENTIFIED", ("O-2", [("IS-12", "UNKNOWN")], [], False)),
    ("R-1 missing", PASS, {"R-6"}, True, "IDENTIFIED", ("O-2", [], ["R-1"], False)),
    ("R-6 approved but not stated", PASS, {"R-1"}, True, "IDENTIFIED", ("O-2", [], ["R-6"], False)),
    ("R-6 undefined (current state)", PASS, {"R-1"}, False, "IDENTIFIED", ("O-2", [], [], True)),
    ("accounting and assumption failures", dict(PASS, **{"IS-16": "FAIL"}), set(), False, "UNDERIDENTIFIED", ("O-2", [("IS-16", "FAIL")], ["R-1"], True)),
    ("pass-through on success", PASS, R16, True, "MODEL_INAPPLICABLE", ("O-1", [], [], False)),
]
for case, status, stated, approved, ident, expected in table:
    got = comparison_outcome(status, stated, approved, ident)
    assert got[:4] == expected, (case, got)
    assert got[4] == ident, case                                       # never overridden or converted

assert return_outcome(dict(PASS, **{"IS-18b": "FAIL"}), {"R-3", "R-4", "R-5"}, False) == ("O-4", [("IS-18b", "FAIL")], [])
assert return_outcome(PASS, {"R-3", "R-4", "R-5"}, False) == ("O-3", [], [])
assert return_outcome(PASS, {"R-3", "R-4", "R-5"}, True) == ("O-4", [], ["R-2"])
print("ALL REVISION 3 CHECKS PASSED")
```

### A17. Post-N buyback price: counterexample and fair-value control (Revision 4)

**Assumptions.**
- A stationary state after N, with zero growth.
- FCF = 200 a year: dividends = 100 and buybacks = 100.
- `SBC_c` = 50, converted at model value (IS-18d).
- k = 10%. No acquisitions, borrowing, cash accumulation or cash issuance (IS-18b).
- S_prev = 100. Transactions run dividend → buyback → grant.
- α is the buyback price divided by the post-transaction model value per share V.

```text
W = (Div + BB/α − SBC_c)/k;   V = (W − SBC_c + BB/α)/S_prev;   B = BB/(αV);   G = SBC_c/V;   S_next = S_prev − B + G

α = 1:    W = 1,500   V = 15.50   B = 6.4516   G = 3.2258   S_next = 96.7742   V·S_next = 1,500   G·V = 50
          one-year return = (100/100 + 15.50)/(1,500/100) = 1.10;   T1 = (200 − 50)/0.10 = 1,500   ⇒  IS-18f passes
α = 0.8:  W = 1,750   V = 18.25   B = 6.8493   G = 2.7397   S_next = 95.8904   V·S_next = 1,750   G·V = 50
          one-year return = (100/100 + 18.25)/(1,750/100) = 1.10;   T1 = 1,500 ≠ 1,750   ⇒  IS-18f fails (O-4)
```

### A18. Revision 4 deterministic checks

```python
# Revision 4 checks, appended. A7, A12 and A16 are unchanged. Synthetic only.
def close(a, b, tol=1e-9):
    return abs(a - b) < tol

# --- Post-N buyback price (A17): stationary, zero growth, dividend -> buyback -> grant ---
k, FCF, DIV, BB, SBC, S_prev = 0.10, 200.0, 100.0, 100.0, 50.0, 100.0
assert DIV + BB == FCF                                   # no Acq, NB, dXC or cash issuance after N

def stationary(alpha):
    """alpha = buyback price / post-transaction model value per share; grants convert at model value."""
    W = (DIV + BB / alpha - SBC) / k
    V = (W - SBC + BB / alpha) / S_prev
    B = BB / (alpha * V)
    G = SBC / V
    S_next = S_prev - B + G
    return W, V, B, G, S_next

t1 = (FCF - SBC) / k                                     # T1 with y_post = k - g_T = 10%
for alpha, W_expected in ((1.0, 1500.0), (0.8, 1750.0)):
    W, V, B, G, S_next = stationary(alpha)
    assert close(W, W_expected)
    assert close(V * S_next, W)                          # post-transaction value of all shares
    assert close(G * V, SBC)                             # grants transfer exactly 50
    assert close((DIV / S_prev + V) / (W / S_prev), 1 + k)   # continuing holder's one-year return is 10%
assert close(stationary(1.0)[0], t1)                     # fair-value control: T1's derivation holds
assert not close(stationary(0.8)[0], t1)                 # counterexample: 1,750 vs T1's 1,500

def terminal_failures_v4(decl):
    """IS-18a-IS-18f; an undeclared item fails or is unknown."""
    failed = []
    if decl.get("numerator") != "FCF_MINUS_SBC_C" or decl.get("y_post_basis") != "POST_SBC":
        failed.append(("IS-18a", "FAIL"))
    if any(decl.get(x) != 0 for x in ("post_N_acq", "post_N_nb", "post_N_dxc", "post_N_cash_issuance")):
        failed.append(("IS-18b", "FAIL"))
    if decl.get("g_T") is None:
        failed.append(("IS-18c", "UNKNOWN"))
    convention = decl.get("valuation_convention")
    if decl.get("post_N_grants") != "IS-16_COST_EQUALS_TRANSFER" or convention is None:
        failed.append(("IS-18d", "FAIL" if convention else "UNKNOWN"))
    if decl.get("post_N_shares_projected") != 0:
        failed.append(("IS-18e", "FAIL"))
    bb_price = decl.get("post_N_buyback_price")
    if decl.get("post_N_bb") != 0:
        if bb_price is None or convention is None:
            failed.append(("IS-18f", "UNKNOWN"))
        elif bb_price != ("MODEL_VALUE", convention):
            failed.append(("IS-18f", "FAIL"))
    return failed

CONV = "MODEL_VALUE_AT_DECLARED_K"
valid = dict(numerator="FCF_MINUS_SBC_C", y_post_basis="POST_SBC", post_N_acq=0, post_N_nb=0, post_N_dxc=0,
             post_N_cash_issuance=0, g_T=0.0, post_N_grants="IS-16_COST_EQUALS_TRANSFER", post_N_shares_projected=0,
             valuation_convention=CONV, post_N_bb=100.0, post_N_buyback_price=("MODEL_VALUE", CONV))
assert terminal_failures_v4(valid) == []                                               # fair-value control
assert terminal_failures_v4(dict(valid, post_N_bb=0, post_N_buyback_price=None)) == []  # zero buybacks
assert terminal_failures_v4(dict(valid, post_N_buyback_price=("RATIO_TO_MODEL_VALUE", 0.8))) == [("IS-18f", "FAIL")]
assert terminal_failures_v4(dict(valid, post_N_buyback_price=("MODEL_VALUE", "OTHER_CONVENTION"))) == [("IS-18f", "FAIL")]
assert terminal_failures_v4(dict(valid, post_N_buyback_price=None)) == [("IS-18f", "UNKNOWN")]

COMPARISON_CONDITIONS = tuple(f"IS-{i}" for i in range(1, 17))
RETURN_CONDITIONS_V4 = COMPARISON_CONDITIONS + ("IS-17", "IS-18a", "IS-18b", "IS-18c", "IS-18d", "IS-18e", "IS-18f")

def return_outcome_v4(status, stated, needs_r2):
    failed = [(c, status.get(c, "UNKNOWN")) for c in RETURN_CONDITIONS_V4 if status.get(c, "UNKNOWN") != "PASS"]
    missing = [r for r in (["R-2"] if needs_r2 else []) + ["R-3", "R-4", "R-5"] if r not in stated]
    return ("O-3" if not (failed or missing) else "O-4"), failed, missing

PASS = {c: "PASS" for c in RETURN_CONDITIONS_V4}
R = {"R-2", "R-3", "R-4", "R-5"}
assert return_outcome_v4(PASS, R, True) == ("O-3", [], [])
assert return_outcome_v4(dict(PASS, **{"IS-18f": "FAIL"}), R, True) == ("O-4", [("IS-18f", "FAIL")], [])
assert return_outcome_v4(dict(PASS, **{"IS-18f": "UNKNOWN"}), R, True) == ("O-4", [("IS-18f", "UNKNOWN")], [])
assert return_outcome_v4({c: s for c, s in PASS.items() if c != "IS-18f"}, R, True) == ("O-4", [("IS-18f", "UNKNOWN")], [])
print("ALL REVISION 4 CHECKS PASSED")
```

## Appendix B: §65 Method Change RFC fields

| Field | Where |
|---|---|
| Problem | §1 |
| Evidence | §1.1 (code on master `018a971`); Appendix A (synthetic only) |
| Proposed change | §4–§11 |
| Alternative explanations | §13 |
| Historical cases affected | None. Stored `ExpectationsGap` records keep their values and are read as basis-unknown; nothing is rewritten |
| Expected benefit | Comparisons that do not mix bases or count a cost twice (Appendix A); no measured real-data benefit |
| Potential failure mode | §7.3 coverage cost; §9.4 price-assumption dependency; §14 |
| Simple baseline comparison | Current behavior, §1.1 |
| Validation results | A7 reproduces A1–A6. A12 asserts the Revision 1 figures, reproduces each Revision 1 gap, and verifies each Revision 2 correction. A16 verifies the Revision 3 corrections and the outcome decision table. A18 verifies the Revision 4 buyback-price condition |
| Hidden-test result | Not run: no VALIDATION or reserve evidence was read |
| Decision | Pending (§15) at proposal. Approved in part, bounded, on 2026-10-22 (§20) |

## 20. Owner decision (2026-10-22)

**Recorded** 2026-10-22 UTC, against reviewed head `ad46778bdfd540aeddbbfad077e947e0654c1c79` (Revision 4). Everything above this section is preserved as proposed. The embedded scripts A7, A12, A16 and A18 are unchanged.

### 20.1 Approved, as bounded methodology

- **AC-1 to AC-6:**
  - the enterprise-basis reverse DCF;
  - the measures M1 to M5, the §6.3 conversion and acquisition timing (§6.4), under IS-1 to IS-18;
  - the claims rule;
  - cash eligibility separate from N2, with `NET_DEBT` unchanged plus evidenced adjustment lines;
  - the exclusion of unresolved existing awards;
  - the `SBC_c` primitive with **SBC-2**, including the P2 amendments in §12 items 1 to 3.
- **AC-8:** the K5 replacement text and its consequential edits (§11).
- **AC-9:** the outcome rules O-1 to O-4, including the three separately recorded reason categories and the unchanged identifiability pass-through (§5.1).
- **AC-10:** T1 as the explicit terminal convention, **strictly within IS-18a to IS-18f** (§9.6; §12 item 6).
- **AC-11:** the exclusion of cash issuance (IS-17), with O-4 for such branches (§9.7; §12 item 7).
- **AC-12:** the restriction of future grants to the IS-16 instrument (§9.8).
- **AC-13:** naming the return-model assumptions R-1 to R-6 and keeping them separate from the accounting-basis checks (§5.2).

### 20.2 Limits of the approval

- It applies only to the stated scope.
- It does **not** establish:
  - general equivalence between the cost treatment and derived dilution;
  - real-data coverage;
  - operational readiness.
- Every equivalence shown in Appendix A holds only for its synthetic assumptions.
- The amendments approved here are recorded in this RFC. The quality-first RFC, `S0_DECISION_REQUEST.md`, `ENGINE_SPEC.md` and earlier approval records are **not** edited. Incorporating these decisions into them is separate, unauthorized work.
- **Q4 (K10) and Q5 (K11)** are resolved only to the extent of these bounded decisions. Their integration work is **not** complete.

### 20.3 Undecided

AC-7 and R-2 to R-6. These are:
- the grant and buyback price conventions;
- the valuation rate k;
- the exit-yield calibration;
- the path-to-scalar comparison.

R-1 remains a labelled caller assumption, as today. Because R-6 is undefined, every comparison remains `NOT_COMPARABLE` (O-2) until R-6 and every other prerequisite are satisfied.

### 20.4 Outside this approval

- D7 reconciliation, including the cash issuance its funding stress test implies.
- Broader financing treatments: a financing-identity amendment for issuance, or a general terminal or buyback reconciliation.
- Treatments for other award types.
- The Q2 rules, acceptance criteria and threshold, and any U6 question.
- Data acquisition and source-grounded manual records.
- Schemas (D17), implementation and activation.

### 20.5 Unchanged

- Outputs remain `SHADOW_ONLY`.
- TTM valuation stays disabled.
- `methodology_v2.5` stays inactive.
- S0c, S0d and S1 to S8 stay gated.
- The S0 gate is not passed.
- Production code and historical evaluations are unchanged.
- Draft PR #39 stays unmerged; this decision does not authorize merging it.

## 21. Owner decision on R-6 (2026-10-22)

**Recorded** 2026-10-22 UTC, after the read-only R-6 decision brief, at head `be7df8bccfadc9e06e74b12cbb72847ddc25ac26`. §20, including its statement that R-6 was undecided (§20.3), is preserved. The embedded scripts A7, A12, A16 and A18 are unchanged, and the check for this decision is appended as A19.

### 21.1 Approved scope: R-6 Alternative 1, the constant-parameter form

The owner's decision, as given:

> A comparison is defined only when the underwriting branch explicitly supplies:
> - the same snapshot base revenue R_0 and horizon N as the reverse DCF;
> - one constant revenue growth rate g over that horizon;
> - one constant FCFF margin m, on approved measure M5, in every forecast year;
> - one terminal growth rate g_T under the same enterprise-terminal convention used for the comparison.
>
> The reverse-DCF evaluation must use the branch's values for the two parameters held fixed. Compare the branch's stated value of the solved parameter with the implied value.
>
> Do not fit, average, smooth or otherwise transform a varying path to qualify. Do not alter its acquisition spending, SBC, financing or terminal assumptions to make it fit. A varying path or mismatched fixed parameter produces NOT_COMPARABLE, with R-6 named under the assumption reasons.
>
> This defines the comparison under the declared reverse-DCF assumptions. It does not reconcile or validate the separate P2 exit-yield return model, select any rate or price convention, establish identifiability, or turn a gap into an investment conclusion.

**The enterprise-terminal convention** is the reverse DCF's terminal on master: `F_N (1 + g_T)/(r − g_T)`, discounted to t = 0 (§1.1.1).

### 21.2 Alternative 2, corrected, and the rationale for Alternative 1

The read-only brief illustrated an equivalent-scalar approach (Alternative 2) with two synthetic paths:
- **Path A:** R_0 = 1,000, g = 5%, m = 10%.
- **Path B:** path A plus an acquisition closing at the start of year 1, with its price of 300 paid in year 1 and acquired revenue of 200 growing 5% at a 10% FCFF margin.

Both use N = 5, g_T = 2% and the enterprise Gordon terminal.

**The brief's error, corrected here.** The brief compared path B's two equivalent margins with an unchanged 10% and claimed the direction of the gap reversed. **That claim is withdrawn.** The same market price must be translated into an implied margin on each revenue path:

```text
R_B,t = 1,000·1.05^t + 200·1.05^(t−1) = 1,250·1.05^(t−1) = (25/21)·R_A,t     every forecast year
terminal scales by the same factor, so PV_unit(B) = (25/21)·PV_unit(A) at any r
a price implying m* = 10% on A's path  ⇒  m* = 10% × 21/25 = 8.4% on B's path   (same enterprise value)
```

| r (illustrative) | Implied, A's path | Implied, B's path | B's equivalent, on A's path | B's equivalent, on B's path | B value / market EV |
|---|---|---|---|---|---|
| 7% | 10.000% | 8.400% | 10.701% | 8.989% | 1.0701 |
| 8% | 10.000% | 8.400% | 10.470% | 8.795% | 1.0470 |
| 9% | 10.000% | 8.400% | 10.243% | 8.604% | 1.0243 |

After consistent conversion, the direction of the gap agrees on both paths, and both ratios equal B's value divided by the market's enterprise value. The rates are synthetic sensitivities, not a choice of R-1.

**Limitations of equivalent scalars that remain valid:**
- they depend on the discount rate and on the terminal assumptions;
- they lose timing and funding information: a constant-margin path with the same present value as B has the same scalar, but year-1 FCFF of about +110 rather than −175 at r = 8%, and a lower share of value in the terminal;
- they need a separately approved definition of the revenue path and terminal form.

**Rationale for Alternative 1.** It requires no equivalent-scalar definition and transforms nothing. It refuses, rather than compresses, paths whose timing, funding or terminal concentration differ from the constant-parameter form.

### 21.3 Outcome rules under the approved R-6

**Comparison (O-1 or O-2).**
- **O-1** requires all of the following:
  - IS-1 to IS-16 all `PASS`;
  - R-1 stated;
  - **R-6 satisfied**: the branch explicitly supplies R_0, N, a constant g, a constant m on M5 and g_T under the enterprise-terminal convention, and the reverse DCF evaluation uses the branch's values for the two fixed parameters.
- **O-2 `NOT_COMPARABLE`** otherwise. The reasons stay in separate categories:
  - **Accounting:** each IS-1 to IS-16 condition that is `FAIL` or `UNKNOWN`.
  - **Assumption:** R-1 not stated, or R-6 not satisfied, with R-6 named and the specific failure given: an item not supplied, a path not in constant-parameter form, a different R_0 or N, a different measure or terminal convention, or a mismatched fixed parameter.
- **The R-6-undefined category** of §5.1 no longer arises for new comparisons. It is kept for the historical record.

**Per-share return (O-3 or O-4).** IS-17, IS-18a to IS-18f and R-2 to R-5 govern only the per-share return. They do not enter the comparison outcome, and the comparison does not enter them.

**Identifiability.** It passes through unchanged under every outcome (§81.6). Satisfying R-6 does not establish identifiability.

**Real comparisons.** No current automated input can establish IS-1 to IS-8, IS-10 to IS-12 or IS-16 (§4), and R-1 is a caller assumption. Real comparisons therefore remain blocked by unmet prerequisites.

### 21.4 Still open, and unchanged

- **Open:**
  - AC-7 and R-2 to R-5;
  - D7 reconciliation, and broader financing and award treatments;
  - the Q2 rules and threshold, and any U6 question;
  - incorporating these decisions into the quality-first RFC, `S0_DECISION_REQUEST.md` or `ENGINE_SPEC.md`.
- **Not authorized:** data acquisition, schemas, implementation, activation and merging #39.
- **Unchanged:** every gate in §20.5.

### A19. R-6 decision checks (appended with §21)

```python
# R-6 decision checks, appended. A7, A12, A16 and A18 are unchanged. Synthetic only.
from fractions import Fraction as Fr

def close(a, b, tol=1e-9):
    return abs(a - b) < tol

# --- Consistent benchmark (§21.2): paths A and B of the R-6 brief; N = 5, g_T = 2% ---
N, gT = 5, 0.02
RA = [1000 * 1.05 ** t for t in range(1, N + 1)]
RB = [1000 * 1.05 ** t + 200 * 1.05 ** (t - 1) for t in range(1, N + 1)]
assert all(close(b / a, 25 / 21) for a, b in zip(RA, RB))      # B's revenue is 25/21 of A's in every year
assert Fr(1250, 1050) == Fr(25, 21)
FB = [0.10 * x - acq for x, acq in zip(RB, [300, 0, 0, 0, 0])]

def pv(flows, r):
    v = sum(f / (1 + r) ** t for t, f in enumerate(flows, 1))
    return v + flows[-1] * (1 + gT) / (r - gT) / (1 + r) ** N   # enterprise Gordon terminal on year N

for r in (0.07, 0.08, 0.09):                                   # illustrative sensitivities, not a choice of R-1
    unitA, unitB = pv(RA, r), pv(RB, r)
    assert close(unitB / unitA, 25 / 21)                         # same terminal scaling
    EV = 0.10 * unitA                                            # a market price implying m* = 10% on A's path
    implied_B = EV / unitB
    assert close(implied_B, 0.084)                               # the same price implies 8.4% on B's path
    eq_on_A, eq_on_B = pv(FB, r) / unitA, pv(FB, r) / unitB      # B's equivalent underwriting margins
    gap_A, gap_B = eq_on_A - 0.10, eq_on_B - implied_B
    assert (gap_A > 0) == (gap_B > 0)                            # direction agrees after consistent conversion
    assert close(eq_on_A / 0.10, eq_on_B / implied_B)            # both equal B's value / market EV
    print(f"r={r:.2f}: implied A 10.000%  implied B {implied_B:.3%}  eq A {eq_on_A:.3%}  eq B {eq_on_B:.3%}  "
          f"value/EV {eq_on_A / 0.10:.4f}")

# --- R-6 as approved (§21.1): explicit constant-parameter form; no fitting or transformation ---
def r6_reasons(branch, rdcf):
    reasons = []
    for key in ("R_0", "N", "g", "m", "g_T", "terminal_convention", "measure"):
        if key not in branch:
            reasons.append(f"R-6: {key} not supplied")
    if reasons:
        return reasons
    if not all(isinstance(branch[x], float) for x in ("g", "m", "g_T")):
        return ["R-6: path not in constant-parameter form"]        # never fitted, averaged or transformed
    if branch["measure"] != "M5" or branch["terminal_convention"] != rdcf["terminal_convention"]:
        reasons.append("R-6: measure or terminal convention differs")
    if branch["R_0"] != rdcf["R_0"] or branch["N"] != rdcf["N"]:
        reasons.append("R-6: R_0 or N differs")
    for key in ("g", "m", "g_T"):
        if key != rdcf["solved"] and branch[key] != rdcf["fixed"].get(key):
            reasons.append(f"R-6: fixed parameter {key} differs")
    return reasons

rdcf = {"R_0": 1000.0, "N": 5, "terminal_convention": "ENTERPRISE_GORDON_ON_FCFF_N", "solved": "m",
        "fixed": {"g": 0.05, "g_T": 0.02}}
branch_A = {"R_0": 1000.0, "N": 5, "g": 0.05, "m": 0.10, "g_T": 0.02,
            "terminal_convention": "ENTERPRISE_GORDON_ON_FCFF_N", "measure": "M5"}
branch_B = dict(branch_A, g=[0.25, 0.05, 0.05, 0.05, 0.05], m=[-0.14, 0.10, 0.10, 0.10, 0.10])
assert r6_reasons(branch_A, rdcf) == []
assert r6_reasons(branch_B, rdcf) == ["R-6: path not in constant-parameter form"]
assert r6_reasons(dict(branch_A, g_T=0.03), rdcf) == ["R-6: fixed parameter g_T differs"]
assert r6_reasons(dict(branch_A, N=7), rdcf) == ["R-6: R_0 or N differs"]
assert r6_reasons({k: v for k, v in branch_A.items() if k != "g_T"}, rdcf) == ["R-6: g_T not supplied"]

COMPARISON_CONDITIONS = tuple(f"IS-{i}" for i in range(1, 17))      # IS-17 and IS-18a-f govern only the per-share return

def comparison_outcome_r6(status, r1_stated, branch, rdcf, identifiability):
    accounting = [(c, status.get(c, "UNKNOWN")) for c in COMPARISON_CONDITIONS if status.get(c, "UNKNOWN") != "PASS"]
    assumptions = ([] if r1_stated else ["R-1 not stated"]) + r6_reasons(branch, rdcf)
    return ("O-1" if not (accounting or assumptions) else "O-2"), accounting, assumptions, identifiability

PASS = {c: "PASS" for c in COMPARISON_CONDITIONS}
assert comparison_outcome_r6(PASS, True, branch_A, rdcf, "IDENTIFIED") == ("O-1", [], [], "IDENTIFIED")
assert comparison_outcome_r6(PASS, True, branch_B, rdcf, "IDENTIFIED")[0] == "O-2"
assert comparison_outcome_r6(dict(PASS, **{"IS-10": "UNKNOWN"}), False, branch_A, rdcf, "UNDERIDENTIFIED") == \
    ("O-2", [("IS-10", "UNKNOWN")], ["R-1 not stated"], "UNDERIDENTIFIED")
assert comparison_outcome_r6(PASS, True, branch_A, rdcf, "MODEL_INAPPLICABLE")[3] == "MODEL_INAPPLICABLE"
assert comparison_outcome_r6({**PASS, "IS-17": "FAIL", "IS-18f": "FAIL"}, True, branch_A, rdcf, "IDENTIFIED")[0] == "O-1"
print("ALL R-6 CHECKS PASSED")
```

## 22. Merge record (2026-10-22)

**Authorization.** The owner authorized merging the reviewed approval record. §20 and §21, the proposal history and every earlier numerical result are preserved unchanged.

**Merge:**
- **Pull request:** PR #39 (`docs/rfc-accounting-comparison-contract`).
- **Head:** `ed2e7c6f3717ce4fca83a7425beed0b52ade5cbf`. The merge was pinned to this head and the branch is preserved.
- **Merge commit:** `7a3caf89021791f35ce71abd29b3abf320fde9cb`, at 2026-10-22T22:08:32Z, with parents `018a971f3ffc84184deb244ab2184dcda04f882c` and `ed2e7c6`.
- **Tree:** `5368abe85c93fea236e66442346b4ae73823b8d9`, identical to the prospective merge tree computed before merging.

**Checks performed before merging:**
- The working tree was clean.
- PR #39's head matched `ed2e7c6` and `master` matched `018a971`.
- The PR changed only this RFC and `IMPLEMENTATION_PLAN.md` §10.11, as additions only.
- The five embedded scripts (A7, A12, A16, A18, A19) had passed at the reviewed head, and their contents are unchanged by the merge.
- No production test run was needed, because no code changed.

**Status after the merge:**
- **Approved:** the bounded methodology of §20 and the R-6 constant-parameter comparison of §21.
- **Real comparisons remain blocked** by unmet prerequisites (§21.3).
- **Undecided:** AC-7 and R-2 to R-5.
- **Q4 and Q5** are resolved only to the extent of these bounded decisions, and the accounting contract is not operational.
- **Not authorized:** D7, the Q2 and U6 questions, financing and award treatments, data acquisition, schemas, implementation and activation.
- **Gates:** every gate stands. Outputs remain `SHADOW_ONLY`, TTM restrictions remain, `methodology_v2.5` is inactive, and the S0 gate is not passed.
