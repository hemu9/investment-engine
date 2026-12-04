"""Clock-driven acquisition for the metadata/snapshot slice: an adapter over the frozen harness_r3.Run (research only).

Repairs the timing defects reproduced against dec43ae (reproduce_timing.py, output_reproduce_timing.txt). In dec43ae
the harness advanced a simulated `now` (at most the 30 s timeout per attempt) and the transport slept until that
simulated time. When actual time ran ahead of the simulation (a slow read, a late wake-up, slow storage), the transport
dispatched immediately but the ledger recorded the simulated time, and limits were checked against it:
  - a 40.05 s attempt was accounted as 30 s, so a retry was dispatched after 35 s of actual time under a 35 s
    threshold, recorded at 32 s;
  - a wait that overslept by 1 s was recorded as on time, so a request was dispatched at 1.2 s under a 0.5 s
    threshold, recorded at 0.2 s;
  - an overrun on a session's last request was under-counted in the session's elapsed time.

ClockedRun keeps every harness_r3 decision rule (planning, caps, limits, retries, outcomes, accounting) and changes
only where time comes from:
  - the run timeline is t0 + actual time since the session started, read from the injected clock at every ledger
    record and every limit check. It never runs backwards. Nothing is capped: an attempt's full actual duration,
    every wait (including an oversleep) and all processing and storage time are consumed elapsed time (§9.1, R2-10);
  - the earliest permitted dispatch (`scheduled_t`) follows actual recorded events: the approved backoff runs from the
    recorded end of the previous attempt of that item, and the approved spacing from the latest observed dispatch,
    carried across sessions (§9.1);
  - the run waits on the actual clock, then rechecks every limit at the actual time, then writes attempt_start (which
    must precede the request, §5.5), then the transport rechecks the time limit immediately before it dispatches.
    If that last check fails, nothing is sent: the attempt is closed as WITHDRAWN_BEFORE_DISPATCH with 0 bytes and
    the limit is recorded. harness_r3's accounting still counts that attempt record against the request limits
    (a conservative over-count, disclosed in the report); it is never described as a request sent;
  - the scheduled time and the observed dispatch time are recorded separately (attempt_start.scheduled_t,
    transport_observation.dispatch_t).

Timeout policy is separate (Q-TO, decided 2026-11-03 as reading A under the owner's delegation): the transport's reading
of the 30 s timeout decides when a read is cut, but whatever it decides, the time actually consumed is what is accounted.

Systemic-failure stop (Q-CB, decided 2026-11-03 under the owner's delegation): when attempts on 3 different items in a
row end in a timeout, a connection failure or HTTP 403, the session records systemic_stop and stops cleanly, after the
last item's recorded outcome and any final state (a 403 stays final under proposal section 5.2). Any other attempt
outcome breaks the run of failures. No per-item rule, limit, retry or backoff changes; unattempted work resumes in a
later session. It bounds what a local or systemic fault (no network, name resolution, TLS trust, or a rejected
User-Agent) can consume.

Operator stops (SR-S1): pipeline.py turns the first SIGINT or SIGTERM into `stop_requested`. The attempt in flight
completes and is recorded; before the next dispatch (and again after any wait) the run records operator_stop and
stops cleanly, so its consumption stays known and a later session can resume. A second signal aborts as before.

Unknown consumption is unchanged: an attempt with no recorded end, or a session with no recorded stop, leaves the
totals UNKNOWN and every later request STOPPED: ACCOUNTING_UNKNOWN. No recovery disposition is implemented.
"""
import harness_r3 as H3

WITHDRAWN = "WITHDRAWN_BEFORE_DISPATCH"
RECHECK_AFTER_WAIT = True           # negative controls switch these off
GATE_BEFORE_DISPATCH = True
SYSTEMIC_STOP = True
SYSTEMIC_ITEMS = 3                  # Q-CB: different items in a row
SYSTEMIC_RULE = "Q-CB: attempts on 3 different items in a row ended in timeout, connection or HTTP 403"


def systemic_outcome(outcome):
    return outcome in ("timeout", "connection") or outcome == 403


def carried_dispatch(ledger, session):
    """The latest dispatch recorded by any earlier session, on the run timeline: the later of each attempt_start's
    time and its observed dispatch time. Inter-session gaps are not on the timeline, so spacing carried this way is
    never shorter in actual time than the recorded spacing."""
    ts = [e["t"] for e in ledger if e["type"] == "attempt_start" and e["session"] != session]
    ts += [e["dispatch_t"] for e in ledger if e["type"] == "transport_observation" and e["session"] != session
           and isinstance(e.get("dispatch_t"), (int, float))]
    return max(ts) if ts else None


class ClockedRun(H3.Run):
    def __init__(self, cases, transport, ledger, store, *, clock, sleeper, clock_label=None, **kw):
        super().__init__(cases, transport, ledger, store, **kw)
        self.clock, self.sleeper, self.clock_label = clock, sleeper, clock_label
        self.t0, self.epoch, self.last_dispatch = self.now, None, None
        self.stop_requested = None
        self.failure_streak, self.systemic_stop = [], None     # Q-CB

    # -- time
    def observe(self):
        """The run timeline now: t0 + actual time since this session started (never backwards)."""
        if self.epoch is not None:
            t = self.t0 + (self.clock() - self.epoch)
            if t > self.now:
                self.now = t
        return self.now

    def timeline(self, clock_value):
        return self.t0 + (clock_value - self.epoch)

    def wait_until(self, target):
        while True:
            d = target - self.observe()
            if d <= 0:
                return
            self.sleeper(d)

    def log(self, type_, **kw):
        self.observe()
        if type_ == "session_start":                 # harness_r3 records carried_dispatch from attempt_start only
            kw["carried_dispatch_observed"] = self.last_dispatch
            kw["clock"] = self.clock_label
        super().log(type_, **kw)

    def blocked(self, case):
        self.observe()
        return super().blocked(case)

    def elapsed_limit(self):
        """The only limit that can change between the pre-dispatch check and the dispatch: elapsed time."""
        a = self.acct()
        if a["closed_elapsed"] + (self.observe() - a["current_start"]) >= self.cfg["elapsed_seconds"]:
            return "LIMIT: ELAPSED"
        return None

    def operator_stop(self):
        if self.stop_requested:
            self.log("operator_stop", signal=self.stop_requested)
            raise H3.CleanStop()

    def note_outcome(self, url, outcome):
        """Q-CB: extends the run of systemic failures, or ends it."""
        self.failure_streak = self.failure_streak + [url] if systemic_outcome(outcome) else []

    def systemic_stop_check(self):
        items = list(dict.fromkeys(self.failure_streak))
        if SYSTEMIC_STOP and len(items) >= SYSTEMIC_ITEMS:
            self.systemic_stop = items
            self.log("systemic_stop", items=items, rule=SYSTEMIC_RULE)
            raise H3.CleanStop()

    # -- acquisition (harness_r3.Run.acquire with time taken from the clock; every rule otherwise unchanged)
    def acquire(self, case, url, kind):
        if url in self.reuse:
            r = self.reuse[url]
            self.log("reused", case=case, url=url, state=r["state"], reason=r["reason"])
            return ("BODY" if r["state"] == "REUSED_BODY" else r["state"]), r["body"], "REUSED"
        prior = self.acct()
        if url in prior["final"]:
            st = prior["final"][url]
            body = self.store.files.get(self.raw_names.get(url)) if url in self.raw_names else None
            if st in H3.BODY_STATES and body is None:
                return "RAW_BODY_MISSING", None, "PRIOR_SESSION"
            return st, body, "PRIOR_SESSION"
        stored = any(e["type"] == "attempt_end" and e["url"] == url and e["outcome"] == "ok" for e in self.ledger)
        if stored and url in self.raw_names:
            return "BODY", self.store.files[self.raw_names[url]], "STORED_UNSETTLED"
        while True:
            done = self.acct()["attempts"].get(url, 0)
            if done >= self.cfg["max_attempts"]:
                return self.final(case, url, "UNAVAILABLE"), None, "FRESH"
            why = self.blocked(case)
            if why:
                self.log("not_attempted", case=case, url=url, reason=why)
                return why, None, None
            if self.stop_after is not None and self.session_requests >= self.stop_after:
                raise H3.CleanStop()
            self.operator_stop()
            target = self.observe()
            if done:
                ends = [e["t"] for e in self.ledger if e["type"] == "attempt_end" and e["url"] == url]
                if ends:
                    target = max(target, max(ends) + self.cfg["backoff"][min(done, len(self.cfg["backoff"])) - 1])
            if self.last_dispatch is not None:
                target = max(target, self.last_dispatch + self.cfg["min_interval"])
            self.wait_until(target)
            self.operator_stop()
            why = self.blocked(case) if RECHECK_AFTER_WAIT else None      # at the actual time, after the wait
            if why:
                self.log("not_attempted", case=case, url=url, reason=why, scheduled_t=round(target, 6))
                return why, None, None
            attempt = done + 1
            self.log("attempt_start", case=case, url=url, attempt=attempt, scheduled_t=round(target, 6))
            self.session_requests += 1
            resp, obs = self.transport.get(url, attempt=attempt,
                                           gate=self.elapsed_limit if GATE_BEFORE_DISPATCH else None)
            o = dict(obs)
            for k in ("dispatch_clock", "end_clock"):
                v = o.pop(k, None)
                o[k.replace("_clock", "_t")] = None if v is None else round(self.timeline(v), 6)
            if o.get("dispatch_t") is not None:
                self.last_dispatch = max(self.last_dispatch or o["dispatch_t"], o["dispatch_t"])
            self.log("transport_observation", url=url, attempt=attempt, **o)
            if resp[0] == WITHDRAWN:
                self.log("attempt_end", case=case, url=url, attempt=attempt, outcome=WITHDRAWN, bytes=0,
                         sha256=H3.sha256_bytes(b""), raw=None)
                self.log("not_attempted", case=case, url=url, reason=resp[1])
                return resp[1], None, None
            outcome, body = resp
            raw = self.store.put(url, body) if outcome == "ok" else None
            self.log("attempt_end", case=case, url=url, attempt=attempt, outcome=str(outcome), bytes=len(body),
                     sha256=H3.sha256_bytes(body), raw=raw)
            self.note_outcome(url, outcome)
            if outcome == "ok":
                self.raw_names[url] = raw
                return "BODY", body, "FRESH"
            if outcome == 404 and kind == "concept":
                return self.final(case, url, "NO_SUCH_CONCEPT"), None, "FRESH"
            retryable = outcome in H3.RETRYABLE or (isinstance(outcome, int) and (outcome == 429 or 500 <= outcome < 600))
            if not retryable or attempt >= self.cfg["max_attempts"]:
                state = self.final(case, url, "UNAVAILABLE")
                self.systemic_stop_check()              # after the final state is recorded
                return state, None, "FRESH"
            self.systemic_stop_check()                  # before any retry

    def run(self):
        self.epoch = self.clock()
        self.last_dispatch = carried_dispatch(self.ledger, self.session)
        return super().run()
