# WL-1 amendments (each dated; the frozen plan, `WL1_PLAN.md`, is not edited)

## WL1-AM-1 (2026-11-15, post-hoc): SharonAI withheld

UW-B ran to completion for SHAZ, but it is a de-SPAC (formerly Roth CH Holdings) whose 12-month figures span shell quarters (D26). Its tagged cash ($1.86B) and convertible notes ($1.01B) do not fit an $0.42B market value on 18.8M shares.

The run is kept, marked superseded in the catalog, and gets no page. It is excluded from the pool (`wl1.WITHHELD`) and listed as outside the framework. It needs a manual record (path B). Labelled post-hoc: the plan did not foresee a completed UW-B run on shell figures.

## WL1-AM-2 (2026-11-15, owner decision): the curiosity slot is used, for NVIDIA

The owner asked to add NVIDIA ("let's add nvidia"). NVIDIA qualifies for none of rows 1–3:
- it is under the 3% holdings threshold;
- it is not lopsided;
- its price fall needed is 73.8%, well beyond the 30% cutoff.

Row 4 exists for this case. On 2026-11-15 the plan recorded it as "not used"; the owner's request reverses that for one name. The plan's terms for row 4 apply:

- **Question:** does NVIDIA's quarter to about 2026-10-25 change the framework verdict, against the pre-release note `notes/NVDA_2026-10-25_PRE.md` (which predicts it will not)?
- **Ends:** when the UW-B rerun on that quarter's 10-Q is compared with the note, and no later than 2026-12-31. After that the owner renews it or it drops off.

**Mechanics.** These are mechanical and change no gate, threshold or row rule.
- `weekly.py build` reads row-4 entries from `~/investment-engine-private/curiosity.json`, at most one entry, in the same form as above.
- `weekly.py` reads confirmed results dates from `~/investment-engine-private/results_dates.json`. A confirmed date replaces the estimate and is labelled "confirmed"; an estimate stays labelled "estimated".
- Once a row-4 entry's end date has passed, the check prints an ACTION line saying it has ended.

## WL1-AM-3 (2026-11-15): pre-release notes are generated

`prenote.py TICKER` writes the RUNBOOK's pre-release note from the latest UW-B run and stored companyfacts, with no requests. It states:
- the 12-month owner cash, and the new quarter's owner cash, that would make the name lopsided at today's price;
- that S2 moves only with a 10-K;
- the price levels for "lopsided" and for "passes every gate";
- a written prediction.

The figures follow exactly from the frozen gates. The year-ago quarter is rebuilt from year-to-date facts. A check confirms the four quarters add up to the stored 12-month owner cash.

## WL1-AM-4 (2026-11-16, owner decision): an FY0 basis is stale only when a 10-Q followed it (D28)

The owner approved the FX-3 fixes. WL-1's "fiscal-year fallback (stale)" exclusion now applies only when `sanity.basis_kind` says a 10-Q followed FY0. A company whose latest filing is its annual report is current and eligible.

Effect: eligibility went from 75 to 80, and INTU became a near miss at 11.9%. D26 withholding now follows `sanity.possible_despac`: the hand-kept list is empty, and SharonAI is caught by the flag.

## WL1-AM-5 (2026-11-17, owner decision): pre-release notes say when a one-quarter bar is out of reach

The NVDA note asked for $112.1B of owner cash in one quarter, 2.4× its best quarter on record ($46.7B). The note stated that bar without saying it was out of reach.

`prenote.reach` now labels the bar against the best quarter in the stored series:
- **out of reach this quarter:** more than 2× the best quarter (`OUT_OF_REACH = 2.0`);
- **above its best quarter:** between 1× and 2×, or any positive bar when no quarter has been positive;
- **within its record;**
- **already met.**

Notes also show the four-quarter version of the bar (the 12-month need ÷ 4). Where S2 fails, the prediction adds that S2 stays failed until the next 10-K.

This is wording only: no gate, threshold or verdict changes. Notes already committed, including `NVDA_2026-10-25_PRE.md`, are left as written.

## WL1-AM-6 (2026-11-17, owner decision): a daily watchlist alert

After AL-1 (`al1/AL1_RESULTS.md`), the owner said "okay let's build it" to option B with the proposed defaults:
- a close **30% or more below the 52-week high** (AL-1 rule R30: fires once, re-arms within 15% of the high);
- the **watchlist** only;
- **one notification per run**;
- levels on figures more than **120 days** old marked stale;
- **completed closes** only;
- the no-schedule rule lifted **for this one job**.

`wl1/alert.py` runs from a launchd job on weekdays at 13:30 local and at login. Each run makes one Yahoo `spark` request per 20 names. The single-request test was done 2026-11-17 on four public names. Requests are logged privately (the D30 path) and counted against the cap.

The job's state, log and alert text live only in `~/investment-engine-private/alerts/`. The tracked code holds no names.

**First-run dry run (2026-11-17):** 14 of 14 names priced; 6 names already 30% or more below their 52-week high (reported once, marked "already true"); no level crossed. The weekly check prints when the alert last ran.

`SHADOW_ONLY`: an alert means re-underwrite, never buy.

**Delivery update (2026-11-17, owner's choice "Pop-up that waits for you"):** the macOS notification is replaced by a dialog, because clicking the notification opened Script Editor.
- **The dialog** has Open details / Later. It runs detached, so the job never blocks on it.
- **Open details** opens a private local page (`alerts/index.html`) with the history, each alert in plain words, its latest catalog verdict and page link, a copyable "underwrite X", and a stale warning.
- **Added:** `alert.py open`.
- **Presentation only:** rules unchanged.
