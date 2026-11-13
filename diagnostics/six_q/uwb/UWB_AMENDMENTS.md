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
