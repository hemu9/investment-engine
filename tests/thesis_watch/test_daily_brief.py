"""`build_daily_attention_brief()` -- the production-facing entry point
composing `attention_queue()` into a four-section research agenda.
Purely derived, per docs/ENGINE_SPEC.md §82.9 -- same discipline as
`attention_queue()` itself."""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.change_discovery import ChangeFamily
from investment_engine.forecasts import EventResolutionStatus
from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis_watch import (
    AttentionSeverity,
    DailyAttentionBrief,
    OpenResearchItem,
    ThesisWatchSignalType,
    build_daily_attention_brief,
    render_daily_attention_brief,
)
from tests.thesis_watch.attention_queue_fixtures import (
    add_fact_claim,
    build_grounded_thesis_version,
    build_next_thesis_version,
    build_ungrounded_thesis_version,
    make_change_candidate,
    make_expected_event,
    make_human_decision,
    new_attention_queue_bundle,
    record_resolution,
    utc,
)


def _brief(bundle, *, as_of, company_id=None, mode=AsOfMode.RESEARCH, holdings_only=False, open_research_items=()):
    return build_daily_attention_brief(
        as_of=as_of, company_id=company_id, mode=mode,
        thesis_versions=bundle["thesis_versions"], thesis_watch_evaluations=bundle["thesis_watch_evaluations"],
        human_decisions=bundle["human_decisions"], decision_thesis_contexts=bundle["decision_thesis_contexts"],
        resolutions=bundle["resolutions"], original_expected_event_ids=bundle["original_event_ids"],
        variant_perception_assessments=bundle["variant_perception_assessments"],
        open_research_items=open_research_items, holdings_only=holdings_only,
        portfolio_snapshots=bundle.get("portfolio_snapshots"), positions=bundle.get("positions"),
    )


class Case1DecisionUnderThreatTests(unittest.TestCase):
    def test_decision_linked_trigger_surfaces_in_thesis_or_decision_section(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis, candidate = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 2, 1))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 3, 1), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 3, 1),
        )

        brief = _brief(bundle, as_of=utc(2025, 3, 2))
        self.assertEqual(len(brief.unresolved_trigger_items), 1)
        item = brief.unresolved_trigger_items[0]
        self.assertTrue(item.queue_item.decision_linked)
        self.assertEqual(item.queue_item.linked_decision_ids, ("D-1",))
        self.assertEqual(item.queue_item.affected_thesis_version_ids, ("TV-1",))
        self.assertEqual(item.next_step, "Review this signal against the current thesis version.")
        self.assertEqual(brief.ambiguous_evidence_items, ())
        self.assertEqual(brief.superseded_items, ())


class Case2AmbiguityTests(unittest.TestCase):
    def test_brief_differs_correctly_at_t1_and_t2(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))
        claim1 = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirms.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        brief_t1 = _brief(bundle, as_of=utc(2025, 6, 6, 12))
        self.assertEqual(len(brief_t1.unresolved_trigger_items), 1)
        self.assertEqual(brief_t1.ambiguous_evidence_items, ())

        claim2 = add_fact_claim(bundle, "CLAIM-2", "DOC-2", "Denies.", publicly_available_at=utc(2025, 6, 7))
        record_resolution(bundle, "RES-2", expected_event_id="EVT-1", result=EventResolutionStatus.FAILED_TO_OCCUR, evidence_claim_ids=("CLAIM-2",), as_of=utc(2025, 6, 7))

        brief_t2 = _brief(bundle, as_of=utc(2025, 6, 8))
        self.assertEqual(brief_t2.unresolved_trigger_items, ())
        self.assertEqual(len(brief_t2.ambiguous_evidence_items), 1)
        self.assertEqual(
            brief_t2.ambiguous_evidence_items[0].next_step,
            "Review the competing resolutions of this expected event before treating it as settled.",
        )

        # T1 replay is untouched by the later ambiguity.
        brief_replay_t1 = _brief(bundle, as_of=utc(2025, 6, 6, 12))
        self.assertEqual(len(brief_replay_t1.unresolved_trigger_items), 1)
        self.assertEqual(brief_replay_t1.ambiguous_evidence_items, ())


class Case3AlreadyAddressedTests(unittest.TestCase):
    def test_addressed_trigger_is_not_presented_as_unresolved(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis_v1, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11),
        )
        brief_before = _brief(bundle, as_of=utc(2025, 1, 12))
        self.assertEqual(len(brief_before.unresolved_trigger_items), 1)

        build_next_thesis_version(bundle, "TV-2", previous_thesis=thesis_v1, as_of=utc(2025, 3, 1))

        brief_after = _brief(bundle, as_of=utc(2025, 3, 2))
        self.assertEqual(brief_after.unresolved_trigger_items, ())
        self.assertEqual(len(brief_after.superseded_items), 1)
        self.assertIsNone(brief_after.superseded_items[0].next_step)


class Case4OpenResearchTests(unittest.TestCase):
    def test_open_research_item_appears_without_implying_a_thesis_trigger(self) -> None:
        bundle = new_attention_queue_bundle()
        research_item = OpenResearchItem(
            company_id="COMPANY-3", security_id="SEC-3", candidate="Is the backlog cancellable?",
            next_question="Does the contract language permit cancellation without penalty?",
            why_question_matters="If cancellable, the revenue-conversion assumption collapses.",
            evidence_needed="10-K contract language + call transcript.",
            research_cost="Low.", decision_impact="High.",
        )
        brief = _brief(bundle, as_of=utc(2025, 1, 1), open_research_items=(research_item,))
        self.assertEqual(brief.open_research_items, (research_item,))
        self.assertEqual(brief.unresolved_trigger_items, ())
        self.assertEqual(brief.ambiguous_evidence_items, ())
        self.assertEqual(brief.superseded_items, ())


class Case5GroupingTests(unittest.TestCase):
    def test_forked_lineage_grouping_survives_into_the_brief(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis_v1, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        build_next_thesis_version(bundle, "TV-2A", previous_thesis=thesis_v1, as_of=utc(2025, 2, 1))
        build_next_thesis_version(bundle, "TV-2B", previous_thesis=thesis_v1, as_of=utc(2025, 2, 1))
        new_candidate = make_change_candidate(bundle, "CAND-NEW", metric_id="ORDERS", evaluation_as_of=utc(2025, 3, 1))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            new_candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 3, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 3, 2),
        )

        brief = _brief(bundle, as_of=utc(2025, 3, 3))
        # TV-2A/TV-2B are both ungrounded (build_next_thesis_version's own "grounding is
        # irrelevant" fixture design), so this evaluates as UNKNOWN_RELEVANCE, not
        # UNRESOLVED_TRIGGER -- its own, now-distinct section under the four-section split.
        self.assertEqual(len(brief.unknown_relevance_items), 1)
        self.assertEqual(set(brief.unknown_relevance_items[0].queue_item.affected_thesis_version_ids), {"TV-2A", "TV-2B"})
        self.assertEqual(brief.unresolved_trigger_items, ())


class Case6NoiseTests(unittest.TestCase):
    def test_unrelated_noise_does_not_dominate_the_brief(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        unrelated_candidate = make_change_candidate(bundle, "CAND-UNRELATED", metric_id="MARGIN", change_family=ChangeFamily.MARGIN, evaluation_as_of=utc(2025, 2, 1))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            unrelated_candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2),
        )
        brief = _brief(bundle, as_of=utc(2025, 2, 3))
        self.assertEqual(brief.unresolved_trigger_items, ())
        self.assertEqual(brief.ambiguous_evidence_items, ())
        self.assertEqual(brief.superseded_items, ())


class Case7HistoricalReplayTests(unittest.TestCase):
    def test_replay_at_t1_excludes_t2_evidence(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis = build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, as_of=utc(2025, 1, 15), expected_date=utc(2025, 6, 1))

        brief_before = _brief(bundle, as_of=utc(2025, 2, 1))
        self.assertEqual(brief_before.unresolved_trigger_items, ())

        claim = add_fact_claim(bundle, "CLAIM-1", "DOC-1", "Confirmed.", publicly_available_at=utc(2025, 6, 5))
        record_resolution(bundle, "RES-1", expected_event_id="EVT-1", result=EventResolutionStatus.OCCURRED, evidence_claim_ids=("CLAIM-1",), as_of=utc(2025, 6, 6))

        brief_after = _brief(bundle, as_of=utc(2025, 6, 7))
        self.assertEqual(len(brief_after.unresolved_trigger_items), 1)

        brief_replay_before = _brief(bundle, as_of=utc(2025, 6, 5, 12))
        self.assertEqual(brief_replay_before.unresolved_trigger_items, ())


class DeterministicOrderingTests(unittest.TestCase):
    def test_repeated_calls_produce_identical_output(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11),
        )
        first = _brief(bundle, as_of=utc(2025, 1, 12))
        second = _brief(bundle, as_of=utc(2025, 1, 12))
        self.assertEqual(first, second)

    def test_no_numeric_score_field_anywhere(self) -> None:
        for cls in (DailyAttentionBrief,):
            field_names = {f.name for f in dataclasses.fields(cls)}
            for forbidden in ("score", "rank", "weight", "priority_value"):
                self.assertFalse(any(forbidden in name for name in field_names), field_names)

    def test_no_buy_sell_size_fields_anywhere(self) -> None:
        from investment_engine.thesis_watch.daily_brief import DailyAttentionItem, OpenResearchItem
        for cls in (DailyAttentionBrief, DailyAttentionItem, OpenResearchItem):
            field_names = {f.name for f in dataclasses.fields(cls)}
            for forbidden in ("buy", "sell", "quantity", "size", "action"):
                self.assertFalse(any(forbidden in name for name in field_names), field_names)

    def test_next_step_vocabulary_is_closed_and_contains_no_trade_language(self) -> None:
        from investment_engine.thesis_watch.daily_brief import _NEXT_STEP_TEXT
        self.assertEqual(set(_NEXT_STEP_TEXT), {
            AttentionSeverity.UNRESOLVED_TRIGGER, AttentionSeverity.UNKNOWN_RELEVANCE, AttentionSeverity.AMBIGUOUS_EVIDENCE,
        })
        forbidden = ("buy", "sell", "trim", "exit", "hold", "add ", "size", "quantity", "shares", "position", "portfolio", "trade")
        for severity, text in _NEXT_STEP_TEXT.items():
            lowered = text.lower()
            for word in forbidden:
                self.assertNotIn(word, lowered, f"{severity}: {text!r}")


class CompanyFilteringTests(unittest.TestCase):
    def test_company_filter_excludes_others(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis1, candidate1 = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        thesis2, candidate2 = build_grounded_thesis_version(bundle, "TV-2", grounding_metric_id="MARGIN", company_id="COMPANY-2", security_id="SEC-2", as_of=utc(2025, 1, 10))
        bundle["promotion_integration"].evaluate_promoted_candidate(candidate1, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11))
        bundle["promotion_integration"].evaluate_promoted_candidate(candidate2, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11))

        brief = _brief(bundle, as_of=utc(2025, 1, 12), company_id="COMPANY-1")
        self.assertEqual(len(brief.unresolved_trigger_items), 1)
        self.assertEqual(brief.unresolved_trigger_items[0].queue_item.company_id, "COMPANY-1")


class HoldingsOnlyScopeTests(unittest.TestCase):
    def test_holdings_only_restricts_to_held_companies(self) -> None:
        from investment_engine.portfolio.snapshot import InMemoryPortfolioSnapshotRepository, InMemoryPositionRepository, PortfolioSnapshot, Position

        bundle = new_attention_queue_bundle()
        thesis1, candidate1 = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        thesis2, candidate2 = build_grounded_thesis_version(bundle, "TV-2", grounding_metric_id="MARGIN", company_id="COMPANY-2", security_id="SEC-2", as_of=utc(2025, 1, 10))
        bundle["promotion_integration"].evaluate_promoted_candidate(candidate1, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11))
        bundle["promotion_integration"].evaluate_promoted_candidate(candidate2, change_candidates=bundle["change_candidates"], as_of=utc(2025, 1, 11), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 1, 11))

        bundle["portfolio_snapshots"] = InMemoryPortfolioSnapshotRepository()
        bundle["positions"] = InMemoryPositionRepository(portfolio_snapshots=bundle["portfolio_snapshots"])
        snapshot = PortfolioSnapshot(
            portfolio_snapshot_id="SNAP-1", run_id="fixture-run", methodology_version="methodology_v2.2",
            snapshot_date=utc(2025, 1, 5).date(), publicly_available_at=utc(2025, 1, 5), ingested_at=utc(2025, 1, 5), recorded_at=utc(2025, 1, 5),
        )
        bundle["portfolio_snapshots"].add(snapshot)
        bundle["positions"].add(Position(
            position_id="POS-1", portfolio_snapshot_id="SNAP-1", company_id="COMPANY-1", security_id="SEC-1",
            quantity=100.0, portfolio_weight=0.5, ingested_at=utc(2025, 1, 5), recorded_at=utc(2025, 1, 5),
        ))

        brief = _brief(bundle, as_of=utc(2025, 1, 12), holdings_only=True)
        self.assertEqual(len(brief.unresolved_trigger_items), 1)
        self.assertEqual(brief.unresolved_trigger_items[0].queue_item.company_id, "COMPANY-1")


class HeldCompaniesPointInTimeModeTests(unittest.TestCase):
    """Correctness fix (docs/data_model.md §10.4, re-read directly before
    fixing, not paraphrased): `held_companies()` previously used
    `publicly_available_at` unconditionally and never filtered `Position`
    by its own `recorded_at` at all under any mode. §10.4's own words: "a
    future 'as known at system time T' portfolio reconstruction must
    independently filter BOTH snapshot.recorded_at <= T AND
    position.recorded_at <= T -- one is never inferred from the other."

    Note on the three combinations: `position.recorded_at >=
    snapshot.recorded_at` is itself an enforced write-time invariant
    (`InMemoryPositionRepository.add()`), so "snapshot ineligible under
    OPERATIONAL_REPLAY / position eligible" is structurally impossible to
    construct at all -- whenever a snapshot's own `recorded_at` fails the
    `<= T` filter, every position on it necessarily does too. The three
    tests below cover every combination that is actually reachable."""

    def _bundle_with(self, *, snapshot_recorded_at, position_recorded_at):
        from investment_engine.portfolio.snapshot import InMemoryPortfolioSnapshotRepository, InMemoryPositionRepository, PortfolioSnapshot, Position
        portfolio_snapshots = InMemoryPortfolioSnapshotRepository()
        positions = InMemoryPositionRepository(portfolio_snapshots=portfolio_snapshots)
        portfolio_snapshots.add(PortfolioSnapshot(
            portfolio_snapshot_id="SNAP-1", run_id="fixture-run", methodology_version="methodology_v2.2",
            snapshot_date=utc(2025, 1, 5).date(), publicly_available_at=utc(2025, 1, 5),
            ingested_at=utc(2025, 1, 5), recorded_at=snapshot_recorded_at,
        ))
        positions.add(Position(
            position_id="POS-1", portfolio_snapshot_id="SNAP-1", company_id="COMPANY-1", security_id="SEC-1",
            quantity=100.0, portfolio_weight=0.5, ingested_at=position_recorded_at, recorded_at=position_recorded_at,
        ))
        return portfolio_snapshots, positions

    def test_both_eligible_under_operational_replay(self) -> None:
        from investment_engine.thesis_watch.daily_brief import held_companies
        portfolio_snapshots, positions = self._bundle_with(
            snapshot_recorded_at=utc(2025, 1, 5), position_recorded_at=utc(2025, 1, 5),
        )
        held = held_companies(utc(2025, 2, 1), portfolio_snapshots=portfolio_snapshots, positions=positions, mode=AsOfMode.OPERATIONAL_REPLAY)
        self.assertEqual(held, {"COMPANY-1"})

    def test_snapshot_eligible_position_backfilled_later_is_excluded_under_operational_replay(self) -> None:
        from investment_engine.thesis_watch.daily_brief import held_companies
        # A legitimate backfilled position (data_model.md §10.4: "a later/backfilled Position
        # ... is legitimate and must retain its own, later recorded_at") -- recorded well after
        # its snapshot, and well after the query time below.
        portfolio_snapshots, positions = self._bundle_with(
            snapshot_recorded_at=utc(2025, 1, 5), position_recorded_at=utc(2025, 6, 1),
        )
        held = held_companies(utc(2025, 2, 1), portfolio_snapshots=portfolio_snapshots, positions=positions, mode=AsOfMode.OPERATIONAL_REPLAY)
        self.assertEqual(held, set())

    def test_research_mode_is_unaffected_by_the_positions_own_recorded_at(self) -> None:
        from investment_engine.thesis_watch.daily_brief import held_companies
        # Position carries no publicly_available_at of its own (data_model.md §10.4) -- RESEARCH
        # mode gates only on the snapshot's own publicly_available_at, exactly as before this fix.
        portfolio_snapshots, positions = self._bundle_with(
            snapshot_recorded_at=utc(2025, 1, 5), position_recorded_at=utc(2025, 6, 1),
        )
        held = held_companies(utc(2025, 2, 1), portfolio_snapshots=portfolio_snapshots, positions=positions, mode=AsOfMode.RESEARCH)
        self.assertEqual(held, {"COMPANY-1"})
        held_default = held_companies(utc(2025, 2, 1), portfolio_snapshots=portfolio_snapshots, positions=positions)
        self.assertEqual(held_default, {"COMPANY-1"})


class HeldCompaniesSnapshotSelectionTests(unittest.TestCase):
    """Which snapshot counts as the latest depends on the mode. A snapshot that holds COMPANY-1 is followed by one that
    holds only COMPANY-2. The later one is excluded until it is visible: RESEARCH reads its publicly_available_at,
    OPERATIONAL_REPLAY its recorded_at."""

    def _two_snapshots(self, *, second_published, second_recorded):
        from investment_engine.portfolio.snapshot import InMemoryPortfolioSnapshotRepository, InMemoryPositionRepository, PortfolioSnapshot, Position
        portfolio_snapshots = InMemoryPortfolioSnapshotRepository()
        positions = InMemoryPositionRepository(portfolio_snapshots=portfolio_snapshots)
        for snapshot_id, company_id, published, recorded in (
            ("SNAP-1", "COMPANY-1", utc(2025, 1, 5), utc(2025, 1, 5)),
            ("SNAP-2", "COMPANY-2", second_published, second_recorded),
        ):
            portfolio_snapshots.add(PortfolioSnapshot(
                portfolio_snapshot_id=snapshot_id, run_id="fixture-run", methodology_version="methodology_v2.2",
                snapshot_date=published.date(), publicly_available_at=published, ingested_at=recorded, recorded_at=recorded,
            ))
            positions.add(Position(
                position_id=f"POS-{snapshot_id}", portfolio_snapshot_id=snapshot_id, company_id=company_id, security_id="SEC-1",
                quantity=100.0, portfolio_weight=0.5, ingested_at=recorded, recorded_at=recorded,
            ))
        return dict(portfolio_snapshots=portfolio_snapshots, positions=positions)

    def test_research_mode_ignores_a_snapshot_not_yet_public(self) -> None:
        from investment_engine.thesis_watch.daily_brief import held_companies
        repos = self._two_snapshots(second_published=utc(2025, 3, 1), second_recorded=utc(2025, 3, 1))
        self.assertEqual(held_companies(utc(2025, 2, 1), mode=AsOfMode.RESEARCH, **repos), {"COMPANY-1"})
        self.assertEqual(held_companies(utc(2025, 3, 2), mode=AsOfMode.RESEARCH, **repos), {"COMPANY-2"})

    def test_operational_replay_ignores_a_snapshot_not_yet_recorded(self) -> None:
        from investment_engine.thesis_watch.daily_brief import held_companies
        # Public on 1 February but recorded by this system only on 1 March: invisible to a replay at 15 February.
        repos = self._two_snapshots(second_published=utc(2025, 2, 1), second_recorded=utc(2025, 3, 1))
        self.assertEqual(held_companies(utc(2025, 2, 15), mode=AsOfMode.OPERATIONAL_REPLAY, **repos), {"COMPANY-1"})
        self.assertEqual(held_companies(utc(2025, 3, 2), mode=AsOfMode.OPERATIONAL_REPLAY, **repos), {"COMPANY-2"})


class NoMutationOrPersistenceTests(unittest.TestCase):
    def test_no_repository_or_persistence_in_this_module(self) -> None:
        import importlib
        module = importlib.import_module("investment_engine.thesis_watch.daily_brief")
        with open(module.__file__) as f:
            source = f.read()
        self.assertNotIn("def add(", source)
        locally_defined = [
            name for name, value in vars(module).items()
            if isinstance(value, type) and getattr(value, "__module__", None) == module.__name__
        ]
        for name in locally_defined:
            self.assertNotIn("Repository", name)

    def test_source_artifacts_unchanged(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        before_thesis = dataclasses.replace(thesis)
        _brief(bundle, as_of=utc(2025, 1, 12))
        self.assertEqual(bundle["thesis_versions"].get("TV-1"), before_thesis)


class RendererTests(unittest.TestCase):
    def test_renderer_reflects_the_structured_data_only(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis, candidate = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        make_human_decision(bundle, "D-1", current_thesis_version_id="TV-1", as_of=utc(2025, 2, 1))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 3, 1), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 3, 1),
        )
        brief = _brief(bundle, as_of=utc(2025, 3, 2))
        text = render_daily_attention_brief(brief)
        self.assertIn("D-1", text)
        self.assertIn("Unresolved Triggers", text)
        self.assertIn(brief.unresolved_trigger_items[0].next_step, text)


class MultiCategoryPerSignalSurvivesToTheBriefTests(unittest.TestCase):
    """Regression: attention_queue()'s (signal_type, signal_id, severity)
    grouping fix (one signal legitimately producing more than one item, in
    different categories) must survive build_daily_attention_brief()'s own
    section-partitioning intact -- both items land in their own correct
    section, neither collapsed nor dropped, and both still trace back to
    the same underlying signal."""

    def test_one_signal_in_two_different_sections_at_once(self) -> None:
        bundle = new_attention_queue_bundle()
        build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        build_ungrounded_thesis_version(bundle, "TV-2", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 10))
        candidate = make_change_candidate(bundle, "CAND-NEW", metric_id="ORDERS", evaluation_as_of=utc(2025, 2, 1))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2),
        )

        brief = _brief(bundle, as_of=utc(2025, 2, 3))
        self.assertEqual(len(brief.unresolved_trigger_items), 1)
        self.assertEqual(len(brief.unknown_relevance_items), 1)
        self.assertEqual(brief.ambiguous_evidence_items, ())
        self.assertEqual(brief.superseded_items, ())
        self.assertEqual(
            brief.unresolved_trigger_items[0].queue_item.signal_id,
            brief.unknown_relevance_items[0].queue_item.signal_id,
        )
        self.assertEqual(brief.unresolved_trigger_items[0].queue_item.affected_thesis_version_ids, ("TV-1",))
        self.assertEqual(brief.unknown_relevance_items[0].queue_item.affected_thesis_version_ids, ("TV-2",))
        # Each section's own item gets its own correct next-step text (Decision 1/5's approved
        # closed vocabulary), not one bleeding into the other.
        self.assertEqual(brief.unresolved_trigger_items[0].next_step, "Review this signal against the current thesis version.")
        self.assertEqual(brief.unknown_relevance_items[0].next_step, "Determine whether this signal is relevant to the thesis.")

    def test_a_live_item_and_a_superseded_item_for_the_same_signal_both_reach_the_brief(self) -> None:
        bundle = new_attention_queue_bundle()
        thesis1, _ = build_grounded_thesis_version(bundle, "TV-1", grounding_metric_id="ORDERS", as_of=utc(2025, 1, 10))
        build_ungrounded_thesis_version(bundle, "TV-2", company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 10))
        candidate = make_change_candidate(bundle, "CAND-NEW", metric_id="ORDERS", evaluation_as_of=utc(2025, 2, 1))
        bundle["promotion_integration"].evaluate_promoted_candidate(
            candidate, change_candidates=bundle["change_candidates"], as_of=utc(2025, 2, 2), mode=AsOfMode.RESEARCH, recorded_at=utc(2025, 2, 2),
        )
        build_next_thesis_version(bundle, "TV-1B", previous_thesis=thesis1, as_of=utc(2025, 3, 1))

        brief = _brief(bundle, as_of=utc(2025, 3, 2))
        self.assertEqual(len(brief.superseded_items), 1)
        self.assertEqual(len(brief.unknown_relevance_items), 1)
        self.assertEqual(brief.unresolved_trigger_items, ())
        self.assertEqual(
            brief.superseded_items[0].queue_item.signal_id,
            brief.unknown_relevance_items[0].queue_item.signal_id,
        )
        self.assertIsNone(brief.superseded_items[0].next_step)


if __name__ == "__main__":
    unittest.main()
