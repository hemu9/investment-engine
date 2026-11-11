# CL-1 results: the cloud-compute beneficiary map

**Basis:**
- Plan `CL1_PLAN.md` and map `cl1_universe.json`, both frozen at 13d40e4.
- Existing results reused from SQ-4 (`sq4_output.json`, `sq4_uw.json`) and CK-1. 34 new companies screened with SQ-4.
- Requests: 28 SEC files, 6 10-Ks and 95 Yahoo 370-day charts, all HTTP 200. SEC count 1772 of 2,400; Yahoo 968 of 1,300.
- `SHADOW_ONLY`.

## Map

- 76 direct and 85 indirect companies, 161 in all.
- Median distance below the 1-year high: direct 31%, indirect 38%.

**New companies, screened:**

| Result | Companies |
|---|---|
| Green on both bases | ACN, AEP, ARW, CDW, NSIT, TEL |
| Underwritten | **ACN** lopsided (bear +1.4%, S2 −0.3%); **ARW** lopsided (bear +2.1%, S2 −0.7%). CDW, NSIT and TEL not lopsided |
| REITs, not screened | EQIX, DLR, IRM, AMT |
| Could not be checked | EXC (no SBC tag); XEL (no us-gaap revenue fact in the latest 10-K) |

**Lopsided on price across the map (10):** ACN, ARW, CHKP, EQT, EXE, FIX, IBM, IESC, SANM, SNDK.
- **Survivor of both stress tests: CHKP only.** That is on fiscal-2025 figures, from its 20-F. Its post-hoc 12-month approximation is weaker (CK-1).
- ADBE and GDDY are not in the map. They are cloud users, not beneficiaries.

## New defect D12 (post hoc, `construction_check.py`)

- **AEP.** The capex the screen used, `PaymentsToAcquireProductiveAssets` ($3,453M), leaves out `PaymentsForConstructionInProcess` ($8,453M). Its green label is a false positive, so it is **withheld** on the page.
- The check ran on every evaluated company in the map. AEP was the only one flagged.
- Recorded in `OPEN_DEFECTS.md`. A fix would be a rule change needing the owner's approval.
