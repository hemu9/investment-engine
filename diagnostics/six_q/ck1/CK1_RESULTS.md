# CK-1 results: Check Point Software (CHKP)

**Basis:**
- Plan `CK1_PLAN.md`, frozen at 9bca13d. `SHADOW_ONLY`.
- **Implementation note (mechanical, applies to CHKP only).** The plan's 20-F exception is applied by presenting CHKP's 20-F filings and facts to the unchanged SQ-4 and UW-1 code as its annual report, relabelling form "20-F" as "10-K" in memory only. Files on disk are untouched. The first attempt, which patched only the gate, left every item "missing", because `annual_last` reads 10-K facts only.
- **The earnings release** is the 6-K's primary document (`zk2636310.htm`), not a separate exhibit. It was fetched as the plan's earnings-release request.
- **Requests:** SEC 4, 1738 of 2,400 used; Yahoo 1.

## Screen (fiscal 2025, close $144.57 on 2026-11-10)

| Item | Value |
|---|---|
| Market value | $15.9B |
| Owner cash | $967M strict |
| Q1 | Common growth on both bases |
| Q2 | Growing |
| Q4 | Net cash ($517M; $1,972M of convertible notes against cash and current securities) |
| Bear / base / bull | +1.7% / +16.5% / +23.4% |
| Lopsided on price | Yes |
| S1 | −4.5% a year |
| S2 (3-year mean) | +0.8%, so it survives both stress tests by a thin margin |
| C2 (operating cash ÷ net income) | 1.24, 1.24, 1.13 |

## Context

**Q3 2026 release** (10 quotes verified, `ck1_checked.json`):
- revenue $670M, −1%;
- security subscriptions $339M, +11%;
- products and licences $105.5M against $130.4M;
- RPO $2.5B, +5%;
- nine-month operating cash $881.0M against $923.8M; stock-based compensation $170.5M against $149.2M;
- Q3 buybacks: $325M.

**POST HOC 12-month approximation** (fiscal 2025 plus nine months of 2026 minus nine months of 2025; mixes audited and unaudited figures; not a screen input):
- owner cash about $900M;
- bear +0.7%; S1 −3.7%; about 18× owner cash.

**Valuation history.** Price ÷ owner cash per share at each annual-report filing date: 16×, 18×, 17×, 22×, 30× and 16× (2020–2025). Today: 16×.

**Insiders** (BK-1 data sets, 2025-10-01 to 2026-09-30):
- no open-market purchases;
- 7 sales ($12.2M) by 6 insiders;
- 2 Forms 4 after the window, not read.

**Buybacks:** $1.4B over the TTM (8.8% of market value). The share count fell 5.0% a year over 5 years.

**Margins:** operating margin 43.8% (2020) → 30.5% (2025).

## Not covered

- Validation evidence.
- The competitive threat to product sales.
- Independent review.
- The BT-1 draft found no consistent edge for screen-passing companies.
