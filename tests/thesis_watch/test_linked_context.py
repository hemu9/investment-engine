"""Context surfacing at the Attention / Daily Brief layer:
`AttentionQueueItem.linked_context_claim_ids` and
`DailyAttentionItem.linked_context`. Critical distinction under test
throughout: a linked claim is a CLAIM (source status preserved), never
promoted to established causation, and never changes severity/trigger/
ordering."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import CandidateStatus, ChangeFamily
from investment_engine.point_in_time.temporal import AsOfMode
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
from tests.categories import requires_corpus_v1


def _dow_extraction_fn(raw_content):
    """Mirrors the REAL, corrected linkage in
    tests/evaluation/corpus_cases_bridge.py -- the seasonality
    attribution is tied to the SEQUENTIAL (-3%) figure, since that is
    the comparison basis the source's own attribution sentence actually
    names ("Sequentially, net sales were down 5%, led by local price and
    volume declines from normal seasonality"). An earlier version of
    this fixture paired the same attribution text with the YEAR-OVER-YEAR
    (-8%) figure instead, which the (synthetic, but real-source-styled)
    text below does not support -- found and corrected by review."""
    return {"developments": [{
        "metric_type": "PRICING", "value": -3.0, "unit": "PERCENT", "direction": "DECREASE",
        "comparison_basis": "sequential (QoQ)", "quote": "Local price was down 8% versus the year-ago period and down 3% sequentially.",
        "confidence": 0.85, "attribution_quotes": ["led by local price and volume declines from normal seasonality"],
    }]}


def _build_dow_case(bundle):
    """A SYNTHETIC, hand-written text styled after the real DOW release
    (not the real corpus_v1 document) -- kept deliberately separate from
    `corpus_cases_bridge.py`'s own real-document DOW case so this test
    module has no dependency on the real corpus. The sentence pairing
    below mirrors the real document's own actual structure (one sentence
    stating the sequential price decline and naming it as a driver of
    the seasonally-attributed sequential net-sales decline)."""
    from investment_engine.orchestration.daily_input_acquisition import assemble_daily_engine_inputs
    from investment_engine.orchestration.daily_engine import run_daily_engine

    build_grounded_thesis_version(
        bundle, "TV-DOW", grounding_metric_id="PRICING", grounding_change_family=ChangeFamily.PRICING,
        as_of=utc(2025, 1, 10), company_id="DOW", security_id="DOW",
    )
    add_definition(bundle["definitions"], "PRICING", publicly_available_at=utc(2025, 1, 1))
    # The prior-quarter baseline is materialized through the SAME bridge, so it
    # carries its own typed unit/comparison basis (audit M3): a plain seeded
    # number would leave the comparison's compatibility unestablished, and
    # Change Discovery would (correctly) refuse to compare.
    prior_quote = "Local price was down 2% sequentially."
    prior_doc = make_document("DOW-Q3-2025", f"Dow reports third quarter 2025 results. {prior_quote}", publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1))
    bundle["documents"].add(prior_doc)

    def prior_fn(raw_content):
        return {"developments": [{
            "metric_type": "PRICING", "value": -2.0, "unit": "PERCENT", "direction": "DECREASE",
            "comparison_basis": "sequential (QoQ)", "quote": prior_quote, "confidence": 0.85,
        }]}

    prior_as_of = utc(2025, 10, 2)
    assemble_daily_engine_inputs(
        repos=repos_from_bundle(bundle), run_id="RUN-DOW-PRIOR", methodology_version="methodology_v2.4", as_of=prior_as_of,
        ingested_at=prior_as_of, recorded_at=prior_as_of, new_documents=(prior_doc,),
        document_company_ids={"DOW-Q3-2025": "DOW"}, document_security_ids={"DOW-Q3-2025": "DOW"},
        quantitative_development_extraction_fn=prior_fn,
    )
    text = (
        "Dow reports fourth quarter 2025 results. Local price was down 8% versus the year-ago period and "
        "down 3% sequentially. Sequentially, net sales were down 5%, led by local price and volume declines "
        "from normal seasonality."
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


class DowSyntheticStyledCaseTests(unittest.TestCase):
    """Uses a SYNTHETIC, hand-written text styled after the real DOW
    release (see `_build_dow_case`'s own docstring) -- NOT the real
    corpus_v1 document. For the real-document version of this same
    corrected linkage, see
    tests/evaluation/test_historical_benchmark_comparison.py::
    DowPricingBridgeCaseTests."""

    def test_observed_fact_and_attribution_both_surface_with_correct_labels(self) -> None:
        """The linkage tested here is a CURATED fixture pairing (a human
        determined which figure the attribution sentence actually names),
        not evidence of automated semantic matching -- see
        `_dow_extraction_fn`'s own docstring."""
        bundle = new_daily_engine_bundle()
        _repos, run_result = _build_dow_case(bundle)
        brief = run_result.daily_attention_brief
        self.assertEqual(len(brief.unresolved_trigger_items), 1)
        item = brief.unresolved_trigger_items[0]
        by_relationship = {c.relationship: c for c in item.linked_context}
        self.assertEqual(by_relationship[ContextClaimRelationship.OBSERVED_FACT_QUOTE].claim_text, "Local price was down 8% versus the year-ago period and down 3% sequentially.")
        self.assertEqual(by_relationship[ContextClaimRelationship.ATTRIBUTED_EXPLANATION].claim_text, "led by local price and volume declines from normal seasonality")

    def test_severity_and_trigger_are_unaffected_by_linked_context(self) -> None:
        """Same case, run with vs without the linkage repositories
        supplied to build_daily_attention_brief -- severity/reason/
        ordering must be byte-for-byte identical."""
        bundle = new_daily_engine_bundle()
        repos, run_result = _build_dow_case(bundle)
        item_with_context = run_result.daily_attention_brief.unresolved_trigger_items[0]

        from investment_engine.thesis_watch.daily_brief import build_daily_attention_brief
        brief_without_context = build_daily_attention_brief(
            as_of=utc(2026, 2, 1), thesis_versions=repos.thesis_versions,
            thesis_watch_evaluations=repos.thesis_watch_evaluations, human_decisions=repos.human_decisions,
            decision_thesis_contexts=repos.decision_thesis_contexts, resolutions=repos.resolutions,
            variant_perception_assessments=repos.variant_perception_assessments,
            # claims/change_candidates/document_derived_facts deliberately omitted
        )
        item_without_context = brief_without_context.unresolved_trigger_items[0]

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
        item = run_result.daily_attention_brief.unresolved_trigger_items[0]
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
        item = run_result.daily_attention_brief.unresolved_trigger_items[0]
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
        item = run_result.daily_attention_brief.unresolved_trigger_items[0]
        grounding_claim_id = [c.claim_id for c in item.linked_context if c.relationship.name == "OBSERVED_FACT_QUOTE"][0]

        from investment_engine.thesis_watch.daily_brief import _render_claim, ContextClaimRelationship
        rendered_before_publication = _render_claim(
            grounding_claim_id, ContextClaimRelationship.OBSERVED_FACT_QUOTE, claims=bundle["claims"],
            company_id="DOW", as_of=utc(2025, 1, 1),  # before the claim's own real publicly_available_at
        )
        self.assertIsNone(rendered_before_publication)


@requires_corpus_v1
class HonMcdRegressionTests(unittest.TestCase):
    def test_mcd_bridge_case_keeps_its_observed_fact_context_and_hon_no_longer_surfaces(self) -> None:
        from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases
        results = {c.case_id: r for c, r in build_bridge_variant_cases()}
        hon = results["CASE-HON-BACKLOG-GAP-BRIDGE"]
        mcd = results["CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"]
        # Audit M3: HON-BRIDGE's seeded baseline never stated a unit/comparison basis,
        # so its comparison is refused (PENDING) and nothing surfaces.
        self.assertEqual(hon.engine_item_count, 0)
        self.assertEqual(mcd.engine_item_count, 1)
        mcd_item = mcd.run_result.daily_attention_brief.unresolved_trigger_items[0]
        # A real grounding quote (observed fact) but no attribution -- absent stays absent.
        self.assertEqual(len(mcd_item.linked_context), 1)
        self.assertEqual(mcd_item.linked_context[0].relationship, ContextClaimRelationship.OBSERVED_FACT_QUOTE)


class NoCausalTruthPromotionTests(unittest.TestCase):
    def test_attributed_explanation_text_is_never_merged_into_the_reason_field(self) -> None:
        bundle = new_daily_engine_bundle()
        _repos, run_result = _build_dow_case(bundle)
        item = run_result.daily_attention_brief.unresolved_trigger_items[0]
        self.assertNotIn("seasonality", item.queue_item.reason)
        self.assertNotIn("seasonality", item.next_step)

    def test_no_engine_inference_field_exists_on_rendered_context(self) -> None:
        import dataclasses as dc
        from investment_engine.thesis_watch.daily_brief import RenderedContextClaim
        field_names = {f.name for f in dc.fields(RenderedContextClaim)}
        self.assertNotIn("engine_inference", field_names)
        self.assertNotIn("caused_by", field_names)


class OperationalReplayVisibilityTests(unittest.TestCase):
    """Reproduces, then fixes, the review's third finding: `_render_claim`
    checked only `publicly_available_at`, never `mode`/`recorded_at`.
    `research.claims.ResearchClaim.contradicting_claim_ids` is the
    cleanest REAL demonstration -- a contradicting claim can legitimately
    come from an entirely independent, later extraction pass, so its own
    `recorded_at` is genuinely decoupled from the grounding fact's own
    timing (unlike the grounding/attribution claims, which always share
    one `recorded_at` from one `extract_document_derived_facts()` call).

    A source publicly available before cutoff T, but not RECORDED by
    this engine until after T, must be invisible under
    `AsOfMode.OPERATIONAL_REPLAY` at T (what did the engine actually
    know), while still correctly visible under `AsOfMode.RESEARCH` at T
    (what could a diligent researcher have known) -- reusing this
    codebase's own existing RESEARCH/OPERATIONAL_REPLAY distinction,
    never a new temporal policy."""

    def _setup(self):
        bundle = new_daily_engine_bundle()
        _repos, run_result = _build_dow_case(bundle)
        item = run_result.daily_attention_brief.unresolved_trigger_items[0]
        grounding_claim_id = [c.claim_id for c in item.linked_context if c.relationship.name == "OBSERVED_FACT_QUOTE"][0]

        # A real, independent claim: publicly available WELL BEFORE the cutoff T below, but not
        # recorded by this engine until WELL AFTER T -- a realistic processing-lag scenario.
        t_public = utc(2026, 1, 15)
        t_recorded = utc(2026, 3, 1)
        other_doc = make_document("LATE-PROCESSED-DOC", "a document this engine only got to later", publicly_available_at=t_public, ingested_at=t_recorded, recorded_at=t_recorded)
        bundle["documents"].add(other_doc)
        late_claim = ResearchClaim(
            claim_id="LATE-RECORDED-CONTRADICTING-CLAIM", run_id="R", methodology_version="methodology_v2.4",
            category=bundle["claims"].get(grounding_claim_id).category, company_id="DOW", security_id="DOW",
            change_candidate_id=None, claim_type="OTHER", claim_text="A contradicting fact this engine only processed later.",
            supporting_evidence=(EvidenceReference(source_id="LATE-PROCESSED-DOC"),), counterevidence=(),
            publicly_available_at=t_public, ingested_at=t_recorded, recorded_at=t_recorded,
        )
        bundle["claims"].add(late_claim)
        return bundle, grounding_claim_id

    def test_t_between_public_and_recorded_hides_under_operational_replay(self) -> None:
        from investment_engine.thesis_watch.daily_brief import _render_claim
        _bundle, _claim_id = self._setup()
        t_between = utc(2026, 2, 1)  # after publicly_available_at, before recorded_at
        rendered_replay = _render_claim(
            "LATE-RECORDED-CONTRADICTING-CLAIM", ContextClaimRelationship.CONTRADICTING_EVIDENCE,
            claims=_bundle["claims"], company_id="DOW", as_of=t_between, mode=AsOfMode.OPERATIONAL_REPLAY,
        )
        self.assertIsNone(rendered_replay)

    def test_t_between_public_and_recorded_still_shows_under_research_mode(self) -> None:
        from investment_engine.thesis_watch.daily_brief import _render_claim
        _bundle, _claim_id = self._setup()
        t_between = utc(2026, 2, 1)
        rendered_research = _render_claim(
            "LATE-RECORDED-CONTRADICTING-CLAIM", ContextClaimRelationship.CONTRADICTING_EVIDENCE,
            claims=_bundle["claims"], company_id="DOW", as_of=t_between, mode=AsOfMode.RESEARCH,
        )
        self.assertIsNotNone(rendered_research)

    def test_t_after_recorded_shows_under_both_modes(self) -> None:
        from investment_engine.thesis_watch.daily_brief import _render_claim
        _bundle, _claim_id = self._setup()
        t_after = utc(2026, 4, 1)
        for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
            rendered = _render_claim(
                "LATE-RECORDED-CONTRADICTING-CLAIM", ContextClaimRelationship.CONTRADICTING_EVIDENCE,
                claims=_bundle["claims"], company_id="DOW", as_of=t_after, mode=mode,
            )
            self.assertIsNotNone(rendered, mode)

    def test_t_before_public_hides_under_both_modes(self) -> None:
        from investment_engine.thesis_watch.daily_brief import _render_claim
        _bundle, _claim_id = self._setup()
        t_before = utc(2026, 1, 1)
        for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
            rendered = _render_claim(
                "LATE-RECORDED-CONTRADICTING-CLAIM", ContextClaimRelationship.CONTRADICTING_EVIDENCE,
                claims=_bundle["claims"], company_id="DOW", as_of=t_before, mode=mode,
            )
            self.assertIsNone(rendered, mode)

    def test_exposed_claim_ids_on_attention_queue_item_also_respect_operational_replay(self) -> None:
        """"Filtering displayed text alone is insufficient if unavailable
        references still leak through the attention item" -- the
        review's own words. This test asserts the ID-level field itself
        (`AttentionQueueItem.linked_context_claim_ids`), not just the
        rendered text `DailyAttentionItem.linked_context` produces."""
        from investment_engine.thesis_watch.attention_queue import linked_context_claim_ids_for_change_candidate
        bundle = new_daily_engine_bundle()
        _repos, run_result = _build_dow_case(bundle)
        item = run_result.daily_attention_brief.unresolved_trigger_items[0]
        candidate_id = item.queue_item.signal_id

        # The grounding/attribution claims in this fixture share one early recorded_at (the fact
        # was extracted at as_of=2026-02-01 in _build_dow_case) -- exercise the id-level function
        # directly at a cutoff before that recording to confirm ids (not just text) are withheld.
        t_before_extraction = utc(2026, 1, 20)
        ids_replay = linked_context_claim_ids_for_change_candidate(
            candidate_id, change_candidates=bundle["change_candidates"], document_derived_facts=bundle["document_derived_facts"],
            as_of=t_before_extraction, mode=AsOfMode.OPERATIONAL_REPLAY,
        )
        self.assertEqual(ids_replay, ())
        ids_current = linked_context_claim_ids_for_change_candidate(
            candidate_id, change_candidates=bundle["change_candidates"], document_derived_facts=bundle["document_derived_facts"],
            as_of=utc(2026, 2, 2), mode=AsOfMode.OPERATIONAL_REPLAY,
        )
        self.assertNotEqual(ids_current, ())
