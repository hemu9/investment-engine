# QV-1: do strong companies priced as if average do better? (FROZEN 2026-11-16, before any QV-1 data)

**Status: FROZEN.** The owner approved it on 2026-11-16 ("approve as recommended"): thirds; primary outcome relative to the date's median; minimum G1 of 20; equal weights; Part A run. It was frozen before any QV-1 data was fetched or computed. `SHADOW_ONLY`: this evaluates a method, not any company.

**Why.** The owner asked (2026-11-15) whether the framework has a weakness: weak companies look cheap, strong companies look priced for success, and the target is strong companies that are underpriced. Today's method has no measure of strength:
- every company of a size class gets the same growth range;
- the good case is capped at that size class's top quarter;
- strict owner cash charges all reinvestment to the current year.

So "lopsided" means "cheap on today's owner cash". QV-1 tests a method that measures strength separately from price.

**Authority.** This is an evaluation study. Running it needs the owner's approval of this plan. **Adopting** anything from it would change the scenario methodology, which needs a separate Method Change RFC or explicit approval (CLAUDE.md, Change control). A good QV-1 result authorizes nothing by itself.

**Point-in-time semantics:** `RESEARCH_AS_OF(T)` throughout, as BT-1. Only facts filed on or before T. Prices from the first trading day after T.

## 1. Strength score (accounting only; no prices or returns)

Computed at each date from annual figures filed by that date, over the five fiscal years FY−4..FY0 (at least four required). Concepts and fixes are the framework's own:
- strict owner cash (FX-2 included);
- the D25 revenue-merge guard (QR1-AM-2);
- financials and REITs excluded, as in the screen.

| # | Measure | Better is |
|---|---|---|
| M1 | Cash return on assets: median of owner cash ÷ year-end total assets | Higher |
| M2 | Worst year: the lowest annual owner-cash margin (owner cash ÷ revenue) | Higher |
| M3 | Revenue resilience: the worst year-over-year real revenue change | Higher |
| M4 | Balance sheet: net debt ÷ median owner cash (net cash counts as best). If median owner cash ≤ 0: worst | Lower |
| M5 | Dilution: diluted weighted share-count growth a year, FY−4→FY0, split-adjusted | Lower |

**Score:** the mean of the five percentile ranks within that date's scored companies.
- Equal weights, and no tuning.
- A company needs at least four of the five measures; otherwise it is "unscored" and counted.
- **Tiers:** thirds at each date (Strong, Middle, Weak).

Past growth is deliberately **not** in the score. Whether strength predicts growth is what Part A measures.

## 2. Part A: does strength predict growth? (survivorship-free)

**Score dates S:** 2012-11-09, 2013-11-08, 2014-11-10, 2015-11-10 and 2016-11-10.

**Universe:** revenue frames CY2011–CY2015 for the same four revenue concepts as BT-1, at BT-1's threshold ($5B in 2015 dollars). It keeps companies that later died, and it is never filtered on outcome.

**Outcomes per company:**
- the 5-year real revenue CAGR from FY0 (the last fiscal year filed by S) to FY+5;
- whether owner cash in FY+3..FY+5 averaged above FY−2..FY0.

A company with fewer than five later years is "ended early". It is shown, and counted per tier. It is used only in a stated sensitivity, which assigns it the tier's 25th percentile.

**Reported per tier and date:** n, unscored, ended early, and the median and upper-quartile growth.

**Tier adjustment Δ(tier, S)** = the tier's median growth minus the universe median, at S.

## 3. Part B: the target test (BT-1 dates, data already stored)

**Dates T:** 2017-11-10, 2018-11-09, 2019-11-08, 2020-11-10 and 2021-11-10.

**Universe:** BT-1's 680 companies, with its inputs, prices and outcome rows unchanged.

**At each T:**
- **Strength tier:** as in §1.
- **Tier adjustment:** the mean Δ(tier, S) over windows **complete by T** (S + 5 years ≤ T). So T = 2017 uses S = 2012 only, and T = 2021 uses S = 2012–2016. No later information enters.
- **Tier-adjusted scenarios:**
  - base = size-class median + 2.5% + Δ;
  - bull = upper quartile + 2.5% + Δ;
  - bear unchanged (−3% a year, 7% exit yield);
  - exit yields unchanged.
- **Implied growth g\*:** `solve_g(strict owner cash, market value, r = 10%, exit 5%)`, which is what the price needs for a 10% return.

**Groups:**

| Group | Definition |
|---|---|
| **G1, underpriced strong (the target)** | Strong tier **and** g\* ≤ tier-adjusted base growth |
| G2, strong, priced for success | Strong **and** g\* > tier-adjusted base growth |
| G3, cheap and weak | Weak **and** g\* ≤ today's base (size-class median + 2.5%) |
| G4, today's method | BT-1 survivors at T (lopsided and S2 > 0) |
| G5 | All evaluated companies |

**Outcome:** the 5-year total return from BT-1's rows.
- **Primary:** relative to each date's median evaluated company. BT-1 found the whole sample trailed `^SP500TR` by about 30 points at the median (index concentration), which swamps group differences.
- **Secondary:** against `^SP500TR`, as BT-1.

## 4. What counts as evidence (fixed now)

**"Evidence for"** requires all of these:
1. G1's pooled median, relative return, counting each company once, beats G2, G3 and G4;
2. G1's median beats its date's median at **at least 4 of the 5** dates;
3. G1 has **at least 20** distinct companies pooled.

**"Inconclusive":** G1 has fewer than 20 companies.

**"No evidence":** anything else. Today's method stays, and the strength score could be shown on pages only as information, with the owner's approval.

**No statistical-significance claim:** the dates overlap.

**Robustness**, reported and labelled, never used as criteria:
- every row instead of each company once;
- without 2018;
- against the index;
- upkeep owner cash in place of strict, which tests the reinvestment bias;
- Part A's ended-early sensitivity.

## 5. Checks before any result is read

1. **Unit tests** of M1–M5, the tiering and the Δ timing (no window may end after T) on synthetic data.
2. **Coverage tables:** scored and unscored per date. The study stops and reports if fewer than 60% of evaluated companies can be scored.
3. **Reproduction:** at each T, G4 must reproduce BT-1's survivor list exactly.
4. These are written out before G1–G3 outcomes are joined.
5. **An independent review** (as BT-1, E-7) before anything is proposed for adoption.

## 6. Cost and stop rules

| Part | SEC requests | Yahoo requests |
|---|---|---|
| A: frames (5 years × 4 concepts) | 20 | 0 |
| A: companyfacts for companies not already stored | Estimated 50–250 (unknown until the frames are read) | 0 |
| B | 0 (BT-1 inputs and outcomes are stored) | 0 |

The budget is about 392 SEC requests left of 2,400, counting the weekly check's private log.

**Stop rule:** after the frames, count the new companies. If fetching them would leave fewer than 50 SEC requests, stop and ask the owner (a cap raise is the owner's decision, as BT-1's E-5).

## 7. Known limits (stated before any result)

- **Survivorship in Part B:** BT-1's 13–23% of companies with no ticker today have no outcome. Part A is survivorship-free in its inputs but not fully in its outcomes (the ended-early rule).
- **Short history:** XBRL detail starts around 2009–2011, so 2012 scores rest on four or five years and Part A has only five dates. Part B's early dates use a one-window Δ.
- **Small samples and overlapping windows:** "inconclusive" is a likely result.
- **Base rates:** *The Base Rate Book* (2016) stays the size-class source, so Δ only shifts it.
- **The score is a first, untuned definition.** A failure tests this definition, not "quality" in general.

## 8. Choices the owner can change before freezing

| Choice | Recommended | Alternatives |
|---|---|---|
| Tiers | Thirds | Quarters (fewer strong names, so more often inconclusive) |
| Primary outcome | Relative to the date's median | Against `^SP500TR` |
| Minimum G1 size | 20 | 15 or 30 |
| Score weights | Equal | (none recommended: weighting invites tuning) |
| Part A | Run (needs the request budget) | Skip, and run Part B with Δ = 0. That tests "strong and priced at the ordinary base rate" with no growth adjustment, at no request cost |
