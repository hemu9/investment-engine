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

```
python3 -I diagnostics/six_q/test_sixq.py
python3 -I diagnostics/six_q/sixq_fetch.py tickers && python3 -I diagnostics/six_q/sixq_fetch.py sec
python3 -I diagnostics/six_q/sixq_fetch.py cpi && python3 -I diagnostics/six_q/sixq_fetch.py prices
python3 -I diagnostics/six_q/sixq.py
```
