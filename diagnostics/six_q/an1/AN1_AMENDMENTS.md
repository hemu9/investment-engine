# AN-1 amendments

## AN1-AM-1: current data only (made after the first output was seen)

**Problem.** The first output (`an1_output_v1.json`, kept unedited) raised numeric flags for companies whose latest tagged period is old, such as companies acquired or delisted years ago (Activision 2023, L3 2019, Encana 2019).

**Change.** Numeric flags B1–B5 and B7–B9 are kept only if the latest period they use ends on or after 2026-03-31. For B7, that is the earlier of the latest net-income and operating-cash fact dates. B6 keeps its own frozen limit (an impairment period ending on or after 2025-12-01). Event flags are unchanged. Dropped flags are kept under `dropped_as_stale`. This is mechanical, and no cut-off changed.

### Correction to AN1-AM-1 (after review 4, M3)

The sentence "This is mechanical, and no cut-off changed" was wrong:
- AM-1 adds a date cut-off (2026-03-31) that decides which flags the owner sees.
- It was made after the first output was seen, and the owner has not approved it.
- It hides 38 flags. Some rest on years-old data (Nike 2011, Danaher 2020). Others are live companies whose latest figures are from late 2025 (AerCap, Wix, Andersons, Perrigo).

The page lists all 38. The script is `an1_am1.py`. Keeping or reverting the filter is the owner's decision (OPEN_DEFECTS D22).

## Owner decisions of 2026-11-12 (after review 4)

The owner answered "let's do everything from 1-3", then chose on two follow-up questions: keep the old-data filter, and fix both lookups.

### AN1-AM-1: approved and kept (D22 resolved)

With AN1-AM-2 applied, the filter hides 35 flags:
- 33 rest on figures the company stopped reporting years ago (for example Nike's inventory to 2011, Danaher's cash to 2020), or come from companies that no longer file.
- Two are recent: Andersons (cash, to December 2025) and Perrigo (cash, to September 2025).

All hidden flags stay listed on the page.

### AN1-AM-2: latest figure across concepts (D21 fixed; review 4 C1 and m13)

- **`quarter_rev`** now takes the latest quarter, with a year-ago quarter, across the revenue concepts. This is what AN1_PLAN defines ("the latest quarter's revenue growth"); the code had taken the first concept with any match.
- **`latest_instant`** now takes the most recent balance across its concepts.
- **B1–B4** now count the revenue quarter in their `end` date, so AN1-AM-1 also tests the revenue date.
- **The frozen versions are kept** as `quarter_rev_first` and `latest_instant_first`. `an1_output_v1.json` and `an1_output.json` are the record before AM-2.

**Result:** `snapshots/flags_2026-11-11_am2.json`, same data as `flags_2026-11-11.json`; `changes_2026-11-11_am2.md` lists the differences.
- **Gone:** 12 false flags — NVIDIA B1–B4, Belden B1–B2, Teradyne B1–B2, Lumentum B1, Textron B1, Ball B1 and Targa B2.
- **New:** ADP B5 (cash collapse) and Exxon Mobil B2 (receivables).
- **Also gone, but already hidden by AM-1:** AerCap B1/B3 (false), Wix B5 and Genesis Healthcare B2.
- **Three or more flags:** 10 companies (was 12). NVIDIA and Belden drop off.

**Checks.**
- `an2/flags_pit.py repro`: the "adopted" rules reproduce `flags_2026-11-11_am2.json` for all 731 non-financial companies, with and without the point-in-time filter.
- The "as built" rules still reproduce `an1_output.json`.
