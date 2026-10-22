# Slice 0 Protocol — Revision 3

**Status: approved on 2026-10-21 as an exercise instrument, with the owner's clarifications (protocol Appendix E).** The file keeps the name it had as a proposal, so that earlier references stay valid. The proposal as first written is preserved at commit `b3bfa7c`; the clarifications are listed in §0.1 and incorporated in the sections they affect.

**Relation to Revision 2.** Revision 2's text stays unchanged in `docs/SLICE0_CHANGE_TO_CONSEQUENCE_DOSSIER_PROTOCOL.md`, as does its Appendix D pilot authorization. For any future execution, this document amends Revision 2 where they differ. Revision 2's case pool, slots, seeds, rank orders, rubric axes and step-4 rules are unchanged (§4.3).

**What is authorized.**
- **Original authorization, on approval (2026-10-21, Appendix E).** One deterministic placeholder dry run (§5.7), reported in `docs/SLICE0_REVISION_3_DRY_RUN_REPORT.md`. Nothing else:
  - no semantic exercise, case, model participant or invocation, and none of the eight unused pilot invocations;
  - no schema, graph, value-capture or other RFC, and no production workflow;
  - no production change and no canonical-store write.
- **Authorized separately afterwards, and completed:**
  - round 2 of the placeholder dry run (2026-10-21, Appendix F), with no model invocation; reported in the same dry-run report;
  - one P2 transcription diagnostic (2026-10-22, Appendix G), with exactly one semantic invocation; reported in `docs/SLICE0_P2_DIAGNOSTIC_REPORT.md`.
- **Approved separately afterwards, outside this protocol:** Option A, an interim `SHADOW_ONLY` manual research practice (2026-10-22, design review §17). It is a manual practice, not an exercise run under this revision, and it authorizes no schema, interface, source collection or automated workflow. Options B and C remain deferred.
- **Current position (2026-10-22, UTC; see the protocol's date convention):**
  - no further semantic invocation is authorized, including by this status cleanup;
  - the pilot's eight unused invocations remain unused.

Every existing methodology decision, the `SHADOW_ONLY` restriction, the TTM restrictions and every stage gate are unchanged. OD-4 to OD-10, Q2–Q6 and the remaining Q7 items stay open.

**Basis.** The pilot report and its accepted correction of 2026-10-21 (`docs/SLICE0_PILOT_REPORT.md`, §10). The pilot's manifest, raw outputs, original classifications, scripts and historical findings are preserved unchanged.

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

### 0.1 Clarifications on approval (owner, 2026-10-21)

| # | Clarification | Section |
|---|---|---|
| C-1 | Trigger neutrality means adding nothing beyond the source. A verbatim passage keeps any party or direction it already states, with its attribution. This removes the conflict between quoting verbatim and naming no party or direction. | §4.1 |
| C-2 | Selection-bias wording distinguishes the earlier Corpus V1 adjudications, which case selection could see, from the later Slice 0 pilot adjudications, which did not yet exist at selection | §1 |
| C-3 | P2's rubric purpose is approved for this exercise only. It is not approval of a general value-capture schema or production workflow. | §3.1 |
| C-4 | P2 eligibility does not depend on whether the same lead also produced a nomination. Nomination is preserved separately and never encoded as a source claim. | §3.1 |
| C-5 | A future semantic run uses a fresh T operator. No T operator is invoked now. | §3.2 |
| C-6 | T replay is an honest validation check: supplied content and mechanical reference substitution only, five outcomes kept separate, and `NOT_REPLAYABLE` with the missing requirement | §3.2 |
| C-7 | Resource controls: hard and soft limits stated separately; maxima are planning reserves, not bounds; when another invocation is prohibited; conservative accounting of missing usage; a fixed warning-threshold rule; cancellation unverified; no semantic run until its budget and possible overshoot are accepted | §6.2–§6.4 |

### 0.2 Corrections after the placeholder dry run (2026-10-21)

These record what the dry run found (`docs/SLICE0_REVISION_3_DRY_RUN_REPORT.md`, §4). None is a methodology change.

| # | Correction | Section |
|---|---|---|
| D-1 | The counterevidence cell of the coverage table is corrected: causal edges distinguish "none found" from "not assessed" | §2 |
| D-2 | Axis 1 had no evidence status for `NONE_FOUND`. It was recorded as open, and then resolved by the owner (§0.3, R2-1). | §5.3 |
| D-3 | The output contracts as exercised are written down | Appendix A |

### 0.3 Changes under the owner's authorization of 2026-10-21 (protocol Appendix F)

| # | Change | Section |
|---|---|---|
| R2-1 | New Axis-1 status `REPORTED_NONE_FOUND`, for this exercise only. A `NONE_FOUND` state must declare its search; a missing scope is a recorded deficiency. | §5.3 |
| R2-2 | Every output's structure and required metadata are validated before enumeration or replay. A missing required field is distinguished from a permitted unknown. | §5.6 |
| R2-3 | Quotations must be non-empty strings. Document–chunk ownership is checked against the packet's chunk records. | §5.6 |
| R2-4 | An edge addition needs an explicit cause target resolving to exactly one existing cause. A placement counts as stored only if its content is found in the intended location. | §3.2 |
| R2-5 | Findings are BLOCKING or DEFICIENCY. Only search-record gaps are deficiencies. | §5.6 |
| R2-6 | Contracts updated: search object, counterexample, required cause target | Appendix A |

---

## 1. Two questions, kept apart

| Question | What it asks | What the pilot shows |
|---|---|---|
| **Discovery** | Given a whole document, which change does an operator treat as the economic change? | One observation: in R-1, both arms chose Honeywell's portfolio transformation, not the Middle East effect the slot was selected for. This is not a performance measure. The exercise is retrospective. Eligibility for the slot was assigned by readers who already knew the earlier Corpus V1 adjudications of these items (Revision 2, §2.7). The Slice 0 pilot's own adjudications came later and played no part in selection. |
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
| Counterevidence and "none found" | Partly: on a claim, an empty counterevidence list does not say whether anyone looked. A causal edge must supply `contradictory_evidence_ids` explicitly, and an empty list there means none was found (`causal_analyst.py:309-315`; corrected after the dry run, §0.2). | — | — | Open: "N/A: none found" (report §10.4) | — | Home for nominated companies |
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
| **P1 (tested in the pilot)** | `extract_state_inception_leads`, then a nomination through `bridge_open_world_lead_to_evidence`, then the company-scoped roles. Unchanged from the pilot. | Usable under an authorization |
| **P2 (approved for this exercise, C-3)** | `EvidenceExtractor.extract`, called directly in scratch storage with `company_id=None`, `change_candidate_id=None` and the lead's id | Exercised only by the placeholder dry run. No general schema or workflow is approved. |

- **Approved rubric purpose (owner, 2026-10-21; this exercise only).** A null-company claim may hold "a source-grounded FACT, or an explicitly labelled INFERENCE, about a named or described subject, with `company_id=None`".
  - A FACT cites packet evidence that locates the statement.
  - An INFERENCE has category INFERENCE and says in its text that it is an inference.
  - The subject is named as the source names it, or described; it is never a guessed company.
  - This is not approval of a general value-capture schema or a production workflow.
- **Eligibility does not depend on nomination (C-4).** One development can concern nominated parties and unnamed or non-nominated parties. The operator may record P2 claims from any lead, including a lead that also produced a P1 nomination.
- **Nomination is preserved separately.** E's output lists every nomination decision, YES or NO, with its reason, in `nomination_decisions`. The harness logs this list as exercise data. It is not an engine record, and a nomination judgment is never encoded as a source claim.
- **Production validators decide where null-company claims may be cited.** Where a company-scoped record cites one, the observed behaviour is reported for that consumer only.
- **No field is repurposed.** `claim_type` stays free text and is not used as a role or nomination code.
- **Results are reported per path.** A unit preserved only through P2 is reported as such.
- **Known limits are restated with every result.** No documented query returns null-company claims except by id or citation. Claims have no typed party or role field. Claims can only be FACT or INFERENCE (report §10.1). A P2 result can show that text can be written and stored. By itself it cannot show that the information has an adequate operational home.

### 3.2 Arm T and transcription replay

- **Operator (C-5).** If a future semantic run is authorized, T is a fresh instance, neither D nor E. No T operator is invoked under the current authorization.
- **Placement format.** For each unit, T either records no placement, giving the obstacle, or proposes one. A proposal names:
  - the target, either a new record or an augmentation of a named frozen E record;
  - the artifact type and the field;
  - every value the production role needs, in E's output-contract format.
- **Replay rules (C-6).** The harness replays each proposal through the production roles and validators, in a scratch store separate from the frozen E run.
  - It uses only content T supplied explicitly, plus mechanical reference substitution: local keys become engine ids. For an augmentation, the frozen E record's own raw content, unchanged, is combined with the proposed content.
  - It never invents a required value, evidence, an assumption or a supporting record to make a proposal pass. It does not rely on a production fallback that would supply content the proposal lacks. For example, the extractor attaches the source document to a FACT that cites no evidence; replay instead requires a FACT proposal to cite its evidence.
  - Frozen E records are never rewritten. Their hashes are checked before and after replay.
- **Five outcomes, kept separate:**

| # | Question | Outcomes | Decided by |
|---|---|---|---|
| 1 | Was a placement proposed? | `PLACEMENT_PROPOSED` / `NO_PLACEMENT_PROPOSED` (with T's obstacle) | T's log |
| 2 | Does the proposal supply enough to construct the record? | `CONSTRUCTIBLE` / `NOT_REPLAYABLE`, with each missing requirement named | Deterministic pre-check against the role's required inputs |
| 3 | Did production validation accept and store it? | `VALIDATED_STORED` / `REFUSED`, with the validator's reason | Production roles and repositories |
| 4 | Is it semantically faithful? | Axis 2 classes | Adjudicators only. It is never inferred from outcome 3. |
| 5 | Which existing interfaces retrieve it? | For each interface: `RETURNED` / `NOT_RETURNED` (by id; by company query as of the cutoff) | Deterministic queries |

- **Targets are explicit (R2-4).** Adding an edge requires a `cause_id`. It must resolve to exactly one cause in the frozen raw output and exactly one cause in the stored analysis. A missing, unresolvable or ambiguous target is `NOT_REPLAYABLE`, with the requirement stated; no default target is ever chosen. Analysis-level unknowns need no cause target.
- **Storage means the content is where it was aimed (R2-4).** After production processing, the placed content must be found field by field in the intended location of the stored record: an edge in its cause, an unknown in the analysis's unknowns, a disagreement with its edge and challenge, a claim with its text, type, category, null company, lead and evidence. The only allowance is production's documented whitespace stripping. A change in record or edge counts is never evidence of placement. Content that production rejected or moved is `REFUSED`, even if the record itself was stored.
- **Validation is not faithfulness.** Passing validation does not establish semantic faithfulness, or that the information has an adequate operational home.

---

## 4. Exercise design

### 4.1 Consequence exercise (`CONDITIONED_ANALYSIS`)

- Both arms receive the whole packet and the same trigger instruction, byte for byte. The instruction names the change under study by locator and verbatim packet text only.
- **Neutrality (C-1)** means the instruction adds no beneficiary, direction or conclusion beyond the source, and names no slot or category.
  - The quoted passage is the source's own wording. If it names parties or describes a direction, that wording is retained, together with its attribution: document, chunk, and the source as the packet states it (for example, a management statement).
  - The instruction's own words name no party and state no direction.
- **Trigger span rule.** The span is the sentence or sentences of the committed observation's anchor chunk that contain the quoted text of its committed description. At F0 of any authorized run, the span is verified by exact substring match against the packet, then fixed and hashed. If no exact match exists, the case is not run in this mode, and that is recorded. For R-1, the anchor is `HON-Q1FY2026-EARNINGS_RELEASE-chunk-1` (RF-14). The span is not extracted or displayed by this proposal.
- **Proposed instruction, identical for both arms:**

> The packet contains the passage quoted below (document `<document id>`, chunk `<chunk id>`; source as stated in the packet: `<attribution>`). Treat the development it describes as the change under study. Using only the packet, identify every party that may be exposed to this development (including parties you cannot name, parties that may lose, and parties you consider but would not investigate), how each might benefit or lose, whether any benefit would plausibly persist as shareholder value, and which financial assumptions would move. Mark anything the packet does not establish as unknown or missing, and label hypotheses as hypotheses. Do not use outside knowledge, prices or later events.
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
| `NONE_FOUND` | The operator reports finding no matching evidence within a declared search scope, for example counterevidence | Axis 1 `REPORTED_NONE_FOUND` (below); in the denominator, never N/A |
| `NOT_APPLICABLE` | The field does not apply to this party or row; a reason is required | Excluded from the denominator and reported separately |
| Blank | Required content is absent | `BLANK`; reported separately |

- **Both denominators when they differ.** Where an adjudicator disputes an operator's `NOT_APPLICABLE`, the disagreement is recorded. The report then gives both denominators: by the operator's state and by the adjudicator's classification. Neither is chosen silently.
- **Axis 2 gains `N/A`** for units both the operator and the adjudicator treat as not applicable, so that a representation status is never forced onto them.
- **`REPORTED_NONE_FOUND` (owner, 2026-10-21; this exercise only; R2-1).** This Axis-1 status means the operator reports finding no matching evidence within a declared search scope.
  - **The search is declared.** A `NONE_FOUND` state carries `search: {question, scope, description}`. `scope` lists packet `documents` and/or `chunks`, and `description` is the operator's own account of the search. Nothing else is recorded. No search log is invented, and no completeness may be claimed: any other key is a BLOCKING finding.
  - **A missing search is a deficiency, never a completed search.** A missing search, an empty scope, or a missing question or description is a recorded DEFICIENCY. The unit carries `SCOPE_MISSING` or `FIELDS_MISSING` into aggregation and the report. A scope outside the packet is BLOCKING.
  - **What it is not.** It is not a supported fact that evidence does not exist. It is not affirmative evidence against an economic hypothesis. It does not establish independent corroboration.
  - **It stays in the applicable-unit denominator.**
  - **Adjudicators may disagree.** An adjudicator may classify the unit otherwise, for example `CONTRADICTED`, and cite a counterexample (`chunk` and `quote`). The disagreement and the counterexample are both preserved, and neither is resolved.
  - **Scope of the change.** The pilot's frozen labels are not rewritten. This changes the exercise rubric only, not production categories or investment methodology.

### 5.4 First-class rows

- Unnamed parties, parties considered and not nominated, and negative evidence remain rows and units.
- No cost measure may drop them, merge them into another party, or move them out of the denominators.

### 5.5 Lossless grouping and shared references

- **Shared locators.** Each locator is written once in a table (`L1`, `L2`, …) and judged once on Axis 1. Each reference to it from a party or transmission row stays a constituent unit with its own id and its own representation status.
- **Group statements.** Determinants in one row that share a state and reason, for example "all seven `UNKNOWN`: packet silent", may be written once. They expand deterministically into seven constituent units with traceable ids.
- **Group classification.** An adjudicator may classify a group once only if the classification holds for every constituent; otherwise each constituent is classified separately. Disagreements are recorded per constituent.
- **Denominators** remain counts of constituent units. Group counts are reported beside them. Grouping reduces writing and reading, not the unit set.

### 5.6 Deterministic checks

These run at each freeze point, and nothing is silently repaired.
- **Severity (R2-5).** A BLOCKING finding stops the next step for that case and is logged. A DEFICIENCY is recorded on the unit and reported. Only gaps in a `NONE_FOUND` search record are deficiencies.
- **Structure first (R2-2).** Every D, E, T and J output's declared structure and required metadata are validated before enumeration or replay.
  - A dossier requires `case_id`, `exercise_label` and `cutoff_applied`, and these must match the case.
  - It also requires every party and transmission field and all seven determinants.
  - An absent key is a missing required field. An explicit blank or a state object is a permitted unknown.

| Check | Catches (pilot instance in brackets) |
|---|---|
| **Output schema.** Each D, E, T and J output validates against a JSON schema on arrival, including list-typed evidence fields and state objects. | A string where a locator list is required [the enumerator defect, report §3, item 7] |
| **Locators (R2-3).** Each quotation is a non-empty string and an exact substring of its chunk. The chunk belongs to the named document according to the packet's chunk records, never by identifier prefix. | Malformed or invented locators; a document named with another document's chunk |
| **Unit ids.** No duplicates, and none missing. T and J outputs cover exactly the unit set. Part files merge with no gap or overlap. | The five S-A units without a T entry [report §10.3] |
| **Applicability.** A text beginning "N/A" without a `NOT_APPLICABLE` state fails, and so does a `NOT_APPLICABLE` state carrying content. | The 8 S-A units [report §10.4] |
| **Case-specific metadata.** Every case-specific string in a prompt or record (issuer names, tickers, document ids, cutoffs) belongs to that case. | R-1's issuer rule in S-A's units [report §3, item 9] |
| **Output contract against production.** Every contract clause that describes validator behaviour is exercised in the dry run and must match production behaviour. | The null `challenge_key` clause [report §3, item 5] |
| **Script inputs.** V and the other scripts handle every committed input form. | Fetch-manifest entries without files; date-only `as_of` [report §3, item 4] |
| **Time order.** Every cutoff precedes every recording time. Every time carries its kind label (§5.1). | — |

### 5.7 End-to-end placeholder dry run

- **Authorized on 2026-10-21 (protocol Appendices E and F) and reported in `docs/SLICE0_REVISION_3_DRY_RUN_REPORT.md`.** It runs in a new, isolated scratch directory on clearly synthetic fixtures. Deterministic fixtures replace every model output. No real case, source fetch, model participant or canonical-store write is involved.
- **Scope.** The pipeline from packet setup to the report tables, including P2, the deterministic checks of §5.6, the T replay of §3.2, part merging, and aggregation with disagreements and unfinished units.
- **Seeded defects.** The fixtures deliberately include each defect class in §5.6, multi-part outputs, and every state in §5.3.
- **Pass criterion.** Every check fires on its seeded defect and passes on clean fixtures.
- **What a pass means.** A pass shows pipeline correctness only. It does not show semantic cost or useful economic reasoning, and a storable synthetic record does not demonstrate either.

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

### 6.2 Separate ceilings: which are hard, and which can overshoot

An execution authorization sets each ceiling separately, and it also accepts the possible overshoot (§6.4). Until the owner explicitly accepts both a budget and its possible overshoot, no semantic run is authorized.

| Ceiling | What counts | Kind | Can it be exceeded? |
|---|---|---|---|
| Invocations | Every spawn, continuation message, resume after an interruption, repair round and re-run after a failure | **Hard.** It is checked before each call, which the orchestrating session alone makes. | No |
| Calendar deadline | Wall-clock time by which no new invocation may start | **Hard for starting invocations** | An invocation already running when the deadline passes can finish after it |
| API calls | Every model call in a transcript: automatic continuations, calls inside failed or interrupted invocations, and calls of resumed participants | **Soft.** It is read from transcripts only between invocations. | Yes, by everything the in-flight invocation does |
| Generated output tokens | API-reported output tokens, reasoning included, counted conservatively (below) | **Soft**, as above | Yes, as above |
| Instance-minutes | First to last call of each invocation | **Soft**, as above | Yes, as above |

- **Maxima are not bounds.** The pilot's largest single invocation used 35 API calls, 318,838 output tokens and 36.2 minutes. These figures are planning reserves. A future invocation can exceed them, and nothing in the runtime prevents that.
- **Missing usage is counted conservatively, for stop rules only:**
  - a response whose usage is missing counts as 128,000 output tokens, the per-response cap;
  - an invocation whose API-call count cannot be read counts as the largest per-invocation count seen so far;
  - if an invocation's transcript cannot be read at all, no further invocation starts until the owner decides.

  Reports still give recorded figures, marked as lower bounds where usage is missing.
- **Sizing.** Ceilings are sized from the per-case figures in §6.1, scaled to the authorized cases and roles. Revision 3's grouping, conditioned task and T replay may change semantic cost in either direction, and the dry run cannot estimate it.
- **Cost.** No currency figure is set or reported. The existing access exposes no per-call price, and none is invented.

### 6.3 What the runtime can enforce

| Control | In the available runtime | Treatment |
|---|---|---|
| Starting an invocation | **Enforceable.** The orchestrating session decides whether to spawn or send a message. | Hard limits apply here |
| API calls and output tokens inside one invocation | **Not enforceable.** The only per-response limit is the fixed 128,000-token output cap. No per-invocation cap is exposed, and usage is visible only afterwards, in transcripts. | Soft limits |
| Interrupting a running invocation | **Unverified.** The runtime lists a tool for stopping background tasks. It was not tested, and no model is launched merely to test it. | Not assumed. No rule relies on interruption. |
| Account usage limits | **Not controllable.** They are observed only as interruptions. | Each resume counts as an invocation; each interruption is logged. |
| Reasoning effort | **A setting exists** for subagents. The pilot's call ledger records no effort parameter. | Changing it would change the instrument. Only the owner may change it, identically across arms and declared, never as a silent cost lever. |
| Cost in currency | **Not exposed** | Not reported |

### 6.4 When another invocation is prohibited

- **Run instances one at a time.** At most one invocation is in flight, so a soft limit can be exceeded by at most that one invocation's usage. That amount has no verified bound. The authorization's acceptance of overshoot refers to it.
- **Before every invocation**, the orchestrating session checks the ledger. No invocation of any kind starts, including continuations, resumes and repair rounds, if any of the following holds:
  1. the invocation count plus one would exceed the invocation ceiling;
  2. the calendar deadline has passed;
  3. for any soft ceiling, the conservative cumulative figure plus the planning reserve (the largest single invocation seen so far, initially the pilot maxima) would exceed the ceiling;
  4. any ceiling's warning threshold, 75%, has been reached;
  5. a deterministic check (§5.6) has failed for that case;
  6. an earlier invocation's usage cannot be accounted for (§6.2);
  7. the role has used its maximum number of resumes, set by the authorization.
- **At the warning threshold**, the in-flight invocation is not interrupted, because no verified mechanism exists. Its usage is recorded when it returns, and nothing further starts. There is no instruction to "finish the step": whatever is unfinished stays unfinished and is reported with its unit counts. Continuing requires the owner's explicit new budget.
- **After every invocation**, usage is read from the transcript and recorded in the ledger, with lower-bound flags where it is missing.
- **Failures.** A re-run is a logged, counted invocation, never a silent replacement.
- **Completeness.** Hard units are never dropped and denominators are never changed to fit a ceiling. Unfinished units are reported as unclassified, with their counts.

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

## 7. Next decision

The decision this section originally recommended was taken on 2026-10-21 (protocol Appendix E): Revision 3 was approved with clarifications, and the placeholder dry run was authorized. The dry-run report states whether the instrument is mechanically ready and identifies the smallest unresolved question. No case is scheduled and no RFC is commissioned automatically.

- **No schema, graph or value-capture RFC is proposed.** A missing artifact alone does not establish that a persisted schema is needed (OD-1).

---

## Appendix A — Output contracts as exercised by the placeholder dry run (2026-10-21)

The contracts the dry run exercised (D-3), as amended in round 2 (R2-6). Fixtures: `data/slice0_rev3_dryrun/fixtures/PH-1/` and `PH-3/`.

**Dossier (Arm D).**
- **Top-level keys:** `case_id`, `exercise_label`, `cutoff_applied`, `locators`, `change`, `parties`, `transmission` and `prior_exposure_declaration`.
- **Locator:** `id`, `document`, `chunk`, `quote`, `description`, `independence_family` and `management_statement`. The quote must be a non-empty string and an exact substring of its chunk, and the chunk must belong to the named document in the packet records.
- **Evidence fields** (change, party, transmission, determinant and counterevidence): a list of locator ids, or a state object.
- **State object:** `{"state": UNKNOWN | UNAVAILABLE | NONE_FOUND | NOT_APPLICABLE, "reason": <non-empty>}`. `NONE_FOUND` also carries `"search": {"question", "scope": {"documents"?: [...], "chunks"?: [...]}, "description"}`. No other keys are allowed.
  - Any field that takes content may take a state object instead.
  - An empty field is blank.
  - No "N/A" text is allowed anywhere.
- **Party:**
  - `row`;
  - `identity`: `{"kind": "NAMED", "name"}` or `{"kind": "UNIDENTIFIED", "description"}`;
  - `nominated`: `{value, reason}`;
  - `role_hypothesis`, `exposure`, `potential_benefit_or_loss`, `falsifier` and `evidence`;
  - `retained_value`: `{<determinant>: {status, text, evidence, category} | state}`;
  - `retained_value_groups`: `[{determinants: [...], state}]`. Each determinant appears exactly once, either individually or in one group.
  - `counterevidence`: `{text, evidence}` or a state;
  - `categories`.
- **Transmission row:** as Revision 2 §5, with state objects allowed.

**Enumeration.**
- **Source evidence:** `SRC-<locator id>`.
- **Interpretation:**
  - case level: `C-CUT`, `C-CHG` and `C-REF-<locator id>`;
  - each party row: `-ID`, `-NOM`, `-ROLE`, `-EXP`, `-MECH`, `-CTR`, `-FAL`, `-RV1` to `-RV7`, and `-REF-<locator id>`, or `-EV` when the row's evidence is a state;
  - each transmission row: `-TGT` to `-MISS`, and `-REF-<locator id>`.
- **Grouping:** units expanded from a group keep the group's id. Collapsing them must reproduce the group exactly.
- **Exercise metadata:** `M-*`, never classified.

**Engine arm (Arm E).** The pilot's contract (`data/slice0_pilot/prompts/templates/E_output.txt`), plus:
- `nomination_decisions`: `[{party, value, reason, lead_key}]`, logged as exercise data;
- `unnominated_extractions`: `[{key, lead_key, extraction}]`, for P2;
- a synthesis disagreement requires a `challenge_key` whose challenge targets the disagreement's `causal_edge_key`.

**Transcription (Arm T).**
- **Log format:** `transcription: [{unit, placement | null, obstacle}]`.
- **Placement kinds** with a replay handler:
  - `P2_CLAIM`: `{lead_key, extraction}`, with exactly one fact or inference;
  - `AUGMENT_CAUSAL`: `{company_id, cause_id, add_edges}` and/or `{company_id, add_unknowns}`. `cause_id` is required whenever edges are added;
  - `AUGMENT_SYNTHESIS_DISAGREEMENT`: `{company_id, disagreement: {description, causal_edge_key, challenge_key}}`.
- **Other kinds** are `NOT_REPLAYABLE` until a handler exists.

**Adjudication parts (J).**
- **Part format:** `{part, first_unit, last_unit, rows: [{unit, evidence, representation_E, representation_T, engine_items, counterexample?}]}`.
- **`evidence`** takes an Axis-1 status, including `REPORTED_NONE_FOUND`. That status is allowed only where the operator reported `NONE_FOUND`.
- **`counterexample`** is `{chunk, quote, note?}`.
- **Units after the last declared part** are unfinished. They are reported, not dropped.
