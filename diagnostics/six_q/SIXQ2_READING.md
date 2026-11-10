# SQ-2: how to read the results (INFERENCE, model-written; not a recommendation)

Written by Claude after SQ-2 was run, so it is post hoc. The rules are in `SQ2_RULES.md`, frozen at `961ff44` and pushed at 05:21:06Z before any SQ-2 value was computed. SQ-1's output is byte-identical to before. Everything here is `SHADOW_ONLY`.

## What the four fixes did

| Fix | What changed | Did it work? |
|---|---|---|
| SQ2-4: share-count fallback | MCD is now included, on its cover-page count (basic, not diluted) | Yes, with the stated limitation |
| SQ2-3: more debt labels; debt-free told apart from unknown | Q4 `UNKNOWN` fell from 39 to 18. Domino's now shows $4.9B of debt and is `STRETCHED` | Yes. The remaining 18 report interest expense but tag no debt concept the rule knows |
| SQ2-1: upkeep capex = min(capex, depreciation) | Alphabet and Amazon become solvable: Q1 `DEMANDING`, Q6 `INDEX_LIKE`. Meta moves from `VERY_RARE` to `PLAUSIBLE` and now passes | Mechanically, yes. **But the pass is only as good as the generous basis** (below) |
| SQ2-2: boom-and-bust averaging | Micron's owner cash falls from $78.9B (TTM, upkeep basis) to $17.6B (5-year mean). Q1 becomes `RARE`, and it no longer passes | For Micron, yes. **For many others the test misfires** (below) |

## Defects found by the author's own check after the run

The test flags 24 companies as `CYCLICAL`. They fall into four kinds:

1. **Genuine cycles, roughly as intended:** MU (revenue fell 49.5%), LRCX (14.5%) and MCO (12.1% in 2022, a debt-issuance downturn). Arguably also NVDA, which is flagged only for a margin swing of 46.8 points.
2. **Growing companies that turned profitable**, flagged only by the margin-range criterion: CSGP, DASH, DUOL, ETSY, GWRE, INTA, IOT, MDB, OKTA, PLTR, RBRK, RDDT, S, SHOP, SNOW, UBER and ZS.
   - Their margins rose rather than cycled. Averaging five years penalizes the improvement.
   - RDDT, OKTA, MDB and INTA become `NOT_SOLVABLE` as a result.
   - **This is a design flaw.**
3. **Spin-offs and divestitures read as revenue falls:** DHR (24.1%; Veralto spun off in 2023) and VRSK (16.7% in 2022, after selling businesses). "As first reported" compares a year with a business against a year without it.
4. **Revenue concepts mixed across years:** MA's "25.5% fall" is an artifact. For 2019–2021 the first concept with a value is RevenueFromContractWithCustomerExcludingAssessedTax, at 29.84B for 2021, while 2022 onward uses Revenues (22.24B for 2022). MA's two tags measure revenue on different bases.
   - This per-period mixing (B-3) also affects SQ-1's history-based tests (Q2 and Q3) for any company whose tags changed meaning.

**Not fixed here.** SQ-2 stays as frozen. A third version needs the independent review's findings and the owner's go-ahead. The intended fixes would be:
- make the cyclical test require both a fall and a recovery, or a revenue fall only;
- detect concept switches and restatements, using a later 10-K's comparative figures where they exist;
- treat large divestitures separately.

## Meta's pass depends on the generous basis

Meta's trailing capex was $104.4B against $23.6B of depreciation.
- **Upkeep basis:** owner cash is $82.5B, so Q1 is `PLAUSIBLE` and it passes.
- **SQ-1's strict basis:** owner cash is $1.7B, and Q1 is `VERY_RARE`.

The truth depends on whether today's AI spending earns a return. That is exactly what the screen cannot judge. Alphabet and Amazon are in the same position (owner cash of $121.1B and $94.5B on the upkeep basis, against −$10.7B and −$66.8B on the strict basis).

## The 15 that pass SQ-2's automated checks (alphabetical; not a buy list)

ADBE, ADP, ADSK, BR, FDS, FIX, INTU, META, PAYX, PCTY, PTC, RMD, ROL, SYK and TYL.
- **Against SQ-1:** MU and MCO dropped out. MCO dropped because of its genuine 2022 downturn, which the averaging includes. META came in, on the generous basis.
- **The other 14 pass under both versions.**

## Limits

SQ-1's limits still apply. Beyond those:
- The cyclical test is unreliable for the kinds in 2–4 above.
- The upkeep basis is generous to heavy investors.
- The SQ-2 changes were chosen after seeing SQ-1, so a company's moving between versions is not evidence that either version is right.
