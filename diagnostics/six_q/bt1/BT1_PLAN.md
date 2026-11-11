# BT-1: point-in-time test of whether the screen adds value (frozen before any BT-1 data)

**Status: frozen when first pushed**, before any BT-1 data is fetched and before any outcome is seen.

**Authority.**
- On 2026-11-10 the owner approved `proposals/BACKTEST_PROPOSAL.md` ("let's do 1-3 inclusive"), adopting Claude's recommended E-1 to E-7:
  - E-1: run it;
  - E-2: a survivorship-free universe built from XBRL frames;
  - E-3: five dates;
  - E-4: 5-year excess total return against `^SP500TR`;
  - E-5: raise the data caps;
  - E-6: apply the D1/D10 fixes identically;
  - E-7: independent review.
- For the price source, the owner chose "Yahoo, cap raised".

This is an evaluation of the **filter**, not of any company. `SHADOW_ONLY`.

## 1. Dates and point-in-time semantics: `RESEARCH_AS_OF(T)`

**T** = 2017-11-10, 2018-11-09, 2019-11-08, 2020-11-10 and 2021-11-10.

At each T:

| Input | Rule |
|---|---|
| Financial facts | companyfacts facts with `filed` ≤ T only. Values "as last reported" mean as last reported **by T** |
| Filings list | Rebuilt from those facts. Each accession gives its form, its filed date, and its report date (the latest period end among its facts) |
| SIC and name | From today's submissions file. SIC rarely changes; this is a stated limitation |
| Price for market value | The first trading day **after** T, using its unadjusted close: Yahoo's split-adjusted close × the splits after that day (from the chart's split events) |
| Inflation deflator | BLS CUSR0000SA0, the average of the 12 months before T, against 2015 |
| Base rates | *The Base Rate Book* (2016), unchanged |

## 2. Universe (survivorship-free)

- **Revenue frames:** CY2016 to CY2020, one per T (the year before T), for `Revenues`, `RevenueFromContractWithCustomerExcludingAssessedTax`, `SalesRevenueNet` and `RevenueFromContractWithCustomerIncludingAssessedTax`. That is 20 requests. A company's revenue is its largest value across these concepts in the frame.
- **Size threshold, in 2015 dollars:** the lowest of $1B, $2B, $3B, $5B and $10B at which the union of companies across the five dates is **at most 700**. This depends only on universe counts, never on outcomes.
- **Excluded:** the owner's excluded companies (by CIK). Financial companies and REITs are excluded inside the screen (SIC 6000–6999 and 6798), as now.
- **Kept:** companies that later delisted or were acquired.

## 3. Screen at each T

SQ-4's `compute4` runs unchanged on the point-in-time inputs, with every fix active, run_date = T. Its accounting gate (latest annual report a 10-K, filed within 15 months of T) applies as now.

**For companies green on both bases**, the UW-1 scenario arithmetic, using the same parameters as UW1_RULES (no text sections):
- **bear:** −3% a year, 7% exit yield;
- **base:** size-class median + 2.5%, 5% exit yield;
- **bull:** upper quartile + 2.5%, 4% exit yield;
- **lopsided on price:** bear > 0 and bull ≥ 15%.

**For lopsided companies:** UW-2's S2 (the bear case from the three-fiscal-year mean of strict owner cash, using the same concepts as of T). "Survivor" means bear > 0 and S2 > 0.

## 4. Outcome

| Item | Rule |
|---|---|
| Ticker | From today's `company_tickers.json` by CIK. No ticker means the outcome is **unknown** |
| Total return | Yahoo daily chart from 2017-01-01 with dividend and split events: adjusted close at T+5y (or 2026-11-10, whichever is earlier, which is exactly 5 years for the 2021 date) ÷ adjusted close on the price day after T |
| Benchmark | `^SP500TR` over the same window |
| Main measure | 5-year excess return (company minus index), with the 3-year excess as a secondary measure |
| A ticker whose chart ends before the window ends | "ended early (last close YYYY-MM-DD)". Shown, not used in the medians |
| No chart at all | **Unknown.** Counted per group, never dropped |

## 5. Groups and report

At each T and pooled across dates:

| Group | Compared with |
|---|---|
| A. Green on both bases | Evaluated companies that are not green |
| B. Lopsided on price | Green but not lopsided |
| C. Survivors | Lopsided but not survivors |
| D. Not screened out (SQ-3's all-checks pass) | Everything else evaluated |

**Per group:** the count, the unknown and ended-early counts, the median 5-year excess return, the 25th and 75th percentiles, the share that beat the index, and the worst five outcomes.

**No statistical-significance claim:** the dates overlap and the samples are small. Every company's row is kept in `bt1_output.json`.

## 6. Checks before results are read

1. **Rebuilt-filings check.** At T = 2026-11-10, `compute4` on the rebuilt filings list (with no fact filter) must reproduce the SQ-4 labels for the SQ-3 close set. Any differences are listed. Results are not read until this check is written out.
2. **Point-in-time unit test.** No fact with `filed` > T reaches `compute4`.

## 7. Data budget

| Source | Cap now | Used |
|---|---|---|
| SEC | 2,400 | 518 |
| Yahoo | 1,300 | 348 |
| BLS | 3 | 2 (one more request, for CPI 2016–2022) |

Everything goes through `sixq_fetch._get`, which applies the excluded list. SEC requests are spaced 0.25 s apart.

## 8. Review

An independent reviewer (a different model) checks BT-1 before its result is shown to the owner as a finding (E-7).

## 9. Limitations, stated before any result

- **Tickers are today's.** Companies that delisted mostly have no Yahoo history, so they are counted as "unknown". If unknowns differ between groups, the comparison is biased, so they are reported per group.
- **Restatements:** the frames used for universe membership take last-filed values. The screen itself uses only facts filed by T.
- **Overlapping 5-year windows:** the five dates are not independent.
- **Yahoo prices** are unofficial and may contain errors.
