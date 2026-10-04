"""Frozen interpretation of captured SEC EDGAR metadata (-004 F1).

Every function here is deterministic and reads only bytes already captured.
None reads an exhibit body.

**Submissions index** (`data.sec.gov/submissions/CIK##########.json`, plus its
older pages). The filing rows used are the accession number, form, filing
date, items and primary document. A candidate filing must meet all of:

- form exactly `8-K` (never `8-K/A`);
- `2.02` among its items;
- a filing date in the acquisition range.

The submissions `acceptanceDateTime` field is never used as evidence.

**Filing index page** (`<accession>-index.htm`). It supplies the form type,
the accession, the EDGAR "Accepted" datetime, the items, the filer CIKs and
the document table.

- **Accepted datetime.** It is America/New_York local time, as Corpus V1
  established; it is resolved DST-aware, and a nonexistent or ambiguous
  local time is refused rather than guessed.
- **Exhibits.** Only an official-format exhibit typed `EX-99` or `EX-99.N`
  is a permitted SEC copy (-004, owner-approved: a bare `EX-99` counts as
  the lowest-numbered Exhibit 99). Any other exhibit type, and any
  unofficial PDF copy, is recorded but never read.
- **Q1.** The issuer's frozen CIK must be among the filers.

**Item 2.02 statement.** From the 8-K's own primary document, converted to
text, the section headed "Item 2.02" (up to the next item heading or the
signature block) is searched for the first full date introduced by "On" or
"dated" (optionally "dated as of"). That date is the announcement's
date-only lower bound.

- **US issuer.** If the filer's business address is in one of the 50 states
  or DC, the bound starts at 00:00 America/New_York (the -004 owner-approved
  rule): every such time zone is at or west of Eastern.
- **Otherwise.** The widest interval applies (00:00 at UTC+14).
- **No date.** There is no lower bound, and the frozen eligibility table
  treats the announcement's availability as UNKNOWN."""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import Any, Optional, Sequence
from zoneinfo import ZoneInfo

from investment_engine.evaluation.corpus_v2.availability import (
    Announcement,
    AnnouncementRepresentation,
    AvailabilityEvidence,
    AvailabilityEvidenceKind,
    RepresentationKind,
)

__all__ = [
    "PARSER_ID",
    "SEC_ARCHIVES",
    "EdgarInterpretationError",
    "submissions_url",
    "FilingRow",
    "SubmissionsPage",
    "parse_submissions",
    "parse_submissions_page",
    "older_page_urls",
    "candidate_filings",
    "filing_index_url",
    "IndexDocument",
    "FilingIndex",
    "parse_filing_index",
    "accepted_instant",
    "primary_document",
    "permitted_exhibit_documents",
    "ItemTwoZeroTwoStatement",
    "item_2_02_section",
    "item_2_02_statement",
    "build_announcement",
]

PARSER_ID = "CORPUS-V2-EDGAR-INTERPRETATION-1"
SEC_ARCHIVES = "https://www.sec.gov"
_SUBMISSIONS = "https://data.sec.gov/submissions/"
_EASTERN = ZoneInfo("America/New_York")
_ACCESSION = re.compile(r"\d{10}-\d{2}-\d{6}")
_EX99 = re.compile(r"EX-99(?:\.\d+)?")
_US_STATES_AND_DC = frozenset({
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "DC",
})
EASTERN_MIDNIGHT_ZONE = "America/New_York"


class EdgarInterpretationError(ValueError):
    """Captured bytes that cannot be interpreted under the frozen rules (a
    permanent outcome for that capture, never a guess)."""


def submissions_url(cik: int) -> str:
    return f"{_SUBMISSIONS}CIK{cik:010d}.json"


@dataclass(frozen=True)
class FilingRow:
    accession: str
    form: str
    filing_date: dt.date
    items: tuple[str, ...]
    primary_document: str


@dataclass(frozen=True)
class SubmissionsPage:
    cik: Optional[int]
    rows: tuple[FilingRow, ...]
    older_pages: tuple[tuple[str, dt.date, dt.date], ...]
    """(file name, filingFrom, filingTo) of each older page."""


def _rows(columns: dict) -> tuple[FilingRow, ...]:
    try:
        accessions = columns["accessionNumber"]
        n = len(accessions)
        forms, dates, items, primary = (columns[k] for k in ("form", "filingDate", "items", "primaryDocument"))
        if not all(len(c) == n for c in (forms, dates, items, primary)):
            raise EdgarInterpretationError("submissions columns have unequal lengths")
        rows = []
        for i in range(n):
            if not _ACCESSION.fullmatch(accessions[i] or ""):
                raise EdgarInterpretationError(f"malformed accession number {accessions[i]!r}")
            rows.append(FilingRow(
                accession=accessions[i], form=forms[i], filing_date=dt.date.fromisoformat(dates[i]),
                items=tuple(x.strip() for x in (items[i] or "").split(",") if x.strip()), primary_document=primary[i] or "",
            ))
        return tuple(rows)
    except (KeyError, TypeError, ValueError) as exc:
        if isinstance(exc, EdgarInterpretationError):
            raise
        raise EdgarInterpretationError(f"unreadable submissions columns: {exc}") from exc


def parse_submissions(raw: bytes) -> SubmissionsPage:
    try:
        data = json.loads(raw.decode("utf-8"))
        recent = data["filings"]["recent"]
        files = data["filings"].get("files", [])
        older = tuple(
            (f["name"], dt.date.fromisoformat(f["filingFrom"]), dt.date.fromisoformat(f["filingTo"])) for f in files
        )
        cik = int(data["cik"])
    except (ValueError, KeyError, TypeError) as exc:
        raise EdgarInterpretationError(f"unreadable submissions index: {exc}") from exc
    return SubmissionsPage(cik=cik, rows=_rows(recent), older_pages=older)


def parse_submissions_page(raw: bytes) -> tuple[FilingRow, ...]:
    try:
        data = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        raise EdgarInterpretationError(f"unreadable submissions page: {exc}") from exc
    return _rows(data)


def older_page_urls(page: SubmissionsPage, earliest: dt.date) -> tuple[str, ...]:
    """Every older page whose filing range reaches `earliest` or later."""
    return tuple(f"{_SUBMISSIONS}{name}" for name, _, filing_to in page.older_pages if filing_to >= earliest)


def candidate_filings(rows: Sequence[FilingRow], *, earliest: dt.date, latest: dt.date) -> tuple[FilingRow, ...]:
    """Original Item 2.02 8-Ks filed in [`earliest`, `latest`], deduplicated by
    accession, in accession order."""
    found = {}
    for row in rows:
        if row.form == "8-K" and "2.02" in row.items and earliest <= row.filing_date <= latest:
            found.setdefault(row.accession, row)
    return tuple(found[a] for a in sorted(found))


def filing_index_url(cik: int, accession: str) -> str:
    if not _ACCESSION.fullmatch(accession):
        raise ValueError(f"malformed accession number {accession!r}")
    return f"{SEC_ARCHIVES}/Archives/edgar/data/{cik}/{accession.replace('-', '')}/{accession}-index.htm"


# --- A minimal tolerant DOM for EDGAR index pages ------------------------------

_VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "wbr"})


class _Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag: str, attrs: dict, parent: Optional["_Node"]) -> None:
        self.tag, self.attrs, self.children, self.parent = tag, attrs, [], parent

    def classes(self) -> set:
        return set((self.attrs.get("class") or "").split())

    def iter(self):
        yield self
        for child in self.children:
            if isinstance(child, _Node):
                yield from child.iter()

    def text(self) -> str:
        parts = []
        for child in self.children:
            if isinstance(child, _Node):
                parts.append("\n" if child.tag == "br" else child.text())
            else:
                parts.append(child)
        return "".join(parts)


class _DomBuilder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Node("#root", {}, None)
        self._current = self.root

    def handle_starttag(self, tag, attrs) -> None:
        node = _Node(tag, {k: (v or "") for k, v in attrs}, self._current)
        self._current.children.append(node)
        if tag not in _VOID:
            self._current = node

    def handle_startendtag(self, tag, attrs) -> None:
        self._current.children.append(_Node(tag, {k: (v or "") for k, v in attrs}, self._current))

    def handle_endtag(self, tag) -> None:
        node = self._current
        while node is not None and node.tag != tag:
            node = node.parent
        if node is not None and node.parent is not None:
            self._current = node.parent

    def handle_data(self, data) -> None:
        self._current.children.append(data)


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


@dataclass(frozen=True)
class IndexDocument:
    sequence: str
    description: str
    filename: str
    url: str
    doc_type: str


@dataclass(frozen=True)
class FilingIndex:
    accession: str
    form_type: str
    accepted_local: str
    filing_date: Optional[str]
    items: tuple[str, ...]
    filer_ciks: tuple[int, ...]
    documents: tuple[IndexDocument, ...]
    business_address_state: Optional[str] = None
    """The two-letter state of the filer's business address, if stated."""


def _absolute(href: str) -> str:
    if href.startswith("/ix?doc="):
        href = href[len("/ix?doc="):]
    if href.startswith("http://") or href.startswith("https://"):
        return href
    if not href.startswith("/"):
        raise EdgarInterpretationError(f"unexpected document link {href!r}")
    return f"{SEC_ARCHIVES}{href}"


def parse_filing_index(raw: bytes) -> FilingIndex:
    builder = _DomBuilder()
    builder.feed(raw.decode("utf-8", errors="replace"))
    builder.close()
    nodes = list(builder.root.iter())
    by_id = {n.attrs.get("id"): n for n in nodes if n.attrs.get("id")}
    form_match = re.search(r"Form\s+(\S+)", _squash(by_id["formName"].text())) if "formName" in by_id else None
    accession_match = _ACCESSION.search(by_id["secNum"].text()) if "secNum" in by_id else None
    if form_match is None or accession_match is None:
        raise EdgarInterpretationError("the index page names no form type or accession number")
    info = {}
    for node in nodes:
        if "infoHead" in node.classes():
            siblings = [c for c in node.parent.children if isinstance(c, _Node)]
            following = siblings[siblings.index(node) + 1:] if node in siblings else []
            value = next((s for s in following if "info" in s.classes()), None)
            if value is not None:
                info.setdefault(_squash(node.text()), value.text())
    accepted = _squash(info.get("Accepted", ""))
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", accepted):
        raise EdgarInterpretationError(f"the index page has no well-formed Accepted datetime ({accepted!r})")
    items = tuple(re.findall(r"Item\s+(\d\.\d\d)", info.get("Items", "")))
    filers = []
    for node in nodes:
        if node.tag == "span" and "companyName" in node.classes() and "(Filer)" in node.text():
            match = re.search(r"\b(\d{10})\b", node.text())
            if match:
                filers.append(int(match.group(1)))
    business_state = None
    for node in nodes:
        if node.tag == "div" and "mailer" in node.classes() and _squash(node.text()).startswith("Business Address"):
            states = [
                _squash(n.text()) for n in node.iter()
                if n is not node and n.tag == "span" and "mailerAddress" in n.classes() and re.fullmatch(r"[A-Z]{2}", _squash(n.text()))
            ]
            business_state = states[0] if states else None
            break
    documents = []
    for table in (n for n in nodes if n.tag == "table" and "tableFile" in n.classes()):
        for row in (n for n in table.iter() if n.tag == "tr"):
            cells = [c for c in row.children if isinstance(c, _Node) and c.tag == "td"]
            if len(cells) != 5:
                continue
            link = next((n for n in cells[2].iter() if n.tag == "a" and n.attrs.get("href")), None)
            if link is None:
                continue
            documents.append(IndexDocument(
                sequence=_squash(cells[0].text()), description=_squash(cells[1].text()), filename=_squash(link.text()),
                url=_absolute(link.attrs["href"]), doc_type=_squash(cells[3].text()),
            ))
    return FilingIndex(
        accession=accession_match.group(0), form_type=form_match.group(1), accepted_local=accepted,
        filing_date=_squash(info["Filing Date"]) if "Filing Date" in info else None, items=items,
        filer_ciks=tuple(filers), documents=tuple(documents), business_address_state=business_state,
    )


def accepted_instant(accepted_local: str) -> dt.datetime:
    """EDGAR "Accepted" local time (America/New_York) to UTC, DST-aware.
    A local time that does not exist, or occurs twice, is refused."""
    naive = dt.datetime.strptime(accepted_local, "%Y-%m-%d %H:%M:%S")
    first, second = naive.replace(tzinfo=_EASTERN, fold=0), naive.replace(tzinfo=_EASTERN, fold=1)
    if first.utcoffset() != second.utcoffset():
        raise EdgarInterpretationError(f"accepted time {accepted_local} is ambiguous in America/New_York")
    instant = first.astimezone(dt.timezone.utc)
    if instant.astimezone(_EASTERN).replace(tzinfo=None) != naive:
        raise EdgarInterpretationError(f"accepted time {accepted_local} does not exist in America/New_York")
    return instant


_OFFICIAL_FORMATS = (".htm", ".html", ".txt")


def _official(document: IndexDocument) -> bool:
    """EDGAR's official document formats are HTML and ASCII text; a PDF (or
    other) copy is unofficial and is never read."""
    return document.filename.lower().endswith(_OFFICIAL_FORMATS)


def primary_document(index: FilingIndex) -> IndexDocument:
    matches = [d for d in index.documents if d.doc_type == index.form_type and _official(d)]
    if len(matches) != 1:
        raise EdgarInterpretationError(f"{index.accession} has {len(matches)} official primary {index.form_type} documents")
    return matches[0]


def permitted_exhibit_documents(index: FilingIndex) -> tuple[IndexDocument, ...]:
    """Official-format exhibits typed `EX-99` or `EX-99.N`, in document order."""
    return tuple(d for d in index.documents if _EX99.fullmatch(d.doc_type) and _official(d))


@dataclass(frozen=True)
class ItemTwoZeroTwoStatement:
    date: dt.date
    matched_text: str


_ITEM_HEADING = re.compile(r"\bitem\s*(\d{1,2})\s*\.\s*(\d{2})\b", re.IGNORECASE)
_SIGNATURE = re.compile(r"\bsignatures?\b", re.IGNORECASE)
_MONTH_NAMES = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}
_MONTHS = "|".join(sorted(_MONTH_NAMES, key=len, reverse=True))
_STATEMENT_DATE = re.compile(
    rf"\b(?:on|dated(?:\s+as\s+of)?)\s+({_MONTHS})\.?\s+(\d{{1,2}})\s*,\s*(\d{{4}})\b", re.IGNORECASE,
)


def item_2_02_section(text: str) -> Optional[str]:
    headings = list(_ITEM_HEADING.finditer(text))
    start = next((m for m in headings if (int(m.group(1)), m.group(2)) == (2, "02")), None)
    if start is None:
        return None
    end = len(text)
    following = next((m for m in headings if m.start() > start.end() and (int(m.group(1)), m.group(2)) != (2, "02")), None)
    if following is not None:
        end = following.start()
    signature = _SIGNATURE.search(text, start.end(), end)
    if signature is not None:
        end = signature.start()
    return text[start.end():end]


def item_2_02_statement(text: str) -> Optional[ItemTwoZeroTwoStatement]:
    section = item_2_02_section(text)
    if section is None:
        return None
    match = _STATEMENT_DATE.search(section)
    if match is None:
        return None
    try:
        date = dt.date(int(match.group(3)), _MONTH_NAMES[match.group(1).lower()], int(match.group(2)))
    except ValueError:
        return None
    return ItemTwoZeroTwoStatement(date=date, matched_text=_squash(match.group(0)))


def build_announcement(
    *, company_id: str, issuer_cik: int, index: FilingIndex, statement: Optional[ItemTwoZeroTwoStatement],
    index_capture_hash: str, primary_document_capture_hash: str,
) -> Announcement:
    """The frozen `Announcement` for one interpreted filing. Raises
    `EdgarInterpretationError` when the filing does not qualify."""
    if index.form_type != "8-K":
        raise EdgarInterpretationError(f"{index.accession} is a {index.form_type}, not an original 8-K")
    if "2.02" not in index.items:
        raise EdgarInterpretationError(f"{index.accession} does not furnish Item 2.02")
    if issuer_cik not in index.filer_ciks:
        raise EdgarInterpretationError(f"{index.accession} was not filed by the issuer's frozen CIK {issuer_cik} (Q1)")
    accepted = accepted_instant(index.accepted_local)
    representations = tuple(
        AnnouncementRepresentation(
            representation_id=f"{index.accession}:{doc.sequence}:{doc.doc_type}", kind=RepresentationKind.SEC_ITEM_2_02_EXHIBIT,
            source_locator=doc.url, exhibit_number=doc.doc_type,
        )
        for doc in permitted_exhibit_documents(index)
    )
    evidence = []
    if statement is not None:
        us_issuer = index.business_address_state in _US_STATES_AND_DC
        evidence.append(AvailabilityEvidence(
            evidence_id="ITEM-2.02-STATEMENT", kind=AvailabilityEvidenceKind.ITEM_2_02_ANNOUNCEMENT_STATEMENT,
            source_locator=f"capture:{primary_document_capture_hash}", date=statement.date,
            lower_bound_zone=EASTERN_MIDNIGHT_ZONE if us_issuer else None,
        ))
    for rep in representations:
        evidence.append(AvailabilityEvidence(
            evidence_id=f"EDGAR-ACCEPTANCE:{rep.representation_id}", kind=AvailabilityEvidenceKind.EDGAR_ACCEPTANCE,
            source_locator=f"capture:{index_capture_hash}", instant=accepted, representation_id=rep.representation_id,
        ))
    if not representations:
        evidence.append(AvailabilityEvidence(
            evidence_id="EDGAR-ACCEPTANCE", kind=AvailabilityEvidenceKind.EDGAR_ACCEPTANCE,
            source_locator=f"capture:{index_capture_hash}", instant=accepted,
        ))
    return Announcement(
        announcement_id=index.accession, company_id=company_id, edgar_accession=index.accession, filer_cik=issuer_cik,
        representations=representations, evidence=tuple(evidence),
    )
