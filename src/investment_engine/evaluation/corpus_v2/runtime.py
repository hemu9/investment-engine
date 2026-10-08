"""The frozen processing runtime (Corpus V2 -004, F7).

The content hash `H` binds the frozen protocol content: rules, vocabularies,
prompt, schema, calendar and the like. It does **not** hash Python function
implementations. This module identifies the implementation itself:

- **Processing component.** Every file under `src/investment_engine/`, hashed
  file by file into one manifest hash. It excludes byte-code caches,
  dotfiles, the freeze ledger (append-only evidence written after the
  freeze) and the separately identified acquisition transport.
- **Transport component.** The acquisition transport
  (`acquisition/transport.py`), which only moves bytes over HTTP and cannot
  alter interpretation. It is frozen separately (-004 F11): its manifest
  hash is recorded at the freeze as the transport identity, verified with
  the processing identity, and carried by every primary capture.

A primary -004 result requires all of the following:

- the processing manifest and the transport manifest each equal the frozen
  ones recorded in the freeze ledger;
- the code runs from a git checkout whose `src/` has no modified, staged or
  untracked file;
- the git HEAD and the HEAD tree of `src/investment_engine` are recorded.

`verify_runtime` checks all of these and returns the `RuntimeAttestation`
that primary artifacts carry. Python, platform and Anthropic SDK versions are
recorded alongside for audit; the SDK version is also pinned by the
provider (`provider.py`)."""

from __future__ import annotations

import datetime as dt
import hashlib
import platform
import subprocess
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Optional

from investment_engine._immutable import canonical_hash

__all__ = [
    "PROCESSING_COMPONENT_ID",
    "TRANSPORT_COMPONENT_ID",
    "PACKAGE_ROOT",
    "REPOSITORY_ROOT",
    "LEDGER_RELATIVE_PATHS",
    "TRANSPORT_RELATIVE_PATHS",
    "ComponentManifest",
    "processing_manifest",
    "transport_manifest",
    "GitState",
    "git_state",
    "RuntimeAttestation",
    "RuntimeVerificationError",
    "attest_runtime",
    "verify_runtime",
]

PROCESSING_COMPONENT_ID = "CORPUS-V2-PROCESSING"
TRANSPORT_COMPONENT_ID = "CORPUS-V2-ACQUISITION-TRANSPORT"

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
"""`src/investment_engine`."""
REPOSITORY_ROOT = Path(__file__).resolve().parents[4]

LEDGER_RELATIVE_PATHS = frozenset({"evaluation/corpus_v2/freeze_ledger.json"})
"""Append-only freeze evidence: written after the freeze, so never part of the
processing identity (like `H`, which also excludes it)."""
TRANSPORT_RELATIVE_PATHS = frozenset({"evaluation/corpus_v2/acquisition/transport.py"})


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _component_files(root: Path) -> list[tuple[str, Path]]:
    files = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        parts = relative.split("/")
        if "__pycache__" in parts or any(part.startswith(".") for part in parts) or path.suffix in (".pyc", ".pyo"):
            continue
        files.append((relative, path))
    return files


@dataclass(frozen=True)
class ComponentManifest:
    component_id: str
    files: tuple[tuple[str, str], ...]
    """(path relative to `src/investment_engine`, sha256 of its bytes), sorted."""

    @property
    def sha256(self) -> str:
        return canonical_hash({"component_id": self.component_id, "files": [list(f) for f in self.files]})


def processing_manifest(root: Path = PACKAGE_ROOT) -> ComponentManifest:
    excluded = LEDGER_RELATIVE_PATHS | TRANSPORT_RELATIVE_PATHS
    return ComponentManifest(
        PROCESSING_COMPONENT_ID,
        tuple((relative, _sha256_file(path)) for relative, path in _component_files(root) if relative not in excluded),
    )


def transport_manifest(root: Path = PACKAGE_ROOT) -> ComponentManifest:
    return ComponentManifest(
        TRANSPORT_COMPONENT_ID,
        tuple((relative, _sha256_file(root / relative)) for relative in sorted(TRANSPORT_RELATIVE_PATHS) if (root / relative).is_file()),
    )


@dataclass(frozen=True)
class GitState:
    head_commit: Optional[str]
    processing_tree: Optional[str]
    """`git rev-parse HEAD:src/investment_engine` (includes the ledger, so it
    is recorded for audit, never compared against the frozen identity)."""
    dirty_paths: tuple[str, ...]
    """Modified, staged or untracked paths under `src/` (porcelain v1)."""

    @property
    def is_checkout(self) -> bool:
        return self.head_commit is not None


def _git(repository_root: Path, *args: str) -> Optional[str]:
    try:
        completed = subprocess.run(
            ["git", "-C", str(repository_root), *args], capture_output=True, text=True, check=False, timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return completed.stdout if completed.returncode == 0 else None


def git_state(repository_root: Path = REPOSITORY_ROOT) -> GitState:
    head = _git(repository_root, "rev-parse", "HEAD")
    if head is None:
        return GitState(None, None, ())
    tree = _git(repository_root, "rev-parse", "HEAD:src/investment_engine")
    status = _git(repository_root, "status", "--porcelain=v1", "--untracked-files=all", "--", "src")
    dirty = tuple(sorted(line[3:] for line in (status or "").splitlines() if line.strip())) if status is not None else ("<git status failed>",)
    return GitState(head.strip(), tree.strip() if tree else None, dirty)


def _sdk_version() -> Optional[str]:
    try:
        import anthropic  # noqa: PLC0415 -- recorded only, never required
    except Exception:  # pragma: no cover - environment-dependent
        return None
    return getattr(anthropic, "__version__", None)


@dataclass(frozen=True)
class RuntimeAttestation:
    processing_manifest_sha256: str
    transport_manifest_sha256: str
    git_head_commit: Optional[str]
    git_processing_tree: Optional[str]
    dirty_paths: tuple[str, ...]
    python_version: str
    platform: str
    anthropic_sdk_version: Optional[str]
    attested_at: dt.datetime
    verified_against: Optional[str] = None
    """The frozen processing identity this runtime was verified against, or
    `None` for an unverified (non-primary) runtime."""
    verified_transport_against: Optional[str] = None
    """The frozen transport identity this runtime was verified against, or
    `None` for an unverified (non-primary) runtime."""

    @property
    def working_tree_clean(self) -> bool:
        return self.git_head_commit is not None and not self.dirty_paths

    @property
    def is_verified(self) -> bool:
        return (
            self.verified_against is not None and self.verified_against == self.processing_manifest_sha256
            and self.verified_transport_against is not None
            and self.verified_transport_against == self.transport_manifest_sha256
        )

    def to_json_dict(self) -> dict:
        return {
            "processing_manifest_sha256": self.processing_manifest_sha256,
            "transport_manifest_sha256": self.transport_manifest_sha256,
            "git_head_commit": self.git_head_commit, "git_processing_tree": self.git_processing_tree,
            "dirty_paths": list(self.dirty_paths), "python_version": self.python_version, "platform": self.platform,
            "anthropic_sdk_version": self.anthropic_sdk_version, "attested_at": self.attested_at.isoformat(),
            "verified_against": self.verified_against, "verified_transport_against": self.verified_transport_against,
        }

    @property
    def attestation_hash(self) -> str:
        return canonical_hash(self.to_json_dict())


class RuntimeVerificationError(ValueError):
    pass


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def attest_runtime(
    *, package_root: Path = PACKAGE_ROOT, repository_root: Path = REPOSITORY_ROOT,
    clock: Callable[[], dt.datetime] = _utc_now,
) -> RuntimeAttestation:
    """Computes (never enforces) the current runtime identity."""
    state = git_state(repository_root)
    return RuntimeAttestation(
        processing_manifest_sha256=processing_manifest(package_root).sha256,
        transport_manifest_sha256=transport_manifest(package_root).sha256,
        git_head_commit=state.head_commit, git_processing_tree=state.processing_tree, dirty_paths=state.dirty_paths,
        python_version=sys.version.split()[0], platform=platform.platform(), anthropic_sdk_version=_sdk_version(),
        attested_at=clock(),
    )


def verify_runtime(
    frozen_processing_sha256: str, frozen_transport_sha256: str, *, package_root: Path = PACKAGE_ROOT,
    repository_root: Path = REPOSITORY_ROOT, clock: Callable[[], dt.datetime] = _utc_now,
) -> RuntimeAttestation:
    """Refuses any runtime that is not the exact frozen processing and
    transport implementation, run from a clean git checkout."""
    attestation = attest_runtime(package_root=package_root, repository_root=repository_root, clock=clock)
    if not attestation.git_head_commit:
        raise RuntimeVerificationError("primary processing must run from a git checkout of the frozen implementation")
    if attestation.dirty_paths:
        raise RuntimeVerificationError(
            f"the working tree under src/ is not clean ({len(attestation.dirty_paths)} path(s), e.g. "
            f"{attestation.dirty_paths[0]!r}); a dirty tree never produces primary results"
        )
    if attestation.processing_manifest_sha256 != frozen_processing_sha256:
        raise RuntimeVerificationError(
            f"the processing implementation ({attestation.processing_manifest_sha256}) differs from the frozen one "
            f"({frozen_processing_sha256}); primary execution is refused"
        )
    if attestation.transport_manifest_sha256 != frozen_transport_sha256:
        raise RuntimeVerificationError(
            f"the acquisition transport ({attestation.transport_manifest_sha256}) differs from the frozen one "
            f"({frozen_transport_sha256}); primary execution is refused"
        )
    return replace(attestation, verified_against=frozen_processing_sha256, verified_transport_against=frozen_transport_sha256)
