"""Q2 share-count evidence study, Stage 0 and Stage 1 only -- a read-only diagnostic.

Implements docs/Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md §9 (design Revision 4, commit
206bbf06279240121180779754749a9b7da75dc4), as authorized in §10 of that brief and frozen in
diagnostics/q2_share_count_study/preregistration.json.

This is NOT production code. It uses the Python standard library only, imports nothing from
src/, creates no production observation, claim, evaluation or canonical record, and never
simulates production's input resolution (V3 is "not computed"). It performs no semantic
interpretation of filing text.

Usage (from the repository root):
    .venv/bin/python diagnostics/q2_share_count_study/study.py freeze     # Stage 0, no network
    .venv/bin/python -m unittest diagnostics/q2_share_count_study/test_study.py
    .venv/bin/python diagnostics/q2_share_count_study/study.py fetch      # Stage 1 collection
    .venv/bin/python diagnostics/q2_share_count_study/study.py analyze    # Stage 1 extraction + measurements

Raw SEC responses are written under the git-ignored data/q2_share_count_study/raw/ directory.
Every raw file's SHA-256 is recorded in retrieval_manifest.json and re-verified before use.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import math
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RAW_DIR = REPO / "data" / "q2_share_count_study" / "raw"
PREREG_PATH = HERE / "preregistration.json"
EXTRACT_PATH = REPO / "diagnostics" / "s0b3_restatement_incidence" / "in_scope_facts.csv"

DESIGN_COMMIT = "206bbf06279240121180779754749a9b7da75dc4"
EXTRACT_SHA256 = "394678c567626c86340c2b3dac93dd5de732dd965f131e5481a49b08af28b322"

# --- Frozen parameters (asserted equal to preregistration.json before Stage 1 runs) ---------------
USER_AGENT = "investment-engine-research contact@example.com"   # production's SEC_USER_AGENT
UTC_MINUS_5 = dt.timezone(dt.timedelta(hours=-5))
T0 = dt.datetime(2026, 10, 1, 0, 0, 0, tzinfo=dt.timezone.utc)   # Arm A selection cutoff
T_B = dt.datetime(2026, 10, 1, 0, 0, 0, tzinfo=dt.timezone.utc)  # Arm B cutoff
ANNUAL_ELAPSED_DAYS = (363, 364, 365, 366, 370)
D2_OFFSET_DAYS = 180

MAX_REQUESTS = 600                 # every HTTP attempt, including retries and metadata requests
MAX_BYTES = 2_000_000_000          # downloaded body bytes, counted while streaming
MAX_ELAPSED_SECONDS = 4 * 3600     # from the start of Stage 1
MIN_REQUEST_INTERVAL = 0.25        # seconds between request starts (<= 4 per second)
TIMEOUT_SECONDS = 30
RETRY_STATUSES = (429, 500, 502, 503, 504)
MAX_ATTEMPTS = 3
BACKOFF_SECONDS = (2, 4)
CHUNK = 65536

ISSUERS = {  # frozen DEVELOPMENT set (S0B3 §1)
    "AAPL": 320193, "AMGN": 318154, "DOW": 1751788, "HD": 354950, "HON": 773840, "JNJ": 200406,
    "JPM": 19617, "MCD": 63908, "MRK": 310158, "SMG": 825542, "TRV": 86312, "UNH": 731766, "WMT": 104169,
}

ARM_B_GROUPS = {
    "WMT-FY2022-DILUTED": {
        "ticker": "WMT", "cik": 104169, "element": "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",
        "start": "2021-02-01", "end": "2022-01-31",
        "accessions": ["0000104169-22-000012", "0000104169-23-000020", "0000104169-24-000056"],
        "eight_k_window": ("2022-03-18", "2024-03-15"),
    },
    "MCD-FY2021-DILUTED": {
        "ticker": "MCD", "cik": 63908, "element": "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",
        "start": "2021-01-01", "end": "2021-12-31",
        "accessions": ["0000063908-22-000011", "0000063908-23-000012", "0000063908-24-000072"],
        "eight_k_window": None,
    },
}

ELEMENTS = {
    "Q-1": ["us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding"],
    "Q-2": ["us-gaap:WeightedAverageNumberOfSharesOutstandingBasic"],
    "Q-3": [
        "us-gaap:IncrementalCommonSharesAttributableToShareBasedPaymentArrangements",
        "us-gaap:WeightedAverageNumberDilutedSharesOutstandingAdjustment",
        "us-gaap:IncrementalCommonSharesAttributableToCallOptionsAndWarrants",
        "us-gaap:IncrementalCommonSharesAttributableToConversionOfDebtSecurities",
        "us-gaap:IncrementalCommonSharesAttributableToConversionOfPreferredStock",
    ],
    "Q-4": [
        "us-gaap:CommonStockSharesOutstanding", "us-gaap:CommonStockSharesIssued",
        "us-gaap:TreasuryStockShares", "us-gaap:TreasuryStockCommonShares",
    ],
    "Q-5": ["dei:EntityCommonStockSharesOutstanding"],
    "Q-6": ["us-gaap:NetIncomeLossAvailableToCommonStockholdersDiluted", "us-gaap:EarningsPerShareDiluted"],
    "Q-7": ["us-gaap:AntidilutiveSecuritiesExcludedFromComputationOfEarningsPerShareAmount"],
    "Q-8": ["us-gaap:StockholdersEquityNoteStockSplitConversionRatio1"],
    "Q-9": [
        "us-gaap:StockRepurchasedDuringPeriodShares", "us-gaap:StockRepurchasedAndRetiredDuringPeriodShares",
        "us-gaap:TreasuryStockSharesAcquired", "us-gaap:StockIssuedDuringPeriodSharesNewIssues",
        "us-gaap:StockIssuedDuringPeriodSharesShareBasedCompensation",
        "us-gaap:StockIssuedDuringPeriodSharesStockOptionsExercised",
        "us-gaap:StockIssuedDuringPeriodSharesRestrictedStockAwardNetOfForfeitures",
        "us-gaap:StockIssuedDuringPeriodSharesEmployeeStockPurchasePlans",
        "us-gaap:StockIssuedDuringPeriodSharesStockSplits",
        "us-gaap:StockIssuedDuringPeriodSharesConversionOfConvertibleSecurities",
    ],
}
ELEMENT_ROLE = {e: q for q, es in ELEMENTS.items() for e in es}

W_GRID = ("0.25", "0.50", "0.75", "1.00", "1.25", "2.00")

LIMITATIONS = (
    "ACCESS_DENIED", "BUDGET_STOP", "FETCH_FAILED", "NOT_FOUND", "INSTANCE_NOT_IDENTIFIED",
    "INSTANCE_PARSE_ERROR", "MISSING_DECIMALS", "AMBIGUOUS_CONTEXT", "DIMENSIONAL_ONLY", "ELEMENT_ABSENT",
    "ENTITY_MISMATCH", "NON_NUMERIC_VALUE", "NIL_VALUE", "ORIGINAL_NOT_VISIBLE_AT_CUTOFF",
    "AMBIGUOUS_ORIGINAL", "NO_ORIGINAL_10K", "SUBMISSIONS_INCOMPLETE",
)


def frozen_parameters() -> dict:
    """Everything the preregistration freezes, derived from the constants above."""
    return {
        "design_commit": DESIGN_COMMIT,
        "design_document": "docs/Q2_SHARE_COUNT_SUITABILITY_DECISION_BRIEF.md (§9, §10)",
        "source_extract": {"path": str(EXTRACT_PATH.relative_to(REPO)), "sha256": EXTRACT_SHA256},
        "user_agent": USER_AGENT,
        "issuers": ISSUERS,
        "arm_a": {
            "selection_rule": (
                "One case per issuer: among the issuer's EDGAR submissions with form exactly '10-K', the filing "
                "with the latest reportDate whose availability bound B is at or before T0. E = that reportDate. "
                "No case is added, dropped or replaced; provisional accessions frozen from the S0B3 extract are "
                "confirmed or superseded by this rule, and any difference is logged."),
            "T0": T0.isoformat(),
            "d1": "B(original 10-K)",
            "d2": f"23:59:59-05:00 on the calendar date E + {D2_OFFSET_DAYS} days",
            "in_scope_filings": (
                "The original 10-K; any 10-K/A with reportDate E and B <= d2; any 10-Q or 10-Q/A with reportDate "
                "after E and B <= d2. 8-K and 8-K/A filings with B in (E, d2] are listed as metadata for semantic "
                "review and not fetched."),
        },
        "arm_b": {"T_B": T_B.isoformat(), "groups": ARM_B_GROUPS,
                  "views": "one per listed accession; view k holds claims with B <= B(accession k)",
                  "eight_k": "WMT 8-K/8-K/A metadata in the stated window listed for semantic review; not fetched"},
        "availability_bound": (
            "B = 23:59:59 at UTC-05:00 on the EDGAR filingDate (instance-document facts carry no separate "
            "'filed' field). acceptanceDateTime is recorded beside B."),
        "annual_elapsed_days": list(ANNUAL_ELAPSED_DAYS),
        "elements": ELEMENTS,
        "extraction_rules": [
            "Instance file: exactly one index.json item ending '_htm.xml'; otherwise exactly one '.xml' item that is "
            "not FilingSummary.xml and does not end in _cal.xml, _def.xml, _lab.xml or _pre.xml; otherwise "
            "INSTANCE_NOT_IDENTIFIED (no guess, and no inline-XBRL transformation is attempted).",
            "Only listed elements are extracted; values are kept as exact decimal strings with context id, entity, "
            "period, dimensions, unit measures, decimals and precision.",
            "Entity-level facts: no segment or scenario members and entity identifier equal to the case CIK.",
            "Measurements use entity-level facts with compatible units only (shares; USD; USD per share). "
            "Dimensional facts are recorded, never summed or substituted.",
            "Within one filing, differing values for the same element, period, dimensions and unit are "
            "AMBIGUOUS_CONTEXT; across filings they are competing claims (V2); no claim is ever chosen.",
            "V3 (production resolution) is not computed.",
        ],
        "measurements": ["M-1", "M-2", "M-3", "M-4", "M-5", "M-6 (tagged facts only)", "M-7 (tagged facts only)",
                         "M-8 (denominator-only grid)", "M-9"],
        "w_grid": list(W_GRID),
        "limits": {"max_requests": MAX_REQUESTS, "max_bytes": MAX_BYTES, "max_elapsed_seconds": MAX_ELAPSED_SECONDS,
                   "min_request_interval_seconds": MIN_REQUEST_INTERVAL, "timeout_seconds": TIMEOUT_SECONDS,
                   "retry_statuses": list(RETRY_STATUSES), "max_attempts": MAX_ATTEMPTS,
                   "backoff_seconds": list(BACKOFF_SECONDS),
                   "stop_rule": "stop at the first limit or any HTTP 403; keep completed results; never extend"},
        "limitation_taxonomy": list(LIMITATIONS),
        "outputs": ["retrieval_manifest.json", "discovery_log.jsonl", "limitation_log.csv", "resource_usage.json",
                    "facts.csv", "arm_a_cases.csv", "arm_a_measurements.json", "arm_b_measurements.json",
                    "availability.csv", "semantic_review_items.csv", "STAGE1_REPORT.md"],
    }


# --- Time ----------------------------------------------------------------------------------------
def bound_for(filing_date: str) -> dt.datetime:
    d = dt.date.fromisoformat(filing_date)
    return dt.datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=UTC_MINUS_5)


def d2_for(e: str) -> dt.datetime:
    d = dt.date.fromisoformat(e) + dt.timedelta(days=D2_OFFSET_DAYS)
    return dt.datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=UTC_MINUS_5)


def elapsed_days(start: str, end: str) -> int:
    return (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days


def is_annual(start: Optional[str], end: Optional[str]) -> bool:
    return bool(start and end) and elapsed_days(start, end) in ANNUAL_ELAPSED_DAYS


# --- Stage 0: freeze -------------------------------------------------------------------------------
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def provisional_census(rows: Iterable[dict]) -> dict:
    """Latest annual diluted-share period per issuer whose own 10-K is in the extract and visible by T0."""
    best: dict[str, dict] = {}
    for r in rows:
        if r["concept"] != "WeightedAverageNumberOfDilutedSharesOutstanding" or r["form"] != "10-K":
            continue
        if not is_annual(r["start"], r["end"]) or r["end"] != r["report_date"]:
            continue
        if dt.datetime.fromisoformat(r["bound"]) > T0:
            continue
        cur = best.get(r["ticker"])
        if cur is None or r["end"] > cur["E"]:
            best[r["ticker"]] = {"E": r["end"], "accession": r["accn"], "filed": r["filed"], "bound": r["bound"]}
    return {t: best.get(t) for t in ISSUERS}


def freeze() -> None:
    if PREREG_PATH.exists():
        sys.exit("preregistration.json already exists; Stage 0 is frozen and is never regenerated")
    actual = sha256_file(EXTRACT_PATH)
    if actual != EXTRACT_SHA256:
        sys.exit(f"S0B3 extract hash mismatch: {actual}")
    with open(EXTRACT_PATH, newline="") as f:
        rows = list(csv.DictReader(f))
    arm_b_rows = {}
    for gid, g in ARM_B_GROUPS.items():
        found = []
        for accn in g["accessions"]:
            match = [r for r in rows if r["accn"] == accn and r["concept"] == g["element"].split(":")[1]
                     and r["start"] == g["start"] and r["end"] == g["end"]]
            if len(match) != 1:
                sys.exit(f"{gid}: expected one extract row for {accn}, found {len(match)}")
            m = match[0]
            found.append({"accession": accn, "form": m["form"], "filed": m["filed"], "bound": m["bound"],
                          "value": m["value"]})
        arm_b_rows[gid] = found
    params = frozen_parameters()
    params["frozen_at"] = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    params["arm_b"]["frozen_accessions"] = arm_b_rows
    params["arm_a"]["provisional_from_extract"] = provisional_census(rows)
    PREREG_PATH.write_text(json.dumps(params, indent=2, sort_keys=True) + "\n")
    print(f"wrote {PREREG_PATH.relative_to(REPO)} sha256={sha256_file(PREREG_PATH)}")


def load_frozen() -> dict:
    prereg = json.loads(PREREG_PATH.read_text())
    current = frozen_parameters()
    for key, value in current.items():
        cur, frozen = json.loads(json.dumps(value)), prereg.get(key)
        # Dicts may carry additional frozen sub-keys written at freeze time (the provisional and frozen
        # accessions); every sub-key derived from the source constants must still match exactly.
        if isinstance(cur, dict) and isinstance(frozen, dict):
            mismatch = [k for k, v in cur.items() if frozen.get(k) != v]
        else:
            mismatch = [] if cur == frozen else [key]
        if mismatch:
            sys.exit(f"frozen parameter '{key}' differs from preregistration.json ({mismatch}); refusing to run")
    return prereg


# --- Stage 1: bounded collection ------------------------------------------------------------------
class StopCollection(Exception):
    def __init__(self, reason: str, detail: str):
        super().__init__(f"{reason}: {detail}")
        self.reason, self.detail = reason, detail


class Budget:
    def __init__(self, max_requests: int, max_bytes: int, max_elapsed: float, clock: Callable[[], float] = time.monotonic):
        self.max_requests, self.max_bytes, self.max_elapsed = max_requests, max_bytes, max_elapsed
        self.clock = clock
        self.start = clock()
        self.requests = 0
        self.bytes = 0

    def before_request(self) -> None:
        if self.clock() - self.start >= self.max_elapsed:
            raise StopCollection("BUDGET_STOP", "elapsed-time limit reached")
        if self.requests >= self.max_requests:
            raise StopCollection("BUDGET_STOP", "request limit reached")
        self.requests += 1

    def add_bytes(self, n: int) -> None:
        if self.bytes + n > self.max_bytes:
            raise StopCollection("BUDGET_STOP", "byte limit reached")
        if self.clock() - self.start >= self.max_elapsed:
            raise StopCollection("BUDGET_STOP", "elapsed-time limit reached during a download")
        self.bytes += n


def read_streaming(response: Any, budget: Budget) -> bytes:
    parts = []
    while True:
        chunk = response.read(CHUNK)
        if not chunk:
            break
        budget.add_bytes(len(chunk))
        parts.append(chunk)
    return b"".join(parts)


class Collector:
    def __init__(self, budget: Budget, opener: Callable[..., Any] = urllib.request.urlopen,
                 sleep: Callable[[float], None] = time.sleep):
        self.budget, self.opener, self.sleep = budget, opener, sleep
        self.last_start = 0.0
        self.manifest: list[dict] = []

    def _pace(self) -> None:
        wait = MIN_REQUEST_INTERVAL - (time.monotonic() - self.last_start)
        if wait > 0:
            self.sleep(wait)
        self.last_start = time.monotonic()

    def get(self, url: str, purpose: str, **meta: Any) -> Optional[bytes]:
        entry = {"url": url, "purpose": purpose, **meta, "attempts": 0, "status": None, "bytes": 0,
                 "sha256": None, "raw_path": None,
                 "started_at": dt.datetime.now(dt.timezone.utc).isoformat()}
        self.manifest.append(entry)
        for attempt in range(MAX_ATTEMPTS):
            self.budget.before_request()
            self._pace()
            entry["attempts"] += 1
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"})
            try:
                with self.opener(req, timeout=TIMEOUT_SECONDS) as resp:
                    body = read_streaming(resp, self.budget)
                    entry["status"] = getattr(resp, "status", 200)
            except urllib.error.HTTPError as e:
                entry["status"] = e.code
                e.close()
                if e.code == 403:
                    entry["finished_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
                    raise StopCollection("ACCESS_DENIED", url)
                if e.code == 404:
                    entry["finished_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
                    return None
                if e.code in RETRY_STATUSES and attempt + 1 < MAX_ATTEMPTS:
                    self.sleep(BACKOFF_SECONDS[attempt])
                    continue
                entry["finished_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
                return None
            except StopCollection:
                entry["status"] = "STOPPED_DURING_DOWNLOAD"
                entry["finished_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
                raise
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                entry["status"] = f"NETWORK_ERROR:{type(e).__name__}"
                if attempt + 1 < MAX_ATTEMPTS:
                    self.sleep(BACKOFF_SECONDS[attempt])
                    continue
                entry["finished_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
                return None
            digest = hashlib.sha256(body).hexdigest()
            name = url.rstrip("/").split("/")[-1]
            raw_path = RAW_DIR / f"{digest[:16]}_{name}"
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            raw_path.write_bytes(body)
            entry.update({"bytes": len(body), "sha256": digest, "raw_path": str(raw_path.relative_to(REPO)),
                          "finished_at": dt.datetime.now(dt.timezone.utc).isoformat()})
            return body
        return None


def submissions_url(cik: int) -> str:
    return f"https://data.sec.gov/submissions/CIK{cik:010d}.json"


def index_url(cik: int, accession: str) -> str:
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/index.json"


def file_url(cik: int, accession: str, name: str) -> str:
    return f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/{name}"


def recent_rows(sub: dict) -> list[dict]:
    rec = sub.get("filings", {}).get("recent", {})
    keys = list(rec.keys())
    n = len(rec.get("accessionNumber", []))
    return [{k: rec[k][i] for k in keys} for i in range(n)]


def page_rows(page: dict) -> list[dict]:
    keys = list(page.keys())
    n = len(page.get("accessionNumber", []))
    return [{k: page[k][i] for k in keys} for i in range(n)]


def select_original(rows: list[dict]) -> tuple[Optional[dict], Optional[str]]:
    cands = [r for r in rows if r.get("form") == "10-K" and r.get("reportDate")
             and bound_for(r["filingDate"]) <= T0]
    if not cands:
        return None, "NO_ORIGINAL_10K"
    latest = max(r["reportDate"] for r in cands)
    top = [r for r in cands if r["reportDate"] == latest]
    if len(top) != 1:
        return None, "AMBIGUOUS_ORIGINAL"
    return top[0], None


def in_scope_census_filings(rows: list[dict], e: str, d2: dt.datetime) -> tuple[list[dict], list[dict]]:
    fetch, listed = [], []
    for r in rows:
        b = bound_for(r["filingDate"])
        form, rd = r.get("form"), r.get("reportDate") or ""
        if form == "10-K/A" and rd == e and b <= d2:
            fetch.append(r)
        elif form in ("10-Q", "10-Q/A") and rd > e and b <= d2:
            fetch.append(r)
        elif form in ("8-K", "8-K/A") and dt.date.fromisoformat(r["filingDate"]) > dt.date.fromisoformat(e) and b <= d2:
            listed.append(r)
    return fetch, listed


def identify_instance(index: dict) -> tuple[Optional[str], Optional[str]]:
    items = [i.get("name", "") for i in index.get("directory", {}).get("item", [])]
    htm_xml = [n for n in items if n.endswith("_htm.xml")]
    if len(htm_xml) == 1:
        return htm_xml[0], None
    if len(htm_xml) > 1:
        return None, f"multiple _htm.xml items: {htm_xml}"
    skip = ("_cal.xml", "_def.xml", "_lab.xml", "_pre.xml")
    xmls = [n for n in items if n.endswith(".xml") and n != "FilingSummary.xml" and not n.endswith(skip)]
    if len(xmls) == 1:
        return xmls[0], None
    return None, f"no unique instance candidate among {items}"


def fetch() -> None:
    prereg = load_frozen()
    stage1_start = dt.datetime.now(dt.timezone.utc)
    budget = Budget(MAX_REQUESTS, MAX_BYTES, MAX_ELAPSED_SECONDS)
    col = Collector(budget)
    discovery: list[dict] = []
    limitations: list[dict] = []
    plan: dict[str, Any] = {"arm_a": {}, "arm_b": {}}
    stop: Optional[StopCollection] = None

    def log_discovery(**kw: Any) -> None:
        kw["logged_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
        discovery.append(kw)

    def fetch_filing(case: str, cik: int, accession: str, form: str, filing_date: str, acceptance: Optional[str]) -> dict:
        rec = {"case": case, "cik": cik, "accession": accession, "form": form, "filingDate": filing_date,
               "acceptanceDateTime": acceptance, "bound": bound_for(filing_date).isoformat(),
               "index_sha256": None, "instance_name": None, "instance_sha256": None}
        idx_body = col.get(index_url(cik, accession), "filing_index", case=case, accession=accession)
        if idx_body is None:
            limitations.append({"case": case, "accession": accession, "limitation": "FETCH_FAILED",
                                "detail": "filing index unavailable"})
            return rec
        rec["index_sha256"] = hashlib.sha256(idx_body).hexdigest()
        name, problem = identify_instance(json.loads(idx_body))
        if name is None:
            limitations.append({"case": case, "accession": accession, "limitation": "INSTANCE_NOT_IDENTIFIED",
                                "detail": problem})
            return rec
        rec["instance_name"] = name
        inst = col.get(file_url(cik, accession, name), "xbrl_instance", case=case, accession=accession)
        if inst is None:
            limitations.append({"case": case, "accession": accession, "limitation": "FETCH_FAILED",
                                "detail": f"instance {name} unavailable"})
            return rec
        rec["instance_sha256"] = hashlib.sha256(inst).hexdigest()
        return rec

    submissions: dict[str, list[dict]] = {}
    try:
        for ticker, cik in ISSUERS.items():
            body = col.get(submissions_url(cik), "submissions", case=ticker)
            if body is None:
                limitations.append({"case": ticker, "accession": "", "limitation": "FETCH_FAILED",
                                    "detail": "submissions metadata unavailable"})
                continue
            sub = json.loads(body)
            rows = recent_rows(sub)
            submissions[ticker] = rows
            original, problem = select_original(rows)
            if original is None:
                limitations.append({"case": ticker, "accession": "", "limitation": problem,
                                    "detail": "no case resolvable from submissions metadata"})
                plan["arm_a"][ticker] = {"status": problem}
                continue
            e = original["reportDate"]
            prov = prereg["arm_a"]["provisional_from_extract"].get(ticker)
            log_discovery(arm="A", case=ticker, kind="original_selected", accession=original["accessionNumber"],
                          form=original["form"], filingDate=original["filingDate"],
                          acceptanceDateTime=original.get("acceptanceDateTime"), reportDate=e,
                          bound=bound_for(original["filingDate"]).isoformat(),
                          provisional=prov,
                          matches_provisional=(prov is not None and prov["accession"] == original["accessionNumber"]))
            d1 = bound_for(original["filingDate"])
            d2 = d2_for(e)
            extra, listed = in_scope_census_filings(rows, e, d2)
            case = {"E": e, "d1": d1.isoformat(), "d2": d2.isoformat(), "original": original["accessionNumber"],
                    "original_visible_at_d2": d1 <= d2, "filings": [], "listed_8k": []}
            if d1 > d2:
                limitations.append({"case": ticker, "accession": original["accessionNumber"],
                                    "limitation": "ORIGINAL_NOT_VISIBLE_AT_CUTOFF", "detail": "B(original) > d2"})
            for r in listed:
                case["listed_8k"].append({k: r.get(k) for k in ("accessionNumber", "form", "filingDate",
                                                                 "acceptanceDateTime", "items")})
                log_discovery(arm="A", case=ticker, kind="8k_listed_not_fetched", accession=r["accessionNumber"],
                              form=r["form"], filingDate=r["filingDate"], items=r.get("items"))
            plan["arm_a"][ticker] = case
            for r in [original] + extra:
                if r is not original:
                    log_discovery(arm="A", case=ticker, kind="in_scope_filing", accession=r["accessionNumber"],
                                  form=r["form"], filingDate=r["filingDate"], reportDate=r.get("reportDate"),
                                  bound=bound_for(r["filingDate"]).isoformat())
                case["filings"].append(fetch_filing(ticker, cik, r["accessionNumber"], r["form"], r["filingDate"],
                                                    r.get("acceptanceDateTime")))

        for gid, g in ARM_B_GROUPS.items():
            frozen = prereg["arm_b"]["frozen_accessions"][gid]
            meta = {r["accessionNumber"]: r for r in submissions.get(g["ticker"], [])}
            grp = {"filings": [], "listed_8k": []}
            for fz in frozen:
                m = meta.get(fz["accession"])
                acceptance = m.get("acceptanceDateTime") if m else None
                grp["filings"].append(fetch_filing(gid, g["cik"], fz["accession"], fz["form"], fz["filed"], acceptance))
            if g["eight_k_window"]:
                lo, hi = g["eight_k_window"]
                rows = list(submissions.get(g["ticker"], []))
                earliest = min((r["filingDate"] for r in rows), default="9999-12-31")
                if earliest > lo:
                    # The recent list does not reach the window start: read the stored submissions response's
                    # older-page list and fetch only pages overlapping the window.
                    pages = []
                    stored = next((m for m in col.manifest if m["purpose"] == "submissions"
                                   and m.get("case") == g["ticker"] and m.get("sha256")), None)
                    full = json.loads((REPO / stored["raw_path"]).read_bytes()) if stored else {}
                    for f in full.get("filings", {}).get("files", []):
                        if f.get("filingTo", "0000") >= lo and f.get("filingFrom", "9999") <= hi:
                            pb = col.get(f"https://data.sec.gov/submissions/{f['name']}", "submissions_page", case=gid)
                            if pb is None:
                                limitations.append({"case": gid, "accession": "", "limitation": "SUBMISSIONS_INCOMPLETE",
                                                    "detail": f"older page {f['name']} unavailable"})
                                continue
                            pages.extend(page_rows(json.loads(pb)))
                    rows = rows + pages
                seen = set()
                for r in rows:
                    if r.get("form") in ("8-K", "8-K/A") and lo <= r["filingDate"] <= hi and r["accessionNumber"] not in seen:
                        seen.add(r["accessionNumber"])
                        grp["listed_8k"].append({k: r.get(k) for k in ("accessionNumber", "form", "filingDate",
                                                                         "acceptanceDateTime", "items")})
                        log_discovery(arm="B", case=gid, kind="8k_listed_not_fetched",
                                      accession=r["accessionNumber"], form=r["form"], filingDate=r["filingDate"],
                                      items=r.get("items"))
            plan["arm_b"][gid] = grp
    except StopCollection as s:
        stop = s
        limitations.append({"case": "", "accession": "", "limitation": s.reason, "detail": s.detail})

    stage1_end = dt.datetime.now(dt.timezone.utc)
    (HERE / "retrieval_manifest.json").write_text(json.dumps(col.manifest, indent=2) + "\n")
    (HERE / "collection_plan.json").write_text(json.dumps(plan, indent=2, sort_keys=True) + "\n")
    with open(HERE / "discovery_log.jsonl", "w") as f:
        for d in discovery:
            f.write(json.dumps(d, sort_keys=True) + "\n")
    with open(HERE / "limitation_log.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["stage", "case", "accession", "limitation", "detail"], lineterminator="\n")
        w.writeheader()
        for lim in limitations:
            w.writerow({"stage": "collection", **lim})
    usage = {"stage1_started_at": stage1_start.isoformat(), "collection_finished_at": stage1_end.isoformat(),
             "elapsed_seconds": round((stage1_end - stage1_start).total_seconds(), 1),
             "requests": budget.requests, "bytes": budget.bytes,
             "limits": {"max_requests": MAX_REQUESTS, "max_bytes": MAX_BYTES, "max_elapsed_seconds": MAX_ELAPSED_SECONDS},
             "stopping_condition": f"{stop.reason}: {stop.detail}" if stop else "completed within limits"}
    (HERE / "resource_usage.json").write_text(json.dumps(usage, indent=2) + "\n")
    print(json.dumps(usage, indent=2))


# --- Stage 1: extraction ----------------------------------------------------------------------------
XBRLI = "http://www.xbrl.org/2003/instance"
XBRLDI = "http://xbrl.org/2006/xbrldi"
XSI_NIL = "{http://www.w3.org/2001/XMLSchema-instance}nil"


def _family(ns: str) -> Optional[str]:
    if "fasb.org/us-gaap/" in ns:
        return "us-gaap"
    if "xbrl.sec.gov/dei/" in ns:
        return "dei"
    return None


def _measure_local(text: str) -> str:
    return text.strip().split(":")[-1]


def parse_instance(data: bytes) -> tuple[dict, dict, list[dict]]:
    root = ET.fromstring(data)
    contexts: dict[str, dict] = {}
    for c in root.iter(f"{{{XBRLI}}}context"):
        ent = c.find(f"{{{XBRLI}}}entity")
        ident = ent.find(f"{{{XBRLI}}}identifier") if ent is not None else None
        dims = []
        for holder in (ent.find(f"{{{XBRLI}}}segment") if ent is not None else None, c.find(f"{{{XBRLI}}}scenario")):
            if holder is None:
                continue
            for m in holder:
                tag = m.tag.split("}")[-1]
                if tag == "explicitMember":
                    dims.append(f"{m.get('dimension')}={(m.text or '').strip()}")
                elif tag == "typedMember":
                    dims.append(f"{m.get('dimension')}~{''.join(m.itertext()).strip()}")
                else:
                    dims.append(f"other:{tag}")
        per = c.find(f"{{{XBRLI}}}period")
        start = per.findtext(f"{{{XBRLI}}}startDate") if per is not None else None
        end = per.findtext(f"{{{XBRLI}}}endDate") if per is not None else None
        instant = per.findtext(f"{{{XBRLI}}}instant") if per is not None else None
        contexts[c.get("id")] = {
            "entity": (ident.text or "").strip() if ident is not None else "",
            "start": start.strip()[:10] if start else None, "end": end.strip()[:10] if end else None,
            "instant": instant.strip()[:10] if instant else None, "dims": tuple(sorted(dims)),
        }
    units: dict[str, str] = {}
    for u in root.iter(f"{{{XBRLI}}}unit"):
        div = u.find(f"{{{XBRLI}}}divide")
        if div is not None:
            num = [_measure_local(m.text or "") for m in div.find(f"{{{XBRLI}}}unitNumerator").iter(f"{{{XBRLI}}}measure")]
            den = [_measure_local(m.text or "") for m in div.find(f"{{{XBRLI}}}unitDenominator").iter(f"{{{XBRLI}}}measure")]
            units[u.get("id")] = "*".join(num) + "/" + "*".join(den)
        else:
            units[u.get("id")] = "*".join(_measure_local(m.text or "") for m in u.iter(f"{{{XBRLI}}}measure"))
    facts = []
    for el in root:
        if not isinstance(el.tag, str) or not el.tag.startswith("{"):
            continue
        ns, local = el.tag[1:].split("}")
        fam = _family(ns)
        if fam is None:
            continue
        name = f"{fam}:{local}"
        if name not in ELEMENT_ROLE:
            continue
        ctx = contexts.get(el.get("contextRef"), {})
        facts.append({
            "element": name, "role": ELEMENT_ROLE[name], "context_id": el.get("contextRef"),
            "entity": ctx.get("entity"), "start": ctx.get("start"), "end": ctx.get("end"),
            "instant": ctx.get("instant"), "dims": "|".join(ctx.get("dims", ())),
            "unit": units.get(el.get("unitRef")) if el.get("unitRef") else None,
            "decimals": el.get("decimals"), "precision": el.get("precision"),
            "nil": el.get(XSI_NIL) == "true", "value": (el.text or "").strip(),
        })
    return contexts, units, facts


def to_decimal(text: str) -> Optional[Decimal]:
    try:
        v = Decimal(text)
    except (InvalidOperation, ValueError):
        return None
    return v if v.is_finite() else None


def half_unit(decimals: Optional[str]) -> Optional[Decimal]:
    if decimals is None:
        return None
    if decimals.strip().upper() == "INF":
        return Decimal(0)
    try:
        d = int(decimals)
    except ValueError:
        return None
    return Decimal("0.5") * (Decimal(10) ** (-d))


def entity_matches(entity: Optional[str], cik: int) -> bool:
    try:
        return int(entity or "") == cik
    except ValueError:
        return False


# --- Stage 1: measurements --------------------------------------------------------------------------
# Correction 1 (2026-10-23, offline; PREREGISTRATION.md §7, deviation 4): claim enumeration is separate from
# measurement eligibility; disagreement is judged on exact numeric values while every original token and
# record is kept; differing precision declarations are reported and never resolved; tagged dilutive-increment
# concepts are compared one by one and never summed.

def numeric_key(v: Decimal) -> str:
    """Canonical text of an exact number. Used only to compare values, never to replace a reported token."""
    s = format(v.normalize(), "f")
    return "0" if s in ("0", "-0") else s


def provenance(r: dict) -> dict:
    return {"accession": r.get("accession"), "form": r.get("form"), "context_id": r.get("context_id"),
            "value_token": r.get("value"), "decimals": r.get("decimals")}


def _sorted_records(rows: Iterable[dict]) -> list[dict]:
    return sorted((provenance(r) for r in rows),
                  key=lambda p: (p["accession"] or "", p["context_id"] or "", p["value_token"] or "", str(p["decimals"])))


def enumerate_claims(rows: list[dict], element: str, *, start=None, end=None, instant=None, unit=None) -> list[dict]:
    """Every entity-level, non-nil fact in ONE filing for a fully specified key. Evidence enumeration only."""
    return [r for r in rows if r["element"] == element and r["start"] == start and r["end"] == end
            and r["instant"] == instant and (unit is None or r["unit"] == unit) and not r["nil"]
            and r["entity_level"]]


def measure(rows: list[dict], element: str, *, start=None, end=None, instant=None, unit=None) -> tuple[Optional[dict], str]:
    """The measurement ONE filing can supply for a fully specified key, or why it cannot.

    A value is supplied only when every enumerated claim has the same exact numeric value. Differing precision
    declarations are kept (decimals_declared) and the measurement's own precision is left unavailable."""
    cands = enumerate_claims(rows, element, start=start, end=end, instant=instant, unit=unit)
    if not cands:
        dim = [r for r in rows if r["element"] == element and r["dims"] and r["start"] == start
               and r["end"] == end and r["instant"] == instant]
        return None, ("DIMENSIONAL_ONLY" if dim else "ELEMENT_ABSENT")
    nums = [to_decimal(r["value"]) for r in cands]
    if any(n is None for n in nums):
        return None, "NON_NUMERIC_VALUE"
    if len({numeric_key(n) for n in nums}) > 1:
        return None, "AMBIGUOUS_CONTEXT"
    declared = sorted({str(r["decimals"]) for r in cands})
    m: dict[str, Any] = {"value": numeric_key(nums[0]), "tokens": sorted({r["value"] for r in cands}),
                         "records": _sorted_records(cands), "unit": cands[0]["unit"], "decimals_declared": declared}
    if len(declared) == 1:
        m["decimals"] = cands[0]["decimals"]
        m["precision_status"] = "SINGLE_DECLARATION" if cands[0]["decimals"] is not None else "MISSING"
    else:
        m["decimals"] = None
        m["precision_status"] = "DIFFERING_PRECISION_DECLARATIONS"
    return m, "AVAILABLE"


def enumerate_visible(per_filing: dict, case: str, filings: list[dict], cutoff: dt.datetime, element: str,
                      **key: Any) -> dict:
    """V2: every claim visible at the cutoff, from every filing, with provenance. Never chooses a claim."""
    records: list[dict] = []
    per_filing_status: list[dict] = []
    for f in filings:
        if dt.datetime.fromisoformat(f["bound"]) > cutoff:
            continue
        rows = per_filing.get(f"{case}|{f['accession']}", [])
        cands = enumerate_claims(rows, element, **key)
        _m, status = measure(rows, element, **key)
        recs = _sorted_records(cands)
        for p in recs:
            p["accession"], p["form"] = f["accession"], f["form"]
        records.extend(recs)
        per_filing_status.append({"accession": f["accession"], "form": f["form"], "bound": f["bound"],
                                  "measurement_status": status, "records": len(recs)})
    distinct = sorted({numeric_key(n) for n in (to_decimal(p["value_token"]) for p in records) if n is not None},
                      key=Decimal)
    return {"records": records, "filings": per_filing_status, "distinct_numeric_values": distinct,
            "conflict": len(distinct) > 1,
            "within_filing_disagreement": [x["accession"] for x in per_filing_status
                                           if x["measurement_status"] == "AMBIGUOUS_CONTEXT"],
            "range": [distinct[0], distinct[-1]] if distinct else None,
            "note": "records are kept individually; numerically equal records are not independent corroboration"}


def diff_with_precision(a: dict, b: dict) -> dict:
    va, vb = to_decimal(a["value"]), to_decimal(b["value"])
    out = {"difference": None, "half_width": None, "within_reported_precision": None, "relative_to_S_E": None,
           "precision_note": None}
    if va is None or vb is None:
        return out
    out["difference"] = str(va - vb)
    if "DIFFERING_PRECISION_DECLARATIONS" in (a.get("precision_status"), b.get("precision_status")):
        out["precision_note"] = "differing precision declarations; precision result unavailable"
        return out
    ha, hb = half_unit(a.get("decimals")), half_unit(b.get("decimals"))
    if ha is None or hb is None:
        out["precision_note"] = "precision unknown"
        return out
    out["half_width"] = str(ha + hb)
    out["within_reported_precision"] = abs(va - vb) <= ha + hb
    return out


def reconcile(q1: Optional[dict], q2: Optional[dict], s_e: Optional[dict]) -> dict:
    res = {"M-1_timing_drift": None, "M-2_historical_dilution": None, "M-3_total_proxy_error": None,
           "offsetting": None}
    if q2 is not None and s_e is not None:
        res["M-1_timing_drift"] = diff_with_precision(q2, s_e)
    if q1 is not None and q2 is not None:
        res["M-2_historical_dilution"] = diff_with_precision(q1, q2)
    if q1 is not None and s_e is not None:
        res["M-3_total_proxy_error"] = diff_with_precision(q1, s_e)
    se = to_decimal(s_e["value"]) if s_e else None
    for key in ("M-1_timing_drift", "M-2_historical_dilution", "M-3_total_proxy_error"):
        r = res[key]
        if r and r["difference"] is not None and se is not None and se > 0:
            r["relative_to_S_E"] = str(Decimal(r["difference"]) / se)
    m1, m2, m3 = (res[k]["difference"] if res[k] else None for k in
                  ("M-1_timing_drift", "M-2_historical_dilution", "M-3_total_proxy_error"))
    if None not in (m1, m2, m3):
        res["offsetting"] = abs(Decimal(m1)) + abs(Decimal(m2)) > abs(Decimal(m3))
    return res


def tagged_increment_comparison(concepts: dict[str, dict], derived: Optional[str]) -> dict:
    """Each tagged increment concept against diluted minus basic, separately. Concepts are never summed:
    no rule establishes that they are mutually exclusive and additive."""
    per = {}
    for label, fact in sorted(concepts.items()):
        per[label] = {"tagged": fact["value"], "tagged_tokens": fact.get("tokens"),
                      "derived_diluted_minus_basic": derived,
                      "derived_minus_tagged": (str(Decimal(derived) - Decimal(fact["value"])) if derived is not None else None)}
    return {"per_concept": per,
            "status": ("compared per concept" if per and derived is not None else
                       "no tagged concept" if not per else "derived unavailable"),
            "note": "concepts compared separately and never summed (no composition rule is established)"}


def eps_interval(numerator: Optional[dict], eps: Optional[dict]) -> dict:
    out = {"interval": None, "status": None}
    if numerator is None or eps is None:
        out["status"] = "inputs unavailable"
        return out
    n, e = to_decimal(numerator["value"]), to_decimal(eps["value"])
    if n is None or e is None:
        out["status"] = "non-numeric input"
        return out
    if eps.get("precision_status") == "DIFFERING_PRECISION_DECLARATIONS":
        out["status"] = "EPS precision declarations differ; unavailable"
        return out
    delta = half_unit(eps.get("decimals"))
    if delta is None:
        out["status"] = "EPS precision unknown"
        return out
    lo_e, hi_e = e - delta, e + delta
    if lo_e <= 0 <= hi_e:
        out["status"] = "EPS interval contains zero; no finite bound"
        return out
    if (n > 0) != (e > 0):
        out["status"] = "numerator and EPS differ in sign; inapplicable"
        return out
    a, b = n / hi_e, n / lo_e
    out["interval"] = [str(min(a, b)), str(max(a, b))]
    out["status"] = "computed (numerator assumed exact)"
    if numerator.get("precision_status") == "DIFFERING_PRECISION_DECLARATIONS":
        out["numerator_half_unit"] = None
        out["numerator_precision_note"] = "differing precision declarations"
    else:
        hu = half_unit(numerator.get("decimals"))
        out["numerator_half_unit"] = str(hu) if hu is not None else None
    return out


def m8_grid(rel: Optional[str], s_e: Optional[str]) -> Optional[dict]:
    if rel is None or s_e is None:
        return None
    e, s = Decimal(rel), Decimal(s_e)
    if s <= 0 or s * (1 + e) <= 0:
        return {"status": "inapplicable"}
    return {"status": "computed", "effects": {w: str(e * Decimal(w)) for w in W_GRID}}


def magnitude(v: Optional[Decimal]) -> Optional[int]:
    if v is None or v == 0:
        return None
    return int(math.floor(math.log10(abs(float(v)))))


def _output_dir(arg: str) -> Path:
    out = (HERE / arg).resolve() if not Path(arg).is_absolute() else Path(arg).resolve()
    if out == HERE:
        sys.exit("refusing to overwrite the original Stage 1 outputs; give a separate output directory")
    out.mkdir(parents=True, exist_ok=True)
    return out


def analyze(out_arg: str = "corrected") -> None:
    load_frozen()
    out = _output_dir(out_arg)
    started = dt.datetime.now(dt.timezone.utc)
    manifest = json.loads((HERE / "retrieval_manifest.json").read_text())
    plan = json.loads((HERE / "collection_plan.json").read_text())
    by_sha = {}
    for m in manifest:
        if m.get("sha256"):
            path = REPO / m["raw_path"]
            if sha256_file(path) != m["sha256"]:
                sys.exit(f"raw file hash mismatch: {path}")
            by_sha[m["sha256"]] = path
    limitations: list[dict] = []
    with open(HERE / "limitation_log.csv", newline="") as f:
        limitations.extend(r for r in csv.DictReader(f) if r.get("stage") == "collection")

    all_facts: list[dict] = []
    per_filing: dict[str, list[dict]] = {}

    def lim(case: str, accession: str, kind: str, detail: str) -> None:
        limitations.append({"stage": "extraction", "case": case, "accession": accession, "limitation": kind,
                            "detail": detail})

    def load(case: str, filing: dict, cik: int) -> None:
        key = f"{case}|{filing['accession']}"
        if not filing.get("instance_sha256"):
            per_filing[key] = []
            return
        try:
            _c, _u, facts = parse_instance(by_sha[filing["instance_sha256"]].read_bytes())
        except ET.ParseError as e:
            lim(case, filing["accession"], "INSTANCE_PARSE_ERROR", str(e))
            per_filing[key] = []
            return
        rows = []
        for fct in facts:
            row = {"case": case, "accession": filing["accession"], "form": filing["form"],
                   "filingDate": filing["filingDate"], "acceptanceDateTime": filing.get("acceptanceDateTime"),
                   "bound": filing["bound"], **fct}
            row["entity_level"] = (not fct["dims"]) and entity_matches(fct["entity"], cik)
            if fct["nil"]:
                lim(case, filing["accession"], "NIL_VALUE", f"{fct['element']} {fct['context_id']}")
            elif to_decimal(fct["value"]) is None:
                lim(case, filing["accession"], "NON_NUMERIC_VALUE", f"{fct['element']} {fct['context_id']}")
            if not fct["dims"] and not entity_matches(fct["entity"], cik):
                lim(case, filing["accession"], "ENTITY_MISMATCH", f"{fct['element']} entity {fct['entity']}")
            if fct["decimals"] is None and not fct["nil"]:
                lim(case, filing["accession"], "MISSING_DECIMALS", f"{fct['element']} {fct['context_id']}")
            rows.append(row)
        groups: dict[tuple, list[dict]] = defaultdict(list)
        for r in rows:
            if r["entity_level"] and not r["nil"]:
                groups[(r["element"], r["start"], r["end"], r["instant"], r["unit"])].append(r)
        for g in sorted(groups, key=lambda k: tuple(str(x) for x in k)):
            rs = groups[g]
            nums = {numeric_key(n) for n in (to_decimal(r["value"]) for r in rs) if n is not None}
            if len(nums) > 1:
                lim(case, filing["accession"], "AMBIGUOUS_CONTEXT",
                    f"{g[0]} {g[1:4]} values {sorted({r['value'] for r in rs})}")
            elif len({str(r["decimals"]) for r in rs}) > 1:
                lim(case, filing["accession"], "DIFFERING_PRECISION_DECLARATIONS",
                    f"{g[0]} {g[1:4]} value {sorted(nums)} decimals {sorted({str(r['decimals']) for r in rs})}")
        per_filing[key] = rows
        all_facts.extend(rows)

    for ticker, case in plan["arm_a"].items():
        if "filings" in case:
            for f in case["filings"]:
                load(ticker, f, ISSUERS[ticker])
    for gid, grp in plan["arm_b"].items():
        for f in grp["filings"]:
            load(gid, f, ARM_B_GROUPS[gid]["cik"])

    availability: list[dict] = []
    review: list[dict] = []
    arm_a_out: dict[str, Any] = {}
    case_rows: list[dict] = []

    for ticker, case in plan["arm_a"].items():
        if "filings" not in case:
            case_rows.append({"case": ticker, "status": case.get("status")})
            arm_a_out[ticker] = {"status": case.get("status")}
            continue
        e = case["E"]
        orig = next(f for f in case["filings"] if f["accession"] == case["original"])
        orows = per_filing.get(f"{ticker}|{orig['accession']}", [])
        start = None
        for el in (ELEMENTS["Q-1"][0], ELEMENTS["Q-2"][0]):
            starts = sorted({r["start"] for r in orows if r["element"] == el and r["end"] == e
                             and is_annual(r["start"], r["end"]) and r["entity_level"]})
            if len(starts) == 1:
                start = starts[0]
                break
            if len(starts) > 1:
                lim(ticker, case["original"], "AMBIGUOUS_CONTEXT", f"{el}: several annual periods end at {e}: {starts}")
                break
        keyspec = {
            "Q-1": (ELEMENTS["Q-1"][0], {"start": start, "end": e, "unit": "shares"}),
            "Q-2": (ELEMENTS["Q-2"][0], {"start": start, "end": e, "unit": "shares"}),
            "Q-4": ("us-gaap:CommonStockSharesOutstanding", {"instant": e, "unit": "shares"}),
            "Q-4 issued": ("us-gaap:CommonStockSharesIssued", {"instant": e, "unit": "shares"}),
            "Q-4 treasury": ("us-gaap:TreasuryStockShares", {"instant": e, "unit": "shares"}),
            "Q-4 treasury (common)": ("us-gaap:TreasuryStockCommonShares", {"instant": e, "unit": "shares"}),
            "Q-6 numerator": ("us-gaap:NetIncomeLossAvailableToCommonStockholdersDiluted", {"start": start, "end": e, "unit": "USD"}),
            "Q-6 EPS": ("us-gaap:EarningsPerShareDiluted", {"start": start, "end": e, "unit": "USD/shares"}),
            "Q-7": (ELEMENTS["Q-7"][0], {"start": start, "end": e, "unit": "shares"}),
        }
        for el in ELEMENTS["Q-3"]:
            keyspec[f"Q-3 {el.split(':')[1]}"] = (el, {"start": start, "end": e, "unit": "shares"})
        v1: dict[str, Any] = {}
        for label, (el, spec) in keyspec.items():
            if start is None and "start" in spec:
                v1[label] = {"status": "UNAVAILABLE_NO_ANNUAL_PERIOD", "fact": None, "records": []}
                continue
            m, why = measure(orows, el, **spec)
            v1[label] = {"status": why, "fact": m, "records": _sorted_records(enumerate_claims(orows, el, **spec))}
        cutoffs = {"d1": dt.datetime.fromisoformat(case["d1"]), "d2": dt.datetime.fromisoformat(case["d2"])}
        v2: dict[str, dict] = {}
        for cname, cut in cutoffs.items():
            v2[cname] = {}
            for label in ("Q-1", "Q-2", "Q-4"):
                el, spec = keyspec[label]
                if start is None and "start" in spec:
                    continue
                v2[cname][label] = enumerate_visible(per_filing, ticker, case["filings"], cut, el, **spec)
        f = lambda k: v1.get(k, {}).get("fact")
        rec = reconcile(f("Q-1"), f("Q-2"), f("Q-4"))
        derived = rec["M-2_historical_dilution"]["difference"] if rec["M-2_historical_dilution"] else None
        rec["M-2_tagged_concepts"] = tagged_increment_comparison(
            {k: v1[k]["fact"] for k in v1 if k.startswith("Q-3") and v1[k].get("fact")}, derived)
        mags = {k: magnitude(to_decimal(v1[k]["fact"]["value"])) for k in v1
                if (k in ("Q-1", "Q-2", "Q-4") or k.startswith("Q-3")) and v1.get(k, {}).get("fact")}
        q5 = [r for r in orows if r["element"] == "dei:EntityCommonStockSharesOutstanding"]
        for r in q5:   # deviation 2: entity-level cover-page counts join the magnitude comparison
            if r["entity_level"] and to_decimal(r["value"]) is not None:
                mags[f"Q-5 {r['instant']}"] = magnitude(to_decimal(r["value"]))
        m5 = {"magnitudes": mags,
              "Q-5_cover_page": sorted(({"instant": r["instant"], "dims": r["dims"], "value": r["value"],
                                         "decimals": r["decimals"], "context_id": r["context_id"]} for r in q5),
                                       key=lambda x: (x["instant"] or "", x["dims"], x["context_id"] or "")),
              "eps_interval": eps_interval(f("Q-6 numerator"), f("Q-6 EPS"))}
        iv = m5["eps_interval"].get("interval")
        if iv and f("Q-1"):
            q1v = Decimal(f("Q-1")["value"])
            m5["eps_interval"]["Q-1_inside_interval"] = Decimal(iv[0]) <= q1v <= Decimal(iv[1])
        m6 = sorted(({"accession": r["accession"], "context": r["context_id"], "start": r["start"], "end": r["end"],
                      "instant": r["instant"], "dims": r["dims"], "value": r["value"], "decimals": r["decimals"]}
                     for f_ in case["filings"] for r in per_filing.get(f"{ticker}|{f_['accession']}", [])
                     if r["role"] == "Q-8"), key=lambda x: (x["accession"], x["context"] or ""))
        m7: dict[str, Any] = {}
        for cname, cut in cutoffs.items():
            changes, counts = [], []
            for f_ in case["filings"]:
                if dt.datetime.fromisoformat(f_["bound"]) > cut:
                    continue
                for r in per_filing.get(f"{ticker}|{f_['accession']}", []):
                    if r["role"] == "Q-9" and r["start"] and r["start"] > e and r["end"] and r["end"] <= cut.date().isoformat():
                        changes.append({k: r[k] for k in ("accession", "element", "context_id", "start", "end", "dims", "value", "decimals")})
                    if r["element"] in ("us-gaap:CommonStockSharesOutstanding", "dei:EntityCommonStockSharesOutstanding") \
                            and r["instant"] and r["instant"] > e:
                        counts.append({k: r[k] for k in ("accession", "element", "context_id", "instant", "dims", "value", "decimals")})
            m7[cname] = {"tagged_changes": sorted(changes, key=lambda x: tuple(str(v) for v in x.values())),
                         "later_counts": sorted(counts, key=lambda x: tuple(str(v) for v in x.values())),
                         "statement": None if (changes or counts) else
                         "none found in the named sources (tagged elements in the collected filings)"}
        s_e = f("Q-4")["value"] if f("Q-4") else None
        m8 = {}
        for comp, key in (("timing_drift", "M-1_timing_drift"), ("historical_dilution", "M-2_historical_dilution"),
                          ("total", "M-3_total_proxy_error")):
            rel = rec[key]["relative_to_S_E"] if rec.get(key) else None
            m8[comp] = m8_grid(rel, s_e) if rel is not None else {"status": "not computable"}

        def v1_out(v: dict) -> dict:
            if not v.get("fact"):
                return {"status": v["status"], "records": v.get("records", [])}
            m = v["fact"]
            return {"status": v["status"], "value": m["value"], "tokens": m["tokens"], "decimals": m["decimals"],
                    "decimals_declared": m["decimals_declared"], "precision_status": m["precision_status"],
                    "unit": m["unit"], "records": m["records"]}

        arm_a_out[ticker] = {"E": e, "averaging_start": start, "d1": case["d1"], "d2": case["d2"],
                             "original": case["original"], "original_visible_at_d2": case["original_visible_at_d2"],
                             "V1": {k: v1_out(v) for k, v in v1.items()},
                             "V2": v2, "V3": "not computed",
                             "M-1..M-3": rec, "M-4": "half-unit intervals inside M-1..M-3 (half_width, precision_note)",
                             "M-5": m5, "M-6": m6, "M-7": m7, "M-8": m8}
        for label in ("Q-1", "Q-2", "Q-4", "Q-6 numerator", "Q-6 EPS", "Q-7"):
            st = v1[label]["status"]
            ps = v1[label]["fact"]["precision_status"] if v1[label].get("fact") else None
            for cname in ("d1", "d2"):
                v2l = v2.get(cname, {}).get(label) if label in ("Q-1", "Q-2", "Q-4") else None
                availability.append({"arm": "A", "case": ticker, "cutoff": cname, "quantity": label,
                                     "V1_status": st, "V1_precision_status": ps,
                                     "V2_conflict": v2l["conflict"] if v2l else None,
                                     "V2_within_filing_disagreement": bool(v2l["within_filing_disagreement"]) if v2l else None,
                                     "V2_records": len(v2l["records"]) if v2l else None})
        case_rows.append({"case": ticker, "status": "selected", "E": e, "averaging_start": start,
                          "original": case["original"], "d1": case["d1"], "d2": case["d2"],
                          "filings_in_scope": len(case["filings"]), "listed_8k": len(case["listed_8k"])})
        review.append({"arm": "A", "case": ticker, "item": "EPS and equity notes of the original 10-K",
                       "purpose": "explain M-1/M-2 components (Stage 2; not classified)", "origin": "preregistered"})
        review.append({"arm": "A", "case": ticker, "item": "untagged repurchase/issuance disclosures in (E, d2]",
                       "purpose": "M-7 text findings (Stage 2; not classified)", "origin": "preregistered"})
        for k8 in case["listed_8k"]:
            review.append({"arm": "A", "case": ticker, "item": f"8-K {k8['accessionNumber']} ({k8['filingDate']}, items {k8.get('items')})",
                           "purpose": "possible share or financing event in (E, d2] (Stage 2; not classified)",
                           "origin": "preregistered"})
        if m6:
            review.append({"arm": "A", "case": ticker, "item": "tagged split-ratio facts", "purpose": "M-6 basis (Stage 2)",
                           "origin": "preregistered"})
        # Post-result triggers (deviation 2, revised by deviation 4): listing only, never classification.
        totals = {k: m for k, m in mags.items() if not k.startswith("Q-3")}
        if len({m for m in totals.values() if m is not None}) > 1:
            review.append({"arm": "A", "case": ticker, "item": f"share totals differ in order of magnitude: {totals}",
                           "purpose": "scale or tagging interpretation (Stage 2; not classified)",
                           "origin": "post-result trigger (deviation 2)"})
        for label, cmp_ in rec["M-2_tagged_concepts"]["per_concept"].items():
            d = cmp_["derived_minus_tagged"]
            if d is not None and Decimal(d) != 0:
                review.append({"arm": "A", "case": ticker,
                               "item": f"{label} differs from diluted minus basic by {d}",
                               "purpose": "tagging or definition interpretation (Stage 2; not classified)",
                               "origin": "post-result trigger (deviation 2, per concept under deviation 4)"})
        for label, v in v1.items():
            if v.get("status") == "DIMENSIONAL_ONLY":
                review.append({"arm": "A", "case": ticker, "item": f"{label} available only as dimensional facts",
                               "purpose": "dimension meaning (class or equity component) (Stage 2; not classified)",
                               "origin": "post-result trigger (deviation 2)"})

    arm_b_out: dict[str, Any] = {}
    for gid, grp in plan["arm_b"].items():
        g = ARM_B_GROUPS[gid]
        views = []
        orig_val = None
        for k, f_ in enumerate(grp["filings"]):
            cut = dt.datetime.fromisoformat(f_["bound"])
            vis = enumerate_visible(per_filing, gid, grp["filings"], cut, g["element"], start=g["start"], end=g["end"],
                                    unit="shares")
            rows = per_filing.get(f"{gid}|{f_['accession']}", [])
            own, why = measure(rows, g["element"], start=g["start"], end=g["end"], unit="shares")
            if k == 0 and own is not None:
                orig_val = to_decimal(own["value"])
            q2, _ = measure(rows, ELEMENTS["Q-2"][0], start=g["start"], end=g["end"], unit="shares")
            q4, _ = measure(rows, "us-gaap:CommonStockSharesOutstanding", instant=g["end"], unit="shares")
            num, _ = measure(rows, "us-gaap:NetIncomeLossAvailableToCommonStockholdersDiluted", start=g["start"], end=g["end"], unit="USD")
            eps, _ = measure(rows, "us-gaap:EarningsPerShareDiluted", start=g["start"], end=g["end"], unit="USD/shares")
            views.append({
                "view_at": f_["bound"], "accession": f_["accession"], "form": f_["form"],
                "own_claim": ({"status": why, "value": own["value"], "tokens": own["tokens"], "decimals": own["decimals"],
                               "decimals_declared": own["decimals_declared"], "precision_status": own["precision_status"],
                               "records": own["records"]} if own else
                              {"status": why, "records": _sorted_records(enumerate_claims(rows, g["element"], start=g["start"],
                                                                                          end=g["end"], unit="shares"))}),
                "ratio_to_original": (str(to_decimal(own["value"]) / orig_val) if own is not None and orig_val else None),
                "visible_claims": vis,
                "per_filing_reconciliation": reconcile(own, q2, q4),
                "eps_interval": eps_interval(num, eps),
                "split_ratio_facts": sorted(r["value"] for r in rows if r["role"] == "Q-8"),
            })
        arm_b_out[gid] = {"element": g["element"], "period": [g["start"], g["end"]], "views": views,
                          "listed_8k": grp["listed_8k"], "V3": "not computed"}
        review.append({"arm": "B", "case": gid, "item": "cause of the flagged difference across filings",
                       "purpose": "hypotheses only (Stage 2; not classified)", "origin": "preregistered"})
        for v in views:
            if v["split_ratio_facts"]:
                review.append({"arm": "B", "case": gid, "item": f"tagged split-ratio fact(s) {v['split_ratio_facts']} in {v['accession']}",
                               "purpose": "meaning and dates of the tagged ratio (Stage 2; not classified)",
                               "origin": "post-result trigger (deviation 2)"})
        for k8 in grp["listed_8k"]:
            review.append({"arm": "B", "case": gid, "item": f"8-K {k8['accessionNumber']} ({k8['filingDate']}, items {k8.get('items')})",
                           "purpose": "possible split announcement (Stage 2; not classified)", "origin": "preregistered"})

    for l_ in limitations:
        if l_.get("limitation") in ("DIMENSIONAL_ONLY", "AMBIGUOUS_CONTEXT", "DIFFERING_PRECISION_DECLARATIONS"):
            review.append({"arm": "A/B", "case": l_["case"], "item": f"{l_['limitation']}: {l_['detail']}",
                           "purpose": "class, context or precision interpretation (Stage 2; not classified)",
                           "origin": "extraction limitation"})

    fact_fields = ["case", "accession", "form", "filingDate", "acceptanceDateTime", "bound", "element", "role",
                   "context_id", "entity", "entity_level", "start", "end", "instant", "dims", "unit", "decimals",
                   "precision", "nil", "value"]
    with open(out / "facts.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fact_fields, lineterminator="\n")
        w.writeheader()
        for r in sorted(all_facts, key=lambda r: (r["case"], r["accession"], r["element"], r["context_id"] or "")):
            w.writerow({k: r.get(k) for k in fact_fields})
    with open(out / "arm_a_cases.csv", "w", newline="") as fh:
        fields = ["case", "status", "E", "averaging_start", "original", "d1", "d2", "filings_in_scope", "listed_8k"]
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in case_rows:
            w.writerow({k: r.get(k) for k in fields})
    (out / "arm_a_measurements.json").write_text(json.dumps(arm_a_out, indent=2, sort_keys=True, default=str) + "\n")
    (out / "arm_b_measurements.json").write_text(json.dumps(arm_b_out, indent=2, sort_keys=True, default=str) + "\n")
    with open(out / "availability.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["arm", "case", "cutoff", "quantity", "V1_status", "V1_precision_status",
                                           "V2_conflict", "V2_within_filing_disagreement", "V2_records"],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(availability)
    with open(out / "semantic_review_items.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["arm", "case", "item", "purpose", "origin"], lineterminator="\n")
        w.writeheader()
        w.writerows(review)
    with open(out / "limitation_log.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["stage", "case", "accession", "limitation", "detail"], lineterminator="\n")
        w.writeheader()
        for l_ in limitations:
            w.writerow({k: l_.get(k) for k in ("stage", "case", "accession", "limitation", "detail")})
    run = {"analysis": "corrected (deviation 4)", "started_at": started.isoformat(),
           "finished_at": dt.datetime.now(dt.timezone.utc).isoformat(),
           "study_py_sha256": sha256_file(Path(__file__)), "inputs": "hash-verified local raw files only; no network",
           "raw_files_verified": len(by_sha)}
    (out / "analysis_run.json").write_text(json.dumps(run, indent=2) + "\n")
    print(f"facts={len(all_facts)} arm_a={len(arm_a_out)} arm_b={len(arm_b_out)} "
          f"limitations={len(limitations)} review_items={len(review)} -> {out}")


if __name__ == "__main__":
    commands = {"freeze": freeze, "fetch": fetch, "analyze": analyze}
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        sys.exit(f"usage: study.py {{{'|'.join(commands)}}} [output directory for analyze]")
    if sys.argv[1] == "analyze":
        analyze(sys.argv[2] if len(sys.argv) > 2 else "corrected")
    else:
        commands[sys.argv[1]]()
