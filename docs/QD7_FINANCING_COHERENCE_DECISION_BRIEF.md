# QD-7 Decision Brief: Financing Coherence Between the Snapshot E and the Price Date d

**Status: PROPOSED — read-only decision brief. Revision 3,** 2026-10-23 UTC. It approves nothing.

**Revision history:**
- **Revision 1** (`618754a`, draft PR #45) is preserved in git.
- **Revision 2** (`da96b6a`) corrected it after the owner's review. The corrections are listed in §0.1.
- **Revision 3** (this text) corrects Revision 2 after a second review. The corrections are listed in §0.2.
- **History kept in place:**
  - Revision 1's examples and results are kept as identifiable history: §3 unchanged, the Revision 1 acceptance table in §7.3, and Appendix A.1 to A.4 with their output byte for byte.
  - Revision 2's acceptance table is kept in §7.2, and Appendix A.5 and A.6 with their output byte for byte.
  - Where a later revision corrects an earlier conclusion, the correction governs.

**What it changes:** nothing. No authority document, code, schema, data, record or research artifact is edited, and every rule below is a proposal.

**Pending the timing decision (2026-10-23):** further expansion of BC is paused. The event-screen proposal below remains pending the valuation-time decision in the companion [comparison valuation-time RFC](METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md), which is itself proposed and unapproved. Nothing else in this brief, and none of its diagnostics, was changed.

**Narrow decision recorded (2026-10-23):** the owner approved only NC-1 to NC-4 of the companion RFC (its §10). Comparisons are defined only at d = E; d > E is refused as `VALUATION_TIME_UNRESOLVED`. FD-0 is resolved only within that scope. This brief's broader proposals stay pending and unapproved: BC, FD-1 to FD-4, and Options 1 to 3 for d > E. Its text and diagnostics are unchanged.

**Base:** `origin/master` at `8597ec1028c4cddd4b38b75989fd05d256dfc46a`.

**Sources:** repository material and synthetic arithmetic only. No source or price was fetched, no research model was invoked, and no record was created.

**Gates: all unchanged.** Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed. Q2 remains unresolved for standalone valuation and P2's per-share return.

**How to read this brief.** Four kinds of statement are kept apart:
- **Approved authority:** §1, quoted or cited.
- **Proposed rules:** §5 to §8, marked *proposed*.
- **Synthetic examples:** §3 and Appendix A, invented and fully declared.
- **Observed research:** none is used. The completed Q2 study classified no financing event. Its 89 listed Arm A 8-K filings in (E, d₂] remain unreviewed (`STAGE1_REPORT.md` §6), and support no frequency statement.

**What the arithmetic shows, and what it does not.** The embedded script reproduces its arithmetic, and its identities hold **by construction** under the declared assumptions. A reproducible identity is **not** independent validation of the assumed economics. That includes:
- a market price that reflects the true state at d;
- a declared cash-flow schedule;
- a valuation-time convention.

### 0.1 Revision 2 corrections

| # | Revision 1 | Correction |
|---|---|---|
| R2-1 | The examples treated the forecast's present value as belonging to E, and drew general conclusions from that | **Valuation time is now examined first (§1.1).** Authority fixes year-end flow dating and discounting "to t = 0", but does not say which instant t = 0 is. That is an unresolved convention (VT-1 to VT-4), not one supplied implicitly |
| R2-2 | "Operating cash is coherent with `ND_E`"; "a rolled bridge double counts"; "Option 3 is the only route to coherence and coverage" | **Qualified or withdrawn.** Each holds only under a particular valuation-time convention. A finite-time example with a dated schedule separates forecast realization, forecast surprise and passage of time (A.5). X5 stays as a controlled zero-time illustration (§2, §3) |
| R2-3 | A.3 assumed equity accretes at the enterprise rate | **Superseded.** In A.5 the equity return is derived from the schedule and balance sheet, and differs from the enterprise rate (+3.6138% against +2.4114% for the quarter) |
| R2-4 | BCa exempted a payable settled in (E, d], while BCc failed on the same payable's line extinguishment. The outcome depended on whether both legs were recorded | **BCc now concerns an unreconciled change in the net bridge** (`ND − A`), not every gross line change. A settlement is neutral only if every leg is established and the net change is zero, and the legs are evaluated together as one event (§5.2; A.6, S1–S7) |
| R2-5 | A record carrying only `kind = BORROWING_RETAINED` passed when the absence standard was met | **Classification evidence is separated from the absence standard.** A known event's neutrality needs its own evidence. The absence standard covers only events not otherwise known. Established, contradicted and unestablished classifications are explicit, and missing details give a reason (§5.2; A.6, S8–S12, S22–S23) |
| R2-6 | A refusal hid conflicting evidence about another event; every conflict was treated as relevant | **All reasons are preserved, and conflicts are scoped.** A conflict blocks only if it changes the event's classification for this window (§5.2; A.6, S13–S14) |
| R2-7 | Categorical pricing statements ("an announced deal pending at d is priced at d"; "an event announced only after d cannot be in P_d") | **Withdrawn.** These are assumptions about market knowledge. BCb is now proposed as a conservative scope rule, not as a claim that every triggering event produced a pricing error. Announcement, closing, cancellation, payment and inclusion in the underwriting path are distinguished (§4, §5.2; A.6, S15–S21) |

### 0.2 Revision 3 corrections

| # | Revision 2 | Correction |
|---|---|---|
| R3-1 | "Under VT-A … BC plus the snapshot bridge is coherent for the synthetic classes examined"; "Option 2 is coherent only under a VT-A-type convention"; class O "under VT-A after moving back to E at r … is coherent" | **Withdrawn.** A.5 realized the anticipated 40 exactly at d, and that special timing made the snapshot-bridge value, moved back to E at r, equal V_E. With receipt at t = 0.25, d = 0.50 and the cash held at zero interest, the same mechanics give −0.9197 with no distribution or acquisition (A.7, K2). Fixing t = 0 at E does not by itself fix which quantity is moved between dates, at what rate, or how cash already received and the bridge's balances are treated. The timing candidates are now stated as explicit mechanics with limits (§1.2), and no convention is chosen |
| R3-2 | Option 2's `PASS` was described as coherence, conditional on FD-0 | **`PASS` is a conservative event screen for classes L and B, not proof of valuation coherence** (§5.2, §6.1). Classes O and T, and accruals on debt and cash balances (new row I in §2), remain outside BC under every candidate |
| R3-3 | A settlement was neutral only if the line extinguished equalled the whole line at E. A partial settlement (claim 100, 40 paid from eligible cash, 40 extinguished, 60 remaining) gave `FAIL` although Δ(`ND − A`) = 0 | **Settlements are reconciled at the claim level:** the line at E, the remaining claim at d, every payment with its funding, and every stated extinguishment. Neutral if the payments equal the established reduction and the stated extinguishments equal that same reduction, so no reduction counts twice. The remaining claim at d must now be established, including for full settlements. Excluding partial settlements is set out as an explicit alternative scope proposal, not as a non-zero bridge change (§5.2, §8 FD-2; A.8, S25–S30) |
| R3-4 | A cancelled business combination with an established non-zero termination payment and no established payment date gave `NO_EFFECT`, so the result could be `PASS` | **Unknown timing gives `UNKNOWN`.** A termination payment after d whose obligation arose in (E, d] is a claim outstanding at d, giving `FAIL`. If the date the obligation arose is unknown, the result is `UNKNOWN`: "not yet paid" is not proof of no bridge effect. Each fact is read only from records public by T (A.8, S31–S37) |
| R3-5 | Found while making R3-4: a cancellation after d with no established announcement date and no termination payment also gave `PASS` | **`UNKNOWN`:** the deal was pending at d if it was announced by d (A.8, S38) |

## 0. The question

**Under what proposed conditions should an implied-versus-underwritten comparison use `NET_DEBT` at E with an unadjusted market price at d?**

**Scope:**
- **In scope:** non-share financing and claims changes between E and d, meaning distributions, business combinations and disposals, borrowing and repayment, claims outside `NET_DEBT`, and cash eligibility or C6 lines.
- **Out of scope:**
  - **Share events.** Buybacks, issuance and split-type events, including mixed ones, are governed by the approved share rules (IS-13Ce and IS-13Cf, with the QD-10 limits) and are not redesigned here.
  - **TTM, the standalone reverse DCF and P2's per-share return.**

## 1. Approved authority this brief keeps intact

| Item | Approved text or effect | Source |
|---|---|---|
| **C6** | "Equity value = EV − `NET_DEBT` ± separately evidenced adjustment lines. An adjustment line never edits `NET_DEBT`." With signs: equity = EV − `NET_DEBT_E` + Σ a_j, so EV = P_d·S + `NET_DEBT_E` − Σ a_j | [Accounting RFC](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md) §5 (C6); [share-denominator RFC](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md) §1 |
| **IS-9 and IS-10** | `NET_DEBT` is SOLVED at the snapshot date. Cash eligibility is established by an authorized, source-grounded record (§7.2: "Issuer disclosures at the snapshot date") | Accounting RFC §4, §7.2 |
| **IS-7** | A forecast acquisition states its closing year (from which its revenue and operating flows are included) and its payment schedule (`Acq_t`), separately | Accounting RFC §4 |
| **IS-15** | Every comparison input is read under `RESEARCH_AS_OF(T)` | Accounting RFC §4 |
| **R-6** | The branch supplies the same R_0 and N, one constant g, one constant m on M5 and g_T. A varying path is never transformed to qualify. "Do not alter its acquisition spending, SBC, financing or terminal assumptions to make it fit" | Accounting RFC §21.1 |
| **SN-C** | E is the latest snapshot-revenue period end at T, selected first and then validated. There is no fallback to an older period and no weighted-average proxy. `NET_DEBT` is resolved at E | Share-denominator RFC §3.0, §9 |
| **Ordering** | E ≤ d ≤ T | Share-denominator RFC §3.0 |
| **IS-13Cf, QD-10** | Changes in economic claims through shares in (E, d] are refused when visible. Pure basis changes go to IS-13Ce. An unestablished classification earns no exception. No rescaling or roll-forward | Share-denominator RFC §3.1, §9.2 |
| **QD-6** | The absence-of-event standard is unapproved. "Neither a search log nor a model's assertion supplies it." | Share-denominator RFC §9.1 |
| **QD-7** | Left unresolved. None of the options is selected: not the stated limitation, not a refusal rule, not a roll-forward | Share-denominator RFC §9.1 |
| **Freshness** | `valuation_date_gap_days` records the snapshot's age at the price date. "No freshness threshold is applied; none is approved" | `reverse_dcf.py:139-141` |
| **Point-in-time modes** | `RESEARCH_AS_OF` and `OPERATIONAL_REPLAY_AS_OF` are defined in [`data_model.md`](data_model.md) §2.1, and are not redefined here | `data_model.md` §2.1 |
### 1.1 Valuation time: what authority specifies, and what it leaves open

| Question | What approved authority says | Status |
|---|---|---|
| **Dates of forecast cash flows** | "All flows are for fiscal year t and fall at year end unless stated" (accounting RFC §3). The engine computes `F_t = R_0(1 + g)^t · m` for t = 1..N, discounted by `(1 + r)^t` (`reverse_dcf.py:503`) | **Specified:** year-end flows, indexed from the snapshot fiscal year |
| **Valuation instant (t = 0)** | R-6: the terminal value is "discounted to t = 0". The engine's docstring speaks of "equity value at the valuation date", and `valuation_date_gap_days` records the snapshot's age "at the price date" (`reverse_dcf.py:131-141`) | **Unresolved (VT-1).** Neither text states whether t = 0 is E, d or another instant. Discounting an E-dated year-end schedule by t years treats t = 0 as E. Comparing the result with a price at d treats the value as belonging to d. No approved text reconciles the two |
| **Cash flows realized between E and d** | Under the year-end convention, the model has no flow inside (E, d] unless d is a full year or more after E. Real cash accrues during the year | **Unresolved (VT-2).** No text says how cash realized in (E, d] relates to F_1: whether it is part of F_1, already in the bridge at d, or both |
| **Discount instant of the terminal value** | "discounted to t = 0" | **Specified relative to VT-1,** and therefore unresolved with it (VT-3) |
| **The rate for aligning E and d** | R-1: the discount rate is a labelled caller assumption (an enterprise-level rate under C2). No text defines a rate for moving a value between E and d | **Unresolved (VT-4).** The enterprise rate is not the equity return (A.5) |

**Two candidate conventions.** They are described here, and neither is proposed:
- **VT-A:** t = 0 is E. The schedule is dated from E, and a market value observed at d is moved back to E at a declared rate.
- **VT-B:** t = 0 is d. The schedule is re-dated to d, so the flows already realized in (E, d] are removed from the forecast.

The current engine discounts an E-dated schedule and divides by a price at d without moving either. That matches neither convention exactly, and is the existing, disclosed elapsed-time limitation (no freshness threshold is approved).

**Revision 3:** the two one-line descriptions above name an instant only. They do not say which quantity is moved, at what rate, or how cash already received and the bridge's balances are treated. §1.2 states those mechanics.

### 1.2 Timing candidates: mechanics and limits (Revision 3)

**Setting:** Appendix A.7, which uses A.5's schedule with 40 at t = 0.25 and 110 + 1,500 at t = 1, and r = 10%. The market prices the true state at d, which is a synthetic assumption. Every figure below is an identity under the declared assumptions, not evidence that the assumptions hold.

**Four quantities are kept apart:**
1. **Remaining operating cash flows** (those after d), discounted at r. This is V_d.
2. **Operating cash already received** in (E, d], and how it accumulates from receipt to d.
3. **The bridge's balances:** debt, eligible cash and C6 lines at E and at d, including accrued interest.
4. **The quantity moved between E and d,** and the rate used to move it.

**The cases in A.7:**
- **K1:** 40 received at d = 0.25.
- **K2:** 40 received at t = 0.25, with d = 0.50 and the cash held at zero interest.
- **K3:** as K2, with the cash accumulating at exactly r. This is a control, not a proposal for real cash.
- **K4:** as K2, with debt accruing unpaid interest at a declared 6% and counted in `ND_d`. Synthetic only: whether accrued interest belongs in `NET_DEBT` is IS-9's question and is not decided here.

| Candidate | Mechanics | Result against the reference (K1 / K2 / K3 / K4) | What it needs, and its limits |
|---|---|---|---|
| **Current engine** | EV_snap at d, not moved, compared with an E-dated schedule | +36.2355 / +72.3802 / +73.3448 / +51.6861 against V_E | The existing, disclosed elapsed-time limitation |
| **VT-A, M1** (A.5's mechanics) | t = 0 is E. The whole snapshot-bridge EV, `P_d·S + ND_E − A_E`, is moved from d to E at r | 0.0000 / **−0.9197** / 0.0000 / **−20.6507** against V_E | **It equals V_E only if all of these hold:** (a) the operating cash realized in (E, d] is held as eligible cash until d; (b) it grows at exactly r from receipt to d (trivially true when received at d, as in A.5); (c) debt, other cash and C6 lines change in no other way, including accrued interest. The residual is the realized-cash term plus the balance terms (K2: −0.9197 + 0; K4: −0.9197 − 19.7311). M1 applies the enterprise rate to cash and debt balances, which authority does not supply (VT-4). Checking (a) to (c) needs evidence about balances in (E, d] |
| **VT-A, M2** | t = 0 is E. Only the market equity `P_d·S` is moved to E; `ND_E` and `A_E` stay at E | +11.7730 / +22.3490 / +23.2687 / +2.6180 against V_E, moved at r | It needs an equity rate, and the equity return is not r (A.5). The figures use r only to show that changing the quantity moved changes the result |
| **VT-A, balance by balance** | V_d is recovered from the bridge at d, moved to E at r, and the present value at E of the flows realized in (E, d] is added | Not computed separately; it equals V_E by construction | It needs the bridge at d (Option 3's evidence) and a treatment of realized flows (VT-2). It is no longer a snapshot bridge |
| **VT-B** | t = 0 is d. The schedule is re-dated to d, the flows realized in (E, d] are removed from it, and the bridge is rolled to d | EV_roll − V_d: 0 in every case. EV_snap − V_d: +40.0000 / +40.0000 / +40.9645 / +19.3059 | It needs the balances at d (Option 3) and a re-dated schedule, which departs from year-end flows indexed from the snapshot fiscal year. With `ND_E` retained, it is off by the change in net debt |

**What follows:**
- **No candidate is chosen.** Choosing t = 0 = E does not settle which quantity is moved, at what rate, or how cash already received and balance changes are treated. Those are part of FD-0.
- **Each candidate either needs the bridge's balances at d, or carries a residual that depends on balance behaviour.** BC (§5.2) does not test that behaviour.
- **This is not a general valuation model.** The table only separates the terms that make each mechanic equal or differ from its reference in the synthetic setting.

## 2. What goes wrong, and what does not

**The bridge identity.** Write V for operating enterprise value, D for debt, C for eligible cash, `ND = D − C`, and A for the sum of signed C6 lines. If the price on date d reflects the true state at d (a synthetic assumption):

```text
EV_snap = P_d·S + ND_E − A_E  =  V_d + (ND_E − ND_d) − (A_E − A_d)
EV_roll = P_d·S + ND_d − A_d  =  V_d
```

**Whether either value is the "right" one depends on the reference.** The reference is the operating value the comparison's parameters describe, and that depends on VT-1 and VT-2.

**Classes of change between E and d** (Revision 2: rows O and T are qualified):

| Class | Examples | Snapshot bridge (`ND_E`) | Rolled bridge (`ND_d`) |
|---|---|---|---|
| **N. Swaps between debt and eligible cash** | Borrowing held as eligible cash; repayment from eligible cash | No bridge change (X1, X2) | No bridge change |
| **O. Realization of anticipated operating cash** | Ordinary cash generation or use | **Convention-dependent.** In the zero-time illustration (X5) it is coherent. Under VT-A, moving the whole EV back to E at r (M1) gives +0.0000 only when the cash is received at d (A.5) or accumulates at exactly r until d (A.7, K3); held at zero interest for 0.25 years it gives −0.9197 (A.7, K2). *Revision 3: Revision 2 called this coherent under VT-A without that condition.* Under VT-B, it is off by the realized cash (A.5: +40.0000) | **Convention-dependent.** Under VT-B, it is coherent (A.5: +0.0000). Under VT-A with an E-dated forecast, the realized cash is omitted (A.5: −39.0582 after moving back). Revision 1's statement that rolling "double counts" holds only under that convention |
| **O′. Forecast surprise** | Realized cash differs from the schedule | The difference is real new information under either bridge (A.5, surprise: −14.6468 under VT-A moved back to E) | The same |
| **L. Value leaving to claimants; unreconciled claims, eligibility or C6 changes** | Dividend paid or gone ex; payable unsettled at d; restriction released | **Signed error** under either convention (X3, X3b, X6) | Coherent, if every claim and line is reconciled |
| **B. Operating assets that the E-based forecast does not contain** | An acquisition or disposal closed in (E, d], or pending | The deal's net effect is attributed to R_0's path. It looks clean only if price equals value (X4a, X4b) | Acquired value is attributed to the old revenue unless the forecast is re-based, and re-basing must not deduct a price already paid (A.2) |
| **T. Passage of time** | No event | Value accretes; how to treat it is VT-1 and VT-4 | The same: no cash moves |
| **I. Accruals and returns on bridge balances** (Revision 3) | Interest accruing on debt; interest earned on cash | A change in `ND` that the snapshot bridge attributes to operating value (A.7, K4: −19.7311 in M1's residual). BC does not screen it. Whether accrued interest belongs in `NET_DEBT` is IS-9's question | Coherent if the balances at d are established |

**What follows:**
- **Classes L and B are bridge problems under every convention considered.** That is why BC (§5.2) targets them.
- **Classes O, T and I are convention and balance problems.** No event rule resolves them. They depend on FD-0 (§8) and, under every candidate in §1.2, on how the bridge's balances behave in (E, d].
- **Revision 1's conclusions on these classes are withdrawn.** It said operating cash is always neutral under the snapshot bridge, that rolling always double counts, and that Option 3 is the only route to coherence and coverage. Under VT-B, the rolled bridge with a re-dated forecast is the coherent one for class O. ~~Under VT-A, the snapshot bridge moved back to E is.~~ *Revision 3: under VT-A, the snapshot bridge moved back to E is coherent for class O only under the balance conditions in §1.2 (A.7).* Either way, classes L and B still need refusal or reconciliation.

## 3. Synthetic examples

**Declared setting** (Appendix A, all invented):
- the engine formula of `reverse_dcf.py:503`, with g = g_T = 0, N = 5, r = 10% and R_0 = 1,000;
- S = 100 shares, unchanged throughout;
- at E: V = 1,500, D = 700, eligible C = 200, so `ND_E` = 500 and equity is 1,000 (P_E = 10.00);
- the market prices the true state at d;
- the implied margin is computed only after reconciling `equity = V − ND + A` at both dates.

**Two kinds of case:**
- **Bridge-only sensitivities** hold operating value fixed and change only debt, cash or C6 lines.
- **Operating changes** alter operating assets or realized cash flows. They are labelled, and are not presented as bridge sensitivities.

| Case | Kind | Equity at d | Debt | Eligible cash | `ND_d` | C6 at d | EV, snapshot bridge | EV, rolled bridge | m*, snapshot / rolled |
|---|---|---|---|---|---|---|---|---|---|
| X0 no event | bridge-only | 1,000 | 700 | 200 | 500 | 0 | 1,500 | 1,500 | 15.0000% / 15.0000% |
| X1 borrow 200, held as eligible cash | bridge-only | 1,000 | 900 | 400 | 500 | 0 | 1,500 | 1,500 | 15.0000% / 15.0000% |
| X2 repay 100 from eligible cash | bridge-only | 1,000 | 600 | 100 | 500 | 0 | 1,500 | 1,500 | 15.0000% / 15.0000% |
| X3 dividend 50, ex-date and payment in (E, d] | bridge-only | 950 | 700 | 150 | 550 | 0 | **1,450** | 1,500 | **14.5000%** / 15.0000% |
| X3b dividend 50, ex-date in (E, d], paid after d | bridge-only | 950 | 700 | 200 | 500 | −50 (payable) | **1,450** | 1,500 | **14.5000%** / 15.0000% |
| X4a acquisition: 300 paid (200 cash + 100 debt) for operating value W = 360 | operating change | 1,060 | 800 | 0 | 800 | 0 | **1,560** | 1,860 | **15.6000%** / 18.6000% (both on R_0's path) |
| X4b the same, with W = 300 | operating change | 1,000 | 800 | 0 | 800 | 0 | 1,500 | 1,800 | 15.0000% / 18.0000% |
| X5 operating cash +40 realized (τ = 0) | operating change | 1,000 | 700 | 240 | 460 | 0 | 1,500 | **1,460** | 15.0000% / **14.6000%** |
| X5b operating cash −40 used (τ = 0) | operating change | 1,000 | 700 | 160 | 540 | 0 | 1,500 | **1,540** | 15.0000% / **15.4000%** |
| X6 C6 line −100 (restricted cash) at E; eligible at d | bridge-only | 1,000 | 700 | 200 | 500 | 0 | **1,600** | 1,500 | **16.0000%** / 15.0000% |
| X6b C6 line −100 at E and d | bridge-only | 900 | 700 | 200 | 500 | −100 | 1,500 | 1,500 | 15.0000% / 15.0000% |

**Reading the table:**
- **The reference** for every row is the E-based forecast's operating value, 1,500 (m* = 15.0000%).
- **X4a and X4b** are read on R_0's pre-acquisition path, so their "error" is the attribution of the deal to the old business. That is not a measure of the deal's quality.
- **X5 and X5b** suppress time value (τ = 0) to isolate the realization of anticipated cash flows. A.3 shows the time effect separately.
**Revision 2 note on §3.** The table above is Revision 1 history and is unchanged.
- **X5 and X5b are a controlled zero-time illustration.** The value realized is moved instantly into cash. They do not show that operating cash is neutral in finite time; A.5 does that, conditionally on a convention.
- **A.3's equity-accretion assumption is superseded** (R2-3).

## 4. Timing

**Each event has several dates, and they need not coincide.**

| Event | Dates | What moves when |
|---|---|---|
| Cash dividend | Declaration; ex-date; record date; payment | The liability arises at declaration, the entitlement separates from the share at the ex-date, and cash leaves at payment. Between the ex-date and payment, the share no longer carries the dividend while cash is unchanged (X3b). How the market price behaves is an assumption, not a consequence of these dates |
| Business combination or disposal | Announcement (a proposal or an agreement); closing or cancellation; payment of the price, possibly deferred or in instalments; any termination payment | Operating assets and the price move at closing and payment. A cancellation can involve a termination payment. A pending proposal is not a completed transaction. Whether the underwriting path includes the transaction is a separate fact (IS-7) |
| Borrowing or repayment | Commitment; drawdown; repayment | No change in the bridge **if** the proceeds are retained as eligible cash, or the repayment comes from eligible cash or new debt. Those classifications need evidence |
| Settlement of a bridge claim | Payment; extinguishment of the line | Cash (or new debt) and the claim line move together. Both legs need evidence |
| Eligibility or C6 change | Effective date; disclosure | The claim changes at the effective date. Evidence may arrive later |

**Effective time, public availability and recorded time are separate fields** (`data_model.md` §2.1).
- **Effective time** places an event relative to (E, d].
- **Public availability** decides visibility at T under `RESEARCH_AS_OF(T)`.
- **Recorded time** matters only to `OPERATIONAL_REPLAY_AS_OF`, which the comparison does not use (IS-15).

**What the dates of an announcement do and do not show.**
- **No pricing inference.** Whether the market price at d reflects a transaction depends on what the market knew, which an announcement date alone does not establish.
- **BCb as a scope rule.** BCb is therefore proposed as a conservative **scope rule**, applied to transactions closed in (E, d] or announced (public) by d and pending at d. It does not claim that each such event produced a pricing error.
- **Announcements after d** lie outside the proposed scope. That is a scope choice, not a claim that they could not have affected the price (FD-2).

**Late disclosure is distinct from backfill.**
- **Late-public:** an event effective in (E, d] but public only after T is invisible at T, and cannot make the classification at T `FAIL` or `UNKNOWN` (A.6, S19).
  - **Without an approved absence standard:** the result at T is `UNKNOWN` because that standard is not met.
  - **With a standard met:** it is `PASS` at T.
  - **At a later cutoff T₂:** the event becomes visible and gives `FAIL`. That is a separate evaluation, stored alongside the first, which is never rewritten.
- **Backfilled public evidence:** evidence public before T but recorded after T is eligible under `RESEARCH_AS_OF(T)`.

**"No event found" is not proof of absence.** Without an approved QD-6 standard, the absence of other events cannot be established, however thorough the search.

## 5. The three recorded options

**These apply only to classes L and B.** Classes O, T and I depend on FD-0 and on balance behaviour under every option (§1.2).

### 5.1 Option 1: retain the snapshot bridge with an explicit limitation

| Aspect | Analysis |
|---|---|
| **What the output means** | The parameter implied by P_d and the bridge at E. Nothing between E and d is tested |
| **What it could misleadingly imply** | That the parameter reflects operating expectations only. Class L and class B effects (X3, X3b, X6, X4a) would appear as changes in operating expectations, with a predictable sign and no visible flag |
| **Evidence needed** | None beyond the approved inputs. Naming the events would need Option 2's evidence |
| **Missing or conflicting evidence** | No effect on the outcome; the label applies to every comparison |
| **Dependence on QD-6** | None |
| **Changes required** | **Methodology:** approve the limitation and its wording, which changes how a human reads every comparison. **Schema:** a limitation field (D17). **Data:** none |

### 5.2 Option 2: refuse comparisons when defined intervening events undermine coherence (revised)

**The proposed bridge-coherence condition BC.** It applies to comparisons (O-1/O-2) only, uses the approved vocabulary (`PASS`, `FAIL`, `UNKNOWN`), and is evaluated under `RESEARCH_AS_OF(T)` with E ≤ d ≤ T.

**How events are handled:**
- **One event, all legs.** Every visible record is attached to an event identity. Repeated descriptions of the same event merge into one event; they are never counted twice. All legs of an event are evaluated together.
- **Classification evidence is separate from the absence standard.** A known event is classified only from evidence about **that event**:
  - **established** → its rule applies;
  - **contradicted or unestablished** → `UNKNOWN`, with the reason.

  The QD-6 absence standard covers only events **not otherwise known**. It never establishes that borrowing proceeds stayed in eligible cash, that a repayment had a stated funding source, or that a payable was in the bridge at E.
- **Every reason is preserved.** Overall status is `FAIL` if any event fails, otherwise `UNKNOWN` if any is unknown or the absence standard is not met, otherwise `PASS`. Every event's reasons are kept, including `UNKNOWN` reasons beneath a `FAIL`.
- **Conflicts are scoped.** A conflict between descriptions of an event blocks only if it changes that event's classification for this window. A conflict that does not is recorded as a note. Conflicts are never resolved by recency or source rank.
- **Settlements are reconciled at the claim level** (Revision 3). Every payment in (E, d] against one claim is evaluated together with that claim, and every leg is kept. With claim magnitudes, the line at E L₀, the remaining claim at d R_d, payments P_i and stated extinguishments X_i, Δ(`ND − A`) = ΣP_i − (L₀ − R_d). The settlement is neutral only if:
  - L₀, R_d and each payment's amount, funding (eligible cash or new debt) and extinguishment are established;
  - ΣP_i = L₀ − R_d, so the net bridge change is zero; and
  - ΣX_i = L₀ − R_d, so no reduction of the claim is counted twice.

  Full and partial settlements are treated alike. If ΣP_i ≠ L₀ − R_d the result is `FAIL`, and the reason states any excess of stated extinguishments over the reduction. If the payments reconcile but the stated extinguishments do not, the result is `UNKNOWN`. Excluding partial settlements despite a matched bridge would be a separate scope rule (FD-2), not a non-zero bridge change.
- **Unknown timing never passes** (Revision 3). A known termination payment whose payment date is not established is `UNKNOWN`. An obligation outstanding at d is not proof of no bridge effect: if it arose in (E, d] it is a claim, giving `FAIL`, and if the date it arose is not established the result is `UNKNOWN`. The direction of the payment does not matter. Every fact, including payment and obligation dates, comes only from records public by T.

| Sub-condition | `FAIL` | Neutral (`PASS` for this event) | `UNKNOWN` |
|---|---|---|---|
| **BCa** Distributions | Ex-date in (E, d]; or a payment in (E, d] whose claim was established as absent from the bridge at E; or payments that differ from the claim's established reduction (a non-zero net bridge change) | Payments in (E, d] against a claim that was in the bridge at E, **reconciled at the claim level** (above): full or partial | Any leg, the remaining claim at d, the ex-date or the payment date not established; stated extinguishments that do not reconcile; a conflict that changes the classification |
| **BCb** Business combinations and disposals (scope rule) | Closed in (E, d]; announced (public) by d and pending at d; a termination payment in (E, d]; a termination obligation that arose in (E, d] and was outstanding at d | — (outside scope: closed by E; announced after d; cancelled with no termination payment; a termination payment made by E, or after d with its obligation arising by E or after d) | Status, dates or termination amount not established; a termination payment date not established; for a payment after d, the date the obligation arose not established; for a deal cancelled after d, the announcement date not established; a conflict that changes the classification |
| **BCc** Claims and eligibility | An **unreconciled** change in the net bridge (`ND − A`) in (E, d]: a new claim, an eligibility change, an established claim balance change with no settlement leg, or settlement payments that differ from the reduction | A line change reconciled as part of a claim-level settlement (above) | Cause, date, remaining balance or a leg not established |
| *Swaps* | — | Borrowing with retention as eligible cash established; repayment with its funding established | Retention or funding not established or contradicted (the use of the proceeds is then unclassified) |

**Inclusion in the underwriting path is recorded but waives nothing.** It does not lift BCb. An acquisition in the path generally fails R-6's constant-parameter form anyway.

| Aspect | Analysis |
|---|---|
| **What the output means** | `PASS`: every known event of the defined kinds is classified neutral on established evidence, **and** the absence standard (QD-6) is met for other events. **It is a conservative event screen, not proof of valuation coherence** (Revision 3). It does **not** mean the bridge is reconciled to d, or that classes O, T and I are resolved: those depend on FD-0 and on balance behaviour that BC does not test (§1.2) |
| **What it could misleadingly imply** | That `PASS` covers every incoherence, or that `FAIL` proves a pricing error. Neither holds: BCb is a scope rule, and the kinds are not claimed to be complete |
| **Evidence needed** | Dated, event-level records: distributions with ex-dates, payment dates, amounts and bridge lines at E; for settlements, the remaining claim at d (d need not be a reporting date; how often such evidence exists was not measured); business-combination status, announcement, closing, cancellation, and termination amounts, payment dates and obligation dates; claim, eligibility and C6 changes with their cause and links; and, for known swaps, retention or funding evidence. P-8-style records or new acquisition, neither authorized |
| **Missing or conflicting evidence** | Missing details → `UNKNOWN` with the reason, never an exemption. Conflicts → `UNKNOWN` if they change the classification, otherwise a note |
| **Dependence on QD-6** | Hard for `PASS`, as for IS-13Ce and IS-13Cf |
| **Changes required** | **Methodology:** a new comparison condition, amending the approved comparison conditions. **Schema:** event records with legs and identities, and BC statuses (D17). **Data:** event evidence |

### 5.3 Option 3: reconcile the bridge to d (needs a separate roll-forward proposal)

| Aspect | Analysis |
|---|---|
| **What the output means** | The parameter implied by P_d and a bridge at d, reconstructed from E by event-level flows |
| **What it could misleadingly imply** | Reconciled precision that depends on flow completeness. Under VT-A with an E-dated forecast, a rolled bridge omits realized cash (A.5). For acquisitions, the forecast must be re-based without deducting a price already paid (A.2). **Revision 1's claim that Option 3 is the only route to both coverage and coherence is withdrawn.** ~~Under VT-A, a snapshot bridge moved back to E handles class O.~~ *Revision 3: under VT-A, a snapshot bridge moved back to E handles class O only under the balance conditions in §1.2. Recovering the reference without them needs the bridge at d, which is this option's evidence.* Classes L and B need either Option 2's refusal or Option 3's reconciliation |
| **Evidence needed** | Every flow in (E, d] that changes debt, eligible cash, claims or C6 lines, with dates and amounts, plus the convention-specific operating treatment (VT-2) |
| **Missing or conflicting evidence** | A missing flow corrupts `ND_d` unless completeness is established. Conflicts → `UNKNOWN` |
| **Dependence on QD-6** | Yes: completeness is an absence claim |
| **Changes required** | **Methodology:** a roll-forward proposal amending the snapshot-date bridge (IS-9, IS-10, C6 at E), interacting with SN-C and R-6, and requiring FD-0. **Schema:** a flow ledger. **Data:** intra-period flows |

## 6. Recommendation

### 6.1 Proposed: Option 2 (BC, as revised in §5.2), as a conservative event screen

**What is proposed:**
- **BCa, BCb and BCc** with claim-level settlement reconciliation (full and partial), event-level classification evidence, unknown timing never passing, preserved reasons and scoped conflicts.
- **No waivers, no materiality threshold, no maximum snapshot age, no completeness assumption and no roll-forward.**

**What it is, and what it is not.** BC refuses a comparison when a defined class L or class B event is visible in (E, d], or when such an event cannot be classified. That makes it a conservative event screen. **A `PASS` is not proof that the comparison is coherent as a valuation.** BC's evaluation does not depend on FD-0, but what a `PASS` comparison means does.

**Does the valuation-time question limit the recommendation? Yes, more than Revision 2 stated.**
- **Withdrawn (Revision 2 text):** "Under VT-A … BC plus the snapshot bridge is coherent for the synthetic classes examined", and "So FD-0 must be decided before Option 2 can be adopted as coherent". Both rested on A.5's special timing (R3-1).
- **What BC addresses:** classes L and B.
- **What no candidate convention resolves on its own:** classes O, T and I.
  - **Under VT-A with M1,** the snapshot bridge recovers the reference only if the realized cash accumulates at r until d and no other balance changes. A.7 gives −0.9197 for 0.25 years at zero interest, and −20.6507 with debt accruing at 6%.
  - **Under VT-B,** retaining `NET_DEBT` at E is off by the change in net debt (A.5 and A.7: +40.0000).
  - **Without those balance conditions,** recovering the reference needs the bridge at d, which is Option 3's evidence.
- **So Option 2 is proposed as a screen only.** Whether a screen is enough is the owner's decision. If coherence is required rather than a screen, retaining `NET_DEBT` at E is not enough under any candidate in §1.2 unless the balance conditions are established. A reconciliation (Option 3), or a separately approved treatment of the residual such as a materiality rule, would then be needed. This brief proposes neither.

### 6.2 Coverage and evidence costs (no empirical estimate)

**Today:** no new blocking dependency. Every comparison is already blocked by QD-6 (IS-13Ce, IS-13Cf) and by other prerequisites (accounting RFC §21.3).

**After QD-6 and FD-0:**
- **Coverage.** Refusals occur whenever a defined event is visible in the window. Known swaps or settlements whose legs are not evidenced are `UNKNOWN`, and evidence requirements are stricter than in Revision 1. Revision 3 adds the remaining claim at d for every settlement, and payment and obligation dates for termination payments. **How often either happens was not measured.**
- **Evidence.** Event-level records with legs must be acquired or recorded; neither is authorized.

### 6.3 The decisive tradeoff

**Two decisions.** Revision 2 ordered them, with FD-0 deciding whether `NET_DEBT` at E could be coherent at all. Revision 3 withdraws that ordering: no candidate in §1.2 makes it coherent for classes O, T and I without balance conditions that BC does not test.
- **FD-0, the valuation-time convention,** decides what a comparison means for classes O, T and I. That includes which quantity is moved between dates and at what rate for each balance.
- **FD-1, the option for classes L and B:**
  - **Option 1:** coverage, but invisible, signed class L and class B effects;
  - **Option 2:** those effects are removed by refusal, at a cost in evidence and in coverage wherever such events occur or remain unevidenced. `PASS` remains a screen, not coherence;
  - **Option 3:** a separate roll-forward proposal. It would also supply the balances at d that the candidates in §1.2 need for classes O and I.

**The evidence cannot settle either decision;** the completed research measured no financing events. **The exact unresolved choices:**
- FD-0;
- whether ordinary distributions are refused (Option 2) or accepted with their known bias (Option 1);
- whether a conservative screen is acceptable, or coherence is required. If coherence is required, that means Option 3 or a separately approved residual treatment.

**Separate decisions not proposed here:** materiality, waivers, a maximum snapshot age, a completeness assumption, and any roll-forward or dividend-specific reconciliation.

## 7. Acceptance cases (hypothetical)

### 7.1 Revision 3 (Appendix A.8; E 2025-12-31, d 2026-02-15, T 2026-04-15)

"Standard met" assumes an approved QD-6 standard that does not exist. It never classifies a known event.

**S1 to S24 are re-run under the Revision 3 predicate, and every outcome is unchanged.** For the settlement cases S1 to S7, the records now also state the remaining claim at d (0), and the extinguishment field is renamed. With Revision 2's evidence set, which has no remaining balance at d, S1 is `UNKNOWN` under Revision 3: the remaining claim is not established.

| # | Case | Standard | BC | Reasons kept |
|---|---|---|---|---|
| S25 | Partial settlement, fully evidenced: claim 100, 40 paid from eligible cash, 40 extinguished, 60 remaining | met | `PASS` | Matched partial settlement. Revision 2 gave `FAIL` |
| S26 | Paid 45, extinguished 40, remaining 60 | met | `FAIL` | Unreconciled net bridge change +5 |
| S27 | Partial settlement, remaining claim at d not established | met | `UNKNOWN` | Remaining claim not established; the leg is kept |
| S28 | Two payments against one claim (30 from cash, 40 from new debt); 100 → 30 | met | `PASS` | Both legs kept; matched partial settlement |
| S29 | Two payments of 40, both citing the same reduction; 100 → 60 | met | `FAIL` | Net change +40. Stated extinguishments of 80 exceed the reduction of 40, which counts once |
| S30 | Paid 40, 100 → 60, stated extinguishment 30 | met | `UNKNOWN` | Extinguishment evidence does not reconcile |
| S31 | Cancelled in (E, d]; termination payment 20 established, payment date not | met | `UNKNOWN` | It may fall in (E, d]. Revision 2 gave `PASS` |
| S32 | Termination payment on d | met | `FAIL` | Inside (E, d] |
| S33 | Cancelled before E; termination payment on E | met | `PASS` | In the snapshot balances |
| S34 | Paid after d; obligation arose in (E, d] | met | `FAIL` | A claim outstanding at d |
| S35 | Paid after d; date the obligation arose not established | met | `UNKNOWN` | Not yet paid is not proof of no bridge effect |
| S36 | Cancelled before E; obligation arose by E; paid after d | met | `PASS` | No change in (E, d]. Whether it was a bridge line at E is a C6 question at E (noted) |
| S37 | Payment-date record public only after T | met | `UNKNOWN` at T | The date is not established at T. A later cutoff gives `FAIL`, as a separate evaluation |
| S38 | Cancelled after d; announcement date not established; no termination payment | met | `UNKNOWN` | Pending at d if announced by d. Revision 2 gave `PASS` |
| — | S25 under the alternative scope rule that excludes partial settlements | met | `FAIL` | Scope rule; the net bridge change is 0 |

### 7.2 Revision 2 (Appendix A.6; preserved as history; outcomes unchanged when re-run with the remaining claim at d stated, §7.1)

"Standard met" assumes an approved QD-6 standard that does not exist. It never classifies a known event.

| # | Case | Standard | BC | Reasons kept |
|---|---|---|---|---|
| S1 | Payable settled; payment and extinguishment recorded (as one event) | met | `PASS` | Neutral, all legs established |
| S2 | The same, extinguishment leg missing | met | `UNKNOWN` | Leg not established |
| S3 | Paid 60 against a payable of 50 | met | `FAIL` | Unreconciled net bridge change |
| S4 | Paid in (E, d]; payable established as absent at E | met | `FAIL` | Not in the bridge at E |
| S5 | Duplicate descriptions of S1 | met | `PASS` | One event, not two |
| S6 | Duplicates disagree on the amount (50 or 55) | met | `UNKNOWN` | The conflict changes the classification |
| S7 | Neutral settlement plus a genuinely new claim | met | `FAIL` | BCc new claim; the settlement stays neutral |
| S8 | Borrowing record with only its kind | met | `UNKNOWN` | Retention not established. Revision 1 gave `PASS` |
| S9 | Borrowing, retention as eligible cash established | met | `PASS` | Neutral |
| S10 | Borrowing, 150 of 200 retained | met | `UNKNOWN` | Retention contradicted; use unclassified |
| S11 | Repayment funded from eligible cash (established) | met | `PASS` | Neutral |
| S12 | Repayment, funding missing | met | `UNKNOWN` | Funding not established |
| S13 | Dividend ex-date in (E, d] plus an acquisition whose closing is disputed (inside (E, d] or before E) | met | `FAIL` | BCa `FAIL` **and** the conflict's `UNKNOWN`, both kept |
| S14 | Acquisition closing disputed, but both dates before E | met | `PASS` | The conflict is noted; it does not change the classification |
| S15 | Cancelled in (E, d], no termination payment | met | `PASS` | Outside scope |
| S16 | Cancelled, termination payment in (E, d] | met | `FAIL` | Termination payment |
| S17 | Cancelled, termination payment not established | met | `UNKNOWN` | Payment not established |
| S18 | Closed in (E, d], disclosed after d but before T | met | `FAIL` | Scope rule |
| S19 | Closed in (E, d], disclosed only after T | met | `PASS` at T | Invisible at T. A later cutoff gives `FAIL`, as a separate evaluation |
| S20 | Announced by d, pending at d | met | `FAIL` | Scope rule |
| S21 | Announced after d, pending | met | `PASS` | Outside the proposed scope (a scope choice) |
| S22 | Dividend record without an ex-date | met | `UNKNOWN` | Ex-date not established |
| S23 | C6 line change, cause not established | met | `UNKNOWN` | Cause not established |
| S24 | No known event, no approved standard | not approved | `UNKNOWN` | `ABSENCE_STANDARD_NOT_MET` |

### 7.3 Revision 1 table (Appendix A.4; superseded by §7.1 and §7.2, preserved as history)

These evaluate the proposed BC predicate on synthetic records, with E = 2025-12-31, d = 2026-02-15 and T = 2026-04-15. "Standard met" assumes an approved QD-6 standard that does not exist.

| Case | Standard | BC |
|---|---|---|
| No visible defined event | not approved | `UNKNOWN` (`ABSENCE_STANDARD_NOT_MET`) |
| No visible defined event | met (hypothetical) | `PASS` |
| Dividend ex-date in (E, d] | met | `FAIL` (BCa) |
| Dividend declared before E, payable a C6 line at E, paid in (E, d] | met | `PASS` |
| The same, payable not in the bridge at E | met | `FAIL` (BCa) |
| Acquisition closed in (E, d] | met | `FAIL` (BCb) |
| Acquisition announced before d, pending at d | met | `FAIL` (BCb) |
| Acquisition announced after d, before T | met | `PASS` (outside the window) |
| Borrowing with proceeds held as eligible cash | met | `PASS` (not a refused kind) |
| Cash eligibility change in (E, d] | met | `FAIL` (BCc) |
| Dividend ex-date in (E, d], public only after T | not approved | `UNKNOWN`: invisible at T. A later cutoff gives `FAIL` as a separate evaluation |
| Backfilled record: public before T, recorded after T | not approved | `FAIL` (eligible under `RESEARCH_AS_OF`) |
| Conflicting evidence on a closing | met | `UNKNOWN` |
| Buyback in (E, d] | met | BC `PASS`. **IS-13Cf refuses the comparison** |

**What §7.2 corrects in this table:**
- **Borrowing:** the borrowing row passed on a record that carried only its kind (S8 corrects this).
- **Payable settlement:** the payable-settlement rows did not require evidence for every leg.
- **Announcements after d:** the "announced after d" row rested on a pricing assumption that has been withdrawn.

## 8. Owner decisions

| # | Decision | Recommendation |
|---|---|---|
| **FD-0** | **The valuation-time convention (VT-1 to VT-4):** the instant of t = 0; how cash realized in (E, d] relates to F_1; the terminal value's discount instant; and the rate, if any, for moving values between E and d. *Revision 3:* also which quantity is moved between dates, and how cash already received and the bridge's balances, including accruals, are treated (§1.2) | **No convention is recommended.** §1.2 states each candidate's mechanics and limits. None makes the snapshot bridge coherent for classes O, T and I without balance conditions that BC does not test. *Withdrawn (Revision 2): "Option 2 is coherent only under a VT-A-type convention"* |
| **FD-1** | The option for QD-7, and whether a conservative screen is acceptable or coherence is required | Option 2 as revised, **as a conservative event screen for classes L and B, not as proof of valuation coherence**. If coherence is required, Option 3 or a separately approved residual treatment would be needed; neither is proposed here. If Option 1 is chosen, its wording must state the signed biases. *Withdrawn (Revision 2): "Option 2 as revised, if FD-0 adopts a VT-A-type convention"* |
| **FD-2** | BC's kinds, windows and scope: BCa; BCb as a scope rule (closed in (E, d], pending at d, termination payments in (E, d] and termination obligations arising in (E, d] and outstanding at d; announcements after d excluded); BCc as an unreconciled net-bridge change; partial settlements included when reconciled at the claim level | Approve as listed. Extending BCb to announcements after d is your choice. **Excluding partial settlements despite a matched bridge** is an alternative scope rule (A.8: S25 then gives `FAIL`); it is your choice, and is not recommended because it would refuse comparisons whose bridge is matched |
| **FD-3** | Placement: a comparison-only condition alongside IS-9 and IS-10, with share events left to IS-13Ce and IS-13Cf | Approve |
| **FD-4** | Evidence: known events are classified only from evidence about them; all legs are required for neutrality; settlements are reconciled at the claim level (line at E, remaining claim at d, payments and stated extinguishments), so no reduction counts twice; unknown timing gives `UNKNOWN`; missing or contradicted classification gives `UNKNOWN`; every fact is read from records public by T; every reason is preserved; conflicts are scoped | Approve |

**Shared dependency:** QD-6, without which BC cannot reach `PASS`.

**Not proposed, each a separate decision:** a materiality threshold, a waiver, a maximum snapshot age, a completeness assumption, and any roll-forward or dividend-specific reconciliation.

**Later, separately authorized, whichever option is chosen:**
- incorporation into the accounting RFC;
- schema (D17);
- event evidence or P-8 records;
- implementation and activation.

## Appendix A: Script

**Run from the repository root:** `python3 -I <script>`. Standard library only, synthetic data only.

**Revision 1 (A.1 to A.4) is preserved unchanged.** Its output is reproduced byte for byte as the first part of the output below.
- **A.3's equity accretion is superseded by A.5.**
- **A.4's predicate is superseded by A.6.** A.6 also shows that A.4 passed a kind-only borrowing record.

**Revision 2 adds:**
- **A.5:** a finite-time example with a dated schedule, separating forecast realization, forecast surprise and passage of time under VT-A and VT-B. The equity return is derived, not assumed.
- **A.6:** the revised BC predicate on 24 synthetic cases.

**Revision 2 (A.5 and A.6) is preserved unchanged,** and its output follows Revision 1's byte for byte.
- **A.5's VT-A result is a special case:** the cash is received exactly at d. A.7 generalizes it.
- **A.6's settlement and cancellation rules are superseded by A.8.** A.8 also shows A.6's results on the partial settlement and on S31 and S38.

**Revision 3 adds:**
- **A.7:** what is moved between dates, using A.5's schedule. It covers the K2 counterexample (receipt at 0.25, d = 0.50, cash at zero interest: −0.9197), a matched-accumulation control (K3) and a debt-accrual case (K4). M1's residual is decomposed into a realized-cash term and a debt-balance term.
- **A.8:** the Revision 3 predicate, with claim-level settlement reconciliation and termination-payment timing. S1 to S24 are re-run, and S25 to S38 are added.

**What these are.** Illustrative diagnostics, not production code, not a schema, and not a proof that the assumed economics are right.

```python
# QD-7 decision brief, Appendix A. Synthetic only: no issuer data, prices or research results.
# Engine formula of reverse_dcf.py:503 with g = g_T = 0, N = 5, r = 10%, R0 = 1,000 (the brief's convention).
import math

R0, R, N, S = 1000.0, 0.10, 5, 100.0

def ev_engine(m):                       # enterprise value implied by margin m (engine formula, no NET_DEBT, per unit share)
    pv = f = 0.0
    for t in range(1, N + 1):
        f = R0 * m
        pv += f / (1 + R) ** t
    return pv + f / R / (1 + R) ** N

def m_star(ev):                         # implied margin by bisection on the engine formula
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ev_engine(mid) < ev else (lo, mid)
    return mid

def state(V, D, C, adj=()):              # one balance-sheet state; adj are signed C6 lines (+ raises equity value)
    nd = D - C
    eq = V - nd + sum(adj)
    return {"V": V, "D": D, "C": C, "ND": nd, "A": sum(adj), "EQ": eq}

E0 = state(1500.0, 700.0, 200.0)         # snapshot at E: operating value 1,500 on the E-based forecast
cases = [
    # name, kind, state at E, state at d, reference EV the comparison parameters describe, note
    ("X0 no event",                                   "bridge-only", E0, state(1500, 700, 200), 1500, ""),
    ("X1 borrow 200, proceeds held as eligible cash", "bridge-only", E0, state(1500, 900, 400), 1500, ""),
    ("X2 repay 100 from eligible cash",               "bridge-only", E0, state(1500, 600, 100), 1500, ""),
    ("X3 cash dividend 50, ex-date and paid in (E,d]", "bridge-only", E0, state(1500, 700, 150), 1500, ""),
    ("X3b dividend 50, ex-date in (E,d], paid after d", "bridge-only", E0, state(1500, 700, 200, (-50,)), 1500,
     "payable is a claim outside NET_DEBT"),
    ("X4a acquisition: pay 300 (200 cash + 100 debt) for W=360", "operating change", E0, state(1860, 800, 0), 1500,
     "reference = pre-acquisition business on R0's path"),
    ("X4b the same acquisition with W=300",            "operating change", E0, state(1800, 800, 0), 1500,
     "W = price is an assumption, not established"),
    ("X5 operating cash +40 realized (tau=0, anticipated at E)", "operating change", E0, state(1460, 700, 240), 1500,
     "the E-based forecast already contains the 40"),
    ("X5b operating cash -40 used (tau=0, anticipated at E)",    "operating change", E0, state(1540, 700, 160), 1500,
     "the E-based forecast already contains the -40"),
    ("X6 restricted 100 at E becomes eligible in (E,d]", "bridge-only", state(1500, 700, 200, (-100,)),
     state(1500, 700, 200), 1500, "C6 line -100 at E, none at d"),
    ("X6b C6 line -100 unchanged from E to d",          "bridge-only", state(1500, 700, 200, (-100,)),
     state(1500, 700, 200, (-100,)), 1500, ""),
]

print("A.1 Bridge arithmetic (all amounts in currency units; S = 100 shares; market prices the true state at d)")
print(f"{'case':58s} {'kind':16s} {'EQ_d':>7s} {'D_d':>6s} {'C_d':>6s} {'ND_d':>6s} {'A_d':>6s} {'P_d':>6s} "
      f"{'EV snap':>8s} {'EV roll':>8s} {'ref':>6s} {'err snap':>8s} {'m* snap':>8s} {'m* roll':>8s}")
results = {}
for name, kind, sE, sd, ref, note in cases:
    P = sd["EQ"] / S
    # reconcile before any implied parameter: equity = EV - NET_DEBT + adjustments, at E and at d
    assert math.isclose(sE["EQ"], sE["V"] - sE["ND"] + sE["A"]) and math.isclose(sd["EQ"], sd["V"] - sd["ND"] + sd["A"])
    ev_snap = P * S + sE["ND"] - sE["A"]       # Options 1/2: unadjusted price at d with the bridge at E
    ev_roll = P * S + sd["ND"] - sd["A"]       # a bridge-only reconciliation to d (Option 3's first step)
    assert math.isclose(ev_roll, sd["V"])      # the rolled bridge recovers the operating value at d, nothing more
    err = ev_snap - ref
    results[name] = (ev_snap, ev_roll, err)
    print(f"{name:58s} {kind:16s} {sd['EQ']:7.1f} {sd['D']:6.0f} {sd['C']:6.0f} {sd['ND']:6.0f} {sd['A']:6.0f} {P:6.2f} "
          f"{ev_snap:8.1f} {ev_roll:8.1f} {ref:6.0f} {err:+8.1f} {m_star(ev_snap):8.4%} {m_star(ev_roll):8.4%}")

# Acquisition: what each bridge needs from the forecast path (no double counting).
W, price = 360.0, 300.0
pre_path = m_star(1500.0)
snap_on_pre = m_star(results["X4a acquisition: pay 300 (200 cash + 100 debt) for W=360"][0])
roll_on_pre = m_star(results["X4a acquisition: pay 300 (200 cash + 100 debt) for W=360"][1])
print("\nA.2 Acquisition X4a against the forecast path each bridge would need")
print(f"  pre-acquisition business on R0's path: m* {pre_path:.4%}")
print(f"  snapshot bridge, read on R0's path: m* {snap_on_pre:.4%} (the deal's NPV of {W - price:.0f} is attributed to the old business)")
print(f"  rolled bridge, read on R0's path: m* {roll_on_pre:.4%} (all {W:.0f} of acquired value attributed to the old revenue)")
print(f"  rolled bridge with a re-based path that includes the acquired business and no further Acq for the price already paid:")
print(f"    combined operating value {1500 + W:.0f} = old 1500 + acquired {W:.0f}; deducting the 300 again would count the purchase twice")

# Elapsed time: not a financing event; equity accretes at r in this synthetic case, no cash moves.
tau = 0.25
eq_d = E0["EQ"] * (1 + R) ** tau
ev7 = eq_d + E0["ND"]
print("\nA.3 Elapsed-time drift (no event; tau = 0.25 years; equity accretes at 10%)")
print(f"  equity at d {eq_d:.4f}; EV with NET_DEBT at E {ev7:.4f}; m* {m_star(ev7):.4%} against {m_star(1500.0):.4%}")
print("  the same under every option: a bridge-only reconciliation moves no cash here, so it changes nothing")

# A.4 Proposed Option 2 predicate (illustrative; not production code). Dates are ISO strings.
def visible(recs, T):
    return [x for x in recs if x["public_at"] <= T]

def bc_status(E, d, T, records, standard_met):
    reasons = []
    for x in visible(records, T):
        k = x["kind"]
        if x.get("conflicting"):
            reasons.append(("UNKNOWN", f"{k}: conflicting evidence"))
        elif k == "DIVIDEND":
            covered = x.get("payable_in_c6_at_E", False)
            if E < x["ex_date"] <= d:
                reasons.append(("FAIL", "BCa: ex-date in (E, d]"))
            elif E < x["pay_date"] <= d and not covered:
                reasons.append(("FAIL", "BCa: paid in (E, d], payable not in the bridge at E"))
        elif k in ("ACQUISITION", "DISPOSAL"):
            closed_in = x.get("closing") and E < x["closing"] <= d
            pending = x["announced_public"] <= d and (not x.get("closing") or x["closing"] > d)
            if closed_in or pending:
                reasons.append(("FAIL", "BCb: closed in (E, d]" if closed_in else "BCb: announced and pending at d"))
        elif k in ("CLAIM_CHANGE", "ELIGIBILITY_CHANGE", "C6_LINE_CHANGE"):
            if E < x["effective"] <= d:
                reasons.append(("FAIL", f"BCc: {k} in (E, d]"))
        # BORROWING_RETAINED, REPAYMENT_FROM_CASH: not refused kinds; BUYBACK, ISSUANCE, SPLIT: IS-13Cf/Ce, not BC
    if any(s == "FAIL" for s, _ in reasons):
        return "FAIL", sorted(r for s, r in reasons if s == "FAIL")
    if reasons:
        return "UNKNOWN", sorted(r for _, r in reasons)
    return ("PASS", []) if standard_met else ("UNKNOWN", ["ABSENCE_STANDARD_NOT_MET"])

E, d, T = "2025-12-31", "2026-02-15", "2026-04-15"
pub = "2026-01-05"
acc = [
    ("no visible defined event, no approved standard", [], False, "UNKNOWN"),
    ("no visible defined event, an approved standard met (hypothetical)", [], True, "PASS"),
    ("dividend ex-date in (E, d]", [{"kind": "DIVIDEND", "ex_date": "2026-01-10", "pay_date": "2026-02-01", "public_at": pub}], True, "FAIL"),
    ("dividend declared before E, payable in the bridge at E, paid in (E, d]",
     [{"kind": "DIVIDEND", "ex_date": "2025-12-15", "pay_date": "2026-01-15", "payable_in_c6_at_E": True, "public_at": "2025-12-01"}], True, "PASS"),
    ("the same, payable not in the bridge at E",
     [{"kind": "DIVIDEND", "ex_date": "2025-12-15", "pay_date": "2026-01-15", "public_at": "2025-12-01"}], True, "FAIL"),
    ("acquisition closed in (E, d]", [{"kind": "ACQUISITION", "announced_public": "2025-11-01", "closing": "2026-01-20", "public_at": "2025-11-01"}], True, "FAIL"),
    ("acquisition announced before d, pending at d", [{"kind": "ACQUISITION", "announced_public": "2026-02-01", "closing": "2026-06-30", "public_at": pub}], True, "FAIL"),
    ("acquisition announced after d, before T", [{"kind": "ACQUISITION", "announced_public": "2026-03-01", "closing": None, "public_at": "2026-03-01"}], True, "PASS"),
    ("borrowing with proceeds held as eligible cash", [{"kind": "BORROWING_RETAINED", "public_at": pub}], True, "PASS"),
    ("cash eligibility change in (E, d]", [{"kind": "ELIGIBILITY_CHANGE", "effective": "2026-01-31", "public_at": pub}], True, "FAIL"),
    ("dividend ex-date in (E, d] but public after T (invisible at T)",
     [{"kind": "DIVIDEND", "ex_date": "2026-01-10", "pay_date": "2026-02-01", "public_at": "2026-05-01"}], False, "UNKNOWN"),
    ("conflicting evidence on an acquisition's closing", [{"kind": "ACQUISITION", "conflicting": True, "public_at": pub}], True, "UNKNOWN"),
    ("buyback in (E, d]: outside BC (IS-13Cf refuses the comparison)", [{"kind": "BUYBACK", "public_at": pub}], True, "PASS"),
]
print("\nA.4 Proposed Option 2 predicate on synthetic records (illustrative; not production code; not a proof)")
for name, recs, std, expected in acc:
    got = bc_status(E, d, T, recs, std)
    assert got[0] == expected, (name, got, expected)
    print(f"  {name:72s} {got[0]:8s} {got[1]}")
later = bc_status(E, d, "2026-06-01", acc[10][1], False)
assert later[0] == "FAIL"
print(f"  {'the same late-public dividend at a later cutoff T2 = 2026-06-01 (a separate evaluation)':72s} {later[0]:8s} {later[1]}")
backfill = [{"kind": "DIVIDEND", "ex_date": "2026-01-10", "pay_date": "2026-02-01", "public_at": pub, "recorded_at": "2026-09-01"}]
assert bc_status(E, d, T, backfill, False)[0] == "FAIL"
print(f"  {'backfilled record: public before T, recorded after T (RESEARCH_AS_OF sees it)':72s} FAIL")
print("all assertions hold")

# ---------------------------------------------------------------------------------------------------------------
# Revision 2 diagnostics. A.1-A.4 above are preserved unchanged as Revision 1 history; where A.5 or A.6 corrects
# them (valuation time, BC classification and reasons), the Revision 2 section governs. Synthetic and
# illustrative only: not production code, not a schema, not a proof that the assumed economics are right.
from itertools import product

print("\nA.5 Finite-time example with a dated schedule (enterprise rate r = 10%; t in years from E; d = E + 0.25)")
r, tau = 0.10, 0.25
D0, C0 = 700.0, 200.0                       # debt carried at 700 with no interest paid in (E, d] (declared)
def pv(flows, at):                          # value at time `at` of the flows strictly after `at`
    return sum(cf / (1 + r) ** (t - at) for t, cf in flows if t > at)
tail = 150.0 / r                            # value at t = 1 of 150 a year from t = 2 onward
for label, realized in (("anticipated realization: 40 at t = 0.25", 40.0), ("forecast surprise: 25 realized instead of 40", 25.0)):
    plan = [(0.25, 40.0), (1.0, 110.0 + tail)]        # the schedule the E-based forecast assumes
    actual_future = [(1.0, 110.0 + tail)]             # future flows unchanged by the surprise (declared)
    V_E = pv(plan, 0.0)
    V_d = pv(actual_future, tau)                      # operating value just after the t = 0.25 receipt
    nd_E, nd_d = D0 - C0, D0 - (C0 + realized)
    eq_E, eq_d = V_E - nd_E, V_d - nd_d
    if realized == 40.0:
        assert math.isclose(V_d + realized, V_E * (1 + r) ** tau)    # forecast realization: firm value accretes at r
    ev_snap, ev_roll = eq_d + nd_E, eq_d + nd_d
    print(f"  {label}")
    print(f"    V_E {V_E:.4f}; V_d {V_d:.4f}; ND_E {nd_E:.0f}; ND_d {nd_d:.0f}; equity E {eq_E:.4f} -> d {eq_d:.4f} "
          f"(equity return {eq_d / eq_E - 1:+.4%} against (1+r)^tau - 1 = {(1 + r) ** tau - 1:+.4%}: not equal)")
    print(f"    EV_snap {ev_snap:.4f}; EV_snap discounted to E at r {ev_snap / (1 + r) ** tau:.4f}; EV_roll {ev_roll:.4f}")
    print(f"    VT-A (t = 0 is E, E-dated schedule): reference V_E {V_E:.4f}; snap undiscounted {ev_snap - V_E:+.4f}, "
          f"snap discounted {ev_snap / (1 + r) ** tau - V_E:+.4f}, roll discounted {ev_roll / (1 + r) ** tau - V_E:+.4f}")
    print(f"    VT-B (t = 0 is d, schedule re-dated to d): reference V_d {V_d:.4f}; snap {ev_snap - V_d:+.4f}, roll {ev_roll - V_d:+.4f}")
plan_time = [(1.0, 150.0 + tail)]                     # passage of time only: nothing realized in (E, d]
V_E = pv(plan_time, 0.0); V_d = pv(plan_time, tau)
print(f"  passage of time only: V_E {V_E:.4f}; V_d {V_d:.4f} = V_E (1+r)^tau {V_E * (1 + r) ** tau:.4f}; "
      f"EV_snap = EV_roll = {V_d:.4f}")

# A.6 Revision 2 BC predicate: events with legs, explicit classification evidence, scoped conflicts, all reasons kept.
WINDOW_NOTE = "scope rule (proposed), not a claim that the event produced a pricing error"

def in_window(x, E, d):
    return x is not None and E < x <= d

def eval_settlement(f, label):
    """A payment in (E, d] of a claim line that was in the bridge at E. Neutral only if every leg is established
    and the net bridge change is zero: cash or new debt -X (ND +X) and line extinguished +X (A +X)."""
    need = ("line_at_E", "amount_paid", "funding", "line_extinguished")
    missing = [k for k in need if f.get(k) is None]
    if missing:
        return [("UNKNOWN", f"{label}: settlement leg not established: {', '.join(missing)}")]
    if f["line_at_E"] == 0:
        return [("FAIL", f"{label}: paid in (E, d] but the claim was not in the bridge at E")]
    if f["funding"] not in ("ELIGIBLE_CASH", "NEW_DEBT"):
        return [("UNKNOWN", f"{label}: funding source {f['funding']} not a neutral leg")]
    gap = f["amount_paid"] - f["line_at_E"]
    if gap != 0 or f["line_extinguished"] != f["line_at_E"]:
        return [("FAIL", f"{label}: unreconciled net bridge change (paid {f['amount_paid']}, line at E {f['line_at_E']}, "
                         f"extinguished {f['line_extinguished']})")]
    return [("NEUTRAL", f"{label}: matched settlement (all legs established)")]

def eval_event(kind, f, E, d):
    if kind == "DIVIDEND":
        ex = f.get("ex_date")
        if ex is None:
            return [("UNKNOWN", "BCa: ex-date not established")]
        if in_window(ex, E, d):
            return [("FAIL", "BCa: ex-date in (E, d]")]
        if ex <= E and f.get("pay_date") is None:
            return [("UNKNOWN", "BCa: payment date not established")]
        if ex <= E and in_window(f.get("pay_date"), E, d):
            return eval_settlement(f, "BCa")
        return [("NO_EFFECT", "BCa: outside (E, d]")]
    if kind == "BUSINESS_COMBINATION":
        st, ann = f.get("status"), f.get("announced_public")
        if st is None:
            return [("UNKNOWN", "BCb: status not established")]
        out = []
        if f.get("in_underwriting_path") is not None:
            out.append(("NOTE", f"BCb: underwriting path includes it: {f['in_underwriting_path']} (no waiver)"))
        if st == "CLOSED":
            c = f.get("closing")
            if c is None:
                return out + [("UNKNOWN", "BCb: closing date not established")]
            if in_window(c, E, d):
                return out + [("FAIL", f"BCb: closed in (E, d] ({WINDOW_NOTE})")]
            if c > d and ann is not None and ann <= d:
                return out + [("FAIL", f"BCb: announced by d and pending at d ({WINDOW_NOTE})")]
            if c > d and ann is None:
                return out + [("UNKNOWN", "BCb: announcement date not established")]
            return out + [("NO_EFFECT", "BCb: outside the proposed scope")]
        if st == "PENDING":
            if ann is None:
                return out + [("UNKNOWN", "BCb: announcement date not established")]
            if ann <= d:
                return out + [("FAIL", f"BCb: announced by d and pending at d ({WINDOW_NOTE})")]
            return out + [("NO_EFFECT", "BCb: announced after d: outside the proposed scope (a scope choice)")]
        if st == "CANCELLED":
            cx, pay = f.get("cancelled"), f.get("termination_payment")
            if cx is None:
                return out + [("UNKNOWN", "BCb: cancellation date not established")]
            if cx > d and ann is not None and ann <= d:
                return out + [("FAIL", f"BCb: announced by d and pending at d ({WINDOW_NOTE})")]
            if pay is None:
                return out + [("UNKNOWN", "BCb: termination payment not established")]
            if pay != 0 and in_window(f.get("termination_paid"), E, d):
                return out + [("FAIL", "BCb/BCc: termination payment in (E, d]")]
            return out + [("NO_EFFECT", "BCb: cancelled with no termination payment in (E, d]")]
        return out + [("UNKNOWN", f"BCb: status {st} not recognized")]
    if kind == "SETTLEMENT":                         # e.g. deferred consideration or another bridge claim
        if f.get("pay_date") is None:
            return [("UNKNOWN", "BCc: payment date not established")]
        return eval_settlement(f, "BCc") if in_window(f["pay_date"], E, d) else [("NO_EFFECT", "BCc: outside (E, d]")]
    if kind == "CLAIM_CHANGE":
        if f.get("effective") is None or f.get("cause") is None:
            return [("UNKNOWN", "BCc: claim change date or cause not established")]
        if not in_window(f["effective"], E, d):
            return [("NO_EFFECT", "BCc: outside (E, d]")]
        return [("FAIL", "BCc: new claim in (E, d]")] if f["cause"] == "NEW_CLAIM" else \
               [("UNKNOWN", f"BCc: line change with cause {f['cause']} not linked to an established settlement")]
    if kind == "ELIGIBILITY_CHANGE":
        if f.get("effective") is None:
            return [("UNKNOWN", "BCc: eligibility change date not established")]
        return [("FAIL", "BCc: eligibility change in (E, d]")] if in_window(f["effective"], E, d) else \
               [("NO_EFFECT", "BCc: outside (E, d]")]
    if kind == "BORROWING":
        if f.get("amount") is None or f.get("retained_as_eligible_cash") is None:
            return [("UNKNOWN", "borrowing: retention as eligible cash not established")]
        if f["retained_as_eligible_cash"] != f["amount"]:
            return [("UNKNOWN", f"borrowing: retention contradicted ({f['retained_as_eligible_cash']} of {f['amount']}); use not classified")]
        return [("NEUTRAL", "borrowing: proceeds established as retained eligible cash")]
    if kind == "REPAYMENT":
        if f.get("amount") is None or f.get("funding") is None:
            return [("UNKNOWN", "repayment: funding source not established")]
        if f["funding"] not in ("ELIGIBLE_CASH", "NEW_DEBT"):
            return [("UNKNOWN", f"repayment: funding source {f['funding']} not a neutral leg")]
        return [("NEUTRAL", f"repayment: funded from {f['funding']} (established)")]
    if kind in ("BUYBACK", "ISSUANCE", "SPLIT"):
        return [("NOTE", f"{kind}: governed by IS-13Ce/IS-13Cf, outside BC")]
    return [("UNKNOWN", f"unrecognized event kind {kind}")]

def merge(records):
    """Group visible records by event identity. Repeated descriptions merge; differing values become candidates."""
    events = {}
    for x in records:
        e = events.setdefault(x["event_id"], {"kinds": set(), "facts": {}})
        e["kinds"].add(x["kind"])
        for k, v in x.get("facts", {}).items():
            if v is not None:
                e["facts"].setdefault(k, set()).add(v)
    return events

def bc_r2(E, d, T, records, absence_standard_met):
    out = []
    for eid, e in sorted(merge([x for x in records if x["public_at"] <= T]).items()):
        if len(e["kinds"]) != 1:
            out.append(("UNKNOWN", f"{eid}: conflicting event kinds {sorted(e['kinds'])}"))
            continue
        kind = next(iter(e["kinds"]))
        names = sorted(e["facts"])
        verdicts = []
        for combo in product(*(sorted(e["facts"][n], key=str) for n in names)):
            res = eval_event(kind, dict(zip(names, combo)), E, d)
            verdicts.append(tuple(res))
        conflicting = [n for n in names if len(e["facts"][n]) > 1]
        decisive = {tuple(s for s, _ in v if s != "NOTE") for v in verdicts}
        if len(decisive) == 1:
            out.extend((s, f"{eid}: {m}") for s, m in verdicts[0])
            if conflicting:
                out.append(("NOTE", f"{eid}: conflicting {', '.join(conflicting)} does not change the classification"))
        else:
            out.append(("UNKNOWN", f"{eid}: conflicting {', '.join(conflicting)} changes the classification"))
    if not absence_standard_met:
        out.append(("UNKNOWN", "ABSENCE_STANDARD_NOT_MET for events not otherwise known"))
    statuses = {s for s, _ in out}
    overall = "FAIL" if "FAIL" in statuses else "UNKNOWN" if "UNKNOWN" in statuses else "PASS"
    return overall, sorted(out)

E6, d6, T6, P6 = "2025-12-31", "2026-02-15", "2026-04-15", "2026-01-05"
def rec(eid, kind, public=P6, **facts):
    return {"event_id": eid, "kind": kind, "public_at": public, "facts": facts}
div_settle = dict(ex_date="2025-12-15", pay_date="2026-01-15", line_at_E=50, amount_paid=50, funding="ELIGIBLE_CASH")
cases6 = [
    ("S1 payable settled: payment and extinguishment both recorded",
     [rec("div1", "DIVIDEND", **div_settle), rec("div1", "DIVIDEND", line_extinguished=50)], True, "PASS"),
    ("S2 the same, extinguishment leg missing", [rec("div1", "DIVIDEND", **div_settle)], True, "UNKNOWN"),
    ("S3 paid 60 against a payable of 50", [rec("div1", "DIVIDEND", **{**div_settle, "amount_paid": 60}, line_extinguished=50)], True, "FAIL"),
    ("S4 paid in (E, d], payable established as absent at E", [rec("div1", "DIVIDEND", **{**div_settle, "line_at_E": 0}, line_extinguished=0)], True, "FAIL"),
    ("S5 duplicate descriptions of S1 (one event, not two)",
     [rec("div1", "DIVIDEND", **div_settle, line_extinguished=50), rec("div1", "DIVIDEND", **div_settle, line_extinguished=50)], True, "PASS"),
    ("S6 duplicates disagree on the amount paid (50 or 55)",
     [rec("div1", "DIVIDEND", **div_settle, line_extinguished=50), rec("div1", "DIVIDEND", amount_paid=55)], True, "UNKNOWN"),
    ("S7 neutral settlement alongside a genuinely new claim",
     [rec("div1", "DIVIDEND", **div_settle, line_extinguished=50), rec("c1", "CLAIM_CHANGE", effective="2026-01-20", cause="NEW_CLAIM")], True, "FAIL"),
    ("S8 borrowing record with only its kind", [rec("b1", "BORROWING")], True, "UNKNOWN"),
    ("S9 borrowing, proceeds established as retained eligible cash", [rec("b1", "BORROWING", amount=200, retained_as_eligible_cash=200)], True, "PASS"),
    ("S10 borrowing, 150 of 200 retained (contradicted)", [rec("b1", "BORROWING", amount=200, retained_as_eligible_cash=150)], True, "UNKNOWN"),
    ("S11 repayment, funding from eligible cash established", [rec("p1", "REPAYMENT", amount=100, funding="ELIGIBLE_CASH")], True, "PASS"),
    ("S12 repayment, funding source missing", [rec("p1", "REPAYMENT", amount=100)], True, "UNKNOWN"),
    ("S13 dividend ex-date in (E, d] plus a relevant acquisition conflict",
     [rec("div2", "DIVIDEND", ex_date="2026-01-10", pay_date="2026-02-01"),
      rec("a1", "BUSINESS_COMBINATION", status="CLOSED", closing="2026-01-20", announced_public="2025-10-01"),
      rec("a1", "BUSINESS_COMBINATION", closing="2025-11-01")], True, "FAIL"),
    ("S14 unrelated conflict: both candidate closing dates before E",
     [rec("a1", "BUSINESS_COMBINATION", public="2025-09-01", status="CLOSED", closing="2025-06-30", announced_public="2025-03-01"),
      rec("a1", "BUSINESS_COMBINATION", public="2025-09-01", closing="2025-07-15")], True, "PASS"),
    ("S15 cancelled in (E, d], no termination payment",
     [rec("a2", "BUSINESS_COMBINATION", status="CANCELLED", announced_public="2026-01-05", cancelled="2026-02-01", termination_payment=0)], True, "PASS"),
    ("S16 cancelled in (E, d], termination payment paid in (E, d]",
     [rec("a2", "BUSINESS_COMBINATION", status="CANCELLED", announced_public="2026-01-05", cancelled="2026-02-01",
          termination_payment=20, termination_paid="2026-02-05")], True, "FAIL"),
    ("S17 cancelled, termination payment not established",
     [rec("a2", "BUSINESS_COMBINATION", status="CANCELLED", announced_public="2026-01-05", cancelled="2026-02-01")], True, "UNKNOWN"),
    ("S18 closed in (E, d], disclosed after d but before T",
     [rec("a3", "BUSINESS_COMBINATION", public="2026-03-10", status="CLOSED", closing="2026-02-01", announced_public="2026-03-10")], True, "FAIL"),
    ("S19 closed in (E, d], disclosed only after T (standard met)",
     [rec("a3", "BUSINESS_COMBINATION", public="2026-05-01", status="CLOSED", closing="2026-02-01", announced_public="2026-05-01")], True, "PASS"),
    ("S20 announced by d, pending at d", [rec("a4", "BUSINESS_COMBINATION", status="PENDING", announced_public="2026-02-01")], True, "FAIL"),
    ("S21 announced after d, pending (outside the proposed scope)",
     [rec("a4", "BUSINESS_COMBINATION", public="2026-03-01", status="PENDING", announced_public="2026-03-01")], True, "PASS"),
    ("S22 dividend record without an ex-date", [rec("div3", "DIVIDEND", pay_date="2026-01-15")], True, "UNKNOWN"),
    ("S23 C6 line change with no established cause", [rec("c2", "CLAIM_CHANGE", effective="2026-01-20")], True, "UNKNOWN"),
    ("S24 no known event, no approved absence standard", [], False, "UNKNOWN"),
]
print("\nA.6 Revision 2 BC predicate (E 2025-12-31, d 2026-02-15, T 2026-04-15; 'True' = an approved absence standard is assumed met)")
for name, recs, std, expected in cases6:
    got = bc_r2(E6, d6, T6, recs, std)
    assert got[0] == expected, (name, got)
    print(f"  {name:66s} std={str(std):5s} {got[0]:7s}")
    for s, m in got[1]:
        print(f"      {s:9s} {m}")
s13 = bc_r2(E6, d6, T6, cases6[12][1], True)[1]
assert any(s == "UNKNOWN" and "conflicting" in m for s, m in s13) and any(s == "FAIL" for s, _ in s13)
later = bc_r2(E6, d6, "2026-06-01", cases6[18][1], True)
assert later[0] == "FAIL"
print(f"  S19 re-evaluated at a later cutoff T2 = 2026-06-01: {later[0]} (a separate evaluation; the stored result at T is unchanged)")
r1 = bc_status(E, d, T, [{"kind": "BORROWING_RETAINED", "public_at": pub}], True)
print(f"  Revision 1 predicate on a kind-only borrowing record: {r1[0]} (the defect corrected by S8)")
print("all Revision 2 assertions hold")

# ---------------------------------------------------------------------------------------------------------------
# Revision 3 diagnostics. A.1-A.6 above are preserved unchanged as Revision 1 and Revision 2 history; where A.7 or
# A.8 corrects them (the VT-A generalization, partial settlements, termination-payment timing), Revision 3 governs.
# Synthetic and illustrative only: not production code, not a schema, not a general valuation model, and not a
# proof that the assumed economics are right. The identities asserted below hold by construction.

print("\nA.7 What is moved between dates (A.5's schedule: 40 at t = 0.25, 110 + 1500 at t = 1; r = 10%; t in years from E)")
def timing_case(label, d_t, cash_rate, debt_rate=0.0):
    """Market prices the true state at d (synthetic). The realized operating cash is retained as eligible cash from
    receipt to d, growing at cash_rate; debt grows at debt_rate with nothing paid; no other balance changes (declared)."""
    plan = [(0.25, 40.0), (1.0, 110.0 + tail)]
    V_E = pv(plan, 0.0)
    V_d = pv(plan, d_t)                                   # remaining operating flows only: those after d, discounted at r
    realized = [(t, cf) for t, cf in plan if 0.0 < t <= d_t]
    C_d = C0 + sum(cf * (1 + cash_rate) ** (d_t - t) for t, cf in realized)   # cash already received, accumulated
    D_d = D0 * (1 + debt_rate) ** d_t                     # the bridge's debt balance
    nd_E, nd_d = D0 - C0, D_d - C_d
    eq_d = V_d - nd_d                                     # market equity at d
    ev_snap, ev_roll = eq_d + nd_E, eq_d + nd_d
    k = (1 + r) ** d_t
    m1 = ev_snap / k                                      # M1: the whole snapshot-bridge EV moved to E at r
    m2 = eq_d / k + nd_E                                  # M2: only market equity moved to E at r; ND_E kept at E
    cash_term = (C_d - C0) / k - sum(cf / (1 + r) ** t for t, cf in realized)
    debt_term = -(D_d - D0) / k
    assert math.isclose(m1 - V_E, cash_term + debt_term, abs_tol=1e-9)        # M1's residual, by construction
    assert math.isclose(ev_roll, V_d)                                         # rolled bridge = V_d, by construction
    print(f"  {label}")
    print(f"    V_E {V_E:.4f}; V_d {V_d:.4f}; C_d {C_d:.4f}; D_d {D_d:.4f}; EV_snap {ev_snap:.4f}; EV_roll {ev_roll:.4f}")
    print(f"    M1 EV_snap moved to E at r {m1:.4f}: vs V_E {m1 - V_E:+.4f} = realized-cash term {cash_term:+.4f} "
          f"+ debt-balance term {debt_term:+.4f}")
    print(f"    M2 market equity moved to E at r, ND_E kept at E {m2:.4f}: vs V_E {m2 - V_E:+.4f}")
    print(f"    current engine (EV_snap, not moved) vs V_E {ev_snap - V_E:+.4f}; "
          f"VT-B (schedule re-dated to d): EV_snap vs V_d {ev_snap - V_d:+.4f}, EV_roll vs V_d {ev_roll - V_d:+.4f}")
    return m1 - V_E, V_d, ev_snap, m1
k1 = timing_case("K1 A.5 timing: 40 received at d = 0.25", 0.25, 0.0)
k2 = timing_case("K2 counterexample: 40 received at 0.25, d = 0.50, cash held at zero interest", 0.50, 0.0)
k3 = timing_case("K3 control: as K2, cash accumulating at r from receipt to d (a matched assumption, not proposed for real cash)",
                 0.50, r)
k4 = timing_case("K4 as K2, debt accruing unpaid interest at a declared 6% a year and counted in ND_d (synthetic)", 0.50, 0.0, 0.06)
assert math.isclose(k1[0], 0.0, abs_tol=1e-9) and math.isclose(k3[0], 0.0, abs_tol=1e-9)
assert math.isclose(k2[1], 1535.0747686854036) and math.isclose(k2[2], 1575.0747686854036)
assert math.isclose(k2[3], 1501.774867206187) and math.isclose(k2[0], -0.919660017229, abs_tol=1e-9)
print("  M1 recovers V_E only when every balance in the bridge moves exactly as discounting at r assumes (K1, K3);")
print("  otherwise the residual is the realized-cash and balance terms above (K2, K4). Selecting t = 0 = E alone fixes none of them.")

print("\nA.8 Revision 3 BC predicate: claim-level settlement reconciliation; termination-payment timing")
NEUTRAL_FUNDING = ("ELIGIBLE_CASH", "NEW_DEBT")
SETTLING = ("DIVIDEND", "SETTLEMENT")

def settlement_leg(kind, f, E, d):
    """Whether a DIVIDEND or SETTLEMENT record is a settlement leg in (E, d]: (statuses, leg facts or None)."""
    tag = "BCa" if kind == "DIVIDEND" else "BCc"
    if kind == "DIVIDEND":
        ex = f.get("ex_date")
        if ex is None:
            return [("UNKNOWN", "BCa: ex-date not established")], None
        if in_window(ex, E, d):
            return [("FAIL", "BCa: ex-date in (E, d]")], None
        if ex > d:
            return [("NO_EFFECT", "BCa: outside (E, d]")], None
    if f.get("pay_date") is None:
        return [("UNKNOWN", f"{tag}: payment date not established")], None
    if not in_window(f["pay_date"], E, d):
        return [("NO_EFFECT", f"{tag}: payment outside (E, d]")], None
    return [], f

def reconcile_claim(claim, legs, partial):
    """Every leg in (E, d] against one claim, reconciled together. Amounts are claim magnitudes (a liability line
    is -L in A). Neutral only if every leg is established, the payments equal the claim's established reduction
    (line at E less remaining at d), and the stated extinguishments equal that same reduction: no reduction counts twice."""
    out = []
    for eid, f in legs:
        miss = [k for k in ("amount_paid", "funding", "extinguished") if f.get(k) is None]
        if miss:
            out.append(("UNKNOWN", f"settlement leg {eid} not established: {', '.join(miss)}"))
        elif f["funding"] not in NEUTRAL_FUNDING:
            out.append(("UNKNOWN", f"settlement leg {eid}: funding {f['funding']} is not a neutral leg"))
        else:
            out.append(("NOTE", f"leg {eid}: paid {f['amount_paid']} from {f['funding']}, extinguished {f['extinguished']}"))
    L0, R_d = claim.get("line_at_E"), claim.get("remaining_at_d")
    if L0 is None:
        out.append(("UNKNOWN", "claim line at E not established"))
    elif L0 == 0:
        return out + [("FAIL", "paid in (E, d] but the claim was not in the bridge at E")]
    if R_d is None:
        out.append(("UNKNOWN", "remaining claim at d not established"))
    if any(s == "UNKNOWN" for s, _ in out):
        return out
    paid = sum(f["amount_paid"] for _, f in legs)
    ext = sum(f["extinguished"] for _, f in legs)
    reduction = L0 - R_d
    if paid != reduction:
        twice = (f"; stated extinguishments {ext} exceed the established reduction {reduction} (a reduction counts once)"
                 if ext > reduction else "")
        return out + [("FAIL", f"unreconciled net bridge change {paid - reduction:+} (paid {paid}; claim {L0} -> {R_d}){twice}")]
    if ext != reduction:
        return out + [("UNKNOWN", f"stated extinguishments {ext} do not reconcile with the established reduction {reduction}")]
    if R_d != 0 and partial == "EXCLUDE":
        return out + [("FAIL", "partial settlement excluded by a scope rule (alternative proposal); net bridge change 0")]
    return out + [("NEUTRAL", f"matched {'partial' if R_d else 'full'} settlement: claim {L0} -> {R_d}, paid {paid}, "
                              f"extinguished {ext}")]

def eval_group(members, E, d, partial):
    """A claim and every settling record linked to it (or one record carrying its own claim facts)."""
    claim = next((f for _, k, f in members if k == "CLAIM"), None)
    out, legs = [], []
    for eid, kind, f in members:
        if kind != "CLAIM":
            st, leg = settlement_leg(kind, f, E, d)
            out += st
            if leg is not None:
                legs.append((eid, leg))
    if legs:
        inline = members[0][2] if len(members) == 1 else {}
        out += reconcile_claim(claim if claim is not None else inline, legs, partial)
    elif claim is not None:
        L0, R_d = claim.get("line_at_E"), claim.get("remaining_at_d")
        if L0 is not None and R_d is not None and L0 != R_d:
            out.append(("FAIL", f"BCc: claim {L0} -> {R_d} in (E, d] without an established settlement leg"))
        else:
            out.append(("NOTE", "claim: no settlement leg in (E, d]"))
    return out

def eval_event_r3(kind, f, E, d):
    """Revision 2's eval_event, except a cancelled business combination: unknown timing never passes."""
    if kind != "BUSINESS_COMBINATION" or f.get("status") != "CANCELLED":
        return eval_event(kind, f, E, d)
    out = []
    if f.get("in_underwriting_path") is not None:
        out.append(("NOTE", f"BCb: underwriting path includes it: {f['in_underwriting_path']} (no waiver)"))
    ann, cx = f.get("announced_public"), f.get("cancelled")
    if cx is None:
        return out + [("UNKNOWN", "BCb: cancellation date not established")]
    if cx > d and ann is None:
        return out + [("UNKNOWN", "BCb: cancelled after d, announcement date not established (pending at d if announced by d)")]
    if cx > d and ann <= d:
        return out + [("FAIL", f"BCb: announced by d and pending at d ({WINDOW_NOTE})")]
    amt = f.get("termination_payment")
    if amt is None:
        return out + [("UNKNOWN", "BCb: termination payment not established")]
    if amt == 0:
        return out + [("NO_EFFECT", "BCb: cancelled with no termination payment")]
    paid = f.get("termination_paid")
    if paid is None:
        return out + [("UNKNOWN", f"BCb/BCc: termination payment {amt} established, payment date not; it may fall in (E, d]")]
    if in_window(paid, E, d):
        return out + [("FAIL", "BCb/BCc: termination payment in (E, d]")]
    if paid <= E:
        return out + [("NO_EFFECT", "BCb: termination payment made by E (in the snapshot balances)")]
    ob = f.get("termination_obligation")              # the date the obligation arose
    if ob is None:
        return out + [("UNKNOWN", "BCc: termination payment after d; date the obligation arose not established "
                                  "(not yet paid is not proof of no bridge effect)")]
    if in_window(ob, E, d):
        return out + [("FAIL", "BCc: termination obligation arose in (E, d], outstanding at d (a claim)")]
    if ob <= E:
        return out + [("NOTE", "BCc: obligation arose by E; whether it is a bridge line at E is a C6 question at E"),
                      ("NO_EFFECT", "BCc: no change in (E, d]")]
    return out + [("NO_EFFECT", "BCc: obligation arose after d")]

def scoped(label, members, evaluate):
    """Evaluate every combination of conflicting facts across the members. A conflict blocks only if it changes
    the decisive statuses; otherwise it is a note. Nothing is resolved by recency or source rank."""
    slots = [(i, n) for i, (_, _, fs) in enumerate(members) for n in sorted(fs)]
    verdicts = []
    for combo in product(*(sorted(members[i][2][n], key=str) for i, n in slots)):
        concrete = [(eid, kind, {}) for eid, kind, _ in members]
        for (i, n), v in zip(slots, combo):
            concrete[i][2][n] = v
        verdicts.append(tuple(evaluate(concrete)))
    conflicting = [f"{members[i][0]}.{n}" for i, n in slots if len(members[i][2][n]) > 1]
    decisive = {tuple(s for s, _ in v if s != "NOTE") for v in verdicts}
    if len(decisive) == 1:
        res = [(s, f"{label}: {m}") for s, m in verdicts[0]]
        if conflicting:
            res.append(("NOTE", f"{label}: conflicting {', '.join(conflicting)} does not change the classification"))
        return res
    return [("UNKNOWN", f"{label}: conflicting {', '.join(conflicting)} changes the classification")]

def bc_r3(E, d, T, records, absence_standard_met, partial="RECONCILE"):
    out, groups = [], {}
    for eid, e in sorted(merge([x for x in records if x["public_at"] <= T]).items()):
        if len(e["kinds"]) != 1:
            out.append(("UNKNOWN", f"{eid}: conflicting event kinds {sorted(e['kinds'])}"))
            continue
        kind = next(iter(e["kinds"]))
        if kind == "CLAIM" or kind in SETTLING:
            ids = e["facts"].get("claim_id", {eid}) if kind in SETTLING else {eid}
            if len(ids) != 1:
                out.append(("UNKNOWN", f"{eid}: conflicting claim identity {sorted(ids)}"))
                continue
            groups.setdefault(next(iter(ids)), []).append((eid, kind, e["facts"]))
        else:
            out += scoped(eid, [(eid, kind, e["facts"])], lambda ms: eval_event_r3(ms[0][1], ms[0][2], E, d))
    for cid, members in sorted(groups.items()):
        label = cid if [m[0] for m in members] == [cid] else f"{cid} ({', '.join(m[0] for m in members)})"
        out += scoped(label, members, lambda ms: eval_group(ms, E, d, partial))
    if not absence_standard_met:
        out.append(("UNKNOWN", "ABSENCE_STANDARD_NOT_MET for events not otherwise known"))
    statuses = {s for s, _ in out}
    overall = "FAIL" if "FAIL" in statuses else "UNKNOWN" if "UNKNOWN" in statuses else "PASS"
    return overall, sorted(out)

div3 = dict(ex_date="2025-12-15", pay_date="2026-01-15", line_at_E=50, amount_paid=50, funding="ELIGIBLE_CASH")
ann3 = dict(status="CANCELLED", announced_public="2026-01-05")
pre3 = dict(status="CANCELLED", announced_public="2025-11-01", cancelled="2025-12-20")
cases8 = [
    ("S1 payable settled in full: every leg and remaining 0 recorded",
     [rec("div1", "DIVIDEND", **div3), rec("div1", "DIVIDEND", extinguished=50, remaining_at_d=0)], True, "PASS"),
    ("S2 the same, extinguishment leg missing", [rec("div1", "DIVIDEND", **div3, remaining_at_d=0)], True, "UNKNOWN"),
    ("S3 paid 60 against a payable of 50", [rec("div1", "DIVIDEND", **{**div3, "amount_paid": 60}, extinguished=50, remaining_at_d=0)],
     True, "FAIL"),
    ("S4 paid in (E, d], payable established as absent at E",
     [rec("div1", "DIVIDEND", **{**div3, "line_at_E": 0}, extinguished=0, remaining_at_d=0)], True, "FAIL"),
    ("S5 duplicate descriptions of S1 (one event, not two)",
     [rec("div1", "DIVIDEND", **div3, extinguished=50, remaining_at_d=0)] * 2, True, "PASS"),
    ("S6 duplicates disagree on the amount paid (50 or 55)",
     [rec("div1", "DIVIDEND", **div3, extinguished=50, remaining_at_d=0), rec("div1", "DIVIDEND", amount_paid=55)], True, "UNKNOWN"),
    ("S7 neutral settlement alongside a genuinely new claim",
     [rec("div1", "DIVIDEND", **div3, extinguished=50, remaining_at_d=0),
      rec("c1", "CLAIM_CHANGE", effective="2026-01-20", cause="NEW_CLAIM")], True, "FAIL"),
] + cases6[7:] + [
    ("S25 partial settlement, fully evidenced: claim 100, paid 40, extinguished 40, remaining 60",
     [rec("s1", "SETTLEMENT", pay_date="2026-01-20", line_at_E=100, amount_paid=40, funding="ELIGIBLE_CASH",
          extinguished=40, remaining_at_d=60)], True, "PASS"),
    ("S26 unequal payment and extinguishment: paid 45, extinguished 40, remaining 60",
     [rec("s1", "SETTLEMENT", pay_date="2026-01-20", line_at_E=100, amount_paid=45, funding="ELIGIBLE_CASH",
          extinguished=40, remaining_at_d=60)], True, "FAIL"),
    ("S27 partial settlement, remaining balance at d not established",
     [rec("s1", "SETTLEMENT", pay_date="2026-01-20", line_at_E=100, amount_paid=40, funding="ELIGIBLE_CASH",
          extinguished=40)], True, "UNKNOWN"),
    ("S28 two payments against one claim: 30 and 40, remaining 30",
     [rec("cl1", "CLAIM", line_at_E=100, remaining_at_d=30),
      rec("p1", "SETTLEMENT", claim_id="cl1", pay_date="2026-01-10", amount_paid=30, funding="ELIGIBLE_CASH", extinguished=30),
      rec("p2", "SETTLEMENT", claim_id="cl1", pay_date="2026-02-01", amount_paid=40, funding="NEW_DEBT", extinguished=40)],
     True, "PASS"),
    ("S29 two payments of 40 both citing the same reduction (100 -> 60)",
     [rec("cl1", "CLAIM", line_at_E=100, remaining_at_d=60),
      rec("p1", "SETTLEMENT", claim_id="cl1", pay_date="2026-01-10", amount_paid=40, funding="ELIGIBLE_CASH", extinguished=40),
      rec("p2", "SETTLEMENT", claim_id="cl1", pay_date="2026-02-01", amount_paid=40, funding="ELIGIBLE_CASH", extinguished=40)],
     True, "FAIL"),
    ("S30 paid 40, claim 100 -> 60, stated extinguishment 30",
     [rec("s1", "SETTLEMENT", pay_date="2026-01-20", line_at_E=100, amount_paid=40, funding="ELIGIBLE_CASH",
          extinguished=30, remaining_at_d=60)], True, "UNKNOWN"),
    ("S31 cancelled in (E, d], termination payment 20 established, payment date not",
     [rec("a5", "BUSINESS_COMBINATION", **ann3, cancelled="2026-02-01", termination_payment=20)], True, "UNKNOWN"),
    ("S32 termination payment on d (inside (E, d])",
     [rec("a5", "BUSINESS_COMBINATION", **ann3, cancelled="2026-02-01", termination_payment=20, termination_paid="2026-02-15")],
     True, "FAIL"),
    ("S33 cancelled before E, termination payment on E (in the snapshot)",
     [rec("a5", "BUSINESS_COMBINATION", **pre3, termination_payment=20, termination_paid="2025-12-31")], True, "PASS"),
    ("S34 paid after d, obligation arose in (E, d]: payable outstanding at d",
     [rec("a5", "BUSINESS_COMBINATION", **ann3, cancelled="2026-02-01", termination_payment=20, termination_paid="2026-03-01",
          termination_obligation="2026-02-01")], True, "FAIL"),
    ("S35 paid after d, date the obligation arose not established",
     [rec("a5", "BUSINESS_COMBINATION", **ann3, cancelled="2026-02-01", termination_payment=20, termination_paid="2026-03-01")],
     True, "UNKNOWN"),
    ("S36 cancelled before E, obligation arose by E, paid after d",
     [rec("a5", "BUSINESS_COMBINATION", **pre3, termination_payment=20, termination_paid="2026-03-01",
          termination_obligation="2025-12-20")], True, "PASS"),
    ("S37 payment-date record public only after T",
     [rec("a5", "BUSINESS_COMBINATION", **ann3, cancelled="2026-02-01", termination_payment=20),
      rec("a5", "BUSINESS_COMBINATION", public="2026-05-01", termination_paid="2026-02-10")], True, "UNKNOWN"),
    ("S38 cancelled after d, announcement date not established, no termination payment",
     [rec("a6", "BUSINESS_COMBINATION", status="CANCELLED", cancelled="2026-03-01", termination_payment=0)], True, "UNKNOWN"),
]
print("  (E 2025-12-31, d 2026-02-15, T 2026-04-15; 'True' = an approved absence standard is assumed met. S1-S24 re-run.)")
for name, recs, std, expected in cases8:
    got = bc_r3(E6, d6, T6, recs, std)
    assert got[0] == expected, (name, got)
    print(f"  {name:88s} std={str(std):5s} {got[0]:7s}")
    for s, m in got[1]:
        print(f"      {s:9s} {m}")
for (n2, _, _, x2), (n3, _, _, x3) in zip(cases6, cases8[:24]):
    assert n2.split()[0] == n3.split()[0] and x2 == x3          # S1-S24 outcomes unchanged
by = {n.split()[0]: recs for n, recs, _, _ in cases8}
checks = [
    ("S1 with Revision 2's evidence set (no remaining balance at d) under Revision 3",
     bc_r3(E6, d6, T6, [rec("div1", "DIVIDEND", **div3), rec("div1", "DIVIDEND", extinguished=50)], True), "UNKNOWN"),
    ("S25 under the alternative scope rule excluding partial settlements", bc_r3(E6, d6, T6, by["S25"], True, "EXCLUDE"), "FAIL"),
    ("S37 re-evaluated at a later cutoff T2 = 2026-06-01 (separate evaluation)", bc_r3(E6, d6, "2026-06-01", by["S37"], True), "FAIL"),
    ("Revision 2 predicate on the partial settlement (Revision 2 field names)",
     bc_r2(E6, d6, T6, [rec("s1", "SETTLEMENT", pay_date="2026-01-20", line_at_E=100, amount_paid=40, funding="ELIGIBLE_CASH",
                            line_extinguished=40)], True), "FAIL"),
    ("Revision 2 predicate on S31 (termination payment date unknown)", bc_r2(E6, d6, T6, by["S31"], True), "PASS"),
    ("Revision 2 predicate on S38 (cancelled after d, announcement unknown)", bc_r2(E6, d6, T6, by["S38"], True), "PASS"),
]
for label, got, expected in checks:
    assert got[0] == expected, (label, got)
    print(f"  {label}: {got[0]}")
    for s, m in got[1]:
        print(f"      {s:9s} {m}")
print("all Revision 3 assertions hold")
```

### Output

```text
A.1 Bridge arithmetic (all amounts in currency units; S = 100 shares; market prices the true state at d)
case                                                       kind                EQ_d    D_d    C_d   ND_d    A_d    P_d  EV snap  EV roll    ref err snap  m* snap  m* roll
X0 no event                                                bridge-only       1000.0    700    200    500      0  10.00   1500.0   1500.0   1500     +0.0 15.0000% 15.0000%
X1 borrow 200, proceeds held as eligible cash              bridge-only       1000.0    900    400    500      0  10.00   1500.0   1500.0   1500     +0.0 15.0000% 15.0000%
X2 repay 100 from eligible cash                            bridge-only       1000.0    600    100    500      0  10.00   1500.0   1500.0   1500     +0.0 15.0000% 15.0000%
X3 cash dividend 50, ex-date and paid in (E,d]             bridge-only        950.0    700    150    550      0   9.50   1450.0   1500.0   1500    -50.0 14.5000% 15.0000%
X3b dividend 50, ex-date in (E,d], paid after d            bridge-only        950.0    700    200    500    -50   9.50   1450.0   1500.0   1500    -50.0 14.5000% 15.0000%
X4a acquisition: pay 300 (200 cash + 100 debt) for W=360   operating change  1060.0    800      0    800      0  10.60   1560.0   1860.0   1500    +60.0 15.6000% 18.6000%
X4b the same acquisition with W=300                        operating change  1000.0    800      0    800      0  10.00   1500.0   1800.0   1500     +0.0 15.0000% 18.0000%
X5 operating cash +40 realized (tau=0, anticipated at E)   operating change  1000.0    700    240    460      0  10.00   1500.0   1460.0   1500     +0.0 15.0000% 14.6000%
X5b operating cash -40 used (tau=0, anticipated at E)      operating change  1000.0    700    160    540      0  10.00   1500.0   1540.0   1500     +0.0 15.0000% 15.4000%
X6 restricted 100 at E becomes eligible in (E,d]           bridge-only       1000.0    700    200    500      0  10.00   1600.0   1500.0   1500   +100.0 16.0000% 15.0000%
X6b C6 line -100 unchanged from E to d                     bridge-only        900.0    700    200    500   -100   9.00   1500.0   1500.0   1500     +0.0 15.0000% 15.0000%

A.2 Acquisition X4a against the forecast path each bridge would need
  pre-acquisition business on R0's path: m* 15.0000%
  snapshot bridge, read on R0's path: m* 15.6000% (the deal's NPV of 60 is attributed to the old business)
  rolled bridge, read on R0's path: m* 18.6000% (all 360 of acquired value attributed to the old revenue)
  rolled bridge with a re-based path that includes the acquired business and no further Acq for the price already paid:
    combined operating value 1860 = old 1500 + acquired 360; deducting the 300 again would count the purchase twice

A.3 Elapsed-time drift (no event; tau = 0.25 years; equity accretes at 10%)
  equity at d 1024.1137; EV with NET_DEBT at E 1524.1137; m* 15.2411% against 15.0000%
  the same under every option: a bridge-only reconciliation moves no cash here, so it changes nothing

A.4 Proposed Option 2 predicate on synthetic records (illustrative; not production code; not a proof)
  no visible defined event, no approved standard                           UNKNOWN  ['ABSENCE_STANDARD_NOT_MET']
  no visible defined event, an approved standard met (hypothetical)        PASS     []
  dividend ex-date in (E, d]                                               FAIL     ['BCa: ex-date in (E, d]']
  dividend declared before E, payable in the bridge at E, paid in (E, d]   PASS     []
  the same, payable not in the bridge at E                                 FAIL     ['BCa: paid in (E, d], payable not in the bridge at E']
  acquisition closed in (E, d]                                             FAIL     ['BCb: closed in (E, d]']
  acquisition announced before d, pending at d                             FAIL     ['BCb: announced and pending at d']
  acquisition announced after d, before T                                  PASS     []
  borrowing with proceeds held as eligible cash                            PASS     []
  cash eligibility change in (E, d]                                        FAIL     ['BCc: ELIGIBILITY_CHANGE in (E, d]']
  dividend ex-date in (E, d] but public after T (invisible at T)           UNKNOWN  ['ABSENCE_STANDARD_NOT_MET']
  conflicting evidence on an acquisition's closing                         UNKNOWN  ['ACQUISITION: conflicting evidence']
  buyback in (E, d]: outside BC (IS-13Cf refuses the comparison)           PASS     []
  the same late-public dividend at a later cutoff T2 = 2026-06-01 (a separate evaluation) FAIL     ['BCa: ex-date in (E, d]']
  backfilled record: public before T, recorded after T (RESEARCH_AS_OF sees it) FAIL
all assertions hold

A.5 Finite-time example with a dated schedule (enterprise rate r = 10%; t in years from E; d = E + 0.25)
  anticipated realization: 40 at t = 0.25
    V_E 1502.6945; V_d 1498.9300; ND_E 500; ND_d 460; equity E 1002.6945 -> d 1038.9300 (equity return +3.6138% against (1+r)^tau - 1 = +2.4114%: not equal)
    EV_snap 1538.9300; EV_snap discounted to E at r 1502.6945; EV_roll 1498.9300
    VT-A (t = 0 is E, E-dated schedule): reference V_E 1502.6945; snap undiscounted +36.2355, snap discounted +0.0000, roll discounted -39.0582
    VT-B (t = 0 is d, schedule re-dated to d): reference V_d 1498.9300; snap +40.0000, roll +0.0000
  forecast surprise: 25 realized instead of 40
    V_E 1502.6945; V_d 1498.9300; ND_E 500; ND_d 475; equity E 1002.6945 -> d 1023.9300 (equity return +2.1178% against (1+r)^tau - 1 = +2.4114%: not equal)
    EV_snap 1523.9300; EV_snap discounted to E at r 1488.0477; EV_roll 1498.9300
    VT-A (t = 0 is E, E-dated schedule): reference V_E 1502.6945; snap undiscounted +21.2355, snap discounted -14.6468, roll discounted -39.0582
    VT-B (t = 0 is d, schedule re-dated to d): reference V_d 1498.9300; snap +25.0000, roll +0.0000
  passage of time only: V_E 1500.0000; V_d 1536.1705 = V_E (1+r)^tau 1536.1705; EV_snap = EV_roll = 1536.1705

A.6 Revision 2 BC predicate (E 2025-12-31, d 2026-02-15, T 2026-04-15; 'True' = an approved absence standard is assumed met)
  S1 payable settled: payment and extinguishment both recorded       std=True  PASS   
      NEUTRAL   div1: BCa: matched settlement (all legs established)
  S2 the same, extinguishment leg missing                            std=True  UNKNOWN
      UNKNOWN   div1: BCa: settlement leg not established: line_extinguished
  S3 paid 60 against a payable of 50                                 std=True  FAIL   
      FAIL      div1: BCa: unreconciled net bridge change (paid 60, line at E 50, extinguished 50)
  S4 paid in (E, d], payable established as absent at E              std=True  FAIL   
      FAIL      div1: BCa: paid in (E, d] but the claim was not in the bridge at E
  S5 duplicate descriptions of S1 (one event, not two)               std=True  PASS   
      NEUTRAL   div1: BCa: matched settlement (all legs established)
  S6 duplicates disagree on the amount paid (50 or 55)               std=True  UNKNOWN
      UNKNOWN   div1: conflicting amount_paid changes the classification
  S7 neutral settlement alongside a genuinely new claim              std=True  FAIL   
      FAIL      c1: BCc: new claim in (E, d]
      NEUTRAL   div1: BCa: matched settlement (all legs established)
  S8 borrowing record with only its kind                             std=True  UNKNOWN
      UNKNOWN   b1: borrowing: retention as eligible cash not established
  S9 borrowing, proceeds established as retained eligible cash       std=True  PASS   
      NEUTRAL   b1: borrowing: proceeds established as retained eligible cash
  S10 borrowing, 150 of 200 retained (contradicted)                  std=True  UNKNOWN
      UNKNOWN   b1: borrowing: retention contradicted (150 of 200); use not classified
  S11 repayment, funding from eligible cash established              std=True  PASS   
      NEUTRAL   p1: repayment: funded from ELIGIBLE_CASH (established)
  S12 repayment, funding source missing                              std=True  UNKNOWN
      UNKNOWN   p1: repayment: funding source not established
  S13 dividend ex-date in (E, d] plus a relevant acquisition conflict std=True  FAIL   
      FAIL      div2: BCa: ex-date in (E, d]
      UNKNOWN   a1: conflicting closing changes the classification
  S14 unrelated conflict: both candidate closing dates before E      std=True  PASS   
      NOTE      a1: conflicting closing does not change the classification
      NO_EFFECT a1: BCb: outside the proposed scope
  S15 cancelled in (E, d], no termination payment                    std=True  PASS   
      NO_EFFECT a2: BCb: cancelled with no termination payment in (E, d]
  S16 cancelled in (E, d], termination payment paid in (E, d]        std=True  FAIL   
      FAIL      a2: BCb/BCc: termination payment in (E, d]
  S17 cancelled, termination payment not established                 std=True  UNKNOWN
      UNKNOWN   a2: BCb: termination payment not established
  S18 closed in (E, d], disclosed after d but before T               std=True  FAIL   
      FAIL      a3: BCb: closed in (E, d] (scope rule (proposed), not a claim that the event produced a pricing error)
  S19 closed in (E, d], disclosed only after T (standard met)        std=True  PASS   
  S20 announced by d, pending at d                                   std=True  FAIL   
      FAIL      a4: BCb: announced by d and pending at d (scope rule (proposed), not a claim that the event produced a pricing error)
  S21 announced after d, pending (outside the proposed scope)        std=True  PASS   
      NO_EFFECT a4: BCb: announced after d: outside the proposed scope (a scope choice)
  S22 dividend record without an ex-date                             std=True  UNKNOWN
      UNKNOWN   div3: BCa: ex-date not established
  S23 C6 line change with no established cause                       std=True  UNKNOWN
      UNKNOWN   c2: BCc: claim change date or cause not established
  S24 no known event, no approved absence standard                   std=False UNKNOWN
      UNKNOWN   ABSENCE_STANDARD_NOT_MET for events not otherwise known
  S19 re-evaluated at a later cutoff T2 = 2026-06-01: FAIL (a separate evaluation; the stored result at T is unchanged)
  Revision 1 predicate on a kind-only borrowing record: PASS (the defect corrected by S8)
all Revision 2 assertions hold

A.7 What is moved between dates (A.5's schedule: 40 at t = 0.25, 110 + 1500 at t = 1; r = 10%; t in years from E)
  K1 A.5 timing: 40 received at d = 0.25
    V_E 1502.6945; V_d 1498.9300; C_d 240.0000; D_d 700.0000; EV_snap 1538.9300; EV_roll 1498.9300
    M1 EV_snap moved to E at r 1502.6945: vs V_E +0.0000 = realized-cash term +0.0000 + debt-balance term -0.0000
    M2 market equity moved to E at r, ND_E kept at E 1514.4675: vs V_E +11.7730
    current engine (EV_snap, not moved) vs V_E +36.2355; VT-B (schedule re-dated to d): EV_snap vs V_d +40.0000, EV_roll vs V_d +0.0000
  K2 counterexample: 40 received at 0.25, d = 0.50, cash held at zero interest
    V_E 1502.6945; V_d 1535.0748; C_d 240.0000; D_d 700.0000; EV_snap 1575.0748; EV_roll 1535.0748
    M1 EV_snap moved to E at r 1501.7749: vs V_E -0.9197 = realized-cash term -0.9197 + debt-balance term -0.0000
    M2 market equity moved to E at r, ND_E kept at E 1525.0436: vs V_E +22.3490
    current engine (EV_snap, not moved) vs V_E +72.3802; VT-B (schedule re-dated to d): EV_snap vs V_d +40.0000, EV_roll vs V_d +0.0000
  K3 control: as K2, cash accumulating at r from receipt to d (a matched assumption, not proposed for real cash)
    V_E 1502.6945; V_d 1535.0748; C_d 240.9645; D_d 700.0000; EV_snap 1576.0393; EV_roll 1535.0748
    M1 EV_snap moved to E at r 1502.6945: vs V_E -0.0000 = realized-cash term +0.0000 + debt-balance term -0.0000
    M2 market equity moved to E at r, ND_E kept at E 1525.9632: vs V_E +23.2687
    current engine (EV_snap, not moved) vs V_E +73.3448; VT-B (schedule re-dated to d): EV_snap vs V_d +40.9645, EV_roll vs V_d -0.0000
  K4 as K2, debt accruing unpaid interest at a declared 6% a year and counted in ND_d (synthetic)
    V_E 1502.6945; V_d 1535.0748; C_d 240.0000; D_d 720.6941; EV_snap 1554.3807; EV_roll 1535.0748
    M1 EV_snap moved to E at r 1482.0438: vs V_E -20.6507 = realized-cash term -0.9197 + debt-balance term -19.7311
    M2 market equity moved to E at r, ND_E kept at E 1505.3125: vs V_E +2.6180
    current engine (EV_snap, not moved) vs V_E +51.6861; VT-B (schedule re-dated to d): EV_snap vs V_d +19.3059, EV_roll vs V_d +0.0000
  M1 recovers V_E only when every balance in the bridge moves exactly as discounting at r assumes (K1, K3);
  otherwise the residual is the realized-cash and balance terms above (K2, K4). Selecting t = 0 = E alone fixes none of them.

A.8 Revision 3 BC predicate: claim-level settlement reconciliation; termination-payment timing
  (E 2025-12-31, d 2026-02-15, T 2026-04-15; 'True' = an approved absence standard is assumed met. S1-S24 re-run.)
  S1 payable settled in full: every leg and remaining 0 recorded                           std=True  PASS   
      NEUTRAL   div1: matched full settlement: claim 50 -> 0, paid 50, extinguished 50
      NOTE      div1: leg div1: paid 50 from ELIGIBLE_CASH, extinguished 50
  S2 the same, extinguishment leg missing                                                  std=True  UNKNOWN
      UNKNOWN   div1: settlement leg div1 not established: extinguished
  S3 paid 60 against a payable of 50                                                       std=True  FAIL   
      FAIL      div1: unreconciled net bridge change +10 (paid 60; claim 50 -> 0)
      NOTE      div1: leg div1: paid 60 from ELIGIBLE_CASH, extinguished 50
  S4 paid in (E, d], payable established as absent at E                                    std=True  FAIL   
      FAIL      div1: paid in (E, d] but the claim was not in the bridge at E
      NOTE      div1: leg div1: paid 50 from ELIGIBLE_CASH, extinguished 0
  S5 duplicate descriptions of S1 (one event, not two)                                     std=True  PASS   
      NEUTRAL   div1: matched full settlement: claim 50 -> 0, paid 50, extinguished 50
      NOTE      div1: leg div1: paid 50 from ELIGIBLE_CASH, extinguished 50
  S6 duplicates disagree on the amount paid (50 or 55)                                     std=True  UNKNOWN
      UNKNOWN   div1: conflicting div1.amount_paid changes the classification
  S7 neutral settlement alongside a genuinely new claim                                    std=True  FAIL   
      FAIL      c1: BCc: new claim in (E, d]
      NEUTRAL   div1: matched full settlement: claim 50 -> 0, paid 50, extinguished 50
      NOTE      div1: leg div1: paid 50 from ELIGIBLE_CASH, extinguished 50
  S8 borrowing record with only its kind                                                   std=True  UNKNOWN
      UNKNOWN   b1: borrowing: retention as eligible cash not established
  S9 borrowing, proceeds established as retained eligible cash                             std=True  PASS   
      NEUTRAL   b1: borrowing: proceeds established as retained eligible cash
  S10 borrowing, 150 of 200 retained (contradicted)                                        std=True  UNKNOWN
      UNKNOWN   b1: borrowing: retention contradicted (150 of 200); use not classified
  S11 repayment, funding from eligible cash established                                    std=True  PASS   
      NEUTRAL   p1: repayment: funded from ELIGIBLE_CASH (established)
  S12 repayment, funding source missing                                                    std=True  UNKNOWN
      UNKNOWN   p1: repayment: funding source not established
  S13 dividend ex-date in (E, d] plus a relevant acquisition conflict                      std=True  FAIL   
      FAIL      div2: BCa: ex-date in (E, d]
      UNKNOWN   a1: conflicting a1.closing changes the classification
  S14 unrelated conflict: both candidate closing dates before E                            std=True  PASS   
      NOTE      a1: conflicting a1.closing does not change the classification
      NO_EFFECT a1: BCb: outside the proposed scope
  S15 cancelled in (E, d], no termination payment                                          std=True  PASS   
      NO_EFFECT a2: BCb: cancelled with no termination payment
  S16 cancelled in (E, d], termination payment paid in (E, d]                              std=True  FAIL   
      FAIL      a2: BCb/BCc: termination payment in (E, d]
  S17 cancelled, termination payment not established                                       std=True  UNKNOWN
      UNKNOWN   a2: BCb: termination payment not established
  S18 closed in (E, d], disclosed after d but before T                                     std=True  FAIL   
      FAIL      a3: BCb: closed in (E, d] (scope rule (proposed), not a claim that the event produced a pricing error)
  S19 closed in (E, d], disclosed only after T (standard met)                              std=True  PASS   
  S20 announced by d, pending at d                                                         std=True  FAIL   
      FAIL      a4: BCb: announced by d and pending at d (scope rule (proposed), not a claim that the event produced a pricing error)
  S21 announced after d, pending (outside the proposed scope)                              std=True  PASS   
      NO_EFFECT a4: BCb: announced after d: outside the proposed scope (a scope choice)
  S22 dividend record without an ex-date                                                   std=True  UNKNOWN
      UNKNOWN   div3: BCa: ex-date not established
  S23 C6 line change with no established cause                                             std=True  UNKNOWN
      UNKNOWN   c2: BCc: claim change date or cause not established
  S24 no known event, no approved absence standard                                         std=False UNKNOWN
      UNKNOWN   ABSENCE_STANDARD_NOT_MET for events not otherwise known
  S25 partial settlement, fully evidenced: claim 100, paid 40, extinguished 40, remaining 60 std=True  PASS   
      NEUTRAL   s1: matched partial settlement: claim 100 -> 60, paid 40, extinguished 40
      NOTE      s1: leg s1: paid 40 from ELIGIBLE_CASH, extinguished 40
  S26 unequal payment and extinguishment: paid 45, extinguished 40, remaining 60           std=True  FAIL   
      FAIL      s1: unreconciled net bridge change +5 (paid 45; claim 100 -> 60)
      NOTE      s1: leg s1: paid 45 from ELIGIBLE_CASH, extinguished 40
  S27 partial settlement, remaining balance at d not established                           std=True  UNKNOWN
      NOTE      s1: leg s1: paid 40 from ELIGIBLE_CASH, extinguished 40
      UNKNOWN   s1: remaining claim at d not established
  S28 two payments against one claim: 30 and 40, remaining 30                              std=True  PASS   
      NEUTRAL   cl1 (cl1, p1, p2): matched partial settlement: claim 100 -> 30, paid 70, extinguished 70
      NOTE      cl1 (cl1, p1, p2): leg p1: paid 30 from ELIGIBLE_CASH, extinguished 30
      NOTE      cl1 (cl1, p1, p2): leg p2: paid 40 from NEW_DEBT, extinguished 40
  S29 two payments of 40 both citing the same reduction (100 -> 60)                        std=True  FAIL   
      FAIL      cl1 (cl1, p1, p2): unreconciled net bridge change +40 (paid 80; claim 100 -> 60); stated extinguishments 80 exceed the established reduction 40 (a reduction counts once)
      NOTE      cl1 (cl1, p1, p2): leg p1: paid 40 from ELIGIBLE_CASH, extinguished 40
      NOTE      cl1 (cl1, p1, p2): leg p2: paid 40 from ELIGIBLE_CASH, extinguished 40
  S30 paid 40, claim 100 -> 60, stated extinguishment 30                                   std=True  UNKNOWN
      NOTE      s1: leg s1: paid 40 from ELIGIBLE_CASH, extinguished 30
      UNKNOWN   s1: stated extinguishments 30 do not reconcile with the established reduction 40
  S31 cancelled in (E, d], termination payment 20 established, payment date not            std=True  UNKNOWN
      UNKNOWN   a5: BCb/BCc: termination payment 20 established, payment date not; it may fall in (E, d]
  S32 termination payment on d (inside (E, d])                                             std=True  FAIL   
      FAIL      a5: BCb/BCc: termination payment in (E, d]
  S33 cancelled before E, termination payment on E (in the snapshot)                       std=True  PASS   
      NO_EFFECT a5: BCb: termination payment made by E (in the snapshot balances)
  S34 paid after d, obligation arose in (E, d]: payable outstanding at d                   std=True  FAIL   
      FAIL      a5: BCc: termination obligation arose in (E, d], outstanding at d (a claim)
  S35 paid after d, date the obligation arose not established                              std=True  UNKNOWN
      UNKNOWN   a5: BCc: termination payment after d; date the obligation arose not established (not yet paid is not proof of no bridge effect)
  S36 cancelled before E, obligation arose by E, paid after d                              std=True  PASS   
      NOTE      a5: BCc: obligation arose by E; whether it is a bridge line at E is a C6 question at E
      NO_EFFECT a5: BCc: no change in (E, d]
  S37 payment-date record public only after T                                              std=True  UNKNOWN
      UNKNOWN   a5: BCb/BCc: termination payment 20 established, payment date not; it may fall in (E, d]
  S38 cancelled after d, announcement date not established, no termination payment         std=True  UNKNOWN
      UNKNOWN   a6: BCb: cancelled after d, announcement date not established (pending at d if announced by d)
  S1 with Revision 2's evidence set (no remaining balance at d) under Revision 3: UNKNOWN
      NOTE      div1: leg div1: paid 50 from ELIGIBLE_CASH, extinguished 50
      UNKNOWN   div1: remaining claim at d not established
  S25 under the alternative scope rule excluding partial settlements: FAIL
      FAIL      s1: partial settlement excluded by a scope rule (alternative proposal); net bridge change 0
      NOTE      s1: leg s1: paid 40 from ELIGIBLE_CASH, extinguished 40
  S37 re-evaluated at a later cutoff T2 = 2026-06-01 (separate evaluation): FAIL
      FAIL      a5: BCb/BCc: termination payment in (E, d]
  Revision 2 predicate on the partial settlement (Revision 2 field names): FAIL
      FAIL      s1: BCc: unreconciled net bridge change (paid 40, line at E 100, extinguished 40)
  Revision 2 predicate on S31 (termination payment date unknown): PASS
      NO_EFFECT a5: BCb: cancelled with no termination payment in (E, d]
  Revision 2 predicate on S38 (cancelled after d, announcement unknown): PASS
      NO_EFFECT a6: BCb: cancelled with no termination payment in (E, d]
all Revision 3 assertions hold
```
