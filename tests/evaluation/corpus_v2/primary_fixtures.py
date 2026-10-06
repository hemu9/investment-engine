"""A genuinely verified primary -004 binding, for tests of the primary path.

`VerifiedPrimary` copies the real `src/investment_engine` byte for byte into a
clean temporary git checkout. Its processing and transport manifests
therefore equal the real ones. It then writes a temporary freeze ledger with
-004 FREEZE and GOVERNANCE entries and calls the real
`preregistration_004.binding_for` against that checkout. The binding is
verified exactly as in production. Only T4 is patched, and only during
issuance (it is otherwise undeclared).

Network boundaries are faked at the lowest level only:

- `urllib.request.urlopen` inside the frozen `HttpTransport`;
- the frozen provider's SDK client.

Every check above them is real."""

from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from investment_engine.evaluation.corpus_v2 import preregistration_003 as p3
from investment_engine.evaluation.corpus_v2 import preregistration_004 as p4
from investment_engine.evaluation.corpus_v2 import provider as provider_module
from investment_engine.evaluation.corpus_v2.acquisition import transport as transport_module
from investment_engine.evaluation.corpus_v2.extraction import EXTRACTOR_CONFIG_004
from investment_engine.evaluation.corpus_v2.records import RecordStore
from investment_engine.evaluation.corpus_v2.runtime import PACKAGE_ROOT, processing_manifest, transport_manifest

from tests.evaluation.corpus_v2.git_fixtures import IsolatedGit

T4 = dt.datetime(2026, 10, 10, 12, tzinfo=dt.timezone.utc)


def write_ledger(directory: Path, *extra: dict) -> Path:
    entries = json.loads(p3.FREEZE_LEDGER_PATH.read_text())["entries"]
    path = directory / "ledger.json"
    path.write_text(json.dumps({"entries": entries + [dict(e, entry_sequence=len(entries) + i + 1) for i, e in enumerate(extra)]}))
    return path


def freeze_entries(content_hash: str, processing: str, transport: str, **freeze_overrides) -> tuple[dict, dict]:
    freeze = {"preregistration_id": p4.PREREGISTRATION_ID, "entry_type": "FREEZE", "validity": "VALID", "commit_sha": "4" * 40,
              "content_hash": content_hash, "processing_identity": processing, "transport_identity": transport,
              "declared_preregistered_at": T4.isoformat(), "earliest_server_side_record_at": (T4 - dt.timedelta(hours=1)).isoformat()}
    freeze.update(freeze_overrides)
    governance = {"preregistration_id": p4.PREREGISTRATION_ID, "entry_type": "GOVERNANCE", "content_hash": content_hash,
                  "processing_identity": processing, "transport_identity": transport}
    return freeze, governance


def clean_package_checkout(root: Path) -> tuple[Path, Path]:
    """A committed, clean byte-for-byte copy of the real package."""
    package = root / "src" / "investment_engine"
    shutil.copytree(PACKAGE_ROOT, package, ignore=shutil.ignore_patterns("__pycache__", ".*"))
    (root / ".gitignore").write_text("__pycache__/\n")
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "frozen copy"], check=True)
    return root, package


class VerifiedPrimary:
    def __enter__(self) -> "VerifiedPrimary":
        self.git = IsolatedGit().__enter__()
        self.repository, self.package = clean_package_checkout(self.git.root / "frozen-checkout")
        self.processing = processing_manifest(self.package).sha256
        self.transport = transport_manifest(self.package).sha256
        assert self.processing == processing_manifest().sha256 and self.transport == transport_manifest().sha256
        with mock.patch.object(p4, "PREREGISTERED_AT", T4):
            self.content_hash = p4.content_hash_004()
            self.ledger = write_ledger(self.git.root, *freeze_entries(self.content_hash, self.processing, self.transport))
            self.binding = p4.binding_for(path=self.ledger, package_root=self.package, repository_root=self.repository)
        return self

    def __exit__(self, *exc) -> None:
        self.git.__exit__(*exc)

    def durable_store(self, name: str) -> RecordStore:
        return self.git.durable_store(name, isolated=True)


class NeverPublishes:
    """A publisher whose remote holds nothing: a store that is never durable in fact."""

    def sync(self):
        pass

    def publish(self, message):
        pass

    def published_bytes(self, relative):
        return None


class HidePublished(NeverPublishes):
    """A view of a durable store whose remote lacks the paths `hidden` selects."""

    def __init__(self, published, hidden) -> None:
        self.published, self.hidden = published, hidden

    def published_bytes(self, relative):
        return None if self.hidden(relative) else self.published.published_bytes(relative)


class _FakeHttpResponse:
    def __init__(self, status: int, headers: dict, body: bytes) -> None:
        self.status, self._headers, self._body = status, headers, body
        self.headers = self

    def get(self, name, default=None):
        return self._headers.get(name.lower(), default)

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> None:
        return None


@contextmanager
def network(responder):
    """Fakes the network under the frozen HttpTransport: `responder(url)`
    returns a `TransportResponse`-like object (status, headers, body). The
    real transport, its class and its manifest are untouched."""
    requested = []

    def fake_urlopen(request, timeout=None):
        url = request.full_url
        requested.append((url, request.get_header("User-agent")))
        response = responder(url)
        return _FakeHttpResponse(response.status, dict(response.headers), response.body)

    with mock.patch.object(transport_module.urllib.request, "urlopen", fake_urlopen), \
            mock.patch.object(transport_module.time, "sleep", lambda seconds: None):
        yield requested


class _StubMessages:
    def __init__(self, respond) -> None:
        self._respond = respond
        self.calls = 0

    def create(self, **request):
        self.calls += 1
        return self._respond(request)


class _StubMessage:
    def __init__(self, data: dict) -> None:
        self._data = data

    def to_dict(self) -> dict:
        return self._data


@contextmanager
def frozen_provider_stub(items_for_request):
    """Fakes only the SDK client inside the real, frozen
    `AnthropicMessagesProvider` class: `primary_extract_document` still builds
    the provider itself through `provider._frozen_provider`, and the real
    `call` method still runs. `items_for_request` returns the development
    items, or a string to send verbatim as the response text. Yields the
    stub's call counter."""

    def respond(request):
        items = items_for_request(request["messages"][0]["content"])
        return _StubMessage({
            "id": "msg_primary_stub", "model": EXTRACTOR_CONFIG_004.model_id, "stop_reason": "end_turn",
            "content": [{"type": "text", "text": items if isinstance(items, str) else json.dumps({"developments": items})}],
            "usage": {"input_tokens": 100, "output_tokens": 10},
        })

    messages = _StubMessages(respond)

    def build() -> provider_module.AnthropicMessagesProvider:
        provider = provider_module.AnthropicMessagesProvider.__new__(provider_module.AnthropicMessagesProvider)
        provider._anthropic = object()
        provider._client = type("StubClient", (), {"messages": messages})()
        provider.provider_id = provider_module.provider_id_for(provider_module.FROZEN_ANTHROPIC_SDK_VERSION)
        return provider

    with mock.patch.object(provider_module, "_frozen_provider", build):
        yield messages
