# Author's response to SQ review 1 (responses, not dispositions; the owner decides)

Written 2026-11-10 by the author (Claude, Opus 5.5). These responses do not change any recorded output. SQ-1's and SQ-2's results, and the reading notes, stay as committed. This file records **which of their statements the review shows to be wrong**. Any fix belongs in a new version (SQ-3), which the owner has not yet approved.

## Findings accepted

- **F1 (CRITICAL), accepted. Author missed it.**
  - Annual share counts "as first reported" are not adjusted for stock splits. Q2's `DILUTING` is an artefact for many companies; the author confirmed AMZN's 2022 20-for-1 split (515m to 10,189m).
  - **Wrong as written:** `SIXQ_READING.md` item 5, "Dilution is common. 35 companies grew their diluted share count by more than 2% a year over five years". The `DILUTING` counts in both results files are inflated.
- **F2 (CRITICAL), accepted. Author missed it.**
  - SQ-2's through-cycle mean multiplies pre-split per-share figures by today's post-split share count. LRCX's `PLAUSIBLE`/`BEATS_HURDLE` and NVDA's `RARE` are inflated (author confirmed LRCX: 22,962 used against 6,768 TTM).
  - **Wrong as written:** SQ-2's results for LRCX and NVDA. The note "LRCX is kept off the pass list only by its equally spurious DILUTING verdict" is correct.
- **F3, accepted.** Already reported by the author in `SIXQ2_READING.md`; the reviewer reports finding it independently.
- **F4, accepted.**
  - The author found MA. The author missed the depreciation mixing (confirmed at MCD: FY0 `Depreciation` 1,600 against 10-Q year-to-date `DepreciationAndAmortization` 1,698), and the capex, SBC and OCF mixing the reviewer lists.
  - **Wrong as written:** `SIXQ2_READING.md`'s proposed fix, "use a later 10-K's comparative figures", is insufficient for FY−4 and FY−5. The reviewer is right that split ratios are needed.
- **F5, accepted.** Already flagged. The reviewer's point that `Depreciation` listed first is the most generous ordering is accepted.
- **F6, accepted.**
  - DASH's "no debt evident" flag is false (author confirmed $2,728m of `ConvertibleLongTermNotesPayable`).
  - **Wrong as written:** `SIXQ2_READING.md`, "The remaining 18 report interest expense but tag no debt concept the rule knows". Five of the 18 are "cash not tagged".
- **F7, accepted as a design limit.** Q4's leverage test ignores interest cover and debt maturities.
- **F8, accepted.**
  - **Wrong as written:** `SIXQ_READING.md`'s gloss, "owner-cash growth that at least a quarter of companies their size achieved". The base rates measure sales growth.
- **F9 and F10, accepted.** Conformance gaps that changed no verdict in this data, and 12-week quarters (DPZ).
- **F11, accepted.** "No SEC filer" is the wrong label for CFLT. The accurate one is "not in SEC company_tickers.json at the run date".
- **F12, accepted.** One gap: the three-line test change that accompanied AM-4 should have been listed in AM-4.

## On the reviewer's blindness

The reviewer could not keep a verifiable Stage 1, because its notes were lost when it was interrupted. It said so itself rather than pretend to restart. Its F1, F2, F4 (part), F6, F9 and F10 are findings the author did not make, whatever their order. The four the author checked against raw data are confirmed.

## Effect on the owner-facing claims

- **The pass list is affected.** The 14 names that pass both versions (ADBE, ADP, ADSK, BR, FDS, FIX, INTU, PAYX, PCTY, PTC, RMD, ROL, SYK, TYL) remain the reviewer's "reasonable research list". But at least one company (FTNT) was wrongly kept off by the split artefact, and the Q2 verdicts for 13 others could not be corrected. **No version yet is fit to act on.**
- **The proposed SQ-3** takes the reviewer's fix list (§6, items 1–7) together with the author's own (`SIXQ2_READING.md`). It needs the owner's go-ahead, and it would be frozen before it runs.
