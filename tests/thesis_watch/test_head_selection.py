"""Tests for `select_current_thesis_heads`, per
docs/THESIS_VERSION_SELECTION_DESIGN.md. Confirms structural-head
derivation, fork/multi-lineage behavior, PIT replay correctness, and
deterministic ordering -- and explicitly that no test anywhere asserts
"open"/"live" semantics, since this function does not derive that.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.point_in_time.temporal import AsOfMode
from investment_engine.thesis_watch import select_current_thesis_heads
from tests.thesis_watch.fixtures import (
    build_next_thesis_version,
    build_ungrounded_thesis_version,
    new_thesis_watch_bundle,
    utc,
)


def _select(bundle, *, company_id="COMPANY-1", security_id="SEC-1", as_of, mode=AsOfMode.OPERATIONAL_REPLAY):
    return select_current_thesis_heads(
        bundle["thesis_versions"], company_id=company_id, security_id=security_id, as_of=as_of, mode=mode,
    )


class SingleLineageTests(unittest.TestCase):
    def test_single_root_version_is_its_own_head(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        v1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=as_of)
        heads = _select(bundle, as_of=as_of)
        self.assertEqual(heads, (v1,))

    def test_linear_chain_returns_only_the_tail(self) -> None:
        bundle = new_thesis_watch_bundle()
        t1, t2, t3 = utc(2026, 6, 1), utc(2026, 6, 2), utc(2026, 6, 3)
        v1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=t1)
        v2 = build_next_thesis_version(bundle, "TV-2", previous_thesis=v1, as_of=t2)
        v3 = build_next_thesis_version(bundle, "TV-3", previous_thesis=v2, as_of=t3)
        heads = _select(bundle, as_of=t3)
        self.assertEqual(heads, (v3,))

    def test_historical_replay_before_the_tail_existed_returns_the_then_current_head(self) -> None:
        bundle = new_thesis_watch_bundle()
        t1, t2, t3 = utc(2026, 6, 1), utc(2026, 6, 2), utc(2026, 6, 3)
        v1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=t1)
        v2 = build_next_thesis_version(bundle, "TV-2", previous_thesis=v1, as_of=t2)
        build_next_thesis_version(bundle, "TV-3", previous_thesis=v2, as_of=t3)
        heads_at_t2 = _select(bundle, as_of=t2)
        self.assertEqual(heads_at_t2, (v2,))

    def test_replay_before_any_version_existed_returns_empty(self) -> None:
        bundle = new_thesis_watch_bundle()
        build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2026, 6, 1))
        heads = _select(bundle, as_of=utc(2026, 1, 1))
        self.assertEqual(heads, ())

    def test_later_recorded_version_does_not_change_an_earlier_replay_result(self) -> None:
        # PIT correctness: replaying at t2 must give the SAME answer regardless of
        # whether TV-3 (recorded later, at t3) exists in the repository at all.
        bundle = new_thesis_watch_bundle()
        t1, t2, t3 = utc(2026, 6, 1), utc(2026, 6, 2), utc(2026, 6, 3)
        v1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=t1)
        v2 = build_next_thesis_version(bundle, "TV-2", previous_thesis=v1, as_of=t2)
        heads_at_t2_before_v3_exists = _select(bundle, as_of=t2)
        build_next_thesis_version(bundle, "TV-3", previous_thesis=v2, as_of=t3)
        heads_at_t2_after_v3_exists = _select(bundle, as_of=t2)
        self.assertEqual(heads_at_t2_before_v3_exists, (v2,))
        self.assertEqual(heads_at_t2_after_v3_exists, (v2,))


class ForkTests(unittest.TestCase):
    def test_fork_returns_both_branches_as_heads(self) -> None:
        bundle = new_thesis_watch_bundle()
        t1, t2 = utc(2026, 6, 1), utc(2026, 6, 2)
        v1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=t1)
        v2a = build_next_thesis_version(bundle, "TV-2A", previous_thesis=v1, as_of=t2)
        v2b = build_next_thesis_version(bundle, "TV-2B", previous_thesis=v1, as_of=t2)
        heads = _select(bundle, as_of=t2)
        self.assertEqual(set(heads), {v2a, v2b})
        self.assertEqual(len(heads), 2)

    def test_fork_is_not_arbitrated_by_any_tie_break(self) -> None:
        # Both branches share the identical as_of_time/recorded_at -- if any
        # timestamp-based tie-break were applied, only one would survive.
        bundle = new_thesis_watch_bundle()
        t1, t2 = utc(2026, 6, 1), utc(2026, 6, 2)
        v1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=t1)
        build_next_thesis_version(bundle, "TV-2A", previous_thesis=v1, as_of=t2)
        build_next_thesis_version(bundle, "TV-2B", previous_thesis=v1, as_of=t2)
        heads = _select(bundle, as_of=t2)
        self.assertEqual(len(heads), 2)


class MultiLineageTests(unittest.TestCase):
    def test_two_independent_lineages_for_the_same_company_both_contribute_a_head(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        thesis_a = build_ungrounded_thesis_version(bundle, "THESIS-A", as_of=as_of, company_id="COMPANY-1")
        thesis_b = build_ungrounded_thesis_version(bundle, "THESIS-B", as_of=as_of, company_id="COMPANY-1")
        heads = _select(bundle, as_of=as_of)
        self.assertEqual(set(heads), {thesis_a, thesis_b})

    def test_only_each_lineages_own_current_tail_is_returned_not_its_full_history(self) -> None:
        bundle = new_thesis_watch_bundle()
        t1, t2 = utc(2026, 6, 1), utc(2026, 6, 2)
        a1 = build_ungrounded_thesis_version(bundle, "THESIS-A", as_of=t1, company_id="COMPANY-1")
        a2 = build_next_thesis_version(bundle, "THESIS-A-V2", previous_thesis=a1, as_of=t2)
        b1 = build_ungrounded_thesis_version(bundle, "THESIS-B", as_of=t1, company_id="COMPANY-1")
        heads = _select(bundle, as_of=t2)
        self.assertEqual(set(heads), {a2, b1})
        self.assertNotIn(a1, heads)


class CompanySecurityScopingTests(unittest.TestCase):
    def test_unrelated_company_is_excluded(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        build_ungrounded_thesis_version(bundle, "TV-1", as_of=as_of, company_id="COMPANY-OTHER", security_id="SEC-OTHER")
        heads = _select(bundle, company_id="COMPANY-1", security_id="SEC-1", as_of=as_of)
        self.assertEqual(heads, ())

    def test_unrelated_security_is_excluded_when_thesis_has_a_specific_security(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        build_ungrounded_thesis_version(bundle, "TV-1", as_of=as_of, company_id="COMPANY-1", security_id="SEC-OTHER")
        heads = _select(bundle, company_id="COMPANY-1", security_id="SEC-1", as_of=as_of)
        self.assertEqual(heads, ())

    def test_company_wide_thesis_with_no_specific_security_matches_any_security(self) -> None:
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        v1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=as_of, company_id="COMPANY-1", security_id=None)
        heads = _select(bundle, company_id="COMPANY-1", security_id="SEC-1", as_of=as_of)
        self.assertEqual(heads, (v1,))


class DeterministicOrderingTests(unittest.TestCase):
    def test_head_ordering_is_deterministic_across_repeated_calls(self) -> None:
        bundle = new_thesis_watch_bundle()
        t1, t2 = utc(2026, 6, 1), utc(2026, 6, 2)
        v1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=t1)
        build_next_thesis_version(bundle, "TV-2B", previous_thesis=v1, as_of=t2)
        build_next_thesis_version(bundle, "TV-2A", previous_thesis=v1, as_of=t2)
        first = _select(bundle, as_of=t2)
        second = _select(bundle, as_of=t2)
        third = _select(bundle, as_of=t2)
        self.assertEqual(first, second)
        self.assertEqual(second, third)
        # Ordering is a stable sort key (as_of_time, thesis_version_id), not
        # insertion order -- TV-2A sorts before TV-2B despite being added second.
        self.assertEqual([h.thesis_version_id for h in first], ["TV-2A", "TV-2B"])

    def test_returned_heads_carry_no_implied_preference_or_liveness(self) -> None:
        # This function derives CURRENT STRUCTURAL HEAD only, never
        # OPEN/LIVE status (docs/THESIS_VERSION_SELECTION_DESIGN.md). There is
        # no field on ThesisVersion this test could even assert about for
        # "openness" -- that absence is itself the point being verified.
        bundle = new_thesis_watch_bundle()
        as_of = utc(2026, 6, 1)
        v1 = build_ungrounded_thesis_version(bundle, "TV-1", as_of=as_of)
        for forbidden in ("is_active", "is_open", "is_live", "closed_at", "status"):
            self.assertFalse(hasattr(v1, forbidden))


if __name__ == "__main__":
    unittest.main()
