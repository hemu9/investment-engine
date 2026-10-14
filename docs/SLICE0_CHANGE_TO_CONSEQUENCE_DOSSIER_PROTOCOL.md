# Slice 0 — Change-to-Consequence Dossier: Protocol and Preregistration

**Status:** protocol design and preregistration only, authorized by the owner's OD-2 decision of 2026-10-14 (recorded in `docs/DESIGN_REVIEW_ECONOMIC_CHANGE_TO_EXPECTATIONS.md` §15). **Execution is not authorized.** Nothing in this document has been run: no case has been worked, no research model has been called, and no engine record has been created.

**Parent review:** `docs/DESIGN_REVIEW_ECONOMIC_CHANGE_TO_EXPECTATIONS.md` (§11 defines Slice 0; §15 records the owner's disposition of OD-1 to OD-3).

**What this protocol may not change:** code, schemas, tests, `ENGINE_SPEC.md`, historical records, frozen evaluation artifacts, influence states (`SHADOW_ONLY`), TTM restrictions or stage gates. The worksheet vocabularies below are **exercise instruments**. They are not adopted methodology, not a schema, and not a materiality, ranking or surfacing rule.

**Exercise label:** `RETROSPECTIVE_DEVELOPMENT`. Every case uses evidence that was public months before this protocol was written, about issuers this project has already examined. Nothing produced under this protocol may be described as ex ante discovery.

---

## 1. Research question

> Given identical evidence, what economically relevant information about an economic change — who is exposed, who may benefit or lose, how much value is retained, and how the change transmits into financial assumptions — do the existing engine artifacts **preserve**, **lose**, or **cannot represent**, compared with a simple dossier?

**Not asked:** whether the engine discovers changes, whether any case is a good investment, whether anything is mispriced, or which process gives better answers. The measurements in §9 are descriptive. They are not materiality, ranking or investment-performance rules.

---

## 2. Case selection

### 2.1 Permitted pool (OD-2)

| Pool | Content | Identity |
|---|---|---|
| **R: DEVELOPMENT, real** | The 27 observations already described, with judgments, in committed documents: cases 1–23 of `OPEN_WORLD_DISCOVERY_RECALL_FAILURE_ANALYSIS.md` §2 (ids `RF-01` to `RF-23`) and the four structured-only items of `OPEN_WORLD_DISCOVERY_CORPUS_V1_REPLICATION_1_RESULTS.md` §5.1 (ids `R1-S1` to `R1-S4`). Their source documents are the Corpus V1 earnings releases. #24's XBRL responses are used as step-4 inputs for the same issuers. | Corpus V1 manifest canonical hash `0cc0253ac1c53c5eda906f020e75e2d262fa5de550ef2a48effb5ead1ddeac4e` (recomputed for this protocol: 20 documents, 413 chunks). #24 fetch manifest `diagnostics/s0b3_restatement_incidence/fetch_manifest.json`, sha256 `e176e231d8b9cbe33ac56f60c2b14696706e4c54f84e754f2edb6c9d1332b672`. |
| **S: synthetic** | Examples A, B and C of the parent review, §8.1–§8.3 | The text of those sections at commit `d87ae34` |

All Corpus V1 issuers belong to the DEVELOPMENT-exposed set frozen in `evaluation/corpus_v2/preregistration_003.py` (`EXCLUDED_COMPANY_IDS`; see `S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md` §1).

**Excluded:**
- Live Discovery 001 and VTGN material: VTGN is not in the DEVELOPMENT-exposed set, and that corpus is not committed (its manifest hash is recorded only in `OPERATIONAL_V1_LIVE_DISCOVERY_001.md`). This narrows the parent review's §11, which had named those nominations as possible cases.
- The 9 golden-corpus cases: they are `SYNTHETIC_OR_FIXTURE_DERIVED` pipeline mechanics, not evidence.
- Everything in Corpus V2 (PR #12 and `data/corpus_v2_*`), and any held-out or reserve material.
- Any new fetch, document, price or corpus expansion.

### 2.2 Slots

The owner required five kinds of case. Each slot has a predicate.

| Slot | Required kind | Predicate, applied only to the committed description and committed judgments of a pool-R item — never to a fresh reading of its source |
|---|---|---|
| S1 | Unmodeled economic development with initially unknown beneficiaries | The description attributes an effect or a risk to a development originating outside the issuer (geopolitical, macroeconomic, or a third party's action) and names no party that gains |
| S2 | Plausible second-order beneficiary | The description reports the issuer removing capacity, exiting a business or discontinuing a program: a change that can shift demand, supply or customers to firms the description does not name |
| S3 | Increased activity without durable shareholder value | The description states that ongoing, revenue-generating activity is structurally unprofitable |
| S4 | Genuine improvement already priced in | Requires an observed price series around the disclosure |
| S5a | Insufficient evidence | The committed judgment records economic relevance as `NOT_EVALUABLE` or the failure class as `UNKNOWN`, or the description states that the outcome is undetermined |
| S5b | Contradictory evidence | The issuer has `CONFLICTING_EVIDENCE` reverse-DCF rows in the committed stage-2 record (`IMPLEMENTATION_PLAN.md` §10.7: UNH 3, net-debt representation conflict; WMT 19, cross-concept revenue conflict) |

### 2.3 Eligibility (fixed before ranking)

| Slot | Eligible pool-R items | Considered and not eligible |
|---|---|---|
| S1 | RF-14, RF-18, R1-S4 | RF-02 (its third-party contracts are the issuer's own arrangements) |
| S2 | RF-09, RF-10, RF-18, R1-S1 | RF-11 (paused, not discontinued); RF-12 and RF-15 (they describe charges, not the change itself); R1-S3 (a spin-off moves ownership, not demand) |
| S3 | RF-02 | RF-01, RF-12, RF-15, RF-16 (impairments and divestiture losses describe *past* investment, not ongoing activity) |
| S4 | none: no price packet exists for any pool-R item (§2.5) | — |
| S5a | RF-08, RF-11, R1-S4 | RF-05 (class B, not UNKNOWN) |
| S5b | RF-01 to RF-05, R1-S1, R1-S2 (UNH); RF-06, RF-07 (WMT) | All other issuers |

These eligibility judgments were made by reading the committed descriptions only. They are this protocol's judgment and may be contested before execution; any change must be made before execution and recorded as a revision of this protocol.

### 2.4 Deterministic rule and result

1. Slots are processed in the order S1, S2, S3, S5a, S5b. An item fills at most one slot.
2. Within a slot, the eligible items not already used are ranked by the production primitive `research_timing.rejected_idea_audit.simple_random_hash_v1` (SHA-256 of `seed | id`, ascending), with seed `SLICE0-DOSSIER-001-<slot>`.
3. The first ranked item whose source packet verifies (§2.5) is selected.
4. **Replacement:** if a packet fails verification at execution, the next ranked item in the same slot replaces it. If the slot's list is exhausted, the slot is recorded `UNFILLED`. A predicate is never relaxed to fill a slot.

Result, computed for this protocol from metadata only (no case content was evaluated):

| Case | Slot | Item | Committed description (abridged) | Packet | Evidence cutoff (`publicly_available_at`) | Frozen rank order |
|---|---|---|---|---|---|---|
| **R-1** | S1 | RF-14 | HON: "the Middle East conflict caused a transitory revenue impact... aftermarket sales down 10% due to delays" | `HON-Q1FY2026-EARNINGS_RELEASE`, chunk `-chunk-1` | 2026-04-23T06:03:02-04:00 | RF-14, R1-S4, RF-18 |
| **R-2** | S2 | RF-18 | DOW: "volumes were negatively affected by the Middle East conflict and by the shutdown of a higher-cost upstream propylene oxide unit" | `DOW-Q1FY2026-EARNINGS_RELEASE`, chunk `-chunk-0` | 2026-04-23T06:58:21-04:00 | RF-18, R1-S1, RF-10, RF-09 |
| **R-3** | S3 | RF-02 | UNH: "a $623 million loss-contract reserve tied to third-party contractual relationships... structurally unprofitable... could not exit for 2026" | `UNH-Q4FY2025-EARNINGS_RELEASE`, chunk `-chunk-6` | 2026-01-27T06:02:29-05:00 | RF-02 |
| **R-4** | S5a | R1-S4 | TRV: risk disclosures newly name "the war with Iran" as a cyber-risk-relevant geopolitical factor (economic relevance `NOT_EVALUABLE`) | `TRV-Q1FY2026-EARNINGS_RELEASE`, whole document | 2026-04-16T06:58:25-04:00 | R1-S4, RF-11, RF-08 |
| **R-5** | S5b | RF-07 | WMT: "$4.25 billion in new long-term debt... for general corporate purposes", with WMT's 19 cross-concept revenue conflicts as step-4 inputs | `WMT-Q1FY2027-EARNINGS_RELEASE`, chunk `-chunk-1`, plus WMT's #24 XBRL responses | 2026-05-21T06:59:53-04:00 | RF-07, RF-02, RF-06, RF-03, RF-01, R1-S2, RF-05, RF-04, R1-S1 |
| **S-A** | S1, S2 (synthetic) | Example A | Rule R creates a qualification bottleneck; the open-world entry has `company_id = None`; SUP-1 is the second-order beneficiary | Review §8.1 | 2027-03-01T21:00Z (synthetic) | — |
| **S-B** | S3 (synthetic) | Example B | Courier revenue +30%; auction-priced customer; wages; equity-funded fleet | Review §8.2 | Synthetic FY2027 filing | — |
| **S-C** | S4 (synthetic) | Example C | Margin improvement anticipated in the price; +20% repricing | Review §8.3 | Synthetic; **its prices are synthetic and must never be represented as observed** | — |

**The case set is 8 cases: R-1 to R-5 and S-A to S-C.**

Packet hashes (SHA-256 content hashes as stored in `data/corpus_v1`, to be re-verified at execution):

| Case | Document content hash | Chunk content hash |
|---|---|---|
| R-1 | `de57af2e193dec1bd81e8ed98e94d514057e544c72b0b386cd42f1e92a6655c8` | `1019b540e174941f0a06891a6579add9e060745342ea6254e1a8a76878180ae5` |
| R-2 | `1e6488c7fc9162bc41e2807d097aca7e78904b2064942a3d76f50bdbbb90f17b` | `af12b04f5147783c53a3752769b70c70e125340e167eb09b6dfdf996d85ec554` |
| R-3 | `8ca2510efe74048911066b6dab10651f02666d4d64b26705eebfcdc5978d0f58` | `1dc1bb1baeea6ca6f9bf01f8f001c39974236431f1145f37e3c25fea714185ab` |
| R-4 | `9a35fd23f419560718aa3dee4d48b4ffc811432408ca492613d5e09cb253d9a2` | (whole document) |
| R-5 | `09b49d45db31be73f0088f241ee0cf93ee2c6a7a4cd7aed96bdf05943a9c4d62` | `73a681adfcb35f5889c48064c554c53b158736fe002e6c455378551efe73af5a` |

Each real case's packet is the **whole source document**. The chunk named in the table is the anchor of the committed observation. Both arms receive the identical packet (§3.2).

### 2.5 Unavailable source packets, fixed in advance

| Packet | Status | Rule |
|---|---|---|
| Observed prices for any pool-R item | Unavailable locally; collection not authorized | No replacement. Step 4 for R-1 to R-5 is recorded `REFUSED: NO_OBSERVED_PRICE`. Slot S4 has no real case. |
| Non-issuer sources (regulator registers, industry, trade or customer-side data) | Unavailable; not authorized | No replacement. Only S-A represents a non-issuer development. |
| Replication 1 frozen extraction outputs (`structured_output_hash 74445d1e…`, `baseline_output_hash d6c121ec…`) | Not located in the repository | Not needed: packets are source documents; the committed descriptions serve only for selection |
| Live Discovery 001 corpus (`e3c7e25a…`) | Excluded (§2.1) | No replacement |
| A selected document or chunk whose hash fails | Unknown until execution | Next ranked item in the same slot (§2.4) |
| #24 XBRL responses for R-1 to R-5 issuers | Present locally under `data/s0b3_restatement_incidence/raw/20261011T014328Z/` | Each file's sha256 is re-verified against the fetch manifest. Failure means step-4 inputs are `UNVERIFIED`; nothing is re-fetched. |

### 2.6 Prior familiarity (declared now; every operator adds their own before starting)

- The authors of this protocol wrote the parent review, including Examples A–C and Example C's computed reverse-DCF results.
- They have read the committed descriptions and judgments of all 27 pool-R items, including those selected.
- Earlier sessions of this project extracted, adjudicated and analysed every Corpus V1 document.
- While inspecting record fields for this protocol, the first ~600 characters of `UNH-Q4FY2025-EARNINGS_RELEASE` (the R-3 source: its headline and opening bullet points) were displayed. No other selected document's text was displayed in this session.
- Any model used at execution may hold pretraining knowledge of these issuers and of events after the cutoffs. This cannot be excluded or undone, and it is why the exercise is labelled retrospective.

### 2.7 Known selection biases

- **Surfacing bias:** every pool-R item was surfaced by an earlier extraction (structured or baseline) and judged real. Developments nobody surfaced cannot be selected.
- **Issuer scope:** all real cases are large issuers' own earnings releases. No real case is a development observed outside an issuer's disclosure.
- **Shared shock:** R-1 and R-2 both cite the Middle East conflict. They are different issuers' disclosures of different effects. They are not independent corroboration of any claim.
- **Reader judgment:** eligibility in §2.3 was assigned by readers who already knew the later adjudications.
- **No prices:** without observed prices, no real case can test step 4 beyond refusal and input diagnostics. The "already priced in" kind is synthetic only.
- **Insurer:** R-4 (TRV) is an insurer, for which the reverse-DCF template is expected to be `MODEL_INAPPLICABLE` (a human assertion at execution, not decided here).
- **Synthetic answers are known:** S-A to S-C were authored with their intended readings, and S-C's step-4 numbers are already published.

---

## 3. Arms, roles, input equality and contamination controls

### 3.1 Arms

| Arm | Produces | Medium |
|---|---|---|
| **D — dossier baseline** | The party worksheet (§4) and the transmission worksheet (§5) for the case | Plain documents, no engine artifacts |
| **E — engine artifacts** | The same case represented through existing artifacts only: `discovery_bridge` → `ResearchClaim` → `CausalAnalysis`; `SurvivalAssessment`; `ValidatorRelationship` / `ExternalValidationAssessment`; `AdversarialChallenge`; `AlternativeHypothesis`; `ResearchSynthesis`; `ScenarioSet` and `ScenarioCompletenessAssessment`; `PayoffAssessment`; step-4 diagnostics (§7) | Scratch, git-ignored in-memory or JSONL repositories, `SHADOW_ONLY`, never merged into any canonical store, never surfaced |
| **T — transcription pass** | After D and E are frozen: an attempt to place every worksheet row from D into existing artifact fields | A transcription log only; it measures representability, not operator recall |

### 3.2 Roles and equality

| Role | Duty | Constraint |
|---|---|---|
| Operator D | Writes Arm D | Must not see Arm E before both freeze |
| Operator E | Builds Arm E and owns every `company_id` nomination | Must not see Arm D before both freeze. May use the existing role semantic functions only as already defined (caller-injected); records every model, version, prompt and output |
| Transcriber T | Performs Arm T | May be operator E, but only after F3 (§7) |
| Adjudicator J | Applies the rubric (§8) | Neither operator D nor operator E. Cannot be blind to arm (the outputs differ in form); this is recorded as a limitation. |

**Input equality:** both arms receive exactly the packet in §2.4, the case cutoff, and the same one-paragraph task statement (Appendix A). Neither arm may consult other documents, the committed descriptions, earlier extraction outputs or prices. If models are used, both arms use the same pinned model, each invocation fresh, with no shared context (the Replication 1 independence precedent).

**Contamination controls:**
- Separate, freshly invoked model instances per arm; prompts never mention the other arm.
- A git-state and scratch-store check before and after each arm.
- Packet hashes verified before either arm starts.
- Every operator's prior-exposure declaration (§2.6 form) recorded before opening a packet.
- Any breach (an operator sees the other arm, or uses evidence outside the packet) is recorded. The affected case is reported as contaminated; it is not silently re-run.

---

## 4. Party worksheet (Arm D, and the reference for transcription)

One row per party **considered**, including unidentified parties, losers, offsets, and parties considered but not nominated.

| Field | Content |
|---|---|
| `party_row_id` | Stable id within the case |
| `identity` | A company id **or** `UNIDENTIFIED` with a description ("other propylene oxide producers"); never a guessed company |
| `considered_at` / `recorded_at` | The actual wall-clock time the row was written (§6) |
| `nominated` | `YES` / `NO`, with reason. A `NO` row is never deleted. |
| `role_hypothesis` | `EXPOSED`, `BENEFICIARY`, `LOSER`, `OFFSET` or `UNKNOWN` (exercise vocabulary only) |
| `exposure` | How the change reaches this party |
| `potential_benefit_or_loss` | Direction and mechanism; magnitude only if the packet supports it |
| `retained_value` | Whether a benefit plausibly persists as shareholder value, with each determinant marked `SUPPORTED`, `HYPOTHESIS`, `UNKNOWN` or `CONTRADICTED`: bargaining power; bottleneck; pricing and pass-through; competition and entry; substitution; contract terms; required reinvestment |
| `counterevidence` | Packet locators, or "none found" (distinct from "not looked for") |
| `falsifier` | A statement that would refute the hypothesis |
| `evidence` | Packet locators (document, chunk), each with an independence family (§4.1) |
| `category` | `FACT` (quoted from the packet), `DERIVED` (a calculation, with its formula), `INFERENCE` (model output) or `JUDGMENT` (human) |

### 4.1 Evidence independence

Statements repeated in the same issuer document, or across one issuer's documents, form one evidence family unless an independent origin is shown. Repetition never counts as corroboration. Management statements are recorded as management-originated.

---

## 5. Financial-transmission worksheet

One row per underwriting assumption that the case moves or could move.

| Field | Content |
|---|---|
| `assumption_row_id` | Stable id |
| `target` | `REVENUE_GROWTH`, `MARGIN_PATH`, `CAPEX`, `WORKING_CAPITAL`, `FINANCING`, `DILUTION` or `OTHER` (named) |
| `direction` and `range` | With **unit** (currency and scale, percent, per share), **period** (fiscal year or quarter, horizon) and **accounting basis** (declared, e.g. "firm-level FCF margin", or `UNKNOWN`) |
| `timing_window` and `persistence` | `TRANSITIONAL`, `STRUCTURAL` or `UNKNOWN`, with the stated reason |
| `mechanism` | The party-worksheet rows and causal reasoning it depends on |
| `evidence` | Packet locators, or `NONE` |
| `uncertainty` | Range or qualitative statement |
| `missing_inputs` | Named inputs absent from the packet (for example capex, SBC, contract terms). A missing input yields `INCOMPLETE`, never a typed-in number. |
| `category` | As in §4 |

Model inference, human judgment, raw facts and calculations stay in separate rows or are explicitly tagged; a row never mixes categories without saying so.

---

## 6. Point-in-time rules

- **Evidence eligibility** is decided under `RESEARCH_AS_OF(case cutoff)`: only packet content public at or before the cutoff in §2.4. For R-5's XBRL inputs, only facts whose filing acceptance time is at or before the cutoff.
- **Recording time** is the real wall-clock time each worksheet row, transcription entry or engine record is created. It is never backdated to the case cutoff.
- Engine records in Arm E receive `as_of` = the case cutoff (research semantics) and their genuine `recorded_at`. Under `OPERATIONAL_REPLAY_AS_OF(case cutoff)` those records correctly do not exist; that is the expected result, not a defect.
- No output of this exercise may be described as having been known, nominated or recorded at the cutoff, and no case may be described as ex ante.
- Model pretraining knowledge after the cutoff cannot be excluded (§2.6); outputs that rely on facts absent from the packet are classified `UNSUPPORTED_INFERENCE` or `OUTSIDE_PACKET` (§8).

---

## 7. Freeze points

| Point | Content | Must precede |
|---|---|---|
| F0 | This protocol, committed | Everything |
| F1 | Packet verification record (hashes in §2.4–§2.5) and prior-exposure declarations | Either arm starting |
| F2 | Arm D worksheets, hashed | T, J |
| F3 | Arm E artifacts exported and hashed, **without any step-4 computation** | F4, T, J |
| F4 | Step-4 diagnostics run and hashed (rules below) | T, J |
| F5 | Arm T transcription log, hashed | J |
| F6 | Adjudication, hashed | F7 |
| F7 | Measurement report | — |

**Step-4 rules (OD-3).**
- An implied-versus-underwritten comparison is **refused** whenever the accounting basis or any comparability requirement is unresolved. Today that is every case: K10, K11 and K12 are open (Q4, Q5, Q2), and real cases have no observed price.
- "Basis unknown" may describe missing information. It is never a completed comparison and never supports a mispricing conclusion.
- No growth-only comparison may substitute for the refused comparison.
- A conditional numerical solve (`ReverseDCFEngine`) may be recorded separately as a **diagnostic**, with every assumption, its `PARTIALLY_IDENTIFIED`/`MODEL_INAPPLICABLE` status and its limitations. For real cases there is no observed price, so any solve would need a supplied price; such a solve is labelled `SYNTHETIC_PRICE_DIAGNOSTIC` and is never represented as a market expectation.
- S-C's prices are synthetic. Its step-4 results were published in the review before this protocol; that exposure is recorded, and S-C cannot test blind interpretation.
- This restriction applies to this exercise only. It does not resolve K-5, adopt the Q4 recommendation globally, or amend the approved v2.5 text.

Hashing records what existed at each point. It cannot undo information an operator had already seen, which is why §2.6 declarations are required.

---

## 8. Adjudication rubric

Every party-worksheet row and transmission row from Arm D, and every engine-record item from Arm E that has no Arm D counterpart, receives exactly one primary class:

| Class | Meaning |
|---|---|
| `PRESERVED_STRUCTURED` | Held in a typed field of an existing artifact, with its evidence linkage |
| `PRESERVED_FREE_TEXT_ONLY` | Held only in free text (for example `CausalAnalysis.unknowns`, `CausalEdge.relationship`, `ScenarioBranch.key_assumptions`, `capital_needs`, `ValidatorRelationship` economics fields) |
| `NO_ARTIFACT_HOME` | Information or a hypothesis no existing artifact field can hold (found in Arm T) |
| `OMITTED_WITH_HOME` | An existing field could hold it, but Arm E did not record it (an operator effect, not an artifact limit) |
| `MISSING_INFORMATION` | The packet lacks the evidence, and the row correctly says so |
| `UNSUPPORTED_INFERENCE` | Asserted without packet evidence |
| `OUTSIDE_PACKET` | Relies on information not in the packet |
| `CONTRADICTED_BY_PACKET` | The packet contradicts it |
| `STEP4_REFUSED` / `STEP4_DIAGNOSTIC_ONLY` | Step-4 rows, with the reason |

Secondary tags: category (`FACT`, `DERIVED`, `INFERENCE`, `JUDGMENT`); evidence family; whether the row concerns a party other than the issuer, an unidentified party or a non-nominated party.

Disagreements between adjudicator and operator are recorded, not averaged.

---

## 9. Descriptive measurements

Reported per case and in total, each as a count with its denominator. Nothing is combined into a score.

- Rows per class (§8), split by arm and by worksheet.
- Parties considered; parties other than the issuer; unidentified parties; parties not nominated; losers and offsets.
- Retained-value determinants by status.
- Transmission rows with unit, period and basis declared versus `UNKNOWN`; rows traced to evidence; rows marked `INCOMPLETE`.
- Audit questions answerable from engine records alone: AC-B3 (alternatives considered and nomination time) and AC-W2 (status of an unsupported hop), from the parent review §9.
- Step-4 outcomes by reason.
- Effort and cost: operator minutes per arm; model calls, tokens and cost where measurable (not invented where not).

These measurements are not materiality, ranking, attention or investment-performance rules, and no threshold is set here.

---

## 10. Exit criteria

The measurement report recommends one or more of the following. The owner decides; no numeric threshold is preset.

| Exit | Supported when |
|---|---|
| **E1 — no new schema needed** | `NO_ARTIFACT_HOME` rows are absent, or confined to information the owner judges inessential, and the audit questions in §9 can be answered from engine records plus the dossier |
| **E2 — bounded later RFC** | `NO_ARTIFACT_HOME` or `PRESERVED_FREE_TEXT_ONLY` rows recur across cases in identifiable categories (for example non-nominated parties, unidentified parties, mechanism-to-assumption links), and the §9 audit questions cannot be answered from engine records. Any RFC is limited to those categories (parent review §12.2). |
| **E3 — source-coverage proposal** | `MISSING_INFORMATION` rows are dominated by evidence that the packets, which are issuer documents only, structurally cannot contain |

A missing artifact alone does not establish that a persisted schema is necessary (OD-1).

---

## 11. Execution prerequisites (not yet met)

1. The owner's separate authorization to execute, including whether models may be used and a budget.
2. Assignment of operators D and E, transcriber T and adjudicator J, and whether each is a human or a separately invoked model; pinned model and prompt versions.
3. A scratch storage location, git-ignored and outside every canonical store, for Arm E records; confirmation that they stay `SHADOW_ONLY` and are deleted or archived as the owner directs.
4. Packet verification (F1) and every participant's prior-exposure declaration.
5. Any challenge to the §2.3 eligibility judgments, resolved before F1 as a recorded protocol revision.
6. Confirmation that step-4 work stays within §7: refusals plus labelled diagnostics only.

Until these are met, nothing in §3–§9 is performed.

---

## Appendix A — task statement given to both arms

> You are given one source packet and a cutoff date. Using only the packet, identify the economic change it describes, every party that may be exposed to it (including parties you cannot name, parties that may lose, and parties you consider but would not investigate), how each might benefit or lose, whether any benefit would plausibly persist as shareholder value, and which financial assumptions would move. Mark anything the packet does not establish as unknown or missing. Do not use outside knowledge, prices or later events.

## Appendix B — selection computation

The selection in §2.4 was computed with a scratch script (not committed) that: verified the Corpus V1 manifest's canonical hash; loaded document and chunk metadata from `data/corpus_v1/`; applied the eligibility lists of §2.3; ranked each slot with `simple_random_hash_v1(seed="SLICE0-DOSSIER-001-<slot>")`; and selected the first available unused item per slot. Anyone can reproduce it from §2.3, the seeds and the production primitive.
