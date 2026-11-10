# NET-4: point-in-time retrospectives for Cloudflare (NET) at T1 and T2

| | |
|---|---|
| Status | `SHADOW_ONLY` research record. **Illustrative only: not a blind test and not evidence of investment edge** (R0, "What this is"). Authority: delegated decision DR-7 (b) (`docs/COMPOUNDER_RESEARCH_PROGRAM_PHASE0_MAPPING.md` §10). No performance claim is made. |
| Rules | Frozen before any filing was read: `diagnostics/net_pilot/R0_PREREGISTRATION.md` (`1337ebf`) and `R1_EVENT_AND_CUTOFFS.md` (`88c88a8`). Neither file is changed. |
| Cutoffs | **T1 = 2025-11-10T21:00:00Z** (preregistered rule M-1; peak P 2025-11-10, decline 33.40% to 2026-02-23). **T2 = 2026-10-09T20:00:00Z** (POST HOC M-2; decline 32.26% to 2026-11-05). |
| Semantics | Parts A and B are `RESEARCH_AS_OF(T)` (`docs/data_model.md` §2.1): an SEC document is admissible only if its EDGAR `acceptanceDateTime` is at or before T, and the only admissible price is the close of the session ending at T. `OPERATIONAL_REPLAY_AS_OF(T)` is reported separately (A.4, B.4), from repository records only. |
| Mechanical check | Source check **C8** fails if any quotation id or accession number inside a reconstruction block resolves to a document accepted after that block's T. `retro.py` stops if any reconstruction value comes from such a document. |
| Author | Claude (model `claude-opus-5-5`). Every INFERENCE is model inference, not human judgment. Created 2026-11-10 UTC. |
| Reproduction | `python3 -I diagnostics/net_pilot/retro.py` → `retro_output.json` (byte-identical reruns, check C4). |

**Exposure (read this first).** The author wrote this after reading every filing through 2026-11-05 and the full price series through 2026-11-06, after building V1 and v003, and after seeing NET-3. The evidence boundary is mechanical; **the author's choices are not blind**. In particular, which pre-cutoff facts to quote was decided by someone who knew which facts mattered later. That is a selection bias the check cannot remove.

**Labels** as in the dossier: SOURCE, DERIVED, INFERENCE, UNKNOWN, SEARCH OUTCOME. USD millions unless stated.

---

## Part A. T1 reconstruction (preregistered)

<!-- RESEARCH_AS_OF T1 BEGIN -->

### A.1 Evidence boundary

- **Admissible and collected:** 20 documents accepted at or before T1. They are the 10-Ks for FY2019 to FY2024; the 10-Qs from Q1 2024 to Q3 2025; and the earnings-release 8-Ks from Q4 2023 to Q3 2025. The latest are the FY2024 10-K (`0001477333-25-000043`) and the Q3 2025 10-Q (`0001477333-25-000141`, accepted 2025-10-30T20:24:26Z).
- **Admissible but not collected** (SEARCH OUTCOME, collection rule S-1): everything else on EDGAR before T1, including proxy statements, other 8-Ks and 10-Qs before 2024. So executive incentive design is **UNKNOWN** in this reconstruction.
- **Price:** the 2025-11-10 close of 240.53 (session P, which ends at T1).
- XBRL values are each taken from the admissible filing that reported them: the annual figures from each year's own 10-K, and the nine-month figures from the Q3 2025 10-Q.

### A.2 What was public at T1

| Label | Statement | Locator |
|---|---|---|
| SOURCE + DERIVED | Class A 315,165 thousand and Class B 35,037 thousand shares at 2025-09-30, so 350,202 thousand in total. At 240.53, the market value of those shares was about **$84.2B**. It excludes potential dilution: non-GAAP diluted weighted shares were 375.1M in Q3 2025 | Q88, Q89, Q91 |
| DERIVED | Trailing-12-month revenue was 2,013.4 (FY2024, plus 9M2025, less 9M2024). Market value was **41.8x** that, and 39.3x the FY2025 guidance midpoint of 2,142.5 | `0001477333-25-000043`; `0001477333-25-000141`; Q87 |
| DERIVED | Trailing company-defined free cash flow was 208.9, or **0.25% of market value**. Trailing SBC was 422.3, or 20.98% of revenue, so FCF less SBC was **−213.4** | Q95, Q85; `0001477333-25-000141` |
| SOURCE | Gross margin "decreased to 74% from 78%" in Q3 2025, and from 78% to 75% for the nine months. The first cost-of-revenue driver named is "$16.7 million of third-party technology services costs" | Q78, Q77 |
| DERIVED | 9M2025 revenue grew 28.42%. Gross margin was 74.86%, against 77.68% in 9M2024 | `0001477333-25-000141` |
| DERIVED (D-SPLIT; definitions Q73–Q75) | Over Q4 2023 to Q3 2025, the existing-customer contribution rose from 10.00 points (Q3 2024) to 19.00 (Q3 2025). The new-customer residual fell from 18.15 to **11.68**, its lowest in the eight quarters. Q3 2025 growth was 30.68% | Q62–Q69; Q73–Q75; DBNR text metrics from `0001477333-24-000013` to `0001477333-25-000141` |
| SOURCE + DERIVED | Large customers numbered 4,009 against 3,265 a year earlier (+22.79%), slower than revenue | Q76 |
| SOURCE + DERIVED | RPO was $2,143.1M at 2025-09-30, up 42.55% on $1,503.4M, with 64% due within 12 months | `0001477333-25-000141`; `0001477333-24-000085` |
| SOURCE | Cash, cash equivalents and available-for-sale securities were $4,043.5M. Convertible debt was carried at $3,263.0M (XBRL) | Q86; `0001477333-25-000141` |
| SOURCE | 2030 Notes of $2,000.0M, 0%, issued June 2025, with an initial conversion price of about $247.67. Capped calls with a cap of about $469.73 cover about 8.1 million shares, and the company intends to settle principal in cash. At T1 the price (240.53) was just below the conversion price | Q79, Q80, Q81, Q82 |
| SOURCE (Cloudflare) | The free tier generates scale that lowers co-location and bandwidth costs. The company is "increasingly competing with public cloud vendors" for compute and storage | Q92, Q93 |
| SOURCE | Contracts typically run one to three years and are mostly non-cancelable | Q83 |
| SOURCE | Class B carries 10 votes per share, and the co-founders held about 52.8% of the voting power at 2024-12-31 | Q96, Q94 |

### A.3 The brief's questions (R0 §5)

1. **Would our quality screen have identified Cloudflare?** `NOT_EVALUABLE`. No approved screen exists, because P1 is S1 gated.
2. **Would our valuation framework have flagged a review zone?** `NOT_EVALUABLE`, because P5 is S5 gated. The case method V1 is not re-run at T1; C.4 explains why.
3. **What evidence supported or undermined the opportunity?** This uses the A.2 evidence only.
   - **Supporting:**
     - revenue growth re-accelerating, to 30.68% in Q3 2025;
     - DBNR rising from 111% to 119%;
     - RPO up 42.55%;
     - large customers up 22.79%;
     - positive operating cash flow;
     - liquidity above the convertible carrying value.
   - **Undermining:**
     - a price of 41.8x trailing revenue, with free cash flow at 0.25% of market value;
     - SBC about twice company free cash flow;
     - GAAP operating losses;
     - gross margin already down 2.8 points, with third-party technology services named as the first driver;
     - a new-customer residual at its eight-quarter low;
     - founder control;
     - the 2030 Notes, convertible just above the T1 price.
   - INFERENCE: the margin decline had already started by T1.
4. **What would the system have done?** From `OPERATIONAL_REPLAY_AS_OF(T1)`: nothing. GitHub's server record gives the repository's creation time as 2026-09-17T22:48:04Z, after T1, so the system held no record at T1. **No hypothetical run is presented as one that happened.**
5. **What changes would improve future discovery?** Labelled proposals, informed by hindsight, are in Part C.

<!-- RESEARCH_AS_OF T1 END -->

---

## Part B. T2 reconstruction (POST HOC: the cutoff was chosen after prices were seen)

<!-- RESEARCH_AS_OF T2 BEGIN -->

### B.1 Evidence boundary

- **Admissible and collected:** 28 documents accepted at or before T2. The latest are the FY2025 10-K (`0001477333-26-000016`), the FY2025 10-K/A (`0001477333-26-000026`), the restructuring 8-K/A (`0001477333-26-000035`), and the Q2 2026 10-Q (`0001477333-26-000054`, accepted 2026-08-06T20:24:31Z).
- **Not admissible:** the Q3 2026 release and 10-Q, both accepted 2026-11-05. The 2031 Notes appear in neither admissible 10-Q, so they are **not visible** at T2 in this packet.
- **Price:** the 2026-10-09 close of 360.93 (the session ending at T2).

### B.2 What was public at T2

| Label | Statement | Locator |
|---|---|---|
| SOURCE + DERIVED | Class A 322,176 thousand and Class B 33,755 thousand shares at 2026-06-30, so 355,931 thousand in total. At 360.93 the market value was about **$128.5B** | Q101, Q102 |
| DERIVED | Trailing revenue was 2,512.4. Market value was **51.1x** that, and 44.8x the FY2026 guidance midpoint of 2,867.0 at the time | `0001477333-26-000016`; `0001477333-26-000054`; Q100 |
| DERIVED | Trailing company free cash flow was 314.9, or **0.25% of market value**. Trailing SBC was 507.7 (20.21% of revenue), so FCF less SBC was **−192.8** | Q105, Q98; `0001477333-26-000054` |
| SOURCE + DERIVED | Gross margin "decreased to 72% from 75%". 6M2026 gross margin was 71.50%, against 75.36%. The first-named driver was $30.1M of third-party technology services | Q104, Q103; `0001477333-26-000054` |
| DERIVED (D-SPLIT; definitions Q55–Q57) | Q2 2026 growth was 35.87%: 20.00 points from existing customers and 15.87 from new ones | Q72; Q55–Q57; `0001477333-26-000054` |
| SOURCE + DERIVED | Large customers were up 26.56%, from 3,712 to 4,698. RPO was $2,732.0M, up 38.21%, with 64% due within 12 months | `0001477333-26-000054`; `0001477333-25-000137` |
| SOURCE | Liquidity was $4,162.8M, and convertible debt was carried at $3,270.3M | Q99; `0001477333-26-000054` |
| SOURCE | On 2026-05-07 the company announced a plan to cut about 20% of its workforce | Q01 |
| SOURCE | The co-founders' 2025 PSUs vest only on stock-price goals of $156 to $579, and there is no annual cash bonus program | Q59, Q60, Q61 |

### B.3 The brief's questions

1–2. `NOT_EVALUABLE`, on the same terms as A.3.

3. **Evidence:** much the same as at T1, but stronger on growth and weaker on margins.
   - Growth re-accelerated to 35.87%.
   - Gross margin fell further, to 71.50% for the half-year.
   - The free-cash-flow yield was again 0.25% of market value, at a higher multiple (51.1x against 41.8x trailing revenue).

4. **`OPERATIONAL_REPLAY_AS_OF(T2)`:** the repository existed. No committed record names Cloudflare or CIK 1477333 before the Phase 0 mapping commit `037a69e` (commit date 2026-11-07 UTC). This is a SEARCH OUTCOME: `git log --all -S1477333` and a text search for "cloudflare", which exclude git-ignored `data/`. The system did nothing about NET at T2.

<!-- RESEARCH_AS_OF T2 END -->

---

## Part C. After the cutoffs: comparison only (uses post-T information; not a reconstruction)

### C.1 What happened next (`retro_output.json` `after_cutoff`; price provider Yahoo, D14)

| | After T1 | After T2 |
|---|---|---|
| Close at T | 240.53 | 360.93 |
| Low and date | 160.19 on 2026-02-23 (−33.40%) | 244.51 on 2026-11-05 (−32.26%) |
| Company reports (8-K, 10-Q, 10-K) during the fall | Two 8-Ks, both after the 2026-02-10 close: the Q4 2025 release (`0001477333-26-000008`) and `0001477333-26-000009`, which was not collected | None. The Q3 2026 release was accepted at 2026-11-05T21:18:21Z, after that day's close |
| Share of the fall already realised before the first company report | **75.37%** (the 2026-02-10 close was 179.98) | **All of it.** No company report came out until after the low's close |
| Other filings in the window (not read) | 41 Form 4, 17 Form 144, 5 Schedule 13G/A | 2 Form 4, 1 Form 144 |
| Close on 2026-11-06 (L) | 268.75, **+11.73%** on the T1 close | 268.75, **−25.54%** on the T2 close |

- **DERIVED:** the company's own reports cannot explain most of either fall. Most of the T1 fall, and all of the T2 fall, happened before the company published anything new.
- **UNKNOWN:** the causes are outside the admissible sources, since R0 excludes news. The author holds background knowledge of events in these windows that is not evidence and is not used.

### C.2 Hindsight test of v003's drivers: which were visible at T1?

| v003 §14.4 driver | Visible in the T1 filings? | What followed (post-T) |
|---|---|---|
| Existing customers spending more | Yes: DBNR rose from 111% to 119% (A.2) | DBNR reached 122% in Q3 2026 |
| New-customer contribution | Yes, and falling: 11.68 points, the eight-quarter low | It recovered to 17.23 by Q3 2026 |
| Gross margin | Yes: down 2.8 points for the nine months, with third-party technology services named | It fell further, to 71.39% (9M2026) |
| Stock pay | Yes: 20.98% of revenue, about twice free cash flow | About 21% through 9M2026 |
| Price against cash | Yes: free cash flow at 0.25% of market value | 0.25% again at T2, at a 51.1x revenue multiple |
| Executive incentives | **No.** The proxy was not collected; the stock-price PSUs appear in the 10-K/A of 2026-04-29 | — |
| 2026 restructuring; 2031 Notes | No: events after T1 | Announced 2026-05-07; issued August 2026 |

**INFERENCE (the main lesson).**
- The concerns that v003 §14 raises about price, stock pay and margins were all visible in the T1 filings. The questions v003 asks could have been asked at T1 from the filings alone.
- That does not mean they predicted the fall. The same concerns about price, stock pay and margins were present at T2, when the price was 50% higher. Between the two cutoffs the price went 240.53 → 160.19 → 360.93, and it was 268.75 at L.
- **These concerns did not time the price in either direction.** They describe what the price requires, not when it will move.
- This is one company, chosen with hindsight, so no edge is claimed (R0).

### C.3 Proposals (R0 §5 question 5)

These are labelled proposals only. None is adopted, and each would need its own authorization (CLAUDE.md, "Change control").

1. **Price against cash.** Report free cash flow after SBC per share, and the free-cash-flow yield, next to any valuation. This was the simplest lens, and both V1 and NET-3 noted its absence.
2. **Margin-driver flag.** Flag a gross-margin decline whose first-named cost driver the filing does not explain. Here it was visible at T1 and persisted.
3. **D-SPLIT as a standard decomposition** for issuers that disclose DBNR, with its approximation stated.
4. **Collect proxy statements.** Incentive design is not in 10-Ks until the 10-K/A.
5. **Do not read valuation concerns as timing signals.** C.2 shows the same concerns at prices 50% apart. Any review zone (P5) should be judged as a long-horizon underwriting statement, not a trigger.

### C.4 Limits

- **Why V1 is not re-run at T1 or T2.** Its frozen inputs include later facts: FY2026 guidance, 9M2026 margins and the 2031 Notes. A run at either cutoff would need new input choices made with hindsight, which R0 does not provide for.
- **Not blind.** The cutoffs, the quotation choices and every inference were made with knowledge of the outcome.
- **The T2 cutoff is post hoc.**
- **One company and two windows.** No base rate exists.
- **Partial packet.** It holds only the collected subset of admissible filings.
- **Price data.** Prices are the provider's closes, not exchange-official ones (D14).
