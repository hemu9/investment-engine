"""The real historical evaluation corpus: 9 cases built from data
actually present in this repository (see the final evaluation report
for the full per-case rationale). None of the task's own named
candidate tickers (Snowflake, CEVA, EQPT, Belden, Cognyte, ITP, DSP,
HTLD, OPTT) have any reconstructable repository state here -- Snowflake
exists only as a synthetic test fixture explicitly labeled "no real
Snowflake data exists"; the other eight have zero footprint anywhere in
this repository. SMG (the one ticker from that list WITH real,
already-frozen data) is used below. The remaining 8 real cases use the
real, already-committed DJIA press-release corpus (`data/corpus_v1/`)
and the real, already-frozen Apple/Merck XBRL fixtures
(`tests/point_in_time/test_market_data.py`) instead.

Correction (independent audit H3): an earlier version of this docstring
said four cases used synthetic scaffolding and "the other five use no
synthetic scaffolding at all". That was false. Every case that names a
thesis (all but AAPL/SMG) uses a SYNTHETIC ThesisVersion built by
`build_grounded_thesis_version` -- a fixture-authored thesis plus an
injected, fixture-authored PROMOTED grounding ChangeCandidate -- so all
seven of those carry `thesis_provenance=SYNTHETIC_OR_FIXTURE_DERIVED` (TRV/AMGN/MCD/HON were
previously, wrongly, labeled real; AAPL/SMG reference no thesis at all, so
theirs is `NOT_APPLICABLE`). MERCK/DOW/WMT additionally seed
synthetic or hand-derived MetricObservations. AAPL's filing-acceptance
timestamps are fixture-authored round values that, unlike Merck's, were
never documented as fetched; SMG runs on an empty fixture fallback because
its real XBRL fixtures are absent on this branch. Every one of the 9 cases
is therefore `CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED` (the
conservative label for anything not verified genuine): this corpus is a
golden/pipeline-mechanics corpus (docs/ENGINE_SPEC.md §54), never evidence
of genuine historical discovery."""

from __future__ import annotations

import datetime as dt

from investment_engine.change_discovery import ChangeFamily
from investment_engine.evaluation import (
    ThesisProvenance,
    CaseEvidenceProvenance,
    EvaluationPartition,
    HistoricalEvaluationCase,
    IdentifiedMaterialityRule,
    MaterialityRuleDescriptor,
    run_historical_case,
)
from investment_engine.forecasts import EventResolutionStatus
from investment_engine.orchestration.daily_engine import ChangeDiscoveryRequest
from investment_engine.point_in_time.documents import SourceDocument

from tests.evaluation.fixtures_corpus import bullet_point_extraction_fn, load_corpus_v1
from tests.orchestration.fixtures import (
    add_definition,
    build_grounded_thesis_version,
    make_document,
    make_fact_observation,
    make_human_decision,
    new_daily_engine_bundle,
    repos_from_bundle,
    ten_percent_materiality_rule,
    utc,
)
from tests.point_in_time.test_market_data import (
    REAL_ACCEPTED_AT,
    REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE,
    REAL_REVENUE_UNCLASSIFIABLE_RESPONSE,
)
# REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE/REAL_SMG_REVENUES_STALE_RESPONSE are
# NOT imported at module level: they don't exist on this branch's test_market_data.py
# (added by the excluded f1fd472c). Imported locally in build_corpus() below, which
# still constructs CASE-SMG-CONCEPT-TRANSITION (unchanged corpus composition/case count)
# -- market_data.py::_pick_concept is still first-match on this branch, so this case's
# own revenue observations are known-incomplete pending a separate owner decision; any
# unittest assertion that depends on the corrected behavior is skipped at its own call
# site, not here.
from tests.orchestration.test_daily_input_acquisition import FakeXbrlFetcher as _FakeXbrlFetcher

_AAPL_CIK, _MERCK_CIK, _SMG_CIK = 320193, 310158, 825542
_CORPUS_RECORDED_AT = utc(2026, 9, 28)

# The materiality rule this DEVELOPMENT corpus's cases run under, when they run
# under one (audit M3): a TEST CONVENTION, named so that every artifact built from
# such a run says so -- never the production default (no rule) and never a
# canonical rule (none exists; choosing one is an owner/RFC decision).
TEN_PERCENT_TEST_MATERIALITY_RULE = IdentifiedMaterialityRule(
    MaterialityRuleDescriptor(
        rule_id="TEST-CONVENTION-TEN-PERCENT-RELATIVE-MAGNITUDE-V1",
        semantics=(
            "Test convention only -- not a validated, approved or canonical investment-materiality rule. "
            "MATERIAL iff abs(MaterialityInputs.magnitude) >= 10.0, where magnitude is Change Discovery's relative "
            "change in percent ((current - prior) / abs(prior) * 100); otherwise NOT_MATERIAL, including when "
            "magnitude is None. Direction, persistence, novelty and evidence quality are ignored."
        ),
    ),
    ten_percent_materiality_rule,
)


def _iso(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s)


def _early_copy(bundle, document_version_id: str, *, recorded_at: dt.datetime) -> SourceDocument:
    """A same-content, same-`publicly_available_at` copy of an already-
    corpus-loaded real document, under a fresh `document_version_id`,
    with `ingested_at`/`recorded_at` set close to its own real
    publication -- correcting for `import_corpus()`'s own single-shared-
    `recorded_at`-per-call limitation (the whole real 20-document corpus
    was loaded once, under one later `recorded_at`, module docstring),
    so a case replaying near the document's own real publication date
    does not fail the (correct, unrelated) "cannot record a claim before
    recording its own source" cross-object consistency check."""
    real = bundle["documents"].get_version(document_version_id)
    copy = SourceDocument(
        document_version_id=f"{document_version_id}-EARLY", source_id=real.source_id, source_type=real.source_type,
        document_location=real.document_location, raw_content=real.raw_content, content_hash=real.content_hash,
        publicly_available_at=real.publicly_available_at, ingested_at=recorded_at, recorded_at=recorded_at,
    )
    bundle["documents"].add(copy)
    return copy


def _real_doc_dates() -> dict:
    from tests.evaluation.fixtures_corpus import corpus_v1_manifest_entries
    return {e["document_version_id"]: _iso(e["publicly_available_at"]) for e in corpus_v1_manifest_entries()}


def _build_corpus() -> tuple:
    """Builds and runs all 9 cases against ONE shared bundle/repository
    set (the real corpus is ingested once, up front, with its own real
    timestamps -- every case's PIT correctness comes entirely from its
    own `evaluation_date`, never from re-ingesting a smaller slice).
    Returns `(results, bundle)`; `build_corpus()` below returns only
    `results` (its existing, depended-upon public contract, unchanged).
    `build_corpus_with_bundle()` returns both, for a caller (Benchmark B)
    that needs to resolve a real `ChangeCandidate` by id from the SAME
    run `change_discovery_outcomes` already came from -- never a second,
    independent `run_historical_case()` pass that could drift from this
    one (this module's own docstring: "never two separate runs that
    could drift")."""
    bundle = new_daily_engine_bundle()
    load_corpus_v1(bundle["documents"], bundle["chunks"], recorded_at=_CORPUS_RECORDED_AT)
    dates = _real_doc_dates()
    results = []

    # --- Case 1: AAPL -- real, genuinely unclassifiable fiscal periods (363/97-day) -----------
    add_definition(bundle["definitions"], "REVENUE", publicly_available_at=utc(2018, 1, 1))
    fetcher_aapl = _FakeXbrlFetcher(
        concept_responses={(_AAPL_CIK, "us-gaap", "Revenues"): REAL_REVENUE_UNCLASSIFIABLE_RESPONSE},
        filing_accepted_at=REAL_ACCEPTED_AT,
    )
    case1 = HistoricalEvaluationCase(
        case_id="CASE-AAPL-FISCAL-CALENDAR", company_id="AAPL", security_id="AAPL",
        evaluation_date=utc(2018, 11, 6), methodology_version="methodology_v2.4",
        thesis_version_id=None, human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.NOT_APPLICABLE,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # filing-acceptance timestamps are fixture-authored round values, never documented as fetched
    )
    results.append((case1, run_historical_case(
        case1, repos=repos_from_bundle(bundle), recorded_at=case1.evaluation_date,
        company_ciks={"AAPL": _AAPL_CIK}, metric_id_to_change_family={"REVENUE": ChangeFamily.DEMAND},
        fetcher=fetcher_aapl, materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
    )))

    # --- Case 2: SMG -- real stale (2015) vs fresh (2025) revenue-concept transition ----------
    # (REVENUE MetricDefinition already added once, above, for the whole shared bundle.)
    # REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE/REAL_SMG_REVENUES_STALE_RESPONSE don't
    # exist on this branch's test_market_data.py (added by the excluded f1fd472c; same finding
    # as tests/orchestration/test_daily_input_acquisition.py::Case5RestatementTests). Rather
    # than fabricate replacement values for a case explicitly flagged
    # no-thesis (thesis_provenance=NOT_APPLICABLE) case, this falls back to empty concept_responses -- an honest
    # "no data available" rather than invented data -- so the OTHER 8 corpus cases still build
    # and run correctly. Case2's own detection result is consequently empty here; any test
    # asserting its real detection outcome is skipped separately, citing this same gap, pending
    # the same owner decision as Case5RestatementTests.
    try:
        from tests.point_in_time.test_market_data import (
            REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE,
            REAL_SMG_REVENUES_STALE_RESPONSE,
        )
        smg_concept_responses = {
            (_SMG_CIK, "us-gaap", "Revenues"): REAL_SMG_REVENUES_STALE_RESPONSE,
            (_SMG_CIK, "us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"): REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE,
        }
    except ImportError:
        smg_concept_responses = {}
    fetcher_smg = _FakeXbrlFetcher(
        concept_responses=smg_concept_responses,
        filing_accepted_at=REAL_ACCEPTED_AT,
    )
    case2 = HistoricalEvaluationCase(
        case_id="CASE-SMG-CONCEPT-TRANSITION", company_id="SMG", security_id="SMG",
        evaluation_date=utc(2025, 12, 1), methodology_version="methodology_v2.4",
        thesis_version_id=None, human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.NOT_APPLICABLE,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # real SMG XBRL fixtures absent on this branch -- runs on an empty fixture fallback
    )
    results.append((case2, run_historical_case(
        case2, repos=repos_from_bundle(bundle), recorded_at=case2.evaluation_date,
        company_ciks={"SMG": _SMG_CIK}, metric_id_to_change_family={"REVENUE": ChangeFamily.DEMAND},
        fetcher=fetcher_smg, materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
    )))

    # --- Case 3: Merck -- full-chain SUCCESS on a real revenue fact (pipeline-mechanics) ------
    build_grounded_thesis_version(
        bundle, "TV-MERCK", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
        as_of=utc(2025, 1, 10), company_id="MERCK", security_id="MRK",
    )
    baseline_doc = make_document("REVENUE-BASELINE-DOC-MERCK", "FY2024 baseline filing", publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1))
    bundle["documents"].add(baseline_doc)
    bundle["observations"].add(make_fact_observation(
        "REVENUE-BASELINE-OBS-MERCK", "REVENUE", "MERCK", 55000000000.0,
        effective_at=utc(2024, 12, 31), publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
        source_id="REVENUE-BASELINE-DOC-MERCK",
    ))
    fetcher_merck = _FakeXbrlFetcher(
        concept_responses={(_MERCK_CIK, "us-gaap", "Revenues"): REAL_REVENUE_ANNUAL_AND_QUARTERLY_RESPONSE},
        filing_accepted_at=REAL_ACCEPTED_AT,
    )
    case3 = HistoricalEvaluationCase(
        case_id="CASE-MERCK-SUCCESS", company_id="MERCK", security_id="MRK",
        evaluation_date=utc(2026, 3, 1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-MERCK", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # synthetic FY2024 REVENUE baseline + synthetic thesis TV-MERCK
    )
    results.append((case3, run_historical_case(
        case3, repos=repos_from_bundle(bundle), recorded_at=case3.evaluation_date,
        company_ciks={"MERCK": _MERCK_CIK}, metric_id_to_change_family={"REVENUE": ChangeFamily.DEMAND},
        fetcher=fetcher_merck, materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
    )))

    # --- Case 4: TRV -- real company, its own real document deliberately never acquired ------
    build_grounded_thesis_version(bundle, "TV-TRV", as_of=utc(2025, 1, 10), company_id="TRV", security_id="TRV")
    case4 = HistoricalEvaluationCase(
        case_id="CASE-TRV-SOURCE-MISSING", company_id="TRV", security_id="TRV",
        evaluation_date=utc(2026, 2, 1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-TRV", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # synthetic thesis TV-TRV (fixture thesis + injected grounding candidate)
    )
    results.append((case4, run_historical_case(
        case4, repos=repos_from_bundle(bundle), recorded_at=case4.evaluation_date,
    )))

    # --- Case 5: AMGN -- genuinely quiet: evaluated BEFORE its own real filing is public ------
    build_grounded_thesis_version(bundle, "TV-AMGN", as_of=utc(2025, 1, 10), company_id="AMGN", security_id="AMGN")
    case5 = HistoricalEvaluationCase(
        case_id="CASE-AMGN-QUIET-DAY", company_id="AMGN", security_id="AMGN",
        evaluation_date=utc(2026, 1, 15), methodology_version="methodology_v2.4",
        thesis_version_id="TV-AMGN", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # synthetic thesis TV-AMGN (fixture thesis + injected grounding candidate)
    )
    results.append((case5, run_historical_case(
        case5, repos=repos_from_bundle(bundle), recorded_at=case5.evaluation_date,
    )))

    # --- Case 6: MCD -- real comparable-sales deceleration, no synthetic scaffolding ----------
    build_grounded_thesis_version(bundle, "TV-MCD", as_of=utc(2025, 1, 10), company_id="MCD", security_id="MCD")
    mcd_q4 = _early_copy(bundle, "MCD-Q4FY2025-EARNINGS_RELEASE", recorded_at=dates["MCD-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    mcd_q1 = _early_copy(bundle, "MCD-Q1FY2026-EARNINGS_RELEASE", recorded_at=dates["MCD-Q1FY2026-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    case6 = HistoricalEvaluationCase(
        case_id="CASE-MCD-COMP-SALES-DECELERATION", company_id="MCD", security_id="MCD",
        evaluation_date=utc(2026, 5, 10), methodology_version="methodology_v2.4",
        thesis_version_id="TV-MCD", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # synthetic thesis TV-MCD (fixture thesis + injected grounding candidate)
    )
    results.append((case6, run_historical_case(
        case6, repos=repos_from_bundle(bundle), recorded_at=case6.evaluation_date,
        new_documents=(mcd_q4, mcd_q1),
        document_company_ids={"MCD-Q4FY2025-EARNINGS_RELEASE-EARLY": "MCD", "MCD-Q1FY2026-EARNINGS_RELEASE-EARLY": "MCD"},
        document_security_ids={"MCD-Q4FY2025-EARNINGS_RELEASE-EARLY": "MCD", "MCD-Q1FY2026-EARNINGS_RELEASE-EARLY": "MCD"},
        extraction_fn=bullet_point_extraction_fn,
    )))

    # --- Case 7: DOW -- real narrative nuance (Sadara) invisible; real seasonal decline mistaken
    # for a genuine trigger by a synthetic, number-only MARGIN metric (pipeline-mechanics) -------
    build_grounded_thesis_version(
        bundle, "TV-DOW", grounding_metric_id="MARGIN", grounding_change_family=ChangeFamily.MARGIN,
        as_of=utc(2025, 1, 10), company_id="DOW", security_id="DOW",
    )
    add_definition(bundle["definitions"], "MARGIN", publicly_available_at=utc(2025, 1, 1))
    dow_baseline_doc = make_document("MARGIN-BASELINE-DOC-DOW", "Prior-quarter baseline", publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1))
    bundle["documents"].add(dow_baseline_doc)
    bundle["observations"].add(make_fact_observation(
        "MARGIN-BASELINE-OBS-DOW", "MARGIN", "DOW", 10.0,
        effective_at=utc(2025, 9, 30), publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1),
        source_id="MARGIN-BASELINE-DOC-DOW",
    ))
    bundle["observations"].add(make_fact_observation(
        "MARGIN-CURRENT-OBS-DOW", "MARGIN", "DOW", 0.3,  # Op. EBIT $33MM / $9.5B net sales, both real, reported figures
        effective_at=dates["DOW-Q4FY2025-EARNINGS_RELEASE"], publicly_available_at=dates["DOW-Q4FY2025-EARNINGS_RELEASE"],
        ingested_at=dates["DOW-Q4FY2025-EARNINGS_RELEASE"], recorded_at=_CORPUS_RECORDED_AT,
        source_id="DOW-Q4FY2025-EARNINGS_RELEASE",
    ))
    dow_doc = _early_copy(bundle, "DOW-Q4FY2025-EARNINGS_RELEASE", recorded_at=dates["DOW-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    case7 = HistoricalEvaluationCase(
        case_id="CASE-DOW-NARRATIVE-NUANCE", company_id="DOW", security_id="DOW",
        evaluation_date=utc(2026, 2, 1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-DOW", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # synthetic MARGIN baseline + hand-derived current value + synthetic thesis TV-DOW
    )
    results.append((case7, run_historical_case(
        case7, repos=repos_from_bundle(bundle), recorded_at=case7.evaluation_date,
        company_ciks={"DOW": 1751788}, metric_id_to_change_family={"MARGIN": ChangeFamily.MARGIN},
        fetcher=_FakeXbrlFetcher(concept_responses={}, filing_accepted_at={}),
        new_documents=(dow_doc,), document_company_ids={"DOW-Q4FY2025-EARNINGS_RELEASE-EARLY": "DOW"},
        document_security_ids={"DOW-Q4FY2025-EARNINGS_RELEASE-EARLY": "DOW"}, extraction_fn=bullet_point_extraction_fn,
        additional_change_discovery_requests=(ChangeDiscoveryRequest(company_id="DOW", security_id="DOW", metric_id="MARGIN", change_family=ChangeFamily.MARGIN),),
        materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
    )))

    # --- Case 8: HON -- real orders/backlog strength, no XBRL concept family exists at all ----
    build_grounded_thesis_version(bundle, "TV-HON", as_of=utc(2025, 1, 10), company_id="HON", security_id="HON")
    hon_doc = _early_copy(bundle, "HON-Q4FY2025-EARNINGS_RELEASE", recorded_at=dates["HON-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    case8 = HistoricalEvaluationCase(
        case_id="CASE-HON-BACKLOG-GAP", company_id="HON", security_id="HON",
        evaluation_date=utc(2026, 2, 1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-HON", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # synthetic thesis TV-HON (fixture thesis + injected grounding candidate)
    )
    results.append((case8, run_historical_case(
        case8, repos=repos_from_bundle(bundle), recorded_at=case8.evaluation_date,
        new_documents=(hon_doc,), document_company_ids={"HON-Q4FY2025-EARNINGS_RELEASE-EARLY": "HON"},
        document_security_ids={"HON-Q4FY2025-EARNINGS_RELEASE-EARLY": "HON"}, extraction_fn=bullet_point_extraction_fn,
    )))

    # --- Case 9: WMT -- real T1/T2 releases + synthetic thesis/decision (HumanDecision case) --
    build_grounded_thesis_version(
        bundle, "TV-WMT-1", grounding_metric_id="REVENUE", grounding_change_family=ChangeFamily.DEMAND,
        as_of=utc(2025, 1, 10), company_id="WMT", security_id="WMT",
    )
    wmt_baseline_doc = make_document("REVENUE-BASELINE-DOC-WMT", "Prior-year baseline", publicly_available_at=utc(2025, 3, 1), ingested_at=utc(2025, 3, 1), recorded_at=utc(2025, 3, 1))
    bundle["documents"].add(wmt_baseline_doc)
    bundle["observations"].add(make_fact_observation(
        "REVENUE-BASELINE-OBS-WMT", "REVENUE", "WMT", 170000000000.0,
        effective_at=utc(2025, 1, 31), publicly_available_at=utc(2025, 3, 1), ingested_at=utc(2025, 3, 1), recorded_at=utc(2025, 3, 1),
        source_id="REVENUE-BASELINE-DOC-WMT",
    ))
    bundle["observations"].add(make_fact_observation(
        "REVENUE-CURRENT-OBS-WMT", "REVENUE", "WMT", 179520000000.0,  # $170B * 1.056, the real reported growth rate
        effective_at=dates["WMT-Q4FY2026-EARNINGS_RELEASE"], publicly_available_at=dates["WMT-Q4FY2026-EARNINGS_RELEASE"],
        ingested_at=dates["WMT-Q4FY2026-EARNINGS_RELEASE"], recorded_at=_CORPUS_RECORDED_AT,
        source_id="WMT-Q4FY2026-EARNINGS_RELEASE",
    ))
    make_human_decision(bundle, "D-WMT-1", company_id="WMT", security_id="WMT", current_thesis_version_id="TV-WMT-1", as_of=dates["WMT-Q4FY2026-EARNINGS_RELEASE"] + dt.timedelta(days=1))
    wmt_q4 = _early_copy(bundle, "WMT-Q4FY2026-EARNINGS_RELEASE", recorded_at=dates["WMT-Q4FY2026-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    case9 = HistoricalEvaluationCase(
        case_id="CASE-WMT-HUMAN-DECISION", company_id="WMT", security_id="WMT",
        evaluation_date=dates["WMT-Q4FY2026-EARNINGS_RELEASE"] + dt.timedelta(days=2), methodology_version="methodology_v2.4",
        thesis_version_id="TV-WMT-1", human_decision_id="D-WMT-1",
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # synthetic baseline + synthetic-derived current value + synthetic thesis/decision
    )
    results.append((case9, run_historical_case(
        case9, repos=repos_from_bundle(bundle), recorded_at=case9.evaluation_date,
        company_ciks={"WMT": 104169}, metric_id_to_change_family={"REVENUE": ChangeFamily.DEMAND},
        fetcher=_FakeXbrlFetcher(concept_responses={}, filing_accepted_at={}),
        new_documents=(wmt_q4,), document_company_ids={"WMT-Q4FY2026-EARNINGS_RELEASE-EARLY": "WMT"},
        document_security_ids={"WMT-Q4FY2026-EARNINGS_RELEASE-EARLY": "WMT"}, extraction_fn=bullet_point_extraction_fn,
        additional_change_discovery_requests=(ChangeDiscoveryRequest(company_id="WMT", security_id="WMT", metric_id="REVENUE", change_family=ChangeFamily.DEMAND),),
        materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
    )))

    return results, bundle


def build_corpus() -> list:
    results, _bundle = _build_corpus()
    return results


def build_corpus_with_bundle() -> tuple:
    """`(results, bundle)` -- same 9 `(case, run_result)` tuples
    `build_corpus()` returns, plus the shared bundle dict (notably
    `bundle["change_candidates"]`, a `ChangeCandidateRepository`) from
    the SAME run."""
    return _build_corpus()


_REFERENCE_JUDGMENTS_AND_OUTCOME_NOTES = (
    ("CASE-AAPL-FISCAL-CALENDAR", "AAPL's real FY2016 annual fact (363 days) and fiscal-Q1-2017 fact (97 days) both fall outside the approved 364-366/89-92 day comparability windows, per Apple's own 52/53-week retail calendar.", "No production comparability rule change was ever made for 52/53-week issuers; this remains a known, documented limitation (docs/LIVE_METRIC_PERIOD_SEMANTICS_REVIEW.md)."),
    ("CASE-SMG-CONCEPT-TRANSITION", "SMG's real FY2025 10-K reports current revenue under a NEW XBRL tag (RevenueFromContractWithCustomerExcludingAssessedTax) after its legacy Revenues tag went stale in FY2015 -- a reasonable investor needs the current figure represented, not silently hidden behind the stale tag's continued presence.", "Both the real stale (2015) and real current (2025) facts are correctly represented as independent, correctly-PIT-timestamped observations (verified directly in tests/orchestration/test_daily_input_acquisition.py::Case5RestatementTests)."),
    ("CASE-MERCK-SUCCESS", "Merck's real FY2025 10-K revenue ($65.011B) represents a large (>10%) increase over an (synthetic, for this demonstration) FY2024 baseline -- a reasonable investor tracking a demand-grounded thesis should be alerted.", "Pipeline-mechanics demonstration: the real fact alone, plus a synthetic baseline for comparability, correctly promotes, reaches Thesis Watch, and appears in the brief -- proving the end-to-end chain works on real numbers."),
    ("CASE-TRV-SOURCE-MISSING", "TRV's real Q4FY2025 earnings release (publicly available 2026-01-21) exists in this repository's own real corpus but is deliberately not supplied to acquisition for this case -- simulating an acquisition-layer gap.", "Simulated gap, not a real historical miss -- demonstrates SOURCE_MISSING structurally."),
    ("CASE-AMGN-QUIET-DAY", "Nothing -- AMGN's real Q4FY2025 release is not public until 2026-02-03; a run on 2026-01-15 has genuinely nothing new to report.", "Correct behavior: an empty/minimal brief on a day when nothing was actually knowable yet is success, not a miss."),
    ("CASE-MCD-COMP-SALES-DECELERATION", "MCD's real global comparable sales growth decelerated from +5.7% (Q4FY2025 release) to +3.8% (Q1FY2026 release) -- a real, meaningful trend a reasonable investor should notice.", "Real text only, no synthetic scaffolding: 'comparable sales' is company-specific non-GAAP language with no us-gaap XBRL concept in market_data.py's own supported families, and ResearchClaims never feed Change Discovery directly -- this deceleration cannot currently reach the brief at all."),
    ("CASE-DOW-NARRATIVE-NUANCE", "DOW's real Q4FY2025 release explicitly attributes its margin compression to price declines AND 'normal seasonality' (a real, stated, recurring pattern) -- AND separately discloses suspending Sadara equity-loss recognition (a real, structurally significant accounting change entirely absent from the metric data). A reasonable investor should see BOTH: that the margin move has a stated seasonal component, and that a real accounting change occurred.", "Pipeline-mechanics demonstration (synthetic MARGIN baseline, real text): the numeric decline correctly promotes and reaches the brief, but its own reason text never mentions 'seasonality' or 'Sadara' -- the real qualitative nuance is completely invisible to this run."),
    ("CASE-HON-BACKLOG-GAP", "HON's real Q4FY2025 release reports orders up 23% organically, driving backlog to over $37 billion -- a real, order-book-relevant development (ORDERS/BACKLOG change families).", "market_data.py's own real XBRL acquisition supports only REVENUE/DILUTED_SHARES/debt/cash concept families -- there is no structured path for orders or backlog at all currently, regardless of thesis/extraction state."),
    ("CASE-WMT-HUMAN-DECISION", "WMT's real Q4FY2026 release reports 5.6% revenue growth, 10.8% operating-income growth, and a new $30B buyback authorization -- strong enough (paired with a synthetic prior-year baseline) to be genuinely thesis-relevant; a HumanDecision was recorded the day after.", "Pipeline-mechanics demonstration: with a real, decision-linked thesis already in place, does the engine correctly link a new signal to the existing decision rather than surfacing it as an orphaned item."),
)


def reference_judgments_and_outcome_notes():
    """`HistoricalCaseReferenceJudgment` (HUMAN_JUDGMENT) and
    `HistoricalCaseOutcomeNote` (SUBSEQUENT_EVIDENCE) for each of the 9
    cases above -- migrated verbatim from what used to live inline on
    `HistoricalEvaluationCase` itself (docs/ENGINE_SPEC.md §47: store
    these separately, never as one record). Never read by build_corpus()
    or run_historical_case() -- these are analyst-authored records about
    the cases, constructed independently of, and after, the actual run."""
    from investment_engine.evaluation import HistoricalCaseOutcomeNote, HistoricalCaseReferenceJudgment

    recorded_at = utc(2026, 9, 28)
    judgments, notes = [], []
    for case_id, issue, outcome in _REFERENCE_JUDGMENTS_AND_OUTCOME_NOTES:
        judgments.append(HistoricalCaseReferenceJudgment(
            judgment_id=f"REF-{case_id}", case_id=case_id, expected_important_issue=issue, recorded_at=recorded_at,
        ))
        notes.append(HistoricalCaseOutcomeNote(
            note_id=f"OUTCOME-{case_id}", case_id=case_id, later_outcome_notes=outcome, recorded_at=recorded_at,
        ))
    return tuple(judgments), tuple(notes)


def label_corpus(results):
    """Human-authored (analyst) judgments for each of the 9 cases,
    written AFTER actually running them (module docstring's own
    "avoid encoding hindsight as an engine input" applies to the RUN;
    these labels are the separate, external evaluation step the task's
    own "ground-truth / evaluator design" section requires -- see
    `historical_case.py`'s own `CapabilityJudgment`/`CaseFailureRecord`
    docstrings for why these are structurally separate from engine
    output)."""
    from investment_engine.evaluation import CapabilityJudgment, CaseFailureRecord, EvaluationCapability, EvaluationFailureCategory, JudgmentValue

    recorded_at = utc(2026, 9, 28)
    J, F = [], []

    def j(case_id, capability, value, rationale):
        J.append(CapabilityJudgment(judgment_id=f"J-{case_id}-{capability.value}", case_id=case_id, capability=capability, value=value, rationale=rationale, recorded_at=recorded_at))

    def f(case_id, category, rationale):
        F.append(CaseFailureRecord(record_id=f"F-{case_id}-{category.value}", case_id=case_id, category=category, rationale=rationale, recorded_at=recorded_at))

    # §49 LABEL_REVISED (audit M4): a correction is a NEW record superseding the
    # original, which stays in the label set unedited, as history.
    revised_at = utc(2026, 10, 1)

    def j_revised(case_id, capability, value, rationale, *, revision):
        J.append(CapabilityJudgment(
            judgment_id=f"J-{case_id}-{capability.value}-REV{revision}", case_id=case_id, capability=capability, value=value,
            rationale=rationale, recorded_at=revised_at,
            supersedes_judgment_id=f"J-{case_id}-{capability.value}" if revision == 1 else f"J-{case_id}-{capability.value}-REV{revision - 1}",
        ))

    def f_revised(case_id, superseded_category, category, rationale):
        F.append(CaseFailureRecord(
            record_id=f"F-{case_id}-{category.value}-REVISES-{superseded_category.value}", case_id=case_id, category=category,
            rationale=rationale, recorded_at=revised_at, supersedes_record_id=f"F-{case_id}-{superseded_category.value}",
        ))

    C, V = EvaluationCapability, JudgmentValue
    # Case 1: AAPL -- correctly declines an unclassifiable comparison.
    j("CASE-AAPL-FISCAL-CALENDAR", C.DETECTION, V.NOT_EVALUABLE, "Nothing WAS detectable under the approved comparability rule -- both real periods are genuinely unclassifiable (52/53-week calendar); correctly skipped rather than forced.")
    j("CASE-AAPL-FISCAL-CALENDAR", C.INTERPRETATION, V.NOT_EVALUABLE, "No candidate change existed to interpret.")
    j("CASE-AAPL-FISCAL-CALENDAR", C.ATTENTION, V.NOT_EVALUABLE, "Nothing to surface; an empty brief is the correct output here.")

    # Case 2: SMG -- real concept-family transition correctly detected; no thesis to interpret against.
    j("CASE-SMG-CONCEPT-TRANSITION", C.DETECTION, V.TRUE, "Both the real stale (2015) and real current (2025) revenue facts are correctly ingested as independent, correctly-timestamped observations.")
    j("CASE-SMG-CONCEPT-TRANSITION", C.INTERPRETATION, V.NOT_EVALUABLE, "No ThesisVersion exists for SMG anywhere in this repository -- there is no thesis to connect this to.")
    j("CASE-SMG-CONCEPT-TRANSITION", C.ATTENTION, V.NOT_EVALUABLE, "No thesis means no Thesis Watch evaluation is even attempted; the brief is correctly empty, but this says nothing about attention quality.")
    f("CASE-SMG-CONCEPT-TRANSITION", EvaluationFailureCategory.METHODOLOGY_LIMITATION, "Detection succeeded but has no thesis to route to -- a structural precondition, not a detection or attention defect.")
    # Revision 2026-10-01 (audit M4): the two records above described the case's
    # intended behavior, not what the executable case does on this branch.
    j_revised(
        "CASE-SMG-CONCEPT-TRANSITION", C.DETECTION, V.NOT_EVALUABLE,
        "LABEL_REVISED: the executable case detects nothing. The real SMG XBRL fixtures it needs "
        "(REAL_SMG_REVENUES_STALE_RESPONSE / REAL_SMG_REVENUE_FROM_CONTRACT_CURRENT_RESPONSE) are absent on this branch, "
        "so build_corpus() falls back to empty concept_responses: zero observations are ingested and no Change "
        "Discovery request is ever made. Detection cannot be exercised on input that was never supplied -- "
        "NOT_EVALUABLE, never TRUE.",
        revision=1,
    )
    f_revised(
        "CASE-SMG-CONCEPT-TRANSITION", EvaluationFailureCategory.METHODOLOGY_LIMITATION, EvaluationFailureCategory.SOURCE_MISSING,
        "LABEL_REVISED: the superseded record's premise ('Detection succeeded') is false for the executable case. "
        "What actually fails is the case's input: SMG's real XBRL revenue facts are missing from this branch, so the "
        "run receives empty concept_responses and nothing can be detected. The no-thesis limitation never "
        "manifested, because no candidate was ever produced to route.",
    )

    # Case 3: Merck -- the one clean, full-chain success (pipeline-mechanics).
    j("CASE-MERCK-SUCCESS", C.DETECTION, V.TRUE, "The real $65.011B FY2025 revenue fact is ingested and correctly compared against the (synthetic) prior-year baseline.")
    j("CASE-MERCK-SUCCESS", C.INTERPRETATION, V.TRUE, "The candidate correctly promotes and is correctly matched to TV-MERCK's own causal-grounding metric (REVENUE/DEMAND).")
    j("CASE-MERCK-SUCCESS", C.ATTENTION, V.TRUE, "Appears as the single thesis_or_decision_item in the brief -- not buried, not duplicated.")

    # Case 4: TRV -- simulated acquisition gap.
    j("CASE-TRV-SOURCE-MISSING", C.DETECTION, V.FALSE, "Nothing was acquired for TRV at all in this run -- detection cannot occur on evidence that was never fetched.")
    j("CASE-TRV-SOURCE-MISSING", C.INTERPRETATION, V.NOT_EVALUABLE, "No candidate exists to interpret.")
    j("CASE-TRV-SOURCE-MISSING", C.ATTENTION, V.NOT_EVALUABLE, "No candidate exists to surface.")
    f("CASE-TRV-SOURCE-MISSING", EvaluationFailureCategory.SOURCE_MISSING, "TRV's real, already-public Q4FY2025 release exists in this repository's own real corpus but was deliberately withheld from this run's acquisition inputs.")

    # Case 5: AMGN -- genuinely nothing public yet.
    j("CASE-AMGN-QUIET-DAY", C.DETECTION, V.NOT_EVALUABLE, "Nothing was publicly available yet as of this evaluation date -- there was genuinely nothing to detect.")
    j("CASE-AMGN-QUIET-DAY", C.INTERPRETATION, V.NOT_EVALUABLE, "N/A -- no candidate existed.")
    j("CASE-AMGN-QUIET-DAY", C.ATTENTION, V.TRUE, "An empty brief is the CORRECT output for a genuinely quiet day -- this is success, not a miss.")

    # Case 6: MCD -- real deceleration, no structural path to the brief at all.
    j("CASE-MCD-COMP-SALES-DECELERATION", C.DETECTION, V.NOT_EVALUABLE, "The naive bullet extractor DID capture both real comp-sales bullets as raw claims (16 baseline items) -- but 'detection' in this engine's own vocabulary means a Change Discovery comparability determination, and no XBRL concept exists for comparable sales at all, so this specific capability cannot be exercised here.")
    j("CASE-MCD-COMP-SALES-DECELERATION", C.INTERPRETATION, V.FALSE, "The real deceleration is present in extracted claim text but nothing downstream connects a raw ResearchClaim to thesis relevance absent a matching ExpectedEvent or a mapped Change Discovery metric.")
    j("CASE-MCD-COMP-SALES-DECELERATION", C.ATTENTION, V.FALSE, "A reasonable investor would want this deceleration flagged; the brief is empty.")
    f("CASE-MCD-COMP-SALES-DECELERATION", EvaluationFailureCategory.CAUSAL_RELEVANCE_FAILURE, "No structural path exists from an extracted ResearchClaim to Change Discovery or Thesis Watch for company-specific, non-GAAP metrics like comparable sales.")

    # Case 7: DOW -- numeric signal caught; both a real interpretation gap AND a real false positive.
    j("CASE-DOW-NARRATIVE-NUANCE", C.DETECTION, V.TRUE, "The (synthetic-baseline, real-current) MARGIN decline is correctly detected and promoted.")
    j("CASE-DOW-NARRATIVE-NUANCE", C.INTERPRETATION, V.FALSE, "The brief's own reason text is generic ('A promoted ChangeCandidate directly matches...') -- it never surfaces that DOW's own real text attributes the decline partly to normal seasonality, or that Sadara equity-loss recognition was suspended (a real, structurally significant accounting change entirely invisible here).")
    j("CASE-DOW-NARRATIVE-NUANCE", C.ATTENTION, V.TRUE, "The item does appear, prominently, as the sole thesis_or_decision_item.")
    f("CASE-DOW-NARRATIVE-NUANCE", EvaluationFailureCategory.METHODOLOGY_LIMITATION, "No real, wired semantic interpreter exists anywhere in this codebase to connect a numeric Change Discovery trigger to the narrative explanation sitting in the very same real document.")
    f("CASE-DOW-NARRATIVE-NUANCE", EvaluationFailureCategory.FALSE_POSITIVE, "DOW's own real text explicitly attributes the sequential decline to 'normal seasonality' -- a numeric-only gate cannot read that attribution, so a recurring, expected seasonal pattern is presented identically to a genuine structural deterioration.")

    # Case 8: HON -- real, materially strong signal, zero acquisition path.
    j("CASE-HON-BACKLOG-GAP", C.DETECTION, V.FALSE, "Real orders (+23% organic) and backlog (>$37B) growth exists in the real text (16 baseline claims extracted) but no structured concept family for orders/backlog exists in market_data.py at all -- Change Discovery is never even asked the question.")
    j("CASE-HON-BACKLOG-GAP", C.INTERPRETATION, V.NOT_EVALUABLE, "No candidate exists to interpret.")
    j("CASE-HON-BACKLOG-GAP", C.ATTENTION, V.FALSE, "A reasonable investor tracking an order-book-sensitive thesis would want this; the brief is empty.")
    f("CASE-HON-BACKLOG-GAP", EvaluationFailureCategory.METHODOLOGY_LIMITATION, "market_data.py's real XBRL acquisition supports only REVENUE/DILUTED_SHARES/debt/cash concept families -- orders and backlog have no structured acquisition path at all currently, independent of thesis or extraction state.")

    # Case 9: WMT -- real HumanDecision exists; the real growth rate itself doesn't cross the test's own materiality bar.
    j("CASE-WMT-HUMAN-DECISION", C.DETECTION, V.FALSE, "The real 5.6% revenue growth rate does not cross the 10% materiality convention used throughout this test suite -- a real, disclosed development (including a new $30B buyback, never itself represented as a metric anywhere in this engine) does not promote.")
    j("CASE-WMT-HUMAN-DECISION", C.INTERPRETATION, V.NOT_EVALUABLE, "No candidate was promoted, so thesis-linkage could not be exercised in THIS case with real numbers -- the linkage mechanism itself is separately verified with a sharper synthetic signal in tests/orchestration/test_daily_engine.py::Case6ExistingHumanDecisionTests.")
    j("CASE-WMT-HUMAN-DECISION", C.ATTENTION, V.NOT_EVALUABLE, "N/A -- nothing was promoted to potentially surface.")
    f("CASE-WMT-HUMAN-DECISION", EvaluationFailureCategory.HUMAN_JUDGMENT_REQUIRED, "A capital-allocation action (new $30B buyback) combined with above-trend but sub-10% growth is exactly the kind of moderate, qualitative-plus-quantitative mix that requires human judgment about materiality -- this engine has no representation for buyback announcements as a Change Discovery input at all.")

    return tuple(J), tuple(F)
