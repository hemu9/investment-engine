"""Tests for `PayoffAssessment`, per
docs/METHOD_CHANGE_RFC_VALIDATED_ASYMMETRY_CLASSIFICATION.md §5
(approved for this slice).
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.underwriting import (
    BranchValuationCitation,
    PayoffAssessment,
    PayoffState,
    ScenarioLabel,
)
from tests.underwriting.fixtures import (
    make_completeness_assessment,
    make_full_branch_citations,
    make_payoff_assessment,
    make_ready_causal_analysis,
    make_scenario_set,
    new_underwriting_bundle,
    utc,
)


def _citation(**overrides) -> BranchValuationCitation:
    defaults = dict(scenario_branch_id="SS-1-BASE", valuation_range=(28.0, 40.0))
    defaults.update(overrides)
    return BranchValuationCitation(**defaults)


def _standalone_assessment(**overrides) -> PayoffAssessment:
    defaults = dict(
        payoff_assessment_id="PA-STANDALONE", scenario_set_id="SS-STANDALONE",
        state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE,
        compared_branch_valuation_ranges={}, scenario_completeness_assessment_id=None,
        rationale="Insufficient evidence to judge asymmetry.",
        as_of_time=utc(2025, 1, 3), detected_at=utc(2025, 1, 3), ingested_at=utc(2025, 1, 3), recorded_at=utc(2025, 1, 3),
    )
    defaults.update(overrides)
    return PayoffAssessment(**defaults)


class BranchValuationCitationTests(unittest.TestCase):
    def test_valid_citation_is_accepted(self) -> None:
        citation = _citation()
        self.assertEqual(citation.valuation_range, (28.0, 40.0))

    def test_blank_scenario_branch_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _citation(scenario_branch_id="  ")

    def test_inverted_range_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _citation(valuation_range=(40.0, 28.0))

    def test_non_finite_bound_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _citation(valuation_range=(float("nan"), 40.0))

    def test_none_range_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _citation(valuation_range=None)


class PayoffAssessmentConstructionTests(unittest.TestCase):
    def test_indeterminate_with_no_citations_is_accepted(self) -> None:
        assessment = _standalone_assessment()
        self.assertEqual(assessment.state, PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE)
        self.assertEqual(dict(assessment.compared_branch_valuation_ranges), {})

    def test_indeterminate_with_partial_citations_is_accepted(self) -> None:
        # An honest partial citation -- e.g. "here is what we DO have,
        # but it's not enough" -- is a legitimate INDETERMINATE record.
        assessment = _standalone_assessment(compared_branch_valuation_ranges={ScenarioLabel.BASE: _citation()})
        self.assertEqual(set(assessment.compared_branch_valuation_ranges), {ScenarioLabel.BASE})

    def test_favorable_asymmetry_requires_all_three_branch_citations(self) -> None:
        with self.assertRaises(ValueError):
            _standalone_assessment(
                state=PayoffState.FAVORABLE_ASYMMETRY,
                compared_branch_valuation_ranges={ScenarioLabel.BASE: _citation()},
                scenario_completeness_assessment_id="SCA-1",
            )

    def test_symmetric_or_unfavorable_requires_all_three_branch_citations(self) -> None:
        with self.assertRaises(ValueError):
            _standalone_assessment(
                state=PayoffState.SYMMETRIC_OR_UNFAVORABLE,
                compared_branch_valuation_ranges={ScenarioLabel.BASE: _citation(), ScenarioLabel.BULL: _citation()},
                scenario_completeness_assessment_id="SCA-1",
            )

    def test_favorable_asymmetry_requires_a_completeness_assessment_id(self) -> None:
        with self.assertRaises(ValueError):
            _standalone_assessment(
                state=PayoffState.FAVORABLE_ASYMMETRY,
                compared_branch_valuation_ranges={label: _citation() for label in ScenarioLabel},
                scenario_completeness_assessment_id=None,
            )

    def test_favorable_asymmetry_with_full_citations_and_completeness_id_is_accepted(self) -> None:
        assessment = _standalone_assessment(
            state=PayoffState.FAVORABLE_ASYMMETRY,
            compared_branch_valuation_ranges={
                ScenarioLabel.BULL: _citation(scenario_branch_id="SS-1-BULL", valuation_range=(40.0, 55.0)),
                ScenarioLabel.BASE: _citation(),
                ScenarioLabel.BEAR: _citation(scenario_branch_id="SS-1-BEAR", valuation_range=(15.0, 25.0)),
            },
            scenario_completeness_assessment_id="SCA-1",
        )
        self.assertEqual(assessment.state, PayoffState.FAVORABLE_ASYMMETRY)

    def test_blank_payoff_assessment_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _standalone_assessment(payoff_assessment_id="")

    def test_blank_scenario_set_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _standalone_assessment(scenario_set_id="")

    def test_blank_rationale_is_rejected_even_for_indeterminate(self) -> None:
        with self.assertRaises(ValueError):
            _standalone_assessment(rationale="")

    def test_non_payoff_state_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _standalone_assessment(state="FAVORABLE_ASYMMETRY")

    def test_non_scenario_label_citation_key_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _standalone_assessment(compared_branch_valuation_ranges={"BASE": _citation()})

    def test_non_citation_value_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _standalone_assessment(compared_branch_valuation_ranges={ScenarioLabel.BASE: (28.0, 40.0)})

    def test_blank_scenario_completeness_assessment_id_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _standalone_assessment(scenario_completeness_assessment_id="   ")

    def test_naive_datetime_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            _standalone_assessment(as_of_time=dt.datetime(2025, 1, 3))

    def test_citation_mapping_is_immutable(self) -> None:
        assessment = _standalone_assessment(compared_branch_valuation_ranges={ScenarioLabel.BASE: _citation()})
        with self.assertRaises(TypeError):
            assessment.compared_branch_valuation_ranges[ScenarioLabel.BULL] = _citation()

    def test_mutating_the_caller_dict_after_construction_does_not_affect_the_assessment(self) -> None:
        source = {ScenarioLabel.BASE: _citation()}
        assessment = _standalone_assessment(compared_branch_valuation_ranges=source)
        source[ScenarioLabel.BULL] = _citation()
        self.assertEqual(set(assessment.compared_branch_valuation_ranges), {ScenarioLabel.BASE})


class PayoffAssessmentRepositoryHappyPathTests(unittest.TestCase):
    def _ready_scenario_set(self, bundle, *, scenario_set_id="SS-1", as_of=utc(2025, 1, 2)):
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        return make_scenario_set(bundle, scenario_set_id, causal_analysis_id="CA-1", as_of=as_of)

    def test_favorable_assessment_with_real_citations_and_completeness_persists(self) -> None:
        bundle = new_underwriting_bundle()
        scenario_set = self._ready_scenario_set(bundle)
        completeness = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
        assessment = make_payoff_assessment(
            bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 4),
            scenario_completeness_assessment_id=completeness.completeness_assessment_id,
        )
        self.assertIs(bundle["payoffs"].get("PA-1"), assessment)
        self.assertEqual(set(assessment.compared_branch_valuation_ranges), set(ScenarioLabel))

    def test_indeterminate_assessment_needs_no_scenario_set_prerequisites(self) -> None:
        bundle = new_underwriting_bundle()
        self._ready_scenario_set(bundle)
        assessment = make_payoff_assessment(
            bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3),
            state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE,
            compared_branch_valuation_ranges={}, scenario_completeness_assessment_id=None,
            rationale="No completeness review exists yet.",
        )
        self.assertEqual(assessment.state, PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE)

    def test_multiple_assessments_for_the_same_scenario_set_are_both_retained(self) -> None:
        bundle = new_underwriting_bundle()
        self._ready_scenario_set(bundle)
        completeness = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
        first = make_payoff_assessment(
            bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 4),
            scenario_completeness_assessment_id=completeness.completeness_assessment_id,
        )
        second = make_payoff_assessment(
            bundle, "PA-2", scenario_set_id="SS-1", as_of=utc(2025, 2, 1),
            state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE,
            compared_branch_valuation_ranges={}, scenario_completeness_assessment_id=None,
            rationale="New evidence reopened the question.",
        )
        # PayoffAssessment carries a Mapping field, so (like
        # ExternalValidationProfile elsewhere in this codebase) it is not
        # hashable -- compare by id rather than via a set of instances.
        stored_ids = {a.payoff_assessment_id for a in bundle["payoffs"].for_scenario_set("SS-1")}
        self.assertEqual(stored_ids, {first.payoff_assessment_id, second.payoff_assessment_id})

    def test_duplicate_payoff_assessment_id_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        self._ready_scenario_set(bundle)
        completeness = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
        make_payoff_assessment(
            bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 4),
            scenario_completeness_assessment_id=completeness.completeness_assessment_id,
        )
        with self.assertRaises(ValueError):
            make_payoff_assessment(
                bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 4),
                scenario_completeness_assessment_id=completeness.completeness_assessment_id,
            )


class PayoffAssessmentMissingEvidenceTests(unittest.TestCase):
    """§ task item 1: missing prerequisites must produce
    INDETERMINATE_INSUFFICIENT_EVIDENCE -- never an unfavorable default;
    the repository REFUSES a determinate assertion outright rather than
    silently downgrading it."""

    def test_missing_scenario_set_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        with self.assertRaises(ValueError):
            make_payoff_assessment(
                bundle, "PA-1", scenario_set_id="DOES-NOT-EXIST", as_of=utc(2025, 1, 3),
                state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE,
                compared_branch_valuation_ranges={}, scenario_completeness_assessment_id=None,
                rationale="Scenario set does not exist.",
            )

    def test_favorable_assertion_when_a_branch_lacks_a_valuation_range_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        from tests.underwriting.fixtures import make_bull_base_bear_branches

        bull, base, bear = make_bull_base_bear_branches(id_prefix="SS-1")
        bear = type(bear)(**{**bear.__dict__, "valuation_range": None, "valuation_method": None})
        scenario_set = make_scenario_set(
            bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2), branches=(bull, base, bear),
        )
        completeness = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
        with self.assertRaises(ValueError):
            make_payoff_assessment(
                bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 4),
                state=PayoffState.FAVORABLE_ASYMMETRY,
                compared_branch_valuation_ranges={
                    ScenarioLabel.BULL: BranchValuationCitation(scenario_branch_id=bull.scenario_branch_id, valuation_range=bull.valuation_range),
                    ScenarioLabel.BASE: BranchValuationCitation(scenario_branch_id=base.scenario_branch_id, valuation_range=base.valuation_range),
                    ScenarioLabel.BEAR: BranchValuationCitation(scenario_branch_id=bear.scenario_branch_id, valuation_range=(1.0, 2.0)),
                },
                scenario_completeness_assessment_id=completeness.completeness_assessment_id,
            )

    def test_favorable_assertion_without_any_completeness_assessment_on_file_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        scenario_set = make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        with self.assertRaises(ValueError):
            make_payoff_assessment(
                bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 4),
                state=PayoffState.FAVORABLE_ASYMMETRY,
                compared_branch_valuation_ranges=make_full_branch_citations(scenario_set),
                scenario_completeness_assessment_id=None,
            )

    def test_favorable_assertion_citing_a_nonexistent_completeness_assessment_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        scenario_set = make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        with self.assertRaises(ValueError):
            make_payoff_assessment(
                bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 4),
                state=PayoffState.FAVORABLE_ASYMMETRY,
                compared_branch_valuation_ranges=make_full_branch_citations(scenario_set),
                scenario_completeness_assessment_id="DOES-NOT-EXIST",
            )


class PayoffAssessmentCrossScenarioReferenceTests(unittest.TestCase):
    """§ task item 1: unambiguous branch citation and completeness
    cross-checking -- never trust a caller-supplied scenario_branch_id
    or a completeness assessment belonging to a DIFFERENT scenario set."""

    def test_citation_with_wrong_scenario_branch_id_for_its_label_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        scenario_set = make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        completeness = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
        citations = make_full_branch_citations(scenario_set)
        citations[ScenarioLabel.BASE] = BranchValuationCitation(
            scenario_branch_id="SOME-OTHER-BRANCH-ID", valuation_range=citations[ScenarioLabel.BASE].valuation_range,
        )
        with self.assertRaises(ValueError):
            make_payoff_assessment(
                bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 4),
                compared_branch_valuation_ranges=citations,
                scenario_completeness_assessment_id=completeness.completeness_assessment_id,
            )

    def test_citation_with_valuation_range_not_matching_the_real_branch_is_rejected(self) -> None:
        # Same real scenario_branch_id, but a different (fabricated)
        # valuation_range -- must still be rejected, since the id alone
        # is not trusted as sufficient proof of an honest citation.
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        scenario_set = make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        completeness = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
        citations = make_full_branch_citations(scenario_set)
        real_id = citations[ScenarioLabel.BASE].scenario_branch_id
        citations[ScenarioLabel.BASE] = BranchValuationCitation(scenario_branch_id=real_id, valuation_range=(999.0, 1000.0))
        with self.assertRaises(ValueError):
            make_payoff_assessment(
                bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 4),
                compared_branch_valuation_ranges=citations,
                scenario_completeness_assessment_id=completeness.completeness_assessment_id,
            )

    def test_citation_borrowed_from_a_different_scenario_set_with_colliding_branch_id_is_rejected(self) -> None:
        # Two different ScenarioSets whose BASE branches happen to share
        # the exact same scenario_branch_id string (nothing in the
        # schema forbids this) -- the citation must still be checked
        # against the ACTUAL referenced ScenarioSet's own BASE branch,
        # never merely "does this id exist somewhere".
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_ready_causal_analysis(bundle, "CA-2", as_of=utc(2025, 1, 1))
        from tests.underwriting.fixtures import make_bull_base_bear_branches

        colliding_id = "SHARED-BASE-ID"
        bull_a, base_a, bear_a = make_bull_base_bear_branches(id_prefix="SS-A")
        base_a = type(base_a)(**{**base_a.__dict__, "scenario_branch_id": colliding_id})
        scenario_set_a = make_scenario_set(bundle, "SS-A", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2), branches=(bull_a, base_a, bear_a))

        bull_b, base_b, bear_b = make_bull_base_bear_branches(id_prefix="SS-B")
        base_b = type(base_b)(**{**base_b.__dict__, "scenario_branch_id": colliding_id, "valuation_range": (999.0, 1000.0)})
        scenario_set_b = make_scenario_set(bundle, "SS-B", causal_analysis_id="CA-2", as_of=utc(2025, 1, 2), branches=(bull_b, base_b, bear_b))

        completeness_a = make_completeness_assessment(bundle, "SCA-A", scenario_set_id="SS-A", as_of=utc(2025, 1, 3))

        # Cite scenario_set_a's real ids, but with scenario_set_b's BASE
        # valuation_range -- both individually "real" ids/values, just
        # not consistent with the SAME scenario set's own BASE branch.
        citations = make_full_branch_citations(scenario_set_a)
        citations[ScenarioLabel.BASE] = BranchValuationCitation(scenario_branch_id=colliding_id, valuation_range=(999.0, 1000.0))
        with self.assertRaises(ValueError):
            make_payoff_assessment(
                bundle, "PA-1", scenario_set_id="SS-A", as_of=utc(2025, 1, 4),
                compared_branch_valuation_ranges=citations,
                scenario_completeness_assessment_id=completeness_a.completeness_assessment_id,
            )

    def test_completeness_assessment_belonging_to_a_different_scenario_set_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_ready_causal_analysis(bundle, "CA-2", as_of=utc(2025, 1, 1))
        scenario_set_a = make_scenario_set(bundle, "SS-A", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        make_scenario_set(bundle, "SS-B", causal_analysis_id="CA-2", as_of=utc(2025, 1, 2))
        completeness_b = make_completeness_assessment(bundle, "SCA-B", scenario_set_id="SS-B", as_of=utc(2025, 1, 3))
        with self.assertRaises(ValueError):
            make_payoff_assessment(
                bundle, "PA-1", scenario_set_id="SS-A", as_of=utc(2025, 1, 4),
                compared_branch_valuation_ranges=make_full_branch_citations(scenario_set_a),
                scenario_completeness_assessment_id=completeness_b.completeness_assessment_id,
            )


class PayoffAssessmentHistoricalLeakageAndTemporalTests(unittest.TestCase):
    def test_payoff_assessment_before_its_scenario_set_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 10))
        with self.assertRaises(ValueError):
            make_payoff_assessment(
                bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 1),
                state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE,
                compared_branch_valuation_ranges={}, scenario_completeness_assessment_id=None,
                rationale="Predates its own ScenarioSet.",
            )

    def test_payoff_assessment_before_its_cited_completeness_assessment_is_rejected(self) -> None:
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        completeness = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 6, 1))
        with self.assertRaises(ValueError):
            make_payoff_assessment(
                bundle, "PA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3),
                scenario_completeness_assessment_id=completeness.completeness_assessment_id,
            )


class PayoffAssessmentRepositoryTamperingTests(unittest.TestCase):
    def _ready_bundle_with_completeness(self):
        bundle = new_underwriting_bundle()
        make_ready_causal_analysis(bundle, "CA-1", as_of=utc(2025, 1, 1))
        scenario_set = make_scenario_set(bundle, "SS-1", causal_analysis_id="CA-1", as_of=utc(2025, 1, 2))
        completeness = make_completeness_assessment(bundle, "SCA-1", scenario_set_id="SS-1", as_of=utc(2025, 1, 3))
        return bundle, scenario_set, completeness

    def test_repository_rejects_state_tampered_to_favorable_after_construction(self) -> None:
        bundle, scenario_set, completeness = self._ready_bundle_with_completeness()
        assessment = PayoffAssessment(
            payoff_assessment_id="PA-1", scenario_set_id="SS-1",
            state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE,
            compared_branch_valuation_ranges={}, scenario_completeness_assessment_id=None,
            rationale="Genuinely undetermined.",
            as_of_time=utc(2025, 1, 4), detected_at=utc(2025, 1, 4), ingested_at=utc(2025, 1, 4), recorded_at=utc(2025, 1, 4),
        )
        object.__setattr__(assessment, "state", PayoffState.FAVORABLE_ASYMMETRY)
        with self.assertRaises(ValueError):
            bundle["payoffs"].add(assessment)

    def test_repository_rejects_scenario_set_id_tampered_after_construction(self) -> None:
        bundle, scenario_set, completeness = self._ready_bundle_with_completeness()
        assessment = PayoffAssessment(
            payoff_assessment_id="PA-1", scenario_set_id="SS-1",
            state=PayoffState.INDETERMINATE_INSUFFICIENT_EVIDENCE,
            compared_branch_valuation_ranges={}, scenario_completeness_assessment_id=None,
            rationale="Genuinely undetermined.",
            as_of_time=utc(2025, 1, 4), detected_at=utc(2025, 1, 4), ingested_at=utc(2025, 1, 4), recorded_at=utc(2025, 1, 4),
        )
        object.__setattr__(assessment, "scenario_set_id", "DOES-NOT-EXIST")
        with self.assertRaises(ValueError):
            bundle["payoffs"].add(assessment)

    def test_repository_rejects_a_citation_tampered_to_mismatch_after_construction(self) -> None:
        bundle, scenario_set, completeness = self._ready_bundle_with_completeness()
        citations = make_full_branch_citations(scenario_set)
        assessment = PayoffAssessment(
            payoff_assessment_id="PA-1", scenario_set_id="SS-1", state=PayoffState.FAVORABLE_ASYMMETRY,
            compared_branch_valuation_ranges=citations, scenario_completeness_assessment_id=completeness.completeness_assessment_id,
            rationale="Favorable.",
            as_of_time=utc(2025, 1, 4), detected_at=utc(2025, 1, 4), ingested_at=utc(2025, 1, 4), recorded_at=utc(2025, 1, 4),
        )
        tampered = BranchValuationCitation(scenario_branch_id=citations[ScenarioLabel.BASE].scenario_branch_id, valuation_range=(1.0, 2.0))
        # MappingProxyType has no public mutation API; simulate tampering
        # by replacing the whole field via object.__setattr__, matching
        # how every other repository tampering test in this codebase
        # reaches past a frozen dataclass's immutability.
        object.__setattr__(assessment, "compared_branch_valuation_ranges", {**dict(citations), ScenarioLabel.BASE: tampered})
        with self.assertRaises(ValueError):
            bundle["payoffs"].add(assessment)


if __name__ == "__main__":
    unittest.main()
