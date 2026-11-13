# CB-1: Cerebras Systems (CBRS) underwriting (frozen before any Cerebras data)

**Status: frozen when first pushed.**

**Authority.**
- On 2026-11-12 the owner wrote: "let's underwrite cerebras".
- The rules below are Claude's, revisable by the owner (Phase 0 §11, recorded at 26bf4a8 on `docs/compounder-research-phase0-mapping`).
- They reuse the approved UW-1, UW-2 and SQ-4 machinery unchanged.

`SHADOW_ONLY`. This is not a buy or sell call and not a `VALIDATED_ASYMMETRY` classification. Customer names are not treated as validation. Contract evidence is recorded as quoted, with its date.

**Company.** Cerebras Systems Inc., CIK 2021728, ticker CBRS (SEC `company_tickers.json`, fetched 2026-11-10). Not on the excluded list. A recent listing: no BT-1 history.

## Data

**SEC** (cap 2,400). At most 5 requests:
1. submissions;
2. companyfacts;
3. the latest 10-K primary document, if one exists (saved as `sec/filings/uw1/CBRS_10k.htm` for UW-1);
4. the latest 10-Q primary document, if newer than any 10-K;
5. the IPO prospectus (the 424B4 primary document), for pre-listing history, customers, share classes and lock-up.

**Yahoo** (cap 1,300). One chart request: CBRS daily since listing, with events.
- **Price:** the completed close if fetched after 16:30 New York; otherwise the provider's latest price, labelled with its time (SQ3-AM-5, SQ-4 D7).
- **Market value:** price × all common shares outstanding (all classes, from the latest cover page). A fully diluted count is reported beside it where the filings state one.

## Path A: the machinery can evaluate Cerebras

If SQ-4 `compute4` returns "included", run what BX-1 ran:
- `underwrite4` (UW-1 scenarios, with D4);
- UW-2 `stress` (S1, S2) and `uw2_checks` (C1, C2);
- the D15 current-debt check.

## Path B: it cannot (for example, no 10-K or no annual figures tagged)

1. **Manual record (`cb1_manual.json`).**
   - Each figure is transcribed from the filings with its period and an exact quote, and verified verbatim by `cb1_check.py`.
   - Figures: revenue, gross profit, operating income, net income, operating cash flow, capex, stock-based compensation, cash and investments, debt, and shares.
   - Periods: each available fiscal year, the latest year-to-date, and its prior-year period.
2. **Owner cash** = operating cash flow − capex − stock-based compensation.
   - Over the latest 12 months if they can be built from the filings (fiscal year + YTD − prior YTD).
   - Otherwise the latest fiscal year, labelled as such.
3. **Scenarios.** If owner cash is positive, compute UW-1's three scenarios with the same formulas:
   - `uw1.SCEN`;
   - base and bull growth from the Base Rate Book for the revenue size class;
   - `s1.solve_r`.

   Then UW-2 S1, the breakeven yearly change at a 0% return, and 7% exit yield. If owner cash is zero or negative: "can't be priced on today's cash", as for ServiceTitan.

## Both paths

### "What the price requires" (pre-specified here; post hoc for ServiceTitan)
- **The target:** the owner cash needed in year 10 for a 10% yearly return from today's market value, with the stake valued at 20× that cash and interim cash ignored.
- **Shown as:** that amount as a share of year-10 revenue, under three growth cases:
  - UW-1 base growth;
  - UW-1 bull growth;
  - the latest year's revenue growth kept up for ten years.
- **For comparison:** the latest owner-cash margin, the margin before stock pay, and stock pay as a share of revenue.

### Filing reading (`cb1_extract.json`, `cb1_metrics.json`)
- **Keyword sentences** from the 10-Q/10-K and prospectus:
  - customer, concentration, percent of revenue;
  - G42, MBZUAI, OpenAI;
  - remaining performance obligations, backlog, commitment, prepayment, deferred revenue;
  - related party, warrant;
  - CFIUS, export control;
  - TSMC, supply, wafer;
  - going concern, material weakness;
  - lock-up, Class A, Class B, voting;
  - net loss.
- **Recording.** Claude records, with exact quotes checked verbatim:
  - customer concentration (the largest customers' shares of revenue, by period);
  - contracted or committed revenue (amount, term and counterparty type, as stated);
  - related-party ties;
  - regulatory and supply dependencies;
  - share classes and voting;
  - the lock-up expiry.
- A point without a verified quote is recorded as "unresolved".

### Caveats restated on the page
- **Short trading history.**
- **Lock-up.**
- **BT-1:** no screen group showed a consistent edge.
- **AN-2 Part T:** flags showed no reliable edge.

## Output
- `CB1_RESULTS.md` and an owner page.
- An independent review is offered, not run automatically.
