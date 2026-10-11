"""Follow-up v3 for the 52/53-week annual-period RFC -- appended evidence of CURRENT behaviour.
v1 (`evidence.json`) and v2 (`followup_v2.json`) are preserved unchanged.

Read-only diagnostic, not production code. Production modules run unmodified; where the candidate rule
is needed it replaces `market_data._classify_duration_kind` in-process only. All inputs are synthetic
XBRL-shaped facts in fresh in-memory repositories. RESEARCH_AS_OF throughout.

Parts (each a reproduction of behaviour enforced today, or of today's consumers under the candidate rule):
  E. What today's XBRL source binding stores (placeholder document, no chunk, no start/concept/unit).
  F. Unit flattening: two unit arrays for one concept and period become one metric group.
  G. TTM provenance today: DerivationInfo carries input ids only (no roles); a 363-day derived span
     classifies as ANNUAL under the candidate rule.
  H. Revenue/shares period mismatch (363-day revenue, 364-day shares, same end) under the candidate rule:
     today's reverse-DCF resolution accepts both at one anchor.

Usage: PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/followup_v3.py
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evidence as v1  # noqa: E402
import followup_v2 as v2  # noqa: E402

from investment_engine.expectations.reverse_dcf import _latest_effective_at, _resolve_latest_metric_fact  # noqa: E402
from investment_engine.point_in_time import market_data  # noqa: E402
from investment_engine.point_in_time.metrics import DerivationInfo, MetricObservation  # noqa: E402

OUT = HERE / "followup_v3.json"
EST = dt.timezone(dt.timedelta(hours=-5))
AS_OF = v2.AS_OF


def _bundle(responses, accepted, rule):
    from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository
    from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
    docs = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(docs)
    obs = InMemoryMetricObservationRepository(docs, chunks)
    with v1.classification_rule(rule):
        result = market_data.metric_observations_from_xbrl_facts(
            company_id="SYNTH", cik=v2.CIK, concept_responses=responses, filing_accepted_at=accepted, documents=docs,
            metric_observations=obs, run_id="FOLLOWUP-V3", methodology_version="methodology_v2.4",
            ingested_at=AS_OF, recorded_at=AS_OF,
        )
    return docs, chunks, obs, result


def part_e() -> dict:
    accn = "0009999999-26-000001"
    responses = {("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): {"units": {"USD": [
        v2._fact("2025-01-01", "2025-12-31", 1_000_000_000, accn)]}}}
    docs, _, obs, _ = _bundle(responses, {accn: dt.datetime(2026, 2, 20, 23, 59, 59, tzinfo=EST)}, "R0_CURRENT_364_366")
    o = obs.research_as_of("REVENUE", "SYNTH", AS_OF)[0]
    d = docs.get_version(o.source_id)
    return {
        "observation_fields": {f.name: (str(getattr(o, f.name)) if getattr(o, f.name) is not None else None)
                               for f in dataclasses.fields(MetricObservation)},
        "source_document": {"document_version_id": d.document_version_id, "source_type": d.source_type,
                            "raw_content": d.raw_content.text if hasattr(d.raw_content, "text") else str(d.raw_content),
                            "content_hash": d.content_hash},
        "stores_period_start": False, "stores_concept": False, "stores_unit": False,
        "source_chunk_id": o.source_chunk_id, "source_content_hash": o.source_content_hash,
    }


def part_f() -> dict:
    accn = "0009999999-26-000002"
    out = {}
    for label, eur in (("different_values", 900_000_000), ("equal_numbers", 1_000_000_000)):
        responses = {("us-gaap", "Revenues"): {"units": {
            "USD": [v2._fact("2025-01-01", "2025-12-31", 1_000_000_000, accn)],
            "EUR": [v2._fact("2025-01-01", "2025-12-31", eur, accn)]}}}
        _, _, obs, result = _bundle(responses, {accn: dt.datetime(2026, 2, 20, 23, 59, 59, tzinfo=EST)},
                                    "R0_CURRENT_364_366")
        stored = obs.research_as_of("REVENUE", "SYNTH", AS_OF)
        observation, reason, _, ids = _resolve_latest_metric_fact(obs, "REVENUE", "SYNTH", AS_OF)
        out[label] = {"stored": [{"observation_id": s.observation_id, "value": s.reported_value} for s in stored],
                      "skips": [s for s in result.skipped if s.startswith("REVENUE:")],
                      "reverse_dcf_resolution": "RESOLVED" if observation else reason.value, "candidate_ids": list(ids)}
    return out


def part_g() -> dict:
    k25, q126 = "0009999999-25-000010", "0009999999-26-000010"
    accepted = {k25: dt.datetime(2025, 11, 1, 23, 59, 59, tzinfo=EST), q126: dt.datetime(2026, 2, 1, 23, 59, 59, tzinfo=EST)}
    rows = [
        v2._fact("2024-09-29", "2025-09-27", 520_000_000, k25),                    # FY, 363 elapsed
        v2._fact("2024-09-29", "2024-12-28", 150_000_000, q126, form="10-Q"),      # prior Q1 (comparative), 90
        v2._fact("2025-09-28", "2025-12-27", 160_000_000, q126, form="10-Q"),      # current Q1, 90
        v2._fact("2023-10-01", "2024-09-28", 500_000_000, k25),                    # earlier FY (chain), 363
    ]
    responses = {("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): {"units": {"USD": rows}}}
    _, _, obs, result = _bundle(responses, accepted, "R1_PROPOSED_ADD_363_AND_370")
    ttm = [o for o in result.observations if o.metric_id == "REVENUE_TTM"]
    derived_start, derived_end = dt.date(2024, 12, 29), dt.date(2025, 12, 27)
    return {
        "ttm_observations": [{"observation_id": o.observation_id, "value": o.reported_value,
                              "derivation_fields": [f.name for f in dataclasses.fields(DerivationInfo)],
                              "input_observation_ids": list(o.derivation.input_observation_ids)} for o in ttm],
        "derivation_has_typed_roles": False,
        "derived_period": [derived_start.isoformat(), derived_end.isoformat()],
        "derived_elapsed_days": (derived_end - derived_start).days,
        "candidate_classifier_on_derived_span": v1._kind(derived_start.isoformat(), derived_end.isoformat(),
                                                         v1.RULES["R1_PROPOSED_ADD_363_AND_370"]),
    }


def part_h() -> dict:
    k = "0009999999-26-000020"
    accepted = {k: dt.datetime(2026, 2, 20, 23, 59, 59, tzinfo=EST)}
    responses = {
        ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): {"units": {"USD": [
            v2._fact("2025-01-02", "2025-12-31", 520_000_000, k)]}},                 # 363 elapsed
        ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): {"units": {"shares": [
            v2._fact("2025-01-01", "2025-12-31", 100_000_000, k)]}},                 # 364 elapsed
    }
    out = {}
    for rule in ("R0_CURRENT_364_366", "R1_PROPOSED_ADD_363_AND_370"):
        _, _, obs, _ = _bundle(responses, accepted, rule)
        rev_latest = _latest_effective_at(obs, "REVENUE", "SYNTH", AS_OF)
        sh_latest = _latest_effective_at(obs, "DILUTED_SHARES_OUTSTANDING", "SYNTH", AS_OF)
        rev = _resolve_latest_metric_fact(obs, "REVENUE", "SYNTH", AS_OF)
        sh = _resolve_latest_metric_fact(obs, "DILUTED_SHARES_OUTSTANDING", "SYNTH", AS_OF, require_positive=True)
        out[rule] = {
            "revenue_latest": rev_latest.date().isoformat() if rev_latest else None,
            "shares_latest": sh_latest.date().isoformat() if sh_latest else None,
            "same_anchor_period_end": rev_latest is not None and rev_latest == sh_latest,
            "revenue_resolution": "RESOLVED" if rev[0] else rev[1].value,
            "shares_resolution": "RESOLVED" if sh[0] else sh[1].value,
            "revenue_candidate_ids": list(rev[3]), "shares_candidate_ids": list(sh[3]),
            "period_starts_compared_by_engine": False,
        }
    return out


def main() -> None:
    result = {
        "label": "FOLLOW-UP V3 (appended). Current-behaviour reproductions; v1 and v2 outputs unchanged.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "v1_evidence_sha256": hashlib.sha256((HERE / "evidence.json").read_bytes()).hexdigest(),
        "v2_followup_sha256": hashlib.sha256((HERE / "followup_v2.json").read_bytes()).hexdigest(),
        "E_xbrl_source_binding_today": part_e(),
        "F_unit_flattening_today": part_f(),
        "G_ttm_provenance_today": part_g(),
        "H_revenue_shares_period_mismatch": part_h(),
    }
    OUT.write_text(json.dumps(result, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: result[k] for k in ("E_xbrl_source_binding_today", "F_unit_flattening_today",
                                             "G_ttm_provenance_today", "H_revenue_shares_period_mismatch")},
                     indent=1, default=str)[:6000])


if __name__ == "__main__":
    main()
