"""Point-in-time replay: a five-minute tour of what the engine guarantees.

    python examples/point_in_time_replay.py        (or: PYTHONPATH=src python3 examples/point_in_time_replay.py)

Everything here is SYNTHETIC. The companies (ACME-SYNTH, BETA-SYNTH, GAMMA-SYNTH) and their numbers are made up.
The script needs no network, no API key, no LLM and no restricted data. It uses only the package's public API, and
its output is deterministic: tests/examples/test_point_in_time_replay.py checks it against
examples/point_in_time_replay.out.

It shows five things:
  1. A fact becomes visible only once it was public, and a restatement adds a new record instead of overwriting.
  2. RESEARCH_AS_OF (what was public at T) and OPERATIONAL_REPLAY_AS_OF (what this system had recorded by T) give
     different, equally correct answers for a backfilled fact. See docs/data_model.md §2.1.
  3. Every stored fact traces back to a document, a text span and a content hash.
  4. Inputs that would break those guarantees are refused with an error, and nothing is stored.
  5. Change Discovery computes a change deterministically, but with no materiality rule configured it makes no
     materiality judgment. Missing or conflicting data gives an explicit non-answer, never a guess.
"""

import datetime as dt

from investment_engine.change_discovery import (
    ChangeDiscoveryEngine,
    ChangeFamily,
    InMemoryChangeCandidateRepository,
    InMemoryRejectionMemoryRepository,
    definition_governed_only,
)
from investment_engine.point_in_time import (
    InMemoryDataHealthRunRepository,
    InMemoryMetricDefinitionRepository,
    InMemoryMetricObservationRepository,
    InMemorySourceChunkRepository,
    InMemorySourceDocumentRepository,
    MetricDefinition,
    MetricObservation,
    MetricValueCategory,
    RawDocumentContent,
    SourceChunk,
    SourceDocument,
)
from investment_engine.point_in_time.errors import ProvenanceError, TemporalIntegrityError


def utc(year, month, day, hour=0):
    return dt.datetime(year, month, day, hour, tzinfo=dt.timezone.utc)


documents = InMemorySourceDocumentRepository()
chunks = InMemorySourceChunkRepository(documents)
observations = InMemoryMetricObservationRepository(documents, chunks)


def add_document(version_id, source_id, text, *, public, recorded):
    """A source document version: public at `public`, recorded by this system at `recorded`."""
    raw = RawDocumentContent(text)
    document = SourceDocument(version_id, source_id, "EARNINGS_RELEASE", "synthetic://example", raw, raw.content_hash(),
                              publicly_available_at=public, ingested_at=recorded, recorded_at=recorded)
    documents.add(document)
    return document


def add_revenue(observation_id, company_id, value, period_end, document, *, claim_id=None, chunk=None):
    """A reported revenue FACT, public when its source document was, citing the document (and a chunk, if given)."""
    observation = MetricObservation(
        observation_id, "REVENUE", company_id, MetricValueCategory.FACT, value,
        effective_at=period_end, publicly_available_at=document.publicly_available_at,
        ingested_at=document.recorded_at, recorded_at=document.recorded_at, claim_id=claim_id,
        source_id=document.document_version_id,
        source_chunk_id=chunk.chunk_id if chunk else None,
        source_content_hash=chunk.content_hash if chunk else None,
    )
    observations.add(observation)
    return observation


def show(label, rows):
    visible = [(row.observation_id, row.reported_value) for row in rows] or "nothing visible"
    print(f"  {label:<44} -> {visible}")


Q1, Q2 = utc(2026, 3, 31), utc(2026, 6, 30)
print("SYNTHETIC DATA: every company and number below is made up.\n")

print("1. Point-in-time visibility and an append-only restatement (ACME-SYNTH)")
q1 = add_document("ACME-Q1-v1", "ACME-Q1", "Synthetic Q1 report. revenue: $90 million",
                  public=utc(2026, 5, 1, 16), recorded=utc(2026, 5, 1, 18))
add_revenue("ACME-REV-Q1", "ACME-SYNTH", 90.0, Q1, q1)
q2 = add_document("ACME-Q2-v1", "ACME-Q2", "Synthetic Q2 report. revenue: $100 million",
                  public=utc(2026, 8, 1, 16), recorded=utc(2026, 8, 1, 18))
span = RawDocumentContent("revenue: $100 million")
q2_chunk = SourceChunk("ACME-Q2-v1#p1", "ACME-Q2-v1", "page 1, line 1", span, span.content_hash(),
                       publicly_available_at=q2.publicly_available_at, ingested_at=q2.recorded_at,
                       recorded_at=q2.recorded_at)
chunks.add(q2_chunk)
add_revenue("ACME-REV-Q2-orig", "ACME-SYNTH", 100.0, Q2, q2, claim_id="ACME-REV-Q2", chunk=q2_chunk)
# Six months later the company restates Q2. The restatement is a new record for the same claim; nothing is overwritten.
q2_restated = add_document("ACME-Q2-v2", "ACME-Q2", "Synthetic restated Q2. revenue: $95 million",
                           public=utc(2027, 2, 1, 16), recorded=utc(2027, 2, 1, 19))
add_revenue("ACME-REV-Q2-restated", "ACME-SYNTH", 95.0, Q2, q2_restated, claim_id="ACME-REV-Q2")


def acme_q2(as_of):
    return [row for row in observations.research_as_of("REVENUE", "ACME-SYNTH", as_of) if row.effective_at == Q2]


show("RESEARCH_AS_OF(2026-07-31) Q2", acme_q2(utc(2026, 7, 31)))
show("RESEARCH_AS_OF(2026-12-01) Q2", acme_q2(utc(2026, 12, 1)))
show("RESEARCH_AS_OF(2027-03-01) Q2", acme_q2(utc(2027, 3, 1)))
print("  original row still stored and unchanged:", observations.get("ACME-REV-Q2-orig").reported_value)

print("\n2. Backfill: the two point-in-time modes give different, both-correct answers")
# BETA's Q2 report was public on 2026-08-01, but this system only recorded it on 2027-06-01.
beta = add_document("BETA-Q2-v1", "BETA-Q2", "Synthetic Q2 report. revenue: $40 million",
                    public=utc(2026, 8, 1, 16), recorded=utc(2027, 6, 1))
add_revenue("BETA-REV-Q2", "BETA-SYNTH", 40.0, Q2, beta)
show("RESEARCH_AS_OF(2026-09-01)", observations.research_as_of("REVENUE", "BETA-SYNTH", utc(2026, 9, 1)))
show("OPERATIONAL_REPLAY_AS_OF(2026-09-01)", observations.operational_replay_as_of("REVENUE", "BETA-SYNTH", utc(2026, 9, 1)))
show("OPERATIONAL_REPLAY_AS_OF(2027-07-01)", observations.operational_replay_as_of("REVENUE", "BETA-SYNTH", utc(2027, 7, 1)))

print("\n3. Provenance chain for the original Q2 fact")
fact = observations.get("ACME-REV-Q2-orig")
document, chunk = documents.get_version(fact.source_id), chunks.get(fact.source_chunk_id)
print(f"  {fact.observation_id}: {fact.category.value} {fact.reported_value} -> document {document.document_version_id}"
      f" (public {document.publicly_available_at:%Y-%m-%d %H:%M}Z) -> chunk {chunk.locator!r}")
print(f"  chunk text {chunk.raw_text.text!r}; sha256 {chunk.content_hash[:16]}...;"
      f" matches the fact's anchor: {fact.source_content_hash == chunk.content_hash}")

print("\n4. Refused inputs (an error is raised and nothing is stored)")
ghost = SourceDocument("GHOST", "GHOST", "X", "x", RawDocumentContent("x"), RawDocumentContent("x").content_hash(),
                       publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1))
refusals = [
    ("FACT citing a document that does not exist",
     lambda: add_revenue("X1", "ACME-SYNTH", 1.0, Q2, ghost)),
    ("FACT public before its source document",
     lambda: observations.add(MetricObservation(
         "X2", "REVENUE", "ACME-SYNTH", MetricValueCategory.FACT, 1.0, effective_at=Q2,
         publicly_available_at=utc(2026, 7, 1), ingested_at=utc(2026, 8, 2), recorded_at=utc(2026, 8, 2),
         source_id="ACME-Q2-v1"))),
    ("naive (timezone-less) timestamp",
     lambda: add_document("X3", "X3", "x", public=dt.datetime(2026, 1, 1), recorded=utc(2026, 1, 1))),
    ("INFERENCE stored as a metric observation",
     lambda: MetricObservation(
         "X4", "REVENUE", "ACME-SYNTH", MetricValueCategory.INFERENCE, 1.0, effective_at=Q2,
         publicly_available_at=utc(2026, 8, 2), ingested_at=utc(2026, 8, 2), recorded_at=utc(2026, 8, 2))),
]
for label, attempt in refusals:
    try:
        attempt()
        print(f"  {label}: ACCEPTED (unexpected)")
    except (ProvenanceError, TemporalIntegrityError, ValueError) as exc:
        print(f"  {label}: {type(exc).__name__}: {str(exc)[:95]}...")
stored = [i for i in ("X1", "X2", "X4") if observations.get(i)] + [i for i in ("X3",) if documents.get_version(i)]
print("  records stored by the refused attempts:", stored)

print("\n5. Change Discovery with no materiality rule, and explicit non-answers")
definitions = InMemoryMetricDefinitionRepository()
definitions.add(MetricDefinition("REVENUE", "Quarterly revenue", "USD_MILLIONS", "Synthetic definition.",
                                 publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1),
                                 recorded_at=utc(2026, 1, 1)))
engine = ChangeDiscoveryEngine(
    observations=observations, definitions=definitions, documents=documents,
    data_health=InMemoryDataHealthRunRepository(), candidates=InMemoryChangeCandidateRepository(),
    rejections=InMemoryRejectionMemoryRepository(), methodology_version="example-synthetic", run_id="example-run-1",
    comparison_semantics=definition_governed_only,
)
# GAMMA has two different Q2 revenue figures from two documents: the engine reports the conflict and picks neither.
gamma_a = add_document("GAMMA-Q2-a", "GAMMA-Q2-a", "Synthetic. revenue: $10 million", public=utc(2026, 8, 1), recorded=utc(2026, 8, 1))
gamma_b = add_document("GAMMA-Q2-b", "GAMMA-Q2-b", "Synthetic. revenue: $12 million", public=utc(2026, 8, 2), recorded=utc(2026, 8, 2))
add_revenue("GAMMA-REV-Q2-a", "GAMMA-SYNTH", 10.0, Q2, gamma_a)
add_revenue("GAMMA-REV-Q2-b", "GAMMA-SYNTH", 12.0, Q2, gamma_b)
for company, as_of in [("ACME-SYNTH", utc(2026, 12, 1)), ("ACME-SYNTH", utc(2027, 3, 1)),
                       ("NO-DATA-SYNTH", utc(2026, 12, 1)), ("GAMMA-SYNTH", utc(2026, 12, 1))]:
    candidate = engine.evaluate(company_id=company, security_id=company + "-SEC", metric_id="REVENUE",
                                change_family=ChangeFamily.DEMAND, as_of=as_of)
    current = candidate.current_state.reported_value if candidate.current_state else None
    prior = candidate.prior_state.reported_value if candidate.prior_state else None
    change = f"{candidate.magnitude:+.2f}%" if candidate.magnitude is not None else None
    print(f"  {company:<13} as_of {as_of:%Y-%m-%d}: status={candidate.status.value}"
          f" comparability={candidate.comparability_status.value} materiality={candidate.materiality_status.value}"
          f" current={current} prior={prior} change={change}")
