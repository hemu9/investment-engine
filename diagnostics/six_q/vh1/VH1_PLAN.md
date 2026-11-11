# VH-1: how today's price compares with each candidate's own past (frozen before any new data)

**Status: frozen when first pushed**, before any VH-1 price history is fetched. **It is not blind:** the candidates and their current results are known.

**Authority.** On 2026-11-10 the owner wrote: "let's keep going until the reset. think of something useful. be creative". Their earlier question was about "asymmetric oppurtunities … given the recent valuation resets". The rules are Claude's, revisable by the owner (Phase 0 §11). `SHADOW_ONLY`. This is descriptive only: no thresholds, labels, ranking or buy/sell reading.

## Companies

The 13 "lopsided on price" companies on the candidates page, alphabetical. AECOM is included and marked with its year-old-figures caveat.

## Data

One Yahoo daily chart per company, from 2019-01-01 to now (13 requests; Yahoo cap 350, 335 used), through `sixq_fetch._get`.

## Measure: price ÷ spare cash per share, now and in the past

**In each past fiscal year**, using the per-share history already stored by UW-1 or BS-1 (split-adjusted diluted shares):
- the price is the first daily close on or after **the date that year's 10-K was filed**. The filing date is the earliest `filed` date of that year's annual operating-cash-flow fact in companyfacts on disk. This is the date the numbers became public: the `RESEARCH_AS_OF` timing.
- multiple = that price ÷ that year's spare cash per share.
- Years with spare cash at or below zero are shown as "no spare cash", with no multiple.

**Today:** the stored market value ÷ the stored owner cash used (the same basis as the stress tests).

**Reported:** each year's multiple and date, today's multiple, and the low, median and high of the past multiples.

## Known limits, stated before any result

- Spare cash per share uses each year's figures as last reported, which may include later restatements. The price uses the original filing date.
- Short histories (SNDK, a 2025 spin-off) give few points.
- AECOM's "today" uses its year-old figures (D10). Its 12-month recheck is shown beside it.
- Yahoo prices are split-adjusted, not dividend-adjusted, and are not an official exchange source.
