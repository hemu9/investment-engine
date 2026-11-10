# SQ-1 six-question check: diagnostics

Offline, `SHADOW_ONLY` research tooling. Nothing here is production code, writes a canonical store, or adds a schema.
- **Rules:** `SQ1_RULES.md`, frozen before any company data was downloaded. Later changes go in `SQ1_AMENDMENTS.md`.
- **Raw downloads:** git-ignored under `data/six_q/raw/`, each identified by sha256 in `manifest_sixq.json`.

| File | Role |
|---|---|
| `universe.json` | The brief's 144 tickers and the owner's exclusions (2026-11-10) |
| `base_rates_sales_growth.json` | Base Rate Book (2016) sales-growth tables by size, extracted by `base_rate_extract.py` (PDF not committed; sha256 recorded) |
| `sixq_fetch.py` | Data collection with per-source caps; it refuses excluded companies |
| `sixq.py` | Computation → `sixq_output.json`, `SIXQ_RESULTS.md` |
| `test_sixq.py` | Synthetic checks |
| `SQ1_AMENDMENTS.md` | Post-freeze changes AM-1 to AM-6, each with what had been seen when it was made |
| `SIXQ_RESULTS.md`, `SIXQ_READING.md` | The results table, and the model-written reading of it (INFERENCE) |
| `SQ2_RULES.md`, `sixq2.py`, `test_sixq2.py`, `sixq2_output.json`, `SIXQ2_RESULTS.md`, `SIXQ2_READING.md` | SQ-2: the weak-spot fixes (frozen `961ff44`), its results, and the reading, including defects found after the run |
| `review/` | Independent review 1 (a different model, unedited), its notes, and the author's responses. **It shows several statements in the reading notes to be wrong; read it before using any result** |
| `manifest_sixq.json` | Every request: 249 SEC, 110 Yahoo, 2 BLS, 1 failed FRED |

```
python3 -I diagnostics/six_q/test_sixq.py
python3 -I diagnostics/six_q/sixq_fetch.py tickers && python3 -I diagnostics/six_q/sixq_fetch.py sec
python3 -I diagnostics/six_q/sixq_fetch.py bls && python3 -I diagnostics/six_q/sixq_fetch.py prices   # cpi (FRED) timed out: AM-2
python3 -I diagnostics/six_q/sixq.py
```
