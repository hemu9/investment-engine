# EX-1: extended underwriting of FIX, SANM and IESC, plus outside investors' verdicts on management (frozen before new data)

**Status: frozen when first pushed.**

**Authority.** On 2026-11-13 the owner wrote: "let's extensively underwrite FIX, SANM, IESC along with finding positive/negative evaluation of management by external investors like hedge funds, etc. build upon what we already found before". The rules are Claude's (Phase 0 §11, 26bf4a8). `SHADOW_ONLY`. This is not a buy or sell call and not a `VALIDATED_ASYMMETRY` classification.

**Companies:**
- Comfort Systems USA (FIX, CIK 1035983);
- Sanmina (SANM, 897723);
- IES Holdings (IESC, 1048268).

None is on the excluded list.

## Part U: underwriting, building on earlier passes

- **U1. Today's figures.** Run `uwb.py` (UW-B rules, UWB-AM-1/2, including the VM-1 type view) for each company.
- **U2. Earlier findings,** restated with their sources and commits:
  - SQ-4 and CL-1: lopsided on price;
  - UW-2 and BS-1: stress tests and the C1 prepayment shares (FIX 89%, IESC 95%; D6);
  - SANM: TTM over three-year mean of 2.64;
  - BK-1: insider buying and selling.
- **U3. The prepayment question (D6), current.**
  - From companyfacts: customer prepayments (`ContractWithCustomerLiabilityCurrent`, then `ContractWithCustomerLiability`) at the latest date and a year earlier, against 12-month owner cash.
  - Owner cash excluding the prepayment change = owner cash − (prepayments now − a year ago).
  - This is presentation only. It changes no label.
- **U4. Claude's reading.** One short written paragraph per company, marked as Claude's reading (INFERENCE), not a computed result.

## Part E: what outside investors are signalling (SEC sources only)

Limits:
- **Weak evidence:** under the validated-asymmetry rules, generic or passive institutional ownership is not strong validation.
- **Correlated holders:** these are reported as observed, with no de-duplication beyond the index/passive split.
- **No judgment calls:** no fund is labelled a "hedge fund" by guesswork. 13F does not say which filers are hedge funds.

### E1. Shareholder votes

From the latest 8-K with item 5.07, via its index and the primary document or the document holding the vote table. Record:
- the say-on-pay vote (for, against, abstain);
- the lowest director "for" share.

Quotes are checked verbatim.

**Reading rules:**
- say-on-pay below 70% is a negative signal;
- 90% or more is ordinary support;
- any director under 80% is noted.

### E2. Activists and large holders

From each company's submissions, forms filed since 2024-11-13:
- `SC 13D`, `SC 13D/A`, `SCHEDULE 13D`, `SCHEDULE 13D/A` (activist or control intent): every one is read, and its Item 4 (purpose) is quoted;
- `SC 13G` and `SCHEDULE 13G` filings and amendments (passive): only the filer name and percent of class, at most the 12 most recent per company;
- `DEFC14A`, `PREC14A`, `DFAN14A` (proxy contests): presence only.

### E3. Institutional holdings (13F)

- **Data:** the SEC Form 13F data sets for the filing periods holding the 2026Q1 and 2026Q2 reports (the latest complete pair; 2026Q3 is not yet published). The data-sets page is fetched to find the two zip names.
- **Matching:** by CUSIP, found from the data itself by issuer name and checked against each company's name. Share counts only (`SSHPRNAMTTYPE` = SH), with no options.
- **Per company:**
  - the number of 13F filers holding at each quarter;
  - new, exited, increased and decreased holders (by share count);
  - net change in shares held;
  - the 15 largest holders at 2026Q2 with their change.
- **Labels:** filers whose names contain Vanguard, BlackRock, State Street, Geode, Northern Trust, Charles Schwab, Invesco, Dimensional or "Index" are labelled index/passive-heavy. All others are "other managers".

### Not covered (stated)

- short interest (not an SEC source);
- analyst ratings;
- private conversations;
- 13F positions after 2026-06-30;
- the 2026Q3 13F filings now being filed.

## Data and caps

| Source | Cap | Used | Expected this pass |
|---|---|---|---|
| SEC | 2,400 | 1,854 | about 50: UW-B gaps; 3 × (8-K index + document); 13D and 13G documents (at most 12 13G per company); the 13F page and 2 data sets |
| Yahoo | 1,300 | 1,000 | 3 |

## Output

- `ex1_output.json`, `EX1_RESULTS.md`;
- three UW-B pages and one combined page with links;
- verbatim checks for every quote.
