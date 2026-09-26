"""The Discovery → Research bridge, per
docs/DISCOVERY_RESEARCH_BRIDGE_V1_DESIGN.md.

Two thin, stateless functions — not a class, not an orchestrator, not a
workflow engine. Each resolves the real `SourceDocument`s already named
on a discovery object (a `PROMOTED` `ChangeCandidate`'s
`primary_source_ids`/`secondary_source_ids`, or an
`OpenWorldDiscoveryLead`'s `supporting_evidence`) and calls the existing,
unmodified `EvidenceExtractor.extract()` once per resolved document. No
new evidence-resolution query is introduced: only ids already explicitly
named on the discovery object are ever resolved — never "every document
about this company."

Neither function reruns or reinterprets Change Discovery materiality
(`change_discovery/materiality.py` is not imported here at all); a
`ChangeCandidate`'s own already-computed `status` is read, never
recomputed. Neither function infers `company_id`/`security_id` for the
open-world path — that is an explicit, caller-supplied human judgment
(§6 of the design doc), never read from `lead.company_id`/
`lead.security_id` even when those happen to already be non-`None`, so a
call site is always an honest, visible assertion of identity, never an
implicit fallback.

Deliberately does NOT introduce a persisted "run"/"intake" record: every
Phase 5 role already carries its own `run_id`/`model_name`/
`model_version`/`prompt_version` directly on its own output record (the
same denormalized-metadata convention used throughout this codebase), so
one shared `run_id` string passed to every call this module makes already
gives free, reconstructible run correlation with zero new schema (design
doc §3-4). Deliberately does NOT introduce `AnalysisTask`,
`CognitionAssignment`, an Attention Queue, or any generic workflow
engine — none of the seven Phase-5 research roles is redesigned, called
automatically, or scheduled by this module; a human or a short script
makes every subsequent role call directly, exactly as it already could
before this module existed.

Not exported from `investment_engine.research`'s own top-level
`__init__.py`: this module is the one place in the `research` package
that imports both `investment_engine.change_discovery` and
`investment_engine.open_world_discovery` (the latter itself already
depends on `investment_engine.research.claims`), and keeping that
cross-package edge out of the package's own eagerly-executed `__init__.py`
avoids introducing a fragile import-order dependency into it. Callers
import this module directly (`investment_engine.research.discovery_bridge`),
the same qualified-path convention already used elsewhere in this
codebase's own test suite.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from investment_engine.change_discovery.change_candidate import ChangeCandidate
from investment_engine.change_discovery.enums import CandidateStatus
from investment_engine.open_world_discovery.lead import OpenWorldDiscoveryLead
from investment_engine.point_in_time.documents import SourceDocumentRepository
from investment_engine.point_in_time.errors import ProvenanceError
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research.errors import DiscoveryBridgeValidationError
from investment_engine.research.evidence_extractor import EvidenceExtractor, ExtractionResult

__all__ = [
    "bridge_change_candidate_to_evidence",
    "bridge_open_world_lead_to_evidence",
]


def _require_non_blank(name: str, value: Optional[str]) -> None:
    if not value or not value.strip():
        raise DiscoveryBridgeValidationError(f"{name} must be a non-empty string, got {value!r}")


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
    """One `ExtractionResult` per real `SourceDocument` named on
    `candidate.primary_source_ids` (plus `secondary_source_ids` when
    `include_secondary_sources=True`). `company_id`/`security_id`/
    `change_candidate_id` are read directly off `candidate` — already
    real, required fields on that object — and passed straight through to
    every `extractor.extract()` call, never re-derived.

    Requires `candidate.status is CandidateStatus.PROMOTED` — an
    unpromoted candidate is not a V1 discovery signal at all, mirroring
    `thesis_watch.evaluation.evaluate_change_candidate`'s identical,
    already-established precedent for the same object. Never recomputes
    or reinterprets materiality; only reads the already-decided `status`
    field.

    Raises `DiscoveryBridgeValidationError` if `as_of` precedes
    `candidate.evaluation_as_of` (the discovery object's own research
    perspective cannot be reached before that perspective itself was
    established), and `ProvenanceError` if any named `source_id` does not
    resolve to a real, already-stored `SourceDocument` version — this
    function never silently skips a named source. Every further PIT check
    (a document not yet `publicly_available_at` as of `as_of`) is
    performed by the unmodified `EvidenceExtractor.extract()` itself.
    """
    if candidate.status is not CandidateStatus.PROMOTED:
        raise DiscoveryBridgeValidationError(
            f"bridge_change_candidate_to_evidence requires a PROMOTED ChangeCandidate; "
            f"{candidate.candidate_id!r} has status {candidate.status.value} -- an unpromoted candidate is not a "
            "V1 discovery signal at all (mirrors thesis_watch.evaluation.evaluate_change_candidate's identical "
            "precedent)"
        )

    require_timezone_aware("as_of", as_of)
    require_timezone_aware("extracted_at", extracted_at)
    if as_of < candidate.evaluation_as_of:
        raise DiscoveryBridgeValidationError(
            f"ChangeCandidate {candidate.candidate_id!r}'s own evaluation_as_of ({candidate.evaluation_as_of}) is "
            f"after this bridge call's as_of={as_of} -- cannot resolve evidence for a research perspective that "
            "precedes the discovery evaluation itself"
        )

    source_ids = tuple(candidate.primary_source_ids)
    if include_secondary_sources:
        source_ids = source_ids + tuple(candidate.secondary_source_ids)

    results = []
    for source_id in source_ids:
        document = documents.get_version(source_id)
        if document is None:
            raise ProvenanceError(
                f"ChangeCandidate {candidate.candidate_id!r} references source_id {source_id!r}, which does not "
                "exist -- bridge_change_candidate_to_evidence never silently skips a named source"
            )
        results.append(
            extractor.extract(
                document,
                as_of=as_of,
                extracted_at=extracted_at,
                company_id=candidate.company_id,
                security_id=candidate.security_id,
                change_candidate_id=candidate.candidate_id,
                run_id=run_id,
                methodology_version=methodology_version,
                model_name=model_name,
                model_version=model_version,
                prompt_version=prompt_version,
            )
        )
    return tuple(results)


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
    """One `ExtractionResult` per real `SourceDocument` named in
    `lead.supporting_evidence`. `company_id`/`security_id` are REQUIRED,
    caller-supplied arguments — the explicit human nomination decision
    (design doc §6) — and are NEVER read from `lead.company_id`/
    `lead.security_id`, even when those happen to already be non-`None`,
    so the call site is always an honest, visible assertion of identity,
    never an implicit fallback. `OpenWorldDiscoveryLead.company_id`/
    `security_id` remain `Optional` on the schema itself; this function
    does not require them to be set on the lead, and does not mutate or
    otherwise touch the lead's own stored record.

    Raises `DiscoveryBridgeValidationError` if `company_id` is blank, or
    if `as_of` precedes `lead.publicly_available_at`, and `ProvenanceError`
    if any named `source_id` does not resolve to a real, already-stored
    `SourceDocument` version. Every resulting claim carries
    `open_world_discovery_lead_id=lead.open_world_discovery_lead_id` and
    `change_candidate_id=None` — the open-world sibling of the
    closed-world path's trigger-provenance field.
    """
    _require_non_blank("company_id", company_id)
    require_timezone_aware("as_of", as_of)
    require_timezone_aware("extracted_at", extracted_at)
    if as_of < lead.publicly_available_at:
        raise DiscoveryBridgeValidationError(
            f"OpenWorldDiscoveryLead {lead.open_world_discovery_lead_id!r}'s own publicly_available_at "
            f"({lead.publicly_available_at}) is after this bridge call's as_of={as_of} -- cannot resolve evidence "
            "for a research perspective that precedes the lead itself becoming knowable"
        )

    seen_source_ids: list[str] = []
    for reference in lead.supporting_evidence:
        if reference.source_id in seen_source_ids:
            continue
        seen_source_ids.append(reference.source_id)

    results = []
    for source_id in seen_source_ids:
        document = documents.get_version(source_id)
        if document is None:
            raise ProvenanceError(
                f"OpenWorldDiscoveryLead {lead.open_world_discovery_lead_id!r} references source_id "
                f"{source_id!r}, which does not exist -- bridge_open_world_lead_to_evidence never silently skips "
                "a named source"
            )
        results.append(
            extractor.extract(
                document,
                as_of=as_of,
                extracted_at=extracted_at,
                company_id=company_id,
                security_id=security_id,
                change_candidate_id=None,
                open_world_discovery_lead_id=lead.open_world_discovery_lead_id,
                run_id=run_id,
                methodology_version=methodology_version,
                model_name=model_name,
                model_version=model_version,
                prompt_version=prompt_version,
            )
        )
    return tuple(results)
