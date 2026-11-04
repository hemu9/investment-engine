"""SEC transport for the metadata/snapshot slice (research only; standard library; live execution gated by E-1).

Revision 2 (2026-11-02). Revision 1 (dec43ae, sha256 95ebe5b9…) realized the harness's simulated schedule by sleeping
until it and measured latency from it; when actual time ran ahead, it dispatched late while the ledger recorded the
simulated time (reproduce_timing.py). Scheduling, waiting and limit checks now live in clocked.ClockedRun, on the
actual clock. This module only performs one GET per attempt and reports what it observed.

The transport:
  - refuses any URL outside the approved endpoints (proposal §1, §3.1), without dispatching;
  - calls the run's gate immediately before dispatch, after every preparation step (the attempt_start record is
    already written); if the gate names a limit, nothing is sent and WITHDRAWN_BEFORE_DISPATCH is returned;
  - sends the configured User-Agent (D7). It never invents one, and rejects the placeholder;
  - never follows a redirect: a 3xx is returned as its status, which the harness treats as a final UNAVAILABLE
    (proposal §5.2, "any other HTTP status is final"). Following one is a policy question (Q-RD), not decided here;
  - applies the timeout reading decided as Q-TO A (2026-11-03, under the owner's delegation): 30 s passed to urllib
    (each blocking socket operation) and a 30 s total per attempt checked before each read of the body, so a single
    blocking read can run past it and is cut afterwards. Whatever this policy decides, the run accounts the time
    actually consumed;
  - returns an interrupted or timed-out body's received bytes so that they are counted, and preserves them as a
    create-only file under the run's partial/ directory, never as evidence;
  - reports each response's status, selected headers (Retry-After, Location, Content-Length, Content-Type, Date),
    bytes read, its observed dispatch and end clock values and true elapsed time. Retry-After is recorded but not
    obeyed: the approved backoff is 2 s then 4 s (Q-RA, settled by D6).

Live execution is gated by LIVE_EXECUTION_AVAILABLE, the owner's decision E-1. While it is False, `build_live_opener`
refuses outright. While it is True, it still refuses without a D10 authorization record, and pipeline.py has first
verified the execution freeze (which carries the D7 User-Agent), the record naming it, every pin, the runtime, the TLS
trust store and the run location. Neither state authorizes a run by itself. Importing this module performs no network
access.
"""
import http.client
import os
import re
import socket
import urllib.error
import urllib.request

LIVE_EXECUTION_AVAILABLE = False
LIVE_BLOCKERS = ("D7: no SEC User-Agent contact has been decided", "D10: collection is not authorized")
PLACEHOLDER_USER_AGENTS = frozenset({"investment-engine-research contact@example.com"})
TIMEOUT_S = 30.0                      # D6, per attempt
TIMEOUT_POLICY = ("Q-TO A (decided 2026-11-03): 30 s per blocking socket operation, and 30 s total per attempt "
                  "checked before each body read; a read in progress is not interrupted")
CHUNK = 65536
RECORDED_HEADERS = ("Retry-After", "Location", "Content-Length", "Content-Type", "Date")
WITHDRAWN = "WITHDRAWN_BEFORE_DISPATCH"
APPROVED = (
    re.compile(r"https://data\.sec\.gov/submissions/CIK[0-9]{10}\.json"),
    re.compile(r"https://data\.sec\.gov/submissions/[A-Za-z0-9._-]+\.json"),
    re.compile(r"https://data\.sec\.gov/api/xbrl/companyconcept/CIK[0-9]{10}/us-gaap/"
               r"(Revenues|RevenueFromContractWithCustomerExcludingAssessedTax)\.json"),
)


class LiveExecutionUnavailable(RuntimeError):
    pass


class UserAgentRefused(ValueError):
    pass


def approved_url(url):
    return isinstance(url, str) and any(p.fullmatch(url) for p in APPROVED)


def validate_user_agent(ua):
    """Structural checks only. Whether the contact is the right one is the owner's decision (D7)."""
    if not isinstance(ua, str) or not ua.strip():
        raise UserAgentRefused("USER_AGENT_MISSING")
    if ua in PLACEHOLDER_USER_AGENTS:
        raise UserAgentRefused("USER_AGENT_PLACEHOLDER")
    if any(ord(ch) < 32 or ord(ch) > 126 for ch in ua) or len(ua) > 200:
        raise UserAgentRefused("USER_AGENT_MALFORMED")
    return ua


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Returning None makes urllib raise the 3xx as an HTTPError: no redirect is followed."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def live_handlers():
    """What the live opener must be built from once enabled: no redirect, and no proxy taken from the environment."""
    return [urllib.request.ProxyHandler({}), NoRedirect()]


def build_live_opener(authorization=None):
    """Refuses while LIVE_EXECUTION_AVAILABLE is False. Setting it True is E-1, the owner's one-line change; it changes
    this file's pin, so it is made before the candidate and execution freeze that D10 cites are built, and reviewed
    with them. pipeline.verify_for_run has already verified the freeze, the authorization record naming it, every
    pin, the runtime, the D7 User-Agent, the TLS trust store and the run location before this is called; this function
    checks only that it was handed a D10 authorization record. Certificate verification is urllib's default; no
    redirect is followed and no proxy is taken from the environment."""
    if not LIVE_EXECUTION_AVAILABLE:
        raise LiveExecutionUnavailable("LIVE_EXECUTION_UNAVAILABLE: " + "; ".join(LIVE_BLOCKERS))
    if not (isinstance(authorization, dict) and authorization.get("decision") == "D10"):
        raise LiveExecutionUnavailable("LIVE_EXECUTION_UNAVAILABLE: no D10 authorization record supplied")
    return urllib.request.build_opener(*live_handlers())


class SecTransport:
    """get(url, attempt, gate) -> (response, observation). The caller logs the observation and owns all timing."""

    def __init__(self, *, opener, user_agent, clock, partial_dir=None, timeout=TIMEOUT_S, chunk=CHUNK):
        self.opener, self.user_agent = opener, validate_user_agent(user_agent)
        self.clock, self.partial_dir, self.timeout, self.chunk = clock, partial_dir, timeout, chunk
        self.dispatches = []

    def _keep_partial(self, url, attempt, data):
        if not data or self.partial_dir is None:
            return None
        os.makedirs(self.partial_dir, exist_ok=True)
        # Named by URL and attempt number, so equivalent runs name it identically (no ledger position).
        base, n = f"{url.rsplit('/', 1)[-1]}.attempt{attempt}.interrupted", 1
        while os.path.exists(os.path.join(self.partial_dir, f"{base}.{n}")):
            n += 1
        path = os.path.join(self.partial_dir, f"{base}.{n}")
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        try:
            view = memoryview(data)
            while view:
                view = view[os.write(fd, view):]
            os.fsync(fd)
        finally:
            os.close(fd)
        return os.path.basename(path)

    def _read(self, fp, start):
        chunks = []
        while True:
            if self.clock() - start >= self.timeout:
                return b"".join(chunks), "timeout"
            try:
                b = fp.read(self.chunk)
            except (socket.timeout, TimeoutError):
                return b"".join(chunks), "timeout"
            except http.client.IncompleteRead as e:
                chunks.append(e.partial or b"")
                return b"".join(chunks), "connection"
            except (ConnectionError, OSError, http.client.HTTPException, ValueError):
                return b"".join(chunks), "connection"
            if not b:
                return b"".join(chunks), None
            chunks.append(b)

    @staticmethod
    def _not_sent(outcome, reason=None):
        return {"dispatched": False, "status": None, "outcome": outcome, "reason": reason, "bytes": 0,
                "elapsed_s": 0.0, "headers": {}, "dispatch_clock": None, "end_clock": None}

    def get(self, url, attempt=1, gate=None):
        if not approved_url(url):
            return ("SOURCE_RESTRICTED", b""), self._not_sent("SOURCE_RESTRICTED")
        req = urllib.request.Request(url, headers={"User-Agent": self.user_agent, "Accept-Encoding": "identity"},
                                     method="GET")
        why = gate() if gate is not None else None          # immediately before dispatch, after all preparation
        if why:
            return (WITHDRAWN, why), self._not_sent(WITHDRAWN, why)
        start = self.clock()
        self.dispatches.append((url, start))
        status, headers, fp, outcome = None, {}, None, None
        try:
            fp = self.opener.open(req, timeout=self.timeout)
            status = getattr(fp, "status", None) or fp.getcode()
        except urllib.error.HTTPError as e:
            fp, status = e, e.code
        except urllib.error.URLError as e:
            outcome = "timeout" if isinstance(e.reason, (socket.timeout, TimeoutError)) else "connection"
        except (socket.timeout, TimeoutError):
            outcome = "timeout"
        except (ConnectionError, OSError, http.client.HTTPException):
            outcome = "connection"
        body, cut = b"", None
        if fp is not None:
            hdrs = getattr(fp, "headers", None) or {}
            headers = {h: hdrs.get(h) for h in RECORDED_HEADERS if hdrs.get(h) is not None}
            body, cut = self._read(fp, start)
            try:
                fp.close()
            except Exception:                                     # closing never changes the outcome
                pass
            cl = headers.get("Content-Length")
            if cut is None and cl is not None and cl.isdigit() and int(cl) != len(body):
                cut = "connection"
        if cut:
            outcome = cut
        partial = self._keep_partial(url, attempt, body) if outcome in ("timeout", "connection") else None
        end = self.clock()
        obs = {"dispatched": True, "status": status, "outcome": outcome or ("ok" if status == 200 else "status"),
               "bytes": len(body), "elapsed_s": round(end - start, 6), "headers": headers, "partial": partial,
               "exceeded_timeout": (end - start) > self.timeout, "dispatch_clock": start, "end_clock": end}
        if outcome in ("timeout", "connection"):
            return (outcome, body), obs
        return (("ok", body) if status == 200 else (status, body)), obs
