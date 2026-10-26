# Comparison Feasibility Pilot: Offline Workflow Diagnostic Report

**Status: OFFLINE PREPARATION — SYNTHETIC ONLY.** This was authorized by the owner on 2026-10-25 UTC as synthetic workflow testing, starting from protocol head `0849f23` ([protocol §8](../../docs/COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md#8-offline-preparation-owner-authorization-2026-10-25-utc)).
- **It is not execution** of phase P or of any study phase. Phase P remains incomplete.
- **Nothing real was used:** nothing was collected, no source was selected, no issuer was adjudicated and no model was called.
- **No reviewer was substituted:** every review reading is a fixture input that demonstrates workflow behaviour only.

## Files and reproduction

| File | sha256 |
|---|---|
| `workflow.py`: the engine, audits and negative controls | `bf2266df733d4702daadfd9deee58b60290a389be771bf3ad82fdf48d5dfbd3a` |
| `fixtures.py`: 9 synthetic scenarios, 31 cases | `391af1d82af68d481f432c7d6415aaaf135b0cc4130b81f3a68deb770d55d95f` |
| `output.txt`: the recorded output | `bb7a25df16960d4ed72a40f1e3cfe79670e165192ab32a8c2231a9834924e7de` |

```text
python3 -I diagnostics/comparison_feasibility_pilot/workflow.py
```

**Checks run:**
- Standard library only.
- The network is blocked while scenarios run: `socket.socket` and `socket.create_connection` raise.
- The output was byte-identical on a second run, and under `PYTHONHASHSEED` 0, 1, 7 and 42.
- No existing diagnostic or production test was rerun, because none is affected.

**Fixture realism.** The fixtures' shapes follow the structure of the retained SEC submissions records. That means a `filings.recent` column block, `filings.files` descriptors with `name`, `filingCount`, `filingFrom` and `filingTo`, and archive pages as column blocks. Only key names were inspected: every CIK, accession, date and value is invented, and no issuer measurement or finding was derived.

## What the diagnostic implements, and what it takes as fixture input

**Implemented** (protocol Revision 5):
- the phase sequence P → M1a → M2 → M1b → M3a → R1 → M3b → M4 → R2, phase by phase across cases in a frozen order;
- the metadata algorithm (§6.1): recent block, descriptors, order, Q(E), the 6-page cap, page states and multi-reason outcomes;
- U_s selection by filing date and conservative publication bound, with repeated-accession handling;
- notions (a), (b) and (c);
- per-item, per-case, source-wide, aggregate and reviewer limits (§6.3);
- the §4.2 exclusion rule, including counterevidence;
- §4.3 stopping and preservation.

**Fixture inputs, not implemented:**
- E (SN-C's outcome), N2's outcome and calendar status;
- the contents of each instance: candidate labels and flags;
- whether a document contains a script;
- the price basis;
- review readings, reviewer hours, counterevidence lists and open-criterion markers.

**Not implemented:** SN-C, N2, QD-5, valuation and semantic interpretation. The scale row is recorded as `OUT_OF_DIAGNOSTIC_SCOPE`.

**Structural audits, run on every scenario:**
- **No self-dependent retrieval:** every request is derived from an item already retrieved, or from the census or preregistration.
  - Page names come from the parsed recent block.
  - An instance name comes from its index.
  - A primary document comes from the listing.
- **Complete inputs:** every evaluation other than `NOT_ASSESSED_*` or `GAP` has complete inputs.
- **Append-only histories:** findings are append-only per row.
- **Preserved findings:** a stopped case's recorded findings are identical before and after the stop.

**Negative controls, each of which must fail and did:**
- a deliberately wrong expectation;
- a request derived from an item not yet retrieved;
- an evaluation on incomplete inputs;
- opening a socket.

## What was exercised

| Requested coverage | Where | Observed |
|---|---|---|
| Initial retrieval already sufficient | S1 M01 | Q(E) = recent block plus one page attempted in step 1; step 2 retrieved 0; notion (a) `COMPLETE` |
| Overlapping pages and equal ordering keys | S1 M02 | Two pages with identical ranges ordered by name; step-2 order -002, -003, -004; `COMPLETE` |
| Unknown ranges and malformed descriptors | S1 M03 | Missing, malformed and inverted ranges retrieved in name order. Unusable names (`files[4]`, `files[5]`) reported by position and never retrieved; one out of range (`files[6]`) not required. A duplicate name with differing ranges noted, and its range treated as unknown. `INCOMPLETE` (`DESCRIPTOR_UNUSABLE`) |
| Repeated accessions, agreeing and conflicting | S1 M01, M02 | Agreeing: one U_s entry, every reference kept. Conflicting reportDate or form: `ACCESSION_CONFLICT` recorded and retained |
| An older reportDate inside the window; a bound after T | S1 M01 | A 10-K/A with reportDate 2024-12-31, filed after E: included. A 10-Q filed 2026-09-30, whose bound falls after T: excluded |
| Unavailable and unparseable pages | S2 F01, F02 | A 404 page after 3 attempts is `UNAVAILABLE`; a malformed page is `UNPARSEABLE`, retrieved and hash-recorded. An unparseable recent block prevents Q(E) |
| Simultaneous failure reasons | S2 F01; S3 L03 | `CAP`, `UNAVAILABLE` and `UNPARSEABLE` together; `UNAVAILABLE` and `LIMIT` together. All are kept with their pages |
| Completion exactly at a limit | S3 L01 | Exactly 6 of 6 SEC requests: `COMPLETE`, nothing unfinished |
| Per-item stop | S2 F04 | An instance at 503 three times is `DOCUMENT_UNAVAILABLE`; other items continue |
| Per-case stop | S3 L02, L03 | Later SEC work for that case is unfinished (`GAP: BUDGET_EXHAUSTED`). Other cases, and that case's calendar check, continue |
| Source-wide stop | S4 (SEC requests); S8 (SEC bytes) | All later SEC requests stop; calendar and synthetic price requests continue |
| Aggregate stop | S5 (requests); S8 (cost); S9 (elapsed) | All collection stops. Reviews and evaluations of complete inputs continue. The price row is `GAP: BUDGET_EXHAUSTED`, never an exclusion |
| Independent work continuing after an unrelated stop | S3 L03; S4 W03; S8 | The calendar after an SEC stop; price after an SEC stop |
| Missing prerequisites prevent dependent evaluation | S2 F03; S6 Q01–Q06 | E missing; revenue records unavailable (the fixture E is not used); no security; an index without an instance name (no request is invented); debt/cash records missing; a flag source unavailable |
| Provisional findings | S7 V01 (per-case hour limit), V07 (total-hour limit); S6 Q06 | Stays `EXCLUSION_PROVISIONAL` and never stops the case |
| Reviewer disagreement | S7 V02 | `CONFLICT` |
| Relevant counterevidence prevents exclusion | S7 V03, V05 | Two agreeing readings with unresolved counterevidence: `CONFLICT` |
| An established exclusion preserves earlier findings | S7 V05, V06 | V05 stops at R1. Its earlier `CONFLICT` and other findings are unchanged; only unassessed rows become `NOT_ASSESSED_STOPPED`; no M3b, M4 or R2 work. V06 stops on a mechanical exclusion at the end of M3a, with no R1 |

## What remains untested

- **Real transport behaviour:** HTTP 429, redirects, compression, partial content, timeouts, real response sizes, and pacing at 5 requests per second. Only per-request latency is simulated.
- **Real record edge cases** beyond the fixture shapes. For example, `filingCount` is not checked against page contents, and very long descriptor lists are not tried.
- **Limit kinds not triggered:**
  - per-case limits at the calendar and price sources;
  - a source-wide elapsed-time limit;
  - an aggregate byte limit.

  The code paths exist, but no scenario reaches them.
- **Paths not exercised:**
  - an R1 flag deferred to R2 whose inputs later become complete;
  - a mechanical exclusion blocked by counterevidence;
  - resuming unfinished work under a new authorization;
  - restart after interruption;
  - persistence.
- **The Q2 study's instance-selection rule.** The synthetic index simply names its instance.
- **Publication bounds.** Only the filing-date bound is modelled. Acceptance times and accession-attributed availability (N2-D) are not.
- **Anything semantic or methodological:** SN-C, N2, QD-5, IS-13Cb, IS-13Cc and IS-13Ce, candidate membership by contents, how counterevidence is identified, reviewer assignment, blinding and citation practice, and the open criteria.
- **The proposed budgets** (§6.2). Every scenario uses scaled-down synthetic limits.

## Findings from building the diagnostic (mechanical, recorded in protocol Revision 5)

1. **Notion (b) did not match the sequence.** It required every U_s filing's primary document, while M3b collects only those of filings holding candidates. Revision 5 aligns (b) with the sequence: index and instance for every U_s filing, and the primary document for filings holding a candidate or a flag.
   - This was found during the work, outside the four listed corrections, and **the owner may reverse it**. Reversing it would mean collecting every U_s primary document in M3b.
2. **When a limit takes effect, relative to a request in progress, was unstated.** S8 and S9 show that a request already started completes and is kept even if it crosses a byte or elapsed limit. Revision 5 now says so (§6.3).
3. **Shared budgets fall unevenly.** Under phase-major order, earlier phases of every case consume shared budgets before later phases of any case. In S8, both cases' submissions and revenue records consumed the SEC byte limit before any instance was requested.
   - This is the frozen-order dependence the protocol already discloses (§6.3).
   - It is a property of the run, not of the issuers.

---

## Addendum, 2026-10-25 UTC: Revision 2 repairs

**Status: OFFLINE PREPARATION — SYNTHETIC ONLY.** This is the second owner authorization, starting from reviewed head `513603a`. It is not execution of phase P or of any study phase. The report text above is preserved as written for Revision 1.
- **Owner disposition:**
  - **Notion (b):** its narrowing is accepted. It means completion of the planned document retrieval only, and does not establish complete inspection of U_s, complete candidate discovery, or K(E, T) coverage.
  - **In-flight overshoot:** it remains a proposal. The simulated byte and elapsed-time limits are stop thresholds, which an in-flight request may overshoot. They are not hard ceilings and not approved budgets.
  - **Spending and collection:** none is authorized.

**Files.** Revision 1's `workflow.py`, `fixtures.py` and `output.txt` are unchanged byte-for-byte; `revision2_evidence.py` checks their hashes and reproduces `output.txt`.

| File | sha256 |
|---|---|
| `workflow_r2.py`: the corrected engine, with independent audits and negative controls | `23144891cad7176d2176672397119e1be3d82c4640bd64ae0d05cda5b564f549` |
| `fixtures_r2.py`: 7 regression scenarios, 15 cases | `cca5a4c86197e62a06a262156587a53c84430ecd60f98a85e12454e50865d602` |
| `output_r2.txt` | `34940d117592fd3ba3daecdda984e2ae02f6461de31476e9d1ecdae4c178228b` |
| `revision2_evidence.py`: reproduction, and the re-run of the original scenarios | `12b01fd4003cecb85481b7ae5d96d9d31e3bf57f591941098d7b8f4497d95e94` |
| `revision2_evidence.txt` | `8320f31d7672f21cd61aca97c549d2bd8ab5095cefcabd384a96204172fe4d5a` |

```text
python3 -I diagnostics/comparison_feasibility_pilot/workflow_r2.py
python3 -I diagnostics/comparison_feasibility_pilot/revision2_evidence.py
```

### Reproductions on the pinned Revision 1 diagnostic (`revision2_evidence.txt`, Part 1)

In every case, Revision 1's own audits passed. Revision 2's independent audits, which read only the fixtures and the request ledger, detect each defect when applied to Revision 1's runs.

| Defect | Revision 1 (pinned) | Revision 2 | Detected on Revision 1 by |
|---|---|---|---|
| **R2-A:** source-free R2 findings | A01: a C5 item with no declared source and two EXCLUDE readings becomes `EXCLUSION_ESTABLISHED` and stops the case; no document was requested | `NOT_ASSESSED_PREREQUISITE` ("no source dependency declared"). With a declared and retrieved source (A02), the exclusion is established | `audit_sources` |
| **R2-B:** counterevidence within one flag only | B01: `CONFLICT`, then `EXCLUSION_ESTABLISHED` on the same condition. B02 (order reversed): established at once. B04: an R2 exclusion despite R1 counterevidence | B01, B02 and B04: `CONFLICT`, with no stop. Control B03 (a different condition's counterevidence): established and stops, unchanged | `audit_counter` |
| **R2-C:** arbitrary primary-document selection | C01, C02: the first listing's document is fetched, then the exclusion is established. C04, C05 (no flag): the document is fetched and US_B is `COMPLETE`. The fetched document follows listing order | All four: no document is fetched; US_B is `GAP: BINDING_CONFLICT`; scale is `NOT_ASSESSED_PREREQUISITE`; the flag stays provisional and unreviewed; "no flag" rows are `GAP: BINDING_CONFLICT`, not `NOT_FOUND`. Identical under swapped listings. Control C03 (agreeing listings): `COMPLETE` | `audit_binding` |
| **R2-D:** cost | D01: under a $0 budget the first free request is stopped, and no row is assessed. D02: $0.08 spent of $0.05. D03: retries reach $0.06 of $0.05. D04: an unknown cost is attempted as if free | D01 runs normally with $0 spent. D02 is refused before starting ($0 spent). D03 is refused at the third attempt ($0.04 spent). D04 is refused before starting | `audit_cost` |

**How Revision 1 was run for RA, RB and RC.** Revision 1 stops even free requests under a $0 budget (R2-D). Those three scenarios were therefore run on Revision 1 with its own $0 convention (`aggregate_cost` 0.0001, from `fixtures.GENEROUS`), so that R2-D does not mask the other defects. The evidence output states this where it applies.

### Negative controls (`output_r2.txt`)

Each control reintroduces a defect in Revision 2 and must be caught by the corresponding independent audit, which must name that defect:
- review sources dropped;
- counterevidence registry cleared after inventory;
- the first binding selected;
- cost checked as if free.

The earlier controls are kept as well: a wrong expectation, an underived request, and network access. All of them fail as required.

### The original scenarios re-run through Revision 2 (`revision2_evidence.txt`, Part 2)

**53 of 434 final rows changed, and every change is a repaired finding.** The request ledger is identical in eight of the nine scenarios.

**How the re-run was made.** Revision 1 priced an undeclared source at $0 by default, and that implicit assumption is declared explicitly for the re-run. It grants no new spending permission.

**The changes:**
- **R2-A, 52 rows:** every original R2 item (`C5_CLAIMS`, `MAPPING`) declared no source document. Each moves from `CONSISTENT_PENDING_RECORD` to `NOT_ASSESSED_PREREQUISITE`.
  - Revision 1's `CONSISTENT_PENDING_RECORD` for these rows was unsupported.
  - Rows already unassessed for a missing E are unchanged, as are the V05 and V06 rows already `NOT_ASSESSED_STOPPED`.
- **R2-D, 1 row:** in S8, X01's synthetic price cost $0.01 against a $0.0001 budget. Revision 1 started and paid for it; Revision 2 refuses it before it starts (`GAP: BUDGET_EXHAUSTED`). X02 was already refused.
- **R2-B and R2-C: no changes.** No original scenario carried counterevidence across flags of one condition, or a conflicting primary document. The original accession conflicts concern `reportDate` or `form` only, so they keep one document binding.

### Checks

- **Determinism:** `output_r2.txt` and `revision2_evidence.txt` are byte-identical on a second run and under `PYTHONHASHSEED` 0, 1, 7 and 42.
- **Revision 1 unchanged:** its artifacts match their pinned hashes, and `output.txt` reproduces.
- **Whitespace:** no trailing whitespace in the new outputs.
- **Not rerun:** no unrelated production test or historical diagnostic.

### Remaining limitations

Unchanged from the list above, apart from the four repaired defects, plus:
- **Source dependencies** are the fixture item's declared source filing (its instance and primary document). Whether that filing is the correct evidence for a condition is a semantic question, not modelled.
- **Counterevidence is identified only as fixture-declared lists**, registered when its item's instance, or its declared sources, were retrieved. How counterevidence would actually be identified remains untested.
- **A binding conflict is detected only among the retrieved listings.** A conflict on a page that was never retrieved is not seen; such a page already leaves notion (a) incomplete.
- **Cost is modelled as a known per-request amount per source.** Real pricing, refunds and partial charges are not modelled.

---

## Addendum, 2026-10-25 UTC: Revision 3 repairs

**Status: OFFLINE PREPARATION — SYNTHETIC ONLY.** This is the third owner authorization, starting from reviewed head `da257b6`. It is not execution of phase P or of any study phase. Everything above is preserved as written.

**Files.** Revision 1's and Revision 2's scripts, fixtures and outputs are unchanged byte-for-byte; `revision3_evidence.py` checks their hashes and reproduces all three recorded outputs.

| File | sha256 |
|---|---|
| `workflow_r3.py` | `ce1ef1e946b90092792413413c0625976bf0a6e3f4bedc792d8ebeac56a2c7e2` |
| `fixtures_r3.py`: 3 scenarios, 8 cases | `5ab6c2a069c82f7630dee5dec2d172220cfbc9a68e0596914a489dcf80ba44ad` |
| `output_r3.txt` | `d884724539ca15a53ad9da298b645ed226c5fee747726dc1c7e70f7cb22585cb` |
| `revision3_evidence.py` | `f5309b9b777aded0d84fc070cd03884ef03296548c6859f8bb221569d6e5c90d` |
| `revision3_evidence.txt` | `9a84466d2ca70a754fb855322a304e48f3c4b1f6486d73f666bfde1d76f8e339` |

### R3-1: counterevidence on an R2 item, already identified before R1

**Reproduction (B11).** An IS-11 flag has two EXCLUDE readings. The counterevidence sits on an R2 item for the same condition and source, whose instance and document were retrieved in M3a.
- **Revision 2:** establishes the exclusion at R1 and stops. Its own `audit_counter` rejects that run.
- **Revision 3:** `CONFLICT` at R1 and at R2, with no stop.

**The rule, stated once and applied identically by the engine and the audit.** An item's counterevidence is identified once all of that item's own sources have been retrieved, whichever checkpoint the item is scheduled for. It counts at every later decision.

**No look-ahead.**
- **B13:** the counterevidence's source is retrieved only in M3b, so the R1 exclusion stands.
- **B14:** once that source is retrieved, the same counterevidence blocks a later R2 exclusion.
- **Detection:** a look-ahead control, which pulls forward counterevidence from sources not yet retrieved, is rejected by the audit's new timing check.

**Different-condition control (B12):** an exclusion is still established and stops the case, unchanged.

### R3-2: the binding audit exceeded the accepted retrieval plan

**Reproduction.** Revision 2's audit rejects `COMPLETE` in two valid cases:
- **C11:** known to hold no candidate and no flag, so the disputed document is not required.
- **C12:** both conflicting listings were filed before E, so the accession is outside U_s.

The engine's results were correct; the audit was too broad.

**Revision 3's audit** decides independently whether the document is required: the accession is in U_s, and its retrieved instance is known to hold a candidate or a flag.
- **Known membership:** the instance was retrieved and the fixture declares its contents.
- **Anything else is unknown,** and treated as possibly required.
- **Never relaxed:**
  - no document is ever fetched for a conflict;
  - a required or unknown document blocks `COMPLETE`;
  - no substantive finding rests on it.

**Unknown membership (C14).** Revision 2's engine read undeclared instance contents as empty and reported `COMPLETE`. Revision 3's engine treats them as unknown, so the conflict blocks (`GAP: BINDING_CONFLICT`). Revision 3's audit rejects Revision 2's result there.

**Required control (C13):** it still blocks, as before.

### Negative controls and valid controls (`output_r3.txt`)

**Rejected as required, each for its named reason:**
- R3-1 reintroduced: R2-item counterevidence ignored;
- look-ahead introduced;
- an arbitrary binding selected where the document is required;
- unknown membership treated as empty;
- the Revision 2 binding audit applied to the valid controls;
- network access.

**Accepted by every audit:** the valid controls R3A, R3B and R3C.

### Changed outcomes

- **New regressions:** B11 (R3-1) and C14 (unknown membership) change from Revision 2. B12, B13, B14, C11, C12 and C13 are unchanged in the engine; for C11 and C12, only the audit's verdict changes.
- **Every earlier scenario re-run through Revision 3:** Revision 1's nine scenarios, with their implicit $0 cost declared, and Revision 2's seven.
  - Changed row histories against Revision 2: **0 of 644**.
  - Request ledgers: identical.
  - Revision 2's own regression expectations still hold.

### Checks

- **Determinism:** `output_r3.txt` and `revision3_evidence.txt` are byte-identical across runs and under `PYTHONHASHSEED` 0, 1, 7 and 42.
- **Historical artifacts:** all match their pinned hashes and reproduce.
- **Whitespace:** none trailing.

### Remaining limitations

Unchanged from the earlier sections, plus:
- **Identification** is modelled as retrieval of an item's declared sources. How counterevidence is actually found and judged relevant remains semantic and untested.
- **The legacy convention stands outside binding conflicts.** An accession with no declared instance contents is still read as having no candidate or flag. Elsewhere in all three revisions, its rows are reported as gaps (`GAP: NOT_FOUND`), never as findings. This revision changes that only where a disputed binding makes it decisive.
- **Binding conflicts** are still detected only among retrieved listings.

---

## Disposition, 2026-10-26 UTC

The owner's disposition, at reviewed head `d0e176c`:

- **Demonstrated:** the requested counterevidence-timing and binding-requirement repairs, on the recorded synthetic cases.
- **The bounded offline repair task is complete.**
- **What is accepted:** the research record only.
- **What is not accepted:** general workflow correctness, execution readiness or the full proposed protocol.
- **A known diagnostic deviation remains:** outside binding conflicts, an accession with undeclared instance contents is read as having no candidate or flag. Acceptance does not authorize using that convention in a real study.
- **Row histories are not aggregation:** preserving row histories does not by itself establish correct condition-level aggregation.
  - B14 retains a `CONFLICT` followed by `CONSISTENT_PENDING_RECORD`.
  - That does not demonstrate that the current condition status preserves unresolved disagreement.
- **Identification is synthetic only:** retrieval of declared sources is the mechanical availability trigger for fixture-supplied counterevidence. It demonstrates no discovery, interpretation or relevance assessment (protocol §4.2, item 7).
- **Everything else remains:** all other recorded limitations and execution prerequisites.
- **Nothing further is commissioned:** no diagnostic expansion, collection or semantic work.
