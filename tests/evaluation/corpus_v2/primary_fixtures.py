"""A genuinely verified primary -004 binding, for tests of the primary path.

`VerifiedPrimary` copies the real `src/investment_engine` byte for byte into a
clean temporary git checkout. Its processing and transport manifests
therefore equal the real ones. It then writes a temporary freeze ledger with
-004 FREEZE and GOVERNANCE entries and calls the real
`preregistration_004.binding_for` against that checkout. The binding is
verified exactly as in production. Only T4 is patched, and only during
issuance (it is otherwise undeclared).

**The canonical record store.** Production accepts only clones of the frozen
records repository on GitHub. Here each test study gets a local bare
repository that stands in for it: `frozen_record_destination` is patched to
name that repository and the frozen branch, and nothing else changes. Every
other check of `require_primary_record_destination` runs as in production.
`durable_store(name)` starts a new study, with its own canonical remote, so
tests never see each other's records. `durable_store(name, fresh=False)` is
another clone of the current study (another workstation or host).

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

from investment_engine.evaluation.corpus_v2 import binding as binding_module
from investment_engine.evaluation.corpus_v2 import records as records_module
from investment_engine.evaluation.corpus_v2 import preregistration_003 as p3
from investment_engine.evaluation.corpus_v2 import preregistration_004 as p4
from investment_engine.evaluation.corpus_v2 import provider as provider_module
from investment_engine.evaluation.corpus_v2.acquisition import transport as transport_module
from investment_engine.evaluation.corpus_v2.extraction import EXTRACTOR_CONFIG_004
from investment_engine.evaluation.corpus_v2.records import GitPublisher, RecordStore
from investment_engine.evaluation.corpus_v2.runtime import PACKAGE_ROOT, processing_manifest, transport_manifest

from tests.evaluation.corpus_v2.git_fixtures import BRANCH, IsolatedGit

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
        self.canonical = None
        self._destination = mock.patch.object(binding_module, "frozen_record_destination", self._frozen_destination)
        self._destination.start()
        return self

    def __exit__(self, *exc) -> None:
        self._destination.stop()
        self.git.__exit__(*exc)

    def _frozen_destination(self, binding):
        if self.canonical is None:
            raise ValueError("this test study has no canonical records repository")
        return p4.DurableRecordDestination(remote_url=str(self.canonical), branch=BRANCH, policy="test stand-in")

    def bare_remote(self, name: str) -> Path:
        remote = self.git.root / f"remote-{name}.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", BRANCH, str(remote)], check=True)
        return remote

    def new_study(self, name: str) -> Path:
        """A fresh canonical records repository: the frozen destination of a new, independent study."""
        self.canonical = self.bare_remote(f"canonical-{name}")
        return self.canonical

    def clone(self, name: str, *, remote: Path, branch: str = BRANCH) -> RecordStore:
        path = self.git.clone(name, remote=remote)
        return RecordStore(path, publisher=GitPublisher(path, branch=branch))

    def durable_store(self, name: str, *, fresh: bool = True) -> RecordStore:
        """A clone of the canonical records repository; with `fresh`, of a new study's."""
        if fresh or self.canonical is None:
            self.new_study(name)
        return self.clone(name, remote=self.canonical)


class NeverPublishes:
    """A publisher whose remote holds nothing: a store that is never durable in fact."""

    def sync(self):
        pass

    def publish(self, message):
        pass

    def published_bytes(self, relative):
        return None


class HidePublished(NeverPublishes):
    """A view of a durable store whose remote lacks the paths `hidden` selects.
    It publishes to the same destination as the store it views."""

    def __init__(self, published, hidden) -> None:
        self.published, self.hidden = published, hidden

    def published_bytes(self, relative):
        return None if self.hidden(relative) else self.published.published_bytes(relative)

    def destination(self):
        return self.published.destination()


def canonical_test_lock(binding, store: RecordStore):
    """Stands in for a completed label phase in tests that only need the
    canonical label lock (the price boundary): an empty canonical label set,
    locked now, written through the labels module's own writer. The full
    label phase, with its preconditions, is exercised in
    `test_primary_study`."""
    from investment_engine.evaluation.corpus_v2 import labels as labels_module

    lock = labels_module.LabelLedger(binding, primary_labeller_id=p4.OWNER_CHOICES.primary_labeller_id).lock(
        dt.datetime.now(dt.timezone.utc))
    stream = labels_module.label_stream(binding)
    with store.lease(stream):
        labels_module.append_primary_record(store, binding, stream, "LABEL_LOCK", {
            "locked_at": lock.locked_at.isoformat(), "label_set_hash": lock.label_set_hash, "record_count": lock.record_count,
        }, namespace="labels", capability=labels_module._CAPABILITY)
        store.publish("Test label lock")
    return labels_module.canonical_label_lock(binding, store)[0]


@contextmanager
def hidden_remote_view(store: RecordStore, hidden):
    """A view of `store` whose remote lacks the paths `hidden` selects, to
    test the publication checks. Only for that, the view's publisher (which
    states the same destination as the store's frozen GitPublisher) is
    accepted as a primary publisher while the context lasts."""
    with mock.patch.object(records_module, "_FROZEN_PUBLISHER_TYPES", (GitPublisher, HidePublished)):
        yield RecordStore(store.root, publisher=HidePublished(store._publisher, hidden))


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
