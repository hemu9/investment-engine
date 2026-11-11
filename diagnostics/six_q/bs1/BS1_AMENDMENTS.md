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
