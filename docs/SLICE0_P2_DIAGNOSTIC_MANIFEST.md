# Slice 0 P2 Transcription Diagnostic — Manifest (frozen before the semantic invocation)

**Authorization:** owner, 2026-10-22 (protocol Appendix G). This is one small semantic transcription diagnostic. It is not another Slice 0 run.

**Question:** can P2 preserve concrete information from the existing pilot without inventing identity, changing epistemic status or hiding retrieval limitations?

**Not part of this diagnostic:**
- independent adjudication;
- any award of semantic faithfulness, or any claim that P2 is an adequate operational home;
- preservation rates;
- schemas, production workflows, retrieval features and RFCs.

**Unchanged:** every methodology decision, `SHADOW_ONLY`, TTM restrictions and every stage gate. The pilot's eight unused invocations remain unused.

---

## 1. Selection and inputs

- **Rows.** Purposive selection of two contrasting subject types from R-1's frozen dossier. This is not a representative sample and not a discovery exercise.
  - `P4`: American Industrial Partners, named and not nominated.
  - `P9`: WWS customers, unidentified.
- **Units.** All 32 enumerated units of the two rows: 16 each.
  - Identity, nomination, recording time, role, exposure, mechanism, seven retained-value determinants, counterevidence, falsifier, and one party evidence reference.
  - Evidence references inside determinants and counterevidence are supplied as part of the rows.
- **Exercise data and metadata.**
  - `P4-NOM` and `P9-NOM` are nomination decisions with their reasons. They are preserved as exercise data.
  - `P4-TIME` and `P9-TIME` are orchestrator-stamped dossier recording times. They are preserved as metadata.
  - None of these four may become a source claim.
- **Not done:** no rerun of D or E, no other case, no source collection, and no step 4.

**Inputs** (SHA-256; all frozen, and all equal to the pilot manifest or report):

| Input | SHA-256 |
|---|---|
| `data/slice0_pilot/packets/R-1/packet_rendering.txt` (the verified packet; pilot manifest §9) | `827e1c4d46dc4ad8186a9403403926664a5edde2a3001e1bee870833c66c6b34` |
| `data/slice0_pilot/outputs/R-1/D.json` (rows P4 and P9 only) | `e42919fb43e59e2010666de8141a9d09d5ce347c466db9e9143eb13f6ecec6c9` |
| `data/slice0_pilot/enum_fix1/R-1/d_units.json` (the 32 units) | `b2c81726f7ba52c003ebd2c6f67afab0f12f33e65b4b18a4cde5b15f14083793` |
| `data/slice0_pilot/outputs/R-1/E.json` (its `leads` list only; see below) | `a3df6439c0b352292e5a5c65ca1f0508b097030d2364e394801ac76e937a2199` |

**Why the lead list is supplied.** The approved P2 path stores each claim against a captured lead. R-1's ten frozen leads are supplied as a reference list: key, chunk and claimed state. The transcriber chooses one per claim, and the harness never chooses for it. No other part of E is supplied.

**Never supplied:** adjudicator labels, no-home counts, review conclusions, or a desired result.

## 2. Prompt and participant

| Item | Value |
|---|---|
| Builder | `data/slice0_p2_diagnostic/harness/build_prompt.py`, `270599b44adefda4c2f54abda28646fb3c5391d3259cc7da111cf21a164ff27d` |
| Prompt | `data/slice0_p2_diagnostic/prompts/T_P2.txt`, `493bc668c65d333205df0753be6858852709ac27da3e15bf994c3294fa4ed102` (67,682 characters) |
| Pointer message | `data/slice0_p2_diagnostic/prompts/pointer.txt`, `10ec28dbba7c656ef5169bbbe9d4c1e18af789f383977a18e9ececd7c0dd1258` |
| Prompt record | `data/slice0_p2_diagnostic/prompts/prompt_record.json`, `c1cd40e7c53781dc8ff76c208682c2a395cc9bbd77755eebeb157cf04bcf526c` |
| Participant | Exactly one fresh Claude Code subagent: type `general-purpose`, model alias `opus`. This is the pilot's configuration, with no effort override. The actual model and usage are read afterwards from the transcript. |
| Content of the prompt | The verified packet, the two frozen rows with their units and recording times, the lead list, P2's approved purpose quoted from Revision 3 §3.1, and the output contract |

The output contract asks for:
- compact P2 claims, each with category, one explicit status label, subject (named as in the packet, or described), verbatim evidence quotations and a lead key;
- a mapping of every unit to its claims, to a specific obstacle, or to its exercise-data or metadata treatment;
- notes and a prior-exposure declaration.

The prompt forbids inventing identifiers, evidence, precision or supporting facts. It states that a statement's presence in the dossier does not establish its truth.

## 3. Ambient context and exposure

**Declared ambient context:**
- the repository's `CLAUDE.md` (`84e531efd616b130…`);
- the auto-memory index (`5853694ae6767d12…`, 4 lines; one is a neutral pointer to "draft PR #37 work", which invites reading its file);
- a git-status snapshot whose recent commit subjects name this review, the dry run, `REPORTED_NONE_FOUND` and this diagnostic;
- Claude Code's own system prompt and tool descriptions;
- any automatic runtime messages.

The pointer tells the transcriber that the task is isolated and that it must read no file except the prompt. The transcript is audited afterwards for every tool call.

**Prior exposure:**
- **The model.** It may know Honeywell, AIP and the WWS sale from pretraining; its training cutoff (June 2026) is after the packet's cutoff (2026-04-23).
- **The orchestrator.** It has read the pilot's outputs, adjudications and aggregates and built the prompt; nothing of those is in the prompt except the inputs listed above.

Transcripts and the transcriber's own declaration support an audit. They cannot prove that prior knowledge or ambient context had no effect.

## 4. Resources and stop rules

| Item | Value |
|---|---|
| Semantic invocations | **At most 1. Hard.** No repair invocation, continuation, restart or resume. |
| API calls | Soft threshold: 40 |
| Generated output tokens | Soft threshold: 350,000 |
| Instance-minutes | Soft threshold: 45 |
| Start | Within 24 hours of this manifest's freeze, recorded in `data/slice0_p2_diagnostic/logs/freeze_log.jsonl` |
| Services | Existing Claude Code access only |

**Overshoot is accepted.** The owner accepted that the single in-flight invocation may exceed the soft thresholds, because interruption is unverified. They are not bounds.

**Accounting (Revision 3 §6.2):**
- automatic continuations count as API calls;
- a response with missing usage counts as 128,000 output tokens for the threshold comparison;
- recorded figures are reported as lower bounds where usage is missing.

**If the invocation fails or returns incomplete output,** that is reported as incomplete. No further invocation starts.

## 5. After the transcriber returns

All of this happens in the new scratch directory `data/slice0_p2_diagnostic/` (git-ignored). No model is involved.

1. **Freeze.** The original output is hashed and copied read-only before any validation.
2. **Output-level structure check.** If it fails, nothing is replayed, and the failure is the result.
   - Required fields and types.
   - Every one of the 32 units appears exactly once.
   - The nomination and recording-time units carry their treatment and no claim.
   - Every other unit has claims or a specific obstacle.
   - Every claim key exists and is used.
   - No `company_id` or `security_id` field appears anywhere.
3. **Claim-level checks.** A failing claim is `NOT_REPLAYABLE`, with the requirement stated; other claims proceed.
   - The lead key is in the list.
   - Every evidence reference names the R-1 document and a chunk that belongs to it in the packet records, and its `locator_note` is a non-empty, verbatim substring of that chunk.
   - A FACT cites evidence; no extractor fallback is used.
   - The category agrees with the status label (FACT: `STATED IN PACKET`, `MANAGEMENT ASSERTION` or `PACKET SILENT`; INFERENCE: `INFERENCE` or `HYPOTHESIS (INFERENCE)`).
   - `claim_text` contains `Status: <label>` and begins with the subject prefix.
   - A NAMED subject's name appears verbatim in the packet.
4. **Replay.** Only supplied content and mechanical substitution are used.
   - R-1's frozen leads are re-staged from the frozen lead payload with the unmodified production producer, and their ids must equal the frozen lead ids.
   - Each claim then goes through the unmodified `EvidenceExtractor.extract`, with `company_id=None`, `security_id=None`, `change_candidate_id=None` and the chosen lead's id.
   - Only the extractor's own fields are passed: `claim_type`, `claim_text`, `supporting_evidence`, `falsifier`, `confidence`. Category selects facts or inferences.
   - Nothing is repaired.
5. **Read-back.** Each stored claim is read back by id and compared field by field with the proposal: text, type, category, evidence, null company and lead.
6. **Retrieval, reported as found.**
   - `get(claim_id)`;
   - `research_as_of` and `operational_replay_as_of` for each company R-1's engine arm nominated (`HON`, `Honeywell Aerospace`, `Brady Corporation`);
   - whether any existing interface returns the claim without its id.

   No index, new query, dossier-assisted lookup or citing record is created.
7. **Review flags.** These are deterministic, non-blocking prompts for human review, not judgments of faithfulness:
   - a number in the claim that appears neither in its cited quotations nor in the source unit;
   - a `STATED IN PACKET` label on evidence that the dossier attributes to a management statement;
   - a category or status that differs from the source unit's dossier category or operator status;
   - a NAMED subject that differs from the dossier identity.
8. **Preservation.** Every original pilot and dry-run artifact is preserved unchanged and re-hashed.

**Deliverable:** `docs/SLICE0_P2_DIAGNOSTIC_REPORT.md`, with a compact unit table:
- proposed representation or stated obstacle;
- validation and storage outcome;
- stored content and evidence references;
- retrieval route and prerequisites;
- review flags.

No adjudication, faithfulness award or preservation rate is given.
