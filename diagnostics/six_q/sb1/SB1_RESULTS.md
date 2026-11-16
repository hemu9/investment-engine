# SB-1 results: when the market turns against a strong company, is that a buying opportunity?

**Plan:** `SB1_PLAN.md`, owner-approved as recommended and frozen at 2e2c188. The code and unit tests were committed at 6f2ffa9, before any outcome was joined.

**Code and outputs:**
- `sb1.py`, `test_sb1.py` (6 tests);
- `sb1_checks.json`, written before outcomes were joined;
- `sb1_report.json` and `sb1_rows.json`;
- POST HOC: `sb1_posthoc.py` and `sb1_posthoc.json`.

No requests were made. `SHADOW_ONLY`: this evaluates an idea, not any company.

**Groups:**
- **H1, the target:** strong (QV-1's accounting score, top third) **and** out of favour (12-month return in the bottom third that date);
- **H2:** strong and in favour (top third);
- **H3:** weak and out of favour;
- **H5:** everyone with a sentiment score.

**Returns:** 5-year total return minus that date's median company, in percentage points. The typical company returned +39% to +66% over five years, depending on the date.

## Verdict by the pre-set criteria: **Evidence for, narrowly**

| Criterion | Result | Met? |
|---|---|---|
| 1. H1's median (each company once) above 0 and above H2's | H1 **+17.1** vs H2 **+12.0** (everyone: −5.4) | Yes |
| 2. H1 above its date's median at ≥ 3 of 4 dates | 3 of 4 (+27.1, **−5.7**, +6.1, +10.5) | Yes, with no date to spare |
| 3. More than half of H1 above its date's median | 55.7% (44 of 79) | Yes, but close to a coin flip |
| 4. At least 20 distinct H1 companies | 79 | Yes |

Coverage was 99–100% of evaluated companies at every primary date (the plan required ≥ 60%).

## How to read it: quality did the work; "out of favour" added nothing measurable

These checks were all added after the results were seen; none is a criterion. Each one, except the 2017 row, points the same way.

**1. Shuffle test (P1).** Within each date, the "out of favour" labels were shuffled at random among strong companies, 5,000 times.
- A random third of strong companies did **as well as H1 (+17.1) in 24%** of shuffles.
- The gap between out-of-favour and in-favour was **at least the observed +5.1 in 39%** of shuffles.

Among strong companies, knowing that the market had turned against one told you nothing reliable about its next five years.

**2. H1 against H2 depends on how you count.**
- Counting every row instead of each company once, H2 is ahead: **+19.1 vs +15.2**.
- By date, H1 beat H2 at 2 of 4 dates: 2018 and 2020 yes, 2019 and 2021 no.

**3. Survivorship can flip it (P3).** 29 strong companies have no price history today, so they are in no group.
- Some were taken over, usually at a premium: Celgene, Cerner, Activision, Express Scripts, Monsanto, Raytheon, VMware and Whole Foods.
- Some failed or fell hard: Bed Bath & Beyond (the "20230930-DK-Butterfly-1" entity), Big Lots ("FORMER BL STORES"), Walgreens and Spirit AeroSystems.
- Some are subsidiary filers or never traded: Publix, Warner Media LLC, TWDC Enterprises 18 and DISH DBS.
- Why each one stopped trading is general knowledge, not checked here.
- In the worst case, **4** added bad outcomes put H1 at or below H2 (criterion 1), and **9** would bring H1 to no more than half above the median (criterion 3).
- The failed retailers are the kind of strong-on-paper, out-of-favour company H1 is made of.

**4. In 2021, "out of favour" included risers (P2).** The S&P 500 total return was +33.0% in the 12 months to 2021-11-10 (stored chart), so the bottom third included stocks that went up: 31 of H1's rows had positive 12-month returns.
- Keeping only stocks that actually fell: 65 companies, +18.4, 58% above the median.
- 2019 is still negative (−5.7).

**5. Other variants (pre-registered, labelled):**

| Group | Each company once | Notes |
|---|---|---|
| H1F (also: revenue not down, owner cash positive) | +20.1, 55% above | By date +42.3, −8.6, −9.1, +8.3: only 2 of 4 dates above |
| Drawdown variant (≥ 30% below the 52-week high) | +25.2, 53% above | 19 companies; by date +61.8, +35.1, −77.3, −77.0 |
| 2017 (10-month look-back) | H1 +1.9 vs H2 +15.5 | Against the idea at that date |
| 1-year horizon | H1 +2.7, H2 −0.5, H3 −0.9 | No momentum penalty for strong-and-hated in this sample |
| 3-year horizon | H1 +7.6, H2 +5.7, H3 +3.1 | |
| Against the S&P 500 total return | H1 −23.1, H2 −23.0, everyone −32.2 | Every group trailed the index (index concentration, as BT-1) |

## What does hold up

**Among out-of-favour companies, the strong beat the weak:**

| | Strong (H1) | Weak (H3) |
|---|---|---|
| Primary | +17.1 | +4.7 |
| Ranked within industries | **+18.4** | **−6.6** |

Ranked within industries, strong-and-out-of-favour beat the date median at **all 4 dates**: +22.7, +4.1, +21.3, +10.5. Unlike QV-1's valuation-based test, the industry version did not erase the edge here.

**Strong companies did better than the typical company whether in favour or not:** H1 +17.1, H2 +12.0, everyone −5.4. The middle sentiment third (H2m, +2.6) is the odd one out. That looks like noise rather than a pattern.

## Answer to the owner's claim

> "When sentiment is mostly bad on a high-quality company, this is likely a buy opportunity."

- **Partly supported.** In this data, strong companies the market had turned against beat the typical company by about 17 points over five years (roughly 2 points a year). They did better than weak companies the market had turned against.
- **"Out of favour" did not add anything.** A strong company did about as well whether the market loved it or hated it, and the shuffle test cannot tell H1 from a random third of strong companies.
- **"Likely" is too strong.** 56% of H1 companies beat the typical company, close to a coin flip. As few as four missing failures would undo the edge over H2.

**Practical reading:** bad sentiment is **not a reason to avoid** a high-quality company. The test found no momentum penalty at one or five years. But bad sentiment is **not, by itself, a reason to buy**. The work is in establishing the quality (the QD-1 dossier) and the price (UW-B), not in the sentiment.

## Consequences

1. **No RFC is proposed.** The verdict passed narrowly, and the post hoc checks show the out-of-favour label carries no measurable information here. The plan requires an independent review before anything is proposed for adoption. I do not recommend spending a review on this result.
2. **The watchlist and pages stay as they are.** No sentiment flag is added.
3. **The open gap is survivorship.** Closing it would need outcomes for the 29 missing companies (takeover prices from 8-K filings, failure dates) and their prices at each date, which Yahoo does not keep for delisted tickers. That is not cheap with the current sources, so it is not proposed.

## Limits

- One regime: 2018–2026, dominated by large asset-light winners.
- Four overlapping dates; no statistical significance is claimed.
- Quality is QV-1's untuned accounting score. It rated Boeing, Kohl's, Macy's and JetBlue "strong" at some dates.
- Price is only a proxy for sentiment: no news, analyst or short-interest data was used.
