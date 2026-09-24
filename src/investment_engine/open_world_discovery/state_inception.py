"""The one narrow V1 Open-World Discovery producer, per
docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md §12/§16 Slice A.

Enforces the same stage separation as every other LLM-assisted role in
this codebase (`causal_analyst.py`, `evidence_extractor.py`):

    TYPED INPUT (one already-ingested SourceDocument, optionally
    pre-segmented SourceChunks)
    -> LLM EXTRACTION              (self-supplied semantic_fn -- opaque, untrusted)
    -> STRICT SCHEMA VALIDATION    (this module -- deterministic, no LLM)
    -> TYPED OUTPUT                (OpenWorldDiscoveryLead(s), lead.py)

No ingestion, fetching, browsing, or crawling: the input is always an
already-stored `SourceDocument`. No new source types: the caller decides
which already-ingested documents to pass in (V1's own intended scope is
`EARNINGS_RELEASE`/`TRANSCRIPT`, per the design doc, but this module does
not itself filter by `source_type` -- that is the caller's own scoping
decision, kept out of this narrow function).

The LLM's raw output is never trusted for anything but proposing
`claimed_state` text and, optionally, a `chunk_id` it believes grounds
that text and/or an already-known `company_id`/`security_id`. This module
never trusts an LLM-supplied `chunk_id` unless it resolves to a REAL
chunk from the caller-supplied `chunks` set (mirrors `causal_analyst.py`'s
own "never trust an LLM-supplied value directly" discipline) -- every
`EvidenceReference` this module ever constructs is built from the real,
caller-supplied `SourceDocument`/`SourceChunk` objects, never from
LLM-invented identifiers. A malformed candidate (missing/blank
`claimed_state`, or a `leads` entry that is not even a dict) is silently
dropped -- not persisted, not a fatal error -- so one bad item in a batch
never aborts the rest. A malformed TOP-LEVEL response shape (not a dict,
or missing/non-list `"leads"`) raises: that is a caller/model-contract
violation, not a per-item defect.

The model is never asked to decide (and this module never reads, even if
supplied): expected return, who benefits, whether it is priced in,
portfolio action, causal certainty, promotion to research, a confidence
score, or a novelty score (docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md §7/§9/§10).

**Round 3 correction -- exact-extraction-replay identity, separated from
evidence identity (see lead.py's own "Round 3 correction" docstring for
the full four-concept distinction this fixes).** `input_hash` is now
computed ONCE per call to `extract_state_inception_leads`, over exactly
the dimensions that make two calls "the same extraction": the document
version, the exact set of chunks offered, and the extraction
configuration (`model_name`/`model_version`/`prompt_version`/
`methodology_version`) -- via `canonical_hash`, the same stable,
order-independent fingerprint `causal_analyst.py` already uses for its
own `input_hash`. Deliberately excludes `run_id` and `recorded_at`:
re-invoking the identical extraction under a different run or at a
different wall-clock time is still "the same extraction" for replay
purposes. Every lead this call produces shares that one `input_hash`
value; `open_world_discovery_lead_id` is derived as `f"{input_hash}-{index}"`
(`index` is the candidate's own position in the model's raw response --
positional, never derived from `claimed_state` wording), so replaying the
identical extraction naturally regenerates the identical lead ids and
collides on the repository's existing, unmodified duplicate-permanent-id
rejection -- no new repository query, no evidence-keyed uniqueness of any
kind. Changing model/prompt/methodology configuration changes
`input_hash`, so a reconfigured extraction over the same document never
collides with -- and never silently replaces -- the prior configuration's
own leads; both simply coexist, matching this codebase's universal
append-only, never-overwrite convention.

**What this does NOT solve, by design:** if the exact same extraction
(same `input_hash`) is replayed and produced zero leads the first time,
nothing records that the extraction already ran with that (empty)
result -- there is no lead to collide on. Re-running it again is harmless
(again produces zero leads, no duplicate, no error), just not detected as
"already attempted." Building a dedicated extraction-run record to close
this gap is deliberately deferred (docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md):
no real caller needs to answer "did we already scan this with zero
results" today, and adding that schema now would be exactly the
speculative infrastructure this project has repeatedly avoided elsewhere.
Also unsolved, deliberately: if the underlying LLM call is not perfectly
repeatable, a "replay" could return a different number or ordering of
candidates than the original call -- `input_hash` only guarantees replay
safety for a genuinely repeatable extraction (true for every deterministic
test double in this codebase's own tests, and the assumption V1 makes for
a real model call); a non-repeatable replay would at worst raise a
duplicate-id error on a position whose content actually changed (failing
closed, per this module's own immutability discipline), never silently
overwrite one.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Any, Optional, Protocol, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.open_world_discovery.lead import OpenWorldDiscoveryLead
from investment_engine.point_in_time.documents import SourceChunk, SourceDocument
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research.claims import EvidenceReference

__all__ = [
    "STATE_INCEPTION_QUESTION",
    "StateInceptionExtractionInputs",
    "StateInceptionSemanticFn",
    "extract_state_inception_leads",
]


STATE_INCEPTION_QUESTION = (
    "Does this source contain evidence of a meaningful state, behavior, relationship, "
    "workload, market condition, or mechanism that appears newly existent or newly real "
    "and is not representable by any metric or change-family this engine currently "
    "monitors? Propose zero or more distinct observations. For each: state only what is "
    "observed (never expected return, who benefits, whether it is priced in, portfolio "
    "action, causal certainty, or a confidence/novelty score)."
)


@dataclass(frozen=True)
class StateInceptionExtractionInputs:
    """The complete, explicit input set passed to the semantic function.
    Never assembled by querying "everything about this company" -- the
    caller chooses exactly which document (and, optionally, which of its
    already-segmented chunks) is in scope. `STATE_INCEPTION_QUESTION`
    (module-level, above) is the fixed, narrow question every semantic_fn
    implementation is expected to answer -- not itself passed through the
    LLM call by this module, since a real implementation composes its own
    prompt; kept here so the exact, canonical question is inspectable and
    testable in one place, per docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md §12."""

    document: SourceDocument
    chunks: tuple[SourceChunk, ...]


class StateInceptionSemanticFn(Protocol):
    """A caller-injected, opaque LLM-calling function. Its return value is
    completely untrusted."""

    def __call__(self, inputs: StateInceptionExtractionInputs) -> Any: ...


def _clean_optional_str(value: Any) -> Optional[str]:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _resolve_chunk_reference(raw_chunk_id: Any, chunks_by_id: dict[str, SourceChunk]) -> Optional[SourceChunk]:
    """Never trusts an LLM-supplied chunk_id directly -- only a value that
    resolves to a REAL, caller-supplied SourceChunk is ever used; anything
    else (an invented id, a non-string value) is treated exactly as if no
    chunk had been named at all."""
    if not isinstance(raw_chunk_id, str):
        return None
    return chunks_by_id.get(raw_chunk_id)


def extract_state_inception_leads(
    document: SourceDocument,
    *,
    chunks: Sequence[SourceChunk] = (),
    semantic_fn: StateInceptionSemanticFn,
    run_id: str,
    methodology_version: str,
    recorded_at: dt.datetime,
    model_name: str,
    model_version: str,
    prompt_version: str,
) -> tuple[OpenWorldDiscoveryLead, ...]:
    """Produces zero or more `OpenWorldDiscoveryLead`s from one already-
    ingested `SourceDocument`. Does not persist -- returns constructed
    objects for the caller to `add()` to a real
    `OpenWorldDiscoveryLeadRepository` (mirrors this codebase's existing
    pure-construction/separate-persistence split, e.g.
    `evaluate_change_candidate`/`record_change_candidate_evaluation`).

    `recorded_at` is a required, caller-supplied, deterministic input --
    no `datetime.now()` anywhere in this function. A lead's own
    `publicly_available_at` is `document.publicly_available_at` (the
    claimed state cannot have been knowable before its own source was);
    `ingested_at` is `recorded_at` (extraction and system-recording are
    treated as the same instant in this slice, matching the identical
    simplification `tests/research/causal_fixtures.add_fact_claim`
    already makes for `ResearchClaim`)."""
    require_timezone_aware("recorded_at", recorded_at)

    chunks_tuple = tuple(chunks)
    chunks_by_id = {chunk.chunk_id: chunk for chunk in chunks_tuple}

    # Extraction-replay identity (this module's own docstring): exactly the
    # input + configuration, never run_id/recorded_at -- computed once, shared
    # by every lead this call produces.
    input_hash = canonical_hash(
        {
            "document_version_id": document.document_version_id,
            "chunk_ids": sorted(chunks_by_id),
            "model_name": model_name,
            "model_version": model_version,
            "prompt_version": prompt_version,
            "methodology_version": methodology_version,
        }
    )

    raw_output = semantic_fn(StateInceptionExtractionInputs(document=document, chunks=chunks_tuple))

    if not isinstance(raw_output, dict) or not isinstance(raw_output.get("leads"), list):
        raise ValueError(
            "extract_state_inception_leads: semantic_fn must return a dict with a 'leads' list; "
            f"got {raw_output!r}"
        )

    leads: list[OpenWorldDiscoveryLead] = []
    for index, raw_item in enumerate(raw_output["leads"]):
        if not isinstance(raw_item, dict):
            continue
        claimed_state = _clean_optional_str(raw_item.get("claimed_state"))
        if claimed_state is None:
            continue

        chunk = _resolve_chunk_reference(raw_item.get("chunk_id"), chunks_by_id)
        evidence = EvidenceReference(
            source_id=document.document_version_id,
            source_chunk_id=chunk.chunk_id if chunk is not None else None,
            source_content_hash=chunk.content_hash if chunk is not None else document.content_hash,
        )

        leads.append(
            OpenWorldDiscoveryLead(
                open_world_discovery_lead_id=f"{input_hash}-{index}",
                run_id=run_id,
                methodology_version=methodology_version,
                company_id=_clean_optional_str(raw_item.get("company_id")),
                security_id=_clean_optional_str(raw_item.get("security_id")),
                claimed_state=claimed_state,
                supporting_evidence=(evidence,),
                publicly_available_at=document.publicly_available_at,
                ingested_at=recorded_at,
                recorded_at=recorded_at,
                model_name=model_name,
                model_version=model_version,
                prompt_version=prompt_version,
                input_hash=input_hash,
            )
        )

    return tuple(leads)
