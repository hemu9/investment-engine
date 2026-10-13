"""S0 data-blocker investigation, part N: N2 Revision 5, recording every valuation-fidelity check in the stored
evaluation (owner request, 2026-10-13). APPENDED: parts J-M and every earlier output are read only and never
rewritten. Proposal: docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md, Revision 5.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/n2_revision5.py

Read-only. Nothing is persisted and no production module is edited. **Everything labelled REFERENCE MODEL is
the UNIMPLEMENTED, UNAPPROVED N2 proposal.**

**The audit gap the owner reproduced in part M.** RFC Revision 4 §3.15 promised that every applied fidelity check
is recorded in the evaluation's evidence explanation. Part M's model kept passing checks only in a transient
diagnostic record and returned the resolution unchanged. Under R4/STRONG, F7 (exact 1E-400, stored and correctly
rounded 0.0) stored only "bisection converged", and a refusal explained only its failing checks.

**Revision 5 REFERENCE MODEL.** Every check actually performed is carried into the stored evaluation through
existing fields only: the net-debt resolution's `evidence_note`, which the engine already writes into the stored
`ExpectationsGap.uncertainty.notes` ("net debt evidence: ..."), whichever input blocks. No new persisted type or
field. Each check is written deterministically, sorted by candidate observation id, as:

    valuation fidelity [rule N2_VALUATION_FLOAT_FIDELITY/1; policy N2-ALT-8]: <id>: exact <decimal>, stored <float>,
    correctly rounded <float>, <RESULT>

RESULT is one of:
- FAITHFUL;
- FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO (the nonzero exact amount correctly rounds to zero; stated in words);
- UNFAITHFUL;
- NO_BINARY64_CONVERSION.

The exact amount is written as the exact decimal (always a terminating decimal: a sum of recorded decimals),
never rounded.

**Which checks are performed** (precedence unchanged from Revision 4):
- They run only where the Revision 3/4 resolution would supply a value. A conflict, a candidate insufficiency,
  NOT_REVALIDATED, NON_NUMERIC or a guard refusal comes first, and no fidelity check runs.
- N2-ALT-7 checks the selected representative only; N2-ALT-8 checks every permitted candidate with verified exact
  provenance.
- Legacy, out-of-scope, unverified and comparison-only candidates are never checked.

**Controls** (any failure stops the run):
- **N1.** Parts J-M are byte-identical to the committed `b5d02e3` versions.
- **N2.** The STORED evaluation (read back from the engine's own ExpectationsGap repository) discloses every check
  performed, with id, policy, rule, exact amount, stored float, conversion and result, and contains no fidelity
  text where none was performed.
- **N3.** Outcomes, selected values and evidence ids equal part M's same variant on every synthetic case and on every
  real-data row. Only notes may differ, and only by the appended fidelity explanation.
- **N4.** Earlier stored evaluations are unchanged after later ingestion (immutability after backfill).
- **N5.** Inputs are hash-verified.
"""

from __future__ import annotations

import contextlib
import dataclasses
import datetime as dt
import decimal
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE / "n2_revision5.json"
PINNED = "b5d02e3"
LAYOUTS = ("SINGLE", "COMBINED_FIRST", "COMPONENTS_FIRST")
RULE = "N2_VALUATION_FLOAT_FIDELITY/1"
POLICY_NAMES = {"ALT7": "N2-ALT-7", "STRONG": "N2-ALT-8"}


def _load(name: str, file: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HERE / file)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


M = _load("s0_net_debt_n2_revision4", "n2_revision4.py")  # part M, read only
L, K, J, H = M.L, M.K, M.J, M.H


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# =============================================================================================================
# REFERENCE MODEL (Revision 5): recorded fidelity checks
# =============================================================================================================

def exact_decimal(amount: Fraction) -> str:
    """The exact decimal of a terminating rational, built from its digits; no decimal context is involved."""
    if amount == 0:
        return "0"
    rest = amount.denominator
    for prime in (2, 5):
        while rest % prime == 0:
            rest //= prime
    if rest != 1:
        raise ValueError(f"{amount} is not a terminating decimal")
    k = 0
    while (amount.numerator * 10 ** k) % amount.denominator != 0:
        k += 1
    scaled = amount.numerator * 10 ** k // amount.denominator
    while k > 0 and scaled % 10 == 0:  # strip fractional trailing zeros only; integers stay plain
        scaled //= 10
        k -= 1
    return str(decimal.Decimal((1 if scaled < 0 else 0, tuple(int(d) for d in str(abs(scaled))), -k)))


def check_text(check: dict, policy: str) -> str:
    result = check["kind"]
    if result == "FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO":
        result += " (the nonzero exact amount correctly rounds to zero; information below binary64 precision is not kept)"
    return (f"valuation fidelity [rule {RULE}; policy {POLICY_NAMES[policy]}]: {check['observation_id']}: exact "
            f"{check['exact_decimal']}, stored {check['stored']}, correctly rounded {check['conversion']}, {result}")


@contextlib.contextmanager
def recorded_fidelity(policy: str, chunks, record: dict):
    """Part M's fidelity gate, with every performed check carried into the resolution's existing evidence note."""
    from investment_engine.expectations import reverse_dcf as rd
    original = L.resolve_net_debt_r3

    def resolver(metric_observations, documents, metric_id, company_id, as_of, period_end, **kwargs):
        resolution = original(metric_observations, documents, metric_id, company_id, as_of, period_end, **kwargs)
        checks = []
        if resolution.observation is not None:  # only where a value would otherwise be supplied
            period = resolution.observation.effective_at
            facts = rd._visible_facts(metric_observations, metric_id, company_id, as_of, rd._NET_DEBT_CATEGORIES)
            view = rd._NetDebtView(metric_observations, documents, company_id, as_of, period)
            for o in sorted((o for o in facts if o.effective_at == period), key=lambda o: o.observation_id):
                if policy == "ALT7" and o.observation_id != resolution.observation.observation_id:
                    continue  # N2-ALT-7 checks the selected representative only
                candidate = rd._classify_net_debt_candidate(o, view)
                if candidate.role is rd._NetDebtRole.COMPARISON_ONLY:
                    continue
                num = L.candidate_num(candidate, view, chunks)
                if num.exact is None:
                    continue  # legacy, out-of-scope or unverified: never checked
                checks.append({"observation_id": o.observation_id,
                               "representative": o.observation_id == resolution.observation.observation_id,
                               "exact_decimal": exact_decimal(num.exact), **M.fidelity(o.reported_value, num.exact)})
        record.setdefault("checks", []).append(checks)
        if not checks:
            return resolution
        explanation = "; ".join(check_text(c, policy) for c in checks)
        evidence_note = f"{resolution.evidence_note}; {explanation}" if resolution.evidence_note else explanation
        failing = [c for c in checks if not c["faithful"]]
        if not failing:
            return dataclasses.replace(resolution, evidence_note=evidence_note)
        reason = L.ModelReason("NET_DEBT_VALUATION_FLOAT_NOT_FAITHFUL")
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
    """variant: 'N/<policy>' (Revision 5 recording, R4 comparison) or 'M/<policy>' (part M, transient checks)."""
    kind, policy = variant.split("/")
    if kind == "M":
        with M.model(chunks, f"R4/{policy}", record):
            yield
        return
    with M.comparison("R4"), recorded_fidelity(policy, chunks, record), L.r3_consumer(chunks, cash_policy="A"):
        yield


def disclosure_failures(notes: str, checks: list, policy: str) -> list:
    """N2: the stored notes must hold every performed check, in full, and no fidelity text when none was performed."""
    failures = []
    if not checks and "valuation fidelity [" in notes:
        failures.append("fidelity text without a performed check")
    for c in checks:
        if check_text(c, policy) not in notes:
            failures.append(f"check of {c['observation_id']} not disclosed in full")
    return failures


# =============================================================================================================
# Synthetic cases (SYNTHETIC fixtures; not market evidence)
# =============================================================================================================

ACC1, ACC2 = L.ACC1, L.ACC2
T = J.T


def evaluate(variant, engine, gaps, store, as_of) -> dict:
    from investment_engine.expectations import reverse_dcf as rd
    docs, chunks, metrics, _i = store
    record: dict = {}
    with model(chunks, variant, record):
        gap = engine.evaluate(company_id=J.SYN_COMPANY, security_id="SYN-SEC", as_of=as_of, assumptions=H._assumptions())
    stored = gaps.get(gap.expectations_gap_id)  # the persisted evaluation, read back
    checks = record.get("checks", [[]])[-1] if record.get("checks") else []
    notes = stored.uncertainty.notes or ""
    return {"gap_id": stored.expectations_gap_id, "status": stored.gap_status.value,
            "selected_value": H._value(stored.assumptions.get("net_debt")), "evidence_ids": sorted(stored.evidence),
            "stored_notes": notes, "checks_performed": checks,
            "disclosure_failures": disclosure_failures(notes, checks, variant.split("/")[1]) if variant.startswith("N/") else []}


def run_case(case: dict, variant: str) -> dict:
    store, engine, gaps = J._syn_store()
    metrics = store[2]
    steps, violations, snap_obs, snap_gaps = [], [], {}, {}
    for step in case["steps"]:
        kind = step[0]
        if kind == "ingest":
            recorded_at, spec = step[1], step[2]
            accn = (step[3] if len(step) > 3 else None) or ACC1
            override = step[4] if len(step) > 4 else None
            with M.comparison("R4"):
                if override is not None:
                    K.ingest(store, policy=override, company_id=J.SYN_COMPANY, cik=J.SYN_CIK, responses=K.responses(spec, accn),
                             accepted=J.SYN_ACCEPTED, recorded_at=recorded_at, run_id=f"N-{recorded_at:%m%d}")
                else:
                    L.r3_ingest(store, recorded_at=recorded_at, spec=spec, accn=accn)
            steps.append({"ingest": recorded_at.isoformat(), "accession": accn})
        elif kind == "manual_fact":
            _k, oid, metric_id, value, public_at, recorded_at = step
            L.add_manual_fact(store, oid, metric_id, value, public_at, recorded_at)
            steps.append({"manual_fact": oid})
        elif kind == "evaluate":
            steps.append({"evaluate": {"as_of": step[1].isoformat(), **evaluate(variant, engine, gaps, store, step[1])}})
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
    r1, r2, r3 = T(2026, 9, 1), T(2026, 10, 1), T(2026, 10, 20)
    octo = T(2026, 10, 15)

    def r2spec(noncurrent, current, cash):
        return {"LongTermDebtNoncurrent": [("USD", noncurrent)], "DebtCurrent": [("USD", current)],
                "CashAndCashEquivalentsAtCarryingValue": [("USD", cash)]}

    cancel, one = r2spec("1e30", "1", "1e30"), r2spec("1", "0", "0")
    return {
        "N1_ordinary_faithful_value": {"what": "R2 700 + 100 - 200: exact 600, stored 600.0.",
                                       "steps": [("ingest", r1, r2spec("700", "100", "200")), ("evaluate", octo)]},
        "N2_faithful_underflow_to_zero": {"what": "Noncurrent 1E-400 (part M's F7): exact 1E-400, stored and correctly "
                                                  "rounded 0.0.",
                                          "steps": [("ingest", r1, r2spec("1e-400", "0", "0")), ("evaluate", octo)]},
        "N3_fidelity_refusal": {"what": "Cancellation (part M's F1): exact 1, stored 0.0.",
                                "steps": [("ingest", r1, cancel), ("evaluate", octo)]},
        "N4_faithful_lower_id_beside_unfaithful": {"what": "Part M's F2b: accurate exact 1 (lower id), cancelling exact 1 "
                                                            "stored 0.0 (higher id).",
                                                    "steps": [("ingest", r1, one), ("ingest", r2, cancel, ACC2), ("evaluate", octo)]},
        "N4_rev_ingestion_reversed": {"what": "N4 with the higher-id filing ingested first.",
                                      "steps": [("ingest", r1, cancel, ACC2), ("ingest", r2, one), ("evaluate", octo)]},
        "N5_unfaithful_lower_id_beside_faithful": {"what": "Part M's F2a: the cancelling candidate has the lower id.",
                                                    "steps": [("ingest", r1, cancel), ("ingest", r2, one, ACC2), ("evaluate", octo)]},
        "N5_rev_ingestion_reversed": {"what": "N5 with the higher-id filing ingested first.",
                                      "steps": [("ingest", r1, one, ACC2), ("ingest", r2, cancel), ("evaluate", octo)]},
        "N6_backfill_keeps_earlier_evaluations": {
            "what": "An accurate filing is evaluated (stored with its check). A later run records an unfaithful filing "
                    "public 2026-05-01 (backfill); the same date is evaluated again. The first stored evaluation must be "
                    "unchanged.",
            "steps": [("ingest", r1, one), ("evaluate", octo), ("ingest", r3, cancel, ACC2), ("evaluate", octo)]},
        "N7_another_input_blocks": {"what": "A faithful net debt with a revenue conflict: the net-debt explanation, "
                                            "including the check, is kept in the blocked evaluation.",
                                    "steps": [("manual_fact", "SYN-REV-2", "REVENUE", 1100.0, T(2026, 2, 21), T(2026, 8, 1)),
                                              ("ingest", r1, r2spec("700", "100", "200")), ("evaluate", octo)]},
        "N8_higher_priority_conflict_runs_no_check": {"what": "Part M's F4: a genuine conflict; no check is performed.",
                                                       "steps": [("ingest", r1, cancel), ("ingest", r2, r2spec("2", "0", "0"), ACC2),
                                                                 ("evaluate", octo)]},
        "N9_out_of_scope_FACT_is_never_checked": {"what": "Part M's F10: an out-of-scope FACT 1.0 (lower id) beside the "
                                                          "cancelling derivation.",
                                                  "steps": [("manual_fact", "LEGACY-ND-FACT", "NET_DEBT", 1.0, T(2026, 2, 21), T(2026, 8, 1)),
                                                            ("ingest", r1, cancel), ("evaluate", octo)]},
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
        gaps = InMemoryExpectationsGapRepository()
        with model(chunks, variant, record):
            engine = ReverseDCFEngine(
                metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                data_health=InMemoryDataHealthRunRepository(), expectations_gaps=gaps,
                methodology_version="methodology_v2.4", run_id=f"N-{label}-{ticker}-{as_of:%Y%m%d}", documents=docs,
                period_identities=identities)
            gap = engine.evaluate(company_id=ticker, security_id=f"{ticker}-SEC", as_of=as_of, assumptions=H._assumptions())
            condition = H._engine_net_debt(metrics, docs, ticker, as_of, anchor)
        stored = gaps.get(gap.expectations_gap_id)
        checks = record["checks"][0] if record.get("checks") else []  # the engine's own resolution of this evaluation
        notes = stored.uncertainty.notes or ""
        rows.append({"as_of": as_of.date().isoformat(), "status": stored.gap_status.value, "net_debt_input": condition,
                     "selected_value": H._value(stored.assumptions.get("net_debt")), "evidence_ids": sorted(stored.evidence),
                     "notes": notes, "checks": len(checks), "kinds": sorted({c["kind"] for c in checks}),
                     "disclosure_failures": disclosure_failures(notes, checks, variant.split("/")[1])
                     if variant.startswith("N/") else []})
    return rows


def compare_rows(m_rows: dict, n_rows: dict) -> dict:
    changes = Counter()
    explanation_only = True
    for ticker, rows in m_rows.items():
        for a, b in zip(rows, n_rows[ticker]):
            for field in ("status", "net_debt_input", "selected_value", "evidence_ids"):
                if a[field] != b[field]:
                    changes[field] += 1
            if a["notes"] != b["notes"]:
                changes["notes"] += 1
                if not b["checks"] or "valuation fidelity [" not in b["notes"]:
                    explanation_only = False
            elif b["checks"]:
                explanation_only = False  # a performed check must change the stored notes
    return {"rows_changed_by_field": dict(sorted(changes.items())),
            "every_notes_change_is_the_recorded_explanation_and_every_check_is_recorded": explanation_only}


def real_data(responses_by_ticker, accepted) -> tuple[dict, dict]:
    exports = {layout: json.loads((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    R2c = H._local("contract_simulation")
    controls = {"N2_real_data_disclosure": True, "N3_real_data_outcomes_values_evidence_equal_part_M": True}
    out = {}
    for store_type in ("fresh", "legacy_as_is", "legacy_plus_one_run"):
        out[store_type] = {}
        for layout in LAYOUTS:
            rows = {v: {} for v in ("M/ALT7", "N/ALT7", "M/STRONG", "N/STRONG")}
            for ticker, cik in sorted(H.s0b3.SAMPLE.items()):
                if store_type == "fresh":
                    store = J._new_store()
                    for n, pairs in enumerate(J._runs(layout, R2c)):
                        with M.comparison("R4"), L.r3_arithmetic():
                            K.ingest(store, policy="N2_R2", company_id=ticker, cik=cik,
                                     responses={p: responses_by_ticker[ticker].get(p) for p in pairs}, accepted=accepted[ticker],
                                     recorded_at=H.s1.RECORDED + dt.timedelta(days=n), run_id=f"S0-ND-{layout}-{n}")
                else:
                    store = H._legacy_store(ticker, cik, responses_by_ticker, accepted, exports[layout]["issuers"][ticker])
                    if store_type == "legacy_plus_one_run":
                        with M.comparison("R4"), L.r3_arithmetic():
                            K.ingest(store, policy="N2_R2", company_id=ticker, cik=cik,
                                     responses={p: responses_by_ticker[ticker].get(p) for p in H.s0b3.CONCEPTS},
                                     accepted=accepted[ticker], recorded_at=H.s1.RECORDED + J.REINGEST_OFFSET,
                                     run_id=f"N-REINGEST-{layout}")
                for v in rows:
                    rows[v][ticker] = evaluate_rows(store, ticker, f"{store_type}-{layout}", v)
            entry = {}
            for policy in ("ALT7", "STRONG"):
                m_rows, n_rows = rows[f"M/{policy}"], rows[f"N/{policy}"]
                flat = [r for rs in n_rows.values() for r in rs]
                comparison = compare_rows(m_rows, n_rows)
                if any(f in comparison["rows_changed_by_field"] for f in ("status", "net_debt_input", "selected_value", "evidence_ids")) \
                        or not comparison["every_notes_change_is_the_recorded_explanation_and_every_check_is_recorded"]:
                    controls["N3_real_data_outcomes_values_evidence_equal_part_M"] = False
                if any(r["disclosure_failures"] for r in flat):
                    controls["N2_real_data_disclosure"] = False
                entry[POLICY_NAMES[policy]] = {
                    "rows": len(flat), "status_counts": dict(sorted(Counter(r["status"] for r in flat).items())),
                    "usable": sum(1 for r in flat if r["status"] == "SOLVED"),
                    "rows_with_checks": sum(1 for r in flat if r["checks"]), "checks": sum(r["checks"] for r in flat),
                    "check_results": dict(sorted(Counter(k for r in flat for k in r["kinds"]).items())),
                    "revision_5_vs_part_M": comparison,
                    "example_recorded_note": next((r["notes"] for r in flat if r["checks"]), None)}
            out[store_type][layout] = entry
    return out, controls


# =============================================================================================================

def main() -> None:
    from investment_engine.point_in_time import market_data as md
    controls = {"N1_parts_J_to_M_are_the_committed_b5d02e3_versions": all(
        _sha256(subprocess.run(["git", "show", f"{PINNED}:diagnostics/s0_net_debt_blockers/{f}"], cwd=REPO, check=True,
                               capture_output=True).stdout) == _sha256((HERE / f).read_bytes())
        for f in ("n2_component_variants.py", "n2_revision2.py", "n2_revision3.py", "n2_revision4.py",
                  "n2_component_variants.json", "n2_revision2.json", "n2_revision3.json", "n2_revision4.json"))}
    part_h = json.loads((HERE / "implementation_comparison.json").read_text())
    master_hashes = {layout: _sha256((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    controls["N5_inputs_hash_verified"] = master_hashes == part_h["master_export_sha256"]
    _manifest, responses_by_ticker, accepted = H.s1._load_inputs(md.decode_sec_json)

    synthetic = {}
    disclosure_ok = immutability_ok = equal_m = no_check_after_refusal = True
    all_cases = {**cases(), **{f"part M {k}": v for k, v in M.cases().items()}}
    for name, case in all_cases.items():
        entry = {"what": case["what"]}
        for policy in ("ALT7", "STRONG"):
            n = run_case(case, f"N/{policy}")
            m = run_case(case, f"M/{policy}")
            entry[f"Revision 5, {POLICY_NAMES[policy]}"] = n
            n_ev = [s["evaluate"] for s in n["steps"] if "evaluate" in s]
            m_ev = [s["evaluate"] for s in m["steps"] if "evaluate" in s]
            if [(e["status"], e["selected_value"], e["evidence_ids"]) for e in n_ev] != \
                    [(e["status"], e["selected_value"], e["evidence_ids"]) for e in m_ev]:
                equal_m = False
            if any(e["disclosure_failures"] for e in n_ev):
                disclosure_ok = False
            if n["immutability_violations"]:
                immutability_ok = False
            if name in ("N8_higher_priority_conflict_runs_no_check",) and any(e["checks_performed"] for e in n_ev):
                no_check_after_refusal = False
        synthetic[name] = entry
    controls.update({"N2_synthetic_stored_evaluations_disclose_every_check": disclosure_ok,
                     "N3_synthetic_outcomes_values_evidence_equal_part_M": equal_m,
                     "N4_earlier_evaluations_immutable": immutability_ok,
                     "precedence_no_check_after_a_higher_priority_refusal": no_check_after_refusal})
    real, real_controls = real_data(responses_by_ticker, accepted)
    controls.update(real_controls)
    if not all(controls.values()):
        raise SystemExit(f"a control failed: {controls}")
    out = {
        "label": "S0 data-blocker investigation, part N (APPENDED): N2 Revision 5, recorded valuation-fidelity checks. "
                 "The N2 behaviour is an UNIMPLEMENTED, UNAPPROVED REFERENCE MODEL. Read-only.",
        "script_sha256": _sha256(Path(__file__).read_bytes()),
        "pinned_parts_J_to_M": PINNED,
        "rule": RULE,
        "inputs_sha256": {"master_export": master_hashes, **{n: _sha256((HERE / n).read_bytes()) for n in (
            "n2_revision4.py", "n2_revision4.json", "n2_revision3.py", "implementation_comparison.json")}},
        "controls": controls,
        "synthetic_cases": synthetic,
        "real_data": real,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"controls": controls}, indent=1))


if __name__ == "__main__":
    main()
