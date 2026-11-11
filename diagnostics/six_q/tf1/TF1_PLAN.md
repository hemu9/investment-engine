# TF-1: the 19 stale-figure companies rescreened on their latest 12 months (sensitivity; frozen before computing)

**Status: frozen when first pushed**, before any TF-1 number is computed. **It is not blind:**
- the 19 companies were identified by `ttm_sweep.py`;
- their stored results, and ACM's independent recheck, have been seen.

No new data is fetched in steps 1–3.

**What this is.** A labelled sensitivity. The SQ-3, BS-1, UW-1 and UW-2 outputs and rules stay as they are. The question: if SQ-3 had read each company's latest quarterly report, would its labels differ?

## Change, applied only inside TF-1

SQ-3's `ytd_one` is wrapped with a date-based fallback, used only when the original lookup returns nothing:
- **Current period:** the fact for the same concept whose period starts the day after the fiscal year ends and whose end is within 14 days of the latest 10-Q's report date. If several qualify, the latest-filed one.
- **Prior-year period:** the fact for the same concept whose end is 350–380 days earlier and whose length is within 10 days of the current period's.

Everything else in `compute3` is unchanged: the concepts, the base rates, and the rule that every item must be found or the result falls back to the fiscal year. The price is the same 2026-11-10 close as in the original run.

## Steps

1. `compute3` is rerun for the 19 companies with the fallback. Each company's figures basis and Q1 labels are reported before and after.
2. Any company that becomes "Price needs common growth" on both bases gets:
   - UW-1's `underwrite`;
   - UW-2's S1 and S2;
   - the C1/C2 checks.

   This needs its 10-K. If the 10-K is not on disk, it is fetched under an SEC cap raised to 540; 512 were used.
3. Nothing joins the candidates list automatically. Any company that becomes lopsided is reported as "lopsided only in the TF-1 sensitivity".

`SHADOW_ONLY`. No thresholds or labels beyond the existing ones.
