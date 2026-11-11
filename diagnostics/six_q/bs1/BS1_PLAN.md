# BS-1: AI-demand blind spots after the valuation resets (frozen before any new data)

**Status: frozen when first pushed**, before any BS-1 price or filing is fetched.

**It is not blind.** Claude chose the 66 companies in `bs1_universe.json` by how AI computing demand reaches each business. Claude's general knowledge includes how some of these shares have moved in the past, so the selection may carry hindsight. The mechanism for each group is INFERENCE, to be tested against the companies' own filings.

**Authority.** On 2026-11-10 the owner wrote: "let's look for assymetric oppurtunities in the ai computing demand given the recent valuation resets. software, hardware are all good. think of beneficiary blindspots i havent mentioned". The rules are Claude's, revisable by the owner (Phase 0 §11).

**What this is not:**
- `SHADOW_ONLY`.
- Not a buy or sell call, and not a ranking.
- Not a `VALIDATED_ASYMMETRY` classification. Validation (backing) evidence is not researched in BS-1.

## Data

All requests go through `sixq_fetch._get`. For BS-1, the SEC cap is raised to 500; the Yahoo cap stays at 350. At freeze, 343 SEC and 269 Yahoo requests had been used.

| Data | Requests |
|---|---|
| SEC submissions and companyfacts for each company not already on disk | 124 (LIN, ECL, VMC and AKAM are reused from disk, with their fetch dates shown) |
| Yahoo daily chart for 370 days per company, fetched after 16:30 New York | 66 |
| Latest 10-K primary document, only for companies reaching step 3 below, fetched alphabetically until the SEC cap | as needed |

## Method

Existing code is reused unchanged.

1. **Six questions.** SQ-3's `compute3` (SQ3_RULES.md, AM-1 to AM-4) runs at the 2026-11-10 close (`completed_close`). Statuses such as "not checked" (for example, no US-GAAP facts) are reported as they come out.
2. **Valuation reset (descriptive only).** The close as a percentage below the highest daily close in the 370-day window. It is shown for every company and is not used to select, exclude, order or label anything.
3. **Underwriting.** UW-1's selection rule applies: Q1 is "Price needs common growth" on both bases. Those companies get:
   - UW-1's `underwrite` (UW1_RULES.md, AM-1 and AM-2), with the same bear, base and bull scenarios and the same "lopsided on price" rule;
   - one added count, made in the same way as the AI count: how often the 10-K says "data center", "data centers", "data centre" or "data centres". This is evidence of exposure in the company's own words, and measures emphasis, not revenue share.
   - The research question for every BS-1 company is the same: "How much of its sales and orders come from AI data-centre demand, and what happens if the build-out pauses?"
4. **Stress tests.** For every "lopsided on price" company, UW-2's S1 and S2 (UW2_RULES.md) and both data checks from `uw2_checks.py`: prepayment build and operating cash ÷ net income. **These checks are frozen here, and so are not post hoc for BS-1.**

## Presentation

- Companies are grouped as in `bs1_universe.json` and listed alphabetically within each group.
- The only label is UW-1's existing "lopsided on price". No new thresholds, scores or labels.
- The page states what is not covered: backing evidence, company-specific bear cases, how much revenue really comes from AI, and independent review.

## Known limits, stated before any result

- SQ-3 owner cash includes working-capital swings. C1 tests that, but only where prepayments are tagged.
- Commodity producers (gas, copper) and memory makers are cyclical. SQ-3's through-cycle rule applies where its cyclical test fires.
- Regulated utilities and the former bitcoin miners often spend more than they bring in, and are expected to show "can't be priced on today's cash".
