"""WL-1 daily alert (WL1-AM-6, owner decision 2026-11-17, after AL-1). SHADOW_ONLY: an alert means "look again", never "buy".

    python3 -I -B diagnostics/six_q/wl1/alert.py run [--dry-run]   process new closes; one Mac notification if anything fired
    python3 -I -B diagnostics/six_q/wl1/alert.py install           install the launchd job (weekdays 13:30 local, and at login)
    python3 -I -B diagnostics/six_q/wl1/alert.py uninstall         remove it
    python3 -I -B diagnostics/six_q/wl1/alert.py status            last run, recent alerts, job state
    python3 -I -B diagnostics/six_q/wl1/alert.py test-notify       send one test notification

Rules (AL1_RESULTS.md, owner-approved defaults):
  universe  the private watchlist (~/investment-engine-private/watchlist.json); this file holds no names
  drop      a completed close at or below 70% of the highest close in Yahoo's 1-year range (about 251 sessions);
            fires once, re-arms when the close is back within 15% of that high (AL-1 rule R30)
  level     the watchlist's frozen-gate price level (weekly.py build): fires when the close crosses to the "hit" side
            (at or below a "would pass every gate" level; at or above a "stops passing" level); re-arms on the other side
  stale     a level whose figures are more than 120 days old is marked stale in the alert
  bunching  every alert from one run arrives as one notification; details go to the private alerts folder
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


def notify(title, msg):
    script = ["-e", "on run argv", "-e", "display notification (item 2 of argv) with title (item 1 of argv)", "-e", "end run"]
    subprocess.run(["osascript", *script, title, msg], check=False, timeout=30)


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
            notify("Watchlist alert check failed", f"{type(e).__name__}: {str(e)[:150]}")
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
        notify(title, msg)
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
    ap.add_argument("cmd", choices=["run", "install", "uninstall", "status", "test-notify"])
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
    else:
        notify("Watchlist alerts are set up", "This is a test. Alerts arrive here after the US close when a rule fires.")
