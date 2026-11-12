# UW-2 results: stress tests for the seven "lopsided on price" companies

**Rules:** `UW2_RULES.md`, frozen at 4840419 before any UW-2 number was computed.
- `SHADOW_ONLY`. Not a buy or sell call.
- Prices are Yahoo live prices from 15:28 to 15:29 New York on 2026-11-10, as stored in UW-1. They are not the close.
- All numbers come from `uw2_output.json` and `uw2_checks.json`.

## S1 and S2 (frozen tests)

| Company | UW-1 bear return | S1: spare cash can shrink this much a year before a 0% return | S2: TTM owner cash ÷ 3-fiscal-year mean | S2: bear return from the 3-year mean |
|---|---|---|---|---|
| ADBE | +7.5% | −9.4% | 1.33 | +3.3% |
| FIX | +1.9% | −4.7% | 3.19 | −11.5% |
| GDDY | +9.1% | −10.7% | 1.49 | +3.3% |
| IBM | +0.3% | −3.3% | 1.15 | −1.5% |
| INTU | +3.7% | −6.3% | 1.47 | −1.3% |
| TTD | +1.6% | −4.4% | 2.56 | −9.4% |
| UBER | +1.1% | −4.0% | 1.73 | −5.6% |

**Reading S2 fairly.** A business that is genuinely growing has TTM owner cash above its three-year mean, so S2 is harsh on fast growers such as TTD, UBER and INTU. S2 measures how much the bear result leans on the latest year. It does not forecast that the latest year won't hold.

## POST HOC data checks (`uw2_checks.py`; not in the frozen rules)

These were run on all seven after S2 showed large TTM-to-mean ratios.

| Company | C1: 12-month change in customer prepayments, as a share of TTM owner cash | C2: operating cash ÷ net income, last three fiscal years |
|---|---|---|
| ADBE | +$709M (8%) | 1.35, 1.45, 1.41 |
| FIX | **+$2,138M (89%)**: $1,734M at 2025-09-30, $3,872M at 2026-09-30 | 1.98, 1.63, 1.16 |
| GDDY | +$118M (8%) | 0.76, 1.37, 1.83 |
| IBM | no current concept | 1.86, 2.23, 1.25 |
| INTU | +$53M (1%) | 1.65, 1.60, **1.94** |
| TTD | no current concept | 3.34, 1.88, 2.24 |
| UBER | no current concept | 1.90, 0.72, 1.00 |

**FIX.** Almost all of the TTM owner cash that UW-1 used is customer prepayments received ahead of the work. That cash reverses as projects are completed. SQ-3's owner-cash definition (operating cash flow minus capex minus stock-based compensation) does not remove working-capital swings. FIX's "lopsided on price" result therefore rests on prepayment timing. The rule is unchanged here; this is reported as a finding.

**INTU.** Operating cash rose to 1.94× net income in FY2026, against about 1.6× before, and prepayments were flat. The cause is not established. INFERENCE (unverified): a temporary cash-tax benefit, such as the 2025 US change restoring immediate R&D expensing, would produce this pattern. Check before relying on FY2026 cash.

## Not covered

- Company-specific bear cases. In particular, AI replacing what ADBE, GDDY, INTU, TTD and UBER sell, which is the group's open question.
- Backing (validation) evidence.
- Independent review of SQ-3, UW-1 or UW-2.
- Closing prices. UW-2 is rerun when UW-1 is rerun at the close.

> **Note (review 3, m8).** The figures above are at live prices. The closing-price rerun (`CLOSE_REFRESH_2026-11-10.md`) gives the same 7 lopsided companies and the same survivors, ADBE and GDDY.
