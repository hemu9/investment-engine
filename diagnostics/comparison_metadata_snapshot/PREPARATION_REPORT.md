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

---

## Correction findings: revision 2 (2026-11-01, synthetic repair only)

**Status.** The owner's review of `18bc155` found five defect groups the revision-1 checks missed. This section records their reproduction and repair. Everything above is unchanged; where it is now inaccurate, that is stated below. D7 and D10 remain pending. No collection, real transport, disk-backed execution or analysis of real issuer facts took place.

### Files added

| File | Role |
|---|---|
| `reproduce_r1.py`, `output_reproduce_r1.txt` | Runs the **unmodified** revision-1 files (sha256-pinned) and reproduces each reported defect: **8 of 8 reproduced** (commit `6275cd5`, before any repair) |
| `harness_r2.py` | The repaired harness. `harness.py` is kept byte-for-byte |
| `harness_r1_to_r2.diff` | The complete revision-1 → revision-2 harness diff, for review |
| `slice_fixtures_r2.py` | A facade over the unmodified `fixtures.py`, with one stated fixture correction, plus new identity, listing and elapsed cases. Named so as not to collide with `comparison_feasibility_pilot/fixtures_r2.py`, which the pinned `workflow_r3` import puts on `sys.path`. Each module asserts that it loaded from this directory |
| `checks_r2.py`, `output_r2.txt` | **427 expectations, none failing; 13 negative controls, each caught on its intended check without an unrelated exception.** Two runs were byte-identical |

The original `harness.py`, `fixtures.py`, `checks.py` and `output.txt` are unmodified. `checks.py` still reproduces `output.txt` byte-for-byte.

### Reproduced defects, and what the repair establishes on synthetic inputs

| # | Defect in revision 1 (reproduced) | Revision 2 | Checks |
|---|---|---|---|
| 1 | The step-2 work list dropped every reused or previously attempted page, so its evidence was never incorporated. S03: verified reuse gave `E_SELECTED 2023-12-31` where fresh delivery gave `SELECTION_UNRESOLVED`; a restart dropped the parsed conflict | Planning, acquisition/reuse, parsing and incorporation are separate. Every planned page with a usable body contributes its listings, whatever its route (fresh, verified reuse, prior session, stored but unsettled). Unavailable, refused, unparseable and missing-body states are preserved, never refetched and never read as empty | D1, D2; **EQ:** for every corrected original scenario (S01–S17), fresh, all-reuse and restart-after-completion give identical selection and metadata results, and all-reuse and restart make no request; PRES; SAFE |
| 2 | The six-page step-2 cap reset across sessions: S14 session 1 attempted pages 21–26, and session 2 requested 27–28 | Step-1 and step-2 plans are frozen in the ledger on first formation and reused in every later session. A recomputed plan that differs is reported (`PLAN_MISMATCH`) and never used | **CAP S14:** after completion, after an interruption at page 23 (pages 21–22 still incorporated, 23–26 `STOPPED`, 27–28 `CAP`), and after a clean stop after page 22 (session 2 requests only 23–26; the result equals one uninterrupted run); SAFE |
| 3 | Limits were checked before pacing and backoff (starts at 0.0 and 2.05 s with a 1 s threshold), and a current-session attempt with `bytes=None` was not unknown | Limits are checked before waiting and again immediately before dispatch. Waiting counts toward elapsed time. An attempt with no end or unknown bytes is unknown in every session, including the current one | **EL1** (crossed during backoff), **EL2** (crossed during pacing), **EL3** (crossed during backoff across a restart), **UNK** (known totals 2 requests and 120 bytes kept beside the unknown) |
| 4 | A submissions record naming another CIK was `PARSED`, and its listing changed E. A null accession beside a string accession crashed `us_list` | The record is bound to the requested CIK. Missing, malformed or mismatched identity is `UNUSABLE_IDENTITY` with its reason, and no listing or descriptor is read from it. Listing fields are validated; malformed ones are retained with their raw values and reasons, and never read as values | ID1–ID7; LS1–LS3 |
| 5 | The report printed only `U_s: 0` while `listing_conflicts` held a 10-K/8-K conflict and notion (a) was `COMPLETE` | The report separates: known U_s members; accessions determined outside U_s by their own listings; unresolved membership, with each conflicting listing and its reasons; unidentified listings; and U_s determination, which is reported apart from metadata completeness. Unresolved membership is never shown as an exclusion or an absence | LS4, LS5; REP |

**Negative controls,** each caught on its intended check, with no exception:
- **NCR1–NCR7** reintroduce the revision-1 defects:
  - the step-2 work list drops pages;
  - the plan is recomputed from not-yet-attempted pages;
  - limits are checked only before waiting;
  - current-session unknowns are ignored;
  - identity is not checked;
  - listing fields are not validated;
  - the revision-1 report form is restored.
- **NC1–NC6** are the revision-1 controls, rerun against revision 2.

### Earlier scenarios under revision 2, and every change explained

- **A. Original expectations on revision 2.** All 265 original hand-stated expectations (`checks.py`, unmodified) hold on revision 2 with the corrected fixtures.
- **B. Revision 1 on the original fixtures versus revision 2 on the corrected fixtures.** For every original scenario (S01–S17, L1–L5), the final outcome and the request ledger (every attempt's URL, attempt number, outcome and bytes) are identical. The report text differs only by the added lines: submissions identity and plan, listing limitations, and the U_s membership breakdown.
- **The fixture correction** (not an algorithm change). The original submissions bodies say `"cik": "synthetic"`, which revision 2 correctly refuses. For the regression runs only that value is replaced, with the case's CIK as a 9-digit zero-padded string (for example `"000000003"`). That is the same length, so every body size, byte threshold and ledger is unchanged. The facade asserts that nothing else changes. `fixtures.py` itself is unmodified.
- **C. The unmodified original fixtures under revision 2.** Every submissions record is `UNUSABLE_IDENTITY (MALFORMED_CIK)`; S17's stays `UNPARSEABLE`. No archive page is requested. Six outcomes therefore change, as hand-stated and checked:
  - **S03 and S04:** the late conflicting listing is never seen, so E is selected on `FILED_ONLY` support;
  - **S07:** the listing that resolved the newer row is never seen, so the selection stays unresolved;
  - **L1 and L4:** with no page requests, the request and elapsed limits are not reached;
  - **L3:** the byte threshold is crossed by a concept instead of a page.

**An observation for the owner, not resolved here.** Under D3 a `FILED_ONLY` row may support selection. When the submissions record is unusable, as in C, every supporting row is `FILED_ONLY`, so no listing cross-check exists at all. The report shows this as notion (a) `INCOMPLETE [RECENT_BLOCK:UNUSABLE_IDENTITY]`, and the support is labelled `FILED_ONLY`. Whether a case with no usable submissions record should still establish E is not decided by this repair.

### Corrections to statements earlier in this report

- **Implementation choice 4** said conflicting listings were "reported as conflicts". In revision 1 they were held internally and **omitted from the human-facing report**, so the uncertainty was hidden. Revision 2 reports them, and makes the U_s decision only when every listing of an accession agrees.
- **Implementation choice 6** ("an unattempted page in Q(W) is eligible in step 2") was the rule that dropped reused and prior-session pages, and it allowed the cap to reset. Revision 2 replaces it with choice R2-1 below.
- **"Restart … the step-1 plan and caps are identical across sessions"** was demonstrated for step 1 only. Step 2 was not frozen, as defect 2 shows.

### Revision-2 implementation choices needing owner review

1. **R2-1 Step-2 candidates:** the Q(W) pages outside the step-1 plan, in protocol order, whatever their delivery route or history. The protocol's "not yet attempted" is read as "not handled by step 1". A step-1 page left at `LIMIT` stays `LIMIT` and is not re-planned in step 2.
2. **R2-2 Supported CIK representations** in a submissions record: a JSON string of 1–10 ASCII digits (leading zeros allowed), or a JSON integer. Booleans, whitespace and other text are `MALFORMED_CIK`. **The real record's representation has not been verified,** because no real record was parsed.
3. **R2-3 Archive pages** carry no CIK. Their binding to the issuer rests on the descriptor named by an identity-checked record.
4. **R2-4 A usable accession** is a non-empty string without leading or trailing whitespace. No SEC accession format is imposed, because the synthetic accessions are not SEC-shaped.
5. **R2-5 A listing with a malformed filing date** neither confirms nor contradicts. Its defect is attached to the accession's rows (`LISTING_DATE_MALFORMED@…`), and a row may then rest on `FILED_ONLY`.
6. **R2-6 Unidentifiable listings** do not affect selection. They make U_s determination `INCOMPLETE`.
7. **R2-7 U_s membership** is determined only when all listings of an accession are well formed and give the same decision. Conflicting listings that agree on it (a 10-K and a 10-K/A on one date) give a determined member, with the conflict still reported.
8. **R2-8 The frozen plan** is the first plan recorded for a case and step in any session. Resuming under a new authorization that names new caps is not implemented.
9. **R2-9 Prior-session bodies** are re-parsed from the raw store:
   - a re-parse that contradicts the recorded state is `PARSE_STATE_MISMATCH`;
   - a missing body is `RAW_BODY_MISSING`;
   - neither is refetched.
10. **R2-10 Waiting** (pacing and backoff) counts toward elapsed time. A request whose wait crosses the threshold is not sent.

### What remains untested after revision 2

- **Everything listed as untested above remains so:**
  - real response shapes;
  - a real transport and the D7 User-Agent;
  - the durable on-disk ledger and raw store, with crash ordering;
  - run-artifact writers;
  - the preregistration record and the frozen R1 entry list;
  - hash verification of the reused s0b3 bodies;
  - the approved limits at full scale.
- **Real CIK representation:** whether real submissions records use a representation R2-2 accepts.
- **Real listing values:** real `reportDate` and `primaryDocument` values, which may be empty strings and are only recorded.
- **Resumption under a new authorization** with different caps or limits.
- **Real concurrency or clock behaviour:** sessions are sequential, and times are simulated, with each session's start time supplied.

### Needed before D10 could be authorized (in addition to the list above)

Owner review of:
- the reproduction (`6275cd5`);
- this repair: `harness_r2.py`, `harness_r1_to_r2.diff`, `slice_fixtures_r2.py`, `checks_r2.py` and `output_r2.txt`;
- choices R2-1 to R2-10;
- the observation on `FILED_ONLY` selection without a usable submissions record.

Any later preparation would build on `harness_r2.py`, not `harness.py`.

---

## Correction findings: revision 3 (2026-11-01, synthetic repair only)

**Status.** The owner reviewed `e13a2b3` and accepted the recorded revision-2 checks **as demonstrations on their tested inputs only**: not general workflow correctness, and not readiness for collection. Two further defects were then reproduced and repaired. Everything above is unchanged. D7 and D10 remain pending. No real transport, durable storage, run-file writer, preregistration execution, collection or real-data analysis took place.

### Files added

| File | Role |
|---|---|
| `reproduce_r2.py`, `output_reproduce_r2.txt` | Runs the **unchanged** revision-2 files (sha256-pinned): **2 of 2 defects reproduced** (commit `78f7180`, before any repair) |
| `harness_r3.py`, `harness_r2_to_r3.diff` | The repaired harness, a copy of `harness_r2.py` with the changes shown in the diff. `harness_r2.py` is kept byte-for-byte |
| `slice_fixtures_r3.py` | New membership and `FILED_ONLY` cases, built on the unmodified `slice_fixtures_r2.py` |
| `checks_r3.py`, `output_r3.txt` | **474 expectations, none failing.** All 13 revision-2 negative controls and 5 new targeted controls are each caught on their intended check, without an unrelated exception. Two runs were byte-identical |

Every revision-1 and revision-2 file is verified byte-for-byte at the start of `checks_r3.py`: code, fixtures, recorded outputs and reproduction artifacts. `checks.py`, `checks_r2.py`, `reproduce_r1.py` and `reproduce_r2.py` each still reproduce their recorded outputs exactly.

### The two defects, and what the repair establishes on synthetic inputs

| # | Revision 2 (reproduced) | Revision 3 | Checks |
|---|---|---|---|
| R3-1 | A 10-Q listing dated 2026-09-30 has U(D) = 2026-10-01T04:59:59Z > T, so its availability is unresolved. Yet `us_membership` recorded it as a **determined non-member**, and the report said `U_s determination: COMPLETE` | A three-valued decision per listing. **Non-member** only when a test definitively fails: a form outside the four, or a filing before E. **Member** only when every test holds, including U(D) ≤ T. Otherwise **unresolved**, with `AVAILABILITY_UNRESOLVED@<date>`. An accession is determined only when every listing gives the same determined decision; agreement never resolves an unresolved predicate. No earliest bound is invented | **M1:** the reproduction case is now unresolved, determination `INCOMPLETE`, metadata enumeration still `COMPLETE`, all verified in the report text. **M2:** visible members (including 2026-09-29), unresolved availability, three kinds of conflicting listings, and determined non-members (an 8-K dated 2026-09-30, and a 10-Q filed before E), all in one case |
| R3-2 | Six clean single-request sessions on corrected S14, each resumed at the previous stop, sent at 0.00, 0.05, 0.10, 0.15, 0.20 and 0.25 s | The latest dispatch recorded in the ledger by an earlier session, for any URL, bounds the next dispatch. Limits are rechecked after the resulting wait | **P1:** the same six sessions now send at 0.0, 0.2, 0.4, 0.6, 0.8 and 1.0 s, one request each in plan order, with a cumulative elapsed time of 1.05 s including waits. **P2:** the resumed pacing wait crosses a 0.15 s threshold, so no request is sent and the page is `LIMIT: ELAPSED`. **P3:** a retry across a restart obeys backoff and pacing (0.0 and 2.05 s). **P4:** after an interruption, accounting stays fail-closed. **P5:** no wait when the spacing has already elapsed |

**The `FILED_ONLY` disposition** (`report_support`):
- **What the report shows:** every established E now has a line stating its support bases. When the submissions record is unusable, that line adds `NO LISTING CROSS-CHECK`, the record's state and reason, and that the selection is bounded: it establishes neither metadata completeness nor a validated snapshot.
- **M3:** an unusable record, with a concept response whose identity holds. E is selected, the line is shown, notion (a) is `INCOMPLETE [RECENT_BLOCK:UNUSABLE_IDENTITY]`, and U_s determination is `INCOMPLETE [ENUMERATION_INCOMPLETE]`.
- **M4:** an unusable record and a concept naming another CIK. The concept is `UNPARSEABLE` and no E is established.
- **M5:** a usable record that does not list the supporting accession. The line shows `FILED_ONLY`, without the unusable-record warning.

**New targeted negative controls,** each caught on its intended check:
- **NCS1:** U(D) > T read as non-membership (the revision-2 rule);
- **NCS2:** listing agreement resolving unresolved availability;
- **NCS3:** pacing not carried across sessions (revision-2 behaviour);
- **NCS4:** limits not rechecked after the carried wait;
- **NCS5:** the `FILED_ONLY` line removed from the report.

### Every changed earlier result or request sequence

- **Single-session runs** cover the corrected originals, the limit, identity, listing and elapsed cases. Exactly one result changes, and no request ledger changes:
  - **S05:** its page-21 listing of `5-C1` is a 10-K dated 2026-10-05, so U(D) > T.
  - Revision 2 called it a determined non-member, with `COMPLETE` determination.
  - Revision 3 leaves it unresolved (`AVAILABILITY_UNRESOLVED@2026-10-05`), with `INCOMPLETE [UNRESOLVED_MEMBERSHIP:1]`.
  - S05's selection (E = 2025-12-31, `CONFIRMED`) and its known members are unchanged.
  - No original hand-stated expectation covered S05's U_s result.
- **Multi-session runs:** only sequences whose resumed session starts within 0.2 s of the previous dispatch change.
  - **The six-session S14 sequence changes as stated** (0.05 s gaps become 0.2 s gaps).
  - **EL3 is unchanged:** its 2 s backoff dominates.
  - **The clean-stop restarts at t0 = 1000 s are unchanged.**
- **Report text:** each established E gains a "selection support at E" line. Its wording avoids repeating "not validated", because the original `checks.py` counts that phrase once per case. The first wording repeated it and failed that unmodified check for S17; it was reworded, and the check was not altered.
- **`CONFLICTING_LISTINGS`** is now attached whenever the listings of an unresolved accession differ. Revision 2 attached it only when two determined decisions disagreed. No earlier fixture result changes from this.

### Dispositions recorded (proposal §9.1)

- **R2-1 accepted as a fixed allocation:** a page allocated to step 1 is not reassigned to step 2 to evade a limit. This is recorded as an allocation rule, **not** as the literal meaning of "not yet attempted".
- **R2-2 to R2-6 and R2-8 to R2-10 accepted** as documented conventions for this bounded harness. Real response shapes, SEC accession validity, historical coverage and durable storage are **not** certified.
- **R2-7 accepted only with the R3-1 availability correction.**
- **`FILED_ONLY` support with an unusable submissions record is permitted for this slice,** provided the concept response passes its identity checks and every other selection requirement holds. The unusable metadata and the missing cross-check must be shown. It establishes only the slice's bounded selection.

### What remains untested after revision 3

- **Everything listed as untested in the revision-1 and revision-2 sections.**
- **Pacing under a new authorization,** or with ledger timestamps from different clocks. Sessions are sequential and their start times are supplied; a real clock is not used.
- **Membership predicates on real listing data,** including real form spellings, which are compared exactly with the four forms.

### Needed before D10 could be authorized (in addition to the lists above)

Owner review of:
- the reproduction (`78f7180`);
- this repair: `harness_r3.py`, `harness_r2_to_r3.diff`, `slice_fixtures_r3.py`, `checks_r3.py` and `output_r3.txt`;
- the S05 change.

Any later preparation would build on `harness_r3.py`.

---

## Revision-3 disposition, and durable storage and recovery preparation (2026-11-01, synthetic only)

### Disposition recorded

The owner accepted the bounded revision-3 repair against `5662cd2`:
- the two reproductions;
- their repairs (R3-1 U_s availability, R3-2 cross-session pacing);
- the `FILED_ONLY` reporting;
- the explained S05 change.

**This accepts demonstrations on the tested synthetic inputs only.** It does not accept general correctness, suitability for real data, or readiness for collection.

The owner then authorized the next offline component: durable research storage and recovery tests, built on `harness_r3.py`. D7 and D10 remain pending.

### Files added

| File | Role |
|---|---|
| `STORAGE_PREPARATION_NOTE.md` | Written and committed **before implementation** (`cfd7b93`): the layout, write ordering, recovery behaviour, every acceptance case with what is recoverable, what stays unknown, whether a request is permitted and which bytes must stay unchanged, and the limits of fault injection |
| `storage.py` | Standard-library adapters, plugging into `harness_r3.Run` through its existing interfaces (no harness change). `DurableLedger` is an append-only, hash-chained JSONL ledger. `DurableRawStore` is a create-only, content-addressed raw store with `partial/` staging and link-based promotion. `open_run` does verification and recovery |
| `storage_driver.py` | One fresh process per session, with the network blocked. It supports injected crash points (`os._exit(77)`), incompatible bindings, an overwrite probe, and negative-control mutants |
| `storage_checks.py`, `output_storage.txt` | **112 expectations, none failing; 7 targeted negative controls, each caught on its intended check without an unrelated exception.** Two runs were byte-identical |

**Preserved byte-for-byte, and verified at start:** every earlier harness revision, fixture, recorded output, reproduction artifact and saved diff, whitespace included. `checks.py` and `checks_r3.py` still reproduce their outputs.

**Unchanged:** selection, membership, availability and budget rules (`harness_r3.py` is used as-is). No integration needed a semantic change.

### Demonstrated (synthetic S14 fixture; temporary roots that mirror the approved layout; each session in a fresh process)

**C0, an uninterrupted durable run:**
- the independent reader finds the ledger intact;
- the 29 request URLs and the dispatch times 0.0, 0.2, …, 5.6 s equal the hand-stated sequence;
- the results equal the original S14 fixture expectations (E 2025-12-31 `CONFIRMED`; step 2 on pages 21–26; `CAP` on 27–28; 29 requests);
- every stored body equals its fixture body and its `attempt_end` hash;
- no partial residue remains.

**Injected failures,** each as stated beforehand in the note (`output_storage.txt` lists every row):

| Case | Failure point | Result after reopening in a fresh process |
|---|---|---|
| 1a | Before an attempt start is recorded | Requests not permitted (session 1 unclosed). No request sent. The recent block and page 1 are recovered from verified bodies |
| 1b | After an attempt start is recorded | As 1a. The interrupted attempt stays unknown: no `attempt_end` invented, no zero bytes |
| 2 | During a partial body write | As 1b. The partial file equals the first half of the fixture body, is preserved, and is never parsed. Page 2 stays `STOPPED` |
| 3 | After promotion, before attempt completion | As 1b. The complete body is present but unreferenced (`UNREFERENCED_RAW`), and is never used |
| 4 | After attempt completion, before the parsed state | Page 2 is settled from the verified stored body with no request. Session 1's elapsed time stays unknown |
| 5 | Before a clean session stop | Every substantive result equals the uninterrupted run. Requests are not permitted |

**Preserved in every crash case:**
- the session-1 ledger bytes, as an unchanged prefix;
- every session-1 file;
- no completion or stop invented for session 1.

**Integrity and binding,** after a completed run. Each is **refused with no byte changed anywhere**:
- **6a, 6b:** a missing or altered referenced body;
- **6c:** a malformed appended line;
- **6d:** a truncated final line;
- **6e:** an edited historical line (`ALTERED_RECORD line 5`, `CHAIN_BROKEN line 6`);
- **6f–6h:** an incompatible configuration, authorization or code pin;
- **6i:** raw files present without a ledger.

**OW:** an existing raw name holding different bytes is refused and left unchanged.

**Clean restarts,** with each process resumed at the previous `session_stop` time read from the ledger file:
- **CR1** (stops every 10 requests: 3 processes of 10, 10 and 9 requests): the request URLs, dispatch times, substantive results, page plans and caps all equal the uninterrupted run. Each plan is recorded once: step 1 in session 1, step 2 in session 3. Pacing is carried across processes.
- **CR2** (a 20-request per-case limit bound into the run; stops every 7 requests: 7, 7, 6): the request sequence, dispatch times and states equal the uninterrupted run under the same limit, ending at `LIMIT: PER_CASE_REQUESTS`. The remaining allowance is respected across processes.

**Negative controls,** each caught on its intended check:
- **NCD1:** an interrupted attempt recovered as zero bytes;
- **NCD2:** a stop time invented for an unclosed session;
- **NCD3:** a partial body promoted into evidence;
- **NCD4:** a truncated ledger tail "repaired";
- **NCD5:** body verification skipped;
- **NCD6:** the binding check skipped;
- **NCD7:** promotion that overwrites an existing raw file.

**Where the assertions come from:**
- an independent ledger reader written in the checks, which recomputes each line's hash, sequence and chain;
- direct file hashes of whole roots;
- the fixture bodies and the original S14 expectations.

The adapter's own report is compared against these, not relied on.

**Paths:** no temporary root is left behind, and the actual run-artifact paths are not created.

### Conventions and observations for owner review

1. **`<run_id>` is the run, not the session.** Proposal §4 and §5.5 do not fix this. All sessions of a run share `raw/<run_id>/`, and sessions are identified in the ledger. This is a convention, not a resolution.
2. **Ledger lines carry `_seq`, `_prev` and `_h`**, so alteration of any line is detected, including the last. A deliberate rewrite that recomputes every hash is not detected; this is integrity checking, not tamper-proofing.
3. **Orphans are reported and preserved, and do not refuse resumption.** That covers unreferenced raw files and `partial/` files, with their sha256 and size. They are not recorded into the ledger: on a refusal nothing may be written, and recording them otherwise is left undecided. Proposal §4 says partial bodies are "hash-recorded"; here the hash appears in the recovery report only.
4. **Any crash leaves an unclosed session,** so its elapsed time is unknown, and every later session under the same authorization makes no request (as revision 2 already required). Case 5 shows that completed work is still fully recoverable. Further collection needs the owner's accounting disposition.
5. **Refusals are total:** a ledger, store or binding defect writes nothing, not even a session record. Resolution needs an owner disposition; none is implemented.
6. **The binding compares** run id, authorization, the full configuration, T, the cases, code pins (`harness_r3.py`, `storage.py` and the helper pins) and input pins (fixture modules and scenario). Real input pins, such as a frozen reuse manifest, belong to the later preregistration component.

### Limits of fault injection, and what remains untested

- **Fault injection is not power-loss proof.** It kills the process with `os._exit` after its system calls have returned. It does **not** simulate:
  - an operating-system crash or power loss that loses `fsync`ed data;
  - reordered or torn writes;
  - `F_FULLFSYNC` (macOS `fsync` does not request it);
  - other filesystems' `link` semantics;
  - network filesystems, or concurrent writers.

  The checks demonstrate the stated ordering and recovery rules on one local filesystem. They are not proof against every filesystem or power-loss failure.
- **Only one scenario (S14) and one case per run are exercised** through the durable path.
- **Real transport, real issuer data, a real preregistration freeze, and the full manifest, facts and report writers** remain untested and unbuilt. The actual run-artifact paths have never been populated.
- **Recovery dispositions** (owner-approved accounting for unknowns, or repair of refused runs) are not implemented.
- **Everything listed as untested in the earlier sections** remains so.

### Needed before D10 could be authorized (in addition to the lists above)

- Owner review of the storage note (`cfd7b93`), `storage.py`, `storage_driver.py`, `storage_checks.py`, `output_storage.txt` and conventions 1–6.
- The still-missing components: the real transport with the D7 contact, the manifest, facts and report writers, and the preregistration record with frozen reuse entries.

---

## Storage correction: revision 2 (2026-11-01, synthetic only)

**Status.** The owner reviewed `5918620`: its 112 checks and 7 negative controls reproduce, but acceptance of the storage component waits on the two defects below. They were reproduced, then repaired in a separately versioned revision.
- **Preserved byte-for-byte:** the first storage component (`storage.py`, `storage_driver.py`, `storage_checks.py`, `output_storage.txt`), the preparation note and every earlier harness artifact.
- **Not done:** no transport, artifact writers, real preregistration, recovery dispositions or real-data processing. D7 and D10 remain pending.

### Files added

| File | Role |
|---|---|
| `reproduce_storage_r1.py`, `output_reproduce_storage_r1.txt` | Runs the unchanged storage component (sha256-pinned) in fresh processes. **3 of 3 defects reproduced** (commit `8c165c4`, before any repair) |
| `storage_r2.py`, `storage_r1_to_r2.diff` | The repaired adapters, a copy of `storage.py` with the changes in the diff |
| `storage_driver_r2.py`, `storage_driver_r1_to_r2.diff` | The repaired driver, which passes the intended session ID to `open_run` and the bound authorization into `harness_r3.Run`. It adds an append-guard probe and four mutants |
| `storage_checks_r2.py`, `output_storage_r2.txt` | **145 expectations, none failing.** All 7 first-version storage controls and 4 new targeted controls are each caught on their intended check, without an unrelated exception. Two runs were byte-identical |

### The defects, reproduced against `5918620`

1. **Reused session identity.**
   - **Interrupted session reused:** after S1 was killed before its 3rd attempt start, reopening with the same default ID S1 reported `permits_requests=False`, yet **27 requests were sent**. The ledger then held two S1 session starts and one S1 stop. The accounting, keyed by session ID, hid the earlier unclosed session. The control reopened as S2 sent none.
   - **Repeated clean sessions:** three clean S1 invocations (a stop after 2 requests each, a 0.5 s elapsed threshold, each starting at the previous stop) dispatched at 0.00, 0.20, 0.25, 0.45, 0.50 and 0.70 s. The repeated ID bypassed both the carried elapsed accounting and the spacing.
2. **Authorization mismatch.** A run bound to `AUTH-SECOND-SYNTHETIC` recorded its session start under `AUTH-SYNTHETIC`, because the driver never passed the bound authorization to the harness.

### The repair, and what it establishes on synthetic inputs

**SR2-1, unique session IDs:**
- **At reopening:** `open_run` refuses a reused ID, of a closed or an interrupted session, before any record or body is written.
- **At the durable session boundary:** `DurableLedger.append` refuses any `session_start` whose ID the run has already used (`SessionBoundaryError`), whatever the caller does.
- **Already recorded:** duplicate session starts in the ledger are detected on reopening and refused as `SESSION_DEFECT`, even when every line hash is valid. Nothing is rewritten.

**SR2-2, authorization:**
- the driver passes the bound authorization explicitly into the harness;
- the ledger refuses a `session_start` with any other authorization;
- recorded mismatches are detected and refused in the same way.

**Results:**

| Case | Result |
|---|---|
| SID1: interrupted-ID reuse | Refused, with every byte and the dispatch record unchanged |
| SID1b: a genuinely new session S2 | Recovers the verified completed work: the recent block and page 1 come from the prior session. No request is sent, unknown consumption stays unknown, and earlier bytes are an unchanged prefix |
| SID1c: reuse of S2 | Also refused |
| SID2: closed-ID reuse | Refused, with bytes unchanged |
| SID2b: continuing under new IDs S2–S4 | Equals the uninterrupted run: dispatch times, URLs, results, page plans recorded once (step 1 in S1, step 2 in S4), and requests per session 2, 10, 10, 7 |
| SID3: the reproduced 0.5 s scenario, with unique IDs | Dispatches at 0.0, 0.2 and 0.4 s only. The wait to 0.6 s would reach the threshold, so page 3 is `LIMIT: ELAPSED`. Reusing S1 or S2 afterwards is refused |
| GUARD: direct appends | A `session_start` with a reused ID, or with another authorization, is refused at the ledger, and no byte changes |
| REC1, REC2 | Crafted duplicate-start and authorization-mismatch lines, carrying valid hashes, are each refused with the defect named, and no byte changes |
| AUTH1: a non-default authorization | Recorded in the binding and in every session (S1–S3). The run equals the uninterrupted one |
| AUTH2: resuming under another authorization | Refused (`INCOMPATIBLE_RUN: authorization`) |

**Negative controls,** each caught on its intended check:
- **NCSR1:** duplicate session ID accepted, with both the open check and the ledger guard off;
- **NCSR2:** recorded duplicates not detected;
- **NCSR3:** authorization not passed to the session, with the guard off;
- **NCSR4:** a recorded authorization mismatch not detected.

### Every changed earlier result

- **The first-version storage suite.** Run unmodified through the revision-2 driver, all 110 of its suite expectations hold, and all 7 of its controls are caught. **No earlier result changes.** Its sessions already used unique IDs and the default authorization. The binding's code pins now name `storage_r2.py` and `storage_driver_r2.py`, so line 0 of a revision-2 ledger differs from a revision-1 ledger; no check compares them.
- **The reproduction scenarios now behave as required:**
  - 1a is refused (SID1);
  - 1b's second invocation is refused, and with unique IDs it sends only three requests (SID3);
  - 2 records the bound authorization (AUTH1).
- **Ledgers written by revision 1 are refused by revision 2.**
  - If a revision-1 ledger contains a reused ID or a mismatched session authorization, revision 2 refuses it as `SESSION_DEFECT`, naming the defect (X1a, X2).
  - Every other revision-1 ledger is refused as `INCOMPATIBLE_RUN: code_pins`, because its binding pins `storage.py`.
  - Either way, no revision-1 run can be continued under revision 2 without a new run.

### Limitations

- **The fault-injection limits recorded for the first storage version still apply:** a process kill on one local filesystem, not proof against OS crashes, power loss, torn or reordered writes, or other filesystems.
- **Session uniqueness** is enforced by one sequential writer per run ledger. Concurrent openers of the same root are not considered.
- **No recovery disposition exists:** a run left with unknown consumption stays fail-closed, as before.
- **Everything listed as untested in the earlier sections remains so.**

### Needed before acceptance of the storage component, and before D10

Owner review of:
- the reproduction (`8c165c4`);
- `storage_r2.py` with `storage_r1_to_r2.diff`, and `storage_driver_r2.py` with `storage_driver_r1_to_r2.diff`;
- `storage_checks_r2.py` and `output_storage_r2.txt`;
- the earlier storage conventions 1–6.

Later storage work would build on `storage_r2.py`.

---

## Storage disposition (owner, 2026-11-01)

**Accepted:** the bounded storage repair against `ed5ecf0`, namely the reproduction (`8c165c4`), the session-identity and authorization repairs (SR2-1, SR2-2), and their recorded checks. This accepts demonstrations on tested synthetic inputs only. It does not accept general durability, suitability for real data, or readiness for collection.

**The six storage conventions are accepted, with these limits:**
1. **Identity:** `run_id` identifies the run, and each session has a unique ID.
2. **Integrity:** the hash chain provides the demonstrated integrity checks. It is not authenticated provenance or tamper-proof history.
3. **Leftover bodies:** partial and unreferenced bodies stay preserved and unusable as evidence. Their recovery-report hashes are acceptable at this preparation stage, but the artifact writers must retain those observations where applicable.
4. **Unknown consumption** still blocks new requests. Recovering completed work does not resolve the unknowns.
5. **Refusals:** a refused resumption changes no existing run bytes.
6. **Bindings remain strict.** No migration, and no automatic acceptance of older code pins, is approved.

**Clarification of "needs a new run"** (the storage revision-2 findings above). Revision 2 refusing an older ledger does **not** authorize replacement collection, and it does not reset prior consumption. Any actual replacement run would need its own explicit authorization.

**Next authorized component:** research-only manifest, facts and report writers (proposal §4), built on `harness_r3.py` and `storage_r2.py`. Invented responses and temporary test roots only. The preparation note `WRITERS_PREPARATION_NOTE.md` was written before any code. D7 and D10 remain pending.

## Manifest, facts and report writers: preparation results (2026-11-01, synthetic only)

**Status.** These are research-only writers, built on `harness_r3.py` and `storage_r2.py`, both unchanged, as stated beforehand in `WRITERS_PREPARATION_NOTE.md` (commit `e9e5285`).
- **Not done:** no request, collection session, real-location artifact, preregistration, accounting disposition or real issuer data.
- **Preserved byte-for-byte:** every earlier harness and storage revision, fixture, output, reproduction, preparation note and saved diff. `writers_checks.py` verifies this at import, through `storage_checks_r2.py` and `storage_checks.py`.

### Files added

| File | Role |
|---|---|
| `writers.py` | Reads frozen inputs and refuses on any defect (ledger, session, store, code-pin, reuse-input). `RenderRun` re-derives results with every harness decision rule unchanged: it overrides only acquisition, which never dispatches, and unrecorded planning, which is marked `PLAN_NOT_RECORDED`. Builds the manifest, facts and report, then writes them compare-first, through create-only partials and link-based promotion, with the completion marker last |
| `writers_driver.py` | A fresh-process writer, for the injected output failures and the marker-first control |
| `writers_checks.py`, `output_writers.txt` | **54 expectations, none failing; 8 targeted negative controls, each caught on its intended check without an unrelated exception.** Two runs were byte-identical |

### Demonstrated (synthetic runs in temporary roots; independent reads of the generated files)

**A, a completed 12-case run, in fixed order:** S01, S03, LS4, M1, M3, S10, S11, S15, S14, NUM, RU, RR.
- **Order:** the manifest and the report list cases in binding order.
- **Accounting:** the known request count equals the ledger's attempt starts. The completeness status is `COMPLETE_RUN`, and requests are permitted.
- **Manifest item states,** for the failed concept (three 503s), the unparseable concept, S15's retried, unavailable and unparseable pages, S14's caps and step allocation, RU's verified reuse and recorded bodyless 404 (no attempt, no body), and RR's refused reuse with no fresh substitution.
- **Facts:**
  - rows per case equal the hand-counted array elements (18). No row is invented for an unavailable, refused or unparseable response, and both duplicate rows are kept;
  - NUM's value text equals the fixture's literal text (`100.10`, `12345678901234567890`, `1E3`; `NaN` kept as `{"json_constant": "NaN"}`), with nothing passed through floating point;
  - each row carries its classification and every reason;
  - each row's response sha256, raw name and delivering attempt match the fixture body and the ledger. RU's provenance is its frozen reuse entry.
- **Report distinctions:** the established E against the provisional candidate; both passes; `FILED_ONLY` support with the missing cross-check; metadata enumeration `COMPLETE` beside U_s determination `INCOMPLETE`, with the unresolved accessions (conflicting listings, and `AVAILABILITY_UNRESOLVED@2026-09-30`); K(E, T) unestablished on all 12 cases; validation `NOT_ASSESSED`. No eligibility, classification, `PASS`/`FAIL` or absence wording.

**B, the same run resumed cleanly over several sessions:** the manifest cases and the facts equal A's, apart from session-scoped history, and the report's case sections are byte-identical. Session-scoped history means the session IDs, plus one reuse event per session that re-used an item, which a resumed run records more than once.

**C, a request-limit run:** the `LIMIT: PER_CASE_REQUESTS` states and recorded stops are in the manifest and the report, and the status is `STOPPED_BY_LIMITS`, not `COMPLETE_RUN`.

**D, interrupted runs** (a partial body; an unreferenced body), killed in a fresh process:
- **Accounting:** the unknown attempt bytes and the unclosed session are kept, and new requests are reported as not permitted.
- **Completeness:** `INCOMPLETE_RUN [UNCLOSED_SESSIONS:1, UNKNOWN_ATTEMPT_BYTES:1, UNFINISHED_ITEMS:21]`.
- **The interrupted item:** page 2 is `INTERRUPTED_ATTEMPT`, with `NO_ATTEMPT_END`.
- **The orphan** is retained with the sha256 of the fixture body (its first half, or the whole) as `PRESERVED_NOT_EVIDENCE`.
- **No fact row is invented,** and the report shows all of this.
- **The source ledger and raw files are unchanged.**

**F, refusals:** a missing reuse input, and a code-pin mismatch, each refuse rendering, with nothing written.

**G, output safety:**
- **Reuse:** identical outputs are verified and reused, with nothing new written.
- **Determinism:** rendering a copied root is byte-identical.
- **Killed after two artifacts:** no marker exists and the set is incomplete. A rerun reuses the two finished artifacts and completes the set, byte-identical to an uninterrupted write.
- **Killed during a partial write:** the partial holds only the first half and no artifact is presented. A rerun completes the set and reports the partial as residue, left unchanged.
- **An existing differing artifact** is refused, with every file unchanged and nothing added.

**Negative controls,** each caught on its intended check:
- **NCW1:** the report omits unresolved membership;
- **NCW2:** the report omits unknown accounting;
- **NCW3:** numeric text passed through floating point;
- **NCW4:** duplicate rows dropped;
- **NCW5:** row provenance dropped;
- **NCW6:** a differing artifact replaced;
- **NCW7:** the completion marker written first;
- **NCW8:** rendering through the durable source ledger, which changes the source.

### Observations for owner review

1. **Incomplete runs:** the report shows what the recorded evidence supports. Unreached items are `UNFINISHED: NOT_REACHED`, and plans the run never formed are labelled `PLAN_NOT_RECORDED`, derived at render time. Such a report is marked `INCOMPLETE_RUN` and is not a run result.
2. **The census E** is shown as "not recorded (disclosure only)", because the binding carries no census E. Recording it belongs to the preregistration component, so the gap is exposed rather than filled.
3. **Reuse events:** the manifest keeps every recorded reuse event, one per session that re-used an item, alongside the verified state and the frozen entry. Comparisons between equivalent runs treat the per-session event list as session history.
4. **Render-time settlement:** a body stored but unsettled at a crash would be settled at render time (route `STORED_UNSETTLED`) without a request. That path exists, but **no writer check exercises it.**
5. **Residue:** leftover partial output files are reported as residue, not deleted and not part of the artifact set. The marker covers only the three artifacts and the source ledger hash.

### What remains untested or unbuilt

- **Real data:** real response shapes and real issuer data; real SEC accession, form and date values.
- **Durability:** power loss, OS crashes, other filesystems and concurrent writers. Output-write fault injection is a process kill on one local filesystem.
- **Not yet built:** the preregistration record (including the census E and the frozen reuse entries), a real transport, the D7 contact and any accounting disposition.
- **Scale:** rendering runs larger than the synthetic fixtures; artifacts for a whole 13-issuer census run.
- **Everything listed as untested in the earlier sections.**

### Needed before D10 could be authorized (in addition to the lists above)

- Owner review of `WRITERS_PREPARATION_NOTE.md`, `writers.py`, `writers_driver.py`, `writers_checks.py`, `output_writers.txt` and observations 1–5.
- The still-missing components: the preregistration record, the real transport with the D7 contact, and D10 itself.

## Pre-collection checkpoint campaign (appended 2026-11-01; synthetic and hash-only)

**Appended; nothing above is rewritten.** The consolidated account is `READINESS_REPORT.md`. This section records what it changes in the sections above:
- **Writers:** observations 1 and 4 of the writers section are now exercised. Three writer defects (W-1 to W-3) were reproduced against `7ab273e` and repaired. `output_writers.txt` remains the record of `7ab273e`. Rerunning `writers_checks.py` still passes; only its digest line differs, as explained in `READINESS_REPORT.md` §3.
- **Census E (observation 2):** this is now owner question Q-CE in the candidate preregistration, left `UNRESOLVED`.
- **"Not yet built" above:**
  - the preregistration tooling, a candidate preregistration (not a freeze; authorizes no run) and an SEC transport now exist;
  - the transport is tested with mocked I/O only;
  - live execution is unavailable in code;
  - the D7 contact and any accounting disposition still do not exist.
- **s0b3 hashes:** all 84 intended reuse entries were verified by hash and size only: 78 `VERIFIED` and 6 `VERIFIED_NO_BODY`. No body was parsed.
- **Needed before D10 (updated):**
  - owner review of `READINESS_REPORT.md`, `candidate_preregistration.json` and `RUNBOOK.md`;
  - D7;
  - answers to, or explicit acceptance of, Q-CE, Q-FP, Q-RA, Q-RD, Q-TO and R-TO;
  - an execution freeze;
  - a reviewed change enabling live execution under D10.

## Execution-controls campaign (appended 2026-11-02; synthetic, mocked I/O and hash-only)

**Appended; nothing above is rewritten.** The consolidated account is `READINESS_REPORT.md` §8, and the owner decisions still needed are in `DECISION_PACKET.md`. This section records what it changes in the sections above.

- **Timing:**
  - Three timing defects were reproduced against dec43ae (`reproduce_timing.py`): a slow read, a late wake-up, and a final-request overrun.
  - They were repaired by `clocked.ClockedRun`, an adapter over the unchanged `harness_r3.Run` that takes all time from the injected clock.
  - "Scheduling that realizes the harness's pacing and backoff times" (the transport section) no longer describes the design. The run now waits on the actual clock, rechecks limits at the actual time, and the transport rechecks the time limit immediately before dispatch.
  - R-TO is repaired.
- **Execution controls:**
  - Five gaps were reproduced against dec43ae (`reproduce_controls.py`): EC-1, EC-2, EC-4, EC-5 and EC-6.
  - **What `pipeline.py` revision 2 takes:** an execution freeze, plus a D10 authorization record naming it.
  - **What every session and render verify at the point of use:**
    - all pins, and every loaded repository module;
    - the runtime;
    - the configuration and the candidate's re-derivation;
    - the User-Agent and the run location;
    - that no artifact has been published.
- **Live wiring, tested only with doubles:**
  - **LC-1:** the live clock now continues during sleep.
  - **SR-N1:** the network block is now lifted only after the enabled opener exists.
  - **SR-S1:** an operator's first Ctrl-C or SIGTERM now stops cleanly.
  - `LIVE_EXECUTION_AVAILABLE` stays False.
- **"Not yet built" (updated again):**
  - The execution-freeze tooling, the authorization-record check, the real-run label, the live clock and sleeper, and the approved run location now exist.
  - **Still missing:** the D7 contact, the E-1 flag change, a freeze, D10 and any accounting disposition.
- **Scale:** the 200 MB aggregate threshold is now exercised at full scale, with generated data (`acceptance_checks.py` AC1). Q-AB is closed.
- **Candidate:** `candidate_preregistration_v2.json` (sha256 `67a0b974…`) supersedes version 1, which is kept unchanged as the record of dec43ae.
- **Writer observations 1–5:**
  - Observations 1, 3 and 5 stand as disclosed conventions.
  - Observation 2 is Q-CE.
  - Observation 4 was exercised in the previous campaign.
- **Storage conventions 1–6** are unchanged. The binding now also pins the freeze, the authorization record and the candidate, and it pins every loaded module.

## Self-review round 7 (appended 2026-11-03; synthetic, mocked I/O and hash-only)

**Appended; nothing above is rewritten.** The consolidated account is `READINESS_REPORT.md` §9.

- **Execution controls, tightened:**
  - A live session always continues the recorded timeline (`--t0` is synthetic-only).
  - Run and session IDs must be plain names, and an authorization ID must be one printable line.
  - Documents with duplicated JSON keys are refused.
- **Pins, tightened:** a loaded repository module counts whatever its file type, and also when it is reached through a symbolic link. A standard-library name in the repository's import directories is refused.
- **Operator stops:** SIGHUP is handled as a clean stop, like SIGINT and SIGTERM.
- **Candidate:** `candidate_preregistration_v3.json` (sha256 `20759943…`) supersedes version 2, which is kept unchanged. The census, configuration, reuse entries and input pins are unchanged; no body was parsed.
- **Still missing before any run:** the D7 contact, the Q-TO choice, the E-1 flag change, a freeze, D10 and any accounting disposition.

## Self-review round 9 (appended 2026-11-03)

- **Isolation:** a real candidate or freeze is checked and run only in a process started with `python3 -I`.
- **TLS trust:** a live run refuses a TLS trust store set through `SSL_CERT_FILE` or `SSL_CERT_DIR`, or one holding no CA certificate.
- **Candidate:** `candidate_preregistration_v4.json` (`0e1fe744…`) supersedes version 3, which is kept. The census, configuration, reuse entries and input pins are unchanged.

`READINESS_REPORT.md` §9.8 is the account.

## Self-review round 10 (appended 2026-11-03)

- **The check suites never send,** whatever the live-execution flag says. A test candidate or location is never combined with the real live I/O, and checks that reach the real live I/O stop at a sentinel before the network block could be lifted.
- **Candidate:** `candidate_preregistration_v5.json` (`101654d2…`) supersedes version 4, which is kept.

`READINESS_REPORT.md` §9.9 is the account.

## Decisions under the owner's delegation (appended 2026-11-03)

- **Decided:** Q-TO A; Q-CB approved and implemented (a session stops cleanly after attempts on 3 different items in a row end in a timeout, a connection failure or HTTP 403).
- **Acknowledged:** the §3 items.
- **E-1:** approved, but the change was refused by this environment's permission system and not made. Live execution stays unavailable.
- **Candidate:** `candidate_preregistration_v6.json` (`b5b93937…`).

`READINESS_REPORT.md` §9.11 and `DECISION_PACKET.md` §0 are the account.

**E-1 reduced to one line (appended 2026-11-03).** E-1 is now only `LIVE_EXECUTION_AVAILABLE = True` in `transport.py`, plus a rebuilt candidate. No check needs revising: measured by `e1_simulation_checks.py` on `2e809a2`. The flag is unchanged, and the candidate is `candidate_preregistration_v7.json` (`9075202a…`).

**Self-review round 11 (appended 2026-11-03).**
- **Cached bytecode** is compared with its source at the point of use (SR11-1).
- **`prereg.py freeze`** refuses code without live execution, uncommitted pinned files, and a contact with no e-mail address or at a reserved domain (SR11-2 to SR11-4).
- **The candidate version follows the live-execution flag,** so E-1 is followed only by `prereg.py build`, which writes version 9.
- **Candidate:** `candidate_preregistration_v8.json` (`bbc8d6e7…`). See `READINESS_REPORT.md` §9.13.
