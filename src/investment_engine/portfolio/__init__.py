"""Portfolio Snapshot (project-local slicing of §44), per
docs/ENGINE_SPEC.md §44 and docs/PORTFOLIO_SNAPSHOT_CHECKPOINT.md.

No canonical ENGINE_SPEC.md roadmap phase number is assigned or
renamed by this work. This package is named `investment_engine.portfolio`
directly per §68's own suggested repository structure, which lists
`portfolio/` as its own top-level package under `src/investment_engine/`.

Slice 1 (this slice) implements ONLY §44's FACT half:

    PortfolioSnapshot                     -- one point-in-time snapshot
                                              event; owns the snapshot-
                                              level PIT envelope and
                                              identity; append-only,
                                              immutable
    PortfolioSnapshotRepository /
    InMemoryPortfolioSnapshotRepository   -- schema + local invariants
                                              only; no collaborator
                                              repository, since a
                                              PortfolioSnapshot
                                              references no upstream
                                              record at all
    Position                              -- one atomic, permanently
                                              identified, snapshot-scoped
                                              holding fact (company_id,
                                              security_id, quantity, and
                                              an Optional, never-computed
                                              portfolio_weight),
                                              referencing its owning
                                              PortfolioSnapshot by id,
                                              plus its OWN ingested_at/
                                              recorded_at system-time
                                              envelope (no publicly_available_at
                                              of its own -- that remains
                                              on PortfolioSnapshot only).
                                              An earlier revision of this
                                              slice made Position an
                                              anonymous value object
                                              nested inside PortfolioSnapshot
                                              with no timing fields at
                                              all; both were corrected
                                              (see snapshot.py's own
                                              module docstring) because
                                              later components
                                              (causal_driver_exposures,
                                              per-position risk_state,
                                              Opportunity Cost, audit
                                              records) need a stable id
                                              to reference the exact
                                              position record, and
                                              operational replay
                                              (docs/data_model.md §2.1)
                                              needs each Position's own
                                              recorded_at to distinguish
                                              a contemporaneous record
                                              from a later backfill.
                                              position_id does NOT imply
                                              continuity across snapshots.
    PositionRepository /
    InMemoryPositionRepository            -- schema + referential
                                              invariants; independently
                                              addressable by position_id

Deliberately NOT implemented, and why (see snapshot.py's own module
docstring for full detail): `driver_clusters`, `shared_assumptions`,
`normal_loss_estimate`, `bear_loss_estimate`, `correlation_context`,
`risk_state` (§44's own DERIVED/risk-methodology half -- no formula,
clustering rule, or threshold exists anywhere in this codebase, and
`docs/IMPLEMENTATION_PLAN.md`'s own "Deferred methodology decisions"
list names portfolio-risk thresholds as explicitly open);
`causal_driver_exposures` (§44-45, a separate DERIVED table depending
on the same undelivered methodology); Cross-Company Causal Graph
(§45); Opportunity Cost (§43, still blocked on this very component's
own risk-methodology half plus a contemporaneous opportunity-set
ranking mechanism); Thesis Watch (§46, blocked on its own undefined
trigger/materiality methodology); any expected-value, execution-price,
or position-sizing methodology; cross-snapshot position continuity.
"""

from investment_engine.portfolio.snapshot import (
    InMemoryPortfolioSnapshotRepository,
    InMemoryPositionRepository,
    PortfolioSnapshot,
    PortfolioSnapshotRepository,
    Position,
    PositionRepository,
)

__all__ = [
    "InMemoryPortfolioSnapshotRepository",
    "InMemoryPositionRepository",
    "PortfolioSnapshot",
    "PortfolioSnapshotRepository",
    "Position",
    "PositionRepository",
]
