# METHOD CHANGE RFC — Valuation Time for Implied-vs-Underwritten Comparisons

**Status: PROPOSED — UNAPPROVED.** Revision 1, 2026-10-23 UTC. A companion to the [QD-7 decision brief](QD7_FINANCING_COHERENCE_DECISION_BRIEF.md) in draft PR #45.

**What this RFC is:**
- **Authorized:** design and synthetic verification only.
- **What it changes:** nothing. No authority document, code, schema, data, record or research artifact is edited. Every "would change" below is a proposal; the approved text it names stays in force.
- **Base:** `master` at `8597ec1028c4cddd4b38b75989fd05d256dfc46a`. Line references are to that commit.
- **Sources:** repository text and synthetic arithmetic only. No source or price was fetched, no research model was invoked, and no record was created.
- **Gates: all unchanged.** Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.
- **The QD-7 brief:** its decisions FD-0 to FD-4 remain unapproved, and its BC event screen is paused pending this timing decision.
- **Out of scope:** standalone valuation, P2's per-share return and TTM.

**What the arithmetic shows.** Appendix A's identities hold by construction under declared synthetic assumptions. They check that the mechanics are internally consistent. They do not validate the assumptions, including that a market price reflects the true remaining flows.

## 0. The direction under evaluation

The owner's direction, evaluated here and not treated as approved:

> Value the remaining operating cash flows at the market-price date d, using their actual declared calendar dates and a claims bridge established at d. Refuse a basis-consistent comparison when the required timing or bridge cannot be established.

It is called **VD** below.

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
| **τ_t** | The **declared calendar date** of fiscal year t's flow F_t: that fiscal year's end date, t = 1..N | Accounting RFC §3 (year-end flows) |
| **τ_N** | The **terminal date.** The terminal value `F_N(1 + g_T)/(r − g_T)` is a value at τ_N | Accounting RFC §21.1 |
| **k** | The fiscal year in progress at d: τ_{k−1} ≤ d < τ_k, with τ_0 = E | — |
| **X_k** | The **realized operating cash** of year k in (τ_{k−1}, d], on the approved measure M5 | Accounting RFC C2, C4 |
| **B, p** | The **measurement date** of a balance, and its **publication date**. They are different facts | — |

**E and d are separate dates.** E fixes the revenue reference period and the forecast's year count. d fixes the valuation origin, the price and, under VD, the bridge.

## 3. The proposed contract VD (design only)

### 3.1 Calendar dates versus valuation origin

**Four operations, of which VD performs only two:**

| Operation | What it does | Under VD |
|---|---|---|
| **Shifting the discount origin** | Measures each remaining flow's discount interval from d instead of from E | **Done.** F_t is discounted over (τ_t − d), and the terminal value over (τ_N − d) |
| **Changing a forecast payment date** | Moves F_t to another calendar date, such as d + t | **Never done.** A fiscal-year-end flow is not moved to one year after d, and the terminal date stays τ_N = E + N fiscal years |
| **Removing cash already realized** | Takes flows dated on or before d out of the forecast, because their cash is in the bridge at d (§3.2) | **Done**, by the rule in §3.2, using established realized cash only |
| **Revising the forecast** | Changes R_0, g, m, g_T or any flow because of new information | **Never done.** The branch's parameters are used as declared (R-6) |

**The valuation at d:**

```text
V_d(m) = Σ_{t : τ_t > d} F_t'/(1 + r)^(τ_t − d)  +  [F_N(1 + g_T)/(r − g_T)]/(1 + r)^(τ_N − d)
F_t'   = F_t − X_k  for t = k (the year in progress at d);   F_t' = F_t otherwise
EV_d   = P_d·S + NET_DEBT_d − Σ a_j,d                              (C6 at d)
```

**At d = E, VD is the engine formula unchanged:** X = 0, the intervals are t, and the bridge at d is the bridge at E (A.0). The terminal interval is τ_N − d, which is shorter than N years whenever d > E (A.1: 4.50 years at d = 0.50).

**The day-count convention is open.** Measuring (τ_t − d) in years needs one. No approved text supplies it, and none is proposed here (VQ-6). The synthetic checks state year fractions directly.

### 3.2 Realized cash versus remaining forecast cash

**The difficulty.** A branch declares full fiscal-year flows. The year-end lump-sum convention says when the model *dates* F_k, not how much of year k's cash the firm *has realized* by d. A bridge at d is a real balance, and it already contains whatever was realized. So counting the whole of F_k after d counts the realized part twice (A.1: 14.6364% instead of 15.0000%), and guessing an intra-year split would invent a forecast the branch never made.

**The proposed rule.**
- **Flows dated on or before d are realized.** They leave the forecast, and their cash, whatever it actually was, is in the bridge at d. Neither the forecast nor the realized amount is adjusted.
- **For the year in progress,** the remaining flow is F_k − X_k at τ_k, where X_k is the **established** realized M5 cash for exactly (τ_{k−1}, d]. The branch's parameters describe the full fiscal year, realized part included, and so does the implied parameter. The realized amount is counted once, in the bridge, and the forecast keeps the rest (A.1).
- **No intra-year allocation is assumed.** Without established X_k, the remaining amount is unknown, and the condition is `UNKNOWN`.
- **No forecast surprise for (E, d] is measured.** The branch never forecast an intra-year amount, so realized cash that differs from some expected amount cannot be identified. The realized amount enters the full-year implied parameter (A.3: realized 25 gives 14.8636%).
- **X_k is the M5 flow, not the change in cash.** Interest earned on bridge cash belongs to the bridge (IS-10 excludes I_r from FCFF). Deducting the change in cash instead gives 15.0036% when the cash earns 4% (A.2). Cash already received needs **no accumulation rate**: the bridge at d measures it as it actually stands (A.2: 15.0000% at 0%, 4% and 10%).

**When X_k can be established, and when it stays `UNKNOWN`:**

| Situation | X_k |
|---|---|
| d = E, or d is exactly a fiscal-year end under the stated convention (§3.4) | 0 for the year in progress. Established by the dates alone |
| A cash-flow statement covers exactly (τ_{k−1}, d], for example a 10-Q year-to-date period ending on d, and C4's conversion to M5 holds for that period, with IS-1 to IS-8 established for it | Established from that statement |
| Any other d: the period does not end at d, it is covered only partly, or M5 cannot be computed for it | `UNKNOWN` (`REALIZED_CASH_NOT_ESTABLISHED`) |

**R-6 is not worked around.** The branch's R_0, N, g, m and g_T are used as declared. Deducting X_k is a rule of the evaluation, applied the same way whatever the branch's parameters. No varying path is fitted or transformed so that it qualifies. A branch that fails R-6 still fails it.

**The approximation that remains.** The lump-sum convention places the remaining part of year k at τ_k. Real cash arrives during the year, so this is a model approximation at d, exactly as it already is at E. A.1's exact recovery holds only because its synthetic truth places all of year 1's unrealized cash at τ_1.

### 3.3 The bridge at d

| Component | Measured at | Provenance |
|---|---|---|
| **Debt** at carrying value, under the N2 representation | The close of d | Source-grounded and public by T (IS-15) |
| **Cash and equivalents** (the `CASH_AND_EQUIVALENTS` member) | The close of d | The same |
| **Cash eligibility** (accounting RFC §7.2) | At d | An authorized, source-grounded record of issuer disclosures at d |
| **C6 adjustment lines,** for example restricted cash or a declared dividend payable | At d | Each separately evidenced (C6) |
| **The other claims conditions** (IS-5: no debt-like claim outside `NET_DEBT`; IS-11: no dilutive instruments) | At d | An authorized, source-grounded record |

**Direct and reconstructed balances are different things:**
- **Directly established.** A disclosed balance whose measurement date is d. Examples: a balance sheet dated d, or an issuer statement of a balance as of d. **No transaction ledger is needed.** Each component can be established directly by its own disclosure, but every component must be measured at d.
- **Reconstructed.** A balance at an earlier B, rolled forward with flows in (B, d]. It depends on those flows being complete, which is an absence claim (compare QD-6). Roll-forward is **not authorized** and is not proposed here (A.4, B3).
- **Publication does not make a balance current.** A balance measured at B < d is a balance at B, however recently it was published (A.4, B2).
- **No tolerance is proposed.** A balance near d is not a balance at d. Any tolerance would be a separate decision.

**Consequence.** Under authorized evidence a bridge at d can be direct only when d is a balance-sheet date. In practice that means d = E, or d equal to a later reporting date with its own balance sheet, eligibility record and claims records. How often such records could exist was not measured.

### 3.4 What happens on d itself (stated convention)

**Proposed convention: `REALIZED`.** The price is the closing price at d, and every balance is measured at the close of d. A flow dated exactly d is realized: it is in the bridge, and it leaves the forecast.
- **The alternative, `REMAINING`,** treats a flow dated d as still to come. It is equally coherent if the bridge is measured before that flow (A.5: both give 15.0000%).
- **Whichever is chosen, the bridge and the flow must be on the same side.** A mismatch counts the flow twice (14.0000%) or omits it (16.1000%) (A.5).

### 3.5 Proposed conditions (comparison only)

The approved condition vocabulary applies: `PASS`, `FAIL` or `UNKNOWN`, and only `PASS` satisfies a condition. A comparison that does not `PASS` every one is O-2 `NOT_COMPARABLE`, with every reason kept.

| Condition | `PASS` | `UNKNOWN` |
|---|---|---|
| **VD-1** Dates | E ≤ d ≤ T, d < τ_N, and the branch declares τ_1..τ_N as the issuer's fiscal-year ends after E | A date is not declared or established |
| **VD-2** Bridge at d | Every component in §3.3 is directly established at d and visible at T, with one value each | Any component is measured at another date, reconstructed, invisible at T, missing, or conflicting |
| **VD-3** Realized cash | X_k is established for exactly (τ_{k−1}, d], or is 0 by §3.2's dates | Not established |
| **VD-4** Operating perimeter | Every business combination closed or pending in (E, d] is in the branch's path under IS-7 | Not established. For d > E this needs event evidence (the QD-7 brief's BCb or an equivalent); at d = E it holds trivially |

**No `FAIL` column is proposed.** VD refuses because the required facts cannot be established. It never asserts that an established fact is wrong. Visible events that refuse are handled by existing conditions such as IS-13Cf.

## 4. Compatibility with existing approvals

### 4.1 Exact changes VD would require

These are proposals only; none is made here.

| # | Approved text | Where | Change VD would require |
|---|---|---|---|
| VA-1 | IS-9: "`NET_DEBT` is SOLVED under the N2 contract at the snapshot date" | Accounting RFC line 169 | For comparisons: "**at the valuation date d**, from observations measured at d". **Whether the N2 contract's validation applies to a balance at an interim date d is not established.** Today `NET_DEBT` is resolved "AT the anchor" (`reverse_dcf.py:158-160`) |
| VA-2 | IS-10 and §7.2 item 4: "Issuer disclosures at the snapshot date" | Accounting RFC lines 170, 415 | "Issuer disclosures **at d**" |
| VA-3 | C6: "Equity value = EV − `NET_DEBT` ± separately evidenced adjustment lines" | Accounting RFC line 229 | State the measurement time: EV_d = P_d·S + `NET_DEBT_d` − Σ a_j,d, with **every term at d** |
| VA-4 | SN-C step 3: "`NET_DEBT` is resolved at E (IS-9)" | Share-denominator RFC line 223 | "`NET_DEBT` is resolved at d (VA-1)". **E's selection and validation are unchanged:** E remains the revenue reference period, and R_0 is that revenue |
| VA-5 | R-6: the same "R_0 and horizon N"; terminal "discounted to t = 0" | Accounting RFC lines 1535, 1546 | Discount origin d. Each F_t keeps its declared date τ_t. The terminal value is dated τ_N and discounted over (τ_N − d). Flows dated on or before d are realized, and the year in progress is reduced by X_k (§3.2). The branch's parameters are unchanged, and nothing is fitted or transformed |
| VA-6 | IS-11: no dilutive instruments "outstanding at the snapshot date"; IS-5 (no debt-like claim outside `NET_DEBT`), with no measurement date | Accounting RFC lines 171, 161 | **Found during this review; not in the requested list.** These are claims conditions, so a bridge at d needs them at d too |
| VA-7 | Accounting RFC §3: "All flows … fall at year end" | Line 123 | Unchanged. VD adds declared calendar dates for those year ends, and a day-count convention (VQ-6) |

### 4.2 Unchanged, with the consequence noted

| Approved rule | Consequence under VD |
|---|---|
| **The share element:** IS-12C, IS-13C, `S_E^v` at E, and QD-10's limits | **Unchanged.** The count stays at E, and IS-13Cf still refuses visible economic-claim changes in (E, d]. **This is not a conflict, but a dependency:** the bridge moves to d while the share count stays at E, so a basis-consistent result for d > E still needs QD-6 for IS-13Cf. A count at d (P-7) stays not proposed |
| IS-13Ce: the split basis | Unchanged. It passes trivially when b = d |
| IS-15 and the point-in-time modes | Unchanged. `RESEARCH_AS_OF(T)` only |
| The standalone reverse DCF, U6, P2's per-share return, TTM | Out of scope. The standalone snapshot rule is unchanged |

### 4.3 Conflicts and ambiguities surfaced, not resolved

1. **IS-13Cf with an empty window.** At d = E the window (E, d] is empty. Unlike IS-13Ce ("holds trivially when b = d"), the approved IS-13Cf text does not say that an empty window passes without an absence standard. Reading it that way is an interpretation, and it needs the owner's confirmation (VQ-4).
2. **The price convention.** The share-denominator RFC listed "pricing at E instead of d (changes the price convention)" as considered and not proposed (line 1152). §6's recommendation revisits that option, so it needs an explicit decision.
3. **Non-trading dates.** At d = E, a fiscal year that ends on a non-trading day (common for 52/53-week years) has no closing price at E. Substituting an adjacent trading day would be a tolerance, and none is proposed. Such comparisons would be refused.
4. **N2 at d.** See VA-1.
5. **Day count.** See VQ-6.

## 5. Knowledge time

- **T and d are different dates,** and T ≥ d. The price reflects what the market knew at d. The comparison is computed from inputs public by T: R_0, the balances, the share count and the branch.
- **When T > d, the comparison uses information public after d.** The balances at d, X_k and E's revenue are usually published after d, even when d = E (a 10-K follows its fiscal year end). The market at d priced its own expectation of those values.
- **So the comparison is an ex-post measurement.** It is the parameter that the price at d implies when combined with fundamentals and balances as later reported by T. It is **not** a reconstruction from the market's information at d. Any difference between what the market expected at d and what was later reported is attributed to the implied parameter.
- **The branch may also use information public in (d, T].** That asymmetry is part of what a comparison measures, and should be stated with every result.

## 6. Alternatives and recommendation

| | **VD: valuation at d** | **ER: valuation at E, reconciled to the price at d** | **SD: the snapshot diagnostic, unchanged** |
|---|---|---|---|
| **Mechanics** | Remaining flows at their declared dates, discounted to d. The bridge at d. Realized cash removed by established X_k | The market value at d is moved back to E: V_d from the bridge at d is discounted at r, and the present value at E of the flows realized in (E, d] is added. Then it is compared on the E-origin path | `P_d·S + NET_DEBT_E − Σ a_j,E`, valued on the E-origin path |
| **Evidence needed** | The bridge at d; X_k for (τ_{k−1}, d]; declared calendar dates; the perimeter (VD-4) | **Everything VD needs, plus** the dates of the realized flows within (E, d] and a rate for moving value. A.3: the same 25 gives 14.8805% or 14.8747% depending on whether it is dated 0.25 or 0.50, while VD needs only the total | Nothing beyond the approved inputs |
| **Rate assumptions** | None for balances. The bridge measures them at d | r applied to operating value. Moving balances instead needs a rate per balance (the brief's VT-4; A.2: M1 residual −0.9197 or −0.5439 unless the cash grows at exactly r) | None stated. The elapsed-time effect is not addressed |
| **What it can claim** | Temporal coherence under its declared conventions, for the classes the bridge covers | The same, under more conventions | **No established temporal coherence.** A.1: 15.7507% against VD's 15.0000% in the same synthetic case |
| **Operational with authorized evidence?** | **At d = E only** | **At d = E only,** where it coincides with VD | Yes, as a labelled diagnostic. It still cannot pass the comparison's other prerequisites |

**Recommendation: VD as the contract, operational only at d = E for now.**
- **VD is the smallest coherent design.** Compared with ER, it needs no intra-period timing of realized cash and no rate for moving balances. ER needs everything VD needs, and more.
- **For d > E, neither VD nor ER can be operationalized with currently authorized evidence.** No authorized source establishes a bridge at d (interim balances, eligibility at d, IS-5 and IS-11 at d) or realized M5 cash for (E, d]. The engine does not ingest OCF, capex, acquisitions, interest or taxes (accounting RFC §1.1), and acquisition and roll-forward are unauthorized.
- **The smallest operational contract is VD at d = E.** It requires the price date to equal the revenue reference period end. There is then no (E, d] window, so:
  - no realized cash and no rate question;
  - no QD-7 events;
  - the bridge at E is the bridge at d, and the engine formula applies unchanged (A.0).

  It adds no new evidence class, but it does not unblock anything. Real comparisons stay blocked by their existing prerequisites (IS-10, IS-11, the QD-5 extraction rules, P-8 records, R-6 and accounting RFC §21.3).
- **The costs of requiring d = E.** The price is the fiscal-year-end price, which is often months before T. Fiscal years ending on a non-trading day are refused. And, per §4.3, it revisits a price convention the share-denominator RFC did not propose.
- **SD stays available only as a labelled diagnostic,** with its limitations and no claim of established temporal coherence. It does not establish a basis-consistent comparison.
- **Relation to QD-7 and #45.** At d = E, QD-7's events are vacuous. For a future d > E under VD, the bridge at d would cover distributions, claims, operating cash and accruals (the brief's classes L, O and I). The operating perimeter (class B) would still need VD-4, which is where the brief's BCb, or an equivalent, would apply. The brief's event-screen proposal stays pending until this timing decision is made.

**Nothing new is invented.** This RFC proposes no tolerance, no age limit, no cash-accumulation rate and no completeness assumption.

## 7. Synthetic checks (Appendix A)

**Declared setting:** E = 0, fiscal years ending at τ_t = t, N = 5, R_0 = 1,000, g = g_T = 0, r = 10%, debt 700 and cash 200 at E. The synthetic truth has year 1's 150 arriving as 40 at t = 0.25 and 110 at t = 1. The market is assumed to price the true remaining flows.

| Check | What it distinguishes | Result |
|---|---|---|
| **A.0** d = E | VD reduces to the engine formula | 1,500.0000 = 1,500.0000 |
| **A.1** d = 0.50, between fixed payment dates | Fixed dates against moved dates; deducting the realized amount against counting it twice; the snapshot diagnostic. Terminal interval 4.50 years | VD 15.0000%. Dates moved to d + t: 15.7144%. Not deducted: 14.6364%. Snapshot diagnostic: 15.7507% |
| **A.2** Cash received before d, earning 0%, 4% or 10% | No accumulation rate is needed at d. X is the M5 flow, not the change in cash | VD 15.0000% at every rate. Deducting the change in cash at 4%: 15.0036%. E-origin M1 residual: −0.9197, −0.5439, 0.0000 |
| **A.3** Realized 25 instead of 40 | The realized amount enters the full-year parameter, with no surprise measured. ER needs the realized cash's date | VD 14.8636%. ER: 14.8805% (dated 0.25) or 14.8747% (dated 0.50) |
| **A.4** The bridge at d | Direct, older-but-recently-published, reconstructed, public after T, missing, conflicting | Only the fully direct case passes. Every other case is `UNKNOWN`, with its reason |
| **A.5** d = τ_1, exactly on a payment date | The before/after convention; terminal interval 4 years | `REALIZED` with a close-of-d bridge: 15.0000%. `REMAINING` with a before-payment bridge: 15.0000%. Mismatches: 14.0000% (counted twice) and 16.1000% (omitted) |

**Realized cash is neither omitted nor counted twice.** In A.1 the 40 is in the bridge once, and the forecast keeps 110 = 150 − 40 at τ_1. The script asserts this.

## 8. Owner decisions requested

| # | Decision | Recommendation |
|---|---|---|
| **VQ-1** | Adopt VD (§3) as the comparison's valuation-time contract, in place of ER or SD | Adopt as design |
| **VQ-2** | Operational scope: require d = E until evidence for d > E is separately authorized, and refuse d > E as `NOT_COMPARABLE` | Approve. This revisits the "pricing at E" option the share-denominator RFC did not propose (§4.3) |
| **VQ-3** | The realized-cash rule (§3.2) and the `REALIZED` convention on d (§3.4) | Approve as design |
| **VQ-4** | Confirm or reject that IS-13Cf passes trivially with an empty window at d = E (§4.3) | Your interpretation; no recommendation |
| **VQ-5** | The authority changes VA-1 to VA-6, for comparisons only | Approve in substance. Incorporating them into the authority documents is separate work |
| **VQ-6** | A day-count convention for (τ_t − d), and the treatment of non-trading dates at E | Open, with no recommended value. Without one, d > E cannot be evaluated, and a non-trading E is refused |
| **VQ-7** | The QD-7 brief's event screen | Keep it pending. At d = E it is vacuous. For d > E, its role reduces to the operating perimeter (VD-4) |

**Separate, later, each needing its own authorization:**
- the evidence classes for d > E (interim balances, eligibility at d, realized M5 cash) and any acquisition of them;
- any roll-forward;
- schemas and implementation;
- incorporation into the accounting RFC, the share-denominator RFC, `ENGINE_SPEC.md` or `IMPLEMENTATION_PLAN.md`.

## Appendix A: Script and output

**Run from the repository root:** `python3 -I <script>`. Standard library only, synthetic data only. Illustrative checks of declared assumptions: not production code, not a schema and not a valuation model.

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
```

## Appendix B: §65 Method Change RFC fields

| Field | Where |
|---|---|
| Problem | §1 |
| Evidence | Approved authority text (§1, §4); synthetic checks A.0 to A.5. No empirical evidence |
| Proposed change | §3, and §4.1 (VA-1 to VA-6) |
| Alternative explanations | ER and SD (§6); the brief's VT-A mechanics M1 and M2 (QD-7 brief §1.2); moving payment dates to d + t (rejected, A.1) |
| Historical cases affected | None. No stored comparison exists |
| Expected benefit | A comparison whose valuation instant, flow dates and bridge are on one declared basis, with no rate assumption for balances. No measured real-data benefit |
| Potential failure mode | Coverage: d = E only. Knowledge-time asymmetry (§5). The year-end lump-sum approximation. Non-trading E. The QD-6 dependency for shares when d > E |
| Simple baseline comparison | SD, the snapshot diagnostic (§6) |
| Validation results | A.0 to A.5 assertions hold. These are identities under declared assumptions, not validation of them |
| Hidden-test result | Not run |
| Decision | Pending (§8) |
