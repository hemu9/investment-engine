# Runbook: what to do and when

Approved by the owner on 2026-11-15 (WL-1). Everything here is `SHADOW_ONLY`. Nothing runs on a schedule except the daily alert below (WL1-AM-6, approved 2026-11-17). Every other step starts when you start it. Holdings and the watchlist live in `~/investment-engine-private/`, never in this repo.

## Daily (automatic): the watchlist alert (WL1-AM-6)

A Mac job runs `wl1/alert.py run` on weekdays at 1:30 p.m. local time (after the US close), and again at login to catch up. When something fires, **one pop-up** appears and waits for you. Click **Open details** to see the alerts page:
- what happened, in plain words;
- the latest verdict, with its page link;
- what to paste to Claude.

The rules:
- a watchlist name closes **30% or more below its 52-week high** (it fires once, then waits until the close is back within 15% of the high);
- a name **crosses its price level** (now passes every gate, or no longer does). Levels on figures more than 120 days old are marked STALE.

Details go to `~/investment-engine-private/alerts/` (one file per day, and `alerts.log`). It uses one Yahoo request a day, logged privately and counted against the cap. **An alert means look again (re-underwrite), never buy.**

- **See alerts any time:** `python3 -I -B diagnostics/six_q/wl1/alert.py open`.
- **Check it's running:** `… alert.py status`. The Monday check also prints when it last ran.
- **Turn it off:** `python3 -I -B diagnostics/six_q/wl1/alert.py uninstall`. **Turn it back on:** `… alert.py install`.
- **The Mac must be on.** If it was asleep, the job runs at wake or login and catches up on missed closes.

## Weekly (Monday, 5 to 30 minutes)

1. Run the weekly check:
   ```
   python3 -I -B diagnostics/six_q/wl1/weekly.py
   ```
   Or tell Claude "weekly check".
2. **Nothing but OK lines:** you're done.
3. **For each ACTION line:**
   - **Results in the next 7 days, for a watchlist name:** before the release, write a short note of which figures would change the verdict. Run `python3 -I -B diagnostics/six_q/wl1/prenote.py X --release <date>`, or tell Claude "pre-release note for X". Commit it before the release.
   - **New 10-Q or 10-K for a watchlist name:** rerun it with "underwrite X" (UW-B). Compare the result with the pre-release note.
   - **New 8-K:** read the item list. Only items 1.01, 2.01, 2.02, 2.05, 2.06, 3.01, 4.02 and 5.02 usually matter. Ignore the rest unless something stands out.
   - **A trigger was met:** reread that name's decision record.
4. **Curiosity slot (row 4):** at most one name, with a question and an end date, kept in `curiosity.json` in the private folder. Confirmed results dates go in `results_dates.json` there.
5. **If you made a decision:** fill in a decision record (`wl1/DECISION_TEMPLATE.md`) in the private folder.

## Monthly (first Monday, about 1 hour)

1. Run the weekly check with `--all-prices`. This refreshes prices for every holding.
2. Paste fresh holdings if they have changed (save them as `holdings_<date>.txt` in the private folder).
3. **At most one new company**, by the normal route ("underwrite X").
4. **Check the request budget:** the check prints SEC and Yahoo counts against the project caps. Raising a cap is your decision. Current project caps (`sixq_fetch.PROJECT_CAPS`): SEC 3,000 (owner raised it from 2,400 on 2026-11-16), Yahoo 1,300.
5. **Run every check, one line each:** `python3 -I -B diagnostics/six_q/eff1/checks.py`. That covers the tests, the privacy guard, catalog links, inflation coverage and a sample of raw-file hashes.

## Quarterly (the main cycle, 1 to 2 sessions)

When most 10-Qs or 10-Ks are in: **early March, mid-May, mid-August, mid-November.**

1. **Refresh SEC data in bulk, then rebuild the watchlist.** Run `python3 -I -B diagnostics/six_q/eff1/bulk.py fetch`: 2 requests for every company's facts and filing history. Then run `bulk.py extract-pool`, then "rebuild the watchlist (WL-1 rule)". This reruns the pool and rows 1–3, the only time membership changes. UW-B serves from a bulk archive up to 7 days old without any requests.
2. **Quality dossier (QD-1) for any new row-2 candidate or row-3 near miss**, two to five a quarter: quality first, then price (`qd1/QD1_METHOD.md`; `qd1.py metrics`, `find` and `build`). Then an **independent review** of any row-2 candidate before acting on it.
3. **Framework fixes in one batch**, from `OPEN_DEFECTS.md`, each with your approval.

## Yearly (one session, with the March cycle)

1. **Check the process:** did the names called lopsided beat the index, and did the ones called expensive lag it? Score every decision record against what followed.
2. Retire studies that are no longer used.

## Out of scope, by design

Logged, not turned into studies:
- next-day earnings moves;
- short-selling;
- daily price watching by hand;
- price-move alerts and automatic scheduling beyond the daily watchlist alert (that one was approved 2026-11-17, WL1-AM-6; nothing else is).
