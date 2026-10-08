"""Append-only, hash-chained study record streams (Corpus V2 -004, F3/F5).

A `RecordStore` holds named streams of immutable records, such as one stream
per extraction identity or one acquisition stream per company.

- **Records.** Each record has a sequence number, a kind, a JSON payload,
  the writer, a timestamp, the previous record's hash and its own canonical
  hash. Reading a stream re-verifies the whole chain, so an edited, removed
  or reordered record is detected.
- **Writes.** Files are written once, through an atomic link, and never
  overwritten or deleted.
- **Blobs.** Raw bytes are stored once, addressed by their sha256.

**Claims.** `lease(stream)` gives one caller at a time exclusive ownership of
a stream, across threads (an in-process lock) and across processes (an
`fcntl.flock` on a per-stream lock file). Appending requires holding the
lease. Callers must re-read the stream after acquiring it.

**Durability.** With a `GitPublisher`, the store's root is a clone of an
owner-chosen git remote:

- `sync()` fast-forwards from the remote before any decision;
- `publish()` commits and pushes new records, never forcing.

Because the remote ref only moves forward atomically, a writer whose push is
rejected because another writer appended to the same stream drops (and
quarantines locally) its unpublished records and stops. A store without a
publisher is local only and can never serve a primary study.

**One canonical history (-004).** A primary study has exactly one durable
record history: the frozen records repository and branch.
`require_primary_record_destination` refuses any store that is not a clone
and publisher of exactly that repository and branch. It checks:

- every effective fetch URL and every effective push URL of the publisher's
  remote, after Git's own `insteadOf`/`pushInsteadOf` rewriting;
- Git's default remote-tracking refspec, so the published view is the
  remote's own branch;
- the publisher's branch.

Credentials are stripped before comparison. For a network URL, a trailing
`/` and one trailing `.git` are ignored. Nothing else is normalized, so
another owner, repository, host, scheme (including SSH), branch or push
destination is refused. So is a store whose destination cannot be
established by the frozen code itself: the store and its publisher must be
exactly the frozen `RecordStore` and `GitPublisher` classes, and the same
clone. Any number of clones and hosts may share the canonical
repository, which is how they coordinate; a second remote never restarts a
study, even one holding copied records."""

from __future__ import annotations

import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import urllib.parse
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping, Optional, Sequence

from investment_engine._immutable import canonical_hash
from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "protect_stream_prefix",
    "RecordStoreError",
    "RecordIntegrityError",
    "ConcurrentWriterError",
    "PublicationError",
    "RecordDestinationError",
    "StoredRecord",
    "RecordStore",
    "RecordDestination",
    "GitPublisher",
    "init_records_repository",
    "canonical_repository_url",
    "require_primary_record_destination",
]

_STREAM = re.compile(r"[a-z0-9][a-z0-9_.\-]*(/[a-zA-Z0-9][a-zA-Z0-9_.\-]*)*")
_KIND = re.compile(r"[A-Z][A-Z0-9_]*")
_SHA256 = re.compile(r"[0-9a-f]{64}")


class RecordStoreError(Exception):
    pass


class RecordIntegrityError(RecordStoreError):
    pass


class ConcurrentWriterError(RecordStoreError):
    pass


class PublicationError(RecordStoreError):
    pass


class RecordDestinationError(RecordStoreError, ValueError):
    """A store that is not a clone and publisher of the frozen records
    repository and branch, or whose destination cannot be established."""


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


_PROTECTED_PREFIXES: dict[str, object] = {}


def protect_stream_prefix(prefix: str, capability: object) -> None:
    """Reserves every stream under `prefix` for the module holding
    `capability`. For example, only the extraction module can write extraction
    records, so no caller can fabricate a stored attempt through `append`."""
    existing = _PROTECTED_PREFIXES.get(prefix)
    if existing is not None and existing is not capability:
        raise RecordStoreError(f"stream prefix {prefix!r} is already reserved")
    _PROTECTED_PREFIXES[prefix] = capability


@dataclass(frozen=True)
class StoredRecord:
    stream: str
    sequence: int
    kind: str
    payload: Mapping[str, Any]
    previous_record_hash: Optional[str]
    writer: str
    recorded_at: dt.datetime
    record_hash: str

    @staticmethod
    def compute_hash(
        stream: str, sequence: int, kind: str, payload: Mapping[str, Any], previous_record_hash: Optional[str],
        writer: str, recorded_at: dt.datetime,
    ) -> str:
        return canonical_hash({
            "stream": stream, "sequence": sequence, "kind": kind, "payload": payload,
            "previous_record_hash": previous_record_hash, "writer": writer, "recorded_at": recorded_at.isoformat(),
        })

    def to_json_dict(self) -> dict:
        return {
            "stream": self.stream, "sequence": self.sequence, "kind": self.kind, "payload": self.payload,
            "previous_record_hash": self.previous_record_hash, "writer": self.writer,
            "recorded_at": self.recorded_at.isoformat(), "record_hash": self.record_hash,
        }

    @classmethod
    def from_json_dict(cls, data: Mapping[str, Any]) -> "StoredRecord":
        record = cls(
            stream=data["stream"], sequence=data["sequence"], kind=data["kind"], payload=data["payload"],
            previous_record_hash=data["previous_record_hash"], writer=data["writer"],
            recorded_at=dt.datetime.fromisoformat(data["recorded_at"]), record_hash=data["record_hash"],
        )
        expected = cls.compute_hash(
            record.stream, record.sequence, record.kind, record.payload, record.previous_record_hash, record.writer,
            record.recorded_at,
        )
        if expected != record.record_hash:
            raise RecordIntegrityError(f"record {record.stream}#{record.sequence} does not match its own hash")
        return record

    def file_bytes(self) -> bytes:
        return (json.dumps(self.to_json_dict(), sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


_THREAD_LOCKS: dict[str, threading.Lock] = {}
_THREAD_LOCKS_GUARD = threading.Lock()
_HELD = threading.local()


def _held() -> set:
    if not hasattr(_HELD, "keys"):
        _HELD.keys = set()
    return _HELD.keys


def _thread_lock(key: str) -> threading.Lock:
    with _THREAD_LOCKS_GUARD:
        return _THREAD_LOCKS.setdefault(key, threading.Lock())


@contextlib.contextmanager
def _exclusive(lock_path: Path) -> Iterator[None]:
    """Exclusive ownership of `lock_path` across threads (an in-process lock)
    and processes (`fcntl.flock`). Not re-entrant."""
    key = str(lock_path)
    if key in _held():
        raise RecordStoreError(f"{lock_path.name} is already held by this thread")
    with _thread_lock(key):
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            _held().add(key)
            try:
                yield
            finally:
                _held().discard(key)
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _write_once(path: Path, data: bytes) -> None:
    """Atomic create-if-absent: a temporary file, fsynced, then hard-linked
    into place (which fails if the target exists)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.parent / f".{path.name}.{uuid.uuid4().hex}.tmp"
    with open(temporary, "xb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.link(temporary, path)
    except FileExistsError as exc:
        raise ConcurrentWriterError(f"{path} already exists; records are never overwritten") from exc
    finally:
        temporary.unlink()


class RecordStore:
    def __init__(
        self, root: Path, *, publisher: Optional["GitPublisher"] = None, clock: Callable[[], dt.datetime] = _utc_now,
    ) -> None:
        Path(root).mkdir(parents=True, exist_ok=True)
        self._root = Path(root).resolve()
        (self._root / ".locks").mkdir(exist_ok=True)
        self._publisher = publisher
        self._clock = clock
        host_file = self._root / ".locks" / "writer-host-id"
        host_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            _write_once(host_file, uuid.uuid4().hex.encode())
        except ConcurrentWriterError:
            pass
        self.host_id = host_file.read_text().strip()

    @property
    def root(self) -> Path:
        return self._root

    @property
    def durable(self) -> bool:
        return self._publisher is not None

    @property
    def writer(self) -> str:
        return f"{self.host_id}/{os.getpid()}"

    # --- streams --------------------------------------------------------------

    def _stream_dir(self, stream: str) -> Path:
        if not isinstance(stream, str) or not _STREAM.fullmatch(stream):
            raise ValueError(f"invalid stream name {stream!r}")
        return self._root / "streams" / stream

    def _lock_path(self, stream: str) -> Path:
        self._stream_dir(stream)
        return self._root / ".locks" / f"{hashlib.sha256(stream.encode()).hexdigest()}.lock"

    @contextlib.contextmanager
    def lease(self, stream: str) -> Iterator[None]:
        with _exclusive(self._lock_path(stream)):
            yield

    def holds_lease(self, stream: str) -> bool:
        return str(self._lock_path(stream)) in _held()

    def records(self, stream: str) -> tuple[StoredRecord, ...]:
        directory = self._stream_dir(stream)
        if not directory.is_dir():
            return ()
        records: list[StoredRecord] = []
        previous: Optional[str] = None
        for index, path in enumerate(sorted(p for p in directory.iterdir() if p.suffix == ".json" and not p.name.startswith("."))):
            try:
                record = StoredRecord.from_json_dict(json.loads(path.read_text(encoding="utf-8")))
            except (ValueError, KeyError, TypeError) as exc:
                raise RecordIntegrityError(f"{path} is not a valid record: {exc}") from exc
            if record.stream != stream or record.sequence != index + 1:
                raise RecordIntegrityError(f"{path} is out of sequence for stream {stream!r}")
            if path.name != f"{record.sequence:06d}-{record.kind}.json":
                raise RecordIntegrityError(f"{path} is misnamed")
            if record.previous_record_hash != previous:
                raise RecordIntegrityError(f"{path} breaks the hash chain of stream {stream!r}")
            records.append(record)
            previous = record.record_hash
        return tuple(records)

    def find(self, stream: str, record_hash: str) -> Optional[StoredRecord]:
        return next((r for r in self.records(stream) if r.record_hash == record_hash), None)

    def append(self, stream: str, kind: str, payload: Mapping[str, Any], *, capability: object = None) -> StoredRecord:
        for prefix, token in _PROTECTED_PREFIXES.items():
            if stream.startswith(prefix) and capability is not token:
                raise RecordStoreError(f"streams under {prefix!r} are written only by their owning module")
        if not self.holds_lease(stream):
            raise RecordStoreError(f"appending to {stream!r} requires holding its lease")
        if not isinstance(kind, str) or not _KIND.fullmatch(kind):
            raise ValueError(f"invalid record kind {kind!r}")
        existing = self.records(stream)
        sequence = len(existing) + 1
        previous = existing[-1].record_hash if existing else None
        recorded_at = self._clock()
        require_timezone_aware("recorded_at", recorded_at)
        plain = json.loads(json.dumps(payload, sort_keys=True))
        record = StoredRecord(
            stream=stream, sequence=sequence, kind=kind, payload=plain, previous_record_hash=previous, writer=self.writer,
            recorded_at=recorded_at,
            record_hash=StoredRecord.compute_hash(stream, sequence, kind, plain, previous, self.writer, recorded_at),
        )
        _write_once(self._stream_dir(stream) / f"{sequence:06d}-{kind}.json", record.file_bytes())
        return record

    def record_path(self, record: StoredRecord) -> Path:
        return self._stream_dir(record.stream) / f"{record.sequence:06d}-{record.kind}.json"

    def streams(self, prefix: str) -> tuple[str, ...]:
        """Every stream under `prefix` (a stream-name prefix ending in `/`)
        that holds at least one record in this clone, sorted."""
        if not prefix.endswith("/") or not _STREAM.fullmatch(prefix.rstrip("/")):
            raise ValueError(f"invalid stream prefix {prefix!r}")
        base = self._root / "streams"
        top = base / prefix.rstrip("/")
        if not top.is_dir():
            return ()
        return tuple(sorted({path.parent.relative_to(base).as_posix() for path in top.rglob("*.json")}))

    # --- blobs ------------------------------------------------------------------

    def _blob_path(self, sha256: str) -> Path:
        if not _SHA256.fullmatch(sha256):
            raise ValueError(f"invalid blob hash {sha256!r}")
        return self._root / "blobs" / sha256[:2] / sha256

    def put_blob(self, data: bytes) -> str:
        sha256 = hashlib.sha256(data).hexdigest()
        path = self._blob_path(sha256)
        if path.exists():
            if path.read_bytes() != data:
                raise RecordIntegrityError(f"blob {sha256} on disk does not match its hash")
            return sha256
        try:
            _write_once(path, data)
        except ConcurrentWriterError:
            pass
        return sha256

    def get_blob(self, sha256: str) -> bytes:
        path = self._blob_path(sha256)
        if not path.exists():
            raise RecordIntegrityError(f"blob {sha256} is missing")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha256:
            raise RecordIntegrityError(f"blob {sha256} does not match its hash")
        return data

    # --- durability -------------------------------------------------------------

    def sync(self) -> None:
        if self._publisher is not None:
            self._publisher.sync()

    def publish(self, message: str) -> None:
        if self._publisher is not None:
            self._publisher.publish(message)

    def destination(self) -> "RecordDestination":
        """Where this store's records are published. Raises
        RecordDestinationError for a local store, or for a publisher that
        cannot state its destination."""
        if self._publisher is None:
            raise RecordDestinationError("a local store has no publication destination")
        describe = getattr(self._publisher, "destination", None)
        if describe is None:
            raise RecordDestinationError("the store's publisher cannot state its publication destination")
        return describe()

    def is_published(self, record: StoredRecord) -> bool:
        if self._publisher is None:
            return False
        relative = self.record_path(record).relative_to(self._root).as_posix()
        return self._publisher.published_bytes(relative) == record.file_bytes()

    def is_blob_published(self, sha256: str) -> bool:
        if self._publisher is None:
            return False
        relative = self._blob_path(sha256).relative_to(self._root).as_posix()
        published = self._publisher.published_bytes(relative)
        return published is not None and hashlib.sha256(published).hexdigest() == sha256


_GITIGNORE = ".locks/\n"


@dataclass(frozen=True)
class RecordDestination:
    """What a publisher actually fetches from and pushes to: its clone, its
    remote's effective URLs, its remote-tracking refspecs and its branch."""

    root: Path
    remote: str
    fetch_urls: tuple[str, ...]
    push_urls: tuple[str, ...]
    fetch_refspecs: tuple[str, ...]
    branch: str


_SCP_LIKE = re.compile(r"^(?:[^@/:]+@)?([^:/]+):(.+)$")


def _canonical_path(path: str) -> str:
    return "file://" + os.path.realpath(path).rstrip("/")


def canonical_repository_url(url: str) -> str:
    """A repository URL in comparable form, or ValueError. Credentials are
    removed, scheme and host lowercased and, for a network URL, a trailing
    `/` and one trailing `.git` dropped. A local repository compares by its
    real directory. Nothing that can change which repository is meant is
    normalized: scheme, host, port, owner and repository name are kept."""
    url = (url or "").strip()
    if not url:
        raise ValueError("an empty repository URL")
    if "://" in url:
        parts = urllib.parse.urlsplit(url)
        scheme = parts.scheme.lower()
        if parts.query or parts.fragment:
            raise ValueError("a repository URL has no query or fragment")
        if scheme == "file":
            if parts.netloc not in ("", "localhost"):
                raise ValueError("a file URL names a local path")
            return _canonical_path(urllib.parse.unquote(parts.path))
        host = parts.hostname or ""
        port = parts.port  # raises ValueError for an invalid port
        path = parts.path.rstrip("/")
        if path.endswith(".git"):
            path = path[: -len(".git")].rstrip("/")
        if not host or not path:
            raise ValueError("a repository URL names its host and path")
        return f"{scheme}://{host}{f':{port}' if port is not None else ''}{path}"
    if url.startswith("/"):
        return _canonical_path(url)
    match = _SCP_LIKE.match(url)
    if match is None:
        raise ValueError("an unrecognized repository URL form")
    host, path = match.group(1).lower(), match.group(2).rstrip("/")
    if path.endswith(".git"):
        path = path[: -len(".git")].rstrip("/")
    return f"ssh://{host}/{path.lstrip('/')}"


def _redacted(url: str) -> str:
    """A URL safe to show: any credentials are removed."""
    if "://" not in url:
        return url.split("@", 1)[-1] if "@" in url.split(":", 1)[0] else url
    parts = urllib.parse.urlsplit(url)
    netloc = parts.netloc.rsplit("@", 1)[-1]
    return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


def require_primary_record_destination(store: "RecordStore", frozen_destination) -> RecordDestination:
    """Fails closed unless `store` is a clone and publisher of exactly the
    frozen records repository and branch. `frozen_destination` names the
    repository URL (`remote_url`) and branch (`branch`). Many clones and
    hosts of that one repository are accepted; no other remote or branch,
    and no store whose destination cannot be established."""
    if type(store) is not RecordStore:
        raise RecordDestinationError("a primary operation uses the frozen RecordStore itself, never a substitute")
    if not store.durable:
        raise RecordDestinationError(
            "a primary operation needs a durable clone of the frozen records repository; this store is merely local"
        )
    if type(store._publisher) not in _FROZEN_PUBLISHER_TYPES:
        raise RecordDestinationError(
            "the store's publisher is not the frozen GitPublisher, so its publication destination cannot be established"
        )
    try:
        destination = store.destination()
    except Exception as exc:  # any failure to read the destination fails closed
        raise RecordDestinationError(f"the store's publication destination cannot be established: {exc}") from exc
    if Path(destination.root).resolve() != store.root:
        raise RecordDestinationError("the store and its publisher are different clones; its records would never be published")
    try:
        expected = canonical_repository_url(frozen_destination.remote_url)
    except ValueError as exc:
        raise RecordDestinationError("the frozen record destination is not a valid repository URL") from exc

    def frozen(url: str) -> bool:
        try:
            return canonical_repository_url(url) == expected
        except ValueError:
            return False

    shown = _redacted(frozen_destination.remote_url)
    for direction, urls in (("fetches from", destination.fetch_urls), ("pushes to", destination.push_urls)):
        if not urls or not all(frozen(u) for u in urls):
            raise RecordDestinationError(
                f"the store {direction} {[_redacted(u) for u in urls]}, not only the frozen records repository {shown}"
            )
    if destination.fetch_refspecs != (f"+refs/heads/*:refs/remotes/{destination.remote}/*",):
        raise RecordDestinationError(
            f"the store's remote-tracking refspec {list(destination.fetch_refspecs)} is not Git's default; its published "
            "view could be another branch"
        )
    if destination.branch != frozen_destination.branch:
        raise RecordDestinationError(
            f"the store publishes to branch {destination.branch!r}, not the frozen branch {frozen_destination.branch!r}"
        )
    return destination


def init_records_repository(root: Path, *, remote_url: str, branch: str) -> None:
    """One-time setup of an owner-chosen durable destination: a clone whose
    `branch` holds only study records. Creates the branch on the remote if it
    does not exist yet."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)

    def git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=check)

    if not (root / ".git").exists():
        git("init", "-q", "-b", branch)
        git("remote", "add", "origin", remote_url)
    fetched = git("fetch", "-q", "origin", branch, check=False)
    if fetched.returncode == 0:
        git("checkout", "-q", "-B", branch, f"origin/{branch}")
    else:
        (root / ".gitignore").write_text(_GITIGNORE)
        git("add", ".gitignore")
        git("commit", "-q", "-m", "Initialize study record branch")
        git("push", "-q", "origin", f"HEAD:refs/heads/{branch}")
        git("fetch", "-q", "origin", branch)
    git("branch", "-q", "--set-upstream-to", f"origin/{branch}")


class GitPublisher:
    """Publishes a records clone to its remote branch, append-only."""

    def __init__(self, root: Path, *, branch: str, remote: str = "origin", max_push_attempts: int = 3) -> None:
        self._root = Path(root).resolve()
        self._branch = branch
        self._remote = remote
        self._max_push_attempts = max_push_attempts
        if not (self._root / ".git").exists():
            raise PublicationError(f"{self._root} is not a git clone; run init_records_repository first")
        self._lock_path = self._root / ".locks" / "publisher.lock"

    @property
    def remote_ref(self) -> str:
        return f"{self._remote}/{self._branch}"

    def destination(self) -> RecordDestination:
        """Every effective fetch and push URL of the publisher's remote (Git
        expands `insteadOf`/`pushInsteadOf` and `pushurl` here), its
        remote-tracking refspecs and its branch. Raises PublicationError if
        Git cannot state them."""
        def lines(*args: str) -> tuple[str, ...]:
            return tuple(line for line in self._git(*args).stdout.splitlines() if line.strip())

        refspecs = self._git("config", "--get-all", f"remote.{self._remote}.fetch", check=False).stdout.splitlines()
        return RecordDestination(
            root=self._root, remote=self._remote, fetch_urls=lines("remote", "get-url", "--all", self._remote),
            push_urls=lines("remote", "get-url", "--push", "--all", self._remote),
            fetch_refspecs=tuple(r for r in refspecs if r.strip()), branch=self._branch,
        )

    def _git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        completed = subprocess.run(["git", "-C", str(self._root), *args], capture_output=True, text=True, check=False)
        if check and completed.returncode != 0:
            raise PublicationError(f"git {' '.join(args)} failed: {completed.stderr.strip()}")
        return completed

    def _rev(self, ref: str) -> Optional[str]:
        completed = self._git("rev-parse", "--verify", "-q", ref, check=False)
        return completed.stdout.strip() if completed.returncode == 0 else None

    def _is_ancestor(self, older: str, newer: str) -> bool:
        return self._git("merge-base", "--is-ancestor", older, newer, check=False).returncode == 0

    def _commit_pending(self, message: str) -> bool:
        self._git("add", "-A", "--", ".")
        if self._git("diff", "--cached", "--quiet", check=False).returncode == 0:
            return False
        self._git("commit", "-q", "-m", message)
        return True

    def sync(self) -> None:
        with _exclusive(self._lock_path):
            self._sync()

    def publish(self, message: str) -> None:
        with _exclusive(self._lock_path):
            self._commit_pending(message)
            if self._rev("HEAD") != self._rev(self.remote_ref):
                self._push_with_retries()

    def _sync(self) -> None:
        self._git("fetch", "-q", self._remote, self._branch)
        self._commit_pending("Commit records written before an interrupted publication")
        local, remote = self._rev("HEAD"), self._rev(self.remote_ref)
        if local == remote:
            return
        if self._is_ancestor(local, remote):
            self._git("merge", "-q", "--ff-only", self.remote_ref)
        elif self._is_ancestor(remote, local):
            self._push_with_retries()
        else:
            self._resolve_divergence()

    def _push_with_retries(self) -> None:
        for _ in range(self._max_push_attempts):
            pushed = self._git("push", "-q", self._remote, f"HEAD:refs/heads/{self._branch}", check=False)
            if pushed.returncode == 0:
                self._git("fetch", "-q", self._remote, self._branch)
                if self._rev(self.remote_ref) != self._rev("HEAD"):
                    raise PublicationError("the remote branch does not point at the published commit")
                return
            self._git("fetch", "-q", self._remote, self._branch)
            self._resolve_divergence()
            if self._rev("HEAD") == self._rev(self.remote_ref):
                return
        raise PublicationError(f"could not publish to {self.remote_ref} after {self._max_push_attempts} attempts")

    def _stream_dirs(self, paths: Sequence[str]) -> set:
        dirs = set()
        for path in paths:
            if path.startswith("streams/"):
                dirs.add(path.rsplit("/", 1)[0])
        return dirs

    def _resolve_divergence(self) -> None:
        """Rebases unpublished local records onto the remote unless another
        writer appended to one of the same streams. In that case the local
        unpublished records are quarantined and a ConcurrentWriterError is
        raised."""
        remote = self.remote_ref
        base = self._git("merge-base", "HEAD", remote).stdout.strip()
        ours = [p for p in self._git("diff", "--name-only", base, "HEAD").stdout.splitlines() if p]
        theirs = [p for p in self._git("diff", "--name-only", base, remote).stdout.splitlines() if p]
        contested = self._stream_dirs(ours) & self._stream_dirs(theirs)
        if contested:
            quarantine = self._root / ".locks" / "quarantine" / dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%f")
            for path in ours:
                source = self._root / path
                if source.is_file():
                    target = quarantine / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target)
            self._git("reset", "-q", "--hard", remote)
            raise ConcurrentWriterError(
                f"another writer appended to {sorted(contested)}; unpublished local records were quarantined in "
                f"{quarantine} and nothing was published"
            )
        rebased = self._git("rebase", "-q", remote, check=False)
        if rebased.returncode != 0:
            self._git("rebase", "--abort", check=False)
            raise PublicationError(f"could not rebase unpublished records onto {remote}: {rebased.stderr.strip()}")

    def published_bytes(self, relative_path: str) -> Optional[bytes]:
        completed = subprocess.run(
            ["git", "-C", str(self._root), "show", f"{self.remote_ref}:{relative_path}"], capture_output=True, check=False,
        )
        return completed.stdout if completed.returncode == 0 else None


_FROZEN_PUBLISHER_TYPES: tuple[type, ...] = (GitPublisher,)
"""The only publisher a primary store may have: the frozen Git implementation,
which reads its destination from Git itself."""
