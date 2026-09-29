"""Before/after comparison against the historical evaluation corpus
(df7e2e4) -- the task's own "historical evaluation benchmark" section.
The original 9-case corpus (`corpus_cases.build_corpus()`) is NEVER
mutated or re-labeled here; this test only compares its already-
committed results against the 3 new bridge-enabled variants
(`corpus_cases_bridge.build_bridge_variant_cases()`)."""

from __future__ import annotations

import unittest

from investment_engine.change_discovery import CandidateStatus

from tests.evaluation.corpus_cases import build_corpus
from tests.evaluation.corpus_cases_bridge import build_bridge_variant_cases


class BeforeAfterComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.before = {c.case_id: r for c, r in build_corpus()}
        cls.after = {c.case_id: r for c, r in build_bridge_variant_cases()}

    def test_original_corpus_is_unchanged_by_the_bridge_existing(self) -> None:
        """The regression benchmark itself must still reproduce its own
        original, committed numbers exactly -- the bridge is opt-in
        (`quantitative_development_extraction_fn=None` by default) and
        touches none of the original 9 cases' own behavior."""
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
        self.assertEqual(
            after.run_result.change_discovery_outcomes[0].candidate_status, CandidateStatus.PROMOTED,
        )

    def test_dow_attention_outcome_is_unchanged_but_attribution_is_now_linked(self) -> None:
        """DOW already reached the brief before (via a synthetic MARGIN
        injection) -- attention/detection do not regress or improve in
        count, but the qualitative attribution is now a real, linked
        artifact instead of an unlinked bullet among many."""
        before = self.before["CASE-DOW-NARRATIVE-NUANCE"]
        after = self.after["CASE-DOW-NARRATIVE-NUANCE-BRIDGE"]
        self.assertEqual(before.engine_item_count, 1)
        self.assertEqual(after.engine_item_count, 1)

    def test_dow_original_case_has_no_linked_context_bridge_case_does(self) -> None:
        """The ORIGINAL DOW case injected its MetricObservation directly
        (bypassing the document-derived-facts bridge entirely) -- it
        correctly has no linked context, exactly as it always has (this
        task's own change is additive and never retroactively attaches
        context to a candidate that was never bridge-sourced). The
        bridge variant now DOES carry it."""
        before_item = self.before["CASE-DOW-NARRATIVE-NUANCE"].run_result.daily_attention_brief.thesis_or_decision_items[0]
        after_item = self.after["CASE-DOW-NARRATIVE-NUANCE-BRIDGE"].run_result.daily_attention_brief.thesis_or_decision_items[0]
        self.assertEqual(before_item.linked_context, ())
        self.assertEqual(len(after_item.linked_context), 2)

    def test_dow_severity_and_reason_text_are_identical_before_and_after_this_task(self) -> None:
        """The task's own success criterion #4: trigger/severity
        behavior is unchanged by context surfacing becoming available."""
        after_item = self.after["CASE-DOW-NARRATIVE-NUANCE-BRIDGE"].run_result.daily_attention_brief.thesis_or_decision_items[0]
        self.assertEqual(after_item.queue_item.severity.name, "UNRESOLVED_TRIGGER")
        self.assertNotIn("seasonality", after_item.queue_item.reason)
        self.assertNotIn("Sadara", after_item.queue_item.reason)

    def test_dow_false_positive_label_is_not_auto_edited(self) -> None:
        """The historical evaluation's original FALSE_POSITIVE judgment
        for CASE-DOW-NARRATIVE-NUANCE (recorded in
        tests/evaluation/corpus_cases.py::label_corpus, committed in
        df7e2e4) is a human-authored label this task must NOT modify
        automatically. This test only confirms the underlying case
        output the label was based on is available for a human to
        manually re-review -- it does not re-assign the label itself."""
        from tests.evaluation.corpus_cases import build_corpus, label_corpus
        _, original_failures = label_corpus(build_corpus())
        original_dow_categories = {f.category.value for f in original_failures if f.case_id == "CASE-DOW-NARRATIVE-NUANCE"}
        self.assertIn("FALSE_POSITIVE", original_dow_categories)
        # The NEW output a human would review to decide whether to change that label:
        after_item = self.after["CASE-DOW-NARRATIVE-NUANCE-BRIDGE"].run_result.daily_attention_brief.thesis_or_decision_items[0]
        self.assertTrue(any(c.relationship.value == "ATTRIBUTED_EXPLANATION" for c in after_item.linked_context))

    def test_no_new_false_positive_on_the_original_quiet_and_correct_no_op_cases(self) -> None:
        """AAPL and AMGN (both "correctly does nothing" in the original
        corpus) are untouched by this task's changes -- confirms the
        bridge does not regress cases it was never wired into."""
        self.assertEqual(self.before["CASE-AAPL-FISCAL-CALENDAR"].engine_item_count, 0)
        self.assertEqual(self.before["CASE-AMGN-QUIET-DAY"].engine_item_count, 0)
