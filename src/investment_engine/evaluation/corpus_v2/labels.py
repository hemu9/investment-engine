"""The frozen Corpus V2 -003 human-label protocol (docs/ENGINE_SPEC.md §47-49).

- A named primary human labeller (and optionally a second, blind to the
  first); every label is `HUMAN_JUDGMENT`, recorded per labeller and never
  averaged.
- Reference step first: for each target, the labeller lists the
  developments they judge RELEVANT_INTERESTING, seeing only the target and
  its baselines, before any engine candidate for that target is shown.
- Candidate step (§48 schema): relevance, action, extraction correctness,
  comparison validity, closed reason codes, free text, confidence. The
  screen disposition, Benchmark B, prices, returns and news are hidden.
- Blinding: every label carries the labeller's attestation that no
  post-release price, return or news for that company was viewed. An
  unattested (exposed) label is kept but excluded from primary results;
  primary results use the last attested label in each revision chain.
- Revisions are append-only (§49): a revision supersedes, never edits.
- The label lock hashes the full label set at study close; nothing can be
  added after it, and no price may be acquired before it.

**Primary labels are canonical records (-004 A2).** For a primary binding a
`LabelLedger` is never caller-owned. Every record is appended to the one
label stream `labels/<preregistration id>`, published, and written only by
this module:

- reference labels, reference-step completions and candidate labels;
- revisions and retractions;
- each record's exposure attestation;
- an optional second-labeller registration, before any label.

`record_primary_label` checks each label against the ledger rebuilt from
that stream, with the same admission rules, and against the canonical case
and candidates it names. The label time is set when the label is recorded,
never by the caller.

`lock_primary_labels` appends the one terminal LABEL_LOCK. It does so only
after the study close, and once every evaluable slot has its canonical
CASE_RUN. The lock commits to the exact persisted label-set hash and count,
and nothing can be appended after it.

`canonical_labels` rebuilds the ledger and the lock deterministically from
the published stream, and refuses anything else. Prices take their label
lock only from it."""

from __future__ import annotations

import dataclasses
import datetime as dt
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Union

from investment_engine._immutable import canonical_hash
from investment_engine.evaluation.corpus_v2.binding import PreregistrationBinding, require_binding, require_primary_store
from investment_engine.evaluation.corpus_v2.extraction import CLAIM_ONLY_METRIC_TYPES, MATERIALIZED_METRIC_TYPES
from investment_engine.evaluation.corpus_v2.primary_records import (
    PrimaryRecordError,
    append_primary_record,
    read_primary_stream,
)
from investment_engine.evaluation.corpus_v2.records import RecordStore, StoredRecord, protect_stream_prefix
from investment_engine.point_in_time.temporal import require_timezone_aware

__all__ = [
    "LABEL_SCHEMA_ID",
    "OUT_OF_SCOPE",
    "REFERENCE_METRIC_TYPES",
    "ReferenceDirection",
    "RelevanceLabel",
    "ActionLabel",
    "TriState",
    "ReasonCode",
    "ReferenceDevelopmentLabel",
    "ReferenceStepCompleted",
    "CandidateLabel",
    "LabelLock",
    "LabelLedger",
    "label_stream",
    "CanonicalLabels",
    "canonical_labels",
    "canonical_label_lock",
    "register_second_labeller",
    "record_primary_label",
    "lock_primary_labels",
]

LABEL_SCHEMA_ID = "CORPUS_V2_LABEL_SCHEMA_003"
OUT_OF_SCOPE = "OUT_OF_SCOPE"
REFERENCE_METRIC_TYPES: tuple[str, ...] = (*MATERIALIZED_METRIC_TYPES, *CLAIM_ONLY_METRIC_TYPES, OUT_OF_SCOPE)
"""A segment-level figure, or any development outside the allowlist, is
OUT_OF_SCOPE. Only the materialized types are in the raw detector's scope."""


class ReferenceDirection(Enum):
    INCREASE = "INCREASE"
    DECREASE = "DECREASE"
    UNCHANGED = "UNCHANGED"
    NOT_STATED = "NOT_STATED"


class RelevanceLabel(Enum):
    RELEVANT_INTERESTING = "RELEVANT_INTERESTING"
    RELEVANT_NOT_INTERESTING = "RELEVANT_NOT_INTERESTING"
    IRRELEVANT = "IRRELEVANT"


class ActionLabel(Enum):
    PROMOTE = "PROMOTE"
    WATCH = "WATCH"
    REJECT = "REJECT"


class TriState(Enum):
    TRUE = "TRUE"
    FALSE = "FALSE"
    NOT_EVALUABLE = "NOT_EVALUABLE"


class ReasonCode(Enum):
    VALUE_MISREAD = "VALUE_MISREAD"
    WRONG_SCOPE = "WRONG_SCOPE"
    INCOMPATIBLE_COMPARISON = "INCOMPATIBLE_COMPARISON"
    NO_REAL_CHANGE = "NO_REAL_CHANGE"
    ECONOMICALLY_MINOR = "ECONOMICALLY_MINOR"
    ECONOMICALLY_SIGNIFICANT = "ECONOMICALLY_SIGNIFICANT"
    OTHER = "OTHER"


def _check_common(name: str, binding, label_id: str, case_id: str, labeller_id: str, recorded_at: dt.datetime) -> None:
    require_binding(name, binding)
    require_timezone_aware("recorded_at", recorded_at)
    for field_name, value in (("label_id", label_id), ("case_id", case_id), ("labeller_id", labeller_id)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name}.{field_name} must be a non-empty string")


def _check_confidence(confidence: float) -> None:
    if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) or not 0.0 <= confidence <= 1.0:
        raise ValueError(f"confidence must be in [0, 1], got {confidence!r}")


@dataclass(frozen=True)
class ReferenceDevelopmentLabel:
    binding: PreregistrationBinding
    label_id: str
    case_id: str
    labeller_id: str
    metric_type: str
    direction: ReferenceDirection
    free_text: str
    confidence: float
    recorded_at: dt.datetime
    attested_no_outcome_exposure: bool
    supersedes_label_id: Optional[str] = None
    retracted: bool = False
    """A revision may retract the development it supersedes."""

    def __post_init__(self) -> None:
        _check_common("ReferenceDevelopmentLabel", self.binding, self.label_id, self.case_id, self.labeller_id, self.recorded_at)
        if self.metric_type not in REFERENCE_METRIC_TYPES:
            raise ValueError(f"metric_type must be one of {REFERENCE_METRIC_TYPES}, got {self.metric_type!r}")
        if not isinstance(self.direction, ReferenceDirection):
            raise ValueError(f"direction must be a ReferenceDirection, got {self.direction!r}")
        _check_confidence(self.confidence)
        if self.retracted and self.supersedes_label_id is None:
            raise ValueError("only a revision can retract a reference development")


@dataclass(frozen=True)
class ReferenceStepCompleted:
    """The labeller has finished the reference step for this target (even if
    they listed nothing); only then may candidates be shown."""

    binding: PreregistrationBinding
    case_id: str
    labeller_id: str
    recorded_at: dt.datetime
    attested_no_outcome_exposure: bool

    def __post_init__(self) -> None:
        _check_common("ReferenceStepCompleted", self.binding, "step", self.case_id, self.labeller_id, self.recorded_at)


@dataclass(frozen=True)
class CandidateLabel:
    binding: PreregistrationBinding
    label_id: str
    case_id: str
    candidate_id: str
    labeller_id: str
    relevance: RelevanceLabel
    action: ActionLabel
    extraction_correct: TriState
    comparison_valid: TriState
    reason_codes: tuple[ReasonCode, ...]
    free_text: str
    confidence: float
    recorded_at: dt.datetime
    attested_no_outcome_exposure: bool
    supersedes_label_id: Optional[str] = None

    def __post_init__(self) -> None:
        _check_common("CandidateLabel", self.binding, self.label_id, self.case_id, self.labeller_id, self.recorded_at)
        object.__setattr__(self, "reason_codes", tuple(self.reason_codes))
        if not self.candidate_id or not self.candidate_id.strip():
            raise ValueError("candidate_id must be a non-empty string")
        for value, enum in ((self.relevance, RelevanceLabel), (self.action, ActionLabel),
                            (self.extraction_correct, TriState), (self.comparison_valid, TriState)):
            if not isinstance(value, enum):
                raise ValueError(f"expected a {enum.__name__}, got {value!r}")
        if any(not isinstance(code, ReasonCode) for code in self.reason_codes):
            raise ValueError("reason_codes must be ReasonCode members")
        _check_confidence(self.confidence)


@dataclass(frozen=True)
class LabelLock:
    binding: PreregistrationBinding
    locked_at: dt.datetime
    label_set_hash: str
    record_count: int

    def __post_init__(self) -> None:
        require_binding("LabelLock", self.binding)
        require_timezone_aware("locked_at", self.locked_at)


_Record = Union[ReferenceDevelopmentLabel, ReferenceStepCompleted, CandidateLabel]


def _plain(record: _Record) -> dict:
    payload = {"kind": type(record).__name__}
    for name, value in vars(record).items():
        if isinstance(value, PreregistrationBinding):
            value = [value.preregistration_id, value.commit_sha, value.content_hash]
        elif isinstance(value, Enum):
            value = value.value
        elif isinstance(value, dt.datetime):
            value = value.isoformat()
        elif isinstance(value, tuple):
            value = [v.value if isinstance(v, Enum) else v for v in value]
        payload[name] = value
    return payload


class LabelLedger:
    def __init__(self, binding: PreregistrationBinding, *, primary_labeller_id: str, second_labeller_id: Optional[str] = None) -> None:
        require_binding("LabelLedger", binding)
        self._binding = binding
        self._primary = primary_labeller_id
        self._labellers = {primary_labeller_id} | ({second_labeller_id} if second_labeller_id else set())
        self._records: list[_Record] = []
        self._lock: Optional[LabelLock] = None

    @property
    def primary_labeller_id(self) -> str:
        return self._primary

    @property
    def lock_record(self) -> Optional[LabelLock]:
        return self._lock

    def _admit(self, record: _Record) -> None:
        if self._lock is not None:
            raise ValueError("the label set is locked; no label can be added after the lock")
        if record.binding != self._binding:
            raise ValueError("a label must carry the ledger's own preregistration binding")
        if record.labeller_id not in self._labellers:
            raise ValueError(f"labeller {record.labeller_id!r} is not a registered labeller")
        if self._records and record.recorded_at < self._records[-1].recorded_at:
            raise ValueError("labels are recorded in time order; a record cannot predate the previous one")

    def _revision_target(self, record, kind) -> None:
        if record.supersedes_label_id is None:
            return
        target = next((r for r in self._records if isinstance(r, kind) and r.label_id == record.supersedes_label_id), None)
        if target is None or target.case_id != record.case_id or target.labeller_id != record.labeller_id:
            raise ValueError(f"{record.label_id!r} supersedes an unknown label or one for another case or labeller")
        if any(isinstance(r, kind) and r.supersedes_label_id == target.label_id for r in self._records):
            raise ValueError(f"{target.label_id!r} is already superseded; revise the latest label instead")
        if isinstance(record, CandidateLabel) and target.candidate_id != record.candidate_id:
            raise ValueError("a candidate label can only supersede a label for the same candidate")

    def add_reference(self, record: ReferenceDevelopmentLabel) -> None:
        self._admit(record)
        if self._step_completed(record.case_id, record.labeller_id) is not None and record.supersedes_label_id is None:
            raise ValueError("the reference step for this case is complete; only revisions may follow")
        if any(getattr(r, "label_id", None) == record.label_id for r in self._records):
            raise ValueError(f"label id {record.label_id!r} already exists")
        self._revision_target(record, ReferenceDevelopmentLabel)
        self._records.append(record)

    def complete_reference_step(self, record: ReferenceStepCompleted) -> None:
        self._admit(record)
        if self._step_completed(record.case_id, record.labeller_id) is not None:
            raise ValueError("the reference step for this case is already complete")
        self._records.append(record)

    def add_candidate_label(self, record: CandidateLabel) -> None:
        self._admit(record)
        if self._step_completed(record.case_id, record.labeller_id) is None:
            raise ValueError("candidates may be labelled only after the reference step for that case is complete")
        if any(getattr(r, "label_id", None) == record.label_id for r in self._records):
            raise ValueError(f"label id {record.label_id!r} already exists")
        self._revision_target(record, CandidateLabel)
        if record.supersedes_label_id is None and any(
            isinstance(r, CandidateLabel) and r.candidate_id == record.candidate_id and r.labeller_id == record.labeller_id
            for r in self._records
        ):
            raise ValueError("this candidate already has a label from this labeller; supersede it instead")
        self._records.append(record)

    def _step_completed(self, case_id: str, labeller_id: str) -> Optional[ReferenceStepCompleted]:
        return next(
            (r for r in self._records if isinstance(r, ReferenceStepCompleted) and r.case_id == case_id and r.labeller_id == labeller_id),
            None,
        )

    def lock(self, locked_at: dt.datetime) -> LabelLock:
        if self._lock is not None:
            raise ValueError("the label set is already locked")
        require_timezone_aware("locked_at", locked_at)
        if self._records and locked_at < self._records[-1].recorded_at:
            raise ValueError("the lock cannot predate the last label")
        self._lock = LabelLock(
            binding=self._binding, locked_at=locked_at,
            label_set_hash=canonical_hash([_plain(r) for r in self._records]), record_count=len(self._records),
        )
        return self._lock

    def records(self) -> tuple[_Record, ...]:
        return tuple(self._records)

    def _primary_chains(self, kind, labeller_id: str) -> list:
        mine = [r for r in self._records if isinstance(r, kind) and r.labeller_id == labeller_id]
        superseded = {r.supersedes_label_id for r in mine if r.supersedes_label_id}
        heads = [r for r in mine if r.label_id not in superseded]
        by_id = {r.label_id: r for r in mine}
        chains = []
        for head in heads:
            chain, node = [], head
            while node is not None:
                chain.append(node)
                node = by_id.get(node.supersedes_label_id) if node.supersedes_label_id else None
            chains.append(list(reversed(chain)))
        return chains

    def effective_candidate_labels(self, labeller_id: Optional[str] = None) -> dict[str, CandidateLabel]:
        """Per candidate, the last attested (unexposed) label in its chain."""
        labeller_id = labeller_id or self._primary
        effective = {}
        for chain in self._primary_chains(CandidateLabel, labeller_id):
            clean = [r for r in chain if r.attested_no_outcome_exposure]
            if clean:
                effective[clean[-1].candidate_id] = clean[-1]
        return effective

    def effective_reference_developments(self, case_id: str, labeller_id: Optional[str] = None) -> tuple[ReferenceDevelopmentLabel, ...]:
        labeller_id = labeller_id or self._primary
        result = []
        for chain in self._primary_chains(ReferenceDevelopmentLabel, labeller_id):
            clean = [r for r in chain if r.attested_no_outcome_exposure and r.case_id == case_id]
            if clean and not clean[-1].retracted:
                result.append(clean[-1])
        return tuple(sorted(result, key=lambda r: r.label_id))

    def reference_step_clean(self, case_id: str, labeller_id: Optional[str] = None) -> bool:
        step = self._step_completed(case_id, labeller_id or self._primary)
        return step is not None and step.attested_no_outcome_exposure

    def exposed_record_count(self) -> int:
        return sum(1 for r in self._records if not r.attested_no_outcome_exposure)


# --- Canonical primary labels (-004 A2) ------------------------------------------------------------

_NAMESPACE = "labels"
_CAPABILITY = object()
protect_stream_prefix(f"{_NAMESPACE}/", _CAPABILITY)
_SECOND_LABELLER, _LOCK = "SECOND_LABELLER", "LABEL_LOCK"
_LABEL_KINDS = {
    ReferenceDevelopmentLabel: "REFERENCE_LABEL", ReferenceStepCompleted: "REFERENCE_STEP_COMPLETED",
    CandidateLabel: "CANDIDATE_LABEL",
}
_LABEL_TYPES = {kind: cls for cls, kind in _LABEL_KINDS.items()}
_ENUM_FIELDS = {
    "direction": ReferenceDirection, "relevance": RelevanceLabel, "action": ActionLabel, "extraction_correct": TriState,
    "comparison_valid": TriState,
}


def label_stream(binding: PreregistrationBinding) -> str:
    return f"{_NAMESPACE}/{binding.preregistration_id}"


def _label_payload(label: _Record) -> dict:
    payload = {}
    for f in dataclasses.fields(label):
        if f.name == "binding":
            continue
        value = getattr(label, f.name)
        if isinstance(value, Enum):
            value = value.value
        elif isinstance(value, dt.datetime):
            value = value.isoformat()
        elif isinstance(value, tuple):
            value = [v.value if isinstance(v, Enum) else v for v in value]
        payload[f.name] = value
    return {"label": payload}


def _label_from_payload(kind: str, payload: dict, binding: PreregistrationBinding) -> _Record:
    cls = _LABEL_TYPES[kind]
    values = dict(payload["label"])
    for name, enum in _ENUM_FIELDS.items():
        if name in values:
            values[name] = enum(values[name])
    if "reason_codes" in values:
        values["reason_codes"] = tuple(ReasonCode(c) for c in values["reason_codes"])
    values["recorded_at"] = dt.datetime.fromisoformat(values["recorded_at"])
    return cls(binding=binding, **values)


def _admit(ledger: LabelLedger, label: _Record) -> None:
    if isinstance(label, ReferenceDevelopmentLabel):
        ledger.add_reference(label)
    elif isinstance(label, ReferenceStepCompleted):
        ledger.complete_reference_step(label)
    else:
        ledger.add_candidate_label(label)


def _primary_labeller_id() -> str:
    from investment_engine.evaluation.corpus_v2 import preregistration_004

    return preregistration_004.OWNER_CHOICES.primary_labeller_id


_ISSUED = object()


@dataclass(frozen=True)
class CanonicalLabels:
    """The primary labels as the canonical stream holds them. Issued only by
    `canonical_labels`."""

    binding: PreregistrationBinding
    ledger: LabelLedger = field(repr=False, compare=False)
    second_labeller_id: Optional[str]
    label_record_hashes: tuple[str, ...]
    labels: tuple[_Record, ...]
    lock: Optional[LabelLock]
    lock_record: Optional[StoredRecord]
    issued_by: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.issued_by is not _ISSUED:
            raise ValueError("canonical labels are issued only by canonical_labels, from the canonical label stream")
        require_binding("CanonicalLabels", self.binding)


def _rebuild(binding: PreregistrationBinding, records: tuple[StoredRecord, ...]) -> CanonicalLabels:
    second: Optional[str] = None
    ledger: Optional[LabelLedger] = None
    labels, hashes = [], []
    lock, lock_record = None, None
    for record in records:
        if lock_record is not None:
            raise PrimaryRecordError(f"label record {record.record_hash} follows the LABEL_LOCK")
        if record.kind == _SECOND_LABELLER:
            if labels or second is not None:
                raise PrimaryRecordError("a second labeller is registered once, before any label")
            second = record.payload["labeller_id"]
            continue
        if ledger is None:
            ledger = LabelLedger(binding, primary_labeller_id=_primary_labeller_id(), second_labeller_id=second)
        if record.kind in _LABEL_TYPES:
            label = _label_from_payload(record.kind, record.payload, binding)
            try:
                _admit(ledger, label)
            except ValueError as exc:
                raise PrimaryRecordError(f"label record {record.record_hash} breaks the label rules: {exc}") from exc
            labels.append(label)
            hashes.append(record.record_hash)
        elif record.kind == _LOCK:
            try:
                lock = ledger.lock(dt.datetime.fromisoformat(record.payload["locked_at"]))
            except ValueError as exc:
                raise PrimaryRecordError(f"the LABEL_LOCK {record.record_hash} is invalid: {exc}") from exc
            if (lock.label_set_hash, lock.record_count) != (record.payload.get("label_set_hash"), record.payload.get("record_count")):
                raise PrimaryRecordError(f"the LABEL_LOCK {record.record_hash} does not commit to the persisted label set")
            lock_record = record
        else:
            raise PrimaryRecordError(f"label record {record.record_hash} has an unknown kind {record.kind}")
    if ledger is None:
        ledger = LabelLedger(binding, primary_labeller_id=_primary_labeller_id(), second_labeller_id=second)
    return CanonicalLabels(
        binding=binding, ledger=ledger, second_labeller_id=second, label_record_hashes=tuple(hashes), labels=tuple(labels),
        lock=lock, lock_record=lock_record, issued_by=_ISSUED,
    )


def _require_primary(what: str, binding: PreregistrationBinding, store: RecordStore) -> None:
    require_binding(what, binding)
    if not binding.is_primary:
        raise ValueError(f"{what} serves primary labels only; a non-primary LabelLedger stays in memory")
    require_primary_store(what, binding, store)


def canonical_labels(binding: PreregistrationBinding, store: RecordStore) -> CanonicalLabels:
    """The ledger and lock rebuilt from the published canonical label stream."""
    _require_primary("canonical_labels", binding, store)
    return _rebuild(binding, read_primary_stream(store, binding, label_stream(binding), namespace=_NAMESPACE))


def canonical_label_lock(binding: PreregistrationBinding, store: RecordStore) -> tuple[LabelLock, StoredRecord]:
    """The one canonical label lock and its record. Refused until the labels
    are locked."""
    labels = canonical_labels(binding, store)
    if labels.lock is None:
        raise PrimaryRecordError("the primary labels are not locked; nothing that needs the label lock can run yet")
    return labels.lock, labels.lock_record


def register_second_labeller(*, binding: PreregistrationBinding, store: RecordStore, labeller_id: str) -> StoredRecord:
    _require_primary("register_second_labeller", binding, store)
    if not isinstance(labeller_id, str) or not labeller_id.strip() or labeller_id == _primary_labeller_id():
        raise ValueError("a second labeller is a non-empty id other than the primary labeller")
    stream = label_stream(binding)
    with store.lease(stream):
        store.sync()
        records = read_primary_stream(store, binding, stream, namespace=_NAMESPACE)
        if records:
            raise PrimaryRecordError("a second labeller is registered only before any label")
        record = append_primary_record(store, binding, stream, _SECOND_LABELLER, {"labeller_id": labeller_id},
                                       namespace=_NAMESPACE, capability=_CAPABILITY)
        store.publish("Register the second labeller")
    return record


def _require_canonical_relations(binding: PreregistrationBinding, store: RecordStore, label: _Record) -> None:
    from investment_engine.evaluation.corpus_v2.primary_case import case_slot, read_primary_case_run

    company_id, slot_number = case_slot(binding, label.case_id)
    case = read_primary_case_run(binding=binding, store=store, company_id=company_id, slot_number=slot_number)
    if case is None or case.case_id != label.case_id:
        raise PrimaryRecordError(f"label {label.case_id!r} names no canonical CASE_RUN")
    if isinstance(label, CandidateLabel):
        case.candidate(label.candidate_id)


def record_primary_label(*, binding: PreregistrationBinding, store: RecordStore, label: _Record) -> StoredRecord:
    """Appends one primary label record, time-stamped now, after checking it
    against the canonical ledger and the canonical case it names."""
    _require_primary("record_primary_label", binding, store)
    if type(label) not in _LABEL_KINDS:
        raise ValueError(f"a primary label is one of {[c.__name__ for c in _LABEL_KINDS]}, got {type(label).__name__}")
    if label.binding != binding:
        raise ValueError("a label must carry the governing preregistration binding")
    stream = label_stream(binding)
    with store.lease(stream):
        store.sync()
        current = _rebuild(binding, read_primary_stream(store, binding, stream, namespace=_NAMESPACE))
        if current.lock is not None:
            raise PrimaryRecordError("the primary labels are locked; no label can be added after the lock")
        stamped = dataclasses.replace(label, recorded_at=dt.datetime.now(dt.timezone.utc))
        _require_canonical_relations(binding, store, stamped)
        _admit(current.ledger, stamped)
        record = append_primary_record(store, binding, stream, _LABEL_KINDS[type(label)], _label_payload(stamped),
                                       namespace=_NAMESPACE, capability=_CAPABILITY)
        store.publish(f"Primary label for {label.case_id}")
    return record


def lock_primary_labels(*, binding: PreregistrationBinding, store: RecordStore) -> StoredRecord:
    """The one global label lock. It can be recorded only once the study has
    closed and every evaluable slot has its canonical CASE_RUN, and it is
    recorded once. Calling this again returns the same lock."""
    _require_primary("lock_primary_labels", binding, store)
    from investment_engine.evaluation.corpus_v2.primary_case import read_primary_case_run
    from investment_engine.evaluation.corpus_v2.primary_study import canonical_study

    store.sync()
    existing = canonical_labels(binding, store)
    if existing.lock_record is not None:
        return existing.lock_record
    study = canonical_study(binding, store)
    now = dt.datetime.now(dt.timezone.utc)
    if now < study.closes_at:
        raise PrimaryRecordError(f"the study closes at {study.closes_at.isoformat()}; the labels are locked only after it")
    missing = [f"{c} slot {n}" for c, n in study.evaluable
               if read_primary_case_run(binding=binding, store=store, company_id=c, slot_number=n) is None]
    if missing:
        raise PrimaryRecordError(f"evaluable slots without a canonical CASE_RUN: {missing}")
    stream = label_stream(binding)
    with store.lease(stream):
        store.sync()
        current = _rebuild(binding, read_primary_stream(store, binding, stream, namespace=_NAMESPACE))
        if current.lock_record is not None:
            return current.lock_record
        lock = current.ledger.lock(dt.datetime.now(dt.timezone.utc))
        record = append_primary_record(store, binding, stream, _LOCK, {
            "locked_at": lock.locked_at.isoformat(), "label_set_hash": lock.label_set_hash, "record_count": lock.record_count,
        }, namespace=_NAMESPACE, capability=_CAPABILITY)
        store.publish("Primary label lock")
    return record
