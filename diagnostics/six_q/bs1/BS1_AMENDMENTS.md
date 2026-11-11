# BS-1 amendments

## BS1-AM-1: use the 2026-11-10 close as the plan intended (made after the first screen was seen)

**Problem.** `BS1_PLAN.md` says compute3 runs "at the 2026-11-10 close (`completed_close`)". BS-1's prices were fetched about 20:30 New York. By then, Yahoo's 2026-11-10 daily bar had a timestamp but no close value (`null`), so `completed_close` returned the 2026-11-09 close for all 66 companies.

The SQ-3 close run, fetched at 16:30, is not affected: its sessions are 2026-11-10.

**Change.** Each price is now `sixq3.intraday_price(chart)`, the provider's `regularMarketPrice` and its time (SQ3-AM-5 code, unchanged), when that time is at or after 16:00 New York on 2026-11-10. That is the 2026-11-10 closing print: the files show 16:00:01 to 16:00:02. Otherwise `completed_close` is used, as before.

**Disclosure:**
- This amendment was made after the first screen, at 2026-11-09 closes, had been seen.
- It is mechanical and only restores the date the plan names. It does not change any threshold or rule.
- The first screen is kept unedited as `bs1_sq3_2026-11-09.json`. Every company whose Q1 label differs between the two runs is listed in the results.

**Also noted while checking prices (not a change).** Primoris (PRIM) fell 50.1% on 2026-05-06, on 13.2M shares traded against roughly 1–2M on the days around it. That is a real price move, not a split: there are no split events in its SEC data. No other one-day move below −30% or above +50% looks like a split.

## BS1-AM-2: Nutanix withheld for a share-count error (post hoc, found while checking results)

**Problem.** For Nutanix (NTNX), the diluted share count SQ-3 used is 0.2922M. Nutanix's own cover-page count (dei:EntityCommonStockSharesOutstanding, 2026-08-31) is 270.57M, about 1,000 times larger. At $59.29 the screen's market value is $17.3M, so every Nutanix label, scenario and stress result in `bs1_sq3.json` and `bs1_output.json` is invalid. Its returns sit at the solver's +100% bound.

**Change.** Nutanix's results are kept in the output files as computed, but are withheld from the page and from every count on it.
- They are shown as a data error. They are not corrected, because applying a ×1,000 would be a guess about the filing's scale.
- **Test, applied to every evaluated company:** `bs1_share_check.py` compares the share count used with the cover-page count. A ratio below 0.1 or above 10 marks a scale error.
- **Results:**
  - Only Nutanix meets it (ratio 0.0011).
  - Centrus (LEU) and Vicor (VICR) cannot be checked properly, because their latest cover-page counts in companyfacts date from 2022 and 2015.
  - Fluence (FLNC) has no cover-page count.
  - These three are reported, not withheld.

This is a data check, not a methodology change. The SQ-3 share-count rule is unchanged. The same defect could exist in earlier runs, which have not been rechecked.

## Code fix (not a rule change): annual-report text reader

`diagnostics/net_pilot/textify.py`'s table-border clean-up regex, `( ?\| ?)+\n`, backtracked exponentially on Generac's (GNRC) 10-K. The first BS-1 run hung for 85 minutes and was stopped.

It was replaced with ` ?\|(?: ?\|)*+ ?\n`. Once runs of spaces are collapsed, which the line before it does, this matches exactly the same text, and it cannot backtrack.

`textify_regex_check.py` re-rendered all 85 stored .htm documents with both patterns and found the output identical on every one. Generac's renders in 0.4 s with the new pattern; the old one does not finish.
