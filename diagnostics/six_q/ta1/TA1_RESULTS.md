# TA-1 results: trustworthy turnaround screen

**Plan:** `TA1_PLAN.md` (8406b7b). `SHADOW_ONLY`. Untested (no point-in-time backtest). **Page:** https://claude.ai/artifact/AhbNZQEV13sjJM5pgewzVv

## Funnel

565 companies were evaluated. Skipped:
- 152 with no ticker or no price on disk;
- 103 financials and REITs;
- 14 with no annual revenue.

| Test | Passed |
|---|---|
| T1 (in trouble) | 99 |
| T2 (recovering) | 26 |
| T3 (survives) | 219 |
| T6 (priced for little recovery) | 119 |
| **All four (stage 1)** | **4:** CPRI, LYB, AAP, NOV |

## Stage 2

| Company | Insider buyers (officers or directors) | 13D | Active 13F net, Mar → Jun 2026 | Pay vote | Verdict |
|---|---|---|---|---|---|
| NOV | Director C. Kendall, $1.01M | — | **+28.7M** (First Eagle +25.0M, T. Rowe +7.9M) | 98.4% | **Candidate** |
| CPRI | Chairman and CEO J. Idol, $0.99M | — | −7.5M | not parsed | **Candidate** |
| LYB | EVP K. Foley, $0.25M | Access Industries about 20% (latest: internal reorganisation) | −10.4M (Dodge & Cox −16.8M) | 96.7% | **Candidate** (weak signals) |
| AAP | none | — | −0.4M | 97.8% | Not a candidate |

**Full pages:**
- NOV: 32.9× 12-month owner cash, not lopsided. Type view (mid-cycle) +17.8%. Debt label "Heavy debt".
- CPRI: lopsided on price, fails stress (S2 −4.8%).
- LYB: refused by UW-B (path B: diluted shares not tagged).

## TA1-AM-1 (made after the first stage-2 output was seen, before any page)

The first stage-2 13F count used original 13F-HR filings only. CalSTRS's original 2026Q2 filing overstated its holdings (for example 15.8M LYB against 0.3M) and was restated the same day. That produced phantom "active buying".

Fix: EX-1's established filing rule (a restatement replaces the original; new-holdings amendments add). As a result, AAP lost its only trust signal and is no longer a candidate.

## Limits

- Prices for stage 1 are the latest on disk (2026-11-10 for the four).
- Normal-year valuation was not shown to beat 12-month valuation in VM-1.
- Not independently reviewed.
