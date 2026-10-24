# METHOD CHANGE RFC — Valuation Time for Implied-vs-Underwritten Comparisons

**Current status (2026-10-23 UTC): NARROW CONTRACT NC-E APPROVED, for comparisons only, by the owner (§10). Everything else remains unapproved. Implementation unauthorized.**
- **Approved, as bounded comparison methodology:** NC-1 to NC-4, recorded against Revision 2 at `297bd44`, with the owner's limits (§10.1). FD-0 is resolved **only** within NC-E's scope (d = E).
- **Deferred and unapproved:**
  - the general d > E contract (§4);
  - partial-year realized-flow subtraction;
  - interim bridge sources and roll-forward;
  - day-count and intra-year time coordinates;
  - VA-1 to VA-7;
  - a general valuation-time model;
  - the QD-7 brief's BC event screen, and FD-1 to FD-4.
- **Not authorized:**
  - evidence collection;
  - production records;
  - schemas, implementation and activation;
  - edits to adopted authority documents or `IMPLEMENTATION_PLAN.md`.
- **No real comparison passes.** Evidence, schema, implementation and activation prerequisites remain unmet.
- **Gates:** all unchanged.
- **Merge status:** this documentation record was merged into `master` as `e84dd1b` (PR #45) on 2026-10-23. See §11 below and [`IMPLEMENTATION_PLAN.md` §10.14](IMPLEMENTATION_PLAN.md#1014-comparison-valuation-time-narrow-contract-nc-e-owner-approval-2026-10-23-bounded-documentation-record-merged-2026-10-23-utc).

**Status at proposal (Revision 2, preserved):** **PROPOSED — UNAPPROVED.** Revision 2, 2026-10-23 UTC. A companion to the [QD-7 decision brief](QD7_FINANCING_COHERENCE_DECISION_BRIEF.md) in draft PR #45. No methodology is approved by this document, or by the requests that produced it. Everything below, through Appendix B, is preserved as proposed.

**Two parts, decidable separately:**
- **§3, the narrow contract NC-E (d = E),** is proposed for decision. It can be approved on its own.
- **§4, the design for d > E (VD),** is exploratory. It is not recommended, and it is not proposed for decision.

**What this RFC is:**
- **Authorized:** design and synthetic verification only.
- **What it changes:** nothing. No authority document, code, schema, data, record or research artifact is edited. Every "would change" below is a proposal; the approved text it names stays in force.
- **Base:** `master` at `8597ec1028c4cddd4b38b75989fd05d256dfc46a`. Line references are to that commit.
- **Sources:** repository text and synthetic arithmetic only. No source or price was fetched, no research model was invoked, and no record was created.
- **Gates: all unchanged.** Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.
- **The QD-7 brief:** its decisions FD-0 to FD-4 remain unapproved, and its BC event screen stays paused. No event rules are added here.
- **Out of scope:** standalone valuation, P2's per-share return and TTM.

**Revision history:**
- **Revision 1** (`ad77afb`) is preserved in git.
- **History kept in place:** its checks A.0 to A.5 and their output are unchanged byte for byte at the start of Appendix A, and its decision table is in §9.3.
- **Revision 2** (this text) corrects Revision 1 after the owner's review. The corrections are listed in §0.1.

**What the arithmetic shows.** Appendix A's identities hold by construction under declared synthetic assumptions. They check that the mechanics are internally consistent. They do not validate the assumptions, including that a market price reflects the true remaining flows.

### 0.1 Revision 2 corrections

| # | Revision 1 | Correction |
|---|---|---|
| R2-1 | "The smallest operational contract is VD at d = E"; VD and ER "operational with authorized evidence … at d = E only" | **Withdrawn.** The d = E contract is now separate (§3), and can be decided on its own. It needs no new interim-evidence category, but it is **not operationally usable**: existing evidence, schema, implementation and activation prerequisites remain unmet (§3.7) |
| R2-2 | "At d = E, VD is the engine formula unchanged: X = 0, the intervals are t" | **Not established for actual calendar dates** while the day count is open. Fiscal year ends 2025-01-25 and 2026-01-24 are 364 days apart, and ACT/365F gives 364/365, not 1. NC-E **explicitly retains** the engine's ordinal annual exponents. That is a retention, not a resolution of calendar time (§3.2). A.0's exact equivalence holds under its supplied convention τ_t = t, and A.6 shows an irregular calendar |
| R2-3 | Matching dates were treated as matching instants ("the closing price at d … every balance … at the close of d") | **A date label does not prove simultaneous measurement.** NC-E states a labelled same-instant assumption (§3.3). For d > E the question is open (§4.6) |
| R2-4 | `bridge_at_d` treated `REALIZED_M5` as an instant balance and checked only `measured_at = d`. The owner's record starting at 0.25, for a year beginning at 0, passed | **Balances and duration flows are kept separate.** X_k is checked for its period start and end, its declared measure, the C4 conversion, provenance, public availability, and missing or conflicting evidence. An end date alone is not enough (A.7, X1–X11; Revision 1's result is reproduced there) |
| R2-5 | "Realized M5 cash"; "X_k is the M5 flow, not the change in cash"; "the realized amount is counted once, in the bridge" | **Reworded.** M5 is the approved derived enterprise flow measure, not necessarily a cash receipt or the change in cash. Subtracting X_k rests on a full-year-parameter convention. It does not claim that every unit of M5 sits in the cash balance at d (§4.2) |
| R2-6 | VD recommended "as the contract"; VQ-1, VQ-3 and VQ-5 asked to "adopt" or "approve as design" | **Withdrawn.** The d > E design is exploratory, and no recommendation is made. §4.6 lists the questions that must be resolved before one could be (§9.2) |

## 0. The direction under evaluation

The owner's direction, evaluated here and not treated as approved:

> Value the remaining operating cash flows at the market-price date d, using their actual declared calendar dates and a claims bridge established at d. Refuse a basis-consistent comparison when the required timing or bridge cannot be established.

It is called **VD** below. At d = E it narrows to the contract NC-E in §3.

## 1. Problem

**Approved text fixes the parts but not how they combine:**
- flows "fall at year end" ([accounting RFC](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md) line 123);
- the terminal value is "discounted to t = 0" (line 1546);
- `NET_DEBT` is solved "at the snapshot date" (IS-9, line 169; SN-C, [share-denominator RFC](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md) line 223);
- the price is the unadjusted price at d.

**None of it says** which instant t = 0 is, how cash realized between E and d is treated, or at what rate anything is moved between E and d. The QD-7 brief records these as VT-1 to VT-4, and its §1.2 shows that choosing t = 0 = E alone leaves residuals that depend on how balances behave.

## 2. Dates and symbols

| Symbol | Meaning | Source |
|---|---|---|
| **E** | The **revenue reference period end**: the end of the fiscal year whose revenue is R_0, selected by SN-C | Share-denominator RFC §3.0 |
| **d** | The **valuation date**: the date of the unadjusted market price | Approved ordering E ≤ d ≤ T |
| **T** | The **research cutoff**: every input is read under `RESEARCH_AS_OF(T)` | IS-15 |
| **t** | The engine's **ordinal** fiscal-year index, t = 1..N. It is used as the discount exponent | `reverse_dcf.py:503`; accounting RFC §1.1 |
| **τ_t** | The **declared calendar date** of fiscal year t's flow: that fiscal year's end date. Used only in the exploratory §4 | Accounting RFC §3 (year-end flows) |
| **τ_N** | The **terminal date.** The terminal value `F_N(1 + g_T)/(r − g_T)` is a value there | Accounting RFC §21.1 |
| **k** | The fiscal year in progress at d: τ_{k−1} ≤ d < τ_k, with τ_0 = E | — |
| **X_k** | The **realized M5 flow** of year k over the period (τ_{k−1}, d]. It is a duration flow, not a balance | Accounting RFC C2, C4 |
| **B, p** | The **measurement date** of a balance, and its **publication date**. They are different facts | — |

**E and d are separate dates.** E fixes the revenue reference period and the forecast's year count. d fixes the price and, under VD, the valuation origin and the bridge.

## 3. The narrow contract NC-E (d = E): proposed for decision

### 3.1 What it defines

| Element | NC-E |
|---|---|
| **Revenue reference date** | E, selected and validated by SN-C, unchanged |
| **Valuation date** | E |
| **Price date** | d = E: the unadjusted closing price of the priced security on E (§3.4) |
| **Discount exponents** | The engine's **annual ordinal exponents**: F_t/(1 + r)^t for t = 1..N (accounting RFC §1.1; `reverse_dcf.py:503`). One period per fiscal year, whatever its length in days (§3.2) |
| **Terminal** | `F_N(1 + g_T)/(r − g_T)` discounted by (1 + r)^N: R-6's approved enterprise-terminal convention (line 1546), with t = 0 read as E |
| **Bridge** | IS-5, IS-9, IS-10, IS-11, C5 and C6 **as approved, at the snapshot date, which is E = d**. No text change is needed. `NET_DEBT` is resolved at E (SN-C) |
| **Shares** | IS-12C, IS-13C and `S_E^v` as approved. IS-13Ce passes trivially when b = d = E, and is otherwise as approved. IS-13Cd is as approved, and its QD-5 extraction rules remain unapproved |
| **IS-13Cf** | Proposed: `PASS` with the reason `EMPTY_WINDOW`, without invoking an absence standard (§3.5, NC-2) |
| **Instant** | A labelled same-instant assumption (§3.3, NC-3) |
| **Interpretation** | Ex-post (§3.6) |
| **Everything else** | IS-1 to IS-16 (with IS-12C and IS-13C), R-1, R-6, and the AC-9 outcomes, all unchanged. A comparison that fails any of them is O-2 `NOT_COMPARABLE`, as now |
| **d > E** | Outside NC-E. NC-4 proposes refusing it explicitly, pending a valuation-time decision |

### 3.2 Time coordinates (R2-2)

**Three different coordinates exist. NC-E uses the first, and chooses nothing else:**

| Coordinate | What it does | On A.6's 52/53-week calendar (364, 371, 364, 364 and 364 days) |
|---|---|---|
| **Ordinal exponents t** (the existing engine) | One discount period per fiscal year, whatever its length | Exponents 1 to 5. EV at m = 15% is 1,500.0000 |
| **Elapsed calendar-year fractions** | Exponents measured in days under a day-count convention | ACT/365F: 0.9973, 2.0137, … 5.0055; EV 1,499.1411, m* 15.0086%. ACT/365.25: m* 15.0045%. Both are illustrations; neither is proposed |
| **A fiscal-period coordinate** (considered) | Fiscal year ends at integers; a date inside a year is placed by its share of that year's days | Equals the ordinal exponents at year ends. An intra-year date such as 2025-07-26 is 0.5000, against 0.4986 under ACT/365F |

**What NC-E does and does not say about time:**
- **It retains** the ordinal exponents because they are the existing approved engine form. That is a declared retention.
- **It does not claim** that each period equals one elapsed calendar year.
- **It chooses no day count** and no intra-year coordinate. At d = E, no intra-year position is needed.
- **A.0's equivalence** with the engine holds under its supplied convention τ_t = t. On an irregular calendar the ordinal exponents and elapsed calendar fractions differ (A.6).

### 3.3 Same date versus same instant (R2-3)

**A closing price dated E and a balance sheet dated E do not, by themselves, prove they measure the same state.**
- The close ends the trading session; the balance sheet is "as of" the fiscal period end.
- Transactions after the close on E, cut-off conventions and time zones can separate the two.

**Proposed for NC-E (NC-3): a labelled assumption.**
- **The assumption:** `SAME_INSTANT_ASSUMED`. The closing price on E and the balances and count as of E are treated as describing the same state.
- **How it is used:** it is recorded with every result as an assumption, not as an established fact.
- **The alternative, not proposed:** an evidence requirement, for example establishing that no claims-changing transaction took effect on E after the close. That would be an event rule needing absence evidence of the QD-6 kind. If NC-3 is rejected, NC-E cannot pass without such evidence.

### 3.4 Refusal when no admissible price exists on E

**NC-E refuses with `NO_ADMISSIBLE_PRICE_AT_E`** (O-2 `NOT_COMPARABLE`) when any of these holds:
- **E is not a trading day** for the priced security. For example, 52/53-week years often end on a Saturday (A.6, A.8 N2).
- **No unadjusted closing price on E is visible at T** (A.8 N5).
- **Only a price on a non-admissible basis** exists, such as split-adjusted or unknown. This is the existing price-basis rule (A.8 N3).
- **Visible unadjusted closes conflict** (A.8 N6).

**No adjacent trading day is substituted, and no tolerance is applied.** Either would be a separate decision. How many comparisons this refuses was not measured.

### 3.5 The empty IS-13Cf window

**The proposed treatment (NC-2).** At d = E the window (E, d] contains no instant, so no event can take effect in it. IS-13Cf is then `PASS`, with the reason `EMPTY_WINDOW`, and no absence standard is invoked (A.8 N1).
- **Why it needs a decision.** The approved IS-13Cf text is silent on an empty window, unlike IS-13Ce ("holds trivially when b = d"). This is a proposed clarification, not a reading of existing text.
- **Events effective on E itself are not in the window.** Whether the count at E reflects them is a question for the count's own evidence (IS-13Cc, IS-13Ce). The price side is covered by NC-3.
- **If NC-2 is rejected,** IS-13Cf stays `UNKNOWN` (`ABSENCE_STANDARD_NOT_MET`) at d = E as well, and NC-E is also blocked by QD-6.

### 3.6 Ex-post interpretation

**R_0, the balances at E and `S_E^v` are published after E** (a 10-K follows its fiscal year end), and by T.
- **What the result is:** the parameter that the closing price on E implies when combined with values later reported by T.
- **What it is not:** a reconstruction from the market's information on E. The market on E priced its own expectation of those values. Any difference between that expectation and the later report is attributed to the implied parameter.
- **The branch may use information public in (E, T].** That asymmetry is stated with every result.

### 3.7 What NC-E is not

**It is not operationally usable.** It needs no new interim-evidence category, but all of these remain unmet:
- the authorized records for IS-10, IS-11 and IS-12C (P-8, not authorized);
- the QD-5 extraction rules (IS-13Cd);
- the flow conditions IS-1 to IS-8 and IS-16 (no ingested input establishes them);
- an R-6 branch;
- schema (D17), implementation and activation.

Real comparisons remain blocked (accounting RFC §21.3).

**What approving it would change, relative to approved text:**
1. It requires d = E for the comparison it defines. The approved ordering permits d = E but does not require it.
2. The IS-13Cf empty-window clarification (NC-2).
3. The price refusal reason (§3.4).
4. The same-instant label (NC-3).
5. The ex-post label (§3.6).

It changes no text of IS-9, IS-10, C6, SN-C or R-6. It does revisit "pricing at E instead of d", which the share-denominator RFC considered and did not propose (line 1152).

**Approving it approves none of these:**
- the partial-year realized-flow rule;
- interim bridge sources;
- a day count or time coordinate for d > E;
- the convention for a flow dated d;
- VA-1 to VA-7;
- roll-forward;
- a general valuation-time model;
- the QD-7 event screen.

## 4. Exploratory: the d > E design (VD) — unapproved, no recommendation

Revision 1 proposed this as the contract. It is kept here, corrected, as exploratory design. Nothing in §4 is proposed for decision.

### 4.1 Calendar dates versus valuation origin

**Four operations, of which VD would perform only two:**

| Operation | What it does | Under VD |
|---|---|---|
| **Shifting the discount origin** | Measures each remaining flow's discount interval from d instead of from E | Done. F_t is discounted over (τ_t − d), and the terminal value over (τ_N − d) |
| **Changing a forecast payment date** | Moves F_t to another calendar date, such as d + t | **Never done.** A fiscal-year-end flow is not moved to one year after d, and the terminal date stays τ_N (A.1: 15.7144% if moved) |
| **Removing flows already realized** | Takes flows dated on or before d out of the forecast, and reduces the year in progress by an established X_k (§4.2) | Done, using established X_k only |
| **Revising the forecast** | Changes R_0, g, m, g_T or any flow because of new information | **Never done.** The branch's parameters are used as declared (R-6) |

```text
V_d(m) = Σ_{t : τ_t > d} F_t'/(1 + r)^Δ(d, τ_t)  +  [F_N(1 + g_T)/(r − g_T)]/(1 + r)^Δ(d, τ_N)
F_t'   = F_t − X_k  for t = k (the year in progress at d);   F_t' = F_t otherwise
EV_d   = P_d·S + NET_DEBT_d − Σ a_j,d                                       (C6 at d)
```

**Δ(d, τ) needs a time coordinate,** and none is chosen (§3.2, §4.6). A.1 to A.5 supply τ_t = t and year fractions directly.

### 4.2 Realized flow versus remaining forecast (R2-5)

**What M5 is.** M5 is the approved derived enterprise flow measure: FCFF after acquisitions and after `SBC_c`, before financing (C2). It is computed through C4's conversion. It is not necessarily a cash receipt, and not the change in cash. For example, `SBC_c` is deducted although it is not paid in cash, and interest on bridge cash is outside it (IS-10).

**The full-year-parameter convention behind subtracting X_k:**
- The branch's parameters describe each fiscal year's whole M5 flow, F_k. The implied parameter is read the same way.
- The part of F_k that falls in (τ_{k−1}, d] has already occurred. Its consequences are whatever they were: cash retained, debt repaid, distributions, or new claims. They are reflected in the state at d, meaning the bridge, the share element and the price.
- The model's year-end lump sum for year k is therefore reduced by X_k, and the remainder stays dated τ_k.
- **This does not claim that every unit of M5 sits in the cash balance at d.** It claims only that the realized part is not a remaining flow. Whether its consequences are measured coherently at d depends on the bridge and the share conditions (§4.3, §5.2).

**What the synthetic checks show, under their declared assumptions:**
- Counting all of F_k after d counts the realized part twice (A.1: 14.6364%).
- No intra-year allocation is guessed. Without an established X_k the result is `UNKNOWN`.
- No surprise for (E, d] is measured, because the branch never forecast an intra-year amount (A.3: 14.8636%).
- Using the change in cash instead of M5 differs when the cash earns a return (A.2: 15.0036%).

**The evidence boundary (R2-4).** X_k is established only by a visible, source-grounded record that meets all of these:
- its period is **exactly** (τ_{k−1}, d], with both the start and the end established;
- its measure is M5, or a reported flow with C4's conversion to M5 established for that period, including IS-1 to IS-8;
- its value is the only one among the qualifying records.

Otherwise X_k is `UNKNOWN` (`REALIZED_FLOW_NOT_ESTABLISHED`). That covers a wrong start, a wrong end, another measure, an unestablished conversion, missing provenance, a record public after T, conflicting values, and a source stating conflicting periods (A.7). At d = E, or at d exactly on a fiscal year end under §4.4's convention, X_k is 0 by the dates alone.

**R-6 is not worked around.** No varying path is fitted or transformed. **The approximation that remains:** the remainder of year k is placed at τ_k, as the year-end convention already does at E.

### 4.3 The bridge at d (balances only)

| Balance | Measured at | Provenance |
|---|---|---|
| **Debt** at carrying value, under the N2 representation | d | Source-grounded and public by T (IS-15) |
| **Cash and equivalents** | d | The same |
| **Cash eligibility** (accounting RFC §7.2) | d | An authorized, source-grounded record of issuer disclosures at d |
| **C6 adjustment lines** | d | Each separately evidenced |
| **The IS-5 and IS-11 claims conditions** | d | An authorized, source-grounded record |

**X_k is a duration flow, not a bridge balance (§4.2).**

**Direct and reconstructed balances:**
- **Directly established** means a disclosed balance whose measurement date is d. No transaction ledger is needed, but every balance must be measured at d.
- **Reconstructed** means a balance rolled forward from an earlier B. It depends on the completeness of the flows in (B, d], and it is not authorized (A.4, B3).
- **Publication does not make a balance current** (A.4, B2).
- **No tolerance is proposed.**

### 4.4 A flow dated exactly d

**The two conventions:**
- **`REALIZED`:** the flow is in the bridge and leaves the forecast.
- **`REMAINING`:** the flow is still to come.

**Each is coherent only if the bridge is measured on the same side of that flow** (A.5: both 15.0000%; a mismatch gives 14.0000% or 16.1000%). Whether the price and the bridge measure the same instant is the same question as §3.3, and it is open for d > E.

### 4.5 Conditions, if VD were ever proposed

| Condition | `PASS` | `UNKNOWN` |
|---|---|---|
| **VD-1** Dates | E ≤ d ≤ T and d < τ_N; τ_1..τ_N declared; a time coordinate approved | A date or the coordinate is not established |
| **VD-2** Bridge at d | Every balance in §4.3 directly established at d, visible at T, with one value each | Measured at another date, reconstructed, invisible, missing or conflicting |
| **VD-3** Realized flow | X_k established for exactly (τ_{k−1}, d] by §4.2's boundary, or 0 by the dates | Otherwise |
| **VD-4** Operating perimeter | Every business combination closed or pending in (E, d] is in the branch's path (IS-7) | Not established. This needs event evidence, and no event rule is added here |

### 4.6 Questions to resolve before any recommendation for d > E

1. **The time coordinate.** Ordinal, elapsed calendar fraction or fiscal-period coordinate, and the day count if any (§3.2).
2. **The realized-flow rule.** Whether the full-year-parameter convention is acceptable, and what interim evidence would establish X_k on the M5 basis for exactly (τ_{k−1}, d] (§4.2).
3. **The bridge at d.** Its sources: whether N2's validation applies to an interim balance, eligibility at d, and IS-5 and IS-11 at d (§4.3, VA-1 to VA-6).
4. **The instant at d.** Whether the price and the balances describe the same state, and the convention for a flow dated d (§4.4).
5. **The share element.** The count stays at E while the bridge moves to d. Is IS-13Cf's dependency on QD-6 acceptable (§5.2)?
6. **The operating perimeter.** How business combinations in (E, d] are established without the paused QD-7 event screen (VD-4).
7. **VD against ER.** Whether either is pursued at all, given their evidence needs (§7).
8. **Roll-forward.** Whether reconstructed balances are ever considered. That would be a separate proposal.

## 5. Compatibility with existing approvals

### 5.1 Changes the exploratory VD would require (not needed by NC-E)

**Proposals only; none is made here. NC-E needs none of them** (§3.7).

| # | Approved text | Where | Change VD would require |
|---|---|---|---|
| VA-1 | IS-9: "`NET_DEBT` is SOLVED under the N2 contract at the snapshot date" | Accounting RFC line 169 | For comparisons: "at the valuation date d, from observations measured at d". Whether N2's validation applies to an interim balance is not established. Today `NET_DEBT` is resolved "AT the anchor" (`reverse_dcf.py:158-160`) |
| VA-2 | IS-10 and §7.2 item 4: "Issuer disclosures at the snapshot date" | Accounting RFC lines 170, 415 | "Issuer disclosures at d" |
| VA-3 | C6: "Equity value = EV − `NET_DEBT` ± separately evidenced adjustment lines" | Accounting RFC line 229 | State the measurement time: every term at d |
| VA-4 | SN-C step 3: "`NET_DEBT` is resolved at E (IS-9)" | Share-denominator RFC line 223 | "`NET_DEBT` is resolved at d". E's selection and validation are unchanged |
| VA-5 | R-6: the same "R_0 and horizon N"; terminal "discounted to t = 0" | Accounting RFC lines 1535, 1546 | Discount origin d with fixed declared dates and an approved time coordinate. Realized flows are removed by §4.2. The branch's parameters are unchanged |
| VA-6 | IS-11 ("at the snapshot date") and IS-5 (no measurement date) | Accounting RFC lines 171, 161 | At d |
| VA-7 | Accounting RFC §3: "All flows … fall at year end" | Line 123 | Unchanged. Calendar dates and a time coordinate would be added |

### 5.2 Unchanged, with the consequence noted

| Approved rule | Under NC-E | Under the exploratory VD |
|---|---|---|
| **The share element:** IS-12C, IS-13C, `S_E^v` and QD-10's limits | Unchanged. IS-13Cf is handled by NC-2 | Unchanged. The count stays at E, so IS-13Cf still needs QD-6. That is a dependency, not a conflict |
| **IS-13Ce** | Trivially passes when b = E | Unchanged |
| **IS-15 and the point-in-time modes** | Unchanged | Unchanged |
| **Standalone valuation, U6, P2's per-share return, TTM** | Out of scope | Out of scope |

### 5.3 Conflicts and ambiguities surfaced, not resolved

1. **IS-13Cf with an empty window.** NC-2 proposes a treatment. The approved text is silent.
2. **The price convention.** "Pricing at E" was considered and not proposed in the share-denominator RFC (line 1152). NC-E revisits it, so it needs an explicit decision.
3. **Non-trading dates.** NC-E refuses them (§3.4).
4. **N2 at an interim d.** VA-1; open for VD.
5. **The time coordinate and day count.** Open for VD (§3.2).
6. **Same date and same instant.** Labelled for NC-E (NC-3); open for VD.

## 6. Knowledge time

- **T and d are different dates,** and T ≥ d. The price reflects what the market knew at d. The comparison uses inputs public by T.
- **When T > d, the comparison uses information public after d.** It is an ex-post measurement, not a reconstruction from the market's information at d (§3.6 for d = E).
- **The branch may use information public in (d, T].** That asymmetry is stated with every result.

## 7. Alternatives (exploratory for d > E)

| | **VD: valuation at d** | **ER: valuation at E, reconciled to the price at d** | **SD: the snapshot diagnostic, unchanged** |
|---|---|---|---|
| **Mechanics** | Remaining flows at their declared dates, discounted to d. The bridge at d. Realized flows removed by established X_k | V_d from the bridge at d is moved back to E at r, and the present value at E of the flows realized in (E, d] is added | `P_d·S + NET_DEBT_E − Σ a_j,E`, valued on the E-origin path |
| **Evidence needed** | The bridge at d; X_k; dates and a time coordinate; the perimeter | Everything VD needs, plus the dates of the realized flows within (E, d] and a rate for moving value (A.3: 14.8805% or 14.8747% depending on the date) | Nothing beyond the approved inputs |
| **Rate assumptions** | None for balances | r on operating value. A rate per balance if balances are moved instead (A.2: M1 residual −0.9197 or −0.5439) | None stated |
| **What it could claim** | Coherence under its declared conventions, for the classes the bridge covers | The same, under more conventions | **No established temporal coherence** (A.1: 15.7507% against 15.0000%) |
| **Usable with authorized evidence?** | No | No | Computable only as a labelled diagnostic, not as a basis-consistent comparison |

**Recommendation (Revision 2):**
- **NC-E (§3) is proposed for decision now, on its own.** It is the smallest contract the analysis supports: no (E, d] window, no realized flow, no rate, no day count, and no QD-7 events. It is not operationally usable (§3.7).
- **No recommendation is made for d > E.** In the synthetic setting VD needs less than ER, but that is not enough to recommend either until §4.6 is resolved. Neither can be operationalized with currently authorized evidence.
- **SD stays a labelled diagnostic only,** with no claim of established temporal coherence.
- **QD-7's event screen stays pending.** At d = E it has nothing to screen.

**Nothing new is invented.** No tolerance, age limit, cash-accumulation rate or completeness assumption is proposed.

## 8. Synthetic checks (Appendix A)

**Revision 1 checks, preserved.** The declared setting is E = 0, τ_t = t, N = 5, R_0 = 1,000, g = g_T = 0, r = 10%, and debt 700 and cash 200 at E. The synthetic truth has year 1's 150 arriving as 40 at 0.25 and 110 at 1. The market is assumed to price the true remaining flows.

| Check | What it distinguishes | Result |
|---|---|---|
| **A.0** d = E | VD reduces to the engine formula **under the supplied τ_t = t** (qualified by A.6) | 1,500.0000 = 1,500.0000 |
| **A.1** d = 0.50 | Fixed against moved dates; deducting the realized flow against counting it twice; the snapshot diagnostic | 15.0000%; 15.7144%; 14.6364%; 15.7507% |
| **A.2** Cash earning 0%, 4% or 10% | No accumulation rate at d; X_k against the change in cash | 15.0000% at every rate; 15.0036%; M1 residual −0.9197, −0.5439, 0.0000 |
| **A.3** Realized 25 instead of 40 | The full-year parameter; ER needs the date | 14.8636%; ER 14.8805% or 14.8747% |
| **A.4** Bridge at d | Direct, older, reconstructed, late-public, missing, conflicting. **Its `REALIZED_M5` row is superseded by A.7** | Only the fully direct case passes |
| **A.5** d on a payment date | The before/after convention | 15.0000% and 15.0000%; mismatches 14.0000% and 16.1000% |

**Revision 2 checks:**

| Check | What it distinguishes | Result |
|---|---|---|
| **A.6** Irregular calendar | Ordinal, ACT/365F, ACT/365.25 (illustrations) and fiscal-period coordinates | Year lengths 364/371/364/364/364 days. Ordinal and fiscal-period coordinates: 15.0000%. ACT/365F: 15.0086%. ACT/365.25: 15.0045%. E is a Saturday |
| **A.7** X_k evidence | Period, measure, conversion, provenance, availability, conflicts | X1 and X11 `PASS`. X2 (the owner's start-0.25 record) and X3 to X10 `UNKNOWN`. Revision 1's `bridge_at_d` gives `PASS` on X2 |
| **A.8** NC-E conditions | Empty window; price admissibility; d > E | N1: NC-E's own conditions pass, and every other condition is still required. N2 to N6 `NOT_COMPARABLE` |

## 9. Owner decisions requested

### 9.1 The narrow contract, decidable on its own

| # | Decision | Recommendation |
|---|---|---|
| **NC-1** | Approve NC-E (§3.1) for comparisons only: d = E, the engine's ordinal exponents and terminal, the approved bridge and share conditions at E, the `NO_ADMISSIBLE_PRICE_AT_E` refusal (§3.4) and the ex-post interpretation (§3.6). This revisits "pricing at E" (§5.3) | Approve as a bounded design. It is not operationally usable (§3.7) |
| **NC-2** | IS-13Cf at d = E: `PASS` with `EMPTY_WINDOW`, with no absence standard (§3.5) | Approve. If rejected, NC-E also waits on QD-6 |
| **NC-3** | The same-instant question at E: a labelled assumption (§3.3), or an evidence requirement | The labelled assumption |
| **NC-4** | Refuse d > E comparisons explicitly (`VALUATION_TIME_UNRESOLVED`) until a separate valuation-time decision | Approve. It can be decided apart from NC-1 |

**Approving NC-1 to NC-4 approves nothing in §9.2.**

### 9.2 Deferred, with no approval requested

- **D-1:** the time coordinate and day count for d > E (§3.2).
- **D-2:** the realized-flow rule and its interim evidence (§4.2).
- **D-3:** interim bridge sources, and VA-1 to VA-7 (§4.3, §5.1).
- **D-4:** the instant and the before/after convention at d > E (§4.4).
- **D-5:** whether a general valuation-time model (VD or ER) is pursued (§4.6, §7).
- **D-6:** the QD-7 event screen (FD-0 to FD-4), which stays pending.
- **Separate, later, each needing its own authorization:** evidence acquisition or P-8 records, roll-forward, schema, implementation, activation, and incorporation into authority documents.

### 9.3 Revision 1 decision table (superseded by §9.1 and §9.2; preserved as history)

| # | Decision | Recommendation |
|---|---|---|
| **VQ-1** | Adopt VD (§3) as the comparison's valuation-time contract, in place of ER or SD | Adopt as design |
| **VQ-2** | Operational scope: require d = E until evidence for d > E is separately authorized, and refuse d > E as `NOT_COMPARABLE` | Approve. This revisits the "pricing at E" option the share-denominator RFC did not propose (§4.3) |
| **VQ-3** | The realized-cash rule (§3.2) and the `REALIZED` convention on d (§3.4) | Approve as design |
| **VQ-4** | Confirm or reject that IS-13Cf passes trivially with an empty window at d = E (§4.3) | Your interpretation; no recommendation |
| **VQ-5** | The authority changes VA-1 to VA-6, for comparisons only | Approve in substance. Incorporating them into the authority documents is separate work |
| **VQ-6** | A day-count convention for (τ_t − d), and the treatment of non-trading dates at E | Open, with no recommended value. Without one, d > E cannot be evaluated, and a non-trading E is refused |
| **VQ-7** | The QD-7 brief's event screen | Keep it pending. At d = E it is vacuous. For d > E, its role reduces to the operating perimeter (VD-4) |

*The section numbers inside this table refer to Revision 1's layout.*

## Appendix A: Script and output

**Run from the repository root:** `python3 -I <script>`. Standard library only, synthetic data only. Illustrative checks of declared assumptions: not production code, not a schema and not a valuation model.

**Revision 1 (A.0 to A.5) is preserved unchanged,** and its output is the first part of the output below, byte for byte.
- **A.0 is qualified by A.6.**
- **A.4's `REALIZED_M5` row is superseded by A.7.**

**Revision 2 appends A.6 to A.8.**

```python
# Comparison valuation-time RFC, Appendix A. Synthetic only: no issuer data, prices or research results.
# Every identity asserted here holds by construction under the declared assumptions; none validates them.
import math

# Declared setting. Calendar time in years, E = 0. Fiscal year t ends at tau_t = t and its flow falls there
# (accounting RFC §3). N = 5, so the terminal date is tau_N = 5. g = g_T = 0; r = 10%; R0 = 1,000; S = 100.
R0, N, r, gT, S = 1000.0, 5, 0.10, 0.0, 100.0
TAU = {t: float(t) for t in range(1, N + 1)}
D_E, C_E = 700.0, 200.0

def remaining_value(d, m, X=0.0, on_d="REALIZED", shift_dates=False):
    """Value at d of the branch's remaining flows. Each flow keeps its declared date tau_t and is discounted over
    (tau_t - d). on_d = "REALIZED": a flow dated exactly d is realized (in the bridge at the close of d); "REMAINING":
    it is still to come (the bridge is measured before it). X is the established realized M5 cash of the fiscal
    year in progress at d, deducted from that year's flow. shift_dates=True is the mechanic this RFC rejects:
    moving every payment date to d + t."""
    v, first = 0.0, True
    for t in range(1, N + 1):
        due = d + t if shift_dates else TAU[t]
        if due < d or (due == d and on_d == "REALIZED"):
            continue                                       # realized: its cash is in the bridge at d
        f = R0 * (1 + 0.0) ** t * m
        if first:
            f, first = f - X, False                        # remaining part of the year in progress
        v += f / (1 + r) ** (due - d)
    t_N = d + N if shift_dates else TAU[N]
    tv = R0 * m * (1 + gT) / (r - gT)
    return v + tv / (1 + r) ** (t_N - d)                   # terminal value dated at tau_N, discounted over (tau_N - d)

def implied_margin(ev, d, X=0.0, **kw):
    """remaining_value is linear in m: value = m * A - X-term. Solve value = ev."""
    A = remaining_value(d, 1.0, 0.0, **kw)
    x_term = remaining_value(d, 0.0, X, **kw) - remaining_value(d, 0.0, 0.0, **kw)
    return (ev - x_term) / A

def engine_ev(m):                                          # accounting RFC §1.1: origin E, exponents t, TV over N years
    return sum(R0 * m / (1 + r) ** t for t in range(1, N + 1)) + (R0 * m * (1 + gT) / (r - gT)) / (1 + r) ** N

def truth_value(flows, d, on_d="REALIZED"):
    """Synthetic market: the price at d reflects the true remaining operating flows (an assumption, not a fact)."""
    keep = (lambda t: t > d) if on_d == "REALIZED" else (lambda t: t >= d)
    return sum(cf / (1 + r) ** (t - d) for t, cf in flows if keep(t)) + 1500.0 / (1 + r) ** (TAU[N] - d)

truth = [(0.25, 40.0), (1.0, 110.0)] + [(float(t), 150.0) for t in range(2, N + 1)]

print("A.0 d = E: the d-origin mechanics reduce to the engine formula")
for m in (0.10, 0.15):
    assert math.isclose(remaining_value(0.0, m), engine_ev(m))
print(f"  remaining_value(d = E) = engine EV at m = 15%: {remaining_value(0.0, 0.15):.4f} = {engine_ev(0.15):.4f}")

print("\nA.1 d = 0.50, between the fixed payment dates E = 0 and tau_1 = 1; 40 realized at 0.25, held at zero interest")
d = 0.5
C_d = C_E + 40.0
ev_d = truth_value(truth, d)                               # = P_d*S + ND_d, with the bridge at d established
eq_d = ev_d - (D_E - C_d)
assert math.isclose(eq_d / S * S + (D_E - C_d), ev_d)
m_vd = implied_margin(ev_d, d, X=40.0)
print(f"  EV at d from the bridge at d: {ev_d:.4f} (equity {eq_d:.4f}, ND_d {D_E - C_d:.0f})")
print(f"  intervals from d: tau_1 {TAU[1] - d:.2f}, tau_N and terminal {TAU[N] - d:.2f} years (not N = {N})")
print(f"  d-origin, fixed dates, realized 40 deducted:      m* {m_vd:.4%}")
m_shift = implied_margin(ev_d, d, X=40.0, shift_dates=True)
m_twice = implied_margin(ev_d, d, X=0.0)
m_snap = (eq_d + (D_E - C_E)) / engine_ev(1.0)             # snapshot diagnostic: ND_E, origin E, price at d
print(f"  payment dates moved to d + t (rejected):          m* {m_shift:.4%}")
print(f"  realized 40 not deducted (counted twice):         m* {m_twice:.4%}")
print(f"  snapshot diagnostic (ND_E, origin E, price at d): m* {m_snap:.4%}")
assert math.isclose(m_vd, 0.15)
# neither omitted nor counted twice: the 40 is in the bridge once; the forecast keeps 150 - 40 = 110 at tau_1
assert math.isclose(remaining_value(d, 0.15, 40.0), ev_d) and math.isclose((C_d - C_E) + (150.0 - 40.0), 150.0)
print("  exact recovery holds because the synthetic truth places all of year 1's unrealized cash at tau_1;")
print("  with real intra-year timing, the year-end convention is an approximation at d, as it already is at E")

print("\nA.2 The same, with the realized cash earning a declared 4% from receipt to d (not the enterprise rate r)")
V_E_true = sum(cf / (1 + r) ** t for t, cf in truth) + 1500.0 / (1 + r) ** TAU[N]
for rho in (0.0, 0.04, r):
    C_d = C_E + 40.0 * (1 + rho) ** (d - 0.25)
    eq = truth_value(truth, d) - (D_E - C_d)                           # market equity at d
    ev = eq + (D_E - C_d)                                              # P_d*S + ND_d: the bridge at d
    m = implied_margin(ev, d, X=40.0)
    m_wrong = implied_margin(ev, d, X=C_d - C_E)                       # deducting the change in cash instead of M5
    m1 = (eq + (D_E - C_E)) / (1 + r) ** d - V_E_true                  # E-origin M1: snapshot EV moved to E at r
    print(f"  rho {rho:.0%}: C_d {C_d:.4f}; d-origin m* {m:.4%}; deducting the change in cash ({C_d - C_E:.4f}): m* {m_wrong:.4%}; "
          f"E-origin M1 residual {m1:+.4f}")
    assert math.isclose(m, 0.15)                                       # no accumulation rate is needed at d
print("  The interest on cash is the bridge's (I_r is outside FCFF, IS-10); X is the realized M5 flow, not the change in cash.")

print("\nA.3 Realized cash differs from the forecast: 25 at 0.25 instead of 40; the rest of year 1 unchanged (110 at tau_1)")
truth_s = [(0.25, 25.0), (1.0, 110.0)] + [(float(t), 150.0) for t in range(2, N + 1)]
ev_s = truth_value(truth_s, d)
m_s = implied_margin(ev_s, d, X=25.0)
assert math.isclose(remaining_value(d, m_s, 25.0), ev_s)
print(f"  d-origin with X = 25: m* {m_s:.4%} (the full-year parameter absorbs the realized amount; the branch has no")
print(f"  intra-year allocation, so no surprise for (E, d] is measured). Remaining forecast at m*: year 1 {R0 * m_s - 25:.4f} at tau_1")
assert math.isclose(remaining_value(d, 0.15, 25.0), ev_s + 15.0 / (1 + r) ** (TAU[1] - d))   # 15 more than truth if m stays 15%
for when in (0.25, 0.5):                                   # E-origin reconciliation needs the realized cash's date
    v_E = truth_value(truth_s, d) / (1 + r) ** d + 25.0 / (1 + r) ** when
    print(f"  E-origin reconciliation, 25 dated {when}: value at E {v_E:.4f}; m* on the E-origin path {v_E / engine_ev(1.0):.4%}")

print("\nA.4 Bridge at d: direct, older, reconstructed, late-public, missing (T = 0.75; d = 0.50)")
def bridge_at_d(d, T, records, required=("DEBT", "CASH", "CASH_ELIGIBILITY", "C6_LINES", "REALIZED_M5")):
    out = []
    for comp in required:
        vis = [x for x in records if x["component"] == comp and x["public_at"] <= T]
        at_d = [x for x in vis if x["measured_at"] == d and x["basis"] == "DIRECT"]
        if at_d:
            vals = {x["value"] for x in at_d}
            out.append(("PASS", f"{comp}: directly established at d") if len(vals) == 1 else
                       ("UNKNOWN", f"{comp}: conflicting values at d {sorted(vals, key=str)}"))
        elif any(x["measured_at"] == d and x["basis"] == "RECONSTRUCTED" for x in vis):
            out.append(("UNKNOWN", f"{comp}: reconstructed to d by roll-forward (not authorized; a separate proposal)"))
        elif vis:
            x = max(vis, key=lambda x: x["measured_at"])
            out.append(("UNKNOWN", f"{comp}: latest visible measured at {x['measured_at']} (public {x['public_at']}), "
                                   "not a balance at d however recently published"))
        else:
            out.append(("UNKNOWN", f"{comp}: not established at d"))
    st = {s for s, _ in out}
    return ("FAIL" if "FAIL" in st else "UNKNOWN" if "UNKNOWN" in st else "PASS"), out
def b(comp, value, measured_at=0.5, public_at=0.6, basis="DIRECT"):
    return {"component": comp, "value": value, "measured_at": measured_at, "public_at": public_at, "basis": basis}
full = [b("DEBT", 700), b("CASH", 240), b("CASH_ELIGIBILITY", "ALL_ELIGIBLE"), b("C6_LINES", "NONE"), b("REALIZED_M5", 40)]
bcases = [
    ("B1 every component directly established at d", full, "PASS"),
    ("B2 cash from a balance sheet at 0.25, published at 0.70", full[:1] + [b("CASH", 240, 0.25, 0.70)] + full[2:], "UNKNOWN"),
    ("B3 cash at d reconstructed from 0.25 by roll-forward", full[:1] + [b("CASH", 240, basis="RECONSTRUCTED")] + full[2:], "UNKNOWN"),
    ("B4 the balance sheet at d public only after T", [x if x["component"] != "CASH" else b("CASH", 240, public_at=0.9) for x in full], "UNKNOWN"),
    ("B5 realized M5 for (E, d] not established", full[:4], "UNKNOWN"),
    ("B6 two direct debt values at d", full + [b("DEBT", 720)], "UNKNOWN"),
]
for name, recs, expected in bcases:
    got = bridge_at_d(0.5, 0.75, recs)
    assert got[0] == expected, (name, got)
    print(f"  {name:56s} {got[0]}")
    for s_, m_ in got[1]:
        if s_ != "PASS":
            print(f"      {s_:8s} {m_}")

print("\nA.5 d exactly on the payment date tau_1 = 1 (40 at 0.25 and 110 at 1.0 received; cash at zero interest)")
d = 1.0
eq_close = truth_value(truth, d) - (D_E - (C_E + 150.0))   # the price at the close of d: the 110 has been received
print(f"  market equity at the close of d {eq_close:.4f} (stated convention: price and balances at the close of d)")
for label, on_d, bridge_cash, X, ok in (
        ("REALIZED on d; bridge at the close of d (after the 110)", "REALIZED", C_E + 150.0, 0.0, True),
        ("REMAINING on d; bridge before the 110 (40 realized)", "REMAINING", C_E + 40.0, 40.0, True),
        ("mismatch: REMAINING on d, bridge after the 110 (counted twice)", "REMAINING", C_E + 150.0, 40.0, False),
        ("mismatch: REALIZED on d, bridge before the 110 (omitted)", "REALIZED", C_E + 40.0, 0.0, False)):
    m = implied_margin(eq_close + (D_E - bridge_cash), d, X=X, on_d=on_d)
    print(f"  {label:64s} m* {m:.4%}")
    assert math.isclose(m, 0.15) == ok
print(f"  terminal interval from d = tau_1: {TAU[N] - 1.0:.0f} years")
print("all assertions hold")

# ---------------------------------------------------------------------------------------------------------------
# Revision 2 checks. A.0-A.5 above are preserved unchanged as Revision 1 history. A.0's exact equivalence holds
# under the supplied convention tau_t = t; A.6 shows what changes on an irregular calendar. A.4's REALIZED_M5 row
# treated a duration flow as an instant balance; A.7 replaces it with a period check. Synthetic and illustrative
# only: not production code, not a schema, and no time coordinate or day count is chosen here.
from datetime import date

print("\nA.6 (Revision 2) Time coordinates on an irregular fiscal calendar (synthetic 52/53-week year ends)")
ends = [date(2025, 1, 25), date(2026, 1, 24), date(2027, 1, 30), date(2028, 1, 29), date(2029, 1, 27), date(2030, 1, 26)]
assert all(x.weekday() == 5 for x in ends)                          # every year end is a Saturday
E_cal = ends[0]
lengths = [(b - a).days for a, b in zip(ends, ends[1:])]
coords = {
    "ORDINAL t (engine)": [float(t) for t in range(1, N + 1)],
    "ACT/365F (illustration)": [(ends[t] - E_cal).days / 365.0 for t in range(1, N + 1)],
    "ACT/365.25 (illustration)": [(ends[t] - E_cal).days / 365.25 for t in range(1, N + 1)],
    "FISCAL-PERIOD (year ends at t)": [float(t) for t in range(1, N + 1)],
}
def ev_coord(m, x):
    return sum(R0 * m / (1 + r) ** e for e in x) + (R0 * m * (1 + gT) / (r - gT)) / (1 + r) ** x[-1]
print(f"  fiscal-year lengths in days: {lengths}; E = {E_cal.isoformat()} is a {E_cal.strftime('%A')}")
for name, x in coords.items():
    print(f"  {name:32s} exponents {', '.join(f'{e:.4f}' for e in x)}; EV at m = 15% {ev_coord(0.15, x):.4f}; "
          f"m* for EV 1,500 {1500.0 / ev_coord(1.0, x):.4%}")
assert math.isclose(ev_coord(0.15, coords["ORDINAL t (engine)"]), engine_ev(0.15))
assert not math.isclose(ev_coord(0.15, coords["ACT/365F (illustration)"]), engine_ev(0.15))
assert math.isclose(coords["ACT/365F (illustration)"][0], 364 / 365)
mid = date(2025, 7, 26)
print(f"  an intra-year date {mid.isoformat()}: ACT/365F {(mid - E_cal).days / 365:.4f}; fiscal-period "
      f"{(mid - E_cal).days / lengths[0]:.4f} ({(mid - E_cal).days} of {lengths[0]} days)")
print("  At d = E the ordinal and fiscal-period coordinates agree at year ends; elapsed calendar fractions do not.")
print("  E falls on a Saturday here, so no exchange closing price exists on E (A.8, N2).")

print("\nA.7 (Revision 2) Realized flow X_k is a duration flow, checked by period, measure, conversion and provenance")
def realized_flow_check(start, d, T, records):
    """Illustrative: an established X_k needs a visible, source-grounded record of the M5 flow for exactly
    (start, d], with C4's conversion established for that period. An end date alone is not enough."""
    out, ok, by_src = [], [], {}
    for x in records:
        if x["public_at"] <= T:                                    # RESEARCH_AS_OF(T): later records are invisible
            by_src.setdefault(x.get("source"), []).append(x)
    for src, xs in sorted(by_src.items(), key=lambda kv: str(kv[0])):
        if src is None:
            out.append(("UNKNOWN", "record without provenance: not admissible"))
            continue
        periods = {(x["start"], x["end"]) for x in xs}
        if len(periods) > 1:
            out.append(("UNKNOWN", f"{src}: conflicting periods {sorted(periods)}"))
            continue
        for x in xs:
            bad = []
            if x["start"] != start:
                bad.append(f"starts {x['start']}, not tau_(k-1) = {start}")
            if x["end"] != d:
                bad.append(f"ends {x['end']}, not d = {d}")
            if x["measure"] != "M5":
                bad.append(f"measure {x['measure']}, not M5")
            elif x.get("conversion") != "C4_ESTABLISHED":
                bad.append("C4 conversion to M5 not established for the period")
            if bad:
                out.append(("NOTE", f"{src}: not usable: " + "; ".join(bad)))
            else:
                ok.append(x)
    vals = sorted({x["value"] for x in ok})
    if len(vals) > 1:
        return "UNKNOWN", out + [("UNKNOWN", f"conflicting values for ({start}, {d}]: {vals}")]
    if vals:
        return "PASS", out + [("PASS", f"X_k = {vals[0]} for ({start}, {d}]")]
    return "UNKNOWN", out + [("UNKNOWN", f"REALIZED_FLOW_NOT_ESTABLISHED for ({start}, {d}]")]
def flow(src, value=40, start=0.0, end=0.5, measure="M5", conversion="C4_ESTABLISHED", public_at=0.6):
    return {"source": src, "value": value, "start": start, "end": end, "measure": measure,
            "conversion": conversion, "public_at": public_at}
xcases = [
    ("X1 exactly (0, 0.5], M5, conversion established", [flow("q1")], "PASS"),
    ("X2 starts 0.25 (the owner's reproduction)", [flow("q1", start=0.25)], "UNKNOWN"),
    ("X3 ends 0.45", [flow("q1", end=0.45)], "UNKNOWN"),
    ("X4 measure: reported operating cash flow", [flow("q1", measure="OCF")], "UNKNOWN"),
    ("X5 measure: change in cash", [flow("q1", measure="CHANGE_IN_CASH")], "UNKNOWN"),
    ("X6 M5 stated, C4 conversion not established", [flow("q1", conversion=None)], "UNKNOWN"),
    ("X7 the only record public after T", [flow("q1", public_at=0.9)], "UNKNOWN"),
    ("X8 two sources, values 40 and 38", [flow("q1"), flow("q2", value=38)], "UNKNOWN"),
    ("X9 one source stating two periods", [flow("q1"), flow("q1", start=0.25)], "UNKNOWN"),
    ("X10 no provenance", [flow(None)], "UNKNOWN"),
    ("X11 exact record, plus a wrong-start record from another source", [flow("q1"), flow("q2", start=0.25)], "PASS"),
]
for name, recs, expected in xcases:
    got = realized_flow_check(0.0, 0.5, 0.75, recs)
    assert got[0] == expected, (name, got)
    print(f"  {name:66s} {got[0]}")
    for s_, m_ in got[1]:
        if s_ != "PASS":
            print(f"      {s_:8s} {m_}")
balances = ("DEBT", "CASH", "CASH_ELIGIBILITY", "C6_LINES")
r1 = bridge_at_d(0.5, 0.75, full[:4] + [dict(b("REALIZED_M5", 40), start=0.25)])
print(f"  Revision 1 bridge_at_d on the X2 record treated as an instant balance: {r1[0]} (the defect; period ignored)")
assert r1[0] == "PASS"
for name, recs in (("balances direct at d + X1", [flow("q1")]), ("balances direct at d + X2", [flow("q1", start=0.25)])):
    bal = bridge_at_d(0.5, 0.75, full[:4], required=balances)[0]
    xk = realized_flow_check(0.0, 0.5, 0.75, recs)[0]
    print(f"  Revision 2, {name}: balances {bal}, X_k {xk}, together {'PASS' if bal == xk == 'PASS' else 'UNKNOWN'}")

print("\nA.8 (Revision 2) The narrow contract's own conditions at d = E (illustrative; every other condition is separate)")
def narrow_contract(E, d, T, prices):
    if d != E:
        return "NOT_COMPARABLE", [("UNKNOWN", "VALUATION_TIME_UNRESOLVED: d > E is outside the narrow contract (NC-4, if approved)")]
    out = [("NOTE", "SAME_INSTANT_ASSUMED: closing price at E and balances as of E; a date label does not prove it")]
    vis = [p for p in prices if p["public_at"] <= T and p["date"] == E]
    admissible = [p for p in vis if p["basis"] == "UNADJUSTED"]
    if not admissible:
        why = "only a non-admissible basis at E" if vis else "no closing price on E visible at T"
        return "NOT_COMPARABLE", out + [("UNKNOWN", f"NO_ADMISSIBLE_PRICE_AT_E: {why}; no adjacent-day substitution")]
    if len({p["close"] for p in admissible}) > 1:
        return "NOT_COMPARABLE", out + [("UNKNOWN", "conflicting unadjusted closing prices at E")]
    return "NC_PASS", out + [("PASS", "IS-13Cf: EMPTY_WINDOW (E, d] with d = E (proposed, NC-2)"),
                                        ("PASS", f"price at E {admissible[0]['close']} (unadjusted)"),
                                        ("NOTE", "IS-1..IS-16, IS-12C/IS-13C, R-1 and R-6 still required, unchanged")]
E1, T1 = date(2025, 12, 31), date(2026, 4, 15)
px = lambda dt, close=10.0, basis="UNADJUSTED", pub=None: {"date": dt, "close": close, "basis": basis, "public_at": pub or dt}
ncases = [
    ("N1 E a trading day, unadjusted close at E", E1, E1, [px(E1)], "NC_PASS"),
    ("N2 E a Saturday (A.6): no closing price on E", E_cal, E_cal, [px(date(2025, 1, 24)), px(date(2025, 1, 27))], "NOT_COMPARABLE"),
    ("N3 only a split-adjusted price at E", E1, E1, [px(E1, basis="SPLIT_ADJUSTED")], "NOT_COMPARABLE"),
    ("N4 d after E", E1, date(2026, 2, 15), [px(date(2026, 2, 15))], "NOT_COMPARABLE"),
    ("N5 the price record public only after T", E1, E1, [px(E1, pub=date(2026, 5, 1))], "NOT_COMPARABLE"),
    ("N6 two different unadjusted closes at E", E1, E1, [px(E1), px(E1, close=10.5)], "NOT_COMPARABLE"),
]
for name, E_, d_, prices, expected in ncases:
    got = narrow_contract(E_, d_, T1, prices)
    assert got[0] == expected, (name, got)
    print(f"  {name:50s} {got[0]}")
    for s_, m_ in got[1]:
        print(f"      {s_:8s} {m_}")
print("all Revision 2 assertions hold")
```

### Output

```text
A.0 d = E: the d-origin mechanics reduce to the engine formula
  remaining_value(d = E) = engine EV at m = 15%: 1500.0000 = 1500.0000

A.1 d = 0.50, between the fixed payment dates E = 0 and tau_1 = 1; 40 realized at 0.25, held at zero interest
  EV at d from the bridge at d: 1535.0748 (equity 1075.0748, ND_d 460)
  intervals from d: tau_1 0.50, tau_N and terminal 4.50 years (not N = 5)
  d-origin, fixed dates, realized 40 deducted:      m* 15.0000%
  payment dates moved to d + t (rejected):          m* 15.7144%
  realized 40 not deducted (counted twice):         m* 14.6364%
  snapshot diagnostic (ND_E, origin E, price at d): m* 15.7507%
  exact recovery holds because the synthetic truth places all of year 1's unrealized cash at tau_1;
  with real intra-year timing, the year-end convention is an approximation at d, as it already is at E

A.2 The same, with the realized cash earning a declared 4% from receipt to d (not the enterprise rate r)
  rho 0%: C_d 240.0000; d-origin m* 15.0000%; deducting the change in cash (40.0000): m* 15.0000%; E-origin M1 residual -0.9197
  rho 4%: C_d 240.3941; d-origin m* 15.0000%; deducting the change in cash (40.3941): m* 15.0036%; E-origin M1 residual -0.5439
  rho 10%: C_d 240.9645; d-origin m* 15.0000%; deducting the change in cash (40.9645): m* 15.0088%; E-origin M1 residual -0.0000
  The interest on cash is the bridge's (I_r is outside FCFF, IS-10); X is the realized M5 flow, not the change in cash.

A.3 Realized cash differs from the forecast: 25 at 0.25 instead of 40; the rest of year 1 unchanged (110 at tau_1)
  d-origin with X = 25: m* 14.8636% (the full-year parameter absorbs the realized amount; the branch has no
  intra-year allocation, so no surprise for (E, d] is measured). Remaining forecast at m*: year 1 123.6364 at tau_1
  E-origin reconciliation, 25 dated 0.25: value at E 1488.0477; m* on the E-origin path 14.8805%
  E-origin reconciliation, 25 dated 0.5: value at E 1487.4729; m* on the E-origin path 14.8747%

A.4 Bridge at d: direct, older, reconstructed, late-public, missing (T = 0.75; d = 0.50)
  B1 every component directly established at d             PASS
  B2 cash from a balance sheet at 0.25, published at 0.70  UNKNOWN
      UNKNOWN  CASH: latest visible measured at 0.25 (public 0.7), not a balance at d however recently published
  B3 cash at d reconstructed from 0.25 by roll-forward     UNKNOWN
      UNKNOWN  CASH: reconstructed to d by roll-forward (not authorized; a separate proposal)
  B4 the balance sheet at d public only after T            UNKNOWN
      UNKNOWN  CASH: not established at d
  B5 realized M5 for (E, d] not established                UNKNOWN
      UNKNOWN  REALIZED_M5: not established at d
  B6 two direct debt values at d                           UNKNOWN
      UNKNOWN  DEBT: conflicting values at d [700, 720]

A.5 d exactly on the payment date tau_1 = 1 (40 at 0.25 and 110 at 1.0 received; cash at zero interest)
  market equity at the close of d 1150.0000 (stated convention: price and balances at the close of d)
  REALIZED on d; bridge at the close of d (after the 110)          m* 15.0000%
  REMAINING on d; bridge before the 110 (40 realized)              m* 15.0000%
  mismatch: REMAINING on d, bridge after the 110 (counted twice)   m* 14.0000%
  mismatch: REALIZED on d, bridge before the 110 (omitted)         m* 16.1000%
  terminal interval from d = tau_1: 4 years
all assertions hold

A.6 (Revision 2) Time coordinates on an irregular fiscal calendar (synthetic 52/53-week year ends)
  fiscal-year lengths in days: [364, 371, 364, 364, 364]; E = 2025-01-25 is a Saturday
  ORDINAL t (engine)               exponents 1.0000, 2.0000, 3.0000, 4.0000, 5.0000; EV at m = 15% 1500.0000; m* for EV 1,500 15.0000%
  ACT/365F (illustration)          exponents 0.9973, 2.0137, 3.0110, 4.0082, 5.0055; EV at m = 15% 1499.1411; m* for EV 1,500 15.0086%
  ACT/365.25 (illustration)        exponents 0.9966, 2.0123, 3.0089, 4.0055, 5.0021; EV at m = 15% 1499.5495; m* for EV 1,500 15.0045%
  FISCAL-PERIOD (year ends at t)   exponents 1.0000, 2.0000, 3.0000, 4.0000, 5.0000; EV at m = 15% 1500.0000; m* for EV 1,500 15.0000%
  an intra-year date 2025-07-26: ACT/365F 0.4986; fiscal-period 0.5000 (182 of 364 days)
  At d = E the ordinal and fiscal-period coordinates agree at year ends; elapsed calendar fractions do not.
  E falls on a Saturday here, so no exchange closing price exists on E (A.8, N2).

A.7 (Revision 2) Realized flow X_k is a duration flow, checked by period, measure, conversion and provenance
  X1 exactly (0, 0.5], M5, conversion established                    PASS
  X2 starts 0.25 (the owner's reproduction)                          UNKNOWN
      NOTE     q1: not usable: starts 0.25, not tau_(k-1) = 0.0
      UNKNOWN  REALIZED_FLOW_NOT_ESTABLISHED for (0.0, 0.5]
  X3 ends 0.45                                                       UNKNOWN
      NOTE     q1: not usable: ends 0.45, not d = 0.5
      UNKNOWN  REALIZED_FLOW_NOT_ESTABLISHED for (0.0, 0.5]
  X4 measure: reported operating cash flow                           UNKNOWN
      NOTE     q1: not usable: measure OCF, not M5
      UNKNOWN  REALIZED_FLOW_NOT_ESTABLISHED for (0.0, 0.5]
  X5 measure: change in cash                                         UNKNOWN
      NOTE     q1: not usable: measure CHANGE_IN_CASH, not M5
      UNKNOWN  REALIZED_FLOW_NOT_ESTABLISHED for (0.0, 0.5]
  X6 M5 stated, C4 conversion not established                        UNKNOWN
      NOTE     q1: not usable: C4 conversion to M5 not established for the period
      UNKNOWN  REALIZED_FLOW_NOT_ESTABLISHED for (0.0, 0.5]
  X7 the only record public after T                                  UNKNOWN
      UNKNOWN  REALIZED_FLOW_NOT_ESTABLISHED for (0.0, 0.5]
  X8 two sources, values 40 and 38                                   UNKNOWN
      UNKNOWN  conflicting values for (0.0, 0.5]: [38, 40]
  X9 one source stating two periods                                  UNKNOWN
      UNKNOWN  q1: conflicting periods [(0.0, 0.5), (0.25, 0.5)]
      UNKNOWN  REALIZED_FLOW_NOT_ESTABLISHED for (0.0, 0.5]
  X10 no provenance                                                  UNKNOWN
      UNKNOWN  record without provenance: not admissible
      UNKNOWN  REALIZED_FLOW_NOT_ESTABLISHED for (0.0, 0.5]
  X11 exact record, plus a wrong-start record from another source    PASS
      NOTE     q2: not usable: starts 0.25, not tau_(k-1) = 0.0
  Revision 1 bridge_at_d on the X2 record treated as an instant balance: PASS (the defect; period ignored)
  Revision 2, balances direct at d + X1: balances PASS, X_k PASS, together PASS
  Revision 2, balances direct at d + X2: balances PASS, X_k UNKNOWN, together UNKNOWN

A.8 (Revision 2) The narrow contract's own conditions at d = E (illustrative; every other condition is separate)
  N1 E a trading day, unadjusted close at E          NC_PASS
      NOTE     SAME_INSTANT_ASSUMED: closing price at E and balances as of E; a date label does not prove it
      PASS     IS-13Cf: EMPTY_WINDOW (E, d] with d = E (proposed, NC-2)
      PASS     price at E 10.0 (unadjusted)
      NOTE     IS-1..IS-16, IS-12C/IS-13C, R-1 and R-6 still required, unchanged
  N2 E a Saturday (A.6): no closing price on E       NOT_COMPARABLE
      NOTE     SAME_INSTANT_ASSUMED: closing price at E and balances as of E; a date label does not prove it
      UNKNOWN  NO_ADMISSIBLE_PRICE_AT_E: no closing price on E visible at T; no adjacent-day substitution
  N3 only a split-adjusted price at E                NOT_COMPARABLE
      NOTE     SAME_INSTANT_ASSUMED: closing price at E and balances as of E; a date label does not prove it
      UNKNOWN  NO_ADMISSIBLE_PRICE_AT_E: only a non-admissible basis at E; no adjacent-day substitution
  N4 d after E                                       NOT_COMPARABLE
      UNKNOWN  VALUATION_TIME_UNRESOLVED: d > E is outside the narrow contract (NC-4, if approved)
  N5 the price record public only after T            NOT_COMPARABLE
      NOTE     SAME_INSTANT_ASSUMED: closing price at E and balances as of E; a date label does not prove it
      UNKNOWN  NO_ADMISSIBLE_PRICE_AT_E: no closing price on E visible at T; no adjacent-day substitution
  N6 two different unadjusted closes at E            NOT_COMPARABLE
      NOTE     SAME_INSTANT_ASSUMED: closing price at E and balances as of E; a date label does not prove it
      UNKNOWN  conflicting unadjusted closing prices at E
all Revision 2 assertions hold
```

## Appendix B: §65 Method Change RFC fields

| Field | Where |
|---|---|
| Problem | §1 |
| Evidence | Approved authority text (§1, §4); synthetic checks A.0 to A.5. No empirical evidence |
| Proposed change | §3 (NC-E, decidable on its own); §4 and §5.1 exploratory only |
| Alternative explanations | ER and SD (§7); the brief's VT-A mechanics M1 and M2 (QD-7 brief §1.2); moving payment dates to d + t (A.1); time coordinates (§3.2, A.6) |
| Historical cases affected | None. No stored comparison exists |
| Expected benefit | NC-E: a comparison whose price, bridge and revenue reference share one date, with no (E, d] window. No measured real-data benefit |
| Potential failure mode | Coverage (d = E only; non-trading E refused); the same-instant assumption (NC-3); knowledge-time asymmetry (§3.6); for d > E, the open questions in §4.6 |
| Simple baseline comparison | SD, the snapshot diagnostic (§6) |
| Validation results | A.0 to A.8 assertions hold. These are identities and illustrative predicates under declared assumptions, not validation of them |
| Hidden-test result | Not run |
| Decision | Pending (§9) |

## 10. Owner decision (2026-10-23 UTC, bounded; documentation only)

**Recorded** against Revision 2 at head `297bd44736a6ebd6284906cce47fd7e268d3400b`. §0 to §9 and Appendices A and B are preserved as proposed. The embedded script and its output are unchanged.

### 10.1 Decisions

| # | Decision, with the owner's limits |
|---|---|
| **NC-1** | **Approved, for comparisons only: NC-E.** The terms:<ul><li>The price date d must equal the revenue reference date E.</li><li>The existing annual ordinal discount exponents and the enterprise terminal convention are retained.</li><li>Every other approved accounting, bridge, share, price and R-6 requirement is retained.</li><li>When no admissible unadjusted closing price exists on E, the comparison is refused. No other trading day is substituted.</li></ul>**How the result is described:** an ex-post historical comparison, conditional on information available by T. It is **not** a reconstruction using only information available to the market on E, and it is **not** a current-price comparison when T is later than E |
| **NC-2** | **Approved:** when d = E, IS-13Cf is `PASS` with the reason `EMPTY_WINDOW`. The limits:<ul><li>It establishes **only** that the defined interval (E, d] is empty.</li><li>It does not establish the count, the split basis, claims, cash eligibility or coherence of measurements on E.</li><li>QD-6 remains unresolved wherever a non-empty interval still requires it.</li></ul> |
| **NC-3** | **Approved:** `SAME_INSTANT_ASSUMED`, as an explicitly recorded modelling assumption. The limits:<ul><li>A matching date is not evidence of simultaneous measurement.</li><li>The assumption and its limitation are recorded with every result, including refused results where relevant.</li><li>It must not override eligible evidence establishing different states at the price close and the measurement instant.</li><li>Established incompatibility, or conflicting evidence about compatibility, prevents a basis-consistent comparison, with the evidence and reasons retained.</li><li>No new collection, event-search standard or after-close reconciliation is authorized.</li></ul> |
| **NC-4** | **Approved:** comparisons with d > E are refused as `VALUATION_TIME_UNRESOLVED` until a separate timing decision. The limits:<ul><li>Existing ordering restrictions still apply.</li><li>d < E is outside the comparison under the approved ordering E ≤ d ≤ T, and is not covered by the empty-window clarification.</li><li>Standalone reverse DCF behaviour is unchanged.</li></ul> |
| **FD-0** (QD-7 brief) | **Resolved only within NC-E's scope (d = E).** It remains open outside that scope |

### 10.2 Explicitly deferred and unapproved

- the general d > E contract (§4);
- partial-year realized-flow subtraction (§4.2);
- interim bridge sources and roll-forward (§4.3);
- day-count and intra-year time coordinates (§3.2, D-1);
- VA-1 to VA-7 (§5.1);
- a general valuation-time model (D-5);
- the QD-7 brief's BC event screen, and FD-1 to FD-4.

### 10.3 Effect and limits

**What is approved.** NC-1 to NC-4 are bounded comparison methodology, recorded in this RFC only.
- **Authority documents are not edited.** The accounting RFC, the share-denominator RFC, `ENGINE_SPEC.md` and `IMPLEMENTATION_PLAN.md` are untouched.
- **Incorporating the decision into those documents** is separate work, and is not authorized here.

**The diagnostics do not implement this decision exhaustively.**
- **A.8 is an illustrative sketch at proposal:**
  - It does not evaluate IS-1 to IS-16, R-1 or R-6.
  - It does not record NC-3's limitation on refused results.
  - It does not model eligible evidence of incompatible states, which NC-3 says must prevent the comparison.
- **The scripts are not production code.**

**No real comparison is shown to pass.** These prerequisites remain unmet:
- the authorized records for IS-10, IS-11 and IS-12C (P-8);
- the QD-5 extraction rules (IS-13Cd);
- the flow conditions IS-1 to IS-8 and IS-16;
- an R-6 branch;
- schema (D17), implementation and activation.

**Not authorized:**
- collection or model calls;
- production records;
- schemas, implementation and activation;
- gate changes;
- merging #45.

**Gates:** all unchanged. Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed. Q2 remains unresolved for standalone valuation and P2's per-share return.

**Erratum noted, text preserved.** In Appendix B, the reference "SD, the snapshot diagnostic (§6)" should read §7 under Revision 2's numbering.

## 11. Merge record (2026-10-23 UTC)

**The merge:**
- **Merge:** PR #45 head `dcc1db83aa79c594a7cb06aa35d3f8990d34c761` was merged into `master` as `e84dd1be7d40ea4745ad5574fcaaa5fedaac79ea` at 2026-10-23T22:26:11Z.
- **Parents:** base `8597ec1028c4cddd4b38b75989fd05d256dfc46a` and the head.
- **Tree:** `63a53547beacc40a779972d5edd4abedecf9dac0`, identical to the prospective merge tree checked before merging.

**Checked before merging:**
- both pins against the live repository;
- the scope: two added files, this RFC and the QD-7 brief;
- the conflict-free prospective tree;
- GitHub reporting MERGEABLE / CLEAN, with no checks reported;
- branch-protection settings, which were not readable (HTTP 403 for this private repository's plan).

The branch and its six commits (`618754a`, `da96b6a`, `ee9e579`, `ad77afb`, `297bd44`, `dcc1db8`) are preserved.

**Checks, attributed:**
- this RFC's Appendix A (A.0 to A.8) and the QD-7 brief's Appendix A reproduced their embedded outputs exactly at `dcc1db8`;
- links were checked;
- no production tests were run, because no code changed.

**What merging accepted.** Merging accepted the documentation record only.
- **Approved:** NC-1 to NC-4 (§10), for comparisons only, with NC-3's safeguards and the ex-post interpretation. FD-0 is resolved only within NC-E.
- **Not approved:**
  - the QD-7 brief's BC event screen and FD-1 to FD-4;
  - the general d > E design;
  - every other proposal in §3 to §9 outside NC-1 to NC-4.
- **No real comparison is shown to pass.** The evidence, schema, implementation and activation prerequisites in §10.3 remain unmet.
- **Not authorized:** incorporation into adopted authority documents. The status record in `IMPLEMENTATION_PLAN.md` §10.14 is the only follow-up authorized.

**Gates:** all unchanged.
