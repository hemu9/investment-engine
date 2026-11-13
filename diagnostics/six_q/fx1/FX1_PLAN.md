# FX-1: fix D24 (stock splits after the share-count date) and D23 (BT-1 deflator direction), then rerun (frozen before any rerun)

**Status: frozen when first pushed.**

**Authority.** On 2026-11-13 the owner wrote "let's fix the potential errors". The open decisions were:
- the general D24 fix and rerun;
- correcting the cloud-map and blind-spots pages;
- the D23 fix and BT-1 rerun.

These are approved rule changes (CLAUDE.md change control). `SHADOW_ONLY`.

## D24 rule (in `sixq4.compute4`, optional `splits` argument)

- **When it applies:** a split from the caller's price data whose date falls after the screen's share-count date (the end of the TTM basis, or FY0 for the fiscal-year basis) and on or before the price date.
- **Clean splits only:** numerator and denominator are whole numbers, each 50 or less, and the ratio is not 1. Yahoo's fractional "splits" such as 1907:2000 (Honeywell), 1241:1000 (FedEx) and 1057:1000 (S&P Global) are spin-off price adjustments, not share-count changes. They and small stock dividends (101:100) are not applied.
- **What it does:** the price is multiplied by the product of the qualifying ratios (a price per pre-split share), compute3 is rerun on that basis, and a note "D24 split adjustment ×F" is recorded.
- **Callers that pass splits:** `uwb.py`, `in1.screen`, `bt1.run_one`, `sq4_rerun.py` and `cl1.py`. CK-1 and KV-1 are frozen single-company records with no qualifying split, so they are unchanged.

## D23 rule (`bt1.run_one`)

The deflator passed to `compute4` becomes CPI(2015) ÷ CPI(T), the direction `bt1.universe()` and the current screen use.

## Reruns, in order, each compared with its previous output

1. `sq4_rerun.py` screen and underwrite (SQ-3 close set, BS-1 companies, TTAN).
2. `cl1.py` and the cloud-map page.
3. `in1.py screen`, then `ef1.py run` (Part A and fund look-through), with their pages if anything changes.
4. `bt1.py screen` and `outcomes` (D23 and D24), then the candidates page's BT-1 section if it changes.
5. IES Holdings through UW-B without the manual price factor. It must match the split-corrected run.
6. **Blind-spots page** (BS-1 is a frozen SQ-3-era pass): a correction note on IES, not a rerun.
7. **Catalog:** corrections and entries updated.

Every change in labels is listed in `FX1_RESULTS.md`. Earlier outputs are preserved in git history at e2a937d.
