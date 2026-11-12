# SQ-4 results: the approved fixes, rerun on stored data (F-3)

**Basis:**
- Rules `SQ4_RULES.md` (frozen at e90ab73).
- Code `sixq4.py` and `test_sixq4.py` (6 tests pass; committed at e5e49cd before this rerun).
- No new data, except one 10-K (BWXT) for a newly green company; SEC count is 518 of 600.
- Every change is listed in `SQ4_CHANGES.md`.
- `SHADOW_ONLY`. **No owner page has been updated from SQ-4.** The independent review comes first (F-3).

## Screen (`sq4_output.json`)

127 companies were rerun across the SQ-3 close set, BS-1 and TTAN. 7 changed:

| Company | Change |
|---|---|
| ACM | Fiscal-year figures → 12 months to 2026-07-03. Owner cash $623M → $162M. Q1 common → **rare** growth. Q4 Unknown → **Heavy debt** |
| BWXT | 12 months to 2026-09-30. Owner cash $269M → $337M. Q1 strict above-average → common, so now green on both bases |
| FLEX | 12 months. Owner cash $910M → $618M |
| FTNT | 12 months. Owner cash $1,946M → $3,244M. Green, and now **not screened out** on every price test |
| LITE | 12 months. Owner cash −$55M → −$75M |
| NTNX | **Withheld:** `NOT_EVALUABLE: share scale` (D3) |
| TTAN | Q4 Unknown → **Cash cushion, no cash generation** (D2 zero debt) |

**13 companies stay on fiscal-year figures:**
- **The bridge correctly refused (D10b)** where full-year values disagreed (MLM capex concepts: $150M against $807M) or one value was missing (ANET, TT, CMI).
- **Some items aren't tagged per quarter at all:** SBC at AMKR, HWM, LEU and GEV; capex at FCX, PWR and SNPS.
- **SEC data lag (new, D11):** CEG, JCI and WMB's latest 10-Qs are in their submissions files but **not yet in companyfacts**.

## Underwriting on the SQ-4 output (`sq4_uw.json`)

- **40 companies green on both bases**, each underwritten with UW-1 and the D4 stale-RPO rule.
- **Lopsided on price, 12:** ADBE, EQT, EXE, FIX, GDDY, IBM, IESC, INTU, SANM, SNDK, TTD, UBER. That is the earlier 13 without ACM.
- **Survivors of both stress tests: ADBE and GDDY**, the same as the corrected candidates page.
- BWXT and FTNT are newly green but not lopsided (bear −7.2% and −5.0%).
- FIX's 2018 RPO and UBER's 2023 RPO are removed (D4).

**Conclusion.** The fixes do not change the shortlist or the survivors. They confirm the AECOM correction already shown to the owner.

## Addendum after review 3, Part 2

- **Count correction:** **14**, not 13, companies stay on fiscal-year figures: AMKR, ANET, CEG, CMI, FCX, GEV, HWM, JCI, LEU, MLM, PWR, SNPS, TT and WMB.
- **FTNT (D13):** its 12-month capex pairs figures from two filings. Corrected owner cash is about $3,127M (bear about −5.4%). Still not lopsided.
- **Omitted from `SQ4_CHANGES.md`** (no label changes):
  - market-value changes: LITE +36%, ACM −3.6%, FTNT −2.9%, FLEX −1.1%, BWXT +0.1%;
  - D&A bridges: FIX and CARR.
- **Possibly missing from the shortlist:** on 12-month figures (the reviewer's sensitivity), GEV would be lopsided, though not a survivor; CMI is on the line.
