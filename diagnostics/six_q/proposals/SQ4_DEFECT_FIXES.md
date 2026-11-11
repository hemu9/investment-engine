# PROPOSAL: SQ-4, fixing the defects found on 2026-11-10 (D1–D10)

**Status: PROPOSED — UNAPPROVED.** Written by Claude on 2026-11-10.
- The frozen SQ-3, UW-1, UW-2 and BS-1 rules and code stay as they are until the owner approves.
- Each fix is designed to bring the code into line with what the frozen rules already say. Where a fix would change a rule, that is marked.
- `OPEN_DEFECTS.md` lists the defects themselves.

| # | Defect (short) | Proposed fix | Rule change? | How it is tested | Expected effect, from today's data |
|---|---|---|---|---|---|
| D1 | Balance-sheet and year-to-date lookups need the 10-Q report date to equal the XBRL period end exactly | Match the period end within ±14 days of the report date and take the latest-filed fact, for both balances and year-to-date flows (the TF-1 fallback, generalised) | No: the rules already name "the latest 10-Q" | Unit tests with AECOM's 2026-07-03/06-30 dates and a calendar-quarter control; the full screen rerun on stored data with before/after labels reported | ACM: Q1 becomes rare growth. CEG, TT, JCI and WMB: cash is read |
| D2 | Rule F6 blocks a zero-debt reading whenever any interest was paid in the last fiscal year | Allow "zero debt" when the latest balance sheet tags debt as zero **and** the latest 10-Q's year-to-date interest paid is zero | **Yes.** It changes F6, so it needs the owner's decision | TTAN (should read zero debt), plus a company with real debt as a control | TTAN: Unknown becomes net cash |
| D3 | No check on share-count scale | Compare diluted shares with the cover-page count, falling back to public float. A ratio outside 0.1–10 gives a status of `NOT_EVALUABLE: share scale` | Adds a data-quality gate. It changes which companies are shown, so it needs the owner's decision | NTNX (flagged); the sweep shows no false positives on 125 others | NTNX withheld at the screen, not later |
| D4 | RPO is taken with no age limit | Use RPO only if its date is within 400 days of the run date | Display rule (filters what a reader sees), so it needs the owner's decision | FIX's 2018 value and UBER's 2023 value are dropped | Stale RPO is no longer shown |
| D5 | Capitalised software is left out of owner cash | **No change proposed.** Keep the SW-1 sensitivity beside every stress test | No | none | none |
| D6 | Working-capital swings, such as prepayments, sit inside owner cash | **No change proposed.** Keep the C1 check wherever stress tests run, and show it on every candidate | No | none | none |
| D7 | Yahoo's daily bar can have a null close late in the evening | Use `meta.regularMarketPrice` when its time is at or after 16:00 on the run date (BS1-AM-1, generalised) | No | The BS-1 files | Prices always on the intended date |
| D8 | The text reader's regex hung (GNRC) | Already fixed and verified on 85 documents | No | none | none |
| D9 | DD-1 sentence splitting broke decimals and dropped tables | Already fixed in DD-1. Move the splitter into a shared module used by UW-1's text extraction too | No | DD-1 extraction, before/after | UW-1 quotes may change wording; no numbers change |
| D10 | One missing year-to-date item drops all four items to the last fiscal year; pages did not show this | (a) Keep the all-or-nothing rule, but show the basis on every page (done). (b) Optional: let each item bridge between its 10-K and 10-Q concepts using an explicit list of equivalent concepts, such as `PaymentsToAcquireProductiveAssets` ↔ `PaymentsToAcquirePropertyPlantAndEquipment` | (a) No. (b) **Yes**: it changes the one-concept-per-item rule | The 17 companies still on the fiscal-year basis after TF-1 | Up to 17 more companies on a 12-month basis |

## Owner decisions

- **F-1.** Approve the no-rule-change fixes as one SQ-4 code release: D1, D7, D9, and D10(a), which is done. **Recommended.**
- **F-2.** Approve or reject each rule change separately: D2, D3, D4 and D10(b).
- **F-3.** After any fixes, rerun SQ-4 on the stored data for all passes. Report every label that changes, and get an independent review before any page is updated. **Recommended.**

No code has been changed for this proposal.
