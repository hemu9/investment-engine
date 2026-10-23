# Q2 Stage 2 Pilot Protocol: Targeted Reading of Three Flagged Cases

**Status: PROPOSED — UNAPPROVED.** This is a protocol proposal, written 2026-10-23 UTC.

**What it authorizes:** nothing.
- No source collection, model invocation, tooling, packet construction or Stage 2 work.
- No change to any Stage 1 measurement, production fact, threshold, U6 or suitability.

**Baseline:** the corrected Stage 1 artifacts at commit `de94ea0d0a7500d227789ef0772252f5030a8515`, in [`diagnostics/q2_share_count_study/corrected/`](../diagnostics/q2_share_count_study/corrected/). The diagnostic repair is enough to design this protocol. It does not validate the economic interpretation of any measurement.

**Gates:** all unchanged. Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, the S0 gate is not passed, and Q2 is unresolved.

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
- **MCD-1.** What presentation unit, if any, does the filing state for the weighted-average share rows in which these facts appear?
- **MCD-2.** Does the packet establish that the two weighted-average facts and the increment fact are expressed in the same unit or in different units? Answer `SAME`, `DIFFERENT` or `UNRESOLVED`.
- **MCD-3.** Read in the units the packet establishes, is the difference between the diluted and basic weighted averages consistent with the tagged increment for the same period? Answer `CONSISTENT`, `INCONSISTENT` or `UNRESOLVED`.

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
- **WMT-1.** According to the packet's labels, presentation and disclosures, what does the member `us-gaap:CommonStockMember` on `us-gaap:StatementEquityComponentsAxis` identify for this fact?
- **WMT-2.** Does the packet contain any statement of common shares outstanding at 2026-01-31 that is not expressed through that dimension? Answer `YES` (with quotation), `NO` or `UNRESOLVED`.
- **WMT-3.** Can the period-end count of common shares outstanding at 2026-01-31 be read from the packet *without* summing dimensional facts? Answer `YES`, `NO` or `UNRESOLVED`. A `YES` must identify the single statement or fact it relies on, and must not assume that any summation is valid.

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
- **JNJ-1.** How does the packet label or describe the quantity reported as the tagged increment for this period?
- **JNJ-2.** Does the packet establish that this quantity is the increment *included* in the diluted weighted average for 2024-12-30..2025-12-28? Answer `YES`, `NO` (state the quantity the packet indicates instead) or `UNRESOLVED`.
- **JNJ-3.** Is the tagged quantity comparable to diluted minus basic for the same period? Answer `COMPARABLE`, `NOT_COMPARABLE` or `UNRESOLVED`.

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

All six are under the git-ignored `data/q2_share_count_study/raw/` and listed in `retrieval_manifest.json`. They supply packet **Part A** (§3.3): facts, contexts, units and `decimals`.

### 3.2 Missing documents (additional collection approval required; nothing is fetched)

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

**Proposed collection limits** (approval item X2-2):
- SEC EDGAR only, these nine URLs only (`https://www.sec.gov/Archives/edgar/data/{cik}/{accession without dashes}/{file}`);
- the Stage 1 collector's rules: production user agent, at most 4 requests per second, streaming byte accounting, a 30 s timeout, stop on HTTP 403, and SHA-256 recorded;
- at most **12 HTTP requests** in total, including retries;
- at most **20,000,000 bytes**;
- at most **15 minutes** elapsed;
- if a document is unavailable, it is recorded as missing and **not substituted** (for example, not replaced by SEC's rendered R pages).

### 3.3 Deterministic packet construction (no model involvement)

**Packet contents.** Each case's packet is built by a standard-library script from hash-verified files only. It has three parts.

**Part A: facts** (from the local instance):
- every fact of a §2 element, plus every fact of the Stage 1 element list sharing a §2 context or the instant E;
- every fact of `us-gaap:CommonStockSharesOutstanding` (WMT);
- for each fact: element, context id, the context's entity, period and complete dimension set, unit measures, `decimals`, the value token exactly as reported, and the fact's byte range in the raw file.

**Part B: presented text** (from the inline 10-K, once collected):
- **B1.** For each inline fact whose name and `contextRef` match a Part A fact: its inline attributes (`name`, `contextRef`, `unitRef`, `decimals`, `scale`, `format`, `sign`) as source data, and the enclosing `<table>` rendered as text. Rows go on separate lines, cells are separated by " | ", and entities are decoded.
- **B2.** The text of up to 2,000 characters immediately preceding that table, cut at an element boundary, which is where table headings such as unit statements normally sit.
- **B3.** The complete text of inline text blocks with these element names, if present:
  - `us-gaap:EarningsPerShareTextBlock`;
  - `us-gaap:ScheduleOfEarningsPerShareBasicAndDilutedTableTextBlock`;
  - `us-gaap:StockholdersEquityNoteDisclosureTextBlock`.

  An absent block is recorded as absent, and nothing else is substituted.

**Part C: labels and placement** (from `_lab.xml` and `_pre.xml`, once collected):
- the standard, terse and documentation labels of every element, axis and member in Part A;
- the presentation-role titles under which each appears.

**Binding.** Every excerpt carries:
- an excerpt id;
- its source file name and sha256;
- the byte range;
- the rule id (A, B1, B2, B3 or C);
- the rendered text.

**Quotation reference.** The rendered text is the reference text for every quotation (§8).

**Size.** The full packet's input-token count is measured with the token-counting endpoint before any invocation.
- If a case's packet exceeds the per-invocation input cap (§7), that case is **not run** and the outcome is recorded.
- Packets are never trimmed after their content has been seen. A revised packet rule would need the owner's approval.

**Out-of-packet material.** No Stage 1 measurement, review item, hypothesis, report or brief text enters any packet or prompt, except the §2 question and sub-questions themselves.

## 4. Source statements, interpretations and unresolved questions

Every output keeps three categories apart:

1. **Source statements.** These are exact quotations from packet excerpts, each with its excerpt id. A source statement asserts only what the filing says.
2. **Reviewer interpretations.** These are readings of what the source statements establish about a sub-question. Each must cite:
   - its supporting statement ids;
   - the period, unit and dimensions it concerns;
   - any statement ids pointing the other way, as counterevidence.

   Each interpretation carries one status: `SUPPORTED_BY_PACKET`, `AMBIGUOUS`, `CONFLICTING` or `UNSUPPORTED`.
3. **Unresolved questions.** These are what the packet does not settle, with the evidence that would be needed to settle it.

**The unresolved rule.** An interpretation that is unsupported, ambiguous or conflicting stays **unresolved**. So does any sub-question where the two roles disagree (§9), or where any deterministic check fails (§8). There is no tie-break and no adjudication.

## 5. Model roles, independence and context exposure

**Two roles per case, run as separate API calls (6 in total):**
- **Initial reader:** answers the sub-questions from the packet.
- **Independent verifier:** answers the same sub-questions from the same packet, under a prompt that asks it to search first for evidence against each possible answer (§6).

**Independence:**
- **Blind:** the verifier **never** sees the reader's output, before or after its answer.
- **Stateless:** each call contains only the system prompt, the case header, the sub-questions and the packet. No call depends on another, and calls are sent one at a time.
- **No model comparison:** comparison is purely deterministic (§9). No model sees both answers, and there is no adjudicator.

**Declared context exposure:**
- **What each call sees:** its system prompt (§6), the case id, accession, period, question and sub-questions (§2), and its own packet (§3).
- **What it does not see:**
  - the other role's output;
  - the other cases;
  - Stage 1 outputs, review items, reports or hypotheses;
  - this repository;
  - tools, web access or files.
- **What cannot be excluded:** the model's training data may include these companies or filings. The prompt forbids using outside knowledge, and every substantive answer must be bound to packet quotations (§8). An interpretation the model marks as relying on outside knowledge is `UNSUPPORTED`.

## 6. Backend, model, settings and prompts

**Backend:** the Anthropic Messages API (`POST /v1/messages`), called through the official Python SDK (`anthropic`) from a diagnostic script.
- The SDK is not a project dependency. It would be installed in the local virtual environment only, at an exact version recorded in the run log (approval item X2-3).
- The **Messages API** is proposed over agent or subagent runtimes because its per-call limits can actually be enforced (§7).

**Model and settings,** identical for all six calls:

| Setting | Value | Note |
|---|---|---|
| `model` | `claude-opus-5-5` | Current default model |
| `thinking` | `{"type": "adaptive"}` (display omitted) | Thinking cannot be disabled on this model; no reasoning text is requested or stored |
| `output_config.effort` | `"high"` | Set explicitly, because this model's default is `medium` |
| `output_config.format` | the JSON schema in §6.3 | Structured output; no citations feature, because it is incompatible with `output_config.format` |
| `max_tokens` | 16,000 | Hard cap on all output tokens, including thinking |
| Sampling parameters | not sent | `temperature` and `top_p` are not accepted on this model |
| `tools` | none | |
| `fallbacks` | **not used** | A refusal fallback would re-run the request on another model. That is an automatic retry, and it would change the model under test. A refusal is recorded, not retried. |
| Client `max_retries` | **0** | The SDK's automatic retries (2 by default) are disabled |
| Client `timeout` | 600 s | |

### 6.1 Initial reader: system prompt

```text
You are reading excerpts from one SEC filing for a documentation study. Use only the packet provided in the
user message. Do not use any knowledge from outside the packet, including anything you may know about this
company or this filing.

Answer each fixed sub-question. For every answer:
- quote the packet exactly, character for character, from the rendered excerpt text, and give the excerpt id;
- state the period, unit and dimensions the quoted text concerns;
- list any packet text that points the other way as counterevidence.

Keep three things separate: what the filing states (quotations), your interpretation of what those statements
establish, and questions the packet does not settle. If the packet does not settle a sub-question, or supports
more than one answer, answer UNRESOLVED and state what evidence would be needed.

Do not estimate, normalize, correct, rescale or recompute any reported value. Do not assess whether any value
is suitable for valuation. If any part of an answer depends on knowledge outside the packet, say so in that
answer. Return only the JSON object required by the output schema.
```

### 6.2 Independent verifier: system prompt

```text
You are the independent verifier in a documentation study. You have not seen, and will not see, any other
reader's answer. Use only the packet provided in the user message. Do not use any knowledge from outside the
packet, including anything you may know about this company or this filing.

For each fixed sub-question, first search the packet for evidence against each possible answer, then answer.
For every answer:
- quote the packet exactly, character for character, from the rendered excerpt text, and give the excerpt id;
- state the period, unit and dimensions the quoted text concerns;
- list any packet text that points the other way as counterevidence.

Keep three things separate: what the filing states (quotations), your interpretation of what those statements
establish, and questions the packet does not settle. If the packet does not settle a sub-question, or supports
more than one answer, answer UNRESOLVED and state what evidence would be needed.

Do not estimate, normalize, correct, rescale or recompute any reported value. Do not assess whether any value
is suitable for valuation. If any part of an answer depends on knowledge outside the packet, say so in that
answer. Return only the JSON object required by the output schema.
```

**User message,** the same for both roles:

```text
CASE: <case id> — accession <accession>, form 10-K, period <period>
QUESTION: <owner's question, verbatim from §2>
SUB-QUESTIONS:
<the three fixed sub-questions with their permitted answers, verbatim from §2>

PACKET (excerpts; each begins with its id, source file, sha256, byte range and rule):
<packet, exactly as built and hashed>
```

### 6.3 Output format (JSON schema)

**Each response is a single JSON object:**

```text
{
  "case_id": string,
  "role": "INITIAL_READER" | "INDEPENDENT_VERIFIER",
  "source_statements": [
    {"statement_id": string, "excerpt_id": string, "quote": string}
  ],
  "answers": [
    {
      "sub_question_id": string,                 // e.g. "MCD-2"
      "answer": string,                          // one of the permitted values for that sub-question, or text for MCD-1/WMT-1/JNJ-1
      "status": "SUPPORTED_BY_PACKET" | "AMBIGUOUS" | "CONFLICTING" | "UNSUPPORTED",
      "interpretation": string,
      "supporting_statement_ids": [string],
      "counterevidence_statement_ids": [string],
      "period": string, "unit": string, "dimensions": string,
      "uses_outside_knowledge": boolean
    }
  ],
  "unresolved_questions": [
    {"sub_question_id": string, "what_is_unresolved": string, "evidence_needed": string}
  ]
}
```

**Formal schema.** The exact JSON Schema (with `required` fields and `additionalProperties: false`) is frozen with the packet rules before execution.

**Permitted answers.**
- MCD-1, WMT-1 and JNJ-1 take free text tied to quotations.
- The other sub-questions take only the values listed in §2.

## 7. Invocation and resource limits

**Ceilings, and whether this interface enforces them:**

| Ceiling | Value | Enforceable by this interface? |
|---|---|---|
| Model invocations | **6** (3 cases × 2 roles); no retries, continuations, resumes, fallbacks or adjudication | **Hard.** The orchestrating script makes every call and refuses a seventh. |
| Token-count calls | **≤ 6** (one per invocation, before it); not model invocations | **Hard.** Made by the script. |
| Input tokens per invocation | **≤ 120,000**, measured before the call | **Hard, before the call.** Above the cap, the call is not made. |
| Output tokens per invocation | **≤ 16,000**, including thinking | **Hard.** `max_tokens`. |
| Cost | **≤ US$4.80** for the six invocations. This is derived from the hard caps at published rates of $4 per million input tokens and $20 per million output tokens: 6 × (120,000 × $4/M + 16,000 × $20/M). Any charge for token-count calls follows Anthropic's terms and is reported separately. | **Bounded, not metered live.** The bound follows from the two hard caps, provided published prices hold. Actual cost is computed from the returned `usage` fields. |
| Elapsed time per invocation | 600 s client timeout | **Hard for the client wait.** With `max_retries=0`, a timed-out call is not retried. Whether server-side generation stops is not verified. |
| Elapsed time, invocation phase | **≤ 60 minutes** from the first invocation | **Hard for starting calls.** A call in flight at the deadline may finish after it. |
| Account rate limits | not controllable | Observed only as errors. A 429 counts as an invocation and is not retried. |

**Accounting rules:**
- **Every attempted call counts as one invocation.** That includes calls ending in an error, timeout, refusal or truncation (`stop_reason: "max_tokens"`).
- **A truncated or refused output is recorded as is.** It is not continued or re-asked.
- **Missing usage never counts as zero.** If a call returns no `usage` (for example after a timeout, connection error or server error), it is charged at the measured input count and the full 16,000-token output cap.
- **One call at a time.** Before every call, the script checks the invocation count, the cumulative conservative cost plus the next call's maximum, and the phase deadline. It does not start the call if any would be exceeded.

## 8. Deterministic checks

These checks run after each response, without a model.

- **D1. Schema.** The response parses as JSON and validates against the frozen schema. A failing response is retained, and every answer in it is treated as `UNSUPPORTED`.
- **D2. Quotation fidelity.** Every `quote` is an exact substring of the rendered text of the excerpt it cites. A second, separately labelled report gives whitespace-normalized matches; it never upgrades a failed exact match.
- **D3. Source binding.**
  - Every cited `excerpt_id` exists in that case's packet.
  - The excerpt's source sha256 matches the hash-verified file.
  - Its byte range lies within the file.
  - Re-rendering the range reproduces the excerpt text.
- **D4. Reference integrity.** Every supporting or counterevidence id refers to a source statement in the same response that passed D2 and D3.
- **D5. Period, unit and dimension consistency.** Where a cited excerpt is a Part A fact, the answer's period, unit and dimensions must equal that fact's context and unit.
- **D6. Status consistency.** These answers are rewritten to `UNSUPPORTED` in the checked record; the model's original wording is kept:
  - any answer with no surviving supporting statement;
  - any answer marked `uses_outside_knowledge`;
  - any non-`UNRESOLVED` value of a categorical sub-question whose status is not `SUPPORTED_BY_PACKET`.

**What the checks do not establish.** Passing D1–D6 shows only that quotations are faithful, bound to hashed sources and well-formed. It does **not** show that an interpretation is correct, complete or economically meaningful.

## 9. Comparison and outcome rules

**Comparison is deterministic and keeps disagreement.** For each sub-question, the reader's and verifier's checked answers are classified as one of:
- `AGREE`: both give the same categorical value, both `SUPPORTED_BY_PACKET`;
- `DISAGREE`;
- `BOTH_UNRESOLVED`;
- `ONE_UNRESOLVED`;
- `CHECK_FAILED`.

For the free-text sub-questions (MCD-1, WMT-1, JNJ-1), the comparison is limited to whether each role has at least one checked supporting statement. The texts are kept side by side and never merged.

**The case outcome takes one of two values:**
- `CONCORDANT_PROPOSED_READING`: **every** categorical sub-question is `AGREE` and every check passed. This is a proposed research conclusion for human review.
- `UNRESOLVED`: anything else. The reason (disagreement, a failed check, unsupported, ambiguous or conflicting) is recorded for each sub-question.

There is no adjudication, majority or tie-break.

**Nothing follows automatically from either outcome.** In particular, neither outcome:
- amends a Stage 1 measurement;
- supersedes or resolves a claim;
- normalizes a value;
- changes a review item's status;
- assesses suitability.

## 10. Artifacts and preservation

**Location.** A new append-only set, `diagnostics/q2_share_count_study/stage2_pilot/`.

**What it would hold:**
- the frozen packet rules, prompts and schema, with hashes, frozen before collection;
- the packet manifest: excerpt ids, source hashes, byte ranges, rule ids and packet hashes;
- the collection manifest and logs;
- one request record per invocation (model, settings, SDK version, prompt hashes, packet hash and token count; no credentials);
- each raw response as returned;
- the D1–D6 check results;
- the comparison;
- a resource ledger with conservative accounting;
- a pilot report.

**What stays git-ignored,** as with Stage 1 raw data:
- collected filing documents, under `data/q2_share_count_study/stage2_raw/`;
- rendered packets, under `data/q2_share_count_study/stage2_packets/`.

**What may be committed:** manifests, hashes, outputs (which contain short quotations), checks and the report, only as approved under X2-6.

**Preservation:**
- Stage 1 outputs, corrected outputs, the preregistration and raw files are read-only to this pilot.
- No production observation, claim, evaluation or record is created.
- Pilot artifacts are never rewritten; corrections are appended.

## 11. Execution approval checklist and proposed resource budget

None of these is approved. Each is a separate approval.

1. **X2-1. Protocol freeze.** Approve this protocol, then freeze the packet rules, exact JSON Schema, prompts and sub-questions, with hashes, before any collection or invocation.
2. **X2-2. Collection.** The nine SEC EDGAR documents in §3.2 only, with at most 12 requests, 20,000,000 bytes and 15 minutes, and the Stage 1 collector rules.
3. **X2-3. Tooling.**
   - A standard-library packet builder and check script under `diagnostics/q2_share_count_study/stage2_pilot/`.
   - An orchestrating script using the official `anthropic` Python SDK, installed in `.venv` only at a recorded exact version, with no project dependency change.
4. **X2-4. Model invocations.**
   - Model and calls: at most 6 invocations of `claude-opus-5-5`, effort `high`, `max_tokens` 16,000 and at most 120,000 input tokens per call, plus at most 6 token-count calls.
   - Excluded: retries, continuations, fallbacks and adjudication.
   - Time: 600 s client timeout per call and 60 minutes for the invocation phase.
   - Cost: hard-derived bound of **US$4.80**, with conservative accounting of missing usage.
5. **X2-5. Credentials and external transmission.**
   - Use of the owner's Anthropic API credential, which is never written to any artifact.
   - Sending excerpts of these three public SEC filings to the Anthropic API.
6. **X2-6. Storage and commits.** Which pilot artifacts may be committed (§10).
7. **X2-7. Human review.** Named human reviewer or reviewers for the pilot outputs. Their role is to review proposed readings, not to adopt them. Any later use of a reading needs a separate decision.

**All 153 Stage 1 review items stay pending.** Stage 2 at large, Q2 rules, thresholds, U6, S0d, implementation and activation all remain outside this protocol.
