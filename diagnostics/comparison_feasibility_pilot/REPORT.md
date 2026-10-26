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
