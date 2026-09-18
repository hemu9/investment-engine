"""V2.2 §81.16 retrofit (round 8): economic interpretability of a
repricing return. See repricing_engine.py's module docstring
("Economic interpretability") and enums.py's EconomicInterpretabilityStatus
for the contract. Never a causal-attribution algorithm — every assertion
here is caller-supplied, never inferred by the engine from price behavior.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.repricing import EconomicInterpretabilityStatus, EventRepricing, RepricingClassification, ValuationConsensusStatus
from tests.repricing.fixtures import add_price, new_engine_bundle, utc

_TRADING_CLOSES = {
    dt.date(2025, 5, 30): 100.0,  # Friday (prior session)
    dt.date(2025, 6, 2): 110.0,  # Monday (event session)
    dt.date(2025, 6, 3): 111.0,  # Tue, +1 session
    dt.date(2025, 6, 9): 115.0,  # Mon, +5 sessions
}


def _seed_series(bundle, security_id="SEC-1") -> None:
    for trading_date, close in _TRADING_CLOSES.items():
        available_at = dt.datetime.combine(trading_date, dt.time(21, 0), tzinfo=dt.timezone.utc)
        add_price(
            bundle, f"OBS-{security_id}-{trading_date.isoformat()}", security_id, trading_date, close,
            publicly_available_at=available_at,
        )


class CleanEventTests(unittest.TestCase):
    def test_one_clean_isolated_event(self) -> None:
        bundle = new_engine_bundle()
        _seed_series(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
            overlapping_event_reference_ids=(), session_state_is_normal=True,
        )

        self.assertEqual(result.economic_interpretability, EconomicInterpretabilityStatus.CLEAN)
        self.assertEqual(result.overlapping_event_reference_ids, ())
        self.assertTrue(result.session_state_is_normal)
        # The number itself is unaffected by the interpretability contract.
        self.assertAlmostEqual(result.event_day_return, 110.0 / 100.0 - 1.0)
        self.assertIsNone(result.blocking_reason)


class ContaminationTests(unittest.TestCase):
    def test_two_materially_overlapping_events_are_contaminated_but_return_still_computed(self) -> None:
        bundle = new_engine_bundle()
        _seed_series(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
            event_reference_id="EVENT-1",
            overlapping_event_reference_ids=("EVENT-2",), session_state_is_normal=True,
        )

        self.assertEqual(result.economic_interpretability, EconomicInterpretabilityStatus.CONTAMINATED)
        self.assertEqual(result.overlapping_event_reference_ids, ("EVENT-2",))
        # No attribution/allocation across the two events is attempted —
        # the return is the same plain number it always was.
        self.assertAlmostEqual(result.event_day_return, 110.0 / 100.0 - 1.0)
        self.assertAlmostEqual(result.one_day_return, 111.0 / 110.0 - 1.0)
        self.assertAlmostEqual(result.five_day_return, 115.0 / 110.0 - 1.0)
        self.assertIsNone(result.blocking_reason)

    def test_abnormal_session_state_alone_is_contaminated(self) -> None:
        bundle = new_engine_bundle()
        _seed_series(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
            overlapping_event_reference_ids=(), session_state_is_normal=False,
        )

        self.assertEqual(result.economic_interpretability, EconomicInterpretabilityStatus.CONTAMINATED)
        self.assertFalse(result.session_state_is_normal)
        self.assertAlmostEqual(result.event_day_return, 110.0 / 100.0 - 1.0)


class UnknownInterpretabilityTests(unittest.TestCase):
    def test_unresolved_overlap_and_session_state_is_unknown_not_clean(self) -> None:
        bundle = new_engine_bundle()
        _seed_series(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
        )

        self.assertEqual(result.economic_interpretability, EconomicInterpretabilityStatus.UNKNOWN)
        self.assertIsNone(result.overlapping_event_reference_ids)
        self.assertIsNone(result.session_state_is_normal)
        # Still computed — UNKNOWN interpretability never withholds a
        # mathematically computable number.
        self.assertAlmostEqual(result.event_day_return, 110.0 / 100.0 - 1.0)

    def test_only_one_dimension_assessed_is_still_unknown(self) -> None:
        bundle = new_engine_bundle()
        _seed_series(bundle)

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
            overlapping_event_reference_ids=(),  # assessed: none found
            # session_state_is_normal left unassessed
        )

        self.assertEqual(result.economic_interpretability, EconomicInterpretabilityStatus.UNKNOWN)

    def test_blocked_evaluation_is_unknown_even_if_caller_supplied_clean_assertions(self) -> None:
        bundle = new_engine_bundle()
        # No prices seeded at all -> the evaluation blocks on missing data.

        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 10, 0), as_of=utc(2025, 6, 10),
            overlapping_event_reference_ids=(), session_state_is_normal=True,
        )

        self.assertIsNotNone(result.blocking_reason)
        self.assertEqual(result.classification, RepricingClassification.UNKNOWN)
        self.assertEqual(result.economic_interpretability, EconomicInterpretabilityStatus.UNKNOWN)
        self.assertIsNone(result.overlapping_event_reference_ids)
        self.assertIsNone(result.session_state_is_normal)


class AfterHoursCompositionTests(unittest.TestCase):
    def test_after_hours_event_still_resolves_to_the_next_session_and_can_be_clean(self) -> None:
        """Preserve the existing after-hours/calendar behavior exactly —
        the interpretability retrofit must not change WHICH session an
        event resolves to, only annotate the resulting record."""
        bundle = new_engine_bundle()
        _seed_series(bundle)

        # 2025-06-02 21:00 UTC is exactly the session close; after that
        # instant, the event must roll to the next session (2025-06-03).
        result = bundle["engine"].evaluate_event_repricing(
            company_id="COMPANY-1", security_id="SEC-1",
            event_time=utc(2025, 6, 2, 21, 0, 1), as_of=utc(2025, 6, 10),
            overlapping_event_reference_ids=(), session_state_is_normal=True,
        )

        self.assertEqual(result.event_session_date, dt.date(2025, 6, 3))
        self.assertEqual(result.economic_interpretability, EconomicInterpretabilityStatus.CLEAN)


class ConstructionInvariantTests(unittest.TestCase):
    """Direct EventRepricing construction: the invariant linking
    economic_interpretability to the underlying overlap/session fields is
    enforced structurally, not just by the engine's own logic."""

    def _base_kwargs(self):
        return dict(
            event_repricing_id="X", run_id="run", methodology_version="v0",
            company_id="C", security_id="S", event_reference_id=None,
            event_time=utc(2025, 6, 2, 10, 0), detected_at=utc(2025, 6, 2, 10, 0),
            evaluation_as_of=utc(2025, 6, 10),
            event_session_date=None, prior_session_date=None,
            prior_close=None, event_close=None, event_day_return=None,
            one_day_session_date=None, one_day_return=None, one_day_blocking_reason=None,
            five_day_session_date=None, five_day_return=None, five_day_blocking_reason=None,
            market_benchmark_security_id=None, market_excess_return=None, market_excess_blocking_reason=None,
            sector=None, sector_benchmark_security_id=None, sector_excess_return=None,
            sector_excess_blocking_reason=None,
            pre_event_valuation=None, post_event_valuation=None, pre_event_consensus=None,
            post_event_consensus=None,
            valuation_consensus_status=ValuationConsensusStatus.NOT_YET_ASSESSED,
            classification=RepricingClassification.UNKNOWN,
            blocking_reason=None, data_health_status=None,
            primary_source_ids=(), secondary_source_ids=(),
        )

    def test_clean_requires_both_dimensions_assessed_and_fine(self) -> None:
        with self.assertRaises(ValueError):
            EventRepricing(
                **self._base_kwargs(),
                economic_interpretability=EconomicInterpretabilityStatus.CLEAN,
                overlapping_event_reference_ids=None,  # not assessed
                session_state_is_normal=True,
            )

    def test_contaminated_requires_an_actual_problem(self) -> None:
        with self.assertRaises(ValueError):
            EventRepricing(
                **self._base_kwargs(),
                economic_interpretability=EconomicInterpretabilityStatus.CONTAMINATED,
                overlapping_event_reference_ids=(),
                session_state_is_normal=True,
            )

    def test_unknown_cannot_hide_an_actual_problem(self) -> None:
        with self.assertRaises(ValueError):
            EventRepricing(
                **self._base_kwargs(),
                economic_interpretability=EconomicInterpretabilityStatus.UNKNOWN,
                overlapping_event_reference_ids=("EVENT-2",),
                session_state_is_normal=None,
            )

    def test_default_construction_without_the_new_fields_is_unknown(self) -> None:
        """The pre-retrofit calling convention (no new kwargs) keeps
        working and defaults to UNKNOWN, never a silent CLEAN."""
        record = EventRepricing(**self._base_kwargs())
        self.assertEqual(record.economic_interpretability, EconomicInterpretabilityStatus.UNKNOWN)
        self.assertIsNone(record.overlapping_event_reference_ids)
        self.assertIsNone(record.session_state_is_normal)


if __name__ == "__main__":
    unittest.main()
