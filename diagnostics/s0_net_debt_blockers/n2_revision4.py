"""S0 data-blocker investigation, part M: N2 Revision 4, measuring valuation float fidelity (owner request,
2026-10-13). APPENDED: parts J, K and L, and every earlier output, are read only and never rewritten. Proposal:
docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md, Revision 4.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/n2_revision4.py

Read-only. Nothing is persisted and no production module is edited. **Everything labelled REFERENCE MODEL is
the UNIMPLEMENTED, UNAPPROVED N2 proposal.**

**The question.** Revision 3 resolves L1c on an exact net debt of 1, yet supplies the stored float 0.0 to
valuation, because float arithmetic cancelled (1E30 + 1) - 1E30. This part measures three policies, all at
evaluation time:
- **R3:** Revision 3 unchanged.
- **ALT7** (N2-ALT-7): refuse the evaluation when the selected representative's stored float differs from the
  correctly rounded binary64 conversion of its verified exact net amount. The existing representative selector
  is kept, with no fallback.
- **STRONG:** refuse when ANY otherwise permitted candidate with fully verified exact provenance fails that check.
  No failing candidate is discarded, and no replacement is preferred.

**The fidelity check.** The stored float is compared with one correctly rounded conversion of the exact rational
amount (Python's int / int true division, which is correctly rounded), using IEEE equality, so -0.0 equals 0.0.
It does not require the float's binary value to equal the decimal: an ordinary 0.3 stays faithful, with no
tolerance. An amount too large for binary64 has no conversion, so the check fails. Only validated in-scope
candidates whose every input is a verified variant have an exact amount; legacy and out-of-scope candidates are
never checked and never given inferred exactness.

**Placement.** The check is the last gate before a value is supplied: it applies only when Revision 3 would
resolve. Conflicts, candidate insufficiencies, NOT_REVALIDATED, NON_NUMERIC and the guard keep their order and
are never replaced.

**A separate finding, also measured: the R4 comparison.** In Revision 3, a comparison between a float-only claim
and a claim with a verified exact amount compares the exact side's STORED float, which can be unfaithful. The R4
comparison compares the float-only side with the exact amount instead, never with the stored float:
- EQUAL_AT_FLOAT_PRECISION when the float's exact binary value equals the amount;
- UNESTABLISHED when the float equals the amount's correctly rounded conversion but not the amount itself;
- DIFFERENT otherwise.
Exact-vs-exact and float-vs-float comparisons are unchanged. Where every stored float is faithful (every source
float is correctly rounded), the R4 and R3 comparisons agree.

**Controls** (any failure stops the run):
- **M1.** Parts J, K and L are byte-identical to the committed `82dab44` versions.
- **M2.** Policy R3 with the R3 comparison reproduces part L's recorded Revision 3 (policy A) outcomes on every
  part L case: status, net-debt condition and value.
- **M3.** Policy R3's real-data status counts equal part L's recorded counts.
- **M4.** The re-ingested legacy stores built with the R4 comparison equal those built with the R3 comparison.
- **M5.** The inputs are hash-verified.
"""

from __future__ import annotations

import contextlib
import dataclasses
import datetime as dt
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE / "n2_revision4.json"
PINNED = "82dab44"
LAYOUTS = ("SINGLE", "COMBINED_FIRST", "COMPONENTS_FIRST")


def _load(name: str, file: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HERE / file)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


L = _load("s0_net_debt_n2_revision3", "n2_revision3.py")  # part L, read only
K, J, H = L.K, L.J, L.H


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# =============================================================================================================
# REFERENCE MODEL (Revision 4): binary64 fidelity and the R4 comparison
# =============================================================================================================

def binary64(amount: Fraction) -> Optional[float]:
    """The correctly rounded binary64 conversion of an exact rational (int / int true division is correctly rounded);
    None when the amount is beyond binary64's finite range."""
    try:
        return amount.numerator / amount.denominator
    except OverflowError:
        return None


def fidelity(stored, amount: Fraction) -> dict:
    conversion = binary64(amount)
    faithful = conversion is not None and stored == conversion
    return {"exact": str(amount), "stored": repr(stored), "conversion": repr(conversion), "faithful": faithful,
            "rounded_to_zero": amount != 0 and conversion == 0.0,
            "kind": ("FAITHFUL" if faithful and not (amount != 0 and conversion == 0.0) else
                     "FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO" if faithful else
                     "NO_BINARY64_CONVERSION" if conversion is None else "UNFAITHFUL")}


def compare_r4(a, b) -> str:
    """R4: a float-only claim is compared with the other side's exact AMOUNT, never with its stored float."""
    if a.unit is not None and b.unit is not None and a.unit != b.unit:
        return K.NOT_COMPARABLE
    if a.exact is not None and b.exact is not None:
        return K.EQUAL if a.exact == b.exact else K.DIFFERENT
    if a.exact is None and b.exact is None:
        return K.DIFFERENT if a.value != b.value else K.EQUAL_AT_FLOAT_PRECISION
    amount, float_only = (a.exact, b.value) if a.exact is not None else (b.exact, a.value)
    try:
        if Fraction(float_only) == amount:
            return K.EQUAL_AT_FLOAT_PRECISION
    except (TypeError, ValueError, OverflowError):
        return K.DIFFERENT
    conversion = binary64(amount)
    return K.UNESTABLISHED if conversion is not None and float_only == conversion else K.DIFFERENT


@contextlib.contextmanager
def comparison(mode: str):
    """'R3' leaves part L untouched; 'R4' rebinds part L's `compare_r3` for the duration, which part L's resolver,
    guard and arithmetic patch (and through it part K's producer and C1) all look up at call time."""
    if mode == "R3":
        yield
        return
    saved = L.compare_r3
    L.compare_r3 = compare_r4
    try:
        yield
    finally:
        L.compare_r3 = saved


@contextlib.contextmanager
def fidelity_policy(policy: str, chunks, record: dict):
    """Wraps part L's resolver: when it would resolve, the fidelity gate runs last. Every check is recorded, so the
    explanation is available for every policy."""
    from investment_engine.expectations import reverse_dcf as rd
    original = L.resolve_net_debt_r3

    def resolver(metric_observations, documents, metric_id, company_id, as_of, period_end, **kwargs):
        resolution = original(metric_observations, documents, metric_id, company_id, as_of, period_end, **kwargs)
        checks = []
        if resolution.observation is not None:
            period = resolution.observation.effective_at
            facts = rd._visible_facts(metric_observations, metric_id, company_id, as_of, rd._NET_DEBT_CATEGORIES)
            group = [o for o in facts if o.effective_at == period]
            view = rd._NetDebtView(metric_observations, documents, company_id, as_of, period)
            for o in group:
                candidate = rd._classify_net_debt_candidate(o, view)
                if candidate.role is rd._NetDebtRole.COMPARISON_ONLY:
                    continue
                num = L.candidate_num(candidate, view, chunks)
                if num.exact is None:
                    continue  # legacy, out-of-scope or unverified: no exact amount, never inferred
                checks.append({"observation_id": o.observation_id,
                               "representative": o.observation_id == resolution.observation.observation_id,
                               **fidelity(o.reported_value, num.exact)})
        record.setdefault("checks", []).append(checks)
        failing = [c for c in checks if not c["faithful"]]
        refuse = ((policy == "ALT7" and any(c["representative"] for c in failing))
                  or (policy == "STRONG" and failing))
        if not refuse:
            return resolution
        reason = L.ModelReason("NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL")
        detail = ("valuation fidelity: " + "; ".join(
            f"{c['observation_id']} stores {c['stored']} but its verified exact amount {c['exact']} converts to "
            f"{c['conversion']}" for c in failing))
        evidence_note = f"{resolution.evidence_note}; {detail}" if resolution.evidence_note else detail
        scope = "the selected representative" if policy == "ALT7" else "a permitted candidate with verified exact provenance"
        note = (f"{scope}'s stored float is not the correctly rounded binary64 value of its verified exact net amount, "
                f"so no value is supplied; {evidence_note} [{reason.value}]")
        ids = tuple(sorted(set(resolution.candidate_ids) | {resolution.observation.observation_id}))
        return rd._NetDebtResolution(None, reason, note, ids, comparison_only_ids=resolution.comparison_only_ids,
                                     evidence_note=evidence_note, note_carries_evidence=True)

    L.resolve_net_debt_r3 = resolver
    try:
        yield
    finally:
        L.resolve_net_debt_r3 = original


@contextlib.contextmanager
def model(chunks, variant: str, record: dict):
    """variant: '<comparison>/<policy>', e.g. 'R3/R3', 'R3/ALT7', 'R3/STRONG', 'R4/STRONG'."""
    mode, policy = variant.split("/")
    with comparison(mode), fidelity_policy(policy, chunks, record), L.r3_consumer(chunks, cash_policy="A"):
        yield


VARIANTS = ("R3/R3", "R3/ALT7", "R3/STRONG", "R4/R3", "R4/ALT7", "R4/STRONG")


# =============================================================================================================
# Synthetic cases (SYNTHETIC fixtures; not market evidence)
# =============================================================================================================

ACC1, ACC2 = L.ACC1, L.ACC2
T = J.T


def evaluate(variant, engine, store, as_of) -> dict:
    from investment_engine.expectations import reverse_dcf as rd
    docs, chunks, metrics, _i = store
    record: dict = {}
    with model(chunks, variant, record):
        gap = engine.evaluate(company_id=J.SYN_COMPANY, security_id="SYN-SEC", as_of=as_of, assumptions=H._assumptions())
        resolution = rd._resolve_net_debt(metrics, docs, "NET_DEBT", J.SYN_COMPANY, as_of, J.SYN_E)
    reason = resolution.reason.value if resolution.reason else None
    return {"status": gap.gap_status.value, "net_debt": K._condition(reason),
            "value": H._value(resolution.observation.reported_value) if resolution.observation else None,
            "representative": resolution.observation.observation_id if resolution.observation else None,
            "fidelity_checks": record.get("checks", [[]])[-1] if record.get("checks") else [],
            "evidence": sorted(J.descriptor(store, i) for i in gap.evidence), "notes": gap.uncertainty.notes or ""}


def run_case(case: dict, variant: str) -> dict:
    mode = variant.split("/")[0]
    store, engine, gaps = J._syn_store()
    metrics = store[2]
    steps, violations, snap_obs, snap_gaps = [], [], {}, {}
    for step in case["steps"]:
        kind = step[0]
        if kind == "ingest":
            recorded_at, spec = step[1], step[2]
            accn = (step[3] if len(step) > 3 else None) or ACC1
            override = step[4] if len(step) > 4 else None
            with comparison(mode):
                if override is not None:
                    written, skipped, _c = K.ingest(store, policy=override, company_id=J.SYN_COMPANY, cik=J.SYN_CIK,
                                                    responses=K.responses(spec, accn), accepted=J.SYN_ACCEPTED,
                                                    recorded_at=recorded_at, run_id=f"M-{recorded_at:%m%d}")
                else:
                    written, skipped, _c = L.r3_ingest(store, recorded_at=recorded_at, spec=spec, accn=accn)
            steps.append({"ingest": recorded_at.isoformat(), "accession": accn,
                          "written": sorted(f"{o.metric_id}={o.reported_value!r}" for o in written),
                          "skips": [s for s in skipped if s.startswith("NET_DEBT")]})
        elif kind == "manual_fact":
            _k, oid, metric_id, value, public_at, recorded_at = step
            L.add_manual_fact(store, oid, metric_id, value, public_at, recorded_at)
            steps.append({"manual_fact": oid, "metric": metric_id, "value": value})
        elif kind == "evaluate":
            steps.append({"evaluate": {"as_of": step[1].isoformat(), **evaluate(variant, engine, store, step[1])}})
        elif kind == "operational_read":
            steps.append({"operational_read": step[1].isoformat(), "NET_DEBT": sorted(
                repr(o.reported_value) for o in metrics.operational_replay_as_of_at_period("NET_DEBT", J.SYN_COMPANY, step[1],
                                                                                          effective_at=J.SYN_E))})
        for oid, fp in snap_obs.items():
            current = metrics.get(oid)
            if current is None or H._fingerprint(H._observation_record(current)) != fp:
                violations.append(f"observation {oid} changed")
        for gid, fp in snap_gaps.items():
            if gaps.get(gid) is None or J._gap_fingerprint(gaps.get(gid)) != fp:
                violations.append(f"evaluation {gid} changed")
        snap_obs = {o.observation_id: H._fingerprint(H._observation_record(o)) for o in metrics._by_id.values()}
        snap_gaps = {g.expectations_gap_id: J._gap_fingerprint(g) for g in gaps.for_security("SYN-SEC")}
    return {"steps": steps, "immutability_violations": violations}


def cases() -> dict:
    r1, r2 = T(2026, 9, 1), T(2026, 10, 1)
    octo = T(2026, 10, 15)

    def r2spec(noncurrent, current, cash, unit="USD"):
        return {"LongTermDebtNoncurrent": [(unit, noncurrent)], "DebtCurrent": [(unit, current)],
                "CashAndCashEquivalentsAtCarryingValue": [(unit, cash)]}

    cancel = r2spec("1e30", "1", "1e30")  # exact 1; stored float 0.0
    one = r2spec("1", "0", "0")           # exact 1; stored 1.0
    return {
        "F1_L1c_cancellation_single_candidate": {
            "what": "One filing: (1E30 + 1) - 1E30, exact net 1, stored float 0.0.",
            "steps": [("ingest", r1, cancel), ("evaluate", octo)]},
        "F2a_cancellation_lower_id_beside_accurate": {
            "what": "Filing 1 (lower id): the cancelling derivation (stored 0.0); filing 2: exact 1 stored 1.0.",
            "steps": [("ingest", r1, cancel), ("ingest", r2, one, ACC2), ("evaluate", octo)]},
        "F2a_rev_ingestion_order_reversed": {
            "what": "F2a with filing 2 ingested first.",
            "steps": [("ingest", r1, one, ACC2), ("ingest", r2, cancel), ("evaluate", octo)]},
        "F2b_accurate_lower_id_beside_cancellation": {
            "what": "Filing 1 (lower id): exact 1 stored 1.0; filing 2: the cancelling derivation (stored 0.0).",
            "steps": [("ingest", r1, one), ("ingest", r2, cancel, ACC2), ("evaluate", octo)]},
        "F2b_rev_ingestion_order_reversed": {
            "what": "F2b with filing 2 ingested first.",
            "steps": [("ingest", r1, cancel, ACC2), ("ingest", r2, one), ("evaluate", octo)]},
        "F3_L2_unfaithful_lower_id": {
            "what": "L2: filing 1 (lower id) 0.1 + 0.2 stored 0.30000000000000004; filing 2: 0.3 stored 0.3.",
            "steps": [("ingest", r1, r2spec("0.1", "0.2", "0")), ("ingest", r2, r2spec("0.3", "0", "0"), ACC2),
                      ("evaluate", octo)]},
        "F3_id_faithful_lower_id_beside_unfaithful_higher_id": {
            "what": "Contents swapped: filing 1 (lower id) 0.3 stored 0.3; filing 2: 0.1 + 0.2 stored "
                    "0.30000000000000004.",
            "steps": [("ingest", r1, r2spec("0.3", "0", "0")), ("ingest", r2, r2spec("0.1", "0.2", "0"), ACC2),
                      ("evaluate", octo)]},
        "F3_single_0.1_plus_0.2": {
            "what": "One filing: 0.1 + 0.2, stored 0.30000000000000004 (part K's X3 without a combined total).",
            "steps": [("ingest", r1, r2spec("0.1", "0.2", "0")), ("evaluate", octo)]},
        "F4_genuine_conflict_beside_fidelity_failure": {
            "what": "Filing 1: the cancelling derivation (exact 1, stored 0.0); filing 2: exact 2.",
            "steps": [("ingest", r1, cancel), ("ingest", r2, r2spec("2", "0", "0"), ACC2), ("evaluate", octo)]},
        "F5_negative_amount": {
            "what": "Debt 100, cash 300: exact -200.",
            "steps": [("ingest", r1, r2spec("100", "0", "300")), ("evaluate", octo)]},
        "F5b_negative_with_absorbed_intermediate_error": {
            "what": "0.1 + 0.2 - 1: the intermediate float error is absorbed (stored -0.7 equals the conversion of -7/10).",
            "steps": [("ingest", r1, r2spec("0.1", "0.2", "1")), ("evaluate", octo)]},
        "F5c_negative_cancellation": {
            "what": "(1E30 + 1) - (1E30 + 2): exact -1; both floats round to 1E30, so the stored amount is 0.0.",
            "steps": [("ingest", r1, r2spec("1e30", "1", "1000000000000000000000000000002")), ("evaluate", octo)]},
        "F6_signed_zero": {
            "what": "Noncurrent -0, current -0, cash 0: each component's float is -0.0 and its canonical decimal is 0. The "
                    "producer's float sum starts at +0, so the stored NET_DEBT is +0.0; a stored -0.0 would also pass, "
                    "being IEEE-equal to the conversion 0.0.",
            "steps": [("ingest", r1, r2spec("-0", "-0", "0")), ("evaluate", octo)]},
        "F7_underflow_correct_rounding_to_zero": {
            "what": "Noncurrent 1E-400, current 0, cash 0: exact 1E-400, whose correctly rounded conversion is 0.0. "
                    "Information is lost by correct rounding, not by cancellation; the check passes.",
            "steps": [("ingest", r1, r2spec("1e-400", "0", "0")), ("evaluate", octo)]},
        "F7b_subnormal_kept": {
            "what": "Noncurrent 5E-324 (the least subnormal): faithful.",
            "steps": [("ingest", r1, r2spec("5e-324", "0", "0")), ("evaluate", octo)]},
        "F7c_cancellation_of_a_small_amount": {
            "what": "Noncurrent 1E-300 + current 1E30 - cash 1E30: exact 1E-300, stored 0.0, conversion 1E-300. "
                    "Erroneous cancellation, unlike F7.",
            "steps": [("ingest", r1, r2spec("1e-300", "1e30", "1e30")), ("evaluate", octo)]},
        "F8_overflow_stored_infinite": {
            "what": "1.7E308 + 1.7E308 - 0: the stored float is inf and the exact amount has no binary64 conversion. "
                    "The engine's existing invalid-value handling (NON_NUMERIC) precedes.",
            "steps": [("ingest", r1, r2spec("1.7e308", "1.7e308", "0")), ("evaluate", octo)]},
        "F8b_overflow_in_the_float_sum_only": {
            "what": "1.7E308 + 1.7E308 - 1.7E308: exact 1.7E308 (representable); the float sum overflows to inf.",
            "steps": [("ingest", r1, r2spec("1.7e308", "1.7e308", "1.7e308")), ("evaluate", octo)]},
        "F9_public_availability_boundary": {
            "what": "F2b: filing 1 accurate (public 2026-02-20), filing 2 cancelling (public 2026-05-01). RESEARCH_AS_OF "
                    "2026-04-15 and 2026-10-15.",
            "steps": [("ingest", r1, one), ("ingest", r2, cancel, ACC2), ("evaluate", T(2026, 4, 15)), ("evaluate", octo)]},
        "F9b_recorded_time_boundary": {
            "what": "F2b: OPERATIONAL_REPLAY_AS_OF reads of NET_DEBT before and after filing 2 was recorded.",
            "steps": [("ingest", r1, one), ("operational_read", T(2026, 9, 15)), ("ingest", r2, cancel, ACC2),
                      ("operational_read", octo)]},
        "F10_out_of_scope_FACT_1_beside_unfaithful_derivation": {
            "what": "An out-of-scope NET_DEBT FACT 1.0 (unit unrecorded, never given an exact amount) beside the "
                    "cancelling derivation (exact 1, stored 0.0). The FACT has the lower id.",
            "steps": [("manual_fact", "LEGACY-ND-FACT", "NET_DEBT", 1.0, T(2026, 2, 21), T(2026, 8, 1)),
                      ("ingest", r1, cancel), ("evaluate", octo)]},
        "F10b_out_of_scope_FACT_0_beside_unfaithful_derivation": {
            "what": "As F10, with the FACT at 0.0: its amount genuinely differs from the exact 1.",
            "steps": [("manual_fact", "LEGACY-ND-FACT", "NET_DEBT", 0.0, T(2026, 2, 21), T(2026, 8, 1)),
                      ("ingest", r1, cancel), ("evaluate", octo)]},
        "F11_guard_legacy_combined_total_vs_inexact_float_sum": {
            "what": "A validated 0.1 + 0.2 - 0 (debt sum exact 0.3, float sum 0.30000000000000004); another filing's "
                    "combined total 0.3 ingested by current production (float-only).",
            "steps": [("ingest", r1, r2spec("0.1", "0.2", "0")),
                      ("ingest", r2, {"DebtLongtermAndShorttermCombinedAmount": [("USD", "0.3")]}, ACC2, "PRODUCTION"),
                      ("evaluate", octo)]},
    }


# =============================================================================================================
# Real data
# =============================================================================================================

def evaluate_rows(store, ticker, label, variant) -> list[dict]:
    from investment_engine.expectations import InMemoryExpectationsGapRepository, ReverseDCFEngine
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository
    docs, chunks, metrics, identities = store
    rows = []
    for as_of in H.s0b3.GRID:
        anchor = max((d for d in (rd._latest_effective_at(metrics, "REVENUE", ticker, as_of),
                                  rd._latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of)) if d),
                     default=None)
        record: dict = {}
        with model(chunks, variant, record):
            engine = ReverseDCFEngine(
                metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                data_health=InMemoryDataHealthRunRepository(), expectations_gaps=InMemoryExpectationsGapRepository(),
                methodology_version="methodology_v2.4", run_id=f"M-{label}-{ticker}-{as_of:%Y%m%d}", documents=docs,
                period_identities=identities)
            gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=H._assumptions())
            condition = H._engine_net_debt(metrics, docs, ticker, as_of, anchor)
        checks = record["checks"][-1] if record.get("checks") else []  # the last resolution of this evaluation
        notes = gap.uncertainty.notes or ""
        rows.append({"as_of": as_of.date().isoformat(), "status": gap.gap_status.value,
                     "category": H._category(gap.gap_status.value, notes), "net_debt_input": condition,
                     "selected_value": gap.assumptions.get("net_debt"), "evidence": sorted(gap.evidence),
                     "evidence_descriptors": sorted(J.descriptor(store, i) for i in gap.evidence), "notes": notes,
                     "fidelity_checks": len(checks), "fidelity_failures": sum(1 for c in checks if not c["faithful"]),
                     "fidelity_kinds": sorted({c["kind"] for c in checks})})
    return rows


def _diff(base: dict, other: dict) -> dict:
    fields = ("status", "category", "net_debt_input", "selected_value", "evidence", "evidence_descriptors", "notes")
    changes = Counter()
    for ticker, rows in base.items():
        for a, b in zip(rows, other[ticker]):
            for field in fields:
                if a[field] != b[field]:
                    changes[field] += 1
    return dict(sorted(changes.items()))


def _summary(rows_by_issuer: dict) -> dict:
    flat = [r for rs in rows_by_issuer.values() for r in rs]
    return {"rows": len(flat), "status_counts": dict(sorted(Counter(r["status"] for r in flat).items())),
            "usable": sum(1 for r in flat if r["status"] == "SOLVED"),
            "rows_with_fidelity_checks": sum(1 for r in flat if r["fidelity_checks"]),
            "fidelity_checks": sum(r["fidelity_checks"] for r in flat),
            "fidelity_failures": sum(r["fidelity_failures"] for r in flat),
            "fidelity_kinds": dict(sorted(Counter(k for r in flat for k in r["fidelity_kinds"]).items()))}


def real_data(responses_by_ticker, accepted) -> tuple[dict, dict]:
    exports = {layout: json.loads((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    R2c = H._local("contract_simulation")
    part_l = json.loads((HERE / "n2_revision3.json").read_text())
    controls = {"M3_R3_status_counts_equal_part_L": True, "M4_R4_legacy_reingest_stores_equal_R3": True}
    variants = ("R3/R3", "R3/ALT7", "R3/STRONG", "R4/R3", "R4/STRONG")
    out = {}
    for store_type in ("fresh", "legacy_as_is", "legacy_plus_one_run"):
        out[store_type] = {}
        for layout in LAYOUTS:
            rows = {v: {} for v in variants}
            for ticker, cik in sorted(H.s0b3.SAMPLE.items()):
                if store_type == "fresh":
                    store = J._new_store()
                    for n, pairs in enumerate(J._runs(layout, R2c)):
                        with L.r3_arithmetic():
                            K.ingest(store, policy="N2_R2", company_id=ticker, cik=cik,
                                     responses={p: responses_by_ticker[ticker].get(p) for p in pairs},
                                     accepted=accepted[ticker], recorded_at=H.s1.RECORDED + dt.timedelta(days=n),
                                     run_id=f"S0-ND-{layout}-{n}")
                else:
                    store = H._legacy_store(ticker, cik, responses_by_ticker, accepted, exports[layout]["issuers"][ticker])
                    if store_type == "legacy_plus_one_run":
                        kwargs = dict(company_id=ticker, cik=cik,
                                      responses={p: responses_by_ticker[ticker].get(p) for p in H.s0b3.CONCEPTS},
                                      accepted=accepted[ticker], recorded_at=H.s1.RECORDED + J.REINGEST_OFFSET,
                                      run_id=f"M-REINGEST-{layout}")
                        with L.r3_arithmetic():
                            K.ingest(store, policy="N2_R2", **kwargs)
                        twin = H._legacy_store(ticker, cik, responses_by_ticker, accepted, exports[layout]["issuers"][ticker])
                        with comparison("R4"), L.r3_arithmetic():
                            K.ingest(twin, policy="N2_R2", **kwargs)
                        if J.fingerprints(twin) != J.fingerprints(store):
                            controls["M4_R4_legacy_reingest_stores_equal_R3"] = False
                for v in variants:
                    rows[v][ticker] = evaluate_rows(store, ticker, f"{store_type}-{layout}", v)
            summary = {v: _summary(r) for v, r in rows.items()}
            recorded = {"fresh": part_l["real_data"]["fresh_stores"][layout]["summary"]["R3_POLICY_A"],
                        "legacy_as_is": part_l["real_data"]["legacy_stores"][layout]["summary"]["as_is|R3"],
                        "legacy_plus_one_run": part_l["real_data"]["legacy_stores"][layout]["summary"]["plus_one_run|R3"]}[store_type]
            if summary["R3/R3"]["status_counts"] != recorded["status_counts"]:
                controls["M3_R3_status_counts_equal_part_L"] = False
            out[store_type][layout] = {"summary": summary,
                                       "changes_vs_R3": {v: _diff(rows["R3/R3"], rows[v]) for v in variants if v != "R3/R3"}}
    return out, controls


# =============================================================================================================

def main() -> None:
    from investment_engine.point_in_time import market_data as md
    controls = {"M1_parts_J_K_L_are_the_committed_82dab44_versions": all(
        _sha256(subprocess.run(["git", "show", f"{PINNED}:diagnostics/s0_net_debt_blockers/{f}"], cwd=REPO, check=True,
                               capture_output=True).stdout) == _sha256((HERE / f).read_bytes())
        for f in ("n2_component_variants.py", "n2_revision2.py", "n2_revision3.py", "n2_component_variants.json",
                  "n2_revision2.json", "n2_revision3.json"))}
    part_h = json.loads((HERE / "implementation_comparison.json").read_text())
    master_hashes = {layout: _sha256((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    controls["M5_inputs_hash_verified"] = master_hashes == part_h["master_export_sha256"]
    _manifest, responses_by_ticker, accepted = H.s1._load_inputs(md.decode_sec_json)  # hash-verified

    part_l = json.loads((HERE / "n2_revision3.json").read_text())
    m2 = True
    for name, case in L.cases().items():
        recorded = [s["evaluate"] for s in part_l["synthetic_cases"][name]["Revision 3, cash policy A (proposed)"]["steps"]
                    if "evaluate" in s]
        rerun = [s["evaluate"] for s in run_case(case, "R3/R3")["steps"] if "evaluate" in s]
        if [(e["status"], e["net_debt"], e["value"]) for e in recorded] != [(e["status"], e["net_debt"], e["value"]) for e in rerun]:
            m2 = False
    controls["M2_R3_reproduces_part_L_cases"] = m2

    synthetic = {}
    for name, case in cases().items():
        synthetic[name] = {"what": case["what"], **{variant: run_case(case, variant) for variant in VARIANTS}}
    real, real_controls = real_data(responses_by_ticker, accepted)
    controls.update(real_controls)
    if not all(controls.values()):
        raise SystemExit(f"a control failed: {controls}")
    out = {
        "label": "S0 data-blocker investigation, part M (APPENDED): N2 Revision 4, valuation float fidelity. The N2 "
                 "behaviour is an UNIMPLEMENTED, UNAPPROVED REFERENCE MODEL. Read-only.",
        "script_sha256": _sha256(Path(__file__).read_bytes()),
        "pinned_parts_J_K_L": PINNED,
        "inputs_sha256": {"master_export": master_hashes, **{n: _sha256((HERE / n).read_bytes()) for n in (
            "n2_revision3.py", "n2_revision3.json", "n2_revision2.py", "n2_component_variants.py",
            "implementation_comparison.json")}},
        "variants": "'<comparison>/<policy>': comparison R3 (Revision 3) or R4 (exact amount, never the stored float); "
                    "policy R3 (no fidelity gate), ALT7 (representative only) or STRONG (any permitted verified candidate)",
        "controls": controls,
        "synthetic_cases": synthetic,
        "real_data": real,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"controls": controls}, indent=1))


if __name__ == "__main__":
    main()
