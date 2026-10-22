# Design Review — From Economic Change to Market Expectations

**Status:** documentation-only design review, requested by the owner on 2026-10-14. It is not an approval. It adopts no methodology and changes no code, test, schema, specification, historical record or frozen evaluation artifact. Every change described below is a **proposal** that needs separate authorization (a Method Change RFC or the owner's explicit approval, per `CLAUDE.md` "Change control").

**Current status (2026-10-22).** The status line above is preserved as written.
- **Approved since:** the owner approved Option A of §16 as an interim, `SHADOW_ONLY` manual research practice (§17).
- **Not established:** that the chain below works. A new engine schema, interface, source collection or automated workflow is not authorized.
- **Deferred:** Options B and C.
- **First dossier:** `docs/research_dossiers/hon-wws-aip-sale-2026-04-23/v001.md`.
  - The current version is `v003.md` (a second scoped correction of 2026-10-22).
  - `v001.md` and `v002.md` are preserved unchanged.
  - Research dispositions remain pending.
- **Unchanged:** TTM restrictions, the open accounting decisions (Q2–Q6) and every stage gate.

**Objective under review:**

> Find economically meaningful changes → trace who captures the value → estimate the financial consequences → compare those consequences against market expectations.

**Question behind the request.** In "Investment Idea Sources" the owner asked whether investment candidates actually emerge from economic movements, and whether the design connects those movements to investable beneficiaries. Only the owner's questions were available; this review assumes nothing about earlier answers.

**Baseline:** `origin/master` at `539274f`. Branch: `docs/design-review-economic-change-chain`, created from that commit.

---

## 0. Verdict

**The complete chain does not operate today.** The engine has careful, evidence-disciplined parts for every step, but the chain is broken between steps 1 and 3, and step 4 cannot yet produce a basis-consistent comparison. In order:

| Step | Overall state | One-line reason |
|---|---|---|
| 1. Find economically meaningful changes | **Partial, narrowly wired** | The wired path detects deltas in a few issuer-reported metrics, for companies already under thesis or explicitly listed, and never promotes anything because no materiality rule exists. Open-world capture works on supplied issuer documents but is not wired. |
| 2. Trace who captures the value | **Missing** | No component owns it. The only specified mechanism (§45 cross-company graph) is unauthorized. The open-world producer is forbidden to say who benefits, and every research record requires a company already chosen by a person. |
| 3. Estimate financial consequences | **Mostly missing** | `FINANCIAL_TRANSMISSION` has no producer anywhere. Scenarios are human-typed ranges without units, basis or provenance. The per-share bridge is approved in `methodology_v2.5` P2 but gated, and its inputs are not ingested. |
| 4. Compare against market expectations | **Built, but blocked** | The reverse DCF exists and is honest about identification, but implied-versus-underwritten comparability depends on three open owner decisions (Q2/K12, Q4/K10, Q5/K11). No committed record on `master` solves it against a real market price. Analyst consensus is absent by design. |

**Answer to the owner's question.** Candidates do **not** currently emerge from economic movements. In the code that runs, they come from three places: deltas in issuer-filed metrics for companies already covered; open-world leads extracted from issuer documents that a person supplies; and a person's choice of `company_id`. No code path takes an economic movement and produces candidate beneficiaries, and nothing records the beneficiaries a person considered but did not choose.

**No new engine or graph is needed to start closing this.** The gaps are four:
- a missing, human-owned **value-capture record** (step 2);
- a missing **transmission link** from causal mechanism to underwriting assumption (step 3);
- three unresolved **comparability decisions** (step 4);
- the **source and universe scope** of discovery (step 1).

The smallest justified next slice (§11) is a documentation-only design of a **preregistered, human-assisted dossier exercise** that uses only existing artifacts. It would show exactly which information those artifacts lose before any schema is proposed.

**Principal gaps** (detail in §5):

| # | Gap | Where |
|---|---|---|
| G1 | Observations reach the system only from issuer XBRL (six concept families) and documents a caller supplies; nothing ingests industry, government, trade or customer-side data; the default universe is thesis-covered companies | Step 1 |
| G2 | No production materiality rule (`NEEDS_RESEARCH` → `PENDING` by default), and `FINANCIAL_TRANSMISSION` is never assessed, so discovery cannot tell more activity from more value | Steps 1, 3 |
| G3 | Nowhere to record value-capture hypotheses: exposure versus benefit versus retained value, losers and offsets, unidentified beneficiaries, and candidates not chosen | Step 2 |
| G4 | No link from a causal mechanism to the assumption it moves; scenario ranges carry no unit, period, accounting basis or citation; capex, working capital, SBC, buybacks and dividends are not ingested | Step 3 |
| G5 | Comparison basis unresolved (K10–K12); a conditional scalar with no sensitivity run can be treated as a meaningful expectation; no expectation surface; the flat-margin model cannot express transitional theses; repricing not wired | Step 4 |
| G6 | Evidence-independence lineage exists but no causal or synthesis consumer applies it | Steps 2, 3 |
| G7 | Discovery recall against later-important developments has never been measured; open-world recall was below a plain baseline on both real corpora | Step 1 |

---

## 1. Scope, sources and method

**Read in full or in the relevant part:**
- `docs/ENGINE_SPEC.md`, complete.
- `docs/IMPLEMENTATION_PLAN.md` §10.1–§10.9, plus §1–§9 for context.
- Discovery designs and evidence: `DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md`; `OPEN_WORLD_DISCOVERY_V1_DESIGN.md`; `OPEN_WORLD_DISCOVERY_EVALUATION_DESIGN.md`; `OPEN_WORLD_DISCOVERY_REAL_CORPUS_DESIGN.md` (opening); `OPEN_WORLD_DISCOVERY_CORPUS_V1_COMPARISON_RESULTS.md`; `OPEN_WORLD_DISCOVERY_CORPUS_V1_REPLICATION_1_RESULTS.md`; `OPEN_WORLD_DISCOVERY_RECALL_FAILURE_ANALYSIS.md` (method and conclusions); the preregistration's universe section.
- Operational records: `OPERATIONAL_V1_FREEZE.md`; `OPERATIONAL_V1_COMPLETION_REVIEW.md` (Parts 1–2); `OPERATIONAL_V1_LIVE_DISCOVERY_001.md`; `OPERATIONAL_V1_LIVE_RUN_001_VTGN.md`; `EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md`.
- Checkpoints and designs: `PHASE_2_CHECKPOINT.md`; `PHASE_9_THESIS_OBJECT_DESIGN.md` (field mapping).
- Approvals and decisions: `METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md` (decisions, P1, P2, K1–K12); `QUALITY_FIRST_ALLOCATION_AUDIT_AND_PLAN.md` §3; `S0_DECISION_REQUEST.md` §0, §2–§5; `S0_NET_DEBT_N2_IMPLEMENTATION.md` §7; `METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md`; `METHOD_CHANGE_RFC_COMPRESSED_CORE_ARCHITECTURE_ADOPTION.md` (header).
- Architecture: `ARCHITECTURE_V2_4_RECONCILIATION.md` §G–§H; `data_model.md` §6–§7; `docs/rfcs/ARCHITECTURE_REVISION_RFC_V2_4_COMPRESSED_CORE.md` §12–§13 (design history, not adopted).

**Code inspected, with real callers traced:**
- `orchestration/` (the production entry points);
- `change_discovery/`;
- `point_in_time/market_data.py`;
- `research/` (bridge, claims, causal, expectations, alternative hypotheses, validation, survival, document-derived facts);
- `open_world_discovery/`;
- `expectations/`;
- `repricing/`;
- `underwriting/`;
- `forecasts/mispricing.py` and `forecasts/validated_asymmetry.py`;
- `thesis/`;
- `thesis_watch/` (daily brief, research queue);
- `evaluation/` (runner, benchmarks, materiality provenance);
- the committed diagnostics under `diagnostics/`.

**Not read, by instruction:**
- held-out VALIDATION or reserve evidence;
- Corpus V2 targets or data (PR #12, and `data/corpus_v2_*`, of which only directory names were listed);
- documents existing only on unmerged branches. One such file is cited by a status record; its absence from `master` is reported in §7, and its content was not read.

**Method.** Each step is assessed on four separate questions:

| Term | Meaning in this review |
|---|---|
| **Specified** | Described in `ENGINE_SPEC.md`, or in an approved RFC (noted when not yet canonical) |
| **Implemented** | Code exists on `master` |
| **Wired** | A production entry point (`assemble_daily_engine_inputs` → `run_daily_engine`) calls it. "Callable only" means no production caller exists. |
| **Demonstrated** | Executed on real, non-fixture data in a record committed to `master` |

Counts quoted below were computed from the code or read from the cited committed record. The synthetic Example C (§8.3) was computed with the unmodified production `ReverseDCFEngine`.

---

## 2. Baseline and N2 status (verified, not reopened)

- `origin/master` = `539274f` (merge of #36, docs). It sits on `a665e85` (merge of #35, tree `3016bfb`, the tested N2 tree) and `f92f09e` (merge of #34). This matches `IMPLEMENTATION_PLAN.md` §10.9.
- The full suite on this branch's base: **2,775 tests, all passing** (`PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests -t .`, run for this review).
- Open PRs: #20 (v2.5 canonicalization, draft) and #12 (Corpus V2 -004, draft). Neither is touched.
- Standing state, unchanged by this review:
  - outputs are `SHADOW_ONLY`, and the S0 gate is not passed;
  - Q1 is closed (Option D); Q2–Q6 and the remaining Q7 items are open;
  - TTM comparison and valuation are disabled;
  - v2.5 is approved but inactive; S0c, S0d and S1–S8 are gated;
  - legacy stores are unmigrated; optional schemas and citation collapsing are unauthorized.

---

## 3. Coverage table

Legend:
- **Specified:** `Spec` = `ENGINE_SPEC.md`; `v2.5` = approved RFC, not canonical (PR #20 draft), gated; `Design` = a design document only, not in `ENGINE_SPEC.md`.
- **Wired:** `Daily` = `run_daily_engine` path; `Callable` = no production caller; `Eval` = evaluation harness only.
- **Demonstrated:** `Real` = real data in a committed record; `Synth` = tests or synthetic only.

### 3.1 Step 1 — find economically meaningful changes

| Capability | Specified | Implemented | Wired | Demonstrated | Authorization | Code |
|---|---|---|---|---|---|---|
| Company-metric delta with comparable baseline | Spec §6, §17–§20 | Yes | Daily | Real: comparability and magnitude for revenue and diluted shares on #24's 13 DEVELOPMENT issuers (plan §10.7). The diagnostic fixes the family to `DEMAND` and supplies no materiality rule. | Shipped (Phase 2) | `change_discovery/discovery_engine.py:400`, `:770-772`; `diagnostics/annual_period_52_53_week/stage1_comparison.py:43`, `:172-179` |
| Materiality gate, five separate dimensions | Spec §21 | Partial: magnitude, direction, a trend-pattern "persistence", novelty and evidence tier are computed; `FINANCIAL_TRANSMISSION` is not assessed | Daily, with `materiality_rule=None` → `NEEDS_RESEARCH` → `PENDING` | Only with an evaluation-only 10% relative-magnitude convention | No production rule approved (§77; plan ambiguity #2) | `change_discovery/materiality.py:1-16`, `:89`; `discovery_engine.py:798`, `:967-971`; `orchestration/daily_engine.py:796`; `evaluation/materiality_provenance.py:1-20` |
| Issuer metric producers | Spec §9, §17 | Partial: 4 of §17's 20 named metrics by XBRL (revenue, share count, debt, cash) plus `NET_DEBT` as DERIVED | Daily | Real: XBRL ingestion on 13 DEVELOPMENT issuers | Shipped (`a40728a`; S0b; N2) | `point_in_time/market_data.py:247-283` |
| Document-derived numeric developments | Spec §17–§18 | Partial: a closed allowlist of 7 types (`ORDERS`, `BACKLOG`, `COMPARABLE_SALES`, `GUIDANCE`, `CAPACITY`, `PRICING`, `CAPITAL_ALLOCATION_ACTION`), with verbatim-quote checks | Daily, but only with a caller-injected LLM function | Synth (9-case corpus, all `SYNTHETIC_OR_FIXTURE_DERIVED`) | Shipped (PR #2; no separate design record) | `research/document_derived_facts.py:156-165`; `orchestration/daily_input_acquisition.py:623`, `:900-909` |
| Open-world state inception, beneficiary unknown | Design (OWD V1); not in Spec | Yes, capture-only; `company_id` optional | Eval (harness only) | Real: Corpus V1 (20 releases) and Live Discovery 001 (50 8-K documents), scripted outside production code | Shipped as a design-doc feature; promotion (Slice C) and propagation (Slice D) unapproved | `open_world_discovery/lead.py:132-136`; `state_inception.py:106-113`; `evaluation.py` |
| Discovery universe | Spec §4A ("across the investable universe"), §8 | `UniverseSnapshot` schema exists but is unpopulated. The default acquisition universe is thesis-covered companies, or a caller-listed set. | Daily | n/a | Owner-approved universe rule; see the tension K-1 in §7 | `orchestration/daily_input_acquisition.py:286-321` |
| Non-issuer economic sources (industry, government, trade, customer-side) | Spec §9 tiers 3–4, §17 | No producer. Two of these source types already have evidence tiers. | No | None | S0c (data sources) planned, not authorized, and not scoped for economic data | `change_discovery/materiality.py:43-55` |
| Economic change kept separate from price | Spec §4A/§4B, §7 | Yes: Change Discovery imports no price module | — | — | — | `discovery_engine.py:70-124` |
| Recall audit (§55) and miss attribution | Spec §55; OWD evaluation §11 | Partial: audit sampling and the `MissAttributionRecord` type exist | Eval | None: no `MissAttributionRecord` produced; Layer B never evaluated | Shipped (sampling only) | `research_timing/`; `open_world_discovery/evaluation.py` |

### 3.2 Step 2 — trace who captures the value

| Capability | Specified | Implemented | Wired | Demonstrated | Authorization | Code |
|---|---|---|---|---|---|---|
| Cross-company propagation; second-order candidates | Spec §45; Phase 13 | No | No | None | **Unauthorized** (§82.10); blocked on ambiguity #18 plus its own RFC | — |
| Per-company causal chain with evidence, counterevidence, confidence and falsifier | Spec §26–§27, §33.2 | Yes; one `company_id` is required | Callable | Real: one company (VTGN, 2 edges) | Shipped (Phase 5) | `research/causal.py:166-230`, `:308-343`; `causal_analyst.py:550` |
| Discovery → research hand-off | Design (bridge V1) | Yes; the person supplies `company_id`, and lead provenance is kept on claims | Callable (no production caller) | Real: VTGN, scripted | Shipped (`a7e199a`) | `research/discovery_bridge.py:74`, `:158`, `:195`; `research/claims.py:126` |
| Exposure → benefit → retained value; bargaining power, bottleneck, pass-through, competition, substitution, contract terms, reinvestment | Implicit only (§26 persistence and driver links; §81.10 relationship economics) | No structure. Free text in `CausalEdge.relationship` and node names; free-text fields on `ValidatorRelationship`. | — | None | No methodology approved. v2.5 `QualityAssessment` (company-level durability, gated S1) is adjacent, not equivalent. | `research/validation.py:238-254`; RFC v2.5 P1 |
| Unidentified beneficiaries and unsupported propagation, kept as explicit hypotheses | Not specified. OWD V1 §5 and §9 removed `candidate_exposed_entities` and deferred propagation. | No. Only free-text `CausalAnalysis.unknowns`. `OpenResearchItem`, `AlternativeHypothesis` and `CausalAnalysis` all require a `company_id`. | — | None | Would be new schema and methodology (RFC) | `thesis_watch/daily_brief.py:102-113`; `research/alternative_hypothesis.py:109`; `research/causal.py:318` |
| Losers and offsets | Spec §45 edge types (unauthorized) | Company-level only (adversarial challenges, alternative hypotheses); no cross-party accounting | Callable | None | — | `research/adversarial*.py`; `research/alternative_hypothesis*.py` |
| Evidence independence for causal links | Spec §81.5 | Lineage implemented; consumed by validation only | Callable | Synth | Shipped (V2.2) | `point_in_time/evidence_lineage.py`; `research/validation.py:405-450`; test `test_derivative_evidence_cannot_silently_become_multiple_independent_confirmations` |
| Shared drivers across beneficiaries | Spec §44 (DERIVED half) | No | No | None | Unauthorized (§82.10) | — |

### 3.3 Step 3 — estimate financial consequences

| Capability | Specified | Implemented | Wired | Demonstrated | Authorization | Code |
|---|---|---|---|---|---|---|
| Financial transmission (change → operating driver → financials) | Spec §21, §26, §39, §61 | **No producer anywhere** (deferred in `PHASE_2_CHECKPOINT.md` §4 item 9 and `PHASE_9_THESIS_OBJECT_DESIGN.md` §9); `CausalAnalysis.financial_consequences` is free text | — | None | — | `research/causal.py:329` |
| Bull, base and bear scenarios with ranges | Spec §36, §81.9 | Yes, human-authored. Ranges are optional and carry no unit, period, basis or citation; `capital_needs` is free text. | Callable (human) | Real: VTGN, with every range honestly `None` | Shipped (Phase 8) | `underwriting/scenarios.py:83-118`; `completeness.py` |
| Per-share bridge: capex, working capital, SBC, buybacks, dividends, net-debt path, dilution, IRR | v2.5 P2 (D4, K5, K6) | No. Inputs not ingested (OCF, capex, SBC, buybacks, dividends; S0d not authorized). | — | None | **Approved, gated** (S2; S0 gate; K10–K12) | RFC v2.5 P2; audit §3.4 |
| Survival and reality gate | Spec §35.1 | Yes; deterministic runway arithmetic from cited facts | Callable | Real: VTGN (`UNKNOWN`) | Shipped | `research/survival.py:97-112` |
| Validation kept separate from attractiveness | Spec §81.10 | Yes; economics fields are free text | Callable | Real: VTGN (0 relationships) | Shipped | `research/validation.py:238-254` |
| Payoff asymmetry | Spec §35 | Qualitative judgment, with an evidentiary floor | Callable | Real: VTGN (`INDETERMINATE`) | Shipped | `underwriting/payoff.py:1-45` |
| Timing and persistence | Spec §81.13 | Partial: horizons on branches and theses; `persistence_hypothesis` is a three-point direction pattern; economic persistence is free text | Callable | — | Shipped | `discovery_engine.py:920-934`; `thesis/thesis_version.py:156-161` |
| Thesis `financial_transmission` field | Spec §39 | No | — | — | Deferred (Phase 9 design §9) | `thesis/thesis_version.py:141-166` |

### 3.4 Step 4 — compare against market expectations

| Capability | Specified | Implemented | Wired | Demonstrated | Authorization | Code |
|---|---|---|---|---|---|---|
| Reverse DCF: solve one of growth, margin or terminal growth, holding two fixed | Spec §24–§25 | Yes; one coherent accounting-period snapshot; `UNADJUSTED` price only | Callable (diagnostics and tests) | Input coherence only on #24 DEVELOPMENT data, with a placeholder price of 100.0 and fixed assumptions (fresh stores: 19 `CONFLICTING` / 220 `INSUFFICIENT` / 8 `SOLVED`, all 8 MCD). No real-price solve is committed. | Shipped (Phase 4, S0b, N2) | `expectations/reverse_dcf.py:11-28`, `:1643`; `diagnostics/s0_net_debt_blockers/implementation_comparison.py:83-89` |
| Identifiability; underidentified surfaces; alternative models | Spec §81.6 | Partial: statuses exist. `UNDERIDENTIFIED` needs a caller threshold, which no methodology sets. No surface and no alternative model. | Callable | Synth | Shipped (status); threshold undecided | `expectations/identifiability.py:67-80`, `:136`; test `test_no_threshold_means_the_comparison_is_never_attempted` |
| Other reverse methods (TAM, clinical probability, capacity, subscriber/ARPU, commodity) | Spec §24 | No | — | — | — | — |
| Consensus, distinct from market expectations | Spec §2, §25, §81.16 | No. `ValuationConsensusStatus` has one member, `NOT_YET_ASSESSED`; consensus fields are `None` by invariant. | — | — | No source authorized | `repricing/enums.py:95-104`; `expectations/expectations_gap.py:160-164` |
| Immediate repricing | Spec §22 (run before expensive research) | Returns and excess returns; classification needs a caller rule (`UNKNOWN` by default) | Eval (Benchmark B) | Benchmark B harness | Shipped (Phase 3) | `repricing/classification.py`; `evaluation/benchmark_b.py:164` |
| Long-term rerating | Spec §23 | Price-return side only | Callable | — | Shipped | `repricing/long_term_rerating.py:1-9` |
| Interpretation and mispricing state | Spec §33.3; VA RFC §10 | Yes: the state is `APPEARS_MISPRICED` exactly when an LLM-authored `potential_mismatch_note` exists | Callable | Real: VTGN, blocked (no gap) | Shipped | `research/expectations.py:131-162`; `forecasts/mispricing.py:54-76` |
| Implied versus underwritten, on one date, horizon and accounting basis | v2.5 P2 ("Implied vs underwritten"); K10–K12 | No | — | — | **Approved, gated**; Q2, Q4 and Q5 open | `S0_DECISION_REQUEST.md` §2, §4, §5 |
| Mispricing workflow B (no fresh change) | Spec §4B, §7; Phase 12 | No (deliberately deferred) | — | — | Not authorized | — |

---

## 4. Current handoffs and proposed additions

```text
legend   ══ wired in run_daily_engine    ── callable, no production caller
         ·· human step                   [A]/[B] proposal (needs authorization)
         {v2.5} approved, gated

 SEC XBRL, 6 concept families ══► MetricObservation ══► ChangeDiscoveryEngine ══► ChangeCandidate
 (universe: thesis-covered or caller-listed)              no rule ⇒ PENDING; a PROMOTED one ══► Thesis Watch ══► brief
 caller-ingested issuer documents ══► 7 allowlisted doc-derived types (injected LLM fn) ══┘
 caller-ingested documents ── extract_state_inception_leads ──► OpenWorldDiscoveryLead (company_id optional)
                                                                        │
 1 FIND ─────────────────────────────────────────────────────────────────┤
                  ·· a person picks one company_id (alternatives unrecorded) ··
 2 TRACE    discovery_bridge ──► ResearchClaim ──► CausalAnalysis (one company; unknowns as text)
            [A] value-capture hypotheses per change: parties (named or not), roles, determinants, status
 3 ESTIMATE ·· ScenarioSet (ranges, no unit/basis) ──► Payoff (qualitative) ──► ThesisVersion
            [B] transmission link: causal edge ──► the assumption it moves   {v2.5} P2 per-share bridge
 4 COMPARE  ReverseDCFEngine ──► ExpectationsGap ──► ExpectationsInterpretation (LLM note) ──► MispricingState
            no consensus · repricing in evaluation only · implied-vs-underwritten waits on Q2/Q4/Q5
```

Proposals A and B are described in §12. Neither is proposed for implementation now; §11 recommends gathering evidence first.

---

## 5. Step-by-step findings

### 5.1 Step 1 — find economically meaningful changes

| Attribute | Current state |
|---|---|
| **Inputs** | Wired: XBRL company-concept facts for caller-supplied `company_id → CIK` pairs inside the universe; documents a caller has already ingested, processed only through an injected LLM function. Not wired: open-world extraction; prices. |
| **Outputs** | `MetricObservation` (FACT; `NET_DEBT` DERIVED); `DocumentDerivedMetricFact` with grounding `ResearchClaim`s; `ChangeCandidate` (`PROMOTED`, `REJECTED` or `PENDING`); `RejectionRecord` (genuine negatives only); `OpenWorldDiscoveryLead` (capture-only). |
| **Evidence requirements** | FACT observations cite a real `SourceDocument`. Doc-derived values need a verbatim quote. Comparison needs a comparable baseline. The evidence tier is the weakest source's. A lead needs at least one `EvidenceReference`. |
| **Point-in-time semantics** | Change Discovery reads metric history under `RESEARCH_AS_OF(as_of)` (`discovery_engine.py:400`) and selects thesis heads for Thesis Watch under `OPERATIONAL_REPLAY_AS_OF` (`:1025`), as designed. Novelty and rejection memory use a strict `evaluation_as_of < as_of`. XBRL fetches return current state and are gated at read time through filing-acceptance timestamps. Leads carry `publicly_available_at`, `ingested_at` and `recorded_at` but have no as-of query (`add`/`get` only). There is no §81.4 availability envelope for metric observations (plan §10.6). |
| **Components** | `point_in_time/market_data.py`, `research/document_derived_facts.py`, `change_discovery/`, `open_world_discovery/`, `orchestration/` |
| **Real execution path** | `assemble_daily_engine_inputs` (`daily_input_acquisition.py:839`) → `assemble_universe` (`:286`) → `acquire_structured_metrics` (`:352`) and `acquire_document_derived_change_evidence` (`:623`) → `change_discovery_requests_from_new_observations` (`:447`) → `run_daily_engine` (`daily_engine.py:783`) → `ChangeDiscoveryEngine.evaluate` (`:631-692`) → Thesis Watch (a `PROMOTED` candidate only) → `build_daily_attention_brief`. Callers: the evaluation runner and tests. No scheduler; `SHADOW_ONLY`. Open-world runs so far were scripted outside production code. |
| **Failure states** | `NOT_COMPARABLE` / `INSUFFICIENT_EVIDENCE` / `CONFLICTING_EVIDENCE`; `NEEDS_RESEARCH` → `PENDING`; data-health gate; `AmbiguousRevisionError` aborts the whole run; unmapped metric ids reported; `UNSUPPORTED_NO_EXTRACTION_FN`; doc-derived rejection reasons; malformed leads dropped per item. |
| **Authorization** | Phase 2 shipped. No production materiality rule. Universe rule owner-approved. Open-world promotion and propagation unapproved. Daily path `SHADOW_ONLY`. |

**Four kinds of "change" — what the engine can represent:**

| Kind | Example shape | Representation | Downstream path |
|---|---|---|---|
| Known company, known metric delta | revenue +12% versus the comparable prior period | `ChangeCandidate` | Thesis Watch, only for a `PROMOTED` candidate whose metric or family matches an open thesis (§46.1). Production never promotes. |
| Unmodeled state at the disclosing company | an issuer announces a spin-off | `OpenWorldDiscoveryLead`, issuer-scoped | A person nominates the company, then the bridge |
| Unmodeled state, beneficiaries unknown | a rule that creates a qualification bottleneck | `OpenWorldDiscoveryLead` with `company_id=None` | A person must pick one company; nothing records the hypothesis set |
| Economic movement outside any issuer's disclosure | an industry capacity statistic | Only as a lead, and only if a person ingests the source document | Same as above; no producer exists |

Every lead in the committed real runs describes the disclosing issuer's own state or relationships (Corpus V1 Replication 1 §5.1; Live Discovery 001 §5; VTGN §2). No recorded run traces a lead to a beneficiary other than the issuer. The third and fourth rows are therefore representable but **not demonstrated**.

**Driver coverage** (the families exist; observation of them mostly does not):

| Driver | `ChangeFamily` members | Metric producer today | Non-issuer evidence that would be needed (none ingested) |
|---|---|---|---|
| Demand | `DEMAND`, `ORDERS`, `BOOKINGS`, `BACKLOG` | Revenue (XBRL; family mapped by the caller); orders, backlog and comparable sales (doc-derived, injected LLM) | Industry volumes, government statistics, customer disclosures |
| Supply and resource constraints | `SUPPLY_CONSTRAINT`, `SCARCITY`, `PRODUCTION` | None | Commodity and trade data, supplier disclosures |
| Technology | `AI_PRODUCTIVITY`, `PRODUCT_LAUNCH` | None | Product and developer documentation (OWD V1 §12 notes these source types are absent) |
| Regulation | `REGULATORY`, `CLINICAL`, `QUALIFICATION` | None | Government registers and dockets (§9 tiers 3–4) |
| Pricing | `PRICING` | Doc-derived only | Price indices, contract registries |
| Capacity | `CAPACITY`, `UTILIZATION` | Capacity, doc-derived only | Industry capacity data |
| Distribution | `DISTRIBUTION` | None | — |
| Customer behavior | `CUSTOMER_ADOPTION`, `CUSTOMER_CHURN`, `REVENUE_MIX` | None | Usage and adoption data |

`ChangeFamily` has 29 members in code (`change_discovery/enums.py:16`), matching §18's 29 examples. Of §17's 20 named state metrics:
- 4 have an XBRL producer: revenue, share count, debt, cash;
- 5 have a doc-derived type that needs an injected LLM: orders, backlog, capacity, pricing, guidance;
- 11 have no producer: gross margin, operating margin, FCF, bookings, utilization, customers, retention, product mix, capital spending, clinical milestones, regulatory status.

Margins, FCF and capital spending are among the 11, so a change in unit economics is invisible to Change Discovery.

**Source coverage and how observations arrive.** Nothing is scanned. A caller supplies the CIK map, the documents and every LLM function:
- Outside the Corpus V2 evaluation extractor (`evaluation/corpus_v2/provider.py`, evaluation only), no production module calls an LLM. Every semantic role takes a caller-injected function (`daily_input_acquisition.py:35`).
- Price producers exist (`market_data.py:1539`, `:1651`, `:1695`). Only tests and Benchmark B use them.

**Supplied versus discovered.** "Discovered" has been shown only as *extraction from supplied documents*:
- Live Discovery 001 drew 50 8-K filers at random by hash, ran open-world extraction, and then **a person** nominated five candidates.
- Recall was measured only against a plain-LLM baseline on fixed corpora. Both times the structured process had higher precision and lower recall:
  - Replication 1: 30 structured observations, all supported; 89 baseline observations; 23 genuinely new baseline-only items.
  - Live Discovery 001: 8 engine-only versus 14 baseline-only findings; 12 documents where only the baseline found something.
- The recall-failure analysis found that 14 of the 23 misses were representable with the existing `ChangeFamily` vocabulary. They were metric-coverage gaps, not open-world gaps.
- No run has measured whether surfaced or missed developments **later proved material** (Layer B), and no `MissAttributionRecord` exists.

**Economic change versus price.** This separation holds:
- Change Discovery imports no price or repricing module (`discovery_engine.py:70-124`).
- The mispricing workflow (§4B, §7, Phase 12) is not built, deliberately.
- This review proposes nothing that merges the two.

**Materiality.** With no rule, production reports `NEEDS_RESEARCH` → `PENDING` (`discovery_engine.py:798`, `:967-971`; test `test_no_rule_supplied_defaults_to_needs_research_and_pending_not_rejected`). So the production path never promotes, and Thesis Watch is never triggered by a discovered change. The DEVELOPMENT evaluations use a 10% relative-magnitude convention (`evaluation/materiality_provenance.py`). It is explicitly not canonical, and it is exactly the "large percentage change ⇒ material" pattern §21 warns against. `FINANCIAL_TRANSMISSION` is never assessed (`materiality.py:5-8`).

### 5.2 Step 2 — trace who captures the value

| Attribute | Current state |
|---|---|
| **Inputs** | A `ChangeCandidate` or `OpenWorldDiscoveryLead`; a person-supplied `company_id`; only the `SourceDocument`s named on the discovery object |
| **Outputs** | `ResearchClaim`s (with `change_candidate_id` or `open_world_discovery_lead_id`); one `CausalAnalysis` per company; `ValidatorRelationship`, `SurvivalAssessment`, `AdversarialChallenge`, `AlternativeHypothesis` (company-level) and `ResearchSynthesis` |
| **Evidence requirements** | Every `CausalEdge` cites at least one claim and has a confidence and a falsifier; counterevidence must be assessed. An unsupported edge is dropped into `unknowns` (`causal_analyst.py:550`). |
| **Point-in-time semantics** | The bridge implements `RESEARCH_AS_OF` only: `as_of ≥ lead.publicly_available_at`, or `≥ candidate.evaluation_as_of` (`discovery_bridge.py:121`, `:195`). The extractor and causal analyst reject evidence not yet public. Nothing checks `recorded_at`, so operational replay of *when a person nominated a beneficiary* rests on the downstream records' own `recorded_at`. |
| **Components** | `research/discovery_bridge.py`, `evidence_extractor.py`, `causal_analyst.py`, `validation_analyst.py`, `survival_analyst.py`, `adversarial_analyst.py`, `alternative_hypothesis_analyst.py`, `research_synthesizer.py` |
| **Real execution path** | None in production. A person or script calls the bridge and each role (the VTGN run; tests). |
| **Failure states** | `DiscoveryBridgeValidationError` (missing `company_id`, PIT); `ProvenanceError`; `CausalAnalysisValidationError`; rejected items preserved; `UNKNOWN` states |
| **Authorization** | Phase 5 and the bridge are shipped. §45 is unauthorized. No value-capture methodology is approved. |

**No component owns value capture:**

| Component | Why it cannot do this today |
|---|---|
| Open-world producer | Its question forbids "who benefits" (`state_inception.py:106-113`). OWD V1 §5 and §9 removed exposed-entity and propagation fields because nothing would have populated them. |
| Causal Analyst | It explains *one observed change at one company*. It requires `company_id` (`causal.py:318`). Its nodes and relationships are free text, and it has no roles such as exposed, beneficiary, loser or offset. |
| Alternative hypotheses; research queue | Company-level; `company_id` required (`alternative_hypothesis.py:109`; `daily_brief.py:102-113`) |
| External validation | Verifies reality, not attractiveness (§81.10). Its economics fields (`pricing_and_margin_economics`, `capex_or_working_capital_burden`, `termination_rights`, `exclusivity`, `customer_concentration`) are free text on a validator relationship (`validation.py:238-254`). |
| v2.5 `QualityAssessment` (gated) | Company-level, static durability mechanisms (pricing, switching costs, network effects, scale, contracted revenue). It does not assess how much of one *specific* change a company keeps. |
| §45 graph | Unauthorized, and blocked on the FACT-versus-INFERENCE question for `company_relationships` (ambiguity #18) |

**What is lost in the human-assisted path.** A person who reasons "the rule creates a bottleneck; the certified supplier gains until a second source qualifies; equipment makers pay; installers get activity but little margin" can record it only one company at a time. The rest is lost:
- the cross-party structure (who pays for whose gain);
- unidentified parties ("an unnamed second supplier");
- the status of each hop (supported, hypothesis, unknown, contradicted);
- **every candidate considered but not nominated.**

Only one link survives: claims extracted for different nominated companies share the same `open_world_discovery_lead_id`.

The last loss also defeats the §55 missed-opportunity audit and any check for hindsight nomination.

**Correlated evidence.** The lineage layer can tell that a press release and its wire copy are one evidence family. The causal analyst nonetheless stores the edge with whatever confidence the model asserted, with the rationale "Two corroborating reports". No production consumer applies lineage to causal edges or to synthesis (test `test_derivative_evidence_cannot_silently_become_multiple_independent_confirmations`).

### 5.3 Step 3 — estimate financial consequences

| Attribute | Current state |
|---|---|
| **Inputs** | `CausalAnalysis` (with free-text `financial_consequences`); optional reference class and expectations interpretation; a person's assumptions |
| **Outputs** | `ScenarioSet` (three branches), `ScenarioCompletenessAssessment`, `PayoffAssessment` (qualitative), `Forecast`s and `ExpectedEvent`s, `ThesisVersion` (horizons, invalidation conditions), `SurvivalAssessment` |
| **Evidence requirements** | Branches need non-empty assumptions and conditions. Numeric ranges need no citation. A determinate payoff needs all three valuation ranges plus a completeness assessment. Survival dimensions cite claims. |
| **Point-in-time semantics** | Dependency-ordering checks (`require_dependent_not_before_dependency`) on every referenced record; `as_of_time` on each record |
| **Components** | `underwriting/`, `forecasts/`, `thesis/`, `research/survival.py`, `reference_class/`, `inside_outside_view/` |
| **Real execution path** | A person authors the scenarios. There is no Scenario Builder, by design (`OPERATIONAL_V1_FREEZE.md` §5). |
| **Failure states** | `INDETERMINATE_INSUFFICIENT_EVIDENCE`; survival `UNKNOWN`; validated-asymmetry classification refused (for example `SURVIVAL_UNKNOWN`) |
| **Authorization** | Phases 8 and 9 shipped. v2.5 P2 is approved but gated (S2, behind the S0 gate and K10–K12). S0d ingestion is not authorized. |

**Findings:**
- **Financial transmission has no producer.** §21, §26, §39 and §61 all name it; Phase 2 and Phase 9 both deferred it because nothing upstream produced it. Nothing links a causal edge to the revenue, margin, capex, working-capital, financing or dilution assumption it is supposed to move.
- **Scenario numbers lack meaning conventions.**
  - `revenue_range`, `margin_range`, `fcf_range` and `valuation_range` (`scenarios.py:109-115`) carry no unit, period, accounting basis or per-share-versus-aggregate convention, and no citation.
  - `capital_needs` is text.
  - A person can therefore type precise-looking ranges with no data behind them. That falls short of the owner's requirement that missing inputs produce an incomplete assessment.
  - v2.5 P2 requires "explicit, cited and versioned" assumptions per branch and horizon, plus the per-year cash-flow identity, but it is gated, and its inputs are not ingested.
- **Persistence is two different things.** `ChangeCandidate.persistence_hypothesis` (`CONTINUING_TREND` / `REVERSAL` / `UNKNOWN`) is a backward-looking three-point direction pattern (`discovery_engine.py:920-934`). Economic persistence — structural versus transitional — exists only as free text (`CausalAnalysis.persistence`) and as branch horizons.
- **Kept intact:** survival and reality checks, required falsifiers on every causal edge, preserved counterevidence, invalidation conditions on theses, and the separation of validation from attractiveness.
- **Accounting basis is unresolved, and this review leaves it so:**

| Item | Open question | Record |
|---|---|---|
| K10 | Is `fcf_margin` unlevered (FCFF) with an enterprise rate? Stored gaps carry no basis. | Q4 (`S0_DECISION_REQUEST.md` §4) |
| K11 | One SBC treatment for both models; what "material" means | Q5 (§5) |
| K12 | The weighted-average share denominator; rules before any threshold | Q2 (§2) |
| TTM | Construction shipped; consumption disabled | Q3 (§3) |

**Deterministic versus semantic:**

| Deterministic in code | Semantic (LLM or person), recorded as inference or judgment |
|---|---|
| Comparability, magnitude, trend pattern, novelty, evidence tier | Materiality decision (no approved rule) |
| Reverse-DCF arithmetic, snapshot coherence, refusal statuses, sensitivity points | Model applicability; the "mismatch" note; `reflected_in_price` |
| Survival runway arithmetic from cited facts | Causal edges, value capture, persistence |
| PIT checks; evidence-reference validation; payoff evidentiary floor | Scenario assumptions and probabilities; payoff judgment |

### 5.4 Step 4 — compare against market expectations

| Attribute | Current state |
|---|---|
| **Inputs** | `REVENUE`, `NET_DEBT` and `DILUTED_SHARES_OUTSTANDING` at one exact period-end anchor; an `UNADJUSTED` price; caller assumptions (target variable, bounds, discount rate, years, two fixed values, applicability, optional threshold and perturbations) |
| **Outputs** | `ExpectationsGap` (status, one implied scalar, sensitivity points, identifiability, freshness metadata); `ExpectationsInterpretation`; `ExpectationsMap`; `AlternativeHypothesis.reflected_in_price`; `MispricingState`. Separately, `EventRepricing` and `LongTermRerating`. |
| **Evidence requirements** | Refusal on missing or conflicting inputs; the interpretation cannot restate numbers; a mismatch note needs business-side evidence |
| **Point-in-time semantics** | Inputs resolved under `RESEARCH_AS_OF(as_of)`; `as_of_time` is the single cutoff; price age disclosed; no availability envelope |
| **Components** | `expectations/`, `research/expectations*.py`, `research/expectations_map.py`, `forecasts/mispricing.py`, `repricing/` |
| **Real execution path** | No production caller. Diagnostics use a placeholder price; tests use synthetic data, including the response-shaped synthetic "LIVECO" (`tests/point_in_time/test_market_data_integration.py:1-15`). |
| **Failure states** | 11 `GapStatus` values; `MODEL_INAPPLICABLE`; `UNDERIDENTIFIED` (threshold-dependent); mispricing `NOT_ASSESSED`; consensus `NOT_YET_ASSESSED`; TTM refused |
| **Authorization** | Phases 3 and 4 shipped. Consensus ingestion: none. Implied-versus-underwritten comparison: gated (v2.5 P2), with Q2, Q4 and Q5 open. Workflow B: not authorized. |

**Consistent dates, horizons and bases.** The engine secures:
- one coherent accounting-period snapshot;
- an `UNADJUSTED` price at or before `as_of`;
- disclosed price age and fundamentals lag.

It does not secure:
- the *accounting basis* of the margin and discount rate (K10);
- SBC treatment (K11);
- the share denominator (K12);
- a horizon convention shared with any scenario.

Scenario ranges have no basis at all (§5.3). The committed real-data solves use a placeholder price of 100.0 and are input-coherence measurements, not market expectations (`implementation_comparison.py:83-89`). The only real-price experiment (16 companies) is on an unmerged branch; it solved 2 of 16, both with stale net debt, before S0b (audit §3.4).

**Consensus versus market expectations.** §2 states `CONSENSUS ≠ MARKET EXPECTATIONS`, and the engine has no analyst consensus at all. Its "market expectation" is a reverse-DCF scalar, conditional on two fixed assumptions. The code calls that implied view "consensus" in `AlternativeHypothesis` (`challenged_consensus_assumption`; see K-6 in §7).

**Immediate repricing versus long-term expectations.** Both exist, separately:
- §22 event returns: `RepricingEngine`, classification caller-supplied, evaluation-only wiring;
- §23 long-term rerating: price side only;
- §24–§25 reverse expectations: the expectations engine.

Nothing connects a repricing to the expectation the new price implies. §22's "run before expensive research" is not enforced on any path (K-2).

**Identification limits.** The model always fixes two of three variables, so `IDENTIFIED` is unreachable (by design). However:
- `PARTIALLY_IDENTIFIED` is returned whether or not sensitivity was run, and however large the spread, when no caller threshold is supplied.
- `treated_as_meaningful_market_expectation` is true for `PARTIALLY_IDENTIFIED` plus a person's `APPLICABLE` assertion.
- In Example C (§8.3), implied growth ranges from 5.29% to 15.15% across a 12–18% margin band and is still `PARTIALLY_IDENTIFIED`.
- §81.6's "feasible parameter combinations or expectation surface" and "alternative model results" are not produced.

**When a comparison is meaningful, underdetermined or refused:**

| Condition | Meaningful | Underdetermined | Refused |
|---|---|---|---|
| Inputs | Coherent snapshot; `UNADJUSTED` price; same `as_of` | Old fundamentals (lag disclosed; no threshold exists) | Missing or conflicting inputs; TTM snapshots |
| Model form | `APPLICABLE` asserted with a rationale, and the thesis fits a flat-margin two-stage form | The thesis is path-dependent (a transitional margin, a ramp) | `MODEL_INAPPLICABLE` (pre-revenue, binary-catalyst, banks, insurers, REITs) |
| Basis | Implied and underwritten values on one declared basis (margin definition, rate, SBC, denominator) | — | **Every real case today:** stored gaps have no basis, and K10–K12 are open |
| Identification | The conclusion holds across the scenario's own stated ranges for the fixed variables, the rate and terminal growth | The conclusion flips inside those ranges | — |
| Consensus | — | — | Any comparison against "consensus": no data exists |

**A genuine beneficiary can still be fully priced.** That state is representable: `APPEARS_PRICED_IN`, and the classifier rule "strong validation with no expectations gap cannot become validated asymmetry" (§71). But `APPEARS_MISPRICED` versus `APPEARS_PRICED_IN` is decided by whether an LLM-authored note *exists* (`mispricing.py:54-76`), not by a deterministic comparison of the underwritten scenarios with the price-implied requirement.

---

## 6. What works operationally

- **Point-in-time and provenance discipline holds end to end:**
  - backfill keeps the true historical availability (`test_backfilling_in_2026_preserves_true_2022_public_availability`);
  - the bridge and the causal analyst reject evidence not yet public;
  - every refusal state was observed working in the VTGN run.
- **Issuer metric ingestion** from SEC XBRL into coherent snapshots works on the 13 DEVELOPMENT issuers, after S0b, the 52/53-week stages and N2.
- **Open-world capture** produced schema-valid, evidence-grounded, high-precision leads on two real corpora.
- **Discovery → research → thesis → decision** ran once end to end on real evidence (VTGN), with honest `UNKNOWN`, `INDETERMINATE` and refused states. It reached the same bottom line as a one-call baseline, at far higher cost: "well over a million tokens of subagent work", against a baseline of about 43,000 tokens (VTGN §10, §13).

What does not yet work operationally:
- discovery driven by economic movement;
- materiality;
- value capture;
- transmission;
- any implied-versus-underwritten comparison on real data.

---

## 7. Conflicts between specification, status records and code

Reported, not resolved.

| # | Conflict | Sources |
|---|---|---|
| K-1 | **Tension.** The Change Discovery purpose is "across the investable universe", but the wired default universe is thesis-covered companies or a caller-listed set. The wired path therefore cannot discover a change at a company nobody already covers. | Spec §4A; `daily_input_acquisition.py:286-321` (described there as an owner-approved rule); Attention RFC item 11 |
| K-2 | Repricing must "run BEFORE expensive research" (plan §7 calls it a hard ordering constraint), but no production path runs repricing. The bridge and causal analyst accept `event_repricing=None`, and `ChangeCandidate.repricing_status` has one member, `NOT_YET_ASSESSED`. | Spec §22; plan §7; `change_discovery/enums.py:136-141`; `research/causal_analyst.py` |
| K-3 | Plan §10.2 lists Phases 2 and 9 as SHIPPED without noting that `FINANCIAL_TRANSMISSION` (§21) and thesis `financial_transmission` (§39) are unimplemented. The checkpoints record both deferrals; the status table does not. | Plan §10.2; `PHASE_2_CHECKPOINT.md` §4 item 9; `PHASE_9_THESIS_OBJECT_DESIGN.md` §9 |
| K-4 | **Tension.** §81.6 says a solver "must not manufacture a single precise expectation merely because it can find one solution". The code returns `PARTIALLY_IDENTIFIED` with no sensitivity run, or when there is no threshold, and the downstream property treats it as meaningful once a person asserts applicability. The code documents the conditional nature and deliberately refuses to invent a threshold. | Spec §81.6; `identifiability.py:67-80`; `research/expectations.py:20-27` |
| K-5 | The adopted v2.5 K5/P2 text permits "a basis-adjusted **or growth-only** implied comparison", and the K10 proposal restricts comparisons to growth. The open Q4 recommendation says "**No growth-only workaround**". | RFC v2.5 P2 and K5 (Adopted), K10 (Proposed); `S0_DECISION_REQUEST.md` §4.2 item 3 |
| K-6 | The spec says consensus ≠ market expectations, but `AlternativeHypothesis` names the market-implied view "the market's inferred consensus" (`challenged_consensus_assumption`). | Spec §2; `research/alternative_hypothesis.py:1`, `:73`, `:114` |
| K-7 | `OPERATIONAL_V1_FREEZE.md` §6 cites `docs/OPEN_WORLD_DISCOVERY_EXTRACTION_CONSISTENCY.md`, which is not on `master`. It exists only on the unmerged branch `open-world-discovery/extraction-consistency` (`c8528ec`). | Freeze §6; `git log --all` |
| K-8 | `PHASE_2_CHECKPOINT.md` §1 calls `ChangeFamily` "30-member"; code and §18 have 29. | `change_discovery/enums.py:16-51` |
| K-9 | **Dated, not wrong.** Several records say no real `MetricObservation` or `PriceObservation` producer exists; the live-data producers superseded that (plan §10.2, `a40728a`). Plan §10.2's "noted" list mentions only the freeze's Attention statement. | Freeze §7; Completion Review Parts 1–2; `EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md` §2 |
| K-10 | **Note.** Open-World Discovery is shipped (plan §10.2) without an `ENGINE_SPEC.md` section; its authority is its design documents. §45 envisions second-order candidates, while OWD V1 §9 defers propagation. These are consistent, but no single canonical text says how the two relate. | Plan §10.2; OWD V1 §2, §9; Spec §45 |

No proposal in this review adds a dependency involving `decision`, `counterfactuals` or `portfolio`. The §82.4 "in either direction" ambiguity is therefore not touched.

---

## 8. Worked examples

All three examples are **synthetic**. Names, dates and values are invented, and no historical source support is claimed. Each traces what the engine records today, where the chain stops, and what Proposals A and B (§12) would add.

### 8.1 Example A — plausible value capture through a qualification bottleneck (includes the open-world entry)

**Situation (synthetic).**
- Regulator REG publishes final rule R on 2027-03-01 (21:00 UTC). From 2028-09-01, equipment class E must use components certified to standard S.
- At publication only SUP-1 (listed) holds certification. SUP-2 (listed) expects certification in about 12 months.
- Equipment makers OEM-1 to OEM-3 (listed) buy under annual contracts. Installers are fragmented and mostly private. LEG-1 (listed) makes the legacy component.

**Step 1 — the open-world entry, shaped exactly like `OpenWorldDiscoveryLead`:**

```text
open_world_discovery_lead_id  SYNTH-A-<input_hash>-0
company_id / security_id      None / None        (no beneficiary is named, by design)
claimed_state                 "Final rule R requires equipment class E sold after 2028-09-01 to use
                               components certified to standard S."
supporting_evidence           (EvidenceReference source_id="SYNTH-REG-R-FINAL-RULE",)
publicly_available_at         2027-03-01T21:00Z ; ingested_at / recorded_at = when it was ingested
model / prompt / input_hash   as produced
```

- The lead is valid today (`lead.py:132-136`).
- No production component reads REG's register. A person had to import the document, so the lead was **supplied, not discovered**.
- Change Discovery has nothing to compare, because no metric exists.

**Step 2 — value-capture hypotheses.** A person's judgment, which has **no home in the engine** today:

| Party | Exposure | Benefit or loss hypothesis | Retention determinants | Status |
|---|---|---|---|---|
| SUP-1 | Sole certified supplier | Volume and price until SUP-2 qualifies | Bottleneck length; annual repricing versus fixed-price agreements; three concentrated buyers; capacity capex | Certification: supported (registry). Pricing power: hypothesis. Contract terms: unknown. |
| SUP-2 | Qualifying | Gains after qualification | Qualification timing | Hypothesis |
| OEM-1 to OEM-3 | Must redesign; component cost rises | Pass-through? | OEM competition; buyer power | Unknown |
| Installers | Retrofit activity rises | Activity, little retained value (see Example B) | Low barriers | Hypothesis |
| LEG-1 | Legacy product obsolete | Loser | — | Hypothesis |
| Equipment buyers | Pay more | Offset; not investable | — | — |

What the engine records today:
- For each party a person nominates: bridge (`company_id` required) → claims carrying the lead id → one `CausalAnalysis` per company.
- For SUP-1, "rule R → demand for certified components" and "sole certification → supply bottleneck" can be edges, citing the rule and the registry.
- "Bottleneck → price increases" has no evidence, so it is dropped into `unknowns` (`causal_analyst.py:550`). That is correct: unsupported propagation never becomes an edge.
- The table itself, the unidentified-party rows and any party not nominated leave **no record**.

**Step 3.** For SUP-1 the thesis is a *transitional* margin uplift:
- A `ScenarioBranch` holds one `margin_range` and one horizon, so the decay path, and the capacity capex funded before 2028-09-01, can only be described in text.
- No producer links the bottleneck edge to the margin assumption.
- Proposal B would add that link; v2.5 P2 would carry the margin path and reinvestment, but it is gated.

**Step 4.**
- A reverse DCF for SUP-1 needs coherent XBRL inputs and a price. It solves for a **flat** margin, which cannot express "elevated for 12–24 months, then reverting".
- The comparison is therefore *underdetermined*, or `MODEL_INAPPLICABLE` if a person so asserts. No alternative model exists.
- `RepricingEngine` could measure a jump in SUP-1's price on 2027-03-02, but it is not wired. §22 says such a jump raises the burden of proof.

**Outcome.** Plausible value capture can be recorded one company at a time. The cross-party reasoning, the transitional persistence and the right model form all live outside the engine. This is G3, G4 and G5 in one case.

### 8.2 Example B — more activity, little shareholder value

**Situation (synthetic).**
- A shift in customer behavior raises same-day delivery volumes. Courier COUR-1 (listed) reports FY2027 revenue 30% above FY2026 (XBRL `REVENUE`).
- Entry is easy. COUR-1's largest customer, PLAT, buys capacity in quarterly auctions.
- Driver wages rise. COUR-1 issues equity to fund vehicles.

**Step 1.** Change Discovery records:
- magnitude `+30.0` (relative percent, `discovery_engine.py:770-772`);
- direction `UP`;
- persistence `CONTINUING_TREND` if the prior year also rose (`:920-934`);
- evidence tier `HIGH` (`SEC_XBRL_FILING`).

What happens next:
- In **production** the result is `PENDING`.
- Under the **DEVELOPMENT 10% convention** it would be `MATERIAL` → `PROMOTED`, and it would trigger Thesis Watch for any open thesis grounded on the same metric or family.
- Because `FINANCIAL_TRANSMISSION` is never assessed and there is no margin, FCF or capex producer, the gate cannot see that the extra revenue is not becoming value. This is §21's warning, realized.

**Step 2.** The `CausalAnalysis` for COUR-1 holds:
- "behavior shift → volumes" and "volumes → revenue", both supported;
- "revenue → margin expansion", which is either contradicted (wage and auction claims as counterevidence) or unsupported (dropped into `unknowns`).

Around it:
- The `ValidatorRelationship` with PLAT validates reality. Its free-text economics ("quarterly auctions"; concentration) must not raise attractiveness (§81.10).
- A company-level `AlternativeHypothesis` — "growth is bought with capacity; incremental returns are below the cost of capital" — can be recorded, with `reflected_in_price=None`.
- Who captures the value is invisible: PLAT, through auction pricing, and drivers, through wages.

**Step 3.**
- Survival: `FREE_CASH_FLOW_OR_BURN`, `NEAR_TERM_FINANCING_NEED` and `DILUTION_OVERHANG` can carry cited concerns (`survival.py:97-112`).
- Scenarios: revenue up, margin flat or down, FCF negative, capital needs in text.
- Payoff: `SYMMETRIC_OR_UNFAVORABLE` only with valuation ranges and a completeness assessment; otherwise `INDETERMINATE`.
- Gated v2.5 work would add the reinvestment requirement, incremental returns and dilution (P2), and would deny `COMPETITIVE_ADVANTAGE = STRONG` without a durability mechanism (P1, D3).

**Step 4.** The reverse DCF divides by today's weighted-average diluted count and models no future dilution, so it understates what an equity-funded grower must deliver per share (K11, `S0_DECISION_REQUEST.md` §5 item 4). Until Q5 is decided, the comparison must be refused, not "adjusted by restricting to growth".

**Outcome.** The engine already has the means to *refuse* to call this attractive: survival, the validation boundary, adversarial challenge and the payoff floor. But each depends on a person writing the right semantic records. The deterministic discovery path would promote it under a magnitude-only rule.

### 8.3 Example C — a real financial improvement already reflected in expectations

**Situation (synthetic).**
- SYNTH-M is a mature company: revenue 10,000; net debt 2,000; diluted shares 500.
- Its firm-level FCF margin has been 12%. It announces a program it expects to lift that to 15%.
- The price is 50.00 before the announcement and 60.00 after (+20% on the event day).

**Assumptions** are caller-supplied, not observed: discount rate 9%, terminal growth 2.5%, 5 forecast years. Inside this synthetic model the margin *is* the model's firm-level FCF margin. For real filings the K10 basis question would remain open.

**Computed** with the unmodified production `ReverseDCFEngine` at `539274f`, using explicit overrides and nothing persisted. Each result was cross-checked by re-pricing the solved point with the engine's own equation (`reverse_dcf.py:22-28`); every check was within 0.0002 of the price.

| Price | Solved for | Held fixed | Result | Identifiability |
|---|---|---|---|---|
| 50.00 (before) | Revenue growth | Margin 12% | 10.94% a year | `PARTIALLY_IDENTIFIED` |
| 50.00 (before) | Margin | Growth 5% | 15.38% | `PARTIALLY_IDENTIFIED` |
| 60.00 (after) | Revenue growth | Margin 15% | 9.65% a year | `PARTIALLY_IDENTIFIED` |
| 60.00 (after) | Margin | Growth 5% | 18.23% | `PARTIALLY_IDENTIFIED` |

Sensitivity at 60.00, solving growth with margin perturbed: 12% → 15.15%; 13% → 13.16%; 14% → 11.33%; 16% → 8.09%; 17% → 6.65%; 18% → 5.29%. The status stays `PARTIALLY_IDENTIFIED` because no threshold was supplied.

Scenario values under the same equation (computed for this review; the engine does not compute them):

| Scenario | Growth | Margin | Value per share |
|---|---|---|---|
| BASE | 5% | 15% | 48.67 |
| BULL | 8% | 17% | 63.74 |
| BEAR | 2% | 13% | 36.12 |

**Reading:**
- At 50.00 the price already required about a 15.4% margin at 5% growth. The improvement was largely anticipated before it was announced.
- After the +20% repricing, the price requires about 18.2% margins at 5% growth, or about 9.6% growth at 15% margins. That is above BASE (48.67) and near BULL (63.74). The improvement is genuine and already reflected, and then some.
- **Robust within stated ranges.** If BASE's own margin range is 14–16%, the growth required at 60.00 is 8.09–11.33%, above BASE's 5% throughout. "BASE is below the price" therefore holds across that range, conditional on the rate, terminal growth and horizon.
- Whether the stock is *fully* priced depends on BULL's probability. That is a semantic judgment.
- **Identification.** The price alone does not separate growth from margin: across a 12–18% margin band the implied growth spans 5.29–15.15%. The rate, terminal growth and horizon are not observed either.

**What the engine records today:**
- It produces the four gaps and the sensitivity points.
- It does **not** value the scenarios on the same model or compare them with the price; this review did that in a scratch computation.
- Inside the engine, the conclusion would rest on an LLM-authored `potential_mismatch_note` and an asserted `reflected_in_price`. `MispricingState` would be `APPEARS_PRICED_IN` exactly when no note exists.
- The +20% event return could be recorded by `RepricingEngine`. It is not wired, and it would be classified `UNKNOWN` without a rule.
- No consensus exists, and the implied path must not be called "consensus".

**Real-evidence anchors** for the same structural behavior:
- VTGN: the expectations stage was a typed BLOCKER, and the company was likely `MODEL_INAPPLICABLE` (`EXPECTATIONS_GAP_LIVE_DATA_REVIEW.md` §4).
- The open-world runs: issuer-scoped leads only.
- #24 diagnostics: input coherence measured with a placeholder price.

---

## 9. Adversarial acceptance cases

Status vocabulary:
- **HOLDS:** enforced in code and tested;
- **PARTIAL:** part of the requirement holds;
- **NOT COVERED:** representable, but nothing enforces it;
- **NOT REPRESENTABLE:** no structure exists.

Cases marked ★ are acceptance criteria any future slice under Proposal A or B, or v2.5 P2, must satisfy.

### 9.1 Weak causal links

| ID | Case | Required behavior | Today | Status |
|---|---|---|---|---|
| AC-W1 | An edge with no supporting evidence | Never stored as an edge; preserved as an unknown | `CausalEdge` refuses construction (`causal.py:166-230`); dropped edges join `unknowns` (`causal_analyst.py:550`); `test_an_edge_with_no_supporting_evidence_is_rejected` | HOLDS |
| AC-W2 ★ | A second-hop beneficiary claim whose middle hop is unsupported ("rule → OEM demand → SUP-1 pricing power") | Stays an explicit, queryable hypothesis with a falsifier; never a stored relationship; never promotes the beneficiary | Can be kept only as free text; nominating SUP-1 asserts identity without recording the hop's status | Never stored as fact: HOLDS. Hypothesis: NOT REPRESENTABLE. |
| AC-W3 | An edge backed only by management statements, with a high model confidence | Confidence must not exceed what directness and independence support | `confidence` is model-supplied and unconstrained; directness is not consulted by causal analysis | NOT COVERED |

### 9.2 Correlated evidence

| ID | Case | Required behavior | Today | Status |
|---|---|---|---|---|
| AC-C1 ★ | An edge supported by a press release and its wire copy | One evidence family; no confidence gain from document count | Lineage finds one family, but the stored edge keeps confidence 0.9 with "two corroborating reports"; no consumer applies lineage to edges or synthesis (`test_derivative_evidence_cannot_silently_become_multiple_independent_confirmations`) | PARTIAL |
| AC-C2 | Three candidate beneficiaries rest on the same unverified hop | The shared dependency is visible before any decision | §44's derived half is unauthorized; no cross-thesis dependency record | NOT COVERED |
| AC-C3 | Causal and adversarial analysts (same model) agree | Not independent corroboration | No confidence aggregation exists; synthesis preserves disagreement | HOLDS (by design) |

### 9.3 Missing financial inputs

| ID | Case | Required behavior | Today | Status |
|---|---|---|---|---|
| AC-M1 | `NET_DEBT` missing, or not at the anchor | `INSUFFICIENT_EVIDENCE` with a reason; no substitute | `test_missing_only_net_debt_is_insufficient_evidence`; 220 of 247 rows per fresh layout on #24 data | HOLDS (demonstrated) |
| AC-M2 | Scenarios lack valuation ranges | Payoff cannot be determinate | The repository refuses; VTGN `INDETERMINATE` | HOLDS (demonstrated) |
| AC-M3 ★ | Capex, working capital, SBC or OCF absent | The financial consequence is `INSUFFICIENT_EVIDENCE`, never a typed range | `ScenarioBranch` accepts uncited ranges; P2 not implemented; S0d not authorized | NOT COVERED |
| AC-M4 | Cash or burn unknown | Survival `UNKNOWN`, never imputed | `test_missing_cash_or_burn_is_unknown_not_fabricated`; VTGN | HOLDS |

### 9.4 Competition eroding rents

| ID | Case | Required behavior | Today | Status |
|---|---|---|---|---|
| AC-R1 ★ | A shortage rent that a second source will end | Time-bounded persistence with a falsifier on competitor qualification; a reverting margin path; no flat elevated margin in the expectations comparison | Every edge needs a falsifier (holds); persistence is text; one margin range per branch; the reverse DCF is flat-margin | PARTIAL |
| AC-R2 | Margin expansion with no durability mechanism | Not read as a moat | v2.5 D3 ("no moat from ROIC alone") is gated; nothing today | NOT COVERED (approved, gated) |
| AC-R3 | Activity captured by a powerful customer (auction pricing) | Validation of the relationship never raises attractiveness; retained value is assessed | The §81.10 separation holds structurally; retained value has no structure | PARTIAL |

### 9.5 Backfill and look-ahead

| ID | Case | Required behavior | Today | Status |
|---|---|---|---|---|
| AC-B1 | A document ingested in 2026 that was public in 2022 | `RESEARCH_AS_OF(2023)` sees it; `OPERATIONAL_REPLAY_AS_OF(2023)` does not | `test_backfilling_in_2026_preserves_true_2022_public_availability` | HOLDS |
| AC-B2 | The bridge is called before the lead was public | Rejected | `test_as_of_before_lead_publicly_available_at_is_rejected` | HOLDS |
| AC-B3 ★ | A beneficiary nominated after a price rise was seen (hindsight) | The nomination time and the alternatives considered are recorded, so evaluation can separate discovery from hindsight | Only the chosen company's records exist; nothing records the nomination or the alternatives | NOT COVERED |
| AC-B4 | Uncertain public availability (date-only filings; after-close acceptance) | The latest plausible bound | Acceptance timestamps are used; the §81.4 envelope is not implemented for metric observations or leads | PARTIAL |
| AC-B5 ★ | Value-capture reasoning that uses contract terms disclosed later | Excluded at `as_of` | Engine records reject future claims (`test_a_future_research_claim_cannot_enter_an_earlier_causal_analysis`); reasoning kept outside the engine is unchecked | HOLDS in the engine; NOT COVERED outside it |

### 9.6 Uncertain expectations

| ID | Case | Required behavior | Today | Status |
|---|---|---|---|---|
| AC-U1 ★ | Many growth/margin pairs explain the price | No single expectation presented; a surface or range | Conditional rationale recorded; without a threshold a 5.29–15.15% spread stays `PARTIALLY_IDENTIFIED` (§8.3; `test_no_threshold_means_the_comparison_is_never_attempted`) | PARTIAL (K-4) |
| AC-U2 ★ | Basis mismatch (FCFF versus levered FCF; SBC; share proxy) | Refused, or labelled basis-unknown | Gaps store no basis; a mismatch note can be written regardless | NOT COVERED (Q2, Q4, Q5 open) |
| AC-U3 | Analyst consensus unavailable | Never substituted | `test_consensus_and_internal_fields_are_none_with_explicit_not_yet_assessed_status` | HOLDS |
| AC-U4 | A large event-day move | Raises the burden of proof; never rejects or confirms by itself | Returns computable; classification `UNKNOWN` without a rule; not on the research path | PARTIAL |
| AC-U5 | A path-dependent thesis against a flat-margin model | Underdetermined or `MODEL_INAPPLICABLE` | Applicability is a person's assertion; no alternative model forms | PARTIAL |
| AC-U6 | A pre-revenue or binary-catalyst company | `MODEL_INAPPLICABLE` | `test_model_explicitly_inapplicable_overrides_a_technically_successful_solve` | HOLDS |

---

## 10. Human-assisted workflow versus proposed automation

| Step | Possible today with existing artifacts, no change | What is lost or weak | Minimal structure (proposal; needs authorization) | Automation not proposed, and why |
|---|---|---|---|---|
| 1 | A person imports a document of any source type, runs the open-world extractor with an injected LLM function, reads the leads, or lists companies for the daily acquisition | No scanning; recall below a plain baseline; no Layer B; nothing records non-nominated leads | None now. A source-scope decision later (owner decision OD-7). | Wiring or surfacing leads in the daily brief changes what a person sees (RFC), with recall unresolved |
| 2 | A person nominates each party, losers included; bridge → one `CausalAnalysis` per party; unsupported hops in `unknowns`; a dossier file holds the cross-party map | The cross-party map, unidentified parties, hop status, alternatives not chosen, nomination time | **Proposal A**: value-capture hypotheses | LLM-proposed beneficiaries: unsupported-propagation and hallucinated-relationship risk; §45 is unauthorized; ambiguity #18 is open |
| 3 | A person authors scenarios with ranges and assumptions; survival; payoff | Unit, basis and citation of ranges; edge-to-assumption linkage; capex, working-capital and SBC data | **Proposal B**: transmission link, plus v2.5 P2 (gated) | Generated scenarios: assumptions are semantic; P2 is gated |
| 4 | Reverse DCF with explicit assumptions and sensitivity; interpretation; `reflected_in_price` | Basis (K10–K12); surface; consensus; repricing not wired; meaningfulness without sensitivity | None new: it depends on Q2, Q4, Q5 and the K-4 decision | Automated "priced-in" verdicts: identification limits; anti-Goodhart (§82.6) |

**Cost evidence.** The only real end-to-end run (VTGN) reached the same conclusion as one baseline call. Its value was durable, checkable records and typed refusals, not better analysis, bought at a large multiple of cost. Any added structure must therefore earn its place on **auditability and information preservation**, measured against a simpler human dossier and a one-call baseline (§3.5, §82.8). It must not be justified by a claim of better answers that no evidence yet supports.

---

## 11. Smallest justified next slice

**Recommendation: Slice 0 — "Change-to-consequence dossier": the design and preregistration of a human-assisted exercise using only existing artifacts.** Documentation only: no code, schema or methodology.

| Element | Content |
|---|---|
| **Purpose** | Measure, before proposing any schema, which value-capture and transmission information the existing artifacts lose, how often beneficiaries other than the issuer matter, and whether a simple dossier is enough |
| **Protocol** | For each preregistered case: (1) the change record; (2) every party considered, named or unnamed, with role, determinants and evidence status — engine records for nominated parties, a frozen dossier file for the rest, labelled JUDGMENT; (3) scenario assumptions, each traced to an edge or marked untraced; (4) reverse-DCF evaluations where data permits, recording refusals by reason. Dossier files are hashed before any step-4 result or outcome is seen. |
| **Cases** | A small set chosen by the owner from DEVELOPMENT material already used on `master` (Corpus V1 leads; Live Discovery 001 nominations, if that corpus can be re-obtained by its recorded hash), plus Examples A–C. No held-out material. |
| **Baseline** | The same inputs given to one plain LLM memo, as in the OWD and VTGN precedents |
| **Diagnostics (counts only, no thresholds)** | Parties per case; parties other than the issuer; determinants supported, hypothesis, unknown or contradicted; items that had no engine home; assumptions traceable to a cited edge; step-4 outcome per party by reason (`SOLVED`, `INSUFFICIENT`, `CONFLICTING`, `MODEL_INAPPLICABLE`, basis-refused); time and cost against the baseline |
| **Point-in-time rule** | Evidence eligibility under `RESEARCH_AS_OF(case as_of)`. When a hypothesis or nomination existed is judged under `OPERATIONAL_REPLAY_AS_OF`, by `recorded_at`. The same rule applies to dossier entries. |
| **Exit** | A report that recommends one of: (i) no new structure (the dossier suffices); (ii) a bounded RFC for Proposals A and B; (iii) a source-scope slice first |
| **Influence** | Everything `SHADOW_ONLY`; nothing surfaced to the daily brief |

**Dependencies.**
- Steps 1–3 need nothing new.
- Step 4's outcomes are refusals until Q2, Q4 and Q5 are decided. The exercise records them as refusals, which is itself evidence.
- The S0 gate is unaffected.
- Running the exercise, as opposed to designing it, needs its own authorization: it uses LLM roles and real documents.

**Why this first.**
- `ARCHITECTURE_FROZEN_BY_DEFAULT` asks for changes to come from live-use friction, an observed failure or a controlled evaluation.
- The OWD design removed exposed-entity fields because nothing would have populated them.
- Designing Proposal A in the abstract would repeat that mistake. The exercise produces the evidence either way.

---

## 12. Changes that would need authorization

### 12.1 Proposal register

Nothing here is proposed for implementation now.

| # | Change | Kind | Authorization needed | Status in this review |
|---|---|---|---|---|
| A | Value-capture hypotheses per change: parties (named or unidentified), roles (exposed, beneficiary, loser, offset, unknown), determinants (bargaining power, bottleneck, pricing and pass-through, competition and entry, substitution, contract terms, reinvestment), evidence status, falsifier, and nomination decisions including alternatives not chosen | New persisted schema plus value-capture methodology | Method Change RFC or the owner's explicit approval | Candidate only after Slice 0 |
| B | Transmission link from a causal edge (or a Proposal A hypothesis) to the underwriting assumption it moves (revenue growth, margin path, capex, working capital, financing, dilution), with direction, timing window and persistence class | New schema, filling §21/§26/§39 `FINANCIAL_TRANSMISSION` | RFC or explicit approval; must align with v2.5 P2 | Candidate only after Slice 0 |
| — | Materiality rule, including financial transmission | Materiality methodology | RFC (§77; ambiguity #2) | Not proposed. The production default stays `NEEDS_RESEARCH`. |
| — | Expectation surface, alternative model forms (for example a transitional margin path), meaningfulness without sensitivity | Expectations methodology | RFC (§81.6; ambiguity #4; K-4) | Not proposed; flagged |
| — | Non-issuer economic sources and their evidence tiers | Data sources (§9); affects what a person sees | Owner decision; S0c or a separate scope | Not proposed |
| — | Surfacing open-world leads or value-capture items in the brief | Surfacing or ranking | RFC (`CLAUDE.md`; Attention RFC) | **Not proposed** |
| — | §45 graph, automatic beneficiary nomination, attention scoring, agent orchestration | Architecture or methodology | — | **Not proposed** |

### 12.2 Bounded scope of an RFC for Proposals A and B, if Slice 0 supports one

| Decision the RFC must put to the owner | Notes |
|---|---|
| Domain placement | World and Causal Model (research), consuming Discovery outputs. OWD V1 §9: Causal Analyst owns causal claims; a Discovery component may not manufacture them. |
| Category and point-in-time semantics | INFERENCE or JUDGMENT, never FACT. Evidence eligibility under `RESEARCH_AS_OF`; the hypothesis's own existence under `OPERATIONAL_REPLAY_AS_OF`. Both applied on every read. |
| Identity | Party identity optional; rules for describing an unidentified party without guessing a company |
| Vocabularies | Roles, determinants and transmission targets, each a methodology decision (align targets with the v2.5 P2 assumption list) |
| Evidence-status rules | "Supported" requires evidence ids, checked for independence through lineage (AC-C1). Unsupported hops remain hypotheses (AC-W2). |
| Prohibitions | Not a `company_relationships` fact (ambiguity #18 untouched); never generates candidates; no ranking, scoring or surfacing change; no autonomous action |
| Influence | `SHADOW_ONLY` until a separate promotion approval |
| Evaluation | Against the Slice 0 dossier and the one-call baseline: information preserved, audit questions answerable (AC-B3), cost |
| Relationships | To OWD Slices C and D, to §45, and to v2.5 P2 |

---

## 13. Decisions needed from the owner

**Needed for the next slice:**

| # | Decision |
|---|---|
| OD-1 | Accept this review's verdict and gap register as the working statement, or direct corrections. |
| OD-2 | Authorize Slice 0's design, documentation only. State whether execution will later be considered, and choose the case pool. |
| OD-3 | For the Slice 0 exercise, may implied-versus-underwritten comparisons be recorded as "basis-unknown", or must they be refused until Q2, Q4 and Q5 are decided? This bears on the K-5 conflict. |

**Needed before any RFC or broader work:**

| # | Decision |
|---|---|
| OD-4 | Where value-capture hypotheses belong: research (World and Causal Model), or an extension of the open-world slices |
| OD-5 | Whether cross-company relationships should ever be stored as facts (§45; ambiguity #18), or remain hypotheses attached to a change |
| OD-6 | Confirm that the DEVELOPMENT 10% relative-magnitude convention stays evaluation-only and is never cited as discovery capability, and whether to commission a materiality RFC that includes financial transmission |
| OD-7 | Whether non-issuer economic sources (government, regulatory, industry, trade) are in scope, and under which authorization |
| OD-8 | Whether the thesis-covered default universe remains, or a scanning universe is defined (§8; K-1) |
| OD-9 | Whether a `PARTIALLY_IDENTIFIED` scalar with no sensitivity run may count as a meaningful market expectation (K-4) |
| OD-10 | Whether to reconcile K-3, K-7, K-8 and K-9, in the manner of the earlier Q7 documentation corrections |

**Existing open decisions this chain depends on (not reopened here):**
- Q2 (K12 share-proxy rules);
- Q4 (K10 basis), including K-5;
- Q5 (K11 SBC);
- Q3 (TTM consumption);
- Q6 (v2.5 effective date);
- the remaining Q7 items.

---

## 14. Confirmation

This review was produced by reading documents and code, running the existing test suite once, and running one scratch computation of the production reverse DCF on synthetic inputs, outside the repository.

It did not edit `ENGINE_SPEC.md`, production code, tests, schemas, historical records or frozen evaluation artifacts. It did not read held-out VALIDATION or reserve evidence. It did not merge, migrate, promote an influence state, change a gate, or reopen S0 or N2. TTM restrictions, `SHADOW_ONLY` status and every unresolved decision remain in force.

---

## 15. Owner response (2026-10-14): disposition of OD-1 to OD-3

Recorded as given. Sections 0–14 above are preserved unchanged, with their evidence. OD-4 to OD-10 and every existing open decision (Q2–Q6 and the remaining Q7 items) remain pending.

**OD-1 — accepted as the working diagnosis, with these qualifications:**
- Issuer-reported changes can be economic changes. The missing capability is an operational path from *broader* economic developments to candidate beneficiaries and financial consequences.
- The default universe is thesis-covered companies, but callers can supply other companies. The review's findings describe a narrow default, not an absolute inability to evaluate uncovered companies.
- Reverse-DCF calculations are callable. A numerical solve must be distinguished from a demonstrated, basis-consistent comparison against actual market expectations.
- A missing artifact does not by itself establish that a new persisted schema is necessary.

**OD-2 — authorized: Slice 0's protocol design and preregistration, documentation only.** The exercise is not to be executed yet.
- Permitted case pool: existing DEVELOPMENT material and this review's synthetic Examples A–C.
- The set must include an unmodeled economic development with initially unknown beneficiaries; a plausible second-order beneficiary; increased activity without durable shareholder value; a genuine improvement already priced in; and insufficient or contradictory evidence.
- Cases must not be only successful or easily quantified ones. Unavailable source packets and replacement rules are identified in advance.
- No new data collection, held-out evidence or corpus expansion is authorized.
- Delivered as `docs/SLICE0_CHANGE_TO_CONSEQUENCE_DOSSIER_PROTOCOL.md`. Its case pool excludes the Live Discovery 001 nominations that §11 above had named, because that material is not DEVELOPMENT-exposed and its corpus is not committed.

**OD-3 — implied-versus-underwritten comparisons are refused in this exercise whenever the accounting basis or comparability requirements are unresolved.**
- "Basis unknown" may describe missing information. It must not serve as a completed comparison or support a mispricing conclusion.
- Existing conditional numerical solves may be recorded separately as diagnostics, with explicit assumptions and limitations.
- Synthetic prices must never be represented as observed market prices.
- No growth-only workaround may bypass the refusal.
- This is a conservative restriction for this exercise only. It does not resolve K-5, adopt the Q4 recommendation globally, or amend the approved v2.5 text.

**Protocol revision (owner direction, 2026-10-14).** The Slice 0 protocol is now at Revision 2. It separates evidence status from representation status over predefined atomic information units, makes R-5's contradictory-evidence category case-specific, time-qualified and provisional, and maps synthetic times before the exercise's recording time. Execution remains unauthorized. See the protocol's Appendix C.

**Status (2026-10-21).** The owner authorized a bounded pilot of R-1 and S-A (protocol Appendix D). It was executed and reported in `docs/SLICE0_PILOT_REPORT.md`. On 2026-10-21 the owner paused further execution and directed a dated correction to that report (§10). The correction narrows the main finding to the entry path the pilot tested: the nullable-company claim path was not tested. A protocol Revision 3 was proposed in `docs/SLICE0_PROTOCOL_REVISION_3_PROPOSAL.md`. Later that day the owner approved it for the exercise, as an exercise instrument (protocol Appendix E), and authorized deterministic placeholder checks. Those checks are being completed (protocol Appendix F). Semantic execution remains unauthorized. Every decision recorded above is unchanged.

---

## 16. Decision brief (2026-10-22): holding considered parties and dispositions

This is a brief at the owner's direction. It contains no RFC and no implementation, does not broaden the case set, and does not reopen the accounting decisions (Q2–Q6 stay open). The full chain from economic change to market expectations remains incomplete. Option C below corresponds to Proposal A of §12. Question 5 touches Proposal B, which this brief does not decide.

**Evidence used:**
- the pilot report and its correction (`docs/SLICE0_PILOT_REPORT.md` §10);
- Revision 3 and the dry-run report;
- the P2 diagnostic and its review findings (`docs/SLICE0_P2_DIAGNOSTIC_REPORT.md` §8).

Three points carry the decision:
- **Null-company (P2) claims can store some named and unidentified parties' hypotheses,** with uncertainty in text. But:
  - their only typed statuses are FACT and INFERENCE;
  - they cannot hold a judgment, such as a nomination or a role;
  - they are found only by id.
- **A reported search outcome is not a fact of absence** (`REPORTED_NONE_FOUND`). The diagnostic's "packet silent as FACT" mapping was an instrument choice, not an authorized practice.
- **The pilot's no-home labels are not enough to justify a new record.** They are bounded by the tested path and the rubric (pilot report §10.1). An index alone would not settle epistemic or nomination semantics either.

**Options:**
- **A.** Existing claims plus a versioned, human-readable dossier, with explicit manual handoffs.
- **B.** Existing claims plus a minimal mechanism for locating and linking the change, the parties considered and the research dispositions.
- **C.** A dedicated value-capture record, only if A or B cannot reasonably meet the requirements.

| Question | Today, existing artifacts only | A | B | C |
|---|---|---|---|---|
| 1. Starting from a known change, can a researcher recover every party considered, including unnamed and non-nominated ones? | No. Company queries return only nominated companies' claims. P2 claims are returned only by id. | Yes, from the dossier, once the researcher has located it. The dossier lists every party row and the ids of any claims written. | Yes, mechanically, from the change to its party entries and claims | Yes |
| 2. Can they distinguish source statements, hypotheses, unknowns, reported search outcomes and nomination judgments? | Only FACT and INFERENCE are typed; the rest is in text. A judgment cannot be a claim. A search outcome has no state. | Yes. The Revision 3 dossier contract types unknown, unavailable, `NONE_FOUND` with its declared search, not-applicable, and nomination decision with reason. Claims carry source statements and inferences. | Yes, if the disposition entries are typed | Yes |
| 3. Can they follow supporting and opposing evidence without counting a common origin twice? | Partly. Claims cite documents and chunks. Document-level lineage (`point_in_time/evidence_lineage.py`) resolves independence where a lineage record exists, and otherwise reports UNKNOWN. | Same, plus the dossier's per-locator independence family (manual) | Same as today | Same as today, unless new rules are added |
| 4. Can they tell what was public at the research cutoff and what the system had recorded at the replay cutoff? | For claims, yes: `publicly_available_at` and `recorded_at`. But both point-in-time queries are company-scoped, so null-company claims are not reachable through them. | Public availability comes from the cited documents. The version history records when the dossier was recorded, not when each decision was made. Historical nomination times remain unknown and are never reconstructed. | Link records would carry their own `recorded_at`, prospectively only | As B |
| 5. Can they trace a proposed financial consequence to an assumption, or see that no quantitative link exists? | No. `financial_consequences` is free text; scenario numbers carry no unit, period or basis. | The dossier's transmission rows record target, direction, range or `INCOMPLETE`, and missing inputs. The absence of a link is explicit, but nothing is machine-linked to underwriting. | Not addressed unless Proposal B is in scope | Only together with Proposal B and v2.5 P2 (gated) |

| | What already works | What remains manual | What needs implementation | What needs methodology or schema authorization |
|---|---|---|---|---|
| **A** | Claim storage and read-back. The dossier contract and its deterministic checks, as scratch tooling. `REPORTED_NONE_FOUND`, for the exercise only. | Locating a change's dossier. Recording claim ids in it. Keeping dossier and claims consistent. Independence-family judgments. | None for a manual practice. Promoting the scratch checks into maintained tooling would be implementation. | The owner's decision to use P2 and `REPORTED_NONE_FOUND` outside the Slice 0 exercise (both are approved for the exercise only). A convention for where dossiers live and how they are retained. |
| **B** | As A | Interpreting the links | A query from a change or lead to claims, and a persisted link and disposition record | A new persisted schema. Disposition semantics, which change what a human sees about a change, need an RFC or explicit approval. |
| **C** | As A | Less | A new record type, its producers and its validators | A value-capture methodology and a new schema (Proposal A). Not justified by the no-home labels alone. |

**Recommendation: Option A.** It is the smallest coherent option.
- **What it answers.** For a researcher who holds a change's dossier, it answers questions 1, 2 and 5 and partly answers 3 and 4.
- **What it keeps.** Nomination remains a recorded human judgment. It needs no new interface and invents no time.
- **Its known limits:**
  - discovery depends on locating the dossier;
  - no point-in-time query runs over dossier content;
  - consistency between the dossier and its claims is manual.
- **When to revisit B.** Only when those limits are shown to fail in practice. C is not justified now.

**The owner decision needed** is to approve, amend or reject Option A as an interim, `SHADOW_ONLY` research practice, specifically:
1. **The dossier.** One versioned dossier per economic change, following the Revision 3 contract, at a location the owner names. It lists every party considered, each nomination decision with its reason, every `REPORTED_NONE_FOUND` search with its declared scope, and the ids of any claims written.
2. **P2 beyond the exercise.** Null-company (P2) claims may be used outside the Slice 0 exercise under their approved purpose text. Search outcomes stay as `REPORTED_NONE_FOUND` in the dossier and are not written as FACT claims; a source's explicit statement of non-disclosure may be a FACT claim.
3. **Deferral.** Option B and Option C are deferred.

No implementation, RFC or further execution follows from this brief without that decision.

---

## 17. Owner decision (2026-10-22): Option A approved as an interim practice

Recorded as given, before the first dossier was created. §16 is preserved unchanged.

- **Approved:** Option A, as an interim `SHADOW_ONLY` research practice: existing claims plus a versioned, human-readable dossier, with explicit manual handoffs. Options B and C remain deferred.
- **Not established or authorized:** that the full chain from economic change to market expectations works; any new engine schema, interface, source collection or automated workflow.
- **Location and versioning.**
  - Dossiers live at `docs/research_dossiers/<dossier>/vNNN.md`, outside canonical engine stores.
  - A published version is preserved. A substantive update creates the next version, which identifies its predecessor, its changes, its author and its genuine recording time.
  - Historical decision times are never reconstructed.
  - Relevant Revision 3 dossier sections are used. The experimental roles, adjudication machinery and evaluation metrics are not copied in.
- **First dossier.** It covers the announced WWS sale to AIP, using only the verified packet and the reviewed diagnostic material.
  - Only the existing P4 (American Industrial Partners) and P9 (unidentified WWS customers) rows are worked.
  - It is marked partial: these are two previously selected parties, not an exhaustive search. References to the original rows and their selection history are kept.
  - Not authorized: any additional participant, source fetch, new case, claim creation or canonical-store write. The unused pilot invocations remain unused.
- **Attribution and decision ownership.**
  - The pilot's YES/NO nominations were model-generated proposals. Adopting Option A does not make them human judgments.
  - Their original reasons and provenance are kept, labelled as prior model proposals.
  - The current human disposition is pending owner review, unless an explicit owner decision exists.
  - A proposal's recording time is kept apart from any later human decision time.
  - Role labels, unknowns and search outcomes are not source facts.
- **Claims and search outcomes.**
  - Nullable-company P2 claims are approved beyond Slice 0, for explicitly scoped `SHADOW_ONLY` research tasks, using the existing producers, validators and provenance requirements. This approval does not commission ingestion or a production rollout.
  - Reported search outcomes stay in the dossier, with their scope, question, reporter and limitations.
  - A source's explicit statement of non-disclosure may be recorded as an attributed source statement.
  - A transcriber's conclusion that the packet contains nothing is not a FACT of absence.
  - The diagnostic's misclassified claims are not silently repaired, replaced or relied on as valid factual support. C9 remains an unstored proposal.
- **Traceability and time.**
  - The dossier gives exact source references, existing claim ids, artifact locations and hashes, and what a researcher must possess to retrieve each claim. It implies no company, subject or lead query.
  - It records separately: the evidence cutoff and the sources' public availability; the dossier's creation time; the claims' recording times; and proposal and human-decision times where genuinely known.
  - It is a manual audit trail, not a point-in-time query.
- **Financial consequence and expectations handoff.**
  - The dossier records qualitative transmission hypotheses, naming target, entity, period, units, basis and assumptions where established. Unsupported quantities and missing links are left unknown.
  - The expectations comparison is recorded as refused, with its actual missing prerequisites. No placeholder price and no growth-only workaround.
- **Unchanged:** frozen artifacts, production code, schemas, validators and canonical stores; TTM restrictions; the open accounting decisions; and every stage gate. No RFC or further experiment is commissioned.
