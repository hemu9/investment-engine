# EX-1 results: FIX, SANM, IESC: underwriting and outside investors' signals

**Plan:** `EX1_PLAN.md`, frozen at 2ed9eee before new data. `SHADOW_ONLY`. This is not a buy or sell call and not a `VALIDATED_ASYMMETRY` classification.

**Pages:**
- combined: https://claude.ai/artifact/Jj1XFMVLDc2CPeepFz6fea
- FIX: https://claude.ai/artifact/6a1QjZtEREGgN1aRr87xNX
- SANM: https://claude.ai/artifact/Sm93kTBjdrodx2BSuPYAcj
- IESC (split-corrected): https://claude.ai/artifact/E1rZ8SntfrzeHLSJkHEdkw

## Data

**SEC requests 1855–1901:**
- 8-K item 5.07 documents (3);
- 13D (3, IESC) and 13G (12 per company at most) primary XML;
- the 13F data-sets page;
- two 13F data sets (about 100 MB each).

One 404 is recorded (1900). The June–August data set sits in a different folder from the one first tried; it was fetched correctly as 1901.

**Prices:** Yahoo 1001–1003, through UW-B.

**Verbatim check:** every vote quote was found in its 8-K (`ex1_output.json` → `verbatim_check`).

## Results

| | FIX | SANM | IESC (split-corrected) |
|---|---|---|---|
| Price (12 Nov close) | $1,128.09 | $164.48 | $348.34 per pre-split share ($174.17 market) |
| Market value | $39.65B | $9.07B | $7.04B (the screen showed $3.52B: D24) |
| Price ÷ 12-month owner cash | 16.5× | 17.9× | 32.9× |
| UW-1 bear / base / bull | +1.6% / +14.2% / +20.7% | +0.5% / +13.0% / +19.5% | −6.7% / +6.4% / +12.9% |
| Lopsided on price / survives stress | yes / **no** (S2 −11.7%) | yes / **no** (S2 −10.6%) | **no** / no |
| Owner cash without the prepayment build (D6) | $266M (the build, $2,138M, is 89% of owner cash) | not tagged | $11M (build $203M, 95%) |
| 12-month ÷ three-year mean owner cash | 3.19 | 2.64 | 1.23 |
| VM-1 type view | DEFAULT, VM-D −8.9% (against G0 +15.6%) | CYCLICAL, VM-Y +6.6% (against +13.0%) | DEFAULT, VM-D +7.8% (against +6.4%) |
| Say-on-pay (for ÷ for+against) | 96.4% | 81.4% | 92.8%; about 82% excluding Tontine's likely votes (INFERENCE) |
| Lowest director support | 89.2% (Wallis-Lage) | **56.9% (Sankaran)**; three others 81–84% | 96.6% (Koshkin) |
| 13D (activist or control) | none | none | Tontine (Gendell) group: about 53.2% → 51.7%. Sales of 145,837 shares (Aug–Sep 2025) and 182,094 (Nov 2025–Jan 2026); none in the 60 days to 2026-10-05 |
| 13G (latest per holder) | Vanguard entities, BlackRock 8.3%, FMR 4.1%, Capital World 4.7% | **FMR 5.8% → 15.0%** (2025-03 → 2026-06), BlackRock 9.3%, Vanguard entities | FMR 10.6–12.0% |
| 13F holders Mar → Jun 2026 | 1,184 → 1,341 (258 new, 101 exited) | 451 → 573 (180 new, 58 exited); shares held 53.0M → 50.3M | 342 → 410 |
| Insiders (BK-1 window) | 0 purchases; 30 sales, $185.2M | 1 purchase ($0.1M); 20 sales, $43.0M | 0 purchases; 144 sales, $255.8M |
| Proxy contest filings | none | none | none |

## Changes to earlier findings

- **IESC "lopsided on price"** (SQ-4, CL-1, BS-1, first UW-B run) was an artefact of the August 2026 split (D24). Corrected, it is not lopsided.
- **FIX and SANM:** unchanged (lopsided on price, fail stress). The prepayment caveat (D6) is now quantified for today: FIX's owner cash without prepayments is $266M.

## Limits

- 13F holdings are as of 2026-06-30. No filer is labelled a hedge fund.
- Trading firms' 13F positions often hedge other positions.
- The non-Tontine pay support assumes Tontine voted all of its 53.2% for. That is inference.
- Not independently reviewed.
