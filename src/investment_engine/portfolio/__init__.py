"""Portfolio Snapshot (project-local slicing of §44), per
docs/ENGINE_SPEC.md §44 and docs/PORTFOLIO_SNAPSHOT_CHECKPOINT.md.

No canonical ENGINE_SPEC.md roadmap phase number is assigned or
renamed by this work. This package is named `investment_engine.portfolio`
directly per §68's own suggested repository structure, which lists
`portfolio/` as its own top-level package under `src/investment_engine/`.

Slice 1 (this slice) implements ONLY §44's FACT half:

    Position                              -- one real holding (company_id,
                                              security_id, quantity, and an
                                              Optional, never-computed
                                              portfolio_weight), nested
                                              inside one PortfolioSnapshot
    PortfolioSnapshot                     -- one point-in-time snapshot of
                                              real holdings; append-only,
                                              immutable; an empty portfolio
                                              is a legitimate state
    PortfolioSnapshotRepository /
    InMemoryPortfolioSnapshotRepository   -- schema + local invariants
                                              only; no collaborator
                                              repository, since a
                                              PortfolioSnapshot references
                                              no upstream record at all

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
or position-sizing methodology.
"""

from investment_engine.portfolio.snapshot import (
    InMemoryPortfolioSnapshotRepository,
    PortfolioSnapshot,
    PortfolioSnapshotRepository,
    Position,
)

__all__ = [
    "InMemoryPortfolioSnapshotRepository",
    "PortfolioSnapshot",
    "PortfolioSnapshotRepository",
    "Position",
]
