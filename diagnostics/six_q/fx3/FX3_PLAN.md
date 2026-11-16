# FX-3: the open fixes (plan and acceptance tests, written before the code)

**Approval:** the owner approved on 2026-11-16 ("let's implement the other fixes you suggested"). Covered:
- D26, D27, D28 and D30;
- 6-K in the weekly check;
- D25;
- pre-release notes for companies on an annual basis.

**Not covered:**
- BT-1's rerun (the owner stopped it);
- the SEC cap (a setting; asked separately);
- older display questions (VM-Y/VM-A).

`SHADOW_ONLY`. As in FX-2, the framework is fixed and past outputs are not rerun. The exceptions are WL-1's pool, which is recomputed from stored data at no request cost, and two published pages whose wording changes (D27).

| Fix | Change | Acceptance |
|---|---|---|
| **D26** | UW-B stops with "path B: possible de-SPAC (D26), needs a manual record" when `sanity.possible_despac` fires. The stop lifts once a 10-K is filed after the merger signals. WL-1's pool withholds on the same flag, replacing the hand-kept `WITHHELD` list | **F1:** SharonAI stops; UBER runs to its record. **F2:** WL-1's withheld set is {SHAZ}, and the candidates and near misses are otherwise unchanged |
| **D27** | When strict owner cash is not positive, UW-B's headline and the catalog say "Can't be priced on today's cash", not "No, not at this price" / "Not lopsided". GOOGL's and TTAN's pages are republished from their stored records | **F3:** the catalog shows the new label for GOOGL, TTAN and SERV (if negative); lopsided and survivor labels are unchanged |
| **D28** | WL-1 treats an FY0 basis as stale only when a 10-Q after FY0 exists (`sanity.basis_kind`). An FY0 basis whose latest filing is the annual report is current, so it is eligible | **F4:** INTU becomes a near miss (11.9%). CSCO, JBL, MU, PANW, QCOM and ZS are re-evaluated; none other enters within 30% (QCOM is 30.5%, outside the cutoff) |
| **D30** | `sixq_fetch._count` adds the weekly check's private request log. `weekly.count`, `bulk.sec_used` and `qv1_fetch.sec_used` stop adding it again | **F5:** `_count("sec")` = tracked + private, and no caller counts private twice |
| **6-K** | The weekly check also reports 6-K, 6-K/A, 40-F and 40-F/A | **F6:** a synthetic index line for a 6-K is kept |
| **D25** | `vm.metrics` stops the yearly history at the first change of revenue concept whose value jumps outside 0.5–2× (QR1-AM-2's rule), and records `revenue_break` | **F7:** in a synthetic Conagra-like case, the history stops at the break. Existing VM and QV-1 tests still pass |
| **Pre-release notes** | `prenote.py` accepts an FY0 basis when the latest filing is the annual report (the 12 months = the fiscal year) | **F8:** a note is produced for INTU from its FX-2 run; its four quarters add up to the fiscal year |

All existing suites and `checks.py` must pass.
