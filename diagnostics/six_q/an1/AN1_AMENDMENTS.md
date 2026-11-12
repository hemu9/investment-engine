# AN-1 amendments

## AN1-AM-1: current data only (made after the first output was seen)

**Problem.** The first output (`an1_output_v1.json`, kept unedited) raised numeric flags for companies whose latest tagged period is old, such as companies acquired or delisted years ago (Activision 2023, L3 2019, Encana 2019).

**Change.** Numeric flags B1–B5 and B7–B9 are kept only if the latest period they use ends on or after 2026-03-31. For B7, that is the earlier of the latest net-income and operating-cash fact dates. B6 keeps its own frozen limit (an impairment period ending on or after 2025-12-01). Event flags are unchanged. Dropped flags are kept under `dropped_as_stale`. This is mechanical, and no cut-off changed.
