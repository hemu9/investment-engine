# AR-1: Agility Robotics (AGLT) underwriting (frozen before any Agility financial data is read)

**Status: frozen when first pushed.** Only the SEC ticker list, the EDGAR name search and the submissions index were read
(to identify the company and its filings).

**Authority.**
- On 2026-11-14 the owner wrote: "can we underwrite agility robotics? its a newly ipoed company maybe we have to do different methods to do this".
- The rules below are Claude's, revisable by the owner (Phase 0 §11, 26bf4a8). They reuse CB-1's path B (Cerebras), and add
  de-SPAC checks. No approved rule, label or cut-off is changed.

`SHADOW_ONLY`. Not a buy or sell call and not a `VALIDATED_ASYMMETRY` classification. Customer, partner and investor names are not
validation. Management projections are recorded as management claims and never used as inputs.

**Company.** Agility Robotics, Inc., CIK 2074973, formerly Churchill Capital Corp XI, a special-purpose acquisition company (SPAC).
Tickers AGLT and AGLTW (warrants); the earlier tickers were CCXI, CCXIU and CCXIW. The business combination closed around
2026-11-04 to 2026-11-06 (25-NSE on 11-04; 8-K with item 2.01 on 11-06). It's an emerging growth company with fiscal year-end 12-31.

**Why UW-B isn't used.** The latest 10-K (2026-03-26) and the companyfacts history are Churchill's, the pre-merger shell's: trust
income and no operating business. The SQ-4/UW-B machinery could treat them as Agility's (a framework gap, logged as D26). So this is
path B with a manual record.

## Data

**SEC** (≤ 12 requests):
- companyfacts, for the record only;
- the 10-Q filed 2026-11-13;
- the 8-K of 2026-11-06 (closing, share count, redemptions);
- the 8-K/A of 2026-11-13: its index plus up to 3 exhibits (expected to be Agility's financials and pro forma);
- the 424B3 of 2026-10-13 (the final proxy/prospectus);
- the S-1s of 2026-11-10, up to 2 (resale registration).

**Yahoo** (≤ 3 requests): daily charts for AGLT, AGLTW and the pre-merger history if served under AGLT.

## Manual record (`ar1_manual.json`, checked verbatim by `ar1_check.py`)

Each figure is recorded with its period, entity (Agility before the merger, the combined company, or pro forma) and an exact quote.
- **Figures:** revenue, gross profit, operating loss, net loss, operating cash flow, capex, stock pay, cash and investments, debt.
- **Periods:** the last two fiscal years, the latest year to date, and the prior year to date.
- **De-SPAC items:**
  - trust redemptions and cash delivered;
  - PIPE and other financing at closing (size and price);
  - sponsor shares and any vesting or earnout terms;
  - earnout shares for former Agility holders;
  - warrants (number, strike and redemption terms);
  - options and RSUs outstanding;
  - lock-up terms;
  - shares registered for resale.

A point without a verified quote is "unresolved". Pro forma figures are labelled pro forma, never mixed with reported ones.

## Methods

**M1. Owner cash.** Owner cash = operating cash flow − capex − stock pay (TTM if buildable, else the latest fiscal year). If it is zero
or negative: "can't be priced on today's cash" (as ServiceTitan and Cerebras).

**M2. Market value, two ways.**
- **Basic:** price × common shares outstanding after closing.
- **Fully diluted:** basic plus warrants (treasury method at today's price), options and RSUs, and earnout shares. The earnout shares are
  shown both with and without, and the cut-off for "fully diluted" is stated.

**M3. What the price requires (CB-1 rule).** The owner cash needed in year 10 for a 10% yearly return from the fully diluted market
value, at 20× owner cash, with interim cash and further dilution ignored (both make it harder). Shown as the year-10 revenue
needed at owner-cash margins of 10%, 15% and 20% (an illustrative grid, not a forecast). Comparison points are the latest
revenue and owner-cash margins of the robotics and automation companies already run through UW-B (RB-1 runs on disk), as recorded.

**M4. Cash runway.** Cash and investments after closing (pro forma if that's the only basis) divided by yearly cash burn
(−(operating cash flow − capex), latest 12 months or annualised YTD, labelled). Shown in months. If the runway is under 24 months,
the page says further dilution is likely to be needed.

**M5. Dilution overhang.**
- Fully diluted ÷ basic shares.
- Shares registered for resale ÷ shares outstanding.
- Lock-up expiry dates.

**M6. Commitments evidence.** Verbatim quotes on customers, deployments (units), contracts, backlog, RPO, deferred revenue,
concentration, related parties, going concern and material weakness. Recorded as quoted, with the period. "Unresolved" where silent.

**M7. Management projections**, if the proxy contains them: revenue and units by year, quoted. They're shown only beside M3's
requirement, labelled "management claim, not used". The reading compares them with M3 without endorsing either.

## Caveats restated on the page
- Days of trading history.
- De-SPAC listings carry warrant and resale overhangs. No base rate for de-SPAC returns is measured in this project, so none is claimed.
- BT-1 and AN-2 found no screen edge.

## Output
`AR1_RESULTS.md`, an owner page and a catalog entry. D26 goes into `OPEN_DEFECTS.md`. An independent review is offered, not run.
