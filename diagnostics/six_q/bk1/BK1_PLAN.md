# BK-1: insider open-market trades for every company screened so far (frozen before any new data)

**Status: frozen when first pushed**, before any insider data is fetched.

**It is not blind.** The price-side results (SQ-3, UW-1, UW-2, BS-1 and TTAN) have been seen.

**Authority.** On 2026-11-10 the owner wrote: "let's do something useful and use up the rest of the credits until the reset. be creative…". The owner had earlier pasted the UW-2 page's "Backing. Are insiders, big customers and serious investors putting real money in? Not researched." The rules are Claude's, revisable by the owner (Phase 0 §11).

**What this is not:**
- `SHADOW_ONLY`.
- Not a validation classification. No company is assigned `VALIDATED_ASYMMETRY`, `EMERGING_VALIDATION` or any other state.
- Not a buy or sell call, and no ranking.

## Companies

Every company with SQ-3 status "included" in any of:
- `sixq3_output.json` (the AI set at the close);
- `bs1/bs1_sq3.json` (excluding NTNX, withheld under BS1-AM-2);
- `ttan/ttan_output.json`.

They are matched to the data sets by CIK.

## Data

Requests go through `sixq_fetch._get`, under the SEC cap of 500 (487 used).

| Data | Requests |
|---|---|
| SEC's insider-transactions data-set page, for the exact links (if that URL fails, one attempt at its former address, `https://www.sec.gov/dera/data/form-345`) | 1, or 2 |
| The four most recent quarterly Form 3/4/5 data sets listed there | 4 |

The zip files are read in memory with `zipfile` and never extracted or executed.

## Measures

All measures cover the data sets' filing-date window (stated from the data). Non-derivative transactions only.

| Measure | Definition | Origin group |
|---|---|---|
| Open-market purchases | Code P. Number of transactions, distinct reporting owners, shares, and value (shares × reported price), the latest transaction date, and each buyer's role (officer, director, 10% owner) | Officers and directors are **management**; 10% owners that are not officers or directors are **large holders** |
| Open-market sales | Code S. The same fields. Shown as context only: many are pre-planned (10b5-1) or for taxes, so sales are not read as a negative signal here | |
| Company buybacks | TTM, already stored by UW-1 where available | **Management** |
| The gap | The number of Forms 4 filed since the window ends, counted from submissions on disk (form type and date only, contents not read) | |

## Rules

- **De-duplication.** Insider purchases by officers and directors, and company buybacks, share an origin (management). They are shown together and never counted as two independent signals.
- **No thresholds, scores or labels.** Companies are listed by their existing group, and alphabetically within it.
- **No reading of motive.** A purchase is reported as a fact with its size and date. Purchases tiny relative to the buyer's role or to the company are reported as they are.

## Known limits, stated before any result

- The data sets lag: the last weeks before 2026-11-10 are not covered, and the gap is counted.
- Purchases through employee plans, option exercises (code M), gifts and awards are excluded by using codes P and S only.
- Large holders' trades may be reported late or on other forms (13D/13G); those are not used.
