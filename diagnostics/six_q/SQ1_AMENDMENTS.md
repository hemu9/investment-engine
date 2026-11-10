# SQ-1 amendments (post-freeze)

The rules in `SQ1_RULES.md` were frozen at commit `3745455`, pushed 2026-11-10T04:57:50Z by GitHub's server record. Every change after that is listed here. For each: what changed, why, whether any company data had been seen when it was made, and which results it affects.

**AM-1 (plumbing; no rule change).** `sixq_fetch._get` now records a network exception, such as a timeout, as a manifest row with HTTP status 0, instead of crashing without a record.
- **Why:** the first FRED request timed out after 120 s and left no manifest entry.
- **Data seen:** none from this request. Only SEC `company_tickers.json` had been fetched.
- **Affects:** nothing computed. The first FRED timeout, before AM-1, has no manifest row. The second has one, with status 0.

**AM-2 (data source; the definition is unchanged).** B-5's inflation series now comes from the BLS public API, series CUSR0000SA0, instead of FRED's CPIAUCSL CSV.
- **What CUSR0000SA0 is:** CPI-U, all items, US city average, seasonally adjusted. FRED republishes this same BLS series as CPIAUCSL.
- **How it was fetched:** BLS cap 2. One request for 2015, one for the latest three years. The deflator formula is unchanged: the 2015 mean ÷ the mean of the latest 12 months.
- **Why:** both FRED requests timed out (HTTP status 0 in the manifest), so the FRED cap of 2 is exhausted.
- **Data seen when made:** SEC submissions and companyfacts had been downloaded but not parsed or computed on. No price had been fetched and no result computed.
- **Missing months:** BLS publishes October 2025 as "-", "Data unavailable due to the 2025 lapse in appropriations". "Latest 12 monthly values" is applied as the latest 12 **published** values, and the skipped month is recorded in the output.
- **Affects:** only each company's size class (C-3).

**AM-3 (concept list; post-data).** CAPEX (B-3) gains two concepts after the list above: PaymentsToAcquireOtherPropertyPlantAndEquipment and PaymentsToAcquireOtherProductiveAssets.
- **Why:** the first run left 8 companies `NOT_EVALUABLE` for a missing capex or SBC concept. Their FY0 10-K facts showed these standard capex concepts for three of them: ADP, LLY and ROP.
- **Not changed:** ABNB, APP and VEEV tag no standard capex concept, and HEI and MELI no standard SBC concept. All five stay `NOT_EVALUABLE`; no substitute is guessed.
- **Data seen when made:** the companies' tagged concepts, and the first run's results for other companies. No result had been computed for ADP, LLY or ROP.
- **Affects:** ADP, LLY and ROP. They are labelled "included by AM-3" in the results.

**AM-4 (bug fix; implements B-2 as written).** `ytd_pair` took the first matching duration window, which is 3 months, where B-2 defines year-to-date.
- **What went wrong:** for a Q2 or Q3 10-Q, an income-statement item such as revenue came from the 3-month column, while cash-flow items (reported year-to-date only) came from the year-to-date column. The TTM mixed periods.
- **Found by** the NET sanity check against dossier v004. TTM revenue came out at 2,388.4 against 2,732.8 (FY2025 + 9M2026 − 9M2025).
- **Fix:** take the longest matching window, which is the 10-Q's year-to-date.
- **Data seen when made:** first-run results for all companies.
- **Affects:** every company on the TTM basis. Revenue drives the size class and the owner-cash margin, and SBC is affected where its concept has quarterly values.

**AM-5 (data-quality guard; post-data).** A diluted share count below 100,000 is treated as implausible for these issuers, and the company is `NOT_EVALUABLE`, with no correction guessed.
- **Why:** McDonald's companyfacts gives WeightedAverageNumberOfDilutedSharesOutstanding as 708.3, while its cover-page count is 705,784,744. Every quarter is tagged on the same millions scale. The first run gave a market value of $0.2M.
- **Data seen when made:** first-run results.
- **Affects:** MCD.

**AM-6 (presentation only).** `SIXQ_RESULTS.md` labels the AM-3 companies and points readers to `SIXQ_READING.md`. No value or verdict changes.

**Reruns.** `sixq.py` run twice in a row gives a byte-identical `sixq_output.json`.
