# VM-1: valuation methods by company type (frozen before any VM data or result)

**Status: frozen when first pushed.**

**Authority.** On 2026-11-13 the owner approved all five phases of the proposal "valuation by company type" ("approve all phases"):
1. the type recogniser, the cyclical and acquirer adjustments, and working-capital smoothing;
2. a fast-grower method;
3. industry growth and margin benchmarks;
4. banks, insurers and REITs;
5. commodity producers and contract-backed infrastructure.

That is the owner's explicit approval of new evaluation and valuation methodology (CLAUDE.md, change control). The rules below are Claude's. `SHADOW_ONLY`.

The type methods are shown **beside** the existing method. They change no existing label: the six-question labels, "lopsided on price" and stress survival stay as they are. Promotion or replacement is the owner's later decision.

## 1. Inputs at a date T (point in time)

**Facts.** `bt1.pit_cf(companyfacts, T)`: facts filed on or before T. **SIC:** the current submissions file, as BT-1 and AN-2 (a stated approximation).

**Annual series** (10-K facts, 350–380-day periods, as last reported by T; `sixq3.annual_last` and `pick`):

| Item | Concepts |
|---|---|
| Revenue | `sixq3.REV` |
| Operating cash flow | `sixq3.OCF` |
| Capex | `sixq3.capex_pick` |
| Stock pay | `sixq3.SBC` |
| Depreciation and amortisation | `sixq3.DEP` |
| Net income | `NetIncomeLoss`, then `ProfitLoss` |
| Acquisitions | `PaymentsToAcquireBusinessesNetOfCashAcquired` |
| Dividends | `PaymentsOfDividendsCommonStock`, then `PaymentsOfDividends` |

- **FY0** is the latest fiscal year with revenue.
- **Owner cash** for a year = operating cash − capex − stock pay. A year is unknown if any of the three is missing.

**12-month figures.** `recheck_survivors.ttm` for revenue (`sixq3.REV`), operating cash, capex, stock pay and dividends.

**Balances** (the latest instant ≤ T, `an1.latest_instant`):
- equity (`StockholdersEquity`), goodwill, intangibles (`IntangibleAssetsNetExcludingGoodwill`);
- assets, net PP&E (`PropertyPlantAndEquipmentNet`);
- remaining performance obligations (RPO);
- operating lease liabilities (`OperatingLeaseLiability`);
- debt (`an1.debt_total`).

**Price and market value.**
- Price: `bt1.price_after(T)`, the unadjusted close, within 7 days after T, with BT1-AM-3 tickers.
- Shares: the latest `dei:EntityCommonStockSharesOutstanding` filed ≤ T and dated within 400 days. Otherwise, the latest quarterly weighted diluted shares.
- Market value = price × shares.

**Growth base.** Size class from 12-month revenue in 2015 dollars (CPI average at T, as BT-1):
- g_base = (1 + p50/100) × 1.025 − 1;
- g_bull uses the upper quartile instead (UW-1).

## 2. Types (one primary type, first rule that applies)

| # | Type | Rule |
|---|---|---|
| 1 | BANK | SIC 6020–6099 |
| 2 | INSURER | SIC 6300–6411 |
| 3 | REIT | SIC 6798 |
| 4 | OTHER_FINANCIAL | Other SIC 6000–6999: no estimate |
| 5 | UTILITY | SIC 4911, 4920–4925, 4931, 4932, 4939, 4941 |
| 6 | COMMODITY | SIC 1000–1099, 1200–1299, 1311, 1400–1499, 2911 |
| 7 | PRE_REVENUE | 12-month revenue < $50M: no estimate (out of scope) |
| 8 | CONTRACTED_INFRA | RPO ≥ 3 × 12-month revenue **and** (debt + operating leases) ≥ 40% of assets |
| 9 | FAST_GROWER | Revenue CAGR FY−3→FY0 ≥ 20% **and** 12-month owner-cash margin < 10% |
| 10 | CYCLICAL | ≥ 6 fiscal years of revenue within FY−9..FY0, with at least one year-on-year fall of 10% or more |
| 11 | DEFAULT | Everything else |

**ACQUIRER adjustment flag** (types 5–11): acquisitions summed over FY−2..FY0 ≥ 50% of operating cash summed over FY−2..FY0, where that sum is > 0.

## 3. Estimates

Every estimate is a **base-case 10-year yearly return at today's market value**. They are comparable across methods and used only for ranking in the test.

| Code | For | Method |
|---|---|---|
| G0 | Generic (today's method) | `s1.solve_r(12-month owner cash, MV, g_base, 0.05)`. No estimate if owner cash ≤ 0 |
| G1 | Generic with industry growth (phase 3) | As G0, with g = g_ind |
| VM-D | DEFAULT (phase 1, smoothing) | OC* = mean owner-cash margin FY−2..FY0 × 12-month revenue (G0's owner cash if fewer than 3 years); `solve_r(OC*, MV, g_base, 0.05)` |
| VM-Y | CYCLICAL | OC* = median owner-cash margin over the available years in FY−9..FY0 (≥ 6) × 12-month revenue; then as VM-D |
| VM-K | COMMODITY | As VM-Y, needing ≥ 8 years (else VM-D). Reserve-based value is not implemented: reserves are not reliably tagged |
| VM-A | ACQUIRER flag | Subtracts mean acquisitions FY−2..FY0 from the primary method's OC* (VM-D, VM-Y or VM-K) |
| VM-F | FAST_GROWER (phase 2) | See below |
| VM-T | CONTRACTED_INFRA (phase 5) | VM-F, with revenue in years 1–5 at least RPO ÷ 5 a year |
| VM-U | UTILITY (phase 4 family) | r = 12-month dividends ÷ MV + g_rb. g_rb is the net-PP&E CAGR FY−5→FY0 (else FY−3→FY0), limited to 0–10% |
| VM-B | BANK | r = g + (ROTE − g) × TBV ÷ MV, with g = 4%. ROTE is the mean of net income ÷ tangible equity (equity − goodwill − intangibles) over FY−4..FY0, needing ≥ 3 years. TBV is the latest tangible equity |
| VM-I | INSURER | As VM-B, with book equity and ROE |
| VM-R | REIT | r = (12-month operating cash − stock pay) ÷ MV + g, with g = the revenue CAGR FY−3→FY0, limited to 0–5% |

**VM-F in detail** (a 10-year projection):
- **Revenue growth:** year 1 is min(revenue CAGR FY−3→FY0, 50%). It fades linearly to g_target by year 10.
- **Owner-cash margin:** moves linearly from the 12-month margin to m_target by year 10.
- **Value** = the sum of the yearly owner cash discounted at r, plus a year-10 terminal value of owner cash ÷ 0.05. Solve for r in [−50%, +100%] so that value = MV; a result at a bound is recorded as at the bound.
- **Targets:** g_target = g_ind and m_target = m_ind (phase 3). Otherwise the universe medians at T, and for growth the size-class g_base.

**Phase 3 industry benchmarks at T** (2-digit SIC, ≥ 5 companies; otherwise universe medians). Over the T universe's non-financial companies with ≥ $50M of revenue:
- **g_ind:** median revenue CAGR FY−5→FY0;
- **m_ind:** median FY0 owner-cash margin of "mature" companies (CAGR FY−3→FY0 < 10% and FY0 owner cash > 0).

## 4. The accuracy test (point in time, BT-1 dates 2017–2021)

**Universe.** BT-1's universe at T, priced within 7 days after T. Financials and REITs are now included. Excluded companies are never included.

**Outcome.** 5-year excess total return against `^SP500TR` (`bt1.window_return`).

**Metric.** Spearman rank correlation between an estimate and the outcome. Both are made relative to each date's median before ranking (pooled).

**Comparisons**, each with a company-resampled 95% range (2,000 draws, seed 20261113):
- **Paired.** For each type: the type method against G0, on rows where both exist. G1 against G0, and VM-D against G0, on DEFAULT rows.
  - **better:** the difference is above 0 and its range excludes 0;
  - **worse:** the difference is below 0 and its range excludes 0;
  - otherwise **not distinguishable**.
- **Alone,** for types with no G0 (financials, or negative owner cash):
  - **informative:** ρ is above 0 and its range excludes 0;
  - otherwise **not shown to be informative**.

Fewer than 30 company-dates: **too few to judge**. Coverage (the share of rows with an estimate) is reported per method.

**Check.** At each T, the 12-month owner cash computed here is compared with `bt1_screen.json`'s for the companies BT-1 included. The agreement rate is reported. It is a check, not a gate.

## 5. Use

- **UW-B pages** gain a "valuation by type" section: the type, the type estimate beside G0, and the type's test verdict.
- **Today's industry benchmarks** come from the companies on disk (the AN-1 universe), in `vm/bench_<date>.json`.
- **Labels are unchanged.**
- Unit tests use synthetic data. An independent review is offered.
