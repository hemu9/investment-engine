"""A controlled, 5-case expansion of the historical corpus, built per
this task's own explicit process: the selection below was FROZEN --
written out, with its real source quotes and predicted classifications,
BEFORE this module's own `build_expansion_cases()` was ever run or its
output inspected. Nothing here was added, dropped, or reworded after
seeing what the engine actually produced (see
`tests/evaluation/test_corpus_expansion_results.py` for the
after-the-fact comparison against these frozen predictions).

**Selection criteria (contemporaneous, never outcome-based):** five
real, previously-unused corpus_v1 companies/document-pairs (UNH, HD, TRV,
JNJ, JPM -- the only five of the ten real corpus_v1 companies with no
existing case in `corpus_cases.py`/`corpus_cases_bridge.py`), chosen for
what their own real Q4FY2025/Q1FY2026 releases actually disclose, read
directly, not for whether this engine is expected to succeed or fail on
them:

1. **CASE-UNH-GUIDANCE-RAISE-BRIDGE** -- a real, disclosed GUIDANCE raise
   (adjusted FY2026 EPS outlook: $17.75 -> $18.25) -- a genuinely
   meaningful, positive development by ordinary investor judgment.
   ALLOWLISTED metric type (`GUIDANCE`); both periods are REAL documents,
   no synthetic baseline. PREDICTED (before running): magnitude ~2.8%
   ((18.25-17.75)/17.75), NOT_MATERIAL under the 10% rule -- a real
   "meaningful-by-substance, quiet-by-magnitude" case.

2. **CASE-HD-COMPARABLE-SALES-RATE-BRIDGE** -- real, sequential
   comparable-sales growth RATES from two real documents: +0.4%
   (Q4FY2025) -> +0.6% (Q1FY2026). ALLOWLISTED (`COMPARABLE_SALES`), no
   synthetic scaffolding. PREDICTED (before running): because this
   module's own `ChangeDiscoveryEngine.evaluate()` computes magnitude as
   a PERCENTAGE CHANGE OF THE RATE ITSELF ((0.6-0.4)/0.4*100 = 50%), this
   is predicted to promote as MATERIAL -- despite the underlying business
   move being a marginal +0.2 percentage-point improvement, nowhere near
   what "50% more material" would suggest to a reader. This is flagged in
   advance as a suspected small-base-rate methodology artifact, not
   assumed to be a real success or failure until the actual run is
   inspected. HD's own real release also separately discloses a real
   53rd-week comparability confound in its YoY EPS figures ($2.58 vs
   $3.02 per share, partly explained by "approximately $0.30" of
   disclosed 53rd-week benefit in the prior year) -- recorded here as
   real qualitative context, never fed to the engine as a metric.

3. **CASE-TRV-BUYBACK-CAPITAL-ALLOCATION-BRIDGE** -- a real, disclosed
   discrete capital-allocation event: "Board of Directors Authorizes an
   Additional $5.0 Billion of Share Repurchases" (Q4FY2025, single real
   document, no comparison period -- a new-event fact, not a
   period-over-period one). ALLOWLISTED (`CAPITAL_ALLOCATION_ACTION`).
   PREDICTED (before running): the fact is correctly captured and
   persisted by the document-derived-facts bridge, but -- because it has
   no `prior_value` at all -- `ChangeDiscoveryEngine`'s own magnitude
   computation cannot produce a percentage, so it is predicted to always
   resolve `NOT_MATERIAL` under this corpus's standard materiality rule,
   regardless of the action's real economic size. This is a DIFFERENT,
   more specific finding than `CASE-WMT-HUMAN-DECISION`'s own buyback gap
   (WMT's case never even attempts to represent its buyback as a metric
   at all): here, the fact genuinely exists as a real, persisted
   `DocumentDerivedMetricFact`, and the gap is the materiality rule's own
   inability to act on a discrete event, not an acquisition-layer gap.

4. **CASE-JNJ-SALES-GROWTH-NO-PATH** -- real Q4FY2025 reported sales
   growth of 9.1% YoY (also real full-year growth of 6.0%), extracted via
   the SAME unmodified `bullet_point_extraction_fn` real bullets
   already used by `CASE-MCD-COMP-SALES-DECELERATION`/
   `CASE-HON-BACKLOG-GAP`'s own non-bridge form (JNJ's own real release
   uses "•" bullets, unlike JPM's -- see case 5). No metric type for
   generic "reported sales growth" exists in
   `document_derived_facts.ALLOWED_METRIC_TYPES` at all (only
   `COMPARABLE_SALES`, a issuer-specific retail convention, is
   allowlisted -- JNJ's own real disclosure is a plain reported/
   operational growth rate, a different concept). PREDICTED (before
   running): the same CAUSAL_RELEVANCE_FAILURE pattern already documented
   for MCD/HON -- a real ResearchClaim is extracted, but nothing connects
   it to Change Discovery.

5. **CASE-JPM-EARNINGS-QUALITY-NO-PATH** -- a real, disclosed GAAP-vs-
   adjusted divergence: "net income of $13.0 billion" (GAAP) vs Jamie
   Dimon's own quoted "$14.7 billion excluding a significant item" --
   a genuine comparability/attribution challenge (an investor comparing
   raw GAAP net income quarter-over-quarter would be misled by a
   one-time item this engine has no representation for at all, similar
   in kind to UNH's own $1.6B one-time charge, not tested here to keep
   this case's own scope narrow). **A real, previously undemonstrated
   extraction-fixture limitation, found while building this case (worth
   recording, not silently working around): JPM's own real release
   contains ZERO "•" bullet characters** (`grep -c "•"` on the real
   source file returns 0), so the existing, unmodified
   `bullet_point_extraction_fn` -- which splits only on "•" -- would
   extract NOTHING from it at all, not even the Dimon quote. Rather than
   reformatting JPM's own real text (which would corrupt real source
   content) or silently swapping in a different real company, this case
   uses one, explicitly-labeled, hand-picked verbatim quote (mirroring
   `corpus_cases_bridge.py`'s own established "CURATED fixture, not
   automated capability" pattern for `_dow_extraction_fn`) rather than
   the generic bullet splitter. PREDICTED (before running): same
   CAUSAL_RELEVANCE_FAILURE pattern as case 4 -- the claim is extracted,
   real, and verbatim-verified, but has no path to Change Discovery.

None of these five predictions were adjusted after running -- see
`tests/evaluation/test_corpus_expansion_results.py`'s own module
docstring for the actual, as-run outcome for each, including any
prediction that turned out to be WRONG (reported as such, not
silently corrected here)."""

from __future__ import annotations

import datetime as dt

from investment_engine.change_discovery import ChangeFamily
from investment_engine.evaluation import HistoricalEvaluationCase, run_historical_case
from investment_engine.change_discovery.enums import Direction

from tests.evaluation.corpus_cases import _CORPUS_RECORDED_AT, _early_copy, _real_doc_dates
from tests.evaluation.fixtures_corpus import bullet_point_extraction_fn, load_corpus_v1
from tests.orchestration.fixtures import (
    add_definition,
    build_grounded_thesis_version,
    new_daily_engine_bundle,
    repos_from_bundle,
    ten_percent_materiality_rule,
    utc,
)

# Real, verbatim substrings of the real corpus_v1 documents -- each verified present by direct
# string containment in this module's own source; also re-verified by the fail-closed
# QUOTE_NOT_VERIFIED check inside extract_document_derived_facts() itself for the bridge cases.
_UNH_Q4_GUIDANCE_QUOTE = "Adjusted Earnings Greater Than $17.75 Per Share"
_UNH_Q1_GUIDANCE_QUOTE = "Adjusted Earnings of Greater Than $18.25 Per Share"
_HD_Q4_COMP_SALES_QUOTE = "Comparable sales for the fourth quarter of fiscal 2025 increased 0.4%, and comparable sales in the U.S.\xa0increased 0.3%."
# Real-source note (found while building this case): the Q4 release uses a non-breaking space
# (U+00A0) between "U.S." and "increased" where the Q1 release below uses an ordinary space --
# a real, un-normalized inconsistency in the source HTML-derived text, not a typo introduced
# here. The quote above matches it exactly; `extract_document_derived_facts`'s own fail-closed
# verbatim-substring check caught the mismatch when this quote first used an ordinary space.
_HD_Q1_COMP_SALES_QUOTE = "Comparable sales for the first quarter of fiscal 2026 increased 0.6%, and comparable sales in the U.S. increased 0.4%."
_TRV_BUYBACK_QUOTE = "Board of Directors Authorizes an Additional $5.0 Billion of Share Repurchases"
_JPM_EARNINGS_QUALITY_QUOTE = "The Firm concluded the year with a strong fourth quarter, generating net income of $14.7 billion excluding a significant item."


def _unh_q4_extraction_fn(raw_content):
    return {"developments": [
        {"metric_type": "GUIDANCE", "value": 17.75, "unit": "USD_PER_SHARE", "direction": "INCREASE",
         "comparison_basis": "FY2026 adjusted EPS guidance (as first issued)", "quote": _UNH_Q4_GUIDANCE_QUOTE, "confidence": 0.9},
    ]}


def _unh_q1_extraction_fn(raw_content):
    return {"developments": [
        {"metric_type": "GUIDANCE", "value": 18.25, "unit": "USD_PER_SHARE", "direction": "INCREASE",
         "comparison_basis": "FY2026 adjusted EPS guidance (as raised)", "quote": _UNH_Q1_GUIDANCE_QUOTE, "confidence": 0.9},
    ]}


def _hd_q4_extraction_fn(raw_content):
    return {"developments": [
        {"metric_type": "COMPARABLE_SALES", "value": 0.4, "unit": "PERCENT", "direction": "INCREASE",
         "comparison_basis": "YoY", "quote": _HD_Q4_COMP_SALES_QUOTE, "confidence": 0.9},
    ]}


def _hd_q1_extraction_fn(raw_content):
    return {"developments": [
        {"metric_type": "COMPARABLE_SALES", "value": 0.6, "unit": "PERCENT", "direction": "INCREASE",
         "comparison_basis": "YoY", "quote": _HD_Q1_COMP_SALES_QUOTE, "confidence": 0.9},
    ]}


def _trv_extraction_fn(raw_content):
    return {"developments": [
        {"metric_type": "CAPITAL_ALLOCATION_ACTION", "value": 5.0, "unit": "USD_BILLIONS", "direction": "INCREASE",
         "comparison_basis": None, "quote": _TRV_BUYBACK_QUOTE, "confidence": 0.9},
    ]}


def _jpm_earnings_quality_extraction_fn(raw_content):
    """A CURATED, hand-picked single-quote fixture, not automated bullet
    parsing (module docstring's own case-5 note: JPM's own real release
    has zero '•' bullet characters, so the generic
    `bullet_point_extraction_fn` would extract nothing from it at all)."""
    return {"facts": [{"claim_type": "OTHER", "claim_text": _JPM_EARNINGS_QUALITY_QUOTE}],
            "inferences": [], "unknowns": [], "contradicting_evidence": [], "source_ids": [], "confidence": None}


def build_expansion_cases() -> list:
    """Returns `[(case, run_result), ...]` for the 5 new cases, each on
    its own fresh, independent bundle (these are five unrelated real
    companies, not before/after variants of anything in `corpus_cases.py`
    -- no shared bundle is needed or appropriate)."""
    dates = _real_doc_dates()
    results = []

    # --- Case 1: UNH -- real guidance raise, predicted quiet-by-magnitude despite real substance
    bundle = new_daily_engine_bundle()
    load_corpus_v1(bundle["documents"], bundle["chunks"], recorded_at=_CORPUS_RECORDED_AT)
    build_grounded_thesis_version(
        bundle, "TV-UNH", grounding_metric_id="GUIDANCE", grounding_change_family=ChangeFamily.GUIDANCE,
        as_of=utc(2025, 1, 10), company_id="UNH", security_id="UNH",
    )
    add_definition(bundle["definitions"], "GUIDANCE", publicly_available_at=utc(2025, 1, 1))
    unh_q4 = _early_copy(bundle, "UNH-Q4FY2025-EARNINGS_RELEASE", recorded_at=dates["UNH-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    unh_q1 = _early_copy(bundle, "UNH-Q1FY2026-EARNINGS_RELEASE", recorded_at=dates["UNH-Q1FY2026-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    case_unh_t1 = HistoricalEvaluationCase(
        case_id="CASE-UNH-GUIDANCE-RAISE-BRIDGE-T1", company_id="UNH", security_id="UNH",
        evaluation_date=dates["UNH-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(days=1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-UNH", human_decision_id=None,
        expected_important_issue="Real FY2026 adjusted EPS guidance as first issued ($17.75) -- the first period on file, nothing yet to compare against.",
        later_outcome_notes="Establishes the baseline guidance observation via the bridge.",
        is_real_historical_thesis=False,
    )
    results.append((case_unh_t1, run_historical_case(
        case_unh_t1, repos=repos_from_bundle(bundle), recorded_at=case_unh_t1.evaluation_date,
        new_documents=(unh_q4,), document_company_ids={"UNH-Q4FY2025-EARNINGS_RELEASE-EARLY": "UNH"},
        document_security_ids={"UNH-Q4FY2025-EARNINGS_RELEASE-EARLY": "UNH"},
        quantitative_development_extraction_fn=_unh_q4_extraction_fn,
        materiality_rule=ten_percent_materiality_rule,
    )))
    case_unh_t2 = HistoricalEvaluationCase(
        case_id="CASE-UNH-GUIDANCE-RAISE-BRIDGE-T2", company_id="UNH", security_id="UNH",
        evaluation_date=dates["UNH-Q1FY2026-EARNINGS_RELEASE"] + dt.timedelta(days=1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-UNH", human_decision_id=None,
        expected_important_issue="Real FY2026 adjusted EPS guidance raised from $17.75 to $18.25 -- a genuinely positive, disclosed development.",
        later_outcome_notes="PREDICTED (frozen before running): magnitude ~2.8%, NOT_MATERIAL under the 10% rule -- real, positive news the numeric-only gate is too coarse to catch.",
        is_real_historical_thesis=False,
    )
    results.append((case_unh_t2, run_historical_case(
        case_unh_t2, repos=repos_from_bundle(bundle), recorded_at=case_unh_t2.evaluation_date,
        new_documents=(unh_q1,), document_company_ids={"UNH-Q1FY2026-EARNINGS_RELEASE-EARLY": "UNH"},
        document_security_ids={"UNH-Q1FY2026-EARNINGS_RELEASE-EARLY": "UNH"},
        quantitative_development_extraction_fn=_unh_q1_extraction_fn,
        materiality_rule=ten_percent_materiality_rule,
    )))

    # --- Case 2: HD -- real sequential comparable-sales rates, predicted small-base artifact ----
    bundle = new_daily_engine_bundle()
    load_corpus_v1(bundle["documents"], bundle["chunks"], recorded_at=_CORPUS_RECORDED_AT)
    build_grounded_thesis_version(
        bundle, "TV-HD", grounding_metric_id="COMPARABLE_SALES", grounding_change_family=ChangeFamily.DEMAND,
        as_of=utc(2025, 1, 10), company_id="HD", security_id="HD",
    )
    add_definition(bundle["definitions"], "COMPARABLE_SALES", publicly_available_at=utc(2025, 1, 1))
    hd_q4 = _early_copy(bundle, "HD-Q4FY2025-EARNINGS_RELEASE", recorded_at=dates["HD-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    hd_q1 = _early_copy(bundle, "HD-Q1FY2026-EARNINGS_RELEASE", recorded_at=dates["HD-Q1FY2026-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    case_hd_t1 = HistoricalEvaluationCase(
        case_id="CASE-HD-COMPARABLE-SALES-RATE-BRIDGE-T1", company_id="HD", security_id="HD",
        evaluation_date=dates["HD-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(days=1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-HD", human_decision_id=None,
        expected_important_issue="Real Q4FY2025 comparable sales +0.4% -- the first period on file, nothing yet to compare against. Real YoY EPS also declined ($2.58 vs $3.02/share), a large part of which the release itself attributes to fiscal 2024's real, disclosed 53rd week (approximately $0.30/share) -- recorded here as real qualitative context, never fed to the engine.",
        later_outcome_notes="Establishes the baseline comparable-sales observation via the bridge.",
        is_real_historical_thesis=False,
    )
    results.append((case_hd_t1, run_historical_case(
        case_hd_t1, repos=repos_from_bundle(bundle), recorded_at=case_hd_t1.evaluation_date,
        new_documents=(hd_q4,), document_company_ids={"HD-Q4FY2025-EARNINGS_RELEASE-EARLY": "HD"},
        document_security_ids={"HD-Q4FY2025-EARNINGS_RELEASE-EARLY": "HD"},
        quantitative_development_extraction_fn=_hd_q4_extraction_fn,
        materiality_rule=ten_percent_materiality_rule,
    )))
    case_hd_t2 = HistoricalEvaluationCase(
        case_id="CASE-HD-COMPARABLE-SALES-RATE-BRIDGE-T2", company_id="HD", security_id="HD",
        evaluation_date=dates["HD-Q1FY2026-EARNINGS_RELEASE"] + dt.timedelta(days=1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-HD", human_decision_id=None,
        expected_important_issue="Real Q1FY2026 comparable sales +0.6%, up from +0.4% in Q4FY2025 -- a marginal +0.2 percentage-point real improvement.",
        later_outcome_notes="PREDICTED (frozen before running): because magnitude is computed as a percentage change OF THE RATE itself ((0.6-0.4)/0.4*100=50%), this is predicted to promote as MATERIAL -- a suspected small-base-rate methodology artifact, not a real business inflection. See test_corpus_expansion_results.py for whether this prediction held.",
        is_real_historical_thesis=False,
    )
    results.append((case_hd_t2, run_historical_case(
        case_hd_t2, repos=repos_from_bundle(bundle), recorded_at=case_hd_t2.evaluation_date,
        new_documents=(hd_q1,), document_company_ids={"HD-Q1FY2026-EARNINGS_RELEASE-EARLY": "HD"},
        document_security_ids={"HD-Q1FY2026-EARNINGS_RELEASE-EARLY": "HD"},
        quantitative_development_extraction_fn=_hd_q1_extraction_fn,
        materiality_rule=ten_percent_materiality_rule,
    )))

    # --- Case 3: TRV -- real discrete buyback authorization, predicted structurally unpromotable
    bundle = new_daily_engine_bundle()
    load_corpus_v1(bundle["documents"], bundle["chunks"], recorded_at=_CORPUS_RECORDED_AT)
    build_grounded_thesis_version(
        bundle, "TV-TRV-BUYBACK", grounding_metric_id="CAPITAL_ALLOCATION_ACTION", grounding_change_family=ChangeFamily.CAPITAL_ALLOCATION,
        as_of=utc(2025, 1, 10), company_id="TRV-BUYBACK", security_id="TRV-BUYBACK",
    )
    add_definition(bundle["definitions"], "CAPITAL_ALLOCATION_ACTION", publicly_available_at=utc(2025, 1, 1))
    trv_doc = _early_copy(bundle, "TRV-Q4FY2025-EARNINGS_RELEASE", recorded_at=dates["TRV-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    case_trv = HistoricalEvaluationCase(
        case_id="CASE-TRV-BUYBACK-CAPITAL-ALLOCATION-BRIDGE", company_id="TRV-BUYBACK", security_id="TRV-BUYBACK",
        evaluation_date=dates["TRV-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(days=1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-TRV-BUYBACK", human_decision_id=None,
        expected_important_issue="TRV's real Q4FY2025 release discloses a new $5.0 billion share-repurchase authorization -- a real, discrete capital-allocation event with no natural period-over-period comparison value.",
        later_outcome_notes="PREDICTED (frozen before running): the fact is captured and persisted by the bridge, but has no prior_value, so magnitude cannot be computed and this is predicted to resolve NOT_MATERIAL under the standard rule regardless of the action's real size -- a materiality-rule limitation for discrete events, distinct from CASE-WMT-HUMAN-DECISION's own acquisition-layer gap (WMT's buyback is never represented as a metric at all; here it is represented, but cannot be acted on).",
        is_real_historical_thesis=False,
    )
    results.append((case_trv, run_historical_case(
        case_trv, repos=repos_from_bundle(bundle), recorded_at=case_trv.evaluation_date,
        new_documents=(trv_doc,), document_company_ids={"TRV-Q4FY2025-EARNINGS_RELEASE-EARLY": "TRV-BUYBACK"},
        document_security_ids={"TRV-Q4FY2025-EARNINGS_RELEASE-EARLY": "TRV-BUYBACK"},
        quantitative_development_extraction_fn=_trv_extraction_fn,
        materiality_rule=ten_percent_materiality_rule,
    )))

    # --- Case 4: JNJ -- real sales growth, no allowlisted metric path (CAUSAL_RELEVANCE_FAILURE)
    bundle = new_daily_engine_bundle()
    load_corpus_v1(bundle["documents"], bundle["chunks"], recorded_at=_CORPUS_RECORDED_AT)
    build_grounded_thesis_version(bundle, "TV-JNJ", as_of=utc(2025, 1, 10), company_id="JNJ", security_id="JNJ")
    jnj_doc = _early_copy(bundle, "JNJ-Q4FY2025-EARNINGS_RELEASE", recorded_at=dates["JNJ-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    case_jnj = HistoricalEvaluationCase(
        case_id="CASE-JNJ-SALES-GROWTH-NO-PATH", company_id="JNJ", security_id="JNJ",
        evaluation_date=dates["JNJ-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(days=1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-JNJ", human_decision_id=None,
        expected_important_issue="JNJ's real Q4FY2025 release reports 9.1% reported sales growth to $24.6 billion YoY (real, disclosed, and stated directly in the release's own headline bullet) -- a real, meaningful-by-ordinary-judgment development.",
        later_outcome_notes="PREDICTED (frozen before running), and confirmed by CASE-MCD-COMP-SALES-DECELERATION/CASE-HON-BACKLOG-GAP's own already-documented pattern: 'reported sales growth' has no entry in document_derived_facts.ALLOWED_METRIC_TYPES, so no bridge path exists; a real ResearchClaim is extracted but nothing connects it to Change Discovery (CAUSAL_RELEVANCE_FAILURE).",
        is_real_historical_thesis=True,
    )
    results.append((case_jnj, run_historical_case(
        case_jnj, repos=repos_from_bundle(bundle), recorded_at=case_jnj.evaluation_date,
        new_documents=(jnj_doc,), document_company_ids={"JNJ-Q4FY2025-EARNINGS_RELEASE-EARLY": "JNJ"},
        document_security_ids={"JNJ-Q4FY2025-EARNINGS_RELEASE-EARLY": "JNJ"},
        extraction_fn=bullet_point_extraction_fn,
    )))

    # --- Case 5: JPM -- real GAAP-vs-adjusted divergence, no allowlisted metric path -------------
    bundle = new_daily_engine_bundle()
    load_corpus_v1(bundle["documents"], bundle["chunks"], recorded_at=_CORPUS_RECORDED_AT)
    build_grounded_thesis_version(bundle, "TV-JPM", as_of=utc(2025, 1, 10), company_id="JPM", security_id="JPM")
    jpm_doc = _early_copy(bundle, "JPM-Q4FY2025-EARNINGS_RELEASE", recorded_at=dates["JPM-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(hours=1))
    case_jpm = HistoricalEvaluationCase(
        case_id="CASE-JPM-EARNINGS-QUALITY-NO-PATH", company_id="JPM", security_id="JPM",
        evaluation_date=dates["JPM-Q4FY2025-EARNINGS_RELEASE"] + dt.timedelta(days=1), methodology_version="methodology_v2.4",
        thesis_version_id="TV-JPM", human_decision_id=None,
        expected_important_issue="JPM's real Q4FY2025 release reports GAAP net income of $13.0 billion, while its own CEO is quoted disclosing $14.7 billion 'excluding a significant item' -- a real, disclosed comparability/attribution challenge: a naive GAAP-only comparison across quarters would be distorted by a one-time item this engine has no representation for.",
        later_outcome_notes="PREDICTED (frozen before running): same CAUSAL_RELEVANCE_FAILURE pattern as case 4 -- no allowlisted metric type exists for 'net income' or 'significant item' adjustments, so even a correctly-extracted, verbatim-verified claim has no path to Change Discovery. Separately, this case's own extraction_fn is a hand-curated single quote, not the generic bullet_point_extraction_fn, because JPM's real release contains zero '•' bullets (see module docstring's own case-5 note) -- a real, previously undemonstrated format-dependence limitation of that fixture, not of the engine itself.",
        is_real_historical_thesis=True,
    )
    results.append((case_jpm, run_historical_case(
        case_jpm, repos=repos_from_bundle(bundle), recorded_at=case_jpm.evaluation_date,
        new_documents=(jpm_doc,), document_company_ids={"JPM-Q4FY2025-EARNINGS_RELEASE-EARLY": "JPM"},
        document_security_ids={"JPM-Q4FY2025-EARNINGS_RELEASE-EARLY": "JPM"},
        extraction_fn=_jpm_earnings_quality_extraction_fn,
    )))

    return results
