# MG-1: what would have to go right (ServiceTitan, TTAN). Plan, frozen before the comparison data is read

**Authority.** On 2026-11-16 the owner asked: "What would have to go right for owner cash to grow fast enough to justify the price, and what could stop it? Let's answer this for ServiceTitan." `SHADOW_ONLY`. This is not a recommendation, not a buy, sell or short call, and not a `VALIDATED_ASYMMETRY` classification.

**What has been seen already.** ServiceTitan's own figures have been seen: the UW-B run `uwb/runs/TTAN_2026-11-15.json`, `ttan/TTAN_RESULTS.md`, the FY2026 10-K and the 8-K of 2026-09-08. The comparison data in R4 and R5 (other software companies' facts in the 2026-11-16 bulk archive) has not been read for this question. These rules are fixed before it is read.

**Data.** No new requests. The inputs are:
- files already on disk;
- the bulk archives of 2026-11-16, read in memory through `eff1/bulk.py`'s `_zip` (nothing is extracted, nothing is logged);
- the Base Rate Book table (`base_rates_sales_growth.json`).

Excluded companies are skipped before their facts are read.

## Rules

**R1. Target.** "Justify the price" keeps UW-B's existing convention (`price_requires`). It means a 10% yearly return over 10 years from today's market value, with exit at 20× year-10 owner cash and interim cash ignored. So the year-10 owner cash needed is N = MV × 1.1^10 / 20.
- MV is the UW-B run's $7.9193B (close $82.61, 2026-11-13).
- Owner cash = operating cash flow − capex (PP&E plus capitalised software) − stock-based compensation. The stock pay is charged as a cost, so future dilution is not counted a second time.
- N moves in proportion to the price. One line also shows N at 8% and 12% yearly returns.

**R2. Paths.** Revenue starts at the TTM $1,064.73M. For each yearly growth rate g in {UW-1 base 8.48%, UW-1 bull 12.47%, 15%, 20%, 24.5% (FY2026 growth)}, the owner-cash margin needed in year 10 is m = N / (R0 × (1+g)^10).

**R3. Growth reality check (base rates).** Uses TTAN's size class (`Sales: $700-1,250 Mn`) and the Base Rate Book 10-year distribution, via `sixq.tail`.
- Each g is turned into a real rate as (1+g)/1.025 − 1, UW-1's inflation assumption.
- Reported: the share of 10-year observations that reached at least that real growth. The book's counts are rolling windows, not distinct companies; that is stated.

**R4. Margin reality check (where software companies end up).** The population is companies in the 2026-11-16 bulk archives that meet all of these:
- SIC 7370–7374;
- latest annual report a 10-K;
- a fiscal year ending on or after 2025-06-01;
- revenue for that fiscal year between $2B and $15B, as first reported in that 10-K (`sixq.annual_series`; revenue concepts `bt1.REV_CONCEPTS`).

For each company, from the same 10-K's annual facts:
- owner-cash margin = (OCF − PaymentsToAcquirePropertyPlantAndEquipment − PaymentsToDevelopSoftware − ShareBasedCompensation) / revenue;
- also cash before stock pay (OCF − capex) / revenue, and stock pay / revenue.

Rules for missing facts:
- A missing capex concept counts as 0 and is flagged.
- A company missing OCF or ShareBasedCompensation is listed as "not computable", not dropped silently.

Reported: n, the quartiles and the maximum of each margin, and how many companies reach each R2 margin. **Known bias:** these are survivors that reached $2B+, so they flatter the odds.

**R5. Look-alikes, then and now (history).** The cohort is companies with SIC 7370–7374 in the archives that, for some fiscal year ending between 2014-01-01 and 2016-12-31, meet all of these:
- that year's revenue was $0.5B–$2.0B (nominal);
- revenue growth over the prior fiscal year was at least 15%;
- owner-cash margin, as in R4, was below 0. A company missing SBC or OCF that year is not in the cohort.

Each company is taken at its first qualifying year (the base year). The outcome is read from its latest 10-K fiscal year in the archive:
- **still reporting:** latest fiscal year ending on or after 2025-01-01;
- **stopped reporting:** acquired, taken private, failed or other. The archive does not tell these apart, and the owner outcome is unknown, not assumed.

For each company still reporting:
- revenue CAGR from the base year to the latest year;
- latest owner-cash margin;
- a scaled score, S = latest margin × (1+CAGR)^10. "Reached ServiceTitan's bar" means S ≥ N / R0, the same requirement R2 puts on ServiceTitan, read off a look-alike's actual decade.

Every cohort member is listed by name. Selection uses only base-year data, so the cohort is not picked by outcome. The stopped companies are the survivorship gap, and they are reported as a count.

**R6. ServiceTitan's own drivers (facts on disk, displayed, no new rules).**
- Revenue growth: by fiscal year, H1 FY2027, and Q2 FY2027.
- GTV and its growth; platform revenue as a share of annualised GTV.
- Net dollar retention (">110%").
- The subscription and usage split.
- Active Customers.
- Cash before stock pay and SBC as shares of revenue, FY2023 to TTM.
- FY2027 guidance.

**R7. What could stop it (reading, labelled judgment).** Each item cites a filed fact or a number from R3–R6; nothing is unsourced. This is a reading, not a computation.

**Outputs.**
- `mg1/mg1.py` and `mg1/mg1_output.json`;
- `mg1/MG1_RESULTS.md`;
- an owner page, published privately and linked in the catalog.

Anything added after the results are seen is labelled POST HOC.
