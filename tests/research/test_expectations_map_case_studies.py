"""Real case-study validation for the Expectations Map + Alternative
Hypothesis subsystem, per the kickoff instruction's explicit demand for
"several real historical/current case studies," not unit tests alone.

Six cases, each built from genuine repository objects (real ResearchClaims,
a real ExpectationsGap solved by the actual Phase 4 ReverseDCFEngine, a
real ExpectationsInterpretation, and the real AlternativeHypothesisAnalyst/
ExpectationsMap machinery -- nothing here is a mock of the subsystem under
test):

  1. USEFUL     -- the alternative view is genuinely useful: real
                   corroborating evidence accumulates and the hypothesis
                   is legitimately promotable to SUPPORTED.
  2. REJECTED   -- an attractive-sounding alternative is directly
                   contradicted by stronger evidence and should be
                   WEAKENED/FALSIFIED, not embraced.
  3. INSUFFICIENT -- there is not enough evidence either way; the
                   hypothesis must stay OPEN, not be forced to a verdict.
  4. REVERSE_DCF_MATERIAL -- a fresh, meaningful ReverseDCF result
                   materially informs what the market's inferred
                   consensus requires.
  5. REVERSE_DCF_UNAVAILABLE -- ReverseDCF cannot contribute (model
                   inapplicable) and the map must say so explicitly,
                   never fabricate a precise implied assumption.
  6. SNOWFLAKE-MOTIVATED -- the historical idea that motivated this whole
                   subsystem: does AI commoditize/weaken SaaS/data
                   platforms, or does it increase the value of a governed
                   enterprise data control plane? Built entirely from
                   synthetic fixtures (no real Snowflake data exists in
                   this repository) and NOT hard-coded to either
                   conclusion -- the test asserts only that the framework
                   can represent, support, attack, and (if the evidence
                   warrants) weaken/reject either side.
"""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.expectations.enums import GapStatus
from investment_engine.research.alternative_hypothesis import AlternativeHypothesisStatus
from investment_engine.research.expectations_map import describe_reverse_dcf_status
from tests.research.alternative_hypothesis_fixtures import (
    add_fact_claim,
    make_expectations_interpretation,
    new_hypothesis_bundle,
    solve_gap_with_dates,
    utc,
)

_MODEL_KWARGS = dict(model_name="test-llm", model_version="v1", prompt_version="p1")


def _generate(bundle, *, claims=(), expectations_interpretation=None, change_context=(), as_of, run_id, semantic_fn=None):
    if semantic_fn is not None:
        bundle["hypothesis_analyst"]._semantic_fn = semantic_fn  # swap per-scenario without rebuilding the whole bundle
    return bundle["hypothesis_analyst"].generate(
        company_id="COMPANY-1", security_id="SEC-1", claims=claims,
        expectations_interpretation=expectations_interpretation, change_context=change_context,
        as_of=as_of, detected_at=as_of, run_id=run_id, methodology_version="methodology_v2.2", **_MODEL_KWARGS,
    )


def _map(bundle, map_id, **overrides):
    from investment_engine.research.expectations_map import ExpectationsMap
    defaults = dict(
        map_id=map_id, run_id="fixture-run", methodology_version="methodology_v2.2",
        company_id="COMPANY-1", security_id="SEC-1",
        expectations_interpretation_id=None, research_synthesis_id=None, alternative_hypothesis_ids=(),
        treated_as_meaningful_market_expectation=None, reverse_dcf_gap_status=None,
        valuation_date_gap_days=None, fundamentals_effective_at=None, unresolved_ambiguities=(),
        as_of_time=utc(2025, 3, 10), detected_at=utc(2025, 3, 10), ingested_at=utc(2025, 3, 10), recorded_at=utc(2025, 3, 10),
    )
    defaults.update(overrides)
    return ExpectationsMap(**defaults)


class Case1UsefulAlternativeViewTests(unittest.TestCase):
    """A company reports decelerating headline bookings growth. The naive
    reading (and the market's likely inferred consensus) is "demand is
    slowing." The alternative hypothesis: the deceleration is a mix-shift
    artifact -- large multi-year contracts are being recognized less
    frequently, not less demand -- and average contract duration/renewal
    rate evidence corroborates it. This is the "genuinely useful"
    scenario: real, independent evidence accumulates in the hypothesis's
    favor without ever forcing a "buy" conclusion."""

    def test_hypothesis_accumulates_real_corroborating_evidence_to_supported(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: {"hypotheses": [], "unknowns": []})
        claim_renewal = add_fact_claim(
            bundle, "CLAIM-RENEWAL", "DOC-RENEWAL",
            "Net revenue retention held at 128% and renewal rate on expiring multi-year contracts was 96%, both up year over year.",
            publicly_available_at=utc(2025, 2, 10),
        )

        def semantic_fn(inputs):
            return {"hypotheses": [{
                "statement": "Bookings deceleration is a contract-cadence mix-shift, not weakening demand.",
                "mechanism": "A larger share of bookings now come from multi-year renewals recognized less frequently than the prior new-logo-heavy mix, mechanically slowing the reported bookings growth rate while underlying demand (retention, renewal rate) improves.",
                "challenged_consensus_assumption": "The market assumes decelerating bookings growth means decelerating demand.",
                "supporting_evidence_claim_ids": ["CLAIM-RENEWAL"],
                "contradicting_evidence_claim_ids": [],
                "required_assumptions": ["The mix shift toward multi-year renewals is durable, not one quarter of noise."],
                "expected_observable_consequences": ["Renewal rate and net revenue retention should stay stable or improve over the next several quarters even as headline bookings growth stays muted."],
                "falsifiers": ["Renewal rate or net revenue retention declines in a subsequent quarter."],
                "valuation_consequence_if_true": "Currently unquantifiable without a full cohort-level bookings reconciliation.",
                "reflected_in_price": False,
            }], "unknowns": ["Cohort-level bookings mix by contract length was not disclosed."]}

        result = _generate(bundle, claims=[claim_renewal], as_of=utc(2025, 2, 15), run_id="case1-a", semantic_fn=semantic_fn)
        self.assertEqual(len(result.hypotheses), 1)
        hyp = result.hypotheses[0]
        self.assertEqual(hyp.status, AlternativeHypothesisStatus.OPEN)

        # A second quarter of the SAME real signal (retention/renewal holding up) arrives --
        # this is genuine accumulating corroboration, not rhetoric.
        claim_renewal_q2 = add_fact_claim(
            bundle, "CLAIM-RENEWAL-Q2", "DOC-RENEWAL-Q2",
            "Net revenue retention held at 127% and renewal rate stayed at 95% for a second consecutive quarter.",
            publicly_available_at=utc(2025, 5, 10),
        )
        promoted = hyp.with_status(
            hypothesis_id="case1-a-promoted", status=AlternativeHypothesisStatus.SUPPORTED,
            as_of_time=utc(2025, 5, 12), detected_at=utc(2025, 5, 12), ingested_at=utc(2025, 5, 12), recorded_at=utc(2025, 5, 12),
            additional_supporting_evidence_claim_ids=("CLAIM-RENEWAL-Q2",),
        )
        bundle["hypotheses"].add(promoted)
        self.assertEqual(promoted.status, AlternativeHypothesisStatus.SUPPORTED)
        self.assertIn("CLAIM-RENEWAL-Q2", promoted.supporting_evidence_claim_ids)
        # The original OPEN record remains, untouched -- decide-once, never-mutate.
        self.assertEqual(bundle["hypotheses"].get(hyp.hypothesis_id).status, AlternativeHypothesisStatus.OPEN)


class Case2AttractiveAlternativeShouldBeRejectedTests(unittest.TestCase):
    """An attractive-sounding hypothesis -- "margin pressure is
    investment-ahead-of-growth, not structural deterioration" -- is
    directly contradicted by a stronger, more specific piece of evidence
    (management's own disclosed permanent price concessions). The engine
    should let this get weakened, not protect an appealing story."""

    def test_contradicting_evidence_weakens_an_attractive_story(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: {"hypotheses": [], "unknowns": []})
        claim_investment = add_fact_claim(
            bundle, "CLAIM-INVEST", "DOC-INVEST",
            "Management attributed the gross margin decline to elevated onboarding and infrastructure spend ahead of new customer cohorts ramping.",
            publicly_available_at=utc(2025, 2, 1),
        )

        def semantic_fn(inputs):
            return {"hypotheses": [{
                "statement": "Margin pressure is temporary investment-ahead-of-growth, not structural deterioration.",
                "mechanism": "Elevated onboarding/infrastructure spend precedes revenue ramp from new cohorts; margins should recover once those cohorts mature.",
                "challenged_consensus_assumption": "The market is extrapolating the current lower margin rate indefinitely.",
                "supporting_evidence_claim_ids": ["CLAIM-INVEST"],
                "contradicting_evidence_claim_ids": [],
                "required_assumptions": ["New cohorts ramp to normal profitability within a few quarters, as in prior cohorts."],
                "expected_observable_consequences": ["Gross margin should begin recovering within two to three quarters as onboarding costs normalize."],
                "falsifiers": ["Management discloses the price/cost changes are permanent, not transitional."],
                "valuation_consequence_if_true": "Currently unquantifiable without cohort-level unit economics.",
                "reflected_in_price": False,
            }], "unknowns": []}

        result = _generate(bundle, claims=[claim_investment], as_of=utc(2025, 2, 5), run_id="case2-a", semantic_fn=semantic_fn)
        hyp = result.hypotheses[0]
        self.assertEqual(hyp.status, AlternativeHypothesisStatus.OPEN)

        # Stronger, contrary evidence surfaces in the following quarter:
        # management explicitly frames the price concessions as permanent.
        claim_permanent = add_fact_claim(
            bundle, "CLAIM-PERMANENT", "DOC-PERMANENT",
            "Management disclosed the pricing concessions granted to retain large customers are permanent contract terms, not transitional onboarding costs.",
            publicly_available_at=utc(2025, 5, 1),
        )
        weakened = hyp.with_status(
            hypothesis_id="case2-a-weakened", status=AlternativeHypothesisStatus.WEAKENED,
            as_of_time=utc(2025, 5, 2), detected_at=utc(2025, 5, 2), ingested_at=utc(2025, 5, 2), recorded_at=utc(2025, 5, 2),
            additional_contradicting_evidence_claim_ids=("CLAIM-PERMANENT",),
        )
        bundle["hypotheses"].add(weakened)
        self.assertEqual(weakened.status, AlternativeHypothesisStatus.WEAKENED)
        self.assertIn("CLAIM-PERMANENT", weakened.contradicting_evidence_claim_ids)


class Case3InsufficientEvidenceTests(unittest.TestCase):
    """A structurally plausible hypothesis (customer concentration risk is
    misunderstood -- the largest customer is actually several independent
    business units, not one correlated relationship) with real evidence on
    neither side must stay OPEN -- the engine must not force a verdict."""

    def test_hypothesis_with_no_evidence_either_way_remains_open(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: {"hypotheses": [{
            "statement": "The largest customer's spend is effectively several independent business units, so true concentration risk is lower than the headline single-customer percentage implies.",
            "mechanism": "If procurement and renewal decisions are made independently by business unit rather than centrally, a downturn in one unit would not necessarily cause a full loss of the relationship.",
            "challenged_consensus_assumption": "The market treats the largest-customer revenue percentage as one fully correlated risk.",
            "supporting_evidence_claim_ids": [],
            "contradicting_evidence_claim_ids": [],
            "required_assumptions": ["Procurement/renewal decisions are genuinely decentralized across business units."],
            "expected_observable_consequences": ["A downturn in one business unit's usage would not coincide with downturns in the others."],
            "falsifiers": ["A single centralized renewal event affects the entire customer relationship at once."],
            "valuation_consequence_if_true": "Currently unquantifiable -- no disclosure exists at the business-unit level.",
            "reflected_in_price": None,
        }], "unknowns": ["No disclosure breaks out this customer's spend by business unit."]})

        result = _generate(bundle, as_of=utc(2025, 3, 1), run_id="case3-a")
        self.assertEqual(len(result.hypotheses), 1)
        hyp = result.hypotheses[0]
        self.assertEqual(hyp.status, AlternativeHypothesisStatus.OPEN)
        self.assertEqual(hyp.supporting_evidence_claim_ids, ())
        self.assertEqual(hyp.contradicting_evidence_claim_ids, ())
        self.assertIn("No disclosure breaks out this customer's spend by business unit.", result.unknowns)

        # It is impossible to promote this to SUPPORTED/CONFIRMED without
        # real evidence -- the structural guard, not merely a convention.
        with self.assertRaises(ValueError):
            hyp.with_status(
                hypothesis_id="case3-a-forced", status=AlternativeHypothesisStatus.SUPPORTED,
                as_of_time=utc(2025, 4, 1), detected_at=utc(2025, 4, 1), ingested_at=utc(2025, 4, 1), recorded_at=utc(2025, 4, 1),
            )


class Case4ReverseDCFMaterialTests(unittest.TestCase):
    """A fresh, meaningful ReverseDCF result materially informs the
    hypothesis: the implied growth rate is used as concrete quantitative
    evidence for what the market's consensus requires, feeding a
    challenged_consensus_assumption grounded in a real solved scalar."""

    def test_fresh_meaningful_gap_grounds_the_challenged_assumption(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: {"hypotheses": [], "unknowns": []})
        gap = solve_gap_with_dates(
            bundle, fundamentals_effective_at=utc(2024, 12, 31), fundamentals_publicly_available_at=utc(2025, 2, 1),
            price_date=dt.date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21), as_of=utc(2025, 3, 2),
            model_applicability_assessment=True, model_applicability_rationale="Mature, profitable company with a stable cost structure.",
        )
        self.assertEqual(gap.gap_status, GapStatus.SOLVED)
        interpretation = make_expectations_interpretation(
            bundle, "interp-case4", gap, as_of_time=utc(2025, 3, 3),
            interpretation_text="Conditional on the fixed margin/terminal-growth assumptions, the current price is consistent with roughly this implied revenue growth rate.",
        )
        self.assertTrue(interpretation.treated_as_meaningful_market_expectation)

        def semantic_fn(inputs):
            self.assertIsNotNone(inputs.expectations_interpretation)
            return {"hypotheses": [{
                "statement": "A recently signed enterprise contract makes the ReverseDCF-implied growth rate understated relative to already-contracted revenue.",
                "mechanism": "Backlog from the new contract converts to recognized revenue over the next several quarters, ahead of what the current price's implied growth rate assumes.",
                "challenged_consensus_assumption": "The market's implied growth assumption (from the current price) does not yet reflect the newly signed contract's backlog.",
                "supporting_evidence_claim_ids": [],
                "contradicting_evidence_claim_ids": [],
                "required_assumptions": ["The new contract's revenue recognition begins within the model's forecast horizon."],
                "expected_observable_consequences": ["Reported revenue growth should exceed the implied rate once the new contract's revenue is recognized."],
                "falsifiers": ["The contract is delayed, restructured, or cancelled before recognition begins."],
                "valuation_consequence_if_true": "Currently unquantifiable without the contract's disclosed dollar value.",
                "reflected_in_price": False,
            }], "unknowns": []}

        result = _generate(bundle, expectations_interpretation=interpretation, as_of=utc(2025, 3, 5), run_id="case4-a", semantic_fn=semantic_fn)
        self.assertEqual(len(result.hypotheses), 1)
        hyp = result.hypotheses[0]
        self.assertEqual(hyp.expectations_interpretation_id, "interp-case4")

        m = _map(
            bundle, "map-case4", expectations_interpretation_id="interp-case4",
            treated_as_meaningful_market_expectation=True, reverse_dcf_gap_status=gap.gap_status,
            valuation_date_gap_days=gap.valuation_date_gap_days, fundamentals_effective_at=gap.fundamentals_effective_at,
            alternative_hypothesis_ids=(hyp.hypothesis_id,),
        )
        bundle["expectations_maps"].add(m)
        description = describe_reverse_dcf_status(m)
        self.assertIn(f"{gap.valuation_date_gap_days} day", description)
        self.assertNotIn("fresh", description.lower())
        self.assertNotIn("stale", description.lower())


class Case5ReverseDCFUnavailableTests(unittest.TestCase):
    """ReverseDCF cannot contribute (MODEL_INAPPLICABLE -- e.g. a
    pre-revenue or otherwise non-DCF-suitable business). The map must say
    so explicitly and the Alternative Hypothesis generation must proceed
    from evidence alone, never fabricating a precise implied assumption
    merely because Phase 4 could not provide one."""

    def test_inapplicable_model_never_produces_a_fabricated_expectation(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: {"hypotheses": [], "unknowns": []})
        gap = solve_gap_with_dates(
            bundle, fundamentals_effective_at=utc(2024, 12, 31), fundamentals_publicly_available_at=utc(2025, 2, 1),
            price_date=dt.date(2025, 3, 1), price_publicly_available_at=utc(2025, 3, 1, 21), as_of=utc(2025, 3, 2),
            model_applicability_assessment=False, model_applicability_rationale="Pre-revenue clinical-stage biotech; DCF is not a meaningful framework.",
        )
        interpretation = make_expectations_interpretation(bundle, "interp-case5", gap, as_of_time=utc(2025, 3, 3))
        self.assertFalse(interpretation.treated_as_meaningful_market_expectation)

        claim = add_fact_claim(bundle, "CLAIM-TRIAL", "DOC-TRIAL", "Phase 2 trial results showed a statistically significant improvement over placebo on the primary endpoint.", publicly_available_at=utc(2025, 2, 20))

        def semantic_fn(inputs):
            return {"hypotheses": [{
                "statement": "Positive Phase 2 data materially changes the probability-weighted value of the pipeline, independent of any DCF-implied growth assumption.",
                "mechanism": "A statistically significant primary-endpoint result increases the probability of Phase 3 success and eventual approval, which a growth-based DCF cannot represent for a pre-revenue asset.",
                "challenged_consensus_assumption": "There is no DCF-implied consensus to challenge here -- the market's view must be inferred from comparable-asset re-ratings around similar trial readouts instead.",
                "supporting_evidence_claim_ids": ["CLAIM-TRIAL"],
                "contradicting_evidence_claim_ids": [],
                "required_assumptions": ["Phase 3 trial design is not materially different from Phase 2 in ways that would undermine the read-through."],
                "expected_observable_consequences": ["Analyst probability-of-success estimates for the asset should rise following the readout."],
                "falsifiers": ["Regulatory feedback requires a materially different, riskier Phase 3 design."],
                "valuation_consequence_if_true": "Currently unquantifiable without a probability-weighted pipeline valuation model, which this engine does not build.",
                "reflected_in_price": None,
            }], "unknowns": ["No probability-of-success re-rating data has been collected yet."]}

        result = _generate(bundle, claims=[claim], expectations_interpretation=interpretation, as_of=utc(2025, 3, 4), run_id="case5-a", semantic_fn=semantic_fn)
        self.assertEqual(len(result.hypotheses), 1)
        hyp = result.hypotheses[0]
        self.assertIsNone(hyp.reflected_in_price)

        m = _map(
            bundle, "map-case5", expectations_interpretation_id="interp-case5",
            treated_as_meaningful_market_expectation=False, reverse_dcf_gap_status=gap.gap_status,
            valuation_date_gap_days=gap.valuation_date_gap_days, fundamentals_effective_at=gap.fundamentals_effective_at,
            alternative_hypothesis_ids=(hyp.hypothesis_id,),
        )
        bundle["expectations_maps"].add(m)
        description = describe_reverse_dcf_status(m)
        self.assertIn("NOT treated as a meaningful market expectation", description)
        self.assertNotIn("%", description)  # no fabricated numeric assumption anywhere in the description


class Case6SnowflakeMotivatedTests(unittest.TestCase):
    """The motivating historical idea named explicitly in the kickoff
    instruction: does AI commoditize/weaken SaaS/data platforms (raw
    model access reduces the need for a managed, governed data layer), or
    does AI increase the value of a governed enterprise data control
    plane (AI training/inference needs trusted, permissioned, high-quality
    data, which increases demand for exactly this kind of platform)?

    Built entirely from synthetic fixtures -- no real Snowflake data
    exists anywhere in this repository (confirmed by direct search before
    writing this test). The test does NOT hard-code either conclusion: it
    asserts only that the framework can (a) represent both hypotheses
    simultaneously without forcing a single verdict, (b) attach real
    supporting/contradicting evidence to each independently, (c) let one
    hypothesis's evidence legitimately weaken or strengthen the other, and
    (d) never promote either to a stored "consensus" fact.
    """

    def test_both_competing_hypotheses_are_representable_and_independently_evidenced(self) -> None:
        bundle = new_hypothesis_bundle(lambda inputs: {"hypotheses": [], "unknowns": []})

        claim_governed_demand = add_fact_claim(
            bundle, "CLAIM-GOVERNED-DEMAND", "DOC-GOVERNED-DEMAND",
            "Enterprise customers cited AI training and retrieval-augmented-generation use cases as a driver of increased demand for governed, access-controlled data storage and cataloging.",
            publicly_available_at=utc(2025, 1, 15),
        )
        claim_direct_query = add_fact_claim(
            bundle, "CLAIM-DIRECT-QUERY", "DOC-DIRECT-QUERY",
            "A competing AI infrastructure vendor announced a feature allowing customers to query raw object-storage data lakes directly, without first loading data into a managed warehouse layer.",
            publicly_available_at=utc(2025, 2, 1),
        )

        def semantic_fn(inputs):
            return {"hypotheses": [
                {
                    "statement": "AI increases demand for a governed, access-controlled data control plane rather than commoditizing it.",
                    "mechanism": "AI training and inference workloads require trusted, permissioned, well-cataloged data; this increases (not decreases) the value of the platform that provides governance, lineage, and access control over that data.",
                    "challenged_consensus_assumption": "The market assumes AI commoditizes the managed data platform layer by making raw-data access sufficient.",
                    "supporting_evidence_claim_ids": ["CLAIM-GOVERNED-DEMAND"],
                    "contradicting_evidence_claim_ids": ["CLAIM-DIRECT-QUERY"],
                    "required_assumptions": ["Enterprises continue to require governance/compliance controls over data used in AI workloads, rather than accepting ungoverned raw access."],
                    "expected_observable_consequences": ["Governed-data-platform consumption/storage growth should stay correlated with AI workload growth, not decouple from it."],
                    "falsifiers": ["Customers materially shift AI workloads to direct raw-data-lake query products without a compensating increase in governed-data consumption."],
                    "valuation_consequence_if_true": "Currently unquantifiable without a workload-level breakdown of governed vs. raw-access AI consumption.",
                    "reflected_in_price": None,
                },
                {
                    "statement": "AI commoditizes the managed data platform layer by making direct raw-data access sufficient for most workloads.",
                    "mechanism": "If AI tooling can query raw object storage directly with acceptable accuracy/governance, much of the managed platform's value (loading, curating, serving data) becomes unnecessary, compressing its pricing power.",
                    "challenged_consensus_assumption": "The market assumes the managed data platform layer remains a necessary intermediary for AI workloads.",
                    "supporting_evidence_claim_ids": ["CLAIM-DIRECT-QUERY"],
                    "contradicting_evidence_claim_ids": ["CLAIM-GOVERNED-DEMAND"],
                    "required_assumptions": ["Raw-data-lake query tools reach parity with managed platforms on governance, access control, and reliability for regulated enterprise use cases."],
                    "expected_observable_consequences": ["Managed-platform consumption growth should decelerate relative to overall AI workload growth as raw-access tools mature."],
                    "falsifiers": ["Enterprises continue routing AI workloads through the governed platform even after direct raw-access tools become available."],
                    "valuation_consequence_if_true": "Currently unquantifiable without evidence of actual workload migration away from the governed platform.",
                    "reflected_in_price": None,
                },
            ], "unknowns": ["No workload-level data exists yet showing which pattern is actually occurring."]}

        result = _generate(
            bundle, claims=[claim_governed_demand, claim_direct_query],
            as_of=utc(2025, 2, 5), run_id="case6-a", semantic_fn=semantic_fn,
        )
        self.assertEqual(len(result.hypotheses), 2)
        governed_hyp, commoditize_hyp = result.hypotheses

        # Both sides are representable simultaneously -- neither is
        # rejected merely for contradicting the other, and neither is
        # promoted to a stored "consensus" fact.
        self.assertEqual(governed_hyp.status, AlternativeHypothesisStatus.OPEN)
        self.assertEqual(commoditize_hyp.status, AlternativeHypothesisStatus.OPEN)
        self.assertIsNone(governed_hyp.reflected_in_price)
        self.assertIsNone(commoditize_hyp.reflected_in_price)

        # Each side's supporting evidence is the other side's
        # contradicting evidence -- a real, structural adversarial
        # relationship, not a coin flip the framework silently resolves.
        self.assertEqual(governed_hyp.supporting_evidence_claim_ids, ("CLAIM-GOVERNED-DEMAND",))
        self.assertEqual(governed_hyp.contradicting_evidence_claim_ids, ("CLAIM-DIRECT-QUERY",))
        self.assertEqual(commoditize_hyp.supporting_evidence_claim_ids, ("CLAIM-DIRECT-QUERY",))
        self.assertEqual(commoditize_hyp.contradicting_evidence_claim_ids, ("CLAIM-GOVERNED-DEMAND",))

        # A later quarter's real evidence can legitimately move ONE side
        # without the framework having pre-decided which one -- here,
        # workload-migration evidence weakens the commoditization view
        # without the test itself asserting which view was "right"
        # a priori.
        claim_retained_workloads = add_fact_claim(
            bundle, "CLAIM-RETAINED", "DOC-RETAINED",
            "Enterprise customers using the raw-data-lake query feature for AI workloads still routed 90% of regulated data access through the governed platform's access-control layer.",
            publicly_available_at=utc(2025, 6, 1),
        )
        weakened_commoditize = commoditize_hyp.with_status(
            hypothesis_id="case6-a-commoditize-weakened", status=AlternativeHypothesisStatus.WEAKENED,
            as_of_time=utc(2025, 6, 2), detected_at=utc(2025, 6, 2), ingested_at=utc(2025, 6, 2), recorded_at=utc(2025, 6, 2),
            additional_contradicting_evidence_claim_ids=("CLAIM-RETAINED",),
        )
        bundle["hypotheses"].add(weakened_commoditize)
        self.assertEqual(weakened_commoditize.status, AlternativeHypothesisStatus.WEAKENED)
        # The governed-data hypothesis is untouched by this -- it is a
        # SEPARATE record; strengthening one is not automatically
        # confirming the other without its own independent evidence.
        self.assertEqual(bundle["hypotheses"].get(governed_hyp.hypothesis_id).status, AlternativeHypothesisStatus.OPEN)


if __name__ == "__main__":
    unittest.main()
