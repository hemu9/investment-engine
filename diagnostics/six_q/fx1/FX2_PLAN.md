# FX-2: fix seven framework defects in the underwriting screen (frozen before code or reruns)

**Status: frozen when first pushed.**

**Authority.** On 2026-11-13 the owner wrote: "sure let's fix all 7". That approves the framework fixes for D5, D6, D13, D14, D15, D16 and D17, D6 as proposed. `SHADOW_ONLY`.

**Where.** `sixq4.py`, the SQ-4 layer every underwriting uses, plus `uwb.py` for D6's stress rule. `sixq3.py` is unchanged; SQ-4 patches and post-steps carry the fixes.

## The seven rules

| # | Rule |
|---|---|
| D13 | The by-date year-to-date fallback takes the prior-year figure only from the **same filing** as the current figure (the comparative column). Otherwise there is no figure |
| D14 | When the screen concludes "no debt evident", debt-like balances are rescanned at any date within the D1 window of the balance-sheet date. If any is positive, Q4 becomes "Unknown" (why: "FX-2 D14 …") |
| D15 | When Q4 uses `LongTermDebt`, current debt at the balance-sheet date (±D1 window) is handled as follows:<br>(a) `LongTermDebtNoncurrent` equals `LongTermDebt` within 1%: the long-term figure excludes the current portion, so `DebtCurrent` is added (or `LongTermDebtCurrent` + short-term borrowings + commercial paper if `DebtCurrent` is untagged), replacing the separately added short-term borrowings and commercial paper.<br>(b) `LongTermDebtCurrent` is tagged and `LongTermDebt` ≥ noncurrent + current − 1%: it already includes the current portion, so only `DebtCurrent − LongTermDebtCurrent` is added (not below 0).<br>(c) Otherwise, if `DebtCurrent` is tagged: it is added, conservatively, and flagged "ambiguous".<br>The Q4 label is then recomputed with SQ-3's rule |
| D16 | The zero-debt check (D2) also looks at convertible debt, notes payable and senior-notes concepts: `sixq3.CONV_NONCUR`, `sixq3.CONV_CUR`, `ConvertibleDebt`, `ConvertibleSeniorNotesPayable`, `SeniorNotes`, `NotesPayable` |
| D17 | The public-float fallback in the share-scale check (D3) is used only if the float is dated within 400 days of the run date. Otherwise there is no check (no withholding) |
| D5 | Capitalised software spending (`PaymentsToDevelopSoftware`, `PaymentsForSoftware`, `PaymentsToAcquireSoftware`, as in SW-1) is added to capex wherever a concept is tagged for FY0. It enters every owner-cash figure (12 months and history) the same way capex parts do |
| D6 | The change in customer prepayments over 12 months (`ContractWithCustomerLiabilityCurrent`, else `ContractWithCustomerLiability`, at the balance-sheet date against about 365 days earlier) is recorded. Owner cash excluding it = strict owner cash − change. In UW-B the "survives stress" test also needs the UW-1 bear return (−3% a year, 7% exit) to be above 0 **on the excluding-prepayments owner cash**. "Lopsided on price" itself is unchanged. The page shows both figures |

## Tests (unit tests with synthetic data, plus known cases)

| Defect | Case | Expected |
|---|---|---|
| D15 | ADBE | Net debt about $0.72B (review 3) |
| D13 | FTNT | The mismatched prior figure is no longer used |
| D5 | INTU or TTD | Owner cash lower by their capitalised software |
| D6 | FIX and IESC | Ex-prepayment owner cash of $266M (FIX) and $11M (IESC) as in EX-1; both fail stress |
| D14, D16, D17 | — | Synthetic tests |

## Rerun scope

UW-B runs only for the test cases. No historical reruns: the owner asked for the framework, not per-company fixes. Earlier outputs stay as recorded. From now on, every underwriting uses the fixed framework.
