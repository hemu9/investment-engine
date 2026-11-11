# GD-1: Adobe's and GoDaddy's own forecasts from their latest earnings releases (frozen before any new data)

**Status: frozen when first pushed**, before any GD-1 document is fetched.

**Authority.** The owner wrote: "let's keep going until the reset. think of something useful. be creative". The rules are Claude's (Phase 0 §11). `SHADOW_ONLY`.

**What this is not:**
- Company guidance is a forecast by management. It is recorded as **SOURCE (company), forward-looking**, never as fact, and never as Claude's estimate.
- It does not change any screen result.

## Data

Up to 4 SEC requests through `sixq_fetch._get`, under the SEC cap of 540 (513 used):
- the `index.json` of each company's latest Item 2.02 8-K named in its submissions file on disk: ADBE filed 2026-09-10, GDDY filed 2026-10-29;
- the exhibit 99.1 document listed in that index. If no file is clearly the 99.1 exhibit, the record says so and nothing is guessed.

## Extraction and recording

The same method as DD-1 (with the DD1-AM-2 splitter):
- **Mechanical extraction:** every sentence or table window containing "outlook", "expect", "expects", "targets", "guidance", "fiscal 2026", "fiscal 2027", "full year", "fourth quarter", "Q4" or "2027", together with a number.
- **Recording:** Claude records forward-looking figures only (revenue, ARR or bookings, EPS or free cash flow ranges, growth rates), each with an exact quote.
- **Deterministic check:** every quote must appear verbatim in the normalised exhibit text, and every listed number in its quote. Any record that fails is dropped and listed.

## Output

- `gd1.py`, `gd1_extract.json`, `gd1_metrics.json` and `gd1_checked.json`.
- A "what the company itself expects" line under each survivor's watch list on the candidates page, with each figure's date and source.
