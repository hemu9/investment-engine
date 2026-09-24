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

**Explicit sourcing caveat (per CLAUDE.md — do not silently substitute
unverified values as fact):** the 30-ticker list below is this document's
author's best-effort recollection of the DJIA's published membership as of
the stated date, reconstructed from general knowledge rather than fetched
from S&P Dow Jones Indices' own historical constituent records (this task
has no network/browsing access and none was used). **Before any real
document is acquired against this corpus (a later, separate task), the
list below MUST be independently verified against S&P Dow Jones Indices'
own authoritative historical membership publication.** If verification
finds any discrepancy, the correction must be applied to the universe
*before* re-running the selection algorithm in §3 (a corrected universe
is a new corpus version per §9, not a silent edit of this one).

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
