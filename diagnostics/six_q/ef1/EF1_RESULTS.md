# EF-1 results: funds looked at through their holdings

**Basis:**
- Plan `EF1_PLAN.md` (8c97491). Numbers come from `ef1_output.json`.
- Requests: 1 fund map, 16 N-PORT filing lists and 16 N-PORT XMLs (SEC); 16 Yahoo charts. All HTTP 200.
- Holdings are dated 2026-06-30 to 2026-08-31, the latest public filings.
- `SHADOW_ONLY`. Not independently reviewed.

**Matching:** by normalised issuer name, against the companies screened in SQ-4, IN-1 Part A, CL-1 and CK-1. Few N-PORT holdings carry tickers.

| Fund | Below 1-year high | Coverage | Look-through owner-cash yield (price ÷ OC) | Common-growth share of covered | Lopsided weight | Top 10 |
|---|---|---|---|---|---|---|
| IVV | 4% | 71% | 2.1% (48×) | 20% | 1.7% | 36% |
| RSP | 1% | 52% | 3.5% (29×) | 54% | 2.1% | 6% |
| QQQM | 11% | 82% | 1.9% (54×) | 15% | 2.0% | 46% |
| IWM | 8% | 6% | n/m | | | 20% |
| VTV | 1% | 56% | 3.5% (29×) | 46% | 1.9% | 24% |
| USMV | 1% | 59% | 3.1% (32×) | 41% | 2.6% | 15% |
| SMH | 28% | 82% | 1.8% (57×) | 6% | 0% | 70% |
| IGV | 11% | 62% | 0.7% (135×) | 19% | 5.9% | 63% |
| CIBR | 14% | 81% | 1.9% (52×) | 24% | 5.3% | 58% |
| SKYY | 14% | 66% | −2.3% | 18% | 6.3% | 36% |
| GRID | 20% | 36% | n/m (low coverage) | | | 58% |
| PAVE | 11% | 59% | 0.5% (205×) | 38% | 0% | 32% |
| SRVR | 20% | 4% | n/m | | | 78% |
| XLU | 8% | 52% | −5.0% (utilities' capex exceeds OCF) | 10% | 0% | 58% |
| URA | 46% | 7% | n/m | | | 63% |
| COPX | 24% | 5% | n/m | | | 50% |

**Reading (descriptive).**
- No fund concentrates the shortlist: lopsided-company weight is at most 6.3%.
- On look-through owner cash, the equal-weight (RSP) and value (VTV) funds are cheaper than the cap-weighted S&P 500 fund (IVV): about 29× against 48×.
- Broad funds are within 1–4% of their 1-year highs. Theme funds have reset 11–46%.
- These are price facts. BT-1 found no consistent edge from the screen's price measures.

**Limits:**
- Name matching can miss or mismatch holdings.
- Coverage below 40% is not read.
- Excluded companies (MSFT, V, AXP, CRM) are 2.7% to 12.9% of the broad and tech funds. Their weight is shown, and they are not valued.
- Strict owner cash counts heavy builders negative, which pulls down IVV, QQQM, SKYY and XLU.

## Corrections after review 4 (2026-11-12; `review/SQ_REVIEW_4_RESPONSE.md`)

- "Broad funds are within 1–4% of their highs" applies to four of the six broad funds (IVV, RSP, VTV, USMV). QQQM is 11% below its high and IWM 8% below. The page words this correctly.
- **Sempra is valued on a notes ticker (SREA).** Without it: RSP 27.3×, VTV 27.0×, IVV 46.3×. The conclusions are unchanged (D20).
- **The "excluded" column covers 15 companies:** the 4 named plus 11 financial firms.
- **Name-matching misses** move IVV from 47.8× to 47.5× and RSP from 28.8× to 28.4×.

## After BT1-AM-3 (2026-11-12, owner-approved ticker fix)

Sempra is now priced on SRE. New figures: IVV 46.7×, RSP 27.7×, VTV 27.4×, PAVE 44.0× (was 204.6×). Coverage is unchanged. The claims hold. Details: `bt1/BT1_AM3_EFFECT.md`.
