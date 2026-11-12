# BX-1: Boston Scientific (BSX), is it asymmetric? (frozen before new data)

**Status: frozen when first pushed.**

**Authority.** On 2026-11-11 the owner asked: "Boston Scientific Corp is this assymetric". The rules are Claude's (Phase 0 §11). `SHADOW_ONLY`. This is not a buy or sell call, and not a validation state.

**Already on disk.** IN-1 Part A, at the 2026-11-10 close of $44.70 on a 12-month basis:
- green on both bases;
- Q2 Growing; Q3 Steady margins;
- Q4 Heavy debt (net debt $11.3B, interest cover 10.5×).

IN-1 Part B shows four officer and director buyers since 2026-07-01, including the CEO ($9.0M).

**New data** (SEC cap 2,400): up to 3 requests.
- The latest 10-K primary document, for UW-1's text sections.
- The latest Item 2.02 8-K's index, and its exhibit 99.1 if exactly one is clear.

**Steps (existing code):**
1. `underwrite4`: UW-1 scenarios, with D4.
2. UW-2's S1 and S2; C1 and C2.
3. The D15 current-debt check, using `cand_page.d15_note`'s logic.
4. VH-1-style price ÷ spare cash at each 10-K filing date since 2019, from the BT-1 chart on disk.
5. An independent-code recheck of the 12-month figures (`recheck_survivors.ttm`).
6. Release extraction: keyword sentences on revenue, organic growth, guidance, outlook, recall, safety, litigation and buybacks. Claude records them with quotes, and a deterministic verbatim check follows.

**Answer:** in chat, with a page if useful. The BT-1 caveat (no consistent edge for screen-passing companies) and IN-1's finding (insider buying was not followed by better returns) are restated.
