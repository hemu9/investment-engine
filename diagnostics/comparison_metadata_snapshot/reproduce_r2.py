"""Reproduction of two owner-reported defects against the UNCHANGED revision-2 harness (head e13a2b3).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_r2.py
Synthetic only; network blocked before any import. harness_r2.py and slice_fixtures_r2.py are imported unmodified
and must match the pins below. Each item states the defect by hand and reports whether it reproduces.
"""
import hashlib
import os
import socket
import sys
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in this offline reproduction")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
R2_PINS = {   # byte-for-byte revision-2 files at e13a2b3
    "harness_r2.py": "42b07142d30834cd1b9172d5746c3608981f962f7127afb3b8ceb2629769a1ce",
    "slice_fixtures_r2.py": "353b5069955cee1af168d01e2a88f64901f4cbb18daa569b73217988f44d886e",
    "checks_r2.py": "257118911de5cbcfd36f1a0d4f3cea20fe85a64711b43583f74671642e273d35",
    "output_r2.txt": "3fe94f7bb2d132ed0e73c0fbbfcad78d992f610c38c83f4d55734fe23c3df476",
}
for _n, _w in R2_PINS.items():
    with open(os.path.join(HERE, _n), "rb") as _f:
        if hashlib.sha256(_f.read()).hexdigest() != _w:
            raise SystemExit(f"revision-2 file {_n} changed")
sys.path.insert(0, HERE)
import slice_fixtures_r2 as FX2  # noqa: E402  (imported before the harness puts the pilot directory on sys.path)
import harness_r2 as H2  # noqa: E402

LINES, REPRODUCED = [], []


def item(label, reproduced, observed):
    REPRODUCED.append(reproduced)
    LINES.append(f"{'REPRODUCED' if reproduced else 'NOT REPRODUCED'}  {label}")
    LINES.extend(f"    {x}" for x in observed)


def run(sc, *, ledger=None, store=None, session="S1", t0=0.0, stop_after=None):
    return H2.Run(sc["cases"], H2.Transport(sc["specs"]), [] if ledger is None else ledger, store or H2.RawStore(),
                  session=session, t0=t0, config=sc.get("config"), stop_after_requests=stop_after).run()


# 1 A 10-Q listing dated 2026-09-30 (U(D) = 2026-10-01T04:59:59Z > T) is reported as a determined non-member.
c, s = FX2.case("M2", 101, [FX2.L("101-A1", "2026-02-10"), FX2.L("101-Q1", "2026-09-30", form="10-Q", rd="2026-06-30")],
                rev=[FX2.F(*FX2.FY25, 100, "101-A1", "2026-02-10")], rfc=None)
r = run({"cases": [c], "specs": s})
res = r.results["M2"]
mem = res["membership"]
line = next(x.strip() for x in H2.report(r) if "U_s known members" in x)
item("1 unresolved availability recorded as determined non-membership; U_s determination COMPLETE",
     res["final"]["E"] == "2025-12-31" and mem["non_members"] == ["101-Q1"] and mem["unresolved"] == []
     and res["U_s_determination"] == ("COMPLETE", []),
     [f"final {res['final']['outcome']} {res['final']['E']}; members {mem['members']}; non-members "
      f"{mem['non_members']}; unresolved {mem['unresolved']}; determination {res['U_s_determination']}",
      f"report: {line[:150]}"])

# 2 Six sequential sessions on corrected S14, each stopping cleanly after one request, each resumed at the
# preceding session's ending time: pacing is not carried across sessions.
s14 = next(x for x in FX2.scenarios() if x["id"].startswith("S14"))
ledger, store, t0, sends = [], H2.RawStore(), 0.0, []
for i in range(1, 7):
    rr = run(s14, ledger=ledger, store=store, session=f"S{i}", t0=t0, stop_after=1)
    t0 = [e["t"] for e in ledger if e["type"] == "session_stop" and e["session"] == f"S{i}"][-1]
sends = [e["t"] for e in ledger if e["type"] == "attempt_start"]
gaps = [round(b - a, 6) for a, b in zip(sends, sends[1:])]
item("2 pacing not carried across clean restarts (requests 0.05 s apart)",
     sends == [0.0, 0.05, 0.1, 0.15, 0.2, 0.25],
     [f"request start times: {sends}", f"gaps: {gaps} (approved minimum spacing 0.2 s)",
      f"URLs: {[e['url'].rsplit('/', 1)[-1] for e in ledger if e['type'] == 'attempt_start']}"])

out = ["Reproduction against the unchanged revision-2 harness (e13a2b3). Synthetic only; network blocked.",
       "Revision-2 files verified byte-for-byte: " + ", ".join(f"{k} {v[:12]}" for k, v in R2_PINS.items()), ""]
out += LINES + ["", f"{sum(REPRODUCED)} of {len(REPRODUCED)} reported defects reproduced."]
sys.stdout.write("\n".join(out) + "\n")
sys.exit(0 if all(REPRODUCED) else 1)
