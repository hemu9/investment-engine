# Review 3, Part 3: BT-1, the point-in-time test of the screen (commit 10a6368)

Independent review, 2026-11-11. Frozen copy `review3/tree_bt1/`. My rerun is in `review3/bt1_run/`; scripts are `review3/scripts/bt1_rerun.py`, `bt1_recompute.py` and `bt1_hand.py`. Nothing in `tree_bt1/` was written.

## Verdict

**Is the draft's headline sound enough to show the owner as a finding?**

| Part of the headline | Sound? |
|---|---|
| "No group shows a consistent edge" | **Yes, as a description of this sample**, once the limits below are added. The arithmetic reproduces exactly. It is evidence that the test found no edge. It is not evidence that there is none |
| "The stress-test survivors did worse than the lopsided companies that failed" | **No, not as worded.** The sign reverses under two ordinary cuts of the same data (M2). The supportable statement is: no evidence that the second stress test picked better outcomes |

No CRITICAL finding: nothing I found reverses "no consistent edge". Three MAJOR findings should be fixed or stated before the draft becomes a finding.

**Answers to the six questions**

| # | Answer |
|---|---|
| 1. Point-in-time | Facts and filings: clean. In my rerun of all 2,785 company-dates, no fact or filing dated after T reached `compute4`. **The price leaks** for 13 rows (M1). The CPI average uses one month not yet published at 4 of 5 dates (m1). SIC is today's (stated in the plan) |
| 2. Follows the plan? | Yes for the ladder, groups, windows and benchmark. Two gaps: no guard for a chart that starts after T (M1), and unknowns are counted per date, not per group (m2) |
| 3. Survivorship | Described correctly, but understated. Three known bankruptcies are in the sample scored as gains or as zero (M1) |
| 4. Early-date coverage | Described correctly. A larger effect on the same dates is not mentioned (M3) |
| 5. Recomputation | Exact match on every row and every pooled median |
| 6. Overclaiming | One overclaim (M2). No buy or sell wording |

## Findings

### CRITICAL

None.

### MAJOR

**M1. A price from years after T is used when the ticker's chart starts late. Three bankruptcies are scored as survivors with good outcomes.**
- Where: `bt1/bt1.py:205-214` (`price_after` takes the first row after T with no upper limit); `bt1.py:341-350` (the outcome window then starts on that late day); `bt1.py:135-140` (the first ticker listed for a CIK, which is sometimes not the common share).
- Evidence: 13 of 1,467 rows have a price day more than five days after T.

  | Ticker | Dates T | Price day used | What it is | Stored 5-year excess |
  |---|---|---|---|---|
  | HTZWW | 2017, 2018, 2019, 2020 | **2026-11-10** | Hertz warrants. Market value $0.07B–$0.13B. Labelled green, lopsided and survivor at all four dates | 0.0 (a window of zero length) |
  | EXE | 2017, 2018, 2019, 2020 | 2021-02-10 | The former Chesapeake, relisted after bankruptcy. Survivor at 2020 | +0.95 |
  | WFRD | 2017, 2018, 2019 | 2021-01-04 | Weatherford, relisted after bankruptcy | +12.42 |
  | SREA | 2017, 2018 | 2019-06-27 | Sempra notes, not its shares | −0.79 |

- Two separate errors. The screen at T uses a price from the future, which is a point-in-time breach. And the outcome is measured from the wrong day, so holders who lost everything in a bankruptcy appear with zero or large positive returns.
- The draft's sentence "Every priced company has a full 5-year history" (`BT1_RESULTS_DRAFT.md:46`) is false for these rows. All 1,467 rows carry `why5: ok`.
- Wrong security at correct dates as well: SREA at 2019–2021 (three more rows, none green).
- Effect on the headline, removing all 20 rows for HTZWW, EXE-late, WFRD-late, SREA and the multi-class tickers:

  | Group | Draft | Without those rows |
  |---|---|---|
  | B lopsided against green not lopsided | −28.8% against −32.0% | −30.6% against −32.4% |
  | C survivor against lopsided non-survivor | −32.4% against −23.6% | −33.8% against −23.5% |
  | A green against not green | −31.3% against −32.0% | −32.0% against −31.9% |

  The medians move by a point or two. The conclusion "no consistent edge" stands.

**M2. "Survivors did worse" is not robust. It reverses when each company is counted once, and when 2018 is left out.**
- Where: `BT1_RESULTS_DRAFT.md:41`.
- Recomputation (my own outcome code, same groups):

  | Cut | Survivors | Lopsided non-survivors |
  |---|---|---|
  | Draft: pooled, 335 and 199 rows | −32.4% | −23.6% |
  | Each company once, at its first date in the group (152 and 144 companies) | **−27.9%** | **−33.0%** |
  | Without the 2018 date | **−28.6%** | **−30.6%** |
  | Without stale-figure rows (M3) | −28.8% | −22.6% |
  | Each row minus its own date's median | −4.3 points | +7.2 points |

- Why it is fragile. The 534 pooled rows are 231 distinct companies, repeated across overlapping windows. The largest gap is 2018 (−41.4% against +14.8%), where the comparison group has 16 companies and 38 of the 59 survivors were screened on ten-month-old figures. "Worse on 3 of 5 dates" counts 2019, where the gap is 0.9 of a point.
- The plan says no statistical claim is made. "Did worse" reads as one.

**M3. Almost a third of evaluated rows were screened on figures about ten months old, although a later quarterly report had been filed by T. At 2018 it is 61%. The draft does not say so.**
- Where: `sixq3.py:194-204` (if any one item lacks a year-to-date pair, all items fall back to the fiscal year), reached through `bt1.py:275`. `bt1_screen.json` does not store the flags; I captured them in my rerun.
- Evidence:

  | Date | Evaluated | Stale-flagged | Main missing item |
  |---|---|---|---|
  | 2017-11-10 | 238 | 57 (24%) | SBC, operating cash flow, capex |
  | 2018-11-09 | 251 | **154 (61%)** | revenue (the 2018 change of revenue concept) |
  | 2019-11-08 | 319 | 91 (29%) | SBC, revenue |
  | 2020-11-10 | 334 | 66 (20%) | SBC, capex |
  | 2021-11-10 | 325 | 61 (19%) | SBC, capex |

  Median age of the figures used in those rows: 312 to 315 days.
- It is uneven between the groups being compared. At 2018, 38 of 59 survivors are stale against 5 of 16 lopsided non-survivors.
- Examples. Walmart at 2021-11-10 is labelled lopsided on fiscal-January owner cash of $24.6B; on its filed 12-month operating cash flow and capex it is about $16.7B. Keurig Dr Pepper at 2018-11-09 is lopsided at a market value of $5.2B, because the pre-merger share count is multiplied by the post-merger price.
- This is not a leak: older information is still information available at T. But the test then measures the screen with a third of its inputs degraded, which blurs any real difference between groups. The draft's limitation (`:47`) mentions only the 42 and 60 exclusions.
- Without stale rows: B −26.8% against −33.8%; A −30.6% against −27.9%. Still no consistent edge.

### MINOR

| # | Where | Finding |
|---|---|---|
| m1 | `bt1.py:69-79`, `:274` | The deflator averages the 12 months up to the month before T. October's CPI is published in mid-November, after T at four of the five dates (from memory of the release calendar; not checkable offline). The values are also today's revised seasonally adjusted figures. The effect on the deflator is a few hundredths of a percent, which matters only at a size-class boundary |
| m2 | `bt1.py:390`; plan §4 and §5 | The plan says unknowns are "counted per group". They are counted per date only. This cannot be otherwise: with no price there is no market value, so a company with no chart is never assigned to a group. The plan's promise could not be kept and the draft does not say so |
| m3 | `bt1.py:348` | The 10-day tolerance for "ended early" is not in the plan. It never fires: no row ended early |
| m4 | `bt1.py:342-345` | The window runs from the price day, not from T as plan §4 words it. A difference of one to three days |
| m5 | `BT1_RESULTS_DRAFT.md:42` | "the median large company against a concentrated index" is an explanation offered without a test. It should be marked as inference |
| m6 | `sixq4.py:148-163` at past dates | The share-scale gate withholds ARW, JBL, IHRT and CTA-PB at 2017, FOXA at 2019 and COP at every date. COP's ratio of 0.001 looks like a real scale error in the tagged data. The others were not examined |
| m7 | `bt1/test_bt1.py` | No test for a chart that starts after T, or for the window function |
| m8 | plan §6.1 | The rebuilt-filings check runs only at 2026-11-10, with no fact filter. It does not exercise a past date |

## Question 1: hand checks

All seven reproduce the stored market value from raw files. Six also reproduce the stored owner cash; Walmart shows M3.

| Company, T | Fiscal year | Latest filing at T | Price day; splits after it | Market value: mine / stored | Owner cash: mine / stored |
|---|---|---|---|---|---|
| AAPL, 2019-11-08 | to 2019-09-28 | 10-K filed 2019-10-31 | 2019-11-11; 4-for-1 in 2020. $65.55 × 4 = $262.20 | $1,218.9B / same | $52,828M / same |
| TSLA, 2019-11-08 | calendar | 10-Q filed 2019-10-29 | 5-for-1 and 3-for-1 later. $23.006 × 15 = $345.09 | $63.50B / same | $153.1M / same |
| NKE, 2017-11-10 | to 31 May | 10-Q to 2017-08-31, filed 2017-10-06 | none | $93.76B / same | $2,121M / same |
| MU, 2018-11-09 | to 2018-08-30 | 10-K filed 2018-10-15 | none | $46.01B / same | $8,323M / same |
| ADBE, 2020-11-10 | to late November | 10-Q to 2020-08-28 | none | $226.8B / same | $4,032.6M / same |
| COST, 2019-11-08 | to 2019-09-01 | 10-K filed 2019-10-11 | none | $133.2B / same | $2,763M / same |
| WMT, 2021-11-10 | to 31 January | 10-Q to 2021-07-31, not used | 3-for-1 in 2024. $49.50 × 3 = $148.50 | $422.8B / same | $16,658M on 12 months / $24,641M stored (fiscal year) |

The next 10-K after T is correctly absent in every case.

## Question 2: plan against code

| Item | Result |
|---|---|
| Threshold ladder | Reproduced from the frames files. Union before the owner's exclusions: 1,936 at $1B; 1,326 at $2B; 1,006 at $3B; **690 at $5B**; 390 at $10B. $5B is the lowest rung at or under 700. After exclusions: 680, as stored |
| Groups A to D | As the plan defines them |
| Windows | `min(start + years, 2026-11-10)`; the day-28 rule never applies (start days are the 11th to 13th). The 2021 window ends 2026-11-10 |
| Benchmark | Same start and end as the company, from `^SP500TR`. Index 5-year returns: +68.8%, +76.5%, +110.5%, +106.4%, +73.7% |
| Reproducibility | My rerun of `run_one` for all rows: 0 differences from `bt1_screen.json` |

## Question 5: recomputation (own code)

| Group | n | My median | Draft | Comparison n | My median | Draft |
|---|---|---|---|---|---|---|
| A green | 932 | −31.29% | −31.3% | 535 | −32.04% | −32.0% |
| B lopsided | 534 | −28.82% | −28.8% | 398 | −32.03% | −32.0% |
| C survivor | 335 | −32.44% | −32.4% | 199 | −23.63% | −23.6% |
| D not screened out | 305 | −31.53% | −31.5% | 1,162 | −31.87% | −31.9% |

The largest difference between my 5-year excess return and the stored one, over all 1,467 rows, is zero. Every chart has dividend-adjusted closes.

## Questions 3 and 4

- **Survivorship.** 71 to 122 companies per date have no ticker today, 13% to 23% of each date's universe. They were never screened, so nobody can say which group they would have been in or in which direction they bias the comparison. Cheap-looking companies are more often both acquired at a premium and bankrupted. The draft states the bias fairly. What it omits is M1: the failures that do appear in the sample are scored as if they had not failed.
- **Early-date coverage.** I confirmed the cause. Of the 42 excluded at 2017, 25 used `SalesRevenueGoodsNet` and 5 `SalesRevenueServicesNet`; of the 60 at 2018, 36 and 10. By 2019 only 5 remain. The excluded companies lean toward makers of goods (auto parts, food, pharmaceuticals). The exclusion applies to every group alike, so it changes what the early samples represent more than it tilts one group against another. M3 is the larger issue on the same dates.

## Methodology observations (not findings)

- **Means and medians disagree.** Group B's mean excess is +8% against −13% for its comparison; group C's is 0% against +22%. A few very large winners dominate the means. Neither statistic alone describes these groups.
- **The whole sample trails the index by about 30 points at the median.** Any group comparison is being made inside a sample that is itself selected (still listed, tagged in a readable way, not financial).
- **Fewer than half of each date's universe is evaluated** (238 of 539 at 2017). Beyond the unknowns: financials, foreign filers, and 20 to 25 companies per date with no usable SBC tag.
- **The test evaluates SQ-4 including its known defects.** That is what the plan asked for (E-6). It means "no edge" may partly reflect input quality (M3), not only the idea behind the screen.
- **SIC codes are today's.** A company that changed industry is classified by where it ended up.

## Authority

Your Part 3 brief states that the owner approved E-1 to E-7 with Yahoo as the price source. That answers the conflict I recorded in `REVIEW_3_SQ4.md`, to the extent that I can rely on the brief; I have not seen the owner's message. The plan and the SQ-4 rules still quote the same sentence for two different proposals, and the record would be clearer if each quoted what was actually approved.

## What I could not check, and departures from the brief

- Whether the Yahoo and SEC files match their sources (no network).
- The CPI release dates in m1, which are from memory.
- What happened to the companies with no ticker today.
- Whether other tickers in the sample changed hands or were reused; I checked only late-starting charts and CIKs with several tickers.
- I did not examine each share-scale exclusion (m6).
- **Departures:** (1) I reran `bt1.run_one` for all 2,785 company-dates through my own driver, to capture flags and assert the point-in-time filter. It took about seven minutes, made no network request and wrote only to `review3/bt1_run/`. I did not call any stage of `bt1.py` from the command line. (2) I did not rerun `outcomes`; I recomputed them with separate code.
