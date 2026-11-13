# CB-1 results: Cerebras Systems (CBRS)

**Plan:** `CB1_PLAN.md`, frozen at 0694fe4 before any Cerebras data. `SHADOW_ONLY`. This is not a buy or sell call and not a `VALIDATED_ASYMMETRY` classification. All figures come from `cb1_output.json` and the verified record `cb1_manual.json`.

## Data

**SEC requests 1846–1849:**
- submissions;
- companyfacts;
- the 10-Q for the quarter to 2026-09-30, filed 2026-11-12;
- the IPO prospectus (424B4, dated 2026-05-13).

**Yahoo request 997:** the price chart.

**Verification:**
- `cb1_check.py`: 49 quotes found word for word; every figure's digits appear in its quote.
- The 10-Q figures match SEC companyfacts exactly (`crosscheck_companyfacts_usd_k`).

**Path B.** SQ-4 `compute4` returned "NOT_CHECKED … latest annual report: none". Cerebras has no 10-K yet.

## Price
- **$97.75**, the completed close of 2026-11-12.
- **The Q3 results came after this close.** The 8-K (item 2.02) was accepted at 16:03:59 New York, so the close does not reflect them.
- **Against the IPO:** priced at $185.00 and first closed at $311.07 on 2026-05-14. The lowest close was $81.71 (2026-11-05).
- **Market value $23.75B** on 243.0M shares (Class A 160.1M, B 69.2M, N 13.7M; cover date 2026-11-05).
- **Warrants:** OpenAI up to 33.4M shares and G42 up to 1.9M, both at about $0.
- **Cash:** cash and investments $7.36B, plus restricted cash $0.44B. Less the OpenAI working-capital loan ($0.83B), net cash is **$6.53B**, so the enterprise value is $17.2B.
- **Revolving facility:** up to $850M. No borrowing line appears on the balance sheet (inference).

## Figures ($M)

| | FY2024 | FY2025 | 12 months to 2026-09-30 |
|---|---|---|---|
| Revenue | 290.3 | 510.0 | 755.8 |
| Gross profit | 122.7 | 199.1 | 224.1 (29.7%) |
| Operating income | −101.4 | −145.9 | −750.2 |
| Net income | −481.6 | 237.8 (includes a $363.3M one-time gain) | −651.4 |
| Operating cash flow | 452.0 (customer deposits +$640M) | −10.1 | −264.7 |
| Capex | 23.4 | 382.7 | 1,127.7 |
| Stock pay | 58.6 | 49.8 | 557.7 (Q3 alone 155.1; IPO-related awards) |
| **Owner cash** | 370.0 | −442.6 | **−1,950.1** |

**Labels:**
- **Can't be priced on today's cash.**
- Scenarios are not computed (no owner cash), so it is not lopsided on price.
- Price ÷ sales 31.4×; enterprise value ÷ sales 22.8×.

## What the price requires (pre-specified in the plan)

Owner cash needed in year 10, for a 10% yearly return at 20×: **$3.08B**.

| Revenue growth case | Growth a year | Year-10 revenue | Owner-cash margin needed |
|---|---|---|---|
| UW-1 base (typical for size class $325–700M in 2015 dollars) | 9.6% | $1.89B | 163% |
| UW-1 bull (top quarter) | 13.6% | $2.70B | 114% |
| FY2025 growth (+75.7%) kept up for 10 years | 75.7% | $212B | 1.5% |

**Post hoc (not in the plan; added after reading the backlog).** The $26.1B backlog is to be recognised about 33% over the 24 months to September 2028 and 44% in months 25–48. That is about $4.3B and $5.7B a year. If revenue stopped at $5.7B a year, it would need a **54%** owner-cash margin.

## Relationship evidence (quoted; dated; not classified)

- **OpenAI (MRA, December 2025):**
  - 750MW that "OpenAI is contractually committed to purchase", over 3–4 years, extendable to 5;
  - an option for a further 1.25GW by 2030.
- **What Cerebras gave in return:**
  - **Loan:** OpenAI lent about $1.0B (January 2026). It is repaid through services: $175.5M so far, with $829.1M outstanding.
  - **Warrant:** OpenAI holds a warrant for up to 33,445,026 Class N shares at $0.00001. It vests on milestones including market capitalisation or payment thresholds.
- **The commitment is paid for in part with Cerebras equity and financed in part by the customer.** It is still a contractual commitment, as quoted.
- **Revenue is reported net of warrant amortisation:** $82.7M in nine months, with $1.09B of customer-warrant assets left to amortise.
- **Concentration:**

| Customer | Q3 2026 | 9M 2026 | FY2025 | FY2024 |
|---|---|---|---|---|
| MBZUAI | 38% | 45% | 62.0% | — |
| OpenAI | 34% | 25% | — | — |
| G42 | 7% | 9% | 24% | 85% |

  G42 and MBZUAI are related parties of each other, so they count as one relationship, not two independent ones.

## Other quoted facts
- **Supply:** all wafers come from TSMC, with no long-term supply commitment.
- **Exports:** sales abroad need export licences.
- **Controls:** disclosure controls were not effective at 2026-09-30, because of material weaknesses.
- **Voting:** Class B shares carry 20 votes each, about 99.2% of the vote after the IPO.
- **Lock-up:** ends on the earlier of the second trading day after the Q3 results and 180 days after the prospectus (dated 2026-05-13).
  - That is about **2026-11-09**: Claude's date arithmetic, not stated in the filing.
  - Up to about 171.1M shares could be released early.

**Unresolved:**
- outstanding options and RSUs (counts);
- data-centre lease commitments not yet commenced.

## Caveats
- **A short trading history** (127 days).
- **The results came after the price.**
- **The stock pay figure is lifted by IPO-related awards.** Using Q3 × 4 ($620M) gives a similar picture.
- **BT-1:** screen groups showed no consistent edge.
- **AN-2 Part T:** flags showed no reliable edge.
- **Not independently reviewed.**

## Page

`cb1_page.py` builds the page, published privately as "Cerebras Underwriting": https://claude.ai/artifact/KJJUmYENXbYq1K2p1YsXNC
