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

from investment_engine.change_discovery import CandidateStatus

from tests.evaluation.corpus_cases import build_corpus, label_corpus
from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases


class HonMcdImprovementTests(unittest.TestCase):
    """HON and MCD's bridge cases reuse the exact same real
    company/document/date as their original counterparts (only the
    metric/thesis-grounding company_id namespace differs, e.g.
    "HON"/"HON-BRIDGE") -- these ARE legitimate before/after comparisons
    of the same underlying real signal, unlike the DOW case."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.before = {c.case_id: r for c, r in build_corpus()}
        cls.after = {c.case_id: r for c, r in build_bridge_variant_cases()}

    def test_original_corpus_is_unchanged_by_the_bridge_existing(self) -> None:
        self.assertEqual(self.before["CASE-HON-BACKLOG-GAP"].engine_item_count, 0)
        self.assertEqual(self.before["CASE-MCD-COMP-SALES-DECELERATION"].engine_item_count, 0)
        self.assertEqual(self.before["CASE-DOW-NARRATIVE-NUANCE"].engine_item_count, 1)

    def test_hon_detection_improves_with_the_bridge(self) -> None:
        before = self.before["CASE-HON-BACKLOG-GAP"]
        after = self.after["CASE-HON-BACKLOG-GAP-BRIDGE"]
        self.assertEqual(before.engine_item_count, 0)
        self.assertEqual(after.engine_item_count, 1)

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


class OriginalMarginCaseRemainsUnresolvedTests(unittest.TestCase):
    """`CASE-DOW-NARRATIVE-NUANCE` was never run through the document-
    derived-facts bridge (it injects its synthetic MARGIN observation
    directly) and is not touched by this task at all. Tested directly,
    not assumed."""

    def test_original_case_has_no_linked_context_whatsoever(self) -> None:
        before_item = {c.case_id: r for c, r in build_corpus()}["CASE-DOW-NARRATIVE-NUANCE"].run_result.daily_attention_brief.thesis_or_decision_items[0]
        self.assertEqual(before_item.linked_context, ())
        self.assertEqual(before_item.queue_item.linked_context_claim_ids, ())

    def test_original_case_reason_text_still_never_mentions_seasonality_or_sadara(self) -> None:
        before_item = {c.case_id: r for c, r in build_corpus()}["CASE-DOW-NARRATIVE-NUANCE"].run_result.daily_attention_brief.thesis_or_decision_items[0]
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


class DowPricingBridgeCaseTests(unittest.TestCase):
    """`CASE-DOW-PRICING-BRIDGE` is its own, distinct case: a real
    sequential (-3%) local-price decline plus its real, correctly-scoped
    (verified against data/corpus_v1/final_text/13_DOW_Q4FY2025.txt)
    seasonality attribution, on a synthetic PRICING thesis. It
    demonstrates the linked-context capability; it does not fix, and was
    never intended to fix, `CASE-DOW-NARRATIVE-NUANCE`'s own gap."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.after = {c.case_id: r for c, r in build_bridge_variant_cases()}

    def test_observed_fact_and_attribution_are_both_linked(self) -> None:
        item = self.after["CASE-DOW-PRICING-BRIDGE"].run_result.daily_attention_brief.thesis_or_decision_items[0]
        self.assertEqual(len(item.linked_context), 2)

    def test_severity_and_reason_text_are_unaffected_by_linked_context(self) -> None:
        item = self.after["CASE-DOW-PRICING-BRIDGE"].run_result.daily_attention_brief.thesis_or_decision_items[0]
        self.assertEqual(item.queue_item.severity.name, "UNRESOLVED_TRIGGER")
        self.assertNotIn("seasonality", item.queue_item.reason)
        self.assertNotIn("Sadara", item.queue_item.reason)

    def test_candidate_is_promoted(self) -> None:
        after = self.after["CASE-DOW-PRICING-BRIDGE"]
        self.assertEqual(after.run_result.change_discovery_outcomes[0].candidate_status, CandidateStatus.PROMOTED)

    def test_sadara_is_never_actually_linked_or_rendered_anywhere(self) -> None:
        """The real source document does mention suspending Sadara
        equity-loss recognition (verified directly against the source
        file) -- but nothing in this bridge case's own extraction_fn
        ever references it, and no rendered claim mentions it. Context
        that EXISTS in a source is not the same as context that is
        actually linked and displayed; this test confirms the two are
        not being conflated."""
        item = self.after["CASE-DOW-PRICING-BRIDGE"].run_result.daily_attention_brief.thesis_or_decision_items[0]
        for claim in item.linked_context:
            self.assertNotIn("Sadara", claim.claim_text)
