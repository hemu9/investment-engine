# UW-2: stress tests for the UW-1 "lopsided on price" companies (frozen before computing)

**Status: frozen when first pushed**, before any UW-2 number is computed. **It is not blind:** the UW-1 results for these companies have been seen, and the selection comes from them. No new data is fetched.

**Authority.** On 2026-11-10 the owner wrote: "let's figure out the companies lopsided in our favor. are these a buy today". The rules are Claude's, revisable by the owner (Phase 0 §11). `SHADOW_ONLY`. Not a recommendation, not a buy or sell call, and not a `VALIDATED_ASYMMETRY` classification. Validation evidence is still not researched.

**Selection (fixed rule).** Every company with `lopsided_on_price` true in `uw1/uw1_output.json` when UW-2 runs:
- Today, at live prices, that is ADBE, FIX, GDDY, IBM, INTU, TTD and UBER.
- When UW-1 is rerun at the 2026-11-10 close, UW-2 is rerun under the same rule. Any company that enters or leaves the list is reported.

**Inputs:** UW-1's stored values only:
- market value;
- owner cash used (strict, TTM);
- fiscal-year strict owner cash history;
- price and its source.

The valuation model is SQ-1's `pv`, `solve_r` and `solve_g` (10 years, then exit at a yield on year-11 owner cash), unchanged.

## Tests

| Test | What it answers | Computation |
|---|---|---|
| S1. Break-even shrink rate | How fast can spare cash shrink, every year for ten years, before a buyer at today's price gets back only what they paid (0% a year)? | `solve_g(owner cash used, market value, r = 0, y = 7%)`, the bear case's exit yield (about 14×) |
| S2. Starting-point check | Does the bear result depend on the last 12 months being unusually good? | The UW-1 bear case (−3% a year, 7% exit yield), restarted from the mean strict owner cash of the last three fiscal years in UW-1's history. Also reported: TTM owner cash divided by that three-year mean |

Each company also carries its UW-1 "watch" flags (debt, dilution, share history) unchanged.

## Not done, stated before any result

- **No thresholds and no labels.** The numbers are reported as they are, alphabetically, with no new pass/fail line.
- **No company-specific bear case.** The market's specific fears (for example, AI replacing what these companies sell) are not modelled. S1 measures how much decline the price absorbs, not how likely that decline is.
- **No backing (validation) evidence and no independent review** of SQ-3, UW-1 or UW-2.
- **Prices are from Yahoo.** Until the close rerun they are live prices.
