# SB-1: when the market turns against a strong company, is that a buying opportunity? (FROZEN 2026-11-16, before any outcome)

**Status: FROZEN.** The owner approved it on 2026-11-16 ("Approve as recommended"): bottom-third 12-month return; 5-year primary horizon; H1 the target; minimum 20. Before freezing, only coverage counts and group sizes had been computed (§6). No return after any date had been read.

`SHADOW_ONLY`: this evaluates an idea, not any company.

**Authority.** On 2026-11-16 the owner wrote: "when sentiment is mostly bad on a high quality company then this is likely a buy opportunity. lets investigate this". This is an evaluation study, so running it needs the owner's approval of this plan. **Adopting** anything from it, such as a watchlist flag or a change to what surfaces, would be a separate Method Change RFC or explicit approval (CLAUDE.md, Change control). A good result authorizes nothing by itself.

## 0. What is already known (stated before any result)

**Our own evidence.** QV-1 (699a935) tested a related idea on the same companies and dates. It found **no evidence** that strong companies *priced as if average* beat strong companies priced for success (+7.1 vs +13.0 points). QV-1 measured "out of favour" by **valuation**. SB-1 measures it by **what the price did**, which is closer to "sentiment". QV-1's results are known; this split of the data has not been computed.

**Published evidence** (general knowledge, not re-checked here):
- **Momentum:** stocks that fell over the past year have, on average, kept trailing for several months to a year (Jegadeesh and Titman, 1993).
- **Long-term reversal:** stocks that fell over 3–5 years have, on average, later done better (De Bondt and Thaler, 1985).

So the idea runs against momentum at short horizons and may line up with reversal at long ones. The test reports both horizons.

**Data limits.** No free historical source of news, analyst or short-interest sentiment is on disk. The test uses the price, the market's own verdict, as the measure of sentiment. Price is only a proxy: a falling price can mean bad sentiment or a genuinely worse business. Group H1F (§2) tries to separate the two.

**Point in time:** `RESEARCH_AS_OF(T)`, as BT-1 and QV-1.
- Accounting from facts filed on or before T.
- Sentiment from closing prices on or before T.
- Entry at the first trading day after T.

## 1. Inputs (all stored, no new requests)

**Universe and dates.** BT-1's evaluated companies ("included") at T = 2018-11-09, 2019-11-08, 2020-11-10 and 2021-11-10.
- 2017-11-10 is not a primary date. Stored prices start on 2017-01-03, so no 12-month look-back exists. It appears only in a labelled robustness row, with the 10-month window it has.

**Quality.** QV-1's strength tier at each T, unchanged (frozen 1c1e7c0): thirds of the mean percentile rank of five measures, all from accounting only.
- M1 cash return on assets;
- M2 worst owner-cash margin year;
- M3 worst revenue year;
- M4 balance sheet;
- M5 dilution.

**Sentiment (primary).** Trailing 12-month total return to T, from adjusted closes. A company is **out of favour** if it is in the bottom third of that date's evaluated companies, and **in favour** if it is in the top third.
- Ranking against the same date's companies removes market-wide moves (for example the late-2018 sell-off). What remains is the market turning against that company.
- A company needs a close within 10 days of T − 365 days; otherwise it has no sentiment score, and it is counted.

**Outcomes.**
- **Primary:** the 5-year total return from BT-1's rows, minus that date's median evaluated company (as QV-1).
- **Secondary:** 1-year and 3-year returns, computed the same way from the stored charts (BT-1's `window_return`), and the 5-year return against `^SP500TR`.

## 2. Groups

| Group | Definition |
|---|---|
| **H1, the target** | Strong **and** out of favour |
| H2 | Strong **and** in favour |
| H2m | Strong, middle third of sentiment |
| H3 | Weak **and** out of favour (the "falling knife") |
| H1F (secondary) | H1 **and** fundamentals intact: the latest annual revenue filed by T is at least the prior year's, and the latest annual owner cash is positive. "The price fell but the business did not." |
| H5 | Everyone evaluated with a sentiment score |

**Each company once:** a company's first (earliest) qualifying date, as QV-1.

## 3. What counts as evidence (fixed now)

**"Evidence for"** requires all of these:
1. H1's median relative 5-year return (each company once) is above 0 (it beat the typical company) **and** above H2's;
2. H1 beats its date's median at **at least 3 of the 4** dates;
3. **More than half** of H1's companies beat their date's median. This tests the "likely" in the owner's claim;
4. H1 has **at least 20** distinct companies.

**"Evidence against"** (the momentum reading): H1's median (once) is below 0 **and** below H2's, **and** H1 is below its date's median at **at least 3 of the 4** dates.

**"Inconclusive":** fewer than 20 distinct H1 companies.

**"No evidence":** anything else (mixed).

**No statistical-significance claim:** the windows overlap and there are only four dates.

**Reported, labelled, never criteria:**
- H3 against H1: does quality matter among the hated?
- H1F against H1: does "business intact" help?
- every row instead of each company once;
- 1- and 3-year horizons;
- against the index;
- **drawdown variant:** 30% or more below the 52-week high at T, in place of the bottom third;
- **sector-relative variant:** trailing return ranked within SIC divisions (QV-1 found an industry effect);
- **2017** with its 10-month window;
- counts of companies that ended early (taken over or delisted) in each group.

## 4. Checks before any outcome is joined

1. **Unit tests on synthetic data:** sentiment uses no close after T; thirds are cut at that date; the H1/H2/H3 rules hold.
2. **Coverage per date** (sentiment scored / evaluated). The study stops and reports if any primary date is below 60%.
3. **Group sizes per date**, written out before outcomes are joined.
4. **An independent review** before anything is proposed for adoption.

## 5. Known limits (stated before any result)

- **Survivorship. This favours the idea.** BT-1's 13–23% of companies with no ticker today have no prices, so no sentiment and no outcome. Companies that fell and then died are more likely to be missing, so H1 and H3 outcomes are flattered. A "no evidence" or "evidence against" result is therefore sturdier than an "evidence for".
- **Price is not sentiment.** A falling price can be right. H1F is a partial check.
- **One regime, four dates.** The 2018–2026 windows were dominated by large asset-light winners (QV-1, BT-1).
- **Quality is one untuned definition** (QV-1's). A failure tests this definition, not quality in general.

## 6. Feasibility, computed before approval (counts only, no outcomes)

| Date | Evaluated | With 12-month sentiment | Strong with sentiment | H1 | H3 |
|---|---|---|---|---|---|
| 2017-11-10 | 239 | 0 (prices start 2017-01-03) | — | — | — |
| 2018-11-09 | 251 | 248 | 91 | 23 | 33 |
| 2019-11-08 | 319 | 316 | 95 | 23 | 30 |
| 2020-11-10 | 334 | 331 | 118 | 28 | 46 |
| 2021-11-10 | 325 | 325 | 111 | 37 | 30 |

**Cost:** 0 SEC and 0 Yahoo requests. Everything needed is on disk.

## 7. Choices the owner can change before freezing

| Choice | Recommended | Alternatives |
|---|---|---|
| Sentiment measure | Bottom third of 12-month return at that date | 30% or more below the 52-week high (absolute; includes market-wide falls) |
| Primary horizon | 5 years (the owner's holding horizon) | 1 year (the momentum horizon) |
| Target group | H1 (strong and out of favour) | H1F (also requires the business to be intact): closer to "sentiment, not fundamentals", but smaller |
| Minimum H1 size | 20 | 15 or 30 |
