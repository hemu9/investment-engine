"""Follow-up v6 for the 52/53-week annual-period RFC -- appended evidence. v1-v5 outputs are preserved
unchanged.

PROPOSED-CONTRACT COUNTEREXAMPLE, not behaviour implemented today. Production modules run unmodified:
observations are ingested by today's `metric_observations_from_xbrl_facts` into fresh in-memory
repositories, and the candidate scope is read through the shared resolver (`research_as_of`). The
proposed `ReportedPeriodIdentity` records and verified chunks do not exist in production, so their
presence/absence is SIMULATED by plain dictionaries here. Two pure functions model T11 candidate
discovery:
  - `rev5_rule`: Revision 5 as written -- group members are observations WITH verified records;
  - `rev6_rule`: the amendment -- start from every scoped visible governed observation; a member without
    usable identity whose membership cannot be ruled out by validated source information refuses
    construction, naming the affected observation ids.
Today's producer output for the same inputs is shown alongside, labelled as enforced today.

Usage: PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/followup_v6.py
RESEARCH_AS_OF throughout (the construction bound B).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import followup_v2 as v2  # noqa: E402

from investment_engine.point_in_time import market_data  # noqa: E402
from investment_engine.point_in_time.documents import (  # noqa: E402
    InMemorySourceChunkRepository, InMemorySourceDocumentRepository,
)
from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository, MetricValueCategory  # noqa: E402

OUT = HERE / "followup_v6.json"
EST = dt.timezone(dt.timedelta(hours=-5))
CONCEPT = "RevenueFromContractWithCustomerExcludingAssessedTax"
K24, Q25, Q25X, OTHER = "0009999999-25-000070", "0009999999-25-000071", "0009999999-25-000072", "0009999999-25-000073"
BOUND = {K24: dt.datetime(2025, 2, 20, 23, 59, 59, tzinfo=EST), Q25: dt.datetime(2025, 5, 1, 23, 59, 59, tzinfo=EST),
         Q25X: dt.datetime(2025, 4, 30, 23, 59, 59, tzinfo=EST), OTHER: dt.datetime(2025, 4, 30, 23, 59, 59, tzinfo=EST)}
B = BOUND[Q25]   # the TTM's construction bound: the current filing's availability
ROLES = {"fiscal_year": ("REVENUE", "2024-12-31"), "prior": ("REVENUE_QUARTERLY", "2024-03-31"),
         "current": ("REVENUE_QUARTERLY", "2025-03-31")}


def _ingest(company_facts: dict[str, list[dict]]):
    docs = InMemorySourceDocumentRepository()
    obs = InMemoryMetricObservationRepository(docs, InMemorySourceChunkRepository(docs))
    ttm = []
    for company, rows in company_facts.items():
        result = market_data.metric_observations_from_xbrl_facts(
            company_id=company, cik=v2.CIK, concept_responses={("us-gaap", CONCEPT): {"units": {"USD": rows}}},
            filing_accepted_at=BOUND, documents=docs, metric_observations=obs, run_id="FOLLOWUP-V6",
            methodology_version="methodology_v2.4", ingested_at=v2.AS_OF, recorded_at=v2.AS_OF)
        ttm += [{"company": company, "observation_id": o.observation_id, "value": o.reported_value}
                for o in result.observations if o.metric_id == "REVENUE_TTM"]
    return docs, obs, ttm


def _scoped(obs, metric_id: str, end: str, company: str = "SYNTH"):
    """Scope from typed fields only, through the shared resolver: company, role metric, period end
    (effective_at), FACT, visible under RESEARCH_AS_OF at B. (All synthetic sources are XBRL documents, so
    every scoped observation is governed.)"""
    return [o for o in obs.research_as_of(metric_id, company, B)
            if o.category is MetricValueCategory.FACT and o.effective_at.date().isoformat() == end]


def rev5_rule(obs, records: dict, selected: dict) -> dict:
    for role, (metric, end) in ROLES.items():
        members = [o for o in _scoped(obs, metric, end) if o.observation_id in records]
        values = {(o.reported_value, records[o.observation_id]["unit"], records[o.observation_id]["start"]) for o in members}
        if len(values) > 1:
            return {"decision": "REFUSE", "role": role, "reason": "group disagreement"}
    return {"decision": "BUILD", "value": selected["fy"] - selected["prior"] + selected["current"]}


def rev6_rule(obs, records: dict, source_concepts: dict, selected: dict) -> dict:
    for role, (metric, end) in ROLES.items():
        scoped = _scoped(obs, metric, end)
        unresolved = []
        members = []
        for o in scoped:
            if o.observation_id in records:
                if records[o.observation_id]["concept"] == CONCEPT:
                    members.append(o)
                continue
            concept = source_concepts.get(o.observation_id)   # validated source information, if any
            if concept is not None and concept != CONCEPT:
                continue                                       # ruled out: a different concept
            unresolved.append(o.observation_id)                # cannot be ruled out -> refuse
        if unresolved:
            return {"decision": "REFUSE", "role": role, "reason": "member without usable identity",
                    "affected_observation_ids": sorted(unresolved)}
        values = {(o.reported_value, records[o.observation_id]["unit"], records[o.observation_id]["start"]) for o in members}
        if len(values) > 1:
            return {"decision": "REFUSE", "role": role, "reason": "group disagreement on value/unit/identity",
                    "affected_observation_ids": sorted(o.observation_id for o in members)}
    return {"decision": "BUILD", "value": selected["fy"] - selected["prior"] + selected["current"]}


def _rec(start, unit="USD", concept=CONCEPT):
    return {"start": start, "unit": unit, "concept": concept}


def _scenario(name, company_facts, record_ids_by_value, source_concepts=None, extra_records=None):
    docs, obs, today_ttm = _ingest(company_facts)
    starts = {"2024-12-31": "2024-01-01", "2024-03-31": "2024-01-01", "2025-03-31": "2025-01-01",
              "2025-06-30": "2025-01-01"}
    records = {}
    all_obs = [o for m in ("REVENUE", "REVENUE_QUARTERLY", "REVENUE_YTD_HALF") for c in company_facts
               for o in obs.research_as_of(m, c, B)]
    for o in all_obs:
        key = (o.metric_id, o.effective_at.date().isoformat(), o.reported_value, o.company_id,
               o.source_id.removeprefix("SEC-XBRL-FILING-"))  # diagnostic bookkeeping only, never a contract input
        if key in record_ids_by_value:
            records[o.observation_id] = _rec(starts[key[1]])
    for oid, rec in (extra_records or {}).items():
        records[oid] = rec
    concepts = {}
    for o in all_obs:
        key = (o.metric_id, o.effective_at.date().isoformat(), o.reported_value, o.company_id,
               o.source_id.removeprefix("SEC-XBRL-FILING-"))
        if source_concepts and key in source_concepts:
            concepts[o.observation_id] = source_concepts[key]
    selected = {"fy": 1000.0, "prior": 250.0, "current": 260.0}
    return name, {
        "scoped_current_group": [{"observation_id": o.observation_id, "value": o.reported_value,
                                  "has_simulated_record": o.observation_id in records}
                                 for o in _scoped(obs, "REVENUE_QUARTERLY", "2025-03-31")],
        "rev5_rule_as_written": rev5_rule(obs, records, selected),
        "rev6_amended_rule": rev6_rule(obs, records, concepts, selected),
        "enforced_today_ttm": today_ttm,
    }


def main() -> None:
    fy = v2._fact("2024-01-01", "2024-12-31", 1000, K24)
    prior = v2._fact("2024-01-01", "2024-03-31", 250, Q25, form="10-Q")
    cur = v2._fact("2025-01-01", "2025-03-31", 260, Q25, form="10-Q")
    cur270 = v2._fact("2025-01-01", "2025-03-31", 270, Q25X, form="10-Q")
    base_ok = {("REVENUE", "2024-12-31", 1000.0, "SYNTH", K24), ("REVENUE_QUARTERLY", "2024-03-31", 250.0, "SYNTH", Q25),
               ("REVENUE_QUARTERLY", "2025-03-31", 260.0, "SYNTH", Q25)}
    scenarios = dict([
        _scenario("interrupted_current_variant_write", {"SYNTH": [fy, prior, cur, cur270]}, base_ok),
        _scenario("missing_identity_fiscal_year_group",
                  {"SYNTH": [fy, prior, cur, v2._fact("2024-01-01", "2024-12-31", 1000, OTHER)]}, base_ok),
        _scenario("missing_identity_prior_group",
                  {"SYNTH": [fy, prior, cur, v2._fact("2024-01-01", "2024-03-31", 255, OTHER, form="10-Q")]}, base_ok),
        _scenario("missing_identity_current_group_equal_value",
                  {"SYNTH": [fy, prior, cur, v2._fact("2025-01-01", "2025-03-31", 260, Q25X, form="10-Q")]}, base_ok),
        _scenario("verified_repair_then_value_conflict", {"SYNTH": [fy, prior, cur, cur270]},
                  base_ok | {("REVENUE_QUARTERLY", "2025-03-31", 270.0, "SYNTH", Q25X)}),
        _scenario("unrelated_company_metric_and_end_outside_scope",
                  {"SYNTH": [fy, prior, cur,
                             v2._fact("2025-01-01", "2025-06-30", 999, OTHER, form="10-Q"),      # another quarter end
                             v2._fact("2024-07-01", "2025-03-31", 777, OTHER, form="10-Q")],     # another kind (OTHER span, skipped)
                   "OTHERCO": [v2._fact("2025-01-01", "2025-03-31", 270, OTHER, form="10-Q")]},  # another company
                  base_ok),
        _scenario("missing_record_ruled_out_by_validated_source_concept", {"SYNTH": [fy, prior, cur, cur270]}, base_ok,
                  source_concepts={("REVENUE_QUARTERLY", "2025-03-31", 270.0, "SYNTH", Q25X): "Revenues"}),
    ])
    result = {
        "label": "FOLLOW-UP V6 (appended). PROPOSED-CONTRACT COUNTEREXAMPLE with simulated records; "
                 "not behaviour implemented today. v1-v5 outputs unchanged.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "prior_outputs_sha256": {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in
                                 ("evidence.json", "followup_v2.json", "followup_v3.json", "followup_v4.json",
                                  "followup_v5.json")},
        "construction_bound_B": B.isoformat(),
        "scenarios": scenarios,
    }
    OUT.write_text(json.dumps(result, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: {"rev5": v["rev5_rule_as_written"], "rev6": v["rev6_amended_rule"],
                          "today": [t["value"] for t in v["enforced_today_ttm"]]}
                      for k, v in scenarios.items()}, indent=1, default=str))


if __name__ == "__main__":
    main()
