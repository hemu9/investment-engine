# AL-1: stress test of the alert defaults (frozen before any data is read)

**Status: frozen when first pushed.** It is owner-approved: on 2026-11-17 the owner chose "Approve as recommended" for the six-test outline. No AL-1 figure has been computed. `SHADOW_ONLY`: this evaluates alert rules, not companies, and no alert is built here.

**Question.** Option B, a daily check after the close, has three proposed defaults:
- **universe:** the watchlist only;
- **drop rule:** a close 30% or more below the 52-week high;
- **level rule:** the price crosses its "every gate passes" level.

Are these sensible, judged by attention cost, coverage and reachability, and not by which rule "made money"?

## Data (stored only, 0 requests)

- **Prices:** the BT-1 daily histories, `data/six_q/raw/prices/bt1/*.json` (536 files, 2017-01-03 to 2026-11-10), read with `bt1.chart`.
  - Drops are measured on `close` (split-adjusted, the price a user sees).
  - Forward returns (T3) use `adjclose`.
  - For named recent cases, the newest UW-B price file of that ticker (to 2026-11-17) is used when it is newer.
- **Watchlist:** `~/investment-engine-private/watchlist.json`, read in memory. **Only counts and distributions are reported. No watchlist ticker, level or price is written to any tracked file, commit, page or log.**
- **Underwritten names:** the companies in `catalog/catalog.json`.
- **Levels for public names:** recomputed from each name's latest UW-B run with the gate arithmetic, as `wl1.py` does: lopsided, S2 and D6, taking the minimum.

## Rules under test (closes only)

Each rule fires once and then re-arms:

| Rule | Fires when | Re-arms when |
|---|---|---|
| R20 / R30 / R40 | The close is at or below (1 − x) × the highest close of the trailing 252 trading days, including today | The close is back within x/2 of its 52-week high (R30: within 15%) |
| W15 | The close is at or below 0.85 × the close 5 trading days earlier | 20 trading days after it fired |
| D10 | The close is at or below 0.90 × the previous close | 20 trading days after it fired |

The evaluation window runs from 2018-01-02 to 2026-11-10. A name counts from the day it has 252 prior closes.

## Tests

**T1. Volume.** For each rule, alerts per name-year across all names. For each calendar month, the pooled rate is scaled to a list of N names (N = 14, the watchlist size): alerts per month = (that month's alerts ÷ active names) × N. Reported:
- the median month, 90th-percentile month and worst month for N = 14;
- the five worst weeks (crash bunching);
- the same per-name rates for the watchlist names that have BT-1 histories (aggregate only).

**T2. Coverage.** For each underwritten name, each rule's fire dates from 2024-11-10 to the newest stored close, with the drop at each fire. The **named recent drops** are:
- ServiceNow, from its 2025-01-28 high;
- NVIDIA, from its 2026-10-06 close;
- Baidu, at its lowest since 2019 (2026-11-17).

A rule "catches" a named drop if it fires during that fall.

**T3. What came next (expectations only; never used to choose).** For R20, R30, R40 and W15 fires up to 2025-11-10:
- the median 1-year `adjclose` return after the fire;
- the same median across all name-days (the baseline);
- the share of fires with a positive return;
- the same for 3 years where available.

Firms that no longer trade are missing, so this leans optimistic.

**T4. Reach.** For each level (the watchlist in aggregate; public underwritten names individually), the required fall = 1 − level ÷ the newest stored close. The base rate is the share of name-days in the 536 histories where the lowest close over the next 252 trading days is at or below (1 − required fall) × today's close.
- **Reported:** the distribution of required falls; each level's one-year probability of being reached; and the expected number of level alerts a year across the watchlist (the sum of the probabilities).
- **Caveat:** levels move with each filing.

**T5. Universe.** Sizes and expected alerts per month (T1's per-name rates × size, median and 90th-percentile month) for:
1. the watchlist (14);
2. the watchlist plus the underwritten names, counted once (the overlap reported as a count only);
3. QV-1 "Strong" names at its latest date, 2021-11-10, with stored histories.

QV-1 has no current tier, so 3 is a stale, rough stand-in. Building a current quality list is out of scope.

**T6. Staleness.** For each level, the age in days at 2026-11-17 of the figures behind it (the basis end date): the watchlist in aggregate, public names individually.

## Choice rule (set now)

**Pass/fail:**
- A rule **passes** if, for the chosen universe, its **median month is about 2 alerts or fewer** (≤ 2.0) and it **catches all three named drops** where the drop reached its threshold.
- A named drop smaller than a rule's threshold doesn't count against that rule. It is reported as "below threshold".

**Recommendation:**
- Among passing rules, recommend the one with the fewest alerts in the median month, with ties broken by fewer in the worst month.
- The universe recommendation is the largest universe whose recommended rule still passes.
- **Level rule:** if the expected number of level alerts across the watchlist is below 0.5 a year, the level alert is called "near-silent". An earlier heads-up level is then **proposed for the owner's decision, not adopted.**

**The owner makes the final call.** Nothing is built or scheduled by AL-1.

## Output

- `al1/al1.py`, `al1/test_al1.py`;
- `al1/al1_output.json` (public figures only);
- `al1/AL1_RESULTS.md`;
- a short page.

The code and tests are committed before T3 (the only outcome test) is run.
