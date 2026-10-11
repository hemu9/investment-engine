"""Follow-up v2 for the 52/53-week annual-period RFC -- appended evidence; `evidence.json` (v1) is
preserved unchanged.

NEW FOLLOW-UP ANALYSIS, read-only. Not production code: nothing under src/ imports it. Production
modules run unmodified; where a candidate classification rule is needed it replaces
`market_data._classify_duration_kind` inside this process only (as in v1). Repositories are fresh and
in memory. No VALIDATION or reserve evidence is used; part D reads the #24 DEVELOPMENT raw data after
re-verifying every SHA-256 against the #24 manifest.

Parts:
  A. Change Discovery reproduction through the real ChangeDiscoveryEngine (synthetic XBRL-shaped facts).
  B. Period-identity variants (SMG shape) through the real reverse-DCF resolution and Change Discovery.
  C. Weighted-average share example (synthetic arithmetic).
  D. Exact derived TTM dates under the candidate rule (real DEVELOPMENT data).

Usage: PYTHONPATH=src .venv/bin/python diagnostics/annual_period_52_53_week/followup_v2.py
Point-in-time semantics: RESEARCH_AS_OF throughout; OPERATIONAL_REPLAY_AS_OF is not used.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evidence as v1  # noqa: E402  (v1 helpers; v1 outputs are not rewritten)

from investment_engine.change_discovery import (  # noqa: E402
    ChangeDiscoveryEngine, ChangeFamily, InMemoryChangeCandidateRepository, InMemoryRejectionMemoryRepository,
    ObservationComparisonSemantics, definition_governed_only,
)
from investment_engine.expectations.reverse_dcf import _resolve_latest_metric_fact  # noqa: E402
from investment_engine.point_in_time import market_data  # noqa: E402
from investment_engine.point_in_time.data_health import InMemoryDataHealthRunRepository  # noqa: E402
from investment_engine.point_in_time.documents import (  # noqa: E402
    InMemorySourceChunkRepository, InMemorySourceDocumentRepository,
)
from investment_engine.point_in_time.metrics import (  # noqa: E402
    InMemoryMetricDefinitionRepository, InMemoryMetricObservationRepository, MetricDefinition,
)
from investment_engine.research.document_derived_facts import (  # noqa: E402
    InMemoryDocumentDerivedMetricFactRepository, comparison_semantics_lookup,
)

OUT = HERE / "followup_v2.json"
UTC = dt.timezone.utc
T0 = dt.datetime(2020, 1, 1, tzinfo=UTC)
AS_OF = dt.datetime(2026, 10, 1, tzinfo=UTC)
CIK = 9999999


def _bundle(facts: dict[str, list[dict]], accepted: dict[str, dt.datetime], rule: str):
    docs = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(docs)
    observations = InMemoryMetricObservationRepository(docs, chunks)
    responses = {("us-gaap", concept): {"units": {unit_key(concept): rows}} for concept, rows in facts.items()}
    with v1.classification_rule(rule):
        result = market_data.metric_observations_from_xbrl_facts(
            company_id="SYNTH", cik=CIK, concept_responses=responses, filing_accepted_at=accepted, documents=docs,
            metric_observations=observations, run_id="FOLLOWUP-V2", methodology_version="methodology_v2.4",
            ingested_at=AS_OF, recorded_at=AS_OF,
        )
    return docs, chunks, observations, result


def unit_key(concept: str) -> str:
    return "shares" if "Shares" in concept else "USD"


def _definitions(metric_id: str) -> InMemoryMetricDefinitionRepository:
    definitions = InMemoryMetricDefinitionRepository()
    definitions.add(MetricDefinition(
        metric_id=metric_id, name="Annual revenue", unit="USD",
        description="Revenue for the filer's reported fiscal year (XBRL, annual duration).",
        publicly_available_at=T0, ingested_at=T0, recorded_at=T0,
    ))
    return definitions


def _change_discovery(docs, observations, definitions, lookup, metric_id="REVENUE"):
    engine = ChangeDiscoveryEngine(
        observations=observations, definitions=definitions, documents=docs,
        data_health=InMemoryDataHealthRunRepository(), candidates=InMemoryChangeCandidateRepository(),
        rejections=InMemoryRejectionMemoryRepository(), methodology_version="methodology_v2.4",
        run_id="FOLLOWUP-V2", comparison_semantics=lookup,
    )
    c = engine.evaluate(company_id="SYNTH", security_id="SYNTH-SEC", metric_id=metric_id,
                        change_family=ChangeFamily.DEMAND, as_of=AS_OF)
    return {
        "comparability_status": c.comparability_status.value,
        "magnitude_percent": None if c.magnitude is None else round(c.magnitude, 4),
        "current": None if c.current_state is None else
        {"observation_id": c.current_state.observation_id, "effective_at": c.current_state.effective_at.isoformat(),
         "value": c.current_state.reported_value},
        "prior": None if c.prior_state is None else
        {"observation_id": c.prior_state.observation_id, "effective_at": c.prior_state.effective_at.isoformat(),
         "value": c.prior_state.reported_value},
        "excluded_prior_periods": [{"effective_at": e.effective_at.isoformat(), "reason": e.reason}
                                   for e in c.excluded_prior_periods],
        "change_summary": c.change_summary,
    }


def _fact(start, end, val, accn, form="10-K", filed=None):
    return {"start": start, "end": end, "val": val, "accn": accn, "form": form, "filed": filed or end, "fy": None,
            "fp": "FY"}


def part_a() -> dict:
    """53-week revenue 530 followed by 52-week revenue 520 (10 per week throughout)."""
    k24, k25 = "0009999999-25-000001", "0009999999-26-000001"
    accepted = {k24: dt.datetime(2025, 3, 21, 23, 59, 59, tzinfo=dt.timezone(dt.timedelta(hours=-5))),
                k25: dt.datetime(2026, 3, 20, 23, 59, 59, tzinfo=dt.timezone(dt.timedelta(hours=-5)))}
    facts = {"RevenueFromContractWithCustomerExcludingAssessedTax": [
        _fact("2024-01-29", "2025-02-02", 530_000_000, k24),   # 370 elapsed: 53 weeks
        _fact("2025-02-03", "2026-02-01", 520_000_000, k25),   # 363 elapsed: 52 weeks
    ]}
    out = {"facts": facts["RevenueFromContractWithCustomerExcludingAssessedTax"],
           "revenue_per_week": [530_000_000 / 53, 520_000_000 / 52]}
    # A1: production rule as enforced today -- both annual spans are OTHER, nothing is compared.
    docs, _, obs, result = _bundle(facts, accepted, "R0_CURRENT_364_366")
    out["A1_enforced_today_R0"] = {
        "revenue_observations": [o.observation_id for o in obs.research_as_of("REVENUE", "SYNTH", AS_OF)],
        "skips": [s for s in result.skipped if s.startswith("REVENUE:")],
        "change_discovery": _change_discovery(docs, obs, _definitions("REVENUE"), definition_governed_only),
    }
    # A2: candidate rule, production consumers unchanged -- the reported defect.
    docs, _, obs, _ = _bundle(facts, accepted, "R1_PROPOSED_ADD_363_AND_370")
    stored = obs.research_as_of("REVENUE", "SYNTH", AS_OF)
    out["A2_candidate_rule_existing_consumers"] = {
        "stored_observation_fields": sorted({f for o in stored for f in vars(o)}),
        "stored": [{"observation_id": o.observation_id, "effective_at": o.effective_at.isoformat(),
                    "value": o.reported_value} for o in stored],
        "change_discovery_definition_governed_only": _change_discovery(
            docs, obs, _definitions("REVENUE"), definition_governed_only),
        "change_discovery_production_lookup": _change_discovery(
            docs, obs, _definitions("REVENUE"),
            comparison_semantics_lookup(InMemoryDocumentDerivedMetricFactRepository())),
    }
    # A3: SIMULATION of the proposed enforcement path through the EXISTING typed mechanism. The period
    # length basis is carried in comparison_basis here ONLY to exercise the existing MISMATCH branch; the
    # proposal uses a dedicated field and a persisted record, never this string and never id parsing.
    basis = {o.observation_id: ("ANNUAL_WEEKS_53" if "2024-01-29" in o.observation_id else "ANNUAL_WEEKS_52")
             for o in stored}

    def simulated(observation):
        return ObservationComparisonSemantics(unit="USD", comparison_basis=basis[observation.observation_id])

    out["A3_simulated_typed_period_semantics"] = _change_discovery(docs, obs, _definitions("REVENUE"), simulated)
    legacy_id = next(i for i in basis if "2024-01-29" in i)

    def mixed(observation):
        return None if observation.observation_id == legacy_id else simulated(observation)

    out["A4_simulated_legacy_prior_without_period_record"] = _change_discovery(
        docs, obs, _definitions("REVENUE"), mixed)
    # A5: the hidden-gap hazard if 53-week years stayed OTHER (recognize 363 only).
    k23 = "0009999999-24-000001"
    accepted3 = dict(accepted, **{k23: dt.datetime(2024, 3, 13, 23, 59, 59, tzinfo=dt.timezone(dt.timedelta(hours=-5)))})
    facts3 = {"RevenueFromContractWithCustomerExcludingAssessedTax": [
        _fact("2023-01-30", "2024-01-28", 500_000_000, k23), *facts["RevenueFromContractWithCustomerExcludingAssessedTax"]]}
    docs, _, obs, _ = _bundle(facts3, accepted3, "R1A_ADD_363_ONLY")
    out["A5_363_only_two_year_gap"] = _change_discovery(docs, obs, _definitions("REVENUE"), definition_governed_only)
    # A6: control -- two calendar years, enforced today.
    c24, c25 = "0009999999-25-000101", "0009999999-26-000101"
    acc_c = {c24: dt.datetime(2025, 2, 20, 23, 59, 59, tzinfo=dt.timezone(dt.timedelta(hours=-5))),
             c25: dt.datetime(2026, 2, 20, 23, 59, 59, tzinfo=dt.timezone(dt.timedelta(hours=-5)))}
    facts_c = {"RevenueFromContractWithCustomerExcludingAssessedTax": [
        _fact("2024-01-01", "2024-12-31", 530_000_000, c24), _fact("2025-01-01", "2025-12-31", 520_000_000, c25)]}
    docs, _, obs, _ = _bundle(facts_c, acc_c, "R0_CURRENT_364_366")
    out["A6_control_calendar_years_today"] = _change_discovery(docs, obs, _definitions("REVENUE"), definition_governed_only)
    return out


def part_b() -> dict:
    """SMG shape: one fiscal year reported with starts one day apart, same end, equal values."""
    k11, k13 = "0009999999-11-000001", "0009999999-13-000001"
    est = dt.timezone(dt.timedelta(hours=-5))
    accepted = {k11: dt.datetime(2011, 11, 23, 23, 59, 59, tzinfo=est), k13: dt.datetime(2013, 11, 20, 23, 59, 59, tzinfo=est)}
    facts = {"WeightedAverageNumberOfDilutedSharesOutstanding": [
        _fact("2010-10-01", "2011-09-30", 66_200_000, k11), _fact("2010-10-02", "2011-09-30", 66_200_000, k13)]}
    out = {}
    for rule in ("R0_CURRENT_364_366", "R1_PROPOSED_ADD_363_AND_370"):
        docs, _, obs, _ = _bundle(facts, accepted, rule)
        observation, reason, note, ids = _resolve_latest_metric_fact(
            obs, "DILUTED_SHARES_OUTSTANDING", "SYNTH", AS_OF, require_positive=True)
        out[rule] = {
            "stored": [{"observation_id": o.observation_id, "effective_at": o.effective_at.isoformat(),
                        "value": o.reported_value, "source_id": o.source_id}
                       for o in obs.research_as_of("DILUTED_SHARES_OUTSTANDING", "SYNTH", AS_OF)],
            "reverse_dcf_resolution": "RESOLVED" if observation is not None else reason.value,
            "reverse_dcf_candidate_ids": list(ids),
            "period_identity_visible_in_stored_fields": False,
        }
    return out


def part_c() -> dict:
    """A weighted average depends on its averaging window when the outstanding count changes."""
    # 100 shares outstanding for weeks 1-52; a buyback leaves 80 outstanding during week 53.
    weeks_52 = [100.0] * 52
    weeks_53 = weeks_52 + [80.0]
    # Issuance instead: 120 outstanding during week 53.
    weeks_53_issue = weeks_52 + [120.0]
    return {
        "scenario": "100 shares outstanding in weeks 1-52; week 53 at 80 (buyback) or 120 (issuance)",
        "weighted_average_52_weeks": sum(weeks_52) / 52,
        "weighted_average_53_weeks_buyback": round(sum(weeks_53) / 53, 4),
        "weighted_average_53_weeks_issuance": round(sum(weeks_53_issue) / 53, 4),
        "instantaneous_count_at_year_end_buyback": 80.0,
        "constant_count_case": "If the count is constant, the 52- and 53-week averages are equal (100).",
    }


def part_d() -> dict:
    """Exact derived TTM periods under the candidate rule, from the #24 DEVELOPMENT raw data."""
    manifest, submissions = v1._load_s0b3()  # re-verifies every #24 raw file's SHA-256
    responses = {}
    for entry in manifest["entries"]:
        if entry["kind"] == "companyconcept" and entry["ticker"] in ("AAPL", "HD", "JNJ"):
            tax, con = entry["concept"].split(":")
            responses.setdefault(entry["ticker"], {})[(tax, con)] = (
                json.loads((v1.REPO / entry["local_path"]).read_bytes()) if entry["local_path"] else None)
    rows = []
    for ticker, by_concept in sorted(responses.items()):
        accepted = {}
        for response in by_concept.values():
            for facts in (response or {}).get("units", {}).values():
                for f in facts:
                    rec = submissions[ticker].get(f["accn"]) or {}
                    dates = [d for d in (rec.get("filingDate"), f.get("filed")) if d]
                    bound = v1.s0b3.availability_bound(max(dates)) if dates else None
                    if bound is not None and bound <= v1.s0b3.CUTOFF:
                        accepted[f["accn"]] = bound
        docs = InMemorySourceDocumentRepository()
        obs = InMemoryMetricObservationRepository(docs, InMemorySourceChunkRepository(docs))
        with v1.classification_rule("R1_PROPOSED_ADD_363_AND_370"):
            result = market_data.metric_observations_from_xbrl_facts(
                company_id=ticker, cik=v1.s0b3.SAMPLE[ticker],
                concept_responses={p: by_concept.get(p) for p in v1.s0b3.CONCEPTS}, filing_accepted_at=accepted,
                documents=docs, metric_observations=obs, run_id="FOLLOWUP-V2", methodology_version="methodology_v2.4",
                ingested_at=AS_OF, recorded_at=AS_OF,
            )
        for o in result.observations:
            if o.metric_id != "REVENUE_TTM":
                continue
            # Diagnostic-only reading of the formula text this script's own run produced; production must
            # never recover period semantics this way (the RFC's D2 provenance contract replaces it).
            (fy_s, fy_e), (p_s, p_e), (c_s, c_e) = re.findall(
                r"\[(\d{4}-\d{2}-\d{2})\.\.(\d{4}-\d{2}-\d{2})\]", o.derivation.formula)
            start = dt.date.fromisoformat(p_e) + dt.timedelta(days=1)
            end = dt.date.fromisoformat(c_e)
            elapsed = (end - start).days
            fy_elapsed = (dt.date.fromisoformat(fy_e) - dt.date.fromisoformat(fy_s)).days
            rows.append({"ticker": ticker, "observation_id": o.observation_id,
                         "fiscal_year": [fy_s, fy_e], "fiscal_year_elapsed": fy_elapsed,
                         "prior_comparable": [p_s, p_e], "current": [c_s, c_e],
                         "derived_start": start.isoformat(), "derived_end": end.isoformat(),
                         "derived_elapsed_days": elapsed, "derived_inclusive_days": elapsed + 1})
    rows.sort(key=lambda r: (r["ticker"], r["derived_end"], r["observation_id"]))
    from collections import Counter
    return {"ttm_rows": rows,
            "derived_elapsed_counts": dict(sorted(Counter(f"{r['ticker']}:{r['derived_elapsed_days']}" for r in rows).items())),
            "guarded_out_under_proposed_D3": [r for r in rows if r["derived_elapsed_days"] not in (363, 364, 365, 366)]}


def main() -> None:
    result = {
        "label": "FOLLOW-UP V2 (appended). evidence.json (v1) is preserved unchanged.",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "v1_evidence_sha256": hashlib.sha256((HERE / "evidence.json").read_bytes()).hexdigest(),
        "A_change_discovery": part_a(),
        "B_period_identity_variants": part_b(),
        "C_weighted_average_example": part_c(),
        "D_derived_ttm_periods": part_d(),
    }
    OUT.write_text(json.dumps(result, indent=1, sort_keys=True, default=str) + "\n")
    a = result["A_change_discovery"]
    print(json.dumps({
        "A1": a["A1_enforced_today_R0"]["change_discovery"]["comparability_status"],
        "A2_dgo": {k: a["A2_candidate_rule_existing_consumers"]["change_discovery_definition_governed_only"][k]
                   for k in ("comparability_status", "magnitude_percent")},
        "A2_prod": {k: a["A2_candidate_rule_existing_consumers"]["change_discovery_production_lookup"][k]
                    for k in ("comparability_status", "magnitude_percent")},
        "A2_fields": a["A2_candidate_rule_existing_consumers"]["stored_observation_fields"],
        "A3": {k: a["A3_simulated_typed_period_semantics"][k] for k in ("comparability_status", "excluded_prior_periods")},
        "A4": {k: a["A4_simulated_legacy_prior_without_period_record"][k] for k in ("comparability_status", "excluded_prior_periods")},
        "A5": {k: a["A5_363_only_two_year_gap"][k] for k in ("comparability_status", "magnitude_percent", "prior")},
        "A6": {k: a["A6_control_calendar_years_today"][k] for k in ("comparability_status", "magnitude_percent")},
        "B": {r: {k: v[k] for k in ("reverse_dcf_resolution", "reverse_dcf_candidate_ids")}
              for r, v in result["B_period_identity_variants"].items()},
        "C": result["C_weighted_average_example"],
        "D_counts": result["D_derived_ttm_periods"]["derived_elapsed_counts"],
        "D_guarded": [(r["ticker"], r["derived_start"], r["derived_end"], r["derived_elapsed_days"], r["derived_inclusive_days"])
                      for r in result["D_derived_ttm_periods"]["guarded_out_under_proposed_D3"]],
    }, indent=1, default=str))


if __name__ == "__main__":
    main()
