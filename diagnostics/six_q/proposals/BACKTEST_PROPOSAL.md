# PROPOSAL: test whether the six-question screen adds value, using point-in-time history

**Status: PROPOSED — UNAPPROVED.** Written 2026-11-10 by Claude at the owner's prompt: "let's keep going until the reset. think of something useful. be creative".

This is evaluation methodology, which `CLAUDE.md` puts under change control. **Nothing here is authorised:**
- no data is to be fetched for it;
- no code is to be run;
- no result is to be produced

until the owner approves the decisions in §8, or an approved Method Change RFC adopts them. Phase 0 §11 delegates valuation rules for research passes, not evaluation methodology. Every output stays `SHADOW_ONLY`.

## 1. The problem

Since 2026-11-09 the six-question screen (SQ-1 to SQ-3, UW-1, UW-2 and BS-1) has produced shortlists: "price needs common growth", "lopsided on price" and "survives both stress tests". Nobody knows whether companies passing these filters went on to do better than those that didn't.

`CLAUDE.md` asks that the engine "store enough information to reproduce historical decisions and evaluate whether the process actually added value", and warns against look-ahead and survivorship bias. Today's evidence for the screen consists of:
- its internal logic;
- two independent reviews, which found errors;
- spot checks, which found more (OPEN_DEFECTS D1–D10).

There is no outcome evidence.

## 2. The proposed test

Rebuild the screen as it would have run on several past dates, using only information public on each date. Then compare what happened next.

### 2.1 Point-in-time semantics: `RESEARCH_AS_OF(T)` (data_model.md §2.1)

| Input | As of T |
|---|---|
| Financial facts | Only XBRL facts whose `filed` date is on or before T (companyfacts carries `filed` per fact). When a later filing restates a value, the value filed first, before T, is used, never the restatement |
| Filings list | Only 10-K and 10-Q filings dated on or before T |
| Price | The first daily close on or after T + 1 trading day, so the screen could not have traded on T's close |
| Base rates | The Base Rate Book (2016) is used for every T after 2016. Before 2017 the test does not run |
| Inflation deflator | BLS CPI values published by T |

### 2.2 Universe without survivorship bias

Today's universe (the brief's 144, the AI set and the blind spots) is a **survivor** list: companies that failed, were acquired or shrank away are missing. Running the test on it would flatter the screen.

**Proposed universe for each T.** Every SEC filer that, as of T:
- reported revenue in the XBRL **frames** API (`data.sec.gov/api/xbrl/frames/us-gaap/Revenues/USD/CY{year}.json` and the `RevenueFromContractWithCustomer…` equivalent); frames list every filer that tagged the concept for the period, including companies later delisted;
- falls within a size band, for example 2015-dollar revenue of $500M or more;
- is not a financial company (SIC 6000–6999) and is not on the excluded list.

Companies that later disappeared stay in. Their outcome is their last price, or the deal price where one is recorded.

### 2.3 Test dates

Five annual dates are proposed: T = 2017-11-10, 2018-11-09, 2019-11-08, 2020-11-10 and 2021-11-10. Each has at least five years of outcome by now, except 2021, which has nearly five.

The windows overlap, so the dates are **not independent samples**. This is stated up front, not corrected away.

### 2.4 Outcome

The 5-year total return from T, against the S&P 500 total-return index (`^SP500TR`) over the same window. A shorter 3-year return is shown as a secondary figure.

For companies that delisted: the last available price, or a recorded cash or deal value. Where neither is available, the company is shown as **unknown**, never dropped.

### 2.5 Groups compared at each T

The screen's own outputs at T, unchanged:
1. Q1 green on both bases, against the rest.
2. "Lopsided on price", against green but not lopsided, and against not green.
3. "Survives both stress tests" (S2 positive), against lopsided only.
4. Each of the SQ-3 "not screened out" questions, one at a time, to see which question carries any signal.

### 2.6 What is reported

For each group and date:
- the number of companies;
- the median and the spread of 5-year excess returns;
- the share that beat the index;
- the worst outcomes, including total losses.

There is **no p-hacking surface**:
- the groups, dates and outcome are fixed in this proposal before any data is fetched;
- no parameter is tuned;
- nothing is selected after the fact.

## 3. Why this is useful

- It is the only way to learn whether "lopsided on price" means anything beyond arithmetic.
- It tests whether the stress tests filter out the companies that later disappointed. That is the claim implicitly made to the owner when AECOM was dropped and Adobe and GoDaddy were kept.
- A null or negative result is valuable too: it would argue against acting on any shortlist from this screen.

## 4. Required code changes (none made)

| Change | Purpose |
|---|---|
| A `pit_filter(companyfacts, T)` step that keeps each fact's first-filed value on or before T, and a submissions filter, applied before `compute3` | Point-in-time inputs |
| `compute3(…, run_date=T)` | It already takes a run date; check that nothing else reads "today" |
| Universe builder from XBRL frames (§2.2) | Survivorship-free universe |
| Outcome fetcher for adjusted prices, with delisting handling | 5-year returns |
| Fixes for D1 and D10 (date-aligned year-to-date lookup), applied **identically at every T and today** | Otherwise the test would measure a known defect |

## 5. Cost

These are estimates.

| Item | Estimate |
|---|---|
| Frames requests | About 2 concepts × 5 years = 10 SEC requests |
| Companyfacts for the universe | About 600–1,000 companies, but most are shared across dates. This is well above today's SEC cap of 540, so it needs a separate budget decision |
| Prices | One long daily history per company: about 600–1,000 Yahoo requests, also above today's cap of 350. Alternative: a different price source, which needs an owner decision |
| 10-K text | Not needed: the test uses SQ-3 and the UW-1 scenario arithmetic only, not text extraction |

## 6. Alternatives

| Alternative | Trade-off |
|---|---|
| A. Full test as above | Most informative; largest data budget |
| B. Today's 242-company universe only (the brief's 144, the AI set and the blind spots, plus TTAN and AMRC), at past dates | Cheap, but **survivorship-biased**. Results would be labelled "upper bound, survivors only" and could not support a conclusion that the screen works |
| C. One date only (2019-11-08) | Cheaper, but a single market regime |
| D. Do nothing | Keeps acting on untested filters |

## 7. Limitations, stated now

- Five overlapping dates are a small sample. No statistical significance is claimed.
- The Base Rate Book is from 2016. Its distributions describe 1950–2015, not the test period.
- XBRL coverage before about 2011 is thin. That is why the dates start in 2017.
- Free price data is imperfect: adjustment errors are possible, and delisted tickers are often missing.
- Running the test does not validate any current candidate. It evaluates the filter, not the companies.

## 8. Smallest owner decisions

| # | Decision | Options | Claude's recommendation |
|---|---|---|---|
| E-1 | Authorise the evaluation at all | yes / no | yes |
| E-2 | Universe | A (survivorship-free frames) / B (survivors only, labelled) | A; B only as a labelled first look |
| E-3 | Dates | the five in §2.3 / other | the five |
| E-4 | Outcome | 5-year excess total return against `^SP500TR` / other | as proposed |
| E-5 | Data budget | raise the SEC and Yahoo caps, or choose another price source | raise SEC to about 1,600 and decide the price source separately |
| E-6 | Fix D1/D10 inside the test | yes, applied identically at every T / no | yes |
| E-7 | Who reviews the result | an independent reviewer (different model), as in reviews 1 and 2 / none | independent reviewer |

Until E-1 is decided, this file is the only artefact. No data has been fetched for it.
