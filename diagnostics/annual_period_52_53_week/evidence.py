"""Annual-period recognition in 52/53-week fiscal calendars -- read-only evidence for the RFC
docs/METHOD_CHANGE_RFC_ANNUAL_PERIOD_RECOGNITION_52_53_WEEK.md.

NEW FOLLOW-UP ANALYSIS. Not part of the S0b-3 incidence measurement (PR #24): that measurement's
preregistration, outputs and hashes are read, never modified. This is not production code: nothing
under src/ imports it, and no production module, schema, persisted observation, valuation behaviour
or frozen evaluation artifact changes. Candidate classification rules are applied by temporarily
replacing `market_data._classify_duration_kind` inside this process only; the engine replication runs
on fresh in-memory repositories discarded at exit.

Usage (from the repository root):
    PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/evidence.py fetch-text
    PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/evidence.py analyze

Point-in-time semantics: every fact and filing is read through RESEARCH_AS_OF with the conservative
availability bound of the S0b-3 measurement (23:59:59 at UTC-05:00 on the EDGAR filing date).
OPERATIONAL_REPLAY_AS_OF is not used.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import html
import json
import re
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "diagnostics" / "s0b3_restatement_incidence"))

import measure as s0b3  # noqa: E402  (read-only reuse of the #24 measurement's helpers)

from investment_engine.expectations import (  # noqa: E402
    GapStatus, InMemoryExpectationsGapRepository, ReverseDCFAssumptions, ReverseDCFEngine, TargetVariable,
)
from investment_engine.point_in_time import market_data  # noqa: E402
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository  # noqa: E402
from investment_engine.point_in_time.documents import (  # noqa: E402
    InMemorySourceChunkRepository, InMemorySourceDocumentRepository,
)
from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository  # noqa: E402
from investment_engine.repricing.prices import InMemoryPriceObservationRepository  # noqa: E402

S0B3_MANIFEST = REPO / "diagnostics" / "s0b3_restatement_incidence" / "fetch_manifest.json"
TEXT_RAW = REPO / "data" / "annual_period_52_53_week" / "raw"
TEXT_MANIFEST = HERE / "text_manifest.json"
EVIDENCE_PATH = HERE / "evidence.json"
FOCUS = ("AAPL", "HD", "JNJ")
DURATION_CONCEPTS = (
    "us-gaap:Revenues", "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
    "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",
)
# Representative fiscal years: the most recent 53-week and 52-week years of each issuer whose own
# 10-K falls inside the fetched submissions window (2021 onward).
REPRESENTATIVE = {
    "AAPL": ("0000320193-23-000106", "0000320193-24-000123"),
    "HD": ("0000354950-25-000085", "0000354950-24-000062"),
    "JNJ": ("0000200406-21-000008", "0000200406-25-000038"),
}
TEXT_PATTERNS = (
    r"(?:52|53|fifty[- ]two|fifty[- ]three)[- ]week",
    r"52[- ]or[- ]53",
    r"fiscal year (?:ends|ended|end) on the",
    r"[Ff]or the fiscal year ended",
)


# --- candidate annual rules (elapsed days = end - start) ---
def _kind(start: str, end: str, annual) -> str:
    days = (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days
    if days in market_data._QUARTER_DAYS:
        return "QUARTER"
    if days in market_data._YTD_HALF_DAYS:
        return "YTD_HALF"
    if days in market_data._YTD_THREE_QUARTER_DAYS:
        return "YTD_THREE_QUARTER"
    if annual(days):
        return "ANNUAL"
    return "OTHER"


RULES = {
    "R0_CURRENT_364_366": lambda d: d in market_data._ANNUAL_DAYS,
    "R1_PROPOSED_ADD_363_AND_370": lambda d: d in market_data._ANNUAL_DAYS or d in (363, 370),
    "R1A_ADD_363_ONLY": lambda d: d in market_data._ANNUAL_DAYS or d == 363,
    "R2_RANGE_363_370": lambda d: 363 <= d <= 370,
}


@contextlib.contextmanager
def classification_rule(name: str):
    original = market_data._classify_duration_kind
    market_data._classify_duration_kind = lambda s, e: _kind(s, e, RULES[name])
    try:
        yield
    finally:
        market_data._classify_duration_kind = original


def _load_s0b3():
    manifest = json.loads(S0B3_MANIFEST.read_text())
    for entry in manifest["entries"]:
        if entry["local_path"]:
            raw = (REPO / entry["local_path"]).read_bytes()
            if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
                raise SystemExit(f"#24 raw file does not match its manifest: {entry['local_path']}")
    submissions = defaultdict(dict)
    for entry in manifest["entries"]:
        if entry["kind"] in ("submissions", "submissions_page") and entry["local_path"]:
            data = json.loads((REPO / entry["local_path"]).read_bytes())
            table = data["filings"]["recent"] if entry["kind"] == "submissions" else data
            keys = ("accessionNumber", "form", "filingDate", "reportDate", "acceptanceDateTime", "primaryDocument")
            for row in zip(*(table.get(k, [""] * len(table["accessionNumber"])) for k in keys)):
                rec = dict(zip(keys, row))
                submissions[entry["ticker"]][rec.pop("accessionNumber")] = rec
    return manifest, submissions


# =============================================================================
# fetch-text: narrowly targeted filing text for the representative 10-Ks
# =============================================================================

def fetch_text() -> None:
    _, submissions = _load_s0b3()
    started = dt.datetime.now(dt.timezone.utc)
    run_dir = TEXT_RAW / started.strftime("%Y%m%dT%H%M%SZ")
    entries = []
    for ticker, accns in REPRESENTATIVE.items():
        cik = s0b3.SAMPLE[ticker]
        for accn in accns:
            rec = submissions[ticker][accn]
            url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/{rec['primaryDocument']}"
            req = urllib.request.Request(url, headers={"User-Agent": market_data.SEC_USER_AGENT})
            retrieved_at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            with urllib.request.urlopen(req, timeout=60) as resp:
                body, status = resp.read(), resp.status
            time.sleep(0.25)
            path = run_dir / f"{ticker}_{accn}_{rec['primaryDocument']}"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
            entries.append({"ticker": ticker, "cik": cik, "accn": accn, "url": url, "retrieved_at": retrieved_at,
                            "http_status": status, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                            "local_path": str(path.relative_to(REPO))})
            print(status, ticker, accn, len(body))
    TEXT_MANIFEST.write_text(json.dumps({"user_agent": market_data.SEC_USER_AGENT, "entries": entries},
                                        indent=1, sort_keys=True) + "\n")


def _visible_text(raw: bytes) -> str:
    text = raw.decode("utf-8", errors="replace")
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text)
    text = re.sub(r"(?is)<ix:header>.*?</ix:header>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _snippets(text: str) -> list[dict]:
    found = []
    for pattern in TEXT_PATTERNS:
        for m in re.finditer(pattern, text):
            lo, hi = max(0, m.start() - 160), min(len(text), m.end() + 200)
            found.append({"pattern": pattern, "offset": m.start(), "snippet": text[lo:hi]})
    found.sort(key=lambda s: s["offset"])
    dedup, last = [], -10_000
    for s in found:
        if s["offset"] - last > 120:
            dedup.append(s)
            last = s["offset"]
    return dedup[:12]


# =============================================================================
# analyze
# =============================================================================

def analyze() -> None:
    manifest, submissions = _load_s0b3()
    responses = defaultdict(dict)
    for entry in manifest["entries"]:
        if entry["kind"] == "companyconcept":
            tax, con = entry["concept"].split(":")
            responses[entry["ticker"]][(tax, con)] = (
                json.loads((REPO / entry["local_path"]).read_bytes()) if entry["local_path"] else None)

    def bound_for(ticker: str, accn: str, filed: str):
        rec = submissions[ticker].get(accn) or {}
        dates = [d for d in (rec.get("filingDate"), filed) if d]
        return s0b3.availability_bound(max(dates)) if dates else None

    # (1) Span census of annual-like durations (all 13 DEVELOPMENT issuers), and fiscal-year chains.
    census = {}
    chains = {}
    for ticker in sorted(s0b3.SAMPLE):
        spans = Counter()
        periods = set()
        for concept in DURATION_CONCEPTS:
            response = responses[ticker].get(tuple(concept.split(":")))
            for facts in (response or {}).get("units", {}).values():
                for f in facts:
                    if f.get("start"):
                        days = (dt.date.fromisoformat(f["end"]) - dt.date.fromisoformat(f["start"])).days
                        if 350 <= days <= 380:
                            spans[days] += 1
                            periods.add((f["start"], f["end"], days))
        census[ticker] = {str(k): v for k, v in sorted(spans.items())}
        ordered = sorted(periods)
        breaks = [f"{a[1]} -> {b[0]}" for a, b in zip(ordered, ordered[1:])
                  if dt.date.fromisoformat(b[0]) - dt.date.fromisoformat(a[1]) != dt.timedelta(days=1)]
        chains[ticker] = {"annual_like_periods": len(ordered), "chain_breaks": breaks}

    # (2) Representative fiscal years with filing metadata and text evidence.
    text_manifest = json.loads(TEXT_MANIFEST.read_text()) if TEXT_MANIFEST.exists() else {"entries": []}
    text_by_accn = {}
    for entry in text_manifest["entries"]:
        raw = (REPO / entry["local_path"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise SystemExit(f"text file does not match its manifest: {entry['local_path']}")
        visible = _visible_text(raw)
        text_by_accn[entry["accn"]] = {"url": entry["url"], "sha256": entry["sha256"],
                                       "visible_text_sha256": hashlib.sha256(visible.encode()).hexdigest(),
                                       "snippets": _snippets(visible)}
    representative = []
    for ticker, accns in REPRESENTATIVE.items():
        for accn in accns:
            rec = submissions[ticker][accn]
            facts = []
            for concept in DURATION_CONCEPTS:
                response = responses[ticker].get(tuple(concept.split(":")))
                for unit, unit_facts in (response or {}).get("units", {}).items():
                    for f in unit_facts:
                        if f["accn"] == accn and f.get("start") and f["end"] == rec["reportDate"]:
                            days = (dt.date.fromisoformat(f["end"]) - dt.date.fromisoformat(f["start"])).days
                            if days > 300:
                                facts.append({"concept": concept, "unit": unit, "start": f["start"], "end": f["end"],
                                              "value": f["val"], "fy": f.get("fy"), "fp": f.get("fp"),
                                              "frame": f.get("frame"), "elapsed_days": days,
                                              "inclusive_days": days + 1, "weeks": (days + 1) / 7})
            representative.append({
                "ticker": ticker, "accn": accn, "form": rec["form"], "filingDate": rec["filingDate"],
                "reportDate": rec["reportDate"], "acceptanceDateTime_utc": rec["acceptanceDateTime"],
                "availability_bound": bound_for(ticker, accn, rec["filingDate"]).isoformat(),
                "annual_facts": facts, "text": text_by_accn.get(accn),
            })

    # (3) Counterfactual classification and engine replication per candidate rule.
    accepted = {}
    for ticker in s0b3.SAMPLE:
        acc = {}
        for (tax, con), response in responses[ticker].items():
            for facts in (response or {}).get("units", {}).values():
                for f in facts:
                    b = bound_for(ticker, f["accn"], f.get("filed"))
                    if b is not None and b <= s0b3.CUTOFF:
                        acc[f["accn"]] = b
        accepted[ticker] = acc
    by_rule = {}
    for rule in RULES:
        kinds = Counter()
        newly_annual = Counter()
        rows = []
        ttm = Counter()
        ttm_spans = Counter()
        annual_conflicts = []
        net_debt_skips = {}
        with classification_rule(rule):
            for ticker, cik in sorted(s0b3.SAMPLE.items()):
                for concept in DURATION_CONCEPTS:
                    response = responses[ticker].get(tuple(concept.split(":")))
                    for facts in (response or {}).get("units", {}).values():
                        for f in facts:
                            if f.get("start"):
                                k = market_data._classify_duration_kind(f["start"], f["end"])
                                kinds[(concept.split(":")[1], k)] += 1
                                if k == "ANNUAL" and _kind(f["start"], f["end"], RULES["R0_CURRENT_364_366"]) != "ANNUAL":
                                    days = (dt.date.fromisoformat(f["end"]) - dt.date.fromisoformat(f["start"])).days
                                    newly_annual[f"{ticker}:{days}"] += 1
                docs = InMemorySourceDocumentRepository()
                chunks = InMemorySourceChunkRepository(docs)
                metrics = InMemoryMetricObservationRepository(docs, chunks)
                result = market_data.metric_observations_from_xbrl_facts(
                    company_id=ticker, cik=cik, concept_responses={p: responses[ticker].get(p) for p in s0b3.CONCEPTS},
                    filing_accepted_at=accepted[ticker], documents=docs, metric_observations=metrics,
                    run_id="ANNUAL-52-53-FOLLOWUP", methodology_version="methodology_v2.4",
                    ingested_at=dt.datetime(2026, 10, 12, tzinfo=dt.timezone.utc),
                    recorded_at=dt.datetime(2026, 10, 12, tzinfo=dt.timezone.utc),
                )
                for o in result.observations:
                    if o.metric_id == "REVENUE_TTM":
                        ttm[ticker] += 1
                        periods = re.findall(r"\[(\d{4}-\d{2}-\d{2})\.\.(\d{4}-\d{2}-\d{2})\]", o.derivation.formula)
                        incl = [(dt.date.fromisoformat(e) - dt.date.fromisoformat(s)).days + 1 for s, e in periods]
                        if len(incl) == 3:
                            ttm_spans[f"{ticker}:{incl[0] - incl[1] + incl[2]}d"] += 1
                # annual groups with differing values among the engine's annual observations
                for metric_id in ("REVENUE", "DILUTED_SHARES_OUTSTANDING"):
                    visible = metrics.research_as_of(metric_id, ticker, s0b3.CUTOFF)
                    by_end = defaultdict(set)
                    for o in visible:
                        by_end[o.effective_at.date().isoformat()].add(o.reported_value)
                    for end, values in sorted(by_end.items()):
                        if len(values) > 1:
                            annual_conflicts.append({"ticker": ticker, "metric_id": metric_id, "end": end,
                                                     "values": sorted(values)})
                if ticker in FOCUS:
                    anchor_at_cutoff = s0b3._replicate_snapshot(metrics, ticker, s0b3.CUTOFF)["anchor"]
                    net_debt_skips[ticker] = {"anchor_at_cutoff": anchor_at_cutoff, "reasons": [
                        s for s in result.skipped
                        if s.startswith("NET_DEBT") and anchor_at_cutoff and f"'{anchor_at_cutoff}'" in s][:4]}
                for as_of in s0b3.GRID:
                    row = s0b3._replicate_snapshot(metrics, ticker, as_of)
                    row["evaluate"], row["interim_freshness"] = _evaluate(docs, chunks, metrics, ticker, as_of)
                    rows.append({k: row[k] for k in (
                        "ticker", "as_of", "anchor", "revenue_status", "diluted_shares_status", "net_debt_status",
                        "evaluate", "interim_freshness")})
        by_rule[rule] = {
            "classification_counts": {f"{c}:{k}": n for (c, k), n in sorted(kinds.items())},
            "newly_annual_vs_R0": dict(sorted(newly_annual.items())),
            "ttm_constructed_by_issuer": dict(sorted(ttm.items())),
            "ttm_inclusive_span_by_issuer": dict(sorted(ttm_spans.items())),
            "engine_visible_annual_conflicts_at_cutoff": annual_conflicts,
            "snapshot_rows": rows,
            "focus_net_debt_skip_reasons_at_cutoff_anchor": net_debt_skips,
            "evaluate_status_counts": dict(Counter(r["evaluate"] for r in rows)),
            "anchor_present_count": sum(r["anchor"] is not None for r in rows),
        }
    # Quarter/YTD classification must be identical under every rule.
    base = by_rule["R0_CURRENT_364_366"]["classification_counts"]
    non_annual_equal = {
        rule: {k: v for k, v in d["classification_counts"].items() if not k.endswith((":ANNUAL", ":OTHER"))}
        == {k: v for k, v in base.items() if not k.endswith((":ANNUAL", ":OTHER"))}
        for rule, d in by_rule.items()
    }
    evidence = {
        "label": "NEW FOLLOW-UP ANALYSIS; the S0b-3 measurement (#24) outputs are read, not modified.",
        "source": {"s0b3_manifest": str(S0B3_MANIFEST.relative_to(REPO)),
                   "s0b3_manifest_sha256": hashlib.sha256(S0B3_MANIFEST.read_bytes()).hexdigest(),
                   "text_manifest": str(TEXT_MANIFEST.relative_to(REPO))},
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "cutoff": s0b3.CUTOFF.isoformat(), "grid": [t.isoformat() for t in s0b3.GRID],
        "annual_like_span_census": census, "fiscal_year_chains": chains,
        "representative_fiscal_years": representative,
        "quarter_ytd_classification_unchanged": non_annual_equal,
        "by_rule": by_rule,
    }
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=1, sort_keys=True, default=str) + "\n")
    summary = {r: {k: d[k] for k in ("newly_annual_vs_R0", "ttm_constructed_by_issuer", "ttm_inclusive_span_by_issuer",
                                     "evaluate_status_counts", "anchor_present_count")}
               | {"annual_conflicts": len(d["engine_visible_annual_conflicts_at_cutoff"])}
               for r, d in by_rule.items()}
    print(json.dumps({"census": census, "chains": chains, "quarter_ytd_unchanged": non_annual_equal,
                      "by_rule": summary}, indent=1, default=str))


def _evaluate(documents, chunks, metrics, ticker, as_of):
    engine = ReverseDCFEngine(
        metric_observations=metrics, prices=InMemoryPriceObservationRepository(documents, chunks),
        data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
        methodology_version="methodology_v2.4", run_id=f"ANNUAL-52-53-{ticker}-{as_of:%Y%m%d}",
    )
    assumptions = ReverseDCFAssumptions(
        target_variable=TargetVariable.REVENUE_GROWTH, lower_bound=-0.5, upper_bound=1.0, discount_rate=0.10,
        forecast_years=5, fixed_revenue_growth=0.0, fixed_fcf_margin=0.20, fixed_terminal_growth=0.03,
        market_price_override=100.0,
    )
    gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=assumptions)
    status = gap.gap_status.value if gap.gap_status in (GapStatus.CONFLICTING_EVIDENCE, GapStatus.INSUFFICIENT_EVIDENCE) \
        else "NOT_BLOCKED"
    provenance = gap.interim_freshness_provenance
    return status, (provenance.outcome.value if provenance is not None else None)


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "fetch-text":
        fetch_text()
    elif command == "analyze":
        analyze()
    else:
        raise SystemExit(__doc__)
