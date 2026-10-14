"""S0 data-blocker investigation, part O: the implemented net-debt N2 (owner approval 2026-10-13; RFC
docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md §11) compared with the APPROVED REFERENCE BEHAVIOUR and with
master's production. APPENDED: parts A-N and every earlier output are read only and never rewritten.

    # 1. Under the approval commit (src identical to master 0338f5c): the reference model and master's production
    git worktree add <scratch>/ref-51b2481 51b2481
    PYTHONPATH=<scratch>/ref-51b2481/src:. .venv/bin/python \\
        diagnostics/s0_net_debt_blockers/n2_implementation_comparison.py export-reference
    # 2. Under the implementation branch: production, compared with the export
    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/n2_implementation_comparison.py compare

Read-only diagnostic. Nothing is persisted outside the git-ignored export directory and this file's JSON output.

**The approved reference behaviour** is part N's model `N/STRONG`, exactly as part N ran it: part K's Revision 2
producer under part L's exact arithmetic and part M's R4 comparison; part L's resolver and guard with cash policy A;
part N's recorded N2-ALT-8 gate. It monkeypatches master's functions, so it can only run against master's code; step 1
therefore runs in a worktree of the approval commit. Step 1 also records master's own production on the same inputs,
for a before/after summary.

**Step 2** runs production unchanged: `metric_observations_from_xbrl_facts` and `ReverseDCFEngine(chunks=...)`. A
synthetic step pinned to master's producer (`PRODUCTION`) uses part K's verified transcription of it (`CURRENT`,
control K1); a step pinned to Revision 1 (`N2_R1`) uses part K's Revision 1 producer. Store fingerprints after every
step show whether both sides built the same store.

**Measured:**
- the synthetic cases of parts J (12), K (22), L (19), M (22) and N (9): every step's evaluation, read back from the
  engine's own repository, every operational read and every store fingerprint;
- the #24 DEVELOPMENT data, 741 rows per store type: fresh stores (three ingestion layouts), legacy stores as is,
  and legacy stores after one N2 run. Outcomes (status), net-debt conditions, selected values, evidence ids and
  stored explanations are compared separately, and so are store fingerprints.

**Controls** (any failure stops the run):
- **O1.** Parts H and J-N are byte-identical to the approval commit's, and to the files the export recorded.
- **O2.** The export ran under a clean worktree of the approval commit, and its inputs are hash-verified.
- **O3.** Every synthetic step pinned to master's producer, or to Revision 1's, builds the same store on both sides.
- **O4.** The legacy stores (as is) are identical on both sides.
- **O5.** The comparison is not vacuous: three deliberate in-memory perturbations of production (the recorded policy
  name, the chunk locator, and the R4 correction undone in the consumer) are each detected, and the unperturbed run
  differs nowhere.

Every production row that differs from master's production is classified: a fidelity check appended only; ids
renamed only (identical id-free evidence descriptors); additional evidence; or a changed outcome or value.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE / "n2_implementation_comparison.json"
EXPORT = REPO / "data" / "s0_net_debt_blockers" / "n2_reference_export"
APPROVAL_COMMIT = "51b24811c31c3e69dd6ca9976ec16864c2739487"
LAYOUTS = ("SINGLE", "COMBINED_FIRST", "COMPONENTS_FIRST")
STORE_TYPES = ("fresh", "legacy_as_is", "legacy_plus_one_run")
PINNED_FILES = ("implementation_comparison.py", "n2_component_variants.py", "n2_revision2.py", "n2_revision3.py",
                "n2_revision4.py", "n2_revision5.py", "contract_simulation.py")


def _load(name: str, file: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HERE / file)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


N = _load("s0_net_debt_n2_revision5", "n2_revision5.py")  # part N, read only (it loads parts M, L, K, J and H)
M, L, K, J, H = N.M, N.L, N.K, N.J, N.H


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _digest(value) -> str:
    return _sha256(json.dumps(value, sort_keys=True, default=str).encode("utf-8"))


def _production_code() -> bool:
    try:
        import investment_engine.point_in_time.net_debt_variants  # noqa: F401
    except ImportError:
        return False
    return True


# ---------------------------------------------------------------------------------------------------------------
# Shared: fingerprints, rows, conditions
# ---------------------------------------------------------------------------------------------------------------

def fingerprint(store) -> dict:
    """Every stored observation, document and chunk, by id, as a hash of all its fields (part H's record)."""
    docs, chunks, metrics, _identities = store
    return {
        "observations": {o.observation_id: _sha256(H._fingerprint(H._observation_record(o)).encode("utf-8"))
                         for o in metrics._by_id.values()},
        "documents": {d.document_version_id: _digest([d.source_id, d.source_type, d.content_hash, d.document_location,
                                                      d.publicly_available_at.isoformat(), d.ingested_at.isoformat(),
                                                      d.recorded_at.isoformat()])
                      for d in docs._by_version.values()},
        "chunks": {c.chunk_id: _digest([c.document_version_id, c.locator, c.raw_text.text, c.content_hash,
                                        c.publicly_available_at.isoformat(), c.ingested_at.isoformat(),
                                        c.recorded_at.isoformat()])
                   for c in chunks._chunks.values()},
    }


def condition_of(resolution) -> dict:
    """Part H's net-debt condition vocabulary for a resolution."""
    reason = resolution.reason.value if resolution.reason else None
    condition = {None: "RESOLVED", "VALUE_CONFLICT": "CONFLICT", "CASH_VALUE_CONFLICT": "CONFLICT", "MISSING": "MISSING",
                 "INCOHERENT_SNAPSHOT": "INCOHERENT_SNAPSHOT"}.get(reason, f"INSUFFICIENT:{reason}")
    return {"condition": condition, "reason": reason,
            "value": H._value(resolution.observation.reported_value) if resolution.observation else None,
            "comparison_only": list(resolution.comparison_only_ids)}


@contextlib.contextmanager
def reference_model(chunks):
    """Part N's model N/STRONG: the approved reference behaviour (R4 comparison, cash policy A, recorded N2-ALT-8)."""
    with N.model(chunks, "N/STRONG", {}):
        yield


def new_engine(store, gaps, run_id: str, mode: str):
    from investment_engine.expectations import ReverseDCFEngine
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository
    docs, chunks, metrics, identities = store
    extra = {"chunks": chunks} if mode == "production" else {}
    return ReverseDCFEngine(metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                            data_health=InMemoryDataHealthRunRepository(), expectations_gaps=gaps,
                            methodology_version="methodology_v2.4", run_id=run_id, documents=docs,
                            period_identities=identities, **extra)


def evaluation_row(store, engine, gaps, company_id: str, security_id: str, as_of, period_end, mode: str) -> dict:
    """One evaluation, read back from the engine's own repository, and the net-debt condition at the period.
    mode: 'reference' (part N's model), 'master' (master's production) or 'production' (this branch)."""
    from investment_engine.expectations import reverse_dcf as rd
    docs, chunks, metrics, _identities = store
    context = reference_model(chunks) if mode == "reference" else contextlib.nullcontext()
    with context:
        gap = engine.evaluate(company_id=company_id, security_id=security_id, as_of=as_of, assumptions=H._assumptions())
        if mode == "production":
            resolution = rd._resolve_net_debt(metrics, docs, "NET_DEBT", company_id, as_of, period_end, chunks=chunks)
        else:
            resolution = rd._resolve_net_debt(metrics, docs, "NET_DEBT", company_id, as_of, period_end)
    stored = gaps.get(gap.expectations_gap_id)
    return {"as_of": as_of.isoformat(), "status": stored.gap_status.value, "net_debt": condition_of(resolution),
            "selected_value": H._value(stored.assumptions.get("net_debt")), "evidence_ids": sorted(stored.evidence),
            "evidence_descriptors": sorted(J.descriptor(store, i) for i in stored.evidence),
            "notes": stored.uncertainty.notes or ""}


# ---------------------------------------------------------------------------------------------------------------
# Synthetic cases
# ---------------------------------------------------------------------------------------------------------------

def suites() -> dict:
    return {"J": J.synthetic_cases(), "K": K.cases(), "L": L.cases(), "M": M.cases(), "N": N.cases()}


def _production_ingest(store, responses, recorded_at, run_id: str):
    from investment_engine.point_in_time import market_data as md
    docs, chunks, metrics, identities = store
    md.metric_observations_from_xbrl_facts(
        company_id=J.SYN_COMPANY, cik=J.SYN_CIK, concept_responses=responses, filing_accepted_at=J.SYN_ACCEPTED,
        documents=docs, metric_observations=metrics, chunks=chunks, period_identities=identities, run_id=run_id,
        methodology_version="methodology_v2.4", ingested_at=recorded_at, recorded_at=recorded_at)


def run_case(case: dict, mode: str) -> dict:
    """mode 'reference' (step 1) or 'production' (step 2). Ingestion, manual facts, evaluations and operational reads,
    with a store fingerprint after every step and immutability checks of every earlier observation and evaluation."""
    store, reference_engine, gaps = J._syn_store()
    engine = reference_engine if mode == "reference" else new_engine(store, gaps, "O-SYN", "production")
    metrics = store[2]
    steps, violations, snap_obs, snap_gaps = [], [], {}, {}
    for step in case["steps"]:
        kind = step[0]
        if kind == "ingest":
            recorded_at, spec = step[1], step[2]
            accn = (step[3] if len(step) > 3 else None) or L.ACC1
            override = step[4] if len(step) > 4 else None
            responses, run_id = K.responses(spec, accn), f"O-{recorded_at:%m%d}"
            common = dict(company_id=J.SYN_COMPANY, cik=J.SYN_CIK, responses=responses, accepted=J.SYN_ACCEPTED,
                          recorded_at=recorded_at, run_id=run_id)
            if mode == "reference":
                with M.comparison("R4"):
                    if override is not None:
                        K.ingest(store, policy=override, **common)
                    else:
                        with L.r3_arithmetic():
                            K.ingest(store, policy="N2_R2", **common)
            elif override == "PRODUCTION":
                K.ingest(store, policy="CURRENT", **common)  # part K's verified transcription of master's producer
            elif override is not None:
                K.ingest(store, policy=override, **common)
            else:
                _production_ingest(store, responses, recorded_at, run_id)
            record = {"kind": "ingest", "recorded_at": recorded_at.isoformat(), "accession": accn, "pinned": override}
        elif kind == "manual_fact":
            _k, oid, metric_id, value, public_at, recorded_at = step
            L.add_manual_fact(store, oid, metric_id, value, public_at, recorded_at)
            record = {"kind": "manual_fact", "observation_id": oid}
        elif kind == "evaluate":
            record = {"kind": "evaluate", **evaluation_row(store, engine, gaps, J.SYN_COMPANY, "SYN-SEC", step[1], J.SYN_E, mode)}
        elif kind == "operational_read":
            record = {"kind": "operational_read", "at": step[1].isoformat(), **{
                metric_id: sorted(repr(o.reported_value) for o in metrics.operational_replay_as_of_at_period(
                    metric_id, J.SYN_COMPANY, step[1], effective_at=J.SYN_E)) for metric_id in ("DEBT_CURRENT", "NET_DEBT")}}
        else:
            raise SystemExit(f"unknown step kind {kind!r}")
        record["store"] = fingerprint(store)
        steps.append(record)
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


# ---------------------------------------------------------------------------------------------------------------
# Real data (#24 DEVELOPMENT evidence)
# ---------------------------------------------------------------------------------------------------------------

def _inputs():
    from investment_engine.point_in_time import market_data as md
    _manifest, responses_by_ticker, accepted = H.s1._load_inputs(md.decode_sec_json)  # hash-verified
    return responses_by_ticker, accepted


def build_store(store_type: str, layout: str, ticker: str, cik: int, responses_by_ticker, accepted, exports,
                producer: str):
    """producer: 'reference' (part K's Revision 2 producer under part L's arithmetic and part M's R4 comparison, as
    part N ran it), 'master' (master's production) or 'production' (this branch)."""
    from investment_engine.point_in_time import market_data as md

    def ingest(store, pairs, recorded_at, run_id):
        kwargs = dict(company_id=ticker, cik=cik, responses={p: responses_by_ticker[ticker].get(p) for p in pairs},
                      accepted=accepted[ticker], recorded_at=recorded_at, run_id=run_id)
        if producer == "reference":
            with M.comparison("R4"), L.r3_arithmetic():
                K.ingest(store, policy="N2_R2", **kwargs)
        elif producer == "master":
            K.ingest(store, policy="PRODUCTION", **kwargs)
        else:
            docs, chunks, metrics, identities = store
            md.metric_observations_from_xbrl_facts(
                company_id=ticker, cik=cik, concept_responses=kwargs["responses"], filing_accepted_at=accepted[ticker],
                documents=docs, metric_observations=metrics, chunks=chunks, period_identities=identities, run_id=run_id,
                methodology_version="methodology_v2.4", ingested_at=recorded_at, recorded_at=recorded_at)

    if store_type == "fresh":
        store = J._new_store()
        for n, pairs in enumerate(J._runs(layout, H._local("contract_simulation"))):
            ingest(store, pairs, H.s1.RECORDED + dt.timedelta(days=n), f"S0-ND-{layout}-{n}")
        return store
    store = H._legacy_store(ticker, cik, responses_by_ticker, accepted, exports[layout]["issuers"][ticker])
    if store_type == "legacy_plus_one_run":
        ingest(store, H.s0b3.CONCEPTS, H.s1.RECORDED + J.REINGEST_OFFSET, f"O-REINGEST-{layout}")
    return store


def rows_for(store, ticker: str, label: str, mode: str) -> list[dict]:
    from investment_engine.expectations import InMemoryExpectationsGapRepository
    from investment_engine.expectations import reverse_dcf as rd
    metrics = store[2]
    rows = []
    for as_of in H.s0b3.GRID:
        anchor = max((d for d in (rd._latest_effective_at(metrics, "REVENUE", ticker, as_of),
                                  rd._latest_effective_at(metrics, "DILUTED_SHARES_OUTSTANDING", ticker, as_of)) if d),
                     default=None)
        gaps = InMemoryExpectationsGapRepository()
        engine = new_engine(store, gaps, f"O-{label}-{ticker}-{as_of:%Y%m%d}", mode)
        rows.append(evaluation_row(store, engine, gaps, ticker, f"{ticker}-SEC", as_of, anchor, mode))
    return rows


# ---------------------------------------------------------------------------------------------------------------
# Step 1: export under the approval commit (master's code)
# ---------------------------------------------------------------------------------------------------------------

def export_reference() -> None:
    import investment_engine
    if _production_code():
        raise SystemExit("export-reference must run under the approval commit's code (PYTHONPATH=<worktree>/src)")
    root = Path(investment_engine.__file__).resolve().parents[2]
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(root), "status", "--porcelain"], check=True, capture_output=True, text=True).stdout
    if head != APPROVAL_COMMIT or dirty.strip():
        raise SystemExit(f"the loaded code is not a clean worktree of {APPROVAL_COMMIT}: {root} at {head}")
    pinned = {f: _sha256((HERE / f).read_bytes()) for f in PINNED_FILES}
    for f, digest in pinned.items():
        committed = subprocess.run(["git", "-C", str(root), "show", f"HEAD:diagnostics/s0_net_debt_blockers/{f}"],
                                   check=True, capture_output=True).stdout
        if _sha256(committed) != digest:
            raise SystemExit(f"{f} differs from the approval commit's")
    part_h = json.loads((HERE / "implementation_comparison.json").read_text())
    master_hashes = {layout: _sha256((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    if master_hashes != part_h["master_export_sha256"]:
        raise SystemExit("part H's master export is not the hash-verified one")
    responses_by_ticker, accepted = _inputs()
    exports = {layout: json.loads((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    EXPORT.mkdir(parents=True, exist_ok=True)

    synthetic = {suite: {name: run_case(case, "reference") for name, case in cases.items()}
                 for suite, cases in suites().items()}
    (EXPORT / "synthetic.json").write_text(json.dumps(synthetic, sort_keys=True) + "\n")
    print("synthetic exported", {suite: len(cases) for suite, cases in synthetic.items()})

    for store_type in STORE_TYPES:
        for layout in LAYOUTS:
            issuers = {}
            for ticker, cik in sorted(H.s0b3.SAMPLE.items()):
                reference_store = build_store(store_type, layout, ticker, cik, responses_by_ticker, accepted, exports,
                                              "reference")
                master_store = build_store(store_type, layout, ticker, cik, responses_by_ticker, accepted, exports,
                                           "master")
                issuers[ticker] = {
                    "reference_rows": rows_for(reference_store, ticker, f"{store_type}-{layout}-ref", "reference"),
                    "reference_store": fingerprint(reference_store),
                    "master_rows": rows_for(master_store, ticker, f"{store_type}-{layout}-master", "master"),
                }
            (EXPORT / f"{store_type}-{layout}.json").write_text(json.dumps(issuers, sort_keys=True) + "\n")
            print(store_type, layout, "exported")
    manifest = {"approval_commit": head, "pinned_files_sha256": pinned, "master_export_sha256": master_hashes,
                "files": {p.name: _sha256(p.read_bytes()) for p in sorted(EXPORT.glob("*.json")) if p.name != "manifest.json"}}
    (EXPORT / "manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=1) + "\n")
    print("manifest written")


# ---------------------------------------------------------------------------------------------------------------
# Step 2: compare under the implementation branch
# ---------------------------------------------------------------------------------------------------------------

# One recorded valuation-fidelity check (RFC §3.15): id, exact amount, stored float, conversion, result.
CHECK = re.compile(r"valuation fidelity \[rule N2_VALUATION_FLOAT_FIDELITY/1; policy N2-ALT-8\]: (\S+): exact (\S+), "
                   r"stored (\S+), correctly rounded (\S+), (FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO|FAITHFUL|UNFAITHFUL|"
                   r"NO_BINARY64_CONVERSION)")

ROW_FIELDS = {"outcomes": ("status",), "net_debt_conditions": ("net_debt",), "values": ("selected_value",),
              "evidence_ids": ("evidence_ids",), "evidence_descriptors": ("evidence_descriptors",),
              "explanations": ("notes",)}


def _row_differences(expected: dict, actual: dict) -> list[str]:
    return [group for group, fields in ROW_FIELDS.items() if any(expected[f] != actual[f] for f in fields)]


def _store_differences(expected: dict, actual: dict) -> dict:
    out = {}
    for part in ("observations", "documents", "chunks"):
        missing = sorted(set(expected[part]) - set(actual[part]))
        extra = sorted(set(actual[part]) - set(expected[part]))
        changed = sorted(k for k in set(expected[part]) & set(actual[part]) if expected[part][k] != actual[part][k])
        if missing or extra or changed:
            out[part] = {"only_in_reference": missing[:10], "only_in_production": extra[:10], "changed": changed[:10],
                         "counts": [len(missing), len(extra), len(changed)]}
    return out


# The id of a component instant or NET_DEBT input in either identity scheme: N2's variant id, or the pre-N2 id.
COMPONENT_ID = re.compile(r"XBRL-\d+-[A-Z_]+-(?:V-[0-9a-f]{64}|\d{7,10}-\d{2}-\d{6}-INSTANT-\d{4}-\d{2}-\d{2})")
APPENDED_CHECKS = re.compile(r"(?:; |(?:^| \| )net debt evidence: )valuation fidelity \[rule N2_VALUATION_FLOAT_FIDELITY/1; "
                             r"policy N2-ALT-8\]: .*$")


def classify_change(master: dict, production: dict) -> str:
    """How a production row differs from master's production on the same store type, layout and date."""
    if (master["status"], master["selected_value"]) != (production["status"], production["selected_value"]):
        return "outcome or value changed"
    if master["evidence_descriptors"] != production["evidence_descriptors"]:
        return "additional or different evidence (id-free descriptors differ)"
    if master["evidence_ids"] != production["evidence_ids"]:
        if COMPONENT_ID.sub("ID", master["notes"]) == COMPONENT_ID.sub("ID", production["notes"]):
            return "ids renamed only (identical id-free descriptors and explanations)"
        return "ids renamed, explanation otherwise changed"
    if APPENDED_CHECKS.sub("", production["notes"]) == master["notes"]:
        return "fidelity check appended only"
    return "explanation otherwise changed"


def _summary(rows: list[dict]) -> dict:
    return {"rows": len(rows), "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
            "usable": sum(1 for r in rows if r["status"] == "SOLVED"),
            "net_debt_conditions": dict(sorted(Counter(r["net_debt"]["condition"] for r in rows).items())),
            "rows_with_fidelity_checks": sum(1 for r in rows if CHECK.search(r["notes"])),
            "fidelity_checks": sum(len(CHECK.findall(r["notes"])) for r in rows),
            "fidelity_results": dict(sorted(Counter(m[-1] for r in rows for m in CHECK.findall(r["notes"])).items()))}


def _synthetic_differences(exported: dict, suite: str) -> list:
    found = []
    for name, case in suites()[suite].items():
        production = json.loads(json.dumps(run_case(case, "production"), default=str))
        for n, (expected, actual) in enumerate(zip(exported[suite][name]["steps"], production["steps"])):
            fields = _row_differences(expected, actual) if expected["kind"] == "evaluate" else []
            if _store_differences(expected["store"], actual["store"]):
                fields.append("store")
            if fields:
                found.append([name, n, fields])
    return found


def negative_controls(exported: dict) -> dict:
    """O5: perturb production in memory, one change at a time, and require the comparison to detect it."""
    from fractions import Fraction
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time import market_data as md
    from investment_engine.point_in_time import net_debt_variants as nv

    def revision_3_comparison(a, b):  # the R4 correction undone: the exact side's STORED float is compared first
        if a.unit is not None and b.unit is not None and a.unit != b.unit:
            return nv.Comparison.NOT_COMPARABLE
        if a.exact is not None and b.exact is not None:
            return nv.Comparison.EQUAL if a.exact == b.exact else nv.Comparison.DIFFERENT
        if a.value != b.value:
            return nv.Comparison.DIFFERENT
        if a.exact is None and b.exact is None:
            return nv.Comparison.EQUAL_AT_FLOAT_PRECISION
        known, other = (a.exact, b.value) if a.exact is not None else (b.exact, a.value)
        return nv.Comparison.EQUAL_AT_FLOAT_PRECISION if Fraction(other) == known else nv.Comparison.UNESTABLISHED

    perturbations = {
        "recorded policy name changed": ("N", nv, "VALUATION_FIDELITY_POLICY", "N2-ALT-X"),
        "chunk locator changed": ("J", md, "instant_chunk_locator", lambda **_fields: "perturbed"),
        "R4 correction undone in the consumer": ("M", rd, "compare_quantities", revision_3_comparison),
    }
    out = {}
    for label, (suite, module, name, replacement) in perturbations.items():
        original = getattr(module, name)
        setattr(module, name, replacement)
        try:
            found = _synthetic_differences(exported, suite)
        finally:
            setattr(module, name, original)
        out[label] = {"suite": suite, "differing_steps": len(found), "examples": found[:3]}
    found = _synthetic_differences(exported, "N")
    out["unperturbed"] = {"suite": "N", "differing_steps": len(found), "examples": found[:3]}
    return out


def compare() -> None:
    if not _production_code():
        raise SystemExit("compare must run under the implementation branch's code (PYTHONPATH=src)")
    manifest = json.loads((EXPORT / "manifest.json").read_text())
    controls = {
        "O1_pinned_diagnostics_equal_the_approval_commit_and_the_export": all(
            _sha256(subprocess.run(["git", "show", f"{APPROVAL_COMMIT}:diagnostics/s0_net_debt_blockers/{f}"], cwd=REPO,
                                   check=True, capture_output=True).stdout) == _sha256((HERE / f).read_bytes())
            == manifest["pinned_files_sha256"][f] for f in PINNED_FILES),
        "O2_export_from_a_clean_worktree_of_the_approval_commit": manifest["approval_commit"] == APPROVAL_COMMIT,
        "O2_inputs_hash_verified": manifest["master_export_sha256"] == {
            layout: _sha256((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS},
        "O2_export_files_hash_verified": all(_sha256((EXPORT / name).read_bytes()) == digest
                                             for name, digest in manifest["files"].items()),
    }
    if not all(controls.values()):
        raise SystemExit(f"a control failed: {controls}")

    # ---- synthetic cases ----
    exported = json.loads((EXPORT / "synthetic.json").read_text())
    synthetic: dict = {}
    pinned_steps_equal = True
    for suite, cases in suites().items():
        suite_out = {"cases": len(cases), "steps": 0, "evaluations": 0, "differences": [], "immutability_violations": 0}
        for name, case in cases.items():
            reference, production = exported[suite][name], json.loads(json.dumps(run_case(case, "production"), default=str))
            suite_out["immutability_violations"] += len(production["immutability_violations"])
            for n, (expected, actual) in enumerate(zip(reference["steps"], production["steps"])):
                suite_out["steps"] += 1
                store_diff = _store_differences(expected["store"], actual["store"])
                if expected["kind"] == "ingest" and expected["pinned"] is not None and store_diff:
                    pinned_steps_equal = False
                fields = []
                if expected["kind"] == "evaluate":
                    suite_out["evaluations"] += 1
                    fields = _row_differences(expected, actual)
                elif expected["kind"] == "operational_read":
                    fields = ["operational_read"] if (expected["DEBT_CURRENT"], expected["NET_DEBT"]) != (
                        actual["DEBT_CURRENT"], actual["NET_DEBT"]) else []
                if store_diff:
                    fields.append("store")
                if fields:
                    suite_out["differences"].append({
                        "case": name, "step": n, "kind": expected["kind"], "fields": fields, "store": store_diff,
                        **({"reference": {k: expected[k] for k in ("status", "net_debt", "selected_value", "notes")},
                            "production": {k: actual[k] for k in ("status", "net_debt", "selected_value", "notes")}}
                           if expected["kind"] == "evaluate" else {})})
            if len(reference["steps"]) != len(production["steps"]):
                suite_out["differences"].append({"case": name, "fields": ["step count"]})
        synthetic[suite] = suite_out
    controls["O3_pinned_legacy_and_revision_1_steps_build_identical_stores"] = pinned_steps_equal

    # ---- real data ----
    responses_by_ticker, accepted = _inputs()
    exports = {layout: json.loads((H.EXPORT_DIR / f"{layout}.json").read_bytes()) for layout in LAYOUTS}
    real: dict = {}
    legacy_stores_identical = True
    for store_type in STORE_TYPES:
        real[store_type] = {}
        for layout in LAYOUTS:
            issuers = json.loads((EXPORT / f"{store_type}-{layout}.json").read_text())
            diffs = Counter()
            before_after = Counter()
            change_kinds, change_issuers = Counter(), Counter()
            examples, before_after_examples, store_diffs = [], [], {}
            production_rows, reference_rows, master_rows = [], [], []
            for ticker, cik in sorted(H.s0b3.SAMPLE.items()):
                store = build_store(store_type, layout, ticker, cik, responses_by_ticker, accepted, exports, "production")
                rows = json.loads(json.dumps(rows_for(store, ticker, f"{store_type}-{layout}-prod", "production"),
                                             default=str))
                store_diff = _store_differences(issuers[ticker]["reference_store"], fingerprint(store))
                if store_diff:
                    store_diffs[ticker] = store_diff
                    if store_type == "legacy_as_is":
                        legacy_stores_identical = False
                for expected, actual, master in zip(issuers[ticker]["reference_rows"], rows, issuers[ticker]["master_rows"]):
                    fields = _row_differences(expected, actual)
                    diffs.update(fields)
                    if fields and len(examples) < 10:
                        examples.append({"ticker": ticker, "as_of": expected["as_of"], "fields": fields,
                                         "reference": {k: expected[k] for k in ("status", "net_debt", "selected_value")},
                                         "production": {k: actual[k] for k in ("status", "net_debt", "selected_value")},
                                         "reference_notes_tail": expected["notes"][-300:],
                                         "production_notes_tail": actual["notes"][-300:]})
                    changed = _row_differences(master, actual)
                    before_after.update(changed)
                    if changed:
                        change_kinds[classify_change(master, actual)] += 1
                        change_issuers[ticker] += 1
                    if changed and len(before_after_examples) < 6:
                        before_after_examples.append({"ticker": ticker, "as_of": master["as_of"], "fields": changed,
                                                      "master": {k: master[k] for k in ("status", "net_debt", "selected_value")},
                                                      "production": {k: actual[k] for k in ("status", "net_debt", "selected_value")},
                                                      "production_notes_tail": actual["notes"][-300:]})
                production_rows += rows
                reference_rows += issuers[ticker]["reference_rows"]
                master_rows += issuers[ticker]["master_rows"]
            real[store_type][layout] = {
                "production_vs_reference": {"rows_differing_by_field": dict(sorted(diffs.items())),
                                            "stores_differing": store_diffs, "examples": examples},
                "summary": {"production": _summary(production_rows), "reference": _summary(reference_rows),
                            "master": _summary(master_rows)},
                "production_vs_master": {"rows_changed_by_field": dict(sorted(before_after.items())),
                                         "changes_by_kind": dict(sorted(change_kinds.items())),
                                         "changed_rows_by_issuer": dict(sorted(change_issuers.items())),
                                         "examples": before_after_examples},
            }
            print(store_type, layout, dict(diffs), "store differences:", len(store_diffs))
    controls["O4_legacy_stores_identical_on_both_sides"] = legacy_stores_identical
    sensitivity = negative_controls(exported)
    controls["O5_the_comparison_detects_every_deliberate_perturbation"] = all(
        v["differing_steps"] > 0 for k, v in sensitivity.items() if k != "unperturbed")
    controls["O5_the_unperturbed_comparison_differs_nowhere"] = sensitivity["unperturbed"]["differing_steps"] == 0
    if not all(controls.values()):
        raise SystemExit(f"a control failed: {controls}")
    out = {
        "label": "S0 data-blocker investigation, part O (APPENDED): the implemented N2 (owner approval 2026-10-13) "
                 "against the approved reference model (part N, N/STRONG) and master's production. Read-only.",
        "script_sha256": _sha256(Path(__file__).read_bytes()),
        "approval_commit": APPROVAL_COMMIT,
        "export_manifest_sha256": _sha256((EXPORT / "manifest.json").read_bytes()),
        "pinned_files_sha256": manifest["pinned_files_sha256"],
        "controls": controls,
        "negative_controls": sensitivity,
        "synthetic_cases": synthetic,
        "real_data": real,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"controls": controls, "synthetic_differences": {s: len(v["differences"]) for s, v in synthetic.items()}},
                     indent=1))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "export-reference":
        export_reference()
    elif command == "compare":
        compare()
    else:
        raise SystemExit("usage: n2_implementation_comparison.py export-reference | compare")
