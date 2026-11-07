"""NET pilot, R0/R1: fetch the NET daily price series and apply rule M-1.

Implements `R0_PREREGISTRATION.md` §1-§3 exactly. Diagnostic tooling only:
no production module is imported, nothing is written to a canonical store,
and no `PriceObservation` is created.

Usage (run with `python3 -I`, from the repository root):

    python3 -I diagnostics/net_pilot/price_event.py fetch
    python3 -I diagnostics/net_pilot/price_event.py event

`fetch` saves the raw response bytes under git-ignored `data/net_pilot/` and
writes the committed manifest. `event` verifies the raw bytes against the
manifest and writes `r1_event.json`. `event` is deterministic: rerunning it
on the same raw bytes reproduces the same output byte for byte.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import urllib.error
import urllib.request
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RAW_DIR = REPO / "data" / "net_pilot" / "raw" / "prices"
MANIFEST = HERE / "manifest_prices.json"
EVENT_OUT = HERE / "r1_event.json"

TICKER = "NET"
PERIOD1 = int(dt.datetime(2019, 9, 1, tzinfo=dt.timezone.utc).timestamp())
PERIOD2 = int(dt.datetime(2026, 11, 7, tzinfo=dt.timezone.utc).timestamp())
URL = (
    f"https://query1.finance.yahoo.com/v8/finance/chart/{TICKER}"
    f"?period1={PERIOD1}&period2={PERIOD2}&interval=1d&events=split%7Cdiv"
)
USER_AGENT = "Mozilla/5.0"  # the shipped producer's header, unchanged
NY = ZoneInfo("America/New_York")
WINDOW_DAYS = 365
RULE_ID = "NET_PILOT_M1"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    fetched_at = dt.datetime.now(dt.timezone.utc)
    req = urllib.request.Request(URL, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            status = resp.status
            body = resp.read()
    except urllib.error.HTTPError as exc:
        status = exc.code
        body = exc.read()
    name = f"{TICKER}_chart_{PERIOD1}_{PERIOD2}_{fetched_at.strftime('%Y%m%dT%H%M%SZ')}.json"
    (RAW_DIR / name).write_bytes(body)
    entries = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else []
    entries.append(
        {
            "url": URL,
            "user_agent": USER_AGENT,
            "fetched_at_utc": fetched_at.isoformat(),
            "http_status": status,
            "local_file": f"data/net_pilot/raw/prices/{name}",
            "bytes": len(body),
            "sha256": _sha256(body),
        }
    )
    MANIFEST.write_text(json.dumps(entries, indent=2) + "\n")
    print(f"HTTP {status}; {len(body)} bytes; sha256 {_sha256(body)}; {name}")


def _load_verified() -> tuple[dict, dict]:
    entries = json.loads(MANIFEST.read_text())
    ok = [e for e in entries if e["http_status"] == 200]
    if len(ok) != 1:
        raise SystemExit(f"expected exactly one HTTP 200 manifest entry, found {len(ok)}")
    entry = ok[0]
    body = (REPO / entry["local_file"]).read_bytes()
    if len(body) != entry["bytes"] or _sha256(body) != entry["sha256"]:
        raise SystemExit("raw price file does not match its manifest entry")
    return entry, json.loads(body.decode("utf-8"), parse_float=Decimal)


def _frac(x: Fraction) -> str:
    return f"{x.numerator}/{x.denominator}"


def _pct2(x: Fraction) -> str:
    """x as a percentage, rounded half-even to 2 dp from the exact value."""
    hundredths = x * 10000
    q, r = divmod(hundredths.numerator, hundredths.denominator)
    twice = 2 * r
    if twice > hundredths.denominator or (twice == hundredths.denominator and q % 2):
        q += 1
    sign = "-" if q < 0 else ""
    q = abs(q)
    return f"{sign}{q // 100}.{q % 100:02d}"


def _iso(d: dt.date) -> str:
    return d.isoformat()


def rule_m1(window: list[tuple[dt.date, Decimal]]) -> tuple[Fraction, dt.date, Decimal, dt.date, Decimal]:
    """Rule M-1 (R0 §2): the maximum (close_i - close_j) / close_i over
    sessions i < j, compared exactly. Strict comparisons keep the earliest
    peak, then the earliest trough. A result <= 0 means no decline."""
    if len(window) < 2:
        raise SystemExit("rule M-1 needs at least two sessions")
    best = None
    peak_day, peak_close = window[0]
    for day, close in window[1:]:
        # Convert each close first: a Decimal subtraction would round in the
        # ambient 28-digit context.
        decline = (Fraction(peak_close) - Fraction(close)) / Fraction(peak_close)
        if best is None or decline > best[0]:
            best = (decline, peak_day, peak_close, day, close)
        if close > peak_close:
            peak_day, peak_close = day, close
    return best


def event() -> None:
    entry, payload = _load_verified()
    result = payload["chart"]["result"][0]
    fetch_date_ny = dt.datetime.fromisoformat(entry["fetched_at_utc"]).astimezone(NY).date()
    timestamps = result.get("timestamp") or []
    closes = result["indicators"]["quote"][0].get("close") or []

    sessions: list[tuple[dt.date, Decimal]] = []
    seen: set[dt.date] = set()
    for i, ts in enumerate(timestamps):
        if i >= len(closes) or closes[i] is None:
            continue
        day = dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).astimezone(NY).date()
        if day >= fetch_date_ny:
            continue  # completed sessions only (R0 §1)
        if day in seen:
            raise SystemExit(f"duplicate session date {day}")
        seen.add(day)
        sessions.append((day, Decimal(closes[i])))
    sessions.sort()
    if not sessions:
        raise SystemExit("no completed sessions in the response")

    last_day, last_close = sessions[-1]
    window_start = last_day - dt.timedelta(days=WINDOW_DAYS)
    window = [(d, c) for d, c in sessions if d >= window_start]

    decline, p_day, p_close, q_day, q_close = rule_m1(window)

    t_local = dt.datetime.combine(p_day, dt.time(16, 0), tzinfo=NY)
    q_end_local = dt.datetime.combine(q_day, dt.time(16, 0), tzinfo=NY)
    high_day, high_close = max(sessions, key=lambda s: (s[1], -s[0].toordinal()))

    events = result.get("events") or {}
    splits = [
        {"date_ny": _iso(dt.datetime.fromtimestamp(int(v["date"]), tz=dt.timezone.utc).astimezone(NY).date()),
         "numerator": str(v.get("numerator")), "denominator": str(v.get("denominator"))}
        for v in sorted((events.get("splits") or {}).values(), key=lambda v: int(v["date"]))
    ]
    dividends = [
        {"date_ny": _iso(dt.datetime.fromtimestamp(int(v["date"]), tz=dt.timezone.utc).astimezone(NY).date()),
         "amount": str(v.get("amount"))}
        for v in sorted((events.get("dividends") or {}).values(), key=lambda v: int(v["date"]))
    ]

    out = {
        "rule_id": RULE_ID,
        "preregistration": "diagnostics/net_pilot/R0_PREREGISTRATION.md",
        "price_source": {
            "url": entry["url"],
            "sha256": entry["sha256"],
            "fetched_at_utc": entry["fetched_at_utc"],
            "basis": "provider close (split-adjusted); see splits",
            "currency": result.get("meta", {}).get("currency"),
            "exchange": result.get("meta", {}).get("fullExchangeName"),
            "instrument_type": result.get("meta", {}).get("instrumentType"),
        },
        "series": {
            "first_session": _iso(sessions[0][0]),
            "last_completed_session_L": _iso(last_day),
            "completed_sessions": len(sessions),
            "fetch_date_america_new_york": _iso(fetch_date_ny),
        },
        "window": {"start": _iso(window_start), "end": _iso(last_day), "sessions": len(window)},
        "movement": {
            "peak_P": {"date": _iso(p_day), "close": str(p_close)},
            "trough_Q": {"date": _iso(q_day), "close": str(q_close)},
            "decline_D_exact_fraction": _frac(decline),
            "decline_D_percent_rounded_2dp": _pct2(decline),
            "calendar_days_P_to_Q": (q_day - p_day).days,
        },
        "cutoff": {
            "T_america_new_york": t_local.isoformat(),
            "T_utc": t_local.astimezone(dt.timezone.utc).isoformat(),
            "during_window_end_utc": q_end_local.astimezone(dt.timezone.utc).isoformat(),
            "early_close_check": "not performed (R0 §3: no holiday calendar)",
        },
        "disclosure": {
            "L_close": str(last_close),
            "change_Q_to_L_exact_fraction": _frac((Fraction(last_close) - Fraction(q_close)) / Fraction(q_close)),
            "series_highest_close": {"date": _iso(high_day), "close": str(high_close)},
            "splits_reported": splits,
            "dividends_reported": dividends,
        },
    }
    EVENT_OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out["movement"], indent=2))
    print(json.dumps(out["cutoff"], indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in {"fetch", "event"}:
        raise SystemExit(__doc__)
    {"fetch": fetch, "event": event}[sys.argv[1]]()
