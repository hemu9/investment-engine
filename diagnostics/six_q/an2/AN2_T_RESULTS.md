# AN-2 Part T results: did AN-1's number flags predict 5-year returns? (point in time)

`SHADOW_ONLY`. This is an evaluation of a research filter. No significance is claimed. Plan: `AN2_PLAN.md` Part T (frozen at eaa64b3).


## Version 2 (2026-11-12, after the owner-approved fixes): current result

On 2026-11-12 the owner approved two fixes:
- **AN1-AM-2:** the latest figure across concepts.
- **BT1-AM-3:** preferred shares and notes skipped when choosing a ticker.

Version 2 reruns both rule versions with the corrected tickers:
- **"Adopted"** is the corrected scan, now in use.
- **"As built"** is AN-1 as first frozen.
- `flags_pit.py repro`: both rule versions reproduce their current scans (731 companies each, 0 differences; `an2_t_repro_v2.json`).

**Scored:** 1,895 company-dates (346, 376, 395, 397, 381). Unpriced, mostly companies that no longer trade: 109, 105, 98, 75 and 59.

| Group | As built: n | As built: middle | Adopted: n | Adopted: middle | Adopted: middle gap to N | Adopted: average gap | Adopted: 95% range of middle gap | Group ahead in |
|---|---|---|---|---|---|---|---|---|
| W any warning flag | 175 | −32.1% | 166 | −42.8% | −9.1 | +1.1 | −26.1 to +9.8 | 19% of draws |
| A any flag | 488 | −33.8% | 482 | −36.2% | −2.4 | +6.7 | −13.5 to +10.1 | 36% |
| B1 inventory | 55 | −32.1% | 48 | −48.4% | −14.6 | −8.1 | −38.7 to +19.4 | 18% |
| B2 receivables | 50 | −18.0% | 43 | −50.4% | −16.6 | +8.5 | −43.8 to +23.5 | 23% |
| B5 cash collapse | 62 | −42.8% | 63 | −42.6% | −8.8 | +3.2 | −28.6 to +25.2 | 27% |
| B6 write-off | 205 | −41.1% | 205 | −41.1% | −7.3 | +15.1 | −28.4 to +15.1 | 25% |
| B8 dilution | 82 | −43.8% | 82 | −43.8% | −10.1 | −30.6 | −39.4 to +17.2 | 18% |
| B9 debt spike | 117 | −15.7% | 117 | −15.7% | +18.1 | +16.5 | −3.3 to +35.0 | 95% |
| N no flag | 1,407 | −34.1% | 1,413 | −33.8% | | | | |

**Robustness (adopted rules, middle 5-year result).**
- W: −48.8% each company once (137), −42.2% without 2018, −10.0 points relative to each date's middle.
- N: −21.4% (415), −34.1%, 0.0.

**Reading.** It is unchanged from version 1:
- No flag group shows a reliable difference.
- With the adopted rules the warning group is about 9 points behind at the middle and about level on average, and the range spans zero.
- Dilution leans worse and debt spikes lean better.
- Companies that stopped trading cannot be seen.

Files: `an2_t_v2_asbuilt.json`, `an2_t_v2_adopted.json`, `an2_t_v2_resample.json`.

---

**Version 1 (2026-11-11, commit d03d31d) follows, unchanged.** Its "corrected" run fixed the revenue lookup only. Version 2's "adopted" rules also fix the balance-sheet lookups, and use corrected tickers.

## Short answer

**No flag group showed a reliable difference from unflagged companies.**
- The "warning" group (inventory or receivables building, cash collapse, profit not backed by cash) ended about where unflagged companies did as AN-1 was built. With the revenue fault found by review 4 corrected, it ended about 9 points worse at the median, but its average was level and the resampled range spans −27 to +11 points.
- **Heavy dilution (B8)** leaned worse on every measure. **Debt spike (B9)** leaned better on every measure. Both ranges include zero.
- **The test cannot see companies that stopped trading.** That is where warning flags should matter most, so this is the test's biggest blind spot.

## Method

**Code and check.**
- `flags_pit.py` reproduced `an1_output.json` exactly before any outcome was computed (731 companies, 0 differences; commit 4057ae9).
- Flags were computed at each BT-1 date from facts filed on or before that date. "Current" means the period ends no more than 225 days before the date; for B6, 345 days.

**Who is in the test.**
- The BT-1 universe at each date, without financials and REITs, and priced within 7 days after the date.
- That gives 1,902 company-dates: 347, 376, 397, 399 and 383 for 2017–2021.

**Who is left out, by date.**

| Reason | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| Financial or REIT | 76 | 83 | 82 | 83 | 85 |
| **No price history (no current ticker, mostly companies that no longer trade)** | **105** | **102** | **95** | **72** | **56** |
| First price more than 7 days after the date | 11 | 11 | 8 | 9 | 3 |
| Price chart unreadable | 0 | 0 | 1 | 1 | 0 |

**Not tested.** Event flags A1–A6 (the submissions files do not reach back far enough for many filers). B3, B4 and B7 are reported only inside groups: each had fewer than 30 cases (7, 9 and 25).

**Outcome.** Five-year (and three-year) total return minus the S&P 500 total return. Every scored row has a 5-year result, because companies that stopped trading never entered (see above).

## Results: two versions of B1–B4

Review 4 (C1) found that AN-1 sometimes compares the latest balance sheet with a revenue quarter from years earlier. That breaks AN-1's own definition, which says "the latest quarter's revenue growth".
- **"As built"** uses AN-1's code unchanged, as the plan requires. It is the primary result.
- **"Corrected"** takes the latest revenue quarter and requires it to be current. **I ran it after seeing the as-built result, because of the review.** It is labelled post-hoc. It removes 18 B1/B2 flags and adds 3; B5–B9 are unchanged.

### Middle 5-year result against the S&P 500 (pooled 2017–2021)

| Group | As built: n | As built: middle | Corrected: n | Corrected: middle |
|---|---|---|---|---|
| W: any warning flag (B1, B2, B5, B7) | 175 | −32.1% | 164 | −43.4% |
| A: any flag | 487 | −33.5% | 479 | −36.1% |
| B1 inventory building | 55 | −32.1% | 48 | −48.4% |
| B2 receivables building | 50 | −18.0% | 42 | −55.8% |
| B5 cash collapse | 62 | −42.8% | 62 | −42.8% |
| B6 large write-off | 204 | −40.9% | 204 | −40.9% |
| B8 heavy dilution | 82 | −43.8% | 82 | −43.8% |
| B9 debt spike | 117 | −15.7% | 117 | −15.7% |
| **N: no flag** | **1,415** | **−34.4%** | **1,423** | **−34.2%** |

Most companies of both kinds trailed the index. That is the larger fact, as in BT-1 and IN-1.

### Robustness (corrected version; middle 5-year result)

| Group | Pooled | Each company once | Without 2018 | Relative to each date's middle |
|---|---|---|---|---|
| W | −43.4% | −49.7% (135) | −43.1% | −10.6 pts |
| B8 | −43.8% | −48.8% (71) | −44.1% | −9.0 pts |
| B9 | −15.7% | −15.7% (99) | −15.4% | +14.3 pts |
| N | −34.2% | −23.0% (418) | −34.4% | 0.0 |

These cuts reuse the same rows, so they are not independent confirmations.

### Gap against N, with a company-resampled range (`an2_t_resample.py`; post-hoc, after review 4 M1)

| Group | Version | Middle gap | Average gap | 95% range of middle gap | Group ahead in |
|---|---|---|---|---|---|
| W | as built | +2.4 | +22.4 | −18.2 to +18.3 | 54% of draws |
| W | corrected | −9.1 | +0.9 | −27.2 to +10.5 | 22% |
| B1 | corrected | −14.2 | −7.7 | −37.7 to +19.0 | 20% |
| B2 | corrected | −21.6 | +5.5 | −44.2 to +22.8 | 21% |
| B5 | corrected | −8.6 | +4.3 | −29.5 to +28.7 | 33% |
| B6 | corrected | −6.7 | +16.1 | −26.8 to +15.7 | 28% |
| B8 | corrected | −9.6 | −30.2 | −38.0 to +18.5 | 20% |
| B9 | corrected | +18.6 | +16.9 | −2.0 to +35.9 | 96% |

For B5–B9 the flags are the same in both versions; only group N changes slightly, so the as-built figures are within 2 points of these.

Points are percentage points of 5-year excess return. The draws resample companies, 2,000 times.

## What this means

1. **The flags are prompts to read a filing, not predictions.** That is how AN-1 described them, and nothing here supports using them as a sell signal.
2. **The result depends on the revenue fault.** The warning group moves from level to about 9 points worse once B1/B2 use the right revenue quarter. With n of 42–48 per flag, that is still within the noise.
3. **Heavy dilution is the most consistent lean.** It was worse at the middle and on average, and behind in 80% of draws. It is not established.
4. **The debt-spike lean is probably not a "good" signal.** Debt spikes come with acquisitions and building programmes, and the companies that borrowed and failed are not in the test.
5. **The biggest limit is survivorship.** 56–105 universe companies per date have no price because they no longer trade under a current ticker. Failures are where warning flags should work, and the test cannot see them.

Files: `an2_t_output.json` (as built), `an2_t_output_revfix.json` (corrected), `an2_t_resample.json`, `an2_t_repro.json`.
