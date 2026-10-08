# Design — Wiring `AlternativeHypothesis` + `ExpectationsMap` into `ThesisVersion` / `ThesisComparison`

**Status: DESIGN ONLY.** No production code, orchestration, or methodology change is made in this document or its companion commit. Per the task instruction, this stops before implementation.

**Implementation status (reconciled 2026-10-08, S0a):** `ThesisVariantPerceptionAssessment` is implemented in `src/investment_engine/thesis/variant_perception.py` (commit `0dedb4f`, whose message says "per approved wiring design"; this document itself records no approval), merged to `master` with PR #2 (`a918ec4`, 2026-09-29), together with the Expectations Map / Alternative Hypothesis subsystem (`16f6e46`). The status sentence above is preserved unchanged as this document's state when it was written.

**Documents/code inspected directly, in full, before writing this design:**

- `src/investment_engine/research/alternative_hypothesis.py` (schema + repository)
- `src/investment_engine/research/alternative_hypothesis_analyst.py` (generation/validation orchestration)
- `src/investment_engine/research/expectations_map.py` (schema + repository)
- `src/investment_engine/research/synthesis.py` (`ResearchSynthesis` schema)
- `src/investment_engine/research/adversarial.py` (`AdversarialChallenge` schema, `context_association_mismatch_reason`)
- `src/investment_engine/thesis/thesis_version.py` (`ThesisVersion` schema + repository, both slices)
- `src/investment_engine/decision/thesis_comparison.py` (`ThesisVersionComparison` + `assemble_thesis_version_comparison`)
- `src/investment_engine/decision/human_decision.py` (`HumanDecision` schema + repository)
- `src/investment_engine/underwriting/scenarios.py` (`ScenarioSet`/`ScenarioBranch` — the actual Bull/Base/Bear object; no separately-named "ScenarioSet" exists anywhere else)
- `src/investment_engine/point_in_time/temporal.py` (`require_timezone_aware`, `require_dependent_not_before_dependency`)
- `docs/PHASE_9_THESIS_OBJECT_DESIGN.md`, `docs/NEXT_COMPONENT_AFTER_THESIS_DESIGN.md`, `docs/DECISION_DISCIPLINE_CHECKPOINT.md` (house style and prior precedent for this exact kind of design document)
- Test fixtures/suites for all of the above (`tests/research/test_alternative_hypothesis_analyst.py`, `tests/research/test_expectations_map*.py`, `tests/research/test_end_to_end_integration.py`, `tests/decision/*`, `tests/thesis/*`) to confirm invariants match what the source actually enforces, not what a docstring merely claims.

No file was modified as part of writing this document except this one.

---

## 0. The single most important finding: a naming collision, not an architecture gap

The task's own boundary text says:

```text
ThesisComparison = structured comparison between thesis and alternatives/expectations
```

**This object does not exist under that name or that description anywhere in the codebase.** The only object actually named `ThesisComparison`-adjacent is `ThesisVersionComparison` (`decision/thesis_comparison.py`), and it does something categorically different: it is a **deterministic, backward-looking diff between two chronologically-ordered `ThesisVersion`s sharing the same `thesis_id`** (a "what changed since the human's own previous version of this same thesis" record), consumed by `HumanDecision`. It has no concept of "alternatives" at all — it was built before `AlternativeHypothesis`/`ExpectationsMap` existed, and none of its fields, helper functions, or tests reference either.

Per `CLAUDE.md`'s explicit instruction ("If implementation reality conflicts with the specification, surface the conflict explicitly rather than choosing a different design on your own"), this is surfaced rather than silently resolved by overloading `ThesisVersionComparison` with an unrelated second purpose (version-over-version diffing AND thesis-vs-alternatives comparison in one record would conflate two independent audiences and two independent "what changed" questions — "did the human's own view move?" vs. "how does the human's view relate to the competing views and the market's apparent view?").

**Conclusion of this section:** the thing the task calls "`ThesisComparison`" must be a **new, small, separate artifact** — never a repurposing of `ThesisVersionComparison`. This finding directly answers Q2 and Q8 below.

---

## 1. What exact information from `AlternativeHypothesis` and `ExpectationsMap` is useful downstream to a thesis?

From `AlternativeHypothesis` (per its current, real fields):

- `hypothesis_id`, `statement`, `mechanism`, `challenged_consensus_assumption` — identifies *which* competing causal model exists and *what specifically* it disputes. This is the raw material a human thesis-author needs to say "my thesis agrees/disagrees with this."
- `reflected_in_price: Optional[bool]` — **the single most important field for this wiring, and it already exists.** It is the adversarial-requirement #5 field ("is this already reflected in price"), and it is *exactly* the mechanism needed to answer "does the market already weight this view or not" — see §5 and §9 below. No new field is needed to represent "the market appears to place more weight on A than B": that is precisely what comparing two hypotheses' own `reflected_in_price` values already expresses.
- `status: AlternativeHypothesisStatus` (OPEN/SUPPORTED/WEAKENED/CONFIRMED/FALSIFIED) — tells a reader how much this hypothesis has actually earned, independent of whether the thesis agrees with it.
- `required_assumptions`/`expected_observable_consequences`/`falsifiers` — useful context for a human deciding *why* they agree/disagree, but not needed as stored fields on any new comparison record (a reader follows the reference).

From `ExpectationsMap`:

- `alternative_hypothesis_ids` — the complete roster of alternatives that were considered *for this company/as_of*, which is the set a human thesis-author's own classification must be checked against (see §6, the "unaddressed" invariant).
- `treated_as_meaningful_market_expectation`/`reverse_dcf_gap_status`/`valuation_date_gap_days` — tells a reader whether "the market's implied view" is even a meaningful, current concept at all *before* anyone tries to say a thesis is "underrepresented" relative to it. This is the concrete mechanism for satisfying Q4's "do not collapse UNKNOWN/underidentified expectations into a positive thesis."
- `expectations_interpretation_id` — reachable but not needed directly on the new artifact; a reader follows `ExpectationsMap` → `ExpectationsInterpretation` the same way every other consumer in this codebase already does.

**Nothing on either object needs to change.** Both were built with exactly the fields this wiring needs already present (confirmed by direct reading, not assumed).

---

## 2. Should `ThesisVersion` directly reference these artifacts, or should `ThesisComparison` be the integration point?

Neither `ThesisVersion` nor the existing `ThesisVersionComparison`. A **new artifact** is the integration point, for two independent reasons:

1. **`ThesisVersion` is deliberately closed.** Its own Slice 1 docstring states its four referenced objects (`ChangeCandidate`, `ScenarioSet`, `ResearchSynthesis`, `ValidatedAsymmetryAssessment`) as an enumerated, considered set, and is explicit that this record performs "no scoring, no classification, no heuristic dimension selection, no LLM behavior, no policy judgment." Adding `alternative_hypothesis_ids`/`expectations_map_id` fields directly onto `ThesisVersion` would make the *frozen human thesis itself* carry a live pointer into the Phase 5 research layer — meaning a `ThesisVersion`, once authored, could appear to "know about" alternatives that were only classified after the fact, or could be constructed without the classification ever happening at all, and nothing would ever check that every available alternative was addressed. Keeping `ThesisVersion` closed preserves the boundary the task itself asks for: `ThesisVersion = frozen human investment thesis`, full stop.
2. **`ThesisVersionComparison` already has a real, different job** (§0). Overloading it risks conflating "did my own view change since last time" with "how does my view relate to the alternatives and the market" — two different questions with two different natural cadences (the former only makes sense once a second `ThesisVersion` exists; the latter makes sense the moment the *first* `ThesisVersion` and an `ExpectationsMap` both exist).

The new artifact **references** an existing `ThesisVersion` by id (read-only, never mutates it, never causes one to be created) and is built the same way `assemble_thesis_version_comparison` is built today: a pure, deterministic assembly function over already-real, already-stored objects, with its own frozen output record and its own repository.

---

## 3. Preserving the stated boundary

```text
AlternativeHypothesis = plausible competing causal model         (unchanged)
ExpectationsMap       = inferred relationship to market expectations (unchanged)
ThesisVersion         = frozen human investment thesis            (unchanged — no new fields)
ThesisComparison       = structured comparison between thesis and alternatives/expectations
                         -> realized as a NEW artifact, since the existing "ThesisComparison"-
                            named object (ThesisVersionComparison) already means something else
```

No existing object's meaning is bent to fit a new purpose.

---

## 4. What the engine must NOT do, and how the design enforces each one structurally (not by convention alone)

| Must not | How this design prevents it |
|---|---|
| Auto-select the "best" hypothesis | The new artifact has **no ranking, no score, no "preferred"/"winning" field of any kind.** Every alternative that is addressed gets exactly one relationship label (§5); there is no comparator between labels. |
| Turn "variant" into "bullish" | The relationship vocabulary (§5) is symmetric and directionless — `ALIGNED`/`PARTIAL_OVERLAP`/`CONFLICTS`/`CONSIDERED_NOT_RELEVANT` say nothing about direction (up/down), only about causal agreement. Nothing in this design reads `reflected_in_price=False` as "therefore buy" — see the denylist note in §9. |
| Create a `ThesisVersion` automatically | The new artifact requires an **already-existing** `thesis_version_id` at construction time (its repository looks it up and rejects the write if it is missing, exactly like every other reference in this codebase) — it can never be the thing that brings a `ThesisVersion` into existence. |
| Treat disagreement with consensus as evidence of correctness | The artifact stores only: (a) which relationship label the human asserted, and (b) which `AlternativeHypothesis`/`ExpectationsMap` records existed. It never stores or computes a "the thesis is right because it disagrees with the market" field — that sentence, if ever written, is produced by a human reader combining two independently-stored facts, not by this system (§9). |
| Collapse UNKNOWN/underidentified expectations into a positive thesis | Handled explicitly in §7: whenever `expectations_map_id is None`, or the cited map's `treated_as_meaningful_market_expectation is False`, or an aligned hypothesis's own `reflected_in_price is None`, the design requires that state to propagate as `None`/absent, never defaulted to a value. |

---

## 5. Representing the five required relationship states

Two independent axes, never merged into one:

**Axis A — causal relationship between the thesis and a specific `AlternativeHypothesis`** (human-asserted, one label per alternative addressed):

```text
ALIGNED                 -- the thesis's causal view matches this hypothesis's mechanism
PARTIAL_OVERLAP         -- the thesis shares some mechanism/assumption with this hypothesis, but not fully
CONFLICTS               -- the thesis's causal view is incompatible with this hypothesis's mechanism
CONSIDERED_NOT_RELEVANT -- the human reviewed this hypothesis and judged it not applicable to the thesis
```

A thesis may be `ALIGNED` with one alternative, `PARTIAL_OVERLAP` with a second, and `CONFLICTS` with a third, all at once — this is a **one-row-per-(thesis, alternative) pair** design, not a single field on the thesis.

**Axis B — the market-relative state of whichever alternative(s) the thesis is `ALIGNED`/`PARTIAL_OVERLAP` with.** This axis needs **no new field anywhere**: it is read directly off that alternative's own, already-existing `reflected_in_price: Optional[bool]`:

```text
reflected_in_price = False  ->  not yet reflected in price  (the market-relative reading a reader would call
                                 "underrepresented"/"a live variant perception")
reflected_in_price = True   ->  already reflected in price  (the market-relative reading a reader would call
                                 "well represented"/"weak variant perception")
reflected_in_price = None   ->  not yet assessed -- UNKNOWN, never defaulted to either of the above
```

**"Expectations remain underidentified"** is not a third value on Axis B — it is a *precondition check* that happens before Axis B is even consulted (§7): if the `ExpectationsMap` itself is absent, non-meaningful, or the relevant `AlternativeHypothesis` was never assessed for `reflected_in_price`, Axis B is simply not available, and nothing is inferred in its place.

The combination of Axis A + Axis B, read by a human or a future reporting layer (never stored as a combined field), is exactly what produces sentences like "good causal thesis, weak variant perception" (§9, Case 2) without the system itself ever asserting that sentence.

---

## 6. Preserving provenance

A future reader, given only the new artifact's id, must be able to answer all four questions without following anything undocumented:

1. **Which alternative hypotheses were considered?** — `alternative_relationships` (one entry per alternative the human explicitly classified, each naming its `alternative_hypothesis_id`) **plus** `unaddressed_alternative_hypothesis_ids` (alternatives that were available in the cited `ExpectationsMap` but not explicitly classified). The repository-level invariant (§8) requires these two sets, together, to equal exactly `ExpectationsMap.alternative_hypothesis_ids` whenever an `ExpectationsMap` is cited — so a human cannot silently omit an inconvenient alternative without that omission being a visible, permanent, auditable fact (`unaddressed_alternative_hypothesis_ids` is not a place to hide a judgment; it is where an un-made judgment becomes visible instead of invisible).
2. **Which expectations map was available?** — `expectations_map_id` (`Optional[str]`; `None` is an honest, legitimate value when no map existed yet).
3. **Which thesis did the human ultimately author?** — `thesis_version_id` (required, resolved against the real `ThesisVersion`).
4. **What did the structured comparison conclude?** — there is no single "conclusion" field, by design (§4). The answer is the full `alternative_relationships` tuple itself: every relationship label, together with its required `rationale` (non-empty, "show your work," mirroring `ThesisVersion.thesis_horizon_rationale`'s and `ScenarioBranch.key_assumptions`'s own established discipline).

---

## 7. PIT rules

Exactly the existing `require_timezone_aware` / `require_dependent_not_before_dependency` mechanism, applied the same way `ThesisVersion`'s and `HumanDecision`'s own repositories already apply it — no new PIT primitive is needed:

- The new artifact's own `as_of_time`/`detected_at`/`ingested_at`/`recorded_at` must all be timezone-aware (`require_timezone_aware`).
- The referenced `ThesisVersion` must not be point-in-time *after* the new artifact (`require_dependent_not_before_dependency`, dependent = the new artifact, dependency = the `ThesisVersion`) — mirrors every existing reference check in `thesis_version.py`/`human_decision.py`.
- The referenced `ExpectationsMap` (when cited) must likewise point-in-time precede the new artifact.
- Every cited `AlternativeHypothesis` (both those in `alternative_relationships` and those in `unaddressed_alternative_hypothesis_ids`) must likewise point-in-time precede the new artifact.
- Company/security association is checked the same Optional-tolerant way `context_association_mismatch_reason`/`_require_matching_entity` already do everywhere else in this codebase: exact match on `company_id`, match-only-when-both-known on `security_id`.

No new temporal concept, no new tolerance window, no new "freshness" classification (consistent with the Round-2 hardening already done on `ExpectationsMap` itself — see `docs/` commit history on this branch).

---

## 8. UNKNOWN / underidentified handling — the concrete rule

Stated as an explicit, checkable rule rather than left implicit:

> A relationship label of `ALIGNED` or `PARTIAL_OVERLAP` on a hypothesis whose `reflected_in_price is None`, or a comparison whose `expectations_map_id is None`, or a comparison whose cited `ExpectationsMap.treated_as_meaningful_market_expectation is False`, **must never be read or reported as "the thesis is underrepresented" or "the thesis is well represented."** In all three cases, the honest state is: *the market-relative question cannot currently be answered* — not "leaning toward yes" or "leaning toward no."

This is enforced by never introducing a field that *could* default to a value in these cases: Axis B (§5) is computed by a reader at read time, directly from `AlternativeHypothesis.reflected_in_price`/`ExpectationsMap.treated_as_meaningful_market_expectation`, both of which are already `Optional`/honest-by-construction. There is nothing for this design to add that could silently paper over an absence, because the design adds no field that stands in for either of those two already-`Optional` values.

An `ExpectationsMap` with zero `alternative_hypothesis_ids` at all (a legitimate, already-tested state — see `test_expectations_map.py`'s `NoReverseDCFEvidenceTests`) simply produces an empty `alternative_relationships`/`unaddressed_alternative_hypothesis_ids` requirement — "there was nothing to compare against yet" is itself an honest, storable state, not an error.

---

## 9. Worked example — Snowflake-style acceptance walkthrough

Reusing the real objects and field names from this session's own Case 6 fixture (`tests/research/test_expectations_map_case_studies.py::Case6SnowflakeMotivatedTests`), which already builds exactly this pair of hypotheses from synthetic fixtures.

### Setup (already-real objects, all pre-existing on this branch)

- `AlternativeHypothesis` **A** (`hypothesis_id="A"`): *"AI commoditizes the managed data platform layer by making direct raw-data access sufficient for most workloads."*
- `AlternativeHypothesis` **B** (`hypothesis_id="B"`): *"AI increases demand for a governed, access-controlled data control plane rather than commoditizing it."*
- `ExpectationsMap` **EM-1**: `alternative_hypothesis_ids=("A", "B")`.

### Case 1 — thesis aligns with B; market appears to weight A more

The user's own scenario: *"market appears to place more weight on A than B."* Represented, without inventing any new field, as: **A**.`reflected_in_price = True` (the commoditization worry is already priced in — it is the thing the market is talking about), **B**.`reflected_in_price = False` (the governed-data-control-plane strengthening view is not yet reflected).

A human authors `ThesisVersion` **TV-1** (via the existing, unchanged `ThesisVersion` machinery — a real `ScenarioSet`, a real `ValidatedAsymmetryAssessment`, etc.). Separately, the human (or a future reviewed orchestration step) authors the new artifact:

```text
ThesisVariantPerceptionAssessment VPA-1:
  thesis_version_id        = "TV-1"
  expectations_map_id      = "EM-1"
  alternative_relationships = (
    { alternative_hypothesis_id: "A", relationship: CONFLICTS,
      rationale: "The thesis's causal model requires governed data to remain a durable enterprise
                  requirement even as raw-data-access tooling matures; this directly contradicts A's
                  premise that raw access becomes sufficient." },
    { alternative_hypothesis_id: "B", relationship: ALIGNED,
      rationale: "The thesis's causal mechanism is B's mechanism: AI training/inference workloads
                  require trusted, permissioned data, which strengthens (not weakens) the control-plane
                  role." },
  )
  unaddressed_alternative_hypothesis_ids = ()
```

**What the system has recorded:** two relationship labels and two rationales, referencing two real hypotheses and one real map. **What the system has NOT recorded, anywhere:** any field saying "B is true," "B is more likely," or any numeric conviction score. `AlternativeHypothesisStatus` on B is still `OPEN` (or whatever it independently, evidentially is) — VPA-1 does not touch it.

A reader combining VPA-1 (`ALIGNED` with B) with B's own `reflected_in_price=False` produces the sentence *"the thesis is aligned with a hypothesis the market does not yet appear to price in — a live variant perception."* That sentence exists only in the reader's synthesis, never as a stored field.

### Case 2 — same alignment, but the alternative is already priced in

Same TV-1, same relationship labels, but now **B**.`reflected_in_price = True` (evidence has since accumulated that the market has caught up to the governed-data-demand view — this is a real, independent update to B, made through the existing `with_status`/re-assessment path on `AlternativeHypothesis`, never through VPA-1).

VPA-1's own stored content is **unchanged** — the relationship label `ALIGNED` with B is still correct; the thesis's causal reasoning did not stop being right. Only the *market-relative* reading, computed fresh from B's current `reflected_in_price` at read time, changes: a reader now produces *"good causal thesis, weak variant perception"* — the exact phrase requested — **without any contradiction**, because:

- "good causal thesis" = Axis A = `ALIGNED` (a fact about causal agreement, stored, unchanged by market pricing).
- "weak variant perception" = Axis B = `reflected_in_price=True` (a fact about market pricing, read live, independent of Axis A).

Two independent, honestly-labeled facts, never merged into one contradictory-sounding field. This is the direct payoff of keeping Axis A and Axis B structurally separate (§5).

### Case 3 — expectations remain underidentified

If `EM-1.treated_as_meaningful_market_expectation` were `False` (or `EM-1` did not exist at all), VPA-1's `alternative_relationships` would be constructed identically (Axis A is independent of ReverseDCF availability), but any reader is required by §8's rule to report the market-relative half as *"cannot currently be assessed,"* never silently defaulted to "well represented" or "underrepresented."

---

## 10. Smallest implementation slice (for a future task — not built here)

Confirmed smallest option per Q8, in order of preference actually evaluated:

1. ~~Additive references on `ThesisVersion`~~ — rejected, §2.
2. ~~Additive references on the existing `ThesisVersionComparison`~~ — rejected, §0/§2 (wrong object; would conflate two purposes).
3. **A small, separate, new artifact — selected.**

Proposed shape (illustrative sketch only; field names/types to be finalized at implementation time against this doc):

```text
module: src/investment_engine/thesis/variant_perception.py   (new file, alongside thesis_version.py —
                                                                NOT under decision/, since this assesses
                                                                a single ThesisVersion's causal content,
                                                                independent of any BUY/SELL action)

ThesisAlternativeRelationshipType(Enum):
    ALIGNED
    PARTIAL_OVERLAP
    CONFLICTS
    CONSIDERED_NOT_RELEVANT

ThesisAlternativeRelationship (frozen dataclass):
    alternative_hypothesis_id: str
    relationship: ThesisAlternativeRelationshipType
    rationale: str                     # required, non-empty -- "show your work"
    # NOTE: reflected_in_price is deliberately NOT copied here -- a reader
    # follows alternative_hypothesis_id to the real AlternativeHypothesis,
    # exactly like ThesisVersion readers already follow scenario_set_id/
    # research_synthesis_id rather than duplicating fields.

ThesisVariantPerceptionAssessment (frozen dataclass):
    assessment_id: str
    run_id: str
    methodology_version: str
    company_id: str
    security_id: Optional[str]
    thesis_version_id: str                                  # required; the ThesisVersion being assessed
    expectations_map_id: Optional[str]                       # the ExpectationsMap available at assessment time
    alternative_relationships: tuple[ThesisAlternativeRelationship, ...]
    unaddressed_alternative_hypothesis_ids: tuple[str, ...]   # available (via the cited map) but not classified
    as_of_time / detected_at / ingested_at / recorded_at

ThesisVariantPerceptionAssessmentRepository (ABC): add / get / for_thesis_version

InMemoryThesisVariantPerceptionAssessmentRepository:
    constructor collaborators: thesis_versions, expectations_maps (Optional),
                               alternative_hypotheses (Optional)
    add() re-verifies, mirroring every existing repository in this codebase exactly:
      - thesis_version_id exists, company/security match, PIT precedes this assessment
      - expectations_map_id (if set) exists, company/security match, PIT precedes this assessment
      - every alternative_hypothesis_id referenced (in either alternative_relationships or
        unaddressed_alternative_hypothesis_ids) exists, company/security match, PIT precedes this assessment
      - no duplicate alternative_hypothesis_id across alternative_relationships +
        unaddressed_alternative_hypothesis_ids
      - when expectations_map_id is set: the UNION of {relationship ids} + unaddressed ids
        EQUALS exactly the cited ExpectationsMap.alternative_hypothesis_ids
        (the audit invariant from §6 — prevents silent cherry-picking)
```

No `ScenarioSet`/`ValidatedAsymmetryAssessment`/`HumanDecision` collaborator is needed — this artifact is deliberately orthogonal to the BUY/SELL decision layer.

This slice would need, when actually built: schema + repository (as sketched), tests mirroring this doc's own acceptance walkthrough (§9) as real test cases, and no changes anywhere else in the codebase.

---

## 11. Whether any methodology or architecture change is required

**`NO_ARCHITECTURE_CHANGE_REQUIRED`.**

Every field this design needs already exists on `AlternativeHypothesis`/`ExpectationsMap` (confirmed by direct reading, §1). `ThesisVersion` needs zero new fields (§2). The existing `ThesisVersionComparison` needs zero changes and keeps its own, already-shipped, orthogonal job (version-over-version diffing) untouched (§0). The only addition is one small, new, purely-additive module that reuses every existing PIT/entity-matching helper already established by every other repository in this codebase (§7, §10). No Phase 4-8 numeric methodology (ReverseDCF, mispricing, survival, payoff) is touched. No new scoring, ranking, or classification-of-correctness concept is introduced (§4).

The one genuine finding worth carrying forward explicitly (§0): the task's own term "`ThesisComparison`" does not name an existing object in this codebase (`ThesisVersionComparison` is a different thing) — this is a naming/scope clarification to make going forward, not an architecture change.
