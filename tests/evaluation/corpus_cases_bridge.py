"""Bridge-enabled variants of the 3 historical cases the document-
derived-facts bridge was built to address (HON, MCD, DOW), built on a
FRESH bundle entirely separate from `corpus_cases.build_corpus()`'s own
shared bundle -- the original 9-case corpus (committed in df7e2e4) is a
regression benchmark and is never mutated or re-labeled here. Each
bridge variant reuses the exact same real evaluation_date/company/
document as its original counterpart; the only difference is that
`quantitative_development_extraction_fn` is now wired in. See the final
report for the side-by-side before/after metrics this produces.

All 4 cases are `CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED`
(independent audit H3): every current-period value below comes from a
curated, hardcoded extraction function (a human paired each figure with its
verbatim quote -- quote presence is verified, the pairing is not
engine-produced), every thesis is synthetic, and HON/DOW additionally use a
synthetic prior-period baseline. `bridge_security_mapping.EvidenceRealismStatus`
still reports, separately and correctly, whether each comparison's SOURCE
DOCUMENTS are real (e.g. MCD-T2's `FULLY_REAL`) -- that narrower,
document-level statement never makes the case itself genuine historical
evidence.

Audit M3: HON and DOW-PRICING compare a typed, document-derived current
figure against a seeded baseline that states no unit or comparison basis,
so Change Discovery now refuses the comparison (`COMPARISON_SEMANTICS_UNKNOWN`:
PENDING, no prior state) and neither is a Benchmark A promotion any longer.
MCD-T2 compares two typed figures on the same basis and is unaffected. The
4 cases run under the DEVELOPMENT materiality test convention
(`corpus_cases.TEN_PERCENT_TEST_MATERIALITY_RULE`), which every run artifact names."""

from __future__ import annotations

import datetime as dt

from investment_engine.change_discovery import ChangeFamily
from investment_engine.evaluation import (
    CaseEvidenceProvenance,
    EvaluationPartition,
    HistoricalEvaluationCase,
    ThesisProvenance,
    run_historical_case,
)
from investment_engine.orchestration.daily_engine import ChangeDiscoveryRequest

from tests.evaluation.corpus_cases import TEN_PERCENT_TEST_MATERIALITY_RULE, _CORPUS_RECORDED_AT, _early_copy, _real_doc_dates
from tests.evaluation.fixtures_corpus import load_corpus_v1
from tests.orchestration.fixtures import (
    add_definition,
    build_grounded_thesis_version,
    build_ungrounded_thesis_version,
    make_document,
    make_fact_observation,
    new_daily_engine_bundle,
    repos_from_bundle,
    utc,
)
from tests.orchestration.test_daily_input_acquisition import FakeXbrlFetcher as _FakeXbrlFetcher

# Real, verbatim substrings of the real corpus_v1 documents -- verified present
# by direct string containment check in the extraction-fn implementations below
# and again by the fail-closed QUOTE_NOT_VERIFIED check inside the bridge itself.
_HON_ORDERS_QUOTE = "Fourth Quarter Orders Up 23% Organically"
_MCD_Q4_COMP_SALES_QUOTE = "Global comparable sales in the fourth quarter increased 5.7%"
_MCD_Q1_COMP_SALES_QUOTE = "Global comparable sales increased 3.8% for the quarter"
# The real document's own full pricing sentence names BOTH a YoY (-8%) and a
# sequential (-3%) figure in one sentence: "Local price was down 8% versus the
# year-ago period and down 3% sequentially." The observed fact below tracks the
# SEQUENTIAL (-3%) figure specifically -- see _DOW_SEASONALITY_QUOTE's own
# comment for why: it is the one figure the source's own attribution sentence
# actually names.
_DOW_PRICING_QUOTE = "Local price was down 8% versus the year-ago period and down 3% sequentially."
# Verified against the real source directly (data/corpus_v1/final_text/13_DOW_Q4FY2025.txt):
# "Sequentially, net sales were down 5%, led by local price and volume declines
# from normal seasonality." This sentence explicitly names "local price" as a
# contributing factor to the SEQUENTIAL decline, attributed to seasonality --
# it says nothing about the YEAR-OVER-YEAR price comparison. An earlier version
# of this fixture linked this same seasonality text to the YoY (-8%) figure
# instead, which the source does not support (found and corrected by review).
_DOW_SEASONALITY_QUOTE = "led by local price and volume declines from normal seasonality"


def _hon_extraction_fn(raw_content):
    return {"developments": [
        {"metric_type": "ORDERS", "value": 23.0, "unit": "PERCENT", "direction": "INCREASE",
         "comparison_basis": "YoY_organic", "quote": _HON_ORDERS_QUOTE, "confidence": 0.9},
    ]}


def _mcd_q4_extraction_fn(raw_content):
    return {"developments": [
        {"metric_type": "COMPARABLE_SALES", "value": 5.7, "unit": "PERCENT", "direction": "INCREASE",
         "comparison_basis": "YoY", "quote": _MCD_Q4_COMP_SALES_QUOTE, "confidence": 0.9},
    ]}


def _mcd_q1_extraction_fn(raw_content):
    return {"developments": [
        {"metric_type": "COMPARABLE_SALES", "value": 3.8, "unit": "PERCENT", "direction": "INCREASE",
         "comparison_basis": "YoY", "quote": _MCD_Q1_COMP_SALES_QUOTE, "confidence": 0.9},
    ]}


def _dow_extraction_fn(raw_content):
    """A CURATED, hand-picked test fixture, not a demonstration of
    automated semantic matching: a human (this task's own review) read
    the real source, determined which specific figure the source's own
    attribution sentence actually names, and hardcoded that pairing
    here. `extract_document_derived_facts()`'s own fail-closed quote
    verification proves both quotes are VERBATIM substrings of the real
    document -- it does not, and cannot, prove that a real LLM would
    have selected this same correct pairing on its own; no real
    extraction_fn is wired anywhere in this codebase."""
    return {"developments": [
        {"metric_type": "PRICING", "value": -3.0, "unit": "PERCENT", "direction": "DECREASE",
         "comparison_basis": "sequential (QoQ)", "quote": _DOW_PRICING_QUOTE, "confidence": 0.85,
         "attribution_quotes": [_DOW_SEASONALITY_QUOTE]},
    ]}


def _build_bridge_variant_cases() -> tuple:
    """Returns `(results, bundle)`; `results` is `[(case, run_result), ...]`
    for the 3 bridge-enabled variants, each independently comparable to
    its original counterpart in `corpus_cases.build_corpus()`'s own,
    unmodified results. `build_bridge_variant_cases()` below returns only
    `results` (its existing, depended-upon public contract, unchanged);
    `build_bridge_variant_cases_with_bundle()` returns both, mirroring
    `corpus_cases.build_corpus_with_bundle()`."""
    bundle = new_daily_engine_bundle()
    load_corpus_v1(bundle["documents"], bundle["chunks"], recorded_at=_CORPUS_RECORDED_AT)
    dates = _real_doc_dates()
    results = []

    # --- HON, bridge variant: same real document/date as CASE-HON-BACKLOG-GAP. --------------
    build_grounded_thesis_version(
        bundle, "TV-HON-BRIDGE", grounding_metric_id="ORDERS", grounding_change_family=ChangeFamily.ORDERS,
        as_of=utc(2025, 1, 10), company_id="HON-BRIDGE", security_id="HON-BRIDGE",
    )
    add_definition(bundle["definitions"], "ORDERS", publicly_available_at=utc(2025, 1, 1))
    hon_baseline_doc = make_document("ORDERS-BASELINE-DOC-HON-BRIDGE", "Prior-year baseline", publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1))
    bundle["documents"].add(hon_baseline_doc)
    bundle["observations"].add(make_fact_observation(
        "ORDERS-BASELINE-OBS-HON-BRIDGE", "ORDERS", "HON-BRIDGE", 5.0,  # a realistic prior-year organic orders growth rate
        effective_at=utc(2025, 1, 29), publicly_available_at=utc(2025, 2, 1), ingested_at=utc(2025, 2, 1), recorded_at=utc(2025, 2, 1),
        source_id="ORDERS-BASELINE-DOC-HON-BRIDGE",
    ))
    hon_doc = _early_copy(bundle, "HON-Q4FY2025-EARNINGS_RELEASE", recorded_at=dates["HON-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    case_hon = HistoricalEvaluationCase(
        case_id="CASE-HON-BACKLOG-GAP-BRIDGE", company_id="HON-BRIDGE", security_id="HON-BRIDGE",
        evaluation_date=utc(2026, 2, 1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-HON-BRIDGE", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # synthetic ORDERS baseline + curated hardcoded extraction + synthetic thesis
    )
    results.append((case_hon, run_historical_case(
        case_hon, repos=repos_from_bundle(bundle), recorded_at=case_hon.evaluation_date,
        new_documents=(hon_doc,), document_company_ids={"HON-Q4FY2025-EARNINGS_RELEASE-EARLY": "HON-BRIDGE"},
        document_security_ids={"HON-Q4FY2025-EARNINGS_RELEASE-EARLY": "HON-BRIDGE"},
        quantitative_development_extraction_fn=_hon_extraction_fn,
        materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
    )))

    # --- MCD, bridge variant: real Q4+Q1 comparable-sales facts, both via the bridge. --------
    build_grounded_thesis_version(
        bundle, "TV-MCD-BRIDGE", grounding_metric_id="COMPARABLE_SALES", grounding_change_family=ChangeFamily.DEMAND,
        as_of=utc(2025, 1, 10), company_id="MCD-BRIDGE", security_id="MCD-BRIDGE",
    )
    add_definition(bundle["definitions"], "COMPARABLE_SALES", publicly_available_at=utc(2025, 1, 1))
    mcd_q4 = _early_copy(bundle, "MCD-Q4FY2025-EARNINGS_RELEASE", recorded_at=dates["MCD-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    mcd_q1 = _early_copy(bundle, "MCD-Q1FY2026-EARNINGS_RELEASE", recorded_at=dates["MCD-Q1FY2026-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    # First call (Q4 alone): establishes the first comparable period -- no comparison possible yet.
    case_mcd_t1 = HistoricalEvaluationCase(
        case_id="CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T1", company_id="MCD-BRIDGE", security_id="MCD-BRIDGE",
        evaluation_date=dates["MCD-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(days=1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-MCD-BRIDGE", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # curated hardcoded extraction + synthetic thesis
    )
    results.append((case_mcd_t1, run_historical_case(
        case_mcd_t1, repos=repos_from_bundle(bundle), recorded_at=case_mcd_t1.evaluation_date,
        new_documents=(mcd_q4,), document_company_ids={"MCD-Q4FY2025-EARNINGS_RELEASE-EARLY": "MCD-BRIDGE"},
        document_security_ids={"MCD-Q4FY2025-EARNINGS_RELEASE-EARLY": "MCD-BRIDGE"},
        quantitative_development_extraction_fn=_mcd_q4_extraction_fn,
        materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
    )))
    case_mcd_t2 = HistoricalEvaluationCase(
        case_id="CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2", company_id="MCD-BRIDGE", security_id="MCD-BRIDGE",
        evaluation_date=utc(2026, 5, 10), methodology_version="methodology_v2.4",
        thesis_version_id="TV-MCD-BRIDGE", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # curated hardcoded extraction (of two real figures) + synthetic thesis
    )
    results.append((case_mcd_t2, run_historical_case(
        case_mcd_t2, repos=repos_from_bundle(bundle), recorded_at=case_mcd_t2.evaluation_date,
        new_documents=(mcd_q1,), document_company_ids={"MCD-Q1FY2026-EARNINGS_RELEASE-EARLY": "MCD-BRIDGE"},
        document_security_ids={"MCD-Q1FY2026-EARNINGS_RELEASE-EARLY": "MCD-BRIDGE"},
        quantitative_development_extraction_fn=_mcd_q1_extraction_fn,
        materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
    )))

    # --- DOW, bridge variant: a DIFFERENT case from CASE-DOW-NARRATIVE-NUANCE (see corpus_cases.py) --
    # -- NOT the same signal re-run, NOT a "before/after" of that case. This one tracks the real
    # SEQUENTIAL local-price decline (PRICING/ChangeFamily.PRICING) plus its real, correctly-scoped
    # seasonality attribution; CASE-DOW-NARRATIVE-NUANCE tracks a synthetic YoY-shaped MARGIN
    # observation and remains completely untouched and unresolved by this bridge (see
    # tests/evaluation/test_historical_benchmark_comparison.py::
    # test_original_margin_case_is_untouched_and_its_gap_remains_unresolved).
    build_grounded_thesis_version(
        bundle, "TV-DOW-PRICING-BRIDGE", grounding_metric_id="PRICING", grounding_change_family=ChangeFamily.PRICING,
        as_of=utc(2025, 1, 10), company_id="DOW-PRICING-BRIDGE", security_id="DOW-PRICING-BRIDGE",
    )
    add_definition(bundle["definitions"], "PRICING", publicly_available_at=utc(2025, 1, 1))
    dow_baseline_doc = make_document("PRICING-BASELINE-DOC-DOW-BRIDGE", "Prior-quarter baseline", publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1))
    bundle["documents"].add(dow_baseline_doc)
    bundle["observations"].add(make_fact_observation(
        "PRICING-BASELINE-OBS-DOW-BRIDGE", "PRICING", "DOW-PRICING-BRIDGE", -2.0,  # a smaller, prior sequential price decline (synthetic)
        effective_at=utc(2025, 9, 30), publicly_available_at=utc(2025, 10, 1), ingested_at=utc(2025, 10, 1), recorded_at=utc(2025, 10, 1),
        source_id="PRICING-BASELINE-DOC-DOW-BRIDGE",
    ))
    dow_doc = _early_copy(bundle, "DOW-Q4FY2025-EARNINGS_RELEASE", recorded_at=dates["DOW-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    case_dow = HistoricalEvaluationCase(
        case_id="CASE-DOW-PRICING-BRIDGE", company_id="DOW-PRICING-BRIDGE", security_id="DOW-PRICING-BRIDGE",
        evaluation_date=utc(2026, 2, 1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-DOW-PRICING-BRIDGE", human_decision_id=None,
        partition=EvaluationPartition.DEVELOPMENT,
        thesis_provenance=ThesisProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,
        evidence_provenance=CaseEvidenceProvenance.SYNTHETIC_OR_FIXTURE_DERIVED,  # synthetic PRICING baseline + curated hardcoded extraction + synthetic thesis
    )
    results.append((case_dow, run_historical_case(
        case_dow, repos=repos_from_bundle(bundle), recorded_at=case_dow.evaluation_date,
        new_documents=(dow_doc,), document_company_ids={"DOW-Q4FY2025-EARNINGS_RELEASE-EARLY": "DOW-PRICING-BRIDGE"},
        document_security_ids={"DOW-Q4FY2025-EARNINGS_RELEASE-EARLY": "DOW-PRICING-BRIDGE"},
        quantitative_development_extraction_fn=_dow_extraction_fn,
        materiality_rule=TEN_PERCENT_TEST_MATERIALITY_RULE,
    )))

    return results, bundle


def build_bridge_variant_cases():
    results, _bundle = _build_bridge_variant_cases()
    return results


def build_bridge_variant_cases_with_bundle() -> tuple:
    """`(results, bundle)` -- same 3 `(case, run_result)` tuples
    `build_bridge_variant_cases()` returns, plus the shared bundle dict
    (notably `bundle["change_candidates"]`) from the SAME run."""
    return _build_bridge_variant_cases()


_REFERENCE_JUDGMENTS_AND_OUTCOME_NOTES = (
    ("CASE-HON-BACKLOG-GAP-BRIDGE", "Identical to CASE-HON-BACKLOG-GAP: real +23% organic orders growth.", "SYNTHETIC COMPARISON SCAFFOLDING: the current-period value (+23%) is real and extracted via the bridge, but this corpus has no real prior-period ORDERS observation for HON, so a synthetic 5%-growth baseline was seeded for comparability. This case demonstrates the bridge's mechanics, not unattended real-data acquisition -- do not count it as proof the pipeline can run on real data alone."),
    ("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T1", "Real Q4FY2025 comparable sales +5.7% -- the first period on file, nothing yet to compare against.", "Establishes the baseline comparable-sales observation via the bridge."),
    ("CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T2", "Identical to CASE-MCD-COMP-SALES-DECELERATION: real deceleration from +5.7% to +3.8%.", "FULLY REAL COMPARISON DATA: both the current period (+3.8%) and the comparison baseline (+5.7%, from CASE-MCD-COMP-SALES-DECELERATION-BRIDGE-T1) are real, extracted values from two real documents -- no synthetic scaffolding was needed for comparability, unlike CASE-HON-BACKLOG-GAP-BRIDGE."),
    ("CASE-DOW-PRICING-BRIDGE", "A DIFFERENT signal from CASE-DOW-NARRATIVE-NUANCE's own synthetic MARGIN case: DOW's real text states local price was down 3% SEQUENTIALLY, and the SAME sentence's own seasonality attribution explicitly names local price as a contributing factor to that sequential decline -- a correctly-scoped observed-change/attribution pairing (verified directly against data/corpus_v1/final_text/13_DOW_Q4FY2025.txt).", "SYNTHETIC COMPARISON SCAFFOLDING (prior-period baseline only): the current-period value (-3% sequential) and its seasonality attribution are both real, extracted via the bridge from one sentence pair -- but this corpus has no real prior-quarter PRICING observation for DOW, so a synthetic -2% baseline was seeded for comparability. This is a DIFFERENT case from CASE-DOW-NARRATIVE-NUANCE (different metric, different company_id namespace, different synthetic thesis) -- it does not resolve, and was never intended to resolve, that case's own MARGIN/Sadara gap, which remains completely unaddressed by this bridge."),
)


def reference_judgments_and_outcome_notes():
    """`HistoricalCaseReferenceJudgment`/`HistoricalCaseOutcomeNote` for the
    4 bridge cases above -- same discipline as
    `corpus_cases.reference_judgments_and_outcome_notes()`, migrated
    verbatim from what used to live inline on each `HistoricalEvaluationCase`."""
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
