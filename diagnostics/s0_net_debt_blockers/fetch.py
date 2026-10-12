"""S0 data-blocker investigation, part B: retrieve directly relevant filing passages and concept data.

Read-only diagnostic. Committed and pushed BEFORE it is run; its target list and selection rules are fixed here.
New evidence goes to a SEPARATE git-ignored cache, `data/s0_net_debt_blockers/raw/<retrieval start, UTC>/`.
#24's raw files and every earlier diagnostic output are never written. The committed manifest
`fetch_manifest.json` records, for every request: URL, retrieval time (UTC), HTTP status, bytes, SHA-256 and
local path. The evidence is TODAY's retrieval (R2), distinct from #24's original capture (2026-10-11T01:43Z).
EDGAR archive documents are fixed per accession. Each passage is attributed to its accession, whose
public availability is #24's conservative bound (23:59:59 UTC-05:00 on the EDGAR filing date). It is never
treated as available earlier.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/fetch.py filings
    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/fetch.py supplement
    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/fetch.py concepts
    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/fetch.py supplement_2
    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/fetch.py supplement_3

Stage `filings` (fixed targets, below). For each accession:
- `FilingSummary.xml` from the EDGAR archive;
- the rendered statement page(s) it names, chosen by rule:
  - BALANCE_SHEET: the first report in MenuCategory "Statements" whose ShortName matches
    /balance sheet|financial condition|financial position/i and not /parenthetical/i;
  - INCOME_STATEMENT (revenue targets only): the first "Statements" report matching
    /operations|income|earnings/i and not /parenthetical|comprehensive/i;
  - DEBT_DETAILS (debt targets only): up to 4 reports in MenuCategory "Details" whose ShortName matches
    /debt|borrowing/i, in FilingSummary order.

Stage `supplement` (Deviation 1, added after stage `filings` ran and before any later stage). The BALANCE_SHEET
rule matched no report in UNH's FY2021 10-K (0000731766-22-000008), because that filing places
"Consolidated Balance Sheets" (R3.htm) in MenuCategory "Uncategorized", not "Statements". The page that
filing's own FilingSummary.xml names is fetched explicitly. The rule itself is not changed.

Stage `concepts` (rule fixed now, applied to stage-1 output). For each issuer, the companyconcept response of
every us-gaap element that:
- appears as a row on a retrieved BALANCE_SHEET page of that issuer;
- has a local name matching /Debt|Borrowing|CommercialPaper|NotesPayable|LoansPayable|LeaseObligation|
  FinanceLease|^Cash/;
- is not one of production's 12 captured concepts.
Stage `supplement_2` (Deviation 2, added after stage `concepts` ran). The DEBT_DETAILS rule did not reach
the passages that carry two disputed combined totals:
- MRK's `DebtLongtermAndShorttermCombinedAmount` (49,300 at 2025-12-31) appears on none of the four selected
  pages. The filing's "Financial Instruments - Narrative (Details)" (R66) and its "Loans Payable, Long-Term
  Debt and Leases" note (R19) are fetched.
- UNH's combined total is the "Carrying Value" of its debt table (77,681 at 2025-12-31; 44,632 at
  2021-12-31). Its face balance-sheet lines sum to 78,389 and 46,003. The note text (R17) of each 10-K is
  fetched.
Pages are named by each filing's own FilingSummary.xml. No other page is fetched.

Stage `supplement_3` (Deviation 3, added after stage `supplement_2` ran). Seven HON rows are SOLVED with
NET_DEBT from production's R1 representation, the 10-K's `DebtLongtermAndShorttermCombinedAmount`. At
2025-12-31 that is 28,687, while the 10-Qs tag the same 28,687 as `LongTermDebt` and report short-term
borrowings of 5,893 separately. The unchanged BALANCE_SHEET and DEBT_DETAILS rules are applied to the two
HON 10-Ks behind those rows, to obtain the filer's own label for the combined figure. No other filing is
added.

HTTP 404 is recorded as "no companyconcept facts for this element". That does not show that the filer never
reported the element.

Fetching: production's SEC User-Agent, at most 5 requests per second, up to 3 attempts. No VALIDATION or
reserve evidence is read.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RAW_ROOT = REPO / "data" / "s0_net_debt_blockers" / "raw"
MANIFEST = HERE / "fetch_manifest.json"

CIK = {"AAPL": 320193, "AMGN": 318154, "DOW": 1751788, "HD": 354950, "HON": 773840, "JNJ": 200406, "JPM": 19617,
       "MCD": 63908, "MRK": 310158, "SMG": 825542, "TRV": 86312, "UNH": 731766, "WMT": 104169}

# (ticker, accession, form, purpose, pages). Purpose ties each target to a blocker in baseline_inventory.json.
TARGETS: tuple[tuple[str, str, str, str, tuple[str, ...]], ...] = (
    ("AAPL", "0000320193-25-000079", "10-K", "NET_DEBT: anchor 2025-09-27 incomplete representation", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("AMGN", "0000318154-26-000010", "10-K", "NET_DEBT: anchor 2025-12-31 incomplete representation", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("DOW", "0001751788-26-000018", "10-K", "NET_DEBT: anchor 2025-12-31 cash only", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("HD", "0001628280-26-019436", "10-K", "NET_DEBT: anchor 2026-02-01 LongTermDebt only", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("HD", "0001628280-26-038247", "10-Q", "NET_DEBT: anchor 2026-02-01 10-Q cash only", ("BALANCE_SHEET",)),
    ("HON", "0000773840-24-000014", "10-K", "NET_DEBT: anchor 2023-12-31 incomplete (12 missing rows)", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("HON", "0000773840-26-000057", "10-Q", "NET_DEBT: anchor 2025-12-31 10-Q incomplete", ("BALANCE_SHEET",)),
    ("JNJ", "0000200406-26-000016", "10-K", "NET_DEBT: anchor 2025-12-28 R2/R3 disagree within filing", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("JNJ", "0000200406-26-000087", "10-Q", "NET_DEBT: anchor 2025-12-28 10-Q incomplete", ("BALANCE_SHEET",)),
    ("JPM", "0001628280-26-008131", "10-K", "NET_DEBT: anchor 2025-12-31 ShortTermBorrowings only", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("MCD", "0000063908-26-000035", "10-K", "NET_DEBT: anchor 2025-12-31 incomplete representation", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("MCD", "0000063908-26-000051", "10-Q", "NET_DEBT: anchor 2025-12-31 10-Q incomplete", ("BALANCE_SHEET",)),
    ("MRK", "0000310158-26-000063", "10-K", "NET_DEBT: anchor 2025-12-31 R1/R2 disagree within filing", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("SMG", "0000825542-25-000022", "10-K", "NET_DEBT: anchor 2025-09-30 incomplete representation", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("SMG", "0000825542-26-000008", "10-Q", "NET_DEBT: anchor 2025-09-30 10-Q incomplete", ("BALANCE_SHEET",)),
    ("TRV", "0000086312-26-000065", "10-K", "NET_DEBT: anchor 2025-12-31 no unrestricted cash concept", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("UNH", "0000731766-26-000062", "10-K", "NET_DEBT: anchor 2025-12-31 R1/R2 disagree within filing", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("UNH", "0000731766-22-000008", "10-K", "NET_DEBT: anchor 2021-12-31 cross-filing conflict (10-K side)", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("UNH", "0000731766-22-000019", "10-Q", "NET_DEBT: anchor 2021-12-31 cross-filing conflict (10-Q side)", ("BALANCE_SHEET",)),
    ("WMT", "0000104169-26-000055", "10-K", "REVENUE: cross-concept value conflict", ("INCOME_STATEMENT",)),
    ("DOW", "0001751788-23-000014", "10-K", "REVENUE: FY2022 absent from captured Revenues facts", ("INCOME_STATEMENT",)),
)
CAPTURED = {
    "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "WeightedAverageNumberOfDilutedSharesOutstanding",
    "LongTermDebtNoncurrent", "LongTermDebt", "DebtCurrent", "ShortTermBorrowings", "LongTermDebtCurrent",
    "DebtLongtermAndShorttermCombinedAmount", "CashAndCashEquivalentsAtCarryingValue",
    "CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations",
}
CONCEPT_PATTERN = re.compile(r"Debt|Borrowing|CommercialPaper|NotesPayable|LoansPayable|LeaseObligation|FinanceLease|^Cash")
REQUEST_INTERVAL = 0.2
MAX_ATTEMPTS = 3


def _user_agent() -> str:
    from investment_engine.point_in_time.market_data import SEC_USER_AGENT
    return SEC_USER_AGENT


def _get(url: str, dest: Path, entries: list, meta: dict) -> bytes | None:
    status, body, note = None, None, ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        time.sleep(REQUEST_INTERVAL)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": _user_agent()}), timeout=30) as r:
                status, body = r.status, r.read()
            note = f"attempt {attempt}"
            break
        except urllib.error.HTTPError as e:
            status, note = e.code, f"attempt {attempt}: HTTP {e.code}"
            if e.code == 404:
                break
        except Exception as e:  # noqa: BLE001 -- recorded, retried, then FETCH_FAILED
            note = f"attempt {attempt}: {type(e).__name__}"
        time.sleep(2 * attempt)
    retrieved = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    local = None
    if body is not None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)
        local = str(dest.relative_to(REPO))
    entries.append({**meta, "url": url, "retrieved_at": retrieved, "http_status": status, "note": note,
                    "bytes": len(body) if body is not None else None,
                    "sha256": hashlib.sha256(body).hexdigest() if body is not None else None, "local_path": local})
    return body


def _reports(summary: bytes) -> list[dict]:
    text = summary.decode("utf-8", "replace")
    out = []
    for block in re.findall(r"<Report[ >].*?</Report>", text, re.S):
        field = {k: (re.search(rf"<{k}>(.*?)</{k}>", block, re.S) or [None, None])[1] for k in
                 ("HtmlFileName", "ShortName", "LongName", "MenuCategory")}
        if field["HtmlFileName"]:
            out.append(field)
    return out


def select_pages(reports: list[dict], pages: tuple[str, ...]) -> list[tuple[str, dict]]:
    chosen = []
    statements = [r for r in reports if (r["MenuCategory"] or "") == "Statements"]
    for page in pages:
        if page == "BALANCE_SHEET":
            hit = next((r for r in statements if re.search(r"balance sheet|financial condition|financial position", r["ShortName"] or "", re.I)
                        and not re.search(r"parenthetical", r["ShortName"] or "", re.I)), None)
            chosen += [(page, hit)] if hit else []
        elif page == "INCOME_STATEMENT":
            hit = next((r for r in statements if re.search(r"operations|income|earnings", r["ShortName"] or "", re.I)
                        and not re.search(r"parenthetical|comprehensive", r["ShortName"] or "", re.I)), None)
            chosen += [(page, hit)] if hit else []
        elif page == "DEBT_DETAILS":
            hits = [r for r in reports if (r["MenuCategory"] or "") == "Details" and re.search(r"debt|borrowing", r["ShortName"] or "", re.I)]
            chosen += [(page, r) for r in hits[:4]]
    return chosen


TARGETS_3: tuple[tuple[str, str, str, str, tuple[str, ...]], ...] = (
    ("HON", "0000773840-26-000013", "10-K", "NET_DEBT: SOLVED rows via R1 at 2025-12-31 (Deviation 3)", ("BALANCE_SHEET", "DEBT_DETAILS")),
    ("HON", "0000773840-25-000010", "10-K", "NET_DEBT: SOLVED rows via R1 at 2024-12-31 (Deviation 3)", ("BALANCE_SHEET", "DEBT_DETAILS")),
)


def filings(stage: str = "filings", targets: tuple = TARGETS) -> None:
    started = dt.datetime.now(dt.timezone.utc)
    root = RAW_ROOT / started.strftime("%Y%m%dT%H%M%SZ")
    entries: list = []
    for ticker, accn, form, purpose, pages in targets:
        base = f"https://www.sec.gov/Archives/edgar/data/{CIK[ticker]}/{accn.replace('-', '')}"
        meta = {"stage": stage, "ticker": ticker, "accession": accn, "form": form, "purpose": purpose}
        summary = _get(f"{base}/FilingSummary.xml", root / "filings" / accn / "FilingSummary.xml", entries,
                       {**meta, "kind": "FilingSummary"})
        if summary is None:
            continue
        for page, report in select_pages(_reports(summary), pages):
            _get(f"{base}/{report['HtmlFileName']}", root / "filings" / accn / report["HtmlFileName"], entries,
                 {**meta, "kind": page, "short_name": report["ShortName"], "long_name": report["LongName"]})
    _write_manifest(stage, started, root, entries)


SUPPLEMENT = (("UNH", "0000731766-22-000008", "10-K", "R3.htm", "Consolidated Balance Sheets",
               "Deviation 1: BALANCE_SHEET page filed under MenuCategory 'Uncategorized'"),)


SUPPLEMENT_2 = (
    ("MRK", "0000310158-26-000063", "10-K", "R66.htm", "Financial Instruments - Narrative (Details)",
     "Deviation 2: locate MRK's combined debt total 49,300"),
    ("MRK", "0000310158-26-000063", "10-K", "R19.htm", "Loans Payable, Long-Term Debt and Leases (Notes)",
     "Deviation 2: MRK debt note text"),
    ("UNH", "0000731766-26-000062", "10-K", "R17.htm", "Short-Term Borrowings and Long-Term Debt (Notes)",
     "Deviation 2: UNH debt note text, FY2025 (carrying value 77,681 vs face 78,389)"),
    ("UNH", "0000731766-22-000008", "10-K", "R17.htm", "Short-Term Borrowings and Long-Term Debt (Notes)",
     "Deviation 2: UNH debt note text, FY2021 (carrying value 44,632 vs face 46,003)"),
)


def supplement(stage: str = "supplement", pages: tuple = SUPPLEMENT) -> None:
    started = dt.datetime.now(dt.timezone.utc)
    root = RAW_ROOT / started.strftime("%Y%m%dT%H%M%SZ")
    entries: list = []
    for ticker, accn, form, page, short_name, reason in pages:
        base = f"https://www.sec.gov/Archives/edgar/data/{CIK[ticker]}/{accn.replace('-', '')}"
        _get(f"{base}/{page}", root / "filings" / accn / page, entries,
             {"stage": stage, "ticker": ticker, "accession": accn, "form": form,
              "kind": "BALANCE_SHEET" if stage == "supplement" else "DEBT_NOTE_OR_NARRATIVE",
              "short_name": short_name, "purpose": reason})
    _write_manifest(stage, started, root, entries)


def concepts() -> None:
    sys.path.insert(0, str(HERE))
    from evidence import parse_statement  # noqa: E402  (the committed R-page parser)
    manifest = json.loads(MANIFEST.read_text())
    wanted: dict[str, set[str]] = {}
    for e in [*manifest["stages"]["filings"]["entries"], *manifest["stages"].get("supplement", {}).get("entries", [])]:
        if e["kind"] == "BALANCE_SHEET" and e["local_path"]:
            if hashlib.sha256((REPO / e["local_path"]).read_bytes()).hexdigest() != e["sha256"]:
                raise SystemExit(f"raw file does not match manifest: {e['local_path']}")
            for row in parse_statement((REPO / e["local_path"]).read_bytes())["rows"]:
                prefix, _, name = (row["element"] or "").partition("_")
                if prefix == "us-gaap" and CONCEPT_PATTERN.search(name) and name not in CAPTURED:
                    wanted.setdefault(e["ticker"], set()).add(name)
    started = dt.datetime.now(dt.timezone.utc)
    root = RAW_ROOT / started.strftime("%Y%m%dT%H%M%SZ")
    entries: list = []
    for ticker in sorted(wanted):
        for name in sorted(wanted[ticker]):
            url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{CIK[ticker]:010d}/us-gaap/{name}.json"
            _get(url, root / "companyconcept" / f"CIK{CIK[ticker]:010d}_us-gaap_{name}.json", entries,
                 {"stage": "concepts", "ticker": ticker, "kind": "companyconcept", "concept": f"us-gaap:{name}"})
    _write_manifest("concepts", started, root, entries)


def _write_manifest(stage: str, started: dt.datetime, root: Path, entries: list) -> None:
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {"stages": {}}
    if stage in manifest["stages"]:
        raise SystemExit(f"stage {stage!r} already recorded; a retrieval is never overwritten")
    manifest["stages"][stage] = {
        "retrieval_started_at": started.isoformat(timespec="seconds"),
        "retrieval_finished_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "raw_directory": str(root.relative_to(REPO)), "user_agent": _user_agent(),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "entries": entries,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(stage, len(entries), "requests;", sum(e["http_status"] == 200 for e in entries), "HTTP 200")


if __name__ == "__main__":
    {"filings": filings, "supplement": supplement, "concepts": concepts,
     "supplement_2": lambda: supplement("supplement_2", SUPPLEMENT_2),
     "supplement_3": lambda: filings("supplement_3", TARGETS_3)}[sys.argv[1]]()
