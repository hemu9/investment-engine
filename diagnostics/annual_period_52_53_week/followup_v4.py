"""Follow-up v4 for the 52/53-week annual-period RFC -- appended evidence. v1, v2 and v3 outputs are
preserved unchanged.

Read-only diagnostic, not production code. Production modules run unmodified on fresh in-memory
repositories; synthetic XBRL-shaped facts except part K2, which reads the #24 DEVELOPMENT raw data after
re-verifying every SHA-256 against the #24 manifest. RESEARCH_AS_OF throughout.

  I. First-fact bias, ENFORCED TODAY: two unit arrays (USD, EUR) for one concept/period/accession, in
     both array orders; equal numbers in different units; a differing variant arriving in a later run.
  J. A 362-elapsed-day TTM built by TODAY's producer (owner-reported case).
  K. Number tokens: K1 shows ordinary json.loads loses lexical distinctions; K2 shows that re-parsing the
     #24 raw responses with token-preserving hooks (parse_float=str, parse_int=str) leaves every
     production observation (id, value, availability) identical, and counts lexical forms present.

Usage: PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/followup_v4.py
"""

from __future__ import annotations

import datetime as dt
import hashlib
import inspect
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evidence as v1  # noqa: E402
import followup_v2 as v2  # noqa: E402

from investment_engine.expectations.reverse_dcf import _resolve_latest_metric_fact  # noqa: E402
from investment_engine.point_in_time import market_data  # noqa: E402
from investment_engine.point_in_time.documents import (  # noqa: E402
    InMemorySourceChunkRepository, InMemorySourceDocumentRepository,
)
from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository  # noqa: E402

OUT = HERE / "followup_v4.json"
EST = dt.timezone(dt.timedelta(hours=-5))
AS_OF = v2.AS_OF
CONCEPT = ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax")


def _repos():
    docs = InMemorySourceDocumentRepository()
    return docs, InMemoryMetricObservationRepository(docs, InMemorySourceChunkRepository(docs))


def _ingest(docs, obs, units: dict, accepted, recorded_at):
    return market_data.metric_observations_from_xbrl_facts(
        company_id="SYNTH", cik=v2.CIK, concept_responses={CONCEPT: {"units": units}}, filing_accepted_at=accepted,
        documents=docs, metric_observations=obs, run_id="FOLLOWUP-V4", methodology_version="methodology_v2.4",
        ingested_at=recorded_at, recorded_at=recorded_at,
    )


def _state(obs, result):
    stored = obs.research_as_of("REVENUE", "SYNTH", AS_OF)
    observation, reason, _, ids = _resolve_latest_metric_fact(obs, "REVENUE", "SYNTH", AS_OF)
    return {"stored": [{"observation_id": o.observation_id, "value": o.reported_value} for o in stored],
            "skips": [s for s in result.skipped if s.startswith("REVENUE:")],
            "reverse_dcf": "RESOLVED" if observation else reason.value,
            "resolved_value": observation.reported_value if observation else None, "candidate_ids": list(ids)}


def part_i() -> dict:
    accn = "0009999999-26-000030"
    accepted = {accn: dt.datetime(2026, 2, 20, 23, 59, 59, tzinfo=EST)}
    usd = [v2._fact("2025-01-01", "2025-12-31", 1_000_000_000, accn)]
    eur_diff = [v2._fact("2025-01-01", "2025-12-31", 900_000_000, accn)]
    eur_same = [v2._fact("2025-01-01", "2025-12-31", 1_000_000_000, accn)]
    out = {}
    for label, units in (("USD_first_differing", {"USD": usd, "EUR": eur_diff}),
                         ("EUR_first_differing", {"EUR": eur_diff, "USD": usd}),
                         ("USD_first_equal_numbers", {"USD": usd, "EUR": eur_same}),
                         ("EUR_first_equal_numbers", {"EUR": eur_same, "USD": usd})):
        docs, obs = _repos()
        out[label] = _state(obs, _ingest(docs, obs, units, accepted, AS_OF))
    # A differing variant arriving in a LATER run, after the first observation already exists.
    docs, obs = _repos()
    first = _ingest(docs, obs, {"USD": usd}, accepted, dt.datetime(2026, 3, 1, tzinfo=dt.timezone.utc))
    out["later_run_first"] = _state(obs, first)
    second = _ingest(docs, obs, {"USD": [v2._fact("2025-01-01", "2025-12-31", 1_050_000_000, accn)]}, accepted,
                     dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc))
    out["later_run_second_differing_same_unit"] = _state(obs, second)
    return out


def part_j() -> dict:
    k24, q25 = "0009999999-25-000040", "0009999999-25-000041"
    accepted = {k24: dt.datetime(2025, 2, 20, 23, 59, 59, tzinfo=EST), q25: dt.datetime(2025, 5, 1, 23, 59, 59, tzinfo=EST)}
    rows = [v2._fact("2024-01-01", "2024-12-31", 400_000_000, k24),
            v2._fact("2024-01-01", "2024-04-02", 100_000_000, q25, form="10-Q"),
            v2._fact("2025-01-01", "2025-03-31", 110_000_000, q25, form="10-Q")]
    docs, obs = _repos()
    result = _ingest(docs, obs, {"USD": rows}, accepted, AS_OF)
    ttm = [o for o in result.observations if o.metric_id == "REVENUE_TTM"]
    start, end = dt.date(2024, 4, 3), dt.date(2025, 3, 31)
    return {
        "inputs": rows,
        "input_kinds_today": [market_data._classify_duration_kind(r["start"], r["end"]) for r in rows],
        "ttm_built_today": [{"observation_id": o.observation_id, "value": o.reported_value} for o in ttm],
        "derived_start": start.isoformat(), "derived_end": end.isoformat(),
        "derived_elapsed_days": (end - start).days, "derived_inclusive_days": (end - start).days + 1,
        "passes_proposed_guard_363_366": (end - start).days in (363, 364, 365, 366),
    }


def part_k() -> dict:
    tokens = ['{"val": 1e3}', '{"val": 1000.0}', '{"val": 1000}', '{"val": 1000.00}']
    k1 = {t: {"json.loads": repr(json.loads(t)["val"]),
              "token_preserving": json.loads(t, parse_float=str, parse_int=str)["val"],
              "float_of_token": float(json.loads(t, parse_float=str, parse_int=str)["val"])} for t in tokens}
    fetch_source = inspect.getsource(market_data.fetch_xbrl_concept)
    # K2: production transform on the #24 raw responses, ordinary vs token-preserving parse.
    manifest, submissions = v1._load_s0b3()
    lexical = Counter()
    mismatches = []
    compared = 0
    for ticker, cik in sorted(v1.s0b3.SAMPLE.items()):
        plain, tok = {}, {}
        for entry in manifest["entries"]:
            if entry["kind"] == "companyconcept" and entry["ticker"] == ticker:
                key = tuple(entry["concept"].split(":"))
                raw = (v1.REPO / entry["local_path"]).read_bytes() if entry["local_path"] else None
                plain[key] = json.loads(raw) if raw else None
                tok[key] = json.loads(raw, parse_float=str, parse_int=str) if raw else None
                for facts in (tok[key] or {}).get("units", {}).values():
                    for f in facts:
                        t = f["val"]
                        lexical["exponent" if re.search(r"[eE]", t) else "decimal_point" if "." in t else "integer"] += 1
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
            docs, obs = _repos()
            r = market_data.metric_observations_from_xbrl_facts(
                company_id=ticker, cik=cik, concept_responses=responses, filing_accepted_at=accepted, documents=docs,
                metric_observations=obs, run_id="FOLLOWUP-V4", methodology_version="methodology_v2.4",
                ingested_at=AS_OF, recorded_at=AS_OF)
            return sorted((o.observation_id, o.reported_value, o.publicly_available_at.isoformat(), o.metric_id)
                          for o in r.observations), sorted(r.skipped)

        a, b = run(plain), run(tok)
        compared += len(a[0])
        if a != b:
            mismatches.append(ticker)
    return {"K1_lexical_examples": k1,
            "fetch_xbrl_concept_uses_plain_json_loads": "json.loads(resp.read().decode(\"utf-8\"))" in fetch_source,
            "K2_observations_compared": compared, "K2_issuers_with_any_difference": mismatches,
            "K2_lexical_forms_in_sample": dict(lexical)}


def main() -> None:
    result = {
        "label": "FOLLOW-UP V4 (appended). v1, v2 and v3 outputs unchanged.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "prior_outputs_sha256": {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest()
                                 for n in ("evidence.json", "followup_v2.json", "followup_v3.json")},
        "I_first_fact_bias_today": part_i(),
        "J_362_day_ttm_today": part_j(),
        "K_number_tokens": part_k(),
    }
    OUT.write_text(json.dumps(result, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: result[k] for k in ("I_first_fact_bias_today", "J_362_day_ttm_today", "K_number_tokens")},
                     indent=1, default=str)[:7000])


if __name__ == "__main__":
    main()
