# BABA-1 results: underwriting Alibaba (BABA)

**Plan:** `BABA_PLAN.md`, frozen at dea64c2 before any request.

**BABA-AM-1** (23af840) is post hoc: written after the data was read and before any owner-cash figure was computed.
- **Capex:** the planned label wording matched only a line in the non-GAAP reconciliation, so the cash-flow statement line is used instead.
- **Shares:** the market value includes the 710M shares placed on 2026-08-26.

**Code and outputs:** `baba_fetch.py`, `baba_files.json`, `baba.py`, `baba_output.json` and `baba_page.py` (reuses BIDU-1's formatting).

**Page:** https://claude.ai/artifact/VJmDMWz9CrgRNANHDuKZoe

**Requests:** 11 SEC (the plan's ceiling) and 1 Yahoo. `SHADOW_ONLY`: not a buy or sell call.

## Verdict: **can't be priced on today's cash** (not lopsided; fails stress)

**Basis:** FY2026 (year to 2026-03-31, 20-F), at RMB 6.8980 per US$. That is the 20-F's stated rate, and it matches the revenue pair exactly.

**Market value: $226.94B.** That is the $90.62 close (2026-11-16) × (19,324M diluted June-quarter shares + 710M placing shares) ÷ 8. Without the placing shares it is $218.89B. The verdict is the same on every share count.

| | FY2024 | FY2025 | FY2026 |
|---|---|---|---|
| Revenue | $136.44B | $144.44B | $148.40B |
| Operating cash flow | $26.47B | $23.70B | $11.05B |
| Capex (statement line) | $4.65B | $12.46B | $18.28B |
| Stock pay | $2.69B | $2.03B | $1.62B |
| **Owner cash** | **$19.13B** | **$9.22B** | **−$8.85B** |
| Company's free cash flow | $22.65B | $10.71B | −$6.76B |

- **Scenarios:** none computable.
- **S2:** the three-year mean is $6.50B, giving a bear return of **−7.3%** a year.
- **The lopsided bar at today's price:** about **$12.13B** of owner cash a year. Alibaba made more in FY2024 and less in FY2025–26.

## Context (release and Hong Kong filings, quoted word for word)

**June quarter 2026:**
- revenue RMB 269.0B, +9%;
- income from operations −57%;
- operating cash flow RMB 22.9B;
- capex RMB 67.7B, +75%;
- the company's free cash flow **−RMB 44.7B**;
- AI cloud revenue RMB 48.4B, with external cloud growth of 45%.

**Placing, 2026-08-26:** 710,000,000 new shares at HK$112.7 (3.7%), about HK$80B. The company said it would put 100% of the proceeds into AI. Issued shares were 19,901,959,514 at 2026-09-29.

**Balance sheet at 2026-06-30, converted:**
- net cash $10.67B;
- non-current equity securities and equity-method stakes $79.19B at book;
- together $89.86B (current equity securities of $12.78B shown separately, not counted).

The market value leaves roughly **$137B** for the operating businesses. Unlike Baidu, the price rests on those businesses, not on the cash pile.

**Coming up:**
- a board meeting date was announced on 2026-11-06, which in Hong Kong practice usually means the results meeting, so September-quarter results look close (date not read);
- a proposed T-Head spin-off and Hong Kong listing was announced on 2026-11-10.

## Answer

The framework has no price at which Alibaba passes, because owner cash turned negative in FY2026 and spending has since accelerated. If owner cash returned to its FY2024 level ($19.1B), today's price would clear the lopsided bar ($12.1B). Whether the AI build-out gets it back there is the question this cannot answer.

This is not a buy or sell call.

## Limits

- The basis ends 2026-03-31.
- Yuan moves are not modelled: the release's June rate was about 1.7% stronger.
- The page was built by hand and has not been independently reviewed.
- China-specific risks and the value of the stakes are not covered.
