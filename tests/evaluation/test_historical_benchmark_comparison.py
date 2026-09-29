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
directly rather than assuming it.

**Second correction (found by later review): the "Sadara" half of that
gap description names a claim -- that DOW's real Q4FY2025 release
discloses suspending Sadara equity-loss recognition -- that is itself a
confirmed factual error in `CASE-DOW-NARRATIVE-NUANCE`'s own
`expected_important_issue` text (the real disclosure exists, but in a
later document that case never references).** See
`corpus_cases.py`'s own audit note on that case for the full finding.
That error does not change what this file's own tests verify (the
original case still has zero linked context and an unmodified
FALSE_POSITIVE label; the bridge case still never links or renders
anything Sadara-related) -- see
`test_sadara_is_never_actually_linked_or_rendered_anywhere`, below, which
was itself corrected by the same review for making the same source-
verification error in its own docstring."""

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
        """Correction (found by review): this docstring previously claimed
        the real source document "does mention suspending Sadara
        equity-loss recognition... verified directly against the source
        file." That was checked against the wrong document and is false
        for the document this case actually uses. The document this case's
        own DOW-Q4FY2025-EARNINGS_RELEASE evidence is built from
        (data/corpus_v1/final_text/13_DOW_Q4FY2025.txt) mentions Sadara
        exactly once, describing an equity-loss IMPROVEMENT and recovery
        from a prior-quarter outage -- it does not mention suspending
        anything. The real "suspended Sadara equity loss recognition"
        disclosure exists, but in a different, later document
        (data/corpus_v1/final_text/14_DOW_Q1FY2026.txt, publicly available
        2026-04-23) that this case never references at all -- see
        `corpus_cases.py`'s own audit note on `CASE-DOW-NARRATIVE-NUANCE`
        for the full finding. What this test actually verifies, and the
        only claim it supports, is narrower and still correct: nothing in
        this bridge case's own extraction_fn references Sadara at all
        (it extracts only the local-price/seasonality sentence pair), and
        no claim this case's own run actually links or renders mentions
        Sadara either -- confirming this case's own output isn't
        accidentally picking up text its own extraction was never designed
        to touch, independent of what any source document does or doesn't
        say about Sadara."""
        item = self.after["CASE-DOW-PRICING-BRIDGE"].run_result.daily_attention_brief.thesis_or_decision_items[0]
        for claim in item.linked_context:
            self.assertNotIn("Sadara", claim.claim_text)
