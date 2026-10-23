# Q2 Stage 2 Pilot Protocol: Targeted Reading of Three Flagged Cases

**Current status (2026-10-23 UTC): AUTHORIZED, EXECUTED AND CLOSED.** This is Revision 2.

**What was authorized and done.** The owner authorized each step separately, and each was completed:
- preparation, recorded in §12;
- the bounded execution, recorded in §13.

**Records:**
- the authorization: [`AUTHORIZATION.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/AUTHORIZATION.md);
- the report: [`PILOT_REPORT.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/PILOT_REPORT.md);
- the additive reporting corrections: [`REPORTING_CORRECTIONS.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/REPORTING_CORRECTIONS.md);
- the source check: [`SOURCE_CHECK_MEMO.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/SOURCE_CHECK_MEMO.md);
- the owner's disposition: [`OWNER_DISPOSITION.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/OWNER_DISPOSITION.md).

**What the owner accepted.** Only the narrow, cited source descriptions D-1 to D-5. D-6 is deferred. D-7 created one separate pending item, PILOT-POST-1.

**The pilot is closed:**
- no further calls, collection or research are commissioned;
- the 153 Stage 1 review items stay pending.

**Q2 operational rules remain unapproved, and Q2 remains unresolved.**

**Merge status:** this research record was merged into `master` as `5ff49fb` (PR #41) on 2026-10-23. See [`IMPLEMENTATION_PLAN.md` §10.12](IMPLEMENTATION_PLAN.md#1012-q2k12-share-count-suitability-evidence-study-and-bounded-stage-2-pilot-research-record-merged-2026-10-23-utc).

**Status history.** The statements below are kept as dated history, superseded by the current status above.

**Status when proposed: PROPOSED — UNAPPROVED.** Revisions 1 and 2, 2026-10-23, before each authorization.

**Preparation authorization (history): a bounded preparation phase only** (owner authorization of 2026-10-23):
- correcting this protocol;
- building and testing the standard-library tooling in [`diagnostics/q2_share_count_study/stage2_pilot/`](../diagnostics/q2_share_count_study/stage2_pilot/);
- collecting exactly the nine SEC documents in §3.2;
- constructing the packets deterministically;
- committing the tooling, checks, protocol corrections and manifests.

**Execution, authorized separately by the owner on 2026-10-23 under Revision 2 at `e56b067`, with conditions:** six Messages and six token-count attempts under §6 and §7, using an already configured credential. The owner is the only reviewer, and nothing is adopted automatically. The authorization is recorded verbatim in [`stage2_pilot/execution/AUTHORIZATION.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/AUTHORIZATION.md); the execution record is §13.

**What remained not authorized at execution (history; still in force):**
- adjudication, adoption or resolution of any reading or review item;
- further collection, packet expansion or additional cases;
- Stage 2 at large.

**Baseline:** the corrected Stage 1 artifacts at commit `de94ea0d0a7500d227789ef0772252f5030a8515`, in [`diagnostics/q2_share_count_study/corrected/`](../diagnostics/q2_share_count_study/corrected/). The diagnostic repair is enough to design this protocol. It does not validate the economic interpretation of any measurement. Every Stage 1 artifact is preserved and read-only to this pilot.

**Gates:** all unchanged. Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, the S0 gate is not passed, and Q2 is unresolved.

### Revision history

| Revision | Commit | Change |
|---|---|---|
| 1 | `de85a50` | Initial proposal. |
| 2 | `2796219` | Owner's five instrument corrections (2026-10-23): (1) agreement is reported per sub-question, free text stays unassessed, and there is no case-level "concordant reading"; (2) missing evidence is expressible (`NOT_FOUND_IN_PACKET`), with answer-set integrity and response states; (3) context is bound to each cited statement; (4) executable multi-range source binding, frozen before fetching; (5) budget claims corrected against current official documentation. |

## 1. Purpose and limits

**This pilot is exploratory and targeted.** It asks three narrow reading questions about three filings, selected **after Stage 1 results were seen**.

**It cannot:**
- estimate how often any pattern occurs;
- establish general extraction accuracy;
- justify, calibrate or test any suitability threshold or tolerance;
- assess suitability;
- normalize, correct, rescale or replace any value;
- rewrite or resolve any claim.

**What a supported reading would be.** Even a well-supported reading is a *proposed research conclusion* that needs human review. It is not permission to change Stage 1 outputs, production facts or valuation inputs.

**All 153 Stage 1 review items stay pending** (`corrected/semantic_review_items.csv`). The three questions in §2 overlap four post-result trigger items: two for MCD, one for WMT and one for JNJ. Those four also stay pending until a reviewer acts under X2-7. This pilot does not start Stage 2 for any item.

## 2. Cases, accessions, periods and questions

**Common to all three cases:** each is the original 10-K selected in Stage 1 Arm A. The facts are those extracted in Stage 1, taken from `corrected/facts.csv`, entity-level unless dimensions are shown.

**Authoritative copy.** The cases, questions, sub-questions and permitted answers are frozen in [`pilot_rules.json`](../diagnostics/q2_share_count_study/stage2_pilot/pilot_rules.json) (§3.3). This section restates them.

### Case MCD

**Filing:** McDonald's Corp (CIK 63908), accession `0000063908-26-000035`, form 10-K. The fiscal period is 2025-01-01..2025-12-31, and E = 2025-12-31.

**The facts in question,** all in context `c-1` (period 2025-01-01..2025-12-31):

| Element | Unit | `decimals` | Value |
|---|---|---|---|
| `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding` | shares | 1 | 716.4 |
| `us-gaap:WeightedAverageNumberOfSharesOutstandingBasic` | shares | 1 | 713.4 |
| `us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements` | shares | −5 | 3000000.0 |
| `us-gaap:EarningsPerShareDiluted` | USD/shares | 2 | 11.95 |

**Question (owner's wording):** "What do the filing's presentation units, contexts and accompanying disclosures establish about the weighted-average share figures and their difference from the tagged increment?"

**Fixed sub-questions:**
- **MCD-1.** What presentation unit, if any, does the filing state for the weighted-average share rows in which these facts appear? *(Free text bound to quotations, or `UNRESOLVED`.)*
- **MCD-2.** Does the packet establish that the two weighted-average facts and the increment fact are expressed in the same unit or in different units? `SAME`, `DIFFERENT` or `UNRESOLVED`.
- **MCD-3.** Read in the units the packet establishes, is the difference between the diluted and basic weighted averages consistent with the tagged increment for the same period? `CONSISTENT`, `INCONSISTENT` or `UNRESOLVED`.

### Case WMT

**Filing:** Walmart Inc. (CIK 104169), accession `0000104169-26-000055`, form 10-K. The fiscal period is 2025-02-01..2026-01-31, and E = 2026-01-31.

**The facts in question:**

| Element | Context | Period | Dimensions | Unit | `decimals` | Value |
|---|---|---|---|---|---|---|
| `us-gaap:CommonStockSharesOutstanding` | `c-56` | instant 2026-01-31 | `us-gaap:StatementEquityComponentsAxis=us-gaap:CommonStockMember` | shares | −6 | 7969000000 |
| `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding` | `c-1` | 2025-02-01..2026-01-31 | none | shares | −6 | 8022000000 |
| `us-gaap:WeightedAverageNumberOfSharesOutstandingBasic` | `c-1` | 2025-02-01..2026-01-31 | none | shares | −6 | 7983000000 |

No entity-level (non-dimensional) `CommonStockSharesOutstanding` fact at 2026-01-31 was extracted.

**Question (owner's wording):** "What do the dimensions and related disclosures establish about the period-end share count? Can it be interpreted without assuming that dimensional facts should be summed?"

**Fixed sub-questions:**
- **WMT-1.** According to the packet's labels, presentation and disclosures, what does the member `us-gaap:CommonStockMember` on `us-gaap:StatementEquityComponentsAxis` identify for this fact? *(Free text bound to quotations, or `UNRESOLVED`.)*
- **WMT-2.** Does the packet contain a source statement of common shares outstanding at 2026-01-31 that is not expressed through that dimension? Answer one of:
  - `AFFIRMATIVE_STATEMENT_FOUND`: requires a surviving supporting quotation;
  - `NOT_FOUND_IN_PACKET`: requires the status `NOT_FOUND_IN_PACKET`, no supporting quotation, and a precise explanation of what is missing;
  - `UNRESOLVED`.

  **Revision 2 change.** The Revision 1 value `NO` is removed. "Not found in the supplied packet" is a statement about the packet, which is an excerpt selection. It is never a statement by the filing, and never evidence that the filing contains no such statement.
- **WMT-3.** Can the period-end count of common shares outstanding at 2026-01-31 be read from the packet *without* summing dimensional facts? `YES`, `NO` or `UNRESOLVED`. A `YES` must identify the single statement or fact it relies on, and must not assume that any summation is valid.

### Case JNJ

**Filing:** Johnson & Johnson (CIK 200406), accession `0000200406-26-000016`, form 10-K. The fiscal period is 2024-12-30..2025-12-28, and E = 2025-12-28.

**The facts in question,** all in context `c-1` (period 2024-12-30..2025-12-28):

| Element | Unit | `decimals` | Value |
|---|---|---|---|
| `us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements` | shares | −5 | 124100000 |
| `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding` | shares | −5 | 2429400000 |
| `us-gaap:WeightedAverageNumberOfSharesOutstandingBasic` | shares | −5 | 2407400000 |
| `us-gaap:AntidilutiveSecuritiesExcludedFromComputationOfEarningsPerShareAmount` | shares | 2 | 0 |

**Question (owner's wording):** "What quantity does the tagged increment represent, and is it comparable to diluted-minus-basic for the selected period?"

**Fixed sub-questions:**
- **JNJ-1.** How does the packet label or describe the quantity reported as the tagged increment for this period? *(Free text bound to quotations, or `UNRESOLVED`.)*
- **JNJ-2.** Does the packet establish that this quantity is the increment *included* in the diluted weighted average for 2024-12-30..2025-12-28? `YES`, `NO` or `UNRESOLVED`. For `NO`, the interpretation states the quantity the packet indicates instead.
- **JNJ-3.** Is the tagged quantity comparable to diluted minus basic for the same period? `COMPARABLE`, `NOT_COMPARABLE` or `UNRESOLVED`.

**The sub-questions are fixed before any packet is built.** They deliberately include no hypothesis about a cause (for example, no mention of splits, tagging errors or excluded instruments).

## 3. Source packets

### 3.1 Existing hash-verified local files (no collection needed)

| Case | File | sha256 |
|---|---|---|
| MCD | `mcd-20251231_htm.xml` (extracted XBRL instance) | `ac8ef07147a41f566f1cb45c880fd4ef384c7270145c4b50d4b4bae7e413ebc3` |
| MCD | `index.json` (filing index) | `26e73b80452bf997a3818f8f1fa709d81ed8fed00ff39f1ae8a16c322eaab18b` |
| WMT | `wmt-20260131_htm.xml` | `07c72faa90cf8515eb1ff1ca264361ca8741c2663202d2f5a25ff9c694f4ef67` |
| WMT | `index.json` | `a576f2522e5bd9698c17e712340afd9e2a23be5baf006f3ddb217cd7764eb7b3` |
| JNJ | `jnj-20251228_htm.xml` | `37d6dddc840c2dc70cbb41d1d9fbfca17bdf0a0f3ae9cac4593b3b7c655937c9` |
| JNJ | `index.json` | `73c7e9b1f3dfb556f3477a8934c912a7eb52cf35345e044442824e2353a0cafb` |

All six are under the git-ignored `data/q2_share_count_study/raw/` and listed in `retrieval_manifest.json`. The instances supply packet **Part A** (§3.3). The packet builder refuses an instance whose sha256 differs.

### 3.2 The nine documents (collection authorized for preparation)

**Why they are needed.** The extracted instance carries no presentation text, table headings, inline-XBRL `scale` or `format` attributes, labels or disclosures. All three questions depend on those. The filing indexes already held locally name the documents:

| Case | Document | Bytes (per index) | Needed for |
|---|---|---|---|
| MCD | `mcd-20251231.htm` (inline XBRL 10-K) | 2,182,265 | presentation units, tables, `scale` attributes, EPS disclosures |
| MCD | `mcd-20251231_lab.xml` | 841,966 | element labels |
| MCD | `mcd-20251231_pre.xml` | 599,475 | statement or table placement |
| WMT | `wmt-20260131.htm` | 2,323,981 | equity statement, balance-sheet share data, disclosures |
| WMT | `wmt-20260131_lab.xml` | 884,588 | axis and member labels |
| WMT | `wmt-20260131_pre.xml` | 637,441 | where the dimensional fact is presented |
| JNJ | `jnj-20251228.htm` | 3,701,587 | EPS note and tables |
| JNJ | `jnj-20251228_lab.xml` | 1,537,914 | element labels |
| JNJ | `jnj-20251228_pre.xml` | 1,149,493 | statement or table placement |
| **Total** | 9 files | **13,858,710** | |

**Collection limits** (enforced by `collect.py`, using the Stage 1 `Budget` and streaming byte accounting unchanged):
- SEC EDGAR only; these nine URLs only (`https://www.sec.gov/Archives/edgar/data/{cik}/{accession without dashes}/{file}`), in the order above;
- the Stage 1 user agent, at most 4 request starts per second, a 30 s timeout, retries only on 429/500/502/503/504 (at most 3 attempts per document, 2 s and 4 s backoff);
- at most **12 HTTP requests** in total, including retries;
- at most **20,000,000 downloaded bytes**, counted while streaming;
- at most **15 minutes** elapsed;
- **stop** on HTTP 403 or at the first exhausted limit, keeping completed files;
- a document that cannot be retrieved is recorded as `DOCUMENT_MISSING` and **not substituted** (for example, not by SEC's rendered R pages);
- the collector refuses to start if any target file already exists, so it never overwrites.

**Not collected.** The taxonomy schemas (`.xsd`) are not among the nine. Presentation-role titles therefore cannot be shown: limitation `ROLE_TITLE_UNAVAILABLE` (§3.3). Nothing is substituted for them.

### 3.3 Deterministic packet construction (frozen before fetching)

**Frozen rules.** The packet rules, prompts, sub-questions and output schemas are frozen in [`pilot_rules.json`](../diagnostics/q2_share_count_study/stage2_pilot/pilot_rules.json):
- sha256 `d7e96b294fb4a64f5f94d6c9521fb88b6aea3794bd0ae771d6c1a7ee76b7753f`, version `stage2-pilot-prep-1`;
- committed and pushed **before** any of the nine documents was fetched;
- recorded in the collection and packet manifests.

**Packet selection does not change after its content is inspected.** A rule change after collection would require a new rules version with the owner's approval. It would be recorded as a deviation, and all packets would be rebuilt under it.

**Builder.** [`packets.py`](../diagnostics/q2_share_count_study/stage2_pilot/packets.py) is standard library only. It reads only hash-verified files.

**Binding model.** Every excerpt carries:
- an id `<case>-<part>-<nnn>`;
- its rule id;
- **all of its contributing ranges**: for each, the file, its sha256, a role and the byte range [start, end);
- its rule parameters;
- its literal source metadata, where it has any;
- its evidence family;
- its rendered text.

An excerpt assembled from several locations lists every location. None is presented as one contiguous range.

**Byte ranges** come from the expat byte index of the start tag. They end just past the `>` of the end tag, or of an empty-element tag; quoted attribute values are respected. Each rule renders **only from the bytes of its ranges**, so check D3 can reproduce every excerpt exactly.

| Part | Rule | Source | Contributing ranges | Rendered text |
|---|---|---|---|---|
| A | `A_FACT_LINE` | extracted instance | fact element; its context; its unit (if any) | `FACT <element> \| context <id> \| <period> \| dimensions <…> \| unit <…> \| decimals <…> \| value <token>` |
| B1F | `B1F_INLINE_FACT_LINE` | inline 10-K | inline fact; inline context; inline unit (if any); start tag of an enclosing `ix:hidden`/`ix:header` (if any) | `INLINE FACT <name> \| context \| period \| dimensions \| unit \| decimals \| scale \| format \| sign \| displayed <text>[ \| placement inside ix:hidden]` |
| B1T | `B1T_TABLE_RENDER` | inline 10-K | the innermost `<table>` around a presented B1F fact | the table, one line per row, cells joined by ` \| ` |
| B2 | `B2_PRECEDING_RENDER_SUFFIX` | inline 10-K | a byte window of up to 20,000 bytes ending at that table's start tag; the window never starts before the end of the body start tag or of an `ix:header` that precedes the table | the window rendered, reduced to the longest suffix of whole lines totalling ≤ 2,000 characters |
| B3 | `B3_TEXT_BLOCK_CHAIN_RENDER` | inline 10-K | the `ix:nonNumeric` text block and every `ix:continuation` reached through `continuedAt` | each part rendered, joined by newlines |
| B4 | `B4_BLOCK_RENDER` | inline 10-K | the nearest `p`, `li` or `div` around a presented B1F fact outside any table | the block rendered |
| CL | `C_LABEL_LINE` | `_lab.xml` | the `loc`, the `labelArc` and the `label` resource | `LABEL <fragment> \| role <role> \| lang <lang> \| <text>` |
| CP | `C_PRESENTATION_LINE` | `_pre.xml` | the `presentationLink` start tag, the `presentationArc`, its from `loc` and its to `loc` | `PRESENTATION role <URI> \| <from> -> <to> \| order <…> \| preferredLabel <…>` |

**Selection.**
- **Part A:** every fact whose element is in the Stage 1 element list and whose context is a §2 focus context or the instant E. For WMT it also includes every `CommonStockSharesOutstanding` fact in any context.
- **Part B:** every inline occurrence of a Part A fact (matched on name and `contextRef`), plus the text blocks `us-gaap:EarningsPerShareTextBlock`, `us-gaap:ScheduleOfEarningsPerShareBasicAndDilutedTableTextBlock` and `us-gaap:StockholdersEquityNoteDisclosureTextBlock`.
- **Part C:** every Part A element, axis and member. These are matched to linkbase locators by the conventional id (`prefix_LocalName`), because the schema that would resolve ids is not collected.

**Edge rules:**
- **Facts outside tables** get a B4 block excerpt. With no enclosing block, the limitation is `NO_ENCLOSING_BLOCK`.
- **Nested tables:** the innermost table is used, and its nesting depth is recorded. No enclosing table is added. A table nested inside a cell renders inside that cell.
- **Hidden facts** (inside `ix:hidden` or `ix:header`) get a B1F line marked with their placement, and no presented excerpt (`FACT_HIDDEN`).
- **Continuations:** a missing or repeated `continuedAt` target gives `CONTINUATION_MISSING` and no excerpt.
- **Absent text blocks:** `TEXT_BLOCK_ABSENT`.
- **Missing facts:** a focus fact missing from the instance gives `FOCUS_FACT_NOT_FOUND`; a Part A fact with no inline occurrence gives `FACT_NOT_FOUND_IN_INLINE`.
- **Labels and presentation:** `LABEL_ABSENT`, `PRESENTATION_ABSENT`, and `ROLE_TITLE_UNAVAILABLE` once per case.
- **Size caps,** in rendered characters: B1T 30,000; B3 60,000; B4 4,000. An excerpt above its cap is **not produced** (`EXCERPT_TOO_LARGE`). It is never truncated.
- **Unsupported extraction** (`PARSE_ERROR`, `DECODE_ERROR`, `DOCUMENT_MISSING`, `HASH_MISMATCH`) produces a limitation. There is no fallback parser and no guessed excerpt.

**Rendering of HTML:**
- `html.parser` with character references decoded;
- the `ix:header`, `script`, `style` and `head` subtrees are skipped;
- block elements end lines;
- empty cells are dropped;
- whitespace, including no-break space, is collapsed.

The exact rule text is in `pilot_rules.json` → `rendering`.

**Repeated material.**
- **Identical ranges:** the same rule over the same contributing ranges yields one excerpt.
- **Evidence family:** this is the sha256 of the rendered text. Excerpts with the same family repeat the same source text, and each keeps its own ranges.
- **Origin key:** Part A and B1F excerpts also carry `fact:<element>|<contextRef>`. A Part A line and a B1F line with the same origin key are **the same tagged fact**, because EDGAR generates the extracted instance from the inline document. They are not corroboration.
- **One filing:** the packet header states that all excerpts come from one filing and are not independent of one another.

**Packet text.** Each excerpt is preceded by header lines and followed by `=== END <id>`:
- the id, part, rule, family and origin;
- `SOURCES` (every range);
- `METADATA` (`period | unit | dimensions` for Part A and B1F; `none` otherwise);
- `CONTAINS` and `PRECEDES` links, where they apply.

The quotable text is the `TEXT` section only. A final "packet construction notes" section lists the limitations. The notes are mechanical and are not source statements.

**Size.** Each packet's characters, bytes and sha256 are recorded. Its token count is **not** measured during preparation, because token-count calls are not authorized. The preflight gate in §7 applies at execution, if it is approved. **Packets are never trimmed after their content has been seen.**

**Out-of-packet material.** Only the §2 question and sub-questions enter any packet or prompt. No Stage 1 measurement, review item, hypothesis, report or brief text does. A synthetic check enforces this for the frozen prompts.

## 4. Source statements, interpretations and missing evidence

Every output keeps these apart:

1. **Source statements.** Each is an exact quotation from one excerpt's `TEXT`, with:
   - `excerpt_id`;
   - `source_metadata_as_read`: period, unit and dimensions copied from that excerpt's `METADATA` line, or `not stated in excerpt` where it is `none`;
   - `reviewer_reading`: the reviewer's own reading of the quotation, kept separate from the literal metadata.

   **Context is bound to each statement, not to the answer.** One answer may cite statements about different periods, units or dimensions.
2. **Answers.** One per sub-question, **exactly once**. Each has:
   - a value;
   - a status: `SUPPORTED_BY_PACKET`, `AMBIGUOUS`, `CONFLICTING`, `UNSUPPORTED` or `NOT_FOUND_IN_PACKET`;
   - an interpretation;
   - supporting and counterevidence statement ids;
   - `missing_evidence_explanation`;
   - `uses_outside_knowledge`.
3. **Unresolved questions.** What the packet does not settle, and the evidence needed.

**Missing evidence is expressible and stays distinct:**
- **A well-formed missing-evidence answer:**
  - has the status `NOT_FOUND_IN_PACKET`;
  - has the value `UNRESOLVED`, or `NOT_FOUND_IN_PACKET` where permitted (WMT-2);
  - cites **no** supporting statement;
  - gives a non-empty explanation of what is missing.

  The checks record it as `MISSING_EVIDENCE`. It is an observation about the packet. It never becomes a source statement or a statement by the filing.
- **Precision is not machine-checked.** Whether the explanation is precise is left to human review. The machine checks only that it is present.
- **Other `UNRESOLVED` answers** must cite at least one statement, supporting or counterevidence. An `UNRESOLVED` with neither citations nor the missing-evidence form fails as `UNRESOLVED_WITHOUT_BASIS`.
- **Missing evidence is not malformed output.** Malformed, refused, truncated and missing responses are response states (§8). They are never answers.

**The unresolved rule.** An interpretation that is unsupported, ambiguous or conflicting stays unresolved. There is no tie-break and no adjudication.

## 5. Model roles and context exposure

**Two roles per case, run as separate API calls (6 in total), if execution is approved:**
- **Initial reader:** answers the sub-questions from the packet.
- **Blinded verifier:** answers the same sub-questions from the same packet. Its prompt asks it to search first for evidence against each possible answer.

**Blinded and separately invoked:**
- **Blinded:** the verifier never sees the reader's output.
- **Separate:** each call contains only its system prompt and the user message (case header, question, sub-questions and packet).
- **No model comparison:** comparison is deterministic (§9).

**This is not independence of evidence.** Both roles use the same model, the same packet and the same source filing. Agreement between them therefore is not independent corroboration. Revision 1's "independent verifier" wording is withdrawn.

**Declared context exposure:**
- **What each call sees:** its system prompt, the case id, accession, period, question and sub-questions, and its own packet.
- **What it does not see:**
  - the other role's output;
  - the other cases;
  - Stage 1 outputs, review items, reports or hypotheses;
  - this repository;
  - tools, web access or files.
- **What cannot be excluded:** the model's training data may include these companies or filings. The prompt forbids using outside knowledge. A substantive answer marked `uses_outside_knowledge` is recorded as `UNSUPPORTED`.

## 6. Backend, model, settings, prompts and schema

**Backend:** the Anthropic Messages API (`POST /v1/messages`), called through the official Python SDK.
- Installing the SDK, and any orchestrating script that calls the API, is **not authorized** and has not been written.
- [`packets.build_request`](../diagnostics/q2_share_count_study/stage2_pilot/packets.py) builds the complete request content without transport or credentials. Its hashes are recorded in the packet manifest.

**Model and settings,** identical for all six calls (`pilot_rules.json` → `model`):

| Setting | Value | Note |
|---|---|---|
| `model` | `claude-opus-5-5` | |
| `thinking` | `{"type": "adaptive"}` | Thinking cannot be disabled on this model; no reasoning text is requested or stored |
| `output_config.effort` | `"high"` | Set explicitly; this model's default is `medium` |
| `output_config.format` | the frozen JSON schema for the case | Structured output; the citations feature is not used |
| `max_tokens` | 16,000 | Hard cap on output, thinking included (§7) |
| Sampling parameters | not sent | Not accepted on this model |
| `tools` | none | |
| `fallbacks` | not used | A refusal fallback would re-run the request on another model; a refusal is recorded, not retried |
| `inference_geo` | not sent (global default) | `"us"` would apply a 1.1× price multiplier (§7) |
| Client `max_retries` | 0 | The SDK's automatic retries are disabled |
| Client `timeout` | 600 s | |

**Prompts.** The system prompts (`INITIAL_READER`, `BLINDED_VERIFIER`) and the user template are frozen in `pilot_rules.json` → `prompts`. Compared with Revision 1, they now require:
- quotation from `TEXT` only;
- per-statement `source_metadata_as_read`, copied from `METADATA`, separate from `reviewer_reading`;
- every sub-question exactly once;
- the missing-evidence form, with the reminder that the packet is an excerpt selection;
- `uses_outside_knowledge` as a boolean.

**Output schema.** `pilot_rules.json` → `output_schemas` holds one schema per case, within the structured-output limits checked synthetically:
- every object has `additionalProperties: false` and lists all its properties as required;
- no numeric, string-length or item-count constraints;
- `sub_question_id` is an enum of that case's ids.

Rules the schema cannot express are checked in §8: exactly-once answers, unique statement ids, valid references and the missing-evidence form.

## 7. Invocation limits and budget (approval pending)

### 7.1 What the official documentation says

Retrieved 2026-10-23 UTC:

- **[Pricing](https://platform.claude.com/docs/en/about-claude/pricing):**
  - Claude Opus 5.5 costs **$4 per million input tokens** and **$20 per million output tokens**.
  - "For Claude 4.6 and later models, using `inference_geo: "us"` applies a 1.1x pricing multiplier. `inference_geo: "global"` (default) uses standard pricing."
- **[Token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting):**
  - "The token count is an **estimate**. In some cases, the actual number of input tokens used when creating a message might differ by a small amount."
  - "Token counts might include tokens added automatically by Anthropic for system optimizations. **You are not billed for system-added tokens**. Billing reflects only your content."
  - "Token counting is **free to use** but subject to requests per minute rate limits."
- **[Count tokens API reference](https://platform.claude.com/docs/en/api/messages/count_tokens):** the endpoint accepts `system`, `messages`, `thinking`, `tools` and `output_config` (including `format` and `effort`), and returns `input_tokens`.
- **[Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs):**
  - "When using structured outputs, Claude automatically receives an additional system prompt explaining the expected output format. … Your input token count is slightly higher. The injected prompt costs you tokens like any other system prompt."
  - A refusal returns `stop_reason: "refusal"`, the output "might not match your schema", and it is billed.
  - At `max_tokens`, the output "might be incomplete and not match your schema".
- **[Adaptive thinking](https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking):**
  - "`max_tokens` is a hard cap on total output for the request, thinking and response text combined. Claude never generates past it."
  - Thinking is billed as output tokens, the same regardless of `display`.
  - "When thinking is active, a specialized system prompt is automatically included to support this feature."

**Documentation tension, reported and not resolved.** Two statements pull in different directions:
- Token counting says system-added tokens are not billed and that "billing reflects only your content".
- Structured outputs says the injected format prompt "costs you tokens like any other system prompt".

Two further points are not stated anywhere: whether a count taken with `output_config.format` includes the injected format prompt, and whether the thinking system prompt is billed. The accounting below assumes the worse case.

### 7.2 Gate versus cap

| Control | What it bounds | Enforced by |
|---|---|---|
| **Preflight input gate: ≤ 120,000 tokens** | The token-count **estimate** of the complete request: model, system prompt, user message (question, sub-questions, packet), `thinking` and `output_config` (effort and format schema). Above the gate, the call is not made and the case is recorded as not run. | The orchestrating script, before each call. It is a gate on an estimate, **not a cap on billed input**. |
| **Output cap: 16,000 tokens** | All output, thinking included. | The API (`max_tokens`). This is the only hard cap on billed tokens. |
| **Invocations: ≤ 6** | Attempted calls. Every attempt counts, including errors, timeouts, refusals and truncations. There are no retries, continuations, fallbacks or adjudication. | The script. |
| **Token-count calls: ≤ 6** | One per invocation, before it. These are free but rate-limited, and they are not model invocations. | The script. |
| **Ledger stop threshold** | Cumulative conservative charges, plus the next call's upper estimate. | The script, before each call. It is a stop rule, **not a ceiling on the invoice.** |
| **Time** | A 600 s client timeout per call, without retry, and 60 minutes for the invocation phase. | The client wait only. Whether server-side generation stops is not verified. |

### 7.3 Conservative accounting (implemented in [`budget.py`](../diagnostics/q2_share_count_study/stage2_pilot/budget.py))

**Per-call upper estimate:**

```text
(counted_input × (1 + margin) + allowance) × input price  +  max_tokens × output price,  × geo multiplier
```

The proposed parameters, each needing approval:
- `margin` = 10%;
- `allowance` = 5,000 tokens, for injected system prompts that the count may omit;
- geo multiplier 1.0 (global).

**How calls are charged:**
- **Every attempted call is charged.** With reported `usage`, the charge is computed from it: input tokens, cache-write tokens at 2× and cache-read tokens at 1× (caching is not requested, so this only errs high), plus output tokens. **Missing usage is charged at the call's upper estimate, never zero.**
- **Margin failure stops further calls.** If reported input exceeds `counted_input × (1 + margin) + allowance`, the margin assumption has failed. The ledger records it and stops.

**Why the margin cannot be derived.** The documentation says only "a small amount". The 10% margin and the 5,000-token allowance are therefore proposed accounting assumptions. They are checked against reported usage after every call, not trusted.

### 7.4 Planning figures (not ceilings)

**At the gate, for every call,** with the full output cap or no usage returned:

| Basis | Per call | Six calls |
|---|---|---|
| Revision 1 claim: 120,000 × $4/M + 16,000 × $20/M | $0.80 | **$4.80** |
| Revision 2: (120,000 × 1.10 + 5,000) × $4/M + 16,000 × $20/M, global | $0.868 | **$5.208** |
| The same with `inference_geo: "us"` (×1.1); not proposed | $0.955 | $5.729 |

**Why Revision 1's $4.80 is withdrawn as a "hard-derived bound":**
- It counted the packet cap as if it capped billed input.
- It ignored request overhead (system prompt, question and sub-questions, schema, injected prompts).
- It ignored estimation error.

No figure here is guaranteed. Billed input is not capped by the API, and prices can change.

**Actual packet sizes** are in §12. Token counts remain unknown until counting is authorized.

**Proposed approval (X2-4), pending:**
- six invocations under the §6 settings;
- six token-count calls;
- the §7.3 accounting parameters;
- a ledger stop threshold of **US$5.25** (the $5.208 planning figure, rounded up).

## 8. Response states and deterministic checks

These are implemented in [`checks.py`](../diagnostics/q2_share_count_study/stage2_pilot/checks.py) and run after each response, without a model.

**Response state** (one per call). Every raw response is retained as returned.

| State | Condition | Effect |
|---|---|---|
| `NO_RESPONSE` | transport error or timeout | No checked answer; usage charged per §7.3 |
| `REFUSED` | `stop_reason: "refusal"` | No checked answer; not retried |
| `TRUNCATED` | `stop_reason: "max_tokens"` | No checked answer, even if the partial text parses; not continued |
| `UNEXPECTED_STOP` | any other non-`end_turn` stop reason | No checked answer |
| `MALFORMED` | not JSON, schema-invalid, or a case or role differing from the call | No checked answer |
| `COMPLETE` | `end_turn` and passes D1 | Checked further |

In every state except `COMPLETE`, each sub-question is `NO_CHECKED_ANSWER`. That is distinct from a reviewer's `UNRESOLVED`.

**The checks:**
- **D1. Structure:**
  - the frozen schema;
  - identity (case and role);
  - **each sub-question exactly once** (`MISSING_ANSWER` and `DUPLICATE_ANSWER` fail that sub-question, and all copies are kept);
  - **unique statement ids** (a duplicated id fails every copy, and references to it are invalid);
  - permitted values;
  - the missing-evidence form (§4): `MISSING_EVIDENCE_WITH_SUPPORT`, `MISSING_EVIDENCE_UNEXPLAINED`, `STATUS_VALUE_INCONSISTENT` and `UNRESOLVED_WITHOUT_BASIS`.
- **D2. Quotation fidelity.** Each `quote` is a non-empty exact substring of its excerpt's `TEXT`. A whitespace-normalized match is reported separately and never upgrades a failure.
- **D3. Source binding,** for each excerpt cited:
  - it exists in that case's packet;
  - for **every** contributing range, the file's sha256 matches and the range lies within the file;
  - re-rendering all ranges with the excerpt's rule reproduces its text and metadata exactly.
- **D4. Reference integrity.** Every supporting or counterevidence id refers to exactly one statement in the same response, and no id is cited both ways. Otherwise the answer fails with `INVALID_REFERENCE` or `STATEMENT_CITED_BOTH_WAYS`. Support counts only from statements that passed D2, D3 and D5.
- **D5. Literal metadata, per statement:**
  - **Excerpts with structured metadata (Part A and B1F):** the reviewer's `source_metadata_as_read` must equal the excerpt's literal period, unit and dimensions, compared after whitespace collapse. A mismatch fails that statement only.
  - **Other excerpts:** the result is `NOT_CHECKABLE`.
  - **What D5 does not check:** the reviewer's interpretation or `reviewer_reading` (recorded as unassessed), and whether one answer's statements concern different contexts.
- **D6. Status consistency.** A substantive answer becomes `UNSUPPORTED` in the checked record if any of these holds; the original wording is kept:
  - it has no surviving supporting statement;
  - it is marked `uses_outside_knowledge`;
  - its status is not `SUPPORTED_BY_PACKET`.

**What the checks do not establish.** Passing D1–D6 shows only that output is well formed, quotations are faithful and bound to hashed sources, and copied metadata matches the source. It does **not** show that an interpretation is correct, complete, precise or economically meaningful.

## 9. Comparison and outcome reporting

**Per sub-question, deterministic.** Categorical sub-questions get one categorical-agreement label:
- `SAME_SUBSTANTIVE_VALUE`;
- `DIFFERENT_SUBSTANTIVE_VALUES`;
- `ONE_SUBSTANTIVE`;
- `NEITHER_SUBSTANTIVE` (both answers among `UNRESOLVED`, `NOT_FOUND_IN_PACKET` and `UNSUPPORTED`; both values are shown);
- `NOT_COMPARED_CHECK_FAILED`;
- `NOT_COMPARED_RESPONSE_STATE`.

Free-text sub-questions (MCD-1, WMT-1, JNJ-1) are `NOT_APPLICABLE_FREE_TEXT`.

**Free text is never assessed.** For every sub-question, the reader's and verifier's interpretations and missing-evidence explanations are kept **side by side**, labelled `SEMANTIC_AGREEMENT_UNASSESSED`. Matching categorical values do not show that the two describe the same quantity.

**Shared evidence is counted.** The number of evidence families both roles cite in support is reported. Shared families show shared evidence, not corroboration.

**There is no case-level reading label.** Revision 1's `CONCORDANT_PROPOSED_READING` is withdrawn. The case summary reports only:
- "categorical sub-questions with the same substantive value: *k* of *n*";
- that free-text semantic agreement is unassessed;
- the response states;
- the fixed caveat that the verifier is blinded and separately invoked, but shares the model and packet, so agreement is not independent evidence.

There is no adjudication, majority or tie-break.

**Nothing follows automatically from any result.** No result:
- amends a Stage 1 measurement;
- supersedes or resolves a claim;
- normalizes a value;
- changes a review item's status;
- assesses suitability.

## 10. Artifacts and preservation

**Location:** `diagnostics/q2_share_count_study/stage2_pilot/`, append-only.

**Committed during preparation:**

| Artifact | Content |
|---|---|
| `pilot_rules.json` | Frozen rules, prompts, sub-questions and schemas |
| `packets.py` | Builder and D3 binding verification |
| `checks.py` | Response states, D1–D6 and comparison |
| `budget.py` | Ledger and gate arithmetic |
| `collect.py` | Collector |
| `test_pilot.py` | Synthetic checks |
| `collection_manifest.json` | URLs, attempts, statuses, bytes, sha256 and usage |
| `packet_manifest.json` | Excerpt ids, rules, every contributing range, evidence families, origin keys, literal metadata, text hashes and lengths, limitations, packet sizes and hashes, request-content hashes. **No excerpt text.** |

**Git-ignored:**
- collected documents, under `data/q2_share_count_study/stage2_raw/`;
- rendered packets (`<case>_packet.txt` and `.json`), under `data/q2_share_count_study/stage2_packets/`.

**At execution, if approved:** one request record per invocation (no credentials), each raw response, the check results, the comparison, the ledger and a pilot report. What is committed would be decided under X2-6.

**Preservation:**
- Stage 1 outputs, corrected outputs, the preregistration and raw files are read-only to this pilot. `study.py` is imported, not modified.
- No production observation, claim, evaluation or record is created.
- Pilot artifacts are never rewritten; corrections are appended.

## 11. Approval checklist

| Item | Status |
|---|---|
| **X2-1. Protocol approval** | **Execution authorized** under Revision 2 with the owner's conditions (§13). |
| **X2-2. Collection** | **Authorized for preparation and executed** under the §3.2 limits (results in §12). |
| **X2-3. Tooling** | **Authorized and built.** The invocation harness is `execute.py`. The SDK was not installed: the pre-existing `anthropic` 1.11.0 was verified and used (§13). |
| **X2-4. Invocations and budget** | **Authorized and executed:** 6 of 6 Messages attempts and 6 of 6 token counts; ledger charge US$1.494896 against a US$5.25 stop threshold (§13). |
| **X2-5. Credentials and external transmission** | **Authorized.** The already configured credential was read only by the SDK and was never displayed or recorded. |
| **X2-6. Storage and commits** | **Authorized:** request metadata, raw responses, checks, comparisons, ledger and report. Filing downloads, rendered packets and full request bodies stay git-ignored. |
| **X2-7. Human review** | **The owner only.** No automatic adoption. All readings await that review. |

**All 153 Stage 1 review items stay pending.** Stage 2 at large, Q2 rules, thresholds, U6, S0d, implementation and activation all remain outside this protocol.

## 12. Preparation record

**Sequence:**
1. The rules, tooling and Revision 2 were committed and pushed as `2796219` **before** any fetch.
2. The nine documents were collected under those rules.
3. The packets were then built without changing any rule.

No excerpt text is recorded here. The filing narratives were not interpreted, and no pilot question was answered.

### 12.1 Collection

**Run:** 2026-10-23T05:28:24Z–05:28:29Z UTC. Rules sha256 `d7e96b29…7753f`. See [`collection_manifest.json`](../diagnostics/q2_share_count_study/stage2_pilot/collection_manifest.json).

| Limit | Used | Allowed |
|---|---|---|
| HTTP requests, including retries | **9** (no retries) | 12 |
| Downloaded bytes | **13,859,061** | 20,000,000 |
| Elapsed | **4.9 s** | 15 min |

**Outcome:** no stop, no HTTP 403, no missing document and no substitution. All nine files returned HTTP 200 on the first attempt.

| File | Bytes | sha256 | Matches index size |
|---|---|---|---|
| `mcd-20251231.htm` | 2,182,382 | `204f5c6d1b107a3d…` | no (+117) |
| `mcd-20251231_lab.xml` | 841,966 | `41bc4d4733309f9e…` | yes |
| `mcd-20251231_pre.xml` | 599,475 | `da82b8b86faca7b3…` | yes |
| `wmt-20260131.htm` | 2,324,098 | `d7b8c30d97d196db…` | no (+117) |
| `wmt-20260131_lab.xml` | 884,588 | `9e30361e8a035e1b…` | yes |
| `wmt-20260131_pre.xml` | 637,441 | `cce7c7b262a036f5…` | yes |
| `jnj-20251228.htm` | 3,701,704 | `934f56d396c7831f…` | no (+117) |
| `jnj-20251228_lab.xml` | 1,537,914 | `e6d0b0e6ec9bdea2…` | yes |
| `jnj-20251228_pre.xml` | 1,149,493 | `152be2ab745d57a6…` | yes |

Full hashes are in the manifest.

**Served content differs from the filed document.** Each served `.htm` contains exactly one `<script type="text/javascript" src="/-snhDb/…">` element of 117 bytes, which is the whole size difference. It is the only `<script>` in each file and ends 15 bytes before end of file, just before `</body></html>`. Its offsets:

| File | Offset |
|---|---|
| MCD | 2,182,250 |
| WMT | 2,323,966 |
| JNJ | 3,701,572 |

This is a mechanical observation about the delivered bytes, with no interpretation of its purpose. It has these consequences:
- the recorded sha256 is of the **served** bytes, not of the document as filed;
- nothing was stripped or altered;
- the renderer skips `script` subtrees;
- no excerpt's contributing range overlaps those 117 bytes (checked against the packet manifest).

### 12.2 Packets

**Build:** [`packet_manifest.json`](../diagnostics/q2_share_count_study/stage2_pilot/packet_manifest.json); rules version `stage2-pilot-prep-1`.
- Every excerpt passed the D3 re-render self-check during the build.
- A second build produced a byte-identical manifest.
- Packets are git-ignored under `data/q2_share_count_study/stage2_packets/`.

| Case | Packet sha256 | Characters | UTF-8 bytes | Excerpts (A/B1F/B1T/B2/B3/B4/CL/CP) | Repeated evidence families | Largest excerpt (chars) |
|---|---|---|---|---|---|---|
| MCD | `83b206c9a36f935f263be6011afd4ff2598f890941eeedb58a71e593a179db07` | 41,638 | 41,706 | 60 (9/9/4/4/0/1/21/12) | 0 | 1,902 |
| WMT | `7c39c416513d9fc3287420717539e4dc057a88ffc03a6781e79a6b8692f89138` | 59,914 | 60,116 | 69 (12/12/4/4/3/0/20/14) | 6 | 10,493 |
| JNJ | `7c5e76c59660883abfd5f687dc845195557ad4a7e721dee69851937ece7335f8` | 54,082 | 54,194 | 75 (13/13/5/5/2/1/21/15) | 9 | 1,970 |

**Every Part A fact has at least one inline occurrence.** No fact was hidden, and no excerpt exceeded its cap.

**Complete request content** (`packets.build_request`; JSON with sorted keys; no transport, no credentials):

| Case | `INITIAL_READER` | `BLINDED_VERIFIER` |
|---|---|---|
| MCD | 47,456 bytes, `34f2955d…bb8bd99` | 47,626 bytes, `5d75a51a…3f21a08` |
| WMT | 66,091 bytes, `56cb90a4…f6f6d3d83` | 66,261 bytes, `3aedbef6…f412eaddc` |
| JNJ | 59,987 bytes, `bf14fe27…fde1fd6` | 60,157 bytes, `1016f7c6…fec17eea` |

Full hashes are in the manifest. **Token counts are not measured.** Counting is not authorized, so whether each request is under the 120,000-token gate is unknown until preflight.

### 12.3 Extraction limitations

| Case | Limitation |
|---|---|
| MCD | `TEXT_BLOCK_ABSENT` for all three text blocks (`EarningsPerShareTextBlock`, `ScheduleOfEarningsPerShareBasicAndDilutedTableTextBlock`, `StockholdersEquityNoteDisclosureTextBlock`). The MCD packet therefore contains **no B3 text-block excerpt**; its presented text comes only from B1T tables, B2 preceding text and one B4 block. |
| JNJ | `TEXT_BLOCK_ABSENT` for `StockholdersEquityNoteDisclosureTextBlock`. |
| All three | `ROLE_TITLE_UNAVAILABLE`: presentation roles are shown by URI only. |
| All three | **Concept matching by convention:** concepts are matched to linkbase locators by the conventional `prefix_LocalName` id, because the schemas are not collected. |
| All three | **Served bytes:** the hashes are of the served bytes (§12.1). |

**What the limitations do not show.** An absent tagged text block means only that no element with that name occurs in the inline document. It does not mean the filing lacks such a disclosure in untagged form.

### 12.4 Checks run

- **Pilot synthetic checks:** 41, all passing. They cover:
  - rendering;
  - selection;
  - nested tables, hidden facts, facts outside tables, continuation chains, absent blocks and oversize excerpts;
  - multi-range label and presentation bindings, evidence families and origin keys;
  - determinism;
  - binding failures (re-render mismatch, hash mismatch, out-of-file range, missing source, unknown excerpt);
  - contradictory free text under matching categorical answers;
  - `UNRESOLVED` and `NOT_FOUND_IN_PACKET` answers without quotations, and their violations;
  - duplicate and missing answers, duplicate statement ids and invalid references;
  - mixed-context evidence with per-statement D5;
  - truncated, refused, timed-out, non-JSON, schema-invalid, wrong-role and unexpected-stop responses;
  - the ledger (gate, missing usage, threshold, input-estimate overrun, invocation cap);
  - the collector (exact nine URLs, 403 stop, 404 without substitution, retries counted, byte, time and request limits, no overwrite);
  - the frozen rules (Stage 1 element list, schemas within structured-output limits, the WMT-2 values, no Stage 1 material in prompts).
- **Stage 1 checks** (`test_study.py`): 26, all passing.

### 12.5 Revised execution budget (for approval; not approved)

As in §7.4, with a ledger stop threshold of **US$5.25**:

| Item | Value |
|---|---|
| Planning figure at the gate | **$5.208** (6 × $0.868, global) |
| Revision 1 figure | $4.80 (withdrawn) |
| US inference geography | $5.729 (not proposed) |

**Assumptions:**
- each call is admitted at the full 120,000-token gate;
- each uses its full 16,000-token output cap or returns no usage;
- input carries a 10% margin plus a 5,000-token allowance;
- prices are those published on 2026-10-23.

**This is not a guaranteed ceiling.** The API does not cap billed input, and the ledger stops further calls if reported input exceeds its estimate.

## 13. Execution record (2026-10-23)

**Sequence:**
1. The harness, configuration, verbatim authorization and freeze record were committed and pushed as `2c87774` **before** the first API call.
2. The run took place from 05:43:45Z to 05:49:35Z UTC.
3. The frozen checks and comparison were applied afterwards, without repairing any answer or changing any prompt.

**Artifacts:** [`stage2_pilot/execution/`](../diagnostics/q2_share_count_study/stage2_pilot/execution/) holds `freeze.json`, `ledger.jsonl`, `responses/` (raw bytes as returned), `checks/`, `summary.json` and [`PILOT_REPORT.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/PILOT_REPORT.md).

### 13.1 Pre-execution verification and deviations from Revision 2

- **Documentation:** current official documentation was re-checked before the freeze (sources in `execution_config.json` → `pre_execution_verification`). Nothing invalidated the configuration or the accounting:
  - Opus 5.5 costs $4 per million input tokens and $20 per million output tokens at global routing;
  - token counting is free and accepts `output_config` and `thinking`;
  - thinking `display` defaults to `omitted`, so no thinking text was returned;
  - effort `high` and structured outputs are supported.
- **P-1. Execution notice (owner condition).** Every user message was prefixed with a fixed notice stating three things:
  - the label and presentation mapping is convention-based and unverified;
  - absent text blocks are not absent disclosures;
  - repeated excerpts are not independent evidence.

  The frozen user message follows the notice unchanged. Each request's hash without the notice equals the packet-manifest hash.
- **P-2. Post-check annotations (owner condition).** After the frozen checks, a substantive answer is annotated in two cases. The checked values themselves are unchanged.
  - If any of its surviving support comes from a `CL` or `CP` excerpt, it is reported as `QUALIFIED_UNVERIFIED_MAPPING`.
  - If its support rests on one evidence family or one tagged fact, it is marked `SINGLE_SOURCE_SUPPORT`.
- **P-3. No SDK installation.**
  - The official `anthropic` 1.11.0 was already in `.venv` (it is not a project dependency), and the project's `corpus_v2` provider imports it.
  - Upgrading to 2.x could affect that code.
  - The installed files matched the PyPI wheel byte-for-byte (1,867 files; wheel sha256 `52f97b2c…`). That version was used, and nothing was installed or changed.

### 13.2 Usage

| Item | Result |
|---|---|
| Attempts | 6 token counts and 6 Messages calls, sequential |
| Retries, errors, timeouts, refusals, truncations | none |
| Incomplete calls | none |
| Stop reasons | all six `end_turn` |
| Reported input tokens | 169,764, equal to the preflight counts for every call |
| Reported output tokens | 40,792 (16,569 of them thinking) |
| Ledger charge | US$1.494896, from reported usage, against the US$5.25 stop threshold |
| Largest counted request | 30,970 tokens, against the 120,000-token gate |

### 13.3 Check outcomes

All 12 responses are `COMPLETE`, and every quotation passed D2, D3 and D5.

| Case | Reader | Verifier | Categorical agreement |
|---|---|---|---|
| MCD | **No answers.** The schema-valid response had an empty `answers` array, so all three sub-questions are `CHECK_FAILED` (`MISSING_ANSWER`). | MCD-1 free text passed. MCD-2 is `CHECK_FAILED` (`STATEMENT_CITED_BOTH_WAYS`). MCD-3 `CONSISTENT` passed. | Not compared |
| WMT | WMT-1 qualified; WMT-2 `AFFIRMATIVE_STATEMENT_FOUND`, single-source (one B3 text block); WMT-3 `YES`, qualified | WMT-1 qualified; WMT-2 `AFFIRMATIVE_STATEMENT_FOUND`, single-source; WMT-3 `YES` | Same substantive value on 2 of 2 |
| JNJ | JNJ-1 qualified; JNJ-2 `NO`; JNJ-3 `NOT_COMPARABLE` | JNJ-1, JNJ-2 `NO` and JNJ-3 `NOT_COMPARABLE` all passed | Same substantive value on 2 of 2 |

- **No `DIFFERENT_SUBSTANTIVE_VALUES`.**
- **Free-text semantic agreement is unassessed throughout.**
- **There is no case-level reading label.**
- **Matching values are not independent evidence:** both roles share the model and the packet, and the support they cite overlaps (shared evidence families in the report).

**Instrument finding (recorded, not repaired):**
- **Empty answer set:** the output schema could not require a non-empty `answers` array, because structured outputs support `minItems` of 0 or 1 only, and the frozen schema set none. An empty answer set therefore passed D1 and surfaced only as `MISSING_ANSWER` for every sub-question.
- **Not repeated:** the MCD reader call is not repeated, under the authorization's terms.

**Nothing is adopted.** All readings await the owner's review. All 153 Stage 1 review items remain pending, and no measurement, record, threshold, methodology or gate changed.

### 13.4 Reporting corrections and source check (appended 2026-10-23; §13.1–§13.3 left as written)

**Pilot closed.** At the owner's request, the pilot execution is closed. No further API call, token count, retry, collection or model participant is authorized, and unspent budget authorizes nothing.

**Reporting corrections** are in [`execution/REPORTING_CORRECTIONS.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/REPORTING_CORRECTIONS.md). They are additive, and every frozen artifact is unchanged. They correct §13 as follows.

- **C-1, §13.3.** It should read **6** responses, not 12.
  - `COMPLETE` means only transport, stop reason and schema validity.
  - The MCD reader's response was an **incomplete substantive response**, with three `MISSING_ANSWER` failures.
- **C-2, §13.3 "Instrument finding".** The statement that the schema "could not require a non-empty `answers` array" is withdrawn.
  - `minItems: 1` was available, and a per-sub-question object of required properties appears expressible. Neither was used in the chosen schema.
  - The exactly-once validator detected the absence after the fact.
  - Any schema change is a separate proposal, and there is no rerun.
- **C-3.** The WMT verifier's WMT-3 states a dependency on unverified label and presentation associations, reached through WMT-1. An appended reporting qualification marks it **QUALIFIED**. The frozen checked answer is unchanged.
- **C-4, §13.1 "P-3".** Reusing the already-installed official SDK (exact version 1.11.0, verified against the PyPI wheel) is an implementation detail, not a deviation. The execution notice was fixed and hashed before the run.

**Source check.** [`execution/SOURCE_CHECK_MEMO.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/SOURCE_CHECK_MEMO.md) records one unblinded source check, made by this session from local files only.
- **Citations:** 49 of 49 verified by `source_check.py`.
- **Contents:** evidence cards per case and a narrow decision list (D-1 to D-7) for the owner. Nothing is adopted.

### 13.5 Owner disposition and current status (2026-10-23)

**Disposition.** The owner's disposition is recorded in [`execution/OWNER_DISPOSITION.md`](../diagnostics/q2_share_count_study/stage2_pilot/execution/OWNER_DISPOSITION.md).

| Item | Decision |
|---|---|
| D-1 to D-5 | Accepted as narrow, cited documentation observations, within the stated limits. They are not adjudications, canonical claims, normalization rules or approvals to change Stage 1 measurements. |
| D-6 | Deferred. |
| D-7 | One separate post-result pending item, **PILOT-POST-1**, in [`execution/post_result_review_items.json`](../diagnostics/q2_share_count_study/stage2_pilot/execution/post_result_review_items.json). It was outside the pilot questions, and no cause or resolution is assigned. |

**Status:**
- **Pilot:** closed.
- **Review items:** the 153 Stage 1 items are unchanged and pending. PILOT-POST-1 is pending.
- **Q2:** unresolved.
- **Gates:** all unchanged.
