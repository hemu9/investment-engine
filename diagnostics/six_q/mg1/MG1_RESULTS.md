# MG-1 results: what would have to go right for ServiceTitan (TTAN)

**Plan:** `MG1_PLAN.md`, frozen at 59b804a before the comparison data was read. `SHADOW_ONLY`. This is not a recommendation, not a buy, sell or short call, and not a `VALIDATED_ASYMMETRY` classification.

**Data.** Every number comes from `mg1_output.json` (`mg1.py`), which made no network requests. The sources are:
- the UW-B run of 2026-11-15;
- the FY2026 10-K and the 8-K of 2026-09-08;
- the SEC bulk archives of 2026-11-16, read in memory.

## R1. The target

| | |
|---|---|
| Price (close 2026-11-13) | $82.61; market value $7,919M |
| Owner cash, TTM to 2026-07-31 | **−$102M** (operating cash $140.8M − capex incl. software $23.9M − stock pay $219.2M) |
| Year-10 owner cash needed for 10% a year (20× exit) | **$1,027M** (8% a year: $855M; 12% a year: $1,230M) |
| As a multiple of today's revenue ($1,064.7M) | 0.965× |

In plain terms, the company has to generate, in owner cash, about as much as its entire revenue today. The need moves in proportion to the price. At the 2026-09-17 low of $54.25 it would be about $675M.

Stock pay is already counted as a cost in owner cash, so future dilution is not counted again.

## R2 + R3 + R4. The paths, and how often each part has happened

| Growth a year for 10 years | Year-10 revenue | Owner-cash margin needed | Companies this size that grew that fast (Base Rate Book, real) | Big software companies at or above that margin today (of 52) |
|---|---|---|---|---|
| 8.48% (typical for its size) | $2,403M | 42.7% | 50% | 1 |
| 12.47% (top quarter for its size) | $3,448M | 29.8% | 25% | 4 |
| 15% | $4,307M | 23.8% | 17% | 10 |
| 20% | $6,593M | 15.6% | 6.5% | 21 |
| 24.5% (its FY2026 growth) | $9,527M | 10.8% | 3.0% | 27 |

Each row needs both of its parts at once: that much growth, and that margin. The two odds are shown side by side and are not multiplied, because growth and margin are not independent.

**R4 in detail.** The comparison set is 52 US-listed companies with SIC 7370–7374, a latest 10-K for a fiscal year ending on or after 2025-06-01, and revenue of $2–15B.

| | Lower quarter | Median | Upper quarter | ServiceTitan TTM |
|---|---|---|---|---|
| Owner-cash margin | 4.8% | 11.4% | 22.1% | −9.6% |
| Cash before stock pay | 17.5% | 26.0% | 30.6% | 11.0% |
| Stock pay / revenue | 3.8% | 10.8% | 16.9% | 20.6% |

Caveats on the comparison set:
- It is broad. It includes IT services, games and internet companies, not just subscription software.
- It contains survivors that reached $2B+, which flatters the odds.
- 10 companies have no PP&E capex tag, so their capex counts as 0 (flagged in the output).
- 5 companies could not be computed (missing SBC or OCF tags) and are listed in the output.
- Excluded companies were skipped before reading.

## R5. Look-alikes from 2014–16: what happened

The cohort is US software companies with $0.5–2.0B of revenue, growth of at least 15%, and negative owner cash, each in its first qualifying year from 2014 to 2016. There are 10.
- **6 stopped reporting:** Concur, NetSuite, Ultimate Software, LifeLock, Splunk and APX Group. The archive does not say why. From general knowledge, not checked here, most were takeovers. The owner outcome is unknown.
- **4 still report.** The bar is S = latest owner-cash margin × (1+CAGR)^10, which has to reach at least 0.965:

| Company | Base year | Growth that year | Revenue CAGR since | Latest owner-cash margin | S | Reached the bar? |
|---|---|---|---|---|---|---|
| ServiceNow | FY2014 | 61% | 31.0% | 19.7% | 2.93 | Yes |
| Workday | FY2015 | 68% | 25.5% | 12.1% | 1.16 | Yes |
| Nutanix | FY2016 | 108% | 19.0% | 16.9% | 0.960 | Just short |
| Block | FY2015 | 49% | 34.3% | 5.0% | 0.954 | Just short |

Two of the four cleared the bar ServiceTitan now faces, and two just missed. In its base year, every one of the four was growing at **49–108%**. ServiceTitan grew 24.5% in FY2026 and 21% in Q2 FY2027.

## R6. ServiceTitan's own drivers

**Revenue growth** by fiscal year: 31.3% (FY2024), 25.7% (FY2025), 24.5% (FY2026). Then 22.7% in H1 FY2027 and 21% in Q2 FY2027.
- FY2027 guidance is $1,139–1,144M, which is **18.5–19.1%**.
- The Q3 guide of $285–287M against Q3 FY2026's $249.2M implies **14.4–15.2%**. Whether past guidance proved conservative was not checked.

**GTV** (dollars invoiced by customers through the platform) was $26.8B in Q2, growing **17%**, down from 19% a year earlier.
- Revenue per dollar of GTV in the quarter was 1.09%, up from 1.06%.
- So revenue grows faster than GTV because ServiceTitan earns more per dollar its customers invoice.
- Net dollar retention is "over 110%" in each of the last three fiscal years. That is the only disclosure: no exact figure is given.

**Revenue mix (Q2):** subscription $212.4M (+21.5%) and usage $72.1M (+24.4%). Usage is 25% of platform revenue and moves with customers' transactions.

**Customers:** about 10,800 Active Customers (over $10,000 of annual billings), more than 97% of billings.

**Margins:**

| | FY2023 | FY2024 | FY2025 | FY2026 | TTM |
|---|---|---|---|---|---|
| Cash before stock pay | −44.9% | −13.6% | 2.0% | 8.9% | 11.0% |
| Stock pay | 13.7% | 16.7% | 21.2% | 20.5% | 20.6% |
| Owner-cash margin | −58.7% | −30.3% | −19.2% | −11.6% | −9.6% |

## Answer: what would have to go right

All three of these at once, for a decade:
1. **Growth stays in the mid-to-high teens or better.** At 15% a year the need is a 23.8% owner-cash margin; at 20% it is 15.6%.
   - Only about 17% of companies this size have kept up 15%, and about 6.5% have kept up 20%.
   - ServiceTitan is decelerating now: 24.5% (FY2026), then 21% (Q2), then 14–15% (the Q3 guide).
2. **Cash before stock pay roughly triples, from 11% to about 30%.** That is the upper quarter of big software companies today.
3. **Stock pay roughly halves, from 20.6% of revenue to about 10%.** That is the median today. It has not fallen in two years.

**One coherent version:** 15% growth, 33% cash before stock pay and 9% stock pay give a 24% owner-cash margin, which is $1.03B in year 10. The growth and the cash margin are both beyond the upper quarter of what has been achieved, and the stock pay is better than the median.

The look-alikes show it can be done: ServiceNow and Workday did it. But both were growing three times faster at the same size.

## R7. What could stop it (reading, labelled judgment; each item is sourced)

1. **Growth fades faster than the path needs.** Growth has slowed every year (R6). If the Q3 guide's 14–15% becomes the new run-rate and keeps fading toward its size class's typical 8.5%, the margin needed rises to 30–43%. Only 1 to 4 of the 52 big software companies reach that.
2. **The customers' own business turns.** GTV is "a proxy for the total revenue our customers generate", and usage revenue (25%) moves with it. The 10-K names the risk: "reductions in maintenance spend by commercial property owners or residential customers", plus inflation, interest rates and consumer confidence.
3. **Stock pay stays high.** At 20.6% of revenue, stock pay alone is almost twice the current 11% cash margin.
   - Owner cash charges stock pay as a cost, so it has to fall for owner cash to arrive.
   - Insiders and venture funds sold $97M (251 sales by 15 sellers) and bought nothing between 2025-10-01 and 2026-09-30. Post-IPO fund sales are common; this is weak evidence either way.
4. **Competition, including AI.** The 10-K names Salesforce, SAP, FieldEdge, Workwave, ServiceTrade, AccuLynx, BuildOps, HouseCall Pro, JobNimbus and Jobber.
   - It expects competition to increase, including from technologies "expedited by advancements in AI".
   - ServiceTitan's own answer is its AI ("agentic operating system", the Max pilot with over 700 enrolled locations). That could raise revenue per customer, or reset what customers will pay.
5. **Pricing changes.** From the 10-K: "we may implement changes to our pricing model … these modifications may not achieve the intended effectiveness".
6. **Control.** The co-founders hold about 61% of the voting power through 10-vote Class B shares. Outside owners cannot force a change of course on spending or stock pay.

**What would change this answer:**
- **The price.** The need moves in proportion to it; at $54.25 it would be about $675M.
- **The next results**, Q3 FY2027 (expected in early December; date not confirmed): whether revenue growth lands above the 14–15% guide, GTV growth, stock pay as a share of revenue, and cash before stock pay.

## Reproduce

    python3 -I -B diagnostics/six_q/mg1/mg1.py
