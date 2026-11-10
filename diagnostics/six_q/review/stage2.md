# Stage 2 notes (2026-11-10)
- All 8 recomputed companies match sixq_output.json / sixq2_output.json to the reported precision.
- Freeze diffs: SQ1_RULES.md, universe.json, base rates unchanged since 3745455; SQ2_RULES.md, sixq2.py, test_sixq2.py,
  sixq.py unchanged since 961ff44. sixq.py changes 3745455..05e8660 = AM-2, AM-3, AM-4, AM-5, AM-6 only.
- Tests 10 + 8 pass; both scripts rerun byte-identical (sha256 checked); git status: ?? .claude/ only.
- Robustness of SQ-2 pass list (15): r=8% or y=4% adds MAR; r=12% or y=6% drops PTC, SYK.
- Split-adjusted DIL: Q2 flips AMZN, CPRT, FTNT, ISRG, TTD -> GROWING, CSGP -> SHRINKING; FTNT would newly pass.
- Split-adjusted through-cycle: LRCX OC 22,962 -> 8,339 (PLAUSIBLE/BEATS -> DEMANDING/INDEX_LIKE); NVDA 92,516 -> 47,429 (RARE -> VERY_RARE).
- SQ-2 debt-free inferred: ANET, CMG, DASH, DUOL, FROG, INTA, IOT, ISRG, MPWR, PLTR, RDDT; DASH has $2,728m converts.
