"""S0b-3 restatement-incidence measurement -- temporary, read-only diagnostic.

Implements the preregistration in docs/S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md
(sections 1-10). This is NOT production code: nothing under src/ imports it,
and it changes no production module, schema, persisted observation, valuation
behaviour or frozen evaluation artifact. Production modules are imported
read-only; the engine replication runs on fresh in-memory repositories that are
discarded at exit.

Usage (from the repository root):
    PYTHONPATH=src .venv/bin/python diagnostics/s0b3_restatement_incidence/measure.py selftest
    PYTHONPATH=src .venv/bin/python diagnostics/s0b3_restatement_incidence/measure.py fetch
    PYTHONPATH=src .venv/bin/python diagnostics/s0b3_restatement_incidence/measure.py analyze

`fetch` writes raw SEC responses under the git-ignored data/ directory and the
retrieval manifest next to this file. `analyze` re-verifies every raw file's
SHA-256 against the manifest before using it, then writes results.json and the
canonical in-scope fact extract next to this file.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import platform
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional

from investment_engine.expectations import (
    GapStatus,
    InMemoryExpectationsGapRepository,
    ReverseDCFAssumptions,
    ReverseDCFEngine,
    TargetVariable,
)
from investment_engine.expectations.reverse_dcf import (
    _latest_effective_at,
    _resolve_latest_metric_fact,
    _resolve_metric_fact_at,
    _ResolutionReason,
)
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
from investment_engine.point_in_time.market_data import (
    CASH_CONCEPTS,
    CURRENT_DEBT_CONCEPTS,
    DEBT_COMPONENT_METRIC_IDS,
    DILUTED_SHARES_CONCEPTS,
    LONG_TERM_DEBT_CONCEPTS,
    REVENUE_CONCEPTS,
    SEC_USER_AGENT,
    TOTAL_DEBT_CONCEPTS,
    _classify_duration_kind,
    metric_observations_from_xbrl_facts,
)
from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository, MetricValueCategory
from investment_engine.repricing.prices import InMemoryPriceObservationRepository

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RAW_ROOT = REPO / "data" / "s0b3_restatement_incidence" / "raw"
MANIFEST_PATH = HERE / "fetch_manifest.json"
RESULTS_PATH = HERE / "results.json"
EXTRACT_PATH = HERE / "in_scope_facts.csv"

# --- Preregistered constants (docs/S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md) ---
SAMPLE: dict[str, int] = {
    "AAPL": 320193, "AMGN": 318154, "DOW": 1751788, "HD": 354950, "HON": 773840, "JNJ": 200406, "JPM": 19617,
    "MCD": 63908, "MRK": 310158, "SMG": 825542, "TRV": 86312, "UNH": 731766, "WMT": 104169,
}
CUTOFF = dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc)
PERIOD_END_FIRST = dt.date(2021, 1, 1)
PERIOD_END_LAST = dt.date(2025, 12, 31)
FILING_WINDOW_FIRST = "2021-01-01"
GRID: tuple[dt.datetime, ...] = tuple(
    dt.datetime(y, m, 1, tzinfo=dt.timezone.utc)
    for y in range(2022, 2027) for m in (1, 4, 7, 10)
    if dt.datetime(2022, 4, 1, tzinfo=dt.timezone.utc) <= dt.datetime(y, m, 1, tzinfo=dt.timezone.utc) <= CUTOFF
)
EST = dt.timezone(dt.timedelta(hours=-5))
U8_FAMILIES = frozenset({"10-K", "10-K/A", "10-Q", "10-Q/A"})
AMENDMENT_FORMS = frozenset({"10-K/A", "10-Q/A"})
ORIGINAL_PERIODIC_FORMS = frozenset({"10-K", "10-Q"})
REQUESTS_PER_SECOND = 5
MAX_ATTEMPTS = 3
BACKOFF_SECONDS = (2, 4)
TIMEOUT_SECONDS = 30

FAMILY_BY_CONCEPT: dict[tuple[str, str], str] = {}
for _pair in REVENUE_CONCEPTS:
    FAMILY_BY_CONCEPT[_pair] = "revenue"
for _pair in DILUTED_SHARES_CONCEPTS:
    FAMILY_BY_CONCEPT[_pair] = "diluted_shares"
for _pair in (*LONG_TERM_DEBT_CONCEPTS, *CURRENT_DEBT_CONCEPTS, *TOTAL_DEBT_CONCEPTS):
    FAMILY_BY_CONCEPT[_pair] = "debt"
for _pair in CASH_CONCEPTS:
    FAMILY_BY_CONCEPT[_pair] = "cash"
CONCEPTS: tuple[tuple[str, str], ...] = tuple(FAMILY_BY_CONCEPT)
# The measured debt/cash concepts must be exactly production's debt-component map.
assert set(DEBT_COMPONENT_METRIC_IDS) == {p for p, f in FAMILY_BY_CONCEPT.items() if f in ("debt", "cash")}
DURATION_FAMILIES = frozenset({"revenue", "diluted_shares"})

CLASS_ORDER = (
    "ROUNDING_PRECISION_UNCERTAINTY", "UNRESOLVED", "NON_PERIODIC_SOURCE", "AMENDMENT", "LATER_COMPARATIVE",
)


# =============================================================================
# Retrieval
# =============================================================================

def _get(url: str) -> tuple[int, Optional[bytes], str]:
    """Returns (status, body or None, note). Retries per the preregistered policy."""
    last_note = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        request = urllib.request.Request(url, headers={"User-Agent": SEC_USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                body = response.read()
                time.sleep(1 / REQUESTS_PER_SECOND)
                return response.status, body, f"attempt {attempt}"
        except urllib.error.HTTPError as exc:
            time.sleep(1 / REQUESTS_PER_SECOND)
            if exc.code == 404:
                return 404, None, f"attempt {attempt}: HTTP 404"
            last_note = f"attempt {attempt}: HTTP {exc.code}"
            if exc.code != 429 and exc.code < 500:
                return exc.code, None, last_note
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            time.sleep(1 / REQUESTS_PER_SECOND)
            last_note = f"attempt {attempt}: {type(exc).__name__}: {exc}"
        if attempt < MAX_ATTEMPTS:
            time.sleep(BACKOFF_SECONDS[attempt - 1])
    return -1, None, f"FETCH_FAILED after {MAX_ATTEMPTS} attempts ({last_note})"


def _record(entries: list, run_dir: Path, *, kind: str, ticker: str, cik: int, url: str, relpath: Optional[str],
            concept: Optional[str] = None) -> Optional[bytes]:
    retrieved_at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    status, body, note = _get(url)
    entry = {"kind": kind, "ticker": ticker, "cik": cik, "concept": concept, "url": url,
             "retrieved_at": retrieved_at, "http_status": status, "note": note, "bytes": None, "sha256": None,
             "local_path": None}
    if body is not None:
        path = run_dir / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        entry.update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest(),
                     local_path=str(path.relative_to(REPO)))
    entries.append(entry)
    print(f"{status:>4} {kind:<17} {ticker:<5} {concept or '':<72} {entry['bytes']}", flush=True)
    return body


def fetch() -> None:
    started = dt.datetime.now(dt.timezone.utc)
    run_dir = RAW_ROOT / started.strftime("%Y%m%dT%H%M%SZ")
    entries: list[dict] = []
    for ticker, cik in sorted(SAMPLE.items()):
        for taxonomy, concept in CONCEPTS:
            _record(entries, run_dir, kind="companyconcept", ticker=ticker, cik=cik, concept=f"{taxonomy}:{concept}",
                    url=f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/{taxonomy}/{concept}.json",
                    relpath=f"companyconcept/CIK{cik:010d}_{taxonomy}_{concept}.json")
        body = _record(entries, run_dir, kind="submissions", ticker=ticker, cik=cik,
                       url=f"https://data.sec.gov/submissions/CIK{cik:010d}.json",
                       relpath=f"submissions/CIK{cik:010d}.json")
        if body is None:
            continue
        for page in json.loads(body).get("filings", {}).get("files", []):
            if page.get("filingTo", "") >= FILING_WINDOW_FIRST and page.get("filingFrom", "") <= CUTOFF.date().isoformat():
                _record(entries, run_dir, kind="submissions_page", ticker=ticker, cik=cik,
                        url=f"https://data.sec.gov/submissions/{page['name']}", relpath=f"submissions/{page['name']}")
    finished = dt.datetime.now(dt.timezone.utc)
    manifest = {
        "preregistration": "docs/S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md",
        "user_agent": SEC_USER_AGENT,
        "retrieval_started_at": started.isoformat(timespec="seconds"),
        "retrieval_finished_at": finished.isoformat(timespec="seconds"),
        "raw_directory": str(run_dir.relative_to(REPO)),
        "entries": entries,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print(f"manifest: {MANIFEST_PATH.relative_to(REPO)} ({len(entries)} requests)")


# =============================================================================
# Pure rules (exercised by `selftest`)
# =============================================================================

def availability_bound(filing_date: Optional[str]) -> Optional[dt.datetime]:
    """23:59:59 at UTC-05:00 on the EDGAR filing date (preregistration section 2)."""
    if not filing_date:
        return None
    y, m, d = (int(p) for p in filing_date.split("-"))
    return dt.datetime(y, m, d, 23, 59, 59, tzinfo=EST)


def production_acceptance_stamp(acceptance: Optional[str]) -> Optional[dt.datetime]:
    """Latest plausible stamp production's fetch_filing_accepted_at would give (Deviation 1).

    The submissions API's `acceptanceDateTime` is a true UTC instant (verified on this data: read as
    Eastern digits, after-hours acceptances would fall after their own filing date). Production reads
    the filing header's Eastern digits at a fixed -05:00, which equals the true instant if the header
    is fixed EST, or the true instant + 1 hour if it follows daylight-saving time. The later of the two
    is returned; `production_stamp_candidates` returns both."""
    candidates = production_stamp_candidates(acceptance)
    return candidates[-1] if candidates else None


def production_stamp_candidates(acceptance: Optional[str]) -> tuple[dt.datetime, ...]:
    if not acceptance:
        return ()
    utc = dt.datetime.strptime(acceptance[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc)
    return (utc, utc + dt.timedelta(hours=1))


def precision_unit(x: Decimal) -> Optional[Decimal]:
    """Largest 10**k (k=0..6) dividing x exactly; u(0) = 1; None for non-integers (exact comparison)."""
    if x == 0:
        return Decimal(1)
    if x != x.to_integral_value():
        return None
    n, k = abs(int(x)), 0
    while k < 6 and n % (10 ** (k + 1)) == 0:
        k += 1
    return Decimal(10 ** k)


def within_rounding(v: Decimal, w: Decimal) -> bool:
    uv, uw = precision_unit(v), precision_unit(w)
    if uv is None or uw is None:
        return v == w
    return abs(v - w) <= (uv + uw) / 2


def period_class(family: str, start: Optional[str], end: str) -> str:
    if start is None:
        return "INSTANT"
    return _classify_duration_kind(start, end)


def is_wrong_kind(family: str, start: Optional[str]) -> bool:
    return (family in DURATION_FAMILIES and start is None) or (family not in DURATION_FAMILIES and start is not None)


def classify_group(instances: list[dict], filing_meta: dict[str, dict], end: str) -> list[dict]:
    """Preregistration section 7. `instances` are one group's visible instances, each with
    keys accn, value (Decimal), form, bound (datetime). Returns the difference events."""
    ordered = sorted(instances, key=lambda i: (i["bound"], i["accn"]))
    steps: list[list[dict]] = []
    for inst in ordered:
        if steps and steps[-1][0]["bound"] == inst["bound"]:
            steps[-1].append(inst)
        else:
            steps.append([inst])
    values_by_accn: dict[str, set] = defaultdict(set)
    for inst in ordered:
        values_by_accn[inst["accn"]].add(inst["value"])

    def same_filing_rounding(inst: dict) -> bool:
        return any(w != inst["value"] and within_rounding(inst["value"], w) for w in values_by_accn[inst["accn"]])

    def same_filing_other(inst: dict) -> bool:
        return any(w != inst["value"] and not within_rounding(inst["value"], w) for w in values_by_accn[inst["accn"]])

    events: list[dict] = []
    first = steps[0]
    first_values = {i["value"] for i in first}
    if len(first_values) >= 2:
        accns = sorted({i["accn"] for i in first})
        members = [{"accn": i["accn"], "value": str(i["value"]), "form": i["form"]} for i in first]
        if len(accns) == 1:
            values = sorted(first_values)
            all_round = all(any(w != v and within_rounding(v, w) for w in values) for v in values)
            klass, reason = (("ROUNDING_PRECISION_UNCERTAINTY", None) if all_round
                             else ("UNRESOLVED", "SAME_FILING_INCONSISTENT"))
        elif any(same_filing_other(i) for i in first):
            klass, reason = "UNRESOLVED", "SAME_FILING_INCONSISTENT"
        else:
            klass, reason = "UNRESOLVED", "SIMULTANEOUS"
        events.append({"step": 0, "class": klass, "reason": reason, "members": members})
    seen: set = set(first_values)
    earlier: list[dict] = list(first)
    for index, step in enumerate(steps[1:], start=1):
        for inst in step:
            v = inst["value"]
            if v in seen:
                continue
            meta = filing_meta.get(inst["accn"]) or {}
            sub_form = meta.get("form")
            report_date = meta.get("reportDate") or None
            klass, reason = None, None
            if any(within_rounding(v, w) for w in seen if w != v) or same_filing_rounding(inst):
                klass = "ROUNDING_PRECISION_UNCERTAINTY"
            elif same_filing_other(inst):
                klass, reason = "UNRESOLVED", "SAME_FILING_INCONSISTENT"
            elif sub_form is not None and sub_form != inst["form"]:
                klass, reason = "UNRESOLVED", "FORM_MISMATCH"
            elif inst["form"] not in U8_FAMILIES or all(e["form"] not in U8_FAMILIES for e in earlier):
                klass = "NON_PERIODIC_SOURCE"
            elif inst["form"] in AMENDMENT_FORMS:
                klass = "AMENDMENT"
            elif inst["form"] in ORIGINAL_PERIODIC_FORMS:
                if report_date is None:
                    klass, reason = "UNRESOLVED", "REPORT_DATE_UNKNOWN"
                elif end < report_date:
                    klass = "LATER_COMPARATIVE"
                elif end == report_date:
                    klass, reason = "UNRESOLVED", "CURRENT_PERIOD_REPORTED_AGAIN"
                else:
                    klass, reason = "UNRESOLVED", "PERIOD_AFTER_REPORT_DATE"
            else:
                klass, reason = "UNRESOLVED", "UNCLASSIFIED_FORM"
            nearest = min((w for w in seen), key=lambda w: abs(v - w))
            events.append({
                "step": index, "class": klass, "reason": reason, "accn": inst["accn"], "form": inst["form"],
                "report_date": report_date, "value": str(v), "nearest_earlier_value": str(nearest),
                "delta": str(v - nearest),
            })
        for inst in step:
            seen.add(inst["value"])
            earlier.append(inst)
    return events


# =============================================================================
# Self-test of the pure rules on synthetic data (run before real data)
# =============================================================================

def selftest() -> None:
    D = Decimal

    def inst(accn, value, form, filed):
        return {"accn": accn, "value": D(value), "form": form, "bound": availability_bound(filed)}

    meta = {
        "K24": {"form": "10-K", "reportDate": "2024-12-31"}, "Q125": {"form": "10-Q", "reportDate": "2025-03-31"},
        "KA24": {"form": "10-K/A", "reportDate": "2024-12-31"}, "E8K": {"form": "8-K", "reportDate": ""},
        "K24B": {"form": "10-K", "reportDate": "2024-12-31"}, "QX": {"form": "10-Q", "reportDate": ""},
        "MIS": {"form": "10-Q", "reportDate": "2025-03-31"}, "K25": {"form": "10-K", "reportDate": "2025-12-31"},
    }
    end = "2024-12-31"
    cases = [
        ("comparative", [inst("K24", 100001, "10-K", "2025-02-10"), inst("Q125", 110003, "10-Q", "2025-05-01")],
         ["LATER_COMPARATIVE"]),
        ("amendment", [inst("K24", 100001, "10-K", "2025-02-10"), inst("KA24", 90001, "10-K/A", "2025-04-01")],
         ["AMENDMENT"]),
        ("non-periodic later", [inst("K24", 100001, "10-K", "2025-02-10"), inst("E8K", 95001, "8-K", "2025-06-01")],
         ["NON_PERIODIC_SOURCE"]),
        ("non-periodic earlier", [inst("E8K", 95001, "8-K", "2025-01-20"), inst("K24", 100001, "10-K", "2025-02-10")],
         ["NON_PERIODIC_SOURCE"]),
        ("rounding", [inst("K24", 1234000000, "10-K", "2025-02-10"), inst("Q125", 1234400000, "10-Q", "2025-05-01")],
         ["ROUNDING_PRECISION_UNCERTAINTY"]),
        ("not rounding", [inst("K24", 15000000, "10-K", "2025-02-10"), inst("Q125", 15800000, "10-Q", "2025-05-01")],
         ["LATER_COMPARATIVE"]),
        ("same filing", [inst("K24", 100001, "10-K", "2025-02-10"), inst("Q125", 120001, "10-Q", "2025-05-01"),
                         inst("Q125", 130001, "10-Q", "2025-05-01")],
         ["UNRESOLVED", "UNRESOLVED"]),
        ("simultaneous", [inst("K24", 100001, "10-K", "2025-02-10"), inst("E8K", 101001, "8-K", "2025-02-10")],
         ["UNRESOLVED"]),
        ("current again", [inst("K24", 100001, "10-K", "2025-02-10"), inst("K24B", 105001, "10-K", "2025-03-01")],
         ["UNRESOLVED"]),
        ("report date unknown", [inst("K24", 100001, "10-K", "2025-02-10"), inst("QX", 105001, "10-Q", "2025-05-01")],
         ["UNRESOLVED"]),
        ("form mismatch", [inst("K24", 100001, "10-K", "2025-02-10"), inst("MIS", 105001, "10-Q/A", "2025-05-01")],
         ["UNRESOLVED"]),
        ("new value only once", [inst("K24", 100001, "10-K", "2025-02-10"), inst("KA24", 90001, "10-K/A", "2025-04-01"),
                                 inst("Q125", 90001, "10-Q", "2025-05-01")],
         ["AMENDMENT"]),
        ("agreement", [inst("K24", 100001, "10-K", "2025-02-10"), inst("K25", 100001, "10-K", "2026-02-10")], []),
        ("round values are within precision", [inst("K24", 100, "10-K", "2025-02-10"), inst("Q125", 110, "10-Q", "2025-05-01")],
         ["ROUNDING_PRECISION_UNCERTAINTY"]),
    ]
    for name, instances, expected in cases:
        got = [e["class"] for e in classify_group(instances, meta, end)]
        assert got == expected, (name, got, expected)
    reasons = {name: [e["reason"] for e in classify_group(instances, meta, end)] for name, instances, _ in cases}
    assert reasons["same filing"] == ["SAME_FILING_INCONSISTENT", "SAME_FILING_INCONSISTENT"], reasons["same filing"]
    assert reasons["simultaneous"] == ["SIMULTANEOUS"]
    assert reasons["current again"] == ["CURRENT_PERIOD_REPORTED_AGAIN"]
    assert reasons["report date unknown"] == ["REPORT_DATE_UNKNOWN"]
    assert reasons["form mismatch"] == ["FORM_MISMATCH"]
    # Precision and availability rules.
    assert precision_unit(D(0)) == 1 and precision_unit(D("12.5")) is None and precision_unit(D(5000000000)) == 10 ** 6
    assert precision_unit(D(1234567)) == 1 and precision_unit(D(1230)) == 10
    assert within_rounding(D(1235000000), D(1234000000)) and not within_rounding(D(0), D(1000001))
    bound = availability_bound("2026-09-30")
    assert bound == dt.datetime(2026, 10, 1, 4, 59, 59, tzinfo=dt.timezone.utc) and not bound <= CUTOFF
    assert availability_bound("2026-09-29") <= CUTOFF
    assert production_stamp_candidates("2026-09-30T18:00:00.000Z") == (
        dt.datetime(2026, 9, 30, 18, 0, tzinfo=dt.timezone.utc), dt.datetime(2026, 9, 30, 19, 0, tzinfo=dt.timezone.utc))
    assert production_acceptance_stamp("2026-09-30T18:00:00.000Z") == dt.datetime(2026, 9, 30, 19, 0, tzinfo=dt.timezone.utc)
    # Period classes are production's windows.
    assert period_class("revenue", "2025-01-01", "2025-03-31") == "QUARTER"
    assert period_class("revenue", "2025-01-01", "2025-12-31") == "ANNUAL"
    assert period_class("revenue", "2022-09-25", "2023-09-30") == "OTHER"  # a 53-week year
    assert period_class("debt", None, "2025-12-31") == "INSTANT"
    assert is_wrong_kind("revenue", None) and is_wrong_kind("debt", "2025-01-01") and not is_wrong_kind("cash", None)
    assert len(GRID) == 19 and GRID[0] == dt.datetime(2022, 4, 1, tzinfo=dt.timezone.utc) and GRID[-1] == CUTOFF
    print(f"selftest: {len(cases)} classification cases and rule checks passed")


# =============================================================================
# Analysis
# =============================================================================

def _load_manifest() -> dict:
    manifest = json.loads(MANIFEST_PATH.read_text())
    for entry in manifest["entries"]:
        if entry["local_path"]:
            raw = (REPO / entry["local_path"]).read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if digest != entry["sha256"] or len(raw) != entry["bytes"]:
                raise SystemExit(f"raw file does not match the manifest: {entry['local_path']}")
    return manifest


def _filing_meta(manifest: dict) -> dict[int, dict[str, dict]]:
    meta: dict[int, dict[str, dict]] = defaultdict(dict)
    conflicts: list[str] = []
    for entry in manifest["entries"]:
        if entry["kind"] not in ("submissions", "submissions_page") or not entry["local_path"]:
            continue
        data = json.loads((REPO / entry["local_path"]).read_bytes())
        table = data["filings"]["recent"] if entry["kind"] == "submissions" else data
        keys = ("accessionNumber", "form", "filingDate", "reportDate", "acceptanceDateTime")
        for row in zip(*(table.get(k, []) for k in keys)):
            record = dict(zip(keys, row))
            accn = record.pop("accessionNumber")
            previous = meta[entry["cik"]].get(accn)
            if previous is not None and previous != record:
                conflicts.append(f"{entry['cik']} {accn}")
            meta[entry["cik"]][accn] = record
    if conflicts:
        raise SystemExit(f"inconsistent submissions records: {conflicts[:5]}")
    return meta


def analyze() -> None:
    manifest = _load_manifest()
    meta_by_cik = _filing_meta(manifest)
    ticker_by_cik = {cik: t for t, cik in SAMPLE.items()}
    retrieval_finished = dt.datetime.fromisoformat(manifest["retrieval_finished_at"])

    coverage: dict[str, dict[str, Any]] = defaultdict(dict)
    fetch_failures: list[dict] = []
    malformed: list[dict] = []
    wrong_kind: list[dict] = []
    duplicates_collapsed = 0
    instances: list[dict] = []
    responses_for_engine: dict[int, dict[tuple[str, str], Optional[dict]]] = defaultdict(dict)

    for entry in manifest["entries"]:
        if entry["kind"] != "companyconcept":
            if entry["local_path"] is None:
                fetch_failures.append({k: entry[k] for k in ("ticker", "kind", "url", "http_status", "note")})
            continue
        taxonomy, concept = entry["concept"].split(":")
        pair, cik, ticker = (taxonomy, concept), entry["cik"], entry["ticker"]
        if entry["http_status"] == 404:
            coverage[ticker][concept] = "NOT_REPORTED_404"
            responses_for_engine[cik][pair] = None
            continue
        if entry["local_path"] is None:
            coverage[ticker][concept] = "FETCH_FAILED"
            fetch_failures.append({k: entry[k] for k in ("ticker", "kind", "url", "http_status", "note")})
            responses_for_engine[cik][pair] = None
            continue
        raw = (REPO / entry["local_path"]).read_bytes()
        responses_for_engine[cik][pair] = json.loads(raw)
        data = json.loads(raw, parse_float=Decimal, parse_int=Decimal)
        family = FAMILY_BY_CONCEPT[pair]
        seen_rows: set = set()
        count = 0
        for unit, facts in sorted(data.get("units", {}).items()):
            for fact in facts:
                if fact.get("accn") is None or fact.get("end") is None or fact.get("val") is None:
                    malformed.append({"ticker": ticker, "concept": concept, "fact": {k: str(v) for k, v in fact.items()}})
                    continue
                row_key = (unit, tuple(sorted((k, str(v)) for k, v in fact.items())))
                if row_key in seen_rows:
                    duplicates_collapsed += 1
                    continue
                seen_rows.add(row_key)
                start = fact.get("start")
                if is_wrong_kind(family, start):
                    wrong_kind.append({"ticker": ticker, "concept": concept, "unit": unit, "start": start,
                                       "end": fact["end"], "accn": fact["accn"]})
                    continue
                count += 1
                instances.append({
                    "cik": cik, "ticker": ticker, "taxonomy": taxonomy, "concept": concept, "family": family,
                    "unit": unit, "start": start, "end": fact["end"], "class": period_class(family, start, fact["end"]),
                    "value": fact["val"], "accn": fact["accn"], "form": fact.get("form"), "filed": fact.get("filed"),
                    "fy": None if fact.get("fy") is None else str(fact["fy"]), "fp": fact.get("fp"),
                    "frame": fact.get("frame"),
                })
        coverage[ticker][concept] = "REPORTED" if count else "NO_FACTS"

    # --- Per-accession availability (later of submissions filingDate and the facts' `filed`) ---
    filed_by_accn: dict[tuple[int, str], str] = {}
    for i in instances:
        key = (i["cik"], i["accn"])
        if i["filed"]:
            filed_by_accn[key] = max(filed_by_accn.get(key, i["filed"]), i["filed"])
    accession_info: dict[tuple[int, str], dict] = {}
    for key in sorted({(i["cik"], i["accn"]) for i in instances}):
        cik, accn = key
        meta = meta_by_cik.get(cik, {}).get(accn)
        dates = [d for d in ((meta or {}).get("filingDate"), filed_by_accn.get(key)) if d]
        filing_date = max(dates) if dates else None
        bound = availability_bound(filing_date)
        stamp = production_acceptance_stamp((meta or {}).get("acceptanceDateTime"))
        accession_info[key] = {
            "in_submissions": meta is not None, "form_submissions": (meta or {}).get("form"),
            "filingDate_submissions": (meta or {}).get("filingDate"), "filed_facts": filed_by_accn.get(key),
            "filing_dates_differ": len(set(dates)) > 1, "reportDate": ((meta or {}).get("reportDate") or None),
            "acceptanceDateTime": (meta or {}).get("acceptanceDateTime"), "bound": bound, "production_stamp": stamp,
        }
    for i in instances:
        info = accession_info[(i["cik"], i["accn"])]
        i["bound"] = info["bound"]
        i["report_date"] = info["reportDate"]
        i["visible"] = info["bound"] is not None and info["bound"] <= CUTOFF
        i["in_scope"] = PERIOD_END_FIRST <= dt.date.fromisoformat(i["end"]) <= PERIOD_END_LAST

    unknown_availability = sorted({f"{ticker_by_cik[c]} {a}" for (c, a), v in accession_info.items() if v["bound"] is None})
    acceptance_after_bound = sorted(
        f"{ticker_by_cik[c]} {a}" for (c, a), v in accession_info.items()
        if v["production_stamp"] is not None and v["bound"] is not None and v["production_stamp"] > v["bound"]
    )
    straddles = []
    for (c, a), v in sorted(accession_info.items()):
        if v["bound"] is None:
            continue
        for stamp in production_stamp_candidates(v["acceptanceDateTime"]):
            for t in GRID:
                if stamp <= t < v["bound"]:
                    straddles.append({"ticker": ticker_by_cik[c], "accn": a, "as_of": t.isoformat(),
                                      "production_stamp_candidate": stamp.isoformat(), "bound": v["bound"].isoformat(),
                                      "form": v["form_submissions"]})

    # --- Groups (all visible instances); incidence counts use in-scope groups only ---
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for i in instances:
        if i["visible"]:
            groups[(i["cik"], i["concept"], i["unit"], i["start"], i["end"])].append(i)

    group_records: dict[tuple, dict] = {}
    for key, members in groups.items():
        cik, concept, unit, start, end = key
        first = members[0]
        values = {m["value"] for m in members}
        accns = {m["accn"] for m in members}
        events = classify_group(
            [{"accn": m["accn"], "value": m["value"], "form": m["form"], "bound": m["bound"]} for m in members],
            meta_by_cik.get(cik, {}), end,
        ) if len(values) > 1 else []
        classes = sorted({e["class"] for e in events})
        same_filing = any(len({m["value"] for m in members if m["accn"] == a}) > 1 for a in accns)
        group_records[key] = {
            "ticker": first["ticker"], "cik": cik, "concept": concept, "family": first["family"], "unit": unit,
            "start": start, "end": end, "class": first["class"], "in_scope": first["in_scope"],
            "n_instances": len(members), "n_accessions": len(accns), "n_values": len(values),
            "conflict": len(values) > 1, "substantive": any(e["class"] != "ROUNDING_PRECISION_UNCERTAINTY" for e in events),
            "same_filing_inconsistent": same_filing, "event_classes": classes, "events": events,
            "instances": sorted(
                ({"accn": m["accn"], "form": m["form"], "filed": m["filed"], "report_date": m["report_date"],
                  "value": str(m["value"])} for m in members),
                key=lambda r: (r["filed"] or "", r["accn"]),
            ),
        }

    in_scope = [g for g in group_records.values() if g["in_scope"]]

    def tally(records: list[dict]) -> dict:
        return {
            "G_all": len(records),
            "G_multi": sum(r["n_accessions"] >= 2 for r in records),
            "G_conflict": sum(r["conflict"] for r in records),
            "G_substantive": sum(r["substantive"] for r in records),
            "same_filing_inconsistent": sum(r["same_filing_inconsistent"] for r in records),
        }

    by_family_class: dict[str, dict] = {}
    for family in ("revenue", "diluted_shares", "debt", "cash"):
        for klass in ("QUARTER", "YTD_HALF", "YTD_THREE_QUARTER", "ANNUAL", "OTHER", "INSTANT"):
            subset = [g for g in in_scope if g["family"] == family and g["class"] == klass]
            if subset:
                by_family_class[f"{family}/{klass}"] = tally(subset)
    by_family = {f: tally([g for g in in_scope if g["family"] == f]) for f in ("revenue", "diluted_shares", "debt", "cash")}
    by_issuer = {t: tally([g for g in in_scope if g["ticker"] == t]) for t in sorted(SAMPLE)}
    by_year = {str(y): tally([g for g in in_scope if g["end"].startswith(str(y))]) for y in range(2021, 2026)}
    by_concept = {c: tally([g for g in in_scope if g["concept"] == c]) for _, c in CONCEPTS}

    events_flat = [
        {"ticker": g["ticker"], "concept": g["concept"], "family": g["family"], "unit": g["unit"], "start": g["start"],
         "end": g["end"], "period_class": g["class"], **e}
        for g in in_scope for e in g["events"]
    ]
    events_flat.sort(key=lambda e: (e["ticker"], e["concept"], e["end"], e["start"] or "", e.get("accn") or ""))
    event_counts = {c: sum(e["class"] == c for e in events_flat) for c in CLASS_ORDER}
    unresolved_reasons: dict[str, int] = defaultdict(int)
    for e in events_flat:
        if e["class"] == "UNRESOLVED":
            unresolved_reasons[e["reason"]] += 1
    non_periodic_forms: dict[str, int] = defaultdict(int)
    for e in events_flat:
        if e["class"] == "NON_PERIODIC_SOURCE":
            non_periodic_forms[e.get("form") or "(first-step event)"] += 1
    conflict_groups = [g for g in in_scope if g["conflict"]]
    group_class_counts = {c: sum(c in g["event_classes"] for g in conflict_groups) for c in CLASS_ORDER}
    single_class = defaultdict(int)
    mixed = 0
    for g in conflict_groups:
        if len(g["event_classes"]) == 1:
            single_class[g["event_classes"][0]] += 1
        else:
            mixed += 1
    examples = {}
    for c in CLASS_ORDER:
        matching = [e for e in events_flat if e["class"] == c]
        examples[c] = matching if len(matching) <= 10 else matching[:10]
    unresolved_all = [e for e in events_flat if e["class"] == "UNRESOLVED"]

    # --- U8 requirement assessment per conflict group (preregistration section 8) ---
    u8_rows = []
    for g in sorted(conflict_groups, key=lambda g: (g["ticker"], g["concept"], g["end"], g["start"] or "")):
        u8_rows.append({
            "ticker": g["ticker"], "concept": g["concept"], "unit": g["unit"], "start": g["start"], "end": g["end"],
            "same_issuer_and_legal_entity": "SAME_FILER_CIK; LEGAL_ENTITY_UNKNOWN",
            "normalized_concept": "SAME_ELEMENT_NAME; DEFINITION_STABILITY_NOT_CHECKED",
            "period": "ESTABLISHED",
            "unit_requirement": "SAME_UNIT_KEY; PRECISION_UNKNOWN",
            "reporting_dimensions": "NON_DIMENSIONAL_BY_SOURCE_SCOPE; NOT_VERIFIED_PER_FACT",
            "accounting_basis": "UNKNOWN",
            "source_claim_identity": "UNKNOWN",
            "evidence_of_amendment_restatement_or_revision": "NOT_ESTABLISHED",
            "observable_signals": sorted({c for c in g["event_classes"] if c in ("AMENDMENT", "LATER_COMPARATIVE", "NON_PERIODIC_SOURCE")}),
            "u8_relationship_established": False,
        })

    # --- Snapshot impact: engine replication (preregistration section 9) ---
    visible_bounds = {key: v["bound"] for key, v in accession_info.items() if v["bound"] is not None and v["bound"] <= CUTOFF}
    ingested_at = max(retrieval_finished, CUTOFF) + dt.timedelta(seconds=1)
    snapshot_rows: list[dict] = []
    fidelity_mismatches: list[dict] = []
    ingestion_skips: dict[str, tuple[str, ...]] = {}
    anchors_at_cutoff: dict[str, Optional[str]] = {}
    for ticker, cik in sorted(SAMPLE.items()):
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        metrics = InMemoryMetricObservationRepository(documents, chunks)
        concept_responses = {pair: responses_for_engine[cik].get(pair) for pair in CONCEPTS}
        accepted = {accn: bound for (c, accn), bound in visible_bounds.items() if c == cik}
        ingestion = metric_observations_from_xbrl_facts(
            company_id=ticker, cik=cik, concept_responses=concept_responses, filing_accepted_at=accepted,
            documents=documents, metric_observations=metrics, run_id="S0B3-INCIDENCE-DIAGNOSTIC",
            methodology_version="methodology_v2.4", ingested_at=ingested_at, recorded_at=ingested_at,
        )
        ingestion_skips[ticker] = ingestion.skipped
        for as_of in GRID:
            row = _replicate_snapshot(metrics, ticker, as_of)
            gap_status = _evaluate_status(documents, chunks, metrics, ticker, as_of)
            row["evaluate_gap_status"] = gap_status
            expected = ("CONFLICTING_EVIDENCE" if row["any_conflict"] else
                        "INSUFFICIENT_EVIDENCE" if row["any_failure"] else "NOT_BLOCKED")
            row["fidelity_match"] = expected == gap_status
            if not row["fidelity_match"]:
                fidelity_mismatches.append({"ticker": ticker, "as_of": as_of.isoformat(), "expected": expected,
                                            "evaluate": gap_status})
            snapshot_rows.append(row)
            if as_of == CUTOFF:
                anchors_at_cutoff[ticker] = row["anchor"]

    # --- Raw groups at each issuer's anchor E at T ---
    def snapshot_groups(ticker: str, anchor: Optional[str], *, in_scope_only: bool) -> dict:
        if anchor is None:
            return {"anchor": None, "groups": []}
        rows = []
        for g in group_records.values():
            if g["ticker"] != ticker or g["end"] != anchor or (in_scope_only and not g["in_scope"]):
                continue
            if not ((g["family"] in DURATION_FAMILIES and g["class"] == "ANNUAL") or g["class"] == "INSTANT"):
                continue
            comparative_10q = sorted({i["accn"] for i in g["instances"]
                                      if i["form"] == "10-Q" and i["report_date"] and i["report_date"] > anchor})
            rows.append({"concept": g["concept"], "family": g["family"], "unit": g["unit"], "start": g["start"],
                         "n_accessions": g["n_accessions"], "conflict": g["conflict"], "substantive": g["substantive"],
                         "event_classes": g["event_classes"], "comparative_10q_accessions": comparative_10q,
                         "instances": g["instances"]})
        rows.sort(key=lambda r: (r["family"], r["concept"], r["unit"]))
        return {"anchor": anchor, "groups": rows}

    raw_snapshot = {t: snapshot_groups(t, anchors_at_cutoff.get(t), in_scope_only=True) for t in sorted(SAMPLE)}
    out_of_window_anchors = {
        t: snapshot_groups(t, a, in_scope_only=False) for t, a in sorted(anchors_at_cutoff.items())
        if a is not None and not (PERIOD_END_FIRST <= dt.date.fromisoformat(a) <= PERIOD_END_LAST)
    }

    # --- Supplementary, POST HOC (not preregistered; Deviation 2): explanatory only ---
    net_debt_skips_at_anchor = {
        t: [s for s in ingestion_skips[t] if s.startswith("NET_DEBT") and a is not None and f"'{a}'" in s]
        for t, a in sorted(anchors_at_cutoff.items())
    }
    annual_like_spans_without_anchor = {}
    for t, a in sorted(anchors_at_cutoff.items()):
        if a is not None:
            continue
        spans: dict[str, int] = defaultdict(int)
        for i in instances:
            if i["ticker"] == t and i["visible"] and i["family"] in DURATION_FAMILIES and i["start"]:
                days = (dt.date.fromisoformat(i["end"]) - dt.date.fromisoformat(i["start"])).days
                if 350 <= days <= 380:
                    spans[f"{i['family']}:{days}d:{period_class(i['family'], i['start'], i['end'])}"] += 1
        annual_like_spans_without_anchor[t] = dict(sorted(spans.items()))
    latent = []
    for row in snapshot_rows:
        anchor = row["anchor"]
        if anchor is None:
            continue
        as_of = dt.datetime.fromisoformat(row["as_of"])
        hits = []
        for key, members in groups.items():
            if members[0]["ticker"] != row["ticker"] or key[4] != anchor:
                continue
            family, klass = members[0]["family"], members[0]["class"]
            if not ((family in DURATION_FAMILIES and klass == "ANNUAL") or klass == "INSTANT"):
                continue
            values = sorted({m["value"] for m in members if m["bound"] <= as_of})
            if len(values) < 2:
                continue
            hits.append({"concept": key[1], "family": family,
                         "substantive": any(not within_rounding(a, b) for a in values for b in values if a < b),
                         "values": [str(v) for v in values]})
        latent.append({"ticker": row["ticker"], "as_of": row["as_of"], "anchor": anchor,
                       "engine_blocked": row["evaluate_gap_status"], "groups_with_differences": hits})
    supplementary = {
        "note": "POST HOC, not preregistered (Deviation 2). Explanatory only; no preregistered figure is changed.",
        "net_debt_skip_reasons_at_anchor_at_cutoff": net_debt_skips_at_anchor,
        "annual_like_spans_for_issuers_without_anchor": annual_like_spans_without_anchor,
        "latent_anchor_group_differences_on_grid": latent,
    }

    # --- Canonical extract of in-scope visible instances ---
    columns = ("ticker", "cik", "taxonomy", "concept", "family", "unit", "start", "end", "class", "value", "accn",
               "form", "filed", "fy", "fp", "frame", "report_date", "bound")
    rows = sorted(
        (i for i in instances if i["visible"] and i["in_scope"]),
        key=lambda i: (i["ticker"], i["concept"], i["unit"], i["end"], i["start"] or "", i["accn"], str(i["value"])),
    )
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(columns)
    for i in rows:
        writer.writerow([i["bound"].isoformat() if c == "bound" else ("" if i[c] is None else str(i[c])) for c in columns])
    extract_bytes = buffer.getvalue().encode("utf-8")
    extract_sha = hashlib.sha256(extract_bytes).hexdigest()
    extract_committed = len(extract_bytes) <= 5 * 1024 * 1024
    if extract_committed:
        EXTRACT_PATH.write_bytes(extract_bytes)

    results = {
        "preregistration": "docs/S0B3_RESTATEMENT_INCIDENCE_MEASUREMENT.md",
        "environment": {"python": platform.python_version(), "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        "cutoff": CUTOFF.isoformat(), "period_end_window": [PERIOD_END_FIRST.isoformat(), PERIOD_END_LAST.isoformat()],
        "grid": [t.isoformat() for t in GRID],
        "retrieval": {k: manifest[k] for k in ("retrieval_started_at", "retrieval_finished_at", "raw_directory", "user_agent")}
                     | {"requests": len(manifest["entries"])},
        "coverage": coverage,
        "missing_evidence": {
            "fetch_failures": fetch_failures, "malformed_entries": malformed, "wrong_kind_facts": len(wrong_kind),
            "wrong_kind_by_concept": _count(wrong_kind, "concept"), "exact_duplicates_collapsed": duplicates_collapsed,
            "accessions_total": len(accession_info),
            "accessions_missing_from_submissions": sorted(f"{ticker_by_cik[c]} {a}" for (c, a), v in accession_info.items() if not v["in_submissions"]),
            "accessions_with_differing_filing_dates": sorted(f"{ticker_by_cik[c]} {a}" for (c, a), v in accession_info.items() if v["filing_dates_differ"]),
            "accessions_availability_unknown": unknown_availability,
            "accessions_acceptance_after_bound": acceptance_after_bound,
            "in_scope_visible_instances_report_date_unknown": sum(1 for i in instances if i["visible"] and i["in_scope"] and not i["report_date"]),
            "form_mismatch_accessions": sorted(
                f"{ticker_by_cik[i['cik']]} {i['accn']} fact={i['form']} submissions={accession_info[(i['cik'], i['accn'])]['form_submissions']}"
                for i in instances if accession_info[(i["cik"], i["accn"])]["form_submissions"] not in (None, i["form"])
            ),
        },
        "instances": {"total": len(instances), "visible_at_cutoff": sum(i["visible"] for i in instances),
                      "in_scope_visible": len(rows)},
        "counts": {"all_in_scope": tally(in_scope), "by_family": by_family, "by_family_class": by_family_class,
                   "by_issuer": by_issuer, "by_period_end_year": by_year, "by_concept": by_concept},
        "events": {"counts": event_counts, "unresolved_reasons": dict(unresolved_reasons),
                   "non_periodic_forms": dict(non_periodic_forms), "total": len(events_flat)},
        "conflict_groups": {"total": len(conflict_groups), "containing_class": group_class_counts,
                            "single_class": dict(single_class), "mixed_class": mixed},
        "examples": examples,
        "unresolved_events": unresolved_all,
        "u8_assessment": u8_rows,
        "conflict_group_detail": sorted(
            ({k: g[k] for k in g if k != "events"} | {"events": g["events"]} for g in conflict_groups),
            key=lambda g: (g["ticker"], g["concept"], g["end"], g["start"] or ""),
        ),
        "snapshot_replication": snapshot_rows,
        "snapshot_fidelity_mismatches": fidelity_mismatches,
        "raw_snapshot_groups_at_cutoff": raw_snapshot,
        "out_of_window_anchor_groups_at_cutoff": out_of_window_anchors,
        "sensitivity": {"acceptance_vs_bound_straddles": straddles},
        "supplementary_post_hoc": supplementary,
        "extract": {"path": str(EXTRACT_PATH.relative_to(REPO)), "sha256": extract_sha, "bytes": len(extract_bytes),
                    "rows": len(rows), "committed": extract_committed},
    }
    RESULTS_PATH.write_text(json.dumps(results, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"counts": results["counts"]["all_in_scope"], "events": results["events"],
                      "conflict_groups": results["conflict_groups"], "fidelity_mismatches": len(fidelity_mismatches),
                      "extract": results["extract"]}, indent=1, default=str))


def _count(rows: list[dict], key: str) -> dict:
    out: dict[str, int] = defaultdict(int)
    for r in rows:
        out[r[key]] += 1
    return dict(out)


def _accn_of(observation, metrics) -> str:
    return observation.source_id.removeprefix("SEC-XBRL-FILING-") if observation.source_id else "?"


def _attribute(metrics, ids: tuple[str, ...], metric_id: str) -> dict:
    observations = [metrics.get(i) for i in ids]
    out = {"cross_filing": False, "cross_concept": False, "candidates": [], "differing_components": []}
    if metric_id == "NET_DEBT":
        component_maps = {}
        for o in observations:
            inputs = [metrics.get(i) for i in (o.derivation.input_observation_ids if o.derivation else ())]
            accn = _accn_of(inputs[0], metrics) if inputs else _accn_of(o, metrics)
            component_maps[o.observation_id] = {x.metric_id: x.reported_value for x in inputs}
            out["candidates"].append({"id": o.observation_id, "accn": accn, "category": o.category.value,
                                      "value": o.reported_value, "components": component_maps[o.observation_id]})
        for a in out["candidates"]:
            for b in out["candidates"]:
                if a["id"] < b["id"] and a["value"] != b["value"]:
                    if a["accn"] != b["accn"]:
                        out["cross_filing"] = True
                    names = sorted(set(a["components"]) | set(b["components"]))
                    out["differing_components"].append({
                        "pair": [a["accn"], b["accn"]],
                        "components": [n for n in names if a["components"].get(n) != b["components"].get(n)],
                    })
        return out
    for o in observations:
        concept = next((c for _, c in REVENUE_CONCEPTS if f"-{c}-" in o.observation_id), None) or "diluted"
        out["candidates"].append({"id": o.observation_id, "accn": _accn_of(o, metrics), "concept": concept,
                                  "value": o.reported_value})
    for a in out["candidates"]:
        for b in out["candidates"]:
            if a["id"] < b["id"] and a["value"] != b["value"]:
                if a["accn"] != b["accn"]:
                    out["cross_filing"] = True
                elif a["concept"] != b["concept"]:
                    out["cross_concept"] = True
    return out


def _status(result) -> str:
    observation, reason, _note, _ids = result
    return "RESOLVED" if observation is not None else reason.value


def _replicate_snapshot(metrics, ticker: str, as_of: dt.datetime) -> dict:
    """ReverseDCFEngine's S0b-2 snapshot rule, using the engine's own resolution functions
    with the default metric ids (preregistration section 9)."""
    rev_latest = _latest_effective_at(metrics, "REVENUE", ticker, as_of)
    sh_latest = _latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of)
    anchor = max((d for d in (rev_latest, sh_latest) if d is not None), default=None)
    revenue = list(_resolve_latest_metric_fact(metrics, "REVENUE", ticker, as_of))
    shares = list(_resolve_latest_metric_fact(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of, require_positive=True))
    if anchor is not None:
        if rev_latest is not None and rev_latest != anchor:
            revenue = [None, _ResolutionReason.INCOHERENT_SNAPSHOT, "", revenue[3]]
        if sh_latest is not None and sh_latest != anchor:
            shares = [None, _ResolutionReason.INCOHERENT_SNAPSHOT, "", shares[3]]
    debt_categories = frozenset({MetricValueCategory.FACT, MetricValueCategory.DERIVED})
    if anchor is not None:
        net_debt = _resolve_metric_fact_at(metrics, "NET_DEBT", ticker, as_of, anchor, allowed_categories=debt_categories)
    else:
        net_debt = _resolve_latest_metric_fact(metrics, "NET_DEBT", ticker, as_of, allowed_categories=debt_categories)
    row = {"ticker": ticker, "as_of": as_of.isoformat(), "anchor": anchor.date().isoformat() if anchor else None,
           "revenue_latest": rev_latest.date().isoformat() if rev_latest else None,
           "diluted_latest": sh_latest.date().isoformat() if sh_latest else None}
    statuses = {}
    for name, metric_id, result in (("revenue", "REVENUE", revenue), ("diluted_shares", "DILUTED_SHARES_OUTSTANDING", shares),
                                    ("net_debt", "NET_DEBT", net_debt)):
        status = _status(result)
        statuses[name] = status
        row[f"{name}_status"] = status
        row[f"{name}_candidate_ids"] = list(result[3])
        if status == "VALUE_CONFLICT":
            row[f"{name}_attribution"] = _attribute(metrics, tuple(result[3]), metric_id)
    row["any_conflict"] = any(s in ("VALUE_CONFLICT", "BASIS_CONFLICT") for s in statuses.values())
    row["any_failure"] = any(s != "RESOLVED" for s in statuses.values())
    return row


def _evaluate_status(documents, chunks, metrics, ticker: str, as_of: dt.datetime) -> str:
    """Fidelity check: the real ReverseDCFEngine.evaluate on the same repositories with a fixed price
    override. Only whether and how it blocks is recorded; a solver outcome is reported as NOT_BLOCKED
    and no implied value is kept."""
    engine = ReverseDCFEngine(
        metric_observations=metrics, prices=InMemoryPriceObservationRepository(documents, chunks),
        data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
        methodology_version="methodology_v2.4", run_id=f"S0B3-INCIDENCE-{ticker}-{as_of:%Y%m%d}",
    )
    assumptions = ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
        forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
        market_price_override=100.0,
    )
    try:
        gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=assumptions)
    except Exception as exc:  # recorded as a fidelity mismatch, never hidden
        return f"RAISED:{type(exc).__name__}"
    if gap.gap_status in (GapStatus.CONFLICTING_EVIDENCE, GapStatus.INSUFFICIENT_EVIDENCE):
        return gap.gap_status.value
    return "NOT_BLOCKED"


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "selftest":
        selftest()
    elif command == "fetch":
        selftest()
        fetch()
    elif command == "analyze":
        selftest()
        analyze()
    else:
        raise SystemExit(__doc__)
