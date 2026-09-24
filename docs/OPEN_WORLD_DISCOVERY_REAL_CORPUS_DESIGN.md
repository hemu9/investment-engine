# Open-World Discovery — Real Source Corpus Bootstrap (Design)

**Status:** Design + minimal importer. Not a crawler, not a general ingestion platform, not
promotion methodology. No production `OpenWorldDiscoveryLead`/`state_inception.py`/`evaluation.py`
change (verified: this task touches none of them).

**The limiting dependency, restated from the evaluation design's own §0:** this repository has
zero real, persistent `SourceDocument`s. This document designs the smallest path from a real
public document + explicit PIT metadata to the existing `SourceDocument`/`SourceChunk`
representation, frozen into a reproducible corpus the existing comparison harness can consume
unmodified.

## 0. Existing infrastructure inspected — what already exists, what is genuinely missing

Verified directly, not assumed:

```text
ALREADY EXISTS, REUSED AS-IS:
  SourceDocument / SourceChunk (point_in_time/documents.py)     -- schema, unchanged
  EvidenceReference (research/claims.py)                          -- unchanged
  InMemorySourceDocumentRepository                                 -- unchanged
  JsonlSourceDocumentRepository (point_in_time/storage_jsonl.py)  -- a REAL, working
      SourceDocumentRepository backend (read-all/write-all JSONL), not merely a demo --
      reused directly for corpus persistence (§5)
  content_hash() (RawDocumentContent.content_hash /
      SourceChunk.content_hash) -- real SHA-256, cryptographically verified against
      actual content at construction (__post_init__ raises on mismatch) -- reused directly
      for both document and chunk identity verification
  canonical_hash (_immutable.py)                                   -- reused for the corpus
      manifest's own frozen identity (§6), exactly as already reused for extraction-replay
      identity in state_inception.py/evaluation.py
  require_timezone_aware / validate_temporal_fields (point_in_time/temporal.py) -- reused
      unchanged for every timestamp this importer touches
  source_type as free text, SOURCE_TYPE_EVIDENCE_TIER (materiality.py) -- confirmed: no
      closed source-type enum exists anywhere; the importer does not invent one either

GENUINELY MISSING, IMPLEMENTED IN THIS TASK (§C):
  JsonlSourceChunkRepository        -- no chunk-persisting storage backend exists at all;
                                       JsonlSourceDocumentRepository has no chunk counterpart
  a deterministic chunker           -- no function anywhere splits a SourceDocument's raw text
                                       into SourceChunks; every existing SourceChunk in this
                                       codebase is hand-constructed by a test fixture
  a manifest-driven importer        -- no document-import function of any kind exists
```

Nothing above replaces working infrastructure — the importer is additive: two new small modules
(`corpus_import.py`, a `JsonlSourceChunkRepository` addition to `storage_jsonl.py`) reusing every
existing schema/repository/hash/temporal primitive unchanged.

## Part A — Corpus import design

### A.1 Inputs: local files + an explicit manifest

```text
corpus/
  manifest.json
  documents/
    <file referenced by each manifest entry's own document_path>
```

**The manifest is the sole source of truth for every fact that cannot be proven from the file
itself.** Per manifest document entry:

```text
document_version_id        required -- this document version's own permanent identity (chosen
                            by the corpus curator, e.g. "SEC-8K-ACME-2026-06-15"). Reused
                            unmodified as SourceDocument.document_version_id.
source_id                  optional, defaults to document_version_id (matches
                            make_document()'s own existing fixture convention,
                            tests/point_in_time/fixtures.py) -- the logical series this
                            version belongs to, for a later genuine restatement to share.
source_type                required, free text (no closed enum exists, §0) -- e.g.
                            "EARNINGS_RELEASE"/"TRANSCRIPT" for V1's own intended scope
                            (docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md §12).
source_locator              required -- a citation string (e.g. a public filing's own URL or
                            accession identifier). Stored verbatim as
                            SourceDocument.document_location -- inert descriptive text, never
                            fetched, executed, or interpreted by the importer (mirrors
                            EvidenceReference.locator_note's own "never interpreted" rule,
                            docs/ENGINE_SPEC.md §16).
company_id                  optional -- populated only when already known; absence remains valid
                            (no fuzzy inference, matching OpenWorldDiscoveryLead's own
                            company_id/security_id optionality).
security_id                  optional, same rule.
publicly_available_at        REQUIRED, explicit, ISO-8601 timezone-aware -- the one fact this
                            entire design exists to protect (§A.2). Import is REJECTED, not
                            defaulted, if absent.
retrieved_at                 REQUIRED, explicit, ISO-8601 timezone-aware -- when the curator
                            actually obtained this file from its public source. Becomes
                            SourceDocument.ingested_at.
source_published_at          optional -- the document's own self-declared publication date,
                            when known and distinct from publicly_available_at.
document_path                required -- path to the raw text file, relative to the manifest's
                            own directory.
```

`recorded_at` is deliberately **not** a manifest field — it is a property of *when the import
run happened*, supplied explicitly by the caller of `import_corpus()` (§C), never read from the
manifest and never defaulted to a hidden `datetime.now()` (matching every other producer in this
codebase, e.g. `extract_state_inception_leads`'s own required `recorded_at` parameter).

### A.2 Never infer PIT truth from file metadata

`import_corpus()` never reads a file's own filesystem creation/modification timestamp, and never
uses the moment the importer happens to run as a substitute for `publicly_available_at`. A
manifest entry missing `publicly_available_at` or `retrieved_at` is **rejected outright** (the
whole entry fails to import, nothing partially written) — never defaulted, never inferred,
never silently treated as "available now."

### A.3 Deterministic document identity, exact-replay idempotency

`document_version_id` is the manifest's own explicit, curator-chosen identity — reused verbatim,
never re-derived, exactly matching Phase 1's existing convention that `document_version_id` is
"the immutable identity of THIS specific ingested version" (`documents.py`'s own docstring).
Re-importing the identical manifest entry must be safe and must not create a second document
under a different identity. The rule, verified against what `SourceDocument.__post_init__`
already enforces (`content_hash` must equal `raw_content.content_hash()`, structurally, not by
convention):

```text
document_version_id NOT already present  -> import normally
document_version_id already present,
  recomputed content_hash MATCHES         -> no-op (already imported; not an error, not a
                                              duplicate) -- exact replay idempotency
document_version_id already present,
  recomputed content_hash DIFFERS          -> REJECTED, loudly: the manifest is claiming the
                                              same permanent identity for genuinely different
                                              content, which document_version_id's own
                                              immutability guarantee forbids. A genuine new
                                              version needs its own new document_version_id
                                              (optionally sharing source_id) -- never inferred
                                              or auto-incremented by this importer.
```

No identity is ever derived from LLM output — nothing in this importer calls an LLM at all.

### A.4 Deterministic chunking

No deterministic chunker exists anywhere in this codebase (§0) — implemented here as the
smallest one appropriate for already-normalized plain text: split on blank-line paragraph
boundaries, then greedily group consecutive paragraphs into chunks up to a fixed character
budget (`chunk_size_chars`, a plain parameter, not a hidden constant), preserving original order.
Deliberately **not** semantic/embedding-based (explicit instruction). Each chunk's identity is
`f"{document_version_id}-chunk-{ordinal}"` — positional and content-independent, so re-chunking
the identical text with the identical `chunk_size_chars` always reproduces the identical
`chunk_id` sequence; each chunk's `content_hash` is the real, cryptographically-verified
`RawDocumentContent.content_hash()` over that chunk's own exact text (identical mechanism
`SourceChunk.__post_init__` already enforces structurally). A chunk's own
`publicly_available_at`/`ingested_at`/`recorded_at` are inherited directly from its parent
document — this importer has no finer-grained real-world knowledge than "the whole document
became available at T," and does not fabricate a more precise one.

### A.5 Persistence

`JsonlSourceDocumentRepository` (`point_in_time/storage_jsonl.py`) already exists and is a real,
working `SourceDocumentRepository` backend — reused directly, unmodified, for document
persistence. Its one gap: **no chunk-persisting counterpart exists**. Added:
`JsonlSourceChunkRepository`, the smallest possible extension — same file, same
read-all/write-all-per-call simplicity, same `SourceChunkRepository` interface, so a later
benchmark command can reload the exact same corpus (documents AND chunks) from two plain JSONL
files. No database is introduced.

### A.6 Corpus manifest immutability / freezing

`import_corpus()` returns a `CorpusImportResult` carrying `manifest_hash` —
`canonical_hash(manifest_dict)` (the same stable, order-independent fingerprint
`state_inception.py`/`evaluation.py` already use for extraction-replay identity, reused
unmodified) over the ENTIRE manifest content (every document entry, in full). A later benchmark
run records which `manifest_hash` it used; comparing hashes is how "did the corpus membership
silently change since this benchmark ran" is answered — not by re-inspecting file timestamps or
trusting that no one edited `manifest.json`. This is a hash-based identity check, not a mutable
"frozen" flag stored anywhere — consistent with this codebase's own "recompute, never mutate a
status" convention (`point_in_time/temporal.py`'s own docstring; `MethodologyVersion`'s
lineage-tail derivation).

## Part B — Corpus selection protocol

**Defined before any Open-World Discovery output is examined — this section is written and
frozen before Part D/E run anything.**

```text
Selection universe:        a preregistered, fixed company/security list (§18 unresolved: the
                            exact list depends on which real documents are actually obtainable,
                            §D -- but whichever list is used must be written down BEFORE
                            documents are fetched, not chosen post hoc to include a document
                            already known to matter).
Date range:                a fixed, explicit calendar window, stated in the manifest itself
                            (not "whatever we happened to find").
Document types:             EARNINGS_RELEASE / TRANSCRIPT only, per
                            docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md §12's own V1 scope.
Inclusion criteria:         every qualifying document of the above types, for every
                            universe company, publicly available within the date range --
                            not a hand-picked subset.
Exclusion criteria:         any document whose publicly_available_at cannot be established
                            from an authoritative source (§A.2 already rejects these at
                            import time, so exclusion is structurally enforced, not a
                            separate manual step); any document for a company/security
                            outside the preregistered universe.
Missing documents:          recorded as a gap, not silently skipped -- if a universe
                            company/date-range combination has no obtainable qualifying
                            document, the manifest (or an accompanying note) says so
                            explicitly rather than the corpus quietly being smaller than the
                            universe implies.
Freezing point:             membership is frozen the moment manifest.json is committed/hashed
                            (§A.6) -- specifically BEFORE any structured or baseline output is
                            examined. No document may be added or removed after that point for
                            a given benchmark run without producing a new, distinctly-hashed
                            manifest.
```

**Never:** selecting a document because it is already known to precede an important development
(Meta Muse or otherwise) — that would be outcome-conditioned corpus selection, exactly what this
protocol exists to prevent. Meta Muse remains usable only as one retrospective sanity case
alongside an otherwise-generic corpus (`docs/OPEN_WORLD_DISCOVERY_V1_DESIGN.md` §12,
unchanged) — never as the reason a corpus was assembled.

**Target size:** 20-50 real documents for the first empirical run, if obtainable without
building ingestion infrastructure — a target, not a requirement; fabricating documents to reach
it is explicitly forbidden (§D).

## C. Implementation

```text
src/investment_engine/point_in_time/corpus_import.py    -- CorpusManifest/CorpusDocumentEntry
                                                            parsing, the deterministic chunker,
                                                            import_corpus()
src/investment_engine/point_in_time/storage_jsonl.py     -- + JsonlSourceChunkRepository (added
                                                            to the existing file, alongside the
                                                            existing JsonlSourceDocumentRepository)
```

`import_corpus(manifest_path, *, documents_root, documents, chunks, recorded_at,
chunk_size_chars=DEFAULT) -> CorpusImportResult` — a narrow function, not a CLI framework (no
argparse/click dependency added); a real CLI entry point, if ever wanted, is a thin wrapper
around this same function, added only when a real caller needs one.

## 16. Populating a real corpus (this task)

Not performed. Exact blocker: this assistant cannot generate or guess URLs to fetch third-party
document content on its own initiative (a hard constraint on this session, independent of and in
addition to this task's own "do not build a crawler" instruction), and no real source files or
URLs were supplied by the user for this task. Per the task's own explicit fallback ("If no real
files are available, STOP after the importer and report exactly what files/metadata must be
supplied"), Part D/E are not attempted. What is needed to proceed, exactly:

```text
Either:
  (a) local text files for real EARNINGS_RELEASE/TRANSCRIPT documents, plus, per document,
      the manifest fields §A.1 requires (publicly_available_at and retrieved_at above all --
      the two fields this design will reject an import without); or
  (b) specific public URLs the user wants fetched, which this assistant can then retrieve
      (still not "building a crawler" -- fetching user-supplied URLs, not self-directed
      web traversal) and turn into manifest entries with the user's help establishing each
      document's own true publicly_available_at.
```

## 17. Explicit non-goals

An internet crawler or browser-automation subsystem; a general document-ingestion platform;
LLM involvement anywhere in ingestion; automatic public-time inference from file metadata;
semantic/embedding-based chunking; a database; lead promotion/rejection methodology; Attention
routing; cross-source semantic dedup; causal propagation; ChangeCandidate conversion; Thesis
Watch integration; portfolio actions.

## 18. Unresolved questions

1. The exact preregistered company/security universe and date range (Part B) are not fixed in
   this document — they depend on which real documents actually become obtainable (§16), and
   fixing them against a corpus of size zero would be inventing detail with nothing to anchor it.
2. Whether `chunk_size_chars`'s default value is well-chosen for real transcripts/filings can only
   be judged once real documents exist to chunk.
