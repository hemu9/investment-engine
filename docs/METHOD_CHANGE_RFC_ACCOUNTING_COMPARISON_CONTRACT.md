# METHOD CHANGE RFC — Accounting Contract for Implied-vs-Underwritten Comparisons (K10, K11; K12 dependency)

**Status:** **PROPOSED — UNAPPROVED.** Revision 1, 2026-10-22 UTC (author's clock). A documentation proposal only.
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
| AC-2 | Cash-flow measures and the conditional reconciliation, with acquisition spending kept separate from ordinary reinvestment (§6) under initial-scope conditions IS-1 to IS-15 (§4) | Methodology, requires approval |
| AC-3 | Claims rule: no economic entitlement or obligation counted twice, none omitted without being recorded (§7) | Methodology, requires approval |
| AC-4 | Cash eligibility is separate from N2 validation. `NET_DEBT` is used unchanged only when an authorized source-grounded record establishes eligibility (§7.2) | Methodology, requires approval. **Does not** change `NET_DEBT` or N2 |
| AC-5 | Existing awards that are not resolved are excluded from the initial comparable scope (§8) | Methodology (scope), requires approval |
| AC-6 | SBC: one economic-cost primitive `SBC_c`; alternative SBC-2 (cost in the reverse DCF, derived dilution in P2) recommended over SBC-1 (§9) | Methodology; amends adopted P2 text (§12), requires approval |
| AC-7 | P2 grant-share and buyback price assumptions (§9.4) | **Open.** No convention is recommended for approval in this revision |
| AC-8 | K5 replacement wording; growth-only is never a substitute for basis consistency (§11) | Amends adopted P2/K5 text, requires approval |
| AC-9 | Unresolved comparison elements give `NOT_COMPARABLE` with the unmet conditions recorded (§5 C8); alternative in §7.3 | Methodology (affects what a human sees), requires approval |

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
P^e_t     issue price of other share issuance for cash
V_t       model valuation of one share at t under a stated discount rate k (a valuation convention, not a transaction price)
k         the discount rate used only to compute V_t
```

## 4. Initial-scope conditions

A comparison is basis-consistent only if **every** condition holds. Each condition is identified so that a record can name the ones that failed.

- **IS-1.** US GAAP filer. Interest paid and interest received are classified in operating cash flow.
- **IS-2.** One rate τ applies to operating taxes and to the interest tax shield, and taxes are paid in cash in the year incurred.
- **IS-3.** Taxable income equals pre-tax book income and is positive in every year. Interest is fully deductible in the same year. There are no NOLs, no interest-deduction limits and no deferred taxes.
- **IS-4.** Interest paid equals interest expense. There is no capitalized interest, PIK interest or amortization difference.
- **IS-5.** Operating cash flow contains no lease, factoring, supplier-finance or other financing-like items. No debt-like claim exists outside `NET_DEBT`'s debt representation.
- **IS-6.** Investing cash flows consist only of capex and Acq. There are no divestiture proceeds, purchases or sales of investments, or other investing items.
- **IS-7.** Acq is stated for every forecast year in which the revenue path includes acquired revenue (zero otherwise). After acquisition, the acquired business's flows are inside OCF.
- **IS-8.** Forecast `SBC_x = SBC_c` in every year, and its tax deduction is τ·SBC_c in the same year (consistent with IS-3). `SBC_c` covers future grants only.
- **IS-9.** `NET_DEBT` is SOLVED under the N2 contract at the snapshot date, and the stored evidence identifies the cash member as `CASH_AND_EQUIVALENTS`. Debt is at carrying value, labelled as such.
- **IS-10.** Cash eligibility (§7.2) is established by an authorized, source-grounded record, and I_r on bridge cash is excluded from FCFF.
- **IS-11.** An authorized, source-grounded record establishes that no share-based awards and no other potentially dilutive instruments (options, warrants, convertibles, contingently issuable shares) are outstanding at the snapshot date (§8).
- **IS-12.** There is a single class of common stock, and counts are split-consistent across the averaging period and the snapshot.
- **IS-13.** Both sides use the same adopted U6 denominator proxy, and the share element is resolved only as §10.4 allows.
- **IS-14.** The issuer is non-financial. For banks, insurers and brokers, debt and cash are operating items.
- **IS-15.** Every input on both sides is read under `RESEARCH_AS_OF(T)`. Every manual record cites sources publicly available by T, with conservative availability bounds.

**What current automated inputs can establish.** This follows from the definitions in §1.1.4 and was not measured: no input the engine ingests can establish IS-1 to IS-8 or IS-10 to IS-12 for any issuer. Under this RFC, a basis-consistent comparison therefore needs one of two things:
- authorized data acquisition, for the flow items;
- authorized, source-grounded manual records, for cash eligibility, awards and share classes.

Neither is authorized by this document.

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
  - **Revenue:** the revenue path includes acquired revenue exactly when Acq is deducted.
  - **Denominator:** existing claims only (§8, §10). No future-grant dilution.
- **C3. Underwriting.** P2's cash identity is unchanged (§6, M2). SBC follows §9.
- **C4. Conversion.** The underwriting branch's M5 is computed from its own projected M1, Acq, `SBC_c`, I_p, I_r and τ, under IS-1 to IS-8 (§6.3). The same equation, with `SBC_x` standing in for `SBC_c` as a labelled proxy, is the only permitted conversion of filing data.
- **C5. Claims rule.** No economic entitlement or obligation is counted twice, and none is omitted without being recorded as unresolved. A balance and the flows it generates are treated together (§7.1).
- **C6. Bridge.** Equity value = EV − `NET_DEBT` ± separately evidenced adjustment lines. An adjustment line never edits `NET_DEBT`.
- **C7. Point in time.** IS-15.
- **C8. Outcomes.** If every IS condition holds, the comparison is basis-consistent. Otherwise it is `NOT_COMPARABLE`, and the record lists the failed IS identifiers and the unresolved bridge or claim elements (AC-9).
- **C9. Comparison variable.** Per §11.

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

`Reinv` never contains Acq. The reverse DCF's implied margin is an after-acquisition margin, and its revenue path includes acquired revenue (C2).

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
- **Future grants** are a cost of future service. They are counted as `SBC_c` only (§9), never in today's claims.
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

### 9.3 Share recurrence under SBC-2 (P2-S)

Each projected year t, the transactions occur at year end in this order:

```text
1. dividends paid to the S_{t−1} shares of record:      d_t = Div_t / S_{t−1}
2. buyback executed:                                     B_t = BB_t / P^bb_t
3. future grants converted into shares:                  G_t = SBC_c,t / P^g_t
4. other issuance for cash:                              E_t = proceeds_t / P^e_t

S_t = S_{t−1} − B_t + G_t + E_t
```

The continuing holder's return is the IRR of:

```text
P_0 = Σ_{t=1..N} d_t/(1 + IRR)^t + (TV_N / S_N)/(1 + IRR)^N
```

Here TV_N is P2's terminal equity value (exit equity FCF yield, K5). The buyback cash goes to selling holders, not to continuing holders (P2: "A continuing holder receives dividends only").

### 9.4 Price assumptions, valuation convention and the model's own value (AC-7, open)

1. **Transaction prices are separate assumptions.** `P^g_t` (grant conversion), `P^bb_t` (buyback execution) and `P^e_t` (issuance) are stated separately. Setting them equal is itself an assumption that must be recorded.
2. **The valuation convention is a different thing.** `V_t` measures the value transferred: the value received by employees is `G_t · V_t`. Measuring every transfer at `V_t` is a valuation convention, not an assumption that any transaction executes at `V_t`.
3. **Equivalence condition.** The cost treatment (deduct `SBC_c`) and derived dilution give the same per-share value only when `G_t·V_t = SBC_c,t`, that is, when `P^g_t = V_t`. Appendix A4 shows equality for one zero-growth, zero-tax, fully vested example. Appendix A5 shows divergence (15.00 against 13.75) when `P^g_t = 0.8·V_t`. **This is not a general conversion rule.**
4. **Dependency on the model's own value.** Choosing `P^g_t = V_t` requires `V_t`, which depends on the share path that the grants change. Let `W_t` be the model value of all shares after the year-t grant, computed at a stated rate k from the branch's remaining distributions, terminal value and future `SBC_c`. Then:

   ```text
   V_t = W_t / S_t ,   G_t = SBC_c,t / V_t
   ⇒ V_t = (W_t − SBC_c,t) / (S_t − G_t)
   ```

   With an exogenous k, this has a closed form. If k is the branch's own IRR, it becomes a fixed-point problem in the IRR.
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

**Not amended:**
- D3 and the FCF metric definition;
- the SBC metric definition (SBC-2 is "through dilution", consistently with the reverse DCF's cost);
- P2's cash identity (M2);
- K5's equity-basis terminal value;
- D7 (left pending; no reconciliation is needed for this decision);
- U6;
- `NET_DEBT`;
- N2 and cash policy A;
- `ENGINE_SPEC.md`.

## 13. Alternatives

- **Equity-basis reverse DCF (levered margin, cost of equity, no debt subtraction).** Rejected for the revenue × constant-margin model: interest does not scale with revenue, so a constant levered margin hides an assumption that debt grows in proportion to revenue.
- **Growth-only comparison as an alternative to basis consistency** (adopted K5 wording). Rejected (§11). Implied growth inherits every basis error.
- **SBC-0 and SBC-1.** See §9.2.
- **Labelled cash-availability assumption.** See §7.3.
- **Period-end basic shares plus treasury-stock dilution as a general denominator.** Not proposed. It ignores option time value, drops out-of-the-money awards and vesting, recycles exercise proceeds at the very price being solved, needs a convertible treatment coordinated with the bridge, and needs data that is not ingested.

## 14. Limitations

- **The initial scope is deliberately narrow.** By definition (§4), no comparison is basis-consistent from current automated inputs.
- **Equivalence is shown for one example only.** The SBC-2 equivalence holds only under the Appendix A4 assumptions.
- **No ASC text was read.** Award treatments are therefore excluded rather than resolved.
- **The discount rate is not resolved here.** Its choice (WACC weights, cost of debt) remains a labelled caller assumption, as today.

## 15. Smallest owner decisions

**Methodology** (each needs explicit approval; none is approved by this document):
1. **AC-1:** enterprise-basis reverse DCF (C2).
2. **AC-2:** measures M1–M5, the §6.3 conversion, and IS-1 to IS-15.
3. **AC-3 and AC-4:** the claims rule, and `NET_DEBT` unchanged plus evidenced adjustment lines, with cash eligibility separate from N2.
4. **AC-5:** exclusion of unresolved existing awards from the initial scope.
5. **AC-6:** the `SBC_c` primitive plus SBC-2 (recommended), and the P2 amendments in §12 items 1–3. Alternative: SBC-1, with an explicit D7 proposal.
6. **AC-8:** the K5 replacement and the consequential edits in §11.
7. **AC-9:** unresolved elements give `NOT_COMPARABLE` (recommended), or the §7.3 alternative.

**Left open:**
- AC-7 price assumptions (before S2);
- D7;
- the Q2 rules, acceptance criteria and threshold;
- any U6 replacement;
- award-class treatments;
- materiality;
- scope extensions beyond IS-1 to IS-15.

**Data** (separate authorization; none given):
- automated ingestion of OCF, capex, acquisition spending, interest paid and received, income taxes paid and SBC expense;
- authorized, source-grounded manual records for cash eligibility (§7.2), awards (IS-11), share classes (IS-12) and other claims.

**Schema** (D17 approval):
- a basis declaration on `ExpectationsGap` and the underwriting records;
- bridge adjustment lines;
- a conversion record;
- per-branch `SBC_c`, interest and τ fields;
- a list of failed IS identifiers on `NOT_COMPARABLE` outcomes.

**Implementation:** separate slices, only after the decisions above.

**Activation:** none. TTM valuation stays disabled, v2.5 stays inactive, the S0 gate stays unpassed, and outputs stay `SHADOW_ONLY`.

## 16. Recommendation

1. Approve AC-1 to AC-6, AC-8 and AC-9 as methodology.
2. Keep AC-7, D7, Q2 and award treatments open.
3. Authorize nothing in data, schema, implementation or activation until separately requested.

## Appendix A: synthetic arithmetic

None of these are engine evaluations, market evidence or recommendations.

**Two kinds of calculation:**
- **[ENGINE]** results use the master formula (§1.1.1) with a fixed `S` and N = 5. Terminal growth is stated as g_T = 0 in every run. With g = g_T = 0 the formula reduces exactly to `P = (R·m/r − ND)/S`, since `Σ_{t=1..5} F/(1+r)^t + (F/r)/(1+r)^5 = F/r`.
- **[SCHEDULE]** results are hand-built per-share flows.

In every case, flows fall at year end and t = 0 is just after the year-0 flows. The script in A7 reproduces every figure.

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
| Validation results | Appendix A reproduces with the A7 script |
| Hidden-test result | Not run: no VALIDATION or reserve evidence was read |
| Decision | Pending (§15) |
