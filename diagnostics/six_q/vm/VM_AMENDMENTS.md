# VM-1 amendments

## VM-AM-1 (2026-11-13; after the 60-company sample run, before the full run)

The sample's check against `bt1_screen.json` agreed on 86 of 151 owner-cash figures. There were two causes.

1. **Basis (no change).** In most disagreements BT-1 used fiscal-year figures, because it could not build 12 months (review 3, BT-1 M3). VM-1 builds 12 months where the facts allow.
2. **Concept lists (changed).** The 12-month figures used `recheck_survivors`' concept lists, with property and equipment first for capex. The annual series used `sixq3`'s, with total productive assets first and stock pay including the APIC concept. So "smoothed versus 12-month" could partly measure the concept choice.
   - **Now:** the 12-month operating cash uses `sixq3.OCF`, capex uses productive assets then property and equipment, and stock pay uses `sixq3.SBC`.
   - 12-month owner cash exists only if the three share one window (fiscal-year end and year-to-date end). Otherwise there is none.

Only these input definitions changed. The sample's estimates were looked at only as summary correlations. No type rule, method, threshold or verdict rule changed.
