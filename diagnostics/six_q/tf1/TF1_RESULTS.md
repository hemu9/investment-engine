# TF-1 results: the 19 stale-figure companies with a date-based year-to-date fallback (sensitivity)

**Basis:** plan `TF1_PLAN.md`, frozen at bd61781. Outputs are `tf1_sq3.json` and `tf1_output.json`. One new request: FTNT's 10-K (SEC count 513 of 540). The original outputs are unchanged.

**Effect of the fallback.** Only 2 of the 19 move to a 12-month basis. The other 17 still miss at least one item in their latest 10-Q. Usually that is a concept that differs between the 10-K and the 10-Q, which the frozen one-concept-per-item rule does not bridge.

| Company | Owner cash (stored → 12-month) | Q1 (strict / generous) | After underwriting |
|---|---|---|---|
| ACM | $623M → $162M (to 2026-07-03) | common / common → **rare / rare** | Not underwritten. This confirms the independent recheck: on current figures AECOM is not even "price needs common growth" |
| FTNT | $1,946M → $3,244M (to 2026-09-30) | above-average / above-average → **common / common** | Underwritten: bear −5.0%, base +7.4%, bull +13.9%. Not lopsided |

**Consistency check.** CMI and MLM, which stay on the FY0 basis and were green, reproduce BS-1's results exactly:
- CMI: bear −4.66%.
- MLM: bear −0.93%.

**Net effect on the candidates list.** None, beyond AECOM's removal, which is already applied. No company becomes lopsided in the sensitivity.

> **Review 3 (m15 / SQ-4 M1).** FTNT's $3,244M pairs capex from two filings. On the latest filing's own pair it is about $3,127M, bear about −5.4%. The conclusion is unchanged.
