"""The materiality gate, per docs/ENGINE_SPEC.md §21.

Computes MAGNITUDE, DIRECTION, PERSISTENCE, and NOVELTY separately (never
collapsed into one score), and maps a source_type to a coarse
EVIDENCE_QUALITY tier per §9's ordering. FINANCIAL_TRANSMISSION is
deliberately not assessed here — it requires financial-transmission
modeling (reverse expectations / valuation) this deterministic Phase 2
gate does not have; see the completion report's ambiguities.

Per §21: "Do not let large percentage change automatically mean material
investment change." This module therefore never decides MATERIAL vs.
NOT_MATERIAL itself — that mapping is supplied by the caller as a
MaterialityRuleFn, the same "framework measures, caller supplies the
threshold" pattern used throughout Phase 0.5 (AcceptanceSuite's Criterion)
and Phase 1 (DataHealthFinding's severity). With no rule supplied, the
discovery engine reports NEEDS_RESEARCH — never a fabricated verdict.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional, Sequence

from investment_engine.change_discovery.enums import (
    Direction,
    EvidenceQuality,
    MaterialityStatus,
    NoveltyStatus,
    PersistenceHypothesis,
)

# Collapses docs/ENGINE_SPEC.md §9's 8-tier evidence hierarchy into 3
# coarse buckets. An unrecognized source_type maps to UNKNOWN, never
# silently assumed to be trustworthy.
#
# source_type is the precise provenance label; evidence quality is derived
# from it through this explicit table (Corpus V2 -003). The three precise
# primary-source types below are mapped through their §9 category. The
# role-less legacy labels `SEC_EXHIBIT` (any EDGAR exhibit, including
# contracts and third-party opinions) and `IR_RELEASE` (any issuer press
# release) are deliberately NOT mapped: their §9 category can't be
# determined from the label alone, so they stay UNKNOWN.
SOURCE_TYPE_EVIDENCE_TIER: dict[str, EvidenceQuality] = {
    "REGULATORY_FILING": EvidenceQuality.HIGH,
    "EARNINGS_RELEASE": EvidenceQuality.HIGH,
    "SEC_XBRL_FILING": EvidenceQuality.HIGH,  # §9 tier 1: XBRL data in an SEC periodic filing
    "SEC_8K_ITEM_2_02_EXHIBIT": EvidenceQuality.HIGH,  # §9 tier 2: EX-99.x results release furnished under Item 2.02
    "IR_EARNINGS_RELEASE": EvidenceQuality.HIGH,  # §9 tier 2: the issuer's IR release of the same results announcement
    "GOVERNMENT_DATABASE": EvidenceQuality.HIGH,
    "OFFICIAL_CONTRACT_REGISTRY": EvidenceQuality.HIGH,
    "TRANSCRIPT": EvidenceQuality.MEDIUM,
    "SECONDARY_REPORTING": EvidenceQuality.MEDIUM,
    "ANALYST_RESEARCH": EvidenceQuality.LOW,
    "COMMUNITY_SOCIAL": EvidenceQuality.LOW,
}

_QUALITY_RANK = {
    EvidenceQuality.HIGH: 3,
    EvidenceQuality.MEDIUM: 2,
    EvidenceQuality.LOW: 1,
    EvidenceQuality.UNKNOWN: 0,
}


def evidence_quality_for_source_type(source_type: str) -> EvidenceQuality:
    return SOURCE_TYPE_EVIDENCE_TIER.get(source_type, EvidenceQuality.UNKNOWN)


def weakest_evidence_quality(qualities: Sequence[EvidenceQuality]) -> EvidenceQuality:
    """The overall evidence_quality for a candidate is the WEAKEST tier
    among its sources — never overstate quality by reporting the best one."""
    if not qualities:
        return EvidenceQuality.UNKNOWN
    return min(qualities, key=lambda q: _QUALITY_RANK[q])


@dataclass(frozen=True)
class MaterialityInputs:
    """The separately-visible dimensions §21 requires — never collapsed
    into one opaque number before being handed to a MaterialityRuleFn."""

    magnitude: Optional[float]
    direction: Direction
    persistence_hypothesis: PersistenceHypothesis
    novelty: NoveltyStatus
    evidence_quality: EvidenceQuality


MaterialityRuleFn = Callable[[MaterialityInputs], MaterialityStatus]
