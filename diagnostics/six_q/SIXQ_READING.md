# SQ-1: how to read the results (INFERENCE, model-written; not a recommendation)

Written by Claude after the run, so it is **post hoc**. The rules are in `SQ1_RULES.md` (frozen at `3745455`) and the amendments in `SQ1_AMENDMENTS.md`. Every number below comes from `sixq_output.json`. Prices are the 2026-11-09 close (Yahoo, D14). Everything here is `SHADOW_ONLY`.

## Coverage

**144 tickers in all.** 104 were checked:
- **15 excluded by the owner:** MSFT, V, AXP and CRM, plus 11 financial firms.
- **19 not checked:**
  - 14 file 20-F or 40-F reports: ALC, ARM, ASML, BN, CHKP, GFS, MNDY, NVO, RACE, RELX, SE, SPOT, TSM and WIX.
  - 5 have no SEC filer match: CSU.TO, TOI.V, WKL.AS, EXPN.L and CFLT. CFLT's absence from SEC `company_tickers.json` was not investigated; it may reflect a corporate action.
- **6 not evaluable:**
  - ABNB, APP and VEEV tag no standard capex concept;
  - HEI and MELI tag no standard SBC concept;
  - MCD tags its share counts in millions (AM-5).

## What the results show

1. **Q1, what the price assumes.** Among the 104:
   - **45 `PLAUSIBLE`:** the price needs owner-cash growth that at least a quarter of companies their size achieved;
   - **31 `DEMANDING`** (5–25%);
   - **8 `RARE`** (1–5%);
   - **13 `VERY_RARE`** (under 1%): AKAM, CRWD, DDOG, ESTC, FROG, LLY, MDB, META, MPWR, PANW, PLTR, TEAM and ZS;
   - **7 `NOT_SOLVABLE`,** because owner cash is negative today: AMZN, GOOGL, IOT, NET, RBRK, S and SNOW.

   Most fast-growing software and security companies fall in the last two groups, as Cloudflare did.

2. **Heavy investment breaks the method.** Over the trailing twelve months:
   - Alphabet's capex was $159.8B against $179.6B of operating cash flow, and Amazon's $215.2B against $168.3B.
   - After SBC, their owner cash is negative, so the price cannot be read on today's owner cash.
   - META's owner cash is about $1.7B on a $1.65T market value.

   SQ-1 charges all capex, growth capex included. These prices are bets that today's AI spending will earn returns later. **The screen cannot judge that bet; it only shows that today's cash does not support the price.**

3. **One boom year can fool it.** Micron passes the automated checks, but its revenue went $15.5B (FY2023) → $37.4B (FY2025) → $133.2B (FY2026). Its operating margin ranged from −37% to +75% in five years.
   - A trailing-twelve-month screen treats a peak year as normal.
   - Micron's pass should be read as **unreliable**. It is a memory-chip cycle, and the rules do not normalize through the cycle.

4. **Unknown is not unsafe.** 39 companies are `UNKNOWN` on Q4, mostly because their filings tag no standard long-term-debt concept. Some have no debt, but others carry debt under standard concepts the rule's list does not include. Domino's (DPZ) tags about $4.9B as LongTermDebtAndCapitalLeaseObligations (3,559.1 noncurrent + 1,326.8 current), so assuming zero would be wrong.
   - The rule does not assume zero, so these companies cannot pass the automated checks.
   - Fourteen companies pass both price tests (Q1 `PLAUSIBLE` and Q6 `BEATS_HURDLE`) but have a Q4 of `UNKNOWN`: CPRT, DECK, DPZ, DUOL, GDDY, HUBS, MDT, NVR, RDDT, TTD, ULTA, VRSK, WM and WSO. Several of them also fail Q2 (dilution, a shrinking result or too little history), so a known debt figure would not on its own add them.

5. **Dilution is common.** 35 companies grew their diluted share count by more than 2% a year over five years. Stock pay is a real cost across most of the software list.

## The 16 that pass the four automated checks (alphabetical; not a buy list)

ADBE, ADP, ADSK, BR, FDS, FIX, INTU, MCO, MU, PAYX, PCTY, PTC, RMD, ROL, SYK and TYL.

**INFERENCE.** Apart from Micron, these are mostly mature, profitable businesses: payroll, financial data, design and tax software, medical devices and pest control. Their prices need modest growth: the implied owner-cash growth is −2.8% to 10.2% a year, against 9.5% to 54.8% for the `DEMANDING` to `VERY_RARE` groups. The ranges sit close together because the cut-offs depend on each company's size class.

**Before any of them means anything,** each still needs:
- Q3's mechanism: why competitors cannot take the profits, with evidence beyond the company's own account;
- Q5: whether you understand how it makes money;
- a check that today's cash is normal and not a peak (Micron fails this).

## Limits that matter most here

- **The thresholds are judgment, not calibration:** a 10% hurdle, a 5% exit yield and a 2.5% inflation rate.
- **The comparison is approximate.** Owner-cash growth is compared with base rates of sales growth, which is harsh on companies whose margins can still widen.
- **SBC is charged at expense.** Where grants exceed expense, as at Cloudflare, this understates its cost.
- **The test of whether this works is prospective.** Record these verdicts, then compare them with outcomes and with an index fund over the next years. No claim of usefulness is made yet.
