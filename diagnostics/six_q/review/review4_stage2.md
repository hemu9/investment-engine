# Review 4 — Stage 2 (comparison with the outputs)

Written 2026-11-12T07:22:04Z (UTC), after `stage1.md`. Scripts: `work/in1_s2.py`, `work/ef1_s2.py`, `work/ef1_s3.py`, `work/an1_s2.py`, `work/an1_all.py` (output in `work/an1_all.out`), `work/an1_s3.py`, `work/an1_s4.py`.

## IN-1

**Part C reproduces exactly.** My 2,221 rows match `in1_test.json` row for row: same (date, company) keys, 0 differences in buyer count, 0.0 maximum difference in 5-year excess return. Pooled G1 -36.69% (n 915) vs G0 -32.03% (n 1,306); every cut and every by-date figure in `IN1_RESULTS.md` matches.

Differences from Stage 1: none in the numbers. Things the write-up does and does not say:

| Stage 1 observation | In the write-up? |
|---|---|
| 2021 date lacks filings 2021-10-01..11-10 | Yes (results and page) |
| Survivorship: 564 of 2,785 memberships unmeasured | Yes, in words; but the page says "every large company" and "about 680" where 512 distinct companies (402-466 per date) were measured |
| Mean reverses the sign (G1 +1.9% vs G0 -3.4%) | No |
| Difference is inside sampling noise (company-resampled 95% range -16.4 to +4.5 pts) | Only "no statistical significance is claimed" in the plan; results and page say "slightly worse" |
| G1 better at 2020 | Yes ("1 of 5 dates") |
| "Once" groups overlap (395 + 456 rows from 512 companies) | No |
| ~22 rows measured on a preferred share, note or bond | No |
| G1 and G2 "relative to each date's median" figures are identical (-2.6%) | Checked: a coincidence. Both medians fall on the same row (CCL, 2020-11-10). Not a bug |

**Part B reproduces.** 77 companies, 22 with two or more officer/director buyers, value and trade counts all equal to my recount from the 2026q2 and 2026q3 data sets (0 mismatches). 8 of the 77 have no officer or director buyer (10% owners only). Jefferies' $643M "director" purchase is by Sumitomo Mitsui Financial Group (a corporate holder reporting as a director); one Form 4/A is counted alongside the Form 4. The Trade Desk sentence checks out against the 2026q1 data set (four purchases 2-4 March 2026, $148.1M, $23.49-$25.08).

**Part A.** 380 included, 224 green on both bases, as stated. 158 "no price" with no ticker, plus 3 more (SPGJ 404, and two with a last price on 2026-11-09). "No ticker today" includes companies that still trade under a new SEC number (Exxon Mobil, BlackRock, Walt Disney's old number, Cigna, Dow, Johnson Controls, Raytheon, Accenture Holdings), not only failures and takeovers. Sempra is priced on SREA, which `bt1/BT1_AMENDMENTS.md` (BT1-AM-1) itself calls a notes ticker, not the common share ($18.58 x 653.8M shares = $12.1B "market value").

## EF-1

My replica of `ef1.py`'s matcher (same `norm`, same insertion order) reproduces **every fund's coverage, excluded weight and yield in `ef1_output.json` to four decimals**.

Against my own Stage 1 matcher:

| Fund | File: covered / yield / price ÷ cash | Mine: covered / yield / price ÷ cash | Holdings classified differently |
|---|---|---|---|
| IVV | 70.67% / 2.09% / 47.8x | 71.58% / 2.11% / 47.5x | 31 holdings, 4.1% of weight |
| RSP | 52.49% / 3.47% / 28.8x | 53.83% / 3.52% / 28.4x | 30 holdings, 6.0% |
| VTV | 55.52% / 3.49% / 28.7x | 56.35% / 3.48% / 28.7x | 28 holdings, 7.6% |

Every difference explained:
- **Missed by `ef1.py`, matched by me** (apostrophes, "Cos"/"Companies", state suffixes such as "/MD/", "/MO/"): McDonald's (0.30% of IVV), TJX (0.26%), Lowe's (0.19%), Williams (0.14%), Marriott (0.13%), PulteGroup, Charter, Kohl's, Goodyear. Also Corning and Valero (not evaluable either way), Wells Fargo, Marsh & McLennan, Travelers, Citizens (financial either way).
- **Matched by `ef1.py`, missed by me:** O'Reilly (my apostrophe rule), US Bancorp (my suffix rule). My misses.
- **Wrong company in `ef1.py`:** "Linde plc" resolves to the old Linde Inc record (SEC number 884905, no price) because both normalise to "LINDE" and the later record overwrites the earlier (`ef1.py:85`). Linde plc is screened and included; its weight (0.37% of IVV, 1.0% of QQQM, 0.9% of VTV) lands in "not evaluable". Same mechanism: Baker Hughes, Cigna, Energy Transfer, Xerox (none changes the covered bucket).
- **Tickers ignored:** Elastic NV (0.97% of CIBR, 0.58% of SKYY) and NXP (0.23% of GRID) carry a ticker in the filing but don't match by name.
- **"Excluded" bucket:** `ef1.py:101` uses all 15 owner-excluded tickers (the four evaluation-draw companies and the eleven financial firms). The results and page describe the bucket as the four. RSP's 2.73% is 0.86% for the four plus 1.87% for the eleven; IVV 5.65% + 0.81%; VTV 1.15% + 1.86%; USMV 3.51% + 3.97%.
- I found no holding matched to an unrelated company in the covered bucket (checked every covered match in all 16 funds against my CIK-keyed matcher, and all foreign-domiciled covered matches by eye).

Yield arithmetic: the weighted average of holding yields over covered weight is the correct look-through figure, and the code does that.

Sensitivities (file's matcher):
- IVV without Sempra-on-SREA 46.3x; RSP 27.3x; VTV 27.0x.
- IVV without Amazon, Alphabet, Meta and Oracle (negative or near-zero strict spare cash): 36.6x.
- IVV's covered companies at equal weight: 29.5x. So the IVV/RSP gap is weighting, as the page says.
- Only 6% of IVV's covered weight (11% of RSP's) was ever underwritten, so "lopsided weight" is a floor.

Resets: IVV 3.7%, RSP 1.1%, VTV 1.4%, USMV 1.2% below their 370-day closing highs: confirmed. QQQM 11.2% and IWM 8.0% are also in the plan's "broad baselines" group.

## AN-1

| Company | `an1_output.json` | Mine (Stage 1) | Explanation |
|---|---|---|---|
| NVDA | B1, B2, B3, B4, B7 | B7 | **B1-B4 are false.** `an1.py:45-55` uses the January 2020 quarter ($3.1B, +40.8%) as "latest revenue", because Nvidia's facts under the first concept in the list stop there. Real latest quarter: $96.2B, +105.9%. |
| CRWV | B3, B4, B8, B9 | B3, B4, B8, B9 | Same values. B9 uses 2026-03-31 debt (`LongTermDebt` is not tagged at 2026-06-30). |
| VISN | B7 | B7 | Same values (293% of assets). Net income is a disposal gain. |

Whole run, my code against the file (`work/an1_all.out`):

| Flag | File | Mine | File only | Mine only |
|---|---|---|---|---|
| B1 | 27 | 21 | 6 (NVDA, Lumentum, Textron, Belden, Ball, Teradyne) | 0 |
| B2 | 18 | 15 | 4 (NVDA, Targa, Belden, Teradyne) | 1 (Exxon's old SEC number) |
| B3 | 17 | 16 | 1 (NVDA) | 0 |
| B4 | 25 | 24 | 1 (NVDA) | 0 |
| B5 | 12 | 13 | 0 | 1 (ADP) |
| B6 | 55 | 55 | 0 | 0 |
| B7 | 11 | 11 | 0 | 0 |
| B8 | 25 | 25 | 0 | 0 |
| B9 | 37 | 37 | 0 | 0 |

- All 12 "file only" flags come from the stale-revenue fault. `an1.py` picks a revenue quarter older than the newest available for 54 companies; 12 of them carry 17 B1-B4 flags in the final output. 12 of the 17 disappear with current revenue. The other five stay but show wrong figures (Corpay B3 "195% of annual revenue", really 83%; Comfort Systems B3 "80%", really 14%).
- ADP: `an1.py:143` takes `ShortTermInvestments` (last tagged 2014) and so ignores `MarketableSecuritiesCurrent` ($5.5B -> $0.05B). Cash plus short-term investments fell $7.9B -> $3.3B (58%; 7.3% of assets): a missed B5.
- Event flags A1-A6: my recount equals the file for all 834 companies. Every company's filing list reaches back past 2026-05-01.
- B9: 9 of 37 compare different concept sets at the two dates; Kyndryl counts $778M twice (`DebtCurrent` and `ShortTermBorrowings`). All nine still pass the cut-offs on a like-for-like basis.
- B8: no flag looks like an untagged split by its ratio alone, except possibly Glucotrack (exactly 10x, 0.5M to 5.0M shares), Dauch (2.0x) and Devon (1.8x). I did not read their filings to tell a merger or share issue from an untagged split.

**Reproducibility of `an1_output.json`.** Applying "drop if `end` < 2026-03-31" to `an1_output_v1.json`, with B7's date recomputed from raw data as the earlier of the net-income and operating-cash dates that `recheck_survivors.ttm` returns, **rebuilds `an1_output.json` exactly** (equal as parsed JSON, including `dropped_as_stale` and the added B7 `end`). It is not reproducible from v1 alone: v1 stores no date for B7.

AM-1 does more than its text says: it also drops flags of live companies (Nike, Danaher, Perrigo, Baker Hughes, Wix, AerCap, Andersons, Level 3). And it does not look at the revenue quarter, which is why Nvidia's four false flags survive.
