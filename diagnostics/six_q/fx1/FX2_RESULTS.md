# FX-2 results: seven framework fixes in the underwriting screen

**Plan:** `FX2_PLAN.md` (9e9cb53). **Code:** `sixq4.py` (D5, D6, D13–D17), `uwb.py` (D6 stress rule, UWB-AM-5). `SHADOW_ONLY`.

## Tests

- `fx1/test_fx2.py`: 8 unit tests pass. One caught a units bug in the D15 relabel before any use; fixed.
- Existing suites pass: test_sixq3, test_sixq4, test_uwb and test_vm.

## Known cases (UW-B runs tagged `fx2`, 2026-11-13)

| Case | Defect | Before | After |
|---|---|---|---|
| ADBE | D15 | Net cash $873M | **Net debt $724M**, case (c), conservative. Matches review 3's $0.72B. Still lopsided and survives stress (ex-prepayment bear +6.0%) |
| FTNT | D13 | SQ-4 12-month owner cash $3,243.9M, from a prior-year figure in a different filing | No mismatched pairing, so it falls back to fiscal-year figures, labelled ($1,946.3M). Not lopsided |
| INTU | D5 | — | Capitalised software (`PaymentsToDevelopSoftware`) is now in capex. Owner cash $6,561M; lopsided on price, fails stress |
| FIX | D6 | Fails stress | Ex-prepayment owner cash $266.3M, bear −21.3%. Still fails |
| IESC | D6 | Fails stress | Ex-prepayment owner cash $11.0M, bear −32.5%. Still fails |
| — | D14, D16, D17 | — | Synthetic tests |

## Status

D5, D6, D13, D14, D15, D16 and D17 are fixed in the framework. Every underwriting from now on uses them. Earlier outputs are not rerun (owner, 2026-11-13: fix the framework, not specific companies). D23 is fixed in BT-1's code; BT-1 was not rerun.
