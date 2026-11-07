# NET-3: adversarial review of the Cloudflare pilot (record)

**Provenance.**
- On 2026-11-07 the owner asked: "let's have an indepdent agent review it. an agent that has been trained by hohn, ackman, armitage". This decides DR-6 for this review.
- The reviewer is a fresh Claude agent (the same model as the author session, Opus 5.5), run read-only, with the brief below. It was not trained by the three investors; it applied their public statements as it found them. It shares the author's model, so it is **not** independent in the sense of CLAUDE.md ("evidence sharing a common origin is not independent corroboration").
- **Blindness:** none. The V1 base result was already in the reviewer's context before it started (it says so in §1 of its report).
- **The report below is the reviewer's final message, unedited.** The author session spot-checked four of its claims (Grid B cell; Phase 0 §10 DR-5 text; the 2030 capped-call and principal-settlement statements in the FY25 10-K; RSU/PSU 8,614k in the Q3'26 10-Q) and confirmed each. No disposition of any finding is recorded here; the owner has not yet seen it.
- The reviewer's scratch files are copied unchanged into this folder: `stage1_independent_view.md`, `stage2_investor_methods.md`, `stage1_calc.py`, `stage3_recompute.py`, `bull_breakeven.py`, `exit_yield_check.py`, `last_checks.py`, `pdftxt.py`. The scripts contain the absolute `sys.path` they ran with. Two Pershing Square PDFs it downloaded are third-party content and are **not** committed.
- Status: `SHADOW_ONLY` research record. Nothing here is a recommendation.

## Reviewer brief (summary of its constraints and procedure)

- Inherit every rule in CLAUDE.md. Read-only on the repository; write only to a scratch directory; no branches, commits, pushes or GitHub actions; any action beyond scope is to be reported.
- Python as `python3 -I`; may run `test_valuation_v1.py`, `test_price_event.py` and `source_check.py`, then confirm `git status --short` is unchanged; own calculations import `project()` and never call `main()`.
- No SEC/EDGAR requests and no price downloads. Web only for the three investors' public statements of method and for checking a specific claim; cite every URL; never put an email address in a request. No subagents. Label facts, calculations, inferences and judgments; mark anything unverified UNVERIFIED.
- **Stage 1:** read CLAUDE.md and v001 (no valuation), and write an own view (quality bar per investor; bear/base/bull growth, post-SBC FCF margin and exit yield; rough 5-year return at $268.75) **before** opening V1_METHOD.md, the valuation code or outputs, or v002 §13; state whether any V1 result was already visible.
- **Stage 2:** research the three investors' methods independently of V1_METHOD §2, separating primary from secondary sources.
- **Stage 3:** attack the valuation on fidelity, mechanics, assumptions, robustness of the headline, at least 10 fact checks, omissions and process.
- **Report:** scope statement; Stage 1 view; the investors' methods; findings ranked CRITICAL/MAJOR/MINOR with type, evidence and recomputed effect; fact-check table; verdict by lens (labelled judgment); agreement and disagreement; what could not be verified.

## Reviewer's report (unedited)

# NET-3 adversarial review: Cloudflare (NET) pilot, V1 valuation and dossiers v001/v002

**Bottom line.** V1's main conclusion holds up: at $268.75 the base-case 5-year return is clearly negative, and it stays negative under every alternative I tried. The headline "all three scenarios negative" does not hold up at the bull end. I found no CRITICAL error. I found 5 MAJOR issues: bull-case fragility, how faithfully V1 renders the three investors, a conflict in who authorised the method, untreated taxes, and omissions. Several MINOR fact and process issues follow. Stage 1 was **not blind** (§1).

## 1. Scope statement

**Scope compliance.** I did not create, edit or delete any repository file, made no branches, commits, pushes or GitHub actions, made no SEC/EDGAR requests or price downloads, and spawned no subagents. Two incidental effects you should know about:
- `source_check.py` (permitted) rewrote four JSON outputs byte-identically: `extract_output.json`, `r1_event.json`, `valuation_v1_output.json`, `valuation_v1_posthoc.json`. Their modification times changed; `git diff` is empty.
- The WebFetch tool saved two downloaded PDFs (Pershing Square documents) into the harness folder `/Users/sam/.claude/projects/-Users-sam-investment-engine/4a448710-1a53-4134-9431-674396efbc25/tool-results/`. That folder is outside the repository and outside my scratch directory. This was the tool's own behaviour, not a write I made.

**What I read**
- CLAUDE.md, v001.md, v002.md (all of it, including §13), V1_METHOD.md, `valuation_v1.py`, `valuation_v1_posthoc.py`, the two output JSONs, `test_valuation_v1.py`, the README, and Phase 0 mapping §10.
- `quotes.json` Q15–Q54 and `r1_event.json`.
- Filings:
  - Q3'26 EX-99.1 (`0001477333-26-000060`), all of it.
  - Q3'26 10-Q (`-26-000061`): Notes 7, 9, 10, 11, 15, 16 and MD&A.
  - FY25 10-K (`-26-000016`): equity, tax, convertible, FCF and headcount sections.
  - FY25 10-K/A (`-26-000026`): compensation and ownership.
  - Q2'25 10-Q (`-25-000137`): convertible note.
  - Q3'24 and Q3'25 EX-99.1 guidance; Q4'24 and Q4'25 releases.

**What I ran** (all as `python3 -I`)
- `test_valuation_v1.py`: 6 tests OK.
- `test_price_event.py`: 6 tests OK.
- `source_check.py`: C1–C7, 272 checks, 0 failed.
- My own scripts in the scratch directory, which import `project()` and never call `main()`.

**`git status --short` after all runs:**
```
?? .claude/
```

**Blindness.** Stage 1 was **not blind**. Before opening any file, my context already held the V1 base result twice: the memory index line "base 5y IRR −20.7%" and your brief ("all three scenarios … negative … base about −20.7%"). The commit subjects were also visible. I did not open V1 or v002 §13 before writing Stage 1, but I knew the sign and rough size of the answer. Read my Stage 1 as a partly independent check, not a blind one.

## 2. Stage 1 view

File: `/private/tmp/claude-501/-Users-sam-investment-engine/4a448710-1a53-4134-9431-674396efbc25/scratchpad/net3/stage1_independent_view.md`

**Quality bar.** All three fail on the current evidence:
- Barriers and pricing power are not established.
- The company names hyperscalers as competitors (Q09, Q10).
- Free cash flow after SBC is negative.
- Founders hold about 50.5% of the votes (Q26).
- Armitage's lens is the closest to finding the business interesting.

**My assumptions** (FY2026 = guidance midpoint of $2,963.5M):

| | Bear | Base | Bull |
|---|---|---|---|
| Growth FY27→FY32 | 24% → 10% | 30% → 16% | 33% → 18% |
| FY32 revenue | $7.1B | $9.8B | $11.5B |
| FCF margin before SBC | 21% | 27% | 33% |
| SBC cost, % of revenue | 15% | 11% | 7% |
| FCF margin after SBC | 6% | 16% | 26% |
| Exit yield | 5.0% | 3.75% | 2.75% |
| 5-year IRR (my simple model) | −37.6% | −14.7% | +2.9% |
| Same assumptions in V1's mechanics | −41.4% | −16.5% | +0.3% |

A 10% a year return needs about $433 a share at exit. That means roughly $4.8B of post-SBC FCF in FY32 at a 3% yield.

## 3. The three investors' methods

Full notes and URLs: `/private/tmp/claude-501/-Users-sam-investment-engine/4a448710-1a53-4134-9431-674396efbc25/scratchpad/net3/stage2_investor_methods.md`

**Hohn (TCI)**
- PRIMARY, a third-party transcript of the 2025 Norges Bank conference panel (https://aletteraday.substack.com/p/letter-280-chris-hohn-and-christian):
  - Barriers to entry are critical: "growth per se … is not a guarantee of making money".
  - On disruption-prone sectors: "we try to avoid those sectors … And one of those sectors is technology."
  - On price: "Entry price matters." Aena was bought at "a 15% free cash flow yield"; Safran "at 8x earnings", for "more than a 20% IRR".
  - Management matters "less so"; average holding period is 8 years.
- PRIMARY, quoted in the press: TCI's January 2023 letter to Alphabet said "Alphabet should limit stock-based compensation given the depressed share price" and pushed for about a 20% headcount cut (https://fortune.com/2023/01/23/christopher-hohn-rishi-sunak-old-boss-tci-fund-management-letter-to-alphabet-sundar-pichai).
- No published model or hurdle rate. Evidence is thin beyond these.

**Ackman (Pershing Square)**
- PRIMARY, Pershing's 2018 presentation reproduced by Hedge Fund Alpha (https://hedgefundalpha.com/investor-letters/pershing-square-2018-annual-presentation-creating-value-through-activism/):
  - "high-quality, simple, predictable, free-cash-flow-generative businesses with formidable barriers to entry"; "conservatively financed".
  - Valuation stated as a multiple of forward FCF per share, for example "~22x our estimate of 2019 free cash flow per share".
- SECONDARY summary of his 2012 Big Think lecture (https://marketfolly.com/2012/12/bill-ackman-on-everything-you-need-to.html): reasonable price, durability, little debt, barriers to entry, insulation from outside forces, low reinvestment needs, **and avoid companies dominated by controlling shareholders**.
- PRIMARY, via Fortune: his Uber post, "massive discount to its intrinsic value" (https://www.fortune.com/2025/02/07/uber-stock-jumps-bill-ackman-reveals-stake).
- I found no Ackman statement on how he treats SBC.

**Armitage (Egerton)**
- SECONDARY only on method. The NBIM 2026 episode blurb says "pricing power matters more than almost anything" (https://www.nbim.no/en/news-and-insights/podcast/2026/john-armitage-how-he-invests-building-egerton-and-what-worries-him-about-ai/). The Podwise summary mentions moats, capital allocation and being valuation-conscious.
- PRIMARY, Schroders 2024 interview: "The hyperscalers are the key beneficiary" of AI (https://www.schroders.com/nl-nl/nl/professionele/inzichten/video-the-art-of-investing-with-john-armitage/).
- **No valuation method found.** I have not filled that gap.

## 4. Findings (most severe first)

**No CRITICAL finding.** Nothing I tested makes the base case's 5-year return positive.

**1. MAJOR — ASSUMPTION/METHOD: "all three negative" is fragile at the bull end, and the scenario set leaves out the thesis the price appears to embed.**
- Each of these single changes alone makes V1's bull non-negative (`bull_breakeven.py`; frozen JSON):
  - owner margin ≥ 24.4% (frozen 20%);
  - SBC cost s_T ≤ 7.6% (frozen 12%);
  - exit yield ≤ 2.43% (frozen 3%);
  - not charging SBC at all: +5.9%.
- The bull's FY27 growth (35%) is below the current run-rate: Q3'26 was +39%, the Q4 guide +37.6%, cRPO +37% (Q22).
- A "market thesis" variant gives +8.1% a year (V_N $400): growth 39% → 20%, pre-SBC margin 34%, SBC 8%, exit yield 2.5%.
- The base case is robust. It needs a 39.4% owner margin or a 1.15% exit yield to reach 0%.
- Illustrative weightings (my judgment) give an expected-value IRR of −16.3% and −10.3%, using V1 bear/base/bull plus a market-thesis case at 5% and 15%. **The conclusion "negative expected return" survives; "every plausible scenario is negative" does not.**

**2. MAJOR — METHOD (fidelity): V1 is a generic per-share owner-FCF IRR model, not "what they use".**
- V1_METHOD §2 rests on secondary summaries only.
- It omits Hohn's stated avoidance of technology and his emphasis on entry price (15% FCF yield, 8x earnings).
- It omits Ackman's controlling-shareholder and low-reinvestment screens, and his forward FCF-per-share multiple framing.
- The real departure is that all three would stop at the quality gate, which V1 itself concedes for Hohn. This does not change the answer; it makes "would not own" stronger. The "what they use" label overstates what V1 is.

**3. MAJOR — PROCESS: an authority conflict that has not been surfaced.**
- Phase 0 mapping §10 (line 149): "DR-5, the valuation method. It is methodology … so it is not delegable."
- V1_METHOD "Authority" reads your message "ill trust you to figure what they use and apply it to this case" as explicit approval.
- §10 was never updated (git shows no change after `4f92ca0`).
- V1 also cites D3 and D4 as "approved principles"; both belong to the inactive v2.5 methodology that V1 disclaims.
- CLAUDE.md requires a conflict like this to be reported, not resolved by interpretation. **You should confirm or reject that reading.**

**4. MAJOR — METHOD: taxes are not modelled.**
- V1 says p_t is "after cash taxes", but its 11.17% anchor carries roughly no cash tax.
- The $1.86B federal NOL (FY25 10-K) is finite, yet the terminal value capitalises FY2032 forever.
- Taking 2–4 points of revenue off for taxes:
  - base −23.5% / −25.0% / −26.7% (frozen −20.7%);
  - bull −5.7% / −6.8% / −7.9% (frozen −3.8%).
- This reinforces the conclusion, but the base number moves by 3–6 points.

**5. MAJOR — OMISSION: what a Hohn, Ackman or Armitage analyst would demand that the dossier does not address.**
- **Pricing power, share and win-rate evidence; unit economics** (CAC payback, cohorts, revenue by product). None in the dossier.
- **SBC up 45% year on year in Q3'26 despite a 20% workforce cut.**
  - Sales and marketing SBC rose by $27.2M on a 2% headcount increase (10-Q MD&A, line 2457).
  - This is exactly the issue Hohn pressed on Alphabet.
- **Growth quality.**
  - Third-party technology services costs were +$104.0M in 9M26, with gross margin down to 71.2%.
  - New compute and co-location commitments of $461.1M were signed in October 2026 (10-Q Note 16, line 1564). These are not in the dossier.
  - Channel revenue share rose to 32% of revenue (S&M revenue share +$18.1M).
- **Capital allocation.**
  - $4.5B of 0% convertibles outstanding, and $542.9M spent on capped calls.
  - $2.5B raised in August 2026 despite ample liquidity.
  - VoidZero partly paid in stock ($98.7M). V1 assumes zero acquisitions, which ignores stock-funded dilution.
- **Governance and incentives.**
  - 10-vote Class B shares; insiders hold 51.4% of votes (10-K/A table, line 1562).
  - Co-founder PSUs pay purely on stock-price hurdles ($156 to $579), with no per-share FCF or ROIC metric.
  - The dual-class structure removes Ackman's activist lever.
- **The simplest lens is missing.** The FY26 company-defined FCF yield is about 0.34% before SBC, and owner FCF is negative. V1 never states this.

**6. MINOR — METHOD/PROCESS: the SBC equivalence claim, and the robustness test the dossier used.**
- V1 claims charging SBC as a cost is "equivalent to buying back, at fair value". That holds only if grants convert to shares at intrinsic value, and V1's own result says the market price is far above it.
- Treating future grants instead as dilution at the market price (this is the AC-7 question) gives:
  - base −18.7% (flat price) or −19.9% (price declining to V_N);
  - bull −3.5% or −3.6%;
  - bear −37.8% or −43.4%.
- So V1 is conservative by about 1–2 points in base and bull; in the bear it is about 26 points more severe than the flat-price dilution treatment.
- v002 §13.6 says "The result does not depend on charging stock comp". That is true for the base case only; the bull flips to +5.9%.
- The post-hoc "not charged" variant is a straw man. The valid alternative (dilution) supports V1 better.

**7. MINOR — ASSUMPTION: end-points with no peer data, and an inconsistent bear.**
- Base s_T of 15% is not checked against any peer data. With s_T at 10%, the base gives −15.1%.
- Base p_T of 27% implies a non-GAAP operating margin of about 30%, up from the 15.6% FY26 guide, while gross margin is falling.
- The bear keeps 18% SBC at 8% growth. That is internally inconsistent, since a collapsed price would force grant cuts or extreme dilution. A consistent bear (s_T 10%, p_T 20%) gives −33.5% against the frozen −47.4%.
- The exit yields are consistent with an 8–11% required return given each scenario's own FY2032 growth (`exit_yield_check.py`). That is fine.

**8. MINOR — FACT: v002 §13.5 says of Grid B "Every other cell is negative".** The cell g=35%, m=21% is +0.03% (`valuation_v1_output.json`, value 0.0003).

**9. MINOR — FACT/PROCESS: items labelled "assumed" are stated in the local filings.**
- V1 §3 says the 2030 capped-call coverage is "assumed (coverage not stated in the passages read)". The FY25 10-K says "approximately 8.1 million shares" (text line 4105; also the Q2'25 10-Q, line 1371).
- V1 calls 2030 cash-principal settlement "assumed". The FY25 10-K states the "current intent to settle the principal amount of 2030 Notes in cash" (line 4093).
- v001/v002 §10 list the settlement method as an evidence gap.
- No number changes; the assumptions happen to be right.

**10. MINOR — FACT/PROCESS: a disagreement in the same filing is not preserved.** The Q3'26 10-Q shows RSUs and PSUs of 8,614k (reserved-shares table, line 1617) and 8,987k (antidilutive table, line 1720, Q47). V1 uses 8,987k without noting the other figure. The effect is 0.37M shares, immaterial, but CLAUDE.md requires disagreements to be preserved.

**11. MINOR — CODE.** In the repayment years (2030, 2031), interest accrues on the full opening cash. That overstates cash by about $55M, roughly $0.15 a share. Immaterial.

**12. MINOR — PROCESS: stale documentation.**
- The README's order-of-work table stops at NET-1.
- The v002 header cites "Q01–Q43", while §13 uses Q46–Q54.
- v002 §11 says "C1–C6", while the header says C1–C7.
- "Convertible dilution 0 (below the caps)": every V_N is in fact below the conversion prices, not just the caps.
- "Capex intensity … matter far less" is not shown by any output; capex is never varied on its own.

**13. MINOR — PROCESS: the freeze is genuine but not blind.**
- V1_METHOD.md and `valuation_v1.py` are unchanged from `58d7722` to HEAD, and results came 3m45s later.
- But P0, the roughly $100B market cap, roughly $3B revenue and the 25% grant rate were all known before the freeze, so the sign was foreseeable.
- "Frozen before any value" is accurate; it is not blindness. My Stage 1 has the same limitation.

**14. MINOR — ASSUMPTION: the revenue base is slightly conservative.**
- Q4 guidance was beaten by 1.9% (Q4'24) and 4.3% (Q4'25).
- FY27 growth of 34% instead of 30% gives −20.2%. A 3% beat on FY26 gives −20.6%.

**Mechanics verified correct.**
- SBC and shares are not double counted: existing awards sit in S0, and their unrecognized expense is not charged again.
- Interest is removed from p and modelled separately.
- Convertible principal is subtracted once; capped calls are handled correctly.
- Leases are inside OCF.
- The Q4-only FY2026 stub, the N+1 terminal and the 5.15-year τ are right. Measured over 5.0 years instead, the base is −21.2%.

## 5. Fact checks

| # | Claim | Source checked | Result |
|---|---|---|---|
| 1 | FY25 revenue 2,167.9 | FY25 10-K text: 2,167,937 | PASS |
| 2 | FY19 revenue 287.0 | FY19 10-K: 287,022 | PASS |
| 3 | 9M26 revenue 2,118.3; Q3 782.5, +39% | Q3'26 EX-99.1 | PASS |
| 4 | FY26 guidance 2,963.0–2,964.0 | EX-99.1 | PASS |
| 5 | FY25 OCF 603.1; PP&E purchases 315.6 | FY25 10-K FCF table | PASS |
| 6 | FY25 SBC 451.5; SBC/revenue 20.82% | 10-K: 451,454 | PASS |
| 7 | 9M26 SBC 441.7 | EX-99.1 cash flow | PASS |
| 8 | 9M26 company FCF 222.5; Q3 82.1 (10%) | EX-99.1 | PASS |
| 9 | Cash + securities 5,128.7 (1,969.5 + 3,159.2) | EX-99.1 balance sheet | PASS |
| 10 | Convertible notes, net, 4,441.9 | EX-99.1 | PASS |
| 11 | 2030 Notes: $2.0B, K 247.67, cap 469.73 | 10-Q lines 1407–1429 | PASS |
| 12 | 2031 Notes: $2.5B, K 496.94, cap 854.12, about 5.0M shares | 10-Q lines 1362–1397 | PASS |
| 13 | Conversion shares 8,075,200 / 5,030,750 | 2,000 × 4.0376; 2,500 × 2.0123 | PASS |
| 14 | 2030 capped-call coverage and principal settlement "assumed / not stated" | FY25 10-K lines 4105, 4093 | FAIL (stated in the filing; values agree) |
| 15 | Class A 324,942k; Class B 33,298k | EX-99.1 | PASS |
| 16 | Non-GAAP diluted 376.5M; basic 357.1M | Q30, Q44 | PASS |
| 17 | 9M26 gross margin 71.39% | 1,512.348 / 2,118.329 | PASS |
| 18 | SBC + payroll tax Q3 174.1 vs 119.7 (+45.45%) | EX-99.1 | PASS |
| 19 | Restructuring up to $165M; 9M charges 161.7; cash paid 123.0 | 10-Q Note 15 | PASS |
| 20 | Retention 122%; large customers 5,006 (+24.87%) | 10-Q lines 2209–2213 | PASS |
| 21 | RPO 2,876.8 (65%), +34.24% on 2,143.1 | 10-Q line 1046; Q3'25 10-Q | PASS |
| 22 | Net grant value / revenue 24.96%, 30.94%, 25.73% | FY25 10-K RSU table (Q46) | PASS |
| 23 | 9M26 cash interest 109.0 | 125.461 − 16.509 | PASS |
| 24 | Pre-SBC operating FCF margin 6.0% (9M25), 5.4% / 11.2% (9M26) | Recomputed: 6.01%, 5.36%, 11.17% | PASS |
| 25 | S0 = 371.119M; market cap about $100B | Recomputed: 371.1187M; $99.7B | PASS |
| 26 | RSUs/PSUs 8,987k | 10-Q line 1720 vs 8,614k at line 1617 | PASS with an unflagged disagreement |
| 27 | Co-founders about 50.5% of votes; insiders 99.0% of Class B, 51.4% of votes | 10-K line 1805; 10-K/A line 1562 | PASS |
| 28 | Grid B "every other cell negative" | Output JSON: g=0.35, m=0.21 is +0.0003 | FAIL |
| 29 | Frozen solves (39.4% margin, 48.5% growth, exit yields 1.15% / 2.43%, +0.3%) | Output and post-hoc JSONs | PASS |
| 30 | V1 frozen before the results | `git diff 58d7722 HEAD` on the method and code is empty | PASS |

## 6. Verdict by lens (my judgment, not a recommendation)

The "interest" prices below are V_N discounted at a 10–15% hurdle over 5.15 years: V1 base $81.5 → $40–50; V1 bull $220 → $107–135; my base → about $65; my bull → about $167.

- **Hohn: would not own at $268.75, and very likely would not engage at any price.** Technology is a sector he says TCI avoids, and barriers and pricing power are unproven. If he looked at all, my guess is interest only below about $40–50, near a 5% normalized owner-FCF yield.
- **Ackman: would not own.** The business is not simple, not capital-light and not FCF-positive after SBC, and it is controlled by its founders, which blocks activism. My guess is interest only around $50–80, about 20–25x forward FCF per share after SBC.
- **Armitage: would not own.** He is the most likely to value the network and AI optionality, but he is valuation-conscious and there is no pricing-power evidence. My guess is interest around $110–165, and only with evidence of pricing power. His evidence base is the thinnest of the three.

## 7. Where I agree and where I disagree

**Agree**
- O-4 refusal for P2.
- Charging future-grant cost at grant value; the 25% FY26 run-rate is corroborated by my estimate of about 26.6% from the 9M26 unrecognized-expense roll-forward.
- Mechanics, tests and freeze discipline.
- Exit yields consistent with an 8–11% required return.
- The base sign is robust.
- Labelling is careful. My Stage 1 base (−16.5% in V1 mechanics) is close.

**Disagree**
- "All three negative" is partly a product of how the scenarios were built. The bull is not the market's bull, and it flips on single-parameter changes.
- V1 is not a faithful rendering of these investors; their quality screens come first and would end the analysis.
- Taxes are missing; including them moves the base to about −23% to −27%.
- The no-SBC-charge comparison is the wrong robustness test.
- The DR-5 authority conflict must go to you, not be resolved by interpretation.
- The omissions in Finding 5 matter more to these investors than any refinement of the IRR.

## 8. What I could not verify

- Ackman's treatment of SBC.
- Any Armitage valuation method; I found secondary sources only.
- The full transcripts of the Hohn and Armitage NBIM podcasts (paywalled or unavailable); the Pershing PDFs could not be parsed.
- Mature-peer SBC and FCF margins: the figures I cite from memory (Palo Alto, Fortinet, Akamai, ServiceNow) are UNVERIFIED.
- Base rates for sustained growth from $3B of revenue.
- Whether the co-founder PSU tranches at $263 and $343 vested in 2026.
- What the "third-party technology services" are.
- Whether the $461.1M of October 2026 commitments are finance leases.
- Whether any V1 value was computed locally before the freeze commit; git cannot show this.

Scratch files (all in `/private/tmp/claude-501/-Users-sam-investment-engine/4a448710-1a53-4134-9431-674396efbc25/scratchpad/net3/`):
- `stage1_independent_view.md`
- `stage2_investor_methods.md`
- `stage1_calc.py`
- `stage3_recompute.py`
- `bull_breakeven.py`
- `exit_yield_check.py`
- `last_checks.py`
