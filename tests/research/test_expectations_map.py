"""ExpectationsMap: the per-company/as_of aggregator tying together an
ExpectationsInterpretation, a ResearchSynthesis, and AlternativeHypotheses.

Critical property under test throughout: ReverseDCF is ONE source of
evidence, never the sole definition of consensus, and a stale/inapplicable
Phase 4 result must remain VISIBLY stale/inapplicable once wrapped in a
map -- never laundered into an unqualified "solved, therefore current"
claim. Every freshness/applicability field on the map is independently
re-verified against the REAL ExpectationsGap at repository storage time.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations.enums import GapStatus
from investment_engine.research.expectations_map import ExpectationsMap, describe_reverse_dcf_status
from tests.research.alternative_hypothesis_fixtures import (
    add_fact_claim,
    make_expectations_interpretation,
    new_hypothesis_bundle,
    solve_gap_with_dates,
    utc,
)

_HYP_OUTPUT = {"hypotheses": [], "unknowns": []}


def _map(bundle, map_id, **overrides):
    defaults = dict(
        map_id=map_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id="COMPANY-1", security_id="SEC-1",
        expectations_interpretation_id=None, research_synthesis_id=None, alternative_hypothesis_ids=(),
        treated_as_meaningful_market_expectation=None, reverse_dcf_gap_status=None,
        valuation_date_gap_days=None, fundamentals_effective_at=None,
        unresolved_ambiguities=(),
        as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
    )
    defaults.update(overrides)
    return ExpectationsMap(**defaults)


def _map_from_interpretation(bundle, map_id, interpretation, gap, **overrides):
    defaults = dict(
        expectations_interpretation_id=interpretation.interpretation_id,
        treated_as_meaningful_market_expectation=interpretation.treated_as_meaningful_market_expectation,
        reverse_dcf_gap_status=gap.gap_status,
        valuation_date_gap_days=gap.valuation_date_gap_days,
        fundamentals_effective_at=gap.fundamentals_effective_at,
    )
    defaults.update(overrides)
    return _map(bundle, map_id, **defaults)


class NoReverseDCFEvidenceTests(unittest.TestCase):
    """A company with zero usable ReverseDCF evidence is a legitimate,
    auditable ExpectationsMap -- never an error, never a fabricated scalar."""

    def test_map_with_no_interpretation_is_valid(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        m = _map(bundle, "map-1")
        bundle["expectations_maps"].add(m)
        self.assertIsNone(bundle["expectations_maps"].get("map-1").expectations_interpretation_id)

    def test_reverse_dcf_fields_must_all_be_none_together(self) -> None:
        with self.assertRaises(ValueError):
            ExpectationsMap(
                map_id="bad-1", run_id="r", methodology_version="methodology_v2.2",
                company_id="COMPANY-1", security_id="SEC-1",
                expectations_interpretation_id=None, research_synthesis_id=None, alternative_hypothesis_ids=(),
                treated_as_meaningful_market_expectation=True,  # set with no interpretation -- invalid
                reverse_dcf_gap_status=None, valuation_date_gap_days=None, fundamentals_effective_at=None,
                unresolved_ambiguities=(),
                as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
            )

    def test_describe_reverse_dcf_status_when_absent(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        m = _map(bundle, "map-1")
        self.assertIn("no interpretation available", describe_reverse_dcf_status(m))


class FreshMeaningfulReverseDCFTests(unittest.TestCase):
    def test_fresh_solved_meaningful_gap_is_carried_through(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        gap = solve_gap_with_dates(
            bundle, fundamentals_effective_at=utc(2024, 12, 31), fundamentals_publicly_available_at=utc(2025, 2, 1),
            price_date=dt.date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21), as_of=utc(2025, 3, 2),
            model_applicability_assessment=True, model_applicability_rationale="Mature company.",
        )
        interpretation = make_expectations_interpretation(bundle, "interp-1", gap, as_of_time=utc(2025, 3, 3))

        m = _map_from_interpretation(bundle, "map-1", interpretation, gap, as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5))
        bundle["expectations_maps"].add(m)

        self.assertTrue(m.treated_as_meaningful_market_expectation)
        self.assertEqual(m.reverse_dcf_gap_status, GapStatus.SOLVED)
        self.assertLess(m.valuation_date_gap_days, 180)
        description = describe_reverse_dcf_status(m)
        self.assertIn(f"{m.valuation_date_gap_days} day", description)
        # Round-2 correction: no fixed day-count threshold classifies this
        # as "fresh"/"current" -- the description reports the fact only.
        self.assertNotIn("fresh", description.lower())
        self.assertNotIn("current", description.lower())
        self.assertNotIn("stale", description.lower())


class LargeValuationDateGapReverseDCFTests(unittest.TestCase):
    """The SMG-style case named explicitly in the kickoff instruction: a
    SOLVED, meaningful result whose fundamentals snapshot is ~800 days
    older than the market price used. Round-2 correction: this module
    reports that gap as a FACT (day count), never as a "stale"/"current"
    semantic classification -- materiality depends on issuer reporting
    cadence, delinquency, and accounting period type, none of which this
    module has visibility into. `treated_as_meaningful_market_expectation`
    is untouched by the size of the gap: it reflects only the real
    ExpectationsInterpretation's identifiability/applicability, never an
    independent freshness judgment invented by ExpectationsMap itself."""

    def test_large_gap_is_reported_as_a_fact_not_a_classification(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        gap = solve_gap_with_dates(
            bundle, fundamentals_effective_at=utc(2022, 12, 31), fundamentals_publicly_available_at=utc(2023, 2, 1),
            price_date=dt.date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21), as_of=utc(2025, 3, 2),
            model_applicability_assessment=True, model_applicability_rationale="Mature company.",
        )
        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        self.assertGreater(gap.valuation_date_gap_days, 700)

        interpretation = make_expectations_interpretation(bundle, "interp-stale", gap, as_of_time=utc(2025, 3, 3))
        m = _map_from_interpretation(bundle, "map-stale", interpretation, gap, as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5))
        bundle["expectations_maps"].add(m)

        # The gap remains VISIBLE as structured metadata, unconverted...
        self.assertGreater(m.valuation_date_gap_days, 700)
        # ...and treated_as_meaningful_market_expectation is untouched by
        # its size -- it comes only from the real Interpretation, which
        # this large gap never influenced.
        self.assertTrue(m.treated_as_meaningful_market_expectation)
        self.assertEqual(m.treated_as_meaningful_market_expectation, interpretation.treated_as_meaningful_market_expectation)

        description = describe_reverse_dcf_status(m)
        self.assertIn("SOLVED", description)
        self.assertIn(f"{gap.valuation_date_gap_days} day", description)
        # No semantic staleness classification anywhere in the description.
        self.assertNotIn("STALE", description)
        self.assertNotIn("stale", description.lower())
        self.assertNotIn("current", description.lower())
        self.assertNotIn("fresh", description.lower())

    def test_no_fixed_day_threshold_changes_classification_behavior(self) -> None:
        """A gap just under, at, and just over the OLD 180-day cutoff must
        all be described identically in shape -- purely factual, with no
        branch in the code keyed to any day count."""
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        for day_offset, label in ((10, "short"), (180, "at-old-cutoff"), (400, "long")):
            fundamentals_at = utc(2025, 1, 1) - dt.timedelta(days=day_offset)
            gap = solve_gap_with_dates(
                bundle, company_id=f"COMPANY-{label}", security_id=f"SEC-{label}",
                fundamentals_effective_at=fundamentals_at, fundamentals_publicly_available_at=fundamentals_at + dt.timedelta(days=5),
                price_date=dt.date(2025, 1, 1), price_publicly_available_at=utc(2025, 1, 1, 21), as_of=utc(2025, 1, 2),
                model_applicability_assessment=True, model_applicability_rationale="Mature company.",
            )
            interpretation = make_expectations_interpretation(
                bundle, f"interp-{label}", gap, as_of_time=utc(2025, 1, 3),
                company_id=gap.company_id, security_id=gap.security_id,
            )
            m = _map_from_interpretation(
                bundle, f"map-{label}", interpretation, gap,
                company_id=gap.company_id, security_id=gap.security_id,
                as_of_time=utc(2025, 1, 5), detected_at=utc(2025, 1, 5), ingested_at=utc(2025, 1, 5), recorded_at=utc(2025, 1, 5),
            )
            bundle["expectations_maps"].add(m)
            description = describe_reverse_dcf_status(m)
            self.assertIn(f"{m.valuation_date_gap_days} day", description, msg=label)
            self.assertNotIn("stale", description.lower(), msg=label)
            self.assertNotIn("fresh", description.lower(), msg=label)


class InapplicableReverseDCFTests(unittest.TestCase):
    def test_model_inapplicable_is_never_treated_as_meaningful(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        gap = solve_gap_with_dates(
            bundle, fundamentals_effective_at=utc(2024, 12, 31), fundamentals_publicly_available_at=utc(2025, 2, 1),
            price_date=dt.date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21), as_of=utc(2025, 3, 2),
            model_applicability_assessment=False, model_applicability_rationale="Pre-revenue biotech.",
        )
        interpretation = make_expectations_interpretation(bundle, "interp-inapp", gap, as_of_time=utc(2025, 3, 3))
        m = _map_from_interpretation(bundle, "map-inapp", interpretation, gap, as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5))
        bundle["expectations_maps"].add(m)

        self.assertFalse(m.treated_as_meaningful_market_expectation)
        self.assertIn("NOT treated as a meaningful market expectation", describe_reverse_dcf_status(m))


class NoUnsupportedConsensusPromotedToFactTests(unittest.TestCase):
    """The repository must independently re-verify every ReverseDCF-derived
    field against the real ExpectationsGap/ExpectationsInterpretation --
    a map can never claim a fresher, more meaningful, or different status
    than the real Phase 4/5 record actually supports."""

    def test_tampered_meaningful_flag_is_rejected(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        gap = solve_gap_with_dates(
            bundle, fundamentals_effective_at=utc(2024, 12, 31), fundamentals_publicly_available_at=utc(2025, 2, 1),
            price_date=dt.date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21), as_of=utc(2025, 3, 2),
            model_applicability_assessment=False, model_applicability_rationale="Pre-revenue biotech.",
        )
        interpretation = make_expectations_interpretation(bundle, "interp-tamper", gap, as_of_time=utc(2025, 3, 3))
        m = ExpectationsMap(
            map_id="map-tamper", run_id="r", methodology_version="methodology_v2.2",
            company_id="COMPANY-1", security_id="SEC-1",
            expectations_interpretation_id="interp-tamper", research_synthesis_id=None, alternative_hypothesis_ids=(),
            treated_as_meaningful_market_expectation=True,  # real interpretation says False -- must be rejected
            reverse_dcf_gap_status=gap.gap_status, valuation_date_gap_days=gap.valuation_date_gap_days,
            fundamentals_effective_at=gap.fundamentals_effective_at, unresolved_ambiguities=(),
            as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
        )
        with self.assertRaises(ValueError):
            bundle["expectations_maps"].add(m)

    def test_tampered_gap_status_is_rejected(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        gap = solve_gap_with_dates(
            bundle, fundamentals_effective_at=utc(2024, 12, 31), fundamentals_publicly_available_at=utc(2025, 2, 1),
            price_date=dt.date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21), as_of=utc(2025, 3, 2),
            model_applicability_assessment=True, model_applicability_rationale="Mature company.",
        )
        interpretation = make_expectations_interpretation(bundle, "interp-tamper2", gap, as_of_time=utc(2025, 3, 3))
        m = _map_from_interpretation(
            bundle, "map-tamper2", interpretation, gap,
            reverse_dcf_gap_status=GapStatus.INSUFFICIENT_EVIDENCE,  # real status is SOLVED
            as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
        )
        with self.assertRaises(ValueError):
            bundle["expectations_maps"].add(m)

    def test_tampered_valuation_date_gap_days_is_rejected(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        gap = solve_gap_with_dates(
            bundle, fundamentals_effective_at=utc(2022, 12, 31), fundamentals_publicly_available_at=utc(2023, 2, 1),
            price_date=dt.date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21), as_of=utc(2025, 3, 2),
            model_applicability_assessment=True, model_applicability_rationale="Mature company.",
        )
        interpretation = make_expectations_interpretation(bundle, "interp-tamper3", gap, as_of_time=utc(2025, 3, 3))
        m = _map_from_interpretation(
            bundle, "map-tamper3", interpretation, gap,
            valuation_date_gap_days=5,  # laundering a real 791-day gap down to 5 -- must be rejected
            as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5),
        )
        with self.assertRaises(ValueError):
            bundle["expectations_maps"].add(m)

    def test_company_mismatched_interpretation_is_rejected(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        gap = solve_gap_with_dates(
            bundle, company_id="OTHER-COMPANY", security_id="OTHER-SEC",
            fundamentals_effective_at=utc(2024, 12, 31), fundamentals_publicly_available_at=utc(2025, 2, 1),
            price_date=dt.date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21), as_of=utc(2025, 3, 2),
        )
        interpretation = make_expectations_interpretation(bundle, "interp-mismatch", gap, as_of_time=utc(2025, 3, 3))
        m = _map_from_interpretation(bundle, "map-mismatch", interpretation, gap, as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5))
        with self.assertRaises(ValueError):
            bundle["expectations_maps"].add(m)


class AlternativeHypothesisLinkageTests(unittest.TestCase):
    def test_map_can_reference_real_alternative_hypotheses(self) -> None:
        def hyp_fn(inputs):
            return {"hypotheses": [{
                "statement": "Backlog reflects real, binding future revenue.",
                "mechanism": "Contracts carry cancellation penalties.",
                "challenged_consensus_assumption": "The market discounts backlog quality heavily.",
                "required_assumptions": [], "expected_observable_consequences": [], "falsifiers": [],
                "valuation_consequence_if_true": "Currently unquantifiable.",
            }], "unknowns": []}

        bundle = new_hypothesis_bundle(hyp_fn)
        result = bundle["hypothesis_analyst"].generate(
            company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 3, 4), detected_at=utc(2025, 3, 4),
            run_id="run-1", methodology_version="methodology_v2.2",
            model_name="m", model_version="v1", prompt_version="p1",
        )
        hyp = result.hypotheses[0]

        m = _map(bundle, "map-with-hyp", alternative_hypothesis_ids=(hyp.hypothesis_id,), as_of_time=utc(2025, 3, 5), detected_at=utc(2025, 3, 5), ingested_at=utc(2025, 3, 5), recorded_at=utc(2025, 3, 5))
        bundle["expectations_maps"].add(m)
        self.assertEqual(bundle["expectations_maps"].get("map-with-hyp").alternative_hypothesis_ids, (hyp.hypothesis_id,))

    def test_invented_alternative_hypothesis_id_is_rejected(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        m = _map(bundle, "map-ghost-hyp", alternative_hypothesis_ids=("GHOST-HYP",))
        with self.assertRaises(ValueError):
            bundle["expectations_maps"].add(m)


class SerializationPersistenceTests(unittest.TestCase):
    def test_map_can_be_retrieved_after_storage(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        m = _map(bundle, "map-1")
        bundle["expectations_maps"].add(m)
        self.assertEqual(bundle["expectations_maps"].get("map-1"), m)

    def test_for_company_returns_stored_maps(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        bundle["expectations_maps"].add(_map(bundle, "map-1"))
        bundle["expectations_maps"].add(_map(bundle, "map-2", as_of_time=utc(2025, 4, 1), detected_at=utc(2025, 4, 1), ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1)))
        self.assertEqual(len(bundle["expectations_maps"].for_company("COMPANY-1")), 2)

    def test_duplicate_map_id_is_rejected(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: _HYP_OUTPUT)
        m = _map(bundle, "map-1")
        bundle["expectations_maps"].add(m)
        with self.assertRaises(ValueError):
            bundle["expectations_maps"].add(_map(bundle, "map-1"))


if __name__ == "__main__":
    unittest.main()
