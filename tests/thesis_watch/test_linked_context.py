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
    baseline_doc = make_document("PRICING-BASELINE", "prior quarter", publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1))
    bundle["documents"].add(baseline_doc)
    bundle["observations"].add(make_fact_observation(
        "PRICING-BASELINE-OBS", "PRICING", "DOW", -2.0,
        effective_at=utc(2025, 9, 30), publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1),
        source_id="PRICING-BASELINE",
    ))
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
        self.assertEqual(len(brief.thesis_or_decision_items), 1)
        item = brief.thesis_or_decision_items[0]
        by_relationship = {c.relationship: c for c in item.linked_context}
        self.assertEqual(by_relationship[ContextClaimRelationship.OBSERVED_FACT_QUOTE].claim_text, "Local price was down 8% versus the year-ago period and down 3% sequentially.")
        self.assertEqual(by_relationship[ContextClaimRelationship.ATTRIBUTED_EXPLANATION].claim_text, "led by local price and volume declines from normal seasonality")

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
        item = run_result.daily_attention_brief.thesis_or_decision_items[0]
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
        item = run_result.daily_attention_brief.thesis_or_decision_items[0]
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


class PublicPathOperationalReplayIntegrationTests(unittest.TestCase):
    """Closes the integration-test gap identified by review: every test
    above this class exercises `_render_claim`/
    `linked_context_claim_ids_for_change_candidate` directly. Those unit
    tests correctly isolate the gating logic, but neither of them proves
    the PUBLIC entry point (`build_daily_attention_brief`) actually
    delivers that gating to a caller -- a wiring bug at the call site
    (module docstring's own `_linked_context`/`attention_queue` plumbing)
    would not be caught by calling the gated helpers directly.

    **A real construction obstacle, found while building this test (worth
    recording, not papering over):** an earlier version of this class
    tried to reuse `OperationalReplayVisibilityTests._setup()` unmodified
    and call `build_daily_attention_brief` on top of it. That failed --
    not with an error, but by silently never finding the late claim under
    EITHER mode, which proved the earlier version of this test was
    meaningless rather than proving the gate worked. The reason:
    `_linked_context`'s own `CONTRADICTING_EVIDENCE` traversal (module
    docstring) only follows a claim id that is already present in the
    GROUNDING claim's own `contradicting_claim_ids` field -- and
    `research.document_derived_facts.extract_document_derived_facts`
    (the only real code path that produces a grounding claim anywhere in
    this codebase) always hardcodes `contradicting_claim_ids=()`. There is
    currently no real, wired production path that ever populates a
    non-empty `contradicting_claim_ids` on a grounding claim at all.
    `OperationalReplayVisibilityTests` itself already documents exactly
    this limitation in its own `test_a_contradicting_claim_for_a_different_company_is_ignored`-adjacent
    comment ("a 'contradicting' backlink cannot be retrofitted onto the
    already-persisted grounding claim") -- this class's own first attempt
    ran into the same wall one level up, at the public-API layer.

    The tests below instead construct the grounding claim/fact pair
    DIRECTLY (mirroring `extract_document_derived_facts`'s own real
    construction field-for-field, per that function's own source) rather
    than through it, so the grounding claim can legitimately carry a real
    `contradicting_claim_ids` reference from the moment it is first
    created -- never a retrofit onto an already-persisted object, never a
    mutation, never a monkeypatch. `materialize_metric_observation` and
    `run_daily_engine` themselves remain the real, unmodified functions;
    only the claim/fact construction step (which the codebase has no
    other public seam for, since no real extraction path exists that
    accepts a pre-set `contradicting_claim_ids`) is done by hand.

    A `TypeError` from passing a new `mode=` keyword is not, by itself,
    evidence of a real prior leak (a caller who never passed `mode` would
    not have hit that line at all) -- these tests instead assert the
    actual behavioral difference: the SAME public call, at the SAME
    `as_of`, produces DIFFERENT `linked_context`/
    `linked_context_claim_ids` depending only on `mode`."""

    _COMPANY = "CE-CO"

    def _setup(self):
        from investment_engine.orchestration.daily_engine import ChangeDiscoveryRequest, run_daily_engine
        from investment_engine.point_in_time.metrics import MetricValueCategory
        from investment_engine.research.document_derived_facts import DocumentDerivedMetricFact, materialize_metric_observation
        from investment_engine.change_discovery.enums import Direction

        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-CE", grounding_metric_id="PRICING", grounding_change_family=ChangeFamily.PRICING,
            as_of=utc(2025, 1, 10), company_id=self._COMPANY, security_id=self._COMPANY,
        )
        add_definition(bundle["definitions"], "PRICING", publicly_available_at=utc(2025, 1, 1))
        baseline_doc = make_document("CE-PRICING-BASELINE-DOC", "prior quarter", publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1))
        bundle["documents"].add(baseline_doc)
        bundle["observations"].add(make_fact_observation(
            "CE-PRICING-BASELINE-OBS", "PRICING", self._COMPANY, -2.0,
            effective_at=utc(2025, 9, 30), publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1),
            source_id="CE-PRICING-BASELINE-DOC",
        ))

        # The current-period grounding claim/fact, hand-constructed (see class docstring for why)
        # to mirror extract_document_derived_facts's own real field-for-field shape, but with a
        # real contradicting_claim_ids reference set from birth -- never retrofitted.
        t_public = utc(2026, 1, 29)
        source_doc = make_document("CE-SOURCE-DOC", "Local price was down 8% versus the year-ago period and down 3% sequentially.", publicly_available_at=t_public, ingested_at=t_public, recorded_at=t_public)
        bundle["documents"].add(source_doc)
        grounding_claim = ResearchClaim(
            claim_id="CE-GROUNDING-CLAIM", run_id="R", methodology_version="methodology_v2.4",
            category=MetricValueCategory.FACT, company_id=self._COMPANY, security_id=self._COMPANY,
            change_candidate_id=None, claim_type="PRICING",
            claim_text="Local price was down 8% versus the year-ago period and down 3% sequentially.",
            supporting_evidence=(EvidenceReference(source_id="CE-SOURCE-DOC"),), counterevidence=(),
            publicly_available_at=t_public, ingested_at=t_public, recorded_at=t_public,
            confidence=0.85, contradicting_claim_ids=("CE-LATE-CONTRADICTING-CLAIM",),
        )
        bundle["claims"].add(grounding_claim)
        fact = DocumentDerivedMetricFact(
            fact_id="CE-FACT-1", company_id=self._COMPANY, security_id=self._COMPANY,
            metric_type="PRICING", metric_id="PRICING", change_family=ChangeFamily.PRICING,
            value=-3.0, unit="PERCENT", direction=Direction.DECREASE, comparison_basis="sequential (QoQ)",
            prior_value=None, period_label=None, is_issuer_specific_definition=False,
            grounding_claim_id="CE-GROUNDING-CLAIM", attribution_claim_ids=(),
            evidence_quote="Local price was down 8% versus the year-ago period and down 3% sequentially.",
            source_document_version_id="CE-SOURCE-DOC",
            publicly_available_at=t_public, ingested_at=t_public, recorded_at=t_public, confidence=0.85,
            run_id="R", methodology_version="methodology_v2.4",
            model_name="n/a", model_version="n/a", prompt_version="n/a", input_hash="n/a",
        )
        bundle["document_derived_facts"].add(fact)
        materialize_metric_observation(fact, metric_observations=bundle["observations"])

        # The real, independently-timed contradicting claim: publicly available well before this
        # engine's own processing run, but not RECORDED by this engine until well after it -- the
        # same realistic processing-lag scenario OperationalReplayVisibilityTests._setup uses,
        # this time referenced FROM a grounding claim that can actually carry the edge.
        t_public_late, t_recorded_late = utc(2026, 1, 15), utc(2026, 3, 1)
        late_doc = make_document("CE-LATE-DOC", "a document this engine only got to later", publicly_available_at=t_public_late, ingested_at=t_recorded_late, recorded_at=t_recorded_late)
        bundle["documents"].add(late_doc)
        late_claim = ResearchClaim(
            claim_id="CE-LATE-CONTRADICTING-CLAIM", run_id="R", methodology_version="methodology_v2.4",
            category=MetricValueCategory.FACT, company_id=self._COMPANY, security_id=self._COMPANY,
            change_candidate_id=None, claim_type="OTHER", claim_text="A contradicting fact this engine only processed later.",
            supporting_evidence=(EvidenceReference(source_id="CE-LATE-DOC"),), counterevidence=(),
            publicly_available_at=t_public_late, ingested_at=t_recorded_late, recorded_at=t_recorded_late,
        )
        bundle["claims"].add(late_claim)

        repos = repos_from_bundle(bundle)
        run_result = run_daily_engine(
            repos=repos, run_id="R", methodology_version="methodology_v2.4", as_of=t_public, recorded_at=t_public,
            change_discovery_requests=(ChangeDiscoveryRequest(company_id=self._COMPANY, security_id=self._COMPANY, metric_id="PRICING", change_family=ChangeFamily.PRICING),),
            materiality_rule=ten_percent_materiality_rule,
        )
        self.assertEqual(run_result.change_discovery_outcomes[0].candidate_status, CandidateStatus.PROMOTED)
        return repos

    def test_public_brief_hides_late_recorded_contradicting_claim_under_operational_replay(self) -> None:
        repos = self._setup()
        t_between = utc(2026, 2, 1)  # after the late claim's publicly_available_at, before its recorded_at
        brief = build_daily_attention_brief(
            as_of=t_between, mode=AsOfMode.OPERATIONAL_REPLAY,
            thesis_versions=repos.thesis_versions, thesis_watch_evaluations=repos.thesis_watch_evaluations,
            human_decisions=repos.human_decisions, decision_thesis_contexts=repos.decision_thesis_contexts,
            resolutions=repos.resolutions, variant_perception_assessments=repos.variant_perception_assessments,
            claims=repos.claims, change_candidates=repos.change_candidates, document_derived_facts=repos.document_derived_facts,
        )
        item = brief.thesis_or_decision_items[0]
        claim_ids = {c.claim_id for c in item.linked_context}
        self.assertNotIn("CE-LATE-CONTRADICTING-CLAIM", claim_ids)
        # A targeted exclusion, not a blanket one: the grounding fact itself (recorded well
        # before t_between) must still be visible.
        self.assertIn("CE-GROUNDING-CLAIM", item.queue_item.linked_context_claim_ids)

    def test_public_brief_shows_the_same_late_recorded_claim_under_research_mode(self) -> None:
        repos = self._setup()
        t_between = utc(2026, 2, 1)
        brief = build_daily_attention_brief(
            as_of=t_between, mode=AsOfMode.RESEARCH,
            thesis_versions=repos.thesis_versions, thesis_watch_evaluations=repos.thesis_watch_evaluations,
            human_decisions=repos.human_decisions, decision_thesis_contexts=repos.decision_thesis_contexts,
            resolutions=repos.resolutions, variant_perception_assessments=repos.variant_perception_assessments,
            claims=repos.claims, change_candidates=repos.change_candidates, document_derived_facts=repos.document_derived_facts,
        )
        item = brief.thesis_or_decision_items[0]
        claim_ids = {c.claim_id for c in item.linked_context}
        self.assertIn("CE-LATE-CONTRADICTING-CLAIM", claim_ids)

    def test_public_brief_shows_the_late_claim_under_both_modes_once_actually_recorded(self) -> None:
        repos = self._setup()
        t_after = utc(2026, 4, 1)  # after the late claim's own recorded_at
        for mode in (AsOfMode.RESEARCH, AsOfMode.OPERATIONAL_REPLAY):
            brief = build_daily_attention_brief(
                as_of=t_after, mode=mode,
                thesis_versions=repos.thesis_versions, thesis_watch_evaluations=repos.thesis_watch_evaluations,
                human_decisions=repos.human_decisions, decision_thesis_contexts=repos.decision_thesis_contexts,
                resolutions=repos.resolutions, variant_perception_assessments=repos.variant_perception_assessments,
                claims=repos.claims, change_candidates=repos.change_candidates, document_derived_facts=repos.document_derived_facts,
            )
            item = brief.thesis_or_decision_items[0]
            self.assertIn("CE-LATE-CONTRADICTING-CLAIM", {c.claim_id for c in item.linked_context}, mode)

    def test_linked_context_claim_ids_never_includes_contradicting_evidence_ids_at_all(self) -> None:
        """A real, separate gap found while building this integration test
        (NOT the review's own PIT/mode finding, and not fixed here --
        reported, per this task's own "surface the conflict explicitly
        rather than choosing a different design on your own"):
        `AttentionQueueItem.linked_context_claim_ids` comes from
        `thesis_watch.attention_queue.linked_context_claim_ids_for_change_candidate`,
        which returns only `{fact.grounding_claim_id, *fact.attribution_claim_ids}`
        -- it never reads any claim's own `contradicting_claim_ids` at all.
        So a `CONTRADICTING_EVIDENCE` entry can appear in the rendered
        `DailyAttentionItem.linked_context` (as the tests above confirm)
        while its own claim id is NEVER present in
        `AttentionQueueItem.linked_context_claim_ids`, regardless of mode
        or recording time -- not a PIT/mode bug (nothing here depends on
        `as_of`), but a real asymmetry between the two "what's linked"
        representations this module exposes. A caller reading only the
        flat id list (without also rendering the full brief) would never
        know a contradicting claim exists for this item. Fixing this
        would require threading a new `claims` parameter through
        `linked_context_claim_ids_for_change_candidate` and
        `attention_queue()` itself -- a signature change beyond this
        task's own "smallest coherent correction" scope, so it is
        reported here, not silently patched."""
        repos = self._setup()
        t_after = utc(2026, 4, 1)  # after the late claim is recorded, under either mode
        brief = build_daily_attention_brief(
            as_of=t_after, mode=AsOfMode.RESEARCH,
            thesis_versions=repos.thesis_versions, thesis_watch_evaluations=repos.thesis_watch_evaluations,
            human_decisions=repos.human_decisions, decision_thesis_contexts=repos.decision_thesis_contexts,
            resolutions=repos.resolutions, variant_perception_assessments=repos.variant_perception_assessments,
            claims=repos.claims, change_candidates=repos.change_candidates, document_derived_facts=repos.document_derived_facts,
        )
        item = brief.thesis_or_decision_items[0]
        self.assertIn("CE-LATE-CONTRADICTING-CLAIM", {c.claim_id for c in item.linked_context})
        self.assertNotIn("CE-LATE-CONTRADICTING-CLAIM", item.queue_item.linked_context_claim_ids)

    def test_public_brief_severity_and_reason_are_unaffected_by_mode(self) -> None:
        """The mode-driven visibility difference asserted above must be
        confined to linked context -- severity/reason/next_step (computed
        from `queue_item` before any context is attached, module
        docstring) must be identical across modes."""
        repos = self._setup()
        t_between = utc(2026, 2, 1)
        kwargs = dict(
            as_of=t_between, thesis_versions=repos.thesis_versions, thesis_watch_evaluations=repos.thesis_watch_evaluations,
            human_decisions=repos.human_decisions, decision_thesis_contexts=repos.decision_thesis_contexts,
            resolutions=repos.resolutions, variant_perception_assessments=repos.variant_perception_assessments,
            claims=repos.claims, change_candidates=repos.change_candidates, document_derived_facts=repos.document_derived_facts,
        )
        item_replay = build_daily_attention_brief(mode=AsOfMode.OPERATIONAL_REPLAY, **kwargs).thesis_or_decision_items[0]
        item_research = build_daily_attention_brief(mode=AsOfMode.RESEARCH, **kwargs).thesis_or_decision_items[0]
        self.assertEqual(item_replay.queue_item.severity, item_research.queue_item.severity)
        self.assertEqual(item_replay.queue_item.reason, item_research.queue_item.reason)
        self.assertEqual(item_replay.next_step, item_research.next_step)
