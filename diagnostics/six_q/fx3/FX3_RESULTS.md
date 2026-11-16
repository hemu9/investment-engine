# FX-3 results: the open fixes

**Plan:** `FX3_PLAN.md`, written before the code. **Tests:** `test_fx3.py`: F1, F3, F5–F8 pass. F2 and F4 were checked on WL-1's recomputed pool. `checks.py` passes in full. `SHADOW_ONLY`.

| Fix | Result |
|---|---|
| **D26:** de-SPACs withheld automatically | UW-B stops before fetching anything beyond the filing list (F1: SharonAI stops with no request). WL-1 withholds on the flag, so the hand-kept list is empty and SharonAI is still the only withheld company (F2) |
| **D27:** "Can't be priced on today's cash" | Used on UW-B pages and in the catalog when strict owner cash is not positive. Alphabet's and ServiceTitan's pages were republished from their stored records (same links) |
| **D28:** an FY0 basis is stale only if a 10-Q followed | WL-1 eligibility rises from 75 to 80. **INTU becomes a near miss (11.9%)**. CSCO (60.0%), JBL (56.7%), PANW (93.3%) and QCOM (30.5%) are eligible but outside the cutoff. The private watchlist now holds 14 names |
| **D30:** one request count | `sixq_fetch._count` now includes the weekly check's private log, and no caller adds it twice (F5) |
| **6-K / 40-F** | Reported by the weekly check for foreign filers (F6) |
| **D25:** revenue-concept break | `vm.metrics` stops the yearly history at the first concept change with a jump outside 0.5–2×, and records `revenue_break` (F7). VM and QV-1 tests are unchanged |
| **Pre-release notes on an annual basis** | Accepted when the latest filing is the annual report. Two honest stops were found while building (F8, refined) |

**The two stops:**
- **INTU:** its capitalised software is tagged only annually, so quarterly owner cash can't be rebuilt. Splitting the annual figure would invent data, so no note is written.
- **JBL:** a cyclical company valued on a 5-year through-cycle mean. One quarter barely moves that mean, so the note's question doesn't apply.

Both print their reason and write nothing.

**Not changed:**
- BT-1 (owner);
- past UW-B records (framework fixes, not reruns);
- the SEC cap (asked separately).

With D30, the cap count now includes the weekly check's 18 private requests.
