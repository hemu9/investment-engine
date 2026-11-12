# AN-1: filing anomaly scan, as research leads (frozen before any AN-1 result)

**Status: frozen when first pushed**, before anything is computed. No new data: the submissions and companyfacts already on disk are used, fetched 2026-11-10 and 11.

**Authority.**
- On 2026-11-11 I offered: "A filing anomaly scan: have me read the latest quarterly reports for unusual footnote changes, such as big jumps in signed future revenue, auditor changes, going-concern warnings or sudden inventory builds, and list what turns up. That's research leads, not a buy list."
- The owner replied "2".
- The cut-offs below are Claude's (Phase 0 §11), fixed here before any result.

`SHADOW_ONLY`. A flag is a reason to read further, not a judgment that something is wrong or cheap. There is no ranking or score.

**Going-concern warnings** sit in filing text that companyfacts doesn't carry. This pass does not read them; the page says so.

## Companies

Every company with both a submissions file and a companyfacts file on disk. That is the BT-1 universe plus the AI set, BS-1, CL-1, CK-1, VN-1 and BX-1 companies: about 800.
- The excluded companies are never on disk.
- Numeric flags B1–B9 skip financials and REITs (SIC 6000–6999).

## A. Event flags (filing index; filed 2026-05-01 to 2026-11-11)

| Flag | What it is |
|---|---|
| A1 | 8-K item 4.01: change of auditor |
| A2 | 8-K item 4.02: earlier financial statements no longer to be relied on (a restatement) |
| A3 | Form NT 10-Q or NT 10-K: a late-filing notice |
| A4 | 8-K item 2.06: material impairment |
| A5 | 8-K item 3.01: delisting notice or listing-rule failure |
| A6 | 8-K item 1.03 or 2.04: bankruptcy, or a debt-acceleration event |

## B. Numeric flags (companyfacts; latest reported period against the same period a year earlier)

| Flag | What it measures | Cut-off |
|---|---|---|
| B1. Inventory building | Inventory growth minus the latest quarter's revenue growth | 30 percentage points or more, with inventory at least 5% of annualised quarterly revenue |
| B2. Receivables building | Receivables growth minus revenue growth | 30 points or more, with receivables at least 5% of annualised revenue |
| B3. Prepayment swing | 12-month change in customer prepayments (contract liabilities, current) | At least 10% of annualised revenue, up or down |
| B4. RPO swing | Remaining performance obligations, 12-month change | +50% or more, or −25% or less, with RPO at least 10% of annualised revenue |
| B5. Cash collapse | Cash plus short-term investments | Fell 50% or more, and the fall is at least 5% of total assets |
| B6. Large write-off | Goodwill impairment in the latest fiscal year or year-to-date | 5% or more of goodwill |
| B7. Profits not backed by cash | 12-month net income minus operating cash flow, divided by total assets | 10% or more |
| B8. Heavy dilution | Weighted diluted shares, latest quarter against a year earlier | Up 10% or more, with no split event in between |
| B9. Debt spike | Debt (the SQ-3 F6 concepts, latest balance) | Up 50% or more, and the rise is at least 10% of total assets |

Each flag stores the values behind it, and the periods and concepts used. A flag that can't be computed (concept not tagged) is simply not raised, and coverage counts are reported.

## Page

- One section per flag, alphabetical. Each row: the company, the value, its screen label where known, and its distance from its 1-year high where a chart is on disk.
- Plus a list of companies with **three or more different flags**, alphabetical.
- **Limits stated:**
  - XBRL tagging varies, and companyfacts can lag the filing index (D11);
  - flags are mechanical, and many will have innocent explanations (acquisitions, seasonality, new contracts);
  - not independently reviewed.
