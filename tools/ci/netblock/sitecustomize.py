"""CI only: block outbound network connections for the whole test run.

Loaded automatically when this directory is on PYTHONPATH (Python imports
`sitecustomize` at start-up). Any test that tries to reach the network
fails loudly, so NETWORK stays an explicit category (tests/categories.py)
rather than a hidden dependency. Local Unix-domain sockets are unaffected.
"""

import socket

_INET = {socket.AF_INET, socket.AF_INET6}
_original_connect = socket.socket.connect
_original_connect_ex = socket.socket.connect_ex


class NetworkBlockedError(OSError):
    pass


def _blocked(*_args, **_kwargs):
    raise NetworkBlockedError("network access is blocked during CI test runs (tools/ci/netblock)")


def _connect(self, address):
    if self.family in _INET:
        _blocked()
    return _original_connect(self, address)


def _connect_ex(self, address):
    if self.family in _INET:
        _blocked()
    return _original_connect_ex(self, address)


socket.socket.connect = _connect
socket.socket.connect_ex = _connect_ex
socket.create_connection = _blocked
socket.IE_NETWORK_BLOCKED = True
