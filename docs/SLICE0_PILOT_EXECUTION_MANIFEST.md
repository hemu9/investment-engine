# Slice 0 Pilot — Execution Manifest (frozen before execution)

**Status:** frozen at commit time, before any pilot model call. It records exactly what the pilot will run, with what inputs, under which controls. Execution follows the owner's pilot authorization of 2026-10-14 (America/Los_Angeles; 2026-10-15 UTC), recorded in `docs/SLICE0_CHANGE_TO_CONSEQUENCE_DOSSIER_PROTOCOL.md` Appendix D.

**Scope:** cases **R-1 and S-A only**, under protocol Revision 2. The other six cases, including R-5's eligibility check, are not executed. No production implementation, methodology, source expansion, schema, merge or gate change is authorized. Outputs are `SHADOW_ONLY`.

**Exercise label:** `RETROSPECTIVE_DEVELOPMENT`. Conclusions concern information preservation only. Two retrospective cases cannot validate broad economic discovery, investment performance or real-market mispricing.

---

## 1. Baseline

| Item | Value |
|---|---|
| Branch | `docs/design-review-economic-change-chain` |
| Branch head before this manifest | `32afafc` (protocol Revision 2) |
| `master` | `539274f` |
| Code, schemas, tests | Unchanged. The pilot uses existing production classes and validators only. |

## 2. Scratch storage and isolation

| Check | Result |
|---|---|
| Location | `data/slice0_pilot/` |
| Ignored by git | Yes: `.gitignore:11` (`data/`). `git status` stays clean. |
| Outside every canonical store | Yes: a new sibling of the frozen stores under `data/`; it is not inside `data/corpus_v1`, any Corpus V2 directory, or any diagnostics store. No production code, test or diagnostic enumerates `data/`. |
| Repository configuration | Packet stores: `JsonlSourceDocumentRepository` / `JsonlSourceChunkRepository` at `data/slice0_pilot/packets/<case>/`, written only by the production importer. Each engine run copies them into its own run directory and uses only the copies. Every other repository is in-memory and is exported to `data/slice0_pilot/engine/<case>/<attempt>/`. |
| Read-only inputs | `data/corpus_v1/` (R-1 source text, re-imported into scratch); the #24 XBRL responses and committed diagnostics (read by operator V only, after both arms freeze) |
| Retention | Every scratch artifact and this manifest's scratch copy are preserved; nothing is deleted. Engine runs and prompts are never overwritten. |

## 3. Packets

### 3.1 R-1

- **Source:** frozen Corpus V1 document `HON-Q1FY2026-EARNINGS_RELEASE` (manifest canonical hash `0cc0253ac1c53c5eda906f020e75e2d262fa5de550ef2a48effb5ead1ddeac4e`), re-imported into scratch with the production `import_corpus`.
- **Verification:** the scratch document's content hash equals the frozen record (`de57af2e193dec1bd81e8ed98e94d514057e544c72b0b386cd42f1e92a6655c8`), and all 28 re-chunked chunk ids and hashes equal the frozen chunks.
- **Cutoff:** `2026-04-23T06:03:02-04:00` (the document's `publicly_available_at`).
- **Packet:** the whole document, rendered with document metadata and chunk ids.

### 3.2 S-A: derivation

| Element | Treatment |
|---|---|
| Source | Only the "Situation (synthetic)" text of the review's §8.1 at commit `d87ae34` |
| Excluded | The open-world entry record, the beneficiary table, the engine walkthrough, the outcome paragraph and every conclusion or valuation answer |
| Time | Revision 2 §6.2 mapping: −728 days. Publication 2027-03-01T21:00Z → **2025-03-03T21:00Z**; effective 2028-09-01 → **2026-09-04**. Every date is labelled `SYNTHETIC_TIME`. |
| Documents | Two synthetic documents, split by stated source: `SYNTH-REG-R-FINAL-RULE` (the rule as published by regulator REG) and `SYNTH-SA-UNATTRIBUTED-FACTS` (the remaining situation sentences, whose source and publication time the example does not state). Source types `SYNTHETIC_REGULATORY_RULE` and `SYNTHETIC_UNATTRIBUTED_STATEMENTS`. |
| Wording | The situation sentences verbatim, apart from the mapped dates, one bracketed clarification ("At publication [of rule R]"), and the labels. No fact was added. |
| Availability | Both documents public at the cutoff. The second document states that the example gives no publication time, and that the packet treats the facts as public at the cutoff. |
| Cutoff | `2025-03-03T21:00:00+00:00` |

### 3.3 Hashes

Generated from the files; see §9.

## 4. Roles and model configuration

| Role | Implementation |
|---|---|
| D (dossier) | A fresh Claude Code subagent: type `general-purpose`, model alias `opus`, one instance per case. Not a fork, so it has no conversation context. |
| E (engine artifacts) | The same configuration, one fresh instance per case, separate from D |
| H (harness) | The orchestrating session runs `run_engine_arm.py`, which passes E's frozen output unchanged through production roles and validators (§5). Deterministic; no content changes. |
| T (transcription) | Continuation of the same E instance (`SendMessage`), only after D and E are both frozen |
| V (verification and step 4) | The orchestrating session runs `v_step4.py` and the step-1 checks. Deterministic; no model call. |
| J1, J2 (adjudicators) | Two more fresh instances with the same configuration, neither D nor E, one per adjudicator per case. Both classify every pilot unit, and neither sees the other's output before both are frozen. |

**Model identifiers and usage** are read from each instance's stored transcript (Claude Code records the model identifier, token usage and every tool call per message) and reported as found. Cost figures are not invented.

**Known ambient context.** Stored transcripts of earlier subagents in this project show what a `general-purpose` subagent receives besides its prompt:
- the repository's `CLAUDE.md`;
- a git-status snapshot (branch name and recent commit subjects).

Neither contains case content, case categories or review conclusions. The one auto-memory index line that stated a review conclusion was rewritten to a neutral pointer before this freeze. All arms receive the same ambient context. Each instance's actual context is verified afterwards from its transcript and reported.

## 5. Harness rules (Arm E)

- E's output passes through the unmodified production roles:
  - `extract_state_inception_leads`;
  - `bridge_open_world_lead_to_evidence` with `EvidenceExtractor`;
  - `CausalAnalyst`, `ExternalValidationAnalyst`, `SurvivalRealityAssessor`, `AdversarialAnalyst`, `AlternativeHypothesisAnalyst`, `ResearchSynthesizer`;
  - the `ScenarioSet`, `ScenarioCompletenessAssessment` and `PayoffAssessment` constructors and repositories.
- The harness makes exactly two transformations: it strips E's local `key` fields, and it replaces E's local keys with the ids the roles assign deterministically.
- An unresolvable key is passed through unchanged, so the production validator decides.
- Every refusal, rejected item, producer drop and unresolved reference is logged.
- `as_of` is the case cutoff. Every `recorded_at`, `detected_at` and `extracted_at` is the genuine wall-clock time.
- **Self-test:** the harness was run once on clearly labelled placeholder content (`harness-selftest-1`). It stored all 13 artifact types and logged the expected refusals: a dropped lead, a rejected empty claim and a rejected unsupported edge. No model was involved.

**Repair policy:** at most one repair round per E case, and only if typed validation refuses items. The repair message contains only the harness's refusal log. The original output, the repaired output and both harness runs are preserved and reported. A repair round counts against the budget.

## 6. Budget and stop rules

| Item | Value |
|---|---|
| Maximum semantic-model invocations | 30. One invocation = one fresh-instance spawn or one continuation message. |
| Planned | 10: D ×2, E ×2, T ×2, J1 ×2, J2 ×2. Plus at most 2 E repairs. |
| Stop rule | At 30 invocations, stop and report incomplete work |
| Services | Existing Claude Code access only. No new paid API, service, package or data subscription. |

## 7. Freeze points and order

| Point | Content |
|---|---|
| F0 | Protocol Revision 2 and this manifest, committed and pushed before any model call |
| F1 | Step-1 verification: packet hashes, cutoffs, model configuration, scratch isolation, prior-exposure declarations. Every case cutoff must precede the earliest pilot recording time. |
| F2 / F3 | D and E outputs hashed on arrival. E is frozen after its harness run (and any repair round). |
| F4 | V's step-4 record, produced only after F2 and F3 |
| F5 | T's transcription log |
| F6 | J1 and J2 classifications, each hashed on arrival; both run independently in parallel |
| F7 | Descriptive pilot report (committed); raw outputs stay in scratch |

**Step 4 (OD-3).**
- For R-1: refusal for the missing observed price. No price is supplied or invented, and no reverse DCF is run. V reads only the committed input-resolution status for the issuer at the latest committed evaluation date on or before the cutoff.
- For S-A: refusal (no price, no inputs). Any numerical work would be explicitly synthetic and diagnostic; none is possible from the packet.
- No implied-versus-underwritten comparison is made, and no growth-only workaround is used.

## 8. Pilot deviations from protocol Revision 2 (pre-registered)

| # | Deviation | Reason |
|---|---|---|
| 1 | J2 classifies every unit, not the §8.6 three-case sample | Owner's pilot configuration |
| 2 | The field-purpose table is completed for artifact fields Revision 2 did not list: claims, leads, adversarial challenges, artifact-level unknowns and narratives, completeness and payoff records, numeric branch fields, timestamps, and transient output (never counted as preserved) | Without it, most Arm E fields could not be classified. Recorded as an instrument gap. |
| 3 | V is the orchestrating session running deterministic scripts, not a model instance | Verification and refusal need no semantic judgment |
| 4 | V does not re-run reverse-DCF input resolution for R-1; it reads the committed input status | A fresh run would store an `ExpectationsGap` carrying placeholder assumptions |
| 5 | Case-level change evidence is enumerated per locator (`C-SRC-k`) | Consistent with the per-locator evidence units |
| 6 | Step-4 units are listed per arm (`S4-D-…`, `S4-E-…`); the adjudicators note any duplicate party | Party identity across arms cannot be matched mechanically |

## 9. File hashes (SHA-256)

Generated from the files at freeze time. The full list is also stored at `data/slice0_pilot/manifest/preexecution_file_hashes.json`.
| File | SHA-256 |
|---|---|
| `data/slice0_pilot/harness/aggregate.py` | `ce74f9b5dca76360f4eabe0834adc4eba69bb8c51e2ab6dd6249e098fc05289f` |
| `data/slice0_pilot/harness/build_prompts.py` | `f0e6d198f6f89946ff465f429594a62b5e7983065843c59f79508e2144474329` |
| `data/slice0_pilot/harness/enumerate_units.py` | `a9e195f903f6608b56b89515fcd72c8d15240ea94f1fd3e6b0737082272d132b` |
| `data/slice0_pilot/harness/run_engine_arm.py` | `e91ebe50f3525d9ae91ebc0395d23179009954c3bde5ce8168946f6a0d5bd441` |
| `data/slice0_pilot/harness/selftest_D_output.json` | `cf370adcd4d8b2cc52c05384d4ca2ffcfbc5b2bed06c5f2cab5b878c428f9547` |
| `data/slice0_pilot/harness/selftest_E_output.json` | `4499e59744027e0c6b43562d999833bbb6f5f5138b40d733c5f6e849a700cf53` |
| `data/slice0_pilot/harness/setup_packets.py` | `cfbf16fcc9acd08244660aec8614da7912177ec4cbdce6648ccd8340ea98794d` |
| `data/slice0_pilot/harness/v_step4.py` | `555365c7eddd6aa3ecd9f55fa67e50a0f9276714c4cf046f4c6b33a2e6b5988e` |
| `data/slice0_pilot/manifest/packets.json` | `114c5e1fb7f28c11782eecf09676078e9ce0b4420b0df7e13424555c90e45404` |
| `data/slice0_pilot/packets/R-1/chunks.jsonl` | `39a0f5d83f66122b68a8e4cfce0f9f3932aeefeb40e99d6831ac708bdf5517a7` |
| `data/slice0_pilot/packets/R-1/documents.jsonl` | `0266aff2cac3fa4b9bcfc5067a4278e3fa5a9e3328c212619fc9d91cfd4d7a3f` |
| `data/slice0_pilot/packets/R-1/import_manifest.json` | `912790ae694d2e3583223dd5c0e9e945b4197ba9c7c98343554a99bc09b5c9e7` |
| `data/slice0_pilot/packets/R-1/packet_rendering.txt` | `827e1c4d46dc4ad8186a9403403926664a5edde2a3001e1bee870833c66c6b34` |
| `data/slice0_pilot/packets/S-A/chunks.jsonl` | `1b691a7399d39ffd1bcf97877d8ed97e780819d2cef69b530bce287b24b1a20c` |
| `data/slice0_pilot/packets/S-A/documents.jsonl` | `383c36f7367d09699b44af3ae9fe8bd1bb636928e8ac64afd70f894731fd86a0` |
| `data/slice0_pilot/packets/S-A/import_manifest.json` | `b6158a261a189bfedcb1dbf11b9c0509d9c26a5a3e0ee9d6dc0ba8814941e4de` |
| `data/slice0_pilot/packets/S-A/packet_rendering.txt` | `ebaaad613aa51e1b1fb1e4fccaca7db808e5d43db3fd23657cd13e6ecf551e68` |
| `data/slice0_pilot/packets/S-A/texts/SYNTH-REG-R-FINAL-RULE.txt` | `37b13b2b5c4f80c27dd0a60f7d816b40fd4670a9694cb198cbdfa6053aca0d9e` |
| `data/slice0_pilot/packets/S-A/texts/SYNTH-SA-UNATTRIBUTED-FACTS.txt` | `608b71e3f65bbf27cd5a9dafc8f655f71e4d46c92c7d8a187a104a7391f2b799` |
| `data/slice0_pilot/prompts/R-1/D.txt` | `ffb64df01d3c2b2c718acaeda147bd2298f421bfd3cf794f548380257129703a` |
| `data/slice0_pilot/prompts/R-1/E.txt` | `e340346e3a5c5def0660107a946636e4f3023a11d02522f3b182c355c4d0693e` |
| `data/slice0_pilot/prompts/S-A/D.txt` | `06a3e85f6176129ef373dc480d9e37e6f3b8db0eb7364d6d98a6ecc3034fb46f` |
| `data/slice0_pilot/prompts/S-A/E.txt` | `a20810b5b1cb1df96b62d640dd95a507f9a108513b01f1bfa745e274489400c1` |
| `data/slice0_pilot/prompts/prompt_hashes.jsonl` | `310ce3cef79074a4ec09141a657a68a2b281afb808fed82ef67c055496e1ad5c` |
| `data/slice0_pilot/prompts/templates/D_output.txt` | `b47d3878be6b2fb3003cdaa2df9be5d47a82d2120270e0f02c5563923c9df596` |
| `data/slice0_pilot/prompts/templates/E_output.txt` | `60e4aeddd3b274b43585f7b4f551649c5fb92ea8a79b684a2940c15c3f95ede2` |
| `data/slice0_pilot/prompts/templates/J_prompt.txt` | `2090893999443bf50a2ba85fd3b36e5c5e0edadddb7e5eb27c092cbae7d02320` |
| `data/slice0_pilot/prompts/templates/T_message.txt` | `af40b2c20fa2dc2bad7aab8a9c3d34ca02569d494fa234304c8742d4b98c298c` |
| `data/slice0_pilot/prompts/templates/common_header.txt` | `f32ac9956205f5c6bf557643cfe1d760607514689cb47a09109d638c1ee9418d` |
| `data/slice0_pilot/prompts/templates/field_purposes.txt` | `8eac61a4ea2d0c8c7ec0d2195c5763aa198303d244a329ba549b82c28ff6f79a` |
