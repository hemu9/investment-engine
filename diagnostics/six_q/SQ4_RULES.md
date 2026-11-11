# SQ-4: SQ-3 with the approved defect fixes (frozen before any SQ-4 rerun)

**Status: frozen when first pushed**, before `sixq4.py` is run on any company.

**Authority.**
- On 2026-11-10 the owner approved `proposals/SQ4_DEFECT_FIXES.md`: "let's do 1-3 inclusive". This covers F-1 (the fixes that change no rule) and F-3 (rerun with every changed label reported, and an independent review before any page is updated).
- Answering question F-2, the owner approved all four rule changes: D2, D3, D4 and D10b.

**Basis.** SQ3_RULES.md and amendments AM-1 to AM-5 stay in force except where this file changes them. `sixq3.py` is not edited. `sixq4.py` wraps its helpers. `SHADOW_ONLY`.

## Changes

| # | Change | Kind |
|---|---|---|
| D1 | **Date-aligned lookups.** When SQ-3's exact lookup (same accession and the 10-Q's report date) finds nothing, SQ-4 accepts a fact from the **same accession** whose period end is within 14 days of the report date. This applies to balance-sheet values (`instant`), quarterly shares (`quarter_value`) and year-to-date flows (`ytd_one`). If the same-accession search also fails, `ytd_one` uses TF-1's date-based fallback: same concept, period starting the day after the fiscal-year end, end within 14 days, and a prior-year period of matching length | Conforms the code to the rule |
| D10b | **Equivalent concepts.** When an item's chosen concept has no year-to-date pair, these equivalents are tried in order. An equivalent is used only if its own fiscal-year value at the same fiscal-year end is within 2% of the chosen concept's value; otherwise it is not used. Each bridge is recorded in the flags. Revenue: RevenueFromContractWithCustomerExcludingAssessedTax ↔ Revenues ↔ RevenueFromContractWithCustomerIncludingAssessedTax. OCF: NetCashProvidedByUsedInOperatingActivities ↔ …ContinuingOperations. SBC: ShareBasedCompensation ↔ AllocatedShareBasedCompensationExpense. Capex: PaymentsToAcquireProductiveAssets ↔ PaymentsToAcquirePropertyPlantAndEquipment. D&A: the SQ-3 DEP list, in order | **Rule change, owner-approved** |
| D2 | **Zero debt.** After compute3, if Q4 is "Unknown" only because interest or a debt-like balance was present, debt is set to 0 when both hold: (i) the most recent tagged debt fact (LongTermDebt, the DEBT_NONCUR and DEBT_CUR lists, or ShortTermBorrowings) dated on or after the last 10-K balance date has value 0, with no later positive debt fact; and (ii) the latest 10-Q's year-to-date `InterestPaidNet` is tagged as 0. Q4 is then relabelled with SQ-3's own table, and the change is flagged | **Rule change, owner-approved** |
| D3 | **Share-scale gate.** After compute3, the diluted shares used are compared with the latest cover-page count (dei, dated within 400 days of the run date). If that count is missing or stale, the market value is compared with the latest `dei:EntityPublicFloat`. A ratio outside 0.1–10 sets status to `NOT_EVALUABLE: share scale` | **Rule change, owner-approved** |
| D4 | **Stale RPO.** In UW-1's backing, an RPO dated more than 400 days before the run date is removed (set to null), and the reason is recorded | **Rule change, owner-approved** |
| D7 | **Closing print.** For any new price fetch on a run date: if the daily bar has no close, use `meta.regularMarketPrice` when its time is at or after 16:00 New York on the run date (BS1-AM-1, generalised). Stored prices in reruns are unchanged | Conforms the code to the rule |
| D9 | **Shared text splitter.** DD-1's DD1-AM-2 splitter moves to `textsplit.py`, which DD-1 and GD-1 import. UW-1's `sentence_at` splits only at ". " (full stop and space), so it never broke decimals; it is left unchanged and noted | Code refactor |

## The rerun (F-3)

`sixq4.py` reruns, on stored data with no new fetches:
- the SQ-3 close set;
- BS-1, at BS1-AM-1 prices;
- TTAN, at its stored price.

For every company it reports SQ-3 against SQ-4 for status, basis, every Q label, owner cash and market value, and lists each change. UW-1, UW-2 and the C1/C2 checks are then rerun on the SQ-4 output for the companies that are green on both bases, with D4 applied. Where a 10-K is missing, it is fetched under an SEC cap of 600.

**Pages.** No owner page is updated from SQ-4 until an independent review of SQ-4 has reported (F-3).

## Tests, written before the rerun (`test_sixq4.py`)

1. ACM's TTM becomes 12-month based (around $162M of owner cash), and its cash is read.
2. A calendar-quarter company (GDDY) is unchanged.
3. TTAN's Q4 becomes a known label with zero debt.
4. NTNX gets `NOT_EVALUABLE: share scale`.
5. A bridge is used only when the fiscal-year values agree.
6. The stale RPO for FIX is removed.
