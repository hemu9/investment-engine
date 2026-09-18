"""Phase 4 contract errors.

These are raised for malformed CALLER CONFIGURATION (a programming
mistake — e.g. a lower bound above the upper bound) — never for a
legitimate domain/data outcome such as missing evidence or an
economically infeasible assumption combination found in real inputs. The
latter are always a stored, auditable `ExpectationsGap` with a
`GapStatus`, never an exception (docs/ENGINE_SPEC.md §3.3: UNKNOWN and its
siblings are legitimate output, not error paths).
"""

from __future__ import annotations


class ReverseDCFConfigurationError(ValueError):
    """Raised when the caller-supplied ReverseDCFAssumptions are
    self-contradictory before any data is even looked up (e.g.
    lower_bound >= upper_bound, forecast_years <= 0, solver_tolerance <= 0,
    max_iterations <= 0). Never raised for a data-dependent outcome."""
