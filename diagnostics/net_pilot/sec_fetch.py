"""NET pilot, NET-1: bounded SEC EDGAR collection for Cloudflare (CIK 1477333).

Authority: DR-2 (Phase 0 brief §5 and §10). The owner supplied the SEC
User-Agent contact explicitly on 2026-11-07 UTC. Diagnostic tooling only:
no production module is imported, and nothing is written to a canonical store.

Usage (from the repository root, with `python3 -I`):

    python3 -I diagnostics/net_pilot/sec_fetch.py index   # submissions + companyfacts
    python3 -I diagnostics/net_pilot/sec_fetch.py plan    # apply the selection rule (no network)
    python3 -I diagnostics/net_pilot/sec_fetch.py docs    # fetch the planned documents

Selection rule S-1, fixed before any document is fetched:
  * every 10-K and 10-K/A, with its primary document;
  * every 10-Q and 10-Q/A with reportDate >= 2024-01-01, with its primary document;
  * every 8-K or 8-K/A filed >= 2024-01-01 whose items include 2.02, with its filing
    index page and every exhibit the index types as EX-99.1.
Request cap: 60 in total, counting every request in every mode (CAP). Requests are
spaced at least 0.25 s apart, which is under SEC's stated 10 requests per second.
Raw bytes go to git-ignored data/net_pilot/raw/sec/. Every response, including
failures, is recorded in the committed manifest_sec.json.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html.parser
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RAW = REPO / "data" / "net_pilot" / "raw" / "sec"
MANIFEST = HERE / "manifest_sec.json"
PLAN = HERE / "sec_plan.json"

CIK = 1477333
USER_AGENT = "investment-engine research she.i.engine@gmail.com"  # owner-supplied, 2026-11-07
CAP = 60
SPACING_S = 0.25
SUBMISSIONS_URL = f"https://data.sec.gov/submissions/CIK{CIK:010d}.json"
COMPANYFACTS_URL = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK:010d}.json"
ARCHIVE = f"https://www.sec.gov/Archives/edgar/data/{CIK}"
QUARTERLY_FROM = "2024-01-01"
EIGHT_K_FROM = "2024-01-01"


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _manifest() -> list[dict]:
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else []


def _get(url: str, local_name: str, purpose: str) -> bytes | None:
    entries = _manifest()
    if len(entries) >= CAP:
        raise SystemExit(f"request cap {CAP} reached; refusing {url}")
    time.sleep(SPACING_S)
    fetched_at = dt.datetime.now(dt.timezone.utc)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            status, body = resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        status, body = exc.code, exc.read()
    path = RAW / local_name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    entries.append(
        {
            "n": len(entries) + 1,
            "purpose": purpose,
            "url": url,
            "fetched_at_utc": fetched_at.isoformat(),
            "http_status": status,
            "local_file": str(path.relative_to(REPO)),
            "bytes": len(body),
            "sha256": _sha(body),
        }
    )
    MANIFEST.write_text(json.dumps(entries, indent=2) + "\n")
    print(f"[{len(entries)}/{CAP}] HTTP {status} {len(body):>9} B  {purpose}")
    return body if status == 200 else None


def load_verified(local_file: str) -> bytes:
    """Return a raw file's bytes after checking them against the manifest."""
    for e in _manifest():
        if e["local_file"] == local_file and e["http_status"] == 200:
            body = (REPO / local_file).read_bytes()
            if len(body) != e["bytes"] or _sha(body) != e["sha256"]:
                raise SystemExit(f"{local_file} does not match its manifest entry")
            return body
    raise SystemExit(f"{local_file} has no HTTP 200 manifest entry")


def index() -> None:
    body = _get(SUBMISSIONS_URL, "submissions/CIK0001477333.json", "submissions index")
    if body is None:
        raise SystemExit("submissions index not retrieved")
    sub = json.loads(body)
    for f in sub.get("filings", {}).get("files", []):
        _get(f"https://data.sec.gov/submissions/{f['name']}", f"submissions/{f['name']}", "submissions page")
    _get(COMPANYFACTS_URL, "companyfacts/CIK0001477333.json", "companyfacts")


def filings() -> list[dict]:
    """Every filing row from the verified submissions index and its pages."""
    rows = []
    main = json.loads(load_verified("data/net_pilot/raw/sec/submissions/CIK0001477333.json"))
    blocks = [main["filings"]["recent"]]
    for f in main["filings"].get("files", []):
        blocks.append(json.loads(load_verified(f"data/net_pilot/raw/sec/submissions/{f['name']}")))
    for b in blocks:
        for i in range(len(b["accessionNumber"])):
            rows.append({k: b[k][i] for k in b if isinstance(b[k], list) and i < len(b[k])})
    return rows


def plan() -> None:
    selected = []
    for r in filings():
        form = r["form"]
        if form in ("10-K", "10-K/A"):
            selected.append((r, "PRIMARY"))
        elif form in ("10-Q", "10-Q/A") and r.get("reportDate", "") >= QUARTERLY_FROM:
            selected.append((r, "PRIMARY"))
        elif form in ("8-K", "8-K/A") and r["filingDate"] >= EIGHT_K_FROM and "2.02" in (r.get("items") or "").split(","):
            selected.append((r, "EARNINGS_8K"))
    selected.sort(key=lambda x: (x[0]["acceptanceDateTime"], x[0]["accessionNumber"]))
    out = [
        {
            "accessionNumber": r["accessionNumber"],
            "form": r["form"],
            "filingDate": r["filingDate"],
            "reportDate": r.get("reportDate"),
            "acceptanceDateTime": r["acceptanceDateTime"],
            "items": r.get("items"),
            "primaryDocument": r["primaryDocument"],
            "kind": kind,
        }
        for r, kind in selected
    ]
    PLAN.write_text(json.dumps(out, indent=2) + "\n")
    n_req = sum(1 if p["kind"] == "PRIMARY" else 2 for p in out)
    print(f"{len(out)} filings selected; at least {n_req} document requests "
          f"(+ any extra EX-99.1 exhibits); {len(_manifest())} used so far of {CAP}")


class _IndexTable(html.parser.HTMLParser):
    """Collects (document href, type) rows from an EDGAR -index.htm page."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None
        self._href: str | None = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._row, self._href = [], None
        elif tag == "td" and self._row is not None:
            self._cell = []
        elif tag == "a" and self._cell is not None:
            self._href = dict(attrs).get("href")

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        if tag == "td" and self._row is not None and self._cell is not None:
            self._row.append("".join(self._cell).strip())
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row + [self._href or ""])
            self._row = None


def docs() -> None:
    for p in json.loads(PLAN.read_text()):
        acc = p["accessionNumber"]
        nodash = acc.replace("-", "")
        base = f"{ARCHIVE}/{nodash}"
        if p["kind"] == "PRIMARY":
            _get(f"{base}/{p['primaryDocument']}", f"filings/{acc}/{p['primaryDocument']}", f"{p['form']} {p['reportDate']}")
            continue
        idx = _get(f"{base}/{acc}-index.htm", f"filings/{acc}/{acc}-index.htm", f"8-K index {p['filingDate']}")
        if idx is None:
            continue
        parser = _IndexTable()
        parser.feed(idx.decode("utf-8", errors="replace"))
        exhibits = [row for row in parser.rows if len(row) >= 4 and row[3].upper() == "EX-99.1"]
        if not exhibits:
            print(f"    no EX-99.1 typed in the index of {acc}")
        for row in exhibits:
            href = row[-1].split("?")[0]
            name = href.rsplit("/", 1)[-1]
            _get(f"{base}/{name}", f"filings/{acc}/{name}", f"8-K EX-99.1 {p['filingDate']}")


if __name__ == "__main__":
    modes = {"index": index, "plan": plan, "docs": docs}
    if len(sys.argv) != 2 or sys.argv[1] not in modes:
        raise SystemExit(__doc__)
    modes[sys.argv[1]]()
