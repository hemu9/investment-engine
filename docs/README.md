# Documentation index

Every document in `docs/`, grouped by kind. A test (`tests/docs/test_docs_index.py`) fails if a document is missing from this index or a link here is broken.

## Start here

1. [`../README.md`](../README.md): what the project is, what works today, and an offline example.
2. [`GUIDE.md`](GUIDE.md): a beginner's guide in plain language, with a walk-through of the example. No finance background needed.
3. [`GLOSSARY.md`](GLOSSARY.md): every finance and project term, explained in plain English.
4. [`ENGINE_SPEC.md`](ENGINE_SPEC.md): the specification and source of truth. Read §0–3 for the mission and principles, §4–7 for the workflows, and §82 for the current architecture.
5. [`IMPLEMENTATION_PLAN.md` §10](IMPLEMENTATION_PLAN.md#10-current-state-and-forward-build-sequence-updated-for-methodology_v24): the authoritative record of what is shipped, partial, gated or unauthorized.
6. [`data_model.md`](data_model.md): record categories, the time dimensions, and the two point-in-time query semantics (§2.1).
7. [`target_architecture.md`](target_architecture.md): components, boundaries, and the split between deterministic code, model calls and human judgment.
8. [`security.md`](security.md) and [`open_source_policy.md`](open_source_policy.md): hostile input and privilege separation, and how external code is admitted.

## How to read the records

- **Decisions live in the records themselves.** The Method Change RFCs and the design documents serve as this project's architecture decision records; there is no separate ADR series. An RFC's status and the owner's decision are recorded at its top.
- **Checkpoints and reports are dated snapshots.** They are not rewritten when things change later. The current state is in `IMPLEMENTATION_PLAN.md` §10.
- **Phase 0 documents.** The foundation documents carry a dated status note under their title, because their "Phase" lines record when they were written, not the current state.

## All documents

### Plain-language introduction (2)

For readers new to the project or to finance. They explain terms and structure; they change no rule.

| Document | About |
|---|---|
| [`GUIDE.md`](GUIDE.md) | Beginner's guide: the problem, a walk-through of the example, and how the pieces fit together |
| [`GLOSSARY.md`](GLOSSARY.md) | Glossary of finance and project terms, in plain English |

### Specification, plan and foundations (9)

The specification is the source of truth; the plan records status. The five foundation documents date from Phase 0 and are maintained.

| Document | About |
|---|---|
| [`ENGINE_SPEC.md`](ENGINE_SPEC.md) | Automated Investment Research & Decision Engine |
| [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md) | Investment Engine — Implementation Plan and Design Checkpoint |
| [`data_model.md`](data_model.md) | Data Model |
| [`target_architecture.md`](target_architecture.md) | Target Architecture |
| [`security.md`](security.md) | Security |
| [`open_source_policy.md`](open_source_policy.md) | Open-Source & External Component Policy |
| [`current_system_audit.md`](current_system_audit.md) | Current System Audit |
| [`migration_plan.md`](migration_plan.md) | Migration Plan |
| [`PLAN_REVIEW_PROMPT.md`](PLAN_REVIEW_PROMPT.md) | The Phase 0 instruction for a targeted revision of the implementation plan (historical) |

### Method Change RFCs and architecture revisions (17)

Proposed changes to methodology or architectural invariants, with the owner's decision recorded at the top of each. Together with the design records below, these are this project's architecture decision records.

| Document | About |
|---|---|
| [`METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md`](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md) | Accounting Contract for Implied-vs-Underwritten Comparisons (K10, K11; K12 dependency) |
| [`METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_52_53_WEEK.md`](METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_52_53_WEEK.md) | Annual-Period Recognition in 52/53-Week Fiscal Calendars |
| [`METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md`](METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md) | Attention / Research Queue Surfacing Policy |
| [`METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md`](METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md) | Valuation Time for Implied-vs-Underwritten Comparisons |
| [`METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md`](METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md) | Compressed-Core Architecture Adoption (Domain Classification, Invariant Reconciliation, Influence Vocabulary) |
| [`METHOD_CHANGE_RFC_EXPECTED_EVENT_RESOLUTION_LEDGER.md`](METHOD_CHANGE_RFC_EXPECTED_EVENT_RESOLUTION_LEDGER.md) | ExpectedEvent Resolution Ledger |
| [`METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md`](METHOD_CHANGE_RFC_EXTERNAL_VALIDATION_EVIDENCE_TAXONOMY.md) | External Validation Evidence Taxonomy (§35.2 gap) — Revision 3 |
| [`METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md`](METHOD_CHANGE_RFC_NET_DEBT_COMBINED_TOTAL_SCOPE.md) | Net Debt: Combined-Total Representation (R1), Consumer Validation and Guard |
| [`METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md`](METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md) | Net Debt N2: Preserving Every Distinct Debt and Cash Component Value (C09) |
| [`METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md`](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md) | Q2 Share Denominator for Implied-vs-Underwritten Comparisons |
| [`METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md`](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md) | QD-5 Scale Extraction: Presentation-Consistency Rules for the Comparison Share Count |
| [`METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md`](METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md) | Quality-First Capital Allocation |
| [`METHOD_CHANGE_RFC_THESIS_WATCH_TRIGGER_MATERIALITY.md`](METHOD_CHANGE_RFC_THESIS_WATCH_TRIGGER_MATERIALITY.md) | Thesis Watch Trigger/Materiality Gate (V1) |
| [`METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md`](METHOD_CHANGE_RFC_V2.2_ADVERSARIAL_DESIGN.md) | V2.2 Adversarial Design Review |
| [`METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md`](METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY.md) | Validated Asymmetry |
| [`METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md`](METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md) | Validated-Asymmetry Classification Decision Procedure (Revision 7, approved — classifier implemented) |
| [`rfcs/ARCHITECTURE_REVISION_RFC_V2_4_COMPRESSED_CORE.md`](rfcs/ARCHITECTURE_REVISION_RFC_V2_4_COMPRESSED_CORE.md) | ARCHITECTURE REVISION RFC V2.4 — COMPRESSED CORE |

### Designs (14)

Design for a component before it is built.

| Document | About |
|---|---|
| [`DECISION_PORTFOLIO_LINKAGE_V1_DESIGN.md`](DECISION_PORTFOLIO_LINKAGE_V1_DESIGN.md) | Decision ↔ Portfolio-State Linkage V1 — Design |
| [`DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md`](DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md) | Discovery → Research Bridge V1 — Design |
| [`METHODOLOGY_VERSIONS_DESIGN.md`](METHODOLOGY_VERSIONS_DESIGN.md) | methodology_versions Persistence — Design Checkpoint (finalized) |
| [`NEXT_COMPONENT_AFTER_THESIS_DESIGN.md`](NEXT_COMPONENT_AFTER_THESIS_DESIGN.md) | Design — Determining and Specifying the Next Component After Thesis Object |
| [`OPEN_WORLD_DISCOVERY_EVALUATION_DESIGN.md`](OPEN_WORLD_DISCOVERY_EVALUATION_DESIGN.md) | Open-World Discovery — Prospective Evaluation Design (Design + Harness) |
| [`OPEN_WORLD_DISCOVERY_REAL_CORPUS_DESIGN.md`](OPEN_WORLD_DISCOVERY_REAL_CORPUS_DESIGN.md) | Open-World Discovery — Real Source Corpus Bootstrap (Design) |
| [`OPEN_WORLD_DISCOVERY_V1_DESIGN.md`](OPEN_WORLD_DISCOVERY_V1_DESIGN.md) | Open-World Discovery V1 — Design (Design Only) |
| [`OUTCOME_POSTMORTEM_V1_DESIGN.md`](OUTCOME_POSTMORTEM_V1_DESIGN.md) | Outcome / Postmortem V1 — Design |
| [`PHASE_7_RESEARCH_TIMING_AND_REJECTED_IDEA_AUDIT_DESIGN.md`](PHASE_7_RESEARCH_TIMING_AND_REJECTED_IDEA_AUDIT_DESIGN.md) | Phase 7 Design Note — Research Timing, Value-of-Delay, and Frozen Rejected-Idea Audit Sampling |
| [`PHASE_8_UNDERWRITING_FORECASTS_DESIGN.md`](PHASE_8_UNDERWRITING_FORECASTS_DESIGN.md) | Phase 8 Design Note — Underwriting / Forecasts |
| [`PHASE_9_THESIS_OBJECT_DESIGN.md`](PHASE_9_THESIS_OBJECT_DESIGN.md) | Phase 9 Design — Thesis Object (§39) |
| [`THESIS_VARIANT_PERCEPTION_WIRING_DESIGN.md`](THESIS_VARIANT_PERCEPTION_WIRING_DESIGN.md) | Design — Wiring AlternativeHypothesis + ExpectationsMap into ThesisVersion / ThesisComparison |
| [`THESIS_VERSION_SELECTION_DESIGN.md`](THESIS_VERSION_SELECTION_DESIGN.md) | ThesisVersion Selection — Design Decision (Design Only) |
| [`THESIS_WATCH_EVALUATION_DESIGN.md`](THESIS_WATCH_EVALUATION_DESIGN.md) | Thesis Watch Evaluation — Design Checkpoint (Slice-Zero, Design Only) |

### Checkpoints, freezes and implementation notes (26)

What a build phase delivered, its test results and its open risks.

| Document | About |
|---|---|
| [`ANNUAL_PERIOD_STAGE1_IMPLEMENTATION.md`](ANNUAL_PERIOD_STAGE1_IMPLEMENTATION.md) | Annual-Period Recognition, Stage 1: Implementation Note |
| [`COUNTERFACTUAL_LEDGER_CHECKPOINT.md`](COUNTERFACTUAL_LEDGER_CHECKPOINT.md) | Counterfactual Ledger Checkpoint (§42) |
| [`DECISION_DISCIPLINE_CHECKPOINT.md`](DECISION_DISCIPLINE_CHECKPOINT.md) | Decision Discipline / Human Decision Checkpoint (§40-41) |
| [`METHODOLOGY_VERSIONS_SLICE_A_CHECKPOINT.md`](METHODOLOGY_VERSIONS_SLICE_A_CHECKPOINT.md) | Methodology Versions — Slice A Checkpoint (schema + repository) |
| [`METHODOLOGY_VERSIONS_SLICE_B_CHECKPOINT.md`](METHODOLOGY_VERSIONS_SLICE_B_CHECKPOINT.md) | Methodology Versions — Slice B Checkpoint (historical bootstrap) |
| [`OPERATIONAL_V1_FREEZE.md`](OPERATIONAL_V1_FREEZE.md) | Operational V1 Freeze Checkpoint |
| [`PHASE_1_V2.2_EVIDENCE_LINEAGE_CHECKPOINT.md`](PHASE_1_V2.2_EVIDENCE_LINEAGE_CHECKPOINT.md) | Phase 1 V2.2 Retrofit Checkpoint — Evidence Lineage / Dependence (§81.5) |
| [`PHASE_2_CHECKPOINT.md`](PHASE_2_CHECKPOINT.md) | Phase 2 Checkpoint Report — Deterministic Change Discovery |
| [`PHASE_3_CHECKPOINT.md`](PHASE_3_CHECKPOINT.md) | Phase 3 Checkpoint Report — Deterministic Repricing |
| [`PHASE_4_CHECKPOINT.md`](PHASE_4_CHECKPOINT.md) | Phase 4 Checkpoint Report — Deterministic Reverse Expectations |
| [`PHASE_5_ADVERSARIAL_ANALYST_CHECKPOINT.md`](PHASE_5_ADVERSARIAL_ANALYST_CHECKPOINT.md) | Phase 5 Checkpoint Report — Structured Research: Adversarial Analyst |
| [`PHASE_5_CAUSAL_ANALYST_CHECKPOINT.md`](PHASE_5_CAUSAL_ANALYST_CHECKPOINT.md) | Phase 5 Checkpoint Report — Structured Research: Causal Analyst |
| [`PHASE_5_EVIDENCE_EXTRACTOR_CHECKPOINT.md`](PHASE_5_EVIDENCE_EXTRACTOR_CHECKPOINT.md) | Phase 5 Checkpoint Report — Structured Research: Shared Contracts + Evidence Extractor |
| [`PHASE_5_EXPECTATIONS_ANALYST_CHECKPOINT.md`](PHASE_5_EXPECTATIONS_ANALYST_CHECKPOINT.md) | Phase 5 Checkpoint Report — Structured Research: Expectations Analyst |
| [`PHASE_5_EXTERNAL_VALIDATION_ANALYST_CHECKPOINT.md`](PHASE_5_EXTERNAL_VALIDATION_ANALYST_CHECKPOINT.md) | Phase 5 Checkpoint Report — Structured Research: External Validation Analyst |
| [`PHASE_5_RESEARCH_SYNTHESIZER_CHECKPOINT.md`](PHASE_5_RESEARCH_SYNTHESIZER_CHECKPOINT.md) | Phase 5 Checkpoint Report — Structured Research: Research Synthesizer (FINAL) |
| [`PHASE_5_SURVIVAL_REALITY_ASSESSOR_CHECKPOINT.md`](PHASE_5_SURVIVAL_REALITY_ASSESSOR_CHECKPOINT.md) | Phase 5 Checkpoint Report — Structured Research: Survival / Reality Assessor |
| [`PHASE_6_REFERENCE_CLASS_INTEGRITY_CHECKPOINT.md`](PHASE_6_REFERENCE_CLASS_INTEGRITY_CHECKPOINT.md) | Phase 6 Checkpoint Report — Reference-Class Preregistration and Selection Integrity |
| [`PHASE_7_RESEARCH_TIMING_CORE_CHECKPOINT.md`](PHASE_7_RESEARCH_TIMING_CORE_CHECKPOINT.md) | Phase 7 Checkpoint — Research Timing Core (First Implementation Slice) |
| [`PHASE_8_UNDERWRITING_FORECASTS_CORE_CHECKPOINT.md`](PHASE_8_UNDERWRITING_FORECASTS_CORE_CHECKPOINT.md) | Phase 8 Checkpoint — Underwriting/Forecasts (Final Closeout) |
| [`PHASE_9_THESIS_OBJECT_SLICE_1_CHECKPOINT.md`](PHASE_9_THESIS_OBJECT_SLICE_1_CHECKPOINT.md) | Phase 9 Checkpoint — Thesis Object, Slice 1 (Schema + Repository) |
| [`PHASE_9_THESIS_OBJECT_SLICE_2_CHECKPOINT.md`](PHASE_9_THESIS_OBJECT_SLICE_2_CHECKPOINT.md) | Phase 9 Checkpoint — Thesis Object, Slice 2 (Versioning Chain) |
| [`PHASE_9_THESIS_OBJECT_SLICE_3_CHECKPOINT.md`](PHASE_9_THESIS_OBJECT_SLICE_3_CHECKPOINT.md) | Phase 9 Checkpoint — Thesis Object, Slice 3 (Golden Cases) |
| [`PORTFOLIO_SNAPSHOT_CHECKPOINT.md`](PORTFOLIO_SNAPSHOT_CHECKPOINT.md) | Portfolio Snapshot Checkpoint (§44, FACT half only) |
| [`S0_NET_DEBT_N2_IMPLEMENTATION.md`](S0_NET_DEBT_N2_IMPLEMENTATION.md) | Net-Debt N2: Implementation Note (component variants, exact comparison, valuation fidelity) |
| [`S0_NET_DEBT_R1_IMPLEMENTATION.md`](S0_NET_DEBT_R1_IMPLEMENTATION.md) | Net-Debt Combined-Total Contract: Implementation Note (N1′, P0, C1, N1b, COMPARISON_ONLY) |

### Reviews, audits and reconciliations (8)

Assessments of the system or of a design, and reconciliations between documents.

| Document | About |
|---|---|
| [`ARCHITECTURE_V2_4_RECONCILIATION.md`](ARCHITECTURE_V2_4_RECONCILIATION.md) | Architecture V2.4 Reconciliation |
| [`DESIGN_REVIEW_ECONOMIC_CHANGE_TO_EXPECTATIONS.md`](DESIGN_REVIEW_ECONOMIC_CHANGE_TO_EXPECTATIONS.md) | Design Review — From Economic Change to Market Expectations |
| [`EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md`](EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md) | ExpectationsGap Live-Data Review |
| [`LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md`](LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md) | Live Metric Period-Semantics Review |
| [`NEXT_COMPONENT_AFTER_V2_4_CANONICALIZATION.md`](NEXT_COMPONENT_AFTER_V2_4_CANONICALIZATION.md) | Next-Component Selection Review — After methodology_v2.4 Canonicalization |
| [`OPERATIONAL_V1_COMPLETION_REVIEW.md`](OPERATIONAL_V1_COMPLETION_REVIEW.md) | Operational V1 Completion Review |
| [`QUALITY_FIRST_ALLOCATION_AUDIT_AND_PLAN.md`](QUALITY_FIRST_ALLOCATION_AUDIT_AND_PLAN.md) | Quality-First Capital Allocation — Phase 0 Audit, Gap Analysis and Implementation Plan |
| [`S0_DATA_BLOCKER_INVESTIGATION.md`](S0_DATA_BLOCKER_INVESTIGATION.md) | S0 Data-Blocker Investigation: Net Debt and Revenue (DEVELOPMENT sample) |

### Decision briefs and requests (6)

Options laid out for an owner decision; the decision, when made, is recorded in the brief.

| Document | About |
|---|---|
| [`COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md`](COMPARISON_ACCOUNTING_SCOPE_DECISION_BRIEF.md) | Comparison Accounting Scope: Decision Brief |
| [`COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md`](COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md) | Comparison Forecast Assumptions: Decision Brief (AC-15 and Contextual Historical Evidence) |
| [`COMPARISON_IS14_FINANCIAL_SCOPE_DECISION_BRIEF.md`](COMPARISON_IS14_FINANCIAL_SCOPE_DECISION_BRIEF.md) | Comparison Financial Scope (IS-14): Decision Brief |
| [`Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md`](Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md) | Q2/K12 Decision Brief: Share-Count Suitability for the Reverse DCF |
| [`QD7_FINANCING_COHERENCE_DECISION_BRIEF.md`](QD7_FINANCING_COHERENCE_DECISION_BRIEF.md) | QD-7 Decision Brief: Financing Coherence Between the Snapshot E and the Price Date d |
| [`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) | S0 Decision Request — corrected handoff (2026-10-08) |

### Studies: protocols, preregistrations, manifests and reports (20)

Preregistered studies and experiments, and their results.

| Document | About |
|---|---|
| [`COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md`](COMPARISON_FEASIBILITY_PILOT_PROTOCOL.md) | Comparison Feasibility Pilot: Protocol |
| [`CORPUS_V2_PREREGISTRATION_003.md`](CORPUS_V2_PREREGISTRATION_003.md) | Corpus V2 Preregistration -003 |
| [`OPEN_WORLD_DISCOVERY_CORPUS_V1_COMPARISON_RESULTS.md`](OPEN_WORLD_DISCOVERY_CORPUS_V1_COMPARISON_RESULTS.md) | Open-World Discovery — Corpus V1 Pilot 0 Results |
| [`OPEN_WORLD_DISCOVERY_CORPUS_V1_IMPORT_RESULTS.md`](OPEN_WORLD_DISCOVERY_CORPUS_V1_IMPORT_RESULTS.md) | Open-World Discovery — Corpus V1 Import Results |
| [`OPEN_WORLD_DISCOVERY_CORPUS_V1_PREREGISTRATION.md`](OPEN_WORLD_DISCOVERY_CORPUS_V1_PREREGISTRATION.md) | Open-World Discovery — Corpus V1 Preregistration |
| [`OPEN_WORLD_DISCOVERY_CORPUS_V1_REPLICATION_1_RESULTS.md`](OPEN_WORLD_DISCOVERY_CORPUS_V1_REPLICATION_1_RESULTS.md) | Open-World Discovery — Corpus V1 Replication 1 Results |
| [`OPEN_WORLD_DISCOVERY_CORPUS_V1_RUN_CONFIG.md`](OPEN_WORLD_DISCOVERY_CORPUS_V1_RUN_CONFIG.md) | Open-World Discovery Corpus V1 — Run Configuration Freeze (Stage 4) |
| [`OPEN_WORLD_DISCOVERY_INDEPENDENT_REPLICATION.md`](OPEN_WORLD_DISCOVERY_INDEPENDENT_REPLICATION.md) | Open-World Discovery — Independent Replication Protocol |
| [`OPEN_WORLD_DISCOVERY_RECALL_FAILURE_ANALYSIS.md`](OPEN_WORLD_DISCOVERY_RECALL_FAILURE_ANALYSIS.md) | Open-World Discovery — Recall-Failure Analysis (Replication 1) |
| [`OPERATIONAL_V1_LIVE_DISCOVERY_001.md`](OPERATIONAL_V1_LIVE_DISCOVERY_001.md) | Operational V1 Live Discovery Experiment #001 |
| [`OPERATIONAL_V1_LIVE_RUN_001_VTGN.md`](OPERATIONAL_V1_LIVE_RUN_001_VTGN.md) | Live End-to-End Investment Test #1 — Vistagen Therapeutics (VTGN) |
| [`Q2_STAGE2_PILOT_PROTOCOL.md`](Q2_STAGE2_PILOT_PROTOCOL.md) | Q2 Stage 2 Pilot Protocol: Targeted Reading of Three Flagged Cases |
| [`S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md`](S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md) | S0b-3 Restatement-Incidence Measurement — Preregistration and Results |
| [`SLICE0_CHANGE_TO_CONSEQUENCE_DOSSIER_PROTOCOL.md`](SLICE0_CHANGE_TO_CONSEQUENCE_DOSSIER_PROTOCOL.md) | Slice 0 — Change-to-Consequence Dossier: Protocol and Preregistration |
| [`SLICE0_P2_DIAGNOSTIC_MANIFEST.md`](SLICE0_P2_DIAGNOSTIC_MANIFEST.md) | Slice 0 P2 Transcription Diagnostic — Manifest (frozen before the semantic invocation) |
| [`SLICE0_P2_DIAGNOSTIC_REPORT.md`](SLICE0_P2_DIAGNOSTIC_REPORT.md) | Slice 0 P2 Transcription Diagnostic — Report |
| [`SLICE0_PILOT_EXECUTION_MANIFEST.md`](SLICE0_PILOT_EXECUTION_MANIFEST.md) | Slice 0 Pilot — Execution Manifest (frozen before execution) |
| [`SLICE0_PILOT_REPORT.md`](SLICE0_PILOT_REPORT.md) | Slice 0 Pilot Report — R-1 and S-A |
| [`SLICE0_PROTOCOL_REVISION_3_PROPOSAL.md`](SLICE0_PROTOCOL_REVISION_3_PROPOSAL.md) | Slice 0 Protocol — Revision 3 |
| [`SLICE0_REVISION_3_DRY_RUN_REPORT.md`](SLICE0_REVISION_3_DRY_RUN_REPORT.md) | Slice 0 Revision 3 — Placeholder Dry Run Report |

### Research dossiers (3)

Versioned research records for a single case.

| Document | About |
|---|---|
| [`research_dossiers/hon-wws-aip-sale-2026-04-23/v001.md`](research_dossiers/hon-wws-aip-sale-2026-04-23/v001.md) | Research dossier: Honeywell's announced sale of WWS to American Industrial Partners, version 1 |
| [`research_dossiers/hon-wws-aip-sale-2026-04-23/v002.md`](research_dossiers/hon-wws-aip-sale-2026-04-23/v002.md) | Research dossier: Honeywell's announced sale of WWS to American Industrial Partners, version 2 |
| [`research_dossiers/hon-wws-aip-sale-2026-04-23/v003.md`](research_dossiers/hon-wws-aip-sale-2026-04-23/v003.md) | Research dossier: Honeywell's announced sale of WWS to American Industrial Partners, version 3 |

## Glossary of decision IDs

IDs are scoped to the document that defines them, and the same prefix can mean different things in different documents. `D1` in the quality-first RFC is not `D1` in the annual-period RFC, and `R-1` in the accounting contract is not the pilot case `R-1` in the Slice 0 pilot report. Their status is recorded where they are defined and in `IMPLEMENTATION_PLAN.md` §10.

| IDs | What they are | Defined in |
|---|---|---|
| `Q1`–`Q7` | The S0 decision questions, for example Q1 restatement continuity and Q7 documentation reconciliation | [`S0_DECISION_REQUEST.md`](S0_DECISION_REQUEST.md) §0 |
| `D1`–`D18`, `U1`–`U9` | The owner's decisions and resolutions on the quality-first capital-allocation RFC (2026-10-08) | [`METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md`](METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md), "Owner decision record" |
| `K1`–`K12` | Contradictions and invalid calculations found in that RFC, with proposed corrections. `K10`–`K12` are the accounting items | the same RFC, "Contradictions and invalid calculations found" |
| `S0`, `S0a`, `S0b-1`–`S0b-7` | Slices of the quality-first implementation plan | [`QUALITY_FIRST_ALLOCATION_AUDIT_AND_PLAN.md`](QUALITY_FIRST_ALLOCATION_AUDIT_AND_PLAN.md) §7 |
| `AC-n`, `IS-n`, `R-n`, `SBC-n` | The accounting contract for implied-vs-underwritten comparisons: its proposals (AC), accounting-basis conditions (IS-1 to IS-18), return-model assumptions (R-1 to R-6) and SBC alternatives. `AC-14` and `AC-15` were added by the scope and forecast-assumption briefs | [`METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md`](METHOD_CHANGE_RFC_ACCOUNTING_COMPARISON_CONTRACT.md) |
| `QD-1`–`QD-10`, `AM-1`–`AM-5` | Q2 share-denominator decisions, and the amendments they require in other authority documents | [`METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md`](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md) |
| `SD-1`–`SD-12` | QD-5 scale-extraction decisions | [`METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md`](METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md) |
| `NC-1`–`NC-4`, `VA-1`–`VA-7` | Comparison valuation time: the narrow-contract decisions, and the changes an exploratory valuation date would require | [`METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md`](METHOD_CHANGE_RFC_COMPARISON_VALUATION_TIME.md) |
| `FD-0`–`FD-4` | Options for financing coherence between the snapshot E and the price date d | [`QD7_FINANCING_COHERENCE_DECISION_BRIEF.md`](QD7_FINANCING_COHERENCE_DECISION_BRIEF.md) |
| `OD-1`–`OD-10` | Open decisions from the economic-change-to-expectations design review | [`DESIGN_REVIEW_ECONOMIC_CHANGE_TO_EXPECTATIONS.md`](DESIGN_REVIEW_ECONOMIC_CHANGE_TO_EXPECTATIONS.md) |
| `C-U`, `C-D`, `C-R`, `C-A`, `O1`–`O3`, `S-1`, `D-1` | Financial-scope (IS-14) options | [`COMPARISON_IS14_FINANCIAL_SCOPE_DECISION_BRIEF.md`](COMPARISON_IS14_FINANCIAL_SCOPE_DECISION_BRIEF.md) |
| `CP-1`, `U-1`, `U-2`, `X1`–`X3`, `B1`–`B3`, `S-1a` | Forecast-assumption options (AC-15) | [`COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md`](COMPARISON_FORECAST_ASSUMPTIONS_DECISION_BRIEF.md) |

**Not defined in this repository yet:** `D1`–`D10`, `E1`–`E8`, `P1`–`P7` and `P0.1`–`P2.6`, as cited in tests, `IMPLEMENTATION_PLAN.md` §10.20 and commit messages from December 2026, refer to the public-maturity audit and plan, which has not been published here.

## Diagnostics: what it takes to reproduce them

Each directory in `diagnostics/` holds read-only scripts and the outputs that decision records cite. "Local cache" means a git-ignored folder under `data/`, filled by the directory's own fetch scripts from public SEC filings.

| Directory | Needs | Re-run in CI |
|---|---|---|
| `comparison_feasibility_pilot/` | Nothing: offline, on synthetic and committed fixtures | **Yes.** Five scripts are compared byte for byte with their committed outputs (`tools/ci/reproduce_diagnostics.py`) |
| `qd5_scale_extraction/` | The `q2_share_count_study` local cache for the filing comparisons | No. Without the cache, `revision2_evidence.py` and `revision3_evidence.py` still run offline, but print `LIMITATION ... not compared` for the filing comparisons, so their output differs from the committed text |
| `q2_share_count_study/` | Network access to SEC to fill the local cache; the Stage 2 pilot also calls a paid language-model API | No |
| `annual_period_52_53_week/` | Network access to SEC, and its local cache | No |
| `s0_net_debt_blockers/` | Network access to SEC, and its local cache | No |
| `s0b3_restatement_incidence/` | Network access to SEC, and its local cache | No |
