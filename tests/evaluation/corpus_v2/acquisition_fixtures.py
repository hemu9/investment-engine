"""Invented SEC EDGAR responses for the acquisition tests, modelled on the real
layouts of submissions JSON, filing index pages and 8-K documents. The
issuer "ACME CORP" (CIK 1000001), every filing, date and figure here is
fictitious. No Corpus V2 company's real document is used."""

from __future__ import annotations

import datetime as dt
import html
import json
from dataclasses import dataclass, field

from investment_engine.evaluation.corpus_v2.acquisition.transport import TransportResponse

CIK = 1000001
COMPANY = "ACME"


@dataclass
class Filing:
    accession: str
    form: str
    filed: dt.date
    accepted_local: str
    items: tuple[str, ...]
    statement: str = "On {date}, ACME Corp issued a press release announcing its financial results."
    exhibits: tuple[tuple[str, str], ...] = (("EX-99.1", "ex991.htm"),)
    body: str = "ACME REPORTS RESULTS. Comparable sales increased 3.8% in the quarter."
    filer_cik: int = CIK
    extra_documents: tuple[tuple[str, str], ...] = ()
    business_state: str = "CA"

    @property
    def folder(self) -> str:
        return f"https://www.sec.gov/Archives/edgar/data/{CIK}/{self.accession.replace('-', '')}"

    @property
    def index_url(self) -> str:
        return f"{self.folder}/{self.accession}-index.htm"

    @property
    def primary_url(self) -> str:
        return f"{self.folder}/acme-8k.htm"

    def exhibit_url(self, filename: str) -> str:
        return f"{self.folder}/{filename}"


def submissions_json(filings: list[Filing]) -> bytes:
    columns = {k: [] for k in ("accessionNumber", "filingDate", "reportDate", "acceptanceDateTime", "form", "items",
                               "primaryDocument", "primaryDocDescription")}
    for f in filings:
        columns["accessionNumber"].append(f.accession)
        columns["filingDate"].append(f.filed.isoformat())
        columns["reportDate"].append(f.filed.isoformat())
        columns["acceptanceDateTime"].append(f.accepted_local.replace(" ", "T") + ".000Z")
        columns["form"].append(f.form)
        columns["items"].append(",".join(f.items))
        columns["primaryDocument"].append("acme-8k.htm")
        columns["primaryDocDescription"].append(f.form)
    return json.dumps({"cik": str(CIK), "name": "ACME CORP", "filings": {"recent": columns, "files": []}}).encode()


def index_html(f: Filing) -> bytes:
    rows = [("1", f.form, "acme-8k.htm", f.form)]
    rows += [(str(i + 2), doc_type, filename, doc_type) for i, (doc_type, filename) in enumerate(f.exhibits)]
    rows += [(str(i + 10), doc_type, filename, doc_type) for i, (doc_type, filename) in enumerate(f.extra_documents)]
    table = "".join(
        f'<tr><td scope="row">{seq}</td><td scope="row">{html.escape(desc)}</td>'
        f'<td scope="row"><a href="/Archives/edgar/data/{CIK}/{f.accession.replace("-", "")}/{name}">{name}</a></td>'
        f'<td scope="row">{doc_type}</td><td scope="row">1234</td></tr>'
        for seq, desc, name, doc_type in rows
    )
    items = "".join(f"Item {i}: Something<br />" for i in f.items)
    page = f"""<html><head><title>EDGAR Filing Index</title></head><body>
<div id="formDiv"><div id="formHeader"><div id="formName"><strong>Form {f.form}</strong> - Current report: </div>
<div id="secNum"><strong>SEC Accession No.</strong> {f.accession} </div></div>
<div class="formContent"><div class="formGrouping"><div class="infoHead">Filing Date</div><div class="info">{f.filed.isoformat()}</div>
<div class="infoHead">Accepted</div><div class="info">{f.accepted_local}</div></div>
<div class="formGrouping"><div class="infoHead">Items</div><div class="info">{items}</div></div></div></div>
<div class="formDiv"><table class="tableFile" summary="Document Format Files">
<tr><th scope="col">Seq</th><th scope="col">Description</th><th scope="col">Document</th><th scope="col">Type</th><th scope="col">Size</th></tr>
{table}</table></div>
<div class="filerDiv"><div class="mailer">Business Address <span class="mailerAddress">1 ACME WAY</span>
<span class="mailerAddress">SPRINGFIELD <span class="mailerAddress">{f.business_state}</span> 99999 </span></div>
<div class="companyInfo"><span class="companyName">ACME CORP (Filer)
<acronym title="Central Index Key">CIK</acronym>: <a href="/cgi-bin/browse-edgar?CIK={f.filer_cik:010d}&amp;action=getcompany">{f.filer_cik:010d} (see all company filings)</a></span></div></div>
</body></html>"""
    return page.encode()


def primary_html(f: Filing) -> bytes:
    filed = f.filed.strftime("%B %-d, %Y")
    statement = f.statement.format(date=filed)
    return f"""<html><body><div style="display:none"><ix:header><ix:hidden>dei:hidden</ix:hidden></ix:header></div>
<p>FORM 8-K CURRENT REPORT. Date of Report (Date of earliest event reported): {filed}</p>
<p><b>Item 2.02 Results of Operations and Financial Condition.</b></p><p>{statement}</p>
<p><b>Item 9.01 Financial Statements and Exhibits.</b></p><p>On December 1, 1999, an unrelated date appears here.</p>
<p>SIGNATURES</p></body></html>""".encode()


def exhibit_html(body: str) -> bytes:
    return f"<html><body><p>{html.escape(body)}</p></body></html>".encode()


@dataclass
class FakeEdgarTransport:
    filings: list[Filing]
    now: dt.datetime
    failing_urls: set = field(default_factory=set)
    body_override: dict = field(default_factory=dict)
    requests: list = field(default_factory=list)
    component_id: str = "CORPUS-V2-ACQUISITION-TRANSPORT"
    manifest_sha256: str = "7" * 64

    def get(self, url: str) -> TransportResponse:
        self.requests.append(url)
        if url in self.failing_urls:
            return self._response(url, 503, b"Service Unavailable", "text/plain")
        if url == f"https://data.sec.gov/submissions/CIK{CIK:010d}.json":
            return self._response(url, 200, submissions_json(self.filings), "application/json")
        for f in self.filings:
            if url == f.index_url:
                return self._response(url, 200, index_html(f), "text/html")
            if url == f.primary_url:
                return self._response(url, 200, primary_html(f), "text/html")
            for _, filename in f.exhibits:
                if url == f.exhibit_url(filename):
                    body = self.body_override.get(f.accession, f.body)
                    return self._response(url, 200, exhibit_html(body), "text/html; charset=utf-8")
        return self._response(url, 404, b"Not Found", "text/plain")

    def _response(self, url, status, body, content_type):
        return TransportResponse(url=url, status=status, headers=(("content-type", content_type),), body=body, retrieved_at=self.now)


def acme_filings() -> list[Filing]:
    return [
        Filing("0001000001-26-000004", "8-K", dt.date(2026, 4, 28), "2026-04-28 16:30:05", ("2.02", "9.01"),
               body="ACME REPORTS FIRST QUARTER RESULTS. Comparable sales increased 6.1% in the quarter."),
        Filing("0001000001-26-000007", "8-K", dt.date(2026, 7, 28), "2026-07-28 16:30:05", ("2.02", "9.01"),
               body="ACME REPORTS SECOND QUARTER RESULTS. Comparable sales increased 5.7% in the quarter."),
        Filing("0001000001-26-000008", "8-K", dt.date(2026, 8, 3), "2026-08-03 09:00:00", ("5.02", "9.01")),
        Filing("0001000001-26-000009", "8-K/A", dt.date(2026, 8, 5), "2026-08-05 09:00:00", ("2.02", "9.01")),
        Filing("0001000001-26-000012", "8-K", dt.date(2026, 10, 27), "2026-10-27 16:30:05", ("2.02", "9.01"),
               body="ACME REPORTS THIRD QUARTER RESULTS. Comparable sales increased 3.8% in the quarter."),
        Filing("0001000001-27-000002", "8-K", dt.date(2027, 1, 26), "2027-01-26 16:30:05", ("2.02", "9.01"),
               body="ACME REPORTS FOURTH QUARTER RESULTS. Comparable sales increased 4.4% in the quarter."),
        Filing("0001000001-27-000005", "8-K", dt.date(2027, 4, 27), "2027-04-27 16:30:05", ("2.02", "9.01"),
               body="ACME REPORTS FIRST QUARTER RESULTS. Comparable sales increased 2.0% in the quarter."),
    ]
