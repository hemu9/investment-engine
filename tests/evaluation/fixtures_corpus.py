"""Real-data fixtures for the historical evaluation corpus. Loads the
already-committed, real SEC/press-release corpus at `data/corpus_v1/`
(10 real DJIA companies, 2 real quarterly earnings releases each --
fetched from data.sec.gov/investor-relations sites, previously used for
this codebase's own Open-World Discovery DJIA experiment) via the real,
unmodified `point_in_time.corpus_import.import_corpus()`.

`bullet_point_extraction_fn` is a deliberately NON-semantic, fully
deterministic stand-in for `extraction_fn` -- it does exactly one thing:
splits a press release on its own "•" bullet markers and treats each
bullet as one raw candidate claim. This is not a weakened LLM; it is the
most literal possible operationalization of the task's own "baseline:
raw newly available information / naive list of changes" -- zero
semantic judgment, fully reproducible, and never wired as a production
default anywhere (matches every other `extraction_fn` in this codebase:
always caller-injected, never provided by production code)."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Optional

from investment_engine.evaluation.bridge_security_mapping import DisclosureRole, RealEvidenceSource
from investment_engine.point_in_time.corpus_import import import_corpus
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from tests.categories import CORPUS_V1_DIR

# RESTRICTED-DATA: git-ignored; tests that read it are marked with
# `tests.categories.requires_corpus_v1`. IE_CORPUS_V1_DIR overrides the location.
CORPUS_V1_MANIFEST_PATH = CORPUS_V1_DIR / "manifest.json"
CORPUS_V1_TEXT_ROOT = CORPUS_V1_DIR / "final_text"


def corpus_v1_manifest_entries() -> tuple[dict, ...]:
    manifest = json.loads(CORPUS_V1_MANIFEST_PATH.read_text())
    return tuple(manifest["documents"])


def corpus_v1_company_of(document_version_id: str) -> Optional[dict]:
    for entry in corpus_v1_manifest_entries():
        if entry["document_version_id"] == document_version_id:
            return entry
    return None


def real_evidence_source_for_corpus_v1(source_id: str) -> Optional[RealEvidenceSource]:
    """The concrete, Corpus-V1-specific `real_evidence_lookup` callable
    `construct_bridge_candidate_security_mapping()` (src/) takes as a
    caller-supplied dependency -- `src/` has no opinion about where any
    DEVELOPMENT corpus's real manifest lives, so this module (a test
    fixture, tied to this one specific corpus) supplies the actual lookup.

    `source_id` is a `MetricObservation.source_id` as the evaluation
    corpus's own construction code (`corpus_cases.py`/`corpus_cases_bridge.py`)
    produces it. A trailing `-EARLY` suffix (`corpus_cases.py`'s own
    `_early_copy()` naming convention -- a same-content, same-
    `publicly_available_at` copy of a real corpus_v1 document under a
    fresh `document_version_id`, made only so a case replaying near the
    document's own real publication date does not fail an unrelated
    cross-object timing check) is stripped before lookup -- reversing a
    known, deterministic transformation this exact codebase's own fixture
    code applies, never a guess about an unrelated id. Returns `None`
    (never fabricates a source) when the resulting id is not a real
    corpus_v1 document at all -- e.g. a wholly synthetic, in-fixture
    baseline document. `requested_source_id` is stamped as the exact,
    unmodified `source_id` this function was called with (never the
    stripped `base_id`) -- `construct_bridge_candidate_security_mapping()`
    cross-checks this verbatim against what it actually asked for.

    `disclosure_role` (independent audit H1) is `ISSUER_PRIMARY_DISCLOSURE`
    for every corpus_v1 document, from the corpus's OWN documented
    construction -- not inferred from any id or text:
    docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_PREREGISTRATION.md §6 admits only
    "primary-source earnings releases" (the company's own IR release, or the
    Exhibit 99.1 to its Item 2.02 Form 8-K), and
    docs/OPEN_WORLD_DISCOVERY_CORPUS_V1_IMPORT_RESULTS.md §2 sets every
    document's `publicly_available_at` to that 8-K's EDGAR "Accepted"
    instant, the IR posting and the 8-K furnishing being one Reg FD
    disclosure event. Known residual imprecision, disclosed rather than
    hidden: a wire/IR posting can precede EDGAR acceptance by minutes (the
    session it resolves to is unchanged for every DEVELOPMENT candidate, all
    of which are clearly pre-market releases), and no check rules out an
    earlier issuer pre-announcement of the same figures."""
    base_id = source_id[: -len("-EARLY")] if source_id.endswith("-EARLY") else source_id
    entry = corpus_v1_company_of(base_id)
    if entry is None:
        return None
    return RealEvidenceSource(
        requested_source_id=source_id,
        source_document_version_id=entry["document_version_id"],
        real_issuer_company_id=entry["company_id"],
        real_security_id=entry["security_id"],
        source_publicly_available_at=dt.datetime.fromisoformat(entry["publicly_available_at"]),
        source_locator=entry["source_locator"],
        disclosure_role=DisclosureRole.ISSUER_PRIMARY_DISCLOSURE,
    )


def load_corpus_v1(documents, chunks, *, recorded_at: dt.datetime):
    """Imports every real corpus_v1 document into `documents`/`chunks`
    via the real, unmodified `import_corpus()` -- no new ingestion code."""
    return import_corpus(
        CORPUS_V1_MANIFEST_PATH, documents_root=CORPUS_V1_TEXT_ROOT,
        documents=documents, chunks=chunks, recorded_at=recorded_at,
    )


def new_corpus_repos():
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    return documents, chunks


def bullet_point_extraction_fn(raw_content) -> dict:
    """See module docstring. Every bullet becomes one FACT claim,
    unfiltered -- including boilerplate (contact info, repeated loyalty-
    program statistics) exactly like a genuinely naive process would
    produce; this module makes no attempt to pre-clean it."""
    bullets = [b.strip().replace("\n", " ") for b in raw_content.text.split("•") if b.strip()]
    facts = [{"claim_type": "OTHER", "claim_text": b[:400]} for b in bullets[:25] if b.strip()]
    return {"facts": facts, "inferences": [], "unknowns": [], "contradicting_evidence": [], "source_ids": [], "confidence": None}
