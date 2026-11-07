# NET-3 Stage 1: independent view before reading V1 (written 2026-11-07)

## 0. Blindness statement (honest)

**Stage 1 is NOT blind.** Before I opened any file, my context already contained the V1 headline result twice:
1. the loaded auto-memory index line "PR #61: NET-1 v001 + NET-2 V1 valuation (frozen 58d7722, results 6e8bcdc, **base 5y IRR −20.7%**)";
2. the task brief itself: "the work concludes that at $268.75 all three scenarios give a negative 5-year return (base about −20.7% a year)".
The gitStatus snapshot also showed the commit subjects (no numbers beyond those above). I have not opened V1_METHOD.md, valuation_v1*.py/json, v002.md, the README or `git log`. My numbers below were set from the filings, but I knew the sign and rough size of the answer, so anchoring toward a negative figure cannot be excluded. Treat my base case as a partially independent check, not a blind one.

Read for Stage 1: CLAUDE.md (in context), v001.md, the Q3 2026 EX-99.1 (0001477333-26-000060), Q3 2026 10-Q notes 7, 9, 10, 15, 16 and MD&A cost lines (0001477333-26-000061), FY2025 10-K equity/tax/headcount sections (0001477333-26-000016), FY2025 10-K/A compensation sections (0001477333-26-000026), r1_event.json (prices only).

## (a) Quality bar, by lens (my recollection of their methods; verified in Stage 2)

Labels: FACT = from local filings; JUDGMENT = mine.

**Hohn (TCI).** Recollected bar: very high barriers to entry, pricing power, durable growth, low disruption risk, strong FCF, concentrated long holding (rail, ratings agencies, payments, aerospace engines, Alphabet/Microsoft).
- For: FACT, revenue grew 28.8–52.3%/yr FY19–FY25 and re-accelerated to 39% in Q3'26; NRR 122%; gross margin 71–78%; no customer >10% (Q08); global network in >330 cities (Q05).
- Against: FACT, the company says it competes with hyperscalers (Q09, Q10) and point vendors; GAAP operating loss every year; Q3'26 gross margin fell to 71.2% from 74.0% on $43.0M of third-party technology services (10-Q MD&A line 2435); SBC + payroll tax 22% of Q3'26 revenue, up 45%; executive equity hurdles are stock-price only (10-K/A, PSU table, tranches $156–$579). JUDGMENT: barriers are plausible (network scale, free-tier funnel) but not demonstrated: no pricing data, no win rates, no evidence that customers can't multi-source CDN/WAF/Zero Trust. **Fails Hohn's bar on current evidence (barriers and pricing power not proven; per-share FCF after SBC negative).** It might pass a later "quality" screen if it proves pricing power, but not the valuation screen.

**Ackman (Pershing Square).** Recollected bar: simple, predictable, FCF-generative, dominant, high barriers, limited capital needs, strong balance sheet, good governance/management, and a price that offers a high FCF yield on normalized earnings or a clear path to one.
- For: high recurring revenue (1–3 yr non-cancelable contracts, Q11), $5.13B liquidity vs $4.5B 0% converts (FACT), founders still run it.
- Against: not "simple and predictable" in the sense of a toll road (technology and AI capacity costs); real capital needs (capex 8.8–15.1% of revenue, FACT, plus $461.1M of new compute/co-location commitments in Oct 2026, 10-Q Note 16 line 1564); dual-class with founders at ~50.5% of votes (Q26), which removes the activist lever Ackman typically uses; FCF after SBC negative (FY25: company FCF ≈ OCF 603.1 − PPE 315.6 − capitalized software; SBC 451.5). **Fails Ackman's bar; valuation alone would be disqualifying.**

**Armitage (Egerton).** Recollected bar (thin public record): high-quality businesses with sustainable competitive advantage, excellent management, strong FCF and reinvestment runway, bought at reasonable valuations; long horizon; growth-at-reasonable-price.
- For: long reinvestment runway, founder management, accelerating growth.
- Against: FCF after SBC is negative; valuation. **JUDGMENT: closest of the three to finding the business interesting; still fails on price.**

## (b) My scenario assumptions (FY2027–FY2032; FY2026 = guidance midpoint $2,963.5M, Q21)

| | Bear | Base | Bull | Anchor |
|---|---|---|---|---|
| Revenue growth FY27→FY32 | 24, 19, 16, 14, 12, 10% | 30, 26, 23, 20, 18, 16% | 33, 30, 27, 24, 21, 18% | FACT: Q3'26 +39%, Q4 guide +37.6%, cRPO +37% (Q22), RPO +34%, NRR 122%. JUDGMENT: fade toward base rates; very few $3B-revenue companies compound >20% for six years (base-rate claim from memory of Mauboussin/Callahan "Base Rate Book", UNVERIFIED here) |
| FY2032 revenue | $7.1B (CAGR 15.7%) | $9.8B (22.1%) | $11.5B (25.4%) | DERIVED |
| FCF margin before SBC (FY32) | 21% | 27% | 33% | FACT today: 9M26 company FCF 222.5 + restructuring cash 123.0 = 345.5 → 16.3% of revenue (EX-99.1; 10-Q Note 15). JUDGMENT for steady state: capex ~10–12%, D&A ~9%, cash taxes rising as NOLs ($1.86B federal, FY25 10-K) are used |
| SBC economic cost, % revenue (FY32) | 15% | 11% | 7% | FACT today: expense 20.8% (FY25, 9M26); RSU grant value FY25 = 4,884k × $144.32 = $704.9M = 32.5% of FY25 revenue (FY25 10-K RSU table). JUDGMENT: mature security/infra peers 5–15% |
| FCF margin after SBC (FY32) | 6% | 16% | 26% | DERIVED |
| Exit FCF yield (on FY32, after SBC) | 5.0% (20x) | 3.75% (26.7x) | 2.75% (36x) | JUDGMENT: still-growing quality software in 2031 |

Treatment: SBC charged as a cash cost; share count held flat (no double count). Shares 370.7M = basic 358.24M (EX-99.1 balance sheet) + options 4.32M by treasury method at $31.56 avg strike + outstanding RSUs/PSUs 8.614M (10-Q Note 9). Small overlap: unvested RSUs (unrecognized expense $1,122.3M) are also inside the near-term SBC charge, ~$3/share. Converts: both mature before the 2031-11-06 horizon (2030-06-15 and 2031-08-15); 2030 Notes' excess over $247.67 offset by capped calls to $469.73; treated as $4.5B cash outflow. Net cash start = 5,128.7 − 4,500 = $628.7M; accumulates post-SBC FCF FY27–FY31 + 3% after-tax interest. Q4'26 cash flow ignored.

## (c) Rough expected 5-year annualized return at $268.75 (2026-11-06)

Script: `stage1_calc.py` in this directory.

| | FY32 post-SBC FCF | Exit equity value | Net cash end-2031 | Per share | 5-yr IRR |
|---|---|---|---|---|---|
| Bear | $427M | 427/0.05 = $8.5B | $0.85B | $25 | **−37.6%** |
| Base | $1,569M | 1569/0.0375 = $41.8B | $3.05B | $121 | **−14.7%** |
| Bull | $2,995M | 2995/0.0275 = $108.9B | $5.9B | $310 | **+2.9%** |

Arithmetic, base: (41,844 + 3,050) / 370.7 = $121.1; (121.1/268.75)^(1/5) − 1 = −14.7%.

Reverse: a 10%/yr return requires $432.8/share at exit ≈ $160B equity → FY32 post-SBC FCF of ~$4.8B at a 3% yield, i.e. ~42% post-SBC margin on bull revenue or ~31% margin on ~$15B revenue (≈31% revenue CAGR for six years). JUDGMENT: both are outside what the evidence supports today.

Probability weights (JUDGMENT): bear 25%, base 55%, bull 20% → probability-weighted per-share exit ≈ 0.25×25 + 0.55×121 + 0.20×310 = $135 → ≈ −12.9%/yr. **My view: at $268.75 the expected 5-year return is negative under any treatment that charges SBC; it turns positive only in a bull case that requires sustained >25% growth with best-in-class margins and a premium exit multiple.**

Sensitivity I consider most important (to test in Stage 3): the SBC treatment. If the exit is instead priced the way the market currently prices software (pre-SBC FCF at ~30x, letting shares dilute ~2%/yr), my base becomes roughly $210/share ≈ −4.8%/yr. The sign survives, the size does not.
