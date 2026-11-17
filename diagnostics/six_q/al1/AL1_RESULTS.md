# AL-1 results: stress test of the alert defaults

**Plan:** `AL1_PLAN.md`, owner-approved as recommended and frozen at 544f6ee.

**Code and tests:** committed at 0b7ca7f, before any test was run. After that commit, three mechanical fixes were made, none of which changes a rule or a test:
- an empty or unverified price file now counts as "no history", as `bt1.chart` does;
- the catalog key is read correctly: the first run read `companies` instead of `latest_by_company`, which silently emptied the public parts of T2, T4 and T5;
- the privacy stop now reports where a match sits without printing the ticker. On the buggy run it did stop the output from being written.

**Output:** `al1_output.json`, with public figures only. The watchlist appears only as counts and buckets.

**Data and status:** stored data only, no requests. `SHADOW_ONLY`.

**Coverage:** 534 usable price histories, 4,558 name-years, 2018-01 to 2026-11. Volumes are scaled to a 14-name list.

## T1. Volume (14 names)

| Rule | Alerts per name a year | Median month | 90th-pct month | Worst month | Worst week |
|---|---|---|---|---|---|
| R20 (20% below 52-week high) | 0.82 | 0.69 | 2.0 | 7.1 | 4.7 (Mar 2020) |
| **R30** (30% below) | **0.44** | **0.29** | **1.1** | **9.6** | **5.4 (Mar 2020)** |
| R40 (40% below) | 0.25 | 0.11 | 0.5 | 8.2 | 3.8 (Mar 2020) |
| W15 (−15% in 5 days) | 0.71 | 0.49 | 1.5 | 8.7 | 6.5 (Mar 2020) |
| D10 (−10% in a day) | 0.56 | 0.45 | 0.9 | 12.1 | 8.2 (Mar 2020) |

- **The watchlist's own names:** 8 of 14 have histories. Their rates are close to the pool's: R30 0.47 per name a year, or about 0.55 a month for 14 names.
- **Crashes bunch:** March 2020 dominates every rule's worst week. April 2025 (2025-W14) is next for R40 and D10.

## T2. Coverage of the named drops

| Named drop | R20 | R30 | R40 | W15 | D10 |
|---|---|---|---|---|---|
| ServiceNow from its 2025-01-28 high (deepest −64.5%) | 2025-02-24 | **2025-03-10** | 2026-01-13 | 2026-02-03 | 2025-01-30 |
| NVIDIA from its 2026-10-06 close (deepest −31.9%) | 2026-11-05 | **2026-11-12** | below threshold | 2026-11-05 | below threshold |
| Baidu from its 2026-01-22 52-week high (deepest −56.1%) | 2026-02-26 | **2026-03-24** | 2026-08-18 | below threshold | 2026-08-18 |

Fire dates for every underwritten name since 2024-11-10 are in the output.

## T3. What came next (expectations only; never used to choose)

| | 1-year median | Share positive | 3-year median |
|---|---|---|---|
| All name-days (baseline) | +9.2% | 63% | +33.7% |
| After R30 | +22.3% | 69% | +49.0% |
| After R40 | +32.5% | 72% | +65.9% |
| After W15 | +26.0% | 71% | +50.4% |

Read with care:
- Companies that fell and then stopped trading are missing, which flatters these numbers most exactly here.
- Part of the effect is probably the 2020 rebound. That was not measured.
- SB-1's drawdown variant was +61.8, +35.1, −77.3 and −77.0 points by date. A drop alert means "look again", not "buy".

## T4. Can the level alert fire?

**Base rate:** a stock falls at least 30% below today's close within a year on 24.9% of name-days. For 50%, it's 7.9%; for 70%, 1.9%.

**Watchlist (aggregate only):**
- 10 names have a level;
- 2 already pass every gate;
- 4 have no level;
- of the rest: 3 are within 25% of their level, 1 is 25–50% away, and 4 are 50–75% away.

That gives about **2.0 level alerts a year** across the watchlist. Under the plan's 0.5-a-year cut-off, it's **not** near-silent.

**Public names:**
- **Near their level:** Intuit 12%, Capri 33%, Uber 37%, NOV 43% and Zebra 44% (a 11–60% chance in a year). Adobe and GoDaddy are already below theirs.
- **Far from it:** ServiceNow 77%, NVIDIA 73%, Intuitive Surgical 90% and Comfort Systems 87% (0.1–1.5% in a year). For these, only the drop alert will speak.
- **No level:** Alphabet (strict basis), Serve, SharonAI, Tesla and ServiceTitan have no positive owner cash. Intel and Klaviyo have no all-gates level because their three-year average owner cash is negative. Synopsys has none because its owner cash without the prepayment change is negative.

## T5. Universe (alerts a month, R30)

| Universe | Names | Median month | 90th-pct | Worst |
|---|---|---|---|---|
| Watchlist | 14 | 0.29 | 1.1 | 9.6 |
| Watchlist + underwritten (12 overlap) | 41 | 0.85 | 3.2 | 28.0 |
| QV-1 "Strong" at 2021-11-10 (stale stand-in) | 113 | **2.34** | 8.7 | 77.2 |

## T6. Staleness

- **Watchlist levels:** figures 48 days old at the median, 114 at most.
- **Public UW-B runs** range up to 413 days old (ROK 413, SNPS 382, FTNT 321). A level on figures that old would mislead an alert.

## Verdict by the pre-set choice rule

| Universe | Passing rules | Recommended |
|---|---|---|
| Watchlist | all five | **R40** |
| Watchlist + underwritten | R30, R40, W15, D10 | **R40** |
| QV-1 Strong (stale) | R40 only | **R40** |

- **Largest passing universe:** QV-1 Strong.
- **Level alert:** audible (2.0 a year).

## Reading (POST HOC; the owner decides)

1. **The choice rule has a flaw.** A drop smaller than a rule's threshold doesn't count against it, so a higher threshold wins by staying silent. R40 is "recommended" partly because NVIDIA's 31.9% fall was below its bar.
   - **R30 passes for the two real universes and catches all three named drops outright.** It is quiet in normal months, about one alert every three months on 14 names.
   - Proposal: **keep R30**.
2. **Crash bunching** is the main volume risk for every rule: up to about 10 alerts in a month on 14 names. Proposal: **when several alerts fire on the same day, send one summary notification**.
3. **The fast rules** (W15, D10) flagged NVIDIA a week earlier. But each missed one named drop (Baidu's slow slide for W15; NVIDIA for D10), and they are noisier.
4. **Universe:**
   - The watchlist alone is very quiet. Adding the other underwritten names costs about 0.5 alerts a month at the median, but that list includes names that are not high quality (SharonAI, Serve, ServiceTitan).
   - The QV-1 list is too noisy for R30, and five years stale.
   - Proposal: **the watchlist, plus a short list you choose by name**.
5. **Levels:**
   - The level alert works for names near their level. For richly priced names, the drop alert is the only one that will speak.
   - Proposal: **a level alert shows the age of its figures, and a level older than 120 days is marked stale** rather than alerted as fresh.
