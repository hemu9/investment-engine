"""Context surfacing at the Attention / Daily Brief layer:
`AttentionQueueItem.linked_context_claim_ids` and
`DailyAttentionItem.linked_context`. Critical distinction under test
throughout: a linked claim is a CLAIM (source status preserved), never
promoted to established causation, and never changes severity/trigger/
ordering."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import CandidateStatus, ChangeFamily
from investment_engine.research.claims import EvidenceReference, ResearchClaim
from investment_engine.research.document_derived_facts import (
    DocumentDerivedMetricFact,
    InMemoryDocumentDerivedMetricFactRepository,
    materialize_metric_observation,
)
from investment_engine.thesis_watch import AttentionSeverity, attention_queue
from investment_engine.thesis_watch.attention_queue import document_derived_fact_for_change_candidate
from investment_engine.thesis_watch.daily_brief import ContextClaimRelationship, build_daily_attention_brief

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
from tests.orchestration.test_daily_input_acquisition import FakeXbrlFetcher


def _dow_extraction_fn(raw_content):
    return {"developments": [{
        "metric_type": "PRICING", "value": -8.0, "unit": "PERCENT", "direction": "DECREASE",
        "comparison_basis": "YoY", "quote": "Local price was down 8% versus the year-ago period",
        "confidence": 0.85, "attribution_quotes": ["declines from normal seasonality"],
    }]}


def _build_dow_case(bundle):
    """Real-shaped DOW setup: a real quote + real attribution, run
    through the full assemble_daily_engine_inputs -> run_daily_engine
    chain, mirroring corpus_cases_bridge.py's own DOW case exactly."""
    from investment_engine.orchestration.daily_input_acquisition import assemble_daily_engine_inputs
    from investment_engine.orchestration.daily_engine import run_daily_engine

    build_grounded_thesis_version(
        bundle, "TV-DOW", grounding_metric_id="PRICING", grounding_change_family=ChangeFamily.PRICING,
        as_of=utc(2025, 1, 10), company_id="DOW", security_id="DOW",
    )
    add_definition(bundle["definitions"], "PRICING", publicly_available_at=utc(2025, 1, 1))
    baseline_doc = make_document("PRICING-BASELINE", "prior quarter", publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1))
    bundle["documents"].add(baseline_doc)
    bundle["observations"].add(make_fact_observation(
        "PRICING-BASELINE-OBS", "PRICING", "DOW", -2.0,
        effective_at=utc(2025, 9, 30), publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1),
        source_id="PRICING-BASELINE",
    ))
    text = (
        "Dow reports fourth quarter 2025 results. Local price was down 8% versus the year-ago period. "
        "Sequentially, net sales were down 5%, led by local price and volume declines from normal seasonality."
    )
    doc = make_document("DOW-Q4-2025", text, publicly_available_at=utc(2026, 1, 29), ingested_at=utc(2026, 1, 29), recorded_at=utc(2026, 1, 29))
    bundle["documents"].add(doc)

    repos = repos_from_bundle(bundle)
    as_of = utc(2026, 2, 1)
    input_bundle = assemble_daily_engine_inputs(
        repos=repos, run_id="RUN-DOW", methodology_version="methodology_v2.4", as_of=as_of,
        ingested_at=as_of, recorded_at=as_of, new_documents=(doc,),
        document_company_ids={"DOW-Q4-2025": "DOW"}, document_security_ids={"DOW-Q4-2025": "DOW"},
        quantitative_development_extraction_fn=_dow_extraction_fn,
    )
    run_result = run_daily_engine(
        repos=repos, run_id="RUN-DOW", methodology_version="methodology_v2.4", as_of=as_of, recorded_at=as_of,
        change_discovery_requests=input_bundle.change_discovery_requests, materiality_rule=ten_percent_materiality_rule,
    )
    return repos, run_result


class DowRealCaseTests(unittest.TestCase):
    def test_observed_fact_and_attribution_both_surface_with_correct_labels(self) -> None:
        bundle = new_daily_engine_bundle()
        _repos, run_result = _build_dow_case(bundle)
        brief = run_result.daily_attention_brief
        self.assertEqual(len(brief.thesis_or_decision_items), 1)
        item = brief.thesis_or_decision_items[0]
        by_relationship = {c.relationship: c for c in item.linked_context}
        self.assertEqual(by_relationship[ContextClaimRelationship.OBSERVED_FACT_QUOTE].claim_text, "Local price was down 8% versus the year-ago period")
        self.assertEqual(by_relationship[ContextClaimRelationship.ATTRIBUTED_EXPLANATION].claim_text, "declines from normal seasonality")

    def test_severity_and_trigger_are_unaffected_by_linked_context(self) -> None:
        """Same case, run with vs without the linkage repositories
        supplied to build_daily_attention_brief -- severity/reason/
        ordering must be byte-for-byte identical."""
        bundle = new_daily_engine_bundle()
        repos, run_result = _build_dow_case(bundle)
        item_with_context = run_result.daily_attention_brief.thesis_or_decision_items[0]

        from investment_engine.thesis_watch.daily_brief import build_daily_attention_brief
        brief_without_context = build_daily_attention_brief(
            as_of=utc(2026, 2, 1), thesis_versions=repos.thesis_versions,
            thesis_watch_evaluations=repos.thesis_watch_evaluations, human_decisions=repos.human_decisions,
            decision_thesis_contexts=repos.decision_thesis_contexts, resolutions=repos.resolutions,
            variant_perception_assessments=repos.variant_perception_assessments,
            # claims/change_candidates/document_derived_facts deliberately omitted
        )
        item_without_context = brief_without_context.thesis_or_decision_items[0]

        self.assertEqual(item_with_context.queue_item.severity, item_without_context.queue_item.severity)
        self.assertEqual(item_with_context.queue_item.reason, item_without_context.queue_item.reason)
        self.assertEqual(item_with_context.next_step, item_without_context.next_step)
        self.assertEqual(item_without_context.linked_context, ())
        self.assertNotEqual(item_with_context.linked_context, ())

    def test_candidate_promotion_and_status_are_unaffected(self) -> None:
        bundle = new_daily_engine_bundle()
        _repos, run_result = _build_dow_case(bundle)
        self.assertEqual(run_result.change_discovery_outcomes[0].candidate_status, CandidateStatus.PROMOTED)


class AbsentContextTests(unittest.TestCase):
    def test_xbrl_sourced_candidate_has_no_linked_context(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1",
        )
        from tests.orchestration.fixtures import seed_two_quarters
        seed_two_quarters(bundle, q1_value=100.0, q2_value=130.0, q1_at=utc(2025, 4, 1), q2_at=utc(2025, 7, 1))
        from investment_engine.orchestration.daily_engine import ChangeDiscoveryRequest, run_daily_engine
        repos = repos_from_bundle(bundle)
        run_result = run_daily_engine(
            repos=repos, run_id="R", methodology_version="methodology_v2.4", as_of=utc(2025, 7, 2), recorded_at=utc(2025, 7, 2),
            change_discovery_requests=(ChangeDiscoveryRequest(company_id="COMPANY-1", security_id="SEC-1", metric_id="REVENUE", change_family=ChangeFamily.DEMAND),),
            materiality_rule=ten_percent_materiality_rule,
        )
        item = run_result.daily_attention_brief.thesis_or_decision_items[0]
        self.assertEqual(item.linked_context, ())
        self.assertEqual(item.queue_item.linked_context_claim_ids, ())

    def test_no_repositories_supplied_produces_no_context_and_no_error(self) -> None:
        bundle = new_daily_engine_bundle()
        _repos, run_result = _build_dow_case(bundle)
        items = attention_queue(
            as_of=utc(2026, 2, 1), thesis_versions=bundle["thesis_versions"],
            thesis_watch_evaluations=bundle["thesis_watch_evaluations"], human_decisions=bundle["human_decisions"],
        )
        for item in items:
            self.assertEqual(item.linked_context_claim_ids, ())


class WrongCompanyRejectionTests(unittest.TestCase):
    def test_a_contradicting_claim_for_a_different_company_is_ignored(self) -> None:
        bundle = new_daily_engine_bundle()
        _repos, run_result = _build_dow_case(bundle)
        item = run_result.daily_attention_brief.thesis_or_decision_items[0]
        grounding_claim_id = [c.claim_id for c in item.linked_context if c.relationship.name == "OBSERVED_FACT_QUOTE"][0]

        # Inject a real, but WRONG-COMPANY, contradicting claim referencing the grounding claim.
        other_doc = make_document("OTHER-CO-DOC", "unrelated", publicly_available_at=utc(2026, 2, 1), ingested_at=utc(2026, 2, 1), recorded_at=utc(2026, 2, 1))
        bundle["documents"].add(other_doc)
        rogue_claim = ResearchClaim(
            claim_id="ROGUE-CLAIM", run_id="R", methodology_version="methodology_v2.4",
            category=bundle["claims"].get(grounding_claim_id).category, company_id="SOME-OTHER-COMPANY", security_id=None,
            change_candidate_id=None, claim_type="OTHER", claim_text="Unrelated claim about a different company.",
            supporting_evidence=(EvidenceReference(source_id="OTHER-CO-DOC"),), counterevidence=(),
            publicly_available_at=utc(2026, 2, 1), ingested_at=utc(2026, 2, 1), recorded_at=utc(2026, 2, 1),
            contradicting_claim_ids=(grounding_claim_id,),
        )
        bundle["claims"].add(rogue_claim)
        # ResearchClaim/repository is append-only, so a "contradicting" backlink cannot be
        # retrofitted onto the already-persisted grounding claim -- the renderer's own
        # company-match guard is exercised directly instead (it is exactly what _linked_context
        # calls for every id in ResearchClaim.contradicting_claim_ids, module docstring).
        from investment_engine.thesis_watch.daily_brief import _render_claim, ContextClaimRelationship
        rendered = _render_claim("ROGUE-CLAIM", ContextClaimRelationship.CONTRADICTING_EVIDENCE, claims=bundle["claims"], company_id="DOW", as_of=utc(2026, 2, 1))
        self.assertIsNone(rendered)


class PitFilteringTests(unittest.TestCase):
    def test_a_claim_published_after_as_of_is_excluded(self) -> None:
        bundle = new_daily_engine_bundle()
        _repos, run_result = _build_dow_case(bundle)
        item = run_result.daily_attention_brief.thesis_or_decision_items[0]
        grounding_claim_id = [c.claim_id for c in item.linked_context if c.relationship.name == "OBSERVED_FACT_QUOTE"][0]

        from investment_engine.thesis_watch.daily_brief import _render_claim, ContextClaimRelationship
        rendered_before_publication = _render_claim(
            grounding_claim_id, ContextClaimRelationship.OBSERVED_FACT_QUOTE, claims=bundle["claims"],
            company_id="DOW", as_of=utc(2025, 1, 1),  # before the claim's own real publicly_available_at
        )
        self.assertIsNone(rendered_before_publication)


class HonMcdRegressionTests(unittest.TestCase):
    def test_hon_and_mcd_bridge_cases_are_unaffected_by_the_linked_context_change(self) -> None:
        from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases
        results = {c.case_id: r for c, r in build_bridge_variant_cases()}
        hon = results["CASE-HON-BACKLOG-GAP-BRIDGE"]
        mcd = results["CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"]
        self.assertEqual(hon.engine_item_count, 1)
        self.assertEqual(mcd.engine_item_count, 1)
        hon_item = hon.run_result.daily_attention_brief.thesis_or_decision_items[0]
        mcd_item = mcd.run_result.daily_attention_brief.thesis_or_decision_items[0]
        # Both have a real grounding quote (observed fact) but no attribution -- absent stays absent.
        self.assertEqual(len(hon_item.linked_context), 1)
        self.assertEqual(hon_item.linked_context[0].relationship, ContextClaimRelationship.OBSERVED_FACT_QUOTE)
        self.assertEqual(len(mcd_item.linked_context), 1)
        self.assertEqual(mcd_item.linked_context[0].relationship, ContextClaimRelationship.OBSERVED_FACT_QUOTE)


class NoCausalTruthPromotionTests(unittest.TestCase):
    def test_attributed_explanation_text_is_never_merged_into_the_reason_field(self) -> None:
        bundle = new_daily_engine_bundle()
        _repos, run_result = _build_dow_case(bundle)
        item = run_result.daily_attention_brief.thesis_or_decision_items[0]
        self.assertNotIn("seasonality", item.queue_item.reason)
        self.assertNotIn("seasonality", item.next_step)

    def test_no_engine_inference_field_exists_on_rendered_context(self) -> None:
        import dataclasses as dc
        from investment_engine.thesis_watch.daily_brief import RenderedContextClaim
        field_names = {f.name for f in dc.fields(RenderedContextClaim)}
        self.assertNotIn("engine_inference", field_names)
        self.assertNotIn("caused_by", field_names)
