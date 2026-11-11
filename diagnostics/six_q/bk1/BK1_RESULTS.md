# BK-1 results: insider open-market trades

**Basis:**
- Plan: `BK1_PLAN.md`, frozen at 318dde2.
- Data: the SEC data-set page plus four quarterly Form 3/4/5 data sets (2025q4, 2026q1, 2026q2, 2026q3), all HTTP 200. The SEC count is now 492 of 500.
- Filing-date window: 2025-10-01 to 2026-09-30. Forms 4 filed after the window are counted per company, not read.
- All numbers come from `bk1_output.json`. `SHADOW_ONLY`; no validation states.

**Coverage.** 126 companies:
- the SQ-3 AI set (included);
- BS-1 (included, excluding NTNX);
- TTAN.

42 of them had at least one open-market purchase (code P) in the window.

## The 13 "lopsided on price" companies (alphabetical by name)

| Company | Insider purchases | Insider sales (context only) |
|---|---|---|
| AECOM (ACM) | $699K. CEO $300K (2026-05-14), president $298K (2026-06-16), CFO $101K (2026-05-14), all at about $71 | $3.2M, 2 people |
| Adobe (ADBE) | $1.9M. One director, 10,000 shares at $194.51 (2026-06-25) | $50.8M, 3 people |
| Comfort Systems (FIX) | none | $185.2M, 12 people |
| EQT | none | $24.3M, 8 people |
| Expand Energy (EXE) | $877K. Interim CEO, CFO, one director (latest 2026-06-12) | none |
| GoDaddy (GDDY) | **none** | $13.2M, 7 people |
| IBM | $417K. Three directors (latest 2026-02-25) | $5.8M, 1 person |
| IES Holdings (IESC) | none | $255.8M, 15 people |
| Intuit (INTU) | $542K. One director (2026-05-26) | $358.5M, 5 people |
| SanDisk (SNDK) | none | $132.7M, 7 people |
| Sanmina (SANM) | $100K. One director (2026-01-30) | $43.0M, 9 people |
| The Trade Desk (TTD) | **$148.1M.** The CEO, also a 10% owner: 6.0M shares at $23.49–25.08 (2026-03-02 to 03-04), one Form 4 (0001671445-26-000004). Close on 2026-11-10: $15.42 | $5.8M, 2 people |
| Uber (UBER) | $16.9M. CEO $10.0M (141,000 shares at $70.96, 2026-09-10); another officer $5.3M (2026-09-04); CFO $1.6M (2026-02-24) | $5.9M, 4 people |

**Grouping, per the plan.** Officer and director purchases share management's origin with company buybacks, so they are not independent corroboration of each other. The 13 have no purchases by outside 10%-owner investors in the window. The TTD buyer is a 10% owner, but he is also the CEO, which makes it management.

**Customer commitments, a separate origin.** SanDisk's tagged remaining performance obligations were checked against companyfacts:
- $41.6B at 2026-04-03;
- $59.8B at 2026-07-03;
- $88.9B at 2026-10-02.

Its 10-K describes long-term customer agreements with prepayments and security deposits. **Stale RPO values found in UW-1 output:**
- FIX: 2018-09-30;
- UBER: 2023-12-31.

The candidates page hides RPO older than 400 days.

## Not covered

- Trades filed after 2026-09-30.
- 13D/13G large-holder positions.
- Customer-level evidence beyond RPO.
- Any judgment of motive.
