"""Methodology-version lineage (§64-65), per docs/METHODOLOGY_VERSIONS_DESIGN.md.

Slice A implements the schema + repository + storage invariants for the
top-level investment-methodology lineage. Slice B (this addition) adds
one explicit bootstrap operation for the three real, already-adopted
historical rows -- nothing runs automatically at import time; see
bootstrap.py's own module docstring.

    MethodologyVersion                    -- one append-only record: an
                                              opaque `methodology_version`
                                              identity string, its
                                              `previous_version` link (the
                                              immediately preceding
                                              ADOPTED version, or None for
                                              the root), an honestly
                                              precision-tagged
                                              `effective_at`, its
                                              `adoption_rfc_ref`
                                              documentary provenance, and
                                              its own `recorded_at`
                                              system-time
    EffectiveAtPrecision                  -- EXACT | DATE_ONLY | UNKNOWN;
                                              UNKNOWN means
                                              `effective_at is None`, never
                                              a fabricated sentinel
                                              timestamp
    MethodologyVersionRepository /
    InMemoryMethodologyVersionRepository  -- enforces exactly one linear,
                                              single-rooted, single-tailed
                                              lineage; `add()` /
                                              `get(methodology_version)` /
                                              `all_versions()` only

Deliberately NOT implemented across either slice, and why (see
versions.py's/bootstrap.py's own module docstrings for full detail):
`active()`/`active_as_of()`/any historical-replay resolver (no real
caller exists yet -- "which version is currently adopted" is designed
to be derivable, as the unique lineage tail, whenever one does);
`methodology_trials`/evaluation-lockbox persistence (§81.7, a related
but separate, larger concept); any correction/supersession mechanism
for an already-stored record; automatic methodology promotion; RFC
parsing, filesystem-driven RFC discovery, or an RFC entity of any kind;
performance evaluation; learned methodology selection; any
Attention/`AnalysisTask`/comparative-cognition work; any portfolio
logic. None of the existing `methodology_version: str` fields used
throughout the rest of this codebase is modified, migrated, or
converted into a reference by this package.
"""

from investment_engine.methodology.bootstrap import bootstrap_methodology_versions
from investment_engine.methodology.versions import (
    EffectiveAtPrecision,
    InMemoryMethodologyVersionRepository,
    MethodologyVersion,
    MethodologyVersionRepository,
)

__all__ = [
    "EffectiveAtPrecision",
    "InMemoryMethodologyVersionRepository",
    "MethodologyVersion",
    "MethodologyVersionRepository",
    "bootstrap_methodology_versions",
]
