"""SEC transport for the metadata/snapshot slice (research only; standard library; LIVE EXECUTION UNAVAILABLE).

The transport performs one HTTP GET per harness attempt, through an injected opener, clock and sleeper. Every
study rule stays in harness_r3 unchanged: which items are requested, retries, backoff, pacing intervals, limits,
caps and what each outcome means. The transport only:
  - realizes the harness's scheduled dispatch time (its simulated `now`) on the injected clock before dispatch;
  - refuses any URL outside the approved endpoints (proposal §1, §3.1), without dispatching;
  - sends the configured User-Agent (D7). It never invents one, and rejects the placeholder;
  - never follows a redirect: a 3xx is returned as its status, which the harness treats as a final UNAVAILABLE
    (proposal §5.2, "any other HTTP status is final"). Following one is a policy question (Q-RD), not decided here;
  - bounds an attempt at the approved 30 s timeout, checked before each read of the body (Q-TO);
  - returns an interrupted or timed-out body's received bytes so that they are counted, and preserves them as a
    create-only file under the run's partial/ directory, never as evidence;
  - records each response's status, selected headers (Retry-After, Location, Content-Length, Content-Type, Date),
    bytes read and true elapsed time as a `transport_observation` ledger record before the harness records the
    attempt's end. Retry-After is recorded but not obeyed: the approved backoff is 2 s then 4 s (Q-RA).

Live execution is unavailable: `build_live_opener` refuses until D7 (a User-Agent contact) and D10 (collection
authorization) are decided and this module is changed to enable it under that authorization. Importing this module
performs no network access.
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
CHUNK = 65536
RECORDED_HEADERS = ("Retry-After", "Location", "Content-Length", "Content-Type", "Date")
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


def build_live_opener(authorization=None):
    """Unavailable until D7 and D10. When enabled it must be built with NoRedirect and an empty ProxyHandler (no
    environment proxies), and must verify the owner's recorded authorization first."""
    if not LIVE_EXECUTION_AVAILABLE:
        raise LiveExecutionUnavailable("LIVE_EXECUTION_UNAVAILABLE: " + "; ".join(LIVE_BLOCKERS))
    raise LiveExecutionUnavailable("LIVE_EXECUTION_UNAVAILABLE: no authorization verifier is implemented")


class SecTransport:
    """harness_r3.Transport-compatible: get(url) -> (response, latency)."""

    def __init__(self, *, opener, user_agent, clock, sleeper, timeout=TIMEOUT_S, chunk=CHUNK):
        self.opener, self.user_agent = opener, validate_user_agent(user_agent)
        self.clock, self.sleeper, self.timeout, self.chunk = clock, sleeper, timeout, chunk
        self.run = self.partial_dir = None
        self.dispatches = []

    def bind(self, run, partial_dir=None):
        self.run, self.partial_dir = run, partial_dir
        self.epoch, self.now0 = self.clock(), run.now

    def _scheduled(self):
        target = self.epoch + (self.run.now - self.now0)
        while True:
            d = target - self.clock()
            if d <= 0:
                return target
            self.sleeper(d)

    def _observe(self, url, **kw):
        if self.run is not None:
            self.run.log("transport_observation", url=url, **kw)

    def _keep_partial(self, url, data):
        if not data or self.partial_dir is None:
            return None
        os.makedirs(self.partial_dir, exist_ok=True)
        attempt = max([e.get("attempt", 0) for e in self.run.ledger if e.get("type") == "attempt_start"
                       and e.get("url") == url] or [0])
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

    def get(self, url):
        target = self._scheduled()
        if not approved_url(url):
            self._observe(url, status=None, outcome="SOURCE_RESTRICTED", bytes=0, elapsed_s=0.0, headers={})
            return ("SOURCE_RESTRICTED", b""), 0.0
        req = urllib.request.Request(url, headers={"User-Agent": self.user_agent, "Accept-Encoding": "identity"},
                                     method="GET")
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
        partial = self._keep_partial(url, body) if outcome in ("timeout", "connection") else None
        end = self.clock()
        self._observe(url, status=status, outcome=outcome or ("ok" if status == 200 else "status"), bytes=len(body),
                      elapsed_s=round(end - start, 6), headers=headers, partial=partial,
                      exceeded_timeout=(end - start) > self.timeout)
        latency = end - target
        if outcome in ("timeout", "connection"):
            return (outcome, body), latency
        return (("ok", body) if status == 200 else (status, body)), latency
