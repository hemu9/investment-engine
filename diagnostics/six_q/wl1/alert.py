"""WL-1 daily alert (WL1-AM-6, owner decision 2026-11-17, after AL-1). SHADOW_ONLY: an alert means "look again", never "buy".

    python3 -I -B diagnostics/six_q/wl1/alert.py run [--dry-run]   process new closes; one Mac notification if anything fired
    python3 -I -B diagnostics/six_q/wl1/alert.py install           install the launchd job (weekdays 13:30 local, and at login)
    python3 -I -B diagnostics/six_q/wl1/alert.py uninstall         remove it
    python3 -I -B diagnostics/six_q/wl1/alert.py status            last run, recent alerts, job state
    python3 -I -B diagnostics/six_q/wl1/alert.py open              open the alerts page (rebuilt from the private history)
    python3 -I -B diagnostics/six_q/wl1/alert.py test-notify       show a test pop-up

Rules (AL1_RESULTS.md, owner-approved defaults):
  universe  the private watchlist (~/investment-engine-private/watchlist.json); this file holds no names
  drop      a completed close at or below 70% of the highest close in Yahoo's 1-year range (about 251 sessions);
            fires once, re-arms when the close is back within 15% of that high (AL-1 rule R30)
  level     the watchlist's frozen-gate price level (weekly.py build): fires when the close crosses to the "hit" side
            (at or below a "would pass every gate" level; at or above a "stops passing" level); re-arms on the other side
  stale     a level whose figures are more than 120 days old is marked stale in the alert
  bunching  every alert from one run arrives as ONE pop-up that waits (owner's choice, 2026-11-17): "Open details" opens the
            alerts page (~/investment-engine-private/alerts/index.html: plain words, latest verdict and page link, what to
            paste to Claude, history); the pop-up runs detached, so an unanswered one never blocks the next run
  timing    completed closes only (a bar dated today counts after 16:15 New York); catches up on missed sessions
Data: one Yahoo spark request per 20 names per run, through weekly.pget (private log, counted against the project cap).
"""

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(HERE), str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402

PRIV = Path.home() / "investment-engine-private"
ALERTS = PRIV / "alerts"
STATE, LOG = ALERTS / "state.json", ALERTS / "alerts.log"
HISTORY, PAGE = ALERTS / "history.jsonl", ALERTS / "index.html"
TEMPLATE = HERE / "DECISION_TEMPLATE.md"
DROP, REARM, STALE_DAYS, CHUNK = 0.30, 0.15, 120, 20
CLOSE_AFTER = dt.time(16, 15)
LABEL = "com.investment-engine.daily-alert"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"


# ------------------------------------------------------------------ pure logic (unit-tested)
def completed(bars, now_ny):
    """Keep bars whose session has closed: dated before today, or today after 16:15 New York."""
    return [(d, c) for d, c in bars if d < now_ny.date() or (d == now_ny.date() and now_ny.time() >= CLOSE_AFTER)]


def figures_age(level_basis, today):
    m = re.search(r"(\d{4}-\d{2}-\d{2})\s*\)?\s*$", level_basis or "") or re.search(r"TTM to (\d{4}-\d{2}-\d{2})", level_basis or "")
    return (today - dt.date.fromisoformat(m.group(1))).days if m else None


def level_hit(close, level, meaning):
    return close >= level if "stops" in (meaning or "") else close <= level


def process(watch, series, state, today):
    """watch: [{ticker, level, level_meaning, level_basis}]; series: {ticker: [(date, close), ...] completed, oldest first};
    state: {ticker: {armed, level_hit, last}}. Returns (alerts, new_state). New sessions only; the first run looks at the
    latest session and reports what is already true ("already")."""
    alerts, new = [], {t: dict(v) for t, v in state.items()}
    for x in watch:
        t = x["ticker"]
        bars = series.get(t) or []
        if not bars:
            continue
        st = new.setdefault(t, {})
        first_run = "last" not in st
        todo = [i for i, (d, _) in enumerate(bars) if st.get("last") is None or d.isoformat() > st["last"]]
        if first_run:
            todo = todo[-1:]
        for i in todo:
            d, c = bars[i]
            hi = max(cl for _, cl in bars[max(0, i - 251):i + 1])
            armed = st.get("armed", True)
            if armed and c <= (1 - DROP) * hi:
                alerts.append({"ticker": t, "date": d.isoformat(), "kind": "drop", "close": c, "high": hi, "below": c / hi - 1, "already": first_run})
                armed = False
            elif not armed and c >= (1 - REARM) * hi:
                armed = True
            st["armed"] = armed
            lv = x.get("level")
            if lv:
                hit = level_hit(c, lv, x.get("level_meaning"))
                if hit and not st.get("level_hit", False):
                    age = figures_age(x.get("level_basis"), today)
                    alerts.append({"ticker": t, "date": d.isoformat(), "kind": "level", "close": c, "level": lv,
                                   "meaning": "no longer passes every gate" if "stops" in (x.get("level_meaning") or "") else "now passes every gate",
                                   "figures_age_days": age, "stale": age is not None and age > STALE_DAYS, "already": first_run})
                st["level_hit"] = hit
            st["last"] = d.isoformat()
    return alerts, new


def summary(alerts):
    """One notification for a run: (title, message <= 200 chars, full text)."""
    def line(a):
        tag = " (already true when alerts started)" if a.get("already") else ""
        if a["kind"] == "drop":
            return f"{a['ticker']} {a['below']:+.0%} from 52-wk high (${a['close']:,.2f}, {a['date']}){tag}"
        st = f"; figures {a['figures_age_days']} days old, STALE" if a.get("stale") else (f"; figures {a['figures_age_days']} days old" if a.get("figures_age_days") is not None else "")
        return f"{a['ticker']} {a['meaning']} at ${a['close']:,.2f} (level ${a['level']:,.2f}, {a['date']}{st}){tag}"
    lines = [line(a) for a in sorted(alerts, key=lambda a: (a["date"], a["kind"], a["ticker"]))]
    title = f"Watchlist: {len(alerts)} alert{'s' if len(alerts) != 1 else ''}"
    short = "; ".join(f"{a['ticker']} {'drop' if a['kind'] == 'drop' else 'level'}" for a in alerts)
    msg = (short if len(short) <= 160 else short[:157] + "...") + " - details in the private alerts folder"
    return title, msg[:200], "\n".join(lines)


def plain(a):
    """One alert in plain words (used by the pop-up and the page)."""
    if a["kind"] == "drop":
        return f"closed at ${a['close']:,.2f} on {a['date']}, {-a['below']:.0%} below its 52-week high of ${a['high']:,.2f}"
    side = "at or below" if a["meaning"].startswith("now") else "at or above"
    return (f"closed at ${a['close']:,.2f} on {a['date']}, {side} its price level of ${a['level']:,.2f}: "
            f"on its last figures it {a['meaning']}")


def next_step(a):
    if a["kind"] == "drop":
        return "Re-underwrite it and reread its decision record. No further drop alert until it is back within 15% of its high."
    if a.get("stale"):
        return "The figures behind this level are stale: re-underwrite before trusting it."
    return "Re-underwrite it before acting: the level holds its last figures fixed."


def dialog_text(alerts, limit=5):
    head = [f"{a['ticker']}: {'down ' + format(-a['below'], '.0%') + ' from its 52-week high' if a['kind'] == 'drop' else a['meaning'] + (' (STALE figures)' if a.get('stale') else '')}"
            + (" (already true)" if a.get("already") else "") for a in alerts]
    more = len(head) - limit
    return "\n".join(head[:limit] + ([f"+{more} more"] if more > 0 else [])) + "\n\nAn alert means look again, not buy."


def render(history, catalog, today, last_run=None, n_names=None):
    """The alerts page: newest run first. history: [{run, alerts: [...]}]; catalog: latest_by_company."""
    import html as H
    css = """:root{--bg:#f6f7f5;--card:#fff;--ink:#18201d;--muted:#56615c;--line:#d9dfdb;--accent:#1f6f5c;--warn:#8a5a00;--warnbg:#f5ead2;--neg:#a6402b}
@media (prefers-color-scheme:dark){:root{--bg:#111614;--card:#171e1b;--ink:#e6ece9;--muted:#9eaba5;--line:#2b3531;--accent:#6cc3a8;--warn:#e7b65a;--warnbg:#33290f;--neg:#f08a73;color-scheme:dark}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif}
.wrap{max-width:760px;margin:0 auto;padding:24px max(16px,env(safe-area-inset-left))}
h1{font-size:1.4rem;margin:0 0 4px}h2{font-size:1rem;color:var(--muted);margin:28px 0 8px;font-weight:600}
.meta{color:var(--muted);font-size:.85rem}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:10px 0}
.t{font-weight:700;font-size:1.05rem}.kind{font-size:.75rem;text-transform:uppercase;letter-spacing:.06em;color:var(--accent);margin-left:8px}
.kind.drop{color:var(--neg)}.what{margin:6px 0}.verdict{font-size:.9rem;color:var(--muted)}.stale{background:var(--warnbg);color:var(--warn);border-radius:6px;padding:4px 8px;font-size:.85rem;display:inline-block;margin:6px 0}
.next{font-size:.9rem;margin-top:8px}.ask{display:flex;gap:8px;align-items:center;margin-top:8px;flex-wrap:wrap}
code{font:14px ui-monospace,Menlo,monospace;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:4px 8px}
button{font:inherit;font-size:.85rem;border:1px solid var(--accent);color:var(--accent);background:transparent;border-radius:6px;padding:4px 10px;cursor:pointer}
.tag{font-size:.75rem;color:var(--muted);margin-left:6px}.foot{color:var(--muted);font-size:.8rem;margin-top:28px}a{color:var(--accent)}"""
    js = """function cp(b,t){(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(()=>{b.textContent='Copied'},()=>{const r=document.createRange();r.selectNodeContents(b.previousElementSibling);const s=getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Selected: press Cmd+C'})}"""

    def card(a):
        t = a["ticker"]
        c = catalog.get(t) or {}
        name = H.escape(c.get("name") or "")
        v = (f"Latest verdict ({H.escape(c.get('date', ''))}): {H.escape(c.get('verdict', ''))}" + (f" · <a href='{H.escape(c['page'])}'>underwriting page</a>" if c.get("page") else "")) if c else "Not underwritten yet."
        dec = sorted((PRIV / "decisions").glob(f"{t}*.md")) if (PRIV / "decisions").exists() else []
        dline = (f"Decision record: <a href='file://{H.escape(str(dec[-1]))}'>{H.escape(dec[-1].name)}</a>" if dec
                 else f"No decision record yet (template: <a href='file://{H.escape(str(TEMPLATE))}'>DECISION_TEMPLATE.md</a>)")
        stale = f"<div class='stale'>Figures behind this level are {a['figures_age_days']} days old: STALE</div>" if a.get("stale") else ""
        prompt = f"underwrite {t}"
        return (f"<div class='card'><span class='t'>{H.escape(t)}</span> <span class='verdict'>{name}</span>"
                f"<span class='kind {'drop' if a['kind'] == 'drop' else ''}'>{'52-week-high drop' if a['kind'] == 'drop' else 'price level'}</span>"
                + ("<span class='tag'>already true when alerts started</span>" if a.get("already") else "")
                + f"<div class='what'>{H.escape(t)} {H.escape(plain(a))}.</div>{stale}<div class='verdict'>{v}</div><div class='verdict'>{dline}</div>"
                f"<div class='next'><strong>Next:</strong> {H.escape(next_step(a))}</div>"
                f"<div class='ask'>Paste to Claude: <code>{H.escape(prompt)}</code><button onclick=\"cp(this,'{H.escape(prompt)}')\">Copy</button></div></div>")

    runs = sorted(history, key=lambda r: r["run"], reverse=True)
    body = ""
    for k, r in enumerate(runs):
        body += f"<h2>{'Newest: ' if k == 0 else ''}{H.escape(r['run'][:16].replace('T', ' '))}</h2>" + "".join(card(a) for a in r["alerts"])
    if not runs:
        body = "<p>No alerts yet.</p>"
    status = f"Last check: {H.escape((last_run or 'never')[:16].replace('T', ' '))}" + (f" · {n_names} names watched" if n_names else "")
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>Watchlist Alerts</title><style>{css}</style><script>{js}</script></head><body><div class='wrap'>"
            f"<h1>Watchlist alerts</h1><div class='meta'>{status} · built {today.isoformat()} · private file, never published</div>{body}"
            f"<div class='foot'>Rules: a close 30% or more below its 52-week high (fires once; re-arms within 15%); a close across the frozen-gate "
            f"price level (STALE if its figures are over 120 days old). SHADOW_ONLY: an alert means look again, never buy. "
            f"Turn off: <code>python3 -I -B diagnostics/six_q/wl1/alert.py uninstall</code></div></div></body></html>")


def last_session_due(now_ny):
    """The latest weekday whose close has passed (holidays are found by the data, not the calendar)."""
    d = now_ny.date()
    if now_ny.time() < CLOSE_AFTER:
        d -= dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d


# ------------------------------------------------------------------ side effects
def _priv_dir():
    ALERTS.mkdir(parents=True, exist_ok=True)
    os.chmod(ALERTS, 0o700)
    for f in ("launchd.out", "launchd.err"):
        if (ALERTS / f).exists():
            os.chmod(ALERTS / f, 0o600)


def _priv_write(path, text, append=False):
    _priv_dir()
    with open(path, "a" if append else "w") as fh:
        fh.write(text)
    os.chmod(path, 0o600)


def log(msg):
    _priv_write(LOG, f"{dt.datetime.now().isoformat(timespec='seconds')}  {msg}\n", append=True)


def popup(title, text, open_path=None):
    """A dialog that waits for a click; detached, so the job never blocks on it. 'Open details' opens the alerts page."""
    btns = '{"Later", "Open details"}' if open_path else '{"OK"}'
    dflt = '"Open details"' if open_path else '"OK"'
    lines = ["on run argv", "activate",
             f"set r to display dialog (item 2 of argv) with title (item 1 of argv) buttons {btns} default button {dflt} with icon caution"]
    if open_path:
        lines.append('if button returned of r is "Open details" then do shell script "open " & quoted form of (item 3 of argv)')
    lines.append("end run")
    args = [x for ln in lines for x in ("-e", ln)]
    subprocess.Popen(["osascript", *args, title, text, str(open_path or "")], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)


def load_history():
    if not HISTORY.exists():
        return []
    return [json.loads(ln) for ln in HISTORY.read_text().splitlines() if ln.strip()]


def write_page(today):
    st = load_state()
    cat = json.loads((SQ / "catalog" / "catalog.json").read_text()).get("latest_by_company", {})
    _priv_write(PAGE, render(load_history(), cat, today, st.get("last_run"), len(st.get("tickers", {}))))
    return PAGE


def fetch(tickers, day):
    import weekly
    out = {}
    for k in range(0, len(tickers), CHUNK):
        part = tickers[k:k + CHUNK]
        url = "https://query1.finance.yahoo.com/v7/finance/spark?symbols=" + ",".join(part) + "&range=1y&interval=1d"
        body = weekly.plocal(url, max_age_days=0) or weekly.pget("yahoo", url, f"prices/{day}/spark_{k // CHUNK}.json", "daily alert (WL1-AM-6)")
        if not body:
            raise RuntimeError("Yahoo spark request failed (see the private manifest)")
        for r in json.loads(body)["spark"]["result"]:
            resp = r["response"][0]
            ts, cl = resp.get("timestamp") or [], resp["indicators"]["quote"][0]["close"]
            out[r["symbol"]] = [(dt.datetime.fromtimestamp(a, s1.NY).date(), c) for a, c in zip(ts, cl) if c is not None]
    return out


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"tickers": {}, "last_run": None, "last_failure_notice": None}


def run(dry=False):
    now_ny = dt.datetime.now(s1.NY)
    state = load_state()
    W = json.loads((PRIV / "watchlist.json").read_text())
    watch = [{k: x.get(k) for k in ("ticker", "level", "level_meaning", "level_basis")} for x in W["watchlist"]]
    due = last_session_due(now_ny)
    lasts = [(state["tickers"].get(x["ticker"]) or {}).get("last") for x in watch]
    if lasts and all(lasts) and min(lasts) >= due.isoformat():
        log(f"nothing due (every name processed through {min(lasts)})")
        return []
    try:
        raw = fetch(sorted({x["ticker"] for x in watch}), now_ny.date().isoformat())
    except Exception as e:  # noqa: BLE001  (any failure is logged and, once a day, notified)
        log(f"FAILED: {type(e).__name__}: {e}")
        if not dry and state.get("last_failure_notice") != now_ny.date().isoformat():
            popup("Watchlist alert check failed", f"{type(e).__name__}: {str(e)[:200]}\n\nIt will try again at the next run. Check: alert.py status")
            state["last_failure_notice"] = now_ny.date().isoformat()
            _priv_write(STATE, json.dumps(state, indent=1) + "\n")
        return None
    series = {t: completed(b, now_ny) for t, b in raw.items()}
    alerts, new = process(watch, series, state["tickers"], now_ny.date())
    title, msg, full = summary(alerts) if alerts else (None, None, None)
    if dry:  # counts only on screen; the text (with names) goes to the private folder
        if full:
            _priv_write(ALERTS / "dry_run.md", full + "\n")
        kinds = {k: sum(1 for x in alerts if x["kind"] == k) for k in ("drop", "level")}
        print(f"[dry run] {len(alerts)} alert(s): {kinds['drop']} drop, {kinds['level']} level; "
              f"{sum(1 for x in alerts if x.get('stale'))} on stale figures; "
              f"{sum(1 for t in series if series[t])} of {len(watch)} names priced through {max((b[-1][0] for b in series.values() if b), default=None)}"
              + (f"; text in {ALERTS / 'dry_run.md'}" if full else ""))
        return alerts
    state.update({"tickers": new, "last_run": now_ny.isoformat(timespec="seconds")})
    _priv_write(STATE, json.dumps(state, indent=1) + "\n")
    log(f"ran: {sum(1 for t in series if series[t])} names priced, {len(alerts)} alert(s)")
    if alerts:
        _priv_write(ALERTS / f"{now_ny.date().isoformat()}.md", f"# Alerts {now_ny.isoformat(timespec='minutes')}\n\n" +
                    "\n".join(f"- {ln}" for ln in full.splitlines()) + "\n\nAn alert means look again (re-underwrite), not buy. SHADOW_ONLY.\n", append=True)
        _priv_write(HISTORY, json.dumps({"run": now_ny.isoformat(timespec="seconds"), "alerts": alerts}, default=str) + "\n", append=True)
        popup(title, dialog_text(alerts), write_page(now_ny.date()))
    return alerts


def install():
    py = sys.executable
    plist = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>{LABEL}</string>
  <key>ProgramArguments</key><array><string>{py}</string><string>-I</string><string>-B</string><string>{Path(__file__).resolve()}</string><string>run</string></array>
  <key>WorkingDirectory</key><string>{SQ.parent.parent}</string>
  <key>StartCalendarInterval</key><array>{"".join(f"<dict><key>Weekday</key><integer>{d}</integer><key>Hour</key><integer>13</integer><key>Minute</key><integer>30</integer></dict>" for d in range(1, 6))}</array>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>{ALERTS / "launchd.out"}</string>
  <key>StandardErrorPath</key><string>{ALERTS / "launchd.err"}</string>
</dict></plist>
'''
    _priv_dir()
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_text(plist)
    uid = os.getuid()
    subprocess.run(["launchctl", "bootout", f"gui/{uid}/{LABEL}"], capture_output=True)
    r = subprocess.run(["launchctl", "bootstrap", f"gui/{uid}", str(PLIST)], capture_output=True, text=True)
    print(f"wrote {PLIST}; bootstrap rc={r.returncode} {r.stderr.strip()}")


def uninstall():
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    if PLIST.exists():
        PLIST.unlink()
    print("removed")


def status():
    st = load_state()
    r = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{LABEL}"], capture_output=True, text=True)
    print("job:", "loaded" if r.returncode == 0 else "not loaded")
    print("last run:", st.get("last_run"))
    print("names tracked:", len(st.get("tickers", {})))
    if LOG.exists():
        print("log tail:\n" + "".join(LOG.read_text().splitlines(keepends=True)[-5:]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "install", "uninstall", "status", "open", "test-notify"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.dry_run)
    elif a.cmd == "install":
        install()
    elif a.cmd == "uninstall":
        uninstall()
    elif a.cmd == "status":
        status()
    elif a.cmd == "open":
        subprocess.run(["open", str(write_page(dt.datetime.now(s1.NY).date()))], check=False)
    else:
        popup("Watchlist alerts: test", "This is how an alert will look. It waits until you click.\n\n'Open details' opens the alerts page.",
              write_page(dt.datetime.now(s1.NY).date()))
