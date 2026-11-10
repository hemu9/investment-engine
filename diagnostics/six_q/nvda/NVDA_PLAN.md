# Nvidia (NVDA): six-question valuation at today's price (plan frozen before the new price is fetched)

**Authority.** On 2026-11-10 the owner wrote: "give me the same link for nvidia today. if we already did research use that, but nvidia ddropped today so that's new informatino". The rules are Claude's, revisable by the owner (Phase 0 §11).

**What is reused.** NVDA's SEC submissions and companyfacts, downloaded on 2026-11-10 for SQ-1 (`manifest_sixq.json`), and SQ-1/SQ-2's computed NVDA rows. **Not reused as-is:** review 1 found SQ-1/SQ-2's NVDA figures defective.
- F1: the share history is not adjusted for the 10-for-1 split of June 2024 and the 4-for-1 split of July 2021, so `DILUTING` is an artefact.
- F2: the through-cycle owner cash is split-inflated.

**New data.** One Yahoo chart request, through `sixq_fetch._get` (caps, manifest). It supplies:
- the provider's latest price and its timestamp (`meta.regularMarketPrice`, `regularMarketTime`), labelled **intraday** if the market is open;
- the 2026-11-09 close, for comparison.

No new SEC request is made. NVDA's next results are reported as due on 2026-11-17, a news report, not verified.

## Method

The AMRC_PLAN.md guards are applied by hand in `nvda_manual.py`, which writes `nvda_manual.json`:

| Guard | What is done |
|---|---|
| G1, splits | Annual per-share history is restated to today's share basis with the tagged split ratios, or the filings' stated ratios (10 for June 2024; 4 for July 2021). Any remaining unexplained year-on-year share change above 50% is reported |
| G2, concepts | The concept used for each of revenue, OCF, capex, SBC and D&A, per period, is listed |
| G3, debt | Every debt-like balance at the latest balance-sheet date, and cash plus marketable securities |
| G4, both cash bases | Strict and upkeep owner cash. Q1 (g\*, r 10%, exit yield 5%, 10 years) and Q6 (return at upper-quartile growth) computed on both, at **today's price** and at the 2026-11-09 close |
| G5, cyclical | The reviewer's suggested test: a revenue fall of 10% or more followed by recovery, within FY−5 to FY0. Its result is reported, and the boom since FY2024 is described. Owner cash is not averaged unless the test is met |
| Base rates | The Base Rate Book's 10-year counts for the size class (as in SQ-1 C-3/C-4) |

**Labels in the summary** are plain, as for AMRC. `SHADOW_ONLY`. Not a recommendation. A news-driven drop is described, not judged.
