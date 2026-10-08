"""The governing-preregistration binding every primary Corpus V2 evaluation
artifact carries on its own face.

A `PreregistrationBinding` names exactly which frozen preregistration an
artifact was produced under:

- its id;
- the remote commit SHA that froze it;
- the canonical content hash of the frozen protocol (`H`);
- the frozen processing identity: the manifest hash of the exact processing
  implementation (`runtime.py`, -004 F7);
- the frozen transport identity: the manifest hash of the separately
  identified acquisition transport (-004 F11).

An artifact without a binding cannot be constructed.

**Primary bindings must be verified in-process.** A binding whose id is a
primary preregistration (-004) is accepted only if this process obtained it
from `preregistration_004.binding_for`. That function checks the freeze
ledger, the content hash and the running implementation before registering
the binding here. A hand-built binding that merely carries the primary id is
refused. Bindings with other ids (tests, DEVELOPMENT) remain usable, but
they can never pass as primary results, because the primary analysis
requires the primary binding on every input.

**One canonical record store.** Every primary entry point also calls
`require_primary_store`. The store it reads or writes must be a clone and
publisher of the frozen records repository and branch (the owner's frozen
choice, covered by `H`). The per-study rules (each extraction's attempt
budget, one acquisition history, one case per slot, one label history and
lock, one capture per security, one outcome per candidate, one result)
therefore never restart in another remote or branch."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from investment_engine.evaluation.corpus_v2.records import RecordStore, require_primary_record_destination
from investment_engine.evaluation.corpus_v2.runtime import RuntimeAttestation

__all__ = [
    "PRIMARY_PREREGISTRATION_IDS",
    "PreregistrationBinding",
    "require_binding",
    "require_runtime",
    "verified_runtime",
    "frozen_record_destination",
    "require_primary_store",
]

PRIMARY_PREREGISTRATION_IDS = frozenset({"CORPUS-V2-PREREGISTRATION-004"})

_SHA1_HEX = re.compile(r"[0-9a-f]{40}")
_SHA256_HEX = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class PreregistrationBinding:
    preregistration_id: str
    commit_sha: str
    """The full 40-character remote commit SHA that froze this version."""
    content_hash: str
    """The 64-character canonical content hash of the frozen protocol (`H`)."""
    processing_identity: str
    """The 64-character manifest hash of the frozen processing implementation."""
    transport_identity: str
    """The 64-character manifest hash of the frozen acquisition transport."""

    def __post_init__(self) -> None:
        if not isinstance(self.preregistration_id, str) or not self.preregistration_id.strip():
            raise ValueError("preregistration_id must be a non-empty string")
        if not isinstance(self.commit_sha, str) or not _SHA1_HEX.fullmatch(self.commit_sha):
            raise ValueError(f"commit_sha must be a full 40-character lowercase hex SHA, got {self.commit_sha!r}")
        for name in ("content_hash", "processing_identity", "transport_identity"):
            value = getattr(self, name)
            if not isinstance(value, str) or not _SHA256_HEX.fullmatch(value):
                raise ValueError(f"{name} must be a 64-character lowercase hex SHA-256, got {value!r}")

    @property
    def is_primary(self) -> bool:
        return self.preregistration_id in PRIMARY_PREREGISTRATION_IDS

    def as_list(self) -> list:
        """The binding as recorded inside stored payloads."""
        return [self.preregistration_id, self.commit_sha, self.content_hash, self.processing_identity, self.transport_identity]


_VERIFIED_PRIMARY: dict[PreregistrationBinding, RuntimeAttestation] = {}


def _register_verified_primary_binding(binding: PreregistrationBinding, attestation: RuntimeAttestation) -> None:
    """Called only by `preregistration_004.binding_for`, after it has checked
    the ledger, `H` and the running implementation."""
    if not binding.is_primary:
        raise ValueError(f"{binding.preregistration_id} is not a primary preregistration")
    if not (
        attestation.is_verified and attestation.verified_against == binding.processing_identity
        and attestation.verified_transport_against == binding.transport_identity
    ):
        raise ValueError(
            "a primary binding can only be registered with a runtime verified against its processing and transport identities"
        )
    _VERIFIED_PRIMARY[binding] = attestation


def verified_runtime(binding: PreregistrationBinding) -> Optional[RuntimeAttestation]:
    """The verified runtime for a primary binding; `None` for a non-primary one."""
    if not binding.is_primary:
        return None
    attestation = _VERIFIED_PRIMARY.get(binding)
    if attestation is None:
        raise ValueError(
            f"primary binding {binding.preregistration_id} was not issued and verified in this process by "
            "preregistration_004.binding_for; a hand-built primary binding is never accepted"
        )
    return attestation


def require_binding(artifact_name: str, binding: object) -> None:
    if not isinstance(binding, PreregistrationBinding):
        raise ValueError(
            f"{artifact_name} must carry a PreregistrationBinding (preregistration id, freeze commit SHA, content "
            f"hash, processing identity, transport identity); got {binding!r}"
        )
    verified_runtime(binding)


def require_runtime(artifact_name: str, binding: PreregistrationBinding, runtime: object) -> None:
    """A run-level artifact records the runtime that produced it. Under a
    primary binding there are two requirements:

    - the current process must hold that binding, verified;
    - the recorded runtime must itself have been verified against the
      binding's frozen processing identity. It may come from an earlier
      process, so its attestation time can differ."""
    require_binding(artifact_name, binding)
    if not isinstance(runtime, RuntimeAttestation):
        raise ValueError(f"{artifact_name} must record a RuntimeAttestation, got {runtime!r}")
    if binding.is_primary and not (
        runtime.is_verified and runtime.verified_against == binding.processing_identity
        and runtime.verified_transport_against == binding.transport_identity and runtime.working_tree_clean
    ):
        raise ValueError(
            f"{artifact_name} under a primary binding must record a runtime verified against its frozen processing and "
            "transport identities"
        )


def frozen_record_destination(binding: PreregistrationBinding):
    """The frozen durable record destination of a primary binding: the
    owner-chosen records repository and branch, covered by `H`."""
    from investment_engine.evaluation.corpus_v2 import preregistration_004

    if not binding.is_primary or binding.preregistration_id != preregistration_004.PREREGISTRATION_ID:
        raise ValueError(f"{binding.preregistration_id} has no frozen record destination")
    return preregistration_004.OWNER_CHOICES.durable_record_destination


def require_primary_store(artifact_name: str, binding: PreregistrationBinding, store: RecordStore) -> None:
    """Under a primary binding, `store` must be a clone and publisher of the
    frozen records repository and branch (`records.require_primary_record_destination`).
    It does nothing under any other binding."""
    if not binding.is_primary:
        return
    try:
        require_primary_record_destination(store, frozen_record_destination(binding))
    except ValueError as exc:
        raise type(exc)(f"{artifact_name}: {exc}") from exc
