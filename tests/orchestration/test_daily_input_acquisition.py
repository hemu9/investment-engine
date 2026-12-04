"""`orchestration.daily_input_acquisition` -- the smallest production-grade
daily input acquisition layer immediately upstream of
`orchestration.daily_engine.run_daily_engine()`. Each test class below
corresponds to one of the task's own 11 acceptance cases, named
identically for traceability.

Real data, not only toy objects: `Case2`/`Case3`/`Case10`/`Case11` reuse
the REAL, verified SEC XBRL companyconcept responses already frozen in
`tests/point_in_time/test_market_data.py` (Merck & Co., CIK 310158; Scotts
Miracle-Gro, CIK 825542) -- fetched directly from data.sec.gov and
reproduced verbatim there. `FakeXbrlFetcher` supplies them in place of a
live network call, exactly `test_market_data_integration.py`'s own
pre-existing convention.
"""

from __future__ import annotations

import dataclasses
import unittest

from investment_engine.change_discovery import ChangeFamily, ComparabilityStatus
from investment_engine.forecasts import EventResolutionStatus
from investment_engine.orchestration import (
    FailureCategory,
    RequestOutcomeStatus,
    UnstructuredEvidenceOutcomeStatus,
    assemble_daily_engine_inputs,
    assemble_universe,
    run_daily_engine,
)
from investment_engine.point_in_time.documents import RawDocumentContent, SourceDocument
from investment_engine.research.claims import EvidenceReference

from tests.orchestration.fixtures import (
    add_fact_claim,
    add_definition,
    build_grounded_thesis_version,
    build_ungrounded_thesis_version,
    make_document,
    make_fact_observation,
    seed_synthetic_xbrl_annual_revenue,
    new_daily_engine_bundle,
    repos_from_bundle,
    ten_percent_materiality_rule,
    utc,
)
from tests.point_in_time.test_market_data import (
    REAL_ACCEPTED_AT,
    REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE,
    REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE,
    REAL_SMG_REVENUES_STALE_RESPONSE,
)

_MERCK_CIK = 310158
_SMG_CIK = 825542
_METRIC_FAMILY = {"REVENUE": ChangeFamily.DEMAND, "DILUTED_SHARES_OUTSTANDING": ChangeFamily.CAPITAL_ALLOCATION}

# Locally-defined, synthetic fixture -- deliberately NOT sourced from
# tests/point_in_time/test_market_data.py (nothing here traces back to
# any real filing or to the excluded valuation-lineage commit that once
# defined an equivalent fixture there). Same shape a real SEC XBRL
# companyconcept response takes (see FakeXbrlFetcher's own docstring):
# one ANNUAL-duration fact (364-366 days) and one QUARTER-duration fact
# (89-92 days) for Merck's WeightedAverageNumberOfDilutedSharesOutstanding
# tag, matching market_data.py's own period-length classification so
# Case3 below still routes them to "DILUTED_SHARES_OUTSTANDING" and
# "DILUTED_SHARES_OUTSTANDING_QUARTERLY" respectively. Accession numbers,
# dates, and share counts are independently chosen, not derived from any
# real Merck filing.
SYNTHETIC_DILUTED_SHARES_ANNUAL_AND_QUARTERLY_RESPONSE = {
    "cik": _MERCK_CIK, "taxonomy": "us-gaap", "tag": "WeightedAverageNumberOfDilutedSharesOutstanding",
    "entityName": "Synthetic test fixture -- not a real SEC filing",
    "units": {"shares": [
        {"start": "2024-01-01", "end": "2024-12-31", "val": 803000000, "accn": "0001199999-25-000099", "fy": 2024, "fp": "FY", "form": "10-K", "filed": "2025-02-20"},
        {"start": "2025-04-01", "end": "2025-06-30", "val": 799500000, "accn": "0001199999-25-000155", "fy": 2025, "fp": "Q2", "form": "10-Q", "filed": "2025-08-05"},
    ]},
}
SYNTHETIC_DILUTED_SHARES_ACCEPTED_AT = {
    "0001199999-25-000099": utc(2025, 2, 20, 21, 0, 0),
    "0001199999-25-000155": utc(2025, 8, 5, 21, 0, 0),
}


class FakeXbrlFetcher:
    """Deterministic, frozen-response fake -- never touches the network.
    `concept_responses` maps `(cik, taxonomy, concept) -> response-or-None`;
    any pair not present is treated as `None` (concept not populated for
    that issuer), exactly a real fetch's own honest "nothing here" result."""

    def __init__(self, concept_responses: dict, filing_accepted_at: dict):
        self._concept_responses = concept_responses
        self._filing_accepted_at = filing_accepted_at

    def fetch_concept(self, cik, taxonomy, concept):
        return self._concept_responses.get((cik, taxonomy, concept))

    def fetch_filing_accepted_at(self, cik, accession_number):
        return self._filing_accepted_at.get(accession_number)


class RaisingXbrlFetcher:
    """A fetcher that fails for one specific CIK -- used to demonstrate
    per-company failure isolation without a real network dependency."""

    def __init__(self, failing_cik: int, delegate):
        self._failing_cik = failing_cik
        self._delegate = delegate

    def fetch_concept(self, cik, taxonomy, concept):
        if cik == self._failing_cik:
            raise ConnectionError("simulated network failure")
        return self._delegate.fetch_concept(cik, taxonomy, concept)

    def fetch_filing_accepted_at(self, cik, accession_number):
        if cik == self._failing_cik:
            raise ConnectionError("simulated network failure")
        return self._delegate.fetch_filing_accepted_at(cik, accession_number)


def _fake_extraction_fn(raw_content):
    """A minimal, deterministic stand-in for a real LLM extraction call --
    always returns exactly one well-formed FACT claim, citing the
    document itself. Never wired in as a production default anywhere in
    `daily_input_acquisition.py` -- only ever caller-injected, here and
    in a real deployment alike."""
    return {
        "facts": [{"claim_type": "OTHER", "claim_text": "The document discloses a material qualitative development."}],
        "inferences": [], "unknowns": [], "contradicting_evidence": [], "source_ids": [], "confidence": None,
    }


def _assemble(bundle, **kwargs):
    repos = repos_from_bundle(bundle)
    defaults = dict(
        repos=repos, run_id="ACQ-1", methodology_version="methodology_v2.4",
        as_of=utc(2026, 3, 1), ingested_at=utc(2026, 3, 1), recorded_at=utc(2026, 3, 1),
        metric_id_to_change_family=_METRIC_FAMILY,
    )
    defaults.update(kwargs)
    return assemble_daily_engine_inputs(**defaults)


class Case1NoNewInformationTests(unittest.TestCase):
    def test_empty_fetch_produces_no_requests_and_reuses_cleanly(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        fetcher = FakeXbrlFetcher(concept_responses={}, filing_accepted_at={})

        result = _assemble(bundle, company_ciks={"COMPANY-1": 1234}, fetcher=fetcher)

        self.assertEqual(len(result.structured_metric_outcomes), 1)
        self.assertEqual(result.structured_metric_outcomes[0].outcome, RequestOutcomeStatus.REUSED)
        self.assertEqual(result.change_discovery_requests, ())
        self.assertFalse(result.has_failures)

        second = _assemble(bundle, company_ciks={"COMPANY-1": 1234}, fetcher=fetcher)
        self.assertEqual(second.structured_metric_outcomes[0].outcome, RequestOutcomeStatus.REUSED)
        self.assertEqual(second.change_discovery_requests, ())


class Case2NewStructuredFilingMetricTests(unittest.TestCase):
    def test_real_merck_revenue_fact_becomes_a_valid_change_discovery_input(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK",
        )
        fetcher = FakeXbrlFetcher(
            concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
        )

        result = _assemble(bundle, company_ciks={"MERCK": _MERCK_CIK}, fetcher=fetcher, as_of=utc(2026, 3, 1))

        outcome = result.structured_metric_outcomes[0]
        self.assertEqual(outcome.outcome, RequestOutcomeStatus.CREATED)
        self.assertTrue(outcome.new_observation_ids)
        # Real values reached a real repository, unmodified.
        observation = bundle["observations"].get(
            next(oid for oid in outcome.new_observation_ids if "-REVENUE-" in oid and "QUARTERLY" not in oid)
        )
        self.assertEqual(observation.reported_value, 65011000000.0)

        self.assertEqual(len(result.change_discovery_requests), 1)
        request = result.change_discovery_requests[0]
        self.assertEqual(request.metric_id, "REVENUE")
        self.assertEqual(request.change_family, ChangeFamily.DEMAND)
        self.assertEqual(request.security_id, "MRK")


class Case3FilingWithSeveralFactsTests(unittest.TestCase):
    def test_only_mapped_metrics_produce_requests_never_one_per_raw_fact(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK",
        )
        fetcher = FakeXbrlFetcher(
            concept_responses={
                (_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE,
                (_MERCK_CIK, "us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"): SYNTHETIC_DILUTED_SHARES_ANNUAL_AND_QUARTERLY_RESPONSE,
            },
            filing_accepted_at={**REAL_ACCEPTED_AT, **SYNTHETIC_DILUTED_SHARES_ACCEPTED_AT},
        )

        result = _assemble(bundle, company_ciks={"MERCK": _MERCK_CIK}, fetcher=fetcher, as_of=utc(2026, 3, 1))

        # Four real/synthetic facts fetched (2 revenue + 2 diluted-shares periods). REVENUE's
        # annual/quarterly pair routes to two DISTINCT metric_ids (REVENUE/REVENUE_QUARTERLY) --
        # only the ANNUAL one is mapped to a ChangeFamily in this test's own _METRIC_FAMILY.
        # DILUTED_SHARES_OUTSTANDING is period-classified exactly like REVENUE (S0b-1): the
        # annual diluted-shares fact routes to "DILUTED_SHARES_OUTSTANDING" (mapped above) and
        # the quarter-only one to "DILUTED_SHARES_OUTSTANDING_QUARTERLY", which -- like
        # REVENUE_QUARTERLY -- has no ChangeFamily in this test's _METRIC_FAMILY and is
        # therefore reported as unmapped rather than requested (module docstring: one request
        # per distinct (company_id, security_id, metric_id, change_family), never per raw fact).
        # Two requests total.
        self.assertEqual(len(result.change_discovery_requests), 2)
        metric_ids = {r.metric_id for r in result.change_discovery_requests}
        self.assertEqual(metric_ids, {"REVENUE", "DILUTED_SHARES_OUTSTANDING"})
        self.assertIn("REVENUE_QUARTERLY", result.unmapped_metric_ids)
        self.assertIn("DILUTED_SHARES_OUTSTANDING_QUARTERLY", result.unmapped_metric_ids)


class Case4DuplicateFilingTests(unittest.TestCase):
    def test_rerunning_acquisition_does_not_recreate_claims_or_change_inputs(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK",
        )
        fetcher = FakeXbrlFetcher(
            concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
        )

        first = _assemble(bundle, company_ciks={"MERCK": _MERCK_CIK}, fetcher=fetcher, as_of=utc(2026, 3, 1))
        second = _assemble(bundle, company_ciks={"MERCK": _MERCK_CIK}, fetcher=fetcher, as_of=utc(2026, 3, 1))

        self.assertEqual(first.structured_metric_outcomes[0].outcome, RequestOutcomeStatus.CREATED)
        self.assertEqual(second.structured_metric_outcomes[0].outcome, RequestOutcomeStatus.REUSED)
        self.assertEqual(second.change_discovery_requests, ())
        # Exactly the observations from the first call exist -- nothing duplicated.
        all_revenue = bundle["observations"].research_as_of("REVENUE", "MERCK", utc(2030, 1, 1))
        self.assertEqual(len(all_revenue), 1)


class Case5RestatementTests(unittest.TestCase):
    def test_a_fresher_concept_is_represented_without_rewriting_the_stale_one(self) -> None:
        """Scotts Miracle-Gro's real stale `Revenues` tag (nothing since
        FY2015) and real current `RevenueFromContractWithCustomerExcludingAssessedTax`
        tag (FY2025) -- both real, both stored with their own real
        publicly_available_at, neither mutated to reflect the other. Un-skipped
        by S0b-4 (revenue concept families, owner decisions D13/U9)."""
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2015, 1, 1), company_id="SMG", security_id="SMG-STOCK",
        )
        fetcher = FakeXbrlFetcher(
            concept_responses={
                (_SMG_CIK, "us-gaap", "Revenues"): REAL_SMG_REVENUES_STALE_RESPONSE,
                (_SMG_CIK, "us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE,
            },
            filing_accepted_at=REAL_ACCEPTED_AT,
        )

        result = _assemble(bundle, company_ciks={"SMG": _SMG_CIK}, fetcher=fetcher, as_of=utc(2026, 3, 1))

        self.assertEqual(result.structured_metric_outcomes[0].outcome, RequestOutcomeStatus.CREATED)
        all_revenue = bundle["observations"].research_as_of("REVENUE", "SMG", utc(2030, 1, 1))
        self.assertEqual(len(all_revenue), 2)
        values = sorted(o.reported_value for o in all_revenue)
        self.assertEqual(values, [3016500000.0, 3413100000.0])
        # Both facts are independently, correctly PIT-timestamped -- neither is
        # "rewritten" to look like the other, or to look current when it is stale.
        by_value = {o.reported_value: o for o in all_revenue}
        self.assertEqual(by_value[3016500000.0].publicly_available_at, utc(2015, 11, 24, 21, 15, 21))
        self.assertEqual(by_value[3413100000.0].publicly_available_at, utc(2025, 11, 25, 21, 57, 4))


class Case6UnsupportedQualitativeEvidenceTests(unittest.TestCase):
    def test_no_extraction_fn_retains_and_flags_the_document_without_fabricating_anything(self) -> None:
        bundle = new_daily_engine_bundle()
        build_ungrounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10))
        document = make_document("DOC-QUAL-1", "Some qualitative discussion.", publicly_available_at=utc(2026, 2, 1), ingested_at=utc(2026, 2, 1), recorded_at=utc(2026, 2, 1))
        bundle["documents"].add(document)

        result = _assemble(
            bundle, new_documents=(document,), document_company_ids={"DOC-QUAL-1": "COMPANY-1"}, extraction_fn=None,
        )

        self.assertEqual(len(result.unstructured_evidence_outcomes), 1)
        outcome = result.unstructured_evidence_outcomes[0]
        self.assertEqual(outcome.status, UnstructuredEvidenceOutcomeStatus.UNSUPPORTED_NO_EXTRACTION_FN)
        self.assertEqual(outcome.claim_ids, ())
        self.assertEqual(result.new_research_claims, ())
        self.assertEqual(result.change_discovery_requests, ())
        self.assertEqual(len(bundle["change_candidates"].for_company("COMPANY-1")), 0)


class Case7ExpectedEventCandidateEvidenceTests(unittest.TestCase):
    def test_new_evidence_is_surfaced_as_a_candidate_never_auto_resolved(self) -> None:
        bundle = new_daily_engine_bundle()
        thesis, _ = build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1")
        import tests.thesis_watch.attention_queue_fixtures as fx
        fx.make_expected_event(bundle, "EVT-1", scenario_set_id=thesis.scenario_set_id, company_id="COMPANY-1", security_id="SEC-1", as_of=utc(2025, 1, 15), expected_date=utc(2026, 6, 1))
        document = make_document("DOC-EVT-1", "Management discusses the pending milestone.", publicly_available_at=utc(2026, 2, 1), ingested_at=utc(2026, 2, 1), recorded_at=utc(2026, 2, 1))
        bundle["documents"].add(document)

        result = _assemble(
            bundle, new_documents=(document,), document_company_ids={"DOC-EVT-1": "COMPANY-1"},
            document_security_ids={"DOC-EVT-1": "SEC-1"}, extraction_fn=_fake_extraction_fn, as_of=utc(2026, 2, 2),
        )

        self.assertEqual(len(result.new_research_claims), 1)
        self.assertEqual(len(result.candidate_expected_event_evidence), 1)
        candidate = result.candidate_expected_event_evidence[0]
        self.assertEqual(candidate.expected_event_id, "EVT-1")
        self.assertEqual(candidate.claim_ids, (result.new_research_claims[0].claim_id,))
        # Never auto-resolved: no ExpectedEventResolution was created by this module.
        self.assertEqual(bundle["resolutions"].for_event("EVT-1"), ())


class Case8PortfolioWatchUniverseTests(unittest.TestCase):
    def test_a_caller_supplied_company_subset_restricts_acquisition(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1")
        build_grounded_thesis_version(bundle, "TV-2", as_of=utc(2025, 1, 10), company_id="COMPANY-2", security_id="SEC-2")
        fetcher = FakeXbrlFetcher(concept_responses={}, filing_accepted_at={})

        result = _assemble(
            bundle, company_ids=("COMPANY-1",), company_ciks={"COMPANY-1": 1111, "COMPANY-2": 2222}, fetcher=fetcher,
        )

        self.assertEqual(result.companies_evaluated, ("COMPANY-1",))
        self.assertEqual(len(result.structured_metric_outcomes), 1)
        self.assertEqual(result.structured_metric_outcomes[0].company_id, "COMPANY-1")

    def test_default_universe_is_thesis_covered_only_no_persisted_universe_model(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1")
        universe = assemble_universe(as_of=utc(2025, 2, 1), thesis_versions=bundle["thesis_versions"])
        self.assertEqual(universe, frozenset({"COMPANY-1"}))

    def test_held_companies_do_not_expand_the_default_universe(self) -> None:
        # Owner-approved architectural rule: portfolio holdings may expand the discovery
        # universe only through the explicit opt-in include_held_companies=True. Portfolio
        # membership alone (portfolio_snapshots/positions supplied, but no opt-in) must not
        # silently determine discovery relevance.
        from investment_engine.portfolio.snapshot import InMemoryPortfolioSnapshotRepository, InMemoryPositionRepository, PortfolioSnapshot, Position
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10), company_id="COMPANY-1", security_id="SEC-1")
        portfolio_snapshots = InMemoryPortfolioSnapshotRepository()
        positions = InMemoryPositionRepository(portfolio_snapshots=portfolio_snapshots)
        portfolio_snapshots.add(PortfolioSnapshot(
            portfolio_snapshot_id="SNAP-1", run_id="fixture-run", methodology_version="methodology_v2.2",
            snapshot_date=utc(2025, 1, 5).date(), publicly_available_at=utc(2025, 1, 5), ingested_at=utc(2025, 1, 5), recorded_at=utc(2025, 1, 5),
        ))
        positions.add(Position(
            position_id="POS-1", portfolio_snapshot_id="SNAP-1", company_id="COMPANY-2-HELD-NOT-COVERED", security_id="SEC-2",
            quantity=100.0, portfolio_weight=0.5, ingested_at=utc(2025, 1, 5), recorded_at=utc(2025, 1, 5),
        ))

        default_universe = assemble_universe(
            as_of=utc(2025, 2, 1), thesis_versions=bundle["thesis_versions"],
            portfolio_snapshots=portfolio_snapshots, positions=positions,
        )
        self.assertEqual(default_universe, frozenset({"COMPANY-1"}))

        opted_in_universe = assemble_universe(
            as_of=utc(2025, 2, 1), thesis_versions=bundle["thesis_versions"],
            portfolio_snapshots=portfolio_snapshots, positions=positions, include_held_companies=True,
        )
        self.assertEqual(opted_in_universe, frozenset({"COMPANY-1", "COMPANY-2-HELD-NOT-COVERED"}))

    def test_caller_supplied_company_ids_are_unaffected_by_include_held_companies(self) -> None:
        bundle = new_daily_engine_bundle()
        universe = assemble_universe(
            as_of=utc(2025, 2, 1), thesis_versions=bundle["thesis_versions"],
            company_ids=("EXPLICIT-CO",), include_held_companies=True,
        )
        self.assertEqual(universe, frozenset({"EXPLICIT-CO"}))


class Case9PartialFailureTests(unittest.TestCase):
    def test_one_failing_company_does_not_prevent_another_from_succeeding(self) -> None:
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK",
        )
        good_fetcher = FakeXbrlFetcher(
            concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
        )
        fetcher = RaisingXbrlFetcher(failing_cik=9999, delegate=good_fetcher)

        result = _assemble(
            bundle, company_ids=("MERCK", "BROKEN-CO"), company_ciks={"MERCK": _MERCK_CIK, "BROKEN-CO": 9999},
            fetcher=fetcher, as_of=utc(2026, 3, 1),
        )

        by_company = {o.company_id: o for o in result.structured_metric_outcomes}
        self.assertEqual(by_company["MERCK"].outcome, RequestOutcomeStatus.CREATED)
        self.assertEqual(by_company["BROKEN-CO"].outcome, RequestOutcomeStatus.FAILED)
        self.assertEqual(by_company["BROKEN-CO"].failure_category, FailureCategory.SUBSYSTEM_FAILURE)
        self.assertTrue(result.has_failures)
        self.assertEqual(len(result.failures), 1)
        # The valid company's own request is still produced despite the sibling failure.
        self.assertEqual(len(result.change_discovery_requests), 1)


class Case10EndToEndTests(unittest.TestCase):
    def test_real_revenue_fact_flows_through_change_discovery_into_the_daily_brief(self) -> None:
        """A synthetic PRIOR period is seeded as the comparison baseline
        (this fixture set has no real second historical Merck period) --
        the CURRENT period is the real, unmodified SEC fact. Mirrors this
        codebase's own established "real current fact + synthetic prior
        baseline" convention (`test_market_data_integration.py`'s own
        docstring, `tests/expectations/`'s synthetic-company convention)."""
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK",
        )
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))
        # Annual-period RFC stage 1: the synthetic FY2024 baseline is written through
        # the XBRL producer, so both periods carry verified period identity (a
        # hand-seeded, non-governed baseline is not comparable with a governed XBRL
        # period: see test_a_hand_seeded_baseline_is_not_compared_with_a_governed_xbrl_period).
        seed_synthetic_xbrl_annual_revenue(
            bundle, company_id="MERCK", cik=_MERCK_CIK, start="2024-01-01", end="2024-12-31", value=55000000000,
            accn="0000000000-25-000001", accepted_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
        )

        fetcher = FakeXbrlFetcher(
            concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
        )
        as_of = utc(2026, 3, 1)
        bundle_inputs = _assemble(bundle, company_ciks={"MERCK": _MERCK_CIK}, fetcher=fetcher, as_of=as_of)
        self.assertEqual(len(bundle_inputs.change_discovery_requests), 1)

        repos = repos_from_bundle(bundle)
        run_result = run_daily_engine(
            repos=repos, run_id="ACQ-1", methodology_version="methodology_v2.4", as_of=as_of, recorded_at=as_of,
            change_discovery_requests=bundle_inputs.change_discovery_requests, materiality_rule=ten_percent_materiality_rule,
        )

        outcome = run_result.change_discovery_outcomes[0]
        self.assertEqual(outcome.outcome, RequestOutcomeStatus.CREATED)
        self.assertTrue(outcome.thesis_watch_evaluation_ids, "a >10% real revenue change over the synthetic baseline should promote and reach Thesis Watch")
        self.assertEqual(len(run_result.daily_attention_brief.unresolved_trigger_items), 1)


    def test_a_hand_seeded_baseline_is_not_compared_with_a_governed_xbrl_period(self) -> None:
        """Annual-period RFC stage 1 (D4), pinned: the shape this test class used before stage 1 -- a
        hand-seeded, press-release-sourced FY2024 baseline against the real, governed XBRL FY2025 fact --
        is a one-sided period identity. Change Discovery reports UNKNOWN, never a comparison, so nothing is
        promoted and nothing reaches Thesis Watch."""
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK",
        )
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))
        bundle["documents"].add(make_document(
            "REVENUE-BASELINE-DOC", "FY2024 baseline filing", publicly_available_at=utc(2025, 2, 1),
            ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
        ))
        bundle["observations"].add(make_fact_observation(
            "REVENUE-BASELINE-OBS", "REVENUE", "MERCK", 55000000000.0,
            effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1),
            recorded_at=utc(2025, 2, 1), source_id="REVENUE-BASELINE-DOC",
        ))
        fetcher = FakeXbrlFetcher(
            concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
        )
        as_of = utc(2026, 3, 1)
        bundle_inputs = _assemble(bundle, company_ciks={"MERCK": _MERCK_CIK}, fetcher=fetcher, as_of=as_of)
        run_result = run_daily_engine(
            repos=repos_from_bundle(bundle), run_id="ACQ-1", methodology_version="methodology_v2.4", as_of=as_of,
            recorded_at=as_of, change_discovery_requests=bundle_inputs.change_discovery_requests,
            materiality_rule=ten_percent_materiality_rule,
        )
        (outcome,) = run_result.change_discovery_outcomes
        candidate = bundle["change_candidates"].get(outcome.candidate_id)
        self.assertIs(candidate.comparability_status, ComparabilityStatus.UNKNOWN)
        self.assertEqual([p.reason for p in candidate.excluded_prior_periods], ["PERIOD_IDENTITY_MISSING"])
        self.assertEqual(outcome.thesis_watch_evaluation_ids, ())


class MissingPeriodIdentityStoreTests(unittest.TestCase):
    def test_xbrl_acquisition_without_bound_stores_fails_visibly_and_fetches_nothing(self) -> None:
        """Annual-period RFC stage 1: without the chunk and period-identity stores the producer cannot
        source-bind covered facts, so each company's attempt is FAILED before any fetch."""
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK")
        calls = []

        class RecordingFetcher(FakeXbrlFetcher):
            def fetch_concept(self, cik, taxonomy, concept):
                calls.append((cik, taxonomy, concept))
                return super().fetch_concept(cik, taxonomy, concept)

        fetcher = RecordingFetcher(
            concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
        )
        repos = dataclasses.replace(repos_from_bundle(bundle), period_identities=None)
        result = assemble_daily_engine_inputs(
            repos=repos, run_id="ACQ-1", methodology_version="methodology_v2.4", as_of=utc(2026, 3, 1),
            ingested_at=utc(2026, 3, 1), recorded_at=utc(2026, 3, 1), company_ciks={"MERCK": _MERCK_CIK},
            metric_id_to_change_family=_METRIC_FAMILY, fetcher=fetcher,
        )
        (outcome,) = result.structured_metric_outcomes
        self.assertIs(outcome.outcome, RequestOutcomeStatus.FAILED)
        self.assertIs(outcome.failure_category, FailureCategory.INVALID_INPUT)
        self.assertIn("period-identity repository", outcome.failure_message)
        self.assertEqual(calls, [])
        self.assertEqual(bundle["observations"].research_as_of("REVENUE", "MERCK", utc(2030, 1, 1)), ())


class SecurityIdFromThesisPointInTimeTests(unittest.TestCase):
    def test_a_thesis_version_recorded_after_as_of_cannot_supply_the_security_id(self) -> None:
        # The fallback reads this system's own ThesisVersion records, filtered on recorded_at (OPERATIONAL_REPLAY
        # semantics). Before the thesis version is recorded the security is unknown and reported as such; once it
        # is recorded, the same observation produces a request.
        from investment_engine.orchestration.daily_input_acquisition import (
            StructuredMetricAcquisitionOutcome,
            change_discovery_requests_from_new_observations,
        )

        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(bundle, "TV-1", as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK")
        add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2025, 1, 1))
        bundle["documents"].add(make_document(
            "REVENUE-DOC", "FY2024 filing", publicly_available_at=utc(2025, 1, 2), ingested_at=utc(2025, 1, 2),
            recorded_at=utc(2025, 1, 2),
        ))
        bundle["observations"].add(make_fact_observation(
            "REVENUE-OBS", "REVENUE", "MERCK", 55000000000.0, effective_at=utc(2024, 12, 31),
            publicly_available_at=utc(2025, 1, 2), ingested_at=utc(2025, 1, 2), recorded_at=utc(2025, 1, 2),
            source_id="REVENUE-DOC",
        ))
        outcome = StructuredMetricAcquisitionOutcome(
            company_id="MERCK", cik=_MERCK_CIK, outcome=RequestOutcomeStatus.CREATED, new_observation_ids=("REVENUE-OBS",),
            skipped=(), failure_category=None, failure_message=None,
        )

        def requests(as_of):
            return change_discovery_requests_from_new_observations(
                [outcome], metric_observations=bundle["observations"], metric_id_to_change_family=_METRIC_FAMILY,
                thesis_versions=bundle["thesis_versions"], as_of=as_of,
            )

        before, unmapped = requests(utc(2025, 1, 5))
        self.assertEqual(before, ())
        self.assertEqual(unmapped, ("REVENUE (no known security_id for 'MERCK')",))

        after, unmapped = requests(utc(2025, 1, 11))
        self.assertEqual([(r.company_id, r.security_id, r.metric_id) for r in after], [("MERCK", "MRK", "REVENUE")])
        self.assertEqual(unmapped, ())


class Case11HistoricalReplayTests(unittest.TestCase):
    def test_t1_acquisition_excludes_t2_information(self) -> None:
        """The live fetch functions have no "as of" capability at all
        (module docstring's own honest PIT limitation) -- this test
        demonstrates the one thing that IS point-in-time correct: once
        stored, a fact's own real `publicly_available_at` correctly gates
        every later READ, T1 or T2 alike."""
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK",
        )
        # T1: only the FY2025 10-K (filed 2026-02-24) has been fetched/is available.
        t1_response = {
            "cik": _MERCK_CIK, "taxonomy": "us-gaap", "tag": "Revenues", "entityName": "Merck & Co., Inc.",
            "units": {"USD": [REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE["units"]["USD"][0]]},
        }
        t1_fetcher = FakeXbrlFetcher(concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): t1_response}, filing_accepted_at=REAL_ACCEPTED_AT)
        t1_result = _assemble(bundle, company_ciks={"MERCK": _MERCK_CIK}, fetcher=t1_fetcher, as_of=utc(2026, 3, 1))
        self.assertEqual(t1_result.structured_metric_outcomes[0].outcome, RequestOutcomeStatus.CREATED)

        # T2: the Q1 FY2026 10-Q (filed 2026-05-04) has since become available.
        t2_fetcher = FakeXbrlFetcher(
            concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
        )
        t2_result = _assemble(bundle, company_ciks={"MERCK": _MERCK_CIK}, fetcher=t2_fetcher, as_of=utc(2026, 6, 1))
        self.assertEqual(t2_result.structured_metric_outcomes[0].outcome, RequestOutcomeStatus.CREATED)

        # A REPLAY read as of T1 must still exclude the T2-only quarterly fact, even though it is
        # now sitting in the SAME repository -- gating happens at read time via publicly_available_at.
        replay_quarterly = bundle["observations"].research_as_of("REVENUE_QUARTERLY", "MERCK", utc(2026, 3, 1))
        self.assertEqual(replay_quarterly, ())
        current_quarterly = bundle["observations"].research_as_of("REVENUE_QUARTERLY", "MERCK", utc(2026, 6, 1))
        self.assertEqual(len(current_quarterly), 1)


class NoFabricationTests(unittest.TestCase):
    def test_no_change_candidate_or_expected_event_resolution_construction_in_the_module(self) -> None:
        import inspect
        from investment_engine.orchestration import daily_input_acquisition
        source = inspect.getsource(daily_input_acquisition)
        self.assertNotIn("ChangeCandidate(", source)
        self.assertNotIn("ExpectedEventResolution(", source)
        self.assertNotIn("ThesisVersion(", source)
        self.assertNotIn("HumanDecision(", source)

    def test_no_score_or_priority_field_anywhere_in_result_types(self) -> None:
        from investment_engine.orchestration import daily_input_acquisition as m
        for cls in (m.DailyEngineInputBundle, m.StructuredMetricAcquisitionOutcome, m.UnstructuredEvidenceOutcome, m.CandidateExpectedEventEvidence):
            field_names = {f.name for f in dataclasses.fields(cls)}
            for forbidden in ("score", "priority", "rank", "recommendation", "buy", "sell", "trade"):
                self.assertFalse(any(forbidden in name for name in field_names), (cls, field_names))

    def test_metric_family_mapping_is_never_hardcoded_as_a_default(self) -> None:
        """The task's own central domain-judgment boundary: an empty
        mapping produces zero requests (every new metric_id is
        `unmapped`), never a guessed ChangeFamily."""
        bundle = new_daily_engine_bundle()
        build_grounded_thesis_version(
            bundle, "TV-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
            as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK",
        )
        fetcher = FakeXbrlFetcher(
            concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
            filing_accepted_at=REAL_ACCEPTED_AT,
        )
        result = _assemble(bundle, company_ciks={"MERCK": _MERCK_CIK}, fetcher=fetcher, metric_id_to_change_family={}, as_of=utc(2026, 3, 1))
        self.assertEqual(result.change_discovery_requests, ())
        self.assertIn("REVENUE", result.unmapped_metric_ids)
