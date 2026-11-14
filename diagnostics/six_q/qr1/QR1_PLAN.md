# QR-1: quality rebound screen ("great business priced as if broken"), tested at past lows (frozen before any QR-1 data or result)

**Status: frozen when first pushed.**

**Authority.** On 2026-11-13 the owner asked how to find opportunities like Meta and Google after their lows. Claude proposed five tests and a point-in-time check; the owner answered "sure". This is a new screen and evaluation (CLAUDE.md change control, approved). The rules are Claude's. `SHADOW_ONLY`. A pass is a reason to research, not a buy signal, and not a `VALIDATED_ASYMMETRY` classification.

## Universe and dates

- **Universe:** BT-1's union of large companies, chosen on 2016–2020 revenue so it includes later failures. Excluded companies and financials/REITs (SIC 6000–6999) are left out.
- **Prices:** BT-1 charts on disk (to 2026-11-10), with BT1-AM-3 tickers. A company needs a price within 7 days after T.
- **Dates:**
  - T1 = 2020-03-23, the COVID low;
  - T2 = 2022-11-10, near the 2022 lows;
  - T3 = 2026-11-10, today, the last close in the charts.
- **Facts:** `bt1.pit_cf(companyfacts, T)`, filed on or before T. Inputs come from `vm.metrics` (VM-1, VM-AM-1).

## Definitions at T

| Term | Definition |
|---|---|
| Normal margin | Median annual owner-cash margin over FY−6..FY−1, the six fiscal years **before** the latest. Needs at least 5 |
| Normal owner cash | Normal margin × 12-month revenue |
| Market value | Price after T (unadjusted) × the latest quarterly weighted diluted shares, restated for clean splits after that quarter (FX-1 D24 rule) |

## The five tests

| # | Test | Rule |
|---|---|---|
| Q1 | Quality record | Normal margin ≥ 15% **and** revenue CAGR over FY−6→FY−1 ≥ 5% a year (at least a 4-year span) |
| Q2 | A fixable fear, not a collapsing business | 12-month revenue ≥ 90% of its highest fiscal-year revenue in FY−6..FY0 |
| Q3 | Priced for decline | The owner-cash growth that gives a 10% yearly return at a 5% exit yield, on normal owner cash (`sixq.solve_g`), is 0% or lower, **and** the adjusted close at T is at least 30% below its highest adjusted close in the 3 years before T |
| Q4 | Evidence the company is acting, or the turn is showing | 12-month buybacks (`PaymentsForRepurchaseOfCommonStock`, 12-month window equal to operating cash's) ≥ 3% of market value, **or** the latest quarter's operating margin is above the same quarter a year earlier |
| Q5 | Strength to wait | Net debt (debt − cash − short-term investments) ≤ 2 × normal owner cash |

**Pass** = all five.

## Outcomes and reporting (T1, T2)

- **Outcome:** total return from the price day to 2026-11-10, minus `^SP500TR` over the same window, using adjusted closes. 3-year results are also reported.
- **Every passer is listed by name, with its outcome.** Failures are not hidden.
- **Also reported:**
  - the median excess return of passers against all priced non-financial companies at the same date;
  - whether META and GOOGL passed, and if not, which test they failed.
- **No significance is claimed.** The samples are small, and survivorship applies: companies with no current ticker cannot be priced.

At T3 (today), the passers are listed with their test values. Candidates that are not already in the catalog get a UW-B page.
