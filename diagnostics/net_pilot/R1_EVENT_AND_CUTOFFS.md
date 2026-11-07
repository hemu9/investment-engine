# NET pilot — R1: dated price movements and frozen cutoffs

**Status:** frozen when first pushed on branch `research/net-pilot`, **before any Cloudflare filing, earnings release, transcript or news item is fetched or read**. R0 (`R0_PREREGISTRATION.md`, commit `1337ebf`) was frozen first: GitHub's server-side activity record shows the `research/net-pilot` branch created at `1337ebf` at 2026-11-07T05:55:30Z. The price fetch followed at 2026-11-07T05:55:44Z (`manifest_prices.json`).

## 1. Price source (as fetched)

- **Request:** one HTTP 200 response, 189,986 bytes, sha256 `20a10387…7c8838`. It is kept in git-ignored `data/net_pilot/raw/prices/`, and the manifest is committed.
- **Instrument:** `NET`, NYSE, USD, EQUITY (provider metadata).
- **Sessions:** 1,798 completed, from 2019-09-13 to 2026-11-06 (L).
- **Corporate actions:** the provider reported **no splits and no dividends** in the requested range. That is the provider's report only, not proof that no split occurred (R0 §1). With none reported, the provider's split-adjusted `close` equals its unadjusted close, on the provider's own basis.
- **Limitations:** D14 applies. This is not an exchange-official or authoritative close, and the provider can revise history.

## 2. Rule M-1 (preregistered): the primary movement

`r1_event.json`, produced by the frozen `price_event.py event`. A rerun is byte-identical.

| Item | Value |
|---|---|
| Window | 2025-11-06 to 2026-11-06 (252 sessions) |
| Peak P | 2025-11-10, close 240.52999877929688 |
| Trough Q | 2026-02-23, close 160.19000244140625 |
| Decline D | 33.40% (exactly 8033999633789063/24052999877929688), over 105 calendar days |
| **T1** | **2025-11-10 16:00 America/New_York = 2025-11-10T21:00:00Z** |
| During window ends | 2026-02-23T21:00:00Z |
| Early-close check | Not performed (R0 §3) |

## 3. Movement M-2 (post hoc, not preregistered)

**Why it is recorded.** M-1 selected an older decline, but the series' highest close is recent: 2026-10-09. The brief's "recent decline" may refer to the move from that high, so M-2 is recorded and its cutoff frozen before any filing is read. **It was defined after the prices were seen.** It is labelled post hoc everywhere and never presented as preregistered.

`r1_post_hoc_m2.json`, produced by `r1_post_hoc_m2.py`, which reuses the frozen loader unchanged:

| Item | Value |
|---|---|
| High H | 2026-10-09, close 360.92999267578125, the series' highest close |
| Lowest close after H | 2026-11-05, close 244.50999450683594 |
| Decline | 32.26% (exactly 11641999816894531/36092999267578125) |
| L | 2026-11-06, close 268.75 |
| **T2** | **2026-10-09 16:00 America/New_York = 2026-10-09T20:00:00Z** |

M-1's decline exceeds M-2's by about 1.1 percentage points. That margin decided the rule's choice. It says nothing about which movement matters more.

## 4. What is frozen

- **T1 and T2** are both frozen here.
- **R0 §3–§5 apply to each cutoff unchanged:** the windows, `RESEARCH_AS_OF(T)` admissibility by EDGAR `acceptanceDateTime`, the mechanical citation check, and the `NOT_EVALUABLE` answers.
- **Which to study (Claude, delegated, revisable):** T1 first, because it is preregistered; T2 second, labelled post hoc. The owner may choose otherwise.

## 5. Exposure after R1

Seen: the complete daily close series through 2026-11-06, including everything after T1 and T2. Not yet seen in this work: any filing, release, transcript or news item. Filings will be read for the current dossier after this freeze. The reconstruction therefore will not be blind; only its evidence boundary is mechanical (R0 §4).
