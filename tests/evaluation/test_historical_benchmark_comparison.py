"""Historical benchmark regression checks against the corpus introduced
in df7e2e4. The original 9-case corpus (`corpus_cases.build_corpus()`)
is NEVER mutated or re-labeled here.

**Correction (found by review, fixed here): `CASE-DOW-NARRATIVE-NUANCE`
(the original corpus) and `CASE-DOW-PRICING-BRIDGE` (the bridge corpus)
are TWO DIFFERENT CASES, not the same case before/after this task's own
changes.** They use different metrics (synthetic MARGIN vs. real
sequential PRICING), different ChangeFamily values, different synthetic
thesis versions, and different company_id namespaces
(`DOW`/`DOW-PRICING-BRIDGE`). An earlier version of this file's own test
names/docstrings described them as a single case's "before" and "after"
state, which is misleading: equal item counts or severity between two
different cases proves nothing about whether either case's own gap was
fixed. `CASE-DOW-NARRATIVE-NUANCE`'s own MARGIN/Sadara gap is untouched
and remains completely unresolved by the document-derived-facts bridge
-- see `OriginalMarginCaseRemainsUnresolvedTests` below, which tests this
directly rather than assuming it."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import CandidateStatus, ComparabilityStatus

from tests.evaluation.corpus_cases import build_corpus, label_corpus
from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases, build_bridge_variant_cases_with_bundle
from tests.categories import requires_corpus_v1


@requires_corpus_v1
class HonMcdImprovementTests(unittest.TestCase):
    """HON and MCD's bridge cases reuse the exact same real
    company/document/date as their original counterparts (only the
    metric/thesis-grounding company_id namespace differs, e.g.
    "HON"/"HON-BRIDGE") -- these ARE legitimate before/after comparisons
    of the same underlying real signal, unlike the DOW case.

    Correction (independent audit M3): HON's earlier "improvement" compared
    its typed, document-derived +23% (PERCENT, YoY_organic) against a
    seeded synthetic 5.0 that never stated any unit or comparison basis --
    a comparison whose compatibility was never established. Change
    Discovery now refuses it (PENDING, COMPARISON_SEMANTICS_UNKNOWN), so
    HON-BRIDGE no longer reaches the brief. MCD-T2 compares two typed
    figures on the same basis and still does."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.before = {c.case_id: r for c, r in build_corpus()}
        results, cls.after_bundle = build_bridge_variant_cases_with_bundle()
        cls.after = {c.case_id: r for c, r in results}

    def test_original_corpus_is_unchanged_by_the_bridge_existing(self) -> None:
        self.assertEqual(self.before["CASE-HON-BACKLOG-GAP"].engine_item_count, 0)
        self.assertEqual(self.before["CASE-MCD-COMP-SALES-DECELERATION"].engine_item_count, 0)
        self.assertEqual(self.before["CASE-DOW-NARRATIVE-NUANCE"].engine_item_count, 1)

    def test_hon_bridge_is_refused_because_its_baseline_semantics_were_never_established(self) -> None:
        before = self.before["CASE-HON-BACKLOG-GAP"]
        after = self.after["CASE-HON-BACKLOG-GAP-BRIDGE"]
        self.assertEqual(before.engine_item_count, 0)
        self.assertEqual(after.engine_item_count, 0)
        candidate = self.after_bundle["change_candidates"].get(after.run_result.change_discovery_outcomes[0].candidate_id)
        self.assertIs(candidate.status, CandidateStatus.PENDING)
        self.assertEqual([e.reason for e in candidate.excluded_prior_periods], ["COMPARISON_SEMANTICS_UNKNOWN"])

    def test_mcd_deceleration_now_reaches_the_brief(self) -> None:
        before = self.before["CASE-MCD-COMP-SALES-DECELERATION"]
        after = self.after["CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2"]
        self.assertEqual(before.engine_item_count, 0)
        self.assertEqual(after.engine_item_count, 1)
        self.assertEqual(after.run_result.change_discovery_outcomes[0].candidate_status, CandidateStatus.PROMOTED)

    def test_no_new_false_positive_on_the_original_quiet_and_correct_no_op_cases(self) -> None:
        """AAPL and AMGN (both "correctly does nothing" in the original
        corpus) are untouched by this task's changes."""
        self.assertEqual(self.before["CASE-AAPL-FISCAL-CALENDAR"].engine_item_count, 0)
        self.assertEqual(self.before["CASE-AMGN-QUIET-DAY"].engine_item_count, 0)


@requires_corpus_v1
class OriginalMarginCaseRemainsUnresolvedTests(unittest.TestCase):
    """`CASE-DOW-NARRATIVE-NUANCE` was never run through the document-
    derived-facts bridge (it injects its synthetic MARGIN observation
    directly) and is not touched by this task at all. Tested directly,
    not assumed."""

    def test_original_case_has_no_linked_context_whatsoever(self) -> None:
        before_item = {c.case_id: r for c, r in build_corpus()}["CASE-DOW-NARRATIVE-NUANCE"].run_result.daily_attention_brief.unresolved_trigger_items[0]
        self.assertEqual(before_item.linked_context, ())
        self.assertEqual(before_item.queue_item.linked_context_claim_ids, ())

    def test_original_case_reason_text_still_never_mentions_seasonality_or_sadara(self) -> None:
        before_item = {c.case_id: r for c, r in build_corpus()}["CASE-DOW-NARRATIVE-NUANCE"].run_result.daily_attention_brief.unresolved_trigger_items[0]
        self.assertNotIn("seasonality", before_item.queue_item.reason)
        self.assertNotIn("Sadara", before_item.queue_item.reason)

    def test_original_false_positive_label_is_untouched_and_not_reassessed_by_this_task(self) -> None:
        """The label belongs to CASE-DOW-NARRATIVE-NUANCE specifically.
        CASE-DOW-PRICING-BRIDGE is a different signal on a different
        (synthetic) thesis and its own output does NOT inform whether
        this label should change -- this task does not claim otherwise
        and does not modify the label."""
        _, original_failures = label_corpus(build_corpus())
        original_dow_categories = {f.category.value for f in original_failures if f.case_id == "CASE-DOW-NARRATIVE-NUANCE"}
        self.assertIn("FALSE_POSITIVE", original_dow_categories)


@requires_corpus_v1
class DowPricingBridgeCaseTests(unittest.TestCase):
    """`CASE-DOW-PRICING-BRIDGE` is its own, distinct case: a real
    sequential (-3%) local-price decline plus its real, correctly-scoped
    (verified against data/corpus_v1/final_text/13_DOW_Q4FY2025.txt)
    seasonality attribution, on a synthetic PRICING thesis. It does not
    fix, and was never intended to fix, `CASE-DOW-NARRATIVE-NUANCE`'s own gap.

    Correction (independent audit M3): its comparison baseline is a seeded
    synthetic -2.0 that never stated a unit or comparison basis, while the
    extracted current figure is typed PERCENT / "sequential (QoQ)". That
    pair's compatibility was never established, so Change Discovery no
    longer compares it: the candidate is PENDING and nothing reaches the
    brief. The observed fact and its attribution are still preserved as
    evidence -- never discarded, simply never surfaced as a material
    change. Linked-context surfacing itself stays covered on a valid
    same-basis comparison (tests/thesis_watch/test_linked_context.py)."""

    @classmethod
    def setUpClass(cls) -> None:
        results, cls.bundle = build_bridge_variant_cases_with_bundle()
        cls.after = {c.case_id: r for c, r in results}
        cls.candidate = cls.bundle["change_candidates"].get(
            cls.after["CASE-DOW-PRICING-BRIDGE"].run_result.change_discovery_outcomes[0].candidate_id
        )

    def test_candidate_is_pending_because_its_baseline_semantics_were_never_established(self) -> None:
        self.assertIs(self.candidate.status, CandidateStatus.PENDING)
        self.assertIs(self.candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertEqual([e.reason for e in self.candidate.excluded_prior_periods], ["COMPARISON_SEMANTICS_UNKNOWN"])
        self.assertIsNone(self.candidate.magnitude)

    def test_nothing_reaches_the_brief(self) -> None:
        self.assertEqual(self.after["CASE-DOW-PRICING-BRIDGE"].engine_item_count, 0)

    def test_observed_fact_and_attribution_are_still_preserved_as_evidence(self) -> None:
        fact = self.bundle["document_derived_facts"].for_observation_id(self.candidate.current_state.observation_id)
        self.assertEqual((fact.unit, fact.comparison_basis, fact.value), ("PERCENT", "sequential (QoQ)", -3.0))
        self.assertEqual(len(fact.attribution_claim_ids), 1)

    def test_sadara_is_never_actually_linked_or_rendered_anywhere(self) -> None:
        """The real source document does mention suspending Sadara
        equity-loss recognition (verified directly against the source
        file) -- but nothing in this bridge case's own extraction_fn
        ever references it, and no recorded claim mentions it. Context
        that EXISTS in a source is not the same as context that is
        actually linked and displayed; this test confirms the two are
        not being conflated."""
        fact = self.bundle["document_derived_facts"].for_observation_id(self.candidate.current_state.observation_id)
        for claim_id in (fact.grounding_claim_id, *fact.attribution_claim_ids):
            self.assertNotIn("Sadara", self.bundle["claims"].get(claim_id).claim_text)
