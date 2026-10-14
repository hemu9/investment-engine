"""S0 data-blocker investigation, part P: the repair of N2's exact values and their text at any digit length (owner
review of #35, 2026-10-14). APPENDED: parts A-O and every earlier output are read only and never rewritten.

    # 1. Under the repaired branch: the stores the repaired producer writes for every case
    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/n2_repair_long_exact_amounts.py export-stores
    # 2. Under a clean worktree of the failing head 64095e0: its producer, and its consumer on the repaired stores
    git worktree add <scratch>/failing-64095e0 64095e0
    PYTHONPATH=<scratch>/failing-64095e0/src:. .venv/bin/python \\
        diagnostics/s0_net_debt_blockers/n2_repair_long_exact_amounts.py export-failing
    # 3. Under a clean worktree of the approval commit 51b2481 (src identical to master 0338f5c): master's production,
    #    and the approved reference model (part N, N/STRONG), on the same cases
    PYTHONPATH=<scratch>/ref-51b2481/src:. .venv/bin/python \\
        diagnostics/s0_net_debt_blockers/n2_repair_long_exact_amounts.py export-master
    # 4. Under the repaired branch: verify, and write the JSON
    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/n2_repair_long_exact_amounts.py verify

Steps 1-3 write git-ignored exports under `data/s0_net_debt_blockers/n2_repair_export/`.

**The failures.** The approved value rule accepts tokens such as `1e-5000` (finite after float conversion). At
64095e0:
1. V-N2 built `Fraction(canonical decimal)` from a 5,002-character string, which CPython's 4,300-digit
   integer-string limit refuses.
2. `exact_decimal_text` rendered a 4,401-digit coefficient (1E200 + 1E-4200, from members that each fit) with
   `str(int)`, both in the producer's refusal text and in the consumer's recorded check.

**The approved mathematical contract**, checked here with an oracle independent of the repaired code:
- an exact component value is the rational value of its token;
- an exact net amount is the exact debt sum minus the exact cash;
- the recorded exact decimal is that amount's exact decimal, in the notation Python's `decimal` writes;
- the correctly rounded value is the binary64 nearest the amount (ties to even);
- the check result follows from IEEE equality with the stored float (RFC §3.15);
- valuation arithmetic is float.

The oracle uses libmpdec (`decimal`), which converts between integers and digit strings without CPython's
integer-string limit, inside a thread-local context with Inexact trapped (so every oracle value is exact), and
Python's correctly rounded `float()` parser. Nothing in the oracle or the code under test changes a process-wide
setting; every step records the settings before and after.

**The approved reference model shares the rendering failure** (reported, never modified): part K's producer renders
`str(Fraction)` in its refusal text, part M's fidelity record holds `str(amount)`, and part N's `exact_decimal` uses
`str(int)`. Step 3 records where it stops on each case; the repair is verified against the contract instead.

**Controls** (any failure stops step 4):
- **P1.** The failing head reproduces both failures: case 1 in V-N2's `Fraction`, case 2 in `exact_decimal_text`
  through the producer's refusal text, and in `FidelityCheck.text()` through the consumer.
- **P2.** Master's production completes case 1 with NET_DEBT 0.0.
- **P3.** The repaired production completes every case, and every value, check line and status equals the oracle.
- **P4.** The repaired stores are deterministic (step 1 equals step 4). Every record the failing head wrote before it
  stopped equals the repaired producer's record (the write path is unchanged).
- **P5.** A retry from each crashed partial store of the failing head completes, and every stored record is
  preserved.
- **P6.** No process-wide numeric setting changes in any step.
- **P7.** Parts A-O and their outputs are byte-identical to the failing head's.
"""

from __future__ import annotations

import contextlib
import decimal
import hashlib
import importlib.util
import json
import subprocess
import sys
import traceback
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE / "n2_repair_long_exact_amounts.json"
EXPORT = REPO / "data" / "s0_net_debt_blockers" / "n2_repair_export"
FAILING_HEAD = "64095e0c3c571ab46f256c1f994e2e5fb44c9704"
APPROVAL_COMMIT = "51b24811c31c3e69dd6ca9976ec16864c2739487"
RULE_PREFIX = "valuation fidelity [rule N2_VALUATION_FLOAT_FIDELITY/1; policy N2-ALT-8]: "
ZERO_DISCLOSURE = (" (the nonzero exact amount correctly rounds to zero; information below binary64 precision is "
                   "not kept)")


def _load(name: str, file: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HERE / file)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


N = _load("s0_net_debt_n2_revision5", "n2_revision5.py")  # part N, read only (it loads parts M, L, K, J and H)
M, L, K, J, H = N.M, N.L, N.K, N.J, N.H
T = J.T
R1, R2, AS_OF = T(2026, 9, 1), T(2026, 10, 1), T(2026, 10, 15)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def r2(noncurrent: str, current: str, cash: str) -> dict:
    return {"LongTermDebtNoncurrent": [("USD", noncurrent)], "DebtCurrent": [("USD", current)],
            "CashAndCashEquivalentsAtCarryingValue": [("USD", cash)]}


CASES = {
    "P01_owner_case_1": ("Noncurrent 1e-5000, current 0, cash 0 (the owner's case 1).", r2("1e-5000", "0", "0")),
    "P02_owner_case_2": ("Noncurrent 1e200, current 1e-4200, cash 0 (the owner's case 2): a 4,401-digit exact sum "
                         "from members that each fit.", r2("1e200", "1e-4200", "0")),
    "P03_negative_tiny_amount": ("Cash 1e-5000, no debt: exact net -1E-5000, correctly rounded -0.0.",
                                 r2("0", "0", "1e-5000")),
    "P04_negative_long_amount": ("Noncurrent 1e-4200, cash 1e200: a negative exact net amount with a 4,401-digit "
                                 "coefficient.", r2("1e-4200", "0", "1e200")),
    "P05_faithful_zero_beside_cancellation": ("1e-5000 + 1e30 - 1e30: float arithmetic cancels, and the stored 0.0 is "
                                              "still the correctly rounded value of the exact 1E-5000.",
                                              r2("1e-5000", "1e30", "1e30")),
    "P06_erroneous_cancellation_control": ("1e-300 + 1e30 - 1e30: float arithmetic loses an amount whose correctly "
                                           "rounded value is not zero.", r2("1e-300", "1e30", "1e30")),
    "P07_boundary_4300_fraction_digits": ("Noncurrent 1e-4300 (4,300 fraction digits).", r2("1e-4300", "0", "0")),
    "P08_boundary_4301_fraction_digits": ("Noncurrent 1e-4301 (4,301 fraction digits).", r2("1e-4301", "0", "0")),
    "P09_sum_with_4299_digits": ("1e200 + 1e-4098: a 4,299-digit exact sum.", r2("1e200", "1e-4098", "0")),
    "P10_sum_with_4300_digits": ("1e200 + 1e-4099: a 4,300-digit exact sum.", r2("1e200", "1e-4099", "0")),
    "P11_sum_with_4301_digits": ("1e200 + 1e-4100: a 4,301-digit exact sum.", r2("1e200", "1e-4100", "0")),
    "P12_sum_with_4302_digits": ("1e200 + 1e-4101: a 4,302-digit exact sum.", r2("1e200", "1e-4101", "0")),
    "P13_refusal_text_with_a_long_total": ("Case 2 with a combined total of 1e200 in the same filing: the refusal names "
                                           "the 4,401-digit exact total.",
                                           {**r2("1e200", "1e-4200", "0"),
                                            "DebtLongtermAndShorttermCombinedAmount": [("USD", "1e200")]}),
}


# ---------------------------------------------------------------------------------------------------------------
# Version identity and process-wide settings
# ---------------------------------------------------------------------------------------------------------------

def numeric_settings() -> list:
    context = decimal.getcontext()
    return [sys.get_int_max_str_digits(), context.prec, str(context.rounding), context.Emin, context.Emax,
            context.capitals, context.clamp, sorted(s.__name__ for s, on in context.traps.items() if on)]


def code_identity(expected_head: str | None) -> dict:
    import investment_engine
    root = Path(investment_engine.__file__).resolve().parents[2]
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True, text=True).stdout  # noqa: E731
    identity = {"src": str(root), "head": git("rev-parse", "HEAD").strip(), "src_clean": not git("status", "--porcelain", "--", "src").strip()}
    if expected_head is not None and (identity["head"] != expected_head or git("status", "--porcelain").strip()):
        raise SystemExit(f"the loaded code is not a clean worktree of {expected_head}: {identity}")
    if not identity["src_clean"]:
        raise SystemExit(f"the loaded src has uncommitted changes: {identity}")
    return identity


def _production_has(name: str) -> bool:
    try:
        module = importlib.import_module("investment_engine.point_in_time.net_debt_variants")
    except ImportError:
        return False
    return hasattr(module, name)


# ---------------------------------------------------------------------------------------------------------------
# Stores: build, export, import, fingerprint
# ---------------------------------------------------------------------------------------------------------------

BASE_DOCUMENTS, BASE_OBSERVATIONS = {"MANUAL-SYN"}, {"SYN-REV", "SYN-SHARES"}


def _iso(value):
    return value.isoformat() if value is not None else None


def export_store(store) -> dict:
    """Every record beyond the synthetic base (revenue and shares), in insertion order."""
    docs, chunks, metrics, _identities = store
    return {
        "documents": [{"document_version_id": d.document_version_id, "source_id": d.source_id, "source_type": d.source_type,
                       "document_location": d.document_location, "raw_text": d.raw_content.text,
                       "content_hash": d.content_hash, "publicly_available_at": _iso(d.publicly_available_at),
                       "ingested_at": _iso(d.ingested_at), "recorded_at": _iso(d.recorded_at),
                       "source_published_at": _iso(d.source_published_at), "metadata": dict(d.metadata)}
                      for d in docs._by_version.values() if d.document_version_id not in BASE_DOCUMENTS],
        "chunks": [{"chunk_id": c.chunk_id, "document_version_id": c.document_version_id, "locator": c.locator,
                    "raw_text": c.raw_text.text, "content_hash": c.content_hash,
                    "publicly_available_at": _iso(c.publicly_available_at), "ingested_at": _iso(c.ingested_at),
                    "recorded_at": _iso(c.recorded_at)} for c in chunks._chunks.values()],
        "observations": [H._observation_record(o) for o in metrics._by_id.values() if o.observation_id not in BASE_OBSERVATIONS],
    }


def import_store(records: dict):
    """A fresh synthetic store (part J's base) holding exactly the exported records, added in their original order
    through the repositories' own validation."""
    import datetime as dt
    from investment_engine.point_in_time.documents import RawDocumentContent, SourceChunk, SourceDocument
    from investment_engine.point_in_time.metrics import DerivationInfo, MetricObservation, MetricValueCategory
    store, _engine, gaps = J._syn_store()
    docs, chunks, metrics, _identities = store
    parse = lambda s: dt.datetime.fromisoformat(s) if s else None  # noqa: E731
    for d in records["documents"]:
        raw = RawDocumentContent(d["raw_text"])
        docs.add(SourceDocument(document_version_id=d["document_version_id"], source_id=d["source_id"],
                                source_type=d["source_type"], document_location=d["document_location"], raw_content=raw,
                                content_hash=d["content_hash"], publicly_available_at=parse(d["publicly_available_at"]),
                                ingested_at=parse(d["ingested_at"]), recorded_at=parse(d["recorded_at"]),
                                source_published_at=parse(d["source_published_at"]), metadata=d["metadata"]))
    for c in records["chunks"]:
        raw = RawDocumentContent(c["raw_text"])
        chunks.add(SourceChunk(chunk_id=c["chunk_id"], document_version_id=c["document_version_id"], locator=c["locator"],
                               raw_text=raw, content_hash=c["content_hash"],
                               publicly_available_at=parse(c["publicly_available_at"]), ingested_at=parse(c["ingested_at"]),
                               recorded_at=parse(c["recorded_at"])))
    for r in records["observations"]:
        value = r["value"]
        if isinstance(value, dict):
            value = float(value["non_finite"])
        metrics.add(MetricObservation(
            observation_id=r["observation_id"], metric_id=r["metric_id"], company_id=r["company_id"],
            category=MetricValueCategory(r["category"]), reported_value=value, effective_at=parse(r["effective_at"]),
            publicly_available_at=parse(r["publicly_available_at"]), ingested_at=parse(r["ingested_at"]),
            recorded_at=parse(r["recorded_at"]), claim_id=r["claim_id"], source_id=r["source_id"],
            source_chunk_id=r["source_chunk_id"], source_content_hash=r["source_content_hash"],
            derivation=None if r["derivation"] is None else DerivationInfo(
                input_observation_ids=tuple(r["derivation"]["inputs"]),
                methodology_version=r["derivation"]["methodology_version"], formula=r["derivation"]["formula"])))
    return store, gaps


def record_digests(records: dict) -> dict:
    """Each exported record by id, as a hash of all its fields."""
    digest = lambda r: _sha256(json.dumps(r, sort_keys=True, default=str).encode("utf-8"))  # noqa: E731
    return {"documents": {d["document_version_id"]: digest(d) for d in records["documents"]},
            "chunks": {c["chunk_id"]: digest(c) for c in records["chunks"]},
            "observations": {o["observation_id"]: digest(o) for o in records["observations"]}}


# ---------------------------------------------------------------------------------------------------------------
# Runs under each code version
# ---------------------------------------------------------------------------------------------------------------

def _failure(exc: BaseException) -> dict:
    frames = traceback.extract_tb(exc.__traceback__)
    return {"completed": False, "error": type(exc).__name__, "message": str(exc)[:160],
            "frames": [f"{Path(f.filename).name}:{f.name}" for f in frames[-4:]]}


def produce(store, spec: dict, policy: str, recorded_at=R1) -> dict:
    """policy: 'production' (the code on PYTHONPATH), 'master' (master's producer) or 'reference' (part K's Revision 2
    producer under part L's arithmetic and part M's R4 comparison, as part N ran it)."""
    from investment_engine.point_in_time import market_data as md
    docs, chunks, metrics, identities = store
    responses = K.responses(spec, J.SYN_ACCN)
    try:
        if policy == "production":
            result = md.metric_observations_from_xbrl_facts(
                company_id=J.SYN_COMPANY, cik=J.SYN_CIK, concept_responses=responses, filing_accepted_at=J.SYN_ACCEPTED,
                documents=docs, metric_observations=metrics, chunks=chunks, period_identities=identities,
                run_id=f"P-{recorded_at:%m%d}", methodology_version="methodology_v2.4", ingested_at=recorded_at,
                recorded_at=recorded_at)
            skipped = list(result.skipped)
        else:
            common = dict(company_id=J.SYN_COMPANY, cik=J.SYN_CIK, responses=responses, accepted=J.SYN_ACCEPTED,
                          recorded_at=recorded_at, run_id=f"P-{recorded_at:%m%d}")
            if policy == "master":
                _written, skipped, _classes = K.ingest(store, policy="PRODUCTION", **common)
            else:
                with M.comparison("R4"), L.r3_arithmetic():
                    _written, skipped, _classes = K.ingest(store, policy="N2_R2", **common)
    except Exception as exc:  # noqa: BLE001 -- the failure is the measurement
        return _failure(exc)
    net_debt = [o for o in metrics._by_id.values() if o.metric_id == "NET_DEBT"]
    return {"completed": True, "net_debt": [repr(o.reported_value) for o in net_debt],
            "net_debt_skips": [s for s in skipped if s.startswith("NET_DEBT")]}


def evaluate(store, gaps, policy: str) -> dict:
    """policy: 'production' (with read-only chunks), 'master' or 'reference' (part N's model N/STRONG)."""
    from investment_engine.expectations import ReverseDCFEngine
    from investment_engine.expectations import reverse_dcf as rd
    from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository
    from investment_engine.repricing.prices import InMemoryPriceObservationRepository
    docs, chunks, metrics, identities = store
    extra = {"chunks": chunks} if policy == "production" else {}
    engine = ReverseDCFEngine(metric_observations=metrics, prices=InMemoryPriceObservationRepository(docs, chunks),
                              data_health=InMemoryDataHealthRunRepository(), expectations_gaps=gaps,
                              methodology_version="methodology_v2.4", run_id=f"P-{policy}", documents=docs,
                              period_identities=identities, **extra)
    context = N.model(chunks, "N/STRONG", {}) if policy == "reference" else contextlib.nullcontext()
    try:
        with context:
            gap = engine.evaluate(company_id=J.SYN_COMPANY, security_id="SYN-SEC", as_of=AS_OF, assumptions=H._assumptions())
            resolution = rd._resolve_net_debt(metrics, docs, "NET_DEBT", J.SYN_COMPANY, AS_OF, J.SYN_E, **extra)
    except Exception as exc:  # noqa: BLE001 -- the failure is the measurement
        return _failure(exc)
    stored = gaps.get(gap.expectations_gap_id)  # the persisted evaluation, read back
    notes = stored.uncertainty.notes or ""
    return {"completed": True, "status": stored.gap_status.value,
            "selected_value": H._value(stored.assumptions.get("net_debt")),
            "net_debt_reason": resolution.reason.value if resolution.reason else None,
            "evidence_ids": sorted(stored.evidence), "notes": notes, "notes_sha256": _sha256(notes.encode("utf-8"))}


def _write(name: str, payload: dict) -> None:
    EXPORT.mkdir(parents=True, exist_ok=True)
    (EXPORT / name).write_text(json.dumps(payload, sort_keys=True, default=str) + "\n")


# ---------------------------------------------------------------------------------------------------------------
# Steps 1-3: exports
# ---------------------------------------------------------------------------------------------------------------

def export_stores() -> None:
    identity = code_identity(None)
    if not _production_has("exact_decimal_value"):
        raise SystemExit("export-stores must run under the repaired branch (PYTHONPATH=src)")
    before = numeric_settings()
    out = {}
    for name, (_what, spec) in CASES.items():
        store, _engine, _gaps = J._syn_store()
        outcome = produce(store, spec, "production")
        out[name] = {"producer": outcome, "store": export_store(store)}
    _write("repaired_stores.json", {"code": identity, "cases": out, "settings": [before, numeric_settings()]})
    print("repaired stores exported:", {n: c["producer"]["completed"] for n, c in out.items()})


def export_failing() -> None:
    identity = code_identity(FAILING_HEAD)
    repaired = json.loads((EXPORT / "repaired_stores.json").read_text())
    before = numeric_settings()
    out = {}
    for name, (_what, spec) in CASES.items():
        store, _engine, _gaps = J._syn_store()
        producer = produce(store, spec, "production")
        partial = export_store(store)
        consumer_store, gaps = import_store(repaired["cases"][name]["store"])
        out[name] = {"producer": producer, "partial_store": partial,
                     "consumer_on_repaired_store": evaluate(consumer_store, gaps, "production")}
    _write("failing_head.json", {"code": identity, "cases": out, "settings": [before, numeric_settings()]})
    print("failing head exported:", {n: (c["producer"]["completed"], c["consumer_on_repaired_store"]["completed"])
                                     for n, c in out.items()})


def export_master() -> None:
    identity = code_identity(APPROVAL_COMMIT)
    if _production_has("verify_instant_variant"):
        raise SystemExit("export-master must run under the approval commit's code (master's src)")
    repaired = json.loads((EXPORT / "repaired_stores.json").read_text())
    before = numeric_settings()
    out = {}
    for name, (_what, spec) in CASES.items():
        master_store, _engine, master_gaps = J._syn_store()
        master_producer = produce(master_store, spec, "master")
        reference_store, _engine, _gaps = J._syn_store()
        reference_producer = produce(reference_store, spec, "reference")
        consumer_store, gaps = import_store(repaired["cases"][name]["store"])
        out[name] = {"master": {"producer": master_producer, "evaluation": evaluate(master_store, master_gaps, "master")},
                     "reference_model": {"producer": reference_producer,
                                         "consumer_on_repaired_store": evaluate(consumer_store, gaps, "reference")}}
    _write("master_and_reference.json", {"code": identity, "cases": out, "settings": [before, numeric_settings()]})
    print("master and reference exported:", {n: (c["master"]["producer"]["completed"],
                                                  c["reference_model"]["producer"]["completed"],
                                                  c["reference_model"]["consumer_on_repaired_store"]["completed"])
                                              for n, c in out.items()})


# ---------------------------------------------------------------------------------------------------------------
# Step 4: the oracle and verification
# ---------------------------------------------------------------------------------------------------------------

@contextlib.contextmanager
def _exact_decimal_context():
    """A thread-local context (restored on exit) wide enough for every oracle value, with Inexact trapped."""
    with decimal.localcontext() as context:
        context.prec, context.Emin, context.Emax = 100_000, -999_999, 999_999
        context.traps[decimal.Inexact] = True
        yield


def oracle_amount(spec: dict) -> decimal.Decimal:
    """The exact net amount (debt members minus cash), in libmpdec."""
    with _exact_decimal_context():
        value = lambda concept: decimal.Decimal(spec[concept][0][1])  # noqa: E731
        return value("LongTermDebtNoncurrent") + value("DebtCurrent") - value("CashAndCashEquivalentsAtCarryingValue")


def oracle_text(amount: decimal.Decimal) -> str:
    """The contract's exact decimal: the fewest places that hold the amount (an integer keeps exponent 0), in the
    notation Python's decimal writes."""
    if amount == 0:
        return "0"
    sign, digits, exponent = amount.as_tuple()
    digits = list(digits)
    while exponent < 0 and len(digits) > 1 and digits[-1] == 0:
        digits.pop()
        exponent += 1
    if exponent > 0:  # an integer written with a positive exponent: expand to exponent 0
        digits, exponent = digits + [0] * exponent, 0
    return str(decimal.Decimal((sign, tuple(digits), exponent)))


def oracle_case(spec: dict) -> dict:
    tokens = {concept: facts[0][1] for concept, facts in spec.items()}
    floats = {concept: float(token) for concept, token in tokens.items()}
    stored = sum([floats["LongTermDebtNoncurrent"], floats["DebtCurrent"]]) - floats["CashAndCashEquivalentsAtCarryingValue"]
    amount = oracle_amount(spec)
    text = oracle_text(amount)
    nearest = float(text)  # Python's float parser is correctly rounded (ties to even); -1E-5000 gives -0.0
    if stored == nearest:
        result = "FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO" + ZERO_DISCLOSURE if amount != 0 and nearest == 0 else "FAITHFUL"
    else:
        result = "UNFAITHFUL"
    net_debt_id = f"XBRL-{J.SYN_CIK}-NET_DEBT-{J.SYN_ACCN}-{J.SYN_END}"
    line = f"{RULE_PREFIX}{net_debt_id}: exact {text}, stored {stored!r}, correctly rounded {nearest!r}, {result}"
    components = {concept: Fraction(decimal.Decimal(token)) for concept, token in tokens.items()}  # libmpdec: exact
    return {"stored": stored, "text": text, "nearest": nearest, "result": result.split(" ")[0], "line": line,
            "components": components, "refusal": "DebtLongtermAndShorttermCombinedAmount" in spec}


def _debt_total_text(spec: dict) -> str:
    with _exact_decimal_context():
        total = decimal.Decimal(spec["LongTermDebtNoncurrent"][0][1]) + decimal.Decimal(spec["DebtCurrent"][0][1])
    return oracle_text(total)


def _summarize(outcome: dict) -> dict:
    """An outcome without its long texts: notes and skips are kept by hash and length."""
    out = {k: v for k, v in outcome.items() if k not in ("notes", "net_debt_skips")}
    if "notes" in outcome:
        out["notes_length"] = len(outcome["notes"])
    if "net_debt_skips" in outcome:
        out["net_debt_skips_sha256"] = _sha256(json.dumps(outcome["net_debt_skips"]).encode("utf-8"))
    return out


def verify() -> None:
    identity = code_identity(None)
    if not _production_has("exact_decimal_value"):
        raise SystemExit("verify must run under the repaired branch (PYTHONPATH=src)")
    from investment_engine.point_in_time.net_debt_variants import verify_instant_variant
    repaired = json.loads((EXPORT / "repaired_stores.json").read_text())
    failing = json.loads((EXPORT / "failing_head.json").read_text())
    master = json.loads((EXPORT / "master_and_reference.json").read_text())
    before = numeric_settings()
    controls = {
        "P1_failing_head_reproduces_case_1_in_V-N2s_Fraction":
            not failing["cases"]["P01_owner_case_1"]["producer"]["completed"]
            and "verify_instant_variant_chunk" in " ".join(failing["cases"]["P01_owner_case_1"]["producer"]["frames"])
            and "integer string conversion" in failing["cases"]["P01_owner_case_1"]["producer"]["message"],
        "P1_failing_head_reproduces_case_2_in_the_producers_rendering":
            not failing["cases"]["P02_owner_case_2"]["producer"]["completed"]
            and "net_debt_variants.py:exact_decimal_text" in failing["cases"]["P02_owner_case_2"]["producer"]["frames"]
            and "market_data.py:_quantity_text" in failing["cases"]["P02_owner_case_2"]["producer"]["frames"],
        "P1_failing_head_reproduces_case_2_in_the_consumers_recorded_check":
            not failing["cases"]["P02_owner_case_2"]["consumer_on_repaired_store"]["completed"]
            and "net_debt_variants.py:text" in failing["cases"]["P02_owner_case_2"]["consumer_on_repaired_store"]["frames"],
        "P2_master_completes_case_1_with_net_debt_0.0":
            master["cases"]["P01_owner_case_1"]["master"]["producer"]["completed"]
            and master["cases"]["P01_owner_case_1"]["master"]["producer"]["net_debt"] == ["0.0"],
    }
    cases_out = {}
    oracle_ok = deterministic = unchanged_writes = retries_ok = True
    for name, (what, spec) in CASES.items():
        oracle = oracle_case(spec)
        store, _engine, gaps = J._syn_store()
        producer = produce(store, spec, "production")
        exported = export_store(store)
        if record_digests(exported) != record_digests(repaired["cases"][name]["store"]):
            deterministic = False
        # Exact component values against the oracle.
        components_ok = True
        concept_metrics = {"LongTermDebtNoncurrent": "LONG_TERM_DEBT_NONCURRENT", "DebtCurrent": "DEBT_CURRENT",
                           "CashAndCashEquivalentsAtCarryingValue": "CASH_AND_EQUIVALENTS",
                           "DebtLongtermAndShorttermCombinedAmount": "DEBT_TOTAL_LONGTERM_AND_SHORTTERM"}
        for concept, value in oracle["components"].items():
            (observation,) = [o for o in store[2]._by_id.values() if o.metric_id == concept_metrics[concept]]
            if verify_instant_variant(observation, store[1]).exact != value:
                components_ok = False
        consumer = evaluate(store, gaps, "production")
        if oracle["refusal"]:
            total = _debt_total_text(spec)
            matches = (producer["completed"] and producer["net_debt"] == []
                       and any(f"'R2_NONCURRENT_PLUS_DEBT_CURRENT': '{total}'" in s for s in producer["net_debt_skips"])
                       and consumer["completed"] and consumer["status"] == "INSUFFICIENT_EVIDENCE")
        else:
            expected_status_ok = (consumer["status"] == "INSUFFICIENT_EVIDENCE") if oracle["result"] == "UNFAITHFUL" \
                else consumer["status"] not in ("INSUFFICIENT_EVIDENCE", "CONFLICTING_EVIDENCE")
            matches = (producer["completed"] and producer["net_debt"] == [repr(oracle["stored"])]
                       and consumer["completed"] and oracle["line"] in consumer["notes"]
                       and consumer["notes"].count(RULE_PREFIX) == 1 and expected_status_ok)
        if not (matches and components_ok):
            oracle_ok = False
        # The failing head's partial store: every record it wrote equals the repaired producer's, and a retry completes.
        partial = failing["cases"][name]["partial_store"]
        partial_digests, repaired_digests = record_digests(partial), record_digests(exported)
        same_writes = all(repaired_digests[part].get(k) == v for part in partial_digests for k, v in partial_digests[part].items())
        unchanged_writes = unchanged_writes and same_writes
        retry_store, retry_gaps = import_store(partial)
        imported = record_digests(export_store(retry_store))
        retry = produce(retry_store, spec, "production", recorded_at=R2)
        after = record_digests(export_store(retry_store))
        preserved = imported == partial_digests and all(after[part].get(k) == v for part in imported
                                                        for k, v in imported[part].items())
        retry_evaluation = evaluate(retry_store, retry_gaps, "production")
        retry_ok = (preserved and retry["completed"] and retry_evaluation["completed"]
                    and (oracle["refusal"] or retry["net_debt"] == [repr(oracle["stored"])]))
        retries_ok = retries_ok and retry_ok
        cases_out[name] = {
            "what": what,
            "tokens": {concept: facts[0][1] for concept, facts in spec.items()},
            "oracle": {"exact_net_amount": oracle["text"] if len(oracle["text"]) <= 300 else
                       {"length": len(oracle["text"]), "sha256": _sha256(oracle["text"].encode("utf-8")),
                        "head": oracle["text"][:60], "tail": oracle["text"][-60:]},
                       "stored_net_debt": repr(oracle["stored"]), "correctly_rounded": repr(oracle["nearest"]),
                       "result": None if oracle["refusal"] else oracle["result"],
                       "check_line_sha256": None if oracle["refusal"] else _sha256(oracle["line"].encode("utf-8"))},
            "failing_head_64095e0": {"producer": _summarize(failing["cases"][name]["producer"]),
                                     "consumer_on_repaired_store": _summarize(failing["cases"][name]["consumer_on_repaired_store"]),
                                     "records_written_before_stopping": {p: len(v) for p, v in partial.items()}},
            "master_0338f5c": {k: _summarize(v) for k, v in master["cases"][name]["master"].items()},
            "reference_model": {k: _summarize(v) for k, v in master["cases"][name]["reference_model"].items()},
            "repaired": {"producer": _summarize(producer), "consumer": _summarize(consumer),
                         "exact_components_equal_the_oracle": components_ok, "matches_the_contract": matches},
            "retry_after_partial_ingestion": {"records_preserved": preserved, "producer": _summarize(retry),
                                              "evaluation": _summarize(retry_evaluation), "ok": retry_ok},
        }
    after_settings = numeric_settings()
    settings = {"export_stores": repaired["settings"], "failing_head": failing["settings"],
                "master_and_reference": master["settings"], "verify": [before, after_settings]}
    controls.update({
        "P3_repaired_production_matches_the_contract_on_every_case": oracle_ok,
        "P4_repaired_stores_are_deterministic": deterministic,
        "P4_records_written_before_the_failing_head_stopped_equal_the_repaired_records": unchanged_writes,
        "P5_retry_after_partial_ingestion_completes_and_preserves_every_record": retries_ok,
        "P6_no_process_wide_numeric_setting_changes": all(pair[0] == pair[1] for pair in settings.values())
        and len({json.dumps(pair[0]) for pair in settings.values()}) == 1,
        "P7_parts_A_to_O_unchanged_since_the_failing_head": all(
            _sha256(subprocess.run(["git", "show", f"{FAILING_HEAD}:diagnostics/s0_net_debt_blockers/{p.name}"], cwd=REPO,
                                   check=True, capture_output=True).stdout) == _sha256(p.read_bytes())
            for p in sorted(HERE.glob("*.py")) + sorted(HERE.glob("*.json")) if p.stem != Path(__file__).stem),
    })
    if not all(controls.values()):
        raise SystemExit(f"a control failed: {json.dumps(controls, indent=1)}")
    shared = {name: {"producer": c["reference_model"]["producer"].get("frames", "completed"),
                     "consumer_on_repaired_store": c["reference_model"]["consumer_on_repaired_store"].get("frames", "completed")}
              for name, c in cases_out.items()}
    out = {
        "label": "S0 data-blocker investigation, part P (APPENDED): N2's exact values and their text at any digit length. "
                 "Failing head 64095e0 against the repair, master's production and the approved reference model; the "
                 "repair is verified against the approved mathematical contract with an independent oracle. Read-only.",
        "script_sha256": _sha256(Path(__file__).read_bytes()),
        "code": {"repaired": identity, "failing_head": failing["code"], "master_and_reference": master["code"],
                 "export_stores": repaired["code"]},
        "export_sha256": {p.name: _sha256(p.read_bytes()) for p in sorted(EXPORT.glob("*.json"))},
        "process_wide_numeric_settings": settings,
        "controls": controls,
        "reference_model_stops": shared,
        "cases": cases_out,
    }
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"controls": controls}, indent=1))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    {"export-stores": export_stores, "export-failing": export_failing, "export-master": export_master,
     "verify": verify}.get(command, lambda: sys.exit("usage: export-stores | export-failing | export-master | verify"))()
