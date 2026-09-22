"""Tests for `DecisionCounterfactual`/`InMemoryDecisionCounterfactualRepository`
(Slice 1 only), per docs/ENGINE_SPEC.md §42 and
docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md. No 30/90/180-day outcome
tracking and no Opportunity Cost here -- see the module docstrings for
why those are genuinely deferred, not merely unscheduled.

`DecisionCounterfactual` represents ONE atomic alternative path -- many
records may reference the same `decision_id`. See
docs/COUNTERFACTUAL_LEDGER_CHECKPOINT.md for why an earlier revision of
this slice incorrectly bundled every path into one row per decision,
and why that was corrected here.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.counterfactuals import DecisionCounterfactual
from investment_engine.decision import DecisionExecutionContext
from tests.counterfactuals.fixtures import make_decision_counterfactual, new_counterfactual_bundle, utc
from tests.decision.fixtures import make_human_decision
from tests.thesis.fixtures import make_thesis_version
from tests.thesis.test_thesis_version import _build_minimal_thesis_ingredients


def _minimal_execution_context(**overrides) -> DecisionExecutionContext:
    defaults = dict(
        decision_timestamp=utc(2025, 6, 1), market_session_state=None, earliest_executable_timestamp=None,
        evaluation_entry_price=None, execution_price_method=None, reference_execution_price=None,
        spread_slippage_assumption=None, liquidity_state=None,
    )
    defaults.update(overrides)
    return DecisionExecutionContext(**defaults)


def _build_real_decision(bundle, decision_id="HD-1", *, company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 6, 1)):
    """The smallest real object graph a HumanDecision can legally
    reference -- reuses Phase 9's own minimal-ingredients builder and
    Decision Discipline's own fixture, never rebuilding either. Ids are
    suffixed with `decision_id` so multiple decisions can coexist in
    one bundle."""
    ingredients = _build_minimal_thesis_ingredients(
        bundle, ca_id=f"CA-{decision_id}", ss_id=f"SS-{decision_id}", survival_id=f"SURV-{decision_id}",
        vaa_id=f"VAA-{decision_id}", company_id=company_id, security_id=security_id,
    )
    thesis = make_thesis_version(
        bundle, f"TV-{decision_id}", scenario_set_id=f"SS-{decision_id}", validated_asymmetry_assessment_id=f"VAA-{decision_id}",
        company_id=company_id, security_id=security_id, as_of=ingredients["as_of"],
    )
    return make_human_decision(
        bundle, decision_id, current_thesis_version_id=thesis.thesis_version_id,
        company_id=company_id, security_id=security_id, as_of=as_of,
    )


class DecisionCounterfactualConstructionTests(unittest.TestCase):
    def _kwargs(self, **overrides) -> dict:
        defaults = dict(
            counterfactual_id="DC-1", decision_id="HD-1", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            counterfactual_path="hold",
            execution_context=_minimal_execution_context(),
            as_of_time=utc(2025, 6, 1), detected_at=utc(2025, 6, 1), ingested_at=utc(2025, 6, 1), recorded_at=utc(2025, 6, 1),
        )
        defaults.update(overrides)
        return defaults

    def test_valid_minimal_counterfactual_is_accepted(self) -> None:
        counterfactual = DecisionCounterfactual(**self._kwargs())
        self.assertEqual(counterfactual.counterfactual_path, "hold")

    def test_blank_counterfactual_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionCounterfactual(**self._kwargs(counterfactual_id="  "))

    def test_blank_decision_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionCounterfactual(**self._kwargs(decision_id=""))

    def test_blank_company_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionCounterfactual(**self._kwargs(company_id=""))

    def test_blank_counterfactual_path_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionCounterfactual(**self._kwargs(counterfactual_path="   "))

    def test_free_text_counterfactual_path_is_accepted(self) -> None:
        # §42 gives two different context-specific worked-example lists
        # (trim vs. buy) -- open, free text, never a closed enum.
        counterfactual = DecisionCounterfactual(**self._kwargs(counterfactual_path="buy next-best opportunity"))
        self.assertEqual(counterfactual.counterfactual_path, "buy next-best opportunity")

    def test_execution_context_must_be_a_decision_execution_context(self) -> None:
        with self.assertRaises(ValueError):
            DecisionCounterfactual(**self._kwargs(execution_context="not a context"))

    def test_naive_as_of_time_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionCounterfactual(**self._kwargs(as_of_time=dt.datetime(2025, 6, 1)))

    def test_naive_recorded_at_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            DecisionCounterfactual(**self._kwargs(recorded_at=dt.datetime(2025, 6, 1)))


class DecisionCounterfactualRepositoryHappyPathTests(unittest.TestCase):
    def test_counterfactual_persists_and_is_retrievable(self) -> None:
        bundle = new_counterfactual_bundle()
        _build_real_decision(bundle, "HD-1")
        counterfactual = make_decision_counterfactual(bundle, "DC-1", decision_id="HD-1", as_of=utc(2025, 6, 2))

        self.assertIs(bundle["decision_counterfactuals"].get("DC-1"), counterfactual)
        self.assertEqual(bundle["decision_counterfactuals"].for_decision("HD-1"), (counterfactual,))

    def test_multiple_counterfactual_paths_for_one_decision_are_accepted(self) -> None:
        # §42's own worked example for a trim: hold, exit fully, trim
        # 25%, benchmark alternative -- four separate atomic paths for
        # ONE decision.
        bundle = new_counterfactual_bundle()
        _build_real_decision(bundle, "HD-1")
        hold = make_decision_counterfactual(bundle, "DC-HOLD", decision_id="HD-1", counterfactual_path="hold", as_of=utc(2025, 6, 2))
        exit_fully = make_decision_counterfactual(
            bundle, "DC-EXIT", decision_id="HD-1", counterfactual_path="exit fully", as_of=utc(2025, 6, 2),
        )
        trim_25 = make_decision_counterfactual(
            bundle, "DC-TRIM25", decision_id="HD-1", counterfactual_path="trim 25%", as_of=utc(2025, 6, 2),
        )
        benchmark = make_decision_counterfactual(
            bundle, "DC-BENCH", decision_id="HD-1", counterfactual_path="benchmark alternative", as_of=utc(2025, 6, 2),
        )

        paths = bundle["decision_counterfactuals"].for_decision("HD-1")
        self.assertEqual(set(paths), {hold, exit_fully, trim_25, benchmark})
        self.assertEqual(len(paths), 4)

    def test_different_paths_for_one_decision_may_carry_different_execution_contexts(self) -> None:
        bundle = new_counterfactual_bundle()
        decision = _build_real_decision(bundle, "HD-1", as_of=utc(2025, 6, 1))
        anchor = decision.execution_context.decision_timestamp

        hold = make_decision_counterfactual(
            bundle, "DC-HOLD", decision_id="HD-1", counterfactual_path="hold", as_of=utc(2025, 6, 2),
            execution_context=_minimal_execution_context(decision_timestamp=anchor, liquidity_state=None),
        )
        buy_benchmark = make_decision_counterfactual(
            bundle, "DC-BENCH", decision_id="HD-1", counterfactual_path="buy benchmark", as_of=utc(2025, 6, 2),
            execution_context=_minimal_execution_context(
                decision_timestamp=anchor, market_session_state="REGULAR_HOURS", execution_price_method="NEXT_OPEN",
            ),
        )

        self.assertIsNone(hold.execution_context.market_session_state)
        self.assertEqual(buy_benchmark.execution_context.market_session_state, "REGULAR_HOURS")
        self.assertEqual(buy_benchmark.execution_context.execution_price_method, "NEXT_OPEN")

    def test_for_decision_returns_empty_tuple_when_no_counterfactual_recorded(self) -> None:
        bundle = new_counterfactual_bundle()
        self.assertEqual(bundle["decision_counterfactuals"].for_decision("DOES-NOT-EXIST"), ())

    def test_for_company_returns_only_that_companys_counterfactuals(self) -> None:
        bundle = new_counterfactual_bundle()
        _build_real_decision(bundle, "HD-1", company_id="COMPANY-1", security_id="SEC-1")
        _build_real_decision(bundle, "HD-2", company_id="COMPANY-OTHER", security_id="SEC-OTHER")
        make_decision_counterfactual(bundle, "DC-1", decision_id="HD-1", as_of=utc(2025, 6, 2))
        make_decision_counterfactual(
            bundle, "DC-2", decision_id="HD-2", company_id="COMPANY-OTHER", security_id="SEC-OTHER", as_of=utc(2025, 6, 2),
        )

        self.assertEqual({c.counterfactual_id for c in bundle["decision_counterfactuals"].for_company("COMPANY-1")}, {"DC-1"})
        self.assertEqual({c.counterfactual_id for c in bundle["decision_counterfactuals"].for_company("COMPANY-OTHER")}, {"DC-2"})

    def test_duplicate_counterfactual_id_is_rejected(self) -> None:
        bundle = new_counterfactual_bundle()
        _build_real_decision(bundle, "HD-1")
        make_decision_counterfactual(bundle, "DC-1", decision_id="HD-1", as_of=utc(2025, 6, 2))
        with self.assertRaises(ValueError):
            make_decision_counterfactual(bundle, "DC-1", decision_id="HD-1", as_of=utc(2025, 6, 3))


class DecisionCounterfactualReferentialIntegrityTests(unittest.TestCase):
    def test_missing_decision_is_rejected(self) -> None:
        bundle = new_counterfactual_bundle()
        with self.assertRaises(ValueError):
            make_decision_counterfactual(bundle, "DC-1", decision_id="DOES-NOT-EXIST", as_of=utc(2025, 6, 2))

    def test_company_mismatch_is_rejected(self) -> None:
        bundle = new_counterfactual_bundle()
        _build_real_decision(bundle, "HD-1", company_id="COMPANY-1", security_id="SEC-1")
        with self.assertRaises(ValueError):
            make_decision_counterfactual(bundle, "DC-1", decision_id="HD-1", company_id="COMPANY-OTHER", as_of=utc(2025, 6, 2))

    def test_security_mismatch_is_rejected(self) -> None:
        bundle = new_counterfactual_bundle()
        _build_real_decision(bundle, "HD-1", company_id="COMPANY-1", security_id="SEC-1")
        with self.assertRaises(ValueError):
            make_decision_counterfactual(bundle, "DC-1", decision_id="HD-1", security_id="SEC-OTHER", as_of=utc(2025, 6, 2))

    def test_pit_violation_before_the_referenced_decision_is_rejected(self) -> None:
        bundle = new_counterfactual_bundle()
        _build_real_decision(bundle, "HD-1", as_of=utc(2025, 6, 5))
        with self.assertRaises(ValueError):
            make_decision_counterfactual(
                bundle, "DC-1", decision_id="HD-1", as_of=utc(2025, 1, 1),
                execution_context=_minimal_execution_context(decision_timestamp=utc(2025, 6, 5)),
            )

    def test_decision_timestamp_mismatching_the_referenced_decision_is_rejected(self) -> None:
        bundle = new_counterfactual_bundle()
        _build_real_decision(bundle, "HD-1", as_of=utc(2025, 6, 5))
        with self.assertRaises(ValueError):
            make_decision_counterfactual(
                bundle, "DC-1", decision_id="HD-1", as_of=utc(2025, 6, 6),
                execution_context=_minimal_execution_context(decision_timestamp=utc(2025, 6, 6)),
            )

    def test_decision_timestamp_matching_the_referenced_decision_is_accepted(self) -> None:
        bundle = new_counterfactual_bundle()
        decision = _build_real_decision(bundle, "HD-1", as_of=utc(2025, 6, 5))
        counterfactual = make_decision_counterfactual(
            bundle, "DC-1", decision_id="HD-1", as_of=utc(2025, 6, 6),
            execution_context=_minimal_execution_context(decision_timestamp=decision.execution_context.decision_timestamp),
        )
        self.assertEqual(counterfactual.execution_context.decision_timestamp, decision.execution_context.decision_timestamp)


class DecisionCounterfactualRepositoryTamperingTests(unittest.TestCase):
    def _real_counterfactual(self, bundle) -> DecisionCounterfactual:
        _build_real_decision(bundle, "HD-1")
        return DecisionCounterfactual(
            counterfactual_id="DC-1", decision_id="HD-1", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            counterfactual_path="hold",
            execution_context=_minimal_execution_context(),
            as_of_time=utc(2025, 6, 2), detected_at=utc(2025, 6, 2), ingested_at=utc(2025, 6, 2), recorded_at=utc(2025, 6, 2),
        )

    def test_repository_rejects_decision_id_tampered_after_construction(self) -> None:
        bundle = new_counterfactual_bundle()
        counterfactual = self._real_counterfactual(bundle)
        object.__setattr__(counterfactual, "decision_id", "DOES-NOT-EXIST")
        with self.assertRaises(ValueError):
            bundle["decision_counterfactuals"].add(counterfactual)

    def test_repository_rejects_company_id_tampered_after_construction(self) -> None:
        bundle = new_counterfactual_bundle()
        counterfactual = self._real_counterfactual(bundle)
        object.__setattr__(counterfactual, "company_id", "COMPANY-OTHER")
        with self.assertRaises(ValueError):
            bundle["decision_counterfactuals"].add(counterfactual)

    def test_repository_rejects_counterfactual_path_tampered_to_blank(self) -> None:
        bundle = new_counterfactual_bundle()
        counterfactual = self._real_counterfactual(bundle)
        object.__setattr__(counterfactual, "counterfactual_path", "   ")
        with self.assertRaises(ValueError):
            bundle["decision_counterfactuals"].add(counterfactual)

    def test_repository_rejects_nested_execution_context_tampered_after_construction(self) -> None:
        bundle = new_counterfactual_bundle()
        counterfactual = self._real_counterfactual(bundle)
        object.__setattr__(counterfactual.execution_context, "decision_timestamp", dt.datetime(2025, 6, 1))
        with self.assertRaises(ValueError):
            bundle["decision_counterfactuals"].add(counterfactual)

    def test_repository_rejects_execution_context_decision_timestamp_tampered_to_diverge(self) -> None:
        # The real decision's own decision_timestamp is utc(2025, 6, 1)
        # (HumanDecision's own fixture default); tampering the
        # counterfactual's copy to a different, still-valid, tz-aware
        # instant must be caught by the anchoring check, not merely by
        # naive-datetime validation.
        bundle = new_counterfactual_bundle()
        counterfactual = self._real_counterfactual(bundle)
        object.__setattr__(counterfactual.execution_context, "decision_timestamp", utc(2025, 6, 2))
        with self.assertRaises(ValueError):
            bundle["decision_counterfactuals"].add(counterfactual)


if __name__ == "__main__":
    unittest.main()
