"""Follow-up v5 for the 52/53-week annual-period RFC -- appended evidence. v1-v4 outputs are preserved
unchanged.

Read-only diagnostic, not production code. Production modules are never modified.

  L. SIMULATION OF THE PROPOSED IDENTITY CHANGE (not behaviour enforced today). A copy of today's
     `metric_observations_from_xbrl_facts` is compiled in memory with exactly one change: the FACT
     observation id also names the fact's unit and value (approximating D2c's variant-distinct ids).
     The TTM logic is today's, unchanged. Cases: both current-value orders (260/270), equal-valued
     variants, equal numbers in different units, and a conflicting variant arriving after an earlier
     TTM was stored. Today's production result for the same inputs is shown alongside.
  M. Number-token origin: plain-string hooks cannot tell a JSON numeric token from a quoted string;
     today's producer accepts quoted numeric strings via float() and raises on non-numeric text; a
     bounded numeric-token wrapper distinguishes origins and leaves every production observation on the
     #24 DEVELOPMENT raw data identical (hashes re-verified against the #24 manifest).

Usage: PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/followup_v5.py
RESEARCH_AS_OF throughout; OPERATIONAL_REPLAY_AS_OF is not used.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import inspect
import json
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evidence as v1  # noqa: E402
import followup_v2 as v2  # noqa: E402

from investment_engine.point_in_time import market_data  # noqa: E402
from investment_engine.point_in_time.documents import (  # noqa: E402
    InMemorySourceChunkRepository, InMemorySourceDocumentRepository,
)
from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository  # noqa: E402

OUT = HERE / "followup_v5.json"
EST = dt.timezone(dt.timedelta(hours=-5))
UTC = dt.timezone.utc
AS_OF = v2.AS_OF
CONCEPT = ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax")

_TODAY_ID = ("return f\"XBRL-{cik}-{metric_id}{concept_segment}-{fact['accn']}-"
             "{fact.get('start') or 'INSTANT'}-{fact['end']}\"")
_VARIANT_ID = ("return f\"XBRL-{cik}-{metric_id}{concept_segment}-{fact['accn']}-"
               "{fact.get('start') or 'INSTANT'}-{fact['end']}-U{fact.get('_unit')}-V{fact['val']}\"")


def _simulated_transform():
    """Today's transform with only the FACT id format changed (diagnostic copy; module untouched)."""
    source = textwrap.dedent(inspect.getsource(market_data.metric_observations_from_xbrl_facts))
    assert source.count(_TODAY_ID) == 1
    namespace = dict(vars(market_data))
    exec(compile(source.replace(_TODAY_ID, _VARIANT_ID), "<simulated-variant-ids>", "exec"), namespace)
    return namespace["metric_observations_from_xbrl_facts"]


SIMULATED = _simulated_transform()


def _run(transform, batches):
    """Each batch = (units dict, accepted map, recorded_at) ingested into one shared store, in order."""
    docs = InMemorySourceDocumentRepository()
    obs = InMemoryMetricObservationRepository(docs, InMemorySourceChunkRepository(docs))
    runs = []
    for units, accepted, recorded_at in batches:
        tagged = {u: [dict(f, _unit=u) for f in rows] for u, rows in units.items()}
        result = transform(
            company_id="SYNTH", cik=v2.CIK, concept_responses={CONCEPT: {"units": tagged}},
            filing_accepted_at=accepted, documents=docs, metric_observations=obs, run_id="FOLLOWUP-V5",
            methodology_version="methodology_v2.4", ingested_at=recorded_at, recorded_at=recorded_at,
        )
        runs.append({
            "ttm_built_this_run": [{"observation_id": o.observation_id, "value": o.reported_value,
                                    "inputs": list(o.derivation.input_observation_ids)}
                                   for o in result.observations if o.metric_id == "REVENUE_TTM"],
            "ttm_and_inconsistency_skips": [s for s in result.skipped if "TTM" in s or "inconsistent" in s],
        })
    stored_q = [{"observation_id": o.observation_id, "value": o.reported_value}
                for o in obs.research_as_of("REVENUE_QUARTERLY", "SYNTH", AS_OF)]
    stored_ttm = [{"observation_id": o.observation_id, "value": o.reported_value}
                  for o in obs.research_as_of("REVENUE_TTM", "SYNTH", AS_OF)]
    return {"runs": runs, "stored_quarterly": stored_q, "stored_ttm": stored_ttm}


def part_l() -> dict:
    k24, q25, q25b = "0009999999-25-000050", "0009999999-25-000051", "0009999999-25-000052"
    acc = {k24: dt.datetime(2025, 2, 20, 23, 59, 59, tzinfo=EST), q25: dt.datetime(2025, 5, 1, 23, 59, 59, tzinfo=EST),
           q25b: dt.datetime(2025, 5, 2, 23, 59, 59, tzinfo=EST)}
    fy = v2._fact("2024-01-01", "2024-12-31", 1000, k24)
    prior = v2._fact("2024-01-01", "2024-03-31", 250, q25, form="10-Q")

    def cur(val, accn=q25):
        return v2._fact("2025-01-01", "2025-03-31", val, accn, form="10-Q")

    r1 = dt.datetime(2026, 3, 1, tzinfo=UTC)
    r2 = dt.datetime(2026, 6, 1, tzinfo=UTC)
    cases = {
        "current_260_first": [({"USD": [fy, prior, cur(260), cur(270)]}, acc, r1)],
        "current_270_first": [({"USD": [fy, prior, cur(270), cur(260)]}, acc, r1)],
        "equal_valued_variants_same_unit_two_filings": [({"USD": [fy, prior, cur(260), cur(260, q25b)]}, acc, r1)],
        "equal_numbers_different_units": [({"USD": [fy, prior, cur(260)], "EUR": [cur(260)]}, acc, r1)],
        "conflicting_variant_after_stored_ttm": [({"USD": [fy, prior, cur(260)]}, acc, r1),
                                                 ({"USD": [cur(270)]}, acc, r2)],
    }
    out = {"label": "SIMULATION of variant-distinct FACT ids (id names unit and value); TTM logic unchanged. "
                    "Not behaviour enforced today.",
           "simulated_id_format": _VARIANT_ID, "today_id_format": _TODAY_ID}
    for name, batches in cases.items():
        out[name] = {"simulated_variant_ids": _run(SIMULATED, batches),
                     "enforced_today": _run(market_data.metric_observations_from_xbrl_facts, batches)}
    return out


class JsonNumberToken(str):
    """Diagnostic stand-in for the proposed numeric-token wrapper: constructed ONLY by json.loads'
    parse_int/parse_float hooks, so it can mark an actual JSON numeric token. Subclassing str keeps the
    exact lexical text; float() works unchanged."""


def _decode_tokens(raw: bytes):
    return json.loads(raw, parse_float=JsonNumberToken, parse_int=JsonNumberToken)


def part_m() -> dict:
    samples = {"numeric_1e3": b'{"val": 1e3}', "quoted_1e3": b'{"val": "1e3"}', "numeric_1000": b'{"val": 1000}',
               "quoted_abc": b'{"val": "abc"}'}
    plain_str_hooks = {k: repr(json.loads(v, parse_float=str, parse_int=str)["val"]) for k, v in samples.items()}
    wrapper = {k: {"type": type(_decode_tokens(v)["val"]).__name__, "text": str(_decode_tokens(v)["val"])}
               for k, v in samples.items()}
    # Today's producer with a quoted numeric string and with non-numeric text.
    accn = "0009999999-26-000060"
    acc = {accn: dt.datetime(2026, 2, 20, 23, 59, 59, tzinfo=EST)}
    today = {}
    for label, val in (("quoted_numeric_string", "1e3"), ("non_numeric_text", "abc"), ("bool_true", True)):
        docs = InMemorySourceDocumentRepository()
        obs = InMemoryMetricObservationRepository(docs, InMemorySourceChunkRepository(docs))
        try:
            result = market_data.metric_observations_from_xbrl_facts(
                company_id="SYNTH", cik=v2.CIK,
                concept_responses={CONCEPT: {"units": {"USD": [v2._fact("2025-01-01", "2025-12-31", val, accn)]}}},
                filing_accepted_at=acc, documents=docs, metric_observations=obs, run_id="FOLLOWUP-V5",
                methodology_version="methodology_v2.4", ingested_at=AS_OF, recorded_at=AS_OF)
            today[label] = {"outcome": "INGESTED", "values": [o.reported_value for o in result.observations]}
        except Exception as exc:  # recorded, never hidden
            today[label] = {"outcome": f"RAISED {type(exc).__name__}"}
    # Wrapper parse on the #24 raw data: production observations must be identical to the plain parse.
    manifest, submissions = v1._load_s0b3()
    compared, differing, raw_tokens, wrapped = 0, [], 0, 0
    for ticker, cik in sorted(v1.s0b3.SAMPLE.items()):
        plain, tok = {}, {}
        for entry in manifest["entries"]:
            if entry["kind"] == "companyconcept" and entry["ticker"] == ticker:
                key = tuple(entry["concept"].split(":"))
                raw = (v1.REPO / entry["local_path"]).read_bytes() if entry["local_path"] else None
                plain[key] = json.loads(raw) if raw else None
                tok[key] = _decode_tokens(raw) if raw else None
                for facts in (tok[key] or {}).get("units", {}).values():
                    for f in facts:
                        raw_tokens += 1
                        wrapped += isinstance(f["val"], JsonNumberToken)
        accepted = {}
        for response in plain.values():
            for facts in (response or {}).get("units", {}).values():
                for f in facts:
                    rec = submissions[ticker].get(f["accn"]) or {}
                    dates = [d for d in (rec.get("filingDate"), f.get("filed")) if d]
                    b = v1.s0b3.availability_bound(max(dates)) if dates else None
                    if b is not None and b <= v1.s0b3.CUTOFF:
                        accepted[f["accn"]] = b

        def run(responses):
            docs = InMemorySourceDocumentRepository()
            obs = InMemoryMetricObservationRepository(docs, InMemorySourceChunkRepository(docs))
            r = market_data.metric_observations_from_xbrl_facts(
                company_id=ticker, cik=cik, concept_responses=responses, filing_accepted_at=accepted, documents=docs,
                metric_observations=obs, run_id="FOLLOWUP-V5", methodology_version="methodology_v2.4",
                ingested_at=AS_OF, recorded_at=AS_OF)
            return sorted((o.observation_id, o.reported_value, o.publicly_available_at.isoformat()) for o in r.observations)

        a, b = run(plain), run(tok)
        compared += len(a)
        if a != b:
            differing.append(ticker)
    return {"plain_string_hooks": plain_str_hooks, "numeric_token_wrapper": wrapper, "producer_today": today,
            "wrapper_on_24_raw_data": {"observations_compared": compared, "issuers_with_any_difference": differing,
                                       "val_entries": raw_tokens, "val_entries_wrapped_as_numeric_tokens": wrapped}}


def main() -> None:
    result = {
        "label": "FOLLOW-UP V5 (appended). v1-v4 outputs unchanged.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "prior_outputs_sha256": {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in
                                 ("evidence.json", "followup_v2.json", "followup_v3.json", "followup_v4.json")},
        "L_ttm_first_fact_under_simulated_variant_ids": part_l(),
        "M_number_token_origin": part_m(),
    }
    OUT.write_text(json.dumps(result, indent=1, sort_keys=True, default=str) + "\n")
    lpart = result["L_ttm_first_fact_under_simulated_variant_ids"]
    summary = {k: {"simulated_ttm": [(t["value"]) for r in v["simulated_variant_ids"]["runs"] for t in r["ttm_built_this_run"]],
                   "simulated_stored_ttm": [t["value"] for t in v["simulated_variant_ids"]["stored_ttm"]],
                   "today_ttm": [(t["value"]) for r in v["enforced_today"]["runs"] for t in r["ttm_built_this_run"]],
                   "today_skips": [s[:150] for r in v["enforced_today"]["runs"] for s in r["ttm_and_inconsistency_skips"]]}
               for k, v in lpart.items() if isinstance(v, dict)}
    print(json.dumps({"L": summary, "M": result["M_number_token_origin"]}, indent=1, default=str))


if __name__ == "__main__":
    main()
