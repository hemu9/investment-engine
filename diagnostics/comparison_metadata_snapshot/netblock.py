"""Blocks network access for the offline campaign tooling. Import before anything else.

Imports ssl, http.client and urllib.request first, then replaces the socket connection entry points, so that the
standard library still imports (ssl subclasses socket.socket) while any attempt to connect, resolve a name or open
a URL raises. Synthetic only.
"""
import http.client  # noqa: F401
import socket
import ssl  # noqa: F401
import urllib.request


class NetworkBlocked(RuntimeError):
    pass


def _blocked(*a, **k):
    raise NetworkBlocked("network access is blocked in the offline campaign tooling")


# getattr: older offline drivers replace socket.socket itself with a blocking function before importing this module.
_ORIGINAL = {"connect": getattr(socket.socket, "connect", None), "connect_ex": getattr(socket.socket, "connect_ex", None),
             "create_connection": socket.create_connection, "getaddrinfo": socket.getaddrinfo,
             "urlopen": urllib.request.urlopen}


def block():
    socket.socket.connect = socket.socket.connect_ex = _blocked
    socket.create_connection = socket.getaddrinfo = _blocked
    urllib.request.urlopen = _blocked


def lift():
    """Restores the standard library's entry points. Called only by pipeline.live_io, after every point-of-use check
    has passed and the enabled live opener (LIVE_EXECUTION_AVAILABLE, D10) has been built; never by any check or
    synthetic path. Without it an enabled live run would raise NetworkBlocked inside its first attempt and leave that
    attempt without an end (self-review finding SR-N1). Never call proof() after lift(): proof() really connects."""
    socket.socket.connect, socket.socket.connect_ex = _ORIGINAL["connect"], _ORIGINAL["connect_ex"]
    socket.create_connection, socket.getaddrinfo = _ORIGINAL["create_connection"], _ORIGINAL["getaddrinfo"]
    urllib.request.urlopen = _ORIGINAL["urlopen"]


def is_blocked():
    """Inspects the entry points without calling any of them."""
    return (socket.socket.connect is _blocked and socket.socket.connect_ex is _blocked and
            socket.create_connection is _blocked and socket.getaddrinfo is _blocked and
            urllib.request.urlopen is _blocked)


block()


def proof():
    """-> list of (entry point, blocked?) observed by actually trying each one."""
    out = []
    for label, fn in (("socket.connect", lambda: socket.socket().connect(("192.0.2.1", 443))),
                      ("create_connection", lambda: socket.create_connection(("192.0.2.1", 443))),
                      ("getaddrinfo", lambda: socket.getaddrinfo("data.sec.gov", 443)),
                      ("urlopen", lambda: urllib.request.urlopen("https://data.sec.gov/"))):
        try:
            fn()
            out.append((label, False))
        except Exception as e:                  # this block, or an older module's block installed later
            out.append((label, "network access is blocked" in str(e)))
    return out
