"""Reproduction of the timing defects against the reviewed checkpoint dec43ae (transport loaded from git; synthetic).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_timing.py
Network blocked. transport.py and transport_fakes.py as committed at dec43ae are read with `git show`, written to
temporary modules in this directory (removed afterwards) and imported under their own names, so this reproduction
is independent of later edits. harness_r3.py and storage_r2.py are frozen and unchanged since dec43ae; their hashes
are printed. The fixture is transport_checks.py's S01 scenario, run exactly as transport_checks.run() runs it.

  1  slow body: the first submissions response connects in 0.05 s and its body read takes 40 s; a normal successful
     retry follows; elapsed_seconds = 35. The second request must not start.
  2  late wake-up: the ordinary S01 responses; elapsed_seconds = 0.5; a sleeper that overshoots every requested wait
     by 1 s. The second request must not start.
  3  final-request overrun: the 40 s body read is the session's last request (a clean stop follows). 40.05 s of
     actual elapsed time must not be accounted as 30 s.
"""
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMIT = "dec43ae13be3cc5180115d2d36d398bf59d3c3ec"
sys.path.insert(0, HERE)
import netblock  # noqa: E402,F401
import slice_fixtures_r2 as FX2  # noqa: E402
import harness_r3 as H3  # noqa: E402
import storage_r2 as ST2  # noqa: E402


def load_from_git(name):
    src = subprocess.run(["git", "-C", REPO, "show", f"{COMMIT}:diagnostics/comparison_metadata_snapshot/{name}.py"],
                         capture_output=True, check=True).stdout
    tmp = os.path.join(HERE, f"tmp_{name}_dec43ae.py")
    with open(tmp, "wb") as f:
        f.write(src)
    try:
        spec = importlib.util.spec_from_file_location(name, tmp)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod                     # transport_fakes imports `transport`: it must get this one
        spec.loader.exec_module(mod)
    finally:
        os.remove(tmp)
    return mod, hashlib.sha256(src).hexdigest()


TR, TR_SHA = load_from_git("transport")
F, F_SHA = load_from_git("transport_fakes")
UA = "Synthetic Transport Check synthetic-contact@invalid.test"
LINES, OK = [], []


class OvershootSleeper(F.FakeSleeper):
    def __call__(self, d):
        super().__call__(d + 1.0)


def to_script(specs, latency=0.05):
    """transport_checks.to_script, for the S01 shapes used here."""
    return {url: [("ok", r[1], {}, latency) if r[0] == "ok" else ("status", r[0], r[1], {}, latency) for r in seq]
            for url, seq in specs.items()}


def run(root, cases, script, *, config=None, stop_after=None, sleeper_cls=None):
    """transport_checks.run() at dec43ae, with an optional sleeper class."""
    clock = F.FakeClock(0.0)
    sleeper = (sleeper_cls or F.FakeSleeper)(clock)
    opener, handler = F.scripted_opener(script, clock)
    tr = TR.SecTransport(opener=opener, user_agent=UA, clock=clock, sleeper=sleeper)
    binding = {"run_id": "RUN-REPRO-TIMING", "authorization": "AUTH-SYNTHETIC",
               "config": dict(H3.D6_CONFIG, **(config or {})), "T": H3.T.isoformat(),
               "cases": [[c["name"], c["cik"]] for c in cases], "code_pins": {}, "input_pins": {"fixtures": "synthetic"}}
    opened = ST2.open_run(root, binding, H3.accounting, "S1")
    r = H3.Run(cases, tr, opened["ledger"], opened["store"], session="S1", authorization="AUTH-SYNTHETIC", t0=0.0,
               config=config, stop_after_requests=stop_after)
    tr.bind(r, partial_dir=opened["store"].partial)
    r.run()
    return r, tr, clock


def item(label, ok, observed):
    OK.append(ok)
    LINES.append(f"{'REPRODUCED' if ok else 'NOT REPRODUCED'}  {label}")
    LINES.extend(f"    {x}" for x in observed)


def main():
    s01 = next(s for s in FX2.scenarios() if s["id"].startswith("S01"))
    sub1 = FX2.surl(1)
    body = s01["specs"][sub1][0][1]
    roots = []
    try:
        # 1 slow body read, then a normal retry, under a 35 s elapsed threshold
        roots.append(tempfile.mkdtemp(prefix="tmp_repro_timing_", dir=HERE))
        sc = dict(to_script(s01["specs"]), **{sub1: [("ok", body, {}, 0.05, 40.0), ("ok", body, {}, 0.05)]})
        r, tr, clock = run(roots[-1], s01["cases"], sc, config={"elapsed_seconds": 35.0})
        disp = [round(t, 6) for _, t in tr.dispatches]
        starts = [e["t"] for e in r.ledger if e["type"] == "attempt_start"]
        item("1 slow body (40 s read), elapsed_seconds 35: a second request is dispatched after 35 s of actual time",
             len(disp) >= 2 and disp[1] >= 35.0 and starts[1] < 35.0,
             [f"actual dispatch times {disp[:2]}; recorded attempt_start t {starts[:2]}",
              f"submissions state {r.meta['S01']['recent_state']}; session status {r.status}"])
        # 2 late wake-ups: every wait overshoots by 1 s, under a 0.5 s elapsed threshold
        roots.append(tempfile.mkdtemp(prefix="tmp_repro_timing_", dir=HERE))
        r, tr, clock = run(roots[-1], s01["cases"], to_script(s01["specs"]), config={"elapsed_seconds": 0.5},
                           sleeper_cls=OvershootSleeper)
        disp = [round(t, 6) for _, t in tr.dispatches]
        starts = [e["t"] for e in r.ledger if e["type"] == "attempt_start"]
        item("2 late wake-up (+1 s per wait), elapsed_seconds 0.5: a second request is dispatched after 0.5 s of actual "
             "time", len(disp) >= 2 and disp[1] >= 0.5 and starts[1] < 0.5,
             [f"actual dispatch times {disp[:2]}; recorded attempt_start t {starts[:2]}",
              f"requests dispatched {len(disp)}; final fake-clock time {round(clock(), 6)}"])
        # 3 final-request overrun
        roots.append(tempfile.mkdtemp(prefix="tmp_repro_timing_", dir=HERE))
        r, tr, clock = run(roots[-1], s01["cases"], dict(to_script(s01["specs"]),
                                                         **{sub1: [("ok", body, {}, 0.05, 40.0)]}), stop_after=1)
        a = H3.accounting(r.ledger, "AFTER")
        obs = [e for e in r.ledger if e["type"] == "transport_observation"]
        item("3 final-request overrun: 40.05 s of actual elapsed time is accounted as 30 s",
             round(a["closed_elapsed"], 6) == 30.0 and round(clock(), 6) == 40.05,
             [f"accounted closed elapsed {round(a['closed_elapsed'], 6)}; actual clock span {round(clock(), 6)}; "
              f"observation elapsed_s {obs[0]['elapsed_s'] if obs else None}"])
    finally:
        for d in roots:
            shutil.rmtree(d, ignore_errors=True)
    out = [f"Reproduction of the timing defects against dec43ae ({COMMIT}). Synthetic only; network blocked.",
           f"transport.py at dec43ae sha256 {TR_SHA}; transport_fakes.py at dec43ae sha256 {F_SHA}",
           f"harness_r3.py sha256 {hashlib.sha256(open(os.path.join(HERE, 'harness_r3.py'), 'rb').read()).hexdigest()} "
           f"(frozen); storage_r2.py sha256 "
           f"{hashlib.sha256(open(os.path.join(HERE, 'storage_r2.py'), 'rb').read()).hexdigest()} (frozen)", ""]
    out += LINES + ["", f"{sum(OK)} of {len(OK)} defects reproduced."]
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if all(OK) else 1


if __name__ == "__main__":
    sys.exit(main())
