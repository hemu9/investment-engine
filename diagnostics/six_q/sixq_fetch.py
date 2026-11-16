"""SQ-1 data collection (rules B-1 to B-5). Network access; run once, in order:

    python3 -I diagnostics/six_q/sixq_fetch.py tickers   # SEC company_tickers.json (1 request)
    python3 -I diagnostics/six_q/sixq_fetch.py sec       # submissions + companyfacts per eligible ticker
    python3 -I diagnostics/six_q/sixq_fetch.py cpi       # FRED CPIAUCSL (1 request)
    python3 -I diagnostics/six_q/sixq_fetch.py prices    # Yahoo last close, only for companies passing A-2/A-3

The four Corpus V2 evaluation-draw tickers and the eleven financial firms are never requested
(universe.json "excluded_before_any_fetch"); _get refuses any URL that names them.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sixq  # noqa: E402

RAW = sixq.REPO / "data" / "six_q" / "raw"
SEC_UA = "investment-engine research she.i.engine@gmail.com"  # owner-supplied contact (2026-11-07), as in the NET pilot
YAHOO_UA = "Mozilla/5.0"  # the shipped producer's header
CAPS = {"sec": 300, "yahoo": 150, "fred": 2, "bls": 2}  # bls: amendment AM-2
# Project-wide caps for the scripts in current use (owner raised SEC from 2,400 to 3,000 on 2026-11-16). Older study
# scripts keep the cap they ran under; a rerun of one should switch to PROJECT_CAPS first.
PROJECT_CAPS = {"sec": 3000, "yahoo": 1300}
SPACING = {"sec": 0.25, "yahoo": 0.5, "fred": 0.5, "bls": 1.0}


PRIV_MANIFEST = Path.home() / "investment-engine-private" / "manifest.json"


def _count(source: str) -> int:
    """FX-3 D30: requests in the tracked manifest plus the weekly check's private log, so every cap check sees both."""
    priv = json.loads(PRIV_MANIFEST.read_text()) if PRIV_MANIFEST.exists() else []
    return sum(1 for e in sixq.manifest() if e["source"] == source) + sum(1 for e in priv if e["source"] == source)


def _forbidden(url: str, cik_of_excluded: set[int]) -> bool:
    ex = set(sixq.excluded())
    if any(f"/chart/{t}?" in url for t in ex):
        return True
    return any(f"CIK{c:010d}" in url for c in cik_of_excluded)


def _get(source: str, url: str, local_name: str, purpose: str, ua: str, cik_of_excluded: set[int],
         data: bytes | None = None) -> bytes | None:
    if _forbidden(url, cik_of_excluded):
        raise SystemExit(f"refusing an excluded company: {url}")
    if _count(source) >= CAPS[source]:
        raise SystemExit(f"{source} request cap {CAPS[source]} reached; refusing {url}")
    time.sleep(SPACING[source])
    at = dt.datetime.now(dt.timezone.utc)
    headers = {"User-Agent": ua, "Accept-Encoding": "identity"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            status, body = resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        status, body = exc.code, exc.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:  # amendment AM-1: record failed attempts
        status, body = 0, f"{type(exc).__name__}: {exc}".encode()
    path = RAW / local_name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    entries = sixq.manifest()
    entries.append({"n": len(entries) + 1, "source": source, "purpose": purpose, "url": url,
                    "fetched_at_utc": at.isoformat(), "http_status": status,
                    "local_file": str(path.relative_to(sixq.REPO)), "bytes": len(body),
                    "sha256": hashlib.sha256(body).hexdigest()})
    sixq.MANIFEST.write_text(json.dumps(entries, indent=1) + "\n")
    print(f"[{source} {_count(source)}/{CAPS[source]}] HTTP {status} {len(body):>10} B  {purpose}")
    return body if status == 200 else None


def _excluded_ciks() -> set[int]:
    f = "data/six_q/raw/sec/company_tickers.json"
    if not sixq.has_file(f):
        return set()
    cmap = sixq.cik_map(json.loads(sixq.load_verified(f)))
    return {cmap[t] for t in sixq.excluded() if t in cmap}


def tickers() -> None:
    _get("sec", "https://www.sec.gov/files/company_tickers.json", "sec/company_tickers.json", "SEC company_tickers.json", SEC_UA, set())


def sec() -> None:
    cmap = sixq.cik_map(json.loads(sixq.load_verified("data/six_q/raw/sec/company_tickers.json")))
    exc = _excluded_ciks()
    for t in sixq.eligible_tickers():
        cik = cmap.get(t.upper())
        if cik is None or cik in exc:
            continue
        for kind, url in (("submissions", f"https://data.sec.gov/submissions/CIK{cik:010d}.json"),
                          ("companyfacts", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")):
            local = f"sec/{kind}/CIK{cik:010d}.json"
            if not sixq.has_file(f"data/six_q/raw/{local}"):
                _get("sec", url, local, f"{kind} {t}", SEC_UA, exc)


def cpi() -> None:
    _get("fred", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL", "fred/CPIAUCSL.csv", "FRED CPIAUCSL", "Mozilla/5.0", set())


def bls() -> None:
    """Amendment AM-2: CPI-U, all items, seasonally adjusted (BLS CUSR0000SA0; FRED republishes it as CPIAUCSL)."""
    body = json.dumps({"seriesid": ["CUSR0000SA0"], "startyear": "2015", "endyear": "2015"}).encode()
    _get("bls", "https://api.bls.gov/publicAPI/v1/timeseries/data/", "bls/CUSR0000SA0_2015.json", "BLS CPI-U SA 2015",
         SEC_UA, set(), data=body)
    _get("bls", "https://api.bls.gov/publicAPI/v1/timeseries/data/CUSR0000SA0", "bls/CUSR0000SA0_latest.json",
         "BLS CPI-U SA latest", SEC_UA, set())


def prices() -> None:
    cmap = sixq.cik_map(json.loads(sixq.load_verified("data/six_q/raw/sec/company_tickers.json")))
    run_date = sixq.fetched_at("data/six_q/raw/sec/company_tickers.json").date()
    exc = _excluded_ciks()
    now = dt.datetime.now(dt.timezone.utc)
    p1, p2 = int((now - dt.timedelta(days=15)).timestamp()), int(now.timestamp())
    for t in sixq.eligible_tickers():
        cik = cmap.get(t.upper())
        if cik is None:
            continue
        sf, cff = f"data/six_q/raw/sec/submissions/CIK{cik:010d}.json", f"data/six_q/raw/sec/companyfacts/CIK{cik:010d}.json"
        if not (sixq.has_file(sf) and sixq.has_file(cff)):
            continue
        ok, _, _ = sixq.accounting_gate(json.loads(sixq.load_verified(sf)), json.loads(sixq.load_verified(cff)), run_date)
        if ok and not sixq.has_file(f"data/six_q/raw/prices/{t}.json"):
            _get("yahoo", f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d",
                 f"prices/{t}.json", f"price {t}", YAHOO_UA, exc)


if __name__ == "__main__":
    {"tickers": tickers, "sec": sec, "cpi": cpi, "bls": bls, "prices": prices}[sys.argv[1]]()
