# Discovery → Research Bridge V1 — Design

**Status:** Design only. No production code, no methodology change. Per `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 10, this is Gap 1 (second-priority `MUST_BUILD_BEFORE_V1` item, highest overall *unlock value* — it turns the entire analytical middle of the engine from fixture-only to usable on real data). Gap 3 (Outcome/Postmortem) is already designed and implemented (`docs/OUTCOME_POSTMORTEM_V1_DESIGN.md`, `investment_engine.outcomes`).

**Implementation status (reconciled 2026-10-08, S0a):** implemented in `src/investment_engine/research/discovery_bridge.py` (commit `b88ce52`), merged to `master` in `a7e199a` (2026-09-25). Recorded as Gap 1, closed, in `docs/OPERATIONAL_V1_FREEZE.md`. The status sentence above is preserved unchanged as this document's state when it was written.

---

## 0. Inspection of existing implementation (what this design must not duplicate)

Direct `Read` of the following grounds every conclusion below — not the earlier review's own summary of them, re-verified fresh:

- **`change_discovery/change_candidate.py`**: `ChangeCandidate` (closed-world) is real, immutable, and already carries everything a bridge needs: `company_id`/`security_id` (both **required**, non-`Optional`), `candidate_id`, `evaluation_as_of`/`publicly_available_at`, and — critically — `primary_source_ids: tuple[str, ...]`/`secondary_source_ids: tuple[str, ...]`, which are already real `SourceDocument` version ids (reused from Phase 1's `MetricObservation.source_id`/`source_chunk_id` chain, per the module's own docstring: "a candidate's evidence anchors... are therefore always the exact same ones Phase 1 already validated"). `status: CandidateStatus` includes `PROMOTED`; this design only ever reads an already-`PROMOTED` candidate, never recomputes materiality (`change_discovery/materiality.py` is not touched).
- **`open_world_discovery/lead.py`**: `OpenWorldDiscoveryLead` (open-world) is real, immutable, capture-only (`add()`/`get()` only, confirmed — no promotion/validation lifecycle exists or is invented here). `supporting_evidence: tuple[EvidenceReference, ...]` gives real `source_id`/optional `source_chunk_id` references, resolved the identical way `research.claims`'s own evidence-reference validation already does. **`company_id`/`security_id` are both `Optional[str]`** — the module's own docstring is explicit: "an open-world observation may exist before any specific company/security is identified as the exposed entity at all... this module never infers either from evidence content." No "exposed-entity guess" exists anywhere, by design.
- **The seven Phase-5 research roles** (`research/evidence_extractor.py`, `causal_analyst.py`, `survival_analyst.py`, `expectations_analyst.py`, `adversarial_analyst.py`, `validation_analyst.py`, `research_synthesizer.py`): each already follows the identical `typed *Inputs → caller-supplied semantic_fn → strict validation → typed output` shape. Every role's public method (`.extract()`/`.analyze()`/`.assess()`/`.interpret()`/`.challenge()`/`.synthesize()`) already takes fully-resolved, already-real, already-point-in-time-checked objects as explicit keyword arguments — none of the seven queries a repository for "everything about this company," and none constructs its own inputs. **Zero real (non-test) callers exist for any of the seven** — confirmed directly, matching the prior review's own finding — but the callable surface itself needs no change; see §1 for exactly what each requires.
- **`research/claims.py`**: `ResearchClaim.change_candidate_id: Optional[str]` already exists as trigger-provenance for the closed-world path. **No equivalent field exists for `open_world_discovery_lead_id`** — confirmed by direct read of the full field list. This is the one concrete schema gap this design identifies (§5).
- **`underwriting/scenarios.py`**: `ScenarioSet.causal_analysis_id: str` is **required**; there is **no `research_synthesis_id` field on `ScenarioSet` at all**. `ResearchSynthesis` is consumed only at `thesis/thesis_version.py`'s `ThesisVersion.research_synthesis_id: Optional[str]` — a different, already-real, already-working linkage. This directly answers Q6 (§9).
- **`expectations/expectations_gap.py`**: `ExpectationsGap` (Phase 4, reverse-DCF) requires `company_id: str`/`security_id: str` (both required) and is a real, schema-complete, deterministic-valuation record — but it is a **separate upstream dependency of `ExpectationsAnalyst` specifically**, not something this Discovery→Research bridge produces or needs to produce (see §1).
- **`docs/ENGINE_SPEC.md` §12/§2177/§4230-31, `docs/IMPLEMENTATION_PLAN.md`:319/353/356/366/368/471-72**: `AnalysisTask`, `CognitionAssignment`, a generic Attention/Research Queue, and an event bus are **explicitly not authorized** by the currently-adopted `methodology_v2.4` addendum (§82.10) and have been independently re-examined and rejected twice already in `IMPLEMENTATION_PLAN.md` for having "zero real rows and zero real callers... schema for its own sake." This directly bounds what this design is permitted to propose, independent of the task's own explicit constraint saying the same thing.
- **`docs/ENGINE_SPEC.md` §33.1-33.7, §16, §20**: the canonical per-role specifications, cited by section number throughout below.
- **No `ResearchRun`/`research_runs` implementation exists anywhere** — confirmed by direct search. `data_model.md`'s own `research_runs` row is a documentation-only table description; in the actual shipped code, `run_id`/`model_name`/`model_version`/`prompt_version` are already denormalized directly onto every individual Phase 5 output record (`ResearchClaim`, `CausalAnalysis`, etc.), exactly like every other record in this codebase. This directly answers Q3 (§4): the "run" concept already has a home, and it is not a separate persisted object.

---

## 1. Q1 — Exact inputs and dependency order of the seven shipped research roles

Not a rigid seven-step pipeline. A DAG with one true hub (`CausalAnalysis`) and two independent branches. Verified directly from each role's own method signature:

```text
EvidenceExtractor.extract(document: SourceDocument, *, as_of, extracted_at,
    company_id: Optional[str], security_id: Optional[str],
    change_candidate_id: Optional[str], run_id, methodology_version,
    model_name, model_version, prompt_version) -> ExtractionResult
    (claims, rejected_items, unknowns, contradicting_evidence — ALL preserved)

    -> ResearchClaim(s), each independently company_id/security_id-Optional

CausalAnalyst.analyze(*, company_id: str [REQUIRED], security_id: Optional[str],
    change_candidate: Optional[ChangeCandidate], claims: Sequence[ResearchClaim],
    event_repricing: Optional[EventRepricing], as_of, detected_at, run_id,
    methodology_version, model_name, model_version, prompt_version) -> CausalAnalysisResult
    -- REQUIRES a real company_id even when change_candidate is None.

SurvivalRealityAssessor.assess(*, company_id: str [REQUIRED], security_id: Optional[str],
    claims=(), validator_relationships=(), financial_facts=None,
    financial_observations=(), ...) -> SurvivalAssessmentResult
    -- INDEPENDENT of CausalAnalysis; needs only claims + company_id.

ExternalValidationAnalyst.assess(*, company_id: str [REQUIRED], security_id: Optional[str],
    claims: Sequence[ResearchClaim], disclosed_validator_identities=None,
    disclosed_validator_group_keys=None, ...) -> ValidationAssessmentResult
    -- INDEPENDENT of CausalAnalysis; its ValidatorRelationship output
       may optionally feed SurvivalRealityAssessor's own
       validator_relationships parameter (a real, existing inter-role
       linkage, not new).

ExpectationsAnalyst.interpret(expectations_gap: ExpectationsGap [REQUIRED, POSITIONAL],
    *, causal_analysis: Optional[CausalAnalysis], claims, ...) -> ExpectationsInterpretationResult
    -- REQUIRES a real, ALREADY-COMPUTED ExpectationsGap -- a Phase 4
       (expectations package, reverse-DCF) object this bridge does not
       produce. Genuinely out of scope: matches the already-accepted
       "real metric-observation extraction for closed-world Change
       Discovery" POST_V1_ENHANCEMENT precedent exactly. Every
       downstream consumer (AdversarialAnalyst, ResearchSynthesizer)
       already treats this role's output as Optional, so V1 can run
       with it legitimately absent.

AdversarialAnalyst.challenge(causal_analysis: CausalAnalysis [REQUIRED, POSITIONAL],
    *, claims=(), expectations_interpretation=None, validator_relationships=(),
    survival_assessment=None, ...) -> AdversarialAnalysisResult
    -- REQUIRES a real CausalAnalysis; everything else optional context
       from the two independent branches above.

ResearchSynthesizer.synthesize(causal_analysis: CausalAnalysis [REQUIRED, POSITIONAL],
    *, claims=(), expectations_interpretation=None,
    external_validation_assessment=None, validator_relationships=(),
    survival_assessment=None, adversarial_assessment=None,
    adversarial_challenges=(), ...) -> ResearchSynthesisResult
    -- REQUIRES a real CausalAnalysis; every other component is
       Optional and independently tracked via its own ComponentStatus
       field -- a synthesis with only a CausalAnalysis and no other
       component is a legitimate, honestly-partial output, never
       blocked or padded.
```

**The single structurally-required hand-off, true for every path:** real evidence (`SourceDocument`s) → `EvidenceExtractor` → `ResearchClaim`s → (a real `company_id: str`) → `CausalAnalyst` → `CausalAnalysis`. Everything after `CausalAnalysis` exists, is already tested, and is already directly callable by a human or a script today, with no bridge needed — this matches the prior review's own Part 2 C/D/E finding verbatim ("this is the same gap appearing three times, not three separate gaps — the entire research pipeline's input side... is what's missing").

---

## 2. Q2 — What is currently missing between a discovery object and the first research role

**Exactly one thing, stated precisely: a real `SourceDocument` resolution step, plus (for the open-world path only) an explicit human-supplied `company_id`/`security_id`.**

- For a `PROMOTED ChangeCandidate`: nothing is missing except a five-line loop. `primary_source_ids`/`secondary_source_ids` are already real `SourceDocument` version ids; `company_id`/`security_id` are already required, real strings on the candidate itself; `candidate_id` is already the correct value for `EvidenceExtractor.extract()`'s `change_candidate_id` parameter. The gap is **purely mechanical** — nobody has written the five-line loop that calls `documents.get_version(source_id)` then `extractor.extract(...)` for each id.
- For an `OpenWorldDiscoveryLead`: the same mechanical loop over `lead.supporting_evidence`'s `source_id`s closes the document-resolution half. But `lead.company_id`/`lead.security_id` may genuinely be `None` — and **no code anywhere may guess them** (the module's own explicit, load-bearing design decision). `CausalAnalyst.analyze()` (and `SurvivalRealityAssessor.assess()`/`ExternalValidationAnalyst.assess()`) all require a real, non-`Optional` `company_id: str`. So for this path, the gap is not mechanical — it is a genuine, irreducible **human judgment**: which company/security does this observation concern? (See §3, Q5.)
- One genuine, small schema gap, not a mechanical one: `ResearchClaim` has `change_candidate_id: Optional[str]` for closed-world trigger provenance but **no equivalent field for the open-world path** — a claim extracted because of an `OpenWorldDiscoveryLead` currently has no way to record that fact. See §5.

---

## 3. Q3 — Thin function/orchestrator, or a genuinely necessary persisted record?

**A thin, stateless function suffices for both paths. No new persisted record clears the "immediate writer/reader/unique audit value" bar this design requires of one.**

Considered and rejected: a generic "research run" or "intake" record. `research_runs` (`docs/data_model.md`'s own table list, §34) has **zero real implementation anywhere** in this codebase — every Phase 5 role already carries `run_id`/`model_name`/`model_version`/`prompt_version` directly on its own output record, the same denormalized-metadata convention used everywhere else in this codebase (e.g. `HumanDecision`, `DecisionCounterfactual`). A caller who invokes the bridge with one shared `run_id` string across every resulting call already gets free, reconstructible run-correlation with **zero new schema** — exactly the same convention `HumanDecision`/`ThesisVersion`/every other cross-referenced record in this codebase already relies on. Building a dedicated `ResearchRun` object now would repeat the exact "schema for its own sake... zero real rows and zero real callers" mistake `docs/IMPLEMENTATION_PLAN.md` already diagnosed and rejected for `AnalysisTask`/`methodology_trials` (lines 366/368) — for the identical reason, this design does not build one either.

Considered and accepted, but as a **one-field schema extension of an already-existing record, not a new record type**: `ResearchClaim.open_world_discovery_lead_id: Optional[str] = None`, added at the end of the dataclass (backward-compatible default) — see §5. This is not "a new persisted record"; it is the exact same trigger-provenance pattern `change_candidate_id` already established on the identical record, extended to cover the second discovery source. It clears the writer/reader/audit-value bar trivially: writer is the bridge function at extraction time; reader is any later auditor asking "why was this evidence extracted, and from what discovery signal"; unique audit value is that no other field on any object in this codebase can answer that question for the open-world path today.

No nomination-specific persisted record (e.g. an `OpenWorldDiscoveryLeadNomination` type) is introduced. The human's `company_id`/`security_id` judgment is already fully, durably captured the moment it is passed as an argument to the bridge call and appears on the resulting, immutable `ResearchClaim`/`CausalAnalysis` records — an independent, later reader can already reconstruct "a human decided this lead concerned company X" by reading those real records' own `company_id` field plus the new `open_world_discovery_lead_id` back-reference. Inventing a second place to store the same fact would duplicate state, not add audit value — the reverse of what CLAUDE.md's auditability principle asks for.

**Conclusion: two small, stateless, pure/near-pure bridge functions (§7) plus one additive `Optional` field on `ResearchClaim` (§5). Nothing else.**

---

## 4. Q4 — Preserving provenance, identity, PIT cutoff, evidence access, and UNKNOWN/conflicted states

| Concern | Closed-world (`ChangeCandidate`) | Open-world (`OpenWorldDiscoveryLead`) |
|---|---|---|
| **Trigger provenance** | Already real: `ResearchClaim.change_candidate_id` | New, additive: `ResearchClaim.open_world_discovery_lead_id` (§5) |
| **Company/security identity** | Already real and required on the candidate itself; passed straight through | **Must be explicitly supplied by the human nomination step** (§6) as a bridge-call argument; never inferred, never defaulted, never guessed from evidence text |
| **Research PIT cutoff** | Bridge requires caller-supplied `as_of`/`extracted_at`; rejects (via `EvidenceExtractor.extract()`'s own existing check) any document not yet `publicly_available_at <= as_of`. The bridge additionally requires `as_of >= candidate.evaluation_as_of` — a new, local, one-line check, not a new PIT primitive | Identical `as_of`/`extracted_at` requirement; bridge additionally requires `as_of >= lead.publicly_available_at` |
| **Evidence access** | Bridge resolves **only** the document ids already named on the candidate (`primary_source_ids`/`secondary_source_ids`) — never a broader "every document about this company" query | Bridge resolves **only** the document ids already named on `lead.supporting_evidence` — identical discipline |
| **UNKNOWN/conflicted states** | `ExtractionResult.rejected_items`/`unknowns`/`contradicting_evidence` are returned in full, never filtered or silently dropped, matching the extractor's own "preserve negative evidence" design. `SurvivalStatus.UNKNOWN`, `PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE`, and every other genuine "insufficient evidence" state downstream are read, never reinterpreted as rejection, by any bridge code — the bridge does not inspect or branch on role *outputs* at all (see §7's API, which returns exactly what each role returns) | Identical — the bridge has no special-case handling for a lead-derived claim's later UNKNOWN states |

No PIT primitive is invented: `require_timezone_aware`/`require_dependent_not_before_dependency` are reused wherever a new check is needed, exactly as every other module in this codebase already does.

---

## 5. Proposed schema touch (the one, minimal, additive exception)

```python
# research/claims.py — ResearchClaim, at the END of the dataclass, defaulted for
# backward compatibility with every existing call site:

    open_world_discovery_lead_id: Optional[str] = None
```

Symmetric with the already-existing `change_candidate_id: Optional[str]` field on the same record. `InMemoryResearchClaimRepository.add()` would gain one additional, optional cross-reference check (existence + PIT ordering against the referenced `OpenWorldDiscoveryLead`, mirroring exactly how `change_candidate_id` is presumably already checked — or, if it is not currently checked at all, mirroring the *pattern* used for every other optional reference in this codebase). This is the **only** production-code change this design proposes; it is not made in this task (design only) and is scoped for the implementation slice (§8).

---

## 6. Q5 — Is manual nomination of an `OpenWorldDiscoveryLead` an acceptable explicit human step for V1?

**Yes — and this design goes one step further than the question asks: nomination must specifically include assigning or confirming `company_id`/`security_id`, not merely "approving the lead is worth investigating."**

This is not a new human step invented here; it is the natural, minimal consequence of two already-real, already-accepted design decisions read directly from the code: (1) `open_world_discovery/lead.py`'s own docstring already declares "no exposed-entity guess" as a deliberate V1 boundary, and (2) `CausalAnalyst`/`SurvivalRealityAssessor`/`ExternalValidationAnalyst` all structurally require a real `company_id: str`. No automatic promotion, scoring, or entity-resolution heuristic is introduced — the human simply supplies two argument values (`company_id`, optionally `security_id`) to the bridge function call for the open-world path (§7). If `lead.company_id`/`lead.security_id` are already non-`None` (a caller chose to populate them at capture time), the bridge accepts them directly with no extra step; only a `None` on the lead forces the explicit human argument. Nothing about `OpenWorldDiscoveryLead`'s own schema changes to accommodate this — the nomination is a **call-site decision**, not a new stored field on the lead itself, per §3's own reasoning about where this judgment is durably captured.

Open-world lead *promotion methodology* (a formal, scored, or automatic accept/reject lifecycle) remains exactly as deferred as `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 5 already concluded — this design does not touch it, and nothing here requires it. V1 runs on capture-only leads plus a human's identity-assignment decision at the moment they choose to route one into research.

---

## 7. Proposed bridge API

Two free functions, one per discovery source, in a new module `research/discovery_bridge.py` (placed in the `research` package — not a new top-level package — because both functions do nothing but resolve real `SourceDocument`s and call the already-real `EvidenceExtractor`, which already lives in `research`; this is an adapter within the Evidence & Research domain, not a new domain per §82.1). Neither function is a class; neither retains state between calls; neither is a generic pipeline/workflow engine.

```python
def bridge_change_candidate_to_evidence(
    candidate: ChangeCandidate,
    *,
    documents: SourceDocumentRepository,
    extractor: EvidenceExtractor,
    as_of: dt.datetime,
    extracted_at: dt.datetime,
    run_id: str,
    methodology_version: str,
    model_name: str,
    model_version: str,
    prompt_version: str,
    include_secondary_sources: bool = False,
) -> tuple[ExtractionResult, ...]:
    """One ExtractionResult per resolved SourceDocument (primary_source_ids,
    plus secondary_source_ids if include_secondary_sources). Raises if
    as_of < candidate.evaluation_as_of, or if any named source_id does not
    resolve to a real SourceDocument version -- never silently skips a
    named source. Passes company_id=candidate.company_id,
    security_id=candidate.security_id,
    change_candidate_id=candidate.candidate_id straight through to every
    extractor.extract() call. Does not call CausalAnalyst or any other
    role -- the caller does that next, directly, with the returned claims."""


def bridge_open_world_lead_to_evidence(
    lead: OpenWorldDiscoveryLead,
    *,
    company_id: str,
    security_id: Optional[str],
    documents: SourceDocumentRepository,
    extractor: EvidenceExtractor,
    as_of: dt.datetime,
    extracted_at: dt.datetime,
    run_id: str,
    methodology_version: str,
    model_name: str,
    model_version: str,
    prompt_version: str,
) -> tuple[ExtractionResult, ...]:
    """One ExtractionResult per real SourceDocument named in
    lead.supporting_evidence. company_id/security_id are REQUIRED,
    caller-supplied arguments -- the explicit human nomination decision
    (§6); never read from lead.company_id/lead.security_id, even when
    those happen to be non-None, so the call site is always an honest,
    visible assertion of identity, not an implicit fallback. Raises if
    as_of < lead.publicly_available_at. Passes
    change_candidate_id=None, open_world_discovery_lead_id=lead.open_world_discovery_lead_id
    (§5) to every extractor.extract() call."""
```

Both functions return the **raw** `ExtractionResult`s (claims, rejected items, unknowns, contradicting evidence all included) — they do not filter, summarize, or pre-select which claims "matter." The caller (a human or a short script) then makes the next, already-real calls directly:

```python
claims = tuple(c for result in extraction_results for c in result.claims)
causal_result = causal_analyst.analyze(
    company_id=..., security_id=..., change_candidate=candidate_or_None,
    claims=claims, event_repricing=..., as_of=..., detected_at=..., run_id=...,
    methodology_version=..., model_name=..., model_version=..., prompt_version=...,
)
# then, as desired and in any order: survival_assessor.assess(...),
# external_validation_analyst.assess(...), expectations_analyst.interpret(...)
# (only if a real ExpectationsGap already exists), adversarial_analyst.challenge(...),
# research_synthesizer.synthesize(...) -- every one of these already works
# today with no further bridge.
```

No third "run the whole pipeline" function is proposed. The prior review's own finding stands after this inspection: once evidence exists, "downstream wiring... is real and healthy" — adding an orchestrator on top of six already-composable, already-tested calls would be complexity without earned value (§3.5), not a missing capability.

---

## 8. Proposed implementation slice

**One slice**, matching the size and shape of every other "Slice 1: schema+adapter only" component already shipped in this codebase:

1. Add `ResearchClaim.open_world_discovery_lead_id: Optional[str] = None` (§5), plus the matching referential/PIT check in `InMemoryResearchClaimRepository.add()`.
2. Add `research/discovery_bridge.py` with the two functions in §7, plus their own focused tests (happy path, missing-source-id rejection, PIT-cutoff rejection, rejected/unknown-preservation, and — for the lead path — the explicit-`company_id`-argument-never-defaulted-from-the-lead test).

No second slice is needed: there is no evaluator/semantic-fn logic to design here (the bridge calls `EvidenceExtractor.extract()`, which already owns its own semantic_fn), unlike, e.g., `ThesisWatchEvaluation`'s genuine Slice A/B split.

---

## 9. Q6 — Does `ResearchSynthesizer` hand off cleanly to underwriting, or is there another real bridge?

**No hand-off from `ResearchSynthesizer` to underwriting exists, and none is needed — confirmed by direct schema inspection, not assumption.** `ScenarioSet.causal_analysis_id: str` (required) is underwriting's real, already-working link into research — it references `CausalAnalysis` **directly**, never `ResearchSynthesis`. `ResearchSynthesis`'s real, already-working consumer is one level further downstream: `ThesisVersion.research_synthesis_id: Optional[str]`. Both linkages are already real, already schema-complete, and already exercised only by test fixtures today (the same "schema-complete, zero real construction call sites" gap the Operational V1 review already named for `ThesisVersion` itself, Part 2G) — not a missing bridge, but the same already-accepted "thesis/scenario authorship is explicit human judgment" boundary. This design does not add anything here.

---

## 10. Two walked flows

### Flow 1 — `PROMOTED ChangeCandidate → bridge → research roles → ResearchSynthesizer → underwriting`

1. `change_discovery.discovery_engine.ChangeDiscoveryEngine.evaluate(...)` has already produced and stored a real `ChangeCandidate` with `status=PROMOTED` (unchanged; this design never reruns or reinterprets materiality).
2. A human or script calls `bridge_change_candidate_to_evidence(candidate, documents=..., extractor=..., as_of=NOW, extracted_at=NOW, run_id="R1", ...)`. It resolves each id in `candidate.primary_source_ids` via `documents.get_version(...)`, raising immediately if `as_of < candidate.evaluation_as_of` or if a named id does not resolve. It calls `extractor.extract(document, ..., company_id=candidate.company_id, security_id=candidate.security_id, change_candidate_id=candidate.candidate_id, ...)` once per resolved document. Returns a tuple of `ExtractionResult`s; the real `ResearchClaim`s are already persisted (by `extractor.extract()` itself, which owns its own `claims` repository).
3. The caller collects `claims` from every result and calls `causal_analyst.analyze(company_id=candidate.company_id, security_id=candidate.security_id, change_candidate=candidate, claims=claims, event_repricing=<real EventRepricing if one exists, else None>, as_of=NOW, detected_at=NOW, run_id="R1", ...)`, producing a real, persisted `CausalAnalysis`.
4. The caller optionally runs `survival_assessor.assess(...)`/`external_validation_analyst.assess(...)` (independent branch, using the same `claims`) and, only if a real `ExpectationsGap` already exists, `expectations_analyst.interpret(expectations_gap, causal_analysis=causal_analysis, claims=claims, ...)`.
5. The caller runs `adversarial_analyst.challenge(causal_analysis, claims=claims, survival_assessment=..., ...)` and then `research_synthesizer.synthesize(causal_analysis, claims=claims, survival_assessment=..., adversarial_assessment=..., adversarial_challenges=..., ...)`, producing a real `ResearchSynthesis`.
6. A human authors a real `ScenarioSet` referencing `causal_analysis.analysis_id` directly (§9 — no synthesis reference needed here), producing a real `PayoffAssessment`, and later a real `ThesisVersion` referencing both `scenario_set_id` and, optionally, `research_synthesis_id`.

Every artifact from step 2 onward is real, persisted, and auditable; no fixture, no fabricated value, no step skips a PIT check.

### Flow 2 — `OpenWorldDiscoveryLead → explicit human nomination → bridge → research roles`

1. `extract_state_inception_leads(...)` (or a human directly) has already produced and stored a real `OpenWorldDiscoveryLead` with `company_id=None`, `security_id=None` (the common case for a genuinely open-world observation).
2. **Explicit human nomination (§6):** a person reads the lead's `claimed_state` and `supporting_evidence`, judges it worth investigating, and decides it concerns `company_id="ACME"`, `security_id="ACME"`. This judgment is never inferred by any code.
3. The human/script calls `bridge_open_world_lead_to_evidence(lead, company_id="ACME", security_id="ACME", documents=..., extractor=..., as_of=NOW, extracted_at=NOW, run_id="R2", ...)`. It resolves each `source_id` in `lead.supporting_evidence`, raising if `as_of < lead.publicly_available_at`. It calls `extractor.extract(document, ..., company_id="ACME", security_id="ACME", change_candidate_id=None, open_world_discovery_lead_id=lead.open_world_discovery_lead_id, ...)` once per resolved document (using the new field from §5). Returns `ExtractionResult`s exactly as in Flow 1.
4. From here on, the flow is **identical to Flow 1 steps 3-6**, with `change_candidate=None` passed to `causal_analyst.analyze(...)` instead of a real `ChangeCandidate` — the same already-real optional-`ChangeCandidate` parameter every role's own signature already provides for exactly this case.

The only differences between the two flows are (a) an explicit human identity-assignment step before the bridge call, and (b) `change_candidate_id=None`/`open_world_discovery_lead_id=<real id>` on the resulting claims instead of the reverse. Every downstream role call is byte-for-byte identical code.

---

## 11. Summary answers (required end-of-document form)

- **Exact missing contract:** resolve the real `SourceDocument`s already named on a `PROMOTED ChangeCandidate` (`primary_source_ids`/`secondary_source_ids`) or an `OpenWorldDiscoveryLead` (`supporting_evidence`) and call `EvidenceExtractor.extract()` once per document, with the discovery object's own `company_id`/`security_id` (required, real, on the candidate; explicitly human-supplied for the lead) and trigger-provenance id (`change_candidate_id` or, new, `open_world_discovery_lead_id`) passed straight through. Nothing past `CausalAnalysis` needs a bridge at all.
- **Proposed bridge API:** two free functions, `bridge_change_candidate_to_evidence` and `bridge_open_world_lead_to_evidence` (§7), in `research/discovery_bridge.py`. No class, no generic orchestrator, no `AnalysisTask`/`CognitionAssignment`/Attention Queue.
- **Whether persistence is needed:** no new persisted record. One additive `Optional[str]` field, `ResearchClaim.open_world_discovery_lead_id`, symmetric with the already-existing `change_candidate_id` (§3, §5).
- **Actual research-role order:** `EvidenceExtractor → CausalAnalyst` is the one required chain; `SurvivalRealityAssessor` and `ExternalValidationAnalyst` are independent of `CausalAnalysis` (needing only claims + company_id); `ExpectationsAnalyst` requires a separate, out-of-scope, already-real Phase 4 `ExpectationsGap`; `AdversarialAnalyst` and `ResearchSynthesizer` both require a real `CausalAnalysis` and treat every other component as legitimately `Optional` (§1).
- **PIT/evidence behavior:** bridge functions resolve only explicitly-named document ids (never a broader query), enforce `as_of >= candidate.evaluation_as_of` / `as_of >= lead.publicly_available_at` as one new local check each (reusing existing PIT helpers, inventing no new primitive), and return every `ExtractionResult` in full — rejected items, unknowns, and contradicting evidence are never filtered or reinterpreted as rejection (§4).
- **Proposed implementation slice:** one slice — the schema addition plus the two bridge functions and their focused tests (§8).
- **Whether the only remaining Operational V1 blocker afterward is Decision ↔ Portfolio-state linkage:** **yes.** With Gap 3 (Outcome/Postmortem) already designed and implemented, and Gap 1 (this document) designed, the sole remaining `MUST_BUILD_BEFORE_V1` item per `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` Part 4/Part 6 is Gap 2 — `HumanDecision` ↔ `PortfolioSnapshot`/`Position` linkage. Nothing in this design touches, narrows, or complicates that gap; it remains exactly as previously scoped (a structural reference/query function, no optimizer, no risk model).
- **Architecture conclusion:** `NO_ARCHITECTURE_CHANGE_REQUIRED`. Both proposed bridge functions live inside the existing Evidence & Research domain (§82.1), touch no invariant, introduce no new domain, and the one schema addition is purely additive (a new, defaulted, `Optional` field) with no change to any existing invariant or call site's required arguments. No capability found in this inspection contradicts `methodology_v2.4`.

---

## 12. Confirmation

No production code was written or modified. No canonical document (`ENGINE_SPEC.md`, `IMPLEMENTATION_PLAN.md`, `data_model.md`) was edited. `change_discovery/materiality.py` was not touched or reinterpreted; no `PROMOTED`/`REJECTED`/`PENDING` determination was rerun. `AnalysisTask`, `CognitionAssignment`, a generic Attention Queue, and a generic workflow engine were not introduced. The seven research roles were not redesigned — every signature cited above is quoted verbatim from the current, unmodified source. This document is the entire output of this task.
