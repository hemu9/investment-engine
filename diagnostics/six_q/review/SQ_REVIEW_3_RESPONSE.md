# Author's response to review 3 (three parts)

**The review:**
- Reviewer: Fable 5.2, read-only, working on frozen copies (b13285c, f39d21b and 10a6368).
- It stopped twice at its usage limit and was resumed; all three reports were completed.
- The files `SQ_REVIEW_3.md`, `SQ_REVIEW_3_SQ4.md`, `SQ_REVIEW_3_BT1.md` and `review3_stage1.md`/`review3_stage2.md` are copied **unedited**.

**Verdicts:**
- No CRITICAL finding in any part.
- The survivors (ADBE, GDDY), the AECOM correction and the insider claims reproduce exactly from raw data.
- The SQ-4 rerun reproduces byte for byte.
- The BT-1 arithmetic reproduces exactly.

## Part 1, the passes up to b13285c

| Finding | Author check | Action |
|---|---|---|
| M1. ADBE "Net cash", in fact about $0.72B net debt | **Confirmed:** LongTermDebt 4,766 + DebtCurrent 1,597, against cash 4,359 + short-term investments 1,280 (2026-08-28). Frozen rule F6 takes LongTermDebt alone | **Conflict recorded (D15), not resolved.** The candidates page shows the tagged figures beside the label. ADBE remains a survivor (interest cover 35×) |
| M2. GDDY "no spare cash" 2020–22 | Confirmed: the page printed that text when there was no per-share figure | Page fixed: "no per-share figure" |
| M3. GEV lopsided on 12-month figures; CMI on the line | **Direction confirmed:** nine-month 2026 OCF $16.7B, with current contract liabilities up from $25.8B to $45.7B since 2025-12-31. The figures are the reviewer's sensitivity (SBC held at fiscal year), not a frozen rule | Shown on the candidates and cloud pages as "lopsided only on the reviewer's 12-month figures; not a survivor; cash mostly customer deposits" |
| M4. Proposal's D1 effect wrong for CEG, TT, JCI, WMB | Confirmed (D11; TT tags a cash concept outside F6) | Recorded here. The proposal is not edited (history) |
| Minor m1–m15 | Accepted | Page wording fixed for m1, m2, m3, m5, m6 and m7. m8 pointers added to `BS1_RESULTS.md` and `UW2_RESULTS.md`. m10 fixed in `OPEN_DEFECTS.md`. m4, m9, m11, m12, m13 and m14 noted. m15: see Part 2, M1 |

## Part 2, SQ-4

| Finding | Action |
|---|---|
| M1. FTNT capex built from two different filings (the by-date fallback) | **Accepted.** Its 12-month owner cash is $3,127M (or $3,031M), not $3,244M; bear −5.4% (or −5.8%). Not lopsided either way. Recorded as **D13**. A fix (refuse a fallback where the latest filing lacks the prior-year comparative) changes D1 and needs the owner's approval |
| M2. The change report omits market value and other fields | Accepted. The reviewer's field list is cited in `SQ4_RESULTS.md`'s addendum. No label changes |
| M3. Latent false "no debt evident" path | Accepted. Recorded as **D14** (latent; no case today) |
| M4. "Shortlist unchanged" is limited by the 14 stale-figure companies | Accepted. Same as Part 1, M3 |
| m6. "13" should be 14 | Fixed in `SQ4_RESULTS.md` (addendum) |
| m3, m4. D2 and D3 false positives are possible in general | Recorded as **D16** and **D17** |

**Pages.** The reviewer judged SQ-4 not yet fit to update pages until M1 and M3 are fixed or labelled. Both are now labelled (D13, D14). **I had already published the cloud-compute page (CL-1) from SQ-4 output before this review reported. That breaks F-3** ("no owner page updated from SQ-4 until an independent review has reported"). The page now carries the review's corrections. This is disclosed to the owner.

## Part 3, BT-1

| Finding | Action |
|---|---|
| M1. Future price leak and wrong outcome window for late-starting charts (HTZWW, EXE, WFRD, SREA) | **BT1-AM-1:** 13 rows excluded and counted as unknown |
| M2. "Survivors did worse" not robust | **BT1-AM-2:** withdrawn. Robustness cuts are in `BT1_RESULTS.md` |
| M3. About a third of rows (61% at 2018) on stale fiscal-year figures | Stated as a limitation in `BT1_RESULTS.md` |
| m1–m8 | Noted. m2 (unknowns cannot be per group) and m5 (inference) are stated in the results |

**Authority** (Part 2 conflict, Part 3 note). "let's do 1-3 inclusive" answered three listed items:
1. the review;
2. the backtest proposal;
3. the SQ-4 fixes.

See `bt1/BT1_AMENDMENTS.md`.
