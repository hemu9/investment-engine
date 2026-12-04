"""`attention_queue()` -- purely derived, never persisted, per
docs/ENGINE_SPEC.md §82.9. Critical distinction under test throughout:
HISTORICAL Thesis Watch records never change; only this module's own
CURRENT reading of their significance does."""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.change_discovery import ChangeFamily
from investment_engine.forecasts import EventResolutionStatus, ExpectedEventResolution
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis_watch import AttentionSeverity, ThesisWatchSignalType, attention_queue
from investment_engine.thesis_watch.attention_queue import AttentionQueueItem
from tests.thesis_watch.attention_queue_fixtures import (
    add_fact_claim,
    build_grounded_thesis_version,
    build_next_thesis_version,
    build_ungrounded_thesis_version,
    make_change_candidate,
    make_decision_counterfactual,
    make_expected_event,
    make_human_decision,
    new_attention_queue_bundle,
    record_resolution,
    utc,
)


def _queue(bundle, *, as_of, company_id=None, mode=AsOfMode.RESEARCH):
    return attention_queue(
        as_of=as_of, company_id=company_id, mode=mode,
        thesis_versions=bundle["thesis_versions"], thesis_watch_evaluations=bundle["thesis_watch_evaluations"],
        human_decisions=bundle["human_decisions"], decision_thesis_contexts=bundle["decision_thesis_contexts"],
        resolutions=bundle["resolutions"], original_expected_event_ids=bundle["original_event_ids"],
    )


class Case1FalsifierDecisionLinkedTests(unittest.TestCase):
    """Decision linkage is real, structural metadata -- correctly computed
    -- but per the approved methodology
    (docs/METHOD_CHANGE_RFC_ATTENTION_RESEARCH_QUEUE_SURFACING.md) it is
    never a sort input. Ordering is recency-only, so a more recent,
    undecided item legitimately outranks an older, decision-linked one."""

    def test_decision_linkage_is_metadata_only_never_a_ranking_input(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis, candidate = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 2, 1))

        # An unrelated, undecided thesis with its own, chronologically LATER trigger, no decision.
        thesis2 = build_ungrounded_thesis_version(bundle, "TV-2", company_id="COMPANY-2", security_id="SEC-2", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-2", scenario_set_id=thesis2.scenario_set_id, company_id="COMPANY-2", security_id="SEC-2", as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Confirmed.", company_id="COMPANY-2", security_id="SEC-2", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-2", expected_event_id="EVT-2", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-2",), company_id="COMPANY-2", security_id="SEC-2", as_of=utc(2025, 6, 6))

        # The decision-linked candidate's own promoted evaluation -- recorded EARLIER than the noise above.
        new_candidate = make_change_candidate(bundle, "CAND-NEW", metric_id="ORDERS", evaluation_as_of=utc(2025, 6, 1))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            new_candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 6, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 6, 2),
        )

        items = _queue(bundle, as_of=utc(2025, 6, 8))
        self.assertGreaterEqual(len(items), 2)
        by_company = {i.company_id: i for i in items}
        self.assertTrue(by_company["COMPANY-1"].decision_linked)
        self.assertFalse(by_company["COMPANY-2"].decision_linked)
        # Recency, not decision linkage, governs order: COMPANY-2's later evaluation comes first.
        self.assertEqual(items[0].company_id, "COMPANY-2")


class Case2NoiseTests(unittest.TestCase):
    """A ChangeCandidate not tied to any live thesis/decision carries no
    approved review trigger and produces no queue item at all."""

    def test_candidate_with_no_thesis_at_all_produces_no_item(self) -> None:
        bundle = new_attention_queue_bundle()
        candidate = make_change_candidate(bundle, "CAND-1", metric_id="ORDERS", evaluation_as_of=utc(2025, 1, 1))
        # No thesis exists at all for COMPANY-1 -- select_current_thesis_heads returns zero heads.
        evaluations = bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 2),
        )
        self.assertEqual(evaluations, ())

        items = _queue(bundle, as_of=utc(2025, 1, 3))
        self.assertEqual(items, ())

    def test_no_trigger_evaluation_produces_no_item(self) -> None:
        from investment_engine.change_discovery import ChangeFamily
        bundle = new_attention_queue_bundle()
        thesis, grounding = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        unrelated_candidate = make_change_candidate(
            bundle, "CAND-UNRELATED", metric_id="MARGIN", change_family=ChangeFamily.MARGIN, evaluation_as_of=utc(2025, 2, 1),
        )
        bundle["promotion_integration"].evaluate_promoted_candidate(
            unrelated_candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2),
        )
        items = _queue(bundle, as_of=utc(2025, 2, 3))
        self.assertEqual(items, ())


class Case3ExpectedEventAmbiguityTests(unittest.TestCase):
    """An ExpectedEvent triggered review at T1, then competing resolution
    evidence makes its current state AMBIGUOUS at T2. Historical trigger
    remains intact; current queue surfaces the ambiguity, not the stale
    T1 conclusion."""

    def test_ambiguity_supersedes_the_stale_occurred_reading(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        original_outcome = record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))
        original_evaluation = original_outcome.thesis_watch_evaluations[0]

        # T1 queue: unambiguous, unresolved trigger.
        items_t1 = _queue(bundle, as_of=utc(2025, 6, 6, 12))
        self.assertEqual(items_t1[0].severity, AttentionSeverity.UNRESOLVED_TRIGGER)

        # T2: competing evidence emerges.
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 7))
        record_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 6, 7))

        items_t2 = _queue(bundle, as_of=utc(2025, 6, 8))
        self.assertEqual(len(items_t2), 1)
        self.assertEqual(items_t2[0].severity, AttentionSeverity.AMBIGUOUS_EVIDENCE)
        self.assertIn("contested", items_t2[0].reason)

        # The ORIGINAL ThesisWatchEvaluation record is untouched -- still says TRIGGER_REEVALUATION/OCCURRED historically.
        stored = bundle["thesis_watch_evaluations"].get(original_evaluation.thesis_watch_evaluation_id)
        self.assertEqual(stored, original_evaluation)

        # Historical replay at T1 (before RES-2 existed) still shows the unambiguous state.
        items_replay_t1 = _queue(bundle, as_of=utc(2025, 6, 6, 12))
        self.assertEqual(items_replay_t1[0].severity, AttentionSeverity.UNRESOLVED_TRIGGER)


class Case3bConvergenceClosesAmbiguityTests(unittest.TestCase):
    """A later resolution whose own `supersedes_resolution_ids` cites
    both competing heads at once converges the lineage back to one
    authoritative state. No closure logic specific to Attention Queue
    was added for this -- it falls out automatically from this module's
    own pre-existing fresh re-read of `effective_resolution()`."""

    def test_ambiguity_disappears_from_the_current_queue_after_convergence(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 7))
        record_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 6, 7))

        items_t2 = _queue(bundle, as_of=utc(2025, 6, 8))
        self.assertEqual(items_t2[0].severity, AttentionSeverity.AMBIGUOUS_EVIDENCE)

        claim3 = add_fact_claim(bundle, "CLAIM-3", "DOC-3", "Independent audit confirms occurrence; the denial was stale.", publicly_available_at=utc(2025, 8, 1))
        record_resolution(
            bundle, "RES-3", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED,
            evidence_claim_ids=("CLAIM-3",), supersedes_resolution_ids=("RES-1", "RES-2"), as_of=utc(2025, 8, 2),
        )

        items_t3 = _queue(bundle, as_of=utc(2025, 8, 3))
        # Two items, not one: the convergence resolution (RES-3) is a genuinely new effective
        # resolution and so gets its own resolved-event signal ("RES-3-EVENT"), independent of the
        # original "RES-1-EVENT" signal -- ThesisWatchResolutionIntegration's own pre-existing,
        # unchanged idempotency rule (module docstring: "a genuinely new effective resolution... has
        # its own resolution id and therefore its own... Thesis Watch signal_id"), not something this
        # task's convergence fix introduces. What matters here: NEITHER item is AMBIGUOUS_EVIDENCE.
        self.assertEqual(len(items_t3), 2)
        self.assertTrue(all(item.severity is AttentionSeverity.UNRESOLVED_TRIGGER for item in items_t3))

        # Historical replay before the convergence still shows AMBIGUOUS_EVIDENCE -- never rewritten.
        items_replay = _queue(bundle, as_of=utc(2025, 6, 8))
        self.assertEqual(items_replay[0].severity, AttentionSeverity.AMBIGUOUS_EVIDENCE)


class Case4AlreadyIncorporatedTests(unittest.TestCase):
    """A trigger produced a later ThesisVersion. The old issue is
    recognized as SUPERSEDED -- a structural currency fact, never a claim
    that it was reviewed or resolved, and never a claim of lower
    importance than the other three (unranked) categories."""

    def test_superseded_thesis_versions_own_trigger_is_marked_superseded(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis_v1, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11),
        )
        items_before = _queue(bundle, as_of=utc(2025, 1, 12))
        self.assertEqual(items_before[0].severity, AttentionSeverity.UNRESOLVED_TRIGGER)

        # A newer version of the SAME thesis lineage now exists.
        build_next_thesis_version(bundle, "TV-2", previous_thesis=thesis_v1, as_of=utc(2025, 3, 1))

        items_after = _queue(bundle, as_of=utc(2025, 3, 2))
        self.assertEqual(len(items_after), 1)
        self.assertEqual(items_after[0].severity, AttentionSeverity.SUPERSEDED)
        self.assertIn("newer ThesisVersion", items_after[0].reason)
        self.assertIn("TV-1", items_after[0].superseded_thesis_version_ids)


class Case5DecisionLinkageTests(unittest.TestCase):
    def test_decision_relationship_is_surfaced_without_a_recommendation(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))
        decision = make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 2, 1))

        items = _queue(bundle, as_of=utc(2025, 6, 7))
        self.assertEqual(items[0].linked_decision_ids, ("D-1",))
        field_names = {f.name for f in dataclasses.fields(AttentionQueueItem)}
        for forbidden in ("buy", "sell", "size", "quantity", "action", "recommendation"):
            self.assertFalse(any(forbidden in name for name in field_names), field_names)


class DecisionLinkagePointInTimeTests(unittest.TestCase):
    def test_a_decision_and_its_context_are_linked_only_once_each_was_recorded(self) -> None:
        # OPERATIONAL_REPLAY semantics: a HumanDecision and its DecisionThesisContext are this system's own records,
        # so each is linked only from its own recorded_at on. The decision and its context are recorded at different
        # times, and each filter is checked on its own.
        from investment_engine.decision.decision_thesis_context import DecisionThesisContext
        from investment_engine.thesis_watch.attention_queue import decision_linkage_for_thesis_version

        bundle = new_attention_queue_bundle()
        build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 2, 1))
        context_at = utc(2025, 3, 1)
        bundle["decision_thesis_contexts"].add(DecisionThesisContext(
            context_id="CTX-1", decision_id="D-1", run_id="fixture-run", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1", variant_perception_assessment_id=None, expectations_map_id=None,
            as_of_time=context_at, detected_at=context_at, ingested_at=context_at, recorded_at=context_at,
        ))

        def linkage(as_of):
            return decision_linkage_for_thesis_version(
                "TV-1", "COMPANY-1", human_decisions=bundle["human_decisions"],
                decision_thesis_contexts=bundle["decision_thesis_contexts"], as_of=as_of,
            )

        self.assertEqual(linkage(utc(2025, 1, 20)), ((), ()))
        self.assertEqual(linkage(utc(2025, 2, 15)), (("D-1",), ()))
        self.assertEqual(linkage(utc(2025, 3, 2)), (("D-1",), ("CTX-1",)))


class Case6GroupingTests(unittest.TestCase):
    """Several linked artifacts representing the same underlying change
    are grouped/deduplicated transparently."""

    def test_forked_lineage_evaluations_from_one_signal_are_grouped_into_one_item(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis_v1, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        fork_a = build_next_thesis_version(bundle, "TV-2A", previous_thesis=thesis_v1, as_of=utc(2025, 2, 1))
        fork_b = build_next_thesis_version(bundle, "TV-2B", previous_thesis=thesis_v1, as_of=utc(2025, 2, 1))

        new_candidate = make_change_candidate(bundle, "CAND-NEW", metric_id="ORDERS", evaluation_as_of=utc(2025, 3, 1))
        evaluations = bundle["promotion_integration"].evaluate_promoted_candidate(
            new_candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 3, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 3, 2),
        )
        self.assertEqual(len(evaluations), 2)  # two independent forked heads

        items = _queue(bundle, as_of=utc(2025, 3, 3))
        self.assertEqual(len(items), 1)
        self.assertEqual(set(items[0].affected_thesis_version_ids), {"TV-2A", "TV-2B"})
        self.assertEqual(len(items[0].thesis_watch_evaluation_ids), 2)

    def test_unrelated_evidence_about_the_same_company_is_not_merged(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11),
        )
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        items = _queue(bundle, as_of=utc(2025, 6, 7))
        self.assertEqual(len(items), 2)
        signal_types = {i.signal_type for i in items}
        self.assertEqual(signal_types, {ThesisWatchSignalType.CHANGE_CANDIDATE, ThesisWatchSignalType.EXPECTED_EVENT})


class Case7HistoricalReplayTests(unittest.TestCase):
    def test_replay_at_t1_excludes_evidence_from_t2(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))

        items_before = _queue(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(items_before, ())

        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        items_after = _queue(bundle, as_of=utc(2025, 6, 7))
        self.assertEqual(len(items_after), 1)
        # Replay strictly before the resolution existed still shows nothing.
        items_replay_before = _queue(bundle, as_of=utc(2025, 6, 5, 12))
        self.assertEqual(items_replay_before, ())


class DeterministicOrderingTests(unittest.TestCase):
    def test_ordering_is_stable_across_repeated_calls(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis1, candidate1 = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        thesis2, candidate2 = build_grounded_thesis_version(bundle, "TV-2", grounding_metric_id="MARGIN", company_id="COMPANY-2", security_id="SEC-2", as_of=utc(2025, 1, 10))
        bundle["promotion_integration"].evaluate_promoted_candidate(candidate1, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11))
        bundle["promotion_integration"].evaluate_promoted_candidate(candidate2, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11))

        first = _queue(bundle, as_of=utc(2025, 1, 12))
        second = _queue(bundle, as_of=utc(2025, 1, 12))
        self.assertEqual(first, second)

    def test_no_numeric_score_field_exists(self) -> None:
        field_names = {f.name for f in dataclasses.fields(AttentionQueueItem)}
        for forbidden in ("score", "rank", "priority_value", "weight"):
            self.assertFalse(any(forbidden in name for name in field_names), field_names)


class UnrelatedCompanyIsolationTests(unittest.TestCase):
    def test_company_filter_excludes_other_companies(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis1, candidate1 = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        thesis2, candidate2 = build_grounded_thesis_version(bundle, "TV-2", grounding_metric_id="MARGIN", company_id="COMPANY-2", security_id="SEC-2", as_of=utc(2025, 1, 10))
        bundle["promotion_integration"].evaluate_promoted_candidate(candidate1, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11))
        bundle["promotion_integration"].evaluate_promoted_candidate(candidate2, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11))

        items = _queue(bundle, as_of=utc(2025, 1, 12), company_id="COMPANY-1")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].company_id, "COMPANY-1")


class DecisionCounterfactualTraversalStillWorksTests(unittest.TestCase):
    """This module never touches DecisionCounterfactual/HumanDecision --
    confirmed by direct source inspection, and that existing traversal
    keeps working unaffected."""

    def test_no_mutation_of_source_artifacts(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        before_thesis = dataclasses.replace(thesis)
        evaluations = bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11),
        )
        before_evaluation = dataclasses.replace(evaluations[0])

        _queue(bundle, as_of=utc(2025, 1, 12))

        self.assertEqual(bundle["thesis_versions"].get("TV-1"), before_thesis)
        self.assertEqual(bundle["thesis_watch_evaluations"].get(evaluations[0].thesis_watch_evaluation_id), before_evaluation)

    def test_no_human_decision_mutation_helper_exists(self) -> None:
        # NOTE: `import investment_engine.thesis_watch.attention_queue as module`
        # is unsafe here -- the submodule and the `attention_queue` FUNCTION
        # share one name, and `thesis_watch/__init__.py`'s own
        # `from .attention_queue import attention_queue` rebinds the
        # package attribute to the function (a well-known Python
        # submodule/attribute name-collision gotcha), so `import a.b.c as x`
        # (equivalent to `import a.b.c; x = a.b.c`, an ATTRIBUTE chain)
        # can resolve to the function instead of the module.
        # `importlib.import_module` looks up `sys.modules` by full dotted
        # name directly and is immune to this.
        import importlib
        module = importlib.import_module("investment_engine.thesis_watch.attention_queue")
        with open(module.__file__) as f:
            source = f.read()
        self.assertNotIn("HumanDecision(", source)
        self.assertNotIn("PortfolioSnapshot", source)
        self.assertNotIn("def add(", source)  # no repository/persistence anywhere in this module


class NoPersistedSchemaTests(unittest.TestCase):
    """Confirms this module introduces no repository at all -- the
    architectural constraint (docs/ENGINE_SPEC.md §82.9) this whole
    module exists to respect."""

    def test_module_defines_no_repository_class(self) -> None:
        import importlib
        module = importlib.import_module("investment_engine.thesis_watch.attention_queue")
        locally_defined = [
            name for name, value in vars(module).items()
            if isinstance(value, type) and getattr(value, "__module__", None) == module.__name__
        ]
        for name in locally_defined:
            self.assertNotIn("Repository", name)
        # Only AttentionSeverity/AttentionQueueItem are defined here -- everything
        # else (repositories, evaluation types) is imported for type-hinting only.
        self.assertEqual(set(locally_defined), {"AttentionSeverity", "AttentionQueueItem"})


class PointInTimeModeTests(unittest.TestCase):
    """Correctness fix: the company/version pre-filter previously hardcoded
    `tv.recorded_at <= as_of` regardless of `mode`. Constructs a successor
    ThesisVersion that is publicly knowable (`as_of_time`) well before this
    engine actually recorded it (`recorded_at`), and proves the pre-filter
    now produces a DIFFERENT read of whether the original version is
    SUPERSEDED under each mode -- exactly the divergence the old,
    mode-blind `recorded_at`-only filter could never express."""

    def test_research_mode_uses_as_of_time_operational_replay_uses_recorded_at(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis1, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11),
        )

        # A successor version, built normally, then overwritten in the repository with a
        # divergent as_of_time/recorded_at -- publicly knowable by 2025-03-01, but this engine
        # did not actually record it until 2025-06-01 (a legitimate backfill, per
        # docs/data_model.md's own "later-recorded is not a defect" convention). Only
        # dataclasses.replace + the repository's own in-memory _by_id dict are touched -- no
        # public API exists to construct this state directly, since add() always stamps
        # as_of_time == recorded_at from the fixture's single `as_of` argument.
        tv2 = build_next_thesis_version(bundle, "TV-2", previous_thesis=thesis1, as_of=utc(2025, 3, 1))
        bundle["thesis_versions"]._by_id["TV-2"] = dataclasses.replace(
            tv2, as_of_time=utc(2025, 3, 1), recorded_at=utc(2025, 6, 1),
        )

        query_time = utc(2025, 4, 1)  # after TV-2's as_of_time, before its recorded_at

        items_research = _queue(bundle, as_of=query_time, mode=AsOfMode.RESEARCH)
        self.assertEqual(len(items_research), 1)
        self.assertEqual(items_research[0].severity, AttentionSeverity.SUPERSEDED)

        items_replay = _queue(bundle, as_of=query_time, mode=AsOfMode.OPERATIONAL_REPLAY)
        self.assertEqual(len(items_replay), 1)
        self.assertEqual(items_replay[0].severity, AttentionSeverity.UNRESOLVED_TRIGGER)


class MultiCategoryGroupingTests(unittest.TestCase):
    """Correctness fix: the representative-selection block used to collapse
    one (signal_type, signal_id) group into a SINGLE severity, even when
    two simultaneous current ThesisVersion heads -- a documented, legitimate
    state (select_current_thesis_heads explicitly returns "0, 1, or N"
    heads) -- produced genuinely different ThesisWatchOutcomes for the same
    signal. On a recorded_at tie, the surviving severity depended on
    repository insertion order. The grouping key is now
    (signal_type, signal_id, severity): a signal may legitimately appear in
    more than one section at once, never arbitrated by a category-
    precedence rule."""

    def test_two_simultaneous_live_heads_with_different_severities_produce_two_items(self) -> None:
        bundle = new_attention_queue_bundle()
        build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        build_ungrounded_thesis_version(bundle, "TV-2", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 10))

        candidate = make_change_candidate(bundle, "CAND-NEW", metric_id="ORDERS", evaluation_as_of=utc(2025, 2, 1))
        evaluations = bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2),
        )
        self.assertEqual(len(evaluations), 2)  # both TV-1 (grounded) and TV-2 (ungrounded) are current heads

        items = _queue(bundle, as_of=utc(2025, 2, 3))
        self.assertEqual(len(items), 2)
        by_severity = {i.severity: i for i in items}
        self.assertEqual(set(by_severity), {AttentionSeverity.UNRESOLVED_TRIGGER, AttentionSeverity.UNKNOWN_RELEVANCE})
        self.assertEqual(by_severity[AttentionSeverity.UNRESOLVED_TRIGGER].affected_thesis_version_ids, ("TV-1",))
        self.assertEqual(by_severity[AttentionSeverity.UNKNOWN_RELEVANCE].affected_thesis_version_ids, ("TV-2",))
        # Same underlying signal (one ChangeCandidate) legitimately appears in both items.
        self.assertEqual(by_severity[AttentionSeverity.UNRESOLVED_TRIGGER].signal_id, by_severity[AttentionSeverity.UNKNOWN_RELEVANCE].signal_id)

    def test_a_live_item_and_a_superseded_item_for_the_same_signal_coexist(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis1, _ = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        build_ungrounded_thesis_version(bundle, "TV-2", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 10))

        candidate = make_change_candidate(bundle, "CAND-NEW", metric_id="ORDERS", evaluation_as_of=utc(2025, 2, 1))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2),
        )
        # TV-1's own lineage moves on -- TV-1 is no longer a current head (TV-2 is a fully
        # independent root thesis for the same company/security and is entirely unaffected).
        build_next_thesis_version(bundle, "TV-1B", previous_thesis=thesis1, as_of=utc(2025, 3, 1))

        items = _queue(bundle, as_of=utc(2025, 3, 2))
        self.assertEqual(len(items), 2)
        by_severity = {i.severity: i for i in items}
        self.assertEqual(set(by_severity), {AttentionSeverity.SUPERSEDED, AttentionSeverity.UNKNOWN_RELEVANCE})
        self.assertEqual(by_severity[AttentionSeverity.SUPERSEDED].affected_thesis_version_ids, ("TV-1",))
        self.assertEqual(by_severity[AttentionSeverity.SUPERSEDED].superseded_thesis_version_ids, ("TV-1",))
        # The live item carries no superseded ids of its own -- that information now lives
        # entirely on the separate SUPERSEDED item for this same signal.
        self.assertEqual(by_severity[AttentionSeverity.UNKNOWN_RELEVANCE].superseded_thesis_version_ids, ())

    def test_recorded_at_tie_is_broken_by_stable_id_not_insertion_order(self) -> None:
        # Two independent grounded heads for the SAME company/security, both matching a single
        # new candidate -- one by exact METRIC_MATCH (TV-1), one by GROUNDING_FAMILY_MATCH (TV-2,
        # grounded to a different metric in the same ChangeFamily). This is a genuine, homogeneous
        # (signal_type, signal_id, severity) group: both evaluations are UNRESOLVED_TRIGGER for the
        # SAME signal_id (the new candidate), recorded at the EXACT same instant (one
        # evaluate_promoted_candidate() call stamps both with the same recorded_at) -- a real
        # recorded_at tie within one group, exactly what the production representative tie-break
        # (evaluation.recorded_at, evaluation.thesis_watch_evaluation_id) exists to resolve.
        bundle = new_attention_queue_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 10),
        )
        build_grounded_thesis_version(
            bundle, "TV-2", grounding_metric_id="BACKLOG", grounding_change_family=ChangeFamily.ORDERS,
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 10),
        )
        new_candidate = make_change_candidate(bundle, "CAND-NEW", metric_id="ORDERS", change_family=ChangeFamily.ORDERS, evaluation_as_of=utc(2025, 2, 1))
        evaluations = bundle["promotion_integration"].evaluate_promoted_candidate(
            new_candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2),
        )
        eval_by_tv = {e.thesis_version_id: e for e in evaluations}
        self.assertEqual(eval_by_tv["TV-1"].recorded_at, eval_by_tv["TV-2"].recorded_at)  # the genuine tie
        self.assertEqual(eval_by_tv["TV-1"].thesis_watch_evaluation_id, "CAND-NEW-TW-TV-1")
        self.assertEqual(eval_by_tv["TV-2"].thesis_watch_evaluation_id, "CAND-NEW-TW-TV-2")
        self.assertNotEqual(eval_by_tv["TV-1"].reason_code, eval_by_tv["TV-2"].reason_code)  # genuinely different, not just differently-labeled

        items = _queue(bundle, as_of=utc(2025, 2, 3))
        self.assertEqual(len(items), 1)  # one homogeneous group, not two -- both landed in UNRESOLVED_TRIGGER
        self.assertEqual(items[0].severity, AttentionSeverity.UNRESOLVED_TRIGGER)
        self.assertEqual(set(items[0].thesis_watch_evaluation_ids), {"CAND-NEW-TW-TV-1", "CAND-NEW-TW-TV-2"})
        # On the recorded_at tie, "CAND-NEW-TW-TV-2" > "CAND-NEW-TW-TV-1" lexicographically, so the
        # max()-based tie-break picks TV-2 as the representative -- verified via its OWN, genuinely
        # different reason text, not merely "the same result on repeated calls" (which a
        # coincidentally-stable insertion order could also produce).
        self.assertEqual(items[0].reason, "A promoted ChangeCandidate matches this thesis's own causal-grounding change family.")

        # Reproducibility remains true too, but is not by itself proof of which tie-break rule fired.
        self.assertEqual(_queue(bundle, as_of=utc(2025, 2, 3)), items)

        # Opposite insertion order: swap TV-1/TV-2's own as_of_time so select_current_thesis_heads
        # (and therefore evaluate_promoted_candidate's own internal evaluation order) processes
        # TV-2 BEFORE TV-1 this time -- the reverse of the bundle above. The same representative
        # (TV-2, via its own distinct reason text) must still win: the tie-break is the
        # evaluation's own stable id, never incidental construction/iteration order.
        reordered = new_attention_queue_bundle()
        build_grounded_thesis_version(
            reordered, "TV-1", grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 12),
        )
        build_grounded_thesis_version(
            reordered, "TV-2", grounding_metric_id="BACKLOG", grounding_change_family=ChangeFamily.ORDERS,
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 10),
        )
        reordered_candidate = make_change_candidate(reordered, "CAND-NEW", metric_id="ORDERS", change_family=ChangeFamily.ORDERS, evaluation_as_of=utc(2025, 2, 1))
        reordered_evaluations = reordered["promotion_integration"].evaluate_promoted_candidate(
            reordered_candidate, change_candidates=reordered["change_candidates"], as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2),
        )
        self.assertEqual([e.thesis_version_id for e in reordered_evaluations], ["TV-2", "TV-1"])  # confirms the order is genuinely reversed

        reordered_items = _queue(reordered, as_of=utc(2025, 2, 3))
        self.assertEqual(len(reordered_items), 1)
        self.assertEqual(reordered_items[0].reason, items[0].reason)  # identical representative despite reversed insertion order

    def test_same_severity_multiple_evaluations_still_collapse_into_one_item(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis1, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        fork_a = build_next_thesis_version(bundle, "TV-2A", previous_thesis=thesis1, as_of=utc(2025, 2, 1))
        fork_b = build_next_thesis_version(bundle, "TV-2B", previous_thesis=thesis1, as_of=utc(2025, 2, 1))

        new_candidate = make_change_candidate(bundle, "CAND-NEW", metric_id="ORDERS", evaluation_as_of=utc(2025, 3, 1))
        evaluations = bundle["promotion_integration"].evaluate_promoted_candidate(
            new_candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 3, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 3, 2),
        )
        self.assertEqual(len(evaluations), 2)  # both forks are ungrounded -> both UNKNOWN_RELEVANCE

        items = _queue(bundle, as_of=utc(2025, 3, 3))
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].severity, AttentionSeverity.UNKNOWN_RELEVANCE)
        self.assertEqual(set(items[0].affected_thesis_version_ids), {"TV-2A", "TV-2B"})
        self.assertEqual(len(items[0].thesis_watch_evaluation_ids), 2)

    def test_per_category_item_retains_only_its_own_ids(self) -> None:
        bundle = new_attention_queue_bundle()
        build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        build_ungrounded_thesis_version(bundle, "TV-2", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 10))

        candidate = make_change_candidate(bundle, "CAND-NEW", metric_id="ORDERS", evaluation_as_of=utc(2025, 2, 1))
        evaluations = bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2),
        )
        eval_by_tv = {e.thesis_version_id: e for e in evaluations}

        items = _queue(bundle, as_of=utc(2025, 2, 3))
        by_severity = {i.severity: i for i in items}
        # Each item's own thesis_watch_evaluation_ids contains ONLY its own evaluation, never
        # leaking the other category's evaluation for the same underlying signal.
        self.assertEqual(
            by_severity[AttentionSeverity.UNRESOLVED_TRIGGER].thesis_watch_evaluation_ids,
            (eval_by_tv["TV-1"].thesis_watch_evaluation_id,),
        )
        self.assertEqual(
            by_severity[AttentionSeverity.UNKNOWN_RELEVANCE].thesis_watch_evaluation_ids,
            (eval_by_tv["TV-2"].thesis_watch_evaluation_id,),
        )

    def test_flat_queue_sort_key_breaks_a_same_signal_cross_category_tie_deterministically(self) -> None:
        # Step 2 fix: two DIFFERENT items (one per category) for the SAME (signal_type,
        # signal_id) now share an identical most_recent_change_at too (one
        # evaluate_promoted_candidate() call stamps both evaluations with the same recorded_at)
        # -- a genuine tie in attention_queue()'s own flat sort_key that (signal_type, signal_id)
        # alone can no longer break, since it is now identical for both items. The appended
        # thesis_watch_evaluation_ids tiebreak must still produce a deterministic order.
        bundle = new_attention_queue_bundle()
        build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        build_ungrounded_thesis_version(bundle, "TV-2", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 10))
        candidate = make_change_candidate(bundle, "CAND-NEW", metric_id="ORDERS", evaluation_as_of=utc(2025, 2, 1))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2),
        )

        items = _queue(bundle, as_of=utc(2025, 2, 3))
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].signal_id, items[1].signal_id)  # same underlying signal
        self.assertEqual(items[0].most_recent_change_at, items[1].most_recent_change_at)  # genuine tie
        self.assertNotEqual(items[0].severity, items[1].severity)  # never the tiebreak

        # ("CAND-NEW-TW-TV-1",) < ("CAND-NEW-TW-TV-2",) lexicographically -> UNRESOLVED_TRIGGER
        # (TV-1's evaluation) sorts first.
        self.assertEqual(items[0].thesis_watch_evaluation_ids, ("CAND-NEW-TW-TV-1",))
        self.assertEqual(items[0].severity, AttentionSeverity.UNRESOLVED_TRIGGER)
        self.assertEqual(items[1].thesis_watch_evaluation_ids, ("CAND-NEW-TW-TV-2",))
        self.assertEqual(items[1].severity, AttentionSeverity.UNKNOWN_RELEVANCE)

        # Deterministic and reproducible.
        self.assertEqual(_queue(bundle, as_of=utc(2025, 2, 3)), items)


class ModeAwareAmbiguousTimestampTests(unittest.TestCase):
    """Correctness fix (Finding 2): the AMBIGUOUS_EVIDENCE branch's own
    most_recent_change_at extension read every competing resolution's
    as_of_time unconditionally, even though effective_resolution(...,
    mode=mode) just above it is already mode-aware. Constructs competing
    resolutions whose as_of_time/recorded_at genuinely diverge and proves
    most_recent_change_at now reflects the correct timestamp under each
    mode."""

    def test_most_recent_change_at_uses_as_of_time_under_research_recorded_at_under_replay(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))
        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 7))
        # RES-2 is publicly knowable (as_of_time) well before this engine actually recorded it.
        # Added directly (not via the record_resolution fixture, which always sets
        # as_of_time == recorded_at): RES-2 makes the event AMBIGUOUS the moment it exists, so
        # the review service would never invoke Thesis Watch for it anyway (resolution_integration.py's
        # own AMBIGUOUS-suppresses-triggering rule) -- bypassing it here loses nothing.
        bundle["resolutions"].add(ExpectedEventResolution(
            resolution_id="RES-2", expected_event_id="EVT-1", supersedes_resolution_ids=(),
            run_id="fixture-run", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",),
            resolving_change_candidate_id=None, rationale="Fixture-generated rationale.",
            as_of_time=utc(2025, 6, 7), detected_at=utc(2025, 6, 7), ingested_at=utc(2025, 6, 7), recorded_at=utc(2025, 9, 1),
        ))

        query_time = utc(2025, 6, 8)  # after RES-2's as_of_time, before its recorded_at

        items_research = _queue(bundle, as_of=query_time, mode=AsOfMode.RESEARCH)
        self.assertEqual(items_research[0].severity, AttentionSeverity.AMBIGUOUS_EVIDENCE)
        self.assertEqual(items_research[0].most_recent_change_at, utc(2025, 6, 7))  # RES-2's as_of_time

        items_replay = _queue(bundle, as_of=query_time, mode=AsOfMode.OPERATIONAL_REPLAY)
        # Under OPERATIONAL_REPLAY, RES-2 is not yet recorded as of query_time, so the
        # evaluation's own effective_resolution() view is still just RES-1 alone -- UNRESOLVED_TRIGGER,
        # not yet ambiguous. This asserts the mode dependency is real, not merely cosmetic.
        self.assertEqual(items_replay[0].severity, AttentionSeverity.UNRESOLVED_TRIGGER)

        # Now query after RES-2's recorded_at too, so it IS visible under OPERATIONAL_REPLAY,
        # and confirm most_recent_change_at correctly uses recorded_at (not as_of_time) then.
        items_replay_later = _queue(bundle, as_of=utc(2025, 9, 2), mode=AsOfMode.OPERATIONAL_REPLAY)
        self.assertEqual(items_replay_later[0].severity, AttentionSeverity.AMBIGUOUS_EVIDENCE)
        self.assertEqual(items_replay_later[0].most_recent_change_at, utc(2025, 9, 1))  # RES-2's recorded_at


if __name__ == "__main__":
    unittest.main()
