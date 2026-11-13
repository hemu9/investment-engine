# Nvidia (NVDA): downside at the current price (frozen before the new price is fetched)

**Status: frozen when first pushed.**

**Authority.** On 2026-11-13 the owner asked: "is nvidia a buy given a 3 year holding target", then "whats the downside on current price". The rules are Claude's (Phase 0 §11, 26bf4a8). `SHADOW_ONLY`. These are not forecasts or probabilities, and not a buy or sell call.

**New data.** One Yahoo chart request (NVDA, last 5 days). The price is the latest provided, labelled with its time: the completed close if the market is shut, otherwise intraday (SQ3-AM-5).

**Fixed inputs** (`nvda_manual.json`, 2026-11-10; unchanged):
- owner cash over the 12 months to 2026-07-26: $119.8B (strict);
- net cash: $36.0B;
- diluted shares: 24,285M.

The quarter to October 2026 has not been reported yet (due 2026-11-17, a news report).

**Value per share** = (owner cash × multiple + net cash) ÷ diluted shares, compared with the current price.

## Cases

| Case | Owner cash | Multiples shown |
|---|---|---|
| D1. Business holds, market pays less | $119.8B | 25×, 20×, 15× |
| D2. Growth stalls and margins slip | −30%: $83.8B | 25×, 20× |
| D3. Fiscal 2023 repeat | −82%, the FY2022→FY2023 change ($6.13B → $1.10B): $21.5B | 50×, 30× |

## D4. History

Nvidia's own largest peak-to-trough falls, measured from the BT-1 adjusted-close chart on disk (2017-01-03 to 2026-11-10):
- the three largest falls that don't overlap;
- each with its dates and the time taken to regain the peak.

**Reported beside the cases:** the price change since 2026-11-10 ($167.98 intraday; $168.89 close).
