"""Phase 2 shared vocabulary, per docs/ENGINE_SPEC.md §§3.3, 18, 20-21.

None of these enums encode a materiality/comparability THRESHOLD — they are
vocabulary only. What counts as MATERIAL, or how many prior periods are
"enough," remains an explicit, undecided methodology question (see
docs/IMPLEMENTATION_PLAN.md ambiguity #2). This module does not resolve
it; see materiality.py's MaterialityRuleFn for how that boundary is kept
visible rather than silently answered.
"""

from __future__ import annotations

from enum import Enum


class ChangeFamily(Enum):
    """Verbatim from docs/ENGINE_SPEC.md §18. Which family a given metric's
    change belongs to is a caller-supplied classification (see
    discovery_engine.py) — Phase 2 does not infer it from the metric_id,
    since that mapping is itself a domain judgment this module does not
    make unilaterally."""

    DEMAND = "DEMAND"
    ORDERS = "ORDERS"
    BACKLOG = "BACKLOG"
    BOOKINGS = "BOOKINGS"
    CUSTOMER_ADOPTION = "CUSTOMER_ADOPTION"
    CUSTOMER_CHURN = "CUSTOMER_CHURN"
    PRICING = "PRICING"
    CAPACITY = "CAPACITY"
    UTILIZATION = "UTILIZATION"
    PRODUCTION = "PRODUCTION"
    SUPPLY_CONSTRAINT = "SUPPLY_CONSTRAINT"
    MARGIN = "MARGIN"
    UNIT_ECONOMICS = "UNIT_ECONOMICS"
    REVENUE_MIX = "REVENUE_MIX"
    GUIDANCE = "GUIDANCE"
    CONTRACT = "CONTRACT"
    QUALIFICATION = "QUALIFICATION"
    REGULATORY = "REGULATORY"
    CLINICAL = "CLINICAL"
    CAPITAL_ALLOCATION = "CAPITAL_ALLOCATION"
    FINANCING = "FINANCING"
    BALANCE_SHEET = "BALANCE_SHEET"
    MANAGEMENT = "MANAGEMENT"
    COMPETITIVE_POSITION = "COMPETITIVE_POSITION"
    DISTRIBUTION = "DISTRIBUTION"
    PRODUCT_LAUNCH = "PRODUCT_LAUNCH"
    AI_PRODUCTIVITY = "AI_PRODUCTIVITY"
    SCARCITY = "SCARCITY"
    OTHER = "OTHER"


class ComparabilityStatus(Enum):
    """§3.3's legitimate non-answers, applied to whether current vs. prior
    state can be compared at all (§19)."""

    COMPARABLE = "COMPARABLE"
    NOT_COMPARABLE = "NOT_COMPARABLE"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    CONFLICTING_EVIDENCE = "CONFLICTING_EVIDENCE"
    DATA_UNHEALTHY = "DATA_UNHEALTHY"
    UNKNOWN = "UNKNOWN"


class MaterialityStatus(Enum):
    """The materiality gate's outcome. MATERIAL/NOT_MATERIAL are only ever
    produced by a caller-supplied rule (see materiality.py) — never by a
    threshold this module invents. The remaining values mirror an upstream
    gate that blocked assessment entirely, so a candidate's
    materiality_status never silently claims more than was actually
    determined."""

    MATERIAL = "MATERIAL"
    NOT_MATERIAL = "NOT_MATERIAL"
    NEEDS_RESEARCH = "NEEDS_RESEARCH"
    NOT_COMPARABLE = "NOT_COMPARABLE"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    CONFLICTING_EVIDENCE = "CONFLICTING_EVIDENCE"
    DATA_UNHEALTHY = "DATA_UNHEALTHY"
    UNKNOWN = "UNKNOWN"


class Direction(Enum):
    INCREASE = "INCREASE"
    DECREASE = "DECREASE"
    UNCHANGED = "UNCHANGED"


class PersistenceHypothesis(Enum):
    """A purely statistical read of the historical series' shape — NOT a
    causal claim about why a change would or wouldn't persist. That is
    §26's Causal Analyst, explicitly out of Phase 2's scope."""

    CONTINUING_TREND = "CONTINUING_TREND"
    REVERSAL = "REVERSAL"
    UNKNOWN = "UNKNOWN"


class NoveltyStatus(Enum):
    NOVEL = "NOVEL"
    RECURRING = "RECURRING"
    UNKNOWN = "UNKNOWN"


class EvidenceQuality(Enum):
    """A deliberately coarse 3-tier collapse of docs/ENGINE_SPEC.md §9's
    8-tier evidence hierarchy (regulatory filings / earnings releases /
    government databases / official registries -> HIGH; transcripts /
    secondary reporting -> MEDIUM; analyst research / community-social ->
    LOW). The exact bucketing is a Phase 2 implementation simplification,
    not a resolved methodology position — see the completion report."""

    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNKNOWN = "UNKNOWN"


class CandidateStatus(Enum):
    """PROMOTED and REJECTED are both definitive determinations: the engine
    actually assessed materiality and reached a verdict, one way or the
    other. PENDING is the third, distinct outcome for every case where
    assessment was blocked or inconclusive (missing/conflicting/unhealthy
    data, an unregistered/changed metric definition, or a materiality rule
    that itself reports NEEDS_RESEARCH) — it is NOT a rejection, and must
    never be recorded as one (see rejection_memory.py and
    docs/ENGINE_SPEC.md §63: rejection memory is for actual negative
    determinations, not for "we don't know yet")."""

    PROMOTED = "PROMOTED"
    REJECTED = "REJECTED"
    PENDING = "PENDING"


class RepricingStatus(Enum):
    """Repricing (§22) is explicitly Phase 3's concern. Every Phase 2
    candidate carries this field for schema completeness (§20), but it is
    never assessed here — it is always NOT_YET_ASSESSED."""

    NOT_YET_ASSESSED = "NOT_YET_ASSESSED"
