# Open-World Discovery — Corpus V1 Import Results

Records the outcome of Stages 2–3 (real document acquisition and corpus
import) against the frozen slots in
`docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_PREREGISTRATION.md` §11. Metadata
only — the actual 20 press-release texts are copyrighted third-party
content and are kept locally at `data/corpus_v1/` (git-ignored), never
committed. This document, the manifest hash, and the JSONL repository
files it can reproduce are the durable, reviewable record.

---

## 1. Acquisition method (Stage 2)

Every §11 slot's investor-relations (IR) URL was fetched directly via
HTTP (not through an LLM-mediated fetch tool, so no summarization/editing
of source text could occur), then converted to plain text with a
purpose-built, deterministic, non-semantic HTML-to-text parser (tag
stripping + entity decoding + block-boundary newlines only — no LLM
involved). This parser is acquisition plumbing, not a repository
addition, and was not committed to `src/`.

**Practical finding:** most corporate IR "news release" pages are
JavaScript-rendered single-page applications — a direct HTTP fetch
returns an empty or near-empty page shell (the real content loads via a
client-side API call a plain HTTP client never makes), and several IR
domains additionally return HTTP 403 to non-browser clients. Per the
preregistered source hierarchy ("if the company IR release cannot be
reliably obtained" → SEC-filed exhibit), this was resolved per-document
as follows, decided only from a completeness check of what was actually
fetched (never from a stock-return/outcome variable):

- **IR_RELEASE used (6 of 20):** HD (both periods), AMGN Q1 2026, MCD
  Q4/FY2025, TRV (both periods). Each fetched IR page was confirmed
  complete — it contains the full financial tables and ends in the
  release's own real signoff (e.g. "SOURCE The Home Depot" / "SOURCE
  McDonald's Corporation"), not a truncated summary.
- **SEC_EXHIBIT used (14 of 20):** UNH (both — the IR page returned only
  a 2-paragraph teaser ending in "Download: ... Including Financial
  Tables," i.e. genuinely incomplete, not merely inconvenient); WMT (both
  — the only located IR locator was a PDF, and no PDF-text extraction
  tool is available in this environment, so SEC's HTML exhibit was used
  directly rather than attempting an unreliable partial fetch); AMGN Q4
  2025, JPM (both), HON (both), DOW (both), JNJ (both), MCD Q1 2026 — IR
  fetch returned HTTP 403 or an empty JS shell for each of these.

In every SEC_EXHIBIT case, the underlying document is the company's own
Exhibit 99.1 (or equivalent) to its Item 2.02 Form 8-K — the same primary
release text furnished to the SEC, not a secondary/rewritten source.

## 2. `publicly_available_at` resolution

Every one of the 20 filings' exact SEC EDGAR "Accepted" timestamp
(the moment the exhibit became publicly available on EDGAR, in US/Eastern
local time, DST-aware) was read directly from the filing's own index
page and used as `publicly_available_at` — for both the SEC_EXHIBIT and
the IR_RELEASE documents. This is a deliberate, disclosed choice: an
earnings release is subject to Reg FD's simultaneous-disclosure
requirement, so the IR posting and the 8-K furnishing represent the same
real-world disclosure event; EDGAR's Accepted timestamp is the only one
of the two with second-level, independently-verifiable precision, so it
was used uniformly rather than mixing precision levels across documents.
No time was invented for any document — §11.2's flag ("do not fabricate
a date-only time") is resolved this way, not by defaulting to midnight.

This also finally resolves the §11.3 TRV date discrepancy: EDGAR's own
`filingDate` field (fetched directly from `data.sec.gov/submissions/...`,
not a secondary snippet) is 2026-01-21 and 2026-04-16 for TRV's two
filings — matching the dates already used in §11, not the BusinessWire
URL-slug dates. The discrepancy is resolved in EDGAR's favor because it
is a primary, machine-readable government record, not a secondary
mirror's own URL-naming convention.

## 3. Corpus identity and counts (Stage 3)

- **`corpus_id`:** `OPEN_WORLD_DISCOVERY_CORPUS_V1`
- **`manifest_hash`:** `0cc0253ac1c53c5eda906f020e75e2d262fa5de550ef2a48effb5ead1ddeac4e`
- **Expected slots:** 20 (per §11)
- **Imported:** 20 / 20 — **0 exclusions, 0 replacements.** The §6
  replacement procedure was not invoked.
- **Total `SourceDocument` rows:** 20
- **Total `SourceChunk` rows:** 413
- **Exact public-date range:** 2026-01-13T06:41:09-05:00 (JPM Q4/FY2025,
  earliest) through 2026-05-21T06:59:53-04:00 (WMT Q1 FY2027, latest)

Imported via the real, shipped `import_corpus()`
(`src/investment_engine/point_in_time/corpus_import.py`) into a real
`JsonlSourceDocumentRepository` / `JsonlSourceChunkRepository` pair
(`data/corpus_v1/documents.jsonl` / `chunks.jsonl`, git-ignored) — no new
production code was written; only the acquisition scripting described in
§1 (kept outside the repository, in the session scratchpad) and this
manifest.

### 3.1 Per-document record

| Document ID | Source type | Company/security ID | `publicly_available_at` | Content hash (truncated) | Chunks |
|---|---|---|---|---|---|
| UNH-Q4FY2025-EARNINGS_RELEASE | SEC_EXHIBIT | UNH | 2026-01-27T06:02:29-05:00 | `8ca2510efe74…` | 22 |
| UNH-Q1FY2026-EARNINGS_RELEASE | SEC_EXHIBIT | UNH | 2026-04-21T06:02:24-04:00 | `7c99fedaa56b…` | 17 |
| HD-Q4FY2025-EARNINGS_RELEASE | IR_RELEASE | HD | 2026-02-24T06:07:18-05:00 | `1dc630ca6d8e…` | 12 |
| HD-Q1FY2026-EARNINGS_RELEASE | IR_RELEASE | HD | 2026-05-19T06:06:14-04:00 | `0dedfddb2d05…` | 10 |
| WMT-Q4FY2026-EARNINGS_RELEASE | SEC_EXHIBIT | WMT | 2026-02-19T06:59:55-05:00 | `850b30c6abae…` | 25 |
| WMT-Q1FY2027-EARNINGS_RELEASE | SEC_EXHIBIT | WMT | 2026-05-21T06:59:53-04:00 | `09b49d45db31…` | 21 |
| AMGN-Q4FY2025-EARNINGS_RELEASE | SEC_EXHIBIT | AMGN | 2026-02-03T16:03:07-05:00 | `266b98f8715c…` | 38 |
| AMGN-Q1FY2026-EARNINGS_RELEASE | IR_RELEASE | AMGN | 2026-04-30T16:03:26-04:00 | `19a117c00cce…` | 30 |
| JPM-Q4FY2025-EARNINGS_RELEASE | SEC_EXHIBIT | JPM | 2026-01-13T06:41:09-05:00 | `4bd4900438cd…` | 15 |
| JPM-Q1FY2026-EARNINGS_RELEASE | SEC_EXHIBIT | JPM | 2026-04-14T06:32:42-04:00 | `18d81db578c6…` | 14 |
| HON-Q4FY2025-EARNINGS_RELEASE | SEC_EXHIBIT | HON | 2026-01-29T06:04:46-05:00 | `682f313a3f23…` | 33 |
| HON-Q1FY2026-EARNINGS_RELEASE | SEC_EXHIBIT | HON | 2026-04-23T06:03:02-04:00 | `de57af2e193d…` | 28 |
| DOW-Q4FY2025-EARNINGS_RELEASE | SEC_EXHIBIT | DOW | 2026-01-29T06:09:25-05:00 | `e6d7c3899055…` | 26 |
| DOW-Q1FY2026-EARNINGS_RELEASE | SEC_EXHIBIT | DOW | 2026-04-23T06:58:21-04:00 | `1e6488c7fc91…` | 18 |
| JNJ-Q4FY2025-EARNINGS_RELEASE | SEC_EXHIBIT | JNJ | 2026-01-21T07:46:18-05:00 | `1dd008f7bb0c…` | 10 |
| JNJ-Q1FY2026-EARNINGS_RELEASE | SEC_EXHIBIT | JNJ | 2026-04-14T07:35:25-04:00 | `6c584f94fb53…` | 8 |
| MCD-Q4FY2025-EARNINGS_RELEASE | IR_RELEASE | MCD | 2026-02-11T16:02:36-05:00 | `51cee2a7813d…` | 10 |
| MCD-Q1FY2026-EARNINGS_RELEASE | SEC_EXHIBIT | MCD | 2026-05-07T07:01:19-04:00 | `3a2e8d1c3feb…` | 6 |
| TRV-Q4FY2025-EARNINGS_RELEASE | IR_RELEASE | TRV | 2026-01-21T06:58:34-05:00 | `39c1b73b1eda…` | 37 |
| TRV-Q1FY2026-EARNINGS_RELEASE | IR_RELEASE | TRV | 2026-04-16T06:58:25-04:00 | `9a35fd23f419…` | 33 |

## 4. Data-quality issues carried forward, not silently resolved

- UNH's IR page is a genuine, disclosed content-completeness failure
  (truncated teaser), distinct from the pure access-blocked failures
  (403/empty shell) affecting most other IR domains — recorded here
  rather than collapsed into one generic "IR unavailable" bucket.
- WMT's only located primary-source locator was a PDF; no PDF-text tool
  exists in this environment, so SEC_EXHIBIT was used from the outset
  rather than risking an unreliable partial extraction from the PDF.
- The TRV BusinessWire-vs-EDGAR date discrepancy flagged in §11.3 is
  resolved in EDGAR's favor (§2 above), using EDGAR's own `filingDate`
  field, not a secondary source.

None of these constitute the exclusion/replacement scenario in §6 — all
20 preregistered slots were successfully filled by a qualifying primary
source.

## 5. Non-goals of this document

Reports acquisition/import outcomes only. No structured Open-World
Discovery or baseline extraction has been run against this corpus as of
this document — that is Stage 4/5, reported separately.
