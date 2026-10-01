"""Evidence-grounded mapping from a synthetic DEVELOPMENT evaluation
candidate's own evaluation-namespace security identity to the real
issuer/security whose real, independently-verifiable public disclosure
generated its CURRENT-PERIOD evidence -- so real market data may be used
to observe the market's reaction to that real disclosure.

**What a mapping means, and does NOT mean.** `HON-BRIDGE -> HON` means
only: "this synthetic DEVELOPMENT candidate's current-period event
derives from a verified real Honeywell disclosure, so real HON market
prices may be used to observe the market reaction to that disclosure."
It never means the synthetic candidate became a real historical
investment thesis, that its synthetic comparison baseline (when one
exists) became real, or that the candidate's own synthetic
`security_id` (e.g. `"HON-BRIDGE"`) is itself a real security
identifier. `evaluation_security_id` is never rewritten, relabeled, or
reinterpreted by this module -- it is carried through verbatim from the
real `ChangeCandidate` for audit visibility only.

**Four distinct concepts, four distinct fields -- never collapsed.**
`evaluation_security_id` (the synthetic/evaluation namespace identity),
`real_issuer_security_id` (the real company/ticker whose real disclosure
produced the current-period evidence), `real_world_repricing_security_id`
(the real ticker to actually hand to `RepricingEngine`), and
`realism_status` (whether the comparison baseline behind this candidate
is also real, or synthetic scaffolding). The first three happen to
coincide for every candidate audited so far, but are kept as separate
fields deliberately: nothing here assumes they always must.

**Fail-closed, never a guess.** This module has no opinion about where
any DEVELOPMENT corpus's real manifest lives, and performs no lookup of
its own -- `construct_bridge_candidate_security_mapping()` takes a
caller-supplied `real_evidence_lookup` callable (the concrete,
corpus-specific implementation lives in the DEVELOPMENT evaluation
fixtures that know about that corpus, e.g.
`tests/evaluation/fixtures_corpus.py`'s own real `corpus_v1_manifest_entries()`
-- never imported here, since `src/` must never depend on `tests/` or on
a specific DEVELOPMENT corpus's own files). A candidate whose
current-period evidence cannot be resolved to a real source, or whose
own `publicly_available_at` does not match that real source's own
disclosure timestamp, is refused outright (`ValueError`) -- never mapped
on a guess or a naming-convention assumption."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from investment_engine.change_discovery.change_candidate import ChangeCandidate

__all__ = [
    "DisclosureRole",
    "RealEvidenceSource",
    "EvidenceRealismStatus",
    "BridgeCandidateSecurityMapping",
    "construct_bridge_candidate_security_mapping",
]


class DisclosureRole(Enum):
    """What a real source document's own publication instant is evidence OF
    for market-reaction purposes (independent audit H1). Stated by the
    caller-supplied real-evidence lookup from the corpus's own documented
    construction -- never inferred here from a document's id, type, or text.

    The distinction matters because one timestamp cannot serve both roles:
    a LATEST plausible availability bound is the conservative, correct
    choice for point-in-time eligibility, but anchoring a market reaction on
    it measures the wrong session whenever the same information was public
    earlier (e.g. a 10-K's XBRL repeating figures its earnings release
    published weeks before)."""

    ISSUER_PRIMARY_DISCLOSURE = "ISSUER_PRIMARY_DISCLOSURE"
    """The issuer's own release that first made the information it carries
    public -- e.g. the quarterly earnings press release itself (the
    Exhibit 99.1 to an Item 2.02 Form 8-K, or the investor-relations
    release Reg FD makes simultaneous with it). Its publication instant is
    the earliest public availability of that information this evidence
    establishes."""

    NOT_ESTABLISHED_AS_PRIMARY = "NOT_ESTABLISHED_AS_PRIMARY"
    """Nothing establishes this document as the first public disclosure of
    what it carries (a 10-K/10-Q whose XBRL repeats an earlier release, a
    restatement, a secondary report, or simply unknown). Its publication
    instant is at best a latest bound -- valid for point-in-time gating,
    never a market-reaction anchor."""


@dataclass(frozen=True)
class RealEvidenceSource:
    """One real, independently-verifiable source document's own identity,
    issuer, and disclosure timestamp -- returned by a caller-supplied
    lookup function. This module never constructs one of these itself
    from a guess; it only ever receives one already resolved against a
    real, external record (a corpus manifest, an SEC filing index, etc.).

    **Correction (independent review, found real): `requested_source_id`
    is required.** A lookup function may legitimately canonicalize an
    evaluation-only alias (e.g. `corpus_cases.py`'s own `"-EARLY"`
    copy-naming convention) to the real document it actually names, but
    the returned object must itself say which alias it was resolved for
    -- `construct_bridge_candidate_security_mapping()` cross-checks this
    against what it actually asked for, so a buggy lookup that returns a
    different real document (one that happens to share the same
    disclosure timestamp) fails closed instead of silently substituting
    the wrong evidence."""

    requested_source_id: str
    source_document_version_id: str
    real_issuer_company_id: str
    real_security_id: str
    source_publicly_available_at: dt.datetime
    source_locator: str
    disclosure_role: DisclosureRole
    """Required, no default (independent audit H1): whether this document's
    own publication instant is the issuer's FIRST public disclosure of what
    it carries. Only `ISSUER_PRIMARY_DISCLOSURE` can anchor Benchmark B's
    market-reaction measurement (`benchmark_b.py`)."""

    def __post_init__(self) -> None:
        if self.source_publicly_available_at.tzinfo is None:
            raise ValueError("source_publicly_available_at must be timezone-aware")
        if not isinstance(self.disclosure_role, DisclosureRole):
            raise ValueError(f"disclosure_role must be a DisclosureRole member, got {self.disclosure_role!r}")
        for name, value in (
            ("requested_source_id", self.requested_source_id),
            ("source_document_version_id", self.source_document_version_id),
            ("real_issuer_company_id", self.real_issuer_company_id),
            ("real_security_id", self.real_security_id),
            ("source_locator", self.source_locator),
        ):
            if not value or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")


class EvidenceRealismStatus(Enum):
    """Whether the comparison BASELINE behind a candidate's current-period
    move is also real, or synthetic scaffolding seeded only to exercise
    pipeline mechanics. The current-period fact itself is always real for
    any successfully-constructed `BridgeCandidateSecurityMapping` -- this
    module refuses to construct one otherwise (see module docstring) -- so
    there is no "synthetic current period" member here; that refusal is a
    precondition, not a reportable status."""

    FULLY_REAL = "FULLY_REAL"
    """Both the current-period fact AND its comparison baseline derive
    from real, independently-verifiable source documents."""

    REAL_CURRENT_PERIOD_SYNTHETIC_PRIOR_BASELINE = "REAL_CURRENT_PERIOD_SYNTHETIC_PRIOR_BASELINE"
    """The current-period fact is real; the comparison baseline it was
    measured against is synthetic scaffolding (seeded only so the
    pipeline has something comparable to detect a change against)."""


@dataclass(frozen=True)
class BridgeCandidateSecurityMapping:
    """One candidate's evidence-grounded security mapping and realism
    characterization. `evaluation_security_id` is `ChangeCandidate.security_id`
    verbatim, never rewritten; `candidate_id`/`real_issuer_security_id`/
    `real_world_repricing_security_id` exist so a reader -- or a test --
    can confirm none of the four distinguished concepts (module docstring)
    were ever silently collapsed into one another."""

    candidate_id: str
    evaluation_security_id: str
    real_issuer_security_id: str
    real_world_repricing_security_id: str
    current_period_source: RealEvidenceSource
    prior_period_source_id: str
    prior_period_evidence_is_real: bool
    realism_status: EvidenceRealismStatus

    def __post_init__(self) -> None:
        expected_status = (
            EvidenceRealismStatus.FULLY_REAL if self.prior_period_evidence_is_real
            else EvidenceRealismStatus.REAL_CURRENT_PERIOD_SYNTHETIC_PRIOR_BASELINE
        )
        if self.realism_status is not expected_status:
            raise ValueError(
                f"realism_status {self.realism_status!r} is inconsistent with "
                f"prior_period_evidence_is_real={self.prior_period_evidence_is_real!r} "
                f"(expected {expected_status!r}) -- these must never disagree"
            )

    @property
    def is_fully_real(self) -> bool:
        return self.realism_status is EvidenceRealismStatus.FULLY_REAL


def construct_bridge_candidate_security_mapping(
    candidate: ChangeCandidate,
    *,
    real_evidence_lookup: Callable[[str], Optional[RealEvidenceSource]],
) -> BridgeCandidateSecurityMapping:
    """Builds one evidence-grounded `BridgeCandidateSecurityMapping` for
    `candidate`, or raises `ValueError` -- never a silent, partially-built
    result. `real_evidence_lookup(source_id)` is the caller's own, fully
    external resolution of whether a given `MetricObservation.source_id`
    traces back to a real, verifiable document (returning `None` when it
    does not resolve, e.g. a synthetic in-fixture document never present
    in any real corpus manifest).

    Refuses (raises) when:
      - `candidate.current_state` or `candidate.prior_state` is `None`
        (this mapping characterizes a comparison; it needs both sides to
        exist at all, real or synthetic);
      - the current period's own `source_id` does not resolve to real
        evidence (this module never maps a candidate whose own triggering
        fact cannot be independently verified);
      - the resolved evidence's own `requested_source_id` does not equal
        the exact `source_id` this function asked for -- a buggy lookup
        returning a different real document (independent review, found
        real: found possible via a lookup bug, not merely hypothetical)
        is refused rather than silently substituted;
      - the resolved real evidence's own disclosure timestamp does not
        exactly match `candidate.publicly_available_at` -- a real
        consistency check, not a corpus-specific quirk: if these disagree,
        the candidate's own repricing anchor cannot be trusted to
        correspond to the evidence this mapping claims it does;
      - the prior period's evidence resolves to a REAL source (see below)
        whose own `real_security_id` differs from the current period's --
        a candidate's current and prior facts must describe the SAME real
        issuer/security whenever both are real (independent review, found
        real: nothing previously enforced this).

    The prior period's own `source_id` is looked up the SAME way; `None`
    there is a legitimate, expected answer (a synthetic comparison
    baseline), never an error -- it only determines `realism_status`.
    """
    if candidate.current_state is None:
        raise ValueError(
            f"candidate {candidate.candidate_id!r} has no current_state -- cannot ground a security mapping "
            "without a current-period fact"
        )
    if candidate.prior_state is None:
        raise ValueError(
            f"candidate {candidate.candidate_id!r} has no prior_state -- this mapping characterizes a "
            "comparison and requires a baseline (real or synthetic) to classify"
        )

    def _verify_requested_alias(evidence: RealEvidenceSource, requested_source_id: str, *, period_label: str) -> None:
        if evidence.requested_source_id != requested_source_id:
            raise ValueError(
                f"candidate {candidate.candidate_id!r}'s {period_label} real_evidence_lookup("
                f"{requested_source_id!r}) returned a RealEvidenceSource whose own requested_source_id is "
                f"{evidence.requested_source_id!r} instead -- refusing a lookup result that does not claim to "
                "resolve the exact alias it was asked for"
            )

    current_evidence = real_evidence_lookup(candidate.current_state.source_id)
    if current_evidence is None:
        raise ValueError(
            f"candidate {candidate.candidate_id!r}'s current-period source_id "
            f"{candidate.current_state.source_id!r} does not resolve to any real, independently-verifiable "
            "evidence source -- refusing to map an unverifiable candidate to a real security"
        )
    _verify_requested_alias(current_evidence, candidate.current_state.source_id, period_label="current-period")
    if current_evidence.source_publicly_available_at != candidate.publicly_available_at:
        raise ValueError(
            f"candidate {candidate.candidate_id!r}'s own publicly_available_at "
            f"({candidate.publicly_available_at!r}) does not match its real evidence source's own disclosure "
            f"timestamp ({current_evidence.source_publicly_available_at!r}) -- refusing an inconsistent mapping"
        )

    prior_evidence = real_evidence_lookup(candidate.prior_state.source_id)
    prior_period_evidence_is_real = prior_evidence is not None
    if prior_evidence is not None:
        _verify_requested_alias(prior_evidence, candidate.prior_state.source_id, period_label="prior-period")
        if prior_evidence.real_security_id != current_evidence.real_security_id:
            raise ValueError(
                f"candidate {candidate.candidate_id!r}'s prior-period real evidence resolves to security "
                f"{prior_evidence.real_security_id!r}, which does not match its current-period real evidence's "
                f"security {current_evidence.real_security_id!r} -- refusing an inconsistent cross-issuer mapping"
            )
    realism_status = (
        EvidenceRealismStatus.FULLY_REAL if prior_period_evidence_is_real
        else EvidenceRealismStatus.REAL_CURRENT_PERIOD_SYNTHETIC_PRIOR_BASELINE
    )

    return BridgeCandidateSecurityMapping(
        candidate_id=candidate.candidate_id,
        evaluation_security_id=candidate.security_id,
        real_issuer_security_id=current_evidence.real_security_id,
        real_world_repricing_security_id=current_evidence.real_security_id,
        current_period_source=current_evidence,
        prior_period_source_id=candidate.prior_state.source_id,
        prior_period_evidence_is_real=prior_period_evidence_is_real,
        realism_status=realism_status,
    )
