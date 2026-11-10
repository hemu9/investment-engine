# SQ-2: six-question check, second version (frozen before SQ-2 is computed)

**Status: frozen when first pushed, before any SQ-2 value is computed.** **It is not blind:** SQ-2 was designed after SQ-1's results (`05e8660`) and the reading note were seen, and in answer to them. Every change below is therefore **post hoc relative to SQ-1**, and is labelled so. SQ-1, its rules and its results stay unchanged and reproducible.

**Authority.** On 2026-11-10 the owner wrote "let's fix all the weak spots and then do an indepdeent review". The weak spots are the ones the owner was offered: boom-and-bust companies averaged over several years; growth spending separated from upkeep spending; more debt labels recognised. The fourth is the unusable-data case named with them, McDonald's share scale. The rules remain Claude's, revisable by the owner (Phase 0 §11).

**Unchanged from SQ-1:** everything not stated below. That covers the universe and exclusions, the accounting gate, the data already downloaded (no new requests), the base rates, the hurdles and exit yields, the verdict cut-offs, Q3, Q5, and the "no score, no ranking, alphabetical" rule. SQ-1 amendments AM-2 to AM-5 carry over, with AM-5 replaced by SQ2-4.

## SQ2-1. Growth spending separated from upkeep spending

- **DEP** (B-3 style, first concept with a value): Depreciation, DepreciationAndAmortization, DepreciationDepletionAndAmortization, DepreciationAmortizationAndAccretionNet.
  - Its TTM is formed like the other flows. If the 10-Q has no YTD pair for DEP, the FY0 annual value is used, flagged `DEP: FY0 annual`.
- **Upkeep (maintenance) capex** = min(CAPEX, DEP), as a proxy. The rest of CAPEX is growth capex.
- **Owner cash, upkeep basis:** OC_m = OCF − min(CAPEX, DEP) − SBC. If no DEP concept exists, OC_m = OC (SQ-1's) and the row is flagged `no depreciation tag`.
- **SQ-1's strict owner cash** (OC = OCF − CAPEX − SBC) is still computed and shown for every company.
- **Caveats, stated now:**
  - OC_m is cash **before** growth investment, but the growth it implies would itself need that investment, which is not charged. So the SQ-2 figure is the generous one and SQ-1's the strict one.
  - Depreciation lags a fast-growing asset base, and where amortization of acquired intangibles is included it overstates upkeep. Both distortions are accepted, not corrected.

## SQ2-2. Boom-and-bust companies averaged over several years

- **Cyclical test.** It uses annual values as first reported (B-2), and a company is `CYCLICAL` if either holds:
  - any fiscal-year revenue fell 10% or more against the year before, within FY−5 to FY0;
  - the operating margin's range over FY−4 to FY0 is 20 percentage points or more.

  With fewer than 3 years of either series, the test is not applied, flagged `cyclical test: insufficient history`.
- **Through-cycle owner cash** (`CYCLICAL` companies only) = the mean, over FY−4 to FY0, of annual OC_m per diluted share (annual DIL), × the current DIL.
  - At least 4 of the 5 years must be available. Otherwise the TTM value is used, flagged `cyclical: insufficient history, TTM used`.
- **The owner cash used** (OC_used) is the through-cycle value for `CYCLICAL` companies and OC_m otherwise. Q1, Q6 and Q4's leverage test all use OC_used.
- **Q2** keeps its per-share trend test, applied to OC_m (annual), and `NEGATIVE` means OC_used ≤ 0.

## SQ2-3. More debt labels recognised, and debt-free companies told apart from unknown ones

DEBT is built from the latest balance sheet's accession, taking the first group that yields a value:
1. LongTermDebt.
2. Noncurrent part plus current part.
   - Noncurrent: the first of LongTermDebtNoncurrent, LongTermDebtAndCapitalLeaseObligations, LongTermNotesPayable, SeniorLongTermNotes, UnsecuredLongTermDebt, SecuredLongTermDebt, LongTermLineOfCredit.
   - Current, absent counting as 0: the first of LongTermDebtCurrent, DebtCurrent, LongTermDebtAndCapitalLeaseObligationsCurrent, NotesPayableCurrent.
3. Convertibles: the first of ConvertibleDebtNoncurrent, ConvertibleNotesPayable, plus the first of ConvertibleDebtCurrent, ConvertibleNotesPayableCurrent (absent counting as 0).

ShortTermBorrowings and CommercialPaper are then added where tagged, as in SQ-1. Concepts that include finance leases are accepted as debt.

**No group found.**
- **Debt-free.** If FY0's annual InterestExpense, InterestExpenseDebt, InterestExpenseNonoperating and InterestPaidNet are all absent or zero, DEBT is treated as 0, flagged `no debt evident (no debt concept, no interest expense)`.
- **Unknown.** If any of them is positive, DEBT stays UNKNOWN.

## SQ2-4. Implausible share counts (replaces AM-5)

If DIL is below 100,000 shares, the latest cover-page count `dei:EntityCommonStockSharesOutstanding` is used, flagged `shares: cover page (basic, not diluted)`. It must be at least 100,000 and come from the latest filing's accession. Otherwise the result is `NOT_EVALUABLE`. The multiplier is never guessed.

## Outputs

- `sixq2_output.json`.
- `SIXQ2_RESULTS.md`: alphabetical, with each company's SQ-1 verdicts beside its SQ-2 verdicts and every change listed.

## Known limits, stated before any SQ-2 result

- SQ-1's limits F still apply. SBC is charged at expense, not grant value. Owner-cash growth is compared with base rates of sales growth. The thresholds are judgment.
- SQ2-1 is generous to heavy investors (stated above). SQ-1's strict figure is shown beside it.
- SQ2-2's averaging includes the boom year itself, and five years may not span a full cycle.
- SQ2-3 counts finance leases as debt in some cases and not in others, depending on how each company tags them.
- The changes were chosen after seeing SQ-1. A company's moving from fail to pass under SQ-2 is not evidence that SQ-2 is better.
