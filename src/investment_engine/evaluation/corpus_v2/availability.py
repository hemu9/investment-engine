"""Corpus V2 -003 availability rules: announcement envelopes, prospective
window eligibility, which copy of a release the engine may read, the
first-two slot selection, baselines and company completeness.

**Two envelopes, one combination rule.** A lower bound means "cannot have
been public before T"; an upper bound means "certainly public by T". In both
envelopes `earliest = max(lower bounds)` and `latest = min(upper bounds)`;
`earliest > latest` means the evidence conflicts.

- The *announcement* envelope says when the results information itself could
  first have been public, across every issuer-originated copy. It alone
  decides window eligibility, first-two ordering, baseline ordering and the
  outcome anchor.
- *Representation* availability `l_r` says when one specific copy was
  certainly public. It alone decides which body the engine may read at its
  cutoff. An Item 2.02 announcement statement is announcement evidence only
  and can never make a copy available: the SEC exhibit copy's availability
  is its own EDGAR acceptance time.

Economic or event dates (the 8-K cover's "date of earliest event reported",
filing date, period of report, fiscal period end) are never evidence here.

**Date-only evidence.** It is converted without guessing a zone:

- a lower bound starts at 00:00 on that date at UTC+14;
- an upper bound ends at 24:00 at UTC-12;
- if the source states its zone, that zone's 00:00 and 24:00 are used
  instead.

-004 adds one owner-approved rule for a lower bound: an evidence item may
carry `lower_bound_zone`, a zone whose 00:00 is known to be no later than
the source's own midnight. The acquisition layer sets it to
America/New_York for a date-only Item 2.02 statement by an issuer whose
business address is in one of the 50 states or DC. Every such time zone is
at or west of Eastern, so 00:00 Eastern is still a valid lower bound.

**Permitted SEC copy (-004, owner-approved).** EX-99.1 if present; otherwise
the lowest-numbered Exhibit 99, with a bare `EX-99` counting as the lowest."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Sequence
from zoneinfo import ZoneInfo

from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_binding
from investment_engine.point_in_time.temporal import require_timezone_aware
from investment_engine.research_timing.timing import EvidenceAvailabilityPrecision

__all__ = [
    "AvailabilityEvidenceKind",
    "AvailabilityEvidence",
    "AvailabilityEnvelope",
    "combine_availability",
    "EligibilityStatus",
    "window_eligibility",
    "RepresentationKind",
    "AnnouncementRepresentation",
    "Announcement",
    "permitted_representations",
    "representation_latest",
    "BodySelection",
    "select_target_body",
    "select_body_at",
    "SlotDisposition",
    "AnnouncementAssessment",
    "assess_company_announcements",
    "SlotStatus",
    "SlotRecord",
    "build_slot_records",
    "UnavailabilityReason",
    "SlotUnavailability",
    "CompanyCompleteness",
    "company_completeness",
    "select_baselines",
]

_EARLIEST_ZONE = dt.timezone(dt.timedelta(hours=14))
_LATEST_ZONE = dt.timezone(dt.timedelta(hours=-12))


class AvailabilityEvidenceKind(Enum):
    ITEM_2_02_ANNOUNCEMENT_STATEMENT = "ITEM_2_02_ANNOUNCEMENT_STATEMENT"
    """The announcement date (or time) the 8-K's Item 2.02 paragraph states.
    A lower bound for the announcement only; never representation evidence."""
    EDGAR_ACCEPTANCE = "EDGAR_ACCEPTANCE"
    """The 8-K's EDGAR acceptance datetime: an upper bound for the
    announcement, and both bounds for the SEC exhibit copy it carries."""
    ISSUER_CHANNEL_PUBLICATION = "ISSUER_CHANNEL_PUBLICATION"
    """A publication timestamp or date for an issuer-originated copy (IR page,
    issuer newswire), from that channel's metadata: an upper bound for the
    announcement and for that copy. Never a lower bound (it may be a posting
    date)."""


_LOWER_BOUND_KINDS = frozenset({AvailabilityEvidenceKind.ITEM_2_02_ANNOUNCEMENT_STATEMENT})
_UPPER_BOUND_KINDS = frozenset({AvailabilityEvidenceKind.EDGAR_ACCEPTANCE, AvailabilityEvidenceKind.ISSUER_CHANNEL_PUBLICATION})


@dataclass(frozen=True)
class AvailabilityEvidence:
    evidence_id: str
    kind: AvailabilityEvidenceKind
    source_locator: str
    instant: Optional[dt.datetime] = None
    """An exact, timezone-aware instant."""
    date: Optional[dt.date] = None
    """A calendar date, for date-only evidence."""
    stated_zone: Optional[str] = None
    """The IANA zone the source itself states for a date-only value; `None`
    means unstated, and the widest valid interval is used."""
    lower_bound_zone: Optional[str] = None
    """For a date-only value with no stated zone: an IANA zone whose 00:00 is
    no later than the source's own midnight (the -004 US-issuer rule). It
    tightens only the lower bound."""
    representation_id: Optional[str] = None
    """The copy this evidence concerns (required for issuer-channel evidence;
    optional for EDGAR acceptance when the 8-K has no separate exhibit;
    forbidden for an Item 2.02 statement)."""

    def __post_init__(self) -> None:
        if not self.evidence_id or not self.evidence_id.strip():
            raise ValueError("evidence_id must be a non-empty string")
        if not isinstance(self.kind, AvailabilityEvidenceKind):
            raise ValueError(f"kind must be an AvailabilityEvidenceKind, got {self.kind!r}")
        if not self.source_locator or not self.source_locator.strip():
            raise ValueError("source_locator must be a non-empty string")
        if (self.instant is None) == (self.date is None):
            raise ValueError("exactly one of instant or date must be given")
        if self.instant is not None:
            require_timezone_aware("instant", self.instant)
            if self.stated_zone is not None:
                raise ValueError("stated_zone applies only to date-only evidence")
        if self.stated_zone is not None:
            ZoneInfo(self.stated_zone)  # raises for an unknown zone
        if self.lower_bound_zone is not None:
            if self.instant is not None:
                raise ValueError("lower_bound_zone applies only to date-only evidence")
            ZoneInfo(self.lower_bound_zone)
        if self.kind is AvailabilityEvidenceKind.EDGAR_ACCEPTANCE and self.instant is None:
            raise ValueError("EDGAR acceptance evidence must be an exact instant")
        if self.kind is AvailabilityEvidenceKind.ITEM_2_02_ANNOUNCEMENT_STATEMENT and self.representation_id is not None:
            raise ValueError("an Item 2.02 announcement statement is never evidence about a specific copy")
        if self.kind is AvailabilityEvidenceKind.ISSUER_CHANNEL_PUBLICATION and not self.representation_id:
            raise ValueError("issuer-channel publication evidence must name the copy it concerns")

    @property
    def is_date_only(self) -> bool:
        return self.instant is None

    def lower_bound(self) -> dt.datetime:
        if self.instant is not None:
            return self.instant
        if self.stated_zone:
            zone = ZoneInfo(self.stated_zone)
        elif self.lower_bound_zone:
            zone = ZoneInfo(self.lower_bound_zone)
        else:
            zone = _EARLIEST_ZONE
        return dt.datetime.combine(self.date, dt.time(0, 0), tzinfo=zone)

    def upper_bound(self) -> dt.datetime:
        if self.instant is not None:
            return self.instant
        zone = ZoneInfo(self.stated_zone) if self.stated_zone else _LATEST_ZONE
        return dt.datetime.combine(self.date + dt.timedelta(days=1), dt.time(0, 0), tzinfo=zone)


@dataclass(frozen=True)
class AvailabilityEnvelope:
    earliest: Optional[dt.datetime]
    latest: Optional[dt.datetime]
    precision: EvidenceAvailabilityPrecision
    conflicting: bool
    lower_evidence_ids: tuple[str, ...]
    """The evidence achieving `earliest`."""
    upper_evidence_ids: tuple[str, ...]
    """The evidence achieving `latest`."""


def combine_availability(
    lower: Sequence[AvailabilityEvidence], upper: Sequence[AvailabilityEvidence],
) -> AvailabilityEnvelope:
    """`earliest = max(lower bounds)`, `latest = min(upper bounds)`."""
    lower_bounds = [(e.lower_bound(), e) for e in lower]
    upper_bounds = [(e.upper_bound(), e) for e in upper]
    earliest = max((b for b, _ in lower_bounds), default=None)
    latest = min((b for b, _ in upper_bounds), default=None)
    lower_achievers = tuple(sorted(e.evidence_id for b, e in lower_bounds if b == earliest))
    upper_achievers = tuple(sorted(e.evidence_id for b, e in upper_bounds if b == latest))
    if earliest is None or latest is None:
        return AvailabilityEnvelope(earliest, latest, EvidenceAvailabilityPrecision.UNKNOWN, False, lower_achievers, upper_achievers)
    conflicting = earliest > latest
    if earliest == latest:
        precision = EvidenceAvailabilityPrecision.EXACT
    else:
        achievers = [e for b, e in lower_bounds if b == earliest] + [e for b, e in upper_bounds if b == latest]
        precision = (
            EvidenceAvailabilityPrecision.DATE_ONLY if all(e.is_date_only for e in achievers)
            else EvidenceAvailabilityPrecision.BOUNDED
        )
    return AvailabilityEnvelope(earliest, latest, precision, conflicting, lower_achievers, upper_achievers)


class EligibilityStatus(Enum):
    ELIGIBLE = "ELIGIBLE"
    OUTSIDE_WINDOW = "OUTSIDE_WINDOW"
    STRADDLES_WINDOW_START = "STRADDLES_WINDOW_START"
    STRADDLES_WINDOW_END = "STRADDLES_WINDOW_END"
    AVAILABILITY_UNKNOWN = "AVAILABILITY_UNKNOWN"
    AVAILABILITY_CONFLICT = "AVAILABILITY_CONFLICT"


def window_eligibility(
    envelope: AvailabilityEnvelope, *, window_start: dt.datetime, window_end: dt.datetime,
) -> EligibilityStatus:
    """The frozen eligibility table: an announcement is a target only if its
    whole envelope lies in `[window_start, window_end)`. An envelope that
    crosses either boundary is never guessed in."""
    require_timezone_aware("window_start", window_start)
    require_timezone_aware("window_end", window_end)
    if envelope.precision is EvidenceAvailabilityPrecision.UNKNOWN:
        return EligibilityStatus.AVAILABILITY_UNKNOWN
    if envelope.conflicting:
        return EligibilityStatus.AVAILABILITY_CONFLICT
    earliest, latest = envelope.earliest, envelope.latest
    if latest < window_start or earliest >= window_end:
        return EligibilityStatus.OUTSIDE_WINDOW
    if earliest < window_start:
        return EligibilityStatus.STRADDLES_WINDOW_START
    if latest >= window_end:
        return EligibilityStatus.STRADDLES_WINDOW_END
    return EligibilityStatus.ELIGIBLE


class RepresentationKind(Enum):
    SEC_ITEM_2_02_EXHIBIT = "SEC_ITEM_2_02_EXHIBIT"
    ISSUER_IR_RELEASE = "ISSUER_IR_RELEASE"


_REPRESENTATION_SOURCE_TYPE = {
    RepresentationKind.SEC_ITEM_2_02_EXHIBIT: "SEC_8K_ITEM_2_02_EXHIBIT",
    RepresentationKind.ISSUER_IR_RELEASE: "IR_EARNINGS_RELEASE",
}
_REPRESENTATION_PRECEDENCE = {
    RepresentationKind.SEC_ITEM_2_02_EXHIBIT: 1,
    RepresentationKind.ISSUER_IR_RELEASE: 2,
}
_EX99 = re.compile(r"EX-99(?:\.(\d+))?")


@dataclass(frozen=True)
class AnnouncementRepresentation:
    representation_id: str
    kind: RepresentationKind
    source_locator: str
    exhibit_number: Optional[str] = None
    """`EX-99.N` for an SEC exhibit; `None` for an IR release."""
    is_amendment_or_reissue: bool = False
    """An 8-K/A exhibit, corrected or re-issued release: recorded, never a body."""

    def __post_init__(self) -> None:
        if not self.representation_id or not self.representation_id.strip():
            raise ValueError("representation_id must be a non-empty string")
        if not isinstance(self.kind, RepresentationKind):
            raise ValueError(f"kind must be a RepresentationKind, got {self.kind!r}")
        if not self.source_locator or not self.source_locator.strip():
            raise ValueError("source_locator must be a non-empty string")
        if self.kind is RepresentationKind.SEC_ITEM_2_02_EXHIBIT:
            if not isinstance(self.exhibit_number, str) or not _EX99.fullmatch(self.exhibit_number):
                raise ValueError(f"an SEC exhibit copy needs an EX-99 or EX-99.N exhibit_number, got {self.exhibit_number!r}")
        elif self.exhibit_number is not None:
            raise ValueError("only an SEC exhibit copy carries an exhibit_number")

    @property
    def source_type(self) -> str:
        return _REPRESENTATION_SOURCE_TYPE[self.kind]

    @property
    def precedence(self) -> int:
        return _REPRESENTATION_PRECEDENCE[self.kind]

    def exhibit_index(self) -> int:
        """N for EX-99.N; 0 for a bare EX-99."""
        number = _EX99.fullmatch(self.exhibit_number).group(1)
        return int(number) if number is not None else 0

    def exhibit_precedence(self) -> tuple[int, int]:
        """EX-99.1 first; otherwise the lowest-numbered Exhibit 99 (bare EX-99 lowest)."""
        index = self.exhibit_index()
        return (0, 0) if index == 1 else (1, index)


@dataclass(frozen=True)
class Announcement:
    """One results announcement: one original Item 2.02 8-K and every
    copy of the same release."""

    announcement_id: str
    company_id: str
    edgar_accession: str
    filer_cik: int
    """The CIK that filed the 8-K (Q1: it must be the issuer's own frozen CIK)."""
    representations: tuple[AnnouncementRepresentation, ...]
    evidence: tuple[AvailabilityEvidence, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "representations", tuple(self.representations))
        object.__setattr__(self, "evidence", tuple(self.evidence))
        for name in ("announcement_id", "company_id", "edgar_accession"):
            if not getattr(self, name) or not getattr(self, name).strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.filer_cik, int) or isinstance(self.filer_cik, bool) or self.filer_cik <= 0:
            raise ValueError(f"filer_cik must be a positive integer, got {self.filer_cik!r}")
        rep_ids = [r.representation_id for r in self.representations]
        if len(rep_ids) != len(set(rep_ids)):
            raise ValueError(f"announcement {self.announcement_id!r} has duplicate representation ids")
        evidence_ids = [e.evidence_id for e in self.evidence]
        if len(evidence_ids) != len(set(evidence_ids)):
            raise ValueError(f"announcement {self.announcement_id!r} has duplicate evidence ids")
        by_id = {r.representation_id: r for r in self.representations}
        for e in self.evidence:
            if e.representation_id is None:
                continue
            rep = by_id.get(e.representation_id)
            if rep is None:
                raise ValueError(f"evidence {e.evidence_id!r} names unknown copy {e.representation_id!r}")
            if e.kind is AvailabilityEvidenceKind.EDGAR_ACCEPTANCE and rep.kind is not RepresentationKind.SEC_ITEM_2_02_EXHIBIT:
                raise ValueError(f"EDGAR acceptance evidence {e.evidence_id!r} can only concern an SEC exhibit copy")
            if e.kind is AvailabilityEvidenceKind.ISSUER_CHANNEL_PUBLICATION and rep.kind is not RepresentationKind.ISSUER_IR_RELEASE:
                raise ValueError(f"issuer-channel evidence {e.evidence_id!r} can only concern an IR release copy")
        ir_originals = [r for r in self.representations if r.kind is RepresentationKind.ISSUER_IR_RELEASE and not r.is_amendment_or_reissue]
        if len(ir_originals) > 1:
            raise ValueError(f"announcement {self.announcement_id!r} has more than one original IR release copy")

    def envelope(self) -> AvailabilityEnvelope:
        return combine_availability(
            [e for e in self.evidence if e.kind in _LOWER_BOUND_KINDS],
            [e for e in self.evidence if e.kind in _UPPER_BOUND_KINDS],
        )


def permitted_representations(announcement: Announcement) -> tuple[AnnouncementRepresentation, ...]:
    """The hierarchy:

    1. the 8-K's EX-99.1, or if there is none its lowest-numbered Exhibit 99
       (a bare EX-99 counting as the lowest);
    2. the issuer's IR release.

    Amendments and re-issues are never permitted."""
    originals = [r for r in announcement.representations if not r.is_amendment_or_reissue]
    exhibits = sorted((r for r in originals if r.kind is RepresentationKind.SEC_ITEM_2_02_EXHIBIT), key=lambda r: r.exhibit_precedence())
    permitted = exhibits[:1]
    permitted += [r for r in originals if r.kind is RepresentationKind.ISSUER_IR_RELEASE]
    return tuple(permitted)


def representation_latest(announcement: Announcement, representation: AnnouncementRepresentation) -> Optional[dt.datetime]:
    """When this exact copy was certainly public: only evidence about the
    copy itself counts. An SEC exhibit's availability is its EDGAR
    acceptance; an Item 2.02 statement never counts."""
    if representation.kind is RepresentationKind.SEC_ITEM_2_02_EXHIBIT:
        kinds = {AvailabilityEvidenceKind.EDGAR_ACCEPTANCE}
    else:
        kinds = {AvailabilityEvidenceKind.ISSUER_CHANNEL_PUBLICATION}
    bounds = [
        e.upper_bound() for e in announcement.evidence
        if e.representation_id == representation.representation_id and e.kind in kinds
    ]
    return min(bounds, default=None)


@dataclass(frozen=True)
class BodySelection:
    t_eval: Optional[dt.datetime]
    """The earliest instant any permitted copy was certainly public; `None`
    when no permitted copy is knowable."""
    body: Optional[AnnouncementRepresentation]
    representation_latest: tuple[tuple[str, Optional[dt.datetime]], ...]


def select_body_at(announcement: Announcement, cutoff: dt.datetime) -> Optional[AnnouncementRepresentation]:
    """The highest-precedence permitted copy that was certainly public by
    `cutoff`; a later-public preferred copy never replaces it."""
    require_timezone_aware("cutoff", cutoff)
    knowable = []
    for rep in permitted_representations(announcement):
        latest = representation_latest(announcement, rep)
        if latest is not None and latest <= cutoff:
            knowable.append(rep)
    return min(knowable, key=lambda r: r.precedence, default=None)


def select_target_body(announcement: Announcement) -> BodySelection:
    latest_by_rep = tuple(
        (rep.representation_id, representation_latest(announcement, rep)) for rep in permitted_representations(announcement)
    )
    finite = [latest for _, latest in latest_by_rep if latest is not None]
    if not finite:
        return BodySelection(t_eval=None, body=None, representation_latest=latest_by_rep)
    t_eval = min(finite)
    return BodySelection(t_eval=t_eval, body=select_body_at(announcement, t_eval), representation_latest=latest_by_rep)


class SlotDisposition(Enum):
    SELECTED = "SELECTED"
    QUALIFYING_NOT_SELECTED = "QUALIFYING_NOT_SELECTED"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"


@dataclass(frozen=True)
class AnnouncementAssessment:
    announcement_id: str
    company_id: str
    edgar_accession: str
    envelope: AvailabilityEnvelope
    eligibility: EligibilityStatus
    disposition: SlotDisposition
    slot_number: Optional[int]


def _require_issuer_filed(announcements: Sequence[Announcement], issuer_cik: int) -> None:
    foreign = sorted(a.announcement_id for a in announcements if a.filer_cik != issuer_cik)
    if foreign:
        raise ValueError(f"announcements {foreign} were not filed by the issuer's frozen CIK {issuer_cik} (Q1)")


def assess_company_announcements(
    announcements: Sequence[Announcement], *, issuer_cik: int, window_start: dt.datetime, window_end: dt.datetime,
    documents_per_company: int = 2,
) -> tuple[AnnouncementAssessment, ...]:
    """Every announcement of one company, classified. Every one must have
    been filed by the issuer's frozen CIK. The first `documents_per_company`
    eligible announcements by (`latest`, `earliest`, accession) are the
    slots; later eligible ones are never targets."""
    companies = {a.company_id for a in announcements}
    if len(companies) > 1:
        raise ValueError(f"assess_company_announcements takes one company's announcements, got {sorted(companies)}")
    _require_issuer_filed(announcements, issuer_cik)
    assessed = [(a, a.envelope()) for a in announcements]
    eligibility = {a.announcement_id: window_eligibility(env, window_start=window_start, window_end=window_end) for a, env in assessed}
    eligible = sorted(
        ((a, env) for a, env in assessed if eligibility[a.announcement_id] is EligibilityStatus.ELIGIBLE),
        key=lambda pair: (pair[1].latest, pair[1].earliest, pair[0].edgar_accession),
    )
    slot_of = {a.announcement_id: index + 1 for index, (a, _) in enumerate(eligible[:documents_per_company])}
    results = []
    for a, env in assessed:
        status = eligibility[a.announcement_id]
        if a.announcement_id in slot_of:
            disposition, slot = SlotDisposition.SELECTED, slot_of[a.announcement_id]
        elif status is EligibilityStatus.ELIGIBLE:
            disposition, slot = SlotDisposition.QUALIFYING_NOT_SELECTED, None
        else:
            disposition, slot = SlotDisposition.NOT_ELIGIBLE, None
        results.append(AnnouncementAssessment(a.announcement_id, a.company_id, a.edgar_accession, env, status, disposition, slot))
    return tuple(sorted(results, key=lambda r: (r.slot_number is None, r.slot_number or 0, r.edgar_accession)))


class SlotStatus(Enum):
    BODY_SELECTED = "BODY_SELECTED"
    NO_KNOWABLE_PERMITTED_REPRESENTATION = "NO_KNOWABLE_PERMITTED_REPRESENTATION"


@dataclass(frozen=True)
class SlotRecord:
    """One selected slot, recorded append-only from metadata before the
    body is opened. Never reassigned or refilled."""

    binding: PreregistrationBinding
    company_id: str
    slot_number: int
    announcement_id: str
    edgar_accession: str
    announcement_earliest: dt.datetime
    announcement_latest: dt.datetime
    announcement_precision: EvidenceAvailabilityPrecision
    status: SlotStatus
    t_eval: Optional[dt.datetime]
    body_representation_id: Optional[str]
    body_source_type: Optional[str]
    representation_latest: tuple[tuple[str, Optional[dt.datetime]], ...]
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_binding("SlotRecord", self.binding)
        require_timezone_aware("recorded_at", self.recorded_at)
        if self.slot_number not in (1, 2):
            raise ValueError(f"slot_number must be 1 or 2, got {self.slot_number!r}")
        selected = self.status is SlotStatus.BODY_SELECTED
        if selected != (self.t_eval is not None and self.body_representation_id is not None):
            raise ValueError("a slot has a cutoff and body exactly when its status is BODY_SELECTED")


def build_slot_records(
    binding: PreregistrationBinding, announcements: Sequence[Announcement], *, issuer_cik: int, window_start: dt.datetime,
    window_end: dt.datetime, recorded_at: dt.datetime, documents_per_company: int = 2,
) -> tuple[SlotRecord, ...]:
    by_id = {a.announcement_id: a for a in announcements}
    records = []
    for assessment in assess_company_announcements(
        announcements, issuer_cik=issuer_cik, window_start=window_start, window_end=window_end,
        documents_per_company=documents_per_company,
    ):
        if assessment.disposition is not SlotDisposition.SELECTED:
            continue
        announcement = by_id[assessment.announcement_id]
        selection = select_target_body(announcement)
        status = SlotStatus.BODY_SELECTED if selection.body is not None else SlotStatus.NO_KNOWABLE_PERMITTED_REPRESENTATION
        records.append(SlotRecord(
            binding=binding, company_id=assessment.company_id, slot_number=assessment.slot_number,
            announcement_id=assessment.announcement_id, edgar_accession=assessment.edgar_accession,
            announcement_earliest=assessment.envelope.earliest, announcement_latest=assessment.envelope.latest,
            announcement_precision=assessment.envelope.precision, status=status,
            t_eval=selection.t_eval if selection.body is not None else None,
            body_representation_id=selection.body.representation_id if selection.body is not None else None,
            body_source_type=selection.body.source_type if selection.body is not None else None,
            representation_latest=selection.representation_latest, recorded_at=recorded_at,
        ))
    return tuple(records)


class UnavailabilityReason(Enum):
    NO_KNOWABLE_PERMITTED_REPRESENTATION = "NO_KNOWABLE_PERMITTED_REPRESENTATION"
    TEXT_UNOBTAINABLE = "TEXT_UNOBTAINABLE"
    TEXT_CORRUPT = "TEXT_CORRUPT"
    VERSION_UNRESOLVABLE = "VERSION_UNRESOLVABLE"


@dataclass(frozen=True)
class SlotUnavailability:
    """A data-quality fact recorded when it occurs, with its evidence. The
    slot is not refilled."""

    binding: PreregistrationBinding
    company_id: str
    slot_number: int
    reason: UnavailabilityReason
    evidence: str
    recorded_at: dt.datetime

    def __post_init__(self) -> None:
        require_binding("SlotUnavailability", self.binding)
        require_timezone_aware("recorded_at", self.recorded_at)
        if not isinstance(self.reason, UnavailabilityReason):
            raise ValueError(f"reason must be an UnavailabilityReason, got {self.reason!r}")
        if not self.evidence or not self.evidence.strip():
            raise ValueError("an unavailability must record its evidence")


class CompanyCompleteness(Enum):
    COMPLETE = "COMPLETE"
    PARTIAL = "PARTIAL"
    NO_EVALUABLE_DOCUMENT = "NO_EVALUABLE_DOCUMENT"


def company_completeness(
    company_id: str, slot_records: Sequence[SlotRecord], unavailabilities: Sequence[SlotUnavailability],
) -> CompanyCompleteness:
    """`k` = the company's slots with a selected body and no recorded
    unavailability: 2 COMPLETE, 1 PARTIAL, 0 NO_EVALUABLE_DOCUMENT. The
    company always stays in the denominator."""
    unavailable = {u.slot_number for u in unavailabilities if u.company_id == company_id}
    available = [
        r for r in slot_records
        if r.company_id == company_id and r.status is SlotStatus.BODY_SELECTED and r.slot_number not in unavailable
    ]
    return {2: CompanyCompleteness.COMPLETE, 1: CompanyCompleteness.PARTIAL}.get(len(available), CompanyCompleteness.NO_EVALUABLE_DOCUMENT)


def select_baselines(
    target: Announcement, candidates: Sequence[Announcement], *, t_eval: dt.datetime, count: int = 4,
) -> tuple[tuple[Announcement, AnnouncementRepresentation], ...]:
    """The `count` most recent (by `latest`) of the company's other
    qualifying announcements that were certainly public before the target
    could have been (`latest(b) < earliest(target)`) and have a permitted
    copy public by the target's cutoff. Qualifying is the target rule
    without the window: an UNKNOWN or conflicting envelope never qualifies.
    Chosen by availability alone, never content."""
    require_timezone_aware("t_eval", t_eval)
    _require_issuer_filed([c for c in candidates if c.company_id == target.company_id], target.filer_cik)
    target_earliest = target.envelope().earliest
    if target_earliest is None:
        raise ValueError(f"target {target.announcement_id!r} has no established earliest availability")
    usable = []
    for candidate in candidates:
        if candidate.announcement_id == target.announcement_id or candidate.company_id != target.company_id:
            continue
        envelope = candidate.envelope()
        if envelope.precision is EvidenceAvailabilityPrecision.UNKNOWN or envelope.conflicting:
            continue
        if not envelope.latest < target_earliest:
            continue
        body = select_body_at(candidate, t_eval)
        if body is None:
            continue
        usable.append((envelope.latest, candidate.edgar_accession, candidate, body))
    usable.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return tuple((candidate, body) for _, _, candidate, body in usable[:count])
