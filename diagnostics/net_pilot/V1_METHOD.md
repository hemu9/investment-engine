# NET pilot — NET-2 valuation method V1 and frozen assumptions

**Status:** frozen when first pushed on `research/net-pilot`, **before any Cloudflare value, return or sensitivity was computed.** Only synthetic tests had run. Every parameter below is fixed here, and a change is a new, separately pushed file that names this one.

**Authority.** On 2026-11-07 the owner wrote: "ill trust you to figure what they use and apply it to this case". That followed a request to "use what they use" for Ackman, Armitage and Hohn. This is read as the owner's explicit approval for Claude to choose and apply a valuation method **to the Cloudflare case only**. The method is Claude's choice and revisable. It is **not** P2, not `methodology_v2.5` and not S2. Its outputs are `SHADOW_ONLY` and feed nothing.

## 1. The approved P2 contract applied to Cloudflare: O-4

P2's per-share return needs IS-1 to IS-18 all `PASS` (accounting RFC §5.1, O-3). On the NET-1 evidence:

| Condition | Status | Reason |
|---|---|---|
| IS-3 (taxable income equals book income, positive, no NOLs) | `FAIL` | GAAP pre-tax losses every year from FY19 to FY25; deferred taxes are tagged |
| IS-5 (no lease or financing-like items in OCF) | `FAIL` | Operating-lease payments are in OCF (`OperatingLeaseLiability…`) |
| IS-6 (investing = capex and acquisitions only) | `FAIL` | Purchases and maturities of available-for-sale securities (Q-release cash-flow statement) |
| IS-11 (no awards or dilutive instruments outstanding) | `FAIL` | 26,492 thousand potential shares at 2026-09-30 (Q47) |
| IS-12 (single class) | `FAIL` | Class A and Class B (Q27, Q28, Q34) |
| IS-17 (no shares issued for cash) | `FAIL` as history; a projection would have to assume ESPP and option-exercise issuance away | ESPP proceeds and option exercises (Q-release) |
| IS-1, IS-2, IS-4, IS-7 to IS-10, IS-13 to IS-16, IS-18 | `UNKNOWN` | No authorized record or branch exists |

**P2 outcome: O-4 `INSUFFICIENT_EVIDENCE`.** No P2 value exists for Cloudflare. V1 below is a separate, owner-delegated case method, and its results are never labelled P2.

## 2. What the three investors' public approach reduces to

Sources: secondary summaries of interviews and letters (`docs/research_dossiers/cloudflare-net-pilot/v002.md` §13). No investor's model is published.
1. **Quality first.** Hohn does not look at valuation until he is convinced the barriers to entry will last. Armitage stresses pricing power. Ackman wants simple, predictable, free-cash-flow-generative businesses.
2. **Value is long-run free cash flow per share, compounded.** Growth in per-share earnings power matters more than the entry multiple, which still matters (Ackman, Hohn).
3. **Expressed as an expected annualized return** on today's price over a multi-year hold, with the result reported as an IRR (Ackman).

**V1 implements 2 and 3.** For 1, NET-1 found the moat hypotheses **not established**, so every V1 result is conditional on them, and a strict reading of Hohn's practice would stop before valuation.

V1 also follows two approved principles:
- D3: SBC is a shareholder cost, charged through dilution or an equivalent consistent treatment, never both;
- D4: 3- and 5-year annualized returns, an exit FCF yield, and no double counting of buybacks, dilution or cash.

## 3. Method V1 (exact rules)

**Valuation point.**
- d = 2026-11-06 close, with P0 = 268.75 USD (Yahoo, `r1_event.json`; D14 limitations; not authoritative).
- The balance-sheet anchor is 2026-09-30, the latest reported period. The 37-day gap is disclosed, and the flows from 2026-10-01 are projected.

**Claims at the anchor:**
- **Liquidity:** cash, cash equivalents and available-for-sale securities, USD 5,128.7M (Q20), all treated as cash-like. This deviates from IS-9 and IS-10, which govern comparisons only.
- **Convertible notes** (Q15–Q17, Q36, Q37, Q49, Q50):

  | Notes | Principal | Conversion price K | Cap | Conversion shares n_c | Capped-call shares n_cc | Maturity |
  |---|---|---|---|---|---|---|
  | 2030 | USD 2,000.0M | 247.67 | 469.73 | 8.075M | 8.075M, **assumed** (coverage not stated in the passages read) | 2030-06-15 |
  | 2031 | USD 2,500.0M | 496.94 | 854.12 | 5.031M | 5.0M | 2031-08-15 |

  Principal is repaid in cash at maturity: stated intent for the 2031 Notes, **assumed** for the 2030 Notes. Value above K is settled in shares, offset by the capped calls up to the cap. A note outstanding at the horizon is treated as settled at the horizon price. A note that matured inside the horizon has its conversion excess evaluated at the horizon price, **an approximation**: the price at maturity is not modelled.
- **Shares, S0 = 371.119M, held constant:**
  - 358.240M Class A plus Class B outstanding (Q28, Q34);
  - 8.987M RSUs and PSUs outstanding (Q47);
  - options by the treasury method at P0: 4.320M (Q47) × (1 − 31.56/268.75) = 3.813M, using the FY2025 weighted-average exercise price (an XBRL fact at 2025-12-31; the date mismatch is disclosed);
  - 0.079M ESPP shares (Q47).
- **Existing awards** are in S0, so their unrecognized expense (USD 1,122.3M plus 104.0M; Q48, Q54) is **not** charged again.
- **Operating leases** are an operating cost inside OCF, not a separate claim.

**Flows, by fiscal year.** FY2026 covers Q4 only (from 2026-10-01); FY2027 to FY2031 are full years; FY2032 is year N+1 for the 5-year horizon, and FY2030 is N+1 for the 3-year horizon.
- **Revenue:** FY2026 Q4 R = 845.5 (guidance midpoint, a company forecast, not a fact). FY2027 onwards: R_t = R_{t−1}·(1 + g_t), with FY2027 grown from the FY2026 full-year guidance midpoint of 2,963.5 (Q21).
- **Pre-SBC operating FCF margin p_t:** (OCF − cash interest received − purchases of property and equipment − capitalized internal-use software) ÷ R, after cash taxes. FY2026 is 11%, anchored on 9M26 excluding restructuring cash (11.17%). It moves linearly to p_T in FY2031 and holds at p_T in FY2032.
- **SBC cost s_t:** the economic cost of **future** grants ÷ R. FY2026 is 25%, anchored on net grant value ÷ revenue of 24.96%, 30.94% and 25.73% in 2023 to 2025 (Q46). It moves linearly to s_T in FY2031 and holds at s_T in FY2032.
- **Owner FCF:** owner FCF_t = R_t·(p_t − s_t). Charging s_t as a cost with S0 held constant is equivalent to buying back, at fair value, the shares granted. This is an assumption like IS-18f, never an observed fact.
- **Cash:** Cash_t = Cash_{t−1}·(1 + i·f_t) + owner FCF_t − principal repaid_t, with i = 3.0% and no tax (NOL position assumed). i is anchored on 9M26 cash interest of 109.0 (Q51 − Q52), about 3.2% annualized. f_t = 0.25 for FY2026 and 1 otherwise. Acquisitions are zero.

**Terminal at N** (the end of FY N):
- TV_N = owner FCF_{N+1} ÷ y_post.
- If owner FCF_{N+1} ≤ 0, the result is `NOT_EVALUABLE`, never a number.
- Equity at N: E_N = TV_N + Cash_N − principal outstanding at N.

**Per-share value:** V_N solves V·S0 + D(V) = E_N, where D(V) = Σ_notes [n_c·max(0, V − K) − n_cc·max(0, min(V, cap) − K)]. It is solved by bisection to a relative tolerance of 1e−12.

**Return:** IRR = (V_N ÷ P0)^(1/τ) − 1, where τ = actual days from 2026-11-06 to the end of FY N, ÷ 365.25. That gives 3.15 years for the 3-year horizon (N = FY2029) and 5.15 for the 5-year horizon (N = FY2031). There are no dividends.

**Arithmetic:** floats throughout. The valuation's arithmetic is not exact, as is true of the repository's valuation arithmetic generally (N2).

**The 5-year horizon is primary.** At 3 years the margins have not reached p_T and s_T, so exit yields applied to immature FCF give low or `NOT_EVALUABLE` results. That is reported, not adjusted.

## 4. Frozen scenario assumptions (Claude's judgment, labelled; not calibrated)

| Parameter | Bear | Base | Bull | Evidence anchor (NET-1) |
|---|---|---|---|---|
| g, FY2027 to FY2032 | 22, 18, 14, 11, 9, 8% | 30, 26, 22, 19, 16, 14% | 35, 31, 27, 23, 20, 18% | FY26 guide +36.7%; Q3'26 +39%; cRPO +37%; RPO +34.24%; DBNR 122%; FY23 to FY25 growth 28.8–33.0% |
| p_T (FY2031) | 21% | 27% | 32% | pre-SBC operating FCF margin of 6.0% (9M25) and 11.2% (9M26 excluding restructuring); property and equipment purchases at 8.8–15.1% of revenue (FY19 to FY25). No mature-peer data was collected |
| s_T (FY2031) | 18% | 15% | 12% | net grant value of 25.0–30.9% of revenue (2023 to 2025); 2026 cuts (Q01, Q03). No peer data was collected |
| y_post (exit yield on owner FCF after SBC) | 6.0% | 4.0% | 3.0% | None collected. Pure judgment; the sensitivity covers 2.5–7.0% |
| Implied owner margin at FY2031 (p_T − s_T) | 3% | 12% | 20% | — |

**Scenario weights:** none. A probability-weighted return is not defensible on this evidence (D5), so none is computed.

## 5. Outputs

- The three scenarios at the 3- and 5-year horizons: V_N, IRR, E_N, TV_N, Cash_N, and the convertible dilution D(V_N).
- **Grid A:** the 5-year IRR over y_post ∈ {2.5, 3, 3.5, 4, 5, 6, 7}% × owner margin m_T ∈ {0, 3, 6, 9, 12, 15, 18, 21, 24}%, at base growth (p_T = s_T,base + m_T).
- **Grid B:** the 5-year IRR over a constant FY2027–FY2032 growth rate ∈ {10, 15, 20, 25, 30, 35}% × m_T, at base y_post.
- **What must be true:** under base growth and base y_post, the m_T that gives a 5-year IRR of 0%, 8%, 10% and 12%; and under base p_T, s_T and y_post, the constant growth rate that does.

None of these is a recommendation, a review zone, a lane, or an input to any other component.
