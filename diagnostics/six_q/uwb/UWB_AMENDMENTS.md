# UW-B amendments

## UWB-AM-1 (2026-11-13; made after the KVYO acceptance run was seen)

The acceptance run passed: every KV-1 figure was reproduced exactly, with 0 new requests. It also exposed two faults in the added context. Neither touches a label or a figure from the approved machinery.

1. **Buybacks.** Klaviyo has no full-year `PaymentsForRepurchaseOfCommonStock` for 2024 or 2025. `recheck_survivors.ttm` therefore fell back to fiscal 2023 and returned $0, a stale window, the same fault class as review 4 C1.
   - **Now:** the 12-month figure is used only if its window equals the owner-cash window.
   - Otherwise the latest year-to-date figure ending on the same date is shown, labelled as year to date.
   - Otherwise: "not determinable".
   - KVYO now shows $484.4M year to date (January–September 2026).
2. **Release sentences.** "A digit" let in a tagline ("B2C") and a call-time line ("PT)").
   - **Now:** a sentence needs a $ amount or a % figure.
   - The 40–400 character limit is unchanged, so the release's very long first headline block is still not picked.

Both change only what the page shows. The acceptance comparison is rerun after the change (`runs/KVYO_2026-11-13_acceptance2.json`).

## UWB-AM-2 (2026-11-13): "valuation by company type" section (VM_PLAN section 5, owner-approved)

Each run now adds a `vm` block to its record, and a page section showing:
- the company's VM-1 type and flags;
- the type method's base-case 10-year return, beside today's method on the same inputs;
- the type's historical-test verdicts from `vm/vm_eval.json`.

Industry targets come from the latest `vm/bench_<date>.json`. Market value uses the screen's share count, so the section agrees with the rest of the page. No existing label or figure changes.

## UWB-AM-3 (2026-11-13): disclosed split correction (defect D24)

`--price-factor F:SOURCE` multiplies the run price by F, giving a price per pre-split share. It is for when the share counts in the latest filings predate a stock split. The screen's share count is the latest quarter's weighted diluted shares, so a split after that quarter would otherwise halve or double the market value.

- **First use:** IES Holdings, F = 2. The price data records a 2:1 split on 2026-08-24, and the latest 10-Q (quarter to 2026-06-30) counts are pre-split.
- **Cross-check:** the 13D/A of 2026-10-06 states 40,279,686 post-split shares. That gives market value = $174.17 × 40.28M ≈ $7.02B, against ≈ $7.04B here; the difference is weighted diluted versus outstanding shares and the shares issued for DBM.
- **Disclosure:** the factor is in the run record (`price_factor`) and on the page. Nothing on disk changes.
- **Discarded run.** A first IES run used an earlier form of this option, which injected a cover-page share count. It had no effect, because the screen uses weighted diluted shares. Its uncommitted record was deleted before any commit or publication.

## UWB-AM-4 (2026-11-13): results catalog

After each run, `uwb.py` rebuilds `catalog/CATALOG.md` and `catalog.json`. After publishing a page, link it with `catalog.py link RUN_FILE URL`. Nothing else changes.

## UWB-AM-5 (2026-11-13): FX-2 framework fixes

The screen now carries FX-2's seven fixes (D5, D6, D13–D17; `fx1/FX2_PLAN.md`). In UW-B, D6 adds a condition to "survives stress": the UW-1 bear return must also be above 0 on owner cash excluding the 12-month change in customer prepayments. The page shows that figure. "Lopsided on price" is unchanged.
