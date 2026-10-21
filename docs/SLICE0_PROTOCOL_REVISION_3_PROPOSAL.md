# Slice 0 Protocol — Proposed Revision 3

**Status: proposed on 2026-10-21; approved later that day as an exercise instrument, with the owner's clarifications (protocol Appendix E). The clarifications are being incorporated in this document before the authorized placeholder dry run.** The file keeps its original name so that earlier references stay valid. The rest of this paragraph and the next record the proposal as first written. Revision 2, with its Appendix D pilot authorization, remains the operative protocol: `docs/SLICE0_CHANGE_TO_CONSEQUENCE_DOSSIER_PROTOCOL.md`. This document authorizes nothing:
- no case, model participant or invocation, and none of the eight unused pilot invocations;
- no schema, graph, value-capture or other RFC;
- no production change and no canonical-store write.

Every existing methodology decision, the `SHADOW_ONLY` restriction, the TTM restrictions and every stage gate are unchanged. OD-4 to OD-10, Q2–Q6 and the remaining Q7 items stay open.

**Basis.** The pilot report and its correction of 2026-10-21 (`docs/SLICE0_PILOT_REPORT.md`, §10). The pilot's manifest, raw outputs, adjudications, scripts and historical findings are preserved unchanged.

**If approved**, the protocol file would be revised in place, and a new appendix would quote every Revision 2 passage that changes, as Revision 2 did for Revision 1.

---

## 0. Change log

| # | Proposed change | Reason | Section |
|---|---|---|---|
| R3-1 | Two exercise kinds, never mixed. Discovery: which change matters in a whole document. Consequence tracing: the consequences of an already specified change, labelled `CONDITIONED_ANALYSIS`. | R-1's whole-document task did not reach its slot's change (report §5.1) | §1, §4 |
| R3-2 | A coverage table states which information types are constrained by the schema, the selected producer path, the rubric or an unresolved interpretation, and which path is untested | The pilot's main pattern mixed these sources (report §10.1) | §2 |
| R3-3 | The nullable-company claim path is proposed as an optional second Arm E path, P2. It needs approval and a rubric purpose before any execution, and both paths are reported separately. | The pilot did not test it (report §10.1) | §3.1 |
| R3-4 | T's proposed placements are replayed through the production harness in scratch, with no model call. "Proposed" and "validated stored" are reported separately. Whether T may reuse E's operator becomes an explicit choice. | T's placements were never validated, and T reused E's operator (report §10.3) | §3.2 |
| R3-5 | Units are split into source evidence, interpretation and exercise metadata. Recording times become metadata. | The P-TIME units were orchestrator-stamped dossier times (report §10.2) | §5.1 |
| R3-6 | A deterministic boundary between typed fields and faithful free text | This was the largest single disagreement boundary (report §5.5) | §5.2 |
| R3-7 | Separate states for unknown, not applicable, omitted, unavailable and none found. Typed state objects replace "N/A:" strings. Both denominators are reported when they differ. | The 8 S-A units with inconsistent N/A flags, and "N/A" written into locator lists (report §10.4) | §5.3 |
| R3-8 | Negative evidence, unnamed parties and parties not nominated stay first-class rows. Lossless grouping and shared locator references are allowed; every constituent unit stays traceable. | Unit volume drove cost (report §8.1, item 1), and cost may not be reduced by dropping units | §5.4–§5.5 |
| R3-9 | Deterministic checks at every freeze point, and an end-to-end placeholder dry run before any semantic execution | Four pipeline defects surfaced only during execution (report §3, §8.1, item 4) | §5.6–§5.7 |
| R3-10 | Separate ceilings for invocations, API calls, generated tokens and elapsed work, with checkpoints, stop rules and a statement of which ceilings the runtime can enforce | The pilot stayed within 30 invocations but used 202 API calls and at least 3.06 million output tokens | §6 |
| R3-11 | Every element of ambient context is declared and recorded per instance, and its limits are stated | Ambient context exceeded the manifest's declaration (report §4) | §6.6 |

---

## 1. Two questions, kept apart

| Question | What it asks | What the pilot shows |
|---|---|---|
| **Discovery** | Given a whole document, which change does an operator treat as the economic change? | One observation: in R-1, both arms chose Honeywell's portfolio transformation, not the Middle East effect the slot was selected for. This is not a performance measure. The exercise is retrospective, and the slot was chosen by readers who knew the later adjudications (Revision 2, §2.7). |
| **Consequence tracing** | Given a specified change, what information about exposed parties, value capture and transmission do existing artifacts preserve, lose or fail to hold? | S-A's packet effectively describes one change, so S-A is closer to this question. R-1 answers it only for the change the arms chose. |

Revision 2's research question (§1) is a consequence-tracing question. The pilot tried to answer it through a discovery-shaped task. Revision 3 separates the two. A consequence-tracing result is never reported as discovery performance, and a discovery observation is never reported as evidence about representation.

---

## 2. Coverage before any further run

The table classifies each information type by the source of the constraint the pilot met. Cell values:
- **Yes**: a constraint of this kind applied.
- **—**: none was found.
- **Open**: the adjudicators split, or the instrument leaves the question undefined.
- **Untested**: a path exists that the pilot did not exercise.

The column "Selected producer path" refers to the pilot's Arm E path: lead, then nomination through the discovery bridge, then the company-scoped roles (report §10.1).

| Information type | Schema or validator | Selected producer path | Rubric | Unresolved interpretation | Untested path | Pilot outcome (report §5.4, §10.1) |
|---|---|---|---|---|---|---|
| Change statement, source locators, cutoff | — | — | — | — | — | Preserved |
| Identity of a nominated company | Yes: `company_id` is required and typed | Yes: the only entry route | — | — | — | Preserved |
| Identity of a named party not nominated | Yes: analytic records require a company | Yes: no route except nomination | Yes: rule 2; a claim's purpose was tied to its own company | Open: does a name inside another company's record preserve identity? (R-1 split) | Untested: null-company claim text | Mostly no home |
| Unidentified party | Yes: analytic records require a company; claims and leads allow none | Yes: no null-company claim route was offered | Yes: a null-company claim's purpose was undefined; a lead never states who benefits | — | Untested: null-company claim | Mostly no home |
| Nomination decision YES | Partly: no decision field; the bridge design treats the call-site `company_id` as the record of it | Yes | — | — | — | Home found, except R-1's post-separation automation business, which D nominated and E did not |
| Nomination decision NO, with its reason | Yes: no field; a claim cannot be a judgment | Yes: `declined_artifacts` were transient | — | — | None found that would not repurpose a field | No home |
| Nomination event time | Yes: no field. A claim's `recorded_at` is its extraction time. | Yes: no per-decision event existed | — | — | — | **Not observed** (report §10.2) |
| Dossier recording time | — | — | Yes: enumerated as an information unit | Open: SUPPORTED_FACT or OUTSIDE_PACKET | — | No home; reclassified as metadata (§5.1) |
| Party-role label | Yes: no typed field | — | Yes: the subject rule applies to third parties | — | Untested: null-company claim text | No home outside the nominated company's own records |
| Third party's exposure or mechanism | Yes: no third-party record | Yes | Yes: rule 2, except as a step in a company's own chain | — | Untested: null-company claim | Mostly no home; the chain-step exception was used |
| Retained-value determinants, nominated company | — | — | — | — | — | Free-text homes; most losses were operator omissions |
| Retained-value determinants, third party | Partly: `ValidatorRelationship` economics fields cover only that validator relationship | Yes | Yes: rule 2 | — | Untested: null-company claim | Mostly no home |
| Counterevidence and "none found" | Partly: in the claim and edge fields the pilot used, an empty counterevidence list does not say whether anyone looked | — | — | Open: "N/A: none found" (report §10.4) | — | Home for nominated companies |
| Falsifier | — | — | — | — | — | Typed text fields for nominated companies |
| Transmission: target, direction, timing, persistence | Partly: `ScenarioBranch` numbers carry no unit, period, basis or citation, and scenario sets were declined honestly | — | — | Open: typed field versus free text | — | Mostly free text |
| Transmission: unit and accounting basis when unknown | — | — | — | Open: home versus omission (S-A, 22 units per arm) | — | Split |
| Status of an unsupported causal hop (AC-W2) | Yes: `CausalEdge` has no evidence-status field | — | — | — | — | Recoverable only through the cited claims' categories |
| Disagreement without an adversarial challenge | Yes: a synthesis disagreement must cite a challenge on the same edge | Yes: the contract error (report §3, item 5) | — | — | — | Declined |
| Step-4 comparison | Not an artifact question: OD-3 refusal, K10–K12 open, no observed price | — | — | — | — | Refused |

This table is the pre-run statement Revision 3 requires. It is updated only by a recorded revision, never during execution.

---

## 3. Producer paths and transcription

### 3.1 Arm E paths

| Path | Content | Status |
|---|---|---|
| **P1 (tested)** | `extract_state_inception_leads`, then a nomination through `bridge_open_world_lead_to_evidence`, then the company-scoped roles. Unchanged from the pilot. | Usable under an authorization |
| **P2 (proposed; untested)** | For a lead the operator does not nominate, `EvidenceExtractor.extract` called directly with `company_id=None` and the lead's id, in scratch storage. Validators admit null-company claims as citations by nominated companies' records; where they do, those records may cite them. | **Requires the owner's approval of the path and of a rubric purpose before any execution** |

Conditions on P2, if approved:
- **The rubric purpose must be fixed first.** Proposed text for the owner to accept, amend or reject: "one fact stated in the cited document (FACT), or one interpretation (INFERENCE), about a subject that the claim text names or describes, stating whether that subject is named or unidentified; never a guessed company".
- **No field is repurposed.** `claim_type` stays free text and is not used as a role or nomination code. A nomination decision is a judgment, so it is not recorded as a claim.
- **No company is inferred.** P2 leaves `company_id` null, consistent with the bridge design's rule that identity is never guessed.
- **Results are reported per path.** A unit preserved only through P2 is reported as such.
- **Known limits are restated with every result.** No documented query returns null-company claims except by id or citation; claims have no typed party or role field; claims can only be FACT or INFERENCE (report §10.1). A P2 result could show that text can be written. It could not, by itself, show that the information has an adequate home.

### 3.2 Arm T

- **Deterministic replay.** T writes its proposed placements in E's output-contract format. The harness replays them through the production roles and validators in a separate scratch run, with no model call. Each placement is reported as `VALIDATED_STORED`, `REFUSED` (with the validator's reason) or `NOT_REPLAYABLE`.
- **Reporting.** The adjudicators classify placements as before. Reports show proposed placements and demonstrated valid storage separately.
- **Operator choice, made explicitly by the owner:**
  - T reuses E's operator (the pilot design), which costs no extra spawn.
  - T is a fresh instance. This removes the operator overlap at the cost of one spawn per case.
  - Either way, the E/T comparison is reported as measured under that choice.

---

## 4. Exercise design

### 4.1 Consequence exercise (`CONDITIONED_ANALYSIS`)

- Both arms receive the whole packet and the same trigger instruction, byte for byte. The instruction names the change under study by locator and verbatim packet text only. It names no party, beneficiary, direction, slot, category or conclusion.
- **Trigger span rule.** The span is the sentence or sentences of the committed observation's anchor chunk that contain the quoted text of its committed description. At F0 of any authorized run, the span is verified by exact substring match against the packet, then fixed and hashed. If no exact match exists, the case is not run in this mode, and that is recorded. For R-1, the anchor is `HON-Q1FY2026-EARNINGS_RELEASE-chunk-1` (RF-14). The span is not extracted or displayed by this proposal.
- **Proposed instruction, identical for both arms:**

> The packet contains the passage quoted below (document `<document id>`, chunk `<chunk id>`). Treat the development it describes as the change under study. Using only the packet, identify every party that may be exposed to this development (including parties you cannot name, parties that may lose, and parties you consider but would not investigate), how each might benefit or lose, whether any benefit would plausibly persist as shareholder value, and which financial assumptions would move. Mark anything the packet does not establish as unknown or missing, and label hypotheses as hypotheses. Do not use outside knowledge, prices or later events.
>
> Passage: "<verbatim span>"

- **Wording rules.** The instruction keeps Appendix A's wording apart from the change's specification. It does not say whether beneficiaries are known. The span is quoted verbatim, including any management characterization in it. Locators record management statements as such (Revision 2, §4.1).
- **Label.** Every output, record and report line from this mode carries `CONDITIONED_ANALYSIS`. Its results concern consequence tracing for a supplied change. They are never discovery performance.

### 4.2 Discovery exercise

- The whole-document task of Revision 2, Appendix A, is unchanged.
- The report records which change each arm selected and whether the slot's change appears. Nothing more is inferred.
- The label stays `RETROSPECTIVE_DEVELOPMENT`.

### 4.3 What is unchanged

- Revision 2's pool, slots, seeds, rank orders and eight selected cases.
- The three rubric axes, and the step-4 rules of OD-3.
- An authorization may choose either exercise kind for a case, never both under one label.

---

## 5. Instrument clarifications

### 5.1 Three layers of a dossier

| Layer | Content | How it is assessed |
|---|---|---|
| Source evidence | Packet locators: document, chunk, verbatim quotation (a separate field from any description), independence family, management-statement flag | Axis 1, once per locator; the quotation is checked mechanically (§5.6) |
| Interpretation | The operator's statements: change, identity, nomination decision and reason, role, exposure, mechanism, determinants, counterevidence, falsifier, transmission fields | Axes 1 and 2, per unit |
| Exercise metadata | Recording and freeze times, operator, model, prompts and hashes, harness ids | Never classified on Axis 1 or 2; checked deterministically and reported |

- **Recording times are metadata.** A time is reported under the event it measures, for example "dossier freeze, orchestrator-stamped" or "harness processing of nomination N2". It is never relabelled as a decision time.
- **Nomination times are not claimed to be observable.** A model operator writes a dossier in one response, so per-row decision times cannot be observed. A nomination event time can be recorded only if each nomination is a separate event, stamped when it occurs. Revision 3 does not claim that the pilot design can observe this.

### 5.2 Typed fields and faithful free text

- **Field list.** Before execution, every artifact field the exercise may use is listed with one class:
  - **TYPED**: an enum, bool, number, date or datetime, id reference, or tuple of these. The class is derived mechanically from the dataclass annotations.
  - **DEDICATED_TEXT**: a string field whose documented purpose is a single unit type, such as `CausalEdge.falsification_condition` or `ResearchClaim.falsifier`.
  - **GENERAL_TEXT**: every other string field, such as `claim_text`, narratives and unknowns.

  The owner approves the split between DEDICATED_TEXT and GENERAL_TEXT with the field-purpose table.
- **STRUCTURED**: the unit is held in a TYPED or DEDICATED_TEXT field whose meaning matches the unit.
- **FAITHFUL_FREE_TEXT**: the unit is held in a GENERAL_TEXT field, and all five faithfulness rules hold.
- **Effect.** The pilot's largest disagreement boundary (report §5.5) becomes a lookup rather than a judgment. The pilot's frozen labels are not reclassified.

### 5.3 States of a missing or absent value

D's output contract replaces "N/A: <reason>" strings with a typed state object, `{"state": …, "reason": …}`, allowed wherever content is expected, including inside locator lists.

| State | Meaning | Rubric treatment |
|---|---|---|
| `UNKNOWN` | The field applies, and the packet does not establish it | `LABELLED_UNKNOWN`; in the denominator |
| `UNAVAILABLE` | The field applies, and it needs a source type the protocol fixed in advance as not supplied (for example prices or non-issuer sources, Revision 2 §2.5) | `LABELLED_UNKNOWN`, sub-reason "source not supplied"; feeds exit E3; in the denominator |
| `NONE_FOUND` | The operator looked and found nothing, for example counterevidence | A negative-evidence unit; in the denominator, never N/A |
| `NOT_APPLICABLE` | The field does not apply to this party or row; a reason is required | Excluded from the denominator and reported separately |
| Blank | Required content is absent | `BLANK`; reported separately |

- **Both denominators when they differ.** Where an adjudicator disputes an operator's `NOT_APPLICABLE`, the disagreement is recorded. The report then gives both denominators: by the operator's state and by the adjudicator's classification. Neither is chosen silently.
- **Axis 2 gains `N/A`** for units both the operator and the adjudicator treat as not applicable, so that a representation status is never forced onto them.

### 5.4 First-class rows

- Unnamed parties, parties considered and not nominated, and negative evidence remain rows and units.
- No cost measure may drop them, merge them into another party, or move them out of the denominators.

### 5.5 Lossless grouping and shared references

- **Shared locators.** Each locator is written once in a table (`L1`, `L2`, …) and judged once on Axis 1. Each reference to it from a party or transmission row stays a constituent unit with its own id and its own representation status.
- **Group statements.** Determinants in one row that share a state and reason, for example "all seven `UNKNOWN`: packet silent", may be written once. They expand deterministically into seven constituent units with traceable ids.
- **Group classification.** An adjudicator may classify a group once only if the classification holds for every constituent; otherwise each constituent is classified separately. Disagreements are recorded per constituent.
- **Denominators** remain counts of constituent units. Group counts are reported beside them. Grouping reduces writing and reading, not the unit set.

### 5.6 Deterministic checks

These run at each freeze point. A failure blocks the next step for that case and is logged. Nothing is silently repaired.

| Check | Catches (pilot instance in brackets) |
|---|---|
| **Output schema.** Each D, E, T and J output validates against a JSON schema on arrival, including list-typed evidence fields and state objects. | A string where a locator list is required [the enumerator defect, report §3, item 7] |
| **Locators.** Document and chunk ids exist in the packet, and each quotation is an exact substring of its chunk. | Malformed or invented locators |
| **Unit ids.** No duplicates, and none missing. T and J outputs cover exactly the unit set. Part files merge with no gap or overlap. | The five S-A units without a T entry [report §10.3] |
| **Applicability.** A text beginning "N/A" without a `NOT_APPLICABLE` state fails, and so does a `NOT_APPLICABLE` state carrying content. | The 8 S-A units [report §10.4] |
| **Case-specific metadata.** Every case-specific string in a prompt or record (issuer names, tickers, document ids, cutoffs) belongs to that case. | R-1's issuer rule in S-A's units [report §3, item 9] |
| **Output contract against production.** Every contract clause that describes validator behaviour is exercised in the dry run and must match production behaviour. | The null `challenge_key` clause [report §3, item 5] |
| **Script inputs.** V and the other scripts handle every committed input form. | Fetch-manifest entries without files; date-only `as_of` [report §3, item 4] |
| **Time order.** Every cutoff precedes every recording time. Every time carries its kind label (§5.1). | — |

### 5.7 End-to-end placeholder dry run

- **Before any semantic execution**, the full pipeline runs on clearly labelled placeholder content for every case the authorization covers. That includes packet setup, prompt building, the harness, P2 if approved, the enumerator, V, the T replay, part merging and filtering, the J merge, aggregation and the report tables. It uses no model invocation.
- **Seeded defects.** The placeholders include, deliberately, each defect class in §5.6, plus multi-part outputs, a repair round and every state in §5.3.
- **Pass criterion.** Every check fires on its seeded defect and passes on clean placeholders.
- **Record.** A short record of the dry run (inputs, hashes and results) is committed before any semantic run is requested. It measures pipeline correctness only, not semantic cost.

---

## 6. Resource controls

### 6.1 What the pilot used

Figures from `data/slice0_pilot/report/effort.json` and report §5.7.

| | R-1 | S-A | Total | Largest single invocation |
|---|---|---|---|---|
| Invocations (spawns and continuation messages) | 11 | 11 | 22 of 30 | — |
| API calls | 123 | 79 | 202 | 35 |
| Output tokens, API-reported | ≥ 1,865,328 | ≥ 1,191,247 | ≥ 3,056,575 | 318,838 |
| Instance-minutes (first to last call) | 237.1 | 198.5 | 435.6 | 36.2 |
| Saved D, E, T and J outputs (bytes) | 803,587 | 697,535 | 1,501,122 | — |

- **Other observations.** Calendar span: 2026-10-15 03:49 to 2026-10-21 19:54 UTC, with six usage-limit interruptions. Claude Code sent 16 automatic "output token limit" continuations.
- **Usage is a lower bound** for invocations 3, 14, 17 and 21, whose transcripts omit a capped response's usage.
- **Bytes are not tokens.** Saved-output size is reported to keep the two distinct. Most output tokens were reasoning and do not appear in saved files.

### 6.2 Separate ceilings

An execution authorization sets four ceilings, each with its own value:

| Ceiling | Counts |
|---|---|
| Invocations | Every spawn, every continuation message, every resume after an interruption, every repair round and every re-run after a failure |
| API calls | Every model call in a transcript: automatic continuations, calls inside failed or interrupted invocations, and calls of resumed participants |
| Generated output tokens | API-reported output tokens, reasoning included. For stop-rule arithmetic only, a capped response with missing usage counts at the per-response cap of 128,000; the report still gives the recorded figure as a lower bound. |
| Elapsed work | Instance-minutes, and a calendar deadline for the authorization |

- **Sizing.** Values are sized from the per-case figures in §6.1, scaled to the cases and roles authorized. Revision 3's grouping, conditioned task and T replay may change semantic cost in either direction. The dry run cannot estimate it.
- **Cost.** No currency figure is set or reported. The existing access exposes no per-call price, and none is invented.

### 6.3 What the runtime can enforce

| Control | Enforceable in the available runtime? | Consequence |
|---|---|---|
| Invocation ceiling | **Yes, before each call.** The orchestrating session decides whether to spawn or message. | Hard ceiling |
| API calls and output tokens inside one invocation | **No.** The only per-response limit is the fixed 128,000-token output cap, and no per-invocation cap is exposed. Usage is visible only in transcripts, after or between invocations. | Checked at checkpoints with a reserve (§6.4). One invocation can overshoot by its own consumption: in the pilot, up to 35 calls and 318,838 output tokens. |
| Elapsed time | **Measurable.** The runtime lists a tool for stopping background tasks. Its effect on a running subagent, and on partly written outputs, was not tested in the pilot. | Checked between invocations. A mid-invocation stop is relied on only if the dry run shows it works. |
| Account usage limits | **No.** They are set by the account and observed only as interruptions. | Each resume counts as an invocation; each interruption is logged. |
| Reasoning effort | **A setting exists** for subagents. The pilot's call ledger records no effort parameter. | Changing it would change the instrument. It is the owner's explicit choice, identical across arms and declared, never a silent cost lever. |
| Cost in currency | **Not exposed** | Not reported |

### 6.4 Checkpoints and stop rules

- **Before every invocation:**
  - the invocation count plus one must not exceed its ceiling;
  - cumulative API calls and output tokens, plus a reserve equal to the largest single invocation observed so far for that role, must not exceed their ceilings. The pilot maxima are the initial reserves.
- **After every invocation:** usage is read from the transcript and recorded in the ledger, with lower-bound flags where usage is missing.
- **At 75% of any ceiling:** the current step of the current role is finished, no new role or case starts, and the incomplete work is reported.
- **Resumes:** each resume after an interruption counts as an invocation. The authorization sets a maximum number of resumes per role; once it is reached, that role stops and its work is reported as incomplete.
- **Failures:** a deterministic check failure (§5.6) stops that case. A re-run is a logged, counted invocation, never a silent replacement.
- **Completeness:** hard units are never dropped and denominators are never changed to fit a ceiling. Unfinished units are reported as unclassified, with their counts.

### 6.5 Interruptions

Usage-limit interruptions stretched the pilot over six days. A future authorization should state the following in advance:
- a calendar window;
- whether instances may be resumed across a weekly limit;
- that instances run one at a time and save their outputs in parts as they go.

### 6.6 Ambient context

Each instance's context besides its frozen prompt is declared before execution and recorded for each instance:
- the repository's `CLAUDE.md`, with its hash;
- the auto-memory index as delivered, with its exact lines and hash;
- the git-status snapshot: branch and recent commit subjects;
- the Claude Code version, together with its system prompt and tool descriptions as delivered;
- automatic runtime messages, such as output-limit continuations and coordinator wrappers;
- the model identifier and its training cutoff relative to each case's cutoff.

**Limitation, preserved:** transcripts of tool access and participants' statements support an audit of what an instance read and used. They cannot prove that prior knowledge or leaked context had no effect, and every report says so.

---

## 7. Recommended next decision

**The smallest decision this corrected analysis supports is about the instrument, not another run:**

> Accept, amend or reject Revision 3 as the instrument. As part of that decision, say whether path P2 is in scope; if it is, approve, amend or reject its rubric purpose (§3.1).

- **Nothing executes on that decision alone.**
- **Next step if Revision 3 is accepted:** the placeholder dry run (§5.7), which uses no model invocation and needs its own authorization.
- **Any semantic run needs a further authorization** with the §6 ceilings. One example would be a single R-1 consequence exercise.
- **Another multi-case exercise is not the default.** The corrected pilot does not show that more cases would answer a question the instrument decision leaves open.
- **No schema, graph or value-capture RFC is proposed.** A missing artifact alone does not establish that a persisted schema is needed (OD-1).
