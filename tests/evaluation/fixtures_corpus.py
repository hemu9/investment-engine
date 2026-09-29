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

from investment_engine.point_in_time.corpus_import import import_corpus
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository

_REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_V1_MANIFEST_PATH = _REPO_ROOT / "data" / "corpus_v1" / "manifest.json"
CORPUS_V1_TEXT_ROOT = _REPO_ROOT / "data" / "corpus_v1" / "final_text"


def corpus_v1_manifest_entries() -> tuple[dict, ...]:
    manifest = json.loads(CORPUS_V1_MANIFEST_PATH.read_text())
    return tuple(manifest["documents"])


def corpus_v1_company_of(document_version_id: str) -> Optional[dict]:
    for entry in corpus_v1_manifest_entries():
        if entry["document_version_id"] == document_version_id:
            return entry
    return None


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
