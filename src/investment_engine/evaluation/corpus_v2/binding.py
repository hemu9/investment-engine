"""The governing-preregistration binding every primary Corpus V2 evaluation
artifact carries on its own face (Corpus V2 -003 RFC, freeze rules).

A `PreregistrationBinding` names exactly which frozen preregistration an
artifact was produced under: its id, the remote commit SHA that froze it,
and the canonical content hash of the frozen record. An artifact without a
binding cannot be constructed, so no primary result can be read without
knowing which frozen methodology governed it."""

from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = ["PreregistrationBinding", "require_binding"]

_SHA1_HEX = re.compile(r"[0-9a-f]{40}")
_SHA256_HEX = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class PreregistrationBinding:
    preregistration_id: str
    commit_sha: str
    """The full 40-character remote commit SHA that froze this version."""
    content_hash: str
    """The 64-character canonical content hash of the frozen record."""

    def __post_init__(self) -> None:
        if not isinstance(self.preregistration_id, str) or not self.preregistration_id.strip():
            raise ValueError("preregistration_id must be a non-empty string")
        if not isinstance(self.commit_sha, str) or not _SHA1_HEX.fullmatch(self.commit_sha):
            raise ValueError(f"commit_sha must be a full 40-character lowercase hex SHA, got {self.commit_sha!r}")
        if not isinstance(self.content_hash, str) or not _SHA256_HEX.fullmatch(self.content_hash):
            raise ValueError(f"content_hash must be a 64-character lowercase hex SHA-256, got {self.content_hash!r}")


def require_binding(artifact_name: str, binding: object) -> None:
    if not isinstance(binding, PreregistrationBinding):
        raise ValueError(
            f"{artifact_name} must carry a PreregistrationBinding (preregistration id, freeze commit SHA, content "
            f"hash); got {binding!r}"
        )
