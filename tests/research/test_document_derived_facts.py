"""`research.document_derived_facts` -- the document-evidence -> Change
Discovery bridge. Critical distinction under test throughout: a
VERIFIED, allowlisted, unambiguous development becomes a real FACT
`MetricObservation`; anything missing/ambiguous/unsupported fails
closed, preserving the grounding `ResearchClaim` but never fabricating
a structured change."""

from __future__ import annotations

import datetime as dt
import unittest

from investment_engine.change_discovery.enums import ChangeFamily, Direction
from investment_engine.point_in_time.documents import InMemorySourceChunkRepository, InMemorySourceDocumentRepository, RawDocumentContent, SourceDocument
from investment_engine.point_in_time.metrics import InMemoryMetricObservationRepository
from investment_engine.research.claims import InMemoryResearchClaimRepository
from investment_engine.research.document_derived_facts import (
    InMemoryDocumentDerivedMetricFactRepository,
    ALLOWED_METRIC_TYPES,
    DevelopmentRejectionReason,
    comparison_semantics_lookup,
    extract_document_derived_facts,
    materialize_metric_observation,
)


def utc(year, month, day, hour=0, minute=0, second=0):
    return dt.datetime(year, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


_REAL_TEXT = (
    "Fourth Quarter Orders Up 23% Organically, Driving Backlog to Over $37 Billion. "
    "Sequentially, net sales were down 5%, led by local price and volume declines from normal seasonality. "
    "The Company suspended Sadara equity loss recognition in the first quarter of 2026 in accordance with GAAP."
)


def _bundle():
    documents = InMemorySourceDocumentRepository()
    chunks = InMemorySourceChunkRepository(documents)
    claims = InMemoryResearchClaimRepository(documents, chunks)
    metric_observations = InMemoryMetricObservationRepository(documents, chunks)
    document = SourceDocument(
        document_version_id="DOC-1", source_id="DOC-1", source_type="SEC_EXHIBIT", document_location="https://example.com",
        raw_content=RawDocumentContent(_REAL_TEXT), content_hash=RawDocumentContent(_REAL_TEXT).content_hash(),
        publicly_available_at=utc(2026, 1, 29), ingested_at=utc(2026, 1, 29), recorded_at=utc(2026, 1, 29),
    )
    documents.add(document)
    return {"documents": documents, "chunks": chunks, "claims": claims, "metric_observations": metric_observations, "document": document}


def _extract(bundle, developments, as_of=None, extracted_at=None):
    def fn(raw_content):
        return {"developments": developments}
    return extract_document_derived_facts(
        bundle["document"], claims=bundle["claims"], semantic_fn=fn,
        as_of=as_of or utc(2026, 2, 1), extracted_at=extracted_at or utc(2026, 2, 1),
        company_id="HON", security_id="HON", run_id="RUN-1", methodology_version="methodology_v2.4",
        model_name="m", model_version="v", prompt_version="p",
    )


class ProvenanceTests(unittest.TestCase):
    def test_accepted_fact_carries_full_provenance(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{
            "metric_type": "ORDERS", "value": 23.0, "unit": "PERCENT", "direction": "INCREASE",
            "comparison_basis": "YoY_organic", "quote": "Fourth Quarter Orders Up 23% Organically",
        }])
        self.assertEqual(len(result.facts), 1)
        fact = result.facts[0]
        self.assertEqual(fact.source_document_version_id, "DOC-1")
        self.assertEqual(fact.evidence_quote, "Fourth Quarter Orders Up 23% Organically")
        self.assertIsNotNone(bundle["claims"].get(fact.grounding_claim_id))
        self.assertEqual(bundle["claims"].get(fact.grounding_claim_id).claim_text, fact.evidence_quote)

    def test_grounding_claim_is_never_discarded_even_when_structured_promotion_fails(self) -> None:
        """The claim persists even for a metric_type outside the
        allowlist -- CLAUDE.md's "preserve negative evidence"."""
        bundle = _bundle()
        result = _extract(bundle, [{
            "metric_type": "SADARA_ACCOUNTING_CHANGE", "value": 1.0, "unit": "EVENT", "direction": "INCREASE",
            "quote": "The Company suspended Sadara equity loss recognition in the first quarter of 2026 in accordance with GAAP.",
        }])
        self.assertEqual(result.facts, ())
        self.assertEqual(len(result.rejected_items), 1)
        self.assertEqual(result.rejected_items[0].reason, DevelopmentRejectionReason.UNSUPPORTED_METRIC_TYPE)


class PitTests(unittest.TestCase):
    def test_extraction_from_a_not_yet_public_document_is_refused(self) -> None:
        bundle = _bundle()
        with self.assertRaises(Exception):
            _extract(bundle, [{"metric_type": "ORDERS", "value": 1.0, "unit": "PERCENT", "direction": "INCREASE", "quote": "Fourth Quarter Orders Up 23% Organically"}], as_of=utc(2026, 1, 1))


class AllowedMetricMappingTests(unittest.TestCase):
    def test_every_allowed_metric_type_maps_to_a_real_approved_change_family(self) -> None:
        for metric_type, (metric_id, change_family) in ALLOWED_METRIC_TYPES.items():
            self.assertIsInstance(change_family, ChangeFamily)
            self.assertTrue(metric_id)

    def test_customer_concentration_is_deliberately_unsupported(self) -> None:
        self.assertNotIn("CUSTOMER_CONCENTRATION", ALLOWED_METRIC_TYPES)

    def test_unsupported_metric_type_is_rejected_not_guessed(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{"metric_type": "MADE_UP_METRIC", "value": 5.0, "unit": "PERCENT", "direction": "INCREASE", "quote": "Fourth Quarter Orders Up 23% Organically"}])
        self.assertEqual(result.facts, ())
        self.assertEqual(result.rejected_items[0].reason, DevelopmentRejectionReason.UNSUPPORTED_METRIC_TYPE)


class MissingValueHandlingTests(unittest.TestCase):
    def test_missing_value_is_rejected(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{"metric_type": "ORDERS", "unit": "PERCENT", "direction": "INCREASE", "quote": "Fourth Quarter Orders Up 23% Organically"}])
        self.assertEqual(result.rejected_items[0].reason, DevelopmentRejectionReason.MISSING_OR_INVALID_VALUE)

    def test_missing_unit_is_rejected(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{"metric_type": "ORDERS", "value": 23.0, "direction": "INCREASE", "quote": "Fourth Quarter Orders Up 23% Organically"}])
        self.assertEqual(result.rejected_items[0].reason, DevelopmentRejectionReason.MISSING_UNIT)

    def test_missing_direction_is_rejected(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{"metric_type": "ORDERS", "value": 23.0, "unit": "PERCENT", "quote": "Fourth Quarter Orders Up 23% Organically"}])
        self.assertEqual(result.rejected_items[0].reason, DevelopmentRejectionReason.MISSING_OR_INVALID_DIRECTION)

    def test_invalid_direction_string_is_rejected_not_coerced(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{"metric_type": "ORDERS", "value": 23.0, "unit": "PERCENT", "direction": "UP", "quote": "Fourth Quarter Orders Up 23% Organically"}])
        self.assertEqual(result.rejected_items[0].reason, DevelopmentRejectionReason.MISSING_OR_INVALID_DIRECTION)

    def test_missing_prior_value_stays_missing_never_fabricated(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{"metric_type": "ORDERS", "value": 23.0, "unit": "PERCENT", "direction": "INCREASE", "quote": "Fourth Quarter Orders Up 23% Organically"}])
        self.assertEqual(len(result.facts), 1)
        self.assertIsNone(result.facts[0].prior_value)


class QuoteVerificationTests(unittest.TestCase):
    def test_a_hallucinated_quote_not_present_in_the_real_document_is_rejected(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{"metric_type": "ORDERS", "value": 99.0, "unit": "PERCENT", "direction": "INCREASE", "quote": "Orders exploded 99% this quarter, a figure never actually stated"}])
        self.assertEqual(result.facts, ())
        self.assertEqual(result.rejected_items[0].reason, DevelopmentRejectionReason.QUOTE_NOT_VERIFIED)

    def test_a_paraphrased_attribution_quote_is_silently_dropped_not_fabricated(self) -> None:
        """Attribution quotes are verified the same way -- a paraphrase
        (not verbatim) is simply not linked, never invented."""
        bundle = _bundle()
        result = _extract(bundle, [{
            "metric_type": "ORDERS", "value": 23.0, "unit": "PERCENT", "direction": "INCREASE",
            "quote": "Fourth Quarter Orders Up 23% Organically",
            "attribution_quotes": ["management says this was a seasonally strong quarter"],  # paraphrase, not verbatim
        }])
        self.assertEqual(len(result.facts), 1)
        self.assertEqual(result.facts[0].attribution_claim_ids, ())


class IssuerSpecificMetricTests(unittest.TestCase):
    def test_comparable_sales_is_flagged_issuer_specific(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{"metric_type": "COMPARABLE_SALES", "value": 3.8, "unit": "PERCENT", "direction": "INCREASE", "quote": "Fourth Quarter Orders Up 23% Organically"}])
        self.assertTrue(result.facts[0].is_issuer_specific_definition)

    def test_orders_is_not_flagged_issuer_specific(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{"metric_type": "ORDERS", "value": 23.0, "unit": "PERCENT", "direction": "INCREASE", "quote": "Fourth Quarter Orders Up 23% Organically"}])
        self.assertFalse(result.facts[0].is_issuer_specific_definition)


class QualitativeAttributionPreservationTests(unittest.TestCase):
    def test_observed_change_and_attributed_explanation_are_separate_records(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{
            "metric_type": "ORDERS", "value": -5.0, "unit": "PERCENT", "direction": "DECREASE",
            "quote": "Sequentially, net sales were down 5%, led by local price and volume declines from normal seasonality.",
            "attribution_quotes": ["declines from normal seasonality"],
        }])
        fact = result.facts[0]
        self.assertEqual(len(fact.attribution_claim_ids), 1)
        attribution_claim = bundle["claims"].get(fact.attribution_claim_ids[0])
        self.assertEqual(attribution_claim.claim_text, "declines from normal seasonality")
        self.assertNotEqual(attribution_claim.claim_id, fact.grounding_claim_id)
        # The numeric fact's own value/direction are untouched by the attribution.
        self.assertEqual(fact.value, -5.0)
        self.assertEqual(fact.direction, Direction.DECREASE)


class DuplicateSuppressionTests(unittest.TestCase):
    def test_materializing_the_same_fact_twice_is_a_safe_no_op(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [{"metric_type": "ORDERS", "value": 23.0, "unit": "PERCENT", "direction": "INCREASE", "quote": "Fourth Quarter Orders Up 23% Organically"}])
        fact = result.facts[0]
        facts = InMemoryDocumentDerivedMetricFactRepository()
        first = materialize_metric_observation(fact, metric_observations=bundle["metric_observations"], document_derived_facts=facts)
        second = materialize_metric_observation(fact, metric_observations=bundle["metric_observations"], document_derived_facts=facts)
        self.assertIsNotNone(first)
        self.assertIsNone(second)
        # Audit M3: the typed fact is persisted WITH its observation, exactly once.
        self.assertEqual(facts.for_observation_id(first.observation_id), fact)


class ComparisonSemanticsLookupTests(unittest.TestCase):
    def test_a_materialized_observation_resolves_to_its_own_facts_typed_semantics(self) -> None:
        # Audit M3: the semantics MetricObservation itself does not carry stay
        # reachable at comparison time -- exactly the fact's own unit/basis.
        import dataclasses

        from investment_engine.change_discovery import ObservationComparisonSemantics

        bundle = _bundle()
        result = _extract(bundle, [{
            "metric_type": "ORDERS", "value": 23.0, "unit": "PERCENT", "direction": "INCREASE",
            "comparison_basis": "YoY_organic", "quote": "Fourth Quarter Orders Up 23% Organically",
        }])
        facts = InMemoryDocumentDerivedMetricFactRepository()
        observation = materialize_metric_observation(result.facts[0], metric_observations=bundle["metric_observations"], document_derived_facts=facts)
        lookup = comparison_semantics_lookup(facts)
        self.assertEqual(lookup(observation), ObservationComparisonSemantics(unit="PERCENT", comparison_basis="YoY_organic"))
        # Any observation without a fact (e.g. XBRL) is definition-governed.
        self.assertIsNone(lookup(dataclasses.replace(observation, observation_id="XBRL-OBSERVATION")))


class NoInvestmentMethodologyTests(unittest.TestCase):
    def test_no_new_change_family_is_defined_anywhere_in_this_module(self) -> None:
        import inspect
        from investment_engine.research import document_derived_facts
        source = inspect.getsource(document_derived_facts)
        self.assertNotIn("class ChangeFamily", source)

    def test_no_buy_sell_or_score_field_anywhere(self) -> None:
        import dataclasses
        from investment_engine.research.document_derived_facts import DocumentDerivedMetricFact
        field_names = {f.name for f in dataclasses.fields(DocumentDerivedMetricFact)}
        for forbidden in ("buy", "sell", "score", "recommendation", "attractive"):
            self.assertFalse(any(forbidden in name for name in field_names), field_names)

    def test_extractor_never_decides_promotion_only_materialize_writes_an_observation(self) -> None:
        """extract_document_derived_facts() itself never touches a
        MetricObservationRepository at all -- promotion/materiality
        remains entirely ChangeDiscoveryEngine.evaluate()'s own job."""
        import inspect
        from investment_engine.research.document_derived_facts import extract_document_derived_facts
        source = inspect.getsource(extract_document_derived_facts)
        self.assertNotIn("metric_observations", source)


class FiscalPeriodFieldTests(unittest.TestCase):
    """Corpus V2 -003 fields: value_kind and period_scope are stated together
    or not at all; flows and levels carry no direction; the extraction
    input hash covers the document's content."""

    _ORDERS = {"metric_type": "ORDERS", "value": 23.0, "unit": "PERCENT", "direction": "INCREASE",
               "comparison_basis": "YOY_ORGANIC", "quote": "Fourth Quarter Orders Up 23% Organically"}

    def test_a_typed_rate_is_accepted_with_both_fields(self) -> None:
        result = _extract(_bundle(), [dict(self._ORDERS, value_kind="RATE_OF_CHANGE", period_scope="QUARTER")])
        self.assertEqual(len(result.facts), 1)
        fact = result.facts[0]
        self.assertEqual((fact.value_kind.value, fact.period_scope.value), ("RATE_OF_CHANGE", "QUARTER"))

    def test_one_field_alone_or_an_unknown_value_is_rejected(self) -> None:
        for extra in ({"value_kind": "RATE_OF_CHANGE"}, {"period_scope": "QUARTER"},
                      {"value_kind": "RATE", "period_scope": "QUARTER"}, {"value_kind": "RATE_OF_CHANGE", "period_scope": "Q"}):
            with self.subTest(extra=extra):
                result = _extract(_bundle(), [dict(self._ORDERS, **extra)])
                self.assertEqual(result.facts, ())
                self.assertEqual(result.rejected_items[0].reason, DevelopmentRejectionReason.INVALID_SEMANTIC_FIELD)

    def test_a_level_must_carry_no_direction(self) -> None:
        backlog = {"metric_type": "BACKLOG", "value": 37e9, "unit": "USD", "comparison_basis": "NONE",
                   "quote": "Driving Backlog to Over $37 Billion", "value_kind": "STOCK_LEVEL", "period_scope": "POINT_IN_TIME"}
        rejected = _extract(_bundle(), [dict(backlog, direction="INCREASE")])
        self.assertEqual(rejected.rejected_items[0].reason, DevelopmentRejectionReason.DIRECTION_NOT_APPLICABLE)
        accepted = _extract(_bundle(), [dict(backlog, direction=None)])
        self.assertEqual(len(accepted.facts), 1)
        self.assertIsNone(accepted.facts[0].direction)

    def test_a_legacy_fact_without_the_new_fields_still_requires_a_direction(self) -> None:
        result = _extract(_bundle(), [dict(self._ORDERS, direction=None)])
        self.assertEqual(result.rejected_items[0].reason, DevelopmentRejectionReason.MISSING_OR_INVALID_DIRECTION)
        legacy = _extract(_bundle(), [self._ORDERS]).facts[0]
        self.assertIsNone(legacy.value_kind)
        self.assertIsNone(legacy.period_scope)

    def test_the_semantics_lookup_carries_the_new_fields(self) -> None:
        bundle = _bundle()
        result = _extract(bundle, [dict(self._ORDERS, value_kind="RATE_OF_CHANGE", period_scope="QUARTER")])
        facts = InMemoryDocumentDerivedMetricFactRepository()
        observation = materialize_metric_observation(result.facts[0], metric_observations=bundle["metric_observations"], document_derived_facts=facts)
        semantics = comparison_semantics_lookup(facts)(observation)
        self.assertEqual((semantics.value_kind.value, semantics.period_scope.value), ("RATE_OF_CHANGE", "QUARTER"))

    def test_the_input_hash_changes_with_the_document_content(self) -> None:
        first = _extract(_bundle(), [self._ORDERS]).facts[0].input_hash
        changed_text = _REAL_TEXT + " Restated."
        bundle = _bundle()
        bundle["document"] = SourceDocument(
            document_version_id="DOC-1", source_id="DOC-1", source_type="SEC_EXHIBIT", document_location="https://example.com",
            raw_content=RawDocumentContent(changed_text), content_hash=RawDocumentContent(changed_text).content_hash(),
            publicly_available_at=utc(2026, 1, 29), ingested_at=utc(2026, 1, 29), recorded_at=utc(2026, 1, 29),
        )
        second = _extract(bundle, [self._ORDERS]).facts[0].input_hash
        self.assertNotEqual(first, second)
