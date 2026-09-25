# Open-World Discovery — Corpus V1 Preregistration

Status: FROZEN at commit time (see §9). Documentation/governance only — no
production code accompanies this document, and none was written to produce
it (§8 records the one-off, non-shipped computation used to derive the
selection below, for full reproducibility).

Purpose: fix the first real corpus on which we will compare (1) structured
Open-World Discovery V1 against (2) the generic frontier-LLM baseline
(`docs/OPEN_WORLD_DISCOVERY_EVALUATION_DESIGN.md`), before either process's
output on that corpus has been examined. Every selection criterion below was
chosen without reference to what either process — or the real world —
produced for any of these companies. See §7 for the explicit list of
variables this document was written without consulting.

---

## 1. Corpus size and shape

Target: **20 real `EARNINGS_RELEASE` documents** — 10 companies × 2
consecutive reporting periods each.

Transcripts are explicitly out of scope for Corpus V1. Reasons (all fixed
before company/period selection, not post-hoc rationalization):

- Primary-source earnings *releases* (a company's own press release, or the
  equivalent SEC-filed exhibit) are easier to identify and locate
  reproducibly than a transcript, which is often third-party-transcribed
  and inconsistently available.
- `publicly_available_at` is easier to establish precisely for a release
  (dated press release / EDGAR filing timestamp) than for a transcript
  (call time vs. transcript-publication time are two different, easily
  conflated timestamps).
- Avoids transcript licensing/availability from becoming an implicit,
  outcome-correlated selection variable (some companies' transcripts are
  harder to obtain than others, for reasons unrelated to anything this
  evaluation should be measuring).
- 20 documents is large enough to support a first qualitative structured-
  vs-baseline comparison while remaining small enough for a human to
  actually read all of it.

Transcripts may become Corpus V2 after the first evaluation is complete.

---

## 2. Company universe

**Universe: the 30 constituents of the Dow Jones Industrial Average (DJIA)
as of December 31, 2023.**

Rationale for this specific choice:

- The DJIA is a broad, externally specified, publicly published index —
  its membership is not something this project defines or curates.
- Its membership existed, and was fixed, well before the reporting periods
  selected in §4 (the universe only needs to *predate the evaluation
  period*; it does not need to be contemporaneous with it — see below).
- With only 30 constituents, it is small enough to state and check in
  full (unlike the S&P 500's 500 names), which matters because this list
  must be exactly right for the preregistration to be defensible.
- December 31, 2023 falls within the DJIA's long-stable Aug 20, 2020 →
  Feb 26, 2024 composition window (Salesforce, Amgen, and Honeywell
  replaced ExxonMobil, Pfizer, and Raytheon Technologies on Aug 31, 2020;
  the next reshuffle did not occur until Feb 2024, when Amazon replaced
  Walgreens Boots Alliance), which is why this specific date was chosen
  over, say, "the current DJIA."

**Verification (2026-09-24, post-freeze — updates only the status of this
assumption, not the list or the selection):** the historical-boundary claim
above has now been independently checked against contemporaneous reporting
of S&P Dow Jones Indices' own announcements, not recalled from memory alone:

- Effective before market open Aug 31, 2020: Salesforce (CRM) replaced
  Exxon Mobil (XOM), Amgen (AMGN) replaced Pfizer (PFE), Honeywell (HON)
  replaced Raytheon Technologies (RTX) — confirmed via S&P Global's own
  press release and contemporaneous CNBC/Fortune/Washington Post/Axios
  coverage of the announcement.
- Effective Feb 26, 2024: Amazon (AMZN) replaced Walgreens Boots Alliance
  (WBA) — confirmed via contemporaneous CNBC/Bloomberg/CNN/Forbes coverage
  of the announcement.

Both boundaries bracket 2023-12-31, so the pre-Feb-26-2024 roster (i.e.
the roster fixed by the Aug 31, 2020 change, unchanged until Feb 26, 2024)
is confirmed as the correct universe for that date. **The selected-company
list in §4, the replacement order, and every other frozen element of this
document are unchanged by this verification** — this note only resolves
the sourcing caveat that previously flagged the 30-ticker universe as an
unverified recollection.

The universe, alphabetically by ticker (30 names):

| Ticker | Company |
|---|---|
| AAPL | Apple Inc. |
| AMGN | Amgen Inc. |
| AXP | American Express Company |
| BA | The Boeing Company |
| CAT | Caterpillar Inc. |
| CRM | Salesforce, Inc. |
| CSCO | Cisco Systems, Inc. |
| CVX | Chevron Corporation |
| DIS | The Walt Disney Company |
| DOW | Dow Inc. |
| GS | The Goldman Sachs Group, Inc. |
| HD | The Home Depot, Inc. |
| HON | Honeywell International Inc. |
| IBM | International Business Machines Corporation |
| INTC | Intel Corporation |
| JNJ | Johnson & Johnson |
| JPM | JPMorgan Chase & Co. |
| KO | The Coca-Cola Company |
| MCD | McDonald's Corporation |
| MMM | 3M Company |
| MRK | Merck & Co., Inc. |
| MSFT | Microsoft Corporation |
| NKE | NIKE, Inc. |
| PG | The Procter & Gamble Company |
| TRV | The Travelers Companies, Inc. |
| UNH | UnitedHealth Group Incorporated |
| V | Visa Inc. |
| VZ | Verizon Communications Inc. |
| WBA | Walgreens Boots Alliance, Inc. |
| WMT | Walmart Inc. |

---

## 3. Deterministic selection algorithm

Reuses, unmodified, the codebase's existing canonical deterministic
sampling-without-replacement primitive: `simple_random_hash_v1()` in
`src/investment_engine/research_timing/rejected_idea_audit.py` (already
shipped, already tested, already used elsewhere for §81.12-governed
sampling). No new production code was written for this selection — this
document simply invokes the existing function.

Algorithm, exactly as implemented (reproduced here for a self-contained
record; the source in `rejected_idea_audit.py` remains authoritative):

1. Canonicalize the eligible ids (the 30 tickers in §2) by sorting
   ascending as strings.
2. For each id, compute `SHA-256(UTF8(random_seed) + b"|" + UTF8(id))`.
3. Rank ascending by that digest, interpreted as a big-endian unsigned
   integer, tie-broken by ascending candidate id (ties are astronomically
   unlikely with SHA-256 and did not occur here).
4. Take the first `sample_size_target` ids in that order.

Inputs, fixed **before** the algorithm was run and **before** any
selection result was seen:

- `eligible_population_candidate_ids` = the 30 tickers in §2.
- `random_seed` = `"OPEN_WORLD_DISCOVERY_CORPUS_V1"` — the fixed string
  identifying this corpus/document, chosen for legibility, not tuned
  against any outcome (it was the first and only seed tried).
- `sample_size_target` = 10.

This exact invocation is reproducible by anyone with this repository:

```python
from investment_engine.research_timing.rejected_idea_audit import simple_random_hash_v1

simple_random_hash_v1(
    eligible_population_candidate_ids=[  # the 30 tickers in §2, any order
        "AAPL", "AMGN", "AXP", "BA", "CAT", "CRM", "CSCO", "CVX", "DIS", "DOW",
        "GS", "HD", "HON", "IBM", "INTC", "JNJ", "JPM", "KO", "MCD", "MMM",
        "MRK", "MSFT", "NKE", "PG", "TRV", "UNH", "V", "VZ", "WBA", "WMT",
    ],
    random_seed="OPEN_WORLD_DISCOVERY_CORPUS_V1",
    sample_size_target=10,
)
```

This was actually executed (not hand-simulated) against the running
codebase; the result is recorded verbatim in §4.

---

## 4. Selected companies (frozen)

Result of the §3 invocation, in rank order (rank 1 = closest digest to
zero):

| Rank | Ticker | Company |
|---|---|---|
| 1 | UNH | UnitedHealth Group Incorporated |
| 2 | HD | The Home Depot, Inc. |
| 3 | WMT | Walmart Inc. |
| 4 | AMGN | Amgen Inc. |
| 5 | JPM | JPMorgan Chase & Co. |
| 6 | HON | Honeywell International Inc. |
| 7 | DOW | Dow Inc. |
| 8 | JNJ | Johnson & Johnson |
| 9 | MCD | McDonald's Corporation |
| 10 | TRV | The Travelers Companies, Inc. |

**These 10 companies (ranks 1–10) are the selected Corpus V1 universe.**

Ranks 11–30, frozen now as the exact, ordered replacement sequence for
§6's replacement rule (no re-computation permitted if a replacement is
later needed — the next unused company in this pre-existing order is
used, in order):

11 V · 12 CSCO · 13 GS · 14 AAPL · 15 CAT · 16 PG · 17 NKE · 18 INTC ·
19 WBA · 20 BA · 21 KO · 22 VZ · 23 CVX · 24 AXP · 25 MRK · 26 CRM ·
27 MMM · 28 IBM · 29 MSFT · 30 DIS

---

## 5. Reporting period

**Window: each selected company's two most recent consecutive quarterly
(or, where applicable, fiscal Q4/full-year) earnings releases whose public
release date falls between January 1, 2026 and June 15, 2026 inclusive.**

Rationale:

- Fully in the past relative to this document's freeze date (§9).
- Complete: by the freeze date, every DJIA constituent's normal quarterly
  reporting cadence would have produced releases with dates in this
  window (most fiscal-Q4/FY reports land Jan–Feb; most fiscal-Q1 reports
  land Apr–May), so both periods should be locatable for all 10 companies
  without waiting on anything still pending.
- Leaves several months of elapsed time between the reporting periods and
  the freeze date for eventual delayed-outcome evaluation
  (`docs/OPEN_WORLD_DISCOVERY_EVALUATION_DESIGN.md`'s Layer B), while
  still being recent enough that source language reflects current
  markets/technology.
- The window is defined purely by calendar date, independent of which
  companies were selected and independent of anything that happened at
  any of them — it was fixed using the same discipline as §2/§3: chosen
  before inspecting any company's actual filing calendar or content.

A company whose fiscal calendar puts its two most recent qualifying
releases outside this window (e.g., an off-cycle fiscal year) is handled
under §6's exclusion/replacement rule — not by silently widening the
window for that one company.

---

## 6. Document rule, inclusion, exclusion, replacement

**Document rule.** For each of the 10 selected companies, include exactly
the two qualifying primary-source earnings releases belonging to the two
reporting periods in §5. Preferred source hierarchy, in order:

1. The company's own investor-relations primary release (its own press
   release announcing the results).
2. The equivalent SEC-filed earnings-release exhibit (e.g., an Exhibit
   99.1 to a Form 8-K) when the IR release itself is unavailable or its
   primary-source status is in doubt.

Rewritten news coverage is never used when a primary release under either
tier can be located.

**Required PIT metadata** (per document, using the fields the importer in
`src/investment_engine/point_in_time/corpus_import.py` already requires —
no new fields, no relaxation of existing ones):

- `document_version_id`
- `source_type` (`EARNINGS_RELEASE`)
- `source_locator`
- `publicly_available_at` — established from the source itself (the
  release's own dateline, the EDGAR filing timestamp, or equivalent);
  **never** inferred from a local file's filesystem timestamp
  (`corpus_import.py` already enforces this at import time — a manifest
  entry missing it is rejected outright, not defaulted).
- `retrieved_at`
- `document_path`
- company/security identity, where known (`company_id`/`security_id`)

**Inclusion.** A document is included when: it is a qualifying earnings
release for one of the §4 companies and one of the §5 periods; primary-
source text can be obtained; `publicly_available_at` can be established
from the source; and its identity/version can be represented correctly
(a single, unambiguous `document_version_id`).

**Exclusion.** A document/company may be excluded only for prospective
data-quality reasons:

- the primary release cannot be located under either source tier;
- a publication timestamp sufficient to establish `publicly_available_at`
  cannot be established;
- the document is inaccessible or corrupt;
- version identity cannot be resolved unambiguously.

Every exclusion must be recorded (company, period, reason) at the time it
occurs, in whatever document records the actual acquisition run (a later,
separate task — not this one).

**Replacement.** A company may never be silently swapped for a more
"interesting" one. If a company from §4 must be excluded, its replacement
is the next unused ticker in the §4 rank-11-onward sequence — i.e., the
first exclusion is replaced by V, the second by CSCO, and so on, in that
fixed order. No re-running of §3's algorithm, no discretionary
substitution.

---

## 7. Strictly forbidden selection variables

None of the following were inspected or used, at any point, in selecting
the universe, the algorithm, the seed, the 10 companies, or the reporting
period above:

- later stock return, for any of these companies or any excluded one;
- subsequent earnings performance beyond the selected periods;
- later analyst commentary;
- whether a major product launch occurred;
- whether AI/agent/data-center themes appear in any of these companies'
  disclosures;
- whether any of these companies is a known successful or failed
  investment;
- whether Meta-Muse-like behavior (the failure mode motivating Open-World
  Discovery — `docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md`) is present in any
  candidate;
- Open-World Discovery's output on any candidate;
- the frontier-LLM baseline's output on any candidate.

This document was written, and the §3 computation run, before any
document belonging to this corpus was acquired, read, or processed by
either evaluated process.

---

## 8. Meta Muse

Meta Muse is explicitly **not** a corpus-selection criterion and was not
consulted in producing §2–§6. It is not among the 10 selected companies,
nor is that a coincidence being corrected for — the deterministic
procedure was run once, on the universe in §2, and its output was
accepted as-is regardless of which companies it produced (this is the
entire point of preregistering it).

Meta Muse remains available for a **separate**, explicitly-labeled
retrospective sanity/adversarial case in a future evaluation round, kept
distinct from Corpus V1's controlled comparison. It would only ever enter
Corpus V1 itself if this same deterministic procedure, applied to a
future corpus version's universe, happened to select it independently.

---

## 9. Freeze

As of this document's commit, the following are frozen and must not
change after any extraction output (structured or baseline) is examined:

- the company universe (§2, 30 DJIA tickers as of 2023-12-31);
- the selection algorithm, seed, and sample size (§3);
- the selected 10 companies and the full rank-11–30 replacement sequence
  (§4);
- the reporting-period window (§5);
- the document rule, required PIT metadata, and inclusion/exclusion/
  replacement rules (§6);
- the forbidden-selection-variables list (§7);
- Meta Muse's non-participation in this corpus (§8).

Any later change to any of the above requires a new corpus version (e.g.
"Corpus V2") and an explicit, recorded reason — never a silent edit of
this document.

---

## 10. Non-goals of this document

This document does not: acquire any real document; run the importer in
`corpus_import.py` against real files; run Open-World Discovery or the
frontier-LLM baseline; examine whether any selected company contains an
"interesting" case; modify any extractor prompt; or verify the §2
universe list against S&P Dow Jones Indices' authoritative records (§2's
caveat records this as a required precondition for the *next*, separate
task, not something performed here).

---

## 11. Frozen document slots (2026-09-24 acquisition freeze)

The following 20 slots were identified via real web search against each
company's investor-relations press-release listing (SEC EDGAR used only
to cross-confirm date/locator where the IR listing was ambiguous), using
**metadata only** — no release body text was opened or read to produce
this table. This table is frozen before any release content is read;
Stage 2 acquisition may only fill in `publicly_available_at` precision
(§11.2) and the actual document text, never change which 20 documents
these are.

### 11.1 Slot table

| # | Company | Ticker | Fiscal period | Release date | Source type | Source locator |
|---|---|---|---|---|---|---|
| 1 | UnitedHealth Group | UNH | FY2025 / Q4 2025 | 2026-01-27 | IR_RELEASE | https://www.unitedhealthgroup.com/newsroom/2026/2026-01-27-uhg-reports-2025-results-and-issues-2026-outlook.html |
| 2 | UnitedHealth Group | UNH | Q1 2026 | 2026-04-21 | IR_RELEASE | https://www.unitedhealthgroup.com/newsroom/2026/2026-04-21-uhg-reports-first-quarter-2026-results.html |
| 3 | The Home Depot | HD | Q4 FY2025 / full fiscal 2025 | 2026-02-24 | IR_RELEASE | https://ir.homedepot.com/news-releases/2026/02-24-2026-110040985 |
| 4 | The Home Depot | HD | Q1 FY2026 | 2026-05-19 | IR_RELEASE | https://ir.homedepot.com/news-releases/2026/05-19-2026-110111934 |
| 5 | Walmart | WMT | Q4 FY2026 / full-year | 2026-02-19 | IR_RELEASE | https://stock.walmart.com/_assets/_76884783b153f93ca6602fd2b2b675fa/walmart/db/938/9972/earnings_release/Earnings+Release+(FY26+Q4).pdf |
| 6 | Walmart | WMT | Q1 FY2027 | 2026-05-21 | IR_RELEASE | https://stock.walmart.com/_assets/_073745ae8c54e2cd48e8e649fea81965/walmart/db/938/9995/earnings_release/Earnings+Release+(FY27+Q1).pdf |
| 7 | Amgen | AMGN | Q4 2025 / full-year 2025 | 2026-02-03 | IR_RELEASE | https://investors.amgen.com/news-releases/news-release-details/amgen-reports-fourth-quarter-and-full-year-2025-financial |
| 8 | Amgen | AMGN | Q1 2026 | 2026-04-30 | IR_RELEASE | https://www.amgen.com/newsroom/press-releases/2026/04/amgen-reports-first-quarter-2026-financial-results |
| 9 | JPMorgan Chase | JPM | Q4 2025 / full-year 2025 | 2026-01-13 | IR_RELEASE | https://jpmorganchaseco.gcs-web.com/news-releases/news-release-details/jpmorganchase-reports-fourth-quarter-and-full-year-2025 |
| 10 | JPMorgan Chase | JPM | Q1 2026 | 2026-04-14 | IR_RELEASE | https://jpmorganchaseco.gcs-web.com/news-releases/news-release-details/jpmorganchase-reports-first-quarter-2026-financial-results |
| 11 | Honeywell International | HON | Q4 2025 / full-year | 2026-01-29 | IR_RELEASE | https://investor.honeywell.com/news-releases/news-release-details/honeywell-reports-fourth-quarter-2025-results-adjusted-sales-and |
| 12 | Honeywell International | HON | Q1 2026 | 2026-04-23 | IR_RELEASE | https://investor.honeywell.com/news-releases/news-release-details/honeywell-reports-first-quarter-results-and-reaffirms-2026 |
| 13 | Dow Inc. | DOW | Q4 2025 / full-year | 2026-01-29 | IR_RELEASE | https://investors.dow.com/en/news/news-details/2026/Dow-reports-fourth-quarter-2025-results/default.aspx |
| 14 | Dow Inc. | DOW | Q1 2026 | 2026-04-23 | IR_RELEASE | https://investors.dow.com/en/news/news-details/2026/Dow-reports-first-quarter-2026-results/default.aspx |
| 15 | Johnson & Johnson | JNJ | Q4 2025 / full-year | 2026-01-21 | IR_RELEASE | https://www.investor.jnj.com/investor-news/news-details/2026/Johnson--Johnson-reports-Q4-and-Full-Year-2025-results/default.aspx |
| 16 | Johnson & Johnson | JNJ | Q1 2026 | 2026-04-14 | IR_RELEASE | https://www.jnj.com/media-center/press-releases/johnson-johnson-reports-q1-2026-results-raises-2026-outlook |
| 17 | McDonald's | MCD | Q4 2025 / full-year 2025 | 2026-02-11 | IR_RELEASE | https://mcdonalds.mediaroom.com/2026-02-11-McDONALDS-REPORTS-FOURTH-QUARTER-AND-FULL-YEAR-2025-RESULTS |
| 18 | McDonald's | MCD | Q1 2026 | 2026-05-07 | IR_RELEASE | https://corporate.mcdonalds.com/content/mcdonalds/corpmcd/our-stories/article/Q1-2026-results.html |
| 19 | The Travelers Companies | TRV | Q4 2025 / full-year | 2026-01-21 | IR_RELEASE | https://investor.travelers.com/newsroom/press-releases/news-details/2026/Travelers-Reports-Excellent-Fourth-Quarter-and-Full-Year-Results/default.aspx |
| 20 | The Travelers Companies | TRV | Q1 2026 | 2026-04-16 | IR_RELEASE | https://investor.travelers.com/newsroom/press-releases/news-details/2026/Travelers-Reports-Excellent-First-Quarter-Results/default.aspx |

All 20 companies had exactly two qualifying releases in the frozen window
with no gaps — **the §6 replacement procedure was not invoked for any
company.**

### 11.2 `publicly_available_at` precision — not yet finalized

Per the corpus-import design's rule (never infer from file/retrieval
time) and this task's own instruction not to fabricate clock-time
precision: the dates above come from IR press-release listing pages and
search snippets, not from each release's own dateline. Some carry a
partial time signal from secondary listing text (e.g. JPM "~7:00 a.m.
ET", WMT "7:00 a.m. Central" / "6:00 a.m. CDT", HON/DOW "before market
open", AMGN/UNH-Q1 "after close of U.S. markets"); most carry no time
signal at all yet. Investigation confirmed the codebase's only precedent
for a "date-only" temporal convention (`MethodologyVersion.effective_at_
precision = DATE_ONLY`, normalized to `00:00:00 UTC`) governs *governance
effective-time*, not *market-information availability* — the design docs
(`docs/METHODOLOGY_VERSIONS_DESIGN.md` §7, `docs/PHASE_7_RESEARCH_TIMING_
AND_REJECTED_IDEA_AUDIT_DESIGN.md`) explicitly warn against conflating
the two, and the shipped `SourceDocument`/`CorpusDocumentEntry` schema has
no precision field at all — only a single required exact timestamp. That
convention is therefore **not reused here.**

`publicly_available_at` for each of the 20 slots will be finalized during
Stage 2 acquisition from each release's own stated dateline (the primary
source itself, per the document rule in §6) — not from this table's
listing-derived dates/times. Any slot whose own primary source states no
time at all will be flagged as a data-quality question at that point
rather than defaulted to midnight or any other invented value.

### 11.3 Flagged discrepancies (carried forward, not silently resolved)

- **TRV (slots 19–20):** secondary source URLs (BusinessWire mirrors)
  embedded dates of 2026-01-19 and 2026-04-14 respectively, one and two
  days earlier than the SEC EDGAR 8-K filing-index dates used above
  (2026-01-21 and 2026-04-16). The EDGAR filing date was preferred as the
  more authoritative source for this table, but neither date has yet been
  cross-checked against the release's own dateline — Stage 2 acquisition
  must resolve this from the primary source directly and record whichever
  date the release itself states, updating this table with a recorded
  reason if it differs from either date shown above.
- **Incidental content exposure during Stage 1 search:** for UNH, WMT,
  and JNJ, at least one WebSearch call returned an engine-generated result
  summary containing a small number of substantive figures (e.g. revenue/
  EPS/comp-sales figures, one CEO-quote fragment) incidental to a
  date-confirmation query, not requested or analyzed. This did not
  influence slot selection (all 20 slots were already determined by the
  frozen §2–§6 rules before any search ran) and is disclosed here for
  transparency rather than treated as a selection-integrity problem.
