# TA-1: trustworthy turnaround screen (frozen before any TA-1 data or result)

**Status: frozen when first pushed.**

**Authority.** On 2026-11-13 the owner asked: "are there any trustworthy companies attempting turnarounds right now? is this the right angle". The proposal (six tests) was then approved: "yes". This is a new screen (CLAUDE.md change control), and the rules are Claude's. `SHADOW_ONLY`. Passing is a reason to research, not a buy signal, and not a `VALIDATED_ASYMMETRY` classification.

**Untested.** It has no point-in-time backtest. VM-1's mid-cycle method was "not distinguishable" from today's method, leaning worse. The page says so.

## Universe

Companies in the latest AN-1 snapshot (`an1/snapshots/flags_2026-11-11_am2.json`) with companyfacts and submissions on disk, excluding:
- financials and REITs (SIC 6000–6999), whose turnaround tests differ;
- excluded companies.

## Stage 1 (data on disk, no requests)

Inputs come from `vm.metrics` at T = 2026-11-13: annual series, 12-month figures and balances.
- **Price:** the latest close in the newest price chart on disk for the ticker (`bt1.tickers`, BT1-AM-3), with its date recorded.
- **Market value:** that price × the latest quarterly weighted diluted shares, restated for clean splits after that quarter's end (FX-1 D24 rule).
- **Normal owner-cash margin:** the median annual owner-cash margin over FY−9..FY0. It needs at least 6 years and must be above 0.
- **Normal owner cash** = normal margin × 12-month revenue.

| Test | Rule |
|---|---|
| T1. Was in trouble | The lowest annual owner-cash margin over FY−2..FY0 is at least 5 points below the normal margin |
| T2. Recovery in the numbers, not promises | The 12-month owner-cash margin is at least 3 points above that trough, **and** the operating margin of each of the latest two quarters (3-month facts) is above the same quarter a year earlier |
| T3. Survives a slow fix | Net debt (debt − cash − short-term investments) is 0 or less, or at most 3 × normal owner cash |
| T6. Price assumes little recovery | Market value ÷ normal owner cash is 15 or less |

## Stage 2 (stage-1 passers only)

| Test | Rule |
|---|---|
| T4a. Insiders | Open-market purchases by officers and directors in the Form 3/4/5 data sets on disk (Forms 4 filed 2025-10-01 to 2026-09-30): number of distinct buyers and dollars |
| T4b. Activists | Schedule 13D filings since 2024-11-13 in the company's submissions. Each is fetched and its Item 4 quoted |
| T4c. Institutions | 13F March → June 2026 (data sets on disk): holders and net shares; and active managers' net change, where active means not index or passive (EX-1 name list) |
| T5. Shareholders not in revolt | The latest 8-K item 5.07 is fetched. Say-on-pay is read where the numbers can be parsed and checked verbatim; otherwise "not parsed" |

### Pass rule: "trustworthy turnaround candidate"

**All of:**
- T1, T2, T3 and T6;
- at least one trust signal: one or more officer or director open-market buyers, **or** a 13D filer, **or** active managers net adding in 13F;
- no revolt: say-on-pay is not below 70%, and no director is below 70% where parsed.

Companies that pass stage 1 but miss the pass rule are listed with what they lack.

## Output

- `ta1_output.json`, `TA1_RESULTS.md`.
- One UW-B page per candidate (fresh price), with the UW-B type view.
- One TA-1 page with every stage-1 passer and its signals. For each it shows the price ÷ 12-month owner cash **and** the price ÷ normal owner cash, plus the base-case return on normal owner cash: `solve_r`, UW-1 base growth, 5% exit.

## Caps

| Source | Cap | Used |
|---|---|---|
| SEC | 2,400 | 1,901 |
| Yahoo | 1,300 | about 1,013 |

Stage 2 fetches about 2 SEC documents per stage-1 passer. UW-B fetches only for candidates.
