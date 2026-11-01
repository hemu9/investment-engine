"""Reproduction of two owner-reported defects against the UNCHANGED storage component (head 5918620).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_storage_r1.py
Synthetic only; network blocked. storage.py and storage_driver.py are run unmodified (sha256-pinned), each session in
a fresh child process, in temporary roots under this directory that are removed afterwards. Observations are read
from the durable ledger bytes, not only from the driver's report.
"""
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked in this offline reproduction")


socket.socket = socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked

HERE = os.path.dirname(os.path.abspath(__file__))
PINS = {"storage.py": "4d862a9f8be67720fcb68f16b20c68eb60f2da69e50c315dd1135a2914f63545",
        "storage_driver.py": "46068cd054fa41219a14000396537945b21c3dfd61d8a77647845a2a5a8febfd",
        "storage_checks.py": "080d85d140ea4710374d4fc580feb86b560c70291711c18b7588924abb73dc92",
        "output_storage.txt": "e9e80e124a840f0869f44a5bf23f5cd36ec0d1534db2706643208886ced13f56"}
for _n, _w in PINS.items():
    with open(os.path.join(HERE, _n), "rb") as _f:
        if hashlib.sha256(_f.read()).hexdigest() != _w:
            raise SystemExit(f"storage artifact {_n} changed")
DRIVER = os.path.join(HERE, "storage_driver.py")
LEDGER = os.path.join("diagnostics", "comparison_metadata_snapshot", "ledger.jsonl")
LINES, REPRODUCED = [], []


def item(label, ok, observed):
    REPRODUCED.append(ok)
    LINES.append(f"{'REPRODUCED' if ok else 'NOT REPRODUCED'}  {label}")
    LINES.extend(f"    {x}" for x in observed)


def child(root, *args):
    p = subprocess.run([sys.executable, "-I", DRIVER, "--root", root] + [str(a) for a in args], capture_output=True,
                       text=True, timeout=120)
    return p.returncode, (json.loads(p.stdout) if p.stdout.strip() else None)


def records(root):
    with open(os.path.join(root, LEDGER), "rb") as f:
        return [json.loads(x) for x in f.read().split(b"\n") if x]


def starts(recs):
    return [r for r in recs if r["type"] == "attempt_start"]


roots = []


def new_root():
    roots.append(tempfile.mkdtemp(prefix="tmp_repro_storage_", dir=HERE))
    return roots[-1]


try:
    # 1a interrupted session S1, reopened with the same default ID S1 at t0 = 1000.
    root = new_root()
    child(root, "--fault", "ledger:before:attempt_start:3")
    before = len(starts(records(root)))
    rc, out = child(root, "--t0", 1000.0)
    recs = records(root)
    s1_starts = [r for r in recs if r["type"] == "session_start" and r["session"] == "S1"]
    s1_stops = [r for r in recs if r["type"] == "session_stop" and r["session"] == "S1"]
    sent = len(starts(recs)) - before
    ctl = new_root()
    child(ctl, "--fault", "ledger:before:attempt_start:3")
    cb = len(starts(records(ctl)))
    child(ctl, "--session", "S2", "--t0", 1000.0)
    ctl_sent = len(starts(records(ctl))) - cb
    item("1a reused ID S1 after an interrupted S1: recovery reports no permission, yet requests are sent",
         out["report"]["permits_requests"] is False and sent == 27 and (len(s1_starts), len(s1_stops)) == (2, 1)
         and ctl_sent == 0,
         [f"reopen as S1: permits_requests {out['report']['permits_requests']}; new requests in the ledger {sent}",
          f"ledger: S1 session_start records {len(s1_starts)}, S1 session_stop records {len(s1_stops)}",
          f"control reopened as S2: new requests {ctl_sent}"])
    # 1b three clean invocations all named S1, stopping after two requests, elapsed threshold 0.5 s.
    root = new_root()
    t0, times = 0.0, []
    for _ in range(3):
        child(root, "--t0", t0, "--stop-after", 2, "--config", json.dumps({"elapsed_seconds": 0.5}))
        recs = records(root)
        t0 = [r["t"] for r in recs if r["type"] == "session_stop"][-1]
    times = [r["t"] for r in starts(records(root))]
    item("1b repeated ID S1 bypasses carried elapsed accounting and spacing",
         times == [0.0, 0.2, 0.25, 0.45, 0.5, 0.7],
         [f"dispatch times: {times}", "spacing 0.05 s at each restart; a 0.5 s threshold crossed with requests still sent"])
    # 2 a fresh run bound to AUTH-SECOND-SYNTHETIC, stopping after one request.
    root = new_root()
    child(root, "--authorization", "AUTH-SECOND-SYNTHETIC", "--stop-after", 1)
    recs = records(root)
    bound = recs[0]["authorization"]
    sess = [r["authorization"] for r in recs if r["type"] == "session_start"]
    item("2 session_start authorization differs from the binding",
         bound == "AUTH-SECOND-SYNTHETIC" and sess == ["AUTH-SYNTHETIC"],
         [f"run_binding authorization {bound}; session_start authorization {sess}"])
finally:
    for r in roots:
        shutil.rmtree(r)

out = ["Reproduction against the unchanged storage component (5918620). Synthetic only; network blocked.",
       "Storage artifacts verified byte-for-byte: " + ", ".join(f"{k} {v[:12]}" for k, v in PINS.items()), ""]
out += LINES + ["", f"{sum(REPRODUCED)} of {len(REPRODUCED)} reported defects reproduced."]
sys.stdout.write("\n".join(out) + "\n")
sys.exit(0 if all(REPRODUCED) else 1)
