"""Negative-control wrapper: `pipeline_mutants.py NAME <pipeline args>` applies one unsafe change, then runs pipeline.main.
Used only by integration_checks.py. Synthetic only; network blocked."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netblock  # noqa: E402,F401
import pipeline as PL  # noqa: E402

name = sys.argv.pop(1)
if name == "synthetic_guard_off":                  # the synthetic/live mode check skipped (as in render mode)
    orig_check = PL.check_freeze
    PL.check_freeze = lambda freeze, mode: orig_check(freeze, "render")
elif name == "fresh_fallback":
    orig_verify = PL.H3.verify_reuse
    PL.H3.verify_reuse = lambda *a: {u: r for u, r in orig_verify(*a).items() if r["state"] != "REUSE_REFUSED"}
elif name == "render_via_durable_ledger":
    def durable(frozen):
        root = frozen["raw_dir"]
        for _ in range(4):
            root = os.path.dirname(root)
        path = os.path.join(root, "diagnostics", "comparison_metadata_snapshot", "ledger.jsonl")
        recs, _, last = PL.ST2.read_ledger(path)
        return PL.ST2.DurableLedger(path, recs, last, frozen["binding"]["authorization"])
    PL.W.render_ledger = durable
elif name == "default_authorization":
    orig_init = PL.H3.Run.__init__

    def init(self, *a, **k):
        k["authorization"] = "AUTH-SYNTHETIC"
        orig_init(self, *a, **k)
    PL.H3.Run.__init__ = init
elif name == "t0_reset":
    if "--t0" in sys.argv:
        sys.argv[sys.argv.index("--t0") + 1] = "0"
elif name == "last_stop_rule":                      # the fe2630c rule: the last recorded stop, limits not preferred
    def last_stop(ledger, url, max_attempts):
        ends = {(e["session"], e["attempt"]) for e in ledger if e["type"] == "attempt_end" and e["url"] == url}
        starts = [e for e in ledger if e["type"] == "attempt_start" and e["url"] == url]
        if any((e["session"], e["attempt"]) not in ends for e in starts):
            return "INTERRUPTED_ATTEMPT"
        stops = [e["reason"] for e in ledger if e["type"] == "not_attempted" and e["url"] == url]
        if stops:
            return stops[-1]
        if starts:
            return f"UNFINISHED: RETRIES_REMAINING ({len(starts)} of {max_attempts} attempts recorded)"
        return "UNFINISHED: NOT_REACHED"
    PL.W.unfinished_state = last_stop
elif name == "stopped_not_unfinished":
    orig_uw = PL.W.unfinished_work
    PL.W.unfinished_work = lambda c: [x for x in orig_uw(c) if not str(x[1]).startswith("STOPPED")]
# -- acceptance_checks.py controls (2026-11-02) --------------------------------------------------------------------
elif name == "no_point_of_use_pins":               # pins, runtime and re-derivation not checked at the point of use
    PL.check_candidate_at_use = lambda cand, root: []
elif name == "no_publication_refusal":             # a run may append to a ledger whose artifacts are published
    PL.published = lambda root: []
elif name == "dec43ae_timing":                     # time from the simulated schedule, at most 30 s per attempt
    def observe(self):
        return self.now

    def wait_until(self, target):
        self.now = max(self.now, target)
    orig_log = PL.CL.ClockedRun.log

    def log(self, type_, **kw):
        if type_ == "transport_observation" and kw.get("dispatched"):
            self.now += min(kw.get("elapsed_s") or 0.0, self.cfg["timeout"])
        orig_log(self, type_, **kw)
    PL.CL.ClockedRun.observe, PL.CL.ClockedRun.wait_until, PL.CL.ClockedRun.log = observe, wait_until, log
elif name == "no_authorization_check":             # the authorization record not required to name this freeze and run
    PL.check_authorization = lambda auth, freeze, freeze_sha: []
elif name == "render_any_preregistration":         # render without binding the preregistration to the run
    orig_render = PL.W.render
    PL.W.render = lambda root, ri=None, expected_freeze_sha256=None: orig_render(root, ri)
elif name == "no_stop_handlers":                   # SR-S1 reverted: an operator signal ends the process mid-attempt
    PL.install_stop_handlers = lambda run: (lambda: None)
else:
    raise SystemExit(f"unknown mutant {name}")
sys.exit(PL.main(sys.argv[1:]))
