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
