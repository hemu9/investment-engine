# Slice 0 — Change-to-Consequence Dossier: Protocol and Preregistration

**Revision 2 (2026-10-14).** Revised at the owner's direction before any operator is assigned or any execution budget is requested. Revision 1 (commit `e8c0c5d`) is preserved in git, and Appendix C quotes every passage this revision changes.

**Status:** protocol design and preregistration only, authorized by the owner's OD-2 decision of 2026-10-14 (recorded in `docs/DESIGN_REVIEW_ECONOMIC_CHANGE_TO_EXPECTATIONS.md` §15). **Execution is not authorized.** Nothing in this document has been run: no case has been worked, no research model has been called, and no engine record has been created.

**Current status (updated 2026-10-22).** The status line above records Revision 2 as written.

**Date convention.** Dates in this note are UTC calendar dates of the recording commits. The repository host's local time zone is America/Los_Angeles (UTC−7 at these dates), so entries recorded after 00:00 UTC on 2026-10-22 fall on 2026-10-21 in local time. Appendix D's pilot authorization gives both zones.

Since Revision 2:
- the owner authorized a bounded pilot of R-1 and S-A (Appendix D), and it was executed and reported (`docs/SLICE0_PILOT_REPORT.md`);
- on 2026-10-21 the owner paused further execution and directed a dated correction to that report (its §10);
- a Revision 3 of this protocol was proposed in `docs/SLICE0_PROTOCOL_REVISION_3_PROPOSAL.md`;
- later on 2026-10-21 the owner accepted the correction, approved Revision 3 as an exercise instrument with clarifications, and authorized one deterministic placeholder dry run (Appendix E);
- the dry run was executed on synthetic fixtures with no model invocation and is reported in `docs/SLICE0_REVISION_3_DRY_RUN_REPORT.md`;
- the owner then authorized completing the placeholder dry run, repairing four instrument defects, and resolving `NONE_FOUND` as an Axis-1 status for this exercise (Appendix F). That second round was completed on synthetic fixtures, with no model invocation, and is reported in the same dry-run report.
- on 2026-10-22 the owner authorized one P2 transcription diagnostic on R-1 rows P4 and P9 (Appendix G). It ran with a single invocation and is reported in `docs/SLICE0_P2_DIAGNOSTIC_REPORT.md`.
- on 2026-10-22 the owner stopped semantic testing. Outside this protocol, the owner then approved Option A as an interim `SHADOW_ONLY` manual research practice (design review §17), with Options B and C deferred. Its dossier is under `docs/research_dossiers/`.

Revision 2's text is preserved unchanged below. Revision 3, as clarified, amends it for any future execution.

**No semantic execution is authorized.** This status cleanup authorizes no further semantic invocation, and the pilot's eight unused invocations remain unused.

**Parent review:** `docs/DESIGN_REVIEW_ECONOMIC_CHANGE_TO_EXPECTATIONS.md` (§11 defines Slice 0; §15 records the owner's disposition of OD-1 to OD-3).

**What this protocol may not change:** code, schemas, tests, `ENGINE_SPEC.md`, historical records, frozen evaluation artifacts, influence states (`SHADOW_ONLY`), TTM restrictions or stage gates. The worksheet and rubric vocabularies below are **exercise instruments**. They are not adopted methodology, not a schema, and not a materiality, ranking or surfacing rule.

**Exercise label:** `RETROSPECTIVE_DEVELOPMENT`. Every real case uses evidence that was public months before this protocol was written, about issuers this project has already examined. Its conclusions concern **information preservation only**. Issuer-only packets cannot validate broad economic discovery, and synthetic prices cannot validate real-market mispricing performance. Nothing produced under this protocol may be described as ex ante discovery.

---

## 1. Research question

> Given identical evidence, what economically relevant information about an economic change — who is exposed, who may benefit or lose, how much value is retained, and how the change transmits into financial assumptions — do the existing engine artifacts **preserve**, **lose**, or **cannot represent**, compared with a simple dossier?

**Not asked:** whether the engine discovers changes, whether any case is a good investment, whether anything is mispriced, or which process gives better answers. The measurements in §9 are descriptive. They are not materiality, ranking or investment-performance rules.

---

## 2. Case selection

### 2.1 Permitted pool (OD-2)

| Pool | Content | Identity |
|---|---|---|
| **R: DEVELOPMENT, real** | The 27 observations already described, with judgments, in committed documents: cases 1–23 of `OPEN_WORLD_DISCOVERY_RECALL_FAILURE_ANALYSIS.md` §2 (ids `RF-01` to `RF-23`) and the four structured-only items of `OPEN_WORLD_DISCOVERY_CORPUS_V1_REPLICATION_1_RESULTS.md` §5.1 (ids `R1-S1` to `R1-S4`). Their source documents are the Corpus V1 earnings releases. | Corpus V1 manifest canonical hash `0cc0253ac1c53c5eda906f020e75e2d262fa5de550ef2a48effb5ead1ddeac4e` (recomputed for this protocol: 20 documents, 413 chunks) |
| **Step-4 inputs (not evidence packets)** | #24's XBRL responses for the same issuers, used only for step-4 input resolution (§3.3) | `diagnostics/s0b3_restatement_incidence/fetch_manifest.json`, sha256 `e176e231d8b9cbe33ac56f60c2b14696706e4c54f84e754f2edb6c9d1332b672` |
| **S: synthetic** | Examples A, B and C of the parent review, §8.1–§8.3, with the time mapping of §6.2 | The text of those sections at commit `d87ae34` |

All Corpus V1 issuers belong to the DEVELOPMENT-exposed set frozen in `evaluation/corpus_v2/preregistration_003.py` (`EXCLUDED_COMPANY_IDS`; see `S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md` §1).

**Excluded:**
- Live Discovery 001 and VTGN material: VTGN is not in the DEVELOPMENT-exposed set, and that corpus is not committed. This narrows the parent review's §11, which had named those nominations as possible cases.
- The 9 golden-corpus cases: they are `SYNTHETIC_OR_FIXTURE_DERIVED` pipeline mechanics, not evidence.
- Everything in Corpus V2 (PR #12 and `data/corpus_v2_*`), and any held-out or reserve material.
- Any new fetch, document, price or corpus expansion.

### 2.2 Slots

| Slot | Required kind | Predicate, applied only to committed descriptions, committed judgments or committed date-qualified records — never to a fresh reading of a source |
|---|---|---|
| S1 | Unmodeled economic development with initially unknown beneficiaries | The description attributes an effect or a risk to a development originating outside the issuer (geopolitical, macroeconomic, or a third party's action) and names no party that gains |
| S2 | Plausible second-order beneficiary | The description reports the issuer removing capacity, exiting a business or discontinuing a program: a change that can shift demand, supply or customers to firms the description does not name |
| S3 | Increased activity without durable shareholder value | The description states that ongoing, revenue-generating activity is structurally unprofitable |
| S4 | Genuine improvement already priced in | Requires an observed price series around the disclosure |
| S5a | Insufficient evidence about the mechanism | The committed judgment records economic relevance as `NOT_EVALUABLE` or the failure class as `UNKNOWN`, or the description states that the outcome is undetermined |
| S5b-M | Contradictory evidence about the economic mechanism | A committed record states that evidence public by the item's cutoff contradicts the described mechanism |
| S5b-I | Conflicting financial input claims, time-qualified | A committed, date-qualified record shows a `CONFLICTING_EVIDENCE` resolution of a reverse-DCF input for the item's issuer at an evaluation date **on or before the item's cutoff**, for the accounting anchor that would still apply at the cutoff. Later evaluation dates and other issuers' conflicts are never used. |

**Missing or incomparable inputs** are not a slot. They are a step-4 disposition (§8.4) recorded for every case. Every real case already has one predetermined instance: no observed price (§2.5).

**Three kinds of "contradiction" are kept apart throughout this protocol:**

| Kind | Where it can appear | Counted as |
|---|---|---|
| Contradictory evidence about the mechanism | Inside the case's evidence packet | Evidence status `CONTRADICTED` of the affected units (§8.2) |
| Conflicting financial input claims | Step-4 inputs only (§3.3) | Step-4 disposition `REFUSED_INPUTS_CONFLICTING` (§8.4). **Never** counterevidence on the economic development. |
| Missing or incomparable inputs | Step-4 inputs, or the packet | Step-4 disposition, or evidence status `LABELLED_UNKNOWN` |

### 2.3 Eligibility (fixed before ranking)

| Slot | Eligible pool-R items | Considered and not eligible |
|---|---|---|
| S1 | RF-14, RF-18, R1-S4 | RF-02 (its third-party contracts are the issuer's own arrangements) |
| S2 | RF-09, RF-10, RF-18, R1-S1 | RF-11 (paused, not discontinued); RF-12 and RF-15 (they describe charges, not the change itself); R1-S3 (a spin-off moves ownership, not demand) |
| S3 | RF-02 | RF-01, RF-12, RF-15, RF-16 (impairments and divestiture losses describe *past* investment, not ongoing activity) |
| S4 | none: no price packet exists for any pool-R item (§2.5) | — |
| S5a | RF-08, RF-11, R1-S4 | RF-05 (class B, not UNKNOWN) |
| S5b-M | **none.** No committed record states that packet evidence contradicts any pool item's mechanism. | All 27 items. Establishing a contradiction would require working the case. |
| S5b-I | RF-06, RF-07 (WMT), per the date-qualified table below | RF-01 to RF-05, R1-S1, R1-S2 (UNH): no conflict at the latest committed evaluation date on or before their cutoffs |

**S5b-I date-qualified evidence.** Source: `diagnostics/s0_net_debt_blockers/baseline_inventory.json` (sha256 `4c822802cfd6c69731e5da8920ba930ea38931257fb2c67a2b240d96bb16149e`; committed in `38d966f`; "S0 data-blocker investigation, part A … #24 raw data; RESEARCH_AS_OF"). Reverse-DCF statuses there use a placeholder price. Conflict detection happens before any solve, so the price does not affect it. Later net-debt work left these statuses unchanged (`IMPLEMENTATION_PLAN.md` §10.8–§10.9).

| Item | Cutoff | Latest committed evaluation date ≤ cutoff | Anchor (period end) | Status and reason |
|---|---|---|---|---|
| RF-01, RF-02, RF-03, R1-S1 (UNH Q4 FY2025) | 2026-01-27 | 2026-01-01 | 2024-12-31 | `SOLVED`: no conflict |
| RF-04, RF-05, R1-S2 (UNH Q1 FY2026) | 2026-04-21 | 2026-04-01 | 2025-12-31 | `INSUFFICIENT_EVIDENCE` (net debt not at the anchor): no conflict |
| RF-06 (WMT Q4 FY2026) | 2026-02-19 | 2026-01-01 | 2025-01-31 | `CONFLICTING_EVIDENCE`: independent FACT `REVENUE` observations disagree for the latest period |
| RF-07 (WMT Q1 FY2027) | 2026-05-21 | 2026-04-01 | 2026-01-31 | `CONFLICTING_EVIDENCE`: same reason |

The committed record evaluates on the first day of each quarter. Neither it nor any other committed record evaluates at the exact cutoffs. Filings public between the last committed date and a cutoff could change the result. The S5b-I assignment is therefore **provisional** and carries the preregistered eligibility check in §7.2.

The WMT revenue conflict concerns the issuer's annual revenue claims. It is unrelated to either development's mechanism (a buyback authorization or a debt issuance), and it is never counted as counterevidence on that development.

### 2.4 Deterministic rule and result

1. Slots are processed in the order S1, S2, S3, S5a, S5b-M, S5b-I. An item fills at most one slot.
2. Within a slot, the eligible items not already used are ranked by the production primitive `research_timing.rejected_idea_audit.simple_random_hash_v1` (SHA-256 of `seed | id`, ascending), with seed `SLICE0-DOSSIER-001-<slot>`. S5b-I reuses Revision 1's seed `SLICE0-DOSSIER-001-S5b`, so its frozen rank order is unchanged.
3. The first ranked item whose source packet verifies (§2.5) is selected.
4. **Replacement:** if a packet fails verification, or a provisional eligibility check fails (§7.2), the next ranked eligible item in the same slot is checked the same way. If the list is exhausted, the slot is recorded `UNFILLED`. A predicate is never relaxed to fill a slot.

Result (computed from metadata and committed records only; no case content was evaluated):

| Case | Slot | Item | Committed description (abridged) | Evidence packet | Cutoff (`publicly_available_at`) | Frozen rank order | Status |
|---|---|---|---|---|---|---|---|
| **R-1** | S1 | RF-14 | HON: "the Middle East conflict caused a transitory revenue impact... aftermarket sales down 10% due to delays" | `HON-Q1FY2026-EARNINGS_RELEASE` | 2026-04-23T06:03:02-04:00 | RF-14, R1-S4, RF-18 | Final |
| **R-2** | S2 | RF-18 | DOW: "volumes were negatively affected by the Middle East conflict and by the shutdown of a higher-cost upstream propylene oxide unit" | `DOW-Q1FY2026-EARNINGS_RELEASE` | 2026-04-23T06:58:21-04:00 | RF-18, R1-S1, RF-10, RF-09 | Final |
| **R-3** | S3 | RF-02 | UNH: "a $623 million loss-contract reserve tied to third-party contractual relationships... structurally unprofitable... could not exit for 2026" | `UNH-Q4FY2025-EARNINGS_RELEASE` | 2026-01-27T06:02:29-05:00 | RF-02 | Final |
| **R-4** | S5a | R1-S4 | TRV: risk disclosures newly name "the war with Iran" as a cyber-risk-relevant geopolitical factor (economic relevance `NOT_EVALUABLE`) | `TRV-Q1FY2026-EARNINGS_RELEASE` | 2026-04-16T06:58:25-04:00 | R1-S4, RF-11, RF-08 | Final |
| — | S5b-M | — | — | — | — | — | **`UNFILLED`** (§2.3) |
| **R-5** | S5b-I | RF-07 | WMT: "$4.25 billion in new long-term debt... for general corporate purposes" | `WMT-Q1FY2027-EARNINGS_RELEASE` | 2026-05-21T06:59:53-04:00 | RF-07, RF-06 | **Provisional** (§7.2); replacement RF-06, then `UNFILLED` |
| **S-A** | S1, S2 (synthetic) | Example A | Rule R creates a qualification bottleneck; the open-world entry has `company_id = None`; SUP-1 is the second-order beneficiary | Synthetic packet A (§6.2) | 2025-03-03T21:00Z (mapped) | — | Final |
| **S-B** | S3 (synthetic) | Example B | Courier revenue +30%; auction-priced customer; wages; equity-funded fleet | Synthetic packet B (§6.2) | 2026-02-17T21:05Z (mapped) | — | Final |
| **S-C** | S4 (synthetic) | Example C | Margin improvement anticipated in the price; +20% repricing. **Its prices are synthetic and must never be represented as observed.** | Synthetic packet C (§6.2) | 2026-03-11T00:00Z (defined) | — | Final |

**The case set is 8 cases: R-1 to R-5 (R-5 provisional) and S-A to S-C, with slot S5b-M unfilled.**

**Evidence packets** (SHA-256 content hashes as stored in `data/corpus_v1`, re-verified at execution). Each real case's packet is the **whole source document**. The chunk named here is only the anchor of the committed observation.

| Case | Document content hash | Anchor chunk | Anchor chunk content hash |
|---|---|---|---|
| R-1 | `de57af2e193dec1bd81e8ed98e94d514057e544c72b0b386cd42f1e92a6655c8` | `-chunk-1` | `1019b540e174941f0a06891a6579add9e060745342ea6254e1a8a76878180ae5` |
| R-2 | `1e6488c7fc9162bc41e2807d097aca7e78904b2064942a3d76f50bdbbb90f17b` | `-chunk-0` | `af12b04f5147783c53a3752769b70c70e125340e167eb09b6dfdf996d85ec554` |
| R-3 | `8ca2510efe74048911066b6dab10651f02666d4d64b26705eebfcdc5978d0f58` | `-chunk-6` | `1dc1bb1baeea6ca6f9bf01f8f001c39974236431f1145f37e3c25fea714185ab` |
| R-4 | `9a35fd23f419560718aa3dee4d48b4ffc811432408ca492613d5e09cb253d9a2` | (whole document) | — |
| R-5 | `09b49d45db31be73f0088f241ee0cf93ee2c6a7a4cd7aed96bdf05943a9c4d62` | `-chunk-1` | `73a681adfcb35f5889c48064c554c53b158736fe002e6c455378551efe73af5a` |

### 2.5 Unavailable source packets, fixed in advance

| Packet | Status | Rule |
|---|---|---|
| Observed prices for any pool-R item | Unavailable locally; collection not authorized | No replacement. Step 4 for R-1 to R-5 includes `REFUSED_NO_OBSERVED_PRICE`. Slot S4 has no real case. |
| Non-issuer sources (regulator registers, industry, trade or customer-side data) | Unavailable; not authorized | No replacement. Only S-A represents a non-issuer development. |
| Replication 1 frozen extraction outputs (`74445d1e…`, `d6c121ec…`) | Not located in the repository | Not needed: packets are source documents |
| Live Discovery 001 corpus (`e3c7e25a…`) | Excluded (§2.1) | No replacement |
| A selected document or chunk whose hash fails | Unknown until execution | Next ranked item in the same slot (§2.4) |
| #24 XBRL responses for the issuers of R-1 to R-5 | Present locally under `data/s0b3_restatement_incidence/raw/20261011T014328Z/` | Each file's sha256 is re-verified against the fetch manifest. Failure means the step-4 inputs are `UNVERIFIED`; nothing is re-fetched. They are never part of an evidence packet (§3.3). |

### 2.6 Prior familiarity (declared now; every participant adds their own before starting)

- The authors of this protocol wrote the parent review, including Examples A–C and Example C's computed reverse-DCF results.
- They have read the committed descriptions and judgments of all 27 pool-R items, including those selected.
- For Revision 2 they also read the committed WMT and UNH status rows of the baseline inventory (§2.3): the status, anchor and blocking reason only.
- Earlier sessions of this project extracted, adjudicated and analysed every Corpus V1 document.
- While inspecting record fields for Revision 1, the first ~600 characters of `UNH-Q4FY2025-EARNINGS_RELEASE` (the R-3 source: its headline and opening bullet points) were displayed. No other selected document's text was displayed.
- Any model used at execution may hold pretraining knowledge of these issuers and of events after the cutoffs. This cannot be excluded or undone, and it is why the exercise is labelled retrospective.

### 2.7 Known selection biases

- **Surfacing bias:** every pool-R item was surfaced by an earlier extraction (structured or baseline) and judged real. Developments nobody surfaced cannot be selected.
- **Issuer scope:** all real cases are large issuers' own earnings releases. No real case is a development observed outside an issuer's disclosure.
- **Shared shock:** R-1 and R-2 both cite the Middle East conflict. They are different issuers' disclosures of different effects, and not independent corroboration of any claim.
- **Reader judgment:** eligibility in §2.3 was assigned by readers who already knew the later adjudications.
- **No prices:** without observed prices, no real case can test step 4 beyond refusal and input diagnostics. The "already priced in" kind is synthetic only.
- **No mechanism contradiction:** slot S5b-M is unfilled. Contradictions that arise inside cases are still recorded (§8.2), but none was selected for.
- **Provisional input conflict:** R-5's category rests on a committed evaluation 50 days before its cutoff (§2.3, §7.2).
- **Insurer:** R-4 (TRV) is an insurer, for which the reverse-DCF template is expected to be `MODEL_INAPPLICABLE` (a human assertion at execution, not decided here).
- **Synthetic answers are known:** S-A to S-C were authored with their intended readings, and S-C's step-4 numbers are already published.

---

## 3. Arms, roles, input equality and contamination controls

### 3.1 Arms

| Arm | Produces | Medium |
|---|---|---|
| **D — dossier baseline** | The party worksheet (§4) and the transmission worksheet (§5) for the case | Plain documents, no engine artifacts |
| **E — engine artifacts** | The same case represented through existing artifacts only: `discovery_bridge` → `ResearchClaim` → `CausalAnalysis`; `SurvivalAssessment`; `ValidatorRelationship` / `ExternalValidationAssessment`; `AdversarialChallenge`; `AlternativeHypothesis`; `ResearchSynthesis`; `ScenarioSet` and `ScenarioCompletenessAssessment`; `PayoffAssessment` | Scratch, git-ignored in-memory or JSONL repositories, `SHADOW_ONLY`, never merged into any canonical store, never surfaced |
| **T — transcription pass** | After D and E are frozen: an attempt to place every Arm D information unit (§8.1) into existing artifact fields | A transcription log only. It measures representability, not operator recall. |
| **S4 — step-4 work** | Input verification, the R-5 eligibility check, and step-4 refusals and diagnostics (§7) | Scratch only; never visible to D or E before F3 |

### 3.2 Roles and equality

| Role | Duty | Constraint |
|---|---|---|
| Operator D | Writes Arm D | Must not see Arm E before both freeze |
| Operator E | Builds Arm E and owns every `company_id` nomination | Must not see Arm D before both freeze. May use the existing role semantic functions only as already defined (caller-injected). Records every model, version, prompt and output. |
| Transcriber T | Performs Arm T | May be operator E, but only after F3 (§7) |
| Step-4 operator V | Performs step-4 work | Must not be operator D or E. Reports to D and E nothing before F3. |
| Adjudicator J1 | Applies the rubric (§8) to every unit | Neither operator D nor operator E. Cannot be blind to arm (the outputs differ in form); recorded as a limitation. |
| Second adjudicator J2 | Independently re-applies the rubric (§8.6) | Neither D, E nor J1. Does not see J1's classifications before freezing their own. |

**Input equality:** D and E receive exactly the evidence packet (§2.4), the case cutoff, and the task statement in Appendix A. Neither arm is told the case's slot or category. Neither may consult other documents, the committed descriptions, earlier extraction outputs, XBRL inputs, prices or step-4 results. If models are used, both arms use the same pinned model, each invocation fresh, with no shared context (the Replication 1 independence precedent).

**Contamination controls:**
- Separate, freshly invoked model instances per arm; prompts never mention the other arm or the case's category.
- A git-state and scratch-store check before and after each arm.
- Packet hashes verified before either arm starts.
- Every participant's prior-exposure declaration (§2.6 form) recorded before opening a packet.
- Any breach (a participant sees another arm, step-4 results before F3, or evidence outside the packet) is recorded. The affected case is reported as contaminated; it is not silently re-run.

### 3.3 Evidence packets versus step-4 inputs

| Material | Who may access it | When |
|---|---|---|
| Evidence packet (source document) | D, E, T, J1, J2 | From F1 |
| #24 XBRL responses (step-4 inputs) | V only | From F1 for the R-5 eligibility check (§7.2), reporting only the binary outcome to the case roster. Otherwise from F3. |
| Step-4 refusals and diagnostics | V; then T, J1, J2 | Produced after F3; visible to T, J1 and J2 after F4 |

D and E never receive step-4 inputs or results. Step-4 inputs are never cited as evidence in either arm's worksheets or records.

---

## 4. Party worksheet (Arm D, and the reference for transcription)

One row per party **considered**, including unidentified parties, losers, offsets, and parties considered but not nominated. Each field below is one or more **atomic information units** (§8.1).

| Field | Unit id | Content |
|---|---|---|
| `identity` | P-ID | A company id **or** `UNIDENTIFIED` with a description ("other propylene oxide producers"); never a guessed company |
| `nominated` | P-NOM | `YES` / `NO`, with reason. A `NO` row is never deleted. |
| `recorded_at` | P-TIME | The actual wall-clock time the row was written (§6) |
| `role_hypothesis` | P-ROLE | `EXPOSED`, `BENEFICIARY`, `LOSER`, `OFFSET` or `UNKNOWN` |
| `exposure` | P-EXP | How the change reaches this party |
| `potential_benefit_or_loss` | P-MECH | Direction and mechanism; magnitude only if the packet supports it |
| `retained_value` | P-RV1 to P-RV7 | One unit per determinant: bargaining power; bottleneck; pricing and pass-through; competition and entry; substitution; contract terms; required reinvestment. Each is marked `SUPPORTED`, `HYPOTHESIS`, `UNKNOWN` or `CONTRADICTED` by the operator. |
| `counterevidence` | P-CTR | Packet locators, or "none found" (distinct from "not looked for") |
| `falsifier` | P-FAL | A statement that would refute the hypothesis |
| `evidence` | P-EVn | One unit per packet locator, each with its independence family (§4.1) |
| `category` | (tag) | `FACT` (quoted from the packet), `DERIVED` (a calculation, with its formula), `INFERENCE` (model output) or `JUDGMENT` (human), per unit |

Case-level units: **C-CHG** (statement of the economic change), **C-SRC** (its evidence locator), **C-CUT** (the cutoff applied).

### 4.1 Evidence independence

Statements repeated in the same issuer document, or across one issuer's documents, form one evidence family unless an independent origin is shown. Repetition never counts as corroboration. Management statements are recorded as management-originated.

---

## 5. Financial-transmission worksheet

One row per underwriting assumption that the case moves or could move.

| Field | Unit id | Content |
|---|---|---|
| `target` | T-TGT | `REVENUE_GROWTH`, `MARGIN_PATH`, `CAPEX`, `WORKING_CAPITAL`, `FINANCING`, `DILUTION` or `OTHER` (named) |
| `direction` | T-DIR | Up, down or unknown |
| `range` | T-RNG | The range, or `INCOMPLETE` |
| `unit` | T-UNIT | Currency and scale, percent, or per share |
| `period` | T-PER | Fiscal year or quarter, and horizon |
| `accounting_basis` | T-BASIS | Declared (for example "firm-level FCF margin"), or `UNKNOWN` |
| `timing_window` | T-TIME | When the effect is expected |
| `persistence` | T-PERS | `TRANSITIONAL`, `STRUCTURAL` or `UNKNOWN`, with the stated reason |
| `mechanism` | T-MECH | The party-worksheet units it depends on |
| `evidence` | T-EVn | Packet locators, or `NONE` |
| `uncertainty` | T-UNC | Range or qualitative statement |
| `missing_inputs` | T-MISS | Named inputs absent from the packet (for example capex, SBC, contract terms). A missing input yields `INCOMPLETE`, never a typed-in number. |
| `category` | (tag) | As in §4 |

Model inference, human judgment, raw facts and calculations stay in separate units or are explicitly tagged; no unit mixes categories without saying so.

---

## 6. Point-in-time rules and the synthetic-time mapping

### 6.1 Rules

- **Evidence eligibility** is decided under `RESEARCH_AS_OF(case cutoff)`: only packet content public at or before the cutoff. For step-4 inputs, only XBRL facts whose filing acceptance time is at or before the cutoff.
- **Recording time** is the real wall-clock time each worksheet row, transcription entry or engine record is created. It is never backdated, and genuine `ingested_at` and `recorded_at` values are never altered.
- **Every case cutoff must precede the exercise's earliest recording time.** V verifies this at F1 for every case. A case that fails is not run and is reported as such. With the mapping in §6.2, every cutoff in this protocol is at or before 2026-05-21, earlier than any possible recording time (this protocol is dated 2026-10-14, and execution is not yet authorized).
- Given that ordering, `OPERATIONAL_REPLAY_AS_OF(case cutoff)` shows **none** of the exercise's records, which is the correct statement that the system did not possess them then.
- `RESEARCH_AS_OF(case cutoff)` **does** show exercise-created claims and leads, because they inherit their source document's `publicly_available_at` (verified in §6.3). That reflects public availability of the evidence, not the existence of the interpretation, which was recorded later.
- No output of this exercise may be described as having been known, nominated or recorded at the cutoff, and no case may be described as ex ante.
- Units relying on facts absent from the packet are classified `OUTSIDE_PACKET` (§8.2).

### 6.2 Synthetic-time mapping

Revision 1 placed S-A's cutoff in 2027, after the exercise's genuine recording time. Under `OPERATIONAL_REPLAY_AS_OF` that future cutoff would have included newly created records, so Revision 1's blanket claim (Appendix C) was wrong for S-A. The mapping below moves every synthetic evidence cutoff before any possible recording time.

**Rule:** every timestamp written in Examples A and B is shifted by exactly **−728 days (104 weeks)**. A fixed duration preserves every interval and every weekday exactly. The parent review's examples are not edited; this table is the packet definition.

| Packet | Event | Review text (original frame) | Mapped synthetic time |
|---|---|---|---|
| A | Rule R published (evidence cutoff) | 2027-03-01T21:00Z (Mon) | **2025-03-03T21:00Z** (Mon) |
| A | First trading day after publication (repricing reference) | 2027-03-02 | 2025-03-04 |
| A | Rule R effective | 2028-09-01 (Fri) | 2026-09-04 (Fri) |
| A | SUP-2 expected certification | "about 12 months" after publication | Interval preserved; no date in the packet |
| B | FY2026 comparison period | "FY2026" (period dates not stated; defined here as 2026-01-01 to 2026-12-31) | 2024-01-04 to 2025-01-02 |
| B | FY2027 reported period | "FY2027" (defined here as 2027-01-01 to 2027-12-31) | 2025-01-03 to 2026-01-02 |
| B | FY2027 filing accepted (evidence cutoff) | Not stated; defined here as 2028-02-15T21:05Z (Tue) | **2026-02-17T21:05Z** (Tue) |
| C | — | **The review states no dates** for Example C. Its scratch computation used an internal evaluation date, which is not part of the example. | Defined directly, below |

Packet C, defined directly (no mapping needed): fundamentals for the fiscal year 2025-01-01 to 2025-12-31, filing accepted 2026-02-20T21:30Z; program announcement public 2026-03-10T11:30Z; synthetic close 50.00 on 2026-03-09 and 60.00 on 2026-03-10 (+20%); **evidence cutoff 2026-03-11T00:00Z**. The reverse-DCF arithmetic of Example C uses explicit overrides and does not depend on these dates, so none of its published numbers changes.

**Notes:**
- Packet B's defined fiscal years have 364 elapsed days (end minus start), which the duration rule classifies as annual, before and after mapping.
- In mapped time, S-A's effective date (2026-09-04) falls before the recording time. Packet A contains no information after its cutoff, and nothing about events after the cutoff exists to be read.
- Every synthetic timestamp carries the label `SYNTHETIC_TIME` in the packet and in every record that cites it.

### 6.3 Read-only verification of the temporal semantics

No record was created and no validator was bypassed. Inspected on `master` `539274f`:

| Fact | Where |
|---|---|
| `RESEARCH_AS_OF` uses `publicly_available_at`; `OPERATIONAL_REPLAY_AS_OF` uses `recorded_at` | `point_in_time/temporal.py:63-76` (`timestamp_for_mode`) |
| A record is visible at T iff its mode timestamp is ≤ T | `temporal.py:134`, `:199`, `:206` |
| The shared validator checks `ingested_at ≤ recorded_at` and supersession ordering, but deliberately does **not** order `publicly_available_at` against ingestion or recording (to allow backfill). A future-dated synthetic cutoff would therefore not be rejected; the mapping, not a validator, is what prevents the problem. | `temporal.py:267-311` |
| Evidence-chain dependencies are ordered per timestamp dimension | `temporal.py:220` (`require_dependent_not_before_dependency`) |
| Extracted claims and open-world leads inherit the source document's `publicly_available_at` | `research/evidence_extractor.py:360`; `open_world_discovery/state_inception.py:233` |
| Research roles refuse upstream records whose `as_of_time` is later than the call's `as_of` | for example `research/research_synthesizer.py:349`; `research/adversarial_analyst.py:326` |

---

## 7. Freeze points and step-4 rules

### 7.1 Freeze points

| Point | Content | Must precede |
|---|---|---|
| F0 | This protocol, committed | Everything |
| F1 | Packet verification; step-4 input verification; the cutoff-before-recording check (§6.1); the R-5 eligibility check (§7.2); prior-exposure declarations | Either arm starting |
| F2 | Arm D worksheets, hashed | T, J1, J2 |
| F3 | Arm E artifacts exported and hashed | F4, T, J1, J2 |
| F4 | Step-4 refusals and diagnostics, hashed | T, J1, J2 |
| F5 | Arm T transcription log, hashed | J1, J2 |
| F6 | J1 and J2 classifications, each hashed before the other is seen | F7 |
| F7 | Measurement report | — |

Hashing records what existed at each point. It cannot undo information already seen, which is why §2.6 declarations are required.

### 7.2 R-5 eligibility check (preregistered)

At F1, operator V ingests WMT's verified #24 XBRL responses into a scratch repository and resolves the reverse-DCF inputs under `RESEARCH_AS_OF(2026-05-21T06:59:53-04:00)`.
- R-5 is **eligible** for S5b-I iff that resolution reports independent `REVENUE` (or other input) claims in value conflict for the applicable anchor.
- V reports only `ELIGIBLE` or `NOT_ELIGIBLE` (with the engine's reason text) to the roster. No solve value is read or recorded at this point.
- If `NOT_ELIGIBLE`: RF-06 (cutoff 2026-02-19T06:59:55-05:00) is checked the same way. If it is eligible, it replaces R-5 as the S5b-I case; if not, S5b-I is `UNFILLED`. A replaced item is not worked.
- Evaluation dates after an item's cutoff, and conflicts of other issuers, are never used.

### 7.3 Step-4 rules (OD-3)

- An implied-versus-underwritten comparison is **refused** whenever the accounting basis or any comparability requirement is unresolved. Today that is every case: K10, K11 and K12 are open (Q4, Q5, Q2), and real cases have no observed price.
- "Basis unknown" may describe missing information. It is never a completed comparison and never supports a mispricing conclusion.
- No growth-only comparison may substitute for the refused comparison.
- A conditional numerical solve (`ReverseDCFEngine`) may be recorded separately as a **diagnostic**, with every assumption, its identifiability status and its limitations. A real case has no observed price, so any solve would need a supplied price; it is labelled `SYNTHETIC_PRICE_DIAGNOSTIC` and never represented as a market expectation.
- S-C's prices are synthetic. Its step-4 results were published in the review before this protocol; that exposure is recorded, and S-C cannot test blind interpretation.
- This restriction applies to this exercise only. It does not resolve K-5, adopt the Q4 recommendation globally, or amend the approved v2.5 text.

---

## 8. Adjudication rubric

### 8.1 Atomic information units

Units are defined in §4 and §5 before execution: case-level units C-CHG, C-SRC and C-CUT; party units P-ID to P-EVn; transmission units T-TGT to T-MISS. A party row is never classified as a whole. It may preserve its identity while losing its nomination time, mechanism or falsifier, and each loss is counted separately.

- A field the operator marks not applicable is recorded as `N/A` and excluded from denominators; N/A counts are reported separately.
- A field the operator leaves blank, where §4 or §5 requires content, is a unit with evidence status `LABELLED_UNKNOWN` only if the operator wrote "unknown"; otherwise it is recorded as `BLANK` and reported separately.
- Units that appear in Arm E with no Arm D counterpart are added to the case's unit set with the same unit ids.

### 8.2 Axis 1 — evidence status (assessed against the evidence packet)

| Status | Meaning |
|---|---|
| `SUPPORTED_FACT` | Quoted from, or located in, the packet |
| `DERIVED` | Calculated from supported facts, with the formula stated |
| `LABELLED_HYPOTHESIS` | Explicitly marked as a hypothesis or inference, with its basis stated. This is a legitimate state, **not** an unsupported assertion. |
| `LABELLED_UNKNOWN` | Explicitly marked unknown or missing |
| `UNSUPPORTED_ASSERTION` | Stated as fact, or as a conclusion, without packet support |
| `OUTSIDE_PACKET` | Relies on information not in the packet |
| `CONTRADICTED` | The packet contradicts it |

Evidence status is assessed separately for each arm's version of a unit, because the arms may state it differently. Repeated statements from one evidence family (§4.1) support a unit once.

### 8.3 Axis 2 — representation status (Arms E and T only; Arm D is the reference)

| Status | Meaning |
|---|---|
| `STRUCTURED` | Held in a typed field whose meaning matches the unit, with the evidence linkage the field supports |
| `FAITHFUL_FREE_TEXT` | Held in a free-text field under the faithfulness rules below |
| `OMITTED_WITH_HOME` | A typed or faithful free-text home exists, but the unit is absent (an operator effect, not an artifact limit) |
| `NO_FAITHFUL_HOME` | No field can hold the unit faithfully, including when the only available placement would break a faithfulness rule |
| `DISTORTED` | Recorded, but with its meaning or epistemic status changed. For example: a labelled hypothesis stored as an evidence-backed edge; an unknown stored as a value; an unidentified party stored under a guessed `company_id`. |
| `UNCERTAIN_MATCH` | The adjudicator cannot determine whether a record holds the unit; reported separately |

**Faithful use of free text.** A free-text placement counts as `FAITHFUL_FREE_TEXT` only if all of these hold:
1. **Purpose:** the field's documented purpose (table below) covers the unit's type.
2. **Subject:** the record's subject matches the unit's subject. A third party's exposure, benefit or retained value is not faithful inside the issuer's record, except as a step in the issuer's own causal chain (for example "the shutdown may shift volume to other producers" as a consequence of the issuer's change).
3. **Status:** the unit's epistemic status (hypothesis, unknown, supported) is stated in the text.
4. **Granularity:** one placement holds units of that field's kind only. Pasting a dossier block into a field makes every unit beyond the field's purpose `NO_FAITHFUL_HOME`.
5. **Recoverability:** an independent reader could find the unit by the field's meaning, without the dossier.

Preregistered field purposes:

| Field | Purpose that may hold units |
|---|---|
| `CausalEdge` (from, to, relationship, evidence, counterevidence, confidence, falsifier, horizon) | One evidence-backed link in the issuer's causal chain, with its falsifier |
| `CausalAnalysis.unknowns` | Unknowns and unsupported hypotheses about the issuer's causal chain |
| `CausalAnalysis.persistence` | Persistence of the issuer's observed change |
| `CausalAnalysis.financial_consequences` | Financial consequences for the issuer |
| `ValidatorRelationship` economics fields | The economics of that validator relationship only |
| `SurvivalAssessment` dimension rationale | That survival dimension only |
| `AlternativeHypothesis` statement, mechanism, required assumptions, falsifiers | One alternative to the market's view of the issuer |
| `ScenarioBranch.key_assumptions`, `conditions_required` | That branch's assumptions and conditions |
| `ScenarioBranch.capital_needs` | That branch's capital needs |
| `ResearchSynthesis` findings and disagreements | Synthesized findings about the issuer, citing upstream records |

### 8.4 Axis 3 — step-4 disposition (step-4 units only)

One step-4 unit per nominated party and case.

| Disposition | Meaning |
|---|---|
| `REFUSED_NO_OBSERVED_PRICE` | No observed price in scope |
| `REFUSED_BASIS_UNRESOLVED` | K10, K11 or K12 unresolved for the comparison |
| `REFUSED_INPUTS_CONFLICTING` | Conflicting input claims at the cutoff |
| `REFUSED_INPUTS_MISSING` / `REFUSED_INPUTS_UNVERIFIED` | Inputs absent or unverifiable |
| `REFUSED_MODEL_INAPPLICABLE` | Model inapplicability asserted |
| `DIAGNOSTIC_ONLY` | A conditional solve recorded with its assumptions (and `SYNTHETIC_PRICE_DIAGNOSTIC` where applicable) |
| `NOT_APPLICABLE` | No step-4 question for this unit |

A unit may carry several refusal reasons; all are recorded. There is no "compared" disposition in this exercise (OD-3).

### 8.5 Denominators

For each case, the unit set is the union of Arm D units and the Arm E units without a D counterpart, excluding `N/A`.
- **Evidence status:** reported per arm, over that arm's units.
- **Representation status:** reported for Arm E (natural production) and Arm T (transcription capacity) separately, over the full unit set; units absent from Arm D but present in E count only for E.
- **Step-4:** over step-4 units.
- Every count is reported with its denominator, by case and in total, and by unit type (identity, nomination, timing, mechanism, determinants, evidence, falsifier, transmission fields). `BLANK`, `N/A` and `UNCERTAIN_MATCH` counts are always shown.

### 8.6 Disagreement handling

- J2 independently classifies every unit of three cases chosen by `simple_random_hash_v1(seed="SLICE0-DOSSIER-001-J2", sample_size_target=3)` over the final case ids, plus every unit J1 marks uncertain.
- Agreement is reported per axis as a count with its denominator. No agreement threshold is set.
- A unit on which J1 and J2 disagree is reported in a `DISAGREED` bucket showing both classifications. It is never averaged, resolved by majority, or silently assigned to either.
- An operator may record an objection to any classification; objections are listed, not adjudicated by the operator.
- The owner may adjudicate a disagreement explicitly; that decision is recorded as a separate, dated entry.

---

## 9. Descriptive measurements

Reported per case and in total, each as a count with its denominator (§8.5). Nothing is combined into a score.

- Units by evidence status, by representation status, and by their combination (for example `LABELLED_HYPOTHESIS` × `NO_FAITHFUL_HOME`), split by arm and by unit type.
- Parties considered; parties other than the issuer; unidentified parties; parties not nominated; losers and offsets.
- Retained-value determinants by operator status and by evidence status.
- Transmission units with unit, period and basis declared versus `UNKNOWN`; units traced to evidence; units marked `INCOMPLETE`.
- Audit questions answerable from engine records alone: AC-B3 (alternatives considered and nomination time) and AC-W2 (status of an unsupported hop), from the parent review §9.
- Step-4 dispositions by reason.
- Effort and cost: participant minutes per arm; model calls, tokens and cost where measurable (not invented where not).

These measurements are not materiality, ranking, attention or investment-performance rules, and no threshold is set here.

---

## 10. Exit criteria

The measurement report recommends one or more of the following. The owner decides; no numeric threshold is preset.

| Exit | Supported when |
|---|---|
| **E1 — no new schema needed** | `NO_FAITHFUL_HOME` and `DISTORTED` units are absent in Arm T, or confined to information the owner judges inessential, and the §9 audit questions can be answered from engine records plus the dossier |
| **E2 — bounded later RFC** | `NO_FAITHFUL_HOME` or `DISTORTED` units recur in Arm T across cases in identifiable unit types (for example non-nominated parties, unidentified parties, nomination times, mechanism-to-assumption links), and the §9 audit questions cannot be answered from engine records. Any RFC is limited to those unit types (parent review §12.2). |
| **E3 — source-coverage proposal** | `LABELLED_UNKNOWN` units are dominated by evidence that the packets, which are issuer documents only, structurally cannot contain |

A missing artifact alone does not establish that a persisted schema is necessary (OD-1). `OMITTED_WITH_HOME` findings point to operating practice, not schema.

---

## 11. Execution prerequisites (not yet met)

1. The owner's separate authorization to execute, including whether models may be used and a budget.
2. Assignment of operators D, E and V, transcriber T and adjudicators J1 and J2, and whether each is a human or a separately invoked model; pinned model and prompt versions.
3. A scratch storage location, git-ignored and outside every canonical store, for Arm E and step-4 records; confirmation that they stay `SHADOW_ONLY` and are deleted or archived as the owner directs.
4. F1: packet and step-4 input verification, the cutoff-before-recording check, the R-5 eligibility check and every participant's prior-exposure declaration.
5. Any challenge to the §2.3 eligibility judgments or to the §6.2 packet definitions, resolved before F1 as a recorded protocol revision.
6. Confirmation that step-4 work stays within §7.3: refusals plus labelled diagnostics only.

Until these are met, nothing in §3–§9 is performed.

---

## Appendix A — task statement given to both arms

> You are given one source packet and a cutoff date. Using only the packet, identify the economic change it describes, every party that may be exposed to it (including parties you cannot name, parties that may lose, and parties you consider but would not investigate), how each might benefit or lose, whether any benefit would plausibly persist as shareholder value, and which financial assumptions would move. Mark anything the packet does not establish as unknown or missing, and label hypotheses as hypotheses. Do not use outside knowledge, prices or later events.

## Appendix B — selection computation

The selection in §2.4 was computed with a scratch script (not committed) that: verified the Corpus V1 manifest's canonical hash; loaded document and chunk metadata from `data/corpus_v1/`; applied the eligibility lists; ranked each slot with `simple_random_hash_v1(seed="SLICE0-DOSSIER-001-<slot>")`; and selected the first available unused item per slot. For Revision 2, the S5b-I eligibility table (§2.3) was read from the committed baseline inventory's status, anchor and reason fields. RF-07 precedes RF-06 in the frozen S5b order, so the provisional assignment and its replacement order follow directly. Anyone can reproduce the result from §2.3, the seeds and the production primitive.

## Appendix C — revision history

### Revision 2 (2026-10-14): changes and reasons

| # | Change | Reason (owner direction of 2026-10-14) |
|---|---|---|
| 1 | §8 rewritten: atomic information units; three separate axes (evidence status, representation status, step-4 disposition); faithful-free-text rules with preregistered field purposes; denominators; disagreement handling with a second adjudicator. §4 and §5 gain unit ids. §9 and §10 restated in the new classes. | Revision 1 gave each row one primary class, mixing representation, omission and evidentiary validity, and did not distinguish a labelled hypothesis from an unsupported assertion |
| 2 | §2.2 splits contradictory evidence into mechanism contradiction (S5b-M, unfilled) and conflicting input claims (S5b-I, time-qualified); missing inputs become a step-4 disposition. §2.3 adds the date-qualified table; UNH items become ineligible. R-5 keeps RF-07 but is **provisional**, with a preregistered check (§7.2). §3.3 separates evidence packets from step-4 inputs and fixes access times; a step-4 operator V is added. | R-5 had been selected on issuer-wide conflict counts across the whole evaluation grid, which does not establish a contradiction in the selected development or in the inputs eligible at its cutoff |
| 3 | §6 adds the synthetic-time mapping (−728 days for A and B; C defined directly), the cutoff-before-recording check and the read-only verification of temporal semantics; the blanket statement about operational replay is corrected | S-A's 2027 cutoff lay after the exercise's genuine recording time, so `OPERATIONAL_REPLAY_AS_OF` at that cutoff would include the new records |
| 4 | The exercise label now states that conclusions concern information preservation only | Owner direction |

The case selection is otherwise unchanged: the same pool, seeds, rank orders and eight cases.

### Revision 1 passages changed by Revision 2 (quoted verbatim)

§2.2 slot row:

> | S5b | Contradictory evidence | The issuer has `CONFLICTING_EVIDENCE` reverse-DCF rows in the committed stage-2 record (`IMPLEMENTATION_PLAN.md` §10.7: UNH 3, net-debt representation conflict; WMT 19, cross-concept revenue conflict) |

§2.3 eligibility row:

> | S5b | RF-01 to RF-05, R1-S1, R1-S2 (UNH); RF-06, RF-07 (WMT) | All other issuers |

§2.4 result row:

> | **R-5** | S5b | RF-07 | WMT: "$4.25 billion in new long-term debt... for general corporate purposes", with WMT's 19 cross-concept revenue conflicts as step-4 inputs | `WMT-Q1FY2027-EARNINGS_RELEASE`, chunk `-chunk-1`, plus WMT's #24 XBRL responses | 2026-05-21T06:59:53-04:00 | RF-07, RF-02, RF-06, RF-03, RF-01, R1-S2, RF-05, RF-04, R1-S1 |

§2.4 synthetic rows (cutoffs):

> | **S-A** | S1, S2 (synthetic) | Example A | … | Review §8.1 | 2027-03-01T21:00Z (synthetic) | — |
> | **S-B** | S3 (synthetic) | Example B | … | Review §8.2 | Synthetic FY2027 filing | — |
> | **S-C** | S4 (synthetic) | Example C | … | Review §8.3 | Synthetic; **its prices are synthetic and must never be represented as observed** | — |

§6 bullet:

> - Engine records in Arm E receive `as_of` = the case cutoff (research semantics) and their genuine `recorded_at`. Under `OPERATIONAL_REPLAY_AS_OF(case cutoff)` those records correctly do not exist; that is the expected result, not a defect.

§8 rubric (single primary class per row):

> | `PRESERVED_STRUCTURED` | Held in a typed field of an existing artifact, with its evidence linkage |
> | `PRESERVED_FREE_TEXT_ONLY` | Held only in free text (…) |
> | `NO_ARTIFACT_HOME` | Information or a hypothesis no existing artifact field can hold (found in Arm T) |
> | `OMITTED_WITH_HOME` | An existing field could hold it, but Arm E did not record it (an operator effect, not an artifact limit) |
> | `MISSING_INFORMATION` | The packet lacks the evidence, and the row correctly says so |
> | `UNSUPPORTED_INFERENCE` | Asserted without packet evidence |
> | `OUTSIDE_PACKET` | Relies on information not in the packet |
> | `CONTRADICTED_BY_PACKET` | The packet contradicts it |
> | `STEP4_REFUSED` / `STEP4_DIAGNOSTIC_ONLY` | Step-4 rows, with the reason |

## Appendix D — Pilot authorization (owner, 2026-10-14 America/Los_Angeles; 2026-10-15 UTC)

Recorded as given. Revision 2 above, including the full eight-case design and its selection history, is unchanged.

- **Accepted for a bounded pilot:** protocol Revision 2.
- **Authorized:** execution of **R-1 and S-A only**, using existing artifacts in isolated scratch repositories. The other cases, including R-5's eligibility check, remain unexecuted.
- **Configuration:**
  - D and E: separate fresh instances of the same configured Claude model.
  - T: may reuse operator E, after both arms freeze.
  - V: a separate operator for verification and permitted diagnostics.
  - J1 and J2: separate fresh instances, neither D nor E; both independently classify every pilot unit.
- **Budget:** at most 30 semantic-model invocations, using existing Claude Code access only; no new paid APIs, services, packages or data subscriptions. Model identifiers, prompt hashes, calls and usage are recorded where available; unavailable cost figures are not invented. Work stops at the budget limit and incomplete work is reported.
- **Contexts:** fresh, packet-only. D and E never receive the conversation, the review's conclusions, case categories or another operator's output. If the available tools cannot provide that separation, the limitation is reported before models are called.
- **S-A packet:** prepared from the synthetic situation and source descriptions only, excluding the worked beneficiary table, engine walkthrough, conclusions and valuation answers; Revision 2's time mapping applied and every synthetic source and date labelled; no facts added; derivation and hash documented before either arm starts.
- **Storage:** a dedicated git-ignored scratch directory, verified outside every canonical store, with every repository explicitly configured to use scratch storage. Canonical stores and frozen corpora are read-only. Scratch artifacts and their manifest are preserved, not deleted.
- **Order:** verification (step 1); independent D and E freezes, recording every company nomination and typed-validation refusal (step 2); V only after both arms freeze, keeping R-1's refusal for the missing observed price and treating any S-A numerical work as synthetic and diagnostic (step 3); T's transcription without altering frozen outputs (step 4); J1 and J2 frozen before either sees the other (step 5); a descriptive pilot report (step 6).
- **Integrity:** existing schemas and validators unchanged; when an artifact cannot be constructed honestly, the missing fields or the rejection are recorded and nothing is fabricated; genuine recording timestamps kept; hypothesis, unknown and contradiction states preserved; management assertions are not treated as verified, and repeated statements are not corroboration.
- **Not authorized:** production implementation, new methodology, source expansion, execution of the remaining cases, schemas, merges or gate changes. OD-4 to OD-10, Q2–Q6 and the remaining Q7 items stay open; `SHADOW_ONLY`, TTM restrictions and every stage gate remain.

The execution manifest, frozen before any pilot model call, is `docs/SLICE0_PILOT_EXECUTION_MANIFEST.md`.

## Appendix E — Disposition of 2026-10-21: correction accepted, Revision 3 approved, placeholder dry run authorized

Recorded as given, before the dry run started. The pilot's frozen artifacts, its original classifications and every earlier protocol version (Revisions 1 and 2 in git, Revision 2 in this file, Appendices C and D) are preserved.

- **Accepted:** the dated pilot correction, `docs/SLICE0_PILOT_REPORT.md` §10.
- **Approved:** Revision 3 as an exercise instrument, with these clarifications, to be incorporated before the dry run:
  - **Trigger neutrality** means adding no beneficiary, direction or conclusion beyond the source. A verbatim source passage may already name parties or describe a direction; that wording and its attribution are retained. The contradiction between requiring a verbatim quotation and prohibiting any named party or direction is to be fixed.
  - **Selection-bias wording** must distinguish the earlier Corpus V1 adjudications from the later Slice 0 pilot adjudications, and must not imply that case selection used pilot results that did not yet exist.
  - **P2's rubric purpose is approved for this exercise:** a source-grounded FACT, or an explicitly labelled INFERENCE, about a named or described subject, with `company_id=None`. This is not approval of a general value-capture schema or a production workflow.
  - **P2 eligibility** must not depend on whether the same lead also produced a nomination; one development can concern both nominated and unnamed or non-nominated parties. Nomination is preserved separately, and nomination judgments are not encoded as source claims.
  - **T operator:** a fresh instance, if a future semantic run is authorized. No T operator is invoked now.
  - **T replay is an honest validation check.** It may use only explicitly supplied content and mechanical reference substitutions. It must not invent required values, evidence, assumptions or supporting records to make a placement pass. It keeps separate: proposed placement; sufficient information to construct the record; production validation and successful storage; semantic faithfulness; and retrieval through existing interfaces. Absent required information is recorded as `NOT_REPLAYABLE` with the missing requirement. Passing validation does not establish semantic faithfulness or an adequate operational home. Frozen E records are not rewritten.
  - **Resource controls are corrected:** historical per-role maxima are planning reserves, not guaranteed bounds; API-call and token limits checked only between invocations are soft thresholds unless a verified runtime mechanism can interrupt work. Revision 3 states which limits are hard and which may overshoot, when another invocation is prohibited, how missing usage is conservatively counted, and what happens at the warning threshold, without an open-ended instruction to finish a step. No model is launched to test cancellation; that capability stays unverified if it cannot be checked without semantic execution. No future semantic run is authorized until its budget and any possible overshoot are explicitly accepted.
- **Authorized: one bounded, deterministic placeholder dry run.**
  - A new, isolated scratch directory and clearly synthetic fixtures. Deterministic extraction fixtures replace model calls.
  - Not authorized: any real case, the remaining-case eligibility checks, source fetches, model participants and canonical-store writes.
  - Scope:
    - nullable-company FACT and INFERENCE creation through the existing extractor, with source provenance and retrieval by id;
    - an existing company-scoped consumer citing a relevant nullable-company claim, reporting the behaviour actually observed without generalizing it to every consumer;
    - preservation of unknown subject identity without inventing a company;
    - complete, refused and incomplete T placements;
    - every proposed missing-value state, shared references and lossless group expansion;
    - malformed evidence fields, duplicate and missing ids, inconsistent applicability, cross-case metadata, multipart merging and the corrected disagreement contract;
    - aggregation and reporting, including disagreements and unfinished units.
  - Each check records what it proves and what remains untested. A storable synthetic record does not demonstrate useful economic reasoning.
  - Harness changes stay in the new scratch area. Production code and tests are not modified to accommodate the instrument. Only this authorization, the revised protocol and a concise dry-run report with reproducibility references are committed.
- **After the dry run:** report whether the instrument is mechanically ready, and identify the smallest unresolved question that would justify further work. No case is scheduled and no RFC is commissioned automatically.
- **Unchanged:** this is not authorization of another semantic exercise. The eight unused pilot invocations remain unused. Every production, methodology, `SHADOW_ONLY`, TTM and stage-gate restriction remains. Draft PR #37 stays unmerged.

## Appendix F — Authorization of 2026-10-21: complete the placeholder dry run; `REPORTED_NONE_FOUND`

Recorded as given, before the work started. Semantic execution stays paused. No model participant, real case or unused pilot invocation is authorized.

- **`NONE_FOUND` is resolved for this exercise only**, by a new Axis-1 status, `REPORTED_NONE_FOUND`: the operator reports finding no matching evidence within a declared search scope.
  - The question searched, the packet or source scope, and the operator's own description of the search are recorded. No search log is invented and no completeness is claimed.
  - It is neither a supported fact that evidence does not exist, nor affirmative evidence against an economic hypothesis. It does not establish independent corroboration.
  - It stays in the applicable-unit denominator. A missing search scope remains an explicit deficiency and is never treated as a completed search.
  - Adjudicator disagreements and cited counterexamples are preserved. The pilot's frozen labels are not rewritten.
  - This changes the exercise rubric only, not production categories or investment methodology.
- **Defects to reproduce with focused regressions, then repair, in the scratch instrument only:**
  1. `check_dossier` reports nothing when `case_id`, `cutoff_applied` and `exercise_label` are deleted. The declared output structure and required metadata are to be validated before enumeration or replay, distinguishing missing required fields from permitted unknown values.
  2. An empty quotation passes. Quotations are to be non-empty and correctly typed.
  3. With two documents in a packet, a locator can name one document and cite the other's chunk. Document–chunk ownership is to be verified against the packet's records, not inferred from identifier prefixes.
  4. Causal replay defaults to the first cause when `cause_id` is omitted. Edge additions are to require an explicit target that resolves to exactly one existing cause; a missing or ambiguous target is `NOT_REPLAYABLE`, with the requirement stated. Analysis-level unknowns need no cause target.

  Replay must also verify that the intended content survives in the intended location after production processing; an increase in edge count is not enough.
- **Pipeline pieces to complete with synthetic fixtures:**
  - D, E, fresh-T and adjudicator prompts, checked for trigger substring matching, attribution, case isolation and permitted inputs, including a verbatim trigger that already names a party and a direction;
  - V's step-4 path, for synthetic missing-price, unresolved-basis and input-status cases, preserving every applicable refusal reason. No placeholder price is supplied as an observed price, and no valuation comparison is run.
  - report tables rendered from the synthetic adjudications and replay results, reconciled against the underlying outputs: totals, both applicability denominators, disagreements, unfinished units, and proposed versus stored placements.
- **Fixtures** include clean and defective cases for `REPORTED_NONE_FOUND` and its scope requirements. Nomination judgments stay separate from source claims. Valid storage, semantic faithfulness and practical retrieval stay distinct.
- **Limits:**
  - Repairs are limited to the scratch harness and documentation. No production code, schema, validator or canonical store is changed to make a check pass.
  - Earlier scripts and results are preserved.
  - "No false alarms" is reported only for the clean fixtures actually exercised.
- **Deliverables:** a concise updated dry-run report with reproducibility references, remaining limitations and a precise readiness verdict; the design review's §15 status line corrected. No semantic run is scheduled and no RFC is commissioned. Draft PR #37 stays unmerged. The eight unused invocations, `SHADOW_ONLY`, TTM restrictions and every stage gate are preserved.

## Appendix G — Authorization of 2026-10-22: one P2 transcription diagnostic

Recorded as given, before the diagnostic manifest was frozen and before any invocation.

- **Accepted:** the round-2 readiness verdict, within its stated scope.
- **Authorized:** one small semantic transcription diagnostic. It is not another full Slice 0 run.
- **Question:** can P2 preserve concrete information from the existing pilot without inventing identity, changing epistemic status or hiding retrieval limitations?
- **Scope:**
  - R-1's frozen dossier rows P4 (American Industrial Partners, named, not nominated) and P9 (unidentified WWS customers);
  - every constituent unit, their evidence references, and relevant context from the original verified packet.

  This is purposive, covering two contrasting subject types. It is not a representative sample or a discovery exercise.
- **Exercise data and metadata.** Nomination decisions and reasons are preserved as exercise data, and dossier recording times as metadata. Neither becomes a source claim.
- **Not authorized:** rerunning D or E, any other case, source collection and step 4.
- **Participant.** Exactly one fresh transcriber, on the same configured model, with the actual model and configuration recorded.
  - **Supplied:** the verified source packet, the two frozen rows, P2's approved purpose and the necessary output contract.
  - **Not supplied:** adjudicator labels, no-home counts, review conclusions or a desired result.
  - **Declared:** ambient context and prior-exposure limitations.
- **Output asked for:** compact P2 claims, supporting references, a unit-to-claim mapping, and a specific obstacle for each unit that cannot honestly be represented.
  - No company identifier, evidence, precision or supporting fact is invented.
  - Hypotheses, unknowns and management assertions stay distinguished.
  - A statement's presence in the dossier does not establish its truth.
- **Resources:**
  - at most one new semantic invocation, with no repair, continuation, restart or resume;
  - existing Claude Code access only;
  - soft thresholds of 40 API calls, 350,000 generated output tokens and 45 instance-minutes;
  - a start within 24 hours of the manifest freeze.

  The owner accepts that the single in-flight invocation may exceed the soft thresholds, because interruption is unverified; they are not upper bounds. Automatic continuations and missing usage are accounted under Revision 3. Incomplete work is reported, never followed by another invocation. This authorization is separate from the pilot's eight unused invocations, which remain unused.
- **Afterwards, all deterministic:**
  1. freeze the original output before any validation;
  2. apply the approved structure, provenance and replay checks in a new scratch directory, using only supplied content and mechanical reference substitutions, and preserve any failure without repairing semantic content;
  3. verify stored placements by reading them back;
  4. report retrieval precisely: what identifier or existing citation a reader must already have, and which current interfaces return the claim. No index, new query, dossier-assisted lookup or fabricated citing record is added.

  Every original pilot and dry-run artifact is preserved.
- **Deliverable:** a compact table linking each original unit to its proposed representation or obstacle, its validation and storage outcome, the stored content and evidence references, its retrieval route and prerequisites, and any apparent change in meaning or epistemic status requiring review.
- **Not in scope:**
  - independent adjudication;
  - any award of semantic faithfulness, or any claim that P2 is an adequate operational home;
  - preservation rates estimated from the transcriber's own judgment.

  No fresh dossier, full engine arm, adjudicator panel or valuation work is required. No schema, production workflow, retrieval feature or RFC is authorized.
- **Unchanged:** every methodology decision, `SHADOW_ONLY`, TTM restrictions and stage gates. Draft PR #37 stays unmerged.

The diagnostic manifest, frozen before the invocation, is `docs/SLICE0_P2_DIAGNOSTIC_MANIFEST.md`.
