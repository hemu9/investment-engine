"""ShadowComparator: deterministic comparison between a reference (current)
implementation and a candidate implementation, per docs/open_source_policy.md
§3 and docs/ENGINE_SPEC.md §13.

Disagreements are preserved as individual records, not just folded into an
aggregate rate — see ShadowComparisonResult.disagreements.

Corrected per Phase 0.5 review:

  point 3 — a rate computed over zero comparable/observed records is an
  UNKNOWN, not a measured 0.0. Every rate property here returns
  Optional[float], with None meaning "not computable from what was
  observed," never fabricated as zero.

  point 4 — missingness is now driven by ResponseStatus.MISSING (an
  explicit, adapter-asserted "no observation" state), not proxied by
  whether the candidate call raised an exception. An exception is ERROR;
  ResponseStatus.MISSING is MISSING; these are counted separately.

  point 5 — the metric formerly called false_change_rate is renamed
  candidate_only_flag_rate. The reference implementation is not ground
  truth, so "candidate flagged, reference did not" is evidence of
  asymmetry, not proof the candidate was wrong. A genuine false_change_rate
  would require an explicit ground-truth/labeled mechanism, which this
  module does not have and does not fabricate.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Callable, Optional, Sequence

from investment_engine.external_components.contracts import (
    ComponentRequest,
    ComponentResponse,
    ExternalComponentAdapter,
    ResponseStatus,
    invoke_via_contract,
)
from investment_engine.external_components.errors import (
    ContractViolationError,
    MethodologyLeakageError,
)


def _default_agreement_fn(a: ComponentResponse, b: ComponentResponse) -> bool:
    """Two responses agree if they report the same status, and — when both
    are OK — carry identical contract fields. Two MISSING responses agree
    (both assert there is nothing to report); an OK vs. a MISSING response
    never agree (they disagree about whether an observation exists at
    all)."""
    if a.status is not b.status:
        return False
    if a.status is ResponseStatus.MISSING:
        return True
    assert a.payload is not None and b.payload is not None  # guaranteed by ResponseStatus.OK
    return a.payload.fields == b.payload.fields


@dataclass(frozen=True)
class ComparisonRecord:
    """The outcome of running one request through both the reference and
    candidate adapters. Kept as an individual record — never discarded once
    the aggregate metrics are computed."""

    request: ComponentRequest
    reference_response: Optional[ComponentResponse]
    candidate_response: Optional[ComponentResponse]
    reference_error: Optional[str]
    candidate_error: Optional[str]
    reference_latency_ms: Optional[float]
    candidate_latency_ms: Optional[float]
    agree: Optional[bool]
    flagged_reference: Optional[bool] = None
    flagged_candidate: Optional[bool] = None

    @property
    def both_succeeded(self) -> bool:
        return self.reference_error is None and self.candidate_error is None


@dataclass(frozen=True)
class ShadowComparisonResult:
    component_name: str
    records: tuple[ComparisonRecord, ...]
    compared_at: dt.datetime

    @property
    def total(self) -> int:
        return len(self.records)

    @property
    def error_rate(self) -> Optional[float]:
        """None if no requests were compared at all — not computable, not 0.0."""
        if self.total == 0:
            return None
        return sum(1 for r in self.records if not r.both_succeeded) / self.total

    @property
    def missingness_rate(self) -> Optional[float]:
        """Fraction of candidate calls that succeeded (no exception) but
        explicitly reported ResponseStatus.MISSING. Distinct from
        error_rate, which counts exceptions.

        None if the candidate never successfully responded at all (either
        no requests were compared, or every candidate call raised) — in
        that case missingness cannot be determined and is not fabricated
        as 0.0.
        """
        attempted = [
            r for r in self.records if r.candidate_error is None and r.candidate_response is not None
        ]
        if not attempted:
            return None
        missing = sum(1 for r in attempted if r.candidate_response.status is ResponseStatus.MISSING)  # type: ignore[union-attr]
        return missing / len(attempted)

    @property
    def comparable_records(self) -> tuple[ComparisonRecord, ...]:
        """Records where both sides produced a response (OK or MISSING),
        i.e. where agreement is even meaningful to ask about."""
        return tuple(r for r in self.records if r.both_succeeded)

    @property
    def disagreement_rate(self) -> Optional[float]:
        """None if there are no comparable records — this must not be read
        as "measured agreement"; it means agreement was never assessed."""
        comparable = self.comparable_records
        if not comparable:
            return None
        return sum(1 for r in comparable if r.agree is False) / len(comparable)

    @property
    def provider_disagreement_rate(self) -> Optional[float]:
        """Identical computation to disagreement_rate in Phase 0.5's
        2-provider (reference vs. candidate) case; kept as a distinct
        property name only so callers/tests can refer to
        docs/ENGINE_SPEC.md §13's own term without a rename later if
        N-way provider comparison is ever added."""
        return self.disagreement_rate

    @property
    def disagreements(self) -> tuple[ComparisonRecord, ...]:
        """Individual disagreeing records, preserved rather than reduced to
        a single rate."""
        return tuple(r for r in self.comparable_records if r.agree is False)

    @property
    def candidate_only_flag_rate(self) -> Optional[float]:
        """Fraction of comparable records where the candidate flagged
        something the reference did not.

        This measures asymmetry between the two implementations, not
        correctness — the reference is NOT ground truth. A high rate here
        means "the candidate flags things the reference doesn't," not "the
        candidate produced false changes." Computing an actual
        false_change_rate would require an explicit ground-truth/labeled
        mechanism capable of establishing which side (if either) is
        correct; Phase 0.5 has no such mechanism, so it is not computed
        here under any name.

        None if no flagging predicate was supplied to ShadowComparator (see
        `flag_fn`), or no comparable OK/OK pair exists to flag.
        """
        flagged_pairs = [
            r
            for r in self.comparable_records
            if r.flagged_reference is not None and r.flagged_candidate is not None
        ]
        if not flagged_pairs:
            return None
        candidate_only = sum(1 for r in flagged_pairs if r.flagged_candidate and not r.flagged_reference)
        return candidate_only / len(flagged_pairs)

    @property
    def average_latency_ms(self) -> dict[str, Optional[float]]:
        ref_latencies = [r.reference_latency_ms for r in self.records if r.reference_latency_ms is not None]
        cand_latencies = [r.candidate_latency_ms for r in self.records if r.candidate_latency_ms is not None]
        return {
            "reference": (sum(ref_latencies) / len(ref_latencies)) if ref_latencies else None,
            "candidate": (sum(cand_latencies) / len(cand_latencies)) if cand_latencies else None,
        }


class ShadowComparator:
    """Runs the same sequence of requests through a reference adapter and a
    candidate adapter, and records agreement/disagreement per request
    without discarding individual disagreements.

    `agreement_fn` decides whether two responses "agree" — defaults to
    _default_agreement_fn (status + field equality). `flag_fn`, if
    supplied, is applied to each OK response from both sides to support
    candidate_only_flag_rate-style metrics generically; only ever computed
    when both sides responded OK, never for MISSING responses.
    """

    def __init__(
        self,
        component_name: str,
        reference: ExternalComponentAdapter,
        candidate: ExternalComponentAdapter,
        *,
        agreement_fn: Callable[[ComponentResponse, ComponentResponse], bool] = _default_agreement_fn,
        flag_fn: Optional[Callable[[ComponentResponse], bool]] = None,
    ) -> None:
        for role, adapter in (("reference", reference), ("candidate", candidate)):
            if not isinstance(adapter, ExternalComponentAdapter):
                raise ContractViolationError(
                    f"{role} adapter {adapter!r} is not an ExternalComponentAdapter "
                    "(docs/open_source_policy.md §1)"
                )
        self._component_name = component_name
        self._reference = reference
        self._candidate = candidate
        self._agreement_fn = agreement_fn
        self._flag_fn = flag_fn

    def compare(self, requests: Sequence[ComponentRequest]) -> ShadowComparisonResult:
        records: list[ComparisonRecord] = []
        for request in requests:
            ref_response: Optional[ComponentResponse] = None
            cand_response: Optional[ComponentResponse] = None
            ref_error: Optional[str] = None
            cand_error: Optional[str] = None
            ref_latency: Optional[float] = None
            cand_latency: Optional[float] = None

            try:
                ref_response, ref_latency = invoke_via_contract(self._reference, request)
            except (ContractViolationError, MethodologyLeakageError):
                # Structural contract violations are not "provider data
                # noise" — they indicate the framework itself is being
                # misused, so they must fail loudly, not be folded into
                # error_rate like an ordinary provider failure.
                raise
            except Exception as exc:
                ref_error = f"{type(exc).__name__}: {exc}"

            try:
                cand_response, cand_latency = invoke_via_contract(self._candidate, request)
            except (ContractViolationError, MethodologyLeakageError):
                raise
            except Exception as exc:
                cand_error = f"{type(exc).__name__}: {exc}"

            agree: Optional[bool] = None
            flagged_ref: Optional[bool] = None
            flagged_cand: Optional[bool] = None
            if ref_response is not None and cand_response is not None:
                agree = self._agreement_fn(ref_response, cand_response)
                if (
                    self._flag_fn is not None
                    and ref_response.status is ResponseStatus.OK
                    and cand_response.status is ResponseStatus.OK
                ):
                    flagged_ref = self._flag_fn(ref_response)
                    flagged_cand = self._flag_fn(cand_response)

            records.append(
                ComparisonRecord(
                    request=request,
                    reference_response=ref_response,
                    candidate_response=cand_response,
                    reference_error=ref_error,
                    candidate_error=cand_error,
                    reference_latency_ms=ref_latency,
                    candidate_latency_ms=cand_latency,
                    agree=agree,
                    flagged_reference=flagged_ref,
                    flagged_candidate=flagged_cand,
                )
            )
        return ShadowComparisonResult(
            component_name=self._component_name,
            records=tuple(records),
            compared_at=dt.datetime.now(dt.timezone.utc),
        )
