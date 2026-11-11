# Closing-price refresh of SQ-3, UW-1 and UW-2 (2026-11-10), and the share-count sweep

## The closing-price runs

**SQ-3 close run.** `sixq3_output.json` and `SIXQ3_RESULTS.md` come from background job `sixq3_fetch.py prices` plus `sixq3.py`, which ran after 16:30 New York as SQ3_RULES and AM-5 require. Their 78 Yahoo fetches are in the manifest.

| Measure | Close | Live (mid-afternoon) |
|---|---|---|
| Evaluated | 72 | 72 |
| Not screened out | ADBE, ADSK, FIX, INTU, NVT, POWL, PTC, QCOM, STRL | same |
| Green on both bases | 20 | same 20 |

**UW-1 at the close.** As its rules require: the fixed 20 companies, with the SQ-3 close used where available (all 20).
- Lopsided on price: ADBE, FIX, GDDY, IBM, INTU, TTD, UBER, the same as at live prices.
- The live output is kept as `uw1/uw1_output_live.json`.

**UW-2 at the close.** Rerun under UW2_RULES ("when UW-1 is rerun at the close, UW-2 is rerun").
- No company joined or left.
- Positive in both tests: ADBE (bear +7.4%, from the 3-year mean +3.2%) and GDDY (+9.2%, +3.3%).
- The live outputs are kept as `uw2/uw2_output_live.json` and `uw2/uw2_checks_live.json`.

## Page text updated to closing figures

| Page summary | Changes |
|---|---|
| `narrative.json` | "At the 10 November close". Intuit needs 0.4% (was 0.2%). The Trade Desk 2.2% (was 2.1%). Uber "about 17%" (16.5%; "about 16%" was rounded down in the live text) |
| `uw1/uw1_narrative.json` | Adobe buybacks 9.9% of market value (was 10.0%). Intuit 5.7% (was 5.8%). Other 13, bull case "12–20%": **a correction**, because the live text said 13–20% and the lowest is 12.3% at both prices |

## Share-count sweep: the BS1-AM-2 test applied to earlier passes (post hoc, no new data)

The script is `share_scale_check.py`.

| Pass | Result |
|---|---|
| SQ-3 (close and live), 72 companies | No scale error. 14 have no usable cover-page count (likely multi-class tagging), and WDAY's count is from 2018 |
| BS-1 | NTNX is the only scale error (already withheld) |
| TTAN | Not affected: 95.86M shares, matching its filings |

**Second check for the companies without a usable cover count.** Each company's market value was compared with its own reported public float (`dei:EntityPublicFloat`). Every ratio is between 0.23 (TTD, whose price has fallen) and 7.55 (VICR, where an insider holds a large stake), with none near 0.001. So there is no sign of a thousand-fold error.
