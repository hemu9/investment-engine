"""WL-1 weekly check and watchlist builder (WL1_PLAN.md, RUNBOOK.md).

    python3 -I -B diagnostics/six_q/wl1/weekly.py build            -> ~/investment-engine-private/watchlist.json
    python3 -I -B diagnostics/six_q/wl1/weekly.py [check] [--all-prices]

Reads the owner's holdings from the private folder and writes only there. This file holds no holdings. Excluded companies are
skipped, not tracked. Nothing is scheduled: it runs when the owner runs it. SHADOW_ONLY: lines are prompts to look, not calls.

Cost per check: one SEC daily form index per business day since the last check (about 5 a week), one Yahoo price request per
watchlist name (all holdings with --all-prices), and a submissions refresh for a watchlist name only when the stored copy is
more than 30 days old.
"""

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
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import sixq3 as s3  # noqa: E402
import sixq_fetch as f  # noqa: E402

f.CAPS.update(f.PROJECT_CAPS)
PRIV = Path.home() / "investment-engine-private"
RAW = "data/six_q/raw/"
THRESHOLD, LIMIT = 0.03, 15
KEEP_FORMS = ("10-Q", "10-K", "20-F", "8-K", "10-Q/A", "10-K/A", "20-F/A", "8-K/A", "6-K", "6-K/A", "40-F", "40-F/A")  # FX-3: foreign filers' results
# Row 2 entry from a per-company plan (WL1_PLAN.md): stands as it is, labelled
MANUAL_CANDIDATES = {"CHKP": "CK-1 (2026-11-11, 20-F per-company plan): lopsided on price, survives stress (thin; fiscal-2025 figures; predates FX-2)"}


def today():
    return dt.datetime.now(s1.NY).date()


def latest_holdings():
    fs = sorted(PRIV.glob("holdings_*.txt"))
    if not fs:
        raise SystemExit(f"no holdings file in {PRIV}")
    rows = []
    for line in fs[-1].read_text().splitlines():
        p = line.split()
        if len(p) == 3:
            rows.append((p[0], float(p[1].replace(",", "")), float(p[2].replace("$", "").replace(",", ""))))
    return fs[-1].name, rows


def cik_map():
    lf = max((e for e in s1.manifest() if e["http_status"] == 200 and e["local_file"].startswith(RAW + "sec/company_tickers_")),
             key=lambda e: e["fetched_at_utc"])["local_file"]
    return {v["ticker"]: int(v["cik_str"]) for v in json.loads(s1.load_verified(lf)).values()}


def latest_local(pred):
    best = None
    for e in s1.manifest():
        if e["http_status"] == 200 and pred(e):
            if best is None or e["fetched_at_utc"] > best["fetched_at_utc"]:
                best = e
    return best


# ------------------------------------------------------------------ private fetches
# The tracked manifest (manifest_sixq.json) is committed, so the weekly check never writes to it: what it fetches would
# reveal the watchlist and the holdings. Its requests go to a private log and still count against the project caps.
PMAN = PRIV / "manifest.json"


def _pman():
    return json.loads(PMAN.read_text()) if PMAN.exists() else []


def count(source):
    return f._count(source)  # FX-3 D30: _count already includes this private log


def plocal(url, max_age_days=None):
    best = None
    for e in _pman():
        if e["url"] == url and e["http_status"] == 200 and (best is None or e["fetched_at_utc"] > best["fetched_at_utc"]):
            best = e
    if not best:
        return None
    if max_age_days is not None and (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(best["fetched_at_utc"])).days > max_age_days:
        return None
    body = (PRIV / best["local_file"]).read_bytes()
    if hashlib.sha256(body).hexdigest() != best["sha256"]:
        raise SystemExit(f"{best['local_file']} does not match its private manifest entry")
    return body


def pget(source, url, name, purpose):
    if f._forbidden(url, f._excluded_ciks()):
        raise SystemExit(f"refusing an excluded company: {url}")
    if count(source) >= f.CAPS[source]:
        raise SystemExit(f"{source} request cap {f.CAPS[source]} reached; refusing {url}")
    time.sleep(f.SPACING[source])
    at = dt.datetime.now(dt.timezone.utc)
    req = urllib.request.Request(url, headers={"User-Agent": f.SEC_UA if source == "sec" else f.YAHOO_UA, "Accept-Encoding": "identity"})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            status, body = resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        status, body = exc.code, exc.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        status, body = 0, f"{type(exc).__name__}: {exc}".encode()
    path = PRIV / "raw" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    m = _pman()
    m.append({"n": len(m) + 1, "source": source, "purpose": purpose, "url": url, "fetched_at_utc": at.isoformat(), "http_status": status,
              "local_file": str(path.relative_to(PRIV)), "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()})
    PMAN.write_text(json.dumps(m, indent=1) + "\n")
    PMAN.chmod(0o600)
    return body if status == 200 else None


# ------------------------------------------------------------------ build (rows 1-3)
def build():
    hname, rows = latest_holdings()
    cmap, ex = cik_map(), set(s1.excluded())
    cat = json.loads((SQ / "catalog" / "catalog.json").read_text())["latest_by_company"]
    pool = json.loads((HERE / "wl1_pool.json").read_text())
    total = sum(v for _, _, v in rows)
    by_cik = {}
    for t, _, v in rows:
        c = cmap.get(t)
        key = c if c else f"no-sec:{t}"
        by_cik.setdefault(key, {"tickers": [], "value": 0.0})
        by_cik[key]["tickers"].append(t)
        by_cik[key]["value"] += v
    big = sorted((d for d in by_cik.values() if d["value"] / total >= THRESHOLD), key=lambda d: -d["value"])
    wl, outside = [], []
    for d in big:
        tks = d["tickers"]
        t = next((x for x in tks if x in cat), tks[0])
        w = round(d["value"] / total, 4)
        e = cat.get(t)
        if t in ex:
            outside.append({"ticker": t, "weight": w, "why": "excluded company"})
        elif not e or e["verdict"].startswith("Withheld"):
            outside.append({"ticker": t, "weight": w, "why": (e["verdict"] if e else "no framework verdict yet (per-company plan or manual record needed)")})
        else:
            wl.append({"row": 1, "ticker": t, "share_classes": tks, "weight": w, "verdict": e["verdict"], "verdict_date": e["date"], "page": e.get("page")})
    for t in sorted(set(pool["candidates"]) | set(MANUAL_CANDIDATES)):
        if any(x["ticker"] == t for x in wl):
            continue
        e = cat.get(t, {})
        wl.append({"row": 2, "ticker": t, "verdict": MANUAL_CANDIDATES.get(t) or e.get("verdict"), "verdict_date": e.get("date"), "page": e.get("page")})
    for n in pool["near_misses"]:
        if not any(x["ticker"] == n["ticker"] for x in wl):
            wl.append({"row": 3, "ticker": n["ticker"], "fall_needed": n["fall_needed"], "binding_gate": n["binding_gate"]})
    cur_p = PRIV / "curiosity.json"  # row 4 (WL1-AM-2): at most one, with a question and an end date
    cur = json.loads(cur_p.read_text()) if cur_p.exists() else []
    if len(cur) > 1:
        raise SystemExit("curiosity.json: at most one entry (WL1_PLAN.md row 4)")
    for c in cur:
        if not (c.get("ticker") and c.get("question") and c.get("ends")):
            raise SystemExit("curiosity.json: each entry needs ticker, question and ends")
        if c["ticker"] in ex:
            raise SystemExit(f"curiosity.json: {c['ticker']} is an excluded company")
        if not any(x["ticker"] == c["ticker"] for x in wl):
            e = cat.get(c["ticker"], {})
            wl.append({"row": 4, "ticker": c["ticker"], "question": c["question"], "ends": c["ends"], "note": c.get("note"),
                       "verdict": e.get("verdict"), "verdict_date": e.get("date"), "page": e.get("page")})
    wl = sorted(wl, key=lambda x: x["row"])
    if len(wl) > LIMIT:  # the curiosity slot is kept; the limit trims row 3 first, then row 2
        keep4 = [x for x in wl if x["row"] == 4]
        wl = [x for x in wl if x["row"] != 4][:LIMIT - len(keep4)] + keep4
    for x in wl:  # pre-written price levels from the frozen gates (WL1_PLAN.md)
        r = pool["companies"].get(x["ticker"], {})
        x["cik"] = cmap.get(x["ticker"]) or r.get("cik")
        thr = r.get("thresholds_mv_usd_b")
        if thr and not r.get("d24") and r.get("eligible") is not None and r.get("fall_needed") is not None:
            level = r["price"]["close"] * min(thr.values()) / r["market_value_usd_b"]
            x["level"] = round(level, 2)
            x["level_meaning"] = ("price at or above which it stops passing every gate" if r["fall_needed"] == 0
                                  else "price at or below which it would pass every gate")
            x["level_basis"] = f"pool price {r['price']['close']} on {str(r['price']['session'])[:10]}, figures {r.get('basis')}"
        else:
            x["level"] = None
            x["level_meaning"] = ("no price level: " + (r.get("why") or "no pool record")) if r else "no price level: not in the pool"
    out = {"built": today().isoformat(), "rule": "WL1_PLAN.md", "holdings_file": hname, "threshold": THRESHOLD, "limit": LIMIT,
           "influence": "SHADOW_ONLY", "watchlist": wl, "large_holdings_outside_framework": outside}
    PRIV.mkdir(exist_ok=True)
    p = PRIV / "watchlist.json"
    p.write_text(json.dumps(out, indent=1) + "\n")
    p.chmod(0o600)
    print(f"watchlist: {len(wl)} names -> {p}")
    for x in wl:
        print(f"  row {x['row']} {x['ticker']:6} {x.get('verdict') or ''} {('level ' + str(x['level'])) if x.get('level') else x['level_meaning']}"
              + (f" | question: {x['question']} (ends {x['ends']})" if x["row"] == 4 else ""))
    for x in outside:
        print(f"  outside {x['ticker']:6} {x['why']}")


# ------------------------------------------------------------------ check
def business_days(a, b):
    d = a
    while d <= b:
        if d.weekday() < 5:
            yield d
        d += dt.timedelta(days=1)


def daily_index(d):
    q = (d.month - 1) // 3 + 1
    url = f"https://www.sec.gov/Archives/edgar/daily-index/{d.year}/QTR{q}/form.{d:%Y%m%d}.idx"
    body = plocal(url) or pget("sec", url, f"sec/daily_index/form.{d:%Y%m%d}.idx", f"SEC daily form index {d}")
    return body.decode("latin-1") if body else None


LINE = re.compile(r"^(\S+(?: \S+)?)\s{2,}(.+?)\s{2,}(\d{1,10})\s+(\d{8}|\d{4}-\d{2}-\d{2})\s+(edgar/\S+)\s*$")


def filings(days, ciks):
    out, missing = [], []
    for d in days:
        tx = daily_index(d)
        if tx is None:
            missing.append(d.isoformat())
            continue
        for line in tx.splitlines():
            m = LINE.match(line)
            if m and int(m.group(3)) in ciks and m.group(1) in KEEP_FORMS:
                out.append((d.isoformat(), int(m.group(3)), m.group(1), m.group(5)))
    return out, missing


def submissions(cik, max_age_days=30):
    url = f"https://data.sec.gov/submissions/CIK{cik:010d}.json"
    e = latest_local(lambda e: e["url"] == url)
    if e and (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(e["fetched_at_utc"])).days <= max_age_days:
        return json.loads(s1.load_verified(e["local_file"]))
    body = plocal(url, max_age_days)
    if body is None:
        sys.path.insert(0, str(SQ / "eff1"))
        import bulk  # EFF-1: in memory, nothing logged in the tracked manifest
        body = bulk.read_member("submissions", cik, max_age_days)
    body = body or pget("sec", url, f"sec/submissions/{today()}/CIK{cik:010d}.json", f"submissions CIK{cik}")
    return json.loads(body) if body else None


def next_results(sub, t0):
    """Estimated: the same quarter's Item 2.02 8-K a year earlier, plus 364 days (labelled an estimate)."""
    r = sub["filings"]["recent"]
    ds = sorted(dt.date.fromisoformat(r["filingDate"][j]) for j in range(len(r["form"])) if r["form"][j] in ("8-K", "6-K") and "2.02" in (r["items"][j] or ""))
    est = sorted(d + dt.timedelta(days=364) for d in ds if d + dt.timedelta(days=364) >= t0 - dt.timedelta(days=3))
    return est[0] if est else None


def price(t):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=5d&interval=1d"
    body = plocal(url, max_age_days=0) or pget("yahoo", url, f"prices/{today()}/{t}.json", f"price {t}")
    if not body:
        return None
    ch = json.loads(body)
    return s3.completed_close(ch, dt.datetime.now(dt.timezone.utc))


def check(all_prices=False):
    t0 = today()
    p = PRIV / "watchlist.json"
    if not p.exists():
        raise SystemExit("no watchlist yet: run `weekly.py build`")
    W = json.loads(p.read_text())
    hname, rows = latest_holdings()
    cmap, ex = cik_map(), set(s1.excluded())
    state_p = PRIV / "weekly_state.json"
    state = json.loads(state_p.read_text()) if state_p.exists() else {}
    since = dt.date.fromisoformat(state["last_check"]) + dt.timedelta(days=1) if state.get("last_check") else t0 - dt.timedelta(days=7)
    end = t0 - dt.timedelta(days=1)  # today's index is not complete until tonight
    wl = {x["ticker"]: x for x in W["watchlist"]}
    held = {t for t, _, _ in rows}
    track = {}
    for t in sorted(held | set(wl)):
        if t in ex:
            continue
        c = cmap.get(t) or (wl.get(t) or {}).get("cik")
        if c:
            track.setdefault(c, []).append(t)
    c0 = {s: count(s) for s in ("sec", "yahoo")}
    fl, missing = filings(list(business_days(since, end)), set(track))
    lines, grouped = [], {}
    for d, c, form, path in sorted(fl):
        grouped.setdefault(c, []).append((d, form, path))
    for c, fs in sorted(grouped.items(), key=lambda kv: (not any(x in wl for x in track[kv[0]]), "/".join(track[kv[0]]))):
        tks = "/".join(track[c])
        on_wl = any(x in wl for x in track[c])
        what = ", ".join(f"{form} {d[5:]}" for d, form, _ in fs)
        if on_wl:
            lines.append(("ACTION", f"{tks:6} {what}  (watchlist)", " | ".join(f"https://www.sec.gov/Archives/{p}" for _, _, p in fs)))
        else:
            lines.append(("FILED", f"{tks:6} {what}  (holding)", ""))
    rd_p = PRIV / "results_dates.json"  # WL1-AM-2: confirmed dates replace estimates, labelled
    confirmed = json.loads(rd_p.read_text()) if rd_p.exists() else {}
    for t, x in wl.items():
        if t in confirmed and dt.date.fromisoformat(confirmed[t]["date"]) >= t0 - dt.timedelta(days=1):
            nr, how = dt.date.fromisoformat(confirmed[t]["date"]), "confirmed"
        else:
            sub = submissions(x["cik"]) if x.get("cik") else None
            nr, how = (next_results(sub, t0) if sub else None), "estimated"
        if nr and t0 <= nr <= t0 + dt.timedelta(days=7):
            src = confirmed[t].get("source", "") if how == "confirmed" else "from last year's date; confirm on the company's site"
            note = sorted(HERE.glob(f"notes/{t}_*_PRE.md"))
            lines.append(("ACTION", f"{t:6} results {how} {nr} ({src})",
                          f"pre-release note: {note[-1].relative_to(SQ.parent.parent)}" if note else f"write the pre-release note first: prenote.py {t}"))
        x["_next"] = nr
        x["_how"] = how
        if x["row"] == 4 and dt.date.fromisoformat(x["ends"]) < t0:
            lines.append(("ACTION", f"{t:6} curiosity slot ended {x['ends']}: answer the question, then renew or remove it", x["question"]))
    px = {}
    for t in sorted(set(wl) | (held - ex if all_prices else set())):
        try:
            px[t] = price(t)
        except SystemExit as e:
            px[t] = None
            lines.append(("NOTE", f"{t:6} price not fetched: {e}", ""))
    for t, x in wl.items():
        pr = px.get(t)
        lv = x.get("level")
        if pr and lv:
            hit = pr[1] >= lv if "stops" in x["level_meaning"] else pr[1] <= lv
            if hit:
                lines.append(("ACTION", f"{t:6} ${pr[1]:,.2f} ({pr[0][:10]}) crossed its level ${lv:,.2f}: {x['level_meaning']}", "rerun: underwrite " + t))
    shown = {l[1].split()[0] for l in lines if l[0] == "ACTION"}
    print(f"WEEKLY CHECK {t0}  (filings {since} to {end}; holdings file {hname}; watchlist built {W['built']})")
    for kind, msg, extra in lines:
        print(f"{kind:6}  {msg}" + (f"\n          {extra}" if extra else ""))
    ok = []
    for t, x in sorted(wl.items(), key=lambda kv: (kv[1]["row"], kv[0])):
        if t in shown:
            continue
        pr = px.get(t)
        bits = [f"${pr[1]:,.2f}" if pr else "price n/a"]
        if x.get("level"):
            bits.append(f"level ${x['level']:,.2f}")
        if x.get("_next"):
            bits.append(f"results {'' if x.get('_how') == 'confirmed' else '~'}{x['_next']}")
        ok.append(f"{t} ({', '.join(bits)})")
    print("OK      " + "; ".join(ok) if ok else "OK      —")
    if W.get("large_holdings_outside_framework"):
        print("OUTSIDE " + "; ".join(f"{x['ticker']}: {x['why']}" for x in W["large_holdings_outside_framework"]) + " (filings still checked)")
    skipped = sorted(held & ex)
    if skipped:
        print("SKIPPED " + ", ".join(skipped) + " (excluded companies: not tracked)")
    if missing:
        print("NOTE    no daily index for " + ", ".join(missing) + " (holiday, or not yet published)")
    if all_prices:
        moved = []
        for t, sh, v in rows:
            pr = px.get(t)
            if pr and sh:
                moved.append((pr[1] * sh, t))
        print(f"PRICES  {len(moved)} of {len(rows)} holdings priced (values kept in the private folder only)")
        (PRIV / f"prices_{t0}.json").write_text(json.dumps({t: px.get(t) for t, _, _ in rows}, indent=0) + "\n")
    da = PRIV / "alerts" / "state.json"  # WL1-AM-6: is the daily alert alive?
    if da.exists():
        lr = json.loads(da.read_text()).get("last_run")
        stale = not lr or (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(lr)).days > 4
        print(f"{'NOTE  ' if stale else 'OK    '}  daily alert last ran {lr or 'never'}" + ("  -> check: python3 -I -B diagnostics/six_q/wl1/alert.py status" if stale else ""))
    c1 = {s: count(s) for s in ("sec", "yahoo")}
    print(f"BUDGET  SEC {c1['sec']}/{f.CAPS['sec']} (+{c1['sec'] - c0['sec']}), Yahoo {c1['yahoo']}/{f.CAPS['yahoo']} (+{c1['yahoo'] - c0['yahoo']})")
    state.update({"last_check": end.isoformat(), "checked_at": dt.datetime.now(dt.timezone.utc).isoformat()})
    state_p.write_text(json.dumps(state, indent=1) + "\n")
    state_p.chmod(0o600)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "build":
        build()
    else:
        check(all_prices="--all-prices" in a)
