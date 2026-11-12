# Response to review 4 (IN-1, EF-1, AN-1)

Review: `SQ_REVIEW_4.md` (an independent agent, same model family; frozen copy at 31e4333). Stage notes: `review4_stage1.md`, `review4_stage2.md`. Reviewer scripts: `review4_work/`. I checked each CRITICAL and MAJOR finding myself before acting.

## CRITICAL

**C1. Old revenue quarter behind B1–B4. Confirmed exactly.**
- `an2/an2_c1_current.json` re-checks each affected flag with the current revenue quarter.
- 12 companies carry 17 flags. **12 flags are not raised** with the current quarter: NVIDIA B1–B4, Belden B1 and B2, Teradyne B1 and B2, Lumentum B1, Textron B1, Ball B1 and Targa B2. **5 are still raised**, with different figures: Comfort Systems B3, Corpay B3, Akamai B4, Alphabet B4 and Lockheed B4.

What I did:
- **Page:** the 12 false flags are struck through or marked "FALSE", and the 5 others carry a note. Nothing is deleted.
- **Part R:** an addendum in `AN2_R_RESULTS.md` covers NVIDIA and Belden.
- **Part T:** a "corrected" version is reported beside the as-built result. It is labelled post-hoc, because I ran it after seeing the first result.

**Not done: the fix itself.** Changing `quarter_rev` to take the latest quarter, and requiring that quarter to be current, would bring the code in line with AN-1's own definition ("the latest quarter's revenue growth"). It still changes which flags you see, so it needs your yes. Tracked as D21.

## MAJOR

**M1. IN-1 "slightly worse". Confirmed.** The averages are +1.9% for insider-bought companies against −3.4% for the rest (recomputed from `in1_test.json`).
- The page and `IN1_RESULTS.md` now say "no sign that insider buying helped", with the numbers.

**M2. Sempra is priced on a notes ticker (SREA). Confirmed** in `in1_screen.json`.
- The funds page now notes it, with the figures without Sempra. The conclusions are unchanged.
- The source is `bt1.tickers()`, which takes the first ticker per company. Fixing it is a rule change and needs your yes. Tracked as D20.

**M3. AN1-AM-1 does more than it says. Confirmed.** It hides 38 flags.
- **Old data, correctly hidden:** Nike's 2011 inventory, Danaher's 2020 cash and Baker Hughes' 2021 shares.
- **Live companies whose latest figures are from late 2025:** AerCap, Wix, Andersons and Perrigo. Their flags are real and recent.

The reviewer is right on all three points:
- "No cut-off changed" was wrong.
- The amendment was made after I had seen the output.
- It has no owner approval.

What I did:
- The script is now saved (`an1/an1_am1.py`, b0e3b76) and reproduces `an1_output.json` byte for byte.
- `AN1_AMENDMENTS.md` carries a correction.
- The page lists all 38 hidden flags.

**Whether to keep the filter is your decision.** Tracked as D22.

## MINOR

| # | Action |
|---|---|
| m1 | Fixed on the page: 512 companies measured, not "about 680" |
| m2 | Noted on the page: "no ticker" includes companies under a new SEC number, such as Exxon |
| m3–m6 | Recorded, not changed: each-company-once overlap, the 2021 filing gap (disclosed), the Jefferies corporate holder, filings dated on T |
| m7, m9, m10 | Noted on the funds page: Linde, name-matching misses (effect about −0.3×), and the record keeps only a sample of matches |
| m8 | Fixed on the funds page: 15 excluded companies, not 4 |
| m11 | The page was already right. `EF1_RESULTS.md`'s "broad funds within 1–4%" applies to four of the six |
| m12 | Fixed: coverage now sits next to the headline multiples |
| m13 | Same first-concept fault, in the cash flag (ADP missed). Part of D21 |
| m14 | Fixed: the label is now "Profit well above operating cash", with a note on loss-makers and one-off gains |
| m15 | Fixed: A5's note says most are takeovers or exchange moves |
| m16 | Recorded: B9's mixed debt concepts. All nine still pass like for like |
| m17 | Not done: the screen label and distance from high on the AN-1 page |
| m18 | Fixed: the header says 119 companies had no filing since May 2026 |
| m19 | True for this branch. §11 is on `docs/compounder-research-phase0-mapping` (26bf4a8, PR #60), which this branch doesn't contain. The owner decisions it records are real; the citation should name that branch |

## Pages updated

- Filing anomalies: https://claude.ai/artifact/DecUckMRcaqWXYoX4SXXwu (also adds the AN-2 filing reading and the historical test).
- Insider buying: https://claude.ai/artifact/Fqkn2H2pDZkyo4AUfgscdA
- Funds: https://claude.ai/artifact/UoRNheKngFYxheAhHDxp8q
