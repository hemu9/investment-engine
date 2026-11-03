"""Self-review reproduction (2026-11-02, against 7dc85a6): an enabled live run could never connect (SR-N1).

Run from the repository root:  python3 -I diagnostics/comparison_metadata_snapshot/reproduce_selfreview5.py
Network blocked throughout; nothing can leave this machine. pipeline.py imports netblock for every command, so a live
run would use the real urllib opener (transport.live_handlers) with sockets still blocked. netblock raises
NetworkBlocked, a RuntimeError and not an OSError, so SecTransport.get does not record it as a connection failure: it
propagates from inside the attempt, after attempt_start was written. The attempt then has no end, its consumption is
UNKNOWN, and every later session of the run is STOPPED: ACCOUNTING_UNKNOWN. Flipping LIVE_EXECUTION_AVAILABLE alone
would therefore have poisoned the first authorized run on its first request.

Reproduced directly with the committed modules: the real live opener's handlers, SecTransport, clocked.ClockedRun and
durable storage_r2, on transport_checks' S01 fixture (a synthetic CIK). The opener is built from
transport.live_handlers(), exactly as the enabled build_live_opener builds it; the flag itself is not changed. The
first blocked operation is socket.create_connection, so no name is resolved and no packet is sent.

This script exercises the condition, not pipeline.py: it still prints REPRODUCED after the repair, which is in
pipeline.live_io (netblock.lift() once the enabled opener is built) and is checked by transport_checks T13c.
"""
import os
import shutil
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netblock  # noqa: E402
import slice_fixtures_r2 as FX2  # noqa: E402
import harness_r3 as H3  # noqa: E402
import storage_r2 as ST2  # noqa: E402
import transport as TR  # noqa: E402
import transport_fakes as F  # noqa: E402
import clocked as CL  # noqa: E402


def main():
    assert all(b for _, b in netblock.proof()), "network entry points must be blocked"
    s01 = next(s for s in FX2.scenarios() if s["id"].startswith("S01"))
    root = tempfile.mkdtemp(prefix="tmp_selfreview5_", dir=HERE)
    try:
        binding = {"run_id": "RUN-REPRO-N1", "authorization": "AUTH-SYNTHETIC", "config": dict(H3.D6_CONFIG),
                   "T": H3.T.isoformat(), "cases": [["S01", 1]], "code_pins": {}, "input_pins": {"fixtures": "synthetic"}}
        opened = ST2.open_run(root, binding, H3.accounting, "S1")
        clock = F.FakeClock()
        tr = TR.SecTransport(opener=urllib.request.build_opener(*TR.live_handlers()),
                             user_agent="Synthetic Repro synthetic-contact@invalid.test", clock=clock,
                             partial_dir=opened["store"].partial)
        run = CL.ClockedRun(s01["cases"], tr, opened["ledger"], opened["store"], clock=clock,
                            sleeper=F.FakeSleeper(clock), session="S1", authorization="AUTH-SYNTHETIC")
        try:
            run.run()
            raised = None
        except Exception as e:                     # what an operator would see: the process ends with a traceback
            raised = e
        recs, _, _ = ST2.read_ledger(ST2.layout(root, "RUN-REPRO-N1")["ledger"])
        acct = H3.accounting(recs, "AFTER")
        starts = [r for r in recs if r["type"] == "attempt_start"]
        ends = [r for r in recs if r["type"] == "attempt_end"]
        ok = (isinstance(raised, netblock.NetworkBlocked) and not isinstance(raised, OSError) and len(starts) == 1
              and not ends and len(acct["unknown_bytes"]) == 1 and acct["unknown_elapsed"] == ["session S1: no session_stop"])
        lines = ["Self-review reproduction SR-N1 at 7dc85a6 (current modules; network blocked; nothing sent).", "",
                 f"{'REPRODUCED' if ok else 'NOT REPRODUCED'}  SR-N1 with the real live opener and sockets blocked by the "
                 f"netblock that pipeline.py always imports, the first attempt raises instead of ending",
                 f"    raised: {type(raised).__name__}: {raised} (an OSError: {isinstance(raised, OSError)})",
                 f"    ledger: {len(starts)} attempt_start, {len(ends)} attempt_end; unknown bytes {acct['unknown_bytes']};"
                 f" unknown elapsed {acct['unknown_elapsed']}",
                 "    consequence: every later session of the run is STOPPED: ACCOUNTING_UNKNOWN (fail closed)",
                 f"    network entry points still blocked afterwards: {all(b for _, b in netblock.proof())}"]
        sys.stdout.write("\n".join(lines) + "\n")
        return 0 if ok else 1
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
