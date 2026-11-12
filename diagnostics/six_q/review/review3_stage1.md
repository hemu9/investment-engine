# Review 3 — Stage 1 (blind recomputation)

Written 2026-11-11T07:41:38Z UTC, before opening any `*_output.json`, `*_checked.json`, `*_RESULTS.md`, snapshot JSON or generated page.

Read before this point: `CLAUDE.md`, `SQ3_RULES.md`, `SQ3_AMENDMENTS.md`, `uw1/UW1_RULES.md`, `uw1/UW1_AMENDMENTS.md`, `uw2/UW2_RULES.md`, `sixq.py` lines 1-235 (helpers and the `pv` model), `manifest_sixq.json` entries (file names and fetch times only), and raw data.

Method (own code, `scripts/stage1.py`): TTM = latest 10-K fiscal year + latest 10-Q year-to-date − prior-year year-to-date, facts taken from SEC companyfacts; annual values as last reported in a 10-K; owner cash = OCF − capex (PaymentsToAcquirePropertyPlantAndEquipment) − SBC (ShareBasedCompensation). Model: cash in years 1-10 = OC×(1+g)^t, exit at year 10 = OC×(1+g)^11 / 7%. Market value shown on three share counts because the choice was not known to me blind. Price = last daily bar (2026-11-10) in the stored Yahoo file.

Things noticed blind:
- ACM's 9-month SBC (26.5M) is lower than its 6-month SBC (30.8M) in the same fiscal year; TTM SBC of 41.9M depends on that.
- All three market values ignore debt. GDDY in particular.
- ADBE TTM owner cash is 1.33× its three-year mean, GDDY 1.49×; ACM 0.27×.
- 2026q3 insider data set: latest filing date for these four issuers is 2026-09-18.

```
## Fundamentals (USD millions unless stated)

### ADBE
latest 10-K filed 2026-01-15 (report date 2025-11-28); latest 10-Q filed 2026-09-22 (report date 2026-08-28, accn 0000796343-26-000156)
  REV [Revenues] FY0(2025-11-28)=23769.0  YTD 2025-11-29..2026-08-28=19776.0  prior YTD ..2025-08-29=17575.0  TTM=25970.0
  OCF [NetCashProvidedByUsedInOperatingActivities] FY0(2025-11-28)=10031.0  YTD 2025-11-29..2026-08-28=7646.0  prior YTD ..2025-08-29=6871.0  TTM=10806.0
  CAPEX [PaymentsToAcquirePropertyPlantAndEquipment] FY0(2025-11-28)=179.0  YTD 2025-11-29..2026-08-28=180.0  prior YTD ..2025-08-29=145.0  TTM=214.0
  SBC [ShareBasedCompensation] FY0(2025-11-28)=1942.0  YTD 2025-11-29..2026-08-28=1582.0  prior YTD ..2025-08-29=1453.0  TTM=2071.0
  TTM owner cash = 8521.0
  FY ending 2023-12-01: OCF 7302.0 capex 360.0 SBC 1718.0 owner cash 5224.0
  FY ending 2024-11-29: OCF 8056.0 capex 183.0 SBC 1833.0 owner cash 6040.0
  FY ending 2025-11-28: OCF 10031.0 capex 179.0 SBC 1942.0 owner cash 7910.0
  three-year mean owner cash = 6391.3; TTM / mean = 1.333
  diluted shares: latest quarter 395.500M; year-to-date 402.900M; cover page 389.200M at 2026-09-18
  price: last bar 2026-11-10T14:30:00+00:00 close 236.70; meta.regularMarketPrice 236.7 at 2026-11-10T21:00:01+00:00 (prices/sq3/ADBE.json)
  [latest-quarter diluted] market value 93,615; owner-cash yield 9.10%; bear IRR (-3%,7%) 7.37%; bear from 3y mean 3.23%; break-even change -9.27%
  [year-to-date diluted] market value 95,366; owner-cash yield 8.94%; bear IRR (-3%,7%) 7.09%; bear from 3y mean 2.98%; break-even change -9.05%
  [cover page] market value 92,124; owner-cash yield 9.25%; bear IRR (-3%,7%) 7.61%; bear from 3y mean 3.45%; break-even change -9.47%

### GDDY
latest 10-K filed 2026-02-25 (report date 2025-12-31); latest 10-Q filed 2026-10-30 (report date 2026-09-30, accn 0001609711-26-000120)
  REV [RevenueFromContractWithCustomerExcludingAssessedTax] FY0(2025-12-31)=4951.1  YTD 2026-01-01..2026-09-30=3906.7  prior YTD ..2025-09-30=3677.2  TTM=5180.6
  OCF [NetCashProvidedByUsedInOperatingActivities] FY0(2025-12-31)=1599.4  YTD 2026-01-01..2026-09-30=1401.7  prior YTD ..2025-09-30=1228.8  TTM=1772.3
  CAPEX [PaymentsToAcquirePropertyPlantAndEquipment] FY0(2025-12-31)=23.9  YTD 2026-01-01..2026-09-30=21.6  prior YTD ..2025-09-30=17.0  TTM=28.5
  SBC [ShareBasedCompensation] FY0(2025-12-31)=317.8  YTD 2026-01-01..2026-09-30=212.8  prior YTD ..2025-09-30=241.0  TTM=289.6
  TTM owner cash = 1454.2
  FY ending 2023-12-31: OCF 1047.6 capex 42.0 SBC 296.3 owner cash 709.3
  FY ending 2024-12-31: OCF 1287.7 capex 26.6 SBC 299.9 owner cash 961.2
  FY ending 2025-12-31: OCF 1599.4 capex 23.9 SBC 317.8 owner cash 1257.7
  three-year mean owner cash = 976.1; TTM / mean = 1.490
  note: PaymentsToAcquireIntangibleAssets FY0=0.0
  diluted shares: latest quarter 125.696M; year-to-date 130.544M; cover page 121.275M at 2026-10-23
  price: last bar 2026-11-10T14:30:00+00:00 close 113.13; meta.regularMarketPrice 113.13 at 2026-11-10T21:00:03+00:00 (prices/sq3/GDDY.json)
  [latest-quarter diluted] market value 14,220; owner-cash yield 10.23%; bear IRR (-3%,7%) 9.17%; bear from 3y mean 3.31%; break-even change -10.69%
  [year-to-date diluted] market value 14,768; owner-cash yield 9.85%; bear IRR (-3%,7%) 8.57%; bear from 3y mean 2.79%; break-even change -10.22%
  [cover page] market value 13,720; owner-cash yield 10.60%; bear IRR (-3%,7%) 9.73%; bear from 3y mean 3.80%; break-even change -11.13%

### ACM
latest 10-K filed 2025-11-19 (report date 2025-09-30); latest 10-Q filed 2026-08-11 (report date 2026-07-03, accn 0000868857-26-000021)
  REV [RevenueFromContractWithCustomerExcludingAssessedTax] FY0(2025-09-30)=16139.6  YTD 2025-10-01..2026-06-30=11218.0  prior YTD ..2025-06-30=11964.2  TTM=15393.5
  OCF [NetCashProvidedByUsedInOperatingActivities] FY0(2025-09-30)=821.6  YTD 2025-10-01..2026-06-30=169.2  prior YTD ..2025-06-30=625.5  TTM=365.4
  CAPEX [PaymentsToAcquirePropertyPlantAndEquipment] FY0(2025-09-30)=136.7  YTD 2025-10-01..2026-06-30=99.9  prior YTD ..2025-06-30=74.6  TTM=161.9
  SBC [ShareBasedCompensation] FY0(2025-09-30)=61.4  YTD 2025-10-01..2026-06-30=26.5  prior YTD ..2025-06-30=46.1  TTM=41.9
  TTM owner cash = 161.6
  FY ending 2023-09-30: OCF 696.0 capex 105.6 SBC 45.9 owner cash 544.5
  FY ending 2024-09-30: OCF 827.5 capex 119.6 SBC 61.5 owner cash 646.4
  FY ending 2025-09-30: OCF 821.6 capex 136.7 SBC 61.4 owner cash 623.5
  three-year mean owner cash = 604.8; TTM / mean = 0.267
  diluted shares: latest quarter 128.564M; year-to-date 130.071M; cover page 128.696M at 2026-08-07
  price: last bar 2026-11-10T14:30:00+00:00 close 70.63; meta.regularMarketPrice 70.63 at 2026-11-10T21:00:02+00:00 (prices/vh1/ACM.json)
  [latest-quarter diluted] market value 9,080; owner-cash yield 1.78%; bear IRR (-3%,7%) -12.31%; bear from 3y mean 2.90%; break-even change 9.58%
  [year-to-date diluted] market value 9,187; owner-cash yield 1.76%; bear IRR (-3%,7%) -12.43%; bear from 3y mean 2.74%; break-even change 9.71%
  [cover page] market value 9,090; owner-cash yield 1.78%; bear IRR (-3%,7%) -12.32%; bear from 3y mean 2.88%; break-even change 9.59%

## Insider open-market purchases (code P), transaction date 2025-10-01..2026-09-30

  2025q4: 56 submissions for the four issuers; filing dates 2025-10-03..2025-12-29; doc types Counter({'4': 55, '5': 1})
  2026q1: 73 submissions for the four issuers; filing dates 2026-01-06..2026-03-25; doc types Counter({'4': 70, '3': 2, '3/A': 1})
  2026q2: 93 submissions for the four issuers; filing dates 2026-04-03..2026-06-26; doc types Counter({'4': 89, '3': 3, '4/A': 1})
  2026q3: 58 submissions for the four issuers; filing dates 2026-07-07..2026-09-18; doc types Counter({'4': 56, '3': 2})

### TTD: 4 code-P rows, total $148.10M; (code-S rows 3, $5.8M)
  Green Jeffrey Terry [Director,Officer,TenPercentOwner|President and CEO] form 4: 6,000,000 sh, $148.101M, price 23.49..25.08, dates 2026-03-02..2026-03-04, 1 filings
     2026-03-02 4 0001671445-26-000004 527324.0 23.49 A I 10b5-1=0 Class A  Common Stock
     2026-03-02 4 0001671445-26-000004 1472676.0 24.16 A I 10b5-1=0 Class A  Common Stock
     2026-03-03 4 0001671445-26-000004 1685696.0 24.97 A I 10b5-1=0 Class A  Common Stock
     2026-03-04 4 0001671445-26-000004 2314304.0 25.08 A I 10b5-1=0 Class A  Common Stock

### UBER: 6 code-P rows, total $16.91M; (code-S rows 7, $5.9M)
  Mahendra-Rajah Prashanth [Officer|CFO] form 4: 5 sh, $0.000M, price 93.00..93.00, dates 2025-10-14..2025-10-14, 1 filings
  Krishnamurthy Balaji (A) [Officer|Chief Financial Officer] form 4: 22,453 sh, $1.600M, price 71.25..71.32, dates 2026-02-24..2026-02-24, 1 filings
  Macdonald Andrew [Officer|See Remarks] form 4: 70,000 sh, $5.308M, price 75.65..76.44, dates 2026-09-04..2026-09-04, 1 filings
  KHOSROWSHAHI DARA [Director,Officer|Chief Executive Officer] form 4: 141,000 sh, $10.005M, price 70.96..70.96, dates 2026-09-10..2026-09-10, 1 filings
     2025-10-14 4 0001609983-25-000009 5.0 93.0 A I 10b5-1=false Common Stock
     2026-02-24 4 0002111867-26-000005 53.0 71.32 A D 10b5-1=false Common Stock
     2026-02-24 4 0002111867-26-000005 22400.0 71.25 A D 10b5-1=false Common Stock
     2026-09-04 4 0002071761-26-000011 15675.0 76.44 A D 10b5-1=false Common Stock
     2026-09-04 4 0002071761-26-000011 54325.0 75.65 A D 10b5-1=false Common Stock
     2026-09-10 4 0001184237-26-000008 141000.0 70.96 A D 10b5-1=false Common Stock

### ADBE: 1 code-P rows, total $1.95M; (code-S rows 20, $50.8M)
  Ricks David A [Director|] form 4: 10,000 sh, $1.945M, price 194.51..194.51, dates 2026-06-25..2026-06-25, 1 filings
     2026-06-25 4 0000796343-26-000118 10000.0 194.51 A D 10b5-1=0 Common Stock

### GDDY: 0 code-P rows, total $0.00M; (code-S rows 46, $13.2M)
```
