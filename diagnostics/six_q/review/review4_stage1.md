# Review 4 — Stage 1 (blind recomputation)

Written 2026-11-12T07:13:18Z (UTC), before opening `in1_test.json`, `in1_recent.json`, `IN1_RESULTS.md`, `in1_page.py`, `ef1_output.json`, `EF1_RESULTS.md`, `ef1_page.py`, `an1_output_v1.json`, `an1_output.json` or `an1_page.py`.

Read before this stage: `tree/CLAUDE.md`, the three plans, `AN1_AMENDMENTS.md`, `in1.py`, `ef1.py`, `an1.py`, and the helpers they import (`bt1.py`, `bk1.py`, `recheck_survivors.py`, parts of `sixq.py`/`sixq3.py`), `BT1_AMENDMENTS.md`.

**One departure from "blind":** EF-1 takes `in1/in1_screen.json` (IN-1 Part A's output), `sq4_output.json`, `sq4_uw.json`, `cl1/cl1_sq.json`, `cl1/cl1_uw.json` and `ck1/ck1_output.json` as inputs. I loaded them programmatically as inputs to my EF-1 recomputation (and printed one record's keys and the status counts of `in1_screen.json`). I did not recompute Part A's screen itself.

Scripts: `review4/work/in1_s1.py`, `in1_diag.py`, `in1_diag2.py`, `ef1_s1.py`, `an1_s1.py`, `an1_b9.py`. All run as `python3 -I -B`. My code reads the raw files directly (no manifest check, none of the authors' modules imported).

## IN-1 Part C (own code, plan's definitions)

Rows: 2,221 (of 2,785 universe-date memberships; 501 memberships have no ticker in today's `company_tickers.json`, the rest have no chart or no price within 7 days of T).

| Group | n | median 5y excess | share beating index | median 3y excess | mean 5y excess |
|---|---|---|---|---|---|
| G1 (>=1 officer/director buyer) | 915 | **-36.69%** | 35.1% | -12.2% | +1.9% |
| G2 (>=2) | 453 | -38.39% | 34.9% | -12.6% | |
| G0 | 1,306 | **-32.03%** | 36.0% | -11.4% | -3.4% |

By date (G1 median, n | G0 median, n):
- 2017-11-10: -22.2% (143) | -15.2% (259)
- 2018-11-09: -40.8% (187) | -31.1% (251)
- 2019-11-08: -54.2% (202) | -45.1% (261)
- 2020-11-10: **-31.9% (243) | -43.9% (223)** — G1 better
- 2021-11-10: -45.4% (140) | -31.8% (312)

Robustness cuts as the plan names them: once-per-company G1 -32.1% (n 395) vs G0 -28.3% (n 456); without 2018 -36.5% vs -32.1%; relative to each date's median -2.6 pts vs +1.4 pts.

Things I noticed while computing (to be checked against the write-up in Stage 2):
- **Means reverse the sign** (G1 +1.9% vs G0 -3.4%); upper quartile G1 +29.6% vs G0 +40.3%, lower quartiles equal (-80.4% vs -80.3%).
- A bootstrap that resamples companies (2,000 draws) puts the G1-G0 median difference at -6.0 pts with a 95% range of -16.4 to +4.5 pts; 13.6% of draws have G1 ahead.
- The 2021 date cannot see Forms 4 filed 2021-10-01..2021-11-10 (the 2021q4 data set is not on disk and not in the plan). At the other four dates, 7, 26, 3 and 8 G1 companies qualify only through filings made on or after 1 October of the T year; at 2021 it is 0 by construction. G1 share at 2021 is 31% against 36-52% at other dates.
- "Once" cut: a company can be in G1-once and G0-once at the same time (395 + 456 = 851 rows from 512 companies).
- Wrong security for ~22 rows: the first ticker per CIK is a preferred, note or bond for CHSCP (5 rows, 4 in G1), TVE (5), ATH-PA (3), SREA (3), NGL-PC (2), CTA-PB, ACGLN, PREJF, AIZN. Excluding the eight non-TVE tickers: G1 -36.3% (905) vs G0 -31.7% (1,299). Small effect.
- Role strings in the data: Director, Officer, TenPercentOwner, Other and comma-joined combinations; the substring test is right. 26 G0 rows have a 10%-owner-only buyer. Counting buyers by name or by owner CIK gives the same G2 (453).
- No trade or filing after T is used by my code, and the same filter in `in1.py:170` reads the same way.

## EF-1 (own XML reader, own matcher)

My matcher is not the author's: records keyed by CIK; names from the screen record, SEC submissions and `company_tickers.json` titles; my own normaliser (drops apostrophes, "/DE/"-style suffixes, COS/COMPANIES, TRUST); the N-PORT ticker identifier used where present (RSP has them, IVV does not).

| Fund | holdings date | covered | financial/REIT | excluded | not evaluable | unmatched | look-through yield | price / spare cash |
|---|---|---|---|---|---|---|---|---|
| IVV | 2026-06-30 | 71.6% | 7.5% | 5.7% | 4.8% | 10.3% | 2.107% | 47.5x |
| RSP | 2026-07-31 | 53.8% | 9.2% | 0.9% | 6.2% | 30.2% | 3.518% | 28.4x |

Noticed: holdings are dated 30 June / 31 July 2026 while the screen values are at the 2026-11-10 close. RSP holds the same companies as IVV, so its lower coverage is only the weighting; what is uncovered is mostly smaller-revenue companies that the BT-1 universe (sales threshold in 2017-2021) never held. Exxon Mobil (0.88% of IVV) is "no price" in Part A; GE Aerospace (0.60%) does not match its SEC name "GENERAL ELECTRIC CO".

## AN-1 (own code, written from the plan text)

| Company | My flags | Notes |
|---|---|---|
| NVDA | **B7 only** (net income 192.9bn - operating cash 134.4bn = 18.3% of assets 320.3bn) | B1: inventory +111.0% vs revenue +105.9% (5 pts). B2: receivables +126.8% vs +105.9% (21 pts). B3: +3.6bn = 0.9% of annualised revenue. B4: RPO 3.2bn is under 10% of annualised revenue (384.9bn). B8 -1.0%. B9: debt 8.5bn -> 33.4bn, rise = 7.8% of assets (under 10%). |
| CRWV | **B3, B4, B8**, and B9 on March data | B3 +1.73bn = 16.8% of annualised revenue. B4 RPO 30.1bn -> 103.7bn (+244.5%). B8 487m -> 551m (+13.1%; the 20:1 split facts are dated March 2025, before the year-ago quarter). B9: `LongTermDebt` is last tagged 2026-03-31 (24.9bn vs 8.7bn, rise = 21% of assets), so the flag is real but uses March, not June. B2 no (+31% vs revenue +112%). B7 no (loss, positive operating cash). |
| VISN | **B7 only** (net income 8,193m, operating cash -76m, assets 2,819m: 293%) | Net income is the gain on the business it sold. No other flag. No event flag. |

Prediction before opening the output: NVDA has stale quarterly facts under `RevenueFromContractWithCustomerExcludingAssessedTax` (last quarter ends 2020-01-26; current revenue is under `Revenues`). `an1.py:45-55` takes the first concept in its list that has a quarter and a year-ago match, so it will use the January 2020 quarter (3.1bn) as "latest revenue" and raise B1-B4 falsely.
