# CL-1: who benefits from rising cloud-compute demand, directly and indirectly (frozen before any CL-1 data)

**Status: frozen when first pushed**, before any CL-1 request. **It is not blind:** the existing companies' results (SQ-3/SQ-4, BS-1 and CK-1) have been seen.

**Authority.** On 2026-11-11 the owner wrote: "can we try to find companies that will direct from increasing cloud compute demand. directly and indirectly". The rules are Claude's (Phase 0 §11). `SHADOW_ONLY`. This is not a buy list and not a ranking.

## The map

`cl1_universe.json` sorts companies into a direct tier and an indirect tier, in groups. The sorting is Claude's INFERENCE.
- **Existing companies are not rescreened.** Their results come from:
  - `sq4_output.json` and `sq4_uw.json` (SQ-4: the SQ-3 close set, BS-1 and TTAN);
  - `ck1/ck1_output.json` (CHKP).
- **Cloud users,** such as software and internet companies that buy compute, are left out on purpose.
- **34 companies are new.** CFLT is dropped: it is not in the ticker map.

## New data

Requests go through `sixq_fetch._get`, with an SEC cap of 2,400 (1,738 used) and a Yahoo cap of 1,300 (873 used):

| Data | Detail | Requests |
|---|---|---|
| SEC submissions and companyfacts | New companies only, where not already on disk; 20 are on disk | 28 |
| 10-Ks | New companies that turn green on both bases | As needed |
| One 370-day Yahoo daily chart | Every new company, plus every company in the map that has no 370-day chart on disk (the SQ-3 AI-set names), for the descriptive "below 1-year high" measure | About 110 |

## Method (existing code)

New companies go through:
- SQ-4 `compute4`, at the 2026-11-10 close, taken from the 370-day chart by `price_for_run` with run date 2026-11-10;
- `underwrite4` for those green on both bases;
- UW-2's S1, S2, C1 and C2 for those lopsided.

**REITs** (EQIX, DLR, IRM, AMT) are not evaluated by the screen (SIC 6798, an existing rule). They are shown with the descriptive reset measure only.

## Page

- Two tiers, then groups, alphabetical within each group. For each company:
  - what the price needs (strict);
  - whether it is lopsided on price;
  - whether it survives both stress tests;
  - its distance from the 1-year high;
  - its figures basis, flagging stale fiscal-year figures.
- **No new labels or thresholds.**
- The page states that the BT-1 draft found no consistent edge for screen-passing companies.
