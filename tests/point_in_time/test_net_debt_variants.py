"""Net-debt N2, the shared pure module (`point_in_time.net_debt_variants`). Owner approval 2026-10-13 of
docs/METHOD_CHANGE_RFC_NET_DEBT_N2_COMPONENT_VARIANTS.md Revision 5 (§11); acceptance tests in
docs/S0_NET_DEBT_N2_IMPLEMENTATION.md §5.

Covers variant identity and the trusted instant-chunk format, the strict parser, V-N2 (each failure reason, one
tampered binding at a time), N2-D availability, exact arithmetic independent of any decimal context, the comparison
matrix with the R4 correction, the exact component assessment, binary64 conversion, valuation fidelity and its
recorded text.

All values are SYNTHETIC. They are not market evidence.
"""

from __future__ import annotations

import datetime as dt
import decimal
import json
import random
import sys
import unittest
from fractions import Fraction

from investment_engine.point_in_time.documents import (
    InMemorySourceChunkRepository,
    InMemorySourceDocumentRepository,
    RawDocumentContent,
    SourceChunk,
)
from investment_engine.point_in_time.metrics import MetricObservation, MetricValueCategory
from investment_engine.point_in_time.net_debt_components import (
    COMPONENT_CONCEPT_METRIC_IDS,
    RepresentationOutcome,
    assess_component_values,
)
from investment_engine.point_in_time.net_debt_variants import (
    Comparison,
    FidelityResult,
    InstantVariantFailure,
    ReportedQuantity,
    VerifiedInstantVariant,
    assess_component_quantities,
    binary64,
    check_valuation_fidelity,
    compare_component_claims,
    compare_quantities,
    component_quantity,
    exact_decimal_text,
    exact_decimal_value,
    instant_availability_is_uncertain,
    instant_chunk_locator,
    instant_fact_text,
    instant_variant_key,
    parse_instant_fact_text,
    quantity_total,
    verify_instant_variant,
    verify_instant_variant_chunk,
)
from investment_engine.point_in_time.period_identity import (
    _CANONICAL_FACT_FIELDS,
    JsonNumberToken,
    canonical_fact_text,
    fact_chunk_id,
    fact_observation_id,
    fact_value_token,
)
from tests.point_in_time.fixtures import make_document, utc

ACCN = "0007777-26-000001"
DOC = f"SEC-XBRL-FILING-{ACCN}"
END = "2025-12-31"
E = utc(2025, 12, 31)
PUB = utc(2026, 2, 20, 21)
REC = utc(2026, 9, 1)
CIK = 7777


def exact(text: str, unit: str | None = "USD", value: float | None = None) -> ReportedQuantity:
    return ReportedQuantity(Fraction(text), float(text) if value is None else value, unit)


def floating(value, unit: str | None = None) -> ReportedQuantity:
    return ReportedQuantity(None, value, unit)


def text_for(value: str = "100", *, concept: str = "DebtCurrent", unit: str = "USD", end: str = END, accn: str = ACCN,
             filed="2026-02-20", fy=2025, fp="FY") -> str:
    return instant_fact_text(taxonomy="us-gaap", concept=concept, unit=unit, end=end, accn=accn, form="10-K",
                             filed=filed, fy=fy, fp=fp, token=fact_value_token(JsonNumberToken(value)))


def binding(value: str = "100", *, concept: str = "DebtCurrent", metric_id: str = "DEBT_CURRENT", unit: str = "USD",
            text: str | None = None, document: str = DOC, chunk_id: str | None = None, observation_id: str | None = None,
            reported_value=None, effective_at: dt.datetime = E, source_content_hash: str | None = None):
    """A producer-shaped (observation, chunk) pair; each keyword tampers one binding."""
    text = text if text is not None else text_for(value, concept=concept, unit=unit)
    raw = RawDocumentContent(text)
    chunk = SourceChunk(chunk_id=chunk_id or fact_chunk_id(text), document_version_id=document,
                        locator=instant_chunk_locator(taxonomy="us-gaap", concept=concept, unit=unit, end=END, accn=ACCN),
                        raw_text=raw, content_hash=raw.content_hash(), publicly_available_at=PUB, ingested_at=REC,
                        recorded_at=REC)
    key = instant_variant_key(taxonomy="us-gaap", concept=concept, unit=unit, end=END, accn=ACCN, val_token=value)
    observation = MetricObservation(
        observation_id=observation_id or fact_observation_id(CIK, metric_id, key), metric_id=metric_id,
        company_id="CO", category=MetricValueCategory.FACT,
        reported_value=float(value) if reported_value is None else reported_value, effective_at=effective_at,
        publicly_available_at=PUB, ingested_at=REC, recorded_at=REC, source_id=DOC, source_chunk_id=chunk.chunk_id,
        source_content_hash=source_content_hash or chunk.content_hash)
    return observation, chunk


class IdentityAndChunkFormatTests(unittest.TestCase):
    def test_the_instant_text_is_stage_1s_canonical_fact_with_a_null_start_and_no_frame(self) -> None:
        text = text_for("100")
        self.assertEqual(text, canonical_fact_text(
            taxonomy="us-gaap", concept="DebtCurrent", unit="USD", start=None, end=END, accn=ACCN, form="10-K",
            filed="2026-02-20", fy=2025, fp="FY", val_token="100", val_token_origin=fact_value_token(JsonNumberToken("100")).origin))
        self.assertEqual(tuple(sorted(json.loads(text))), tuple(sorted(_CANONICAL_FACT_FIELDS)))
        self.assertIsNone(json.loads(text)["start"])
        self.assertNotIn("frame", text)

    def test_equivalent_spellings_are_one_variant_and_other_units_or_decimals_are_not(self) -> None:
        def key(value: str, unit: str = "USD") -> str:
            return instant_variant_key(taxonomy="us-gaap", concept="DebtCurrent", unit=unit, end=END, accn=ACCN,
                                       val_token=value)
        self.assertEqual({key("100"), key("100.0"), key("1e2"), key("1.00E+2")}, {key("100")})
        self.assertNotEqual(key("100"), key("100", "EUR"))
        # Float-colliding decimals: one float, two reported values, two variants.
        self.assertEqual(float("9007199254740992"), float("9007199254740993"))
        self.assertNotEqual(key("9007199254740992"), key("9007199254740993"))

    def test_the_locator_names_the_concept_unit_instant_and_accession(self) -> None:
        self.assertEqual(instant_chunk_locator(taxonomy="us-gaap", concept="DebtCurrent", unit="USD", end=END, accn=ACCN),
                         f"companyconcept us-gaap:DebtCurrent units[USD] INSTANT {END} accn {ACCN}")

    def test_the_concept_map_names_exactly_the_eight_component_metrics(self) -> None:
        from investment_engine.point_in_time import market_data
        self.assertIs(market_data.DEBT_COMPONENT_METRIC_IDS, COMPONENT_CONCEPT_METRIC_IDS)
        self.assertEqual(len(set(COMPONENT_CONCEPT_METRIC_IDS.values())), 8)


class StrictParserTests(unittest.TestCase):
    def test_every_text_the_producer_writes_parses(self) -> None:
        for kwargs in ({}, {"filed": None, "fy": None, "fp": None}, {"fy": JsonNumberToken("2025.0")},
                       {"fp": True}, {"value": "-0"}, {"value": "1e-400"}, {"unit": "EUR"}):
            value = kwargs.pop("value", "100")
            with self.subTest(kwargs=kwargs, value=value):
                text = text_for(value, **kwargs)
                parsed = parse_instant_fact_text(text)
                self.assertIsNotNone(parsed, text)
                self.assertIsNone(parsed["start"])

    def test_anything_but_exactly_one_canonical_instant_fact_is_refused(self) -> None:
        good = text_for("100")
        fields = json.loads(good)

        def dumps(mapping, **kwargs) -> str:
            return json.dumps(mapping, sort_keys=True, separators=(",", ":"), ensure_ascii=False, **kwargs)

        cases = {
            "not a string": b"{}",
            "not JSON": "not json",
            "a list": "[]",
            "an extra field (frame)": dumps({**fields, "frame": "CY2025Q4I"}),
            "a missing field": dumps({k: v for k, v in fields.items() if k != "fp"}),
            "a duration (non-null start)": dumps({**fields, "start": "2025-01-01"}),
            "a non-string unit": dumps({**fields, "unit": 1}),
            "a non-string end": dumps({**fields, "end": 20251231}),
            "a non-string accession": dumps({**fields, "accn": 7777}),
            "a numeric value token": dumps({**fields, "val_token": 100}),
            "an unknown token origin": dumps({**fields, "val_token_origin": "GUESSED"}),
            "a value token outside the JSON number grammar": dumps({**fields, "val_token": "1_000"}),
            "a padded value token": dumps({**fields, "val_token": " 100"}),
            "a NaN value token": dumps({**fields, "val_token": "NaN"}),
            "a non-numeric constant": good.replace('"fy":2025', '"fy":NaN'),
            "whitespace": dumps(fields, indent=1),
            "keys out of order": json.dumps(dict(reversed(list(fields.items()))), separators=(",", ":"),
                                            ensure_ascii=False),
            "an escaped character": good.replace('"10-K"', '"10\\u002dK"'),
            "a duplicated key": good[:-1] + ',"accn":"0007777-26-000002"}',
            "a nested value": dumps({**fields, "form": {"x": 1}}),
        }
        self.assertIsNotNone(parse_instant_fact_text(good))
        for label, text in cases.items():
            with self.subTest(label):
                self.assertIsNone(parse_instant_fact_text(text))


class VerificationTests(unittest.TestCase):
    def test_a_producer_shaped_binding_verifies_with_its_unit_and_exact_value(self) -> None:
        observation, chunk = binding("0.1")
        verified = verify_instant_variant_chunk(observation, chunk)
        self.assertIsInstance(verified, VerifiedInstantVariant)
        self.assertEqual((verified.unit, verified.canonical_decimal, verified.exact), ("USD", "0.1", Fraction(1, 10)))

    def test_each_failure_reason_by_tampering_one_binding(self) -> None:
        other_text = text_for("100", concept="LongTermDebt")
        cases = {
            InstantVariantFailure.CHUNK_HASH_OR_ID_MISMATCH: [
                binding(source_content_hash="0" * 64),
                binding(chunk_id="XBRL-FACT-" + "0" * 64),
            ],
            InstantVariantFailure.CHUNK_OF_ANOTHER_DOCUMENT: [binding(document="SEC-XBRL-FILING-0007777-26-000009")],
            InstantVariantFailure.NOT_ONE_CANONICAL_INSTANT_FACT: [
                binding(text=json.dumps({"concept": "DebtCurrent"})),
                binding(text=text_for("100").replace('"start":null', '"start":"2025-01-01"')),
            ],
            InstantVariantFailure.CONCEPT_NOT_THIS_COMPONENT: [binding(text=other_text)],
            InstantVariantFailure.END_NOT_THE_OBSERVATION_DATE: [
                binding(effective_at=utc(2024, 12, 31)), binding(effective_at=utc(2025, 12, 31, 12)),
                binding(effective_at=dt.datetime(2025, 12, 31, tzinfo=dt.timezone(dt.timedelta(hours=1)))),
            ],
            InstantVariantFailure.NOT_THE_ACCESSIONS_FILING_DOCUMENT: [
                binding(text=text_for("100", accn="0007777-26-000009")),
            ],
            InstantVariantFailure.VALUE_TOKEN_NOT_FINITE: [binding(text=text_for("100").replace('"val_token":"100"',
                                                                                               '"val_token":"1e400"'))],
            InstantVariantFailure.VALUE_NOT_THE_OBSERVATIONS: [binding(reported_value=101.0), binding(reported_value=100)],
            InstantVariantFailure.VARIANT_ID_NOT_RECOMPUTED: [
                binding(observation_id="XBRL-7777-DEBT_CURRENT-V-" + "0" * 64),
                binding(observation_id=f"XBRL-7777-DEBT_CURRENT-{ACCN}-INSTANT-{END}"),
                binding(observation_id="XBRL-CO-" + binding()[0].observation_id.split("-", 2)[2]),
                binding(text=text_for("100", unit="EUR")),
            ],
        }
        for reason, pairs in cases.items():
            for n, (observation, chunk) in enumerate(pairs):
                with self.subTest(reason=reason.value, case=n):
                    self.assertIs(verify_instant_variant_chunk(observation, chunk), reason)
        self.assertIs(verify_instant_variant_chunk(binding()[0], None), InstantVariantFailure.CHUNK_MISSING)

    def test_verification_through_a_chunk_store_is_read_only_and_fails_closed_without_one(self) -> None:
        documents = InMemorySourceDocumentRepository()
        chunks = InMemorySourceChunkRepository(documents)
        documents.add(make_document(DOC, "filing", source_type="SEC_XBRL_FILING", publicly_available_at=PUB,
                                    ingested_at=REC, recorded_at=REC))
        observation, chunk = binding()
        self.assertIs(verify_instant_variant(observation, None), InstantVariantFailure.NO_CHUNK_REPOSITORY)
        self.assertIs(verify_instant_variant(observation, chunks), InstantVariantFailure.CHUNK_MISSING)
        chunks.add(chunk)
        self.assertIsInstance(verify_instant_variant(observation, chunks), VerifiedInstantVariant)
        self.assertEqual(len(chunks.for_document_version(DOC)), 1)


class AvailabilityTests(unittest.TestCase):
    def test_availability_is_uncertain_only_on_the_variants_own_contradicting_evidence(self) -> None:
        acceptance = utc(2026, 2, 20, 21)
        self.assertFalse(instant_availability_is_uncertain("2026-02-20", acceptance))
        self.assertFalse(instant_availability_is_uncertain("2026-02-21", acceptance))  # 00:00 UTC+14 = 02-20 10:00 UTC
        self.assertTrue(instant_availability_is_uncertain("2026-02-22", acceptance))
        self.assertTrue(instant_availability_is_uncertain("2026-06-01", acceptance))
        for filed in (None, "", "2026-13-01", "Feb 20 2026", 20260220, JsonNumberToken("20260220")):
            with self.subTest(filed=filed):
                self.assertTrue(instant_availability_is_uncertain(filed, acceptance))

    def test_the_boundary_is_the_earliest_instant_of_the_filed_date_anywhere(self) -> None:
        earliest = utc(2026, 2, 19, 10)  # 2026-02-20 00:00 at UTC+14
        self.assertFalse(instant_availability_is_uncertain("2026-02-20", earliest))
        self.assertTrue(instant_availability_is_uncertain("2026-02-20", earliest - dt.timedelta(microseconds=1)))


class ExactArithmeticTests(unittest.TestCase):
    CASES = {
        "long coefficients: 1E28 + 1 vs 1E28": (["10000000000000000000000000000", "1"], "10000000000000000000000000000",
                                                Comparison.DIFFERENT),
        "widely separated exponents: 1E30 + 1E-30 vs 1E30": (["1e30", "1e-30"], "1e30", Comparison.DIFFERENT),
        "agreement only exact arithmetic establishes": (["12345678901234567890123456789.5", "0.5"],
                                                        "12345678901234567890123456790", Comparison.EQUAL),
        "0.1 + 0.2 vs 0.3": (["0.1", "0.2"], "0.3", Comparison.EQUAL),
        "float-colliding decimals": (["9007199254740992", "0"], "9007199254740993", Comparison.DIFFERENT),
    }

    def test_sums_are_exact_and_independent_of_the_ambient_decimal_context(self) -> None:
        def outcomes() -> dict:
            return {name: compare_quantities(quantity_total(exact(m) for m in members), exact(total))
                    for name, (members, total, _expected) in self.CASES.items()}
        expected = {name: case[2] for name, case in self.CASES.items()}
        self.assertEqual(outcomes(), expected)
        for precision in (5, 28, 200):
            for rounding in (decimal.ROUND_HALF_EVEN, decimal.ROUND_DOWN, decimal.ROUND_CEILING):
                with self.subTest(precision=precision, rounding=rounding), decimal.localcontext() as context:
                    context.prec, context.rounding = precision, rounding
                    self.assertEqual(outcomes(), expected)

    def test_cancellation_is_exact_while_the_float_value_follows_valuation_arithmetic(self) -> None:
        total = quantity_total([exact("1e30"), exact("1")])
        self.assertEqual(total.exact - Fraction(10 ** 30), 1)
        self.assertEqual(total.value - 1e30, 0.0)  # the float sum lost the 1

    def test_a_sum_is_exact_only_when_every_member_is_and_has_a_unit_only_when_all_share_it(self) -> None:
        self.assertIsNone(quantity_total([exact("1"), floating(2.0)]).exact)
        self.assertEqual(quantity_total([exact("1"), floating(2.0)]).value, 3.0)
        self.assertEqual(quantity_total([exact("1"), exact("2")]).unit, "USD")
        self.assertIsNone(quantity_total([exact("1"), exact("2", "EUR")]).unit)
        self.assertIsNone(quantity_total([exact("1"), exact("2", None)]).unit)


class ComparisonMatrixTests(unittest.TestCase):
    def test_every_cell_of_the_matrix(self) -> None:
        cases = [
            # recorded units that differ: never agreement, never a conflict
            (exact("100"), exact("100", "EUR"), Comparison.NOT_COMPARABLE),
            (exact("100"), exact("150", "EUR"), Comparison.NOT_COMPARABLE),
            (exact("100"), floating(150.0, "EUR"), Comparison.NOT_COMPARABLE),
            # two exact amounts
            (exact("0.3"), exact("0.3", value=0.30000000000000004), Comparison.EQUAL),
            (exact("9007199254740992"), exact("9007199254740993"), Comparison.DIFFERENT),
            # two float-only values: today's comparison
            (floating(600.0), floating(600.0), Comparison.EQUAL_AT_FLOAT_PRECISION),
            (floating(600.0), floating(650.0), Comparison.DIFFERENT),
            (floating(0.0), floating(-0.0), Comparison.EQUAL_AT_FLOAT_PRECISION),
            (floating(float("nan")), floating(float("nan")), Comparison.DIFFERENT),
            (floating("600"), floating(600.0), Comparison.DIFFERENT),
            # a float-only value against an exact amount (R4: never against the exact side's stored float)
            (floating(0.5), exact("0.5"), Comparison.EQUAL_AT_FLOAT_PRECISION),
            (floating(600), exact("600"), Comparison.EQUAL_AT_FLOAT_PRECISION),
            (floating(0.1), exact("0.1"), Comparison.UNESTABLISHED),
            (floating(9007199254740992.0), exact("9007199254740993"), Comparison.UNESTABLISHED),
            (floating(0.3), exact("0.3", value=0.30000000000000004), Comparison.UNESTABLISHED),  # F11
            (floating(1.0), exact("1", value=0.0), Comparison.EQUAL_AT_FLOAT_PRECISION),  # F10
            (floating(0.0), exact("1", value=0.0), Comparison.DIFFERENT),  # F10b
            (floating(601.0), exact("600"), Comparison.DIFFERENT),
            # a recorded unit on one side only: the unrecorded-unit row
            (floating(600.0), exact("600"), Comparison.EQUAL_AT_FLOAT_PRECISION),
            (floating(600.0, "USD"), exact("600"), Comparison.EQUAL_AT_FLOAT_PRECISION),
        ]
        for a, b, expected in cases:
            with self.subTest(a=a, b=b):
                self.assertIs(compare_quantities(a, b), expected)
                self.assertIs(compare_quantities(b, a), expected)  # symmetric

    def test_a_non_numeric_claim_never_establishes_agreement_with_an_exact_amount(self) -> None:
        # Implementation note R7: `Fraction("600")` or `Fraction(True)` would parse; such values compare DIFFERENT.
        for value in ("600", True, None, float("nan"), float("inf"), float("-inf"), (600.0,)):
            with self.subTest(value=value):
                target = exact("1") if value is True else exact("600")
                self.assertIs(compare_quantities(floating(value), target), Comparison.DIFFERENT)

    def test_component_claims_are_compared_in_every_pair(self) -> None:
        different, not_comparable, unestablished = compare_component_claims({
            "DEBT_CURRENT": [exact("100"), exact("100"), exact("150")],
            "LONG_TERM_DEBT_NONCURRENT": [exact("700"), exact("700", "EUR")],
            "CASH_AND_EQUIVALENTS": [floating(9007199254740992.0), exact("9007199254740993")],
            "SHORT_TERM_BORROWINGS": [floating(40.0), exact("40")],
        })
        self.assertEqual((different, not_comparable, unestablished),
                         (("DEBT_CURRENT",), ("LONG_TERM_DEBT_NONCURRENT",), ("CASH_AND_EQUIVALENTS",)))
        self.assertEqual(component_quantity([floating(40.0), exact("40")]).exact, 40)
        self.assertEqual(component_quantity([floating(40.0), floating(40.0)]).value, 40.0)


class ExactAssessmentTests(unittest.TestCase):
    def test_float_only_outcomes_equal_the_float_assessment(self) -> None:
        rng = random.Random(20261013)
        metrics = sorted(set(COMPONENT_CONCEPT_METRIC_IDS.values()))
        for _ in range(3000):
            values = {m: float(rng.choice([0, 40, 60, 100, 700, 760, 800, 900, 200])) for m in metrics if rng.random() < 0.6}
            float_outcome = assess_component_values(values)
            exact_outcome = assess_component_quantities({m: floating(v) for m, v in values.items()})
            self.assertIs(exact_outcome.outcome, float_outcome.outcome, values)
            self.assertEqual(exact_outcome.basis, float_outcome.basis)
            self.assertEqual(exact_outcome.basis_members, float_outcome.basis_members)
            self.assertEqual(exact_outcome.cash_metric, float_outcome.cash_metric)
            self.assertEqual([(n, t.value) for n, t in exact_outcome.complete], list(float_outcome.complete))

    def test_exact_outcomes(self) -> None:
        cash = {"CASH_AND_EQUIVALENTS": exact("0")}
        cases = {
            "X1: R1 9007199254740993 vs R2 9007199254740992 + 0": (
                {"DEBT_TOTAL_LONGTERM_AND_SHORTTERM": exact("9007199254740993"),
                 "LONG_TERM_DEBT_NONCURRENT": exact("9007199254740992"), "DEBT_CURRENT": exact("0"), **cash},
                RepresentationOutcome.REPRESENTATIONS_DISAGREE),
            "X2: LongTermDebt 9007199254740993 vs 9007199254740992 + 0": (
                {"LONG_TERM_DEBT": exact("9007199254740993"), "LONG_TERM_DEBT_NONCURRENT": exact("9007199254740992"),
                 "LONG_TERM_DEBT_CURRENT": exact("0"), "SHORT_TERM_BORROWINGS": exact("0"), **cash},
                RepresentationOutcome.REPRESENTATIONS_DISAGREE),
            "X3: 0.1 + 0.2 vs combined 0.3": (
                {"DEBT_TOTAL_LONGTERM_AND_SHORTTERM": exact("0.3"), "LONG_TERM_DEBT_NONCURRENT": exact("0.1"),
                 "DEBT_CURRENT": exact("0.2"), **cash}, RepresentationOutcome.DERIVABLE),
            "representations in different recorded units": (
                {"DEBT_TOTAL_LONGTERM_AND_SHORTTERM": exact("800", "EUR"), "LONG_TERM_DEBT_NONCURRENT": exact("700"),
                 "DEBT_CURRENT": exact("100"), **cash}, RepresentationOutcome.MIXED_UNITS),
            "a legacy float total equal only to the rounded exact sum": (
                {"DEBT_TOTAL_LONGTERM_AND_SHORTTERM": floating(9007199254740992.0),
                 "LONG_TERM_DEBT_NONCURRENT": exact("9007199254740993"), "DEBT_CURRENT": exact("0"), **cash},
                RepresentationOutcome.EXACT_AGREEMENT_UNESTABLISHED),
        }
        for label, (values, expected) in cases.items():
            with self.subTest(label):
                assessment = assess_component_quantities(values)
                self.assertIs(assessment.outcome, expected)
                if expected is RepresentationOutcome.DERIVABLE:
                    self.assertEqual(assessment.basis, "R2_NONCURRENT_PLUS_DEBT_CURRENT")
                else:
                    self.assertIsNone(assessment.basis)


class FidelityTests(unittest.TestCase):
    def test_binary64_is_the_single_correctly_rounded_conversion(self) -> None:
        self.assertEqual(binary64(Fraction(3, 10)), 0.3)
        self.assertEqual(binary64(Fraction(2 ** 53 + 1)), 9007199254740992.0)  # a tie rounds to even
        self.assertEqual(binary64(Fraction(2 ** 53 + 3)), 9007199254740996.0)
        self.assertEqual(binary64(Fraction(1, 10 ** 400)), 0.0)
        self.assertEqual(binary64(Fraction("5e-324")), 5e-324)
        self.assertIsNone(binary64(Fraction(10 ** 400)))
        negative_zero = binary64(Fraction(-1, 10 ** 400))
        self.assertEqual((negative_zero, str(negative_zero)), (0.0, "-0.0"))

    def test_each_result(self) -> None:
        cases = [
            ("0.3 stored 0.3", Fraction(3, 10), 0.3, FidelityResult.FAITHFUL),
            ("0.1 + 0.2 stored 0.30000000000000004 (F3_single)", Fraction(3, 10), 0.30000000000000004, FidelityResult.UNFAITHFUL),
            ("cancellation: exact 1 stored 0.0 (F1)", Fraction(1), 0.0, FidelityResult.UNFAITHFUL),
            ("negative cancellation: exact -1 stored 0.0 (F5c)", Fraction(-1), 0.0, FidelityResult.UNFAITHFUL),
            ("absorbed intermediate error: -0.7 (F5b)", Fraction(-7, 10), 0.1 + 0.2 - 1, FidelityResult.FAITHFUL),
            ("negative: -200 (F5)", Fraction(-200), -200.0, FidelityResult.FAITHFUL),
            ("signed zero: stored -0.0 for exact 0 (F6)", Fraction(0), -0.0, FidelityResult.FAITHFUL),
            ("underflow: 1E-400 stored 0.0 (F7)", Fraction(1, 10 ** 400), 0.0,
             FidelityResult.FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO),
            ("negative underflow stored 0.0", Fraction(-1, 10 ** 400), 0.0,
             FidelityResult.FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO),
            ("least subnormal (F7b)", Fraction("5e-324"), 5e-324, FidelityResult.FAITHFUL),
            ("small-amount cancellation: 1E-300 stored 0.0 (F7c)", Fraction(1, 10 ** 300), 0.0, FidelityResult.UNFAITHFUL),
            ("overflow: no binary64 conversion (F8)", Fraction(34, 10) * 10 ** 308, float("inf"),
             FidelityResult.NO_BINARY64_CONVERSION),
        ]
        for label, amount, stored, expected in cases:
            with self.subTest(label):
                check = check_valuation_fidelity("ND-1", stored, amount)
                self.assertIs(check.result, expected)
                self.assertEqual(check.faithful, expected in (FidelityResult.FAITHFUL,
                                                              FidelityResult.FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO))

    def test_the_recorded_text(self) -> None:
        prefix = "valuation fidelity [rule N2_VALUATION_FLOAT_FIDELITY/1; policy N2-ALT-8]: ND-1: "
        self.assertEqual(check_valuation_fidelity("ND-1", 600.0, Fraction(600)).text(),
                         prefix + "exact 600, stored 600.0, correctly rounded 600.0, FAITHFUL")
        self.assertEqual(check_valuation_fidelity("ND-1", 0.0, Fraction(1)).text(),
                         prefix + "exact 1, stored 0.0, correctly rounded 1.0, UNFAITHFUL")
        self.assertEqual(check_valuation_fidelity("ND-1", 0.0, Fraction(1, 10 ** 400)).text(),
                         prefix + "exact 1E-400, stored 0.0, correctly rounded 0.0, FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO "
                                  "(the nonzero exact amount correctly rounds to zero; information below binary64 "
                                  "precision is not kept)")
        self.assertEqual(check_valuation_fidelity("ND-1", float("inf"), Fraction(10 ** 400)).text(),
                         prefix + f"exact {10 ** 400}, stored inf, correctly rounded None, NO_BINARY64_CONVERSION")

    def test_the_exact_decimal_is_built_from_digits_with_no_decimal_context(self) -> None:
        cases = {Fraction(0): "0", Fraction(600): "600", Fraction(-200): "-200", Fraction(3, 10): "0.3",
                 Fraction(-7, 10): "-0.7", Fraction(1, 10 ** 400): "1E-400", Fraction(1, 10 ** 6): "0.000001",
                 Fraction(1, 10 ** 7): "1E-7", Fraction(15, 10 ** 8): "1.5E-7",
                 Fraction("12345678901234567890123456789.5"): "12345678901234567890123456789.5"}
        for amount, text in cases.items():
            with self.subTest(amount=amount):
                self.assertEqual(exact_decimal_text(amount), text)
                self.assertEqual(text, str(decimal.Decimal(text)))  # the notation Python's decimal writes
                with decimal.localcontext() as context:
                    context.prec, context.capitals = 1, 0
                    self.assertEqual(exact_decimal_text(amount), text)
        with self.assertRaises(ValueError):
            exact_decimal_text(Fraction(1, 3))


# ---------------------------------------------------------------------------------------------------------------
# Owner review of #35 (2026-10-14): accepted values whose exact digits exceed CPython's integer-string conversion
# limit (4,300 digits by default; never below 640 once set). Added before the repair as expected failures at
# 64095e0; the repair removes the markers. The expected texts are written out by hand, and `Fraction(Decimal(text))`
# (libmpdec, which has no integer-string limit) is an independent oracle for exactness.
# ---------------------------------------------------------------------------------------------------------------

def numeric_settings() -> tuple:
    """Every process-wide numeric setting the repair must leave untouched."""
    context = decimal.getcontext()
    return (sys.get_int_max_str_digits(), context.prec, context.rounding, context.Emin, context.Emax, context.capitals,
            context.clamp, tuple(sorted(signal.__name__ for signal, on in context.traps.items() if on)))


def oracle(compute):
    """Evaluate a `decimal` oracle with CPython's integer-string limit lifted for the oracle alone; the code under test
    always runs under the interpreter's own limit. libmpdec, CPython's usual `decimal`, has no such limit. The
    pure-Python fallback, used when CPython is built without libmpdec (as GitHub's Python 3.15 is), converts digit
    strings through int(), so without this it is the oracle, not the code under test, that fails there."""
    previous = sys.get_int_max_str_digits()
    sys.set_int_max_str_digits(0)
    try:
        return compute()
    finally:
        sys.set_int_max_str_digits(previous)


def previous_rendering(amount: Fraction) -> str:
    """The formatter as it was at 64095e0, kept to pin that ordinary amounts render exactly as before."""
    if amount == 0:
        return "0"
    rest, twos, fives = amount.denominator, 0, 0
    while rest % 2 == 0:
        rest, twos = rest // 2, twos + 1
    while rest % 5 == 0:
        rest, fives = rest // 5, fives + 1
    places = max(twos, fives)
    scaled = amount.numerator * 10 ** places // amount.denominator
    sign, digits, exponent = ("-" if scaled < 0 else ""), str(abs(scaled)), -places
    adjusted = exponent + len(digits) - 1
    if adjusted >= -6:
        if exponent == 0:
            return sign + digits
        point = len(digits) + exponent
        return sign + (digits[:point] + "." + digits[point:] if point > 0 else "0." + "0" * -point + digits)
    return sign + digits[0] + ("." + digits[1:] if len(digits) > 1 else "") + "E" + "%+d" % adjusted


def tenth_power(exponent: int) -> Fraction:
    return Fraction(10) ** exponent


LONG_SUM = tenth_power(200) + tenth_power(-4200)  # each member fits in 4,300 digits; the sum's coefficient has 4,401
LONG_SUM_TEXT = "1" + "0" * 200 + "." + "0" * 4199 + "1"


class LongExactAmountTests(unittest.TestCase):
    def test_verification_gives_the_exact_value_of_every_accepted_token(self) -> None:
        cases = {
            "1e-5000": tenth_power(-5000),
            "-1e-5000": -tenth_power(-5000),
            "1e-4299": tenth_power(-4299),
            "1e-4300": tenth_power(-4300),
            "1e-4301": tenth_power(-4301),
            "1e-4302": tenth_power(-4302),
            "0." + "3" * 4301: (tenth_power(4301) - 1) / (3 * tenth_power(4301)),
            "-12.5e-4400": -Fraction(125, 10) * tenth_power(-4400),
        }
        before = numeric_settings()
        for token, value in cases.items():
            with self.subTest(token=token[:24]):
                observation, chunk = binding(token)
                verified = verify_instant_variant_chunk(observation, chunk)
                self.assertIsInstance(verified, VerifiedInstantVariant)
                self.assertEqual(verified.exact, value)
                self.assertEqual(verified.exact, oracle(lambda: Fraction(decimal.Decimal(verified.canonical_decimal))))
        self.assertEqual(numeric_settings(), before)

    def test_exact_amounts_of_any_length_render_exactly(self) -> None:
        cases = {
            LONG_SUM: LONG_SUM_TEXT,
            -LONG_SUM: "-" + LONG_SUM_TEXT,
            tenth_power(-4200) - tenth_power(200): "-" + "9" * 200 + "." + "9" * 4200,
            tenth_power(-5000): "1E-5000",
            -tenth_power(-5000): "-1E-5000",
            Fraction(7) * tenth_power(-4301): "7E-4301",
            tenth_power(4400): "1" + "0" * 4400,
            (tenth_power(4301) - 1) / tenth_power(4301): "0." + "9" * 4301,
        }
        # Around the limit: coefficients of 4,299 to 4,302 digits, each from members that fit.
        for places in (4098, 4099, 4100, 4101):
            cases[tenth_power(200) + tenth_power(-places)] = "1" + "0" * 200 + "." + "0" * (places - 1) + "1"
        before = numeric_settings()
        for amount, text in cases.items():
            with self.subTest(digits=len(text)):
                self.assertEqual(exact_decimal_text(amount), text)
                self.assertEqual(oracle(lambda: Fraction(decimal.Decimal(text))), amount)
        self.assertEqual(numeric_settings(), before)

    def test_the_recorded_check_of_a_long_exact_amount(self) -> None:
        prefix = "valuation fidelity [rule N2_VALUATION_FLOAT_FIDELITY/1; policy N2-ALT-8]: ND-1: "
        self.assertEqual(check_valuation_fidelity("ND-1", 1e200, LONG_SUM).text(),
                         prefix + f"exact {LONG_SUM_TEXT}, stored 1e+200, correctly rounded 1e+200, FAITHFUL")
        self.assertEqual(check_valuation_fidelity("ND-1", 0.0, tenth_power(-5000)).text(),
                         prefix + "exact 1E-5000, stored 0.0, correctly rounded 0.0, FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO "
                                  "(the nonzero exact amount correctly rounds to zero; information below binary64 "
                                  "precision is not kept)")
        self.assertEqual(check_valuation_fidelity("ND-1", 0.0, -tenth_power(-5000)).text(),
                         prefix + "exact -1E-5000, stored 0.0, correctly rounded -0.0, FAITHFUL_BUT_CORRECT_ROUNDING_YIELDS_ZERO "
                                  "(the nonzero exact amount correctly rounds to zero; information below binary64 "
                                  "precision is not kept)")

    def test_parsing_and_rendering_hold_under_the_lowest_limit_cpython_allows(self) -> None:
        # The repair must not depend on the default limit. The limit is lowered here, never raised or disabled, to the
        # smallest value CPython accepts, and restored afterwards.
        previous = sys.get_int_max_str_digits()
        sys.set_int_max_str_digits(sys.int_info.str_digits_check_threshold)
        self.addCleanup(sys.set_int_max_str_digits, previous)
        observation, chunk = binding("1e-700")
        self.assertEqual(verify_instant_variant_chunk(observation, chunk).exact, tenth_power(-700))
        self.assertEqual(exact_decimal_text(tenth_power(200) + tenth_power(-500)), "1" + "0" * 200 + "." + "0" * 499 + "1")

    def test_long_digit_strings_round_trip_exactly_against_an_independent_oracle(self) -> None:
        # `decimal`, evaluated through `oracle` so that CPython's integer-string limit never applies to it, is an
        # independent oracle around the chunk size (512 digits), the lowest settable limit (640) and the default limit
        # (4,300).
        from investment_engine.point_in_time.period_identity import canonical_decimal
        rng = random.Random(20261014)
        for size in (1, 511, 512, 513, 640, 641, 1024, 4299, 4300, 4301, 9000):
            for _ in range(4):
                integer = rng.randrange(10 ** (size - 1), 10 ** size) if size > 1 else rng.randrange(1, 10)
                digits = oracle(lambda: str(decimal.Decimal(integer)))
                for places in (0, 1, 4301):
                    with self.subTest(size=size, places=places):
                        tail = "".join(rng.choice("0123456789") for _ in range(places))
                        text = canonical_decimal(f"-{digits}.{tail}" if places else f"-{digits}")
                        value = exact_decimal_value(text)
                        self.assertEqual(value, oracle(lambda: Fraction(decimal.Decimal(text))))
                        sign, coefficient, exponent = oracle(lambda: decimal.Decimal(text).as_tuple())
                        self.assertEqual(exact_decimal_text(value),
                                         oracle(lambda: str(decimal.Decimal((sign, coefficient, exponent)))))

    def test_representations_of_long_exact_amounts_are_exact_and_never_reach_the_limit(self) -> None:
        self.assertEqual(repr(ReportedQuantity(LONG_SUM, 1e200, "USD")),
                         f"ReportedQuantity(exact={LONG_SUM_TEXT}, value=1e+200, unit='USD')")
        self.assertIn(f"exact={LONG_SUM_TEXT}", repr(check_valuation_fidelity("ND-1", 1e200, LONG_SUM)))
        third = Fraction(1, 3) * tenth_power(-4400)  # no terminating decimal: written as numerator/denominator
        self.assertEqual(repr(ReportedQuantity(-third, 0.0, None)),
                         f"ReportedQuantity(exact=-1/3{'0' * 4400}, value=0.0, unit=None)")
        observation, chunk = binding("1e-5000")
        self.assertIn("canonical_decimal='0." + "0" * 4999 + "1'", repr(verify_instant_variant_chunk(observation, chunk)))

    def test_ordinary_amounts_render_exactly_as_before(self) -> None:
        rng = random.Random(20261014)
        amounts = [Fraction(rng.randint(-10 ** rng.randint(0, 30), 10 ** rng.randint(0, 30)),
                            2 ** rng.randint(0, 25) * 5 ** rng.randint(0, 25)) for _ in range(5000)]
        amounts += [Fraction(text) for text in ("600", "-200", "0.3", "-0.7", "1E-400", "5E-324", "0.000001", "1E-7",
                                                "1.5E-7", "12345678901234567890123456789.5", "1e300", "1e-300")]
        for amount in amounts:
            self.assertEqual(exact_decimal_text(amount), previous_rendering(amount), amount)


if __name__ == "__main__":
    unittest.main()
