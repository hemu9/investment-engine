"""EFF-1 part 1: SEC bulk archives (EFF1_PLAN.md §1).

    python3 -I -B diagnostics/six_q/eff1/bulk.py fetch               # 2 SEC requests: companyfacts.zip, submissions.zip (streamed)
    python3 -I -B diagnostics/six_q/eff1/bulk.py extract CIK [CIK…]  # members to bulk/<date>/…, manifest source 'sec-bulk'
    python3 -I -B diagnostics/six_q/eff1/bulk.py status

An extracted member is registered under its API-equivalent URL with source 'sec-bulk' (not a request) and a 'via' field naming
the archive and its hash, so look-ups by URL find it; existing raw files are never overwritten. `try_extract(url, max_age_days)`
is what UW-B and the weekly check call before going to the API. SHADOW_ONLY.
"""

import datetime as dt
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402

ARCHIVES = {"companyfacts": "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip",
            "submissions": "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip"}
API = {"companyfacts": "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json",
       "submissions": "https://data.sec.gov/submissions/CIK{cik:010d}.json"}
PRIV_MAN = Path.home() / "investment-engine-private" / "manifest.json"
CAP = 2400
_VERIFIED = {}
_ZIPS = {}


def _zip(e):
    """Each archive is opened once per process: re-opening a 1.6 GB zip per company took several seconds each."""
    lf = e["local_file"]
    if lf not in _ZIPS:
        _ZIPS[lf] = zipfile.ZipFile(s1.REPO / lf)
    return _ZIPS[lf]


def sec_used():
    priv = json.loads(PRIV_MAN.read_text()) if PRIV_MAN.exists() else []
    return f._count("sec") + sum(1 for e in priv if e["source"] == "sec")


def fetch_stream(kind):
    """One streamed GET, logged in the manifest exactly like sixq_fetch._get (source 'sec', counts against the cap)."""
    url = ARCHIVES[kind]
    if sec_used() >= CAP:
        raise SystemExit(f"sec request cap {CAP} reached; refusing {url}")
    time.sleep(f.SPACING["sec"])
    at = dt.datetime.now(dt.timezone.utc)
    day = at.astimezone(s1.NY).date().isoformat()
    path = f.RAW / f"sec/bulk/{day}/{kind}.zip"
    path.parent.mkdir(parents=True, exist_ok=True)
    h, n, status = hashlib.sha256(), 0, 0
    req = urllib.request.Request(url, headers={"User-Agent": f.SEC_UA, "Accept-Encoding": "identity"})
    try:
        with urllib.request.urlopen(req, timeout=600) as resp, open(path, "wb") as out:
            status = resp.status
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                out.write(chunk)
                h.update(chunk)
                n += len(chunk)
    except urllib.error.HTTPError as exc:
        status = exc.code
        body = exc.read()
        path.write_bytes(body)
        h, n = hashlib.sha256(body), len(body)
    entries = s1.manifest()
    entries.append({"n": len(entries) + 1, "source": "sec", "purpose": f"bulk {kind}.zip (EFF-1)", "url": url, "fetched_at_utc": at.isoformat(),
                    "http_status": status, "local_file": str(path.relative_to(s1.REPO)), "bytes": n, "sha256": h.hexdigest()})
    s1.MANIFEST.write_text(json.dumps(entries, indent=1) + "\n")
    print(f"[sec {sec_used()}/{CAP}] HTTP {status} {n:>12} B  bulk {kind}.zip")


def latest_archive(kind, max_age_days=None):
    best = None
    for e in s1.manifest():
        if e["http_status"] == 200 and e["url"] == ARCHIVES[kind] and (best is None or e["fetched_at_utc"] > best["fetched_at_utc"]):
            best = e
    if best is None:
        return None
    if max_age_days is not None and (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(best["fetched_at_utc"])).days > max_age_days:
        return None
    return best


def verify_archive(e):
    """B4: the archive's hash is checked (streamed) before any member is extracted; once per process."""
    lf = e["local_file"]
    if _VERIFIED.get(lf):
        return
    h, n = hashlib.sha256(), 0
    with open(s1.REPO / lf, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
            n += len(chunk)
    if n != e["bytes"] or h.hexdigest() != e["sha256"]:
        raise SystemExit(f"{lf} does not match its manifest entry")
    _VERIFIED[lf] = True


def extract(kind, cik, max_age_days=None):
    """Extract one company's member from the newest (fresh enough) archive. Returns the local file, or None."""
    if cik in f._excluded_ciks():
        raise SystemExit(f"refusing an excluded company: CIK{cik}")
    e = latest_archive(kind, max_age_days)
    if e is None:
        return None
    url = API[kind].format(cik=cik)
    day = e["local_file"].split("/bulk/")[1].split("/")[0]
    lf = f"data/six_q/raw/sec/bulk/{day}/{kind}/CIK{cik:010d}.json"
    for x in s1.manifest():
        if x["local_file"] == lf and x["http_status"] == 200:
            return lf  # already extracted from this archive
    verify_archive(e)
    try:
        body = _zip(e).read(f"CIK{cik:010d}.json")
    except KeyError:
        return None
    path = s1.REPO / lf
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise SystemExit(f"refusing to overwrite {lf}")
    path.write_bytes(body)
    entries = s1.manifest()
    entries.append({"n": len(entries) + 1, "source": "sec-bulk", "purpose": f"{kind} CIK{cik} extracted from bulk {kind}.zip (EFF-1)", "url": url,
                    "fetched_at_utc": e["fetched_at_utc"], "http_status": 200, "local_file": lf, "bytes": len(body),
                    "sha256": hashlib.sha256(body).hexdigest(), "via": {"archive": e["local_file"], "archive_sha256": e["sha256"]}})
    s1.MANIFEST.write_text(json.dumps(entries, indent=1) + "\n")
    return lf


def read_member(kind, cik, max_age_days=None):
    """In memory, nothing logged or written: for private callers (the weekly check), so the tracked manifest never
    reveals which companies it looked at (D30)."""
    e = latest_archive(kind, max_age_days)
    if e is None:
        return None
    verify_archive(e)
    try:
        return _zip(e).read(f"CIK{cik:010d}.json")
    except KeyError:
        return None


def try_extract(url, max_age_days):
    """For callers that look up by API URL: serve a companyfacts or submissions URL from a fresh archive if one exists."""
    m = re.fullmatch(r"https://data\.sec\.gov/(?:api/xbrl/(companyfacts)|(submissions))/CIK(\d{10})\.json", url)
    if not m:
        return None
    kind = m.group(1) or m.group(2)
    return extract(kind, int(m.group(3)), max_age_days)


def status():
    for k in ARCHIVES:
        e = latest_archive(k)
        print(k, "none" if e is None else f"{e['local_file']} {e['bytes'] / 1e9:.2f} GB fetched {e['fetched_at_utc'][:16]}")
    print("extracted members:", sum(1 for e in s1.manifest() if e["source"] == "sec-bulk"), "| SEC used", sec_used(), "of", CAP)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "fetch":
        for k in ARCHIVES:
            fetch_stream(k)
    elif a[0] == "extract-pool":  # before a WL-1 rebuild: the pool's companies from the newest archive
        P = json.loads((SQ / "wl1" / "wl1_pool.json").read_text())["companies"]
        n = 0
        for t, r in sorted(P.items()):
            if r.get("why") == "excluded company":
                continue
            for k in ARCHIVES:
                n += extract(k, int(r["cik"])) is not None
        print("extracted or already present:", n)
    elif a[0] == "extract":
        for c in a[1:]:
            for k in ARCHIVES:
                print(k, c, extract(k, int(c)))
    else:
        status()
