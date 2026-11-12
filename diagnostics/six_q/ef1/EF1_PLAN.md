# EF-1: index funds and ETFs, looked at through their holdings (frozen before any EF-1 data)

**Status: frozen when first pushed**, before any EF-1 request.

**Authority.** The owner wrote: "…and then assyemtric etfs/index funds. make links for both". The rules are Claude's (Phase 0 §11). `SHADOW_ONLY`. This is not a buy list, not a ranking, and not a validation classification.

## Funds (fixed list)

Open-end funds that file Form N-PORT. Unit-investment-trust ETFs such as SPY and QQQ don't file it, so their open-end equivalents are used:

| Kind | Funds |
|---|---|
| Broad baselines | IVV (S&P 500), RSP (equal-weight S&P 500), QQQM (Nasdaq-100), IWM (Russell 2000), VTV (US large value), USMV (US minimum volatility) |
| Themes from this work | SMH (semiconductors), IGV (software), CIBR (cybersecurity), SKYY (cloud), GRID (smart grid), PAVE (US infrastructure), SRVR (data-centre and digital-infrastructure REITs), XLU (utilities), URA (uranium), COPX (copper miners) |

## Data

| Source | Detail | Requests |
|---|---|---|
| SEC | `company_tickers_mf.json`, the fund ticker → series map | 1 |
| SEC | Per fund: the EDGAR filing list for its series (atom output), then the latest NPORT-P primary XML | about 2 per fund, about 32 in all |
| Yahoo | One 370-day daily chart per fund | 16 |

SEC cap 2,400; Yahoo cap 1,300. A fund whose series can't be found, or whose latest N-PORT can't be read, is reported as such, not guessed.

## Look-through measures (descriptive)

**Holdings matching** (each holding's match method is stored):
- by ticker, where the N-PORT holding carries one;
- otherwise by normalised issuer name against the SEC names of companies we have screened.

**Screen results used:** IN-1 Part A (the BT-1 universe today), SQ-4 (the AI set, BS-1, TTAN), CL-1 and CK-1. Where a company appears in more than one, the latest pass is used: CL-1/CK-1, then IN-1 Part A, then SQ-4.

**Per fund:**
- **Reset:** close ÷ 370-day high close.
- **Concentration:** the top-10 holdings' share of net assets.
- **Coverage:** the share of the fund's equity weight in companies the screen evaluated. Weight that is not screened is broken out: financials, REITs, excluded companies (MSFT, V, AXP and CRM: never researched, weight shown only), foreign or unmatched holdings, and "not evaluable".
- **Price-needs mix:** among covered weight, the share whose price needs common, above-average, rare or exceptional growth, or can't be priced (strict basis).
- **Look-through spare-cash yield:** the weighted average of each covered holding's strict owner cash ÷ market value, with negatives included. Its inverse is shown as "price ÷ spare cash".
- **Shortlist weight:** the share in companies lopsided on price, and in survivors of both stress tests (where underwritten).

## Page

- Grouped as above, alphabetical within each group.
- No new labels or thresholds.
- Low coverage is stated next to every number it affects.
- The page restates BT-1's reviewed finding (the screen's groups showed no consistent edge) and the index baseline.
