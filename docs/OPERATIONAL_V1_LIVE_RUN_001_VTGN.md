# Live End-to-End Investment Test #1 — Vistagen Therapeutics (VTGN)

**Status:** Experiment only. No production code, methodology, prompts, schemas, architecture, or discovery outputs were modified during this run. This document records what was observed, not a proposal for change.

**PIT cutoff:** 2026-09-25 16:00 US/Eastern (unchanged from `docs/OPERATIONAL_V1_LIVE_DISCOVERY_001.md`). No information dated after this instant was used anywhere in this run.

---

## 1. Discovery artifact that originated the run

The frozen candidate nomination from `docs/OPERATIONAL_V1_LIVE_DISCOVERY_001.md` §9: **Vistagen Therapeutics (VTGN)**, sourced from document `VTGN-0001628280-26-063046` (SEC EDGAR Exhibit 99.1, publicly available 2026-09-22T16:22:14-04:00, part of the frozen 50-document corpus, manifest hash `e3c7e25a9508ae75c2c46a837dc2f0e46e42575d54463ac6739f1a7f96979b5f`), and the two `OpenWorldDiscoveryLead` `claimed_state` findings already extracted for it under `STATE_INCEPTION` in that experiment (the PALISADE-4 OLE safety/efficacy data, and the stated this-quarter FDA meeting). The exact frozen research question: *does Vistagen's open-label-extension and post-hoc subgroup evidence... constitute a credible basis for the FDA to agree to a viable registrational Phase 3 pathway, and if not, what does that imply for cash runway and financing need.*

---

## 2. Artifact chain produced by the engine

Constructed via one continuous script exercising the real, unmodified production code, in order, through 12 stages:

| # | Stage | Real class/function | Result |
|---|---|---|---|
| 1 | Discovery lead reconstruction | `extract_state_inception_leads`, `InMemoryOpenWorldDiscoveryLeadRepository.add()` | 2 `OpenWorldDiscoveryLead`s persisted (`company_id="VTGN"`, `security_id="VTGN"`) |
| 2 | Discovery→Research bridge + Evidence Extraction | `discovery_bridge.bridge_open_world_lead_to_evidence`, `EvidenceExtractor.extract()` | 8 real `ResearchClaim`s persisted (7 FACT, 1 INFERENCE), 0 rejected |
| 3 | Causal Analysis | `CausalAnalyst.analyze()` | `CausalAnalysis LIVE-RUN-001-VTGN-causal-1`, 2 causes/edges, no `preferred_cause_id` asserted |
| 4 | Expectations Analysis | `ExpectationsAnalyst.interpret()` | **BLOCKER** (see §3) |
| 5 | External Validation | `ExternalValidationAnalyst.assess()` | `ExternalValidationAssessment`, 0 relationships found (legitimate) |
| 6 | Survival / Reality Assessment | `SurvivalRealityAssessor.assess()` | `SurvivalAssessment`, `survival_status=UNKNOWN` |
| 7 | Adversarial Analysis | `AdversarialAnalyst.challenge()` | `AdversarialAssessment`, 3 evidence-backed challenges, 0 rejected |
| 8 | Research Synthesis | `ResearchSynthesizer.synthesize()` | `ResearchSynthesis`, 1 finding correctly rejected as `UNGROUNDED_FINDING` |
| 9 | Underwriting (ScenarioSet/PayoffAssessment) | `ScenarioSet`, `PayoffAssessment` | `PayoffAssessment` state `INDETERMINATE_INSUFFICIENT_EVIDENCE` |
| 10 | ThesisVersion | `classify_validated_asymmetry`, `ThesisVersion` | `ValidatedAsymmetryAssessment` refused (`SURVIVAL_UNKNOWN`); `ThesisVersion` persisted |
| 11 | HumanDecision | `HumanDecision` | `decision_action=WATCH` |
| 12 | PortfolioContext | `PortfolioSnapshot` (shadow), `PortfolioContext` | Shadow snapshot, no position, no fabricated sizing |

Every stage was run with real, production validation active; nothing was hand-asserted past a real check.

---

## 3. Explicit human/JUDGMENT steps (labeled visibly, not silently filled in)

1. **Discovery→Research identity nomination** (§2 step 2): `company_id="VTGN"`/`security_id="VTGN"` were passed as *explicit* bridge-call arguments — never read from the lead's own (already-matching) fields — confirming the human decision that this observation concerns Vistagen Therapeutics, the company Live Discovery 001's own nomination step already selected.
2. **Scenario content authorship** (§2 step 9): per this codebase's own documented Phase 8 design decision, Bull/Base/Bear content is never engine-computed. The analyst authored three branches directly: Bull (p=0.25, FDA accepts an enriched-subgroup registrational pathway), Base (p=0.45, FDA requires a new adequately-powered randomized pivotal trial), Bear (p=0.30, new trial required and a financing shortfall crystallizes). No branch was given a fabricated `valuation_range` — all three are honestly `None`, since no real valuation work exists for VTGN anywhere in this codebase.
3. **HumanDecision** (§2 step 11): the central judgment. `decision_action=WATCH` was reached from the real chain — honestly-`UNKNOWN` survival, `INDETERMINATE` payoff, a *refused* Validated-Asymmetry classification, and three unrebutted adversarial challenges against the only bull mechanism — not pre-decided before the pipeline ran.

**Expectations Analysis is a genuine BLOCKER, not a human-judgment step:** no real `ExpectationsGap` (a Phase 4 reverse-DCF) exists for VTGN anywhere in this codebase — none has ever been run for any live company this session. `ExpectationsAnalyst.interpret()` requires one as a real, non-`Optional`, positional argument; fabricating one was refused. Every downstream consumer (`AdversarialAnalysisInputs`, `ResearchSynthesisInputs`, `ScenarioSet.expectations_interpretation_id`) already treats this as `Optional` — passing `None` downstream is an already-built, legitimate path, not a workaround invented for this run.

---

## 4. Final research synthesis

`ResearchSynthesis` component statuses: `causal=ASSESSED`, `expectations=NOT_ASSESSED`, `external_validation=ASSESSED_NO_FINDINGS`, `survival=ASSESSED`, `adversarial=ASSESSED`. Two findings stored; **one finding was correctly rejected by the real validation code itself** (`UNGROUNDED_FINDING`, for an ungrounded "no validator relationship disclosed" restatement) — evidence the system's own discipline is real, not merely documented. One disagreement recorded: the two mutually-exclusive causal mechanisms (FDA accepts the enriched pathway vs. FDA requires a new pivotal trial) were never forced into a false resolution. Unknowns and resolution conditions both tie explicitly to the stated FDA meeting outcome and to any future real financial disclosure.

## 5. Scenario/forecast summary

| Branch | Probability | Key assumption | Valuation range |
|---|---|---|---|
| Bull | 0.25 | FDA accepts a registrational pathway informed by OLE + post-hoc evidence | None (honestly absent) |
| Base | 0.45 | FDA requires a new, adequately-powered randomized pivotal trial | None (honestly absent) |
| Bear | 0.30 | New trial required *and* a financing shortfall crystallizes | None (honestly absent) |

`PayoffAssessment`: **`INDETERMINATE_INSUFFICIENT_EVIDENCE`** — the schema's own honest state, since no branch carries a real valuation range to compare, never forced toward `FAVORABLE_ASYMMETRY`.

## 6. Frozen ThesisVersion

- `thesis_version_id = LIVE-RUN-001-VTGN-thesis-v1`, referencing the real `scenario_set_id`/`validated_asymmetry_assessment_id` above.
- `invalidation_conditions`: (1) FDA requires an entirely new pivotal trial with no accelerated pathway; (2) the OLE efficacy signal fails to replicate in any future controlled study; (3) a financing shortfall or highly dilutive raise materializes.
- `primary_thesis_horizon = expected_catalyst_window = [2026-09-26, 2026-12-31]` — the company's own "during the current quarter" language used directly, with a required, present `thesis_horizon_rationale`.

## 7. Frozen HumanDecision

- `decision_action = WATCH`
- `decision_reason`: cites `UNKNOWN` survival, `INDETERMINATE` payoff, a *refused* Validated-Asymmetry classification, three unrebutted adversarial challenges against the only bull mechanism, and the genuine near-term FDA catalyst worth continued monitoring.
- `expected_value_old/new`, `portfolio_impact`: all `None` (schema-enforced — no formula exists, none fabricated).

## 8. Portfolio-context treatment

A minimum, explicitly-labeled **shadow/test** `PortfolioSnapshot` (`SHADOW-TEST-PS-VTGN-001`, `snapshot_date=2026-09-26`) was constructed — no real portfolio existed to link to. No `Position` for VTGN exists in it (`existing_position_id=None`), since this is a prospective, not-yet-held opportunity. `intended_change_description`: *"Continue monitoring; no position initiated pending the Company's stated this-quarter FDA meeting outcome and any real financial/runway disclosure."* `intended_target_quantity = None` — no cash, sizing, or execution was invented anywhere, exactly per instruction.

---

## 9. Baseline analysis summary (Process B, independent, frozen before comparison)

A fresh, isolated agent, given only the same one source document (no engine artifacts, no internal ontology), reached: the June primary-endpoint miss is old news already digested by the market three months prior; this release supplies long-term tolerability data (1.6% AE-driven discontinuation, N=322, up to 12 months) plus a regulatory-path signal, not new controlled efficacy proof; the OLE trend is uncontrolled/open-label and cannot support causal efficacy claims; attrition from n=298 to n=197 across four months, compounded by early study closure, is a material, unresolved confound; the post-hoc subgroup result (p=0.036, n=123, not pre-specified) is a fragile registrational basis; no financial data exists to assess runway/dilution risk. Conclusion: *"further research is warranted... this document alone is not sufficient basis for a decision either to invest or to dismiss."*

---

## 10. Engine vs. baseline comparison

| Dimension | Assessment |
|---|---|
| **Important facts found/missed** | Materially convergent. Both independently caught the primary-endpoint miss, the exact LSAS/SPIN trajectories, the post-hoc subgroup statistics, the FDA-meeting timing, and the absent financial data. The baseline additionally flagged Vistagen's other two pipeline candidates (itruvone, refisolone) as unaddressed by this document — a minor point the engine chain never surfaced (immaterial to the decision reached, but a genuine completeness edge for the baseline). |
| **Causal reasoning quality** | Both identified the same two competing mechanisms. The engine's version is structurally explicit: two named causal edges, each with its own numeric confidence and a distinct, falsifiable `falsification_condition`, formally recorded as an unresolved `disagreement` in the synthesis rather than narratively described. |
| **Expectations/pricing analysis** | Neither could do this for real — correctly. The engine recorded this as a typed, structural `BLOCKER` (no real `ExpectationsGap` exists) and propagated an honest `None`. The baseline reasoned qualitatively about likely market pricing while explicitly admitting "I have no price data" — substantively honest, but as informal prose rather than a structurally enforced absence. |
| **Unsupported inference** | The engine formally separates one claim as `INFERENCE` (not `FACT`) — a structural FACT/INFERENCE split. The baseline's prose blends fact and inference within one narrative, relying on the model's own within-essay discipline rather than a schema-enforced category. |
| **Uncertainty handling** | The clearest engine advantage. `SurvivalStatus=UNKNOWN`, `PayoffState=INDETERMINATE_INSUFFICIENT_EVIDENCE`, and a *refused* Validated-Asymmetry classification are machine-checkable states that cannot be silently skipped past by a later reader or process. The baseline's uncertainty is expressed carefully in prose ("I would not treat this document as sufficient basis...") but nothing structurally prevents a reader from treating its overall analytical tone as more conclusive than intended. |
| **Adversarial/risk coverage** | Substantively equivalent content (uncontrolled OLE, attrition/censoring, fragile post-hoc basis) — the baseline's attrition discussion was, if anything, slightly more detailed in prose. The engine's version is individually ID'd, evidence-referenced, and independently addressable by a future process; the baseline's is a paragraph inside one essay. |
| **Forecast specificity** | Engine advantage: explicit, quantified Bull/Base/Bear probabilities (0.25/0.45/0.30). The baseline gives qualitative upside/downside framing with no probabilities anywhere. Neither produced a dollar valuation range — the engine because none is honestly groundable (disclosed, not fabricated); the baseline because it never attempts one. |
| **Falsifiability** | Engine advantage in durability, not substance: the same three invalidation conditions appear in both, but the engine's live in a permanent, structured `ThesisVersion` record with its own id, referenceable by any future process; the baseline's exist only inside one frozen essay. |
| **Decision usefulness** | Engine advantage: a persisted, portfolio-context-linked `HumanDecision` record exists, ready for a later `DecisionOutcome`/`PostmortemAssessment` to reference. The baseline reaches an almost identical substantive conclusion ("further research warranted, not yet investable") but only as a prose recommendation with no persisted, addressable artifact. |
| **Incremental value vs. baseline** | **Real but structural, not analytical.** The two processes reached nearly the same bottom-line investment conclusion from the same evidence. The engine's incremental value is not "a smarter single answer" — it is machine-checkable refusal states, permanent cross-referenceable records, and an explicit, typed acknowledgment of exactly one component that could not be honestly attempted, none of which a single free-form essay can provide by construction. |
| **Extra complexity/work imposed** | **Substantial and worth stating plainly.** The engine pipeline required 12 stages across 6+ modules, ~16 tool-use rounds, and (across the interrupted-and-resumed run) well over a million tokens of subagent work, to reach a conclusion a single ~43K-token baseline call reached in one pass with materially similar substance. For a one-off, single-company analysis, this is a large multiple in cost for a modest incremental gain in insight — the value case rests on the *durability and auditability* of the resulting artifacts across many decisions over time (CLAUDE.md's own stated principle: "the accumulated dataset... is the durable asset"), not on this one comparison being decisively won on analytical quality alone. |

---

## 11. Friction log

| Item | Classification |
|---|---|
| Account-wide session rate limit (HTTP 429) interrupted the engine-pipeline fork mid-run, after stages 1-8 completed but before stages 9-12 | **BLOCKER** (real, observed, not hypothetical) — recovered via a manual resume of the same agent, not a code fix; the interruption itself is recorded here, not silently absorbed |
| `ExpectationsAnalyst` cannot be genuinely invoked for any live company (no real `ExpectationsGap`/reverse-DCF exists anywhere in this codebase) | **BLOCKER** for that one component specifically; the overall pipeline was not blocked, since every downstream role already treats this component as `Optional` by design |
| No real financial data (cash, burn, runway) exists in the frozen source document, forcing `SurvivalAssessment`'s financial dimensions to `UNKNOWN` rather than a real judgment | **FRICTION** — an honest reflection of the actual evidence available, not an engine defect; a real limitation of single-document evidence scope |
| Scenario valuation ranges could not be honestly populated (no real valuation work exists for VTGN) | **FRICTION** — expected and disclosed, consistent with this codebase's own "Scenario content is human-authored, never fabricated" design; not a defect |
| The engine pipeline's total cost (tool calls, tokens, wall-clock time) for one company was very large relative to the baseline's single call | **FRICTION** — a real, material operational-cost observation for any future decision about running this pipeline routinely at scale |
| One synthesis finding was correctly auto-rejected as `UNGROUNDED_FINDING` | **Not friction** — recorded here only to note it was observed and was the system working as designed, not a downstream failure |

## 12. Observed downstream system failure

**None in the production code.** Every real validation, refusal, and rejection observed (the `ExpectationsAnalyst` blocker, the `SurvivalStatus=UNKNOWN` result, the `PayoffAssessment` `INDETERMINATE` state, the refused `ValidatedAsymmetryAssessment`, the rejected synthesis finding) is the architecture behaving exactly as designed — honest refusal under insufficient evidence, not a bug. The one real failure observed was operational/infrastructural (the account-level rate limit, §11), external to the engine's own code.

---

## 13. Did the engine materially improve the investment analysis versus the simple baseline?

**Not in bottom-line conclusion — both reached essentially the same honest answer: real, promising-if-fragile safety and subgroup data, an unresolved and near-term regulatory catalyst, and insufficient basis (financial or otherwise) to invest today.** Where the engine materially added value was in *form*, not *substance*: structurally enforced UNKNOWN/INDETERMINATE/refusal states that cannot be silently glossed over, individually addressable and cross-referenceable records (claims, edges, challenges) a later automated process could act on, and an explicit, typed acknowledgment of the one analytical component (expectations/pricing) that genuinely could not be attempted honestly. This came at a substantial multiple in operational cost and complexity for a single, one-off analysis. The honest conclusion of this run is that the engine's value proposition is institutional and durable (auditable, reusable, machine-checkable state over many decisions), not that it outperforms a well-prompted single baseline call on any one analysis in isolation.

## 14. What should be monitored prospectively

- The outcome of Vistagen's stated this-quarter FDA meeting on a proposed registrational Phase 3 trial design — the thesis's own stated `expected_catalyst_window` end (2026-12-31).
- Whether any new registrational trial, if initiated, targets the enriched "very severe" (LSAS ≥95) subgroup specifically, or the broader population.
- Any future Vistagen filing disclosing cash position, burn rate, or financing terms — directly resolves the current `SurvivalStatus=UNKNOWN`.
- Any future filing naming an institutional investor, licensing partner, or insider transaction — would give `ExternalValidationAnalyst` real material to assess, where this run found none.
- Should a real reverse-DCF/`ExpectationsGap` for VTGN ever be computed, revisit the currently-blocked Expectations Analysis stage.

---

## 15. Confirmation

No production code, prompt, methodology, schema, architecture, or Discovery output was modified during this run. No system change is proposed based on this one run. All real object ids, field values, and validation outcomes reported above are quoted verbatim from the actual engine execution, not reconstructed from memory.
