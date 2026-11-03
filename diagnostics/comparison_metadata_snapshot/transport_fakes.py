"""Offline test doubles for transport.py: a fake clock and sleeper, and a scripted urllib handler.

The scripted handler is installed in a real urllib OpenerDirector (with transport.NoRedirect and an empty
ProxyHandler), so urllib's own redirect, error-processing and HTTPError machinery runs. Only the socket layer is
replaced: `https_open` answers from a script and never connects. Synthetic only.
"""
import base64
import http.client
import io
import os
import socket
import urllib.error
import urllib.request
import urllib.response

import transport as TR


class FakeClock:
    def __init__(self, t=0.0):
        self.t = float(t)

    def __call__(self):
        return self.t

    def advance(self, d):
        self.t += d                     # exact: rounding here could stall a sub-microsecond scheduling wait


class FakeSleeper:
    """Advances the fake clock by the requested wait plus `overshoot` (a late wake-up)."""

    def __init__(self, clock, overshoot=0.0):
        self.clock, self.slept, self.overshoot = clock, [], overshoot

    def __call__(self, d):
        self.slept.append(round(d, 6))
        self.clock.advance(d + self.overshoot)


class Generated:
    """A generated synthetic body: prefix + fill * size + suffix, materialized only when served (large-scale tests)."""

    def __init__(self, prefix, fill, size, suffix):
        self.prefix, self.fill, self.size, self.suffix = prefix, fill, size, suffix

    def __bytes__(self):
        return self.prefix + self.fill * self.size + self.suffix

    @classmethod
    def from_spec(cls, g):
        return cls(base64.b64decode(g["prefix"]), g["fill"].encode(), int(g["size"]), base64.b64decode(g["suffix"]))


def materialize(body):
    return bytes(body) if isinstance(body, Generated) else body


class FakeBody(io.RawIOBase):
    """Serves `data` in reads; advances the clock per read; optionally fails after `fail_after` bytes."""

    def __init__(self, data, clock, per_read=0.0, read_size=None, fail_after=None, fail=None):
        self.data, self.pos, self.clock, self.per_read = data, 0, clock, per_read
        self.read_size, self.fail_after, self.fail = read_size, fail_after, fail

    def readable(self):
        return True

    def read(self, n=-1):
        if self.fail_after is not None and self.pos >= self.fail_after:
            raise self.fail
        self.clock.advance(self.per_read)
        size = len(self.data) - self.pos if n is None or n < 0 else n
        if self.read_size:
            size = min(size, self.read_size)
        if self.fail_after is not None:
            size = min(size, self.fail_after - self.pos)
        b = self.data[self.pos:self.pos + size]
        self.pos += len(b)
        return b


def headers_of(d):
    m = http.client.HTTPMessage()
    for k, v in (d or {}).items():
        m[k] = v
    return m


class ScriptHandler(urllib.request.BaseHandler):
    """script: url -> list of behaviours, consumed one per request (the last repeats). Behaviours:
       ("ok", body, headers, latency, per_read, read_size)       ("status", code, body, headers, latency)
       ("connect_timeout", latency)  ("connect_refused",)        ("reset", body, fail_after, headers, latency)
       ("incomplete", partial, headers)  ("short", body, declared_length)
       ("die",)  the process dies inside the request, after dispatch (os._exit(77)): consumption is never recorded
       ("ok_after_signal", signal_names, body, headers, latency)  the process receives each named signal (for example
              "SIGINT", as an operator's Ctrl-C) inside the request, after dispatch; then the response is served
    Bodies may be bytes or Generated.
    """
    handler_order = 100

    def __init__(self, script, clock, prior=None):
        # prior: url -> attempts already recorded in earlier sessions, so a resumed run continues the script where
        # the recorded attempts left it (a real server keeps no per-process script position).
        self.script, self.clock, self.requests, self.prior = script, clock, [], dict(prior or {})

    def https_open(self, req):
        url = req.full_url
        self.requests.append((url, dict(req.header_items())))
        seq = self.script.get(url, [("status", 404, b"", {}, 0.05)])
        n = self.prior.get(url, 0) + sum(1 for u, _ in self.requests if u == url) - 1
        b = seq[min(n, len(seq) - 1)]
        kind = b[0]
        b = tuple(materialize(x) for x in b)
        if kind == "die":
            os._exit(77)
        if kind == "ok_after_signal":
            import signal
            for name in b[1].split(","):
                os.kill(os.getpid(), getattr(signal, name))
            b, kind = ("ok",) + tuple(b[2:]), "ok"
        if kind == "connect_timeout":
            self.clock.advance(b[1])
            raise urllib.error.URLError(socket.timeout("timed out"))
        if kind == "connect_refused":
            raise urllib.error.URLError(ConnectionRefusedError("refused"))
        if kind == "ok":
            _, body, hdrs, latency, per_read, read_size = (list(b) + [None] * 6)[:6]
            self.clock.advance(latency or 0.0)
            fp, code, hdrs = FakeBody(body, self.clock, per_read or 0.0, read_size), 200, dict(hdrs or {})
        elif kind == "status":
            _, code, body, hdrs, latency = (list(b) + [None] * 5)[:5]
            self.clock.advance(latency or 0.0)
            fp, hdrs = FakeBody(body or b"", self.clock), dict(hdrs or {})
        elif kind == "reset":
            _, body, fail_after, hdrs, latency = (list(b) + [None] * 5)[:5]
            self.clock.advance(latency or 0.0)
            fp, code, hdrs = FakeBody(body, self.clock, fail_after=fail_after,
                                      fail=ConnectionResetError("reset by peer")), 200, dict(hdrs or {})
        elif kind == "incomplete":
            _, partial, hdrs = (list(b) + [None] * 3)[:3]
            fp, code, hdrs = FakeBody(partial, self.clock, fail_after=len(partial),
                                      fail=http.client.IncompleteRead(b"")), 200, dict(hdrs or {})
        elif kind == "short":
            _, body, declared = b
            fp, code, hdrs = FakeBody(body, self.clock), 200, {"Content-Length": str(declared)}
        else:
            raise ValueError(kind)
        resp = urllib.response.addinfourl(fp, headers_of(hdrs), url, code)
        resp.msg = "scripted"
        return resp


def scripted_opener(script, clock, follow_redirects=False, prior=None):
    handler = ScriptHandler(script, clock, prior)
    handlers = [urllib.request.ProxyHandler({}), handler]
    if not follow_redirects:
        handlers.insert(1, TR.NoRedirect())
    return urllib.request.build_opener(*handlers), handler
