# QD-7 Decision Brief: Financing Coherence Between the Snapshot E and the Price Date d

**Status: PROPOSED — read-only decision brief.** Written 2026-10-23 UTC. It approves nothing.

**What it changes:** nothing. No authority document, code, schema, data, record or research artifact is edited, and every rule below is a proposal.

**Base:** `origin/master` at `8597ec1028c4cddd4b38b75989fd05d256dfc46a`, as expected. There were no later commits at the time of writing.

**Sources:** repository material and synthetic arithmetic only. No source or price was fetched, no research model was invoked, the study queue was not reopened, and no record was created.

**Gates: all unchanged.** Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed. Q2 remains unresolved for standalone valuation and P2's per-share return.

**How to read this brief.** Four kinds of statement are kept apart:
- **Approved authority:** §1, quoted or cited.
- **Proposed rules:** §5 to §8, marked *proposed*.
- **Synthetic examples:** §3 and Appendix A, fully declared and invented.
- **Observed research:** none is used. The completed Q2 study did not classify any financing event. Its 89 listed Arm A 8-K filings in (E, d₂] remain unreviewed review items (`STAGE1_REPORT.md` §6), so they support no statement about how often such events occur.

## 0. The question

**Under what proposed conditions should an implied-versus-underwritten comparison use `NET_DEBT` at E with an unadjusted market price at d?**

**Scope:**
- **In scope:** non-share financing and claims changes between E and d, meaning cash distributions, business combinations and disposals, borrowing and repayment, changes in claims outside `NET_DEBT`, and changes in cash eligibility or C6 adjustment lines.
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

## 2. What goes wrong, and what does not

**The error identity.** Write V for operating enterprise value, D for debt, C for eligible cash, `ND = D − C`, and A for the sum of signed C6 lines. If the price on date d reflects the true state at d, the comparison's market-implied enterprise value is:

```text
EV_snap = P_d·S + ND_E − A_E
        = V_d + (ND_E − ND_d) − (A_E − A_d)
```

Between E and d, then, the error against the operating value the comparison means to describe has three possible sources:

1. **A change in `ND − A`** that does not correspond to a change in operating value;
2. **A change in operating value** that the E-based forecast does not contain;
3. **Elapsed time.**

**Five classes, from the synthetic cases (§3):**

| Class | Examples | With `ND_E` and P_d | With a bridge rolled to d alone |
|---|---|---|---|
| **N. Swaps between debt and eligible cash** | Borrowing whose proceeds are held as eligible cash; repayment from eligible cash | Coherent: `ND` is unchanged (X1, X2) | Coherent |
| **O. Operating cash flows the E-based forecast already contains** | Ordinary cash generation or use | Coherent: realized value moves into cash, and `V + cash` is unchanged (X5, X5b) | **Double counts.** The cash is in `ND_d` and still in the forecast's F_1 (X5: 14.6000% against 15.0000%) |
| **L. Value leaving to claimants, or claims and eligibility changing** | A dividend (ex-date or payment), a dividend payable, a cash-eligibility change, a changed C6 line | **Signed error.** −50 for a dividend (X3, X3b); +100 when restricted cash becomes eligible (X6) | Coherent, if every claim and line is reconciled. A dividend payable is a claim outside `NET_DEBT` (X3b), so a `NET_DEBT`-only roll-forward misses it |
| **B. Operating assets that the E-based forecast does not contain** | An acquisition or disposal closed in (E, d], or announced and pending at d | **Error equal to the deal's net effect on equity, interpreted on R_0's path.** +60 when W = 360 is bought for 300 (X4a). It looks clean only if W equals the price, which is an assumption (X4b) | **Worse unless the forecast is re-based.** All the acquired value lands on the old revenue: 18.6000% (X4a). Re-basing must then not deduct the price already paid again (A.2) |
| **T. Elapsed time** | No event; equity accretes | A drift under every option: 15.2411% against 15.0000% at τ = 0.25 (A.3) | Unchanged: no cash moves |

**Two conclusions follow.**
- **A bridge rolled to d is not, by itself, more correct than the snapshot bridge.** It fixes class L, double counts class O, and worsens class B unless the operating forecast is re-based to d at the same time.
- **The snapshot bridge is coherent only for classes N and O.** It misreads class L and class B as changes in operating expectations, with a predictable sign.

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

## 4. Timing

**Each event has several dates, and they need not coincide.**

| Event | Dates | What moves when |
|---|---|---|
| Cash dividend | Declaration; ex-date; record date; payment | The liability arises at declaration. The **price** drops at the ex-date. The **cash** leaves at payment. Between the ex-date and payment, the price already excludes the dividend while cash is unchanged (X3b) |
| Acquisition or disposal | Announcement; signing; closing; payment, possibly in instalments | The **price** can reflect the expected effect from announcement. **Operating assets** and the purchase price move at closing and payment. An announced deal pending at d is priced at d, but appears in neither `ND_E` nor the E-based forecast |
| Borrowing or repayment | Commitment; drawdown; repayment | Neutral while the proceeds sit as eligible cash (X1, X2). Their later *use* is the event that matters |
| Eligibility or C6 change | Effective date of a restriction or release; disclosure | The claim changes at the effective date. Evidence may arrive much later |

**Effective time, public availability and recorded time are separate fields** (`data_model.md` §2.1).
- **Effective time** decides whether the event lies in the comparison's window.
- **Public availability** decides whether the event is visible at T under `RESEARCH_AS_OF(T)`.
- **Recorded time** matters only to `OPERATIONAL_REPLAY_AS_OF`, which the comparison does not use (IS-15).

**The price date d and the cutoff T play different roles.**
- **d fixes what the price reflects:** events announced or effective by d.
- **T fixes what evidence is eligible.** An event announced only after d cannot be in P_d. The A.4 case "announced after d, before T" is outside the window.

**Late disclosure and backfill are different.**
- **Late-public disclosure:** an event effective in (E, d] but disclosed after T is invisible at T. It cannot make the classification at T `FAIL` or `UNKNOWN`. Without an approved absence standard, the result is `UNKNOWN` because the eligible evidence cannot meet the standard (QD-6). A later cutoff T₂ may see the event and `FAIL`. That is a separate evaluation and rewrites nothing (A.4).
- **Backfilled public evidence:** evidence public before T but recorded after T is eligible under `RESEARCH_AS_OF(T)`, whenever the evaluation runs (A.4).

**"No event found" is not proof of absence.** Without an approved QD-6 standard, the absence of a refused kind of event cannot be established, whatever was searched.

## 5. The three recorded options

### 5.1 Option 1: retain the snapshot bridge with an explicit limitation

| Aspect | Analysis |
|---|---|
| **What the output means** | The parameter implied by P_d and the bridge as of E (`ND_E`, C6 lines at E). Nothing between E and d is reconciled or tested |
| **What it could misleadingly imply** | That the implied parameter reflects operating expectations only. In fact a dividend in (E, d] lowers it (X3: 14.5000%), an eligibility release raises it (X6: 16.0000%), and an acquisition shifts it by the deal's net effect on R_0's path (X4a: 15.6000%). Each error has a predictable sign, and none would be visible. A label can state the limitation, but it cannot say in which direction a given comparison is biased |
| **Evidence needed** | None beyond the approved inputs. Disclosing *which* events occurred would need the same event evidence as Option 2 |
| **Missing or conflicting evidence** | No effect on the outcome. The limitation label applies to every comparison |
| **Dependence on QD-6** | None |
| **Changes required** | **Methodology:** approve the limitation and its wording, which changes how a human reads every comparison. **Schema:** a limitation field or reason on the comparison record (D17). **Data:** none |

### 5.2 Option 2: refuse comparisons when defined intervening events undermine coherence

**The proposed bridge-coherence condition BC.** It applies to comparisons (O-1/O-2) only. It uses the approved vocabulary (`PASS`, `FAIL`, `UNKNOWN`) and the window and timing rules of IS-13Cf.

| Sub-condition | `FAIL` when visible at T (`RESEARCH_AS_OF`) | Not refused |
|---|---|---|
| **BCa** Distributions | A cash distribution to equity holders with an ex-date in (E, d]; **or** one paid in (E, d] whose payable was not a separately evidenced C6 line at E | A payable already in the bridge at E and paid in (E, d] (cash and claim fall together), **if** that classification is established |
| **BCb** Business combinations and disposals | Closed in (E, d]; **or** announced, public by d, and not closed by d | Announced after d. That cannot be in P_d, and is outside the window |
| **BCc** Claims and eligibility | A change in (E, d] in a claim outside `NET_DEBT`, in cash eligibility, or in a C6 line | — |

**What BC does not refuse:**
- **Swaps between debt and eligible cash** (class N). These are not refused kinds. If borrowed funds become ineligible or are distributed, the resulting change is caught by BCa or BCc.
- **Operating cash flows** (class O). These are not events.
- **Share events.** They stay under IS-13Ce and IS-13Cf. A buyback is already refused by IS-13Cf, so BC does not redesign it.

**`PASS` and `UNKNOWN`.**
- **`PASS`** requires that eligible evidence meet an approved absence standard (QD-6) for the refused kinds over the window.
- **`UNKNOWN`** applies otherwise (`ABSENCE_STANDARD_NOT_MET`), and also to conflicting evidence. A conflict is never resolved by recency or source rank.

**An unestablished classification earns no exception,** by analogy with the QD-10 limits. A payable is "in the bridge at E" only if that is established.

| Aspect | Analysis |
|---|---|
| **What the output means** | `PASS`: under the approved standard, no event of the defined kinds affected the bridge between E and d. It does **not** mean the bridge is reconciled to d, or that elapsed-time drift (class T) is absent |
| **What it could misleadingly imply** | That `PASS` covers every possible incoherence. It covers only the listed kinds, and treating the list as exhaustive would be a completeness assumption (§6.3) |
| **Evidence needed** | Dated event records for the three kinds, with public availability: dividend declarations with ex-dates and payment dates; acquisition and disposal announcements and closings; changes in claims, eligibility and C6 lines. P-8-style manual records or new acquisition, neither authorized |
| **Missing or conflicting evidence** | A visible defined event → `FAIL`. Otherwise → `UNKNOWN`, until an approved standard is met. Conflicting evidence → `UNKNOWN` |
| **Dependence on QD-6** | **Hard for `PASS`**, the same dependency IS-13Ce and IS-13Cf already have. Without it, BC can give only `FAIL` or `UNKNOWN` |
| **Changes required** | **Methodology:** a new comparison condition, an amendment to the approved comparison conditions, defining the event kinds and windows. **Schema:** event records and BC statuses (D17). **Data:** event-evidence acquisition or P-8 records |

### 5.3 Option 3: reconcile the bridge to d (needs a separate roll-forward proposal)

| Aspect | Analysis |
|---|---|
| **What the output means** | The parameter implied by P_d and a bridge at d: `ND_d` and C6 lines at d, reconstructed from E by event-level flows. Balance sheets exist only at period ends |
| **What it could misleadingly imply** | Reconciled precision, when the reconstruction depends on flow completeness. Unless the operating forecast is re-based to d at the same time: realized operating cash flows are counted twice (X5: 14.6000%), and acquired value is attributed to the old revenue (X4a: 18.6000%). Re-basing must not deduct a price already paid (A.2) |
| **Evidence needed** | Every flow in (E, d] that changes debt, eligible cash, claims or C6 lines, with dates and amounts. The operating cash flow realized in (E, d], to re-base the forecast. For acquisitions, the acquired business's flows |
| **Missing or conflicting evidence** | A missing flow corrupts `ND_d` silently unless completeness is established, so `UNKNOWN` is needed whenever a flow is not established. Conflicts → `UNKNOWN` |
| **Dependence on QD-6** | **Yes.** Completeness of the flows is an absence-of-other-flows claim |
| **Changes required** | **Methodology:** a roll-forward proposal for `NET_DEBT`, claims and C6 lines. It would amend the snapshot-date bridge (IS-9, IS-10, C6 at E) and, through forecast re-basing, interact with SN-C and R-6 (R_0 at E; "do not alter its acquisition spending"). Roll-forward is currently inadmissible without its own proposal. **Schema:** a dated flow ledger. **Data:** intra-period flows, at a granularity not now ingested |

## 6. Recommendation

### 6.1 The smallest coherent policy: Option 2 in its minimal form

**What is proposed:**
- **BCa, BCb and BCc** as in §5.2: `FAIL` on a visible defined event, `UNKNOWN` otherwise until QD-6 is approved, and `PASS` only under an approved standard.
- **No waivers, no materiality threshold, no maximum snapshot age, and no completeness assumption.**
- **Elapsed-time drift (class T)** stays a disclosed limitation through the existing freshness field, unchanged and unresolved.

**Why Option 2:**
- **It removes the known signed biases** of class L and class B, which Option 1 would present as changes in operating expectations.
- **It avoids class O double counting and forecast re-basing,** which Option 3 cannot avoid without changing SN-C and R-6 behaviour.

### 6.2 Coverage and evidence costs (no empirical estimate)

**Today:** BC adds **no new blocking dependency.** Every comparison is already blocked: IS-13Ce and IS-13Cf need QD-6, and real comparisons are blocked by other prerequisites (accounting RFC §21.3). BC would also be `UNKNOWN` for every comparison until QD-6.

**After QD-6:**
- **Coverage.** Every comparison with a visible defined event in its window is refused. For a dividend payer, that includes every comparison whose window contains an ex-date. **How often that happens was not measured,** and this brief does not estimate it.
- **Evidence.** Dated event records of the three kinds must be acquired or recorded. That work is not authorized.

### 6.3 The decisive tradeoff

**Option 1 keeps coverage, but leaves predictable, signed and invisible errors.** A dividend, an acquisition or an eligibility release would be read as a change in operating expectations.

**Option 2 removes those errors by refusal.** It costs evidence, and coverage wherever such events occur.

**Option 3 is the only route to both coverage and coherence.** But it requires a roll-forward proposal together with forecast re-basing; otherwise it double counts.

**The evidence cannot settle the tradeoff.** The completed research measured no financing events. **The exact unresolved choice** is whether to accept refusals for ordinary distributions (Option 2), or to accept their known bias (Option 1) until a dividend-specific reconciliation is separately proposed. Such a reconciliation would be a narrow Option 3 and is **not** proposed here.

**Separate owner decisions this brief does not propose:**
- a materiality threshold;
- an automatic waiver, for example for regular dividends;
- a maximum snapshot age;
- an assumption that the BC event list is complete;
- any roll-forward.

## 7. Acceptance cases (hypothetical; Appendix A.4)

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

## 8. Owner decisions

| # | Decision | Recommendation |
|---|---|---|
| **FD-1** | The option for QD-7 | **Option 2, minimal form (§6.1).** If you prefer Option 1, the limitation's wording must state the signed biases (§5.1) |
| **FD-2** | The defined kinds and windows: BCa (ex-date or uncovered payment in (E, d]), BCb (closed in (E, d], or announced by d and pending at d), BCc (claims, eligibility or C6 change in (E, d]) | Approve as listed. Any addition or narrowing is your choice |
| **FD-3** | Placement: a comparison-only condition alongside IS-9 and IS-10, named under the accounting reasons of O-2, with share events left to IS-13Ce and IS-13Cf | Approve |
| **FD-4** | Neutral classifications (a payable in the bridge at E; swaps between debt and eligible cash) earn no exception unless established | Approve, by analogy with the QD-10 limits |

**Shared dependency:** QD-6 remains unapproved. Without it, BC cannot reach `PASS`.

**Not proposed, each a separate decision:** a materiality threshold, a waiver, a maximum snapshot age, a completeness assumption, and any roll-forward or dividend-specific reconciliation.

**Later, separately authorized, whichever option is chosen:**
- incorporation into the accounting RFC (an amendment to the approved comparison conditions);
- schema (D17);
- event-evidence acquisition or P-8 records;
- implementation and activation.

**What approving FD-1 to FD-4 would not mean:** it would authorize none of the later items, and it would not establish that any real comparison passes.

## Appendix A: Script

**Run from the repository root:** `python3 -I <script>`. Standard library only, synthetic data only.
- **A.1** reconciles the bridge at E and at d before computing any implied margin.
- **A.2** shows the acquisition read on each path.
- **A.3** shows elapsed-time drift.
- **A.4** is an illustrative predicate for the proposed Option 2. It is not production code and not a proof.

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
```
