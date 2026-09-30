# Method Change RFC: ExpectedEvent Resolution Ledger

**Status:** Approved by owner, 2026-09-29. Retroactively ratifies the mechanism built in commits `b9d04b7f`/`7e7fa121`/`297923d3`, contingent on the PIT fix below being applied at integration time (see Fix 3 in the correctness-fix queue). Does not modify `docs/ENGINE_SPEC.md` §38 or §46.1.

## Motivation

`docs/ENGINE_SPEC.md` §38 defines `ExpectedEvent.resolution_status` as a closed four-value fact but specifies no mechanism for determining it, revising it, or handling conflicting determinations. `docs/THESIS_WATCH_EVALUATION_DESIGN.md` §14 explicitly deferred "Slice D" pending a designed resolution mechanism; no such design was produced before implementation. This RFC supplies it after the fact.

## Approved methodology

1. **Append-only resolution ledger.** `ExpectedEventResolution` is a permanent record referencing an `ExpectedEvent` by id. It is never mutated after creation; `ExpectedEvent` itself is never mutated by it.
2. **Explicit supersession, not inference.** A resolution may declare `supersedes_resolution_ids` (zero or more prior, point-in-time-visible resolution *records* for the same `ExpectedEvent` — not necessarily heads at the time they are cited; effective heads are derived afterward from the complete point-in-time-visible supersession graph, per item 3). A single new resolution citing two or more currently-competing heads at once converges them into one authoritative state; citing only some of several competing heads leaves the uncited ones still active, correctly keeping the event `AMBIGUOUS` between the new resolution and whichever head was not cited. Supersession/convergence is never inferred from recency, confidence, source prestige, record insertion order, majority count, or model judgment — only from an explicit citation. No invariant requires a cited predecessor to currently be a head at citation time — none exists in the approved implementation, and none is added by this RFC.
3. **Structural head definition.** A point-in-time-visible resolution is a head if and only if no point-in-time-visible resolution's `supersedes_resolution_ids` names it.
4. **`EffectiveResolutionStatus`** — `NO_RESOLUTION` (zero heads as of T), `RESOLVED` (exactly one head), `AMBIGUOUS` (more than one incomparable head). This describes the state of the recorded resolution process, not a claim about reality.
5. **`RESOLVED`'s limited meaning.** One effective head — never interpreted as objective certainty, proof reality is perfectly known, or proof all evidence agrees.
6. **Multi-parent convergence.** A later resolution may supersede two or more competing heads at once. If that leaves exactly one head, the state becomes `RESOLVED`. The superseded records remain permanently available for audit/replay — convergence never erases the historical disagreement.
7. **Provenance safeguard.** A non-`UNKNOWN` result requires at least one cited `evidence_claim_id` or a `resolving_change_candidate_id`. This is an implementation-level integrity safeguard consistent with the engine's general provenance requirements — it establishes that a determination cites something, not that the determination is correct.
8. **Point-in-time requirement.** Every read of the ledger must state and consistently apply which of `RESEARCH_AS_OF(T)` / `OPERATIONAL_REPLAY_AS_OF(T)` it implements when selecting point-in-time-visible resolutions, using `as_of_time` for `RESEARCH_AS_OF` and `recorded_at` for `OPERATIONAL_REPLAY_AS_OF`, per `docs/data_model.md` §2.1 and `docs/THESIS_VERSION_SELECTION_DESIGN.md` §9's identical mapping for `ThesisVersion`.

## Explicitly not authorized by this RFC

An AI or automatic resolver (no code path may infer a result from anything but an explicit caller-supplied judgment); automatic construction of a new `ThesisVersion` from a resolution; any change to §38's own four-value `EventResolutionStatus` vocabulary; any change to §46.1's trigger rule.

## Relationship to Attention

`AMBIGUOUS_EVIDENCE` (`docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md`) consumes `EffectiveResolutionStatus.AMBIGUOUS` as an already-derived structural fact. The Attention layer does not, and must not, independently re-derive resolution ambiguity.

## Approval record

Approved by owner, 2026-09-29.
