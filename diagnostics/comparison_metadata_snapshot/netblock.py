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


socket.socket.connect = socket.socket.connect_ex = _blocked
socket.create_connection = socket.getaddrinfo = _blocked
urllib.request.urlopen = _blocked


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
