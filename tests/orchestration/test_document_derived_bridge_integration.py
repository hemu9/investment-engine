"""Integration: `research.document_derived_facts` wired into
`orchestration.daily_input_acquisition.assemble_daily_engine_inputs` ->
`orchestration.daily_engine.run_daily_engine` -> a real Daily Attention
Brief item. No alternate daily-engine path: this test exercises exactly
`assemble_daily_engine_inputs(...)` then `run_daily_engine(...)`, nothing
else."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import CandidateStatus, ChangeFamily
from investment_engine.orchestration import RequestOutcomeStatus, run_daily_engine
from investment_engine.orchestration.daily_input_acquisition import assemble_daily_engine_inputs

from tests.orchestration.fixtures import (
    add_definition,
    build_grounded_thesis_version,
    make_document,
    make_fact_observation,
    new_daily_engine_bundle,
    repos_from_bundle,
    ten_percent_materiality_rule,
    utc,
)


def _real_hon_text():
    return (
        "HONEYWELL REPORTS FOURTH QUARTER 2025 RESULTS. "
        "Fourth Quarter Orders Up 23% Organically, Driving Backlog to Over $37 Billion."
    )


def _extraction_fn(raw_content):
    return {"developments": [{
        "metric_type": "ORDERS", "value": 23.0, "unit": "PERCENT", "direction": "INCREASE",
        "comparison_basis": "YoY_organic", "quote": "Fourth Quarter Orders Up 23% Organically",
    }]}


class EndToEndBridgeTests(unittest.TestCase):
    def test_a_real_text_development_flows_through_change_discovery_into_the_brief(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
            as_of=utc(2025, 1, 10), company_id="HON", security_id="HON",
        )
        add_definition(bundle["definitions"], "ORDERS", publicly_available_at=utc(2025, 1, 1))
        baseline_doc = make_document("ORDERS-BASELINE", "prior year", publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1))
        bundle["documents"].add(baseline_doc)
        bundle["observations"].add(make_fact_observation(
            "ORDERS-BASELINE-OBS", "ORDERS", "HON", 5.0,
            effective_at=utc(2025, 1, 29), publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
            source_id="ORDERS-BASELINE",
        ))
        text = _real_hon_text()
        document = make_document("HON-Q4-2025", text, publicly_available_at=utc(2026, 1, 29), ingested_at=utc(2026, 1, 29), recorded_at=utc(2026, 1, 29))
        bundle["documents"].add(document)

        repos = repos_from_bundle(bundle)
        as_of = utc(2026, 2, 1)
        input_bundle = assemble_daily_engine_inputs(
            repos=repos, run_id="RUN-1", methodology_version="methodology_v2.4", as_of=as_of,
            ingested_at=as_of, recorded_at=as_of, new_documents=(document,),
            document_company_ids={"HON-Q4-2025": "HON"}, document_security_ids={"HON-Q4-2025": "HON"},
            quantitative_development_extraction_fn=_extraction_fn,
        )
        self.assertEqual(len(input_bundle.change_discovery_requests), 1)
        self.assertEqual(input_bundle.change_discovery_requests[0].metric_id, "ORDERS")
        self.assertEqual(input_bundle.change_discovery_requests[0].change_family, ChangeFamily.ORDERS)

        run_result = run_daily_engine(
            repos=repos, run_id="RUN-1", methodology_version="methodology_v2.4", as_of=as_of, recorded_at=as_of,
            change_discovery_requests=input_bundle.change_discovery_requests, materiality_rule=ten_percent_materiality_rule,
        )
        self.assertEqual(run_result.change_discovery_outcomes[0].outcome, RequestOutcomeStatus.CREATED)
        self.assertEqual(run_result.change_discovery_outcomes[0].candidate_status, CandidateStatus.PROMOTED)
        self.assertEqual(len(run_result.daily_attention_brief.thesis_or_decision_items), 1)

    def test_ambiguous_extraction_never_reaches_change_discovery(self) -> None:
        """One text item that correctly should NOT become a structured
        change: a real, qualitative accounting disclosure with no
        numeric/allowlisted-metric shape at all."""
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10), company_id="DOW", security_id="DOW")
        text = "The Company suspended Sadara equity loss recognition in the first quarter of 2026 in accordance with GAAP."
        document = make_document("DOW-Q1-2026", text, publicly_available_at=utc(2026, 4, 23), ingested_at=utc(2026, 4, 23), recorded_at=utc(2026, 4, 23))
        bundle["documents"].add(document)

        def ambiguous_fn(raw_content):
            return {"developments": [{
                "metric_type": "SADARA_ACCOUNTING_CHANGE", "value": 1.0, "unit": "EVENT", "direction": "INCREASE",
                "quote": text,
            }]}

        repos = repos_from_bundle(bundle)
        as_of = utc(2026, 4, 24)
        input_bundle = assemble_daily_engine_inputs(
            repos=repos, run_id="RUN-2", methodology_version="methodology_v2.4", as_of=as_of,
            ingested_at=as_of, recorded_at=as_of, new_documents=(document,),
            document_company_ids={"DOW-Q1-2026": "DOW"}, document_security_ids={"DOW-Q1-2026": "DOW"},
            quantitative_development_extraction_fn=ambiguous_fn,
        )
        self.assertEqual(input_bundle.change_discovery_requests, ())
        outcome = input_bundle.structured_metric_outcomes[0]
        self.assertEqual(outcome.outcome.value, "REUSED")
        self.assertIn("UNSUPPORTED_METRIC_TYPE", outcome.skipped[0])
        # No claim was constructed FOR THIS REJECTED ITEM (a claim is only ever built after
        # the metric_type allowlist check passes) -- unrelated fixture claims may still exist.
        claims = bundle["claims"].research_as_of("DOW", as_of)
        self.assertFalse(any(c.claim_text == text for c in claims))


class NoAlternateDailyEnginePathTests(unittest.TestCase):
    def test_bridge_outcomes_use_the_same_outcome_type_as_xbrl_acquisition(self) -> None:
        from investment_engine.orchestration.daily_input_acquisition import StructuredMetricAcquisitionOutcome, acquire_document_derived_change_evidence
        bundle = new_daily_engine_bundle()
        document = make_document("D-1", "Orders were up 10% this quarter.", publicly_available_at=utc(2026, 1, 1), ingested_at=utc(2026, 1, 1), recorded_at=utc(2026, 1, 1))
        bundle["documents"].add(document)

        def fn(raw_content):
            return {"developments": [{"metric_type": "ORDERS", "value": 10.0, "unit": "PERCENT", "direction": "INCREASE", "quote": "Orders were up 10% this quarter."}]}

        outcomes = acquire_document_derived_change_evidence(
            new_documents=(document,), document_company_ids={"D-1": "COMPANY-1"}, claims=bundle["claims"],
            metric_observations=bundle["observations"], quantitative_development_extraction_fn=fn,
            run_id="R", methodology_version="methodology_v2.4", as_of=utc(2026, 1, 2), extracted_at=utc(2026, 1, 2),
        )
        self.assertEqual(len(outcomes), 1)
        self.assertIsInstance(outcomes[0], StructuredMetricAcquisitionOutcome)
        self.assertEqual(outcomes[0].source, "DOCUMENT")
