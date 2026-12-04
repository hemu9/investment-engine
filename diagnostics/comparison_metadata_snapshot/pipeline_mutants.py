"""Negative-control wrapper: `pipeline_mutants.py NAME <pipeline args>` applies one unsafe change, then runs pipeline.main.
Used only by the check suites (integration_checks.py, acceptance_checks.py). Synthetic only; network blocked."""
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
# -- self-review round 7 controls (2026-11-03) ---------------------------------------------------------------------
elif name == "t0_in_live":                         # SR7-1 reverted: --t0 accepted in live mode
    PL.TEST_ONLY_OPTIONS = (("--storage-fault", "storage_fault"),)
elif name == "any_run_id":                         # SR7-2 reverted: any non-empty run ID, including a path
    import re
    PL.RUN_ID_FORM = re.compile(r".+", re.S)
elif name == "duplicate_keys_last_wins":           # SR7-3 reverted: json.loads keeps the last of duplicated keys
    PL.no_duplicate_keys = dict
elif name == "py_only_pins":                       # SR7-4 reverted: only .py files, resolved paths only (1733e07)
    def loaded_repo_modules(repo=None):
        root = os.path.realpath(repo or PL.PN.REPO)
        out = {}
        for m in list(sys.modules.values()):
            f = getattr(m, "__file__", None)
            if not f or not f.endswith(".py"):
                continue
            real = os.path.realpath(f)
            if real.startswith(root + os.sep) and os.path.isfile(real):
                out[os.path.relpath(real, root)] = PL.PN.sha_file(real)
        return dict(sorted(out.items()))
    PL.PN.loaded_repo_modules = loaded_repo_modules
elif name == "no_shadow_check":                    # SR7-5 reverted: standard-library names not checked
    PL.PN.stdlib_shadows = lambda repo=None: []
elif name == "no_sighup_handler":                  # SR7-6 reverted: SIGINT and SIGTERM only
    import signal
    PL.STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM)
elif name == "any_identifier_text":                # SR7-7 reverted: session and authorization IDs of any text
    import re
    PL.SESSION_ID_FORM = re.compile(r".+", re.S)
    PL.authorization_id_form = lambda aid: True
# -- self-review round 9 controls (2026-11-03) ---------------------------------------------------------------------
elif name == "isolation_not_required":             # SR9-1 reverted: a real document runs without python3 -I
    PL.process_isolated = lambda: True
elif name == "tls_trust_not_checked":              # SR9-2 reverted: the trust store is not checked before a live run
    PL.tls_trust_problems = lambda: []
elif name == "test_hooks_with_real_live_io":       # SR10-1 reverted: test hooks may be combined with the real live I/O
    PL.test_hooks_with_real_live_io = lambda: False
# -- owner decisions taken under delegation (2026-11-03) -----------------------------------------------------------
elif name == "no_systemic_stop":                   # Q-CB reverted: no stop after systemic failures
    PL.CL.SYSTEMIC_STOP = False
elif name == "no_bytecode_check":                  # SR11-1 reverted: cached bytecode not compared with its source
    PL.PN.cached_bytecode_mismatches = lambda repo=None: []
else:
    raise SystemExit(f"unknown mutant {name}")
sys.exit(PL.main(sys.argv[1:]))
