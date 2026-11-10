# SQ-3 amendments (post-freeze)

The rules in `SQ3_RULES.md` were frozen at `03956d6`, pushed 2026-11-10T20:23:11Z by GitHub's server record.

**The four amendments below were all made after the added companies' SEC data was downloaded, and before any 2026-11-10 closing price was fetched.** The author had run the code once as a trial, on Monday's closes or a placeholder price. That run printed only status, concept, flag, Q2 and Q4 bookkeeping fields. No Q1 or Q6 result was looked at.

**SQ3-AM-1 (zero-debt evidence; plumbing).** Some asset and facility concepts contain "Debt", "Notes" or "Borrowing" without being debt:
- `AvailableForSaleSecuritiesDebtSecurities`, which holds investments;
- the unrealized gains and losses on those investments;
- `LineOfCreditFacilityMaximumBorrowingCapacity`.

They wrongly blocked the zero-debt inference for ANET, PLTR and TTD. The debt-like test now excludes concepts naming Securities, AvailableForSale, Capacity, Maximum, Remaining, Unused, Available or Receivable.

**SQ3-AM-2 (debt concept).** Oracle tags its long-term debt as `LongTermNotesAndLoans` ($117,712M at its latest 10-Q), so that concept is added to the noncurrent list.

**SQ3-AM-3 (split ratios).** For a single June 2026 10-for-1 split, KLAC tags `StockholdersEquityNoteStockSplitConversionRatio1` as 10000 in its 10-K and as 10 in its 10-Q. Ratios above 100 are now treated as tagging errors and ignored.

**SQ3-AM-4 (SBC concept).** Some issuers tag stock pay only in the equity statement, as `AdjustmentsToAdditionalPaidInCapitalSharebasedCompensationRequisiteServicePeriodRecognitionValue` (EME: $20.6M for FY0). That concept is added as the last SBC fallback.
- ETN and BE tag no SBC expense concept that is usable in this way, and stay `NOT_EVALUABLE`.

**SQ3-AM-5 (owner instruction; price timing).** At about 15:30 New York on 2026-11-10 the owner wrote: "give me the link right now. not just at closing". The frozen price rule waits for the close (16:30 New York).
- **Now:** a first version uses each company's latest provider price (`meta.regularMarketPrice`), labelled with its time. It is stored separately (`prices/sq3_intraday/`, `sixq3_intraday_output.json`).
- **After the close:** the frozen rule is still run once the closes are fetched, and the same page is updated with them.
- The Yahoo cap rises from 250 to 350 to allow both fetches.
- **Data seen when made:** no SQ-3 result had been computed.
