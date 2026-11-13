"""AN-2 Part Q: quarterly re-scan of the AN-1 anomaly flags, with a dated, append-only record.

Usage (from the repository root):
  python3 -I -B diagnostics/six_q/an1/rescan.py run [--date YYYY-MM-DD]   refresh files (up to 1,000 SEC requests), then scan if complete
  python3 -I -B diagnostics/six_q/an1/rescan.py scan --date YYYY-MM-DD [--no-refresh]   scan only
  python3 -I -B diagnostics/six_q/an1/rescan.py seed     first snapshot = today's an1_output.json (2026-11-11)

What it does:
1. Refresh: for every company in the latest snapshot, fetch the SEC submissions and companyfacts files into a dated folder
   data/six_q/raw/sec/rescan/<date>/... (never over the original files). Requests are recorded in the manifest under the
   source "sec-rescan-<date>" with a cap of 1,000 per date, separate from the project's SEC cap. If a run stops at the cap,
   running again with the same --date continues where it stopped. No snapshot is written until every file has been attempted.
2. Scan: runs an1.scan() unchanged, then AN1-AM-1 (an1_am1.apply). A failed refresh falls back to the older file on disk and
   the company is marked 'stale_source'.
3. Record: writes snapshots/flags_<date>.json (refuses to overwrite) and changes_<date>.md (new, gone, continuing flags
   against the previous snapshot).

Windows roll with the scan date and keep AN-1's lengths: event filings from date-194 days to date (2026-05-01..2026-11-11),
numeric flags current if the period ends on or after date-225 days (2026-03-31), goodwill impairment period ending on or after
date-345 days (2025-12-01). On 2026-11-11 these are exactly AN-1's frozen dates. Excluded companies are refused by the fetch layer.

SHADOW_ONLY. Flags are prompts to read a filing, not buy or sell signals. Running this on a schedule needs the owner's separate yes.
"""

import argparse
import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(HERE), str(SQ)]
import an1  # noqa: E402
import an1_am1  # noqa: E402
import sixq as s1  # noqa: E402
import sixq_fetch as f  # noqa: E402

SNAP = HERE / "snapshots"
CAP = 1000
EVENT_DAYS, CURRENT_DAYS, B6_DAYS = 194, 225, 345
ORIG = re.compile(r"^data/six_q/raw/sec/(submissions|companyfacts)/(CIK\d{10})\.json$")


def snapshots():
    return sorted(SNAP.glob("flags_*.json"))


def universe():
    snaps = snapshots()
    src = snaps[-1] if snaps else HERE / "an1_output.json"
    return sorted(int(k) for k in json.loads(src.read_text())["companies"])


def rel(date, kind, cik):
    return f"sec/rescan/{date}/{kind}/CIK{cik:010d}.json"


def attempted(date):
    return {e["local_file"]: e["http_status"] for e in s1.manifest() if e["source"] == f"sec-rescan-{date}"}


def refresh(date):
    src = f"sec-rescan-{date}"
    f.CAPS[src] = CAP
    f.SPACING.setdefault(src, f.SPACING["sec"])
    exc = f._excluded_ciks()
    done = attempted(date)
    todo = [(k, c) for c in universe() for k in ("submissions", "companyfacts") if f"data/six_q/raw/{rel(date, k, c)}" not in done]
    print(f"{len(todo)} files to fetch for {date}; {len(done)} already attempted; cap {CAP} per date")
    for k, c in todo:
        if f._count(src) >= CAP:
            print("cap reached; run again with the same --date to continue")
            return False
        url = (f"https://data.sec.gov/submissions/CIK{c:010d}.json" if k == "submissions"
               else f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json")
        f._get(src, url, rel(date, k, c), f"AN-1 re-scan {date} {k} CIK{c}", f.SEC_UA, exc)
    return True


def scan(date, use_refresh=True):
    D = dt.date.fromisoformat(date)
    an1.LO, an1.HI = (D - dt.timedelta(days=EVENT_DAYS)).isoformat(), date
    current = (D - dt.timedelta(days=CURRENT_DAYS)).isoformat()
    b6_from = (D - dt.timedelta(days=B6_DAYS)).isoformat()
    got = {lf for lf, st in attempted(date).items() if st == 200} if use_refresh else set()
    stale = set()
    orig_load = s1.load_verified

    def load(local_file):
        m = ORIG.match(local_file)
        if m and use_refresh:
            new = f"data/six_q/raw/sec/rescan/{date}/{m.group(1)}/{m.group(2)}.json"
            if new in got:
                return orig_load(new)
            stale.add(int(m.group(2)[3:]))
        return orig_load(local_file)

    s1.load_verified = load
    try:
        out = {}
        for cik in universe():
            try:
                out[str(cik)] = an1.scan(cik)
            except Exception as exc:  # reported, not hidden
                out[str(cik)] = {"cik": cik, "error": f"{type(exc).__name__}: {exc}"}
        o = json.loads(json.dumps({"plan": "AN1_PLAN.md", "influence": "SHADOW_ONLY (research leads)", "companies": out}, default=str))
        o = an1_am1.apply(o, current)
    finally:
        s1.load_verified = orig_load
    for r in o["companies"].values():
        fl = r.get("flags") or {}
        if "B6" in fl and (fl["B6"].get("period") or ["", ""])[1] < b6_from:
            r.setdefault("dropped_as_stale", {})["B6"] = fl.pop("B6")
        if int(r["cik"]) in stale:
            r["stale_source"] = True
    o["scan_date"] = date
    o["windows"] = {"events": [an1.LO, an1.HI], "numeric_current_from": current, "b6_period_end_from": b6_from}
    o["refreshed"] = bool(use_refresh)
    return o


def changes(prev, cur, date, prev_name):
    def fl(o):
        return {(k, f) for k, r in o["companies"].items() for f in (r.get("flags") or {})}
    P, C = fl(prev), fl(cur)
    name = {k: (r.get("name") or k) for k, r in {**prev["companies"], **cur["companies"]}.items()}
    lines = [f"# AN-1 re-scan changes, {date}", "", f"Compared with `{prev_name}`. SHADOW_ONLY: flags are prompts to read a filing, not buy or sell signals.", ""]
    for title, s in (("New flags", C - P), ("Gone", P - C), ("Continuing", C & P)):
        lines += [f"## {title} ({len(s)})", ""]
        by = {}
        for k, f in s:
            by.setdefault(name[k], []).append(f)
        lines += [f"- {n}: {', '.join(sorted(v))}" for n, v in sorted(by.items())] or ["- none"]
        lines.append("")
    stale = sorted(r.get("name") or k for k, r in cur["companies"].items() if r.get("stale_source"))
    lines += [f"## Companies scanned on older files (refresh failed) ({len(stale)})", ""] + ([f"- {n}" for n in stale] or ["- none"]) + [""]
    cnt = Counter(f for r in cur["companies"].values() for f in (r.get("flags") or {}))
    lines += ["## Flag counts", "", ", ".join(f"{k} {v}" for k, v in sorted(cnt.items())), ""]
    return "\n".join(lines)


def record(o, date, tag=""):
    out = SNAP / f"flags_{date}{'_' + tag if tag else ''}.json"
    if out.exists():
        raise SystemExit(f"{out.name} exists; snapshots are append-only")
    prev = snapshots()
    SNAP.mkdir(exist_ok=True)
    out.write_text(json.dumps(o, indent=1, sort_keys=True) + "\n")
    if prev:
        (SNAP / f"changes_{date}{'_' + tag if tag else ''}.md").write_text(changes(json.loads(prev[-1].read_text()), o, date + (f" ({tag})" if tag else ""), prev[-1].name))
    print("wrote", out.name, "and changes" if prev else "(first snapshot)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "scan", "seed"])
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--no-refresh", action="store_true")
    ap.add_argument("--out", help="write the scan here instead of recording a snapshot (testing)")
    ap.add_argument("--tag", default="", help="suffix for a same-date snapshot after a code change (e.g. am2)")
    ap.add_argument("--note", default="", help="stored in the snapshot as 'note'")
    a = ap.parse_args()
    if a.cmd == "seed":
        o = json.loads((HERE / "an1_output.json").read_text())
        o["scan_date"], o["refreshed"] = "2026-11-11", False
        o["windows"] = {"events": ["2026-05-01", "2026-11-11"], "numeric_current_from": "2026-03-31", "b6_period_end_from": "2025-12-01"}
        return record(o, "2026-11-11")
    if a.cmd == "run" and not refresh(a.date):
        return
    o = scan(a.date, use_refresh=not a.no_refresh)
    if a.note:
        o["note"] = a.note
    if a.out:
        Path(a.out).write_text(json.dumps(o, indent=1, sort_keys=True) + "\n")
    else:
        record(o, a.date, a.tag)


if __name__ == "__main__":
    main()
