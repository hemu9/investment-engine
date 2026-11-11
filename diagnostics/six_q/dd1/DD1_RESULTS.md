# DD-1 results, Part A: the real risk in the survivors' own numbers

**Basis:**
- Plan: `DD1_PLAN.md`, frozen at 5744896.
- Amendments: `DD1_AMENDMENTS.md`. AM-1 resumed Part A, added ACM and retired Part B, before any data was fetched. AM-2 fixed the extraction, after the first extraction had been seen.
- Data: nine 10-Qs, all HTTP 200; SEC count 501 of 520. The FY2025 10-Ks were already on disk.
- `SHADOW_ONLY`; no validation state.

**Records.** Claude recorded 16 records from the extracted sentences, in `dd1_metrics.json`. `dd1_check.py` verified that every quote appears verbatim in its filing and that every listed number appears in its quote: **16 passed, 0 dropped** (`dd1_checked.json`).

## Findings (SOURCE: company filings, unless marked derived)

**Adobe.**
- Total ARR:

  | Date | ARR | Growth |
  |---|---|---|
  | 2025-11 | $25.20B | +11.5% |
  | 2026-02 | $26.06B | +10.9% |
  | 2026-05 | $27.10B | +12.5%, including about $480M from the Semrush acquisition |
  | 2026-08 | $27.50B | +11.2%, including Semrush |

- **Derived:** excluding Semrush, growth was about 10.5% (2026-05) and about 9.2% (2026-08). The second figure assumes Semrush's ARR stayed about $480M. So growth is continuing but slowing.
- Q3 customer-group subscription revenue was $6.56B against $5.77B, +14%.
- Hosting and data-centre costs contributed 14, 16 and 22 points to the year-on-year rise in cost of subscription revenue over the last three quarters.
- UW-2's S1 rate is −9.3% a year. None of these measures is shrinking.

**GoDaddy.**
- Paying customers: 21.03M (2023), 20.51M (2024), 20.42M (2025), then 20.43M, 20.46M and 20.50M (2026-03, 06, 09).
- ARPU: $246, $250 and $253, against $225, $230 and $237 a year earlier.
- ARR: +5.8%, +5.7% and +5.1%.
- Applications and Commerce revenue: +11.0% and +9.0%.
- Retention is about 85% a year.
- **Reading:** customer count is flat to slightly down since 2023, and growth comes from revenue per customer. UW-2's S1 rate is −10.7% a year. None of these measures is shrinking.

**AECOM.**
- Backlog was $39.7B at 2025-09-30, +6.1%.
- Its 2026 10-Qs have no keyword sentence with a number: backlog, wins and net service revenue are not in their text. This is a **gap**, recorded and not filled.

## Not covered

- The future effect of AI. Filings show the past.
- AECOM's 2026 backlog trend.
- Customer-level evidence beyond ARR and RPO.
- Independent review.
