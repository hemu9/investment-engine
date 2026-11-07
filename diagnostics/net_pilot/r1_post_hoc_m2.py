"""NET pilot, R1 disclosure: the post-hoc movement M-2.

NOT preregistered. Defined on 2026-11-07 UTC AFTER the price series was
fetched and rule M-1 (`R0_PREREGISTRATION.md`) was applied, because M-1
selected an older decline while the series' highest close is recent. M-2 is
recorded so a second cutoff can be frozen before any filing is read; it is
selected with knowledge of the prices and is labelled so everywhere.

M-2: H = the session with the series' highest completed-session close
(earliest on ties); the movement is from H to the lowest close after H
through L (earliest on ties). T2 = 16:00 America/New_York on H.

Reuses the frozen `price_event.py` loader unchanged. Usage:

    python3 -I diagnostics/net_pilot/r1_post_hoc_m2.py
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import price_event as pe  # noqa: E402  (frozen at R0, not modified)

OUT = pe.HERE / "r1_post_hoc_m2.json"


def main() -> None:
    entry, payload = pe._load_verified()
    result = payload["chart"]["result"][0]
    fetch_date_ny = dt.datetime.fromisoformat(entry["fetched_at_utc"]).astimezone(pe.NY).date()
    sessions = []
    for i, ts in enumerate(result.get("timestamp") or []):
        closes = result["indicators"]["quote"][0].get("close") or []
        if i >= len(closes) or closes[i] is None:
            continue
        day = dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).astimezone(pe.NY).date()
        if day < fetch_date_ny:
            sessions.append((day, closes[i]))
    sessions.sort()
    h_day, h_close = max(sessions, key=lambda s: (Fraction(s[1]), -s[0].toordinal()))
    after = [s for s in sessions if s[0] > h_day]
    if not after:
        raise SystemExit("no session after the highest close")
    low_day, low_close = min(after, key=lambda s: (Fraction(s[1]), s[0].toordinal()))
    last_day, last_close = sessions[-1]
    decline = (Fraction(h_close) - Fraction(low_close)) / Fraction(h_close)
    t2 = dt.datetime.combine(h_day, dt.time(16, 0), tzinfo=pe.NY)
    out = {
        "rule_id": "NET_PILOT_M2_POST_HOC",
        "status": "POST_HOC: defined after the price series was fetched and M-1 applied; not preregistered",
        "price_source_sha256": entry["sha256"],
        "high_H": {"date": h_day.isoformat(), "close": str(h_close)},
        "lowest_after_H": {"date": low_day.isoformat(), "close": str(low_close)},
        "decline_exact_fraction": pe._frac(decline),
        "decline_percent_rounded_2dp": pe._pct2(decline),
        "L": {"date": last_day.isoformat(), "close": str(last_close)},
        "movement_in_progress_at_L": low_day == last_day,
        "T2_america_new_york": t2.isoformat(),
        "T2_utc": t2.astimezone(dt.timezone.utc).isoformat(),
    }
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
