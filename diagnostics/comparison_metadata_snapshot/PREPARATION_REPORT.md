# Metadata and Snapshot Slice: Offline Preparation Report

**Status: SYNTHETIC PREPARATION ONLY** (owner decision D9, 2026-10-31). The design is [proposal Revision 3](../../docs/COMPARISON_METADATA_SNAPSHOT_SLICE_PROPOSAL.md).
- **Not authorized and not done:** collection, analysis of real issuer facts (including reused responses), credentials or a User-Agent contact.
- **Pending:** D7 and D10. Full phase P remains incomplete. **Gates: all unchanged.**

## Files

| File | Role |
|---|---|
| `harness.py` | The research harness: A1 upper-bound availability, row classification, SN-C selection, the two-pass final rule, the protocol §6.1 metadata algorithm with the step-1 cap, the ledger and fail-closed accounting, R1 reuse verification, the per-case report. No transport of its own; no disk writes |
| `fixtures.py` | Synthetic cases (invented CIKs, accessions, values and dates) with **hand-stated expected results** |
| `checks.py` | Blocks the network, runs every check and six negative controls, prints the record |
| `output.txt` | The recorded output: 265 expectations, none failing; every negative control caught. Two runs produced byte-identical output |

**Run:** `python3 -I diagnostics/comparison_metadata_snapshot/checks.py`, from the repository root (exit status 0 when everything holds).

**Pinned helpers,** each sha256-checked at import, with a mismatch refused:
- `market_data.decode_sec_json` and `REVENUE_CONCEPTS`;
- `period_identity.fact_value_token` and `classify_elapsed_days` (rule version 2);
- from `workflow_r3.py`: `parse_recent`, `parse_page`, `classify_descriptors`, `page_order`, `parse_date` and `overlaps`.

No production code, dependency, canonical record or authority document is changed.

## What was demonstrated (synthetic inputs only)

- **Availability (A1, upper bound only):**
  - filing dates of 2026-09-29 and 2026-09-30 give visible and unresolved;
  - a date after T is never labelled published after T;
  - differing dates within one accession, across pages, or between `filed` and a listing are conflicts.
- **Row classification:**
  - a missing start, an unparseable end, or a start after the end is `DURATION_UNKNOWN` and blocks; an unparseable end is unplaceable;
  - a known quarter with a refused value, no accession and unresolved availability is `OUTSIDE_DEFINITION`, with all three reasons kept;
  - a 400-day span is outside the definition;
  - a NaN or missing annual value blocks;
  - a 370-day span counts for selection.
- **Selection boundaries:**
  - a newer row filed 2026-09-30 blocks an older date; filed 2026-09-29, it is selected;
  - a blocker at C does not prevent E = C;
  - a newer known non-annual row with defects does not block;
  - a failed second concept (three 503s, a malformed body, or a mismatched tag) gives only a provisional candidate;
  - two recorded 404s, or only non-annual rows, give the bounded `NO_VISIBLE_ANNUAL_REVENUE`.
- **Two passes:**
  - **S02, S03:** an E older than the step-1 window: confirmed when the late page agrees, unresolved (`LATE_EVIDENCE_CHANGE`) when it disagrees;
  - **S04:** a late conflict across the cutoff with no other support: unresolved, with the older date provisional only;
  - **S05:** the same conflict with another supporting accession: E kept, the conflicting row retained as a blocker at E;
  - **S06:** the reverse direction across the cutoff: unresolved;
  - **S07:** a late resolution moves E later (`LATE_RESOLUTION`);
  - **S08, S09:** absent W: no step-2 request, no Q(W), notion (a) `NOT_ASSESSED_PREREQUISITE: NO_WINDOW`, and `NO_VISIBLE` preserved;
  - the defensive order check refuses E_f < W.
- **Metadata:**
  - **S13, S14:** the step-1 cap names its six or eight `CAP` pages, step 2 retrieves six, and the remaining two stay `CAP` in notion (a);
  - **S16:** an unusable descriptor is reported by position, and competing primary-document bindings are preserved;
  - **S17:** an unparseable recent block leaves notion (a) incomplete.
- **Retries, pacing and limits:**
  - retries only after 503, 429, a timeout or a connection failure, with backoff of 2 s and 4 s and three attempts;
  - 403 and malformed bodies are final after one attempt;
  - request starts are at least 0.2 s apart;
  - per-case and aggregate request limits, per-case and aggregate byte thresholds (the per-case one with its single in-flight overshoot checked), and the elapsed threshold;
  - phase-by-phase census order is asserted.
- **Restart, failing closed:**
  - after an interruption, unknown bytes and elapsed time stop all new requests (`STOPPED: ACCOUNTING_UNKNOWN`), and the interrupted attempt is counted;
  - after a clean stop, an item with one failed attempt receives exactly two more;
  - a final item is not re-requested, and a stored but unsettled body is not re-requested;
  - a limit stop makes no request under the same authorization;
  - the step-1 plan and caps are identical across sessions;
  - the raw store refuses to overwrite.
- **Reuse (manifest-only):**
  - two recorded 404s are verified without body files;
  - reused bodies make no request;
  - each of these is refused and never replaced by a fresh response: a differing entry, a changed manifest, a body-hash mismatch, a missing file, an incomplete body record, and a path outside the root;
  - a reused page consumes the step-1 cap.
- **Negative controls, each caught:**
  - NC1, a selector that drops newer blockers;
  - NC2, accounting that resets totals on restart;
  - NC3, a missing start treated as non-annual;
  - NC4, a 404 required to have a body file;
  - NC5, unknown bytes or elapsed time treated as zero;
  - NC6, U(D) > T treated as publication after T.
- **Report:** no eligibility, classification, `PASS`/`FAIL` or absence wording. K(E, T) is unestablished, and the snapshot not validated, on every case.

## Implementation choices needing owner review

None changes an approved decision. Each fills a detail the proposal does not fix.
1. **`start` after `end`** is treated as `DURATION_UNKNOWN` (blocking), not as non-annual.
2. **`LISTING_ONLY`:** a row without `filed` whose accession is listed takes its date from the listing.
3. **A row without an accession** is assessed on its own `filed` only and never supports E.
4. **U_s:** listings disagreeing on filing date or form for one accession are left out of U_s membership and reported as conflicts. A differing `primaryDocument` alone does not affect membership; it is preserved as a binding conflict.
5. **Fresh responses:** a fresh 404 for a submissions record or page is `UNAVAILABLE` without retry. Only a companyconcept 404 means no such concept.
6. **Step-1 cap is positional:** the first 20 in-window pages in protocol order form the plan, even if a limit blocks some of them. An unattempted page in Q(W) is eligible in step 2.
7. **Backoff** runs from the item's last attempt end in any session.
8. **A reused entry recording no body with a status other than 200 or 404** is treated as `UNAVAILABLE`.

## What remains untested

- **Any real response.** Real submissions, archive-page and companyconcept shapes have not been parsed by the harness. The parser's shape checks (CIK token, tag, `units` arrays) are tested only on synthetic bodies.
- **A network transport.** None exists. Real pacing, timeouts, HTTP status mapping and the declared User-Agent (D7) are untested.
- **Durability.** The ledger and raw store are in memory. File-backed `ledger.jsonl` with flush-before-send ordering, temporary-name promotion, `partial/` handling and `<run_id>` directories are not implemented. The accounting rules are tested, but crash ordering on disk is not.
- **Real reuse.** Only the s0b3 manifest file's hash (`e176e231…`) is checked. Its entries are not read, the R1 frozen entry list is not built, and no reused body is hash-verified.
- **Run artifacts:** writers for `preregistration.json`, `manifest.json`, `facts.jsonl` and the run `report.md` are not implemented.
- **The approved limits at full scale:** limit mechanisms are exercised with small overrides; the approved D6 values are checked as constants only.
- **VR-E, headers and engine ingestion:** not implemented, by decision D4.

## Needed before D10 could be authorized

**Artifacts to review:**
1. Proposal Revision 3 (commit `4037fb5`), including the implementation choices above.
2. This preparation commit: `harness.py`, `fixtures.py`, `checks.py`, `output.txt` and this report.

**Not yet existing:**
1. **A preregistration record:**
   - the commit and file hashes;
   - T and the census CIKs in order;
   - the D6 configuration;
   - the frozen s0b3 manifest hash and the exact reused entries for each case.
2. **A real transport adapter** with the declared User-Agent (D7), and its own offline tests.
3. **The durable ledger and raw store,** with crash-ordering tests.
4. **The run-artifact writers.**
5. **A hash-only verification of the reused s0b3 bodies** against the frozen entries. That is permitted, but not done.
6. **The D7 contact, and the D10 authorization itself.**
